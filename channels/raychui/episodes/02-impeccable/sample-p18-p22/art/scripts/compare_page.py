"""美术升级对照页（spec-07）：参考研究 → 方向 A 五张 → 方向 B 五张 → 上一版四张加开头，再附缺的能力、和分镜的出入、自检和跑过的检查。

    cd channels/raychui/episodes/02-impeccable/sample-p18-p22/art
    RAYCHUI_MEDIA_ROOT=… uv run --quiet python -I scripts/compare_page.py

参考帧在大文件库 art/ref/（从各频道公开视频截的单帧，只在本页内部对照用，不进仓库）；
新静帧取 build.py 渲出的 art/stills/{a,b}/；上一版取手帐版 journal/stills/，上一版开头从整期 v4 第 2.2 秒截。
图片转成 JPEG 内嵌，页面是单个文件；写到大文件库 art/对照页.html，和参考帧一起登记进 art/media.sha256。
"""

from __future__ import annotations

import base64
import hashlib
import html
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ART = HERE.parent
MEDIA = Path(os.environ["RAYCHUI_MEDIA_ROOT"])
REL = "episodes/02-impeccable/sample-p18-p22/art"
OUT = MEDIA / REL / "对照页.html"
JOURNAL_STILLS = MEDIA / "episodes/02-impeccable/sample-p18-p22/journal/stills"
V4 = MEDIA / "episodes/02-impeccable/full-v4/02-impeccable-full-p01-p65-v4.mp4"
E = html.escape

# ---------------------------------------------------------------- 参考研究
REFS = [
    {
        "name": "Welch Labs", "video": "The moment we stopped understanding AI [AlexNet]", "frames": [("UZDiGooFs54-0060", "1:00"), ("UZDiGooFs54-0200", "3:20")],
        "learn": [
            ("主次", "一件东西放在大片空木桌中间，四周全是留白，眼睛没有别处可去。"),
            ("景深", "手从画面边缘伸进来，纸片有真实投影；立体感来自「边缘被压住」。"),
            ("开头", "问题本身就是画面：What does GPT stand for? 用剪贴字条一个词一个词摆出来。"),
        ],
        "use": "两个方向的前景物件压住画面边缘；开头 3 秒把问题写成画面主角。",
    },
    {
        "name": "Art of the Problem", "video": "The 35 Year History of ChatGPT", "frames": [("OFS90-FX6pg-0120", "2:00"), ("OFS90-FX6pg-0300", "5:00")],
        "learn": [
            ("配色", "黑底上白纸最亮；全片唯一的颜色是粉色荧光笔，只划要看的那一处。"),
            ("景深", "纸裁得很紧、直接出画，铅笔在前景。"),
        ],
        "use": "方向 B 的黑卡纸衬底和荧光黄（只划关键词）；方向 A 的「只有一个强调色」。",
    },
    {
        "name": "Cleo Abram", "video": "The Real Fight Over AI Art", "frames": [("NiJeB2NJy1A-0200", "3:20")],
        "learn": [
            ("主次", "三张图一样大、等距并排：要说的「一样」本身就是构图。"),
            ("配色", "灰绿底色加一种亮色，别的都退下去。"),
        ],
        "use": "④ AI 三卡：三张卡等大并排，尺寸线和大字 all the same size 点明「一样大」。",
    },
    {
        "name": "Domain of Science", "video": "Map of Computer Science", "frames": [("SzJ46YA_RaA-0003", "0:03"), ("SzJ46YA_RaA-0120", "2:00")],
        "learn": [
            ("大字排版", "手写全大写，三级层次一眼分清：框起来的大标题 > 标签 > 小注。"),
            ("开头", "第 3 秒就是满屏手写大标题。"),
        ],
        "use": "方向 B 的马克笔全大写大字；方向 A 的大字分两级（黑色大字 > 灰色小注）。",
    },
    {
        "name": "Vox", "video": "AI can do your homework. Now what?", "frames": [("bEJ0_TVXh-I-0001", "0:01")],
        "learn": [
            ("开头", "第一秒是地址栏里敲 chatgpt.com 的特写：观众一眼认得的东西加一个动作，马上进入话题。"),
        ],
        "use": "开头 3 秒：一张短需求卡、一整页成品、一个大问题，冲突一眼看懂。",
    },
]

