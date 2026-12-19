"""第 17 期 HTML/CSS 素材（尺寸是画布单位，matkit 以 2x 截成透明 PNG 并写出生证）。

世界观：一张「装书架的工作台」手帐页。贯穿实物 = 纸箱 + 半装好的书架 + 手机支架（屏幕会换状态）
+ 右侧两栏记分卡。所有界面都是手绘草图风格的 Illustration，真截图只用在剪报（浏览器框 + 红黄绿三灯）。
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import kit
from kit import CREAM, GREEN, KRAFT, MINT, NOISE, RED, WARM, board, ink, poly, rough, screw, svg, tape

A: dict[str, dict] = {}
OUT: Path = None          # 素材输出目录（data/assets/episodes/<slug>/assets）
PREFIX = ""               # 布局里引用的相对路径前缀
JOB = None                # matkit.html_kit.job
SHOTS = Path("/Volumes/MySSD/80-Runtime/tmp/ep17/shots")
MEDIA = Path(os.environ["RAYCHUI_MEDIA_ROOT"])
BLUE, YEL, SKY = "#2C5D8F", "#FFD23F", "#d7e6f2"
REDPEN = "#C93A2E"


def add(name, w, h, body, css="", frames=1, script="", kind="paper", brand_id=None):
    a = JOB(name, w, h, (NOISE + body) if "#nz" in body else body, OUT, css=css, frames=frames, script=script, kind=kind, brand_id=brand_id)
    a.update(name=name, src=f"{PREFIX}{name}" + ("/f-%03d.png" if frames > 1 else ".png"), frames=frames)
    A[name] = a
    return a


def demo(html):
    return f"<div data-zone='demo'>{html}</div>"


def card(w, h, seed, fill="#fffdf6", rot=0.0, shadow="4px 8px 7px rgba(40,28,14,.28)", x=0, y=0, inner=""):
    """剪刀剪过的一张纸片。"""
    return (f"<div class='a' style='left:{x}px;top:{y}px;width:{w}px;height:{h}px;transform:rotate({rot}deg);filter:drop-shadow({shadow})'>"
            f"<div class='a' style='inset:0;background:{fill};clip-path:{poly(rough(w, h, seed, 3))}'></div>{inner}</div>")


def illus(x, y, color="#8a7d68", size=10):
    return f"<div class='ui a' data-zone='ui' style='left:{x}px;top:{y}px;font-size:{size}px;font-weight:700;letter-spacing:.16em;color:{color}'>ILLUSTRATION</div>"


def brand_img(bid, x, y, h):
    p = MEDIA / "repackage/20261207/logos" / f"{bid}.png"
    return f"<img class='a' data-brand='{bid}' src='{p.as_uri()}' style='left:{x}px;top:{y}px;height:{h}px;width:auto'>"


# ---------------------------------------------------------------- 工作台
def bench():
    # 地面：一张压扁的纸箱板，物件都站在它上面
    add("floor", 1180, 110, board(10, 14, 1150, 62, KRAFT, seed=3, edge=10, noise=.7)
        + tape("sage", 40, 4, 110, -8) + tape("cream", 1020, 50, 120, 6))
    # 纸箱：盖子掀开，露出木销和一袋螺丝
    W, H = 380, 300
    flap = lambda pts, sd, tone: (f"<div class='a' style='left:0;top:0;width:{W}px;height:{H}px;clip-path:polygon({','.join(f'{x}px {y}px' for x, y in pts)});"
                                  f"background:linear-gradient(170deg,{tone[0]},{tone[1]})'></div>" + svg(W, H, ink(pts, seed=sd, w=(4, 6))))
    dowels = "".join(f"<div class='a' style='left:{120 + i * 22}px;top:{38 - i * 6}px;width:14px;height:120px;border-radius:7px;background:linear-gradient(90deg,#c99a5f,#f1d3a1,#c99a5f);"
                     f"border:3px solid {WARM};transform:rotate({-14 + i * 9}deg)'></div>" for i in range(3))
    bag = (f"<div class='a' style='left:212px;top:52px;width:86px;height:70px;border-radius:8px;background:rgba(220,232,240,.85);border:3.5px solid {WARM};transform:rotate(8deg)'>"
           + "".join(f"<div class='a' style='left:{12 + (i % 3) * 22}px;top:{14 + (i // 3) * 22}px;width:14px;height:14px;border-radius:50%;background:radial-gradient(circle at 35% 30%,#fff,#9aa3ab 60%,#5d6670)'></div>" for i in range(6))
           + "</div>")
    label = card(214, 74, 11, rot=-2.5, x=84, y=176, inner=f"<div class='marker a' data-zone='demo' style='left:14px;top:6px;font-size:27px;line-height:1.05;color:{WARM}'>FLAT-PACK<br>SHELF</div>")
    add("box", W, H, dowels + bag
        + flap([(26, 110), (354, 110), (366, 292), (14, 292)], 5, ("#d8b27d", "#b98b55"))
        + flap([(26, 110), (6, 54), (150, 40), (180, 110)], 7, ("#e6c897", "#caa06a"))
        + flap([(200, 110), (236, 46), (376, 66), (354, 110)], 9, ("#e6c897", "#caa06a"))
        + f"<div class='a' style='left:30px;top:150px;width:320px;height:26px;background:rgba(232,200,134,.72)'></div>"
        + label + f"<div class='a' style='left:26px;top:292px;width:340px;height:8px;background:rgba(40,28,14,.18);filter:blur(3px)'></div>")
    # 半装好的书架：两块立板 + 两层隔板（上层空着，最后才装）
    def shelf(name, boards):
        w, h = 330, 470
        up = lambda x: board(x, 10, 40, 452, ("#e8cfa3", "#cfae7a"), seed=21 + x, edge=0, line=(4, 6), noise=.5,
                             inner="".join(f"<div class='a' style='left:14px;top:{60 + k * 90}px;width:11px;height:11px;border-radius:50%;background:#5d4022'></div>" for k in range(5)))
        bs = "".join(board(36, y, 258, 30, ("#f0dbb2", "#d6b685"), seed=31 + y, edge=6, line=(4, 6), noise=.5) for y in boards)
        add(name, w, h, up(0) + up(290) + bs)
    shelf("shelf1", [400])
    shelf("shelf2", [220, 400])
    shelf("shelf3", [40, 220, 400])
    # 侧板：立着的一块板，TOP 箭头（装反时箭头朝下）
    add("panel", 92, 470, board(12, 10, 66, 452, ("#e2c592", "#c49d66"), seed=41, edge=0, line=(4.5, 6.5), noise=.6,
                                inner=f"<svg class='a' style='left:15px;top:150px' width='36' height='120'><path d='M18 110 L18 14 M6 30 L18 12 L30 30' stroke='{REDPEN}' stroke-width='6' fill='none' stroke-linecap='round' stroke-linejoin='round'/></svg>"
                                      f"<div class='marker a' data-zone='demo' style='left:9px;top:276px;font-size:20px;color:{REDPEN}'>TOP</div>"
                                      + "".join(f"<div class='a' style='left:26px;top:{40 + k * 360}px;width:13px;height:13px;border-radius:50%;background:#5d4022'></div>" for k in range(2))))


# ---------------------------------------------------------------- 手机与屏幕
PW, PH = 196, 380         # 手机外框
SX, SY, SW, SH = 16, 46, 164, 286   # 屏幕区（相对手机）


def phone():
    stand = (f"<div class='a' style='left:58px;top:330px;width:96px;height:96px;clip-path:polygon(18% 0,82% 0,100% 100%,0 100%);background:linear-gradient(180deg,#7d746a,#4d463e)'></div>"
             + svg(PW + 20, 440, ink([(70, 330), (140, 330), (160, 424), (50, 424)], seed=4, w=(4, 6))))
    body = (f"<div class='a' style='left:0;top:0;width:{PW}px;height:{PH}px;border-radius:30px;background:linear-gradient(160deg,#3d3833,#221e1a);box-shadow:6px 10px 10px rgba(40,28,14,.35)'></div>"
            f"<div class='a' style='left:{SX}px;top:{SY}px;width:{SW}px;height:{SH}px;border-radius:6px;background:#1a1a1a'></div>"
            f"<div class='a' style='left:{PW / 2 - 26}px;top:18px;width:52px;height:12px;border-radius:6px;background:#0d0c0b'></div>"
            + svg(PW, PH, ink([(4, 18), (PW - 4, 18), (PW - 4, PH - 18), (4, PH - 18)], seed=6, w=(4, 6.5))))
    add("phone", PW + 20, 440, stand + body)


def screen(name, inner, dark=False):
    """一屏手绘界面草图（Illustration）。尺寸 = 屏幕区。"""
    bg = "#1d2733" if dark else "#f7f4ec"
    add(name, SW, SH, f"<div class='a' style='inset:0;border-radius:6px;background:{bg};overflow:hidden'>{inner}</div>"
        + illus(8, SH - 16, "#c9c2b4" if dark else "#9a8f7e", 7.5), kind="hand")


def screens():
    # 摄像头实时画面：取景里是那块侧板；ok=False 箭头朝下（装反），ok=True 翻正后箭头朝上
    wave = "".join(f"<div class='a' style='left:{30 + i * 11}px;top:{248 - h / 2}px;width:6px;height:{h}px;border-radius:3px;background:#f2f2f2'></div>"
                   for i, h in enumerate((8, 16, 26, 14, 30, 20, 10, 24, 12, 6)))
    top = (f"<div class='marker a' data-zone='demo' style='left:10px;top:6px;padding:0 8px;border-radius:9px;background:#e5483a;color:#fff;font-size:13px'>LIVE</div>"
           f"<svg class='a' style='left:128px;top:8px' width='26' height='18'><rect x='1.5' y='3' width='15' height='12' rx='3' fill='none' stroke='#fff' stroke-width='2.4'/><path d='M17 7 L24 3.5 L24 14.5 L17 11Z' fill='#fff'/></svg>")
    for name, ok in (("scr_cam", False), ("scr_cam_ok", True)):
        arrow = "M12 62 L12 4 M3 16 L12 2 L21 16" if ok else "M12 4 L12 62 M3 50 L12 64 L21 50"
        finder = (f"<div class='a' style='left:0;top:0;width:{SW}px;height:{SH}px;background:linear-gradient(170deg,#c7b08b,#8c7656)'></div>"
                  f"<div class='a' style='left:58px;top:40px;width:46px;height:180px;background:linear-gradient(90deg,#e2c592,#c49d66);border:3px solid #3a2e22;transform:rotate({1 if ok else 4}deg)'>"
                  f"<svg class='a' style='left:10px;top:54px' width='24' height='70'><path d='{arrow}' stroke='{GREEN if ok else REDPEN}' stroke-width='4.5' fill='none' stroke-linecap='round'/></svg></div>"
                  + "".join(f"<div class='a' style='left:{cx}px;top:{cy}px;width:22px;height:22px;border:3px solid rgba(255,255,255,.9);border-{a}:none;border-{b}:none'></div>"
                            for cx, cy, a, b in ((16, 16, 'right', 'bottom'), (126, 16, 'left', 'bottom'), (16, 196, 'right', 'top'), (126, 196, 'left', 'top'))))
        screen(name, finder + top + f"<div class='a' style='left:0;top:228px;width:{SW}px;height:58px;background:rgba(20,20,20,.55)'></div>" + wave, dark=True)
    # 手机屏幕共享：手绘草图（铅笔线、歪框、手写字），一眼看出是示意不是真界面
    rows = "".join(svg(144, 28, ink([(2, 3), (140, 1), (142, 25), (1, 26)], seed=60 + i, w=(2, 3)), 10, 58 + i * 36)
                   + f"<div class='kalam a' data-zone='demo' style='left:20px;top:{60 + i * 36}px;font-size:15px;color:#3c352c'>{t}</div>"
                   + svg(30, 18, f"<rect x='2' y='2' width='26' height='14' rx='7' fill='{'#7cc68f' if on else 'none'}' stroke='#3c352c' stroke-width='2'/>"
                         f"<circle cx='{21 if on else 9}' cy='9' r='5' fill='#fffdf6' stroke='#3c352c' stroke-width='2'/>", 118, 63 + i * 36)
                   for i, (t, on) in enumerate((("Wi-Fi", 1), ("Bluetooth", 1), ("Focus", 0), ("Display", 0), ("Privacy", 0))))
    share = (svg(SW, 26, f"<path d='M0 2 L{SW} 0 L{SW} 24 L0 26Z' fill='#f1a29a' stroke='#C93A2E' stroke-width='2.5'/>", 0, 0)
             + f"<div class='kalam a' data-zone='demo' style='left:0;width:{SW}px;top:2px;text-align:center;font-size:14px;color:#8e2219'>sharing screen</div>"
             + f"<div class='kalam a' data-zone='demo' style='left:12px;top:28px;font-size:21px;color:#29241F'>Settings</div>" + rows)
    screen("scr_share", share)


# ---------------------------------------------------------------- 开场的小件
def bubble(name, text, w, h, tail="left", size=30, color=WARM, fill="#fffdf6"):
    tx = 34 if tail == "left" else w - 64
    path = (f"M18 10 Q{w / 2} 0 {w - 18} 10 Q{w - 4} {h / 2 - 20} {w - 14} {h - 44} Q{w / 2} {h - 30} {tx + 30} {h - 36} L{tx + (-10 if tail == 'left' else 40)} {h - 6} L{tx + 6} {h - 38} "
            f"Q16 {h - 40} 8 {h / 2} Q4 22 18 10Z")
    add(name, w + 20, h + 16, svg(w, h, f"<path d='{path}' fill='{fill}' stroke='{WARM}' stroke-width='6' stroke-linejoin='round' style='filter:drop-shadow(4px 7px 5px rgba(40,28,14,.3))'/>", 8, 6)
        + f"<div class='kalam a' data-zone='demo' style='left:30px;top:20px;width:{w - 44}px;white-space:normal;font-size:{size}px;line-height:1.12;color:{color}'>{text}</div>")


def small_bits():
    bubble("bub_hold", "Hold on &mdash; that side panel is <span style='color:#C93A2E'>backwards!</span>", 360, 150)
    # 点手机的手指：画出来再被红笔划掉
    add("tap", 120, 120, svg(120, 120, f"<path d='M44 104 L40 56 Q40 44 50 44 Q60 44 60 56 L60 70 Q70 64 78 70 Q88 66 94 74 Q104 72 106 84 L104 104 Z' fill='#fbe3cf' stroke='{WARM}' stroke-width='5' stroke-linejoin='round'/>"
                                     f"<path d='M50 30 L50 18 M30 38 L22 30 M70 38 L78 30' stroke='{WARM}' stroke-width='4.5' stroke-linecap='round'/>"))
    # 三个感官标签：听、看、说（暗 → 亮）
    icons = dict(
        ear=f"<path d='M18 40 Q14 12 36 10 Q56 10 54 32 Q52 44 42 48 Q36 52 38 60 Q38 70 28 68' fill='none' stroke='C' stroke-width='5.5' stroke-linecap='round'/><path d='M28 34 Q28 22 38 24 Q44 28 38 36' fill='none' stroke='C' stroke-width='4.5' stroke-linecap='round'/>",
        eye=f"<path d='M4 38 Q34 8 64 38 Q34 66 4 38Z' fill='none' stroke='C' stroke-width='5.5' stroke-linejoin='round'/><circle cx='34' cy='38' r='10' fill='C'/>",
        mouth=f"<path d='M8 30 Q34 18 60 30 Q50 58 34 58 Q18 58 8 30Z' fill='none' stroke='C' stroke-width='5.5' stroke-linejoin='round'/><path d='M14 32 Q34 40 54 32' fill='none' stroke='C' stroke-width='4'/>")
    for n, lab in (("ear", "LISTEN"), ("eye", "WATCH"), ("mouth", "TALK")):
        for st, col, bg in (("off", "#b9ad98", "#f4efe4"), ("on", WARM, "#FFD23F")):
            add(f"sense_{n}_{st}", 150, 150, card(118, 118, {"ear": 51, "eye": 52, "mouth": 53}[n], fill=bg, x=14, y=10, shadow="3px 6px 5px rgba(40,28,14,.25)",
                                                   inner=svg(68, 76, icons[n].replace("C", col), 25, 10)
                                                   + f"<div class='marker a' data-zone='demo' style='left:0;width:118px;text-align:center;top:84px;font-size:19px;color:{col}'>{lab}</div>"))
    # 便利贴：ChatGPT with eyes
    add("sticky_eyes", 300, 170, f"<div class='a' style='left:12px;top:16px;width:270px;height:136px;background:linear-gradient(170deg,#fff3a8,#f9de6a);transform:rotate(-3deg);"
        f"box-shadow:3px 7px 7px rgba(40,28,14,.28)'></div>" + tape("cream", 104, 2, 100, -4)
        + f"<div class='kalam a' data-zone='demo' style='left:34px;top:42px;font-size:38px;line-height:1.05;color:{WARM};transform:rotate(-3deg)'>ChatGPT<br>with eyes?</div>")
    add("timing", 440, 120, f"<div class='a' style='left:6px;top:46px;width:400px;height:50px;background:#FFD23F;border-radius:14px 6px 18px 5px/9px 14px 6px 12px;transform:rotate(-1.6deg)'></div>"
        f"<div class='marker a' data-zone='demo' style='left:14px;top:2px;font-size:92px;line-height:1;color:{REDPEN}'>TIMING</div>")
    # 两条同时在说话的声波条（预告全双工）
    def lane(y, col, segs, lab):
        return (f"<div class='marker a' data-zone='demo' style='left:6px;top:{y - 2}px;font-size:26px;color:{col}'>{lab}</div>"
                + "".join(f"<div class='a' style='left:{a}px;top:{y}px;width:{b - a}px;height:30px;border-radius:15px;background:{col};opacity:.88;border:3px solid {WARM}'></div>" for a, b in segs))
    add("overlap", 470, 120, lane(16, "#E07A3F", [(80, 300)], "YOU") + lane(66, BLUE, [(230, 330), (360, 460)], "AI")
        + svg(470, 120, f"<path d='M230 4 L230 112' stroke='{REDPEN}' stroke-width='4' stroke-linecap='round'/>"))
    add("arrow2", 170, 70, svg(170, 70, f"<path d='M20 36 Q85 18 150 36' fill='none' stroke='{WARM}' stroke-width='6' stroke-linecap='round'/>"
                                         f"<path d='M34 20 L16 37 L36 52 M136 20 L154 37 L134 52' fill='none' stroke='{WARM}' stroke-width='6' stroke-linecap='round' stroke-linejoin='round'/>"))
    add("lab_cam", 190, 54, f"<div class='kalam a' data-zone='demo' style='left:4px;top:2px;font-size:34px;color:{BLUE}'>camera</div>")
    add("lab_scr", 190, 54, f"<div class='kalam a' data-zone='demo' style='left:4px;top:2px;font-size:34px;color:{BLUE}'>or screen</div>")
    add("dec18", 220, 70, f"<div class='kalam a' data-zone='demo' style='left:6px;top:4px;font-size:44px;color:{REDPEN};transform:rotate(-4deg)'>Dec 18</div>")
    # OpenAI 官方标（注册原件，等比缩放）贴纸
    add("logo_openai", 120, 120, card(100, 100, 61, x=10, y=8, shadow="3px 6px 5px rgba(40,28,14,.3)", inner=brand_img("openai", 18, 18, 64)), kind="paper")


def roadmap():
    """P04 路线图：书架说明书的一页，四步（字条分开写进去）。"""
    W, H = 580, 440
    rows = "".join(f"<div class='a' style='left:34px;top:{108 + i * 76}px;width:46px;height:46px;border-radius:50%;background:#29241F'></div>"
                   f"<div class='marker a' data-zone='demo' style='left:34px;width:46px;text-align:center;top:{112 + i * 76}px;font-size:28px;color:#fffdf6'>{i + 1}</div>"
                   f"<div class='a' style='left:{W - 76}px;top:{110 + i * 76}px;width:40px;height:40px;border:4.5px solid #29241F;border-radius:6px;background:#fffdf6'></div>"
                   for i in range(4))
    add("roadmap", W + 30, H + 30, card(W, H, 71, fill="#fbf6ea", x=10, y=12, inner=
        f"<div class='a' style='left:0;top:0;width:{W}px;height:78px;background:#d9e7ef;clip-path:{poly(rough(W, 78, 72, 2))}'></div>"
        f"<div class='marker a' data-zone='demo' style='left:30px;top:14px;font-size:44px;color:#29241F'>THE PLAN</div>"
        f"<div class='kalam a' data-zone='demo' style='left:300px;top:28px;font-size:24px;color:#5a5044'>assembly guide, p.1</div>" + rows)
        + tape("sage", W / 2 - 40, 0, 110, -3))
    for i, t in enumerate(("what full-duplex means", "where video earns its place", "what OpenAI warns about", "a quick test first")):
        add(f"rm{i + 1}", 420, 46, f"<div class='kalam a' data-zone='demo' style='left:4px;top:2px;font-size:29px;color:#29241F'>{t}</div>")


# ---------------------------------------------------------------- 剪报（真截图 + 浏览器框）
def clip(name, shot, url, scale=1.0, width=None, crop=None):
    """真网页截图装进浏览器窗口：左上红黄绿三灯、地址栏。shot 可以是一张或几张（同页上下段，按顺序竖排）。
    crop=(x,y,w,h) 以截图 CSS 像素计，只用于单张。"""
    allmeta = json.loads((SHOTS / "meta.json").read_text())
    shots = [shot] if isinstance(shot, str) else list(shot)
    pad, bar, gap = 22, 46, 14
    parts, boxes, y = [], {}, 0.0
    iw = 0.0
    for sh_ in shots:
        meta = allmeta[sh_]
        sw, shh = meta["w"], meta["h"]
        cx, cy, cw, ch = crop or (0, 0, sw, shh)
        k = (width / cw) if width else scale
        w_, h_ = cw * k, ch * k
        iw = max(iw, w_)
        parts.append(f"<div class='a' style='left:{pad}px;top:{bar + pad + y:.1f}px;width:{w_:.1f}px;height:{h_:.1f}px;overflow:hidden'>"
                     f"<img class='a' src='{(SHOTS / f'{sh_}.png').as_uri()}' style='left:{-cx * k:.1f}px;top:{-cy * k:.1f}px;width:{sw * k:.1f}px;height:{shh * k:.1f}px'></div>")
        for b in meta["boxes"]:
            boxes[b["mark"]] = [((r["x"] - cx) * k + 10 + pad, (r["y"] - cy) * k + 10 + bar + pad + y, r["w"] * k, r["h"] * k) for r in b["rects"]]
        y += h_ + gap
    ih = y - gap
    W, H = iw + pad * 2, ih + pad * 2 + bar
    dots = "".join(f"<div class='a' style='left:{16 + i * 22}px;top:16px;width:14px;height:14px;border-radius:50%;background:{c}'></div>" for i, c in enumerate(("#FF5F57", "#FEBC2E", "#28C840")))
    addr = (f"<div class='a' style='left:96px;right:20px;top:10px;height:26px;border-radius:13px;background:#fff;border:1px solid #d8d4cc'>"
            f"<div class='ui a' data-zone='ui' style='left:14px;top:5px;font-size:13px;color:#6b645c;white-space:nowrap'>{url}</div></div>")
    add(name, W + 40, H + 40, f"<div class='a' style='left:10px;top:10px;width:{W}px;height:{H}px;border-radius:12px;background:#fff;overflow:hidden;"
        f"box-shadow:5px 10px 14px rgba(40,30,20,.32),0 0 0 1px rgba(0,0,0,.12)'>"
        f"<div class='a' style='left:0;top:0;width:100%;height:{bar}px;background:#ebeef1;border-bottom:1px solid #d9dde2'></div>{dots}{addr}{''.join(parts)}</div>", kind="clip")
    A[name]["marks"] = boxes
    return A[name]


def clips():
    clip("clip_title", ["oa-title", "oa-intro"], "openai.com/index/introducing-gpt-live-1-2", width=640)


def build(job, out: Path, prefix: str):
    global JOB, OUT, PREFIX
    JOB, OUT, PREFIX = job, out, prefix
    bench()
    phone()
    screens()
    small_bits()
    roadmap()
    clips()
    import importlib
    for m in ('assets2', 'assets3', 'assets4', 'assets5', 'assets6'):
        try:
            mod = importlib.import_module(m)
        except ModuleNotFoundError:
            continue
        mod.build()
    return A
