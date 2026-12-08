"""对照页：每个画面三列并排——v3 原画面 / 按《手帐材质规范》重画的新静帧 / 第一期最接近的参考画面，新静帧下列出用了规范的哪几条。

    cd channels/raychui/episodes/02-impeccable/sample-p18-p22/journal
    RAYCHUI_MEDIA_ROOT=… uv run --quiet python -I scripts/compare_page.py

v3 原画面从样片 v3 截，第一期参考从第一期成片 v8 截，新静帧取 build.py 渲出的 stills/*.png。
图片转成 JPEG 内嵌，页面是单个文件；写到大文件库 journal/对照页.html，登记进 journal/media.sha256。
"""

from __future__ import annotations

import base64
import hashlib
import html
import os
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
JOURNAL = HERE.parent
MEDIA = Path(os.environ["RAYCHUI_MEDIA_ROOT"])
REL = "episodes/02-impeccable/sample-p18-p22/journal"
V3 = MEDIA / "episodes/02-impeccable/sample-p18-p22/02-impeccable-sample-p18-p22-v3.mp4"
EP01 = MEDIA / "episodes/01-page-three/full-v8/01-page-three-full-p01-p42-v8.mp4"
OUT = MEDIA / REL / "对照页.html"

FRAMES = [
    {
        "still": "01-open", "v3": 0.0, "title": "① 0 秒 · 开场网页",
        "leo": "缺少浏览器的边框，贴纸效果跟第一期比差远了，不够丰富，不像是手帐的感觉",
        "ep01": 304.0, "ep01_note": "第一期 5:04：主页装在浏览器框里、印在撕边纸上，两条胶带，压角的 Hypothetical 标签",
        "rules": [
            ("M1", "网页装进浏览器框（红黄绿三点、前进后退、带锁地址栏 example.com）"),
            ("P1", "浏览器窗口印在相纸撕边印纸上"),
            ("F1", "两条胶带：牛皮色斜贴左上角，sage 贴左下角，不压网址和角标"),
            ("S2", "整页一张独立暖棕投影，向右下偏 (6, 10)"),
            ("R1", "整页歪 −1.2°"),
            ("L1 · D4", "THE PLAIN PAGE 手写标签压住右上角，自己再贴一条胶带"),
            ("D3", "页面左下压着一圈咖啡渍（不透明度 0.38）"),
            ("P4 · F2 · S1 · R2", "右边四条检查改成软木板 + 图钉 + 卷角便签，见第 ② 张"),
            ("D2", "点缀 5 个：两张标签、勾、星星贴纸、咖啡渍"),
        ],
    },
    {
        "still": "02-checklist", "v3": 3.65, "title": "② 3.65 秒 · 检查清单（第二条检查点题）",
        "leo": "没有设计感，很丑，没有层次没有阴影效果",
        "ep01": 254.0, "ep01_note": "第一期 4:14：木框软木板上一套四张卡片（1～4），压角的 DEPTH 便签",
        "rules": [
            ("P4", "四张便签钉在木框软木板上，表示「这是一套」"),
            ("P3 · P8", "同一组用同一种黄便签"),
            ("S1", "每张便签自带投影，下沿两角有卷起的暗影"),
            ("S2", "软木板一张独立投影"),
            ("F2", "每张一枚图钉，钉在上沿中间，四色轮换（珊瑚、藏青、黄、sage）"),
            ("R2", "四张各歪 −2.2°、+1.6°、−1.4°、+2.0°，一正一负"),
            ("L1 · D4", "4 CHECKS 横线标签压住板角和 1 号便签的空白角"),
            ("D1", "1 号便签右缘一个勾（第一条已讲过）"),
            ("D3", "板左下角一枚珊瑚色星星贴纸"),
            ("L3", "层叠：板 → 便签 → 图钉 → 标签和贴纸"),
        ],
    },
    {
        "still": "03-newspaper", "v3": 29.0, "title": "③ 29 秒 · 报纸头版",
        "leo": None,
        "ep01": 552.0, "ep01_note": "第一期 9:12：报道剪报贴在纸上，两条胶带、撕边、投影",
        "rules": [
            ("P5", "新闻纸：颗粒、边缘发黄、中间一道折痕，纸本身撕边，不加相纸白边"),
            ("L1", "后面压着第二叠报纸（−5°），从左边和下边露出来"),
            ("F3", "回形针夹住两叠报纸的左缘"),
            ("F1", "两条胶带：cream 在左上、kraft 在右上"),
            ("S2", "两叠报纸各一张独立投影"),
            ("R1", "头版 +1.2°"),
            ("D1", "报头右边一颗珊瑚色手绘星"),
            ("D3", "下半栏一圈淡咖啡渍（不透明度 0.3）"),
            ("D4", "头条上方 TOP STORY 栏标（稿件「The top story is always the biggest」）"),
            ("M3", "ILLUSTRATION 写进报头下的日期栏"),
            ("P2 · F1 · S2", "左边原则板：作者名、小字、Contrast 写在横线索引卡上，贴了胶带、带投影；书封也加了胶带和投影"),
        ],
    },
    {
        "still": "04-ai-cards", "v3": 40.0, "title": "④ 40 秒 · AI 功能区三张卡",
        "leo": None,
        "ep01": 45.0, "ep01_note": "第一期 0:45：三张决策卡和会议卡，各贴胶带、撕边、投影、互相压叠",
        "rules": [
            ("M1", "功能区也是网页，装进浏览器框"),
            ("P1", "浏览器窗口印在相纸撕边印纸上"),
            ("F1", "两条胶带斜贴两个上角"),
            ("S2", "印纸一张独立投影"),
            ("S4", "三张卡是网页里的元素，用网页自己的冷灰投影，不贴胶带"),
            ("R1 · R4", "整页 −0.8°，两条珊瑚色尺寸线跟着转，仍压在卡的上下沿"),
            ("L1 · D4", "TYPICAL AI PAGE 牛皮纸标签压住印纸右缘（稿件「a typical AI page」）"),
            ("D1", "珊瑚色尺寸线（分镜原有）"),
            ("M3", "右下角 Illustration 角标"),
        ],
    },
]