# ---------------------------------------------------------------- 两个方向
DIRS = [
    {
        "key": "a", "title": "方向 A · 编辑台（克制、精致）",
        "feel": "像编辑在校样上批注：网页单色墨印，全画面只有朱红一种颜色，而且只落在要点上，一眼就知道看哪。"
                "取舍：干净、耐看、长时间看不累；第一秒的冲击力比 B 弱，开头要靠大问题本身撑住。",
        "frames": [
            {"still": "00-hook", "t": "全片 2.2 秒", "title": "开头 3 秒",
             "key": "So what gives it away?（稿件第 4 段原句）", "hero": "一张网页印样（手机、三张卖点卡的边框加深过），右边压着需求卡；问题是画面里最大的字",
             "prop": "左下秒表（虚化，压住画面左缘）",
             "in": "问题两行先压低 4%、0.15 秒后弹到位；朱红下划线随后 0.3 秒画出。需求卡从左下滑入时先往回缩一点再落位，箭头和 under two minutes 跟着画出；网页最后落下，轻微回弹。",
             "hold": "秒表指针每秒跳一格；小炸托腮，头上的问号轻轻上下浮。"},
            {"still": "01-open", "t": "全片 231.0 秒", "title": "① 开场网页（第一条检查没过）",
             "key": "fails the first check（这一刻的口播「So that page already fails the first check.」）", "hero": "开场网页印样，放大到画面左半；手机和三张卖点卡描了浅边，变灰后仍分得清",
             "prop": "左下铅笔（虚化，笔尖点在网页左下角）",
             "in": "落在 fails 一词（229.66 秒）：字从左往右写出 0.55 秒，写完后朱红线在 fails 下画出。【数据里已有】",
             "hold": "铅笔每 2 秒轻轻滚 1 度；其余不动。"},
            {"still": "02-checklist", "t": "全片 235.4 秒", "title": "② 检查清单（第二条点题）",
             "key": "One clear hero（第 2 条检查）", "hero": "2 号便签放大到 2.3 倍，压在画面左上",
             "prop": "右上铅笔（虚化，压住画面右上角，笔尖指向主角）；便签上沿的长尾夹",
             "in": "matters 一刻：2 号便签放大 0.5 秒、朱红下划线 0.15 秒后画出，其余三条一起缩小变淡。【数据里已有】建议正式版加蓄力：先回缩到 0.94，再长到 2.3 倍。",
             "hold": "主角便签随呼吸轻摆 ±0.5 度（3 秒一周）；其余便签静止。"},
            {"still": "03-newspaper", "t": "全片 260.0 秒", "title": "③ 报纸头版",
             "key": "the biggest（稿件「The top story is always the biggest.」）；栏标 TOP STORY", "hero": "竖版小报，头条三行占满上半张",
             "prop": "左上铅笔（② 那一支，镜头移过来露出另一头）",
             "in": "top 一刻：头条擦出，朱红 TOP STORY 栏标同时出现；the biggest 连箭头随后从左往右写出（箭头先露、字跟上）。【数据里已有】hero 一刻头条放大 1.15 倍，建议先微缩 3% 再放大。",
             "hold": "头条静止；小炸走过、镜头移动时铅笔本该有视差（前景比纸动得快），底座做不到，见「缺的能力」。"},
            {"still": "04-ai-cards", "t": "全片 271.0 秒", "title": "④ AI 功能区三张卡",
             "key": "all the same size（稿件「Three cards, all the same size, each with a little icon.」）", "hero": "三张一样大的卡，上下两条朱红尺寸线；卡里图标、标题线、三行正文、按钮都看得清，灰度压在大字之下",
             "prop": "下方直尺（虚化，压住画面左缘）",
             "in": "same 一刻：两条尺寸线画出，all the same size 连箭头同时写出。【数据里已有】建议三张卡落下时各先上抬 6 像素再落位（时间不变）。",
             "hold": "三张卡上的小图标同步上下浮 2 像素，强调「一模一样」。"},
        ],
    },
    {
        "key": "b", "title": "方向 B · 复印拼贴（热闹、浓烈）",
        "feel": "像把复印件剪下来贴进手帐：黑卡纸衬底、撕边纸条、荧光黄、马克笔大字，第一秒就很抢眼。"
                "取舍：冲击力强、信息感足；满屏黑块和贴纸连看 10 多分钟容易累，每镜多一层衬底，正式重做时更容易露进相邻镜头（这次修的 4 处露边里，3 处只出在 B）。",
        "frames": [
            {"still": "00-hook", "t": "全片 2.2 秒", "title": "开头 3 秒",
             "key": "So what gives it away?；Nightwatch / PingPal / Nightowl（稿件「Nightwatch becomes PingPal, then Nightowl」）", "hero": "同一张网页叠了三份、换了三个名字，最上面的 Nightowl 最大",
             "prop": "右上铅笔、需求纸条上的回形针、星星贴纸",
             "in": "黑卡纸先「啪」地拍下（1.06 倍回到 1），三张网页依次叠上，每张先超出 3% 再回落；名字纸条最后贴上，NIGHTOWL 的黄荧光笔 0.3 秒扫过；问题最后一个词 AWAY? 的荧光笔压轴。",
             "hold": "星星贴纸轻轻转；小炸托腮，问号浮动。"},
            {"still": "01-open", "t": "全片 231.0 秒", "title": "① 开场网页（第一条检查没过）",
             "key": "FAILS THE FIRST CHECK（同上一句口播）", "hero": "开场网页复印件，底下垫黑卡纸",
             "prop": "左下铅笔、纸条右端的长尾夹、星星贴纸",
             "in": "fails 一词：纸条从上方甩进来，先大到 1.12、回弹到 0.97、再到 1【数据里已有】；落定后黄荧光笔扫过 FAILS。",
             "hold": "纸条每 3 秒轻摆 ±0.6 度。"},
            {"still": "02-checklist", "t": "全片 235.4 秒", "title": "② 检查清单（第二条点题）",
             "key": "ONE CLEAR HERO（第 2 条检查）", "hero": "2 号纸条放大到 2.5 倍，黄荧光笔压在字下",
             "prop": "右下铅笔（笔尖指向小炸）、纸条上的回形针",
             "in": "matters 一刻：2 号纸条放大，黄荧光笔 0.15 秒后扫过；黑板和其余三条一起缩小变淡。【数据里已有】建议正式版先压扁蓄力再放大。",
             "hold": "主角纸条轻摆；铅笔、回形针静止。"},
            {"still": "03-newspaper", "t": "全片 260.0 秒", "title": "③ 报纸头版",
             "key": "THE BIGGEST；TOP STORY", "hero": "竖版小报，头条三行全划黄荧光笔",
             "prop": "左下铅笔（02 那一支，镜头移过来露出另一头）、报头的长尾夹",
             "in": "top 一刻：头条擦出，三行荧光笔依次扫过（间隔 0.15 秒），THE BIGGEST 纸条连箭头写出。【数据里已有】",
             "hold": "星星贴纸轻转；其余静止。"},
            {"still": "04-ai-cards", "t": "全片 271.0 秒", "title": "④ AI 功能区三张卡",
             "key": "ALL THE SAME SIZE", "hero": "三张一样大的卡，上下两条黑色尺寸线，黑卡纸从右上露边；卡里图标、标题线、正文线、按钮都印得出来",
             "prop": "下方直尺、印纸左上的长尾夹、星星贴纸",
             "in": "same 一刻：尺寸线画出，ALL THE SAME SIZE 纸条擦出，黄荧光笔压在 SAME SIZE 上。【数据里已有】",
             "hold": "三张卡上的小图标同步上下浮 2 像素。"},
        ],
    },
]

