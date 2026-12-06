# 音效新旧 A/B 试听页（本机直接打开的 HTML）：两版播放器 + 一键切换（同一位置换版本）+ 两版音效位置的时间线。
# 用法：python3 ab_page.py <A 报告.tsv（mix.py old 加 REPORT=1 的输出）> <输出目录（里面已有 A-old.mp3、B-new.mp3）>
import sys, json, html
from pathlib import Path
HERE = Path(__file__).parent
rep, out = Path(sys.argv[1]), Path(sys.argv[2])
SEGS = [(0, 30, "片头 0:00–0:30"), (57, 87, "C 章转场前后 0:57–1:27（1:12 镜头走到 C 站）"), (607, 636.935, "片尾 10:07–10:37（拉远、结束语、按钮）")]
GAP = .8
offs, o = [], 0.0
for a, b, _ in SEGS:
    offs.append(o); o += (b - a) + GAP
TOTAL = o - GAP


def place(t):
    for (a, b, _), off in zip(SEGS, offs):
        if a <= t < b: return off + t - a
    return None


old = []
for line in rep.read_text().splitlines()[1:]:
    t, name, rel = line.split("\t"); p = place(float(t))
    if p is not None: old.append(dict(x=p, name=name, rel=float(rel), kind="旧"))
plan = json.loads((HERE / "sfx_plan.json").read_text())
new = [dict(x=place(s["at"]), name=s["src"].split("/")[-1], rel=s["rel_db"], kind=s["kind"], what=s["what"]) for s in plan["sfx"] if place(s["at"]) is not None]
COL = {"片头": "#c2410c", "片头点缀": "#c2410c", "回卷": "#c2410c", "章节转场": "#2563eb", "重点": "#15803d", "落地": "#7c3aed",
       "按钮": "#7c3aed", "按钮pop": "#7c3aed", "订阅": "#dc2626", "订阅pop": "#dc2626", "铃铛": "#dc2626"}
W = 900


def svg(items, color_of):
    s = [f'<svg viewBox="0 0 {W} 54" class="tl" role="img">']
    for (a, b, _), off in zip(SEGS, offs):
        s.append(f'<rect x="{off / TOTAL * W:.1f}" y="6" width="{(b - a) / TOTAL * W:.1f}" height="42" rx="4" class="seg"/>')
    for it in items:
        x = it["x"] / TOTAL * W; h = max(6, 42 - (abs(it["rel"]) - 0) * 1.6) if it["rel"] < 0 else 42
        tip = html.escape(f'{it["name"]}  比人声 {it["rel"]:+.1f} dB' + (f'  {it.get("what", "")}' if it.get("what") else ""))
        s.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{48 - h:.1f}" y2="48" stroke="{color_of(it)}" stroke-width="2.4"><title>{tip}</title></line>')
    s.append("</svg>")
    return "".join(s)


legend = "".join(f'<span><i style="background:{c}"></i>{k}</span>' for k, c in
                 [("片头", "#c2410c"), ("章节转场", "#2563eb"), ("重点出现", "#15803d"), ("落地 / 按钮", "#7c3aed"), ("订阅 + 铃铛", "#dc2626")])
