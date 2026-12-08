"""第二期样片 P18–P22 手帐质感静帧（Y4a）：按《手帐材质规范》做缺的素材，写进大文件库，改写 journal/media.sha256。

    cd channels/raychui/episodes/02-impeccable/sample-p18-p22/journal
    RAYCHUI_MEDIA_ROOT=… uv run --quiet --with pillow --with numpy python -I scripts/make_assets.py

先在第一期和 v11 的素材里找（胶带、便签纸、星星和圆点贴纸、勾、回形针、咖啡渍、墨点都直接引用，不重做），
这里只做库里没有的：
- 浏览器框里的开场页、AI 功能区（规范 M1：网页一律装进浏览器框），撕边印纸（parts make edge --style torn）
- 软木板（规范 P4，第一期的软木板烤进了别的字，不能复用）、四色图钉（规范 F2）
- 新闻纸报纸底版和第二叠报纸（规范 P5：新闻纸自己撕边，不加相纸白边）、带 TOP STORY 的头条
- 带卷角投影的黄便签纸（规范 S1）、三张手写标签（规范 D4）
- 一眼认得出的咖啡渍（规范 D3、K4：v11 那张是一团糊边圆圈，半压在纸下就看不出是什么）
- 每张大纸一张独立投影图 *-shadow.png（规范 S2，参数同第一期：暖棕 (40,30,20)，最浓 42%，模糊 12，向右下偏 6、10）

画法同本期第 07 步（../../scripts/make07_lib.py）：HTML + 内联 SVG，无头 Chrome 按 2 倍像素截图。
输出：$RAYCHUI_MEDIA_ROOT/episodes/02-impeccable/sample-p18-p22/journal/assets/*.png 和 info.json。
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
JOURNAL = HERE.parent
SAMPLE = JOURNAL.parent
EPISODE = SAMPLE.parent
CHANNEL = EPISODE.parent.parent
sys.path.insert(0, str(EPISODE / "scripts"))
sys.path.insert(0, str(CHANNEL / "parts"))
from make07_lib import EDGE_PAD, MEDIA, SCALE, edge, html_doc, sha256, shoot, work_root  # noqa: E402
from make07_assets import GEN_CSS, ICON, generic_page, svg  # noqa: E402
from paperkit.recipes import _paper_noise_torn, torn_mask  # noqa: E402

REL = "episodes/02-impeccable/sample-p18-p22/journal"
OUT = MEDIA / REL / "assets"
NAVY = "#1B2A4A"
CORAL = "#D97757"

# ---------------------------------------------------------------- 投影（规范 S2）
SHADOW_RGB = (40, 30, 20)
SHADOW_ALPHA = 0.42   # 最浓处不透明度，第一期 *-shadow.png 实测 107/255
SHADOW_BLUR = 12      # 显示像素
SHADOW_PAD = 30       # 投影图比物件四周各大 30 显示像素；摆在物件的 (-24, -20)，即向右下偏 (6, 10)


def shadow_of(img: Image.Image, out: Path) -> dict:
    """物件贴图（2 倍像素，带透明）→ 独立投影图。返回投影图的显示尺寸和摆放偏移。"""
    a = img.split()[-1]
    pad = SHADOW_PAD * SCALE
    big = Image.new("L", (img.width + 2 * pad, img.height + 2 * pad), 0)
    big.paste(a.point(lambda v: round(v * SHADOW_ALPHA)), (pad, pad))
    big = big.filter(ImageFilter.GaussianBlur(SHADOW_BLUR * SCALE / 2))
    sh = Image.new("RGBA", big.size, (*SHADOW_RGB, 0))
    sh.putalpha(big)
    sh.save(out)
    return {"file": out.name, "display": [big.width / SCALE, big.height / SCALE], "offset": [-SHADOW_PAD + 6, -SHADOW_PAD + 10]}


# ---------------------------------------------------------------- 浏览器框（规范 M1）
BROWSER_CSS = """
.bwin{position:absolute;left:0;top:0;border-radius:11px 11px 4px 4px;overflow:hidden;box-shadow:0 0 0 1px rgba(20,24,32,.18)}
.bbar{position:absolute;left:0;right:0;top:0;height:34px;background:linear-gradient(#EEF0F3,#E3E6EA);border-bottom:1px solid #CDD2D9;
 display:flex;align-items:center;padding:0 12px}
.bbar .d{width:11px;height:11px;border-radius:50%;margin-right:7px;box-shadow:inset 0 0 0 .5px rgba(0,0,0,.18)}
.bbar .nav{display:flex;gap:10px;margin:0 10px 0 8px;color:#8A919C}
.bbar .url{flex:1;height:22px;border-radius:11px;background:#fff;border:1px solid #D3D8DE;display:flex;align-items:center;justify-content:center;
 font:500 12px/1 Inter;color:#4B5563;gap:6px;margin:0 60px 0 6px}
.bbar .more{display:flex;gap:3px}.bbar .more i{width:3.5px;height:3.5px;border-radius:50%;background:#9AA1AB;display:block}
"""
LOCK = "<svg width='10' height='12' viewBox='0 0 10 12'><rect x='1' y='5' width='8' height='6.5' rx='1.5' fill='#6B7280'/><path d='M3 5V3.6a2 2 0 0 1 4 0V5' fill='none' stroke='#6B7280' stroke-width='1.4'/></svg>"
CHEV = ("<svg width='9' height='12' viewBox='0 0 9 12'><path d='M7 1 L2 6 L7 11' fill='none' stroke='currentColor' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'/></svg>"
        "<svg width='9' height='12' viewBox='0 0 9 12'><path d='M2 1 L7 6 L2 11' fill='none' stroke='currentColor' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'/></svg>")


def browser(w, h, inner, url="example.com", page_bg="#fff"):
    """浏览器窗口：上面 34 像素的标题栏（红黄绿三点、前进后退、带锁的地址栏），下面是页面"""
    return f"""<div class='bwin' style='width:{w}px;height:{h}px;background:{page_bg}'>
<div class='bbar'><span class='d' style='background:#EC6A5E'></span><span class='d' style='background:#F4BF4F'></span><span class='d' style='background:#61C554'></span>
 <div class='nav'>{CHEV}</div><div class='url'>{LOCK}<span>{url}</span></div><div class='more'><i></i><i></i><i></i></div></div>
<div class='abs' style='left:0;top:34px;width:{w}px;height:{h - 34}px;overflow:hidden'>{inner}</div></div>"""


# 开场页：第 07 步的 A-generic 页面原样（741.4×749），装进浏览器框
A_PAGE_W, A_PAGE_H = 813.4 - 2 * EDGE_PAD, 821.0 - 2 * EDGE_PAD
A_CSS = GEN_CSS + BROWSER_CSS + f".pagebox .root{{width:{A_PAGE_W}px!important;height:{A_PAGE_H}px!important}}"
A_BODY = browser(A_PAGE_W, A_PAGE_H + 34, f"<div class='pagebox' style='position:absolute;inset:0'>{generic_page('Nightwatch')}</div>", page_bg="#0B1022")
# 功能卡在页面里的位置（第 07 步 GEN_CSS：.cards left 26 top 448，每张 220×128，间距 14），加上标题栏 34
A_CARDS = [(26 + 234 * k, 448 + 34, 220, 128) for k in range(3)]

# AI 功能区：浏览器框 770 × (34 + 561)，页面里只有 Features 标题和 Illustration 角标，三张卡、三个标题是单独的层
E_W, E_H = 770, 595
E_BODY = browser(E_W, E_H, f"""<div style='position:absolute;inset:0;background:#F6F7F9'></div>
<div class='abs' style='left:30px;top:6px;height:35px;display:flex;align-items:center;font:800 26px/1 Inter;color:#272B33'>Features</div>
<div class='tag br' style='right:12px;bottom:8px;font-size:10px;padding:3px 6px'>Illustration</div>""", page_bg="#F6F7F9")


def bars(widths, color, h=7, gap=9):
    return "".join(f"<div style='width:{w}px;height:{h}px;border-radius:{h / 2}px;background:{color};margin-top:{gap}px'></div>" for w in widths)


# 三张功能卡：同样本的 E-card，加一层页面里的卡片投影（网页里的东西用网页的投影，不贴胶带）
CARD_PAD = 14
CARD_ICONS = {"bolt": ICON["bolt"], "shield": ICON["shield"], "layers": ICON["layers"]}


def card_body(ic):
    return f"""<div class='abs' style='left:{CARD_PAD + 1}px;top:{CARD_PAD + 1}px;width:198px;height:473px;border:1.5px solid #DDE1E7;border-radius:16px;background:#fff;
 box-shadow:0 1px 2px rgba(16,24,40,.06),0 10px 20px -8px rgba(16,24,40,.18)'></div>
<div class='abs' style='left:{CARD_PAD + 76}px;top:{CARD_PAD + 91}px;width:48px;height:48px;border-radius:13px;background:linear-gradient(135deg,#6366F1,#06B6D4);display:flex;align-items:center;justify-content:center;color:#fff'>
 {svg(26, 26, CARD_ICONS[ic], '0 0 24 24')}</div>
<div class='abs' style='left:{CARD_PAD + 22}px;top:{CARD_PAD + 166}px'>{bars([150, 132, 156, 140, 112, 150, 128, 96], '#DFE2E7', 8, 13)}</div>
<div class='abs' style='left:{CARD_PAD + 20}px;width:160px;top:{CARD_PAD + 401}px;height:44px;border-radius:11px;border:1.5px solid #C7CCF5'></div>"""


# ---------------------------------------------------------------- 报纸（规范 P5 新闻纸）
NEWS_CSS = """
.np{position:absolute;inset:0;background:#EFE9D8}
.np .grain{position:absolute;inset:0;opacity:.55;mix-blend-mode:multiply}
.np .age{position:absolute;inset:0;background:radial-gradient(ellipse 85% 80% at 50% 45%,rgba(255,255,255,0) 55%,rgba(170,140,80,.22) 100%)}
.np .fold{position:absolute;left:0;right:0;height:14px;background:linear-gradient(180deg,rgba(255,255,255,0),rgba(255,255,255,.55) 45%,rgba(120,100,60,.18) 55%,rgba(120,100,60,0))}
"""
GRAIN = ("<svg class='grain' width='100%' height='100%' xmlns='http://www.w3.org/2000/svg'><filter id='g'><feTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='3' seed='{seed}'/>"
         "<feColorMatrix values='0 0 0 0 .45  0 0 0 0 .40  0 0 0 0 .30  0 0 0 .55 0'/></filter><rect width='100%' height='100%' filter='url(#g)'/></svg>")


def news_sheet_body():
    return f"""<div class='np'>{GRAIN.format(seed=4)}<div class='age'></div>
<div class='abs' style='left:20px;right:20px;top:10px;text-align:center;font:400 34px/1 Slab;color:#1A1A1A;letter-spacing:.01em'>DAILY NEWS</div>
<div class='abs' style='left:20px;right:20px;top:51px;border-top:1px solid #1A1A1A'></div>
<div class='abs' style='left:20px;right:20px;top:53px;height:14px;display:flex;align-items:center;gap:12px'>
 <span style='font:700 8.5px/1 Inter;letter-spacing:.12em;color:#5E594E'>ILLUSTRATION</span><span style='flex:1'></span>
 <span style='width:70px;height:4px;border-radius:2px;background:#A9A394'></span><span style='width:46px;height:4px;border-radius:2px;background:#A9A394'></span></div>
<div class='abs' style='left:20px;right:20px;top:68px;border-top:3px double #1A1A1A;height:4px'></div>
<div class='abs' style='left:20px;right:20px;top:276px;border-top:1px solid #8D877A'></div>
<div class='fold' style='top:268px'></div>
</div>"""


def news_back_body():
    cols = "".join(f"<div class='abs' style='left:{20 + 128 * k}px;top:20px;width:116px'><div style='width:{w}px;height:10px;border-radius:2px;background:#8D877A'></div>{bars([116, 110, 116, 96, 116, 108, 116, 90, 116, 112, 104, 116, 98], '#B9B4A8', 5, 8)}</div>"
                   for k, w in enumerate((96, 80, 104)))
    return f"<div class='np'>{GRAIN.format(seed=9)}<div class='age'></div>{cols}<div class='fold' style='top:150px'></div></div>"


TYPHOON = ("<path d='M82 95 m-46 0 a46 46 0 1 1 46 46 M82 95 m-28 0 a28 28 0 1 1 28 28 M82 95 m-11 0 a11 11 0 1 1 11 11' "
           "fill='none' stroke='#3E3B35' stroke-width='5' stroke-linecap='round'/>"
           "<path d='M24 52 q10 -12 22 -6 M128 150 q-8 12 -22 8' fill='none' stroke='#5E594E' stroke-width='3' stroke-linecap='round'/>")
# 头条：TOP STORY 栏标（稿件「The top story is always the biggest」）+ 两行标题 + 正文字块 + 网点配图
HEADLINE_BODY = f"""<div class='abs' style='left:0;top:0;display:flex;align-items:center;gap:6px'>
 <span style='background:#B23A2B;color:#fff;font:800 10px/1 Inter;letter-spacing:.14em;padding:4px 6px 3px'>TOP STORY</span></div>
<div class='abs' style='left:0;top:20px;width:336px;font:800 32px/1.04 Georgia,serif;letter-spacing:-.01em;color:#111'>Typhoon makes landfall tomorrow</div>
<div class='abs' style='left:0;top:98px;width:320px'>{bars([316, 290, 316, 300], '#A9A394', 6, 10)}</div>
<div class='abs' style='left:336px;top:6px;width:164px;height:170px;background:#D6D0C2;
 background-image:radial-gradient(circle,rgba(40,36,30,.32) 1.1px,transparent 1.5px);background-size:5px 5px;border:1px solid #8D877A'>{svg(164, 170, TYPHOON)}</div>
<div class='abs' style='left:336px;top:180px;width:120px;height:5px;border-radius:2.5px;background:#A9A394'></div>"""

# ---------------------------------------------------------------- 软木板（规范 P4）和图钉（规范 F2）
# 返修 1（协调者）：板子改矮到 588，下沿 1018 加投影也不进 AI 功能区那一镜（取景上沿 1050）；便签相应改矮，字号不变
BOARD_W, BOARD_H, FRAME = 290, 588, 12
WOOD = ("background:#9A6A3C;background-image:repeating-linear-gradient(90deg,rgba(255,255,255,.05) 0 2px,rgba(0,0,0,.06) 2px 5px,rgba(255,255,255,0) 5px 9px),"
        "linear-gradient(180deg,#B07C48,#8C5D33)")


def cork(w, h, seed=11) -> Image.Image:
    """软木纹理（2 倍像素）：底色取第一期软木板的平均色 (198,152,102)，两层模糊噪声起伏，再撒深浅颗粒"""
    rng = np.random.default_rng(seed)
    W, H = w * SCALE, h * SCALE
    base = np.zeros((H, W, 3), np.float32) + np.array([196, 150, 100], np.float32)
    for sigma, amp in ((10, 16), (2.5, 14)):
        n = Image.fromarray((rng.random((H, W)) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(sigma))
        n = (np.asarray(n, np.float32) - 127.5) / 40
        base += n[..., None] * amp
    dots = rng.random((H, W))
    base[dots < 0.035] *= 0.62
    base[(dots > 0.035) & (dots < 0.05)] = base[(dots > 0.035) & (dots < 0.05)] * 0.4 + np.array([235, 200, 150]) * 0.6
    return Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6))


PIN_COLORS = {"coral": ("#E58A68", "#B0543A"), "navy": ("#3A4D78", "#152038"), "yellow": ("#F6DE6A", "#C9A51E"), "sage": ("#B9C7A6", "#7D8C6A")}


def pin_body(light, dark):
    """图钉 40×44：针影斜向右下，圆帽带高光"""
    return svg(40, 44, f"""<defs><radialGradient id='h' cx='38%' cy='34%' r='70%'><stop offset='0' stop-color='#fff' stop-opacity='.9'/><stop offset='.25' stop-color='{light}'/><stop offset='1' stop-color='{dark}'/></radialGradient>
<filter id='b'><feGaussianBlur stdDeviation='1.6'/></filter></defs>
<ellipse cx='24' cy='27' rx='11' ry='7' fill='rgba(40,30,20,.38)' filter='url(#b)'/>
<path d='M20 20 L30 34' stroke='rgba(40,30,20,.35)' stroke-width='2.2' stroke-linecap='round' filter='url(#b)'/>
<ellipse cx='18' cy='22' rx='11' ry='9' fill='{dark}'/>
<circle cx='18' cy='18' r='11' fill='url(#h)'/>
<ellipse cx='14.5' cy='13.5' rx='3.6' ry='2.4' fill='#fff' opacity='.75' transform='rotate(-30 14.5 13.5)'/>""")


# ---------------------------------------------------------------- 便签纸（规范 S1 卷角）
NOTE_PAD = 20
NOTE_CSS = """
.note{position:absolute;background:linear-gradient(170deg,#FFF3A6 0%,#FBE88A 55%,#F4DC74 100%);
 box-shadow:0 1px 1.5px rgba(60,40,10,.22),0 6px 10px -4px rgba(60,40,10,.30)}
.note .band{position:absolute;left:0;right:0;top:0;height:22px;background:linear-gradient(180deg,rgba(214,186,70,.38),rgba(214,186,70,0))}
.note .grain{position:absolute;inset:0;opacity:.35;mix-blend-mode:multiply}
.curl{position:absolute;bottom:6px;width:46%;height:18px;background:rgba(60,40,10,.42);filter:blur(5px);z-index:-1}
"""


def note_body(w, h, seed):
    return f"""<div class='curl' style='left:{NOTE_PAD + 8}px;bottom:{NOTE_PAD - 2}px;transform:rotate(-3deg)'></div>
<div class='curl' style='right:{NOTE_PAD + 8}px;bottom:{NOTE_PAD - 2}px;transform:rotate(3deg)'></div>
<div class='note' style='left:{NOTE_PAD}px;top:{NOTE_PAD}px;width:{w}px;height:{h}px'>{GRAIN.format(seed=seed)}<div class='band'></div></div>"""


# ---------------------------------------------------------------- 咖啡渍（规范 D3、K4）
def coffee_body():
    """杯底印：浅色内里 + 深色干边（咖啡环效应），一侧积得更浓，旁边一道没重合的第二圈，右上两滴溅点。
    整体用低频噪声扭一点，边不是正圆。180×180 显示像素，圈的直径约 128"""
    c, r = (86, 92), 64
    circ = 2 * 3.14159 * r
    return svg(180, 180, f"""<defs>
<filter id='w' x='-10%' y='-10%' width='120%' height='120%'><feTurbulence type='fractalNoise' baseFrequency='.03' numOctaves='2' seed='7' result='n'/>
 <feDisplacementMap in='SourceGraphic' in2='n' scale='6'/><feGaussianBlur stdDeviation='.45'/></filter>
<radialGradient id='f' cx='50%' cy='50%' r='50%'><stop offset='0' stop-color='#A86C34' stop-opacity='.07'/><stop offset='.86' stop-color='#9A5F2A' stop-opacity='.13'/>
 <stop offset='1' stop-color='#8A5424' stop-opacity='.22'/></radialGradient></defs>
<g filter='url(#w)'>
 <circle cx='{c[0]}' cy='{c[1]}' r='{r}' fill='url(#f)'/>
 <circle cx='{c[0]}' cy='{c[1]}' r='{r - 4}' fill='none' stroke='#8A5424' stroke-opacity='.16' stroke-width='5'/>
 <circle cx='{c[0]}' cy='{c[1]}' r='{r}' fill='none' stroke='#7A461A' stroke-opacity='.62' stroke-width='4.2'/>
 <circle cx='{c[0]}' cy='{c[1]}' r='{r + 2.2}' fill='none' stroke='#55300F' stroke-opacity='.55' stroke-width='1.4'/>
 <circle cx='{c[0]}' cy='{c[1]}' r='{r}' fill='none' stroke='#5E3612' stroke-opacity='.35' stroke-width='6.5'
  stroke-dasharray='{circ * .3:.1f} {circ * .7:.1f}' stroke-dashoffset='{-circ * .52:.1f}' stroke-linecap='round'/>
 <circle cx='{c[0] + 15}' cy='{c[1] + 11}' r='{r}' fill='none' stroke='#7A461A' stroke-opacity='.3' stroke-width='3'
  stroke-dasharray='{circ * .34:.1f} {circ * .66:.1f}' stroke-dashoffset='{-circ * .02:.1f}' stroke-linecap='round'/>
 <circle cx='156' cy='34' r='5.2' fill='#8A5424' fill-opacity='.32' stroke='#5E3612' stroke-opacity='.55' stroke-width='1.2'/>
 <circle cx='166' cy='22' r='2.6' fill='#8A5424' fill-opacity='.4'/>
</g>""")


# ---------------------------------------------------------------- 手写标签（规范 D4）
TAG_PAD = 14


def label_plain_body():
    """开场页的标签：稿件「about two minutes for the plain page」"""
    return f"""<div class='abs' style='left:{TAG_PAD}px;top:{TAG_PAD}px;width:206px;height:72px;background:#FFFDF8;border:3px solid {CORAL};outline:1.5px solid {CORAL};outline-offset:-8px;
 box-shadow:0 2px 3px rgba(40,30,20,.25),0 8px 14px -6px rgba(40,30,20,.35);display:flex;flex-direction:column;align-items:center;justify-content:center'>
 <div style='font:400 25px/1 Marker;color:{CORAL}'>The plain page</div>
 <div style='font:700 14px/1 Inter;color:{NAVY};margin-top:6px'>about 2 minutes</div></div>"""


def label_typical_body():
    """AI 功能区的标签：稿件「the features section on a typical AI page」"""
    return f"""<div class='abs' style='left:{TAG_PAD}px;top:{TAG_PAD}px;width:196px;height:56px;background:#E8D2B0;
 background-image:radial-gradient(rgba(120,80,40,.12) 1px,transparent 1.4px);background-size:4px 4px;
 box-shadow:0 2px 3px rgba(40,30,20,.25),0 8px 14px -6px rgba(40,30,20,.35);display:flex;align-items:center;justify-content:center;
 clip-path:polygon(0 0,100% 2%,99% 100%,1% 97%)'>
 <div style='font:400 20px/1 Marker;color:{NAVY};letter-spacing:.02em'>TYPICAL AI PAGE</div></div>"""


def label_checks_body():
    """检查清单软木板的标签：稿件「four checks」"""
    return f"""<div class='abs' style='left:{TAG_PAD}px;top:{TAG_PAD}px;width:112px;height:40px;background:#FFFDF8;
 background-image:repeating-linear-gradient(180deg,transparent 0 12px,rgba(120,150,200,.35) 12px 13px);
 box-shadow:0 2px 3px rgba(40,30,20,.25),0 8px 14px -6px rgba(40,30,20,.35);display:flex;align-items:center;justify-content:center'>
 <div style='font:400 19px/1 Marker;color:{NAVY}'>4 CHECKS</div></div>"""


# ---------------------------------------------------------------- 横线索引卡（规范 P2）：原则板上作者名、小字、Contrast 的底纸
CARD_W, CARD_H = 284, 244


def lined_card_body():
    return f"""<div class='abs' style='left:0;top:0;width:{CARD_W}px;height:{CARD_H}px;background:#FFFDF6;
 background-image:linear-gradient(90deg,transparent 30px,rgba(217,119,87,.55) 30px 31.5px,transparent 31.5px),
 repeating-linear-gradient(180deg,transparent 0 33px,rgba(110,140,190,.32) 33px 34.5px);background-position:0 0,0 22px'>{GRAIN.format(seed=31)}</div>"""


# ---------------------------------------------------------------- 出图


def shot(name, w, h, body, css, work, clear=True) -> Path:
    raw = work / "raw" / f"{name}.png"
    shoot(html_doc(w, h, body, css=css, clear=clear), w, h, raw, work / "html")
    return raw


def torn_news(raw: Path, out: Path, seed: int, jag: int = 6) -> dict:
    """新闻纸：在纸本身上撕边（不像相纸那样加一圈白边），纸面再加一层颗粒"""
    im = Image.open(raw).convert("RGBA")
    im = _paper_noise_torn(im, seed=seed, amp=5, scale=SCALE)
    mask, _ = torn_mask(im.width, im.height, seed=seed, jag=jag, scale=SCALE)
    im.putalpha(ImageChops.multiply(im.split()[-1], mask))
    im.save(out)
    return {"file": out.name, "size": list(im.size), "display": [im.width / SCALE, im.height / SCALE]}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    work = work_root() / "yt-ep02-sample-journal"
    info: dict = {"display": "成图像素 ÷ 2 = 显示像素（画布像素）", "files": {}}
    F = info["files"]

    def done(name, rec, shadow=False):
        F[name] = rec
        if shadow:
            F[f"{name}-shadow"] = shadow_of(Image.open(OUT / rec["file"]).convert("RGBA"), OUT / f"{name}-shadow.png")

    # 浏览器框开场页、AI 功能区：撕边印纸（同第一期主页的做法：相纸白边 + 撕口）
    for name, w, h, body, css, seed in (("A-browser", A_PAGE_W, A_PAGE_H + 34, A_BODY, A_CSS, 201), ("E-browser", E_W, E_H, E_BODY, BROWSER_CSS, 266)):
        raw = shot(name, w, h, body, css, work)
        rec = edge(raw, OUT / f"{name}.png", "torn", seed)
        done(name, {"file": f"{name}.png", "size": rec["size"], "window": rec["window"], "content": [w, h],
                    "edge": f"parts make edge --style torn --scale {SCALE} --seed {seed}"}, shadow=True)
    F["A-browser"]["cards"] = A_CARDS
    # 开场页第 1 张功能卡：从 A-browser.png 裁出，和底图逐像素对齐（P22 放大用）
    src = Image.open(OUT / "A-browser.png").convert("RGBA")
    wx, wy = F["A-browser"]["window"]["x"], F["A-browser"]["window"]["y"]
    x, y, w, h = A_CARDS[0]
    box = (wx + (x - 3) * SCALE, wy + (y - 3) * SCALE, wx + (x + w + 3) * SCALE, wy + (y + h + 3) * SCALE)
    card = src.crop(box)
    m = Image.new("L", card.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((3 * SCALE, 3 * SCALE, card.width - 3 * SCALE - 1, card.height - 3 * SCALE - 1), radius=14 * SCALE, fill=255)
    card.putalpha(m)
    card.save(OUT / "A-card1.png")
    F["A-card1"] = {"file": "A-card1.png", "crop_of": "A-browser.png", "crop": list(box), "size": list(card.size)}

    for k, ic in enumerate(("bolt", "shield", "layers"), 1):
        raw = shot(f"E-card{k}", 200 + 2 * CARD_PAD, 475 + 2 * CARD_PAD, card_body(ic), "", work)
        shutil.copyfile(raw, OUT / f"E-card{k}.png")
        F[f"E-card{k}"] = {"file": f"E-card{k}.png", "display": [200 + 2 * CARD_PAD, 475 + 2 * CARD_PAD], "pad": CARD_PAD}

    # 报纸：底版、第二叠、头条
    raw = shot("news-sheet", 540, 420, news_sheet_body(), NEWS_CSS, work, clear=False)
    done("news-sheet", torn_news(raw, OUT / "news-sheet.png", 241), shadow=True)
    raw = shot("news-back", 420, 300, news_back_body(), NEWS_CSS, work, clear=False)
    done("news-back", torn_news(raw, OUT / "news-back.png", 77, jag=5), shadow=True)
    raw = shot("news-headline", 500, 190, HEADLINE_BODY, "", work)
    shutil.copyfile(raw, OUT / "news-headline.png")
    F["news-headline"] = {"file": "news-headline.png", "display": [500, 190]}

    # 软木板：木框 + 软木
    tex = cork(BOARD_W - 2 * FRAME, BOARD_H - 2 * FRAME)
    tex_path = work / "raw" / "cork.png"
    tex.save(tex_path)
    board = f"""<div class='abs' style='left:0;top:0;width:{BOARD_W}px;height:{BOARD_H}px;border-radius:5px;{WOOD};box-shadow:inset 0 0 0 1px rgba(60,35,15,.5)'></div>
<div class='abs' style='left:{FRAME}px;top:{FRAME}px;width:{BOARD_W - 2 * FRAME}px;height:{BOARD_H - 2 * FRAME}px;background:url("file://{tex_path}") 0 0/100% 100%;
 box-shadow:inset 2px 3px 6px rgba(50,30,10,.55),inset -1px -1px 2px rgba(255,230,190,.25)'></div>"""
    raw = shot("cork-board", BOARD_W, BOARD_H, board, "", work)
    shutil.copyfile(raw, OUT / "cork-board.png")
    done("cork-board", {"file": "cork-board.png", "display": [BOARD_W, BOARD_H], "frame": FRAME}, shadow=True)

    raw = shot("card-lined", CARD_W, CARD_H, lined_card_body(), "", work)
    done("card-lined", torn_news(raw, OUT / "card-lined.png", 53, jag=3), shadow=True)

    # 样片 v3 的书封不重画，只补一张投影
    cover = MEDIA / "episodes/02-impeccable/sample-p18-p22/assets/williams-cover.png"
    F["williams-cover"] = {"file": "../../assets/williams-cover.png", "display": [180, 240]}
    F["williams-cover-shadow"] = shadow_of(Image.open(cover).convert("RGBA"), OUT / "williams-cover-shadow.png")

    for c, (light, dark) in PIN_COLORS.items():
        raw = shot(f"pin-{c}", 40, 44, pin_body(light, dark), "", work)
        shutil.copyfile(raw, OUT / f"pin-{c}.png")
        F[f"pin-{c}"] = {"file": f"pin-{c}.png", "display": [40, 44], "head": [18, 18]}

    for n, h in ((1, 136), (2, 116), (3, 136), (4, 136)):  # 两行字的 136、一行字的 116：字从纸上沿 30 起，下面留 14～23
        raw = shot(f"note-{n}", 252 + 2 * NOTE_PAD, h + 2 * NOTE_PAD, note_body(252, h, 20 + n), NOTE_CSS, work)
        shutil.copyfile(raw, OUT / f"note-{n}.png")
        F[f"note-{n}"] = {"file": f"note-{n}.png", "display": [252 + 2 * NOTE_PAD, h + 2 * NOTE_PAD], "pad": NOTE_PAD, "paper": [252, h]}

    raw = shot("coffee-stain", 180, 180, coffee_body(), "", work)
    shutil.copyfile(raw, OUT / "coffee-stain.png")
    F["coffee-stain"] = {"file": "coffee-stain.png", "display": [180, 180], "ring": {"center": [86, 92], "radius": 66}}

    for name, w, h, body in (("label-plain", 206, 72, label_plain_body()), ("label-typical", 196, 56, label_typical_body()),
                             ("label-checks", 112, 40, label_checks_body())):
        raw = shot(name, w + 2 * TAG_PAD, h + 2 * TAG_PAD, body, "", work)
        shutil.copyfile(raw, OUT / f"{name}.png")
        F[name] = {"file": f"{name}.png", "display": [w + 2 * TAG_PAD, h + 2 * TAG_PAD], "pad": TAG_PAD}

    info["files"] = dict(sorted(F.items()))
    (OUT / "info.json").write_text(json.dumps(info, ensure_ascii=False, indent=1) + "\n")
    shutil.rmtree(work, ignore_errors=True)
    lines = [f"{sha256(p)}  {p.relative_to(MEDIA)}" for p in sorted(OUT.iterdir()) if p.is_file()]
    man = JOURNAL / "media.sha256"
    keep = [ln for ln in (man.read_text().splitlines() if man.exists() else []) if f"{REL}/assets/" not in ln]
    man.write_text("\n".join(lines + keep) + "\n")
    print(f"{len(lines)} 个素材，清单写进 {man}")


if __name__ == "__main__":
    main()