PREV = [("01-open", "① 开场网页（231.0 秒附近）"), ("02-checklist", "② 检查清单（234.65 秒）"), ("03-newspaper", "③ 报纸头版（260.0 秒）"), ("04-ai-cards", "④ AI 三卡（271.0 秒）")]

CHOICE = {
    "rec": "建议选 A（编辑台）做整期。理由：整期 10 多分钟，A 长时间看不累，和你喜欢的上一版手帐感一脉相承，红色只落在要点上，一眼知道看哪。",
    "a": ("好处：干净、耐看，主次最清楚；正式重做改动小，露边风险低。",
          "坏处和风险：第一秒的冲击力比 B 弱。不满意可以只把开头 3 秒换成 B 的做法，其余不动。"),
    "b": ("好处：第一秒最抢眼，热闹、有冲击，像拼贴杂志。",
          "坏处和风险：满屏黑块、贴纸和荧光黄，看久了累；每镜多一层黑卡纸，正式重做工作量更大、更容易露进相邻镜头。"),
    "impact": "你只需要回 A 或 B（或「整期 A、开头用 B」）。定了以后才按这个方向重渲样片，这次没渲视频。",
}

REVISION = [
    "④ AI 三卡（A、B 都改）：卡里的线原来是很浅的灰，单色墨印后几乎是白的，复印后干脆没了，只剩图标。换成美术版卡片，卡框、标题线、正文线、按钮都加深；"
    "卡的尺寸、图标、位置不变，三张一模一样。实测：A 卡底 249，标题线 124、正文线 172；B 卡底 237，标题线 52、正文线约 103。看得清，仍是灰色，抢不过大字和尺寸线。",
    "A 的网页（① 和开头 3 秒）：白字本来就看得清，弱的是三张卖点卡和手机的边框，和网页底色只差 10～25 级灰。只给 A 的网页提亮卡片面板、加深卡片边框，"
    "手机边框和屏幕各提一档；网页底色不变（仍约 45），B 的网页不动。卡片边框从约 75～83 提到约 137。P22 结尾放大的那张卖点卡是从同一张网页裁的，跟着一起变清楚。",
    "只有 4 张静帧变了：A 的 00、01、04，B 的 04；其余 6 张逐字节没变。数据（布局、时间）没变，下面的检查结果仍然有效。",
]

