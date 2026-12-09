"""离线分镜页，把草图和样式一同写入 HTML。"""
from base64 import b64encode
from html import escape as esc

from model import uncovered_line


CSS = """
:root {color-scheme:light; --ink:#192c32; --muted:#53646a; --line:#d1dbd7; --paper:#f5f7f3}
* {box-sizing:border-box}
body {margin:0; background:var(--paper); color:var(--ink); font:16px/1.65 system-ui,sans-serif}
main {max-width:1200px; margin:auto; padding:36px 24px 64px}
h1,h2,h3,p {margin:0 0 .65em}
h1 {font-size:clamp(2rem,5vw,3.5rem); line-height:1.15}
h2 {font-size:1.6rem; margin-top:1.7em}
h3 {font-size:1.15rem}
.lead {font-size:1.35rem; max-width:36em}
ol,ul {padding-left:1.4em}
.flow {display:flex; overflow:auto; margin:0; padding:0 0 8px; list-style:none; gap:24px}
.flow li {min-width:155px; flex:1; position:relative; background:#e1eee8; border:1px solid #b3cdc0;
          border-radius:8px; padding:12px 14px}
.flow li+li::before {content:'→'; position:absolute; top:16px; left:-21px}
.flow a {color:inherit; text-decoration:none; display:block}
.flow a:hover {text-decoration:underline}
.scroll {overflow:auto}
.timeline {min-width:720px; padding:18px 20px; border:1px solid var(--line); background:#fff; border-radius:8px}
.row {display:grid; grid-template-columns:7.5em 1fr; align-items:center}
.axis,.lane {position:relative; border-bottom:1px solid var(--line)}
.axis {height:29px}
.lane {min-height:45px; background:repeating-linear-gradient(90deg,#e5eae8 0 1px,transparent 1px 20%)}
.tick,.marker {position:absolute; transform:translateX(-50%); white-space:nowrap}
.tick {font-size:.82rem; color:var(--muted)}
.marker {text-decoration:none; color:#fff; background:var(--marker,#344e70); font-size:.78rem;
         border-radius:4px; padding:1px 4px; font-weight:650}
.marker:hover,.marker:focus {outline:2px solid #172e43; z-index:1}
.key {display:flex; gap:6px; flex-wrap:wrap; margin-top:10px}
.key span {background:var(--marker); color:#fff; border-radius:4px; padding:0 6px; font-size:.78rem}
article {background:#fff; border:1px solid var(--line); padding:22px; border-radius:10px; margin:14px 0}
.beat {display:grid; grid-template-columns:minmax(0,1fr) minmax(0,1fr); gap:18px}
img {width:100%; display:block; border-radius:6px; border:1px solid var(--line)}
blockquote {margin:0 0 12px; padding-left:12px; border-left:3px solid #8aad9b}
time,.muted {color:var(--muted); font-variant-numeric:tabular-nums}
table {width:100%; border-collapse:collapse; background:#fff}
td,th {padding:10px; border-bottom:1px solid var(--line); text-align:left; vertical-align:top}
th {background:#e1eee8}
.ok {color:#176747; font-weight:700}
.fail {color:#a32227; font-weight:700}
@media(max-width:700px) {main {padding:20px 14px} .beat {grid-template-columns:1fr}}
"""
METHOD_COLORS = {
    "画出": "#155c56", "擦出": "#4c547f", "弹出": "#8c3c33", "淡入": "#516329",
    "滑入": "#215b81", "序列帧": "#663c70", "长大": "#225a32", "缩小": "#546075",
    "移位": "#145474", "划掉": "#973646", "圈出": "#70441f", "换图": "#594291",
    "淡出": "#565f65", "滑出": "#3f6473", "盖住": "#78552d",
}
SOUND_MARKS = {"重音": ("◆", "#a13437"), "轻声": ("●", "#276252")}


def sec(t):
    return f"{t:.2f} 秒"


def image(beat):
    sketch = beat["sketch_file"]
    mime = "image/svg+xml" if sketch.suffix.lower() == ".svg" else "image/png"
    data = b64encode(sketch.read_bytes()).decode("ascii")
    return f'<img src="data:{mime};base64,{data}" alt="关键构图草图" decoding="async">'


def action_detail(action):
    direction = "朝左" if action["facing"] == "left" else "朝右"
    return f"{sec(action['time'])} {esc(action['label'])}（{direction}）"


def list_items(items):
    return "<ul>" + "".join(f"<li>{item}</li>" for item in items) + "</ul>" if items else "<p>无</p>"


