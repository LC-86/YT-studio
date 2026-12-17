"""本期全部 HTML 素材的登记（尺寸为画布单位，渲染 2x）。"""
from __future__ import annotations

from pathlib import Path

import html_kit as hk
import machine_kit as mk
from machine_kit import (CREAM, GREEN, KRAFT, MINT, NOISE, RED, WARM, board, bulb, ink, poly, rough, scene3d, screw, svg, tape)

A: dict[str, dict] = {}
OUT: Path = None
PREFIX = ""

OPENAI = ("M22.2819 9.8211a5.9847 5.9847 0 0 0-.5157-4.9108 6.0462 6.0462 0 0 0-6.5098-2.9A6.0651 6.0651 0 0 0 4.9807 4.1818a5.9847 5.9847 0 0 0-3.9977 2.9 6.0462 6.0462 0 0 0 .7427 7.0966 5.98 5.98 0 0 0 .511 4.9107 6.051 6.051 0 0 0 6.5146 2.9001A5.9847 5.9847 0 0 0 13.2599 24a6.0557 6.0557 0 0 0 5.7718-4.2058 5.9894 5.9894 0 0 0 3.9977-2.9001 6.0557 6.0557 0 0 0-.7475-7.0729z"
          "m-9.022 12.6081a4.4755 4.4755 0 0 1-2.8764-1.0408l.1419-.0804 4.7783-2.7582a.7948.7948 0 0 0 .3927-.6813v-6.7369l2.02 1.1686a.071.071 0 0 1 .038.052v5.5826a4.504 4.504 0 0 1-4.4945 4.4944z"
          "m-9.6607-4.1254a4.4708 4.4708 0 0 1-.5346-3.0137l.142.0852 4.783 2.7582a.7712.7712 0 0 0 .7806 0l5.8428-3.3685v2.3324a.0804.0804 0 0 1-.0332.0615L9.74 19.9502a4.4992 4.4992 0 0 1-6.1408-1.6464z"
          "M2.3408 7.8956a4.485 4.485 0 0 1 2.3655-1.9728V11.6a.7664.7664 0 0 0 .3879.6765l5.8144 3.3543-2.0201 1.1685a.0757.0757 0 0 1-.071 0l-4.8303-2.7865A4.504 4.504 0 0 1 2.3408 7.872z"
          "m16.5963 3.8558L13.1038 8.364 15.1192 7.2a.0757.0757 0 0 1 .071 0l4.8303 2.7913a4.4944 4.4944 0 0 1-.6765 8.1042v-5.6772a.79.79 0 0 0-.407-.667z"
          "m2.0107-3.0231l-.142-.0852-4.7735-2.7818a.7759.7759 0 0 0-.7854 0L9.409 9.2297V6.8974a.0662.0662 0 0 1 .0284-.0615l4.8303-2.7866a4.4992 4.4992 0 0 1 6.6802 4.66z"
          "M8.3065 12.863l-2.02-1.1638a.0804.0804 0 0 1-.038-.0567V6.0742a4.4992 4.4992 0 0 1 7.3757-3.4537l-.142.0805L8.704 5.459a.7948.7948 0 0 0-.3927.6813z"
          "m1.0976-2.3654l2.602-1.4998 2.6069 1.4998v2.9994l-2.5974 1.4997-2.6067-1.4997z")


def add(name, w, h, body, css="", frames=1, script="", pad=0):
    a = hk.job(name, w, h, NOISE + body if "#nz" in body else body, OUT, css=css, frames=frames, script=script)
    a.update(name=name, pad=pad, src=f"{PREFIX}{name}" + ("/f-%03d.png" if frames > 1 else ".png"), frames=frames)
    A[name] = a
    return a


def icon_html(s, x=0, y=0):
    """OpenAI 官方六瓣花，白底圆角图标。"""
    return (f"<div class='a' style='left:{x}px;top:{y}px;width:{s}px;height:{s}px;border-radius:{s * .24:.0f}px;background:#fff;border:1px solid #ddd6c9;"
            f"box-shadow:2px 4px 8px rgba(40,30,20,.28)'><svg viewBox='0 0 24 24' style='position:absolute;left:{s * .15:.1f}px;top:{s * .15:.1f}px;width:{s * .7:.1f}px;height:{s * .7:.1f}px'>"
            f"<path d='{OPENAI}' fill='#111'/></svg></div>")