GAPS = [
    ("前景景深层", "底座没有「贴在镜头上」的前景层，前景物件只能放在画布上，跟纸一起平移，没有视差（前景应比纸动得快、镜头推近时先出画）。"
                 "这次的做法：挑只有这一镜看得到的位置常驻，或在镜头外出场、收起。要真正的景深，需要底座加前景屏幕层或视差系数。"),
    ("实时模糊和质感", "元素不能加模糊、颗粒、复印反差，这次全部预先做进图片（物件的虚化、复印机质感）；改一个参数就要重出素材。"),
    ("擦出方向", "擦出只有从左往右一种。大字和箭头合成一组（只算一个画面事件）后，箭头在字左边就会先露出来；要「先写字后画箭头」得拆成两个元素，多算一个事件。"),
    ("没画的线露一个点", "线还没开始画时，圆头笔帽会露一个点（上一版 ② 右上那个红点就是它）。这次在美术层给那条线加了出场时间绕开，底座没改；别的期也可能有同样的点。"),
    ("主角大小受取景限制", "镜头和小炸站位是分镜定的，①③④ 的主角只能在现有取景里放大；再大就要改镜头，需要主编定。"),
]

DEVIATIONS = [
    "没改任何节拍和动画时间；镜头路线、小炸路线和动作、音效、字幕都照抄样片 v3。",
    "① 大字：上一版的标签 THE PLAIN PAGE / about 2 minutes 是第 45 秒的话，换成这一刻口播的 fails the first check，落在 fails 一词（229.66 秒）写出。",
    "② 主角便签：分镜放大 1.3 倍、以左缘为轴，改成 2.3 倍（A）/ 2.5 倍（B）、以右缘为轴往左长；开始时间和时长不变（matters 一刻起 0.5 秒）。",
    "② 其余三条：缩小到 0.75、变淡到 0.55 的值和时间照分镜，但从每张各缩各的改成整列一起缩（少算 3 个画面事件），所以便签位置往上收了一些。",
    "② 取帧改到 235.4 秒（上一版对照取 234.65 秒）：放大 235.24 秒到位，235.61 秒换下一句字幕，取两者之间。",
    "③ 报纸改成竖版小报，整体上移 8 像素，下缘不进 ④ 那一镜。",
    "新加的都是纸面上的东西：大字、箭头、强调笔画、前景物件；B 还有黑卡纸衬底、贴纸、胶带。前景物件常驻，或在镜头外收起（① 的铅笔在镜头已到报纸时收起）。",
    "开头 3 秒是单独一套数据（一个站点、镜头停住、小炸原地思考），全片开头的分镜和镜头这次没动。",
]

