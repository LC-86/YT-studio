"""第二期样片 P18–P22 美术升级（spec-07）：两个方向的素材，写进大文件库 art/assets/，改写 art/media.sha256。

    cd channels/raychui/episodes/02-impeccable/sample-p18-p22/art
    RAYCHUI_MEDIA_ROOT=… uv run --quiet --with pillow --with numpy python -I scripts/make_art.py

两个方向共用一套底图（网页、报纸、AI 功能区都用手帐版 journal/scripts/make_assets.py 的 HTML 原样重出），
出图后按方向改色：
- 方向 A「编辑台」：单色墨印（duotone）。暖黑墨 + 纸白两色，网页原来的紫、青、红、绿都变成深浅不同的墨色；
  强调色（朱红）不进图，只用画布上的手绘笔画。
- 方向 B「复印拼贴」：复印机效果（xerox）。提高反差、压暗中间调、加墨粉颗粒和掉色斑点，纸是复印纸的冷白；
  强调色（荧光黄）也不进图，只用画布上的荧光笔和色块。
另画两套都用的前景物件（铅笔、长尾夹、钢尺、回形针、秒表），每件带一张「离纸更高」的投影（比纸面投影更远、更虚），
物件本身轻微失焦，表示它比纸面更靠近镜头。B 另有黑卡纸、撕边白纸条、黑星贴纸。

画法同手帐版：HTML + 内联 SVG，无头 Chrome 按 2 倍像素截图（../../scripts/make07_lib.py）。
"""

from __future__ import annotations

import importlib.util
import json
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
ART = HERE.parent
SAMPLE = ART.parent
JOURNAL = SAMPLE / "journal"

spec = importlib.util.spec_from_file_location("journal_assets", JOURNAL / "scripts" / "make_assets.py")
jm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(jm)  # 只取它的 HTML 画法和撕边、投影函数，不跑它的 main()

from make07_assets import GEN_CSS, TAG, TAG_TEST, generic_page, svg, tag  # noqa: E402  (jm 已把路径加进 sys.path)
from make07_lib import MEDIA, SCALE, edge, sha256, work_root  # noqa: E402

REL = "episodes/02-impeccable/sample-p18-p22/art"
OUT = MEDIA / REL / "assets"

# ---------------------------------------------------------------- 两种改色
INK_A, PAPER_A = (38, 35, 31), (252, 249, 242)     # 方向 A：暖黑墨、纸白
INK_B, PAPER_B = (20, 19, 18), (242, 240, 234)     # 方向 B：复印墨粉、复印纸


def _lum(im: Image.Image) -> np.ndarray:
    return np.asarray(im.convert("RGB").convert("L"), np.float32) / 255


def _compose(L: np.ndarray, ink, paper, alpha: Image.Image) -> Image.Image:
    ink, paper = np.array(ink, np.float32), np.array(paper, np.float32)
    rgb = ink + (paper - ink) * L[..., None]
    out = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    out.putalpha(alpha)
    return out


def duotone(im: Image.Image) -> Image.Image:
    """单色墨印：先拉开色阶，深色网页的底压到接近墨色（印得实、不发灰），再映射到墨和纸之间"""
    L = _lum(im)
    L = 0.03 + 0.97 * np.clip((L - 0.06) / (0.90 - 0.06), 0, 1) ** 0.95
    return _compose(L, INK_A, PAPER_A, im.split()[-1])