def sheet_html(k=1.0, mine=None, ticked=False):
    """考卷正面（270×230 × k）。左边是我的渲染，右边是目标图。"""
    w, h = 270 * k, 230 * k
    target = scene3d(int(118 * k), int(118 * k), 1.0, line=1.6 * k ** .5)
    f = lambda v: f"{v * k:.1f}px"
    pic = lambda x, inner, lab, col: (
        f"<div class='a' style='left:{f(x)};top:{f(48)};width:{f(118)};height:{f(118)};border:{2.5 * k ** .5:.1f}px solid {WARM};overflow:hidden;background:#eef2ec'>{inner}</div>"
        f"<div class='kalam a' style='left:{f(x)};top:{f(168)};width:{f(118)};text-align:center;font-size:{f(19)};color:{col}'>{lab}</div>")
    tick = svg(w, h, ink([(188 * k, 209 * k), (199 * k, 220 * k), (224 * k, 197 * k)], seed=8, w=(6 * k, 8 * k), closed=False, color=GREEN)) if ticked else ""
    return (f"<div class='a' style='left:0;top:0;width:{w}px;height:{h}px;filter:drop-shadow(4px 7px 5px rgba(40,28,14,.3))'>"
            f"<div class='a' style='inset:0;clip-path:{poly(rough(w, h, 21, 1.8 * k, 40 * k))};background:linear-gradient(175deg,#fffefa,#f6f0e2)'>"
            f"<div class='a' style='left:0;right:0;top:{f(40)};height:1px;background:#d98b7c'></div></div></div>"
            f"<div class='marker a' style='left:{f(14)};top:{f(8)};font-size:{f(23)};color:{WARM}'>PRACTICE SHEET</div>"
            + pic(13, mine or "", "MY RENDER", RED) + pic(139, target, "TARGET", "#4f473c")
            + svg(w, h, ink([(0, 0), (w, 0), (w, h), (0, h)], seed=33, w=(2.4 * k, 3.6 * k), amp=1)) + tick
            + f"<div class='ui a' style='left:{f(14)};top:{f(208)};font-size:{f(9.5)};letter-spacing:.12em;font-weight:600;color:#9a8f7e'>ILLUSTRATION</div>")


CODE = [("box(<b>2</b>, <b>1.1</b>)", 0), ("roof(<u>'red'</u>)", 1), ("render()", 2)]      # 只留三行关键的，手机上也读得出
CODE_CSS = ".c i{color:#c792ea;font-style:normal}.c b{color:#f78c6c;font-weight:500}.c u{color:#c3e88d;text-decoration:none}"


def editor_html(w, h, title="scene.js"):
    dots = "".join(f"<div class='a' style='left:{13 + i * 19}px;top:11px;width:12px;height:12px;border-radius:50%;background:{c}'></div>" for i, c in enumerate(("#ff5f57", "#febc2e", "#28c840")))
    nums = "".join(f"<div class='mono a' style='left:12px;top:{66 + i * 70}px;font-size:26px;color:#5a637d'>{i + 1}</div>" for i in range(3))
    return (f"<div class='a' style='left:0;top:0;width:{w}px;height:{h}px;border-radius:9px;background:#171b2a;overflow:hidden;box-shadow:inset 0 0 0 1px rgba(255,255,255,.08)'>"
            f"<div class='a' style='left:0;right:0;top:0;height:34px;background:#262c40'>{dots}<div class='ui a' style='left:0;right:0;top:9px;text-align:center;font-size:13px;color:#aab2c8'>{title}</div></div>{nums}</div>")


PX, PL = 23, 450          # 第三关木条：左边留白、长度