CHECKS = [
    ("屏幕英文都取自稿件", "通过", "So what gives it away?、需求原句、under two minutes、Nightwatch / PingPal / Nightowl、fails the first check、四条检查、TOP STORY 和 the biggest、all the same size，都在稿件里找得到原句（逐条 grep 过）。网页、报纸里的字是示意内容。"),
    ("示意标记", "通过", "网页印样右下角都有 Illustration · recreated from a public test；报纸日期栏写 ILLUSTRATION；AI 三卡印纸右下角 Illustration。"),
    ("源视频创作者名字", "通过", "10 张静帧里都没有。（本页参考研究写的是参考频道名，不是源视频作者。）"),
    ("字幕胶带不压可读内容", "通过", "胶带上沿约 878 像素，10 张里纸、大字、物件都在它上方或旁边；① 这一刻正好在两句之间，没有字幕。B 开头的 NIGHTOWL 纸条上移了 16 像素，不再贴着胶带。"),
    ("两个方向都明显好于上一版", "通过", "上一版每张 4–6 种颜色（黄便签、紫蓝网页、红绿按钮、珊瑚色），主体小、没有大字，开头 2.2 秒是一张空白纸；新版每张一个放大的主角、只有一个强调色、有取自稿件的大字和压边的前景物件，开头有大问题和「短需求 vs 整页成品」的冲突。"),
    ("小炸", "通过", "没重画：同一条路线，从动作库取用，位置、大小、动作和样片 v3 同一帧一样；开头 3 秒用动作库里的「思考」。"),
]

RUNS = [
    ("底座校验", "npm run validate（build.py 里每次编译都跑）", "通过", "两个方向各 4 个站点、素材齐全；开头各 1 个站点。"),
    ("观感和节奏", "check look --pacing（231.0–294.8 秒）", "通过", "22 项全过；画面事件密度 A 34.8、B 35.7 个/分钟（上限 36，上一版 35.7）。第一次跑 A 43.3、B 49.8 没过，把物件本体和投影、大字和箭头、三条便签各合成一个动作后过了。"),
    ("硬规则（数据）", "check rules", "通过", "规则 1–5、7 通过；规则 6「纸面层次」照例待人工看（上一版同样）。"),
    ("分镜对照", "storyboard verify", "有 3 条多出", "没有缺失、没有时间不符。多出的 3 条：② 主角便签的强调下划线（新加的，有意保留）；① 的铅笔和它的投影在 258.22 秒收起（镜头已在报纸，画面上看不到）。上一版是全过。"),
    ("相邻镜头", "build.py --peek（257、266.5、282.5、294.5 秒）", "通过", "常驻物件在别的镜头里正常（尺子只在平移途中经过；②③ 共用的铅笔在原则板一镜里横在桌上）。修了 4 处露边：B 开场页黑衬底露进 ② 左缘；B 清单黑板露进 ④ 左上；报纸下缘露进 ④ 右上（B 的黑衬底最明显）；B 印纸黑衬底露进 P22 结尾右缘。"),
    ("字幕排版", "npm run captions --data a/data、b/data", "通过", "两个方向各 249 块全部通过（没改字幕，数据和样片同一份逐字稿）。"),
]