def xerox(im: Image.Image, seed: int) -> Image.Image:
    """复印效果：色阶拉开 → 加颗粒和大块浓淡 → 墨粉点、暗部掉色点 → 平滑阶跃压出复印的硬反差"""
    rng = np.random.default_rng(seed)
    L = _lum(im)
    L = np.clip((L - 0.14) / (0.80 - 0.14), 0, 1) ** 1.1
    h, w = L.shape
    blot = Image.fromarray((rng.random((h // 8 + 1, w // 8 + 1)) * 255).astype(np.uint8)).resize((w, h), Image.BILINEAR)
    blot = (np.asarray(blot.filter(ImageFilter.GaussianBlur(24)), np.float32) / 255 - 0.5) * 0.16
    L = np.clip(L + rng.normal(0, 0.06, L.shape) + blot, 0, 1)
    L = L * L * (3 - 2 * L)
    sp = rng.random(L.shape)
    L[sp < 0.0018] = 0.04
    L[(sp > 0.9975) & (L < 0.35)] = 0.75
    out = _compose(L, INK_B, PAPER_B, im.split()[-1])
    return out.filter(ImageFilter.GaussianBlur(0.55))


# ---------------------------------------------------------------- 投影
FG_RGB, FG_ALPHA, FG_BLUR, FG_PAD, FG_OFF = (40, 30, 20), 0.34, 18, 40, (16, 26)


def fg_shadow(img: Image.Image, out: Path) -> dict:
    """前景物件的投影：比纸面投影（S2：偏 6、10，模糊 12）更远、更虚，看起来离纸更高"""
    a = img.split()[-1]
    pad = FG_PAD * SCALE
    big = Image.new("L", (img.width + 2 * pad, img.height + 2 * pad), 0)
    big.paste(a.point(lambda v: round(v * FG_ALPHA)), (pad, pad))
    big = big.filter(ImageFilter.GaussianBlur(FG_BLUR * SCALE / 2))
    sh = Image.new("RGBA", big.size, (*FG_RGB, 0))
    sh.putalpha(big)
    sh.save(out)
    return {"file": out.name, "display": [big.width / SCALE, big.height / SCALE], "offset": [-FG_PAD + FG_OFF[0], -FG_PAD + FG_OFF[1]]}


# ---------------------------------------------------------------- 底图（两个方向共用的 HTML）
A_PAGE_W, A_PAGE_H = jm.A_PAGE_W, jm.A_PAGE_H        # 741.4 × 749，开场页原尺寸
CROP_H = 606                                         # 裁掉价格区：只留页眉、主标题、手机和三张功能卡（卡底 576），下面 30 放角标
CROP_CSS = jm.A_CSS + ".gen .price{display:none}"


def page_body(name: str, crop: bool) -> str:
    h = CROP_H if crop else A_PAGE_H
    inner = f"<div class='pagebox' style='position:absolute;left:0;top:0;width:{A_PAGE_W}px;height:{A_PAGE_H}px'>{generic_page(name)}</div>"
    if crop:
        inner += f"<div class='abs' style='left:0;top:0;width:{A_PAGE_W}px;height:{h}px'>{tag(TAG_TEST, 'br', dark=True)}</div>"
    return jm.browser(A_PAGE_W, h + 34, inner, page_bg="#0B1022")


# 方向 A 的网页单独加一层：单色墨印把深色网页的暗部压得很近，三张卖点卡、手机的边框和底色只差 10～25 级灰，
# 这里只提亮卡片面板、加深边框，手机边框和屏幕各提一档；网页底色不动（不回到发灰），B 用原网页
A_PAGE_BOOST = """
.gen .card{background:rgba(255,255,255,.10);border:1.5px solid rgba(255,255,255,.36)}
.gen .phone{background:#1E2446;border:2px solid #7A84B8}
.gen .scr{background:linear-gradient(180deg,#262D5A,#161B3E)}
"""


def art_card_body(ic):
    """AI 三卡（美术版）：卡框、标题线、正文线、按钮都加深，单色墨印和复印之后仍看得清（原卡的线是 #DFE2E7，印出来几乎是白的）；
    卡的尺寸、图标、各元素位置和样片同一套，三张一模一样"""
    P = jm.CARD_PAD
    return f"""<div class='abs' style='left:{P + 1}px;top:{P + 1}px;width:198px;height:473px;border:2px solid #A3A9B3;border-radius:16px;background:#fff;
 box-shadow:0 1px 2px rgba(16,24,40,.08),0 10px 20px -8px rgba(16,24,40,.22)'></div>
<div class='abs' style='left:{P + 76}px;top:{P + 91}px;width:48px;height:48px;border-radius:13px;background:linear-gradient(135deg,#6366F1,#06B6D4);display:flex;align-items:center;justify-content:center;color:#fff'>
 {jm.svg(26, 26, jm.CARD_ICONS[ic], '0 0 24 24')}</div>
<div class='abs' style='left:{P + 22}px;top:{P + 166}px'>{jm.bars([150], '#5C626D', 11, 0)}{jm.bars([132, 156, 140, 112, 150, 128], '#8E949E', 8, 14)}</div>
<div class='abs' style='left:{P + 20}px;width:160px;top:{P + 401}px;height:44px;border-radius:11px;border:2px solid #8E949E;box-sizing:border-box;display:flex;align-items:center;justify-content:center'>
 <div style='width:64px;height:8px;border-radius:4px;background:#8E949E'></div></div>"""


# AI 功能区：只留三张卡外面一圈（规范 K5 的「切近」：印纸贴着三张卡裁），卡和标题仍是单独的层
EP_W, EP_TOP, EP_CARDS_Y, EP_H = 720, 34, 50, 34 + 50 + 475 + 32     # 卡在页面里 y 50 起，左右各留 20
EP_CARDS_X = (20, 260, 500)
EP_BODY = jm.browser(EP_W, EP_H, f"""<div style='position:absolute;inset:0;background:#F6F7F9'></div>
<div class='abs' style='left:20px;top:8px;height:34px;display:flex;align-items:center;font:800 26px/1 Inter;color:#272B33'>Features</div>
<div class='tag br' style='right:12px;bottom:7px;font-size:10px;padding:3px 6px'>{TAG}</div>""", page_bg="#F6F7F9")

# 竖版小报：报头 + 日期栏（Illustration）+ 双线；头条层、小新闻层单独出（分镜里各自有动画）
NEWS_W, NEWS_H = 540, 620
HEAD_W, HEAD_H = 500, 392
SMALL_W, SMALL_H = 500, 96


def news_tab_body():
    return f"""<div class='np'>{jm.GRAIN.format(seed=4)}<div class='age'></div>
<div class='abs' style='left:20px;right:20px;top:12px;text-align:center;font:400 46px/1 Slab;color:#1A1A1A;letter-spacing:.01em'>DAILY NEWS</div>
<div class='abs' style='left:20px;right:20px;top:66px;border-top:1px solid #1A1A1A'></div>
<div class='abs' style='left:20px;right:20px;top:68px;height:16px;display:flex;align-items:center;gap:12px'>
 <span style='font:700 9.5px/1 Inter;letter-spacing:.12em;color:#5E594E'>ILLUSTRATION</span><span style='flex:1'></span>
 <span style='width:70px;height:4px;border-radius:2px;background:#A9A394'></span><span style='width:46px;height:4px;border-radius:2px;background:#A9A394'></span></div>
<div class='abs' style='left:20px;right:20px;top:86px;border-top:3px double #1A1A1A;height:4px'></div>
<div class='abs' style='left:20px;right:20px;top:504px;border-top:1px solid #8D877A'></div>
<div class='fold' style='top:300px'></div>
</div>"""


def news_head_body():
    """头条：两行大标题 + 正文字块 + 网点配图（台风）。TOP STORY 栏标不进图，画在画布上（它用各方向的强调色）"""
    return f"""<div class='abs' style='left:0;top:26px;width:{HEAD_W}px;font:800 64px/1.0 Georgia,serif;letter-spacing:-.015em;color:#111'>Typhoon makes landfall tomorrow</div>
<div class='abs' style='left:0;top:234px;width:236px'>{jm.bars([236, 220, 236, 200, 230, 214, 180], '#A9A394', 6, 10)}</div>
<div class='abs' style='left:256px;top:236px;width:244px;height:150px;background:#D6D0C2;
 background-image:radial-gradient(circle,rgba(40,36,30,.32) 1.1px,transparent 1.5px);background-size:5px 5px;border:1px solid #8D877A;overflow:hidden'>
 <div style='position:absolute;left:40px;top:-8px'>{svg(164, 170, jm.TYPHOON)}</div></div>"""


def news_small_body():
    cols = "".join(f"<div class='abs' style='left:{172 * k}px;top:0;width:156px'><div style='width:{w}px;height:10px;border-radius:2px;background:#5E594E'></div>"
                   f"{jm.bars([156, 148, 156, 132, 150, 120], '#A9A394', 5, 8)}</div>" for k, w in enumerate((120, 96, 132)))
    return cols


def news_back_body():
    cols = "".join(f"<div class='abs' style='left:{20 + 150 * k}px;top:24px;width:136px'><div style='width:{w}px;height:10px;border-radius:2px;background:#8D877A'></div>"
                   f"{jm.bars([136, 128, 136, 112, 136, 120, 136, 104, 136, 126, 118, 136, 110, 136, 124, 136, 98, 130, 136, 116, 136, 108], '#B9B4A8', 5, 8)}</div>"
                   for k, w in enumerate((96, 80, 104)))
    return f"<div class='np'>{jm.GRAIN.format(seed=9)}<div class='age'></div>{cols}<div class='fold' style='top:260px'></div></div>"


# ---------------------------------------------------------------- 纸（A：白索引卡；B：撕边复印纸条、黑卡纸）
def index_card_body(w, h, seed):
    return f"""<div class='abs' style='left:0;top:0;width:{w}px;height:{h}px;background:#FFFEFA;
 background-image:repeating-linear-gradient(180deg,transparent 0 31px,rgba(120,112,100,.20) 31px 32.5px);background-position:0 18px'>{jm.GRAIN.format(seed=seed)}</div>"""


def plain_paper_body(w, h, seed, color="#F6F4EE"):
    return f"<div class='abs' style='left:0;top:0;width:{w}px;height:{h}px;background:{color}'>{jm.GRAIN.format(seed=seed)}</div>"


BLACK_CSS = ".blk{position:absolute;inset:0;background:#1E1C1A}.blk .grain{position:absolute;inset:0;opacity:.5;mix-blend-mode:screen}"
BLACK_GRAIN = ("<svg class='grain' width='100%' height='100%' xmlns='http://www.w3.org/2000/svg'><filter id='g'><feTurbulence type='fractalNoise' baseFrequency='.75' numOctaves='3' seed='{seed}'/>"
               "<feColorMatrix values='0 0 0 0 .55  0 0 0 0 .52  0 0 0 0 .48  0 0 0 .22 0'/></filter><rect width='100%' height='100%' filter='url(#g)'/></svg>")


# ---------------------------------------------------------------- 前景物件（SVG）
def pencil_svg():
    """黑色六棱铅笔 560×44：亚光黑杆、两道棱光、原木削口（波浪边）、石墨尖"""
    return svg(560, 44, """<defs>
<linearGradient id='b' x1='0' y1='0' x2='0' y2='1'><stop offset='0' stop-color='#4A4743'/><stop offset='.18' stop-color='#2A2826'/><stop offset='.5' stop-color='#1C1B19'/>
 <stop offset='.52' stop-color='#34312E'/><stop offset='.82' stop-color='#151413'/><stop offset='1' stop-color='#0C0B0A'/></linearGradient>
<linearGradient id='w' x1='0' y1='0' x2='0' y2='1'><stop offset='0' stop-color='#F0DDB8'/><stop offset='.5' stop-color='#DDBF8E'/><stop offset='1' stop-color='#B8945F'/></linearGradient>
<linearGradient id='e' x1='0' y1='0' x2='1' y2='0'><stop offset='0' stop-color='#9C9A96'/><stop offset='.5' stop-color='#D8D6D2'/><stop offset='1' stop-color='#8E8C88'/></linearGradient></defs>
<rect x='4' y='8' width='34' height='28' rx='3' fill='url(#e)'/>
<path d='M10 8 V36 M18 8 V36 M26 8 V36' stroke='#77746F' stroke-width='1.2'/>
<rect x='36' y='8' width='424' height='28' fill='url(#b)'/>
<path d='M36 17 H460 M36 27 H460' stroke='rgba(255,255,255,.10)' stroke-width='1.4'/>
<path d='M460 8 C466 10 462 14 468 16 C462 19 468 22 462 24 C468 27 462 31 466 36 L460 36 Z' fill='#1C1B19'/>
<path d='M460 8 L540 20.4 L540 23.6 L460 36 C466 31 462 27 468 24 C462 22 468 19 462 16 C468 14 462 10 466 8 Z' fill='url(#w)'/>
<path d='M520 17.3 L556 21.6 Q558 22 556 22.4 L520 26.7 Z' fill='#2E2D2B'/>
<path d='M524 19.5 L552 21.8' stroke='rgba(255,255,255,.35)' stroke-width='.8'/>""")


def clip_svg():
    """长尾夹 132×120（正面）：黑色夹身上窄下宽、两根银色把手向上翻"""
    return svg(132, 120, """<defs><linearGradient id='k' x1='0' y1='0' x2='0' y2='1'><stop offset='0' stop-color='#3A3836'/><stop offset='.4' stop-color='#1A1918'/><stop offset='1' stop-color='#0E0D0C'/></linearGradient>
<linearGradient id='m' x1='0' y1='0' x2='1' y2='0'><stop offset='0' stop-color='#8F959B'/><stop offset='.5' stop-color='#E9ECEF'/><stop offset='1' stop-color='#8A9096'/></linearGradient></defs>
<path d='M38 64 L30 8 Q30 4 34 4 L48 4' fill='none' stroke='url(#m)' stroke-width='5' stroke-linecap='round'/>
<path d='M94 64 L102 8 Q102 4 98 4 L84 4' fill='none' stroke='url(#m)' stroke-width='5' stroke-linecap='round'/>
<path d='M48 4 L84 4' stroke='url(#m)' stroke-width='5' stroke-linecap='round'/>
<path d='M26 56 L106 56 L120 112 Q121 116 116 116 L16 116 Q11 116 12 112 Z' fill='url(#k)'/>
<path d='M28 62 L104 62' stroke='rgba(255,255,255,.18)' stroke-width='2'/>
<path d='M20 108 L112 108' stroke='rgba(255,255,255,.08)' stroke-width='2'/>
<ellipse cx='38' cy='62' rx='6' ry='3.5' fill='#C9CDD1'/><ellipse cx='94' cy='62' rx='6' ry='3.5' fill='#C9CDD1'/>""")


def ruler_svg():
    """钢尺 980×64：磨砂钢面，上沿刻度（每 8 像素一格，每 5 格中刻、每 10 格长刻），不印数字和单位"""
    ticks = "".join(f"M{20 + 8 * i} 4 V{4 + (24 if i % 10 == 0 else 15 if i % 5 == 0 else 9)} " for i in range(118))
    return svg(980, 64, f"""<defs><linearGradient id='s' x1='0' y1='0' x2='0' y2='1'><stop offset='0' stop-color='#E6E8EA'/><stop offset='.45' stop-color='#C9CDD1'/>
<stop offset='.55' stop-color='#BABFC4'/><stop offset='1' stop-color='#9DA3A9'/></linearGradient>
<filter id='n'><feTurbulence type='fractalNoise' baseFrequency='.9 .02' numOctaves='2' seed='3'/><feColorMatrix values='0 0 0 0 .5 0 0 0 0 .5 0 0 0 0 .5 0 0 0 .18 0'/></filter></defs>
<rect x='0' y='2' width='980' height='60' rx='4' fill='url(#s)'/>
<rect x='0' y='2' width='980' height='60' rx='4' filter='url(#n)'/>
<rect x='0.5' y='2.5' width='979' height='59' rx='4' fill='none' stroke='#7F858B' stroke-width='1'/>
<path d='{ticks}' stroke='#3B3F44' stroke-width='1.4'/>
<circle cx='956' cy='42' r='7' fill='#F4F1EA' stroke='#7F858B' stroke-width='1.2'/>""")


def paperclip_svg():
    """回形针 46×132：银色钢丝，一道高光"""
    d = "M30 22 V104 Q30 124 18 124 Q6 124 6 104 V28 Q6 8 23 8 Q40 8 40 28 V96 Q40 108 30 108"
    return svg(46, 132, f"""<defs><linearGradient id='m' x1='0' y1='0' x2='1' y2='0'><stop offset='0' stop-color='#7E848A'/><stop offset='.5' stop-color='#E3E6E9'/><stop offset='1' stop-color='#80868C'/></linearGradient></defs>
<path d='{d}' fill='none' stroke='#6A7076' stroke-width='5.2' stroke-linecap='round'/>
<path d='{d}' fill='none' stroke='url(#m)' stroke-width='3.6' stroke-linecap='round'/>""")


def stopwatch_svg():
    """机械秒表 300×350：钢壳、顶上按钮和挂环、白表盘墨色刻度，指针停在快一圈的位置（不写数字）"""
    import math
    ticks = []
    for i in range(60):
        a = math.radians(i * 6)
        r1, r2 = (102, 84) if i % 5 == 0 else (102, 93)
        ticks.append(f"M{150 + r1 * math.sin(a):.1f} {200 - r1 * math.cos(a):.1f} L{150 + r2 * math.sin(a):.1f} {200 - r2 * math.cos(a):.1f}")
    a = math.radians(-24)
    hand = f"M{150 - 22 * math.sin(a):.1f} {200 + 22 * math.cos(a):.1f} L{150 + 92 * math.sin(a):.1f} {200 - 92 * math.cos(a):.1f}"
    return svg(300, 350, f"""<defs><radialGradient id='c' cx='40%' cy='35%' r='70%'><stop offset='0' stop-color='#F2F4F6'/><stop offset='.55' stop-color='#BFC4C9'/><stop offset='1' stop-color='#7D838A'/></radialGradient>
<linearGradient id='m' x1='0' y1='0' x2='1' y2='0'><stop offset='0' stop-color='#8A9096'/><stop offset='.5' stop-color='#EEF0F2'/><stop offset='1' stop-color='#858B91'/></linearGradient>
<radialGradient id='f' cx='50%' cy='45%' r='60%'><stop offset='0' stop-color='#FFFEFB'/><stop offset='1' stop-color='#ECE8E0'/></radialGradient></defs>
<circle cx='150' cy='22' r='16' fill='none' stroke='url(#m)' stroke-width='7'/>
<rect x='132' y='34' width='36' height='30' rx='5' fill='url(#m)' stroke='#6E747A' stroke-width='1.2'/>
<rect x='138' y='58' width='24' height='18' fill='#9AA0A6'/>
<g transform='rotate(38 150 200)'><rect x='140' y='52' width='20' height='26' rx='4' fill='url(#m)' stroke='#6E747A' stroke-width='1.2'/></g>
<circle cx='150' cy='200' r='132' fill='url(#c)' stroke='#62686E' stroke-width='2'/>
<circle cx='150' cy='200' r='112' fill='url(#f)' stroke='#8C9298' stroke-width='3'/>
<path d='{" ".join(ticks)}' stroke='#26231F' stroke-width='3' stroke-linecap='round'/>
<circle cx='150' cy='150' r='22' fill='none' stroke='#5C574F' stroke-width='1.6'/>
<path d='{hand}' stroke='#1E1C19' stroke-width='4' stroke-linecap='round'/>
<circle cx='150' cy='200' r='8' fill='#1E1C19'/><circle cx='150' cy='200' r='3' fill='#BFC4C9'/>
<ellipse cx='108' cy='138' rx='40' ry='16' fill='#fff' opacity='.35' transform='rotate(-30 108 138)'/>""")


def star_sticker_svg():
    """黑星贴纸 76×76：黑星 + 一圈白色模切边 + 很薄的影"""
    import math
    pts = []
    for i in range(10):
        r = 30 if i % 2 == 0 else 13
        a = math.radians(-90 + 36 * i)
        pts.append(f"{38 + r * math.cos(a):.1f},{39 + r * math.sin(a):.1f}")
    p = " ".join(pts)
    return svg(76, 76, f"""<filter id='s'><feGaussianBlur stdDeviation='1.2'/></filter>
<polygon points='{p}' fill='rgba(40,30,20,.35)' stroke='rgba(40,30,20,.35)' stroke-width='12' stroke-linejoin='round' transform='translate(1 2)' filter='url(#s)'/>
<polygon points='{p}' fill='#FFFFFF' stroke='#FFFFFF' stroke-width='11' stroke-linejoin='round'/>
<polygon points='{p}' fill='#1A1918' stroke='#1A1918' stroke-width='2' stroke-linejoin='round'/>""")


# ---------------------------------------------------------------- 出图
def main():
    OUT.mkdir(parents=True, exist_ok=True)
    work = work_root() / "yt-ep02-sample-art"
    shutil.rmtree(work, ignore_errors=True)
    info: dict = {"display": "成图像素 ÷ 2 = 显示像素（画布像素）", "files": {}}
    F = info["files"]

    def save(name, im: Image.Image, shadow=None, **rec):
        im.save(OUT / f"{name}.png")
        F[name] = {"file": f"{name}.png", "size": list(im.size), "display": [im.width / SCALE, im.height / SCALE], **rec}
        if shadow == "paper":
            F[f"{name}-shadow"] = jm.shadow_of(im, OUT / f"{name}-shadow.png")
        elif shadow == "fg":
            F[f"{name}-shadow"] = fg_shadow(im, OUT / f"{name}-shadow.png")

    def both(name, im: Image.Image, seed: int, shadow="paper", **rec):
        """同一张底图出两个方向：A 单色墨印、B 复印"""
        save(f"a-{name}", duotone(im), shadow, **rec)
        save(f"b-{name}", xerox(im, seed), shadow, **rec)

    def pages(name, w, h, body, css, seed, xseed, **extra):
        """网页印样：A 用加了 A_PAGE_BOOST 的网页做单色墨印，B 用原网页做复印；撕边同一个种子，形状一样"""
        im_a, rec = torn(f"{name}-a", w, h, body, css + A_PAGE_BOOST, seed)
        im_b, _ = torn(name, w, h, body, css, seed)
        rec.update(extra)
        save(f"a-{name}", duotone(im_a), "paper", **rec)
        save(f"b-{name}", xerox(im_b, xseed), "paper", **rec)
        return rec

    def torn(name, w, h, body, css, seed, clear=False):
        raw = jm.shot(name, w, h, body, css, work, clear=clear)
        (work / "torn").mkdir(parents=True, exist_ok=True)
        rec = edge(raw, work / "torn" / f"{name}.png", "torn", seed)
        return Image.open(work / "torn" / f"{name}.png").convert("RGBA"), {"window": rec["window"], "content": [w, h]}

    # 网页：开场页裁切版（01、P22 用）、整页三个名字（开头 3 秒用）
    rec = pages("page-crop", A_PAGE_W, CROP_H + 34, page_body("Nightwatch", True), CROP_CSS, 201, 11, cards=jm.A_CARDS)
    # 第 1 张功能卡：从裁切版里按圆角裁出，和底图逐像素对齐（P22 放大用，同手帐版 A-card1）
    wx, wy = rec["window"]["x"], rec["window"]["y"]
    x, y, w, h = jm.A_CARDS[0]
    box = (wx + (x - 3) * SCALE, wy + (y - 3) * SCALE, wx + (x + w + 3) * SCALE, wy + (y + h + 3) * SCALE)
    for d in ("a", "b"):
        src = Image.open(OUT / f"{d}-page-crop.png").convert("RGBA")
        card = src.crop(box)
        m = Image.new("L", card.size, 0)
        ImageDraw.Draw(m).rounded_rectangle((3 * SCALE, 3 * SCALE, card.width - 3 * SCALE - 1, card.height - 3 * SCALE - 1), radius=14 * SCALE, fill=255)
        card.putalpha(m)
        save(f"{d}-page-card1", card, crop_of=f"{d}-page-crop.png", crop=list(box))
    for k, name in enumerate(("Nightwatch", "PingPal", "Nightowl")):
        pages(f"page-{name.lower()}", A_PAGE_W, A_PAGE_H + 34, page_body(name, False), jm.A_CSS, 201 + k, 12 + k)

    # AI 功能区印纸（贴着三张卡裁）和三张卡
    raw = jm.shot("eprint", EP_W, EP_H, EP_BODY, jm.BROWSER_CSS, work)
    t = jm.torn_news(raw, work / "eprint.png", 266, jag=4)   # 直接在纸上撕边，不加相纸白边（白边会把卡挤小）
    im, rec = Image.open(work / t["file"]).convert("RGBA"), {"content": [EP_W, EP_H]}
    rec.update({"cards_x": list(EP_CARDS_X), "cards_y": EP_TOP + EP_CARDS_Y})
    both("eprint", im, 21, **rec)
    for k, ic in enumerate(("bolt", "shield", "layers"), 1):
        raw = jm.shot(f"ecard{k}", 200 + 2 * jm.CARD_PAD, 475 + 2 * jm.CARD_PAD, art_card_body(ic), "", work)
        both(f"ecard{k}", Image.open(raw).convert("RGBA"), 30 + k, shadow=None, pad=jm.CARD_PAD)

    # 竖版小报：底版、第二叠、头条、小新闻
    raw = jm.shot("news-tab", NEWS_W, NEWS_H, news_tab_body(), jm.NEWS_CSS, work, clear=False)
    t = jm.torn_news(raw, work / "news-tab.png", 241)
    both("news-tab", Image.open(work / t["file"]).convert("RGBA"), 41)
    raw = jm.shot("news-tab-back", 480, 560, news_back_body(), jm.NEWS_CSS, work, clear=False)
    t = jm.torn_news(raw, work / "news-tab-back.png", 77, jag=5)
    both("news-tab-back", Image.open(work / t["file"]).convert("RGBA"), 42)
    raw = jm.shot("news-head", HEAD_W, HEAD_H, news_head_body(), "", work, clear=True)
    both("news-head", Image.open(raw).convert("RGBA"), 43, shadow=None)
    raw = jm.shot("news-small", SMALL_W, SMALL_H, news_small_body(), "", work, clear=True)
    both("news-small", Image.open(raw).convert("RGBA"), 44, shadow=None)

    # A：白索引卡（清单四张、开头的需求卡）
    for name, w, h, seed in (("a-card", 252, 116, 61), ("a-card-brief", 420, 196, 62)):
        raw = jm.shot(name, w, h, index_card_body(w, h, seed), "", work)
        save(name, Image.open(raw).convert("RGBA"), "paper")

    # B：撕边复印纸条（清单四张、关键词条、开头的需求条）和黑卡纸
    for name, w, h, seed in (("b-strip", 270, 112, 71), ("b-strip-wide", 640, 100, 72), ("b-strip-brief", 440, 200, 73), ("b-strip-key", 560, 150, 74)):
        raw = jm.shot(name, w, h, plain_paper_body(w, h, seed), "", work)
        t = jm.torn_news(raw, work / f"{name}.png", seed, jag=4)
        save(name, Image.open(work / t["file"]).convert("RGBA"), "paper")
    for name, w, h, seed in (("b-black-page", 780, 640, 81), ("b-black-list", 330, 640, 82), ("b-black-news", 600, 690, 83),
                             ("b-black-eprint", 760, 640, 84), ("b-black-open", 980, 820, 85)):
        raw = jm.shot(name, w, h, f"<div class='blk'>{BLACK_GRAIN.format(seed=seed)}</div>", BLACK_CSS, work, clear=False)
        t = jm.torn_news(raw, work / f"{name}.png", seed, jag=7)
        save(name, Image.open(work / t["file"]).convert("RGBA"), "paper")
    raw = jm.shot("b-star", 76, 76, star_sticker_svg(), "", work, clear=True)
    save("b-star", Image.open(raw).convert("RGBA"))

    # 前景物件：轻微失焦（比纸面更靠近镜头），配「离纸更高」的投影
    for name, w, h, body, blur in (("fg-pencil", 560, 44, pencil_svg(), 1.4), ("fg-clip", 132, 120, clip_svg(), 1.0), ("fg-ruler", 980, 64, ruler_svg(), 1.2),
                                   ("fg-paperclip", 46, 132, paperclip_svg(), 0.8), ("fg-stopwatch", 300, 350, stopwatch_svg(), 1.6)):
        raw = jm.shot(name, w, h, body, "", work, clear=True)
        im = Image.open(raw).convert("RGBA").filter(ImageFilter.GaussianBlur(blur))
        save(name, im, "fg", blur=blur)

    info["files"] = dict(sorted(F.items()))
    (OUT / "info.json").write_text(json.dumps(info, ensure_ascii=False, indent=1) + "\n")
    shutil.rmtree(work, ignore_errors=True)
    lines = [f"{sha256(p)}  {p.relative_to(MEDIA)}" for p in sorted(OUT.iterdir()) if p.is_file()]
    man = ART / "media.sha256"
    keep = [ln for ln in (man.read_text().splitlines() if man.exists() else []) if f"{REL}/assets/" not in ln]
    man.write_text("\n".join(lines + keep) + "\n")
    print(f"{len(lines)} 个素材，清单写进 {man}")


if __name__ == "__main__":
    main()