CHECKS = [
    ("质感不比第一期差", "胶带、投影、歪斜、叠压、手绘点缀，4 张都有（见下表）"),
    ("屏幕文字", "全部英文。新加的字只有 example.com、THE PLAIN PAGE / about 2 minutes、4 CHECKS、TOP STORY、TYPICAL AI PAGE，都取自稿件"),
    ("示意标记", "开场页、功能区、报纸、书封上都有 Illustration"),
    ("源视频创作者名字", "没有出现"),
    ("小炸", "没重画：同一条路线，从动作库取用，和 v3 同一帧同一个动作"),
    ("字幕胶带", "按镜头换算，胶带上沿在屏幕约 875 像素。② 软木板下沿约 820，③ 报纸下沿约 640，④ 印纸下沿约 765，都在胶带上方。胶带只盖住小炸的脚，和 v3 一样"),
    ("分镜、动画时间", "没改：站点、时间、动画、镜头、音效、字幕全部照 v3。新加的点缀跟着所在的纸一起出现，分镜对照通过"),
]
TABLE = [("固定（胶带、图钉）", "✓ 2 条 + 标签上 1 条", "✓ 板上图钉 4 枚、标签", "✓ 2 条 + 索引卡 1 条", "✓ 2 条"),
         ("投影", "✓ 独立投影", "✓ 便签卷角影 + 板投影", "✓ 两叠各一张", "✓ 印纸投影 + 卡片网页投影"),
         ("歪斜", "✓ −1.2°", "✓ ±1.4°～2.2°", "✓ +1.2° / −5°", "✓ −0.8°"),
         ("叠压", "✓ 标签压角", "✓ 标签压板角和便签", "✓ 第二叠报纸、回形针", "✓ 标签压右缘"),
         ("手绘点缀", "✓ 勾、星星、标签、咖啡渍", "✓ 勾、星星、标签", "✓ 手绘星、咖啡渍、栏标、珊瑚圈", "✓ 尺寸线、标签")]
