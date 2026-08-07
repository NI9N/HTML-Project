"""引擎 · 报告模块：session_result.json → 静态 HTML 训练报告
自包含单文件（内联 CSS，无外部依赖），双击 report.html 即可查看；截图用相对路径 frames/。
"""
import argparse
import html
import json
import os
from datetime import datetime


def esc(s):
    return html.escape(str(s) if s is not None else "")


def fmt_date(iso):
    try:
        d = datetime.fromisoformat(iso)
        return d.strftime("%Y-%m-%d")
    except Exception:
        return ""


def fmt_time(iso):
    try:
        d = datetime.fromisoformat(iso)
        return d.strftime("%H:%M")
    except Exception:
        return ""


def build_html(r):
    meta = r.get("meta", {})
    summary = r.get("summary", {})
    shots = r.get("shots", [])
    coach = r.get("coach", {})
    rating = r.get("rating", {})
    primary = rating.get("primary", {})
    secondary = rating.get("secondary", {})

    player_name = (meta.get("player", {}) or {}).get("nickname", "") or "学员"
    date = fmt_date(meta.get("createdAt")) or "—"

    # 大数字指标
    ratio = summary.get("deepClearRatio")
    ratio_txt = ("%.0f%%" % (ratio * 100)) if ratio is not None else "—"
    hero = [
        ("%.0f" % summary.get("maxSpeedKmh", 0), "km/h", "最高出拍速度"),
        ("%.0f" % summary.get("avgSpeedKmh", 0), "km/h", "平均出拍速度"),
        (ratio_txt, "", "高远球到位率"),
        (str(summary.get("shotCount", 0)), "拍", "有效击球"),
    ]

    # 评级块
    def rating_block(blk, accent):
        dims = "".join(
            '<div class="dim"><div class="dim-top"><span>%s</span><b>%d</b></div>'
            '<div class="bar"><div style="width:%d%%"></div></div>'
            '<div class="dim-c">%s</div></div>'
            % (esc(d.get("name")), int(d.get("score", 0)), int(d.get("score", 0)) * 10, esc(d.get("comment")))
            for d in blk.get("dimensions", [])
        )
        tips = "".join('<li>%s</li>' % esc(t) for t in blk.get("tips", []))
        return (
            '<div class="card rating" style="border-color:%s">'
            '<div class="rt-head"><span class="rt-scale">%s</span>'
            '<span class="rt-lv" style="color:%s">Lv.%s <b>%s</b></span></div>'
            '<div class="rt-scores">%s</div>'
            '<div class="rt-why">%s</div>'
            '<div class="rt-tips"><div class="rt-tips-t">升下一级补短板</div><ul>%s</ul></div>'
            '</div>' % (accent, esc(blk.get("scale")), accent, esc(blk.get("level")),
                        esc(blk.get("levelName")), dims, esc(blk.get("rationale")), tips)
        )

    ratings_html = ""
    if primary:
        ratings_html += rating_block(primary, "#22D3EE")
    if secondary:
        ratings_html += rating_block(secondary, "#FBBF24")

    # 评语
    coach_html = ""
    if coach:
        paras = "".join("<p>%s</p>" % esc(s) for s in coach.get("summary", []))
        imps = "".join(
            '<div class="imp"><div class="imp-t">🔧 %s</div><div>%s</div></div>'
            % (esc(i.get("title") or i.get("id", "改进")), esc(i.get("detail")))
            for i in coach.get("improvements", [])
        )
        drills = "".join(
            '<div class="drill"><div class="drill-t">🏸 %s</div>'
            '<span class="tag">%s</span><div>%s</div></div>'
            % (esc(d.get("id")), esc(d.get("reps")), esc(d.get("detail")))
            for d in coach.get("drills", [])
        )
        enc = coach.get("encouragement", "")
        coach_html = (
            '<div class="card"><div class="card-title">🧑‍🏫 AI 教练点评</div>' + paras +
            (('<div class="sub-h">该改进的</div>') + imps if imps else "") +
            (('<div class="sub-h">训练处方</div>') + drills if drills else "") +
            (('<div class="enc">💪 ' + esc(enc) + "</div>") if enc else "") +
            "</div>"
        )

    # 逐拍表
    rows = ""
    for s in shots:
        c = s.get("contact", {})
        sp = s.get("ballSpeed", {})
        rows += (
            "<tr><td>%s</td><td>%.1fs</td><td>%s</td>"
            "<td>(%.1f, %.1f)m</td><td>%s</td><td>%s</td></tr>"
            % (esc(s.get("id")), s.get("t", 0),
               ("%.0f" % sp["kmh"]) if sp.get("kmh") is not None else "—",
               c.get("xM") or 0, c.get("yM") or 0,
               esc(s.get("type")), esc(c.get("landZone") or "—"))
        )
    table = (
        '<div class="card"><div class="card-title">📊 逐拍数据</div>'
        '<table><thead><tr><th>拍</th><th>时间</th><th>球速km/h</th>'
        '<th>击球点</th><th>球路</th><th>落点</th></tr></thead><tbody>%s</tbody></table></div>'
        % rows
    ) if rows else ""

    # 击球瞬间截图
    shots_html = ""
    imgs = [s.get("screenshot") for s in shots if s.get("screenshot")]
    if imgs:
        grid = "".join(
            '<figure><img src="frames/%s" alt="%s"><figcaption>%s · %s km/h</figcaption></figure>'
            % (esc(p), esc(s.get("id")), esc(s.get("id")),
               ("%.0f" % s["ballSpeed"]["kmh"]) if s.get("ballSpeed", {}).get("kmh") is not None else "—")
            for s, p in ((s, s.get("screenshot")) for s in shots if s.get("screenshot"))
        )
        shots_html = '<div class="card"><div class="card-title">📸 击球瞬间</div><div class="shot-grid">%s</div></div>' % grid

    hero_cards = "".join(
        '<div class="metric"><div class="m-v">%s<span class="m-u">%s</span></div>'
        '<div class="m-k">%s</div></div>' % (esc(v), esc(u), esc(k))
        for v, u, k in hero
    )

    video_name = esc(meta.get("video", {}).get("name", ""))
    cam_angle = (meta.get("camera", {}) or {}).get("angle", "unknown")
    cam_txt = {"high": "高视角", "monitor": "监控视角", "ground": "地面视角", "unknown": "未知"}.get(cam_angle, cam_angle)

    return HTML_TEMPLATE.format(
        title="训练报告 · %s" % player_name,
        player=esc(player_name),
        date=esc(date),
        time=esc(fmt_time(meta.get("createdAt"))),
        video=video_name,
        cam=cam_txt,
        hero=hero_cards,
        ratings=ratings_html,
        coach=coach_html,
        table=table,
        shots=shots_html,
    )


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>
:root{{--bg0:#0B1B34;--bg1:#12284D;--card:#0E2038;--card2:#13294A;--line:rgba(34,211,238,.18);--ink:#EAF4FF;--sub:#9FB4D0;--cyan:#22D3EE;--lime:#A3E635;--amber:#FBBF24}}
*{{box-sizing:border-box;margin:0;padding:0}}
body{{background:radial-gradient(900px 500px at 85% -10%,#14315C 0%,transparent 60%),linear-gradient(180deg,#12284D 0%,#0B1B34 520px);color:var(--ink);font:14px/1.65 -apple-system,"PingFang SC","Microsoft YaHei",sans-serif;min-height:100vh}}
.wrap{{max-width:860px;margin:0 auto;padding:26px 16px 60px}}
.top{{display:flex;justify-content:space-between;align-items:baseline;border-bottom:1px solid var(--line);padding-bottom:14px}}
.brand{{font-weight:900;font-size:17px;letter-spacing:.5px;color:var(--cyan);text-shadow:0 0 14px rgba(34,211,238,.35)}}
.meta{{color:var(--sub);font-size:12.5px}}
h1{{font-size:26px;margin:20px 0 4px;font-weight:900;letter-spacing:1px}}
.sub{{color:var(--sub);font-size:13px;margin-bottom:18px}}
.grid{{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}}
.metric{{position:relative;background:linear-gradient(180deg,var(--card2),var(--card));border:1px solid var(--line);border-radius:16px;padding:16px 14px;box-shadow:0 12px 28px rgba(4,10,24,.5);overflow:hidden}}
.metric::after{{content:"";position:absolute;left:0;top:0;bottom:0;width:3px;background:linear-gradient(180deg,var(--cyan),var(--lime));opacity:.85}}
.m-v{{font-size:34px;font-weight:900;color:var(--lime);text-shadow:0 0 20px rgba(163,230,53,.28);line-height:1.1}}
.m-u{{font-size:12px;font-weight:700;color:var(--sub);margin-left:3px}}
.m-k{{font-size:12px;color:var(--sub);margin-top:6px;letter-spacing:.3px}}
.card{{background:linear-gradient(180deg,var(--card2),var(--card));border:1px solid var(--line);border-radius:16px;padding:18px;margin-top:16px;box-shadow:0 12px 28px rgba(4,10,24,.45)}}
.card-title{{font-weight:900;font-size:15px;margin-bottom:12px;color:var(--ink);display:flex;align-items:center;gap:8px}}
.card-title::before{{content:"";width:4px;height:14px;border-radius:2px;background:linear-gradient(180deg,var(--cyan),var(--lime));display:inline-block}}
.rating{{border-width:1px;border-style:solid}}
.rt-head{{display:flex;justify-content:space-between;align-items:center;margin-bottom:12px}}
.rt-scale{{color:var(--sub);font-size:12.5px}}
.rt-lv{{font-size:20px;font-weight:900}}
.dim{{margin-top:11px}}
.dim-top{{display:flex;justify-content:space-between;font-size:12.5px}}
.dim-top b{{color:var(--cyan)}}
.bar{{height:7px;background:#0A1830;border-radius:4px;margin:6px 0 5px;overflow:hidden}}
.bar div{{height:100%;border-radius:4px;background:linear-gradient(90deg,var(--cyan),var(--lime));box-shadow:0 0 12px rgba(34,211,238,.55)}}
.dim-c{{color:var(--sub);font-size:12px}}
.rt-why{{color:var(--sub);font-size:12.5px;margin-top:12px;padding-top:12px;border-top:1px dashed var(--line)}}
.rt-tips{{margin-top:12px}}
.rt-tips-t{{font-size:12.5px;color:var(--amber);font-weight:700;margin-bottom:6px}}
.rt-tips ul{{padding-left:18px;color:var(--sub);font-size:12.5px}}
.coach p{{margin:6px 0}}
.sub-h{{font-weight:900;font-size:13px;margin:16px 0 8px;color:var(--cyan)}}
.imp,.drill{{background:#0A1830;border:1px solid var(--line);border-radius:12px;padding:12px;margin-top:8px;font-size:13px;color:#C7D6EA}}
.imp-t,.drill-t{{font-weight:800;margin-bottom:4px;color:var(--ink)}}
.tag{{display:inline-block;background:#0A1830;border:1px solid var(--line);border-radius:6px;color:var(--amber);font-size:11.5px;padding:1px 7px;margin-bottom:4px;font-weight:600}}
.enc{{background:linear-gradient(180deg,#0E2433,#0A1830);border:1px solid rgba(34,211,238,.35);border-radius:12px;padding:12px;margin-top:14px;font-size:14px;color:var(--cyan)}}
table{{width:100%;border-collapse:collapse;font-size:12.5px}}
th,td{{text-align:left;padding:9px 6px;border-bottom:1px solid var(--line)}}
th{{color:var(--sub);font-weight:600;letter-spacing:.3px}}
td:nth-child(3){{color:var(--lime);font-weight:800}}
.shot-grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:12px}}
.shot-grid figure{{background:#0A1830;border:1px solid var(--line);border-radius:12px;overflow:hidden}}
.shot-grid img{{width:100%;display:block}}
.shot-grid figcaption{{font-size:11.5px;color:var(--sub);padding:6px 8px}}
.foot{{color:#5F7496;font-size:11.5px;text-align:center;margin-top:30px}}
@media(max-width:640px){{.grid{{grid-template-columns:repeat(2,1fr)}}}}
</style>
</head>
<body>
<div class="wrap">
  <div class="top"><span class="brand">🏸 羽毛球 AI 教练</span>
  <span class="meta">{date} {time} · {cam}</span></div>
  <h1>训练报告</h1>
  <div class="sub">球员：{player}　视频：{video}</div>
  <div class="grid">{hero}</div>
  {ratings}
  {coach}
  {table}
  {shots}
  <div class="foot">评级为 AI 视频量化评估参考，非官方测评结论 · 数据来自本地视频分析，未上传云端</div>
</div>
</body>
</html>
"""


def main():
    ap = argparse.ArgumentParser(description="引擎 · 报告模块：session_result.json → report.html")
    ap.add_argument("--result", required=True, help="session_result.json 路径")
    ap.add_argument("--output", default=None, help="输出 HTML 路径（默认与 result 同目录/report.html）")
    args = ap.parse_args()

    with open(args.result, encoding="utf-8") as f:
        r = json.load(f)
    out = args.output or os.path.join(os.path.dirname(args.result), "report.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(build_html(r))
    print("[report] → " + out)


if __name__ == "__main__":
    main()
