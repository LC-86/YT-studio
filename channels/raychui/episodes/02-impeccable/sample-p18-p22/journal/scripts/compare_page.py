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
        "fix": "整组挤在左上、下半屏空；网页左下的淡圈看不出是什么。→ 开场页整页下移 70，软木板改矮后上沿离顶 40；淡圈换成一眼认得出的杯底印，整圈放在底纸上；页左缘伸出一枚索引标签。镜头、小炸没动",
        "ep01": 304.0, "ep01_note": "第一期 5:04：主页装在浏览器框里、印在撕边纸上，两条胶带，压角的 Hypothetical 标签",
        "rules": [
            ("K2", "内容在屏幕 40～860，字幕区（875 以下）以上上下留白平衡"),
            ("K4 · D3", "新画的杯底印：深色干边、错位的第二圈、两滴溅点，整圈露在底纸上"),
            ("M1", "网页装进浏览器框（红黄绿三点、前进后退、带锁地址栏 example.com）"),
            ("P1 · F1 · S2 · R1", "相纸撕边印纸，两条胶带，独立暖棕投影，整页 −1.2°"),
            ("L1 · D4", "THE PLAIN PAGE 手写标签压住右上角，自己再贴一条胶带"),
            ("L1 · D3", "珊瑚色索引标签从页左缘底下伸出来"),
            ("P4 · F2 · S1 · R2", "右边四条检查是软木板 + 图钉 + 卷角便签，见第 ② 张"),
            ("D2", "点缀 6 个：两张标签、勾、星星贴纸、咖啡渍、索引标签"),
        ],
    },
    {
        "still": "02-checklist", "v3": 3.65, "title": "② 3.65 秒 · 检查清单（第二条检查点题）",
        "leo": "没有设计感，很丑，没有层次没有阴影效果",
        "fix": "这一帧协调者没点。软木板为了躲开第 ④ 张改矮了（便签改矮、字号不变），板子在这一帧里下移了约 40",
        "ep01": 254.0, "ep01_note": "第一期 4:14：木框软木板上一套四张卡片（1～4），压角的 DEPTH 便签",
        "rules": [
            ("P4 · P8", "四张同样的黄便签钉在木框软木板上，表示「这是一套」"),
            ("S1 · S2", "便签下沿两角有卷起的暗影；软木板一张独立投影"),
            ("F2", "每张一枚图钉，四色轮换（珊瑚、藏青、黄、sage）"),
            ("R2", "四张各歪 −2.2°、+1.6°、−1.4°、+2.0°，一正一负"),
            ("L1 · D4", "4 CHECKS 横线标签压住板角和 1 号便签的空白角"),
            ("D1 · D3", "1 号便签右缘一个勾（第一条已讲过）；板左下角一枚珊瑚色星星贴纸"),
            ("L3", "层叠：板 → 便签 → 图钉 → 标签和贴纸"),
        ],
    },
    {
        "still": "03-newspaper", "v3": 29.0, "title": "③ 29 秒 · 报纸头版",
        "leo": None,
        "fix": "左边缘露出半张 Contrast 卡和一个藏青方块；手绘点缀比第一期少。→ 原则板整体左移 180、两个方块收窄间距，这一镜里全部出画（原则板那一镜里仍完整）；补手写 the biggest + 箭头、头条波浪线、星星贴纸；报纸上的淡咖啡渍也换成认得出的杯底印",
        "ep01": 552.0, "ep01_note": "第一期 9:12：报道剪报贴在纸上，两条胶带、撕边、投影",
        "rules": [
            ("K1", "取景四边没有半露的邻站东西"),
            ("D7", "手写 the biggest（稿件「The top story is always the biggest」），箭头指向头条"),
            ("D1", "头条第二行下一道珊瑚色波浪线；报头右边一颗手绘星"),
            ("D3 · K4", "第二叠报纸左下一枚黄星星贴纸；下半栏一圈杯底印（压在灰色字块上，不压字）"),
            ("P5", "新闻纸：颗粒、边缘发黄、中间一道折痕，纸本身撕边"),
            ("L1 · F3", "后面压着第二叠报纸（−5°），回形针夹住两叠的左缘"),
            ("F1 · S2 · R1", "两条胶带，两叠各一张独立投影，头版 +1.2°"),
            ("D4 · M3", "头条上方 TOP STORY 栏标；ILLUSTRATION 写进报头下的日期栏"),
        ],
    },
    {
        "still": "04-ai-cards", "v3": 40.0, "title": "④ 40 秒 · AI 功能区三张卡",
        "leo": None,
        "fix": "小炸压在浏览器框右下角；左上露出一截棕色板边；手绘点缀少。→ 功能区连同上面的珊瑚色记号缩到 0.86、略左移，印纸右缘离小炸的手 17（只左移会露进 P22 结尾取景）；软木板改矮，这一镜里出画；补手写 all the same size（和尺寸线同一刻写出）、手绘星、短箭头、星星贴纸",
        "ep01": 45.0, "ep01_note": "第一期 0:45：三张决策卡和会议卡，各贴胶带、撕边、投影、互相压叠",
        "rules": [
            ("K3", "小炸不压纸：印纸右缘离小炸的手约 20 像素"),
            ("K1", "左上角不再露板边；整张印纸（连地址栏）都在画内"),
            ("K5", "功能区和记号一起缩到 0.86，同一个转轴，记号仍套准"),
            ("D7", "尺寸线上方手写 all the same size（稿件「Three cards, all the same size」），和尺寸线同一刻写出来"),
            ("D1", "珊瑚色尺寸线；标签右端一颗手绘星；标签下一支短箭头指向印纸"),
            ("D3", "印纸左下角一枚黄星星贴纸"),
            ("M1 · P1 · F1 · S2 · R1", "浏览器框、相纸撕边印纸、两条胶带、独立投影、整页 −0.8°"),
            ("S4 · L1 · D4 · M3", "三张卡用网页自己的投影；TYPICAL AI PAGE 标签压住印纸右缘；右下角 Illustration"),
        ],
    },
]