def beat_card(beat, anchor, words):
    frame = beat["frame"]
    camera = f"{esc(frame['station'])} · {esc(frame['camera'])}"
    if frame["camera"] == "停住":
        camera += f"，小炸高 {frame['zigHeightPx']:g} 像素"
    elif frame["movedBy"]:
        action = frame["movedAction"]
        later = action not in beat["zig"]
        camera += f"，由小炸{esc(action['label'])}引出" + ("（接前一拍的同一段镜头）" if later else "")
    else:
        camera += "，尚待说明由哪个动作引出"
    paragraph = words.segments[beat["para"]]
    spoken = [word for word, start, end in paragraph if end > beat["time"] and start < beat["end"]]
    original = esc(" ".join(spoken or [word for word, _, _ in paragraph]))
    changes = list_items(
        f"{sec(v['time'])} {esc(v['what'])} · {esc(v['change'])}（{esc(v['how'])}，{sec(v['dur'])}）"
        f"。{esc(v['note'])}" for v in sorted(beat["visuals"], key=lambda item: item["time"])
    ) if beat["visuals"] else "<p>无</p>"
    actions = list_items([action_detail(a) for a in sorted(beat["zig"], key=lambda item: item["time"])])
    sounds = list_items([f"{sec(s['time'])} {esc(s['tier'])} · {esc(s['kind'])}（相对人声 {s['relDb']:g} 分贝）"
                         for s in sorted(beat["sfx"], key=lambda item: item["time"])])
    return f"""
<article id="{anchor}">
<h3>{esc(beat['role'])} · {esc(beat['viewer'])}</h3>
<p><time>{sec(beat['time'])}至 {sec(beat['end'])}</time></p>
<div class="beat"><div>{image(beat)}</div><div>
<blockquote lang="en">{original}</blockquote><p>{esc(beat['says'])}</p>
<p><strong>镜头</strong>　{camera}</p>
<p><strong>收尾</strong>　{esc(beat['leaves'])}</p>
</div></div>
<h3>画面怎么变</h3>{changes}
<div class="beat"><div><h3>小炸做什么</h3>{actions}</div><div><h3>音效</h3>{sounds}</div></div>
</article>"""


def timeline(beats, start, end):
    lanes = {"画面": [], "小炸与镜头": [], "音效": []}
    used = set()
    for anchor, beat in beats:
        for v in beat["visuals"]:
            how = v["how"]
            used.add(how)
            lanes["画面"].append((v["time"], how, v["what"], METHOD_COLORS[how], anchor))
        for a in beat["zig"]:
            lanes["小炸与镜头"].append((a["time"], a["label"], "小炸动作", "#344e70", anchor))
        if beat["frame"]["camera"] != "停住":
            action = beat["frame"].get("movedAction")
            time = action["time"] if action and action in beat["zig"] else beat["time"]
            lanes["小炸与镜头"].append((time, beat["frame"]["camera"], "镜头移动", "#675129", anchor))
        for s in beat["sfx"]:
            mark, color = SOUND_MARKS[s["tier"]]
            lanes["音效"].append((s["time"], mark, s["tier"] + " · " + s["kind"], color, anchor))
    axis = "".join(f'<span class="tick" style="left:{i * 20}%">{sec(start + (end - start) * i / 5)}</span>'
                   for i in range(6))
    rows = []
    for name, items in lanes.items():
        marks, rightmost = [], []
        for t, label, detail, color, anchor in sorted(items):
            left = min(100, max(0, (t - start) * 100 / (end - start)))
            width = max(3, len(label) * 2.1)
            slot = next((i for i, stop in enumerate(rightmost) if stop < left - width / 2), len(rightmost))
            if slot == len(rightmost):
                rightmost.append(0)
            rightmost[slot] = left + width / 2
            title = esc(f"{sec(t)} {label} · {detail}", quote=True)
            marks.append(f'<a class="marker" href="#{anchor}" title="{title}" aria-label="{title}" '
                         f'style="left:{left:.3f}%;top:{6 + slot * 25}px;--marker:{color}">{esc(label)}</a>')
        rows.append(f'<div class="row"><strong>{name}</strong><div class="lane" '
                    f'style="height:{max(45, 12 + 25 * len(rightmost))}px">{"".join(marks)}</div></div>')
    legend = "".join(f'<span style="--marker:{color}">{label}</span>'
                     for label, color in METHOD_COLORS.items() if label in used)
    legend += "".join(f'<span style="--marker:{color}">{mark} {label}</span>'
                      for label, (mark, color) in SOUND_MARKS.items())
    return (f'<section class="timeline"><div class="row"><span></span><div class="axis">{axis}</div></div>'
            f'{"".join(rows)}<div class="key">{legend}</div></section>')


def render(board, words, results):
    start, end = board["window"]["from"], board["window"]["to"]
    units = []
    for index, unit in enumerate(board["units"], 1):
        beats = [(f"u{index}-b{i}", beat) for i, beat in enumerate(unit["beats"], 1)]
        flow = "".join(f'<li><a href="#{anchor}"><strong>{esc(beat["role"])}</strong><br>{esc(beat["viewer"])}</a></li>'
                       for anchor, beat in beats)
        cards = "".join(beat_card(beat, anchor, words) for anchor, beat in beats)
        units.append(f"""
<section>
<h2>{esc(unit['title'])}</h2>
<p class="lead">{esc(unit['takeaway'])}</p>
<p>{esc(unit['logic'])}</p>
<ol class="flow" aria-label="节拍流程">{flow}</ol>
<h3>节奏时间带</h3><div class="scroll">{timeline(beats, start if index == 1 else beats[0][1]['time'], beats[-1][1]['end'])}</div>
{cards}
</section>""")
    rows = "".join(
        f"<tr><th scope='row'>{esc(r.title)}</th><td>{esc(r.measured)}</td><td>{esc(r.target)}</td>"
        + ("<td class='ok'>通过</td></tr>" if r.passed else f"<td class='fail'>不通过 · {esc(r.failures)}</td></tr>")
        for r in results
    )
    return f"""<!doctype html>
<html lang="zh-CN">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'">
<title>分镜页</title>
<style>{CSS}</style>
<main>
<h1>分镜页</h1>
<p class="muted">{sec(start)}至 {sec(end)}</p>
<p>{esc(board['canvas']['note'])}</p>
{''.join(units)}
<h2>对照标准</h2>
<div class="scroll"><table><thead><tr><th>标准</th><th>分镜数值</th><th>阈值</th><th>结果</th></tr></thead>
<tbody>{rows}</tbody></table></div>
<p>{esc(uncovered_line(board))}</p>
</main>
</html>
"""
