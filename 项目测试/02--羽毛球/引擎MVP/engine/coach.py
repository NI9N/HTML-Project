"""引擎 · AI 教练模块：豆包（火山方舟）视觉模型 → 教练评语 + 双评级
读取 session_result.json（测量部分），发送击球瞬时截图 + 测量数据给豆包，
返回 coach（评语/改进/训练处方/鼓励）+ rating（羽协少儿 1-7 级为主、中羽业余评级补充），合并写回。

Key 来源：环境变量 ARK_API_KEY，或 engine/config.json 里的 "ark_api_key"。
评级均为视频量化评估参考，非官方测评结论（prompt 里明确告知 AI 保守评级）。
"""
import argparse
import base64
import json
import os
import re
import sys
import urllib.request

ARK_ENDPOINT = os.environ.get("ARK_ENDPOINT", "https://ark.cn-beijing.volces.com/api/v3/chat/completions")
ARK_MODEL = os.environ.get("ARK_MODEL", "doubao-seed-2-0-pro-260215")

# ---------- 评级指引（注入 prompt） ----------

# 主刻度：中国羽协少儿 1-7 级。注明：这是基于官方框架编写的「视频量化评估指引」，非官方测评。
YAXIE_RUBRIC = """【中国羽协·少儿羽毛球运动水平等级 1-7 级】量化视频评估指引（基于官方框架编写，AI 评级为参考、非官方测评）：
1级·启蒙：能握拍、能发球但动作不规范，经常打不到球或球速极慢，无步法概念。
2级·基础：能完成正手高远球，动作初步成形但不稳定，球速慢，落点不可控，步法生疏。
3级·进阶：能连续对拉高远球数拍，出拍速度明显提升，落点有大致方向但到位率不足。
4级·熟练：高远球能基本到底线，出拍速度较快且稳定，有转体带动挥拍的发力顺序。
5级·优秀：高远球到位率高、出拍速度快，动作连贯，能主动抢点获得较高击球点。
6级·拔尖：高远球质量稳定（到位+高速），动作自动化，步法衔接流畅。
7级·精英：接近省市少年队水平，各项技术无明显短板。
注意：评估依据仅为本次视频的击球数据与截图，拍数少时要保守评级，并在 rationale 里说明局限。"""

# 补充刻度：中羽在线社区民间流传的业余评级标准（逐字）
ZHONGYU_RUBRIC = """【中羽业余评级 0-9 级】（中羽在线社区流传的民间通用参考，视频可评估 1-7 级，8/9 级需专业履历）：
0级·羽外高人：不打羽毛球，或只把羽毛球当散步式娱乐活动。
1级·羽焉不详：知道羽毛球要隔网对打、往对方不好接的地方打；握拍多为苍蝇拍式，技术动作不规范，无步法概念。
2级·羽过拔毛：掌握基本正确的正反手握拍；能发正手高远球和反手网前小球但质量不高；正手后场能完成挥拍动作，但发力方式、挥拍时机或击球点尚不正确；反手基本不会；杀球质量低。
3级·佳羽有约：定期打球（中下水平）；能区分垫步和跨步，基本完成全场六点步法但不流畅；能对拉高远球底线到底线但球速不快；劈吊和杀球能基本完成但质量有限、力量不足、落点控制差；反手能回到中场；网前有初步控制。
4级·羽不自禁：打球中能轻松完成拉、吊、杀动作，但球速一般、落点凭感觉；全场步法能基本应用；双打有基础的轮转和站位意识。
5级·春风化羽：能熟练运用前臂内外旋和手腕爆发力发力；反手能基本完成吊球；掌握展搓、推球等网前技术；进攻有一定威胁；攻防转换有意识。
6级·羽翼丰满：步法完全自动化、不需刻意去想；手法一致性强（同样引拍能打出多种球路）；反手杀球有威力；战术意识较好，能针对对手弱点组织进攻。
7级·呼风唤羽：各单项技术已无明显缺陷，必有至少一项突出特长；战术运用熟练，但高强度对抗下稳定性有限。业余顶尖水平。
8级·羽过天晴：（履历级）省专业队退役水平，稳定性接近专业。
9级·浑然一羽：（履历级）国家队退役水平，技战术掌握完美。"""