CSS = """
:root{--bg:#FAF6EC;--card:#FFFDF8;--ink:#1B2A4A;--muted:#6B645C;--line:#E4DCCB;--accent:#C8553D;--ok:#2F7D55;--warn:#A86A12}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]){--bg:#1C1B19;--card:#262421;--ink:#EDE6D8;--muted:#A69E90;--line:#3A3631;--accent:#E58A68;--ok:#6FC08F;--warn:#E0A84A}}
:root[data-theme=dark]{--bg:#1C1B19;--card:#262421;--ink:#EDE6D8;--muted:#A69E90;--line:#3A3631;--accent:#E58A68;--ok:#6FC08F;--warn:#E0A84A}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.65 -apple-system,"PingFang SC","Hiragino Sans GB",sans-serif}
main{max-width:1680px;margin:0 auto;padding:28px 16px 64px}
h1{font-size:26px;margin:0 0 6px}h2{font-size:21px;margin:44px 0 10px;padding-top:8px;border-top:2px solid var(--line)}h3{font-size:16px;margin:22px 0 8px}
.lead{color:var(--muted);margin:0 0 16px}
.box{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px 18px;margin:12px 0}
.box b{color:var(--accent)}
.choice{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin-top:10px}
@media (max-width:800px){.choice{grid-template-columns:1fr}}
.choice div{border:1px solid var(--line);border-radius:8px;padding:10px 14px}
.grid2{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px;align-items:start}
.grid3{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;align-items:start}
@media (max-width:900px){.grid2,.grid3{grid-template-columns:1fr}}
figure{margin:0;background:var(--card);border:1px solid var(--line);border-radius:10px;overflow:hidden}
figure img{display:block;width:100%;height:auto;cursor:zoom-in}
figcaption{padding:10px 14px 12px;font-size:13.5px;color:var(--muted)}
figcaption strong{color:var(--ink);font-size:15px;display:block;margin-bottom:2px}
dl{margin:6px 0 0;display:grid;grid-template-columns:5.2em 1fr;gap:3px 10px}
dt{color:var(--accent);font-weight:600}dd{margin:0;color:var(--ink)}
.ref ul{margin:6px 0 0;padding-left:18px}.ref li{margin:2px 0}
.tag{display:inline-block;font-size:12px;border-radius:4px;padding:0 6px;margin-right:6px;background:rgba(200,85,61,.12);color:var(--accent);font-weight:600}
.feel{font-size:15px}
table{border-collapse:collapse;width:100%;font-size:13.5px;background:var(--card)}
th,td{border:1px solid var(--line);padding:7px 10px;text-align:left;vertical-align:top}
th{background:rgba(200,85,61,.08)}
.ok{color:var(--ok);font-weight:600;white-space:nowrap}.warn{color:var(--warn);font-weight:600;white-space:nowrap}
.tablewrap{overflow-x:auto}
ol,ul{padding-left:20px}
dialog{border:0;padding:0;background:transparent;max-width:96vw}dialog img{max-width:96vw;max-height:92vh;display:block}
dialog::backdrop{background:rgba(0,0,0,.82)}
"""

JS = """
const d=document.querySelector('dialog'),di=d.querySelector('img');
document.querySelectorAll('figure img').forEach(i=>i.addEventListener('click',()=>{di.src=i.src;d.showModal()}));
d.addEventListener('click',()=>d.close());
"""


def jpeg_b64(src: Path, work: Path, width: int = 1440) -> str:
    out = work / (hashlib.md5(str(src).encode()).hexdigest() + ".jpg")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-vf", f"scale='min({width},iw)':-2", "-q:v", "3", str(out)], check=True)
    return "data:image/jpeg;base64," + base64.b64encode(out.read_bytes()).decode()