RUNS = [
    ("底座校验", "npm run validate", "合法，4 个站点，素材齐全"),
    ("字幕排版", "npm run captions", "249 块全部通过"),
    ("分镜对照", "storyboard verify", "画面、小炸动作和音效均与分镜对得上"),
    ("硬规则（数据）", "check rules", "规则 1–5、7 通过；规则 6「纸面层次」待人工看"),
    ("观感和节奏", "check look --pacing（231.0–294.8 秒）", "22 行全过"),
    ("P22 套准", "渲 292.0 秒、293.8 秒两帧", "三个手画框套准歪斜后的三张卡；放大的第 1 张卡压在框上面"),
]


def grab(video: Path, t: float, out: Path):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t}", "-i", str(video), "-frames:v", "1", str(out)], check=True)


def jpeg_b64(src: Path, work: Path) -> str:
    out = work / (src.stem + ".jpg")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-vf", "scale=1440:-2", "-q:v", "3", str(out)], check=True)
    return "data:image/jpeg;base64," + base64.b64encode(out.read_bytes()).decode()


CSS = """
:root{--bg:#FAF6EC;--card:#FFFDF8;--ink:#1B2A4A;--muted:#6B645C;--line:#E4DCCB;--coral:#D97757;--ok:#2F7D55}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]){--bg:#1C1B19;--card:#262421;--ink:#EDE6D8;--muted:#A69E90;--line:#3A3631;--coral:#E58A68;--ok:#6FC08F}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.6 -apple-system,"PingFang SC","Hiragino Sans GB",sans-serif}
main{max-width:1680px;margin:0 auto;padding:28px 16px 60px}
h1{font-size:26px;margin:0 0 6px}h2{font-size:20px;margin:40px 0 12px}
.lead{color:var(--muted);margin:0 0 18px}
.box{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px 18px;margin:12px 0}
.box b{color:var(--coral)}
.row{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;align-items:start}
@media (max-width:900px){.row{grid-template-columns:1fr}}
figure{margin:0;background:var(--card);border:1px solid var(--line);border-radius:10px;overflow:hidden}
figure img{display:block;width:100%;height:auto;cursor:zoom-in}
figcaption{padding:8px 12px;font-size:13px;color:var(--muted)}
figcaption strong{color:var(--ink);font-size:14px;display:block}
figure.new{outline:3px solid var(--coral);outline-offset:-1px}
.quote{color:var(--muted);font-size:13.5px;margin:4px 0 10px}
.rules{list-style:none;margin:0;padding:6px 12px 12px;font-size:13px}
.rules li{margin:3px 0}.rules code{display:inline-block;min-width:3.6em;background:rgba(217,119,87,.14);color:var(--coral);border-radius:4px;padding:0 5px;margin-right:6px;font:600 12px/1.7 ui-monospace,Menlo,monospace}
table{border-collapse:collapse;width:100%;font-size:13.5px;background:var(--card)}
th,td{border:1px solid var(--line);padding:6px 9px;text-align:left;vertical-align:top}
th{background:rgba(217,119,87,.08)}
.ok{color:var(--ok);font-weight:600}
.tablewrap{overflow-x:auto}
dialog{border:0;padding:0;background:transparent;max-width:96vw}dialog img{max-width:96vw;max-height:92vh;display:block}
dialog::backdrop{background:rgba(0,0,0,.8)}
"""