SYSTEM_PROMPT = (
    "你是资深羽毛球教练兼少儿水平等级考评员，评级严格、依据明确、不放水也不打压。"
    "你只依据用户提供的击球数据、球员资料和击球瞬间截图给出判断；"
    "依据不足时保守评级，并在 rationale 里说明局限。输出必须是严格的 JSON 对象，不要 markdown 代码块。"
)


def get_api_key():
    key = os.environ.get("ARK_API_KEY", "").strip()
    if key:
        return key
    cfg = os.path.join(os.path.dirname(__file__), "config.json")
    if os.path.exists(cfg):
        try:
            key = json.load(open(cfg, encoding="utf-8")).get("ark_api_key", "").strip()
        except Exception:
            key = ""
    if key:
        return key
    raise SystemExit(
        "缺少豆包 API Key：请设置环境变量 ARK_API_KEY，或把 key 写进 engine/config.json 的 \"ark_api_key\" 字段。"
    )


def image_to_data_url(path):
    with open(path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("ascii")
    return "data:image/png;base64," + b64


def chat_completion(messages, temperature=0.4, max_tokens=2000):
    key = get_api_key()
    body = json.dumps({
        "model": ARK_MODEL,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }).encode("utf-8")
    req = urllib.request.Request(
        ARK_ENDPOINT,
        data=body,
        headers={
            "Authorization": "Bearer " + key,
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=180) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    try:
        return data["choices"][0]["message"]["content"]
    except (KeyError, IndexError):
        raise RuntimeError("豆包返回异常：" + json.dumps(data, ensure_ascii=False)[:300])


def extract_json(text):
    if not text:
        return None
    t = re.sub(r"```(json)?", "", text)
    start, end = t.find("{"), t.rfind("}")
    if start < 0 or end <= start:
        return None
    try:
        return json.loads(t[start:end + 1])
    except json.JSONDecodeError:
        return None


def build_user_text(result):
    meta = result.get("meta", {})
    shots = result.get("shots", [])
    summary = result.get("summary", {})
    player = meta.get("player", {})
    lines = []
    lines.append("球员资料：" + json.dumps(player, ensure_ascii=False) if player else "球员资料：无")
    lines.append("本次检测 %d 拍击球（有效 %d 拍）。" % (summary.get("detectedShots", 0), summary.get("shotCount", 0)))
    lines.append("最高出拍速度 %.1f km/h，平均 %.1f km/h。" % (summary.get("maxSpeedKmh", 0), summary.get("avgSpeedKmh", 0)))
    if summary.get("deepClearRatio") is not None:
        lines.append("高远球到位率 %.0f%%。" % (summary["deepClearRatio"] * 100))
    else:
        lines.append("高远球到位率：无法判断（落点数据不足）。")
    lines.append("逐拍数据：")
    for s in shots:
        c = s.get("contact", {})
        sp = s.get("ballSpeed", {})
        kmh = sp.get("kmh")
        kmh_txt = ("%.1f" % kmh) if kmh is not None else "未测出"
        lines.append(
            "%s t=%.1fs 球速 %s km/h 击球点(%s,%s)m 落点:%s" % (
                s["id"], s.get("t", 0), kmh_txt,
                c.get("xM"), c.get("yM"), c.get("landZone") or "未知",
            )
        )
    return "\n".join(lines)


def build_messages(result):
    shots = result.get("shots", [])
    frames_dir = None
    meta = result.get("meta", {})
    # 截图目录 = session_result.json 所在目录下的 frames/
    # 由调用方传入 frames_dir 更稳，这里先放 None，调用处再补

    user_parts = [{"type": "text", "text": build_user_text(result)}]
    # 截图由调用方在组装时插入（需要知道 frames 绝对路径）
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_parts},
    ]