def ref_section(work: Path) -> str:
    cards = []
    for r in REFS:
        figs = "".join(f"<figure><img src='{jpeg_b64(MEDIA / REL / 'ref' / (f + '.jpg'), work, 960)}' alt='{E(r['name'])} {t}'>"
                       f"<figcaption>{E(r['name'])} · {t}</figcaption></figure>" for f, t in r["frames"])
        learn = "".join(f"<li><span class='tag'>{E(k)}</span>{E(v)}</li>" for k, v in r["learn"])
        cols = "grid2" if len(r["frames"]) > 1 else "grid2"
        cards.append(f"<h3>{E(r['name'])} ·《{E(r['video'])}》</h3><div class='{cols}'>{figs}</div>"
                     f"<div class='box ref'><ul>{learn}</ul><p style='margin:8px 0 0'><b>用在哪</b>：{E(r['use'])}</p></div>")
    return "".join(cards)


def dir_section(dr: dict, work: Path) -> str:
    figs = []
    for f in dr["frames"]:
        src = MEDIA / REL / "stills" / dr["key"] / f"{f['still']}.png"
        figs.append(f"""<figure><img src='{jpeg_b64(src, work)}' alt='{E(f['title'])}'>
<figcaption><strong>{E(f['title'])} · {E(f['t'])}</strong>原图 <a href='stills/{dr['key']}/{f['still']}.png'>stills/{dr['key']}/{f['still']}.png</a>
<dl><dt>大字</dt><dd>{E(f['key'])}</dd><dt>主角</dt><dd>{E(f['hero'])}</dd><dt>前景</dt><dd>{E(f['prop'])}</dd>
<dt>入场</dt><dd>{E(f['in'])}</dd><dt>停住时</dt><dd>{E(f['hold'])}</dd></dl></figcaption></figure>""")
    return f"<h2>{E(dr['title'])}</h2><div class='box feel'>{E(dr['feel'])}</div><div class='grid2'>{''.join(figs)}</div>"


def prev_section(work: Path) -> str:
    v4 = work / "v4-open.png"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "2.2", "-i", str(V4), "-frames:v", "1", str(v4)], check=True)
    figs = [f"<figure><img src='{jpeg_b64(v4, work)}' alt='上一版开头'><figcaption><strong>开头 3 秒 · 整期 v4 第 2.2 秒</strong>一张空白纸，只有小炸和字幕</figcaption></figure>"]
    for name, title in PREV:
        figs.append(f"<figure><img src='{jpeg_b64(JOURNAL_STILLS / (name + '.png'), work)}' alt='{E(title)}'>"
                    f"<figcaption><strong>{E(title)}</strong>手帐版（上一轮主编看过的 4 张）</figcaption></figure>")
    return f"<h2>上一版（对照用）</h2><div class='grid2'>{''.join(figs)}</div>"