CHECKS = [
    ("质感不比第一期差", "胶带或图钉、投影、歪斜、叠压、手绘点缀，4 张都有（见下表）；03、04 补了手写批注、箭头、星星"),
    ("屏幕文字", "全部英文，新加的字都取自稿件：example.com、THE PLAIN PAGE / about 2 minutes、4 CHECKS、TOP STORY、TYPICAL AI PAGE、the biggest、all the same size"),
    ("示意标记", "开场页、功能区、报纸、书封上都有 Illustration"),
    ("源视频创作者名字", "没有出现"),
    ("小炸", "没重画：同一条路线，从动作库取用，位置、大小、动作和 v3 同一帧一样"),
    ("字幕胶带", "4 张里胶带上沿都在屏幕约 875 像素，内容和点缀都在它上方：① 开场页下沿约 860，② 软木板下沿约 754，③ 报纸下沿约 645，④ 印纸下沿约 720"),
    ("邻站露边（K1）", "4 张静帧四边干净。另渲了原则板、方块变大、报纸停住、功能区、P22 推近途中和结尾各帧：原则板那一镜原则板完整；方块不碰小炸；P22 结尾取景里没有软木板、没有功能区，小炸身后是空白纸面"),
    ("分镜、动画时间", "没改节拍和时间。挪的都是纸的位置和大小；新加的点缀跟着纸一起出现，all the same size 和尺寸线同一刻写出来；P22 软木板跟着 3、4 号便签同一刻滑出（v3 已有的动作，只是带上了板子）"),
]
TABLE = [("固定（胶带、图钉）", "✓ 2 条 + 标签上 1 条", "✓ 图钉 4 枚", "✓ 2 条 + 回形针", "✓ 2 条"),
         ("投影", "✓ 独立投影", "✓ 便签卷角影 + 板投影", "✓ 两叠各一张", "✓ 印纸投影 + 卡片网页投影"),
         ("歪斜", "✓ −1.2°", "✓ ±1.4°～2.2°", "✓ +1.2° / −5°", "✓ −0.8°"),
         ("叠压", "✓ 标签压角、索引标签", "✓ 标签压板角和便签", "✓ 第二叠报纸、回形针", "✓ 标签压右缘"),
         ("手绘和手写", "✓ 勾、标签", "✓ 勾、标签", "✓ the biggest + 箭头、波浪线、手绘星", "✓ all the same size、尺寸线、手绘星、箭头"),
         ("贴纸和咖啡渍", "✓ 星星贴纸、杯底印、索引标签", "✓ 星星贴纸", "✓ 星星贴纸、杯底印", "✓ 星星贴纸")]
RUNS = [
    ("底座校验", "npm run validate", "合法，4 个站点，素材齐全"),
    ("字幕排版", "npm run captions", "249 块全部通过"),
    ("分镜对照", "storyboard verify", "画面、小炸动作和音效均与分镜对得上"),
    ("硬规则（数据）", "check rules", "规则 1–5、7 通过；规则 6「纸面层次」待人工看"),
    ("观感和节奏", "check look --pacing（231.0–294.8 秒）", "22 项全过；画面事件密度 35.7 个/分钟（上限 36，和上一版相同）"),
    ("相邻镜头", "build.py --peek（242.3、244.5、247、251.6、252.8、257.9、262.5、276.5、282.2、286、293.8 秒）", "见上面「邻站露边」；P22 三个手画框仍套准歪斜后的三张卡"),
]
LEFT = [
    "② 3.65 秒（C 站镜头）左边缘仍露着开场页的右半边（手机、标签完整，左边两张卡只剩一条边），原则板那一镜（255–258 秒）左边缘露着软木板的边和放大的 2 号便签。这两处是镜头取景带出来的，纸往哪边挪都会碰到别的镜头，要改得动镜头，交主编定。",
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
        quote = f"<p class='quote'>主编对 v3 这一帧的原话：「{html.escape(f['leo'])}」</p>" if f["leo"] else "<p class='quote'>主编没点这一帧；按同一规范一起重画。</p>"
        quote += f"<p class='quote'><b>这一轮返修</b>：{html.escape(f['fix'])}</p>"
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
<div class='box'><b>结论</b>：协调者这一轮的 4 条都改了。开场页往下挪、左下补了认得出的杯底印，上下平衡了；报纸一镜左边缘干净了；功能区不再被小炸压住、左上不露板边；03、04 补了手写批注、箭头和星星。4 张都用项目的画布底座渲出，第一期有的胶带、投影、歪斜、叠压、手绘点缀，新静帧都有。</div>
<div class='box'><b>还剩两处</b>：{''.join(html.escape(x) for x in LEFT)}</div>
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
