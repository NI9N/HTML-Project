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
        ratings_html += rating_block(primary, "#34d399")
    if secondary:
        ratings_html += rating_block(secondary, "#fb923c")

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
:root{{--bg:#0b1210;--card:#101b16;--line:#1e2e27;--ink:#eef6f1;--sub:#9db3a8;--green:#34d399;--orange:#fb923c}}
*{{box-sizing:border-box;margin:0;padding:0}}
body{{background:var(--bg);color:var(--ink);font:14px/1.6 -apple-system,"PingFang SC","Microsoft YaHei",sans-serif}}
.wrap{{max-width:860px;margin:0 auto;padding:24px 16px 60px}}
.top{{display:flex;justify-content:space-between;align-items:baseline;border-bottom:1px solid var(--line);padding-bottom:14px}}
.brand{{font-weight:800;font-size:17px;color:var(--green)}}
.meta{{color:var(--sub);font-size:12.5px}}
h1{{font-size:24px;margin:18px 0 4px}}
.sub{{color:var(--sub);font-size:13px;margin-bottom:16px}}
.grid{{display:grid;grid-template-columns:repeat(4,1fr);gap:10px}}
.metric{{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px}}
.m-v{{font-size:26px;font-weight:800;color:var(--green)}}
.m-u{{font-size:12px;font-weight:600;color:var(--sub);margin-left:3px}}
.m-k{{font-size:12px;color:var(--sub);margin-top:4px}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:18px;margin-top:16px}}
.card-title{{font-weight:800;font-size:15px;margin-bottom:12px}}
.rating{{border-width:1px;border-style:solid}}
.rt-head{{display:flex;justify-content:space-between;align-items:center;margin-bottom:10px}}
.rt-scale{{color:var(--sub);font-size:12.5px}}
.rt-lv{{font-size:19px;font-weight:800}}
.dim{{margin-top:10px}}
.dim-top{{display:flex;justify-content:space-between;font-size:12.5px}}
.dim-top b{{color:var(--green)}}
.bar{{height:6px;background:#0a1410;border-radius:3px;margin:5px 0 4px;overflow:hidden}}
.bar div{{height:100%;background:var(--green);border-radius:3px}}
.dim-c{{color:var(--sub);font-size:12px}}
.rt-why{{color:var(--sub);font-size:12.5px;margin-top:12px;padding-top:12px;border-top:1px dashed var(--line)}}
.rt-tips{{margin-top:12px}}
.rt-tips-t{{font-size:12.5px;color:var(--orange);margin-bottom:6px}}
.rt-tips ul{{padding-left:18px;color:var(--sub);font-size:12.5px}}
.coach p{{margin:6px 0}}
.sub-h{{font-weight:800;font-size:13px;margin:14px 0 8px;color:var(--green)}}
.imp,.drill{{background:#0c1612;border:1px solid var(--line);border-radius:12px;padding:12px;margin-top:8px;font-size:13px;color:#cfe0d6}}
.imp-t,.drill-t{{font-weight:700;margin-bottom:4px;color:var(--ink)}}
.tag{{display:inline-block;background:#0a1410;border:1px solid var(--line);border-radius:6px;color:var(--orange);font-size:11.5px;padding:1px 7px;margin-bottom:4px}}
.enc{{background:#0a1a12;border:1px solid #16362a;border-radius:12px;padding:12px;margin-top:14px;font-size:14px;color:var(--green)}}
table{{width:100%;border-collapse:collapse;font-size:12.5px}}
th,td{{text-align:left;padding:8px 6px;border-bottom:1px solid var(--line)}}
th{{color:var(--sub);font-weight:600}}
.shot-grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:10px}}
.shot-grid figure{{background:#0a1410;border:1px solid var(--line);border-radius:12px;overflow:hidden}}
.shot-grid img{{width:100%;display:block}}
.shot-grid figcaption{{font-size:11.5px;color:var(--sub);padding:6px 8px}}
.foot{{color:#5f6f66;font-size:11.5px;text-align:center;margin-top:28px}}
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