def build(out: Path, prefix: str, flip: list):
    global OUT, PREFIX
    OUT, PREFIX = out, prefix
    # ---- 机器：机身（含右侧厚度、竖槽、底座、出卷口），坐标原点 = 世界 (740, 10)
    W, H = 590, 712
    side = (f"<div class='a' style='left:494px;top:104px;width:62px;height:560px;clip-path:polygon(0 0,100% 22px,100% 548px,0 100%);"
            f"background:linear-gradient(90deg,rgba(60,35,12,.5),rgba(60,35,12,.12)),repeating-linear-gradient(180deg,#a57a49 0 4px,#c99e69 4px 10px);filter:drop-shadow(8px 12px 10px rgba(40,28,14,.35))'></div>"
            + svg(W, H, ink([(496, 104), (556, 126), (556, 652), (496, 666)], seed=5, w=(5, 8), closed=False)))
    body = board(20, 90, 480, 580, KRAFT, seed=11, edge=8)
    channel = (f"<div class='a' style='left:106px;top:200px;width:308px;height:440px;background:linear-gradient(90deg,#5d4022,#8b6438 12%,#7a5630 50%,#8b6438 88%,#543a1e);"
               f"box-shadow:inset 0 16px 22px rgba(20,10,0,.55),inset 10px 0 12px rgba(20,10,0,.35)'></div>"
               f"<div class='a' style='left:106px;top:200px;width:308px;height:440px;background:repeating-linear-gradient(180deg,rgba(255,235,200,.07) 0 2px,transparent 2px 22px)'></div>"
               + svg(W, H, ink([(106, 200), (106, 640), (414, 640), (414, 200)], seed=9, w=(5, 7), closed=False)))
    base = (board(4, 632, 516, 56, ("#c39a66", "#a67a48"), seed=14, edge=9)
            + f"<div class='a' style='left:112px;top:650px;width:296px;height:15px;border-radius:8px;background:#2c1d0e;box-shadow:inset 0 5px 6px #000'></div>"
            + f"<div class='ui a' style='left:24px;top:671px;font-size:10px;font-weight:700;letter-spacing:.16em;color:#5d4022'>ILLUSTRATION</div>")
    slot = (f"<div class='a' style='left:6px;top:232px;width:26px;height:256px;border-radius:6px;background:linear-gradient(90deg,#8a5f33,#3a2510)'></div>"
            + svg(W, H, ink([(6, 232), (32, 226), (32, 494), (6, 488)], seed=19, w=(5, 8))))
    patches = (tape("kraft", 418, 596, 112, -38) + tape("cream", -8, 560, 92, 34) + screw(470, 232) + screw(52, 606) + screw(470, 606))
    add("m_body", W, H, side + body + channel + slot + base + patches)
    # 机头：招牌、灯座、表盘（指针另做）
    dial = (f"<div class='a' style='left:352px;top:22px;width:118px;height:118px;border-radius:50%;background:#fffdf6;border:6px solid {WARM};box-shadow:3px 5px 5px rgba(40,28,14,.35),inset 3px 5px 8px rgba(60,40,20,.2)'>"
            f"<svg class='a' style='left:0;top:0' width='106' height='106' viewBox='0 0 106 106'><path d='M16 62 A38 38 0 0 1 46 16' fill='none' stroke='#d9452c' stroke-width='13'/><path d='M60 16 A38 38 0 0 1 90 62' fill='none' stroke='#3f9e60' stroke-width='13'/></svg>"
            f"<div class='kalam a' style='left:14px;top:72px;font-size:17px;color:{RED}'>NO</div><div class='kalam a' style='left:62px;top:72px;font-size:17px;color:{GREEN}'>YES</div></div>")
    plate = (board(20, 30, 316, 78, CREAM, seed=41, edge=0, line=(4, 6), rot=-1.6, noise=.25, shadow="3px 5px 4px rgba(40,28,14,.3)",
                   inner=f"<div class='marker a' style='left:15px;top:13px;font-size:38px;color:{WARM}'>AUTO-GRADER</div>")
             + f"<div class='kalam a' style='left:34px;top:113px;font-size:19px;color:#5d4022'>feed sheet in, get a verdict</div>")
    add("m_hood", 520, 190, board(8, 8, 500, 146, ("#e0c193", "#c89f69"), seed=23, edge=9) + plate + dial + tape("sage", -8, -2, 104, -32) + tape("sage", 428, 140, 100, -24))
    add("m_needle", 14, 52, f"<svg width='14' height='52'><path d='M7 50 L6 6' stroke='{WARM}' stroke-width='6' stroke-linecap='round'/><circle cx='7' cy='45' r='6.5' fill='{RED}' stroke='{WARM}' stroke-width='2.5'/></svg>")
    for c in ("off", "red", "green", "amber"):
        add(f"dome_{c}", 310, 230, f"<div class='a' style='left:110px;top:110px;{bulb(90, c, c != 'off')}'></div>"
            f"<div class='a' style='left:98px;top:178px;width:114px;height:30px;border-radius:8px 8px 3px 3px;background:linear-gradient(180deg,#7d746a,#4d463e);border:5px solid {WARM}'></div>", pad=0)
        add(f"lamp_{c}", 160, 160, f"<div class='a' style='left:58px;top:58px;{bulb(44, c, c != 'off')}'></div>")
    # 关卡：搭在竖槽上的桥
    def gate(name, text, tone, seed, lit=False, label=True, tapes=True):
        t = (tape("cream", -2, 18, 76, 82) + tape("cream", 372, 22, 76, 98)) if tapes else ""
        hl = f"<div class='a' style='left:18px;top:26px;width:{len(text) * 33}px;height:36px;background:{hk.HIGHLIGHT if hasattr(hk, 'HIGHLIGHT') else '#FFD23F'};border-radius:14px 6px 18px 5px/9px 14px 6px 12px;transform:rotate(-1.2deg)'></div>" if lit else ""
        lab = f"<div class='marker a' style='left:26px;top:9px;font-size:47px;color:{WARM}'>{text}</div>" if label else ""
        add(name, 446, 120, board(23, 14, 400, 78, tone, seed=seed, edge=8, noise=.4, inner=hl + lab) + t)
    gate("gate1", "RUNS?", CREAM, 51)
    gate("gate2", "MATCHES?", CREAM, 57)
    gate("gate1_lit", "RUNS?", CREAM, 51, True)
    gate("gate2_lit", "MATCHES?", CREAM, 57, True)
    plank = board(PX, 14, PL, 78, MINT, seed=63, edge=8, noise=.4) + f"<div class='a' style='left:366px;top:31px;{bulb(44, 'off', False)}'></div>"
    add("gate3", PX + PL + 24, 120, plank)
    # 抡平过程（24 帧真透视）：握着的右端不动，另一头从朝着观众转到贴着机器
    add("gate3_swing", 700, 170, f"<div class='a' style='left:0;top:0;width:700px;height:170px;perspective:1500px;perspective-origin:{700 - 40}px 85px'>"
        f"<div class='a' id='pl' style='left:{700 - 40 - PL - PX}px;top:{85 - 53}px;width:{PX + PL}px;height:120px;transform-origin:100% 53px'>{plank}</div></div>",
        frames=24, script="window.setU=u=>{document.getElementById('pl').style.transform=`rotateY(${80*(1-u)}deg)`}")
    add("gate3_text", 330, 72, f"<div class='marker a' style='left:4px;top:7px;font-size:39px;color:{WARM}'>NO CHEATING?</div>")
    add("gate3_hl", 310, 40, "<div class='a' style='left:4px;top:2px;width:292px;height:34px;background:#FFD23F;border-radius:14px 6px 18px 5px/9px 14px 6px 12px;transform:rotate(-1.2deg)'></div>")
    add("tape_new", 120, 46, f"<div class='a' style='left:8px;top:8px;width:104px;height:30px;background:repeating-linear-gradient(115deg,#e8604a 0 10px,#f7e9d6 10px 20px);clip-path:polygon(0 12%,4% 0,97% 4%,100% 30%,97% 55%,100% 100%,3% 96%,0 70%);opacity:.95'></div>")
    # 滚筒、扫描光、摇把、按钮、红叉章臂
    add("roller", 300, 90, "<div class='a' style='left:0;top:0;width:300px;height:90px;background:repeating-linear-gradient(180deg,#d8cbb4 0 9px,#8d806c 9px 12px,#efe5d2 12px 15px)'></div>")
    add("roller_shade", 304, 26, f"<div class='a' style='left:2px;top:2px;width:300px;height:22px;background:linear-gradient(180deg,rgba(20,10,0,.6),rgba(255,255,255,.3) 38%,rgba(20,10,0,.6));border:4px solid {WARM};border-radius:6px'></div>")
    for c, rgb in dict(amber="255,190,60", green="80,220,120", red="240,70,50").items():
        add(f"beam_{c}", 296, 64, f"<div class='a' style='left:0;top:0;width:296px;height:64px;background:linear-gradient(180deg,rgba({rgb},.85),rgba({rgb},.28) 22%,rgba({rgb},0))'></div>")
    add("crank", 180, 180, svg(180, 180, f"<circle cx='90' cy='90' r='22' fill='#b98a55' stroke='{WARM}' stroke-width='7'/><path d='M90 90 L146 46' stroke='{WARM}' stroke-width='22' stroke-linecap='round'/><path d='M90 90 L146 46' stroke='#d9b98c' stroke-width='10' stroke-linecap='round'/><circle cx='148' cy='44' r='17' fill='#d0512f' stroke='{WARM}' stroke-width='7'/><circle cx='143' cy='38' r='4.5' fill='#fff' opacity='.7'/><circle cx='90' cy='90' r='7' fill='{WARM}'/>"))
    for n, dy in (("button_up", 0), ("button_down", 9)):
        add(n, 74, 74, f"<div class='a' style='left:8px;top:10px;width:56px;height:56px;border-radius:12px;background:#4d463e;border:5px solid {WARM}'></div>"
            f"<div class='a' style='left:{15 - dy}px;top:17px;width:42px;height:42px;border-radius:50%;background:radial-gradient(circle at 35% 30%,#ffb09c,#e8432c 55%,#96200f);border:4px solid {WARM};box-shadow:{0 if dy else 5}px {0 if dy else 5}px 0 #6b1508'></div>")
    add("stamp", 130, 206, f"<div class='a' style='left:30px;top:0;width:14px;height:140px;background:linear-gradient(90deg,#8d806c,#efe5d2,#8d806c);border:3.5px solid {WARM}'></div>"
        f"<div class='a' style='left:86px;top:0;width:14px;height:140px;background:linear-gradient(90deg,#8d806c,#efe5d2,#8d806c);border:3.5px solid {WARM}'></div>"
        f"<div class='a' style='left:7px;top:126px;width:116px;height:72px;border-radius:10px;background:linear-gradient(160deg,#d9593a,#8e2a17);border:6px solid {WARM};box-shadow:3px 6px 6px rgba(20,10,0,.45)'></div>"
        + svg(130, 206, ink([(46, 144), (84, 180)], seed=2, w=(9, 11), closed=False, color="#fff1e6", gap=0) + ink([(84, 144), (46, 180)], seed=4, w=(9, 11), closed=False, color="#fff1e6", gap=0)))
    # 考卷：底板（不含我的渲染）、我的渲染（修正过程 40 帧真 3D）、红叉、绿勾
    add("sheet", 290, 254, f"<div class='a' style='left:10px;top:8px;width:270px;height:230px'>{sheet_html()}</div>")
    svgs = [scene3d(113, 113, i / 39, line=1.6) for i in range(40)]
    hk_script = "const F=document.querySelectorAll('.f');window.setU=u=>{const k=Math.round(u*(F.length-1));F.forEach((e,i)=>e.style.display=i===k?'block':'none')}"
    add("mine", 113, 113, "".join(f"<div class='f' style='display:none'>{s}</div>" for s in svgs), frames=40, script=hk_script)
    add("redx", 150, 150, svg(150, 150, ink([(22, 24), (128, 126)], seed=3, w=(17, 21), closed=False, color="#d3301c", gap=0) + ink([(126, 20), (24, 130)], seed=6, w=(17, 21), closed=False, color="#d3301c", gap=0), extra="opacity:.93"))
    add("gtick", 110, 90, svg(110, 90, ink([(14, 48), (40, 74), (94, 14)], seed=8, w=(13, 16), closed=False, color="#2f9a55", gap=0)))
    add("redpen", 150, 40, f"<svg width='150' height='40' style='transform:scaleX(-1)'><path d='M4 20 L24 11 L24 29 Z' fill='#d3301c' stroke='{WARM}' stroke-width='3.5' stroke-linejoin='round'/><rect x='24' y='9' width='96' height='22' rx='4' fill='#e8604a' stroke='{WARM}' stroke-width='4.5'/><rect x='104' y='9' width='34' height='22' rx='5' fill='#fff1e6' stroke='{WARM}' stroke-width='4.5'/><path d='M32 15 H96' stroke='#ffb7a6' stroke-width='4' stroke-linecap='round'/></svg>")
    add("eraser", 70, 46, f"<div class='a' style='left:6px;top:7px;width:56px;height:30px;border-radius:7px;background:linear-gradient(90deg,#f3a6b4 58%,#5b82c4 58%);border:4.5px solid {WARM}'></div>")
    # 送卷台 + 书堆
    def book(x, y, w, h, col, text, tcol="#fff6e6", seed=1):
        return (f"<div class='a' style='left:{x}px;top:{y}px;width:{w}px;height:{h}px;border-radius:9px 3px 3px 9px;background:linear-gradient(180deg,{col[0]},{col[1]});filter:drop-shadow(5px 7px 5px rgba(40,28,14,.3))'>"
                f"<div class='a' style='left:22px;top:0;width:8px;height:100%;background:rgba(255,240,210,.45)'></div><div class='a' style='right:22px;top:0;width:8px;height:100%;background:rgba(255,240,210,.45)'></div></div>"
                f"<div class='marker a' style='left:{x}px;width:{w}px;text-align:center;top:{y + h / 2 - 19}px;font-size:28px;color:{tcol}'>{text}</div>" + svg(460, 250, ink([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], seed=seed, w=(5, 8))))
    add("books", 460, 230, board(18, 14, 424, 34, KRAFT, seed=71, edge=9) + book(36, 60, 380, 48, ("#3f6f8f", "#2b506b"), "PYTHON", seed=72)
        + book(22, 110, 408, 48, ("#c9772f", "#9c5720"), "3D GEOMETRY", seed=73) + book(46, 160, 372, 50, ("#4e7d58", "#375c40"), "BIG BOOK OF TESTS", seed=74))
    # 记分小纸：第 1 次 / 第 2 次
    add("trycard", 300, 178, f"<div class='a' style='left:14px;top:18px;width:262px;height:142px;filter:drop-shadow(4px 7px 5px rgba(40,28,14,.28));transform:rotate(-2deg)'><div class='a' style='inset:0;background:#fffdf6;clip-path:{poly(rough(262, 142, 81, 3))}'></div>"
        f"<div class='marker a' style='left:22px;top:14px;font-size:42px;color:{WARM}'>TRY 1</div></div>" + tape("sage", 96, 4, 98, -5))
    add("try2", 170, 64, f"<div class='marker a' style='left:8px;top:2px;font-size:42px;color:{WARM};transform:rotate(-2deg)'>TRY 2</div>")
    # 摊开的大考卷：封面绕右边翻开，露出 3D 场景；封面背面是代码页（40 帧真透视）
    k = 384 / 270
    pw, ph = 384, 327
    cover = sheet_html(k, scene3d(int(118 * k), int(118 * k), 1.0, line=2), ticked=True)
    paper_ = lambda inner, sd: (f"<div class='a' style='left:0;top:0;width:{pw}px;height:{ph}px;background:linear-gradient(175deg,#fffefa,#f3ecdc)'>{inner}</div>"
                                + svg(pw, ph, ink([(0, 0), (pw, 0), (pw, ph), (0, ph)], seed=sd, w=(3.5, 5), amp=1)))
    inside = paper_(f"<div class='a' style='left:16px;top:16px;width:352px;height:295px;overflow:hidden;border:4px solid {WARM}'>{scene3d(344, 287, 1.0, scale=58, line=3)}</div>"
                    "<div class='ui a' style='right:26px;bottom:24px;font-size:10px;font-weight:700;letter-spacing:.14em;color:#7d725f'>ILLUSTRATION</div>", 91)
    back = paper_(f"<div class='a' style='left:16px;top:16px;width:352px;height:295px'>{editor_html(352, 295)}</div>", 92)
    css = ".st{position:absolute;left:60px;top:64px;width:768px;height:327px;perspective:1500px;perspective-origin:50% 40%}.cv{position:absolute;left:0;top:0;width:384px;height:327px;transform-origin:100% 50%;transform-style:preserve-3d}.fc{position:absolute;inset:0;backface-visibility:hidden}.bk{transform:rotateY(180deg)}"
    page = (f"<div class='a' id='sh' style='left:60px;top:64px;width:384px;height:327px;box-shadow:7px 12px 14px rgba(40,28,14,.32)'></div>"
            f"<div class='st'><div class='a' id='ins' style='left:0;top:0;width:384px;height:327px'>{inside}</div>"
            f"<div class='cv' id='cv'><div class='fc'>{cover}</div><div class='fc bk'>{back}</div></div></div>")
    n = len(flip)
    script = (f"const A={[round(x, 2) for x in flip]};"
              "window.setU=u=>{const d=A[Math.round(u*(A.length-1))],e=d/180;document.getElementById('cv').style.transform=`rotateY(${d}deg)`;"
              "document.getElementById('sh').style.width=(384+Math.max(0,-Math.cos(e*Math.PI))*384)+'px';"
              "document.getElementById('ins').style.filter=`brightness(${0.72+0.28*e})`}")
    add("opensheet", 768 + 130, ph + 134, page, css=css, frames=n, script=script)
    for i, (t, _) in enumerate(CODE):
        add(f"code{i}", 310, 60, f"<div class='mono c a' style='left:4px;top:4px;font-size:39px;font-weight:500;color:#e6eaf7'>{t}</div>", css=CODE_CSS)
    # 品牌标签：官方白色图标 + 大字；THEORY 胶带；OpenAI 没说
    add("tag", 440, 290, f"<div class='a' style='left:14px;top:26px;width:396px;height:240px;background:linear-gradient(165deg,#d2b07f,#bf9763);clip-path:{poly(rough(396, 240, 101, 5))};transform:rotate(-2.4deg)'></div>"
        f"<div class='a' style='left:20px;top:18px;width:392px;height:236px;filter:drop-shadow(4px 8px 6px rgba(40,28,14,.3))'><div class='a' style='inset:0;background:#fffdf6;clip-path:{poly(rough(392, 236, 102, 3))}'></div></div>"
        + icon_html(88, 40, 42) + f"<div class='marker a' style='left:140px;top:38px;font-size:63px;color:{WARM}'>GPT-6.3</div>" + tape("kraft", 340, 8, 104, 32) + tape("sage", -2, 8, 100, -30))
    add("tag_astra", 330, 100, f"<div class='a' style='left:6px;top:30px;width:250px;height:48px;background:#FFD23F;border-radius:14px 6px 18px 5px/9px 14px 6px 12px;transform:rotate(-1.4deg)'></div><div class='marker a' style='left:12px;top:0;font-size:68px;color:{WARM}'>ASTRA</div>")
    add("theory", 380, 120, f"<div class='a' style='left:12px;top:16px;width:350px;height:84px;filter:drop-shadow(4px 7px 4px rgba(40,28,14,.35))'><div class='a' style='inset:0;background:repeating-linear-gradient(92deg,rgba(255,255,255,.10) 0 3px,transparent 3px 9px),linear-gradient(180deg,#f6dc86,#ebc65a);clip-path:polygon(0 8%,2% 30%,0 48%,2% 70%,0 96%,98% 100%,100% 78%,98% 55%,100% 33%,98% 0)'></div></div>"
        f"<div class='marker a' style='left:52px;top:14px;font-size:70px;color:{RED};letter-spacing:.03em'>THEORY</div>")
    add("nosay", 740, 164, f"<div class='a' style='left:0;top:0;width:590px;height:130px;transform:scale(1.25);transform-origin:0 0'>"
        f"<div class='a' style='left:14px;top:14px;width:556px;height:94px;filter:drop-shadow(4px 7px 5px rgba(40,28,14,.28))'><div class='a' style='inset:0;background:#fffdf6;clip-path:{poly(rough(556, 94, 111, 3))}'></div></div>"
        + icon_html(58, 34, 32) + f"<div class='kalam a' style='left:104px;top:36px;font-size:32px;color:{WARM}'>OpenAI hasn't said this is why</div>" + tape("cream", 270, 0, 100, -3) + "</div>")
    add("recipe", 440, 236, f"<div class='anton a' style='left:24px;top:20px;padding:10px 24px 14px;border:8px solid #6b6259;border-radius:12px;font-size:66px;line-height:1.08;letter-spacing:.03em;text-align:center;color:#6b6259;background:rgba(255,253,246,.94);box-shadow:4px 7px 7px rgba(40,28,14,.28)'>CONFIRMED<br>RECIPE</div>")
    for n, t, sub in (("t3d", "3D", "does it look right?"), ("tcode", "CODE", "does it run?")):
        add(n, 384, 66, f"<div class='a' style='left:2px;top:24px;width:{len(t) * 34 + 16}px;height:34px;background:#FFD23F;border-radius:14px 6px 18px 5px/9px 14px 6px 12px;transform:rotate(-1.5deg)'></div><div class='marker a' style='left:8px;top:0;font-size:52px;color:{WARM}'>{t}</div>")
        add(n + "_q", 250, 44, f"<div class='kalam a' style='left:4px;top:3px;font-size:27px;color:#3c352c'>{sub}</div>")
    # 机器吐出的小票
    add("ticket", 416, 336, f"<div class='a' style='left:10px;top:8px;width:390px;height:312px;filter:drop-shadow(4px 7px 5px rgba(40,28,14,.3))'><div class='a' style='inset:0;background:linear-gradient(175deg,#fff6cf,#fbe9ac);clip-path:{poly(rough(390, 312, 121, 2))}'></div></div>"
        f"<div class='marker a' style='left:30px;top:22px;font-size:43px;line-height:1.08;color:{WARM}'>CAN A MACHINE<br>GRADE IT?</div>" + svg(416, 336, ink([(34, 128), (380, 125)], seed=7, w=(4, 5), closed=False)))
    for i, t in enumerate(("how it works", "try it on your agent", "where it fails")):
        add(f"tk{i}", 372, 58, f"<div class='kalam a' style='left:38px;top:3px;font-size:35px;color:#3c352c'>{t}</div><svg class='a' style='left:2px;top:13px' width='30' height='30'>{ink([(4, 15), (12, 24), (26, 4)], seed=i + 2, w=(6, 7), closed=False, color=(GREEN, GREEN, RED)[i], gap=0)}</svg>")
    add("ours", 262, 78, f"<div class='a' style='left:8px;top:8px;width:240px;height:56px;filter:drop-shadow(3px 5px 4px rgba(40,28,14,.35));transform:rotate(-2deg)'><div class='a' style='inset:0;background:#fffdf6;clip-path:{poly(rough(240, 56, 131, 2))}'></div><div class='kalam a' style='left:24px;top:5px;font-size:33px;color:{RED}'>our addition</div></div>")
    # ---- 预览两站：比对灯箱（P05–P06）与真剪报（P16）
    bad = scene3d(500, 350, .42, scale=82, line=3, tree_dx=.62)
    add("bench", 660, 520, board(36, 40, 576, 424, KRAFT, seed=141, edge=10)
        + f"<div class='a' style='left:70px;top:66px;width:508px;height:358px;border:5px solid {WARM};overflow:hidden;background:#fff'>{bad}<div class='a' style='left:0;top:0'>{scene3d(500, 350, 1.0, scale=82, line=4.5, ghost='#1f8a4c')}</div></div>"
        + f"<div class='ui a' style='left:84px;top:404px;font-size:10px;font-weight:700;letter-spacing:.14em;color:#6b6252'>ILLUSTRATION</div>" + tape("sage", 14, 24, 120, -32) + tape("cream", 522, 420, 110, -28))
    add("bench_t", 560, 60, f"<div class='marker a' style='left:6px;top:2px;font-size:44px;color:{WARM}'>MATCHES <span style='color:#1f8a4c'>TARGET?</span></div>")
    add("scorebar", 420, 70, f"<div class='a' style='left:8px;top:14px;width:400px;height:34px;border-radius:8px;border:5px solid {WARM};background:#efe6d2;overflow:hidden'><div style='width:46%;height:100%;background:repeating-linear-gradient(110deg,#e89a2c 0 14px,#f2b04d 14px 28px)'></div></div>")
    add("lab_target", 190, 60, f"<div class='a' style='left:6px;top:8px;width:172px;height:42px;background:#1f8a4c;transform:rotate(-3deg);clip-path:{poly(rough(172, 42, 151, 2))}'></div><div class='marker a' style='left:28px;top:10px;font-size:30px;color:#fff;transform:rotate(-3deg)'>TARGET</div>")
    add("lab_edit", 230, 60, f"<div class='kalam a' style='left:6px;top:4px;font-size:34px;color:{RED}'>edit the code</div>")
    add("lab_score", 250, 50, f"<div class='kalam a' style='left:4px;top:4px;font-size:27px;color:#3c352c'>visual score</div>")
    add("err", 270, 132, f"<div class='a' style='left:8px;top:8px;width:246px;height:108px;filter:drop-shadow(4px 6px 5px rgba(40,28,14,.3));transform:rotate(2deg)'><div class='a' style='inset:0;background:#fff3ee;clip-path:{poly(rough(246, 108, 161, 3))}'></div>"
        f"<div class='mono a' style='left:18px;top:14px;font-size:15px;line-height:1.5;color:#a3301c'>ERROR REPORT\nline 2: roof missing\nrender skipped</div></div>")
    for i, (u, l) in enumerate(((.2, "compare"), (.62, "edit"), (1.0, "render again"))):
        add(f"mini{i}", 250, 236, f"<div class='a' style='left:12px;top:10px;width:220px;height:210px;filter:drop-shadow(4px 7px 5px rgba(40,28,14,.3));transform:rotate({(-2, 1.5, -1)[i]}deg)'><div class='a' style='inset:0;background:#fffdf6;clip-path:{poly(rough(220, 210, 171 + i, 2))}'></div>"
            f"<div class='a' style='left:12px;top:12px;width:196px;height:144px;border:4px solid {WARM};overflow:hidden'>{scene3d(188, 136, u, scale=32, line=2)}</div><div class='kalam a' style='left:0;width:220px;text-align:center;top:160px;font-size:28px;color:{(RED, RED, GREEN)[i]}'>{l}</div></div>" + tape("cream", 76, 2, 90, (-5, 4, -3)[i]))
    return A