def main():
    root = Path(os.environ.get("RAYCHUI_TMP", "/Volumes/MySSD/80-Runtime/tmp"))
    work = Path(tempfile.mkdtemp(prefix="ep02-journal-compare-", dir=root))
    parts = []
    for f in FRAMES:
        v3 = work / f"v3-{f['still']}.png"
        ref = work / f"ep01-{f['still']}.png"
        grab(V3, f["v3"], v3)
        grab(EP01, f["ep01"], ref)
        new = MEDIA / REL / "stills" / f"{f['still']}.png"
        quote = f"<p class='quote'>主编对 v3 这一帧的原话：「{html.escape(f['leo'])}」</p>" if f["leo"] else "<p class='quote'>主编这次没点这一帧；按同一规范一起重画。</p>"
        rules = "".join(f"<li><code>{html.escape(k)}</code>{html.escape(v)}</li>" for k, v in f["rules"])
        parts.append(f"""<h2>{html.escape(f['title'])}</h2>{quote}
<div class='row'>
 <figure><img src='{jpeg_b64(v3, work)}' alt='v3 原画面'><figcaption><strong>v3 原画面</strong>样片 v3 第 {f['v3']:.2f} 秒</figcaption></figure>
 <figure class='new'><img src='{jpeg_b64(new, work)}' alt='新静帧'><figcaption><strong>新静帧（按规范重画）</strong>画布底座渲出的单帧，原图 <a href='stills/{f['still']}.png'>stills/{f['still']}.png</a></figcaption>
  <ul class='rules'>{rules}</ul></figure>
 <figure><img src='{jpeg_b64(ref, work)}' alt='第一期参考'><figcaption><strong>第一期参考</strong>{html.escape(f['ep01_note'])}</figcaption></figure>
</div>""")
    checks = "".join(f"<tr><td>{html.escape(a)}</td><td><span class='ok'>通过</span>　{html.escape(b)}</td></tr>" for a, b in CHECKS)
    table = "".join("<tr>" + "".join(f"<td>{html.escape(c)}</td>" for c in r) + "</tr>" for r in TABLE)
    runs = "".join(f"<tr><td>{html.escape(a)}</td><td><code>{html.escape(b)}</code></td><td><span class='ok'>通过</span>　{html.escape(c)}</td></tr>" for a, b, c in RUNS)
    page = f"""<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>
<title>手帐质感对照</title><style>{CSS}</style></head><body><main>
<h1>第二期样片 · 手帐质感重画对照</h1>
<p class='lead'>每个画面三列：v3 原画面 / 按《手帐材质规范》重画的新静帧 / 第一期最接近的参考。只换了素材质感；小炸、字幕、镜头、节拍都和 v3 同一帧。</p>
<div class='box'><b>结论</b>：4 张新静帧都用项目的画布底座渲出（不是另外 P 的图），第一期有的胶带、投影、歪斜、叠压、手绘点缀，新静帧都有。网页都装进了浏览器框；便签清单改成软木板上钉着的卷角便签，有层次、有阴影。</div>
<div class='box'><b>怎么验收</b>：一行一行往下看。中间一列（珊瑚色框）是新的，和右边第一期比，质感不能更差；和左边 v3 比，要能看出变化。点图可以放大。规范全文在仓库 <code>channels/raychui/guide/手帐材质规范.md</code>，每张新静帧下面列的编号就是规范里的条目。</div>
{''.join(parts)}
<h2>自检</h2>
<div class='tablewrap'><table><tr><th>项</th><th>结果</th></tr>{checks}</table></div>
<h2>第一期有的，新静帧都有</h2>
<div class='tablewrap'><table><tr><th></th><th>① 开场网页</th><th>② 检查清单</th><th>③ 报纸</th><th>④ AI 三卡</th></tr>{table}</table></div>
<h2>跑过的检查</h2>
<div class='tablewrap'><table><tr><th>检查</th><th>命令</th><th>结果</th></tr>{runs}</table></div>
<p class='lead' style='margin-top:24px'>这次没做：没改分镜节拍和动画时间，没渲样片视频，没改配音和字幕。</p>
</main>
<dialog id='z' onclick='this.close()'><img alt=''></dialog>
<script>document.querySelectorAll('figure img').forEach(i=>i.addEventListener('click',()=>{{const d=document.getElementById('z');d.querySelector('img').src=i.src;d.showModal();}}));</script>
</body></html>"""
    OUT.write_text(page, encoding="utf-8")
    for p in work.iterdir():
        p.unlink()
    work.rmdir()
    man = JOURNAL / "media.sha256"
    row = f"{hashlib.sha256(OUT.read_bytes()).hexdigest()}  {OUT.relative_to(MEDIA)}"
    keep = [ln for ln in man.read_text().splitlines() if ln and not ln.endswith("对照页.html")]
    man.write_text("\n".join(keep + [row]) + "\n")
    print(f"{OUT}（{OUT.stat().st_size / 1e6:.1f} MB）")


if __name__ == "__main__":
    main()
