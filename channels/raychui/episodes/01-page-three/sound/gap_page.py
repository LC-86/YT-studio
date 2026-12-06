# v8 片尾空白音效候选试听页（主编对 v7 的意见，621.62 秒）：v7 现状 + 三个候选，各一段 615–630 秒带画面的短视频，一页对比。
# 用法：python3 gap_page.py <输出目录（里面已有 v7.mp4、A.mp4、B.mp4、C.mp4）>
# 短视频的做法见《整片制作记录.md》“#13 全片第 8 版”。
import sys, html
from pathlib import Path
out = Path(sys.argv[1])
T0, T1 = 619.8, 624.6  # 时间条画的范围
ACTS = [(620.23, "最后一句说完"), (620.6, "开始拉远"), (623.27, "全景停稳"), (623.54, "小炸离开纸面"), (624.08, "落地")]
# (文件, 标题, 一句话, 这段里的音效 [(开始, 结束, 名字)])
CANDS = [
    ("v7.mp4", "现状 · v7", "621.3 到 624.1 之间完全没有声音（数字静音），就是主编说的冷场。",
     [(620.45, 621.2, "翻页")]),
    ("A.mp4", "候选 A · 拉远的纸面风声 + 起跳蓄力（推荐，已用进 v8）",
     "镜头一拉远就起一层很轻的纸面风声，拉得最快时最响、越远越闷，全景停稳时收掉；小炸起跳那一下再加一个短促的上扬“嗖”，接上原来的落地声。",
     [(620.45, 621.2, "翻页"), (620.95, 623.13, "纸面风声"), (623.33, 623.59, "蓄力")]),
    ("B.mp4", "候选 B · 纸张层叠",
     "拉远过程中四下很轻的纸张滑动、一张接一张，全景停稳时“一叠纸理齐”收尾，像整张纸面在眼前铺开。",
     [(620.45, 621.2, "翻页"), (621.32, 621.9, "纸 1"), (621.84, 622.42, "纸 2"), (622.30, 622.97, "纸 3"), (622.70, 623.42, "理齐")]),
    ("C.mp4", "候选 C · 上扬引出小炸",
     "前面 1.3 秒保持安静，从 622.6 起一段 0.9 秒、越来越高越来越响的上扬声，最响处正好是小炸离开纸面的一刻。",
     [(620.45, 621.2, "翻页"), (622.62, 623.54, "上扬")]),
]
W = 900


def x(t): return (t - T0) / (T1 - T0) * W


def bar(sounds):
    s = [f'<svg viewBox="0 0 {W} 64" class="tl" role="img" aria-label="619.8 到 624.6 秒的音效位置">']
    s.append(f'<rect x="{x(621.3):.1f}" y="4" width="{x(624.08) - x(621.3):.1f}" height="34" class="gap"/>')
    for a, b, name in sounds:
        s.append(f'<rect x="{x(a):.1f}" y="12" width="{max(3, x(b) - x(a)):.1f}" height="18" rx="3" class="snd"><title>{html.escape(name)} {a:.2f}–{b:.2f} 秒</title></rect>')
        s.append(f'<text x="{x(a) + 3:.1f}" y="25" class="lab">{html.escape(name)}</text>')
    for t, name in ACTS:
        s.append(f'<line x1="{x(t):.1f}" x2="{x(t):.1f}" y1="2" y2="42" class="act"/>')
    for t in range(620, 625):
        s.append(f'<text x="{x(t):.1f}" y="58" class="tick">{t // 60}:{t % 60:02d}</text>')
    s.append('</svg>')
    return "".join(s)


acts = "、".join(f"{t:.2f} {n}" for t, n in ACTS)
cards = "".join(f'''<section class="card{' rec' if f == 'A.mp4' else ''}"><h2>{html.escape(title)}</h2><p>{html.escape(desc)}</p>
<video controls preload="metadata" playsinline src="{f}"></video>{bar(snds)}
<div class="row"><button data-v="{i}" data-t="5">从 10:20 播（最后一句）</button><button data-v="{i}" data-t="6">从 10:21 播（空白处）</button></div></section>'''
                for i, (f, title, desc, snds) in enumerate(CANDS))
page = f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>片尾空白试听</title><style>
:root{{--bg:#faf7f0;--fg:#1f1d1a;--mut:#6b655c;--card:#fff;--line:#e4ddd0;--gap:#f3e3d3;--snd:#2563eb;--act:#9a8f80;--acc:#c2410c}}
@media (prefers-color-scheme:dark){{:root{{--bg:#1b1a18;--fg:#eee9df;--mut:#a59e92;--card:#24221f;--line:#3a3631;--gap:#3b2f25;--snd:#60a5fa;--act:#8a8277;--acc:#fb923c}}}}
body{{margin:0;background:var(--bg);color:var(--fg);font:16px/1.6 -apple-system,"PingFang SC",sans-serif}}
main{{max-width:960px;margin:0 auto;padding:24px 16px 48px}}h1{{font-size:24px;margin:0 0 4px}}.sub{{color:var(--mut);margin:0 0 8px}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px;margin:14px 0}}.card.rec{{border:2px solid var(--acc)}}
.card h2{{font-size:18px;margin:0 0 4px}}.card p{{margin:4px 0 10px;color:var(--mut)}}video{{width:100%;border-radius:8px;background:#000}}
.tl{{width:100%;height:auto;display:block;margin-top:8px}}.gap{{fill:var(--gap)}}.snd{{fill:var(--snd);opacity:.8}}.act{{stroke:var(--act);stroke-dasharray:3 3}}
.lab{{font-size:12px;fill:#fff}}.tick{{font-size:12px;fill:var(--mut)}}
.row{{display:flex;flex-wrap:wrap;gap:8px;margin:8px 0 0}}button{{font:inherit;font-size:14px;padding:6px 12px;border-radius:8px;border:1px solid var(--line);background:var(--card);color:var(--fg);cursor:pointer}}
</style></head><body><main>
<h1>片尾空白：三个音效候选</h1>
<p class="sub">每段都是 10:15–10:30（615–630 秒）的成片画面，人声、其他音效、母带（−14 LUFS）都相同，只有 621.3–624.1 这段空白里的音效不同。候选音效都比人声低 14–16 dB，没有配乐。</p>
<p class="sub">时间条：浅色底是原来的空白，蓝条是音效，虚线是画面动作（{html.escape(acts)}）。</p>
{cards}
</main><script>
const vs=[...document.querySelectorAll('video')];
vs.forEach(v=>v.addEventListener('play',()=>vs.forEach(o=>{{if(o!==v)o.pause();}})));
document.querySelectorAll('button[data-v]').forEach(b=>b.onclick=()=>{{const v=vs[+b.dataset.v];v.currentTime=+b.dataset.t;v.play();}});
</script></body></html>"""
(out / "index.html").write_text(page, encoding="utf-8")
print(out / "index.html")