# 引语在原图里的位置（2x 像素）。每行由若干段原图拼成：原图在句中换行，这里按手机能读的宽度重新分行，字和顺序不变。
QUOTES = {
    "CL01": (1.5, [[(1645, 174, 64, 46), (36, 222, 668, 46)], [(704, 222, 496, 46)]]),
    "CL02": (2.0, [[(1404, 173, 277, 46), (36, 221, 163, 46)], [(201, 221, 408, 46)], [(612, 221, 408, 46)]]),
    "CL03": (1.8, [[(900, 125, 519, 46)], [(1420, 125, 499, 46)], [(1922, 125, 92, 46), (36, 173, 334, 46)]]),
    "CL04": (1.7, [[(588, 184, 427, 30)], [(1017, 184, 346, 30)], [(1364, 184, 324, 30)], [(1691, 184, 283, 30)]]),
    "CL05": (1.8, [[(41, 396, 269, 30)], [(315, 396, 331, 30)]]),
}


def quote(cid, png, w):
    """剪报卡：原图的窗口栏 + 放大的核心引语。返回引语块在卡里的外框（画圈用）。"""
    k, rows = QUOTES[cid]
    lh = max(p[3] for r in rows for p in r) * k
    tw = max(sum(p[2] for p in r) for r in rows) * k
    W, bar, top = tw + 90, 54, 54 + 34
    H = top + lh * len(rows) + 30
    cut = lambda x, y, sx, sy, sw, sh, z: (f"<div class='a' style='left:{x:.1f}px;top:{y:.1f}px;width:{sw * z:.1f}px;height:{sh * z:.1f}px;background:url(file://{png}) {-sx * z:.1f}px {-sy * z:.1f}px/{w * z:.1f}px auto no-repeat'></div>")
    body = cut(14, 4, 20, 10, 130, 64, .72) + cut(W - 390 * .72 - 10, 4, w - 390, 10, 390, 64, .72)
    for i, r in enumerate(rows):
        x = 45
        for p in r:
            body += cut(x, top + i * lh, *p, k)
            x += p[2] * k
    paper = "#f6f6ef" if cid in ("CL04", "CL05") else "#fff"
    add(f"q_{cid.lower()}", W + 90, H + 90, f"<div class='a' style='left:30px;top:50px;width:{W + 10}px;height:{H}px;background:linear-gradient(165deg,#d2b07f,#bf9763);transform:rotate(-1deg);clip-path:{poly(rough(W + 10, H, 181, 5))}'></div>"
        f"<div class='a' style='left:40px;top:36px;width:{W}px;height:{H}px;background:{paper};border-radius:8px;overflow:hidden;box-shadow:4px 8px 13px rgba(40,30,20,.32),0 0 0 1px rgba(0,0,0,.1)'>"
        f"<div class='a' style='left:0;top:0;width:100%;height:{bar}px;background:#ebeff2'></div>{body}</div>"
        + tape("cream", W / 2 - 40, 18, 150, -2) + tape("sage", W - 20, H + 4, 108, -34))
    return 40 + 45, 36 + top, tw, lh * len(rows)