def main():
    root = Path(os.environ.get("RAYCHUI_TMP", "/Volumes/MySSD/80-Runtime/tmp"))
    if not root.is_dir():
        raise SystemExit(f"临时目录 {root} 不存在（盘没挂载？）")
    work = Path(tempfile.mkdtemp(prefix="ep02-art-compare-", dir=root))
    try:
        refs = ref_section(work)
        dirs = "".join(dir_section(dr, work) for dr in DIRS)
        prev = prev_section(work)
    finally:
        pass
    a_good, a_bad = CHOICE["a"]
    b_good, b_bad = CHOICE["b"]
    gaps = "".join(f"<tr><td>{E(a)}</td><td>{E(b)}</td></tr>" for a, b in GAPS)
    devs = "".join(f"<li>{E(x)}</li>" for x in DEVIATIONS)
    checks = "".join(f"<tr><td>{E(a)}</td><td><span class='{'ok' if r == '通过' else 'warn'}'>{E(r)}</span></td><td>{E(b)}</td></tr>" for a, r, b in CHECKS)
    runs = "".join(f"<tr><td>{E(a)}</td><td><code>{E(b)}</code></td><td><span class='{'ok' if r == '通过' else 'warn'}'>{E(r)}</span></td><td>{E(c)}</td></tr>" for a, b, r, c in RUNS)
    page = f"""<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>
<title>美术升级对照</title><style>{CSS}</style></head><body><main>
<h1>第二期样片 · 美术升级两个方向（静帧）</h1>
<p class='lead'>两个方向各 5 张 1920×1080：上一版同样的 4 个画面，加 1 张按全片第一句设计的「开头 3 秒」。全部用画布底座渲单帧，没渲视频。</p>
<div class='box'><b>结论</b>：两个方向都比上一版明显更抓眼——每张一个放大的主角、其余退后；整张只有一种强调色、只用在要点上；屏幕上有取自稿件的手写大字；前景有压住画面边缘的虚化物件。A 克制精致，B 热闹浓烈。</div>
<div class='box'><b>这一轮返修（协调者：卡里元素看不清）</b><ul style='margin:6px 0 0'>{''.join(f"<li>{E(x)}</li>" for x in REVISION)}</ul></div>
<div class='box'><b>要你定：选哪个方向</b>
<p style='margin:6px 0'><b>建议</b>：{E(CHOICE['rec'])}</p>
<div class='choice'><div><b>选 A（编辑台）</b><br>{E(a_good)}<br>{E(a_bad)}</div><div><b>选 B（复印拼贴）</b><br>{E(b_good)}<br>{E(b_bad)}</div></div>
<p style='margin:10px 0 0'><b>对你的影响</b>：{E(CHOICE['impact'])}</p></div>
<div class='box'><b>怎么验收</b>：先看「开头 3 秒」那两张，问自己第一秒想不想看下去；再一组一组往下看，和最下面的上一版比，每张都要一眼知道主角是谁。图片点开可以放大。每张下面写了入场节奏和停住时的小动作，标【数据里已有】的已经做进数据，其余是正式重渲时要加的（只用底座现有的弹簧、波动动画，不改时间）。</div>
<h2>参考研究（只学方法，不照搬任何频道的外观）</h2>
<p class='lead'>5 个用纸面、手绘、拼贴讲科技和 AI 的频道，每个截 1–2 帧，写下值得学的具体手法和用在了哪里。</p>
{refs}
{dirs}
{prev}
<h2>做不到的地方（缺的能力）</h2>
<div class='tablewrap'><table><tr><th>缺什么</th><th>现在怎么办、要什么</th></tr>{gaps}</table></div>
<h2>和分镜的出入</h2><ul>{devs}</ul>
<h2>自检</h2>
<div class='tablewrap'><table><tr><th>项</th><th>结果</th><th>说明</th></tr>{checks}</table></div>
<h2>跑过的检查</h2>
<div class='tablewrap'><table><tr><th>检查</th><th>命令</th><th>结果</th><th>说明</th></tr>{runs}</table></div>
<p class='lead' style='margin-top:24px'>这次没做：没渲视频，没改分镜节拍和动画时间，没改配音和字幕，没改频道规则（手帐材质规范仍是草案）。</p>
</main><dialog><img alt=''></dialog><script>{JS}</script></body></html>"""
    OUT.write_text(page)
    shutil.rmtree(work, ignore_errors=True)
    files = [OUT, *sorted((MEDIA / REL / "ref").glob("*.jpg"))]
    rows = [f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(MEDIA)}" for p in files]
    man = ART / "media.sha256"
    keep = [ln for ln in man.read_text().splitlines() if ln and f"{REL}/ref/" not in ln and f"{REL}/对照页.html" not in ln]
    man.write_text("\n".join(keep + rows) + "\n")
    print(f"对照页 → {OUT}（{OUT.stat().st_size / 1e6:.1f} MB）")


if __name__ == "__main__":
    main()
