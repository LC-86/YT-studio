"""美术方向对照页（spec-07、spec-08）：中黑色值、B2 这一轮做了什么、四个版本的感觉、深色面积表、选方向，
再按画面逐行对照（每行从左到右：上一版、A、B、B2），最后是参考研究、缺的能力、和分镜的出入、自检和跑过的检查。

    cd channels/raychui/episodes/02-impeccable/sample-p18-p22/art
    RAYCHUI_MEDIA_ROOT=… uv run --quiet --with pillow --with numpy python -I scripts/compare_page.py

参考帧在大文件库 art/ref/（从各频道公开视频截的单帧，只在本页内部对照用，不进仓库）；
新静帧取 build.py 渲出的 art/stills/{a,b,b2}/；上一版取手帐版 journal/stills/，上一版开头从整期 v4 第 2.2 秒截。
深色面积在原图（PNG，1920×1080）上算：灰度 < 70 的像素比例。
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

import numpy as np
from PIL import Image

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
    {
        "key": "b2", "title": "方向 B2 · 剪报拼贴（在 B 上重做：轻快、暖）",
        "feel": "像把剪报贴进手帐：留下 B 的马克笔大字、荧光黄、胶带和夹子，黑卡纸换成牛皮纸，纸条换成报纸那张新闻纸，所有黑改成 A 的中黑，而且只有主角是深色。"
                "取舍：第一眼仍然抓人，但开头两张的深色面积只有 B 的一半左右，看久了不压人；比 B 少一点「炸」的冲击。",
        "frames": [
            {"still": "00-hook", "t": "全片 2.2 秒", "title": "开头 3 秒",
             "key": "So what gives it away?；Nightwatch / PingPal / Nightowl（稿件原句）", "hero": "三张页叠在牛皮纸上，只有最上面的 Nightowl 印成中黑；换掉名字的两张印成淡复印件，退到后面",
             "prop": "右上中黑铅笔、中黑长尾夹、需求纸条上的回形针、两枚中黑星星贴纸",
             "in": "牛皮纸先拍下（1.06 倍回到 1），两张淡复印件依次叠上，主角页最后落下、先超出 3% 再回落；珊瑚色笔划掉前两个名字，NIGHTOWL 的黄荧光笔 0.3 秒扫过；AWAY? 的荧光笔压轴。",
             "hold": "星星贴纸轻轻转；小炸托腮，问号浮动。"},
            {"still": "01-open", "t": "全片 231.0 秒", "title": "① 开场网页（第一条检查没过）",
             "key": "FAILS THE FIRST CHECK（这一刻的口播）", "hero": "开场网页印成中黑（和 A 同一个黑），下面垫牛皮纸；右边清单是新闻纸条贴在牛皮纸板上",
             "prop": "左下中黑铅笔、纸条右端的中黑长尾夹、星星贴纸",
             "in": "fails 一词：纸条从上方甩进来，先大到 1.12、回弹到 0.97、再到 1【数据里已有】；落定后黄荧光笔扫过 FAILS。",
             "hold": "纸条每 3 秒轻摆 ±0.6 度。"},
            {"still": "02-checklist", "t": "全片 235.4 秒", "title": "② 检查清单（第二条点题）",
             "key": "ONE CLEAR HERO（第 2 条检查）", "hero": "2 号新闻纸条放大到 2.5 倍，黄荧光笔压在字下",
             "prop": "右下中黑铅笔（笔尖指向小炸）、纸条上的回形针",
             "in": "matters 一刻：2 号纸条放大，黄荧光笔 0.15 秒后扫过；牛皮纸板和其余三条一起缩小变淡。【数据里已有】建议正式版先压扁蓄力再放大。",
             "hold": "主角纸条轻摆；铅笔、回形针静止。"},
            {"still": "03-newspaper", "t": "全片 260.0 秒", "title": "③ 报纸头版",
             "key": "THE BIGGEST；TOP STORY", "hero": "竖版小报，配色回到上一版：米黄新闻纸、红色 TOP STORY 栏标、头条下一道珊瑚色波浪线；不再垫黑卡纸",
             "prop": "左下铅笔（② 那一支）、报头的中黑长尾夹；杯底咖啡渍、珊瑚色星星照上一版",
             "in": "top 一刻：头条擦出，红栏标和波浪线跟着一起露出；THE BIGGEST 纸条连珊瑚色箭头写出。【数据里已有】hero 一刻头条放大 1.15 倍。",
             "hold": "头条静止；其余静止。"},
            {"still": "04-ai-cards", "t": "全片 271.0 秒", "title": "④ AI 功能区三张卡",
             "key": "ALL THE SAME SIZE", "hero": "三张一样大的卡印在暖白纸上，上下两条中黑尺寸线，牛皮纸从右上露边",
             "prop": "下方直尺、印纸左上的中黑长尾夹、星星贴纸",
             "in": "same 一刻：尺寸线画出，ALL THE SAME SIZE 纸条擦出，黄荧光笔压在 SAME SIZE 上。【数据里已有】",
             "hold": "三张卡上的小图标同步上下浮 2 像素。"},
        ],
    },
]

ORDER = [("00-hook", "开头 3 秒"), ("01-open", "① 开场网页"), ("02-checklist", "② 检查清单"), ("03-newspaper", "③ 报纸头版"), ("04-ai-cards", "④ AI 三卡")]
PREV_T = {"00-hook": "整期 v4 第 2.2 秒", "01-open": "手帐版 231.0 秒附近", "02-checklist": "手帐版 234.65 秒", "03-newspaper": "手帐版 260.0 秒", "04-ai-cards": "手帐版 271.0 秒"}
COLS = [("prev", "上一版（手帐）"), ("a", "A 编辑台"), ("b", "B 复印拼贴"), ("b2", "B2 剪报拼贴")]
FEEL = {
    "prev": "像手帐本：黄便签、软木板、紫蓝网页，颜色多、亲切，但主角不突出，第一眼不知道看哪。",
    "a": "像编辑在校样上批注：单色墨印，只有朱红一种颜色，干净耐看；第一秒的冲击力最弱。",
    "b": "像把复印件剪下来贴进手帐：黑卡纸、荧光黄、马克笔大字，第一秒最抢眼；但网页印成死黑、底下再垫黑卡纸，开头两张有四分之一的画面是黑的，看着沉。",
    "b2": "像把剪报贴进手帐：B 的大字、荧光黄、胶带夹子都在，黑改成中黑、黑卡纸换成牛皮纸，只有主角是深色。还是一眼抓人，但轻快、暖，不压人。",
}

INK = ("#26231F", "38, 35, 31")
INK_NOTE = ("取自 A「编辑台」的渲染代码：make_art.py 里 INK_A = (38, 35, 31)，build.py 里 A 的墨色 ink = #26231F；A 的手写大字就是这个色。"
            "B2 所有的字、线、铅笔、长尾夹、星星贴纸都用它；深色网页的大面积暗部和 A 一样抬 3%，实测约 #312E2A（49, 46, 42）。"
            "对比：B 的网页暗部复印后实测 #141312（20, 19, 18），接近死黑。")

ROUND = [
    "黑：B2 不出现死黑。字、线、物件用中黑 #26231F，深色网页暗部实测 (49, 46, 42)，和 A 一样；B 的网页暗部是 (20, 19, 18)。",
    "报纸：回到上一版的新闻纸配色。纸实测 (227, 220, 201)，上一版 (227, 219, 201)；TOP STORY 栏标同上一版的红 #B23A2B；头条下的波浪线、箭头、星星同上一版的珊瑚色 #D97757；杯底咖啡渍照搬上一版。只把字的黑从 #111 换成中黑。",
    "不只是换颜色：① 只有主角是深色——开头三张页里只留 Nightowl 深色，换掉的两张印成淡复印件，主次比 B 更清楚；② 黑卡纸换成牛皮纸、纸条换成报纸那张新闻纸，5 张画面和报纸是同一套纸；"
    "③ 两支笔分工——荧光黄只划关键词，珊瑚色笔做批注（划掉旧名字、箭头、波浪线、秒表），和小炸衣服、上一版报纸同一个色；④ 报纸去掉黑衬底和头条三行荧光笔，改成上一版的红栏标加波浪线。",
    "没变的：构图、主角大小、大字内容、动画时间、小炸、字幕都和 B 一样；B2 只重出素材和这 5 张静帧，A 和 B 的图逐字节没动。",
]

CHOICE = {
    "rec": "建议选 B2 做整期。理由：保留了你认可的 B 的主次和抓眼，开头两张深色面积降到 B 的一半左右、没有死黑，报纸也回到了你喜欢的上一版配色。",
    "b2": ("好处：一眼抓人，又轻快不压人；5 张和报纸是同一套纸和颜色，整期看着统一。",
           "坏处和风险：比 B 少一点「炸」的冲击。觉得不够冲，可以只把开头 3 秒的主角网页再放大，其余不动。"),
    "b": ("好处：第一秒冲击最强。", "坏处和风险：开头两张四分之一画面是死黑，你已经觉得沉；整期 10 多分钟看着累。"),
    "a": ("好处：最克制、最耐看。", "坏处和风险：不是你倾向的拼贴感，第一秒最弱。"),
    "impact": "你只需要回 A、B 或 B2。定了以后才按这个方向重渲样片，这次没渲视频。",
}

GAPS = [
    ("前景景深层", "底座没有「贴在镜头上」的前景层，前景物件只能放在画布上，跟纸一起平移，没有视差（前景应比纸动得快、镜头推近时先出画）。"
                 "这次的做法：挑只有这一镜看得到的位置常驻，或在镜头外出场、收起。要真正的景深，需要底座加前景屏幕层或视差系数。"),
    ("实时模糊和质感", "元素不能加模糊、颗粒、复印反差，这次全部预先做进图片（物件的虚化、复印和印刷质感）；改一个参数就要重出素材。"),
    ("擦出方向", "擦出只有从左往右一种。大字和箭头合成一组（只算一个画面事件）后，箭头在字左边就会先露出来；要「先写字后画箭头」得拆成两个元素，多算一个事件。"),
    ("没画的线露一个点", "线还没开始画时，圆头笔帽会露一个点（上一版 ② 右上那个红点就是它）。这次在美术层给那条线加了出场时间绕开，底座没改；别的期也可能有同样的点。"),
    ("主角大小受取景限制", "镜头和小炸站位是分镜定的，①③④ 的主角只能在现有取景里放大；再大就要改镜头，需要主编定。"),
]

DEVIATIONS = [
    "没改任何节拍和动画时间；镜头路线、小炸路线和动作、音效、字幕都照抄样片 v3。",
    "① 大字：上一版的标签 THE PLAIN PAGE / about 2 minutes 是第 45 秒的话，换成这一刻口播的 fails the first check，落在 fails 一词（229.66 秒）写出。",
    "② 主角便签：分镜放大 1.3 倍、以左缘为轴，改成 2.3 倍（A）/ 2.5 倍（B、B2）、以右缘为轴往左长；开始时间和时长不变（matters 一刻起 0.5 秒）。",
    "② 其余三条：缩小到 0.75、变淡到 0.55 的值和时间照分镜，但从每张各缩各的改成整列一起缩（少算 3 个画面事件），所以便签位置往上收了一些。",
    "② 取帧改到 235.4 秒（上一版对照取 234.65 秒）：放大 235.24 秒到位，235.61 秒换下一句字幕，取两者之间。",
    "③ 报纸改成竖版小报，整体上移 8 像素，下缘不进 ④ 那一镜。B2 去掉了 B 头条三行的荧光笔动画（少 1 个画面事件），波浪线跟头条一起擦出。",
    "新加的都是纸面上的东西：大字、箭头、强调笔画、前景物件；B 还有黑卡纸衬底、贴纸、胶带，B2 换成牛皮纸衬底，名字划线、波浪线、咖啡渍都跟所在的纸一起出现，不另起事件。",
    "开头 3 秒是单独一套数据（一个站点、镜头停住、小炸原地思考），全片开头的分镜和镜头这次没动。",
]

CHECKS = [
    ("B2 比 B 明显更轻", "通过", "实测见上面的深色面积表：开头 3 秒 29.4% → 13.8%，① 23.4% → 14.1%；接近纯黑（灰度 <40）的面积 27.0% → 2.8%、21.9% → 1.4%；整张平均亮度 174 → 198、187 → 200。②③④ 本来就轻，B2 不比 B 重。"),
    ("B2 抓眼程度不降", "通过（人工判断）", "并排看过 5 组：问题大字、FAILS / ONE CLEAR HERO / THE BIGGEST / SAME SIZE 的荧光黄和 B 一模一样；主角网页仍是画面里反差最大的一块；开头 3 秒只有主角深色，比 B 更快找到主角。弱一点的地方：① 少了黑卡纸那圈锯齿黑边，冲击比 B 收一些。"),
    ("报纸配色和上一版一致", "通过", "新闻纸实测 (227, 220, 201) 对上一版 (227, 219, 201)；红栏标、珊瑚色批注、杯底咖啡渍、胶带同上一版；字是中黑（上一版 #111）。"),
    ("没有死黑", "通过", "B2 素材和画布元素里的黑都是中黑 #26231F 或更浅；小炸和字幕是全频道统一的，没动。"),
    ("屏幕英文都取自稿件", "通过", "B2 和 B 用同一批文字（So what gives it away?、需求原句、under two minutes、三个名字、fails the first check、四条检查、TOP STORY、the biggest、all the same size），没有新增文字。网页、报纸里的字是示意内容。"),
    ("示意标记", "通过", "网页印样右下角 Illustration · recreated from a public test；报纸日期栏 ILLUSTRATION；AI 三卡印纸右下角 Illustration。"),
    ("源视频创作者名字", "通过", "15 张静帧里都没有。（本页参考研究写的是参考频道名，不是源视频作者。）"),
    ("字幕胶带不压可读内容", "通过", "B2 摆放和 B 相同：胶带上沿约 878 像素，纸、大字、物件都在它上方或旁边。"),
    ("小炸", "通过", "没重画：同一条路线，从动作库取用，位置、大小、动作和样片 v3 同一帧一样；开头 3 秒用动作库里的「思考」。"),
]

RUNS = [
    ("底座校验", "npm run validate（build.py 里每次编译都跑）", "通过", "A、B、B2 各 4 个站点、素材齐全；开头各 1 个站点。"),
    ("观感和节奏", "check look --pacing（231.0–294.8 秒）", "通过", "22 项全过；画面事件密度 A 34.8、B 35.7、B2 34.8 个/分钟（上限 36）。"),
    ("硬规则（数据）", "check rules", "通过", "A、B、B2 规则 1–5、7 通过；规则 6「纸面层次」照例待人工看（上一版同样）。"),
    ("分镜对照", "storyboard verify", "有 3 条多出", "B 和 B2 一样：没有缺失、没有时间不符。多出的 3 条：② 主角便签的强调笔画（新加的，有意保留）；① 的铅笔和它的投影在 258.22 秒收起（镜头已在报纸，画面上看不到）。"),
    ("相邻镜头", "build.py b2 --peek 257,266.5,282.5,294.5", "通过", "B2 和 B 同一刻并排比过：没有新的露边；牛皮纸衬底和 B 的黑卡纸位置相同。"),
    ("字幕排版", "npm run captions -- --data b2/data、b2-open/data", "通过", "各 249 块全部通过（没改字幕）。"),
]

CSS = """
:root{--bg:#FAF6EC;--card:#FFFDF8;--ink:#1B2A4A;--muted:#6B645C;--line:#E4DCCB;--accent:#C8553D;--ok:#2F7D55;--warn:#A86A12}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]){--bg:#1C1B19;--card:#262421;--ink:#EDE6D8;--muted:#A69E90;--line:#3A3631;--accent:#E58A68;--ok:#6FC08F;--warn:#E0A84A}}
:root[data-theme=dark]{--bg:#1C1B19;--card:#262421;--ink:#EDE6D8;--muted:#A69E90;--line:#3A3631;--accent:#E58A68;--ok:#6FC08F;--warn:#E0A84A}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.65 -apple-system,"PingFang SC","Hiragino Sans GB",sans-serif}
main{max-width:1760px;margin:0 auto;padding:28px 16px 64px}
h1{font-size:26px;margin:0 0 6px}h2{font-size:21px;margin:44px 0 10px;padding-top:8px;border-top:2px solid var(--line)}h3{font-size:17px;margin:28px 0 8px}
.lead{color:var(--muted);margin:0 0 16px}
.box{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px 18px;margin:12px 0}
.box b{color:var(--accent)}
.choice{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin-top:10px}
@media (max-width:900px){.choice{grid-template-columns:1fr}}
.choice div{border:1px solid var(--line);border-radius:8px;padding:10px 14px}
.grid2{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px;align-items:start}
.grid4{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;align-items:start}
@media (max-width:1100px){.grid4{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media (max-width:900px){.grid2{grid-template-columns:1fr}}
@media (max-width:520px){.grid4{grid-template-columns:1fr}}
figure{margin:0;background:var(--card);border:1px solid var(--line);border-radius:10px;overflow:hidden}
figure.hl{outline:3px solid var(--accent);outline-offset:-1px}
figure img{display:block;width:100%;height:auto;cursor:zoom-in}
figcaption{padding:8px 12px 10px;font-size:13px;color:var(--muted)}
figcaption strong{color:var(--ink);font-size:14.5px;display:block;margin-bottom:1px}
.dark{font-variant-numeric:tabular-nums}
dl{margin:6px 0 0;display:grid;grid-template-columns:5.2em 1fr;gap:3px 10px}
dt{color:var(--accent);font-weight:600}dd{margin:0;color:var(--ink)}
details{margin:8px 0 0}summary{cursor:pointer;color:var(--muted);font-size:13.5px}
.dirs{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px}
@media (max-width:900px){.dirs{grid-template-columns:1fr}}
.dirs .box{margin:0;font-size:13.5px}
.ref ul{margin:6px 0 0;padding-left:18px}.ref li{margin:2px 0}
.tag{display:inline-block;font-size:12px;border-radius:4px;padding:0 6px;margin-right:6px;background:rgba(200,85,61,.12);color:var(--accent);font-weight:600}
.swatch{display:inline-block;width:56px;height:30px;border-radius:6px;vertical-align:middle;margin-right:10px;border:1px solid var(--line)}
table{border-collapse:collapse;width:100%;font-size:13.5px;background:var(--card)}
th,td{border:1px solid var(--line);padding:7px 10px;text-align:left;vertical-align:top}
th{background:rgba(200,85,61,.08)}
td.num{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
td.best{color:var(--ok);font-weight:700}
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
    out = work / (hashlib.md5(f"{src}-{width}".encode()).hexdigest() + ".jpg")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-vf", f"scale='min({width},iw)':-2", "-q:v", "3", str(out)], check=True)
    return "data:image/jpeg;base64," + base64.b64encode(out.read_bytes()).decode()


def dark_ratio(src: Path) -> float:
    """深色面积：灰度（Pillow 的 L：0.299R + 0.587G + 0.114B）小于 70 的像素占整张 1920×1080 的比例"""
    L = np.asarray(Image.open(src).convert("L"))
    return float((L < 70).mean())


def ref_section(work: Path) -> str:
    cards = []
    for r in REFS:
        figs = "".join(f"<figure><img src='{jpeg_b64(MEDIA / REL / 'ref' / (f + '.jpg'), work, 960)}' alt='{E(r['name'])} {t}'>"
                       f"<figcaption>{E(r['name'])} · {t}</figcaption></figure>" for f, t in r["frames"])
        learn = "".join(f"<li><span class='tag'>{E(k)}</span>{E(v)}</li>" for k, v in r["learn"])
        cards.append(f"<h3>{E(r['name'])} ·《{E(r['video'])}》</h3><div class='grid2'>{figs}</div>"
                     f"<div class='box ref'><ul>{learn}</ul><p style='margin:8px 0 0'><b>用在哪</b>：{E(r['use'])}</p></div>")
    return "".join(cards)


def sources(work: Path) -> dict:
    """每个画面四个版本的原图路径；上一版开头从整期 v4 第 2.2 秒截"""
    v4 = work / "v4-open.png"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "2.2", "-i", str(V4), "-frames:v", "1", str(v4)], check=True)
    src = {}
    for still, _ in ORDER:
        src[still] = {"prev": v4 if still == "00-hook" else JOURNAL_STILLS / f"{still}.png",
                      **{d: MEDIA / REL / "stills" / d / f"{still}.png" for d in ("a", "b", "b2")}}
    return src


def dl(f: dict) -> str:
    return (f"<dl><dt>大字</dt><dd>{E(f['key'])}</dd><dt>主角</dt><dd>{E(f['hero'])}</dd><dt>前景</dt><dd>{E(f['prop'])}</dd>"
            f"<dt>入场</dt><dd>{E(f['in'])}</dd><dt>停住时</dt><dd>{E(f['hold'])}</dd></dl>")


def rows_section(src: dict, dark: dict, work: Path) -> str:
    by = {dr["key"]: {f["still"]: f for f in dr["frames"]} for dr in DIRS}
    out = []
    for still, title in ORDER:
        figs = []
        for col, name in COLS:
            link = "" if col == "prev" else f"<br>原图 <a href='stills/{col}/{still}.png'>stills/{col}/{still}.png</a>"
            sub = PREV_T[still] if col == "prev" else by[col][still]["t"]
            figs.append(f"<figure class='{'hl' if col == 'b2' else ''}'><img src='{jpeg_b64(src[still][col], work, 1280)}' alt='{E(name)} {E(title)}'>"
                        f"<figcaption><strong>{E(name)}</strong>{E(sub)} · <span class='dark'>深色 {dark[still][col] * 100:.1f}%</span>{link}</figcaption></figure>")
        details = "".join(f"<details{' open' if d == 'b2' else ''}><summary>{E(STY_NAME[d])} 这一张：大字、主角、前景、入场和停住时</summary>{dl(by[d][still])}</details>"
                          for d in ("b2", "b", "a"))
        out.append(f"<h3>{E(title)}</h3><div class='grid4'>{''.join(figs)}</div>{details}")
    return "".join(out)


STY_NAME = {"a": "A 编辑台", "b": "B 复印拼贴", "b2": "B2 剪报拼贴"}


def dark_table(dark: dict) -> str:
    head = "".join(f"<th>{E(n)}</th>" for _, n in COLS)
    rows = []
    for still, title in ORDER:
        cells = "".join(f"<td class='num{' best' if c == 'b2' else ''}'>{dark[still][c] * 100:.1f}%</td>" for c, _ in COLS)
        rows.append(f"<tr><td>{E(title)}</td>{cells}</tr>")
    return f"<div class='tablewrap'><table><tr><th>画面</th>{head}</tr>{''.join(rows)}</table></div>"


def main():
    root = Path(os.environ.get("RAYCHUI_TMP", "/Volumes/MySSD/80-Runtime/tmp"))
    if not root.is_dir():
        raise SystemExit(f"临时目录 {root} 不存在（盘没挂载？）")
    work = Path(tempfile.mkdtemp(prefix="ep02-art-compare-", dir=root))
    try:
        src = sources(work)
        dark = {s: {c: dark_ratio(p) for c, p in cols.items()} for s, cols in src.items()}
        rows = rows_section(src, dark, work)
        refs = ref_section(work)
    except BaseException:
        shutil.rmtree(work, ignore_errors=True)
        raise
    shutil.rmtree(work, ignore_errors=True)
    dirs = "".join(f"<div class='box'><b>{E(n)}</b><br>{E(FEEL[c])}</div>" for c, n in COLS)
    choice = "".join(f"<div><b>选 {E(STY_NAME[k])}</b><br>{E(CHOICE[k][0])}<br>{E(CHOICE[k][1])}</div>" for k in ("b2", "b", "a"))
    gaps = "".join(f"<tr><td>{E(a)}</td><td>{E(b)}</td></tr>" for a, b in GAPS)
    devs = "".join(f"<li>{E(x)}</li>" for x in DEVIATIONS)
    checks = "".join(f"<tr><td>{E(a)}</td><td><span class='{'ok' if r.startswith('通过') else 'warn'}'>{E(r)}</span></td><td>{E(b)}</td></tr>" for a, r, b in CHECKS)
    runs = "".join(f"<tr><td>{E(a)}</td><td><code>{E(b)}</code></td><td><span class='{'ok' if r == '通过' else 'warn'}'>{E(r)}</span></td><td>{E(c)}</td></tr>" for a, b, r, c in RUNS)
    page = f"""<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>
<title>美术方向对照</title><style>{CSS}</style></head><body><main>
<h1>第二期样片 · 美术方向对照（静帧）</h1>
<p class='lead'>5 个画面，每行从左到右：上一版、A、B、B2。B2 是这一轮按你的两条要求在 B 上重新设计的方向。全部用画布底座渲单帧，没渲视频。图片点开可以放大。</p>
<div class='box'><b>结论</b>：B2 保留了 B 的主次和抓眼（马克笔大字、荧光黄只划关键词、胶带夹子），开头两张的深色面积从 29.4% / 23.4% 降到 13.8% / 14.1%，画面里不再有死黑；报纸回到上一版的新闻纸配色。</div>
<div class='box'><span class='swatch' style='background:{INK[0]}'></span><b>中黑 {INK[0]}</b>（RGB {INK[1]}）<p style='margin:6px 0 0'>{E(INK_NOTE)}</p></div>
<div class='box'><b>B2 这一轮做了什么</b><ul style='margin:6px 0 0'>{''.join(f"<li>{E(x)}</li>" for x in ROUND)}</ul></div>
<h2>四个版本的感觉</h2>
<div class='dirs' style='grid-template-columns:repeat(auto-fit,minmax(260px,1fr))'>{dirs}</div>
<h2>深色面积（灰度 &lt;70 的像素比例）</h2>
<p class='lead'>每张 1920×1080 原图逐像素算：灰度按 0.299R + 0.587G + 0.114B，小于 70 的算深色。数字越小越轻。</p>
{dark_table(dark)}
<div class='box'><b>要你定：选哪个方向</b>
<p style='margin:6px 0'><b>建议</b>：{E(CHOICE['rec'])}</p>
<div class='choice'>{choice}</div>
<p style='margin:10px 0 0'><b>对你的影响</b>：{E(CHOICE['impact'])}</p></div>
<div class='box'><b>怎么验收</b>：先看「开头 3 秒」那一行，把 B 和 B2 放在一起，问自己第一秒想不想看下去、哪个看着不压人；再看「③ 报纸头版」那一行，最左边上一版和最右边 B2 的纸色、红栏标、珊瑚色批注应该是一套。每行下面写了 B2 这一张的入场节奏和停住时的小动作。</div>
<h2>逐个画面对照</h2>
{rows}
<h2>参考研究（上一轮做的，只学方法，不照搬任何频道的外观）</h2>
<p class='lead'>5 个用纸面、手绘、拼贴讲科技和 AI 的频道，每个截 1–2 帧，写下值得学的具体手法和用在了哪里。</p>
{refs}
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
    files = [OUT, *sorted((MEDIA / REL / "ref").glob("*.jpg"))]
    rows_ = [f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(MEDIA)}" for p in files]
    man = ART / "media.sha256"
    keep = [ln for ln in man.read_text().splitlines() if ln and f"{REL}/ref/" not in ln and f"{REL}/对照页.html" not in ln]
    man.write_text("\n".join(keep + rows_) + "\n")
    print(f"对照页 → {OUT}（{OUT.stat().st_size / 1e6:.1f} MB）")
    for still, title in ORDER:
        print(f"  {title}：" + "  ".join(f"{n} {dark[still][c] * 100:.1f}%" for c, n in COLS))


if __name__ == "__main__":
    main()