segbtn = "".join(f'<button data-t="{off:.2f}">{html.escape(lab)}</button>' for (a, b, lab), off in zip(SEGS, offs))
n_old, n_new = len(old), len(new)
page = f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>音效新旧试听</title><style>
:root{{--bg:#faf7f0;--fg:#1f1d1a;--mut:#6b655c;--card:#fff;--line:#e4ddd0;--seg:#efe9dc;--acc:#c2410c}}
@media (prefers-color-scheme:dark){{:root{{--bg:#1b1a18;--fg:#eee9df;--mut:#a59e92;--card:#24221f;--line:#3a3631;--seg:#2e2b27;--acc:#fb923c}}}}
body{{margin:0;background:var(--bg);color:var(--fg);font:16px/1.6 -apple-system,"PingFang SC",sans-serif}}
main{{max-width:960px;margin:0 auto;padding:24px 16px 48px}}h1{{font-size:24px;margin:0 0 4px}}.sub{{color:var(--mut);margin:0 0 20px}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px;margin:14px 0}}
.card h2{{font-size:18px;margin:0 0 4px}}.card p{{margin:4px 0 10px;color:var(--mut)}}audio{{width:100%}}
.tl{{width:100%;height:auto;display:block;margin-top:8px}}.seg{{fill:var(--seg)}}
.row{{display:flex;flex-wrap:wrap;gap:8px;margin:8px 0}}button{{font:inherit;font-size:14px;padding:6px 12px;border-radius:8px;border:1px solid var(--line);background:var(--card);color:var(--fg);cursor:pointer}}
button.on{{background:var(--acc);color:#fff;border-color:var(--acc)}}.legend{{display:flex;flex-wrap:wrap;gap:14px;font-size:13px;color:var(--mut)}}
.legend i{{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:5px;vertical-align:-1px}}
table{{border-collapse:collapse;width:100%;font-size:14px}}td,th{{border-bottom:1px solid var(--line);padding:6px 4px;text-align:left}}
</style></head><body><main>
<h1>音效新旧对比（约 90 秒）</h1>
<p class="sub">三段拼在一起：片头 30 秒、C 章转场前后 30 秒、片尾结束语 30 秒，段间留 0.8 秒静音。两版人声都是已通过的第 3 版处理，响度都是 −14 LUFS、真峰值 −1 dBTP，只有音效不同。</p>
<div class="card"><h2>一键切换（推荐）</h2><p>播放中点“切到 A / B”，会在同一位置换成另一版，方便对比。</p>
<div class="row"><button id="play">▶ 播放</button><button id="sw" class="on">现在：B 新方案（点击切到 A）</button></div>
<div class="row">{segbtn}</div><div id="pos" class="sub" style="margin:0"></div></div>
<div class="card"><h2>A · 旧音效（v6 现状）</h2><p>和现在的成片一样：几乎每个小动作都有声音，这 90 秒里 {n_old} 个，主要是同一个 thump 和 pop 反复出现，音量平均只比人声低 7 dB，thump 最响时比人声还响。</p>
<audio id="a" controls preload="auto" src="A-old.mp3"></audio>{svg(old, lambda it: "#9a8f80")}</div>
<div class="card"><h2>B · 新方案</h2><p>只在片头、章节转场、真正的重点和片尾按钮出声，这 90 秒里 {n_new} 个；每类事件换不同的纸张 / 翻页 / 按键声，同一个音不连着用，音量比人声低 13–16 dB；订阅那一下加了铃铛。</p>
<audio id="b" controls preload="auto" src="B-new.mp3"></audio>{svg(new, lambda it: COL[it["kind"]])}
<div class="legend">{legend}</div></div>
<div class="card"><h2>新方案这 90 秒里每个音效</h2><table><tr><th>位置</th><th>事件</th><th>音效</th><th>比人声</th></tr>
{"".join(f'<tr><td>{int(it["x"] // 60)}:{it["x"] % 60:04.1f}</td><td>{html.escape(it["what"])}</td><td>{html.escape(it["name"])}</td><td>{it["rel"]} dB</td></tr>' for it in new)}
</table><p style="margin-top:10px">时间线上竖线越高越响；鼠标停在竖线上能看到音效名和电平。全片清单见《音效设计方案.md》。</p></div>
</main><script>
const a=document.getElementById('a'),b=document.getElementById('b'),sw=document.getElementById('sw'),pl=document.getElementById('play'),pos=document.getElementById('pos');
let cur=b;const other=()=>cur===a?b:a;
function label(){{sw.textContent=cur===b?'现在：B 新方案（点击切到 A）':'现在：A 旧音效（点击切到 B）';sw.classList.toggle('on',cur===b);pl.textContent=cur.paused?'▶ 播放':'❚❚ 暂停';}}
sw.onclick=()=>{{const t=cur.currentTime,playing=!cur.paused;cur.pause();cur=other();cur.currentTime=t;if(playing)cur.play();label();}};
pl.onclick=()=>{{if(cur.paused){{other().pause();cur.play();}}else cur.pause();setTimeout(label,50);}};
document.querySelectorAll('button[data-t]').forEach(x=>x.onclick=()=>{{other().pause();cur.currentTime=+x.dataset.t;cur.play();setTimeout(label,50);}});
[a,b].forEach(x=>{{x.addEventListener('play',()=>{{if(x!==cur){{cur.pause();cur=x;}}(x===a?b:a).pause();label();}});x.addEventListener('pause',label);x.addEventListener('timeupdate',()=>{{if(x===cur)pos.textContent='播放位置 '+Math.floor(x.currentTime/60)+':'+(x.currentTime%60).toFixed(1).padStart(4,'0');}});}});
label();
</script></body></html>"""
(out / "index.html").write_text(page, encoding="utf-8")
print(out / "index.html", n_old, n_new)