def run_ai(result, frames_dir):
    """调用豆包，返回 {'coach': ..., 'rating': ...}。frames_dir 为截图绝对路径目录。"""
    shots = result.get("shots", [])
    user_parts = [{"type": "text", "text": build_user_text(result)}]

    prompt_tail = (
        "\n\n评级要求：\n"
        "- 先按【中国羽协少儿 1-7 级】给出 primary 评级（依据截图与数据）；\n"
        "- 再按【中羽业余评级】给出 secondary 评级；\n"
        "- primary.dimensions 固定四项（各 0-10）：高远球质量、出拍速度、击球点与到位、动作流畅度；\n"
        "- secondary.dimensions 沿用中羽四维：高远球质量、发力方式、击球点与准备姿态、动作流畅度；\n"
        "- coach.improvements 给 1-3 条最该改的（每条 detail 具体、可执行）；\n"
        "- coach.drills 给 2-3 条训练方法（reps 写清组数次数）；\n"
        "- tips 给 2-3 条升下一级最该补的短板。\n"
        "- 评分保守：拍数少、画面依据不足时往低调。\n\n"
        "请只输出一个 JSON 对象：\n"
        '{"coach":{"summary":["..."],"improvements":[{"id":"I01","title":"...","detail":"..."}],'
        '"drills":[{"id":"D01","reps":"3组×15次","detail":"..."}],"encouragement":"..."},'
        '"rating":{"primary":{"scale":"中国羽协少儿1-7级","level":3,"levelName":"三级",'
        '"dimensions":[{"name":"高远球质量","score":6,"comment":"..."},{"name":"出拍速度","score":6,"comment":"..."},'
        '{"name":"击球点与到位","score":5,"comment":"..."},{"name":"动作流畅度","score":6,"comment":"..."}],'
        '"rationale":"评为该级的依据，2-3句话","tips":["...","..."]},'
        '"secondary":{"scale":"中羽业余评级","level":3,"levelName":"佳羽有约","score":55,'
        '"dimensions":[{"name":"高远球质量","score":6,"comment":"..."},{"name":"发力方式","score":5,"comment":"..."},'
        '{"name":"击球点与准备姿态","score":5,"comment":"..."},{"name":"动作流畅度","score":6,"comment":"..."}],'
        '"rationale":"...","tips":["...","..."]}}}'
    )

    user_parts[0]["text"] += prompt_tail

    # 附截图（最多 6 张）
    if frames_dir and os.path.isdir(frames_dir):
        names = []
        for s in shots:
            if s.get("screenshot"):
                names.append(s["screenshot"])
        seen = set()
        for n in names:
            if n in seen:
                continue
            seen.add(n)
            p = os.path.join(frames_dir, n)
            if os.path.exists(p) and len(user_parts) <= 7:  # 文本 + 最多 6 图
                try:
                    user_parts.append({"type": "image_url", "image_url": {"url": image_to_data_url(p)}})
                except Exception:
                    pass

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT + "\n\n评级依据（附）\n" + YAXIE_RUBRIC + "\n\n" + ZHONGYU_RUBRIC},
        {"role": "user", "content": user_parts},
    ]
    text = chat_completion(messages)
    parsed = extract_json(text)
    if not parsed:
        raise RuntimeError("豆包返回 JSON 解析失败：" + text[:300])
    return parsed


def main():
    ap = argparse.ArgumentParser(description="引擎 · AI 教练：豆包视觉 → 评语+评级")
    ap.add_argument("--result", required=True, help="session_result.json 路径")
    ap.add_argument("--frames-dir", default=None, help="截图目录（默认 result 同目录/frames）")
    args = ap.parse_args()

    result_path = args.result
    with open(result_path, encoding="utf-8") as f:
        result = json.load(f)

    frames_dir = args.frames_dir or os.path.join(os.path.dirname(result_path), "frames")

    parsed = run_ai(result, frames_dir)
    if "coach" not in parsed or "rating" not in parsed:
        raise RuntimeError("豆包返回缺字段（需要 coach + rating）：" + json.dumps(parsed, ensure_ascii=False)[:300])

    result["coach"] = parsed["coach"]
    result["rating"] = parsed["rating"]
    from datetime import datetime, timezone
    result["meta"]["createdAt"] = datetime.now(timezone.utc).astimezone().isoformat()

    with open(result_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print("[coach] 评语 + 评级已写入 " + result_path)
    print("[coach] 主评级 %s Lv.%s %s" % (
        result["rating"]["primary"]["scale"], result["rating"]["primary"]["level"],
        result["rating"]["primary"]["levelName"],
    ))


if __name__ == "__main__":
    main()
