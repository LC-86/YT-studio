"""卡 08 素材：U-E（样片 v9 原样引用）、U-F、U-G（P18–P32）。"""

from __future__ import annotations

import math

from PIL import Image

from make07_lib import BASE_CSS
from v5_lib import (CORAL, EP, HL, HW, ILL, INK, OUT, SCALE, SVG, Asset, DIV, R, T, arrow, check, hand, ink, loop, path, strip, wave, wob)

LAYOUT_V9 = EP / "sample-p18-p22/art/b2/data/layout.json"
SHIFT = [3000, 2300]

# ================================================================ U-E：样片 v9 定稿原样沿用（素材和元素源数据引用，图拷进 files/）

U_E = {
    "stopwatch": ["stopwatch"], "williams-cover": ["williams-cover"], "williams-name": ["williams-name"], "williams-note": ["williams-note"],
    "williams-contrast": ["williams-contrast"], "C-squares": ["C-squares"], "C-square-L": ["C-square-L"], "C-square-R": ["C-square-R"],
    "news-sheet": ["news-sheet"], "news-headline": ["news-headline"], "eye-line": ["eye-line"], "news-small": ["news-small"],
    "E-frame": ["E-frame"], "E-card1": ["E-card1"], "E-card2": ["E-card2"], "E-card3": ["E-card3"], "E-guides": ["E-guides"],
    "E-icons": ["E-icons"], "E-title1": ["E-title1"], "E-title2": ["E-title2"], "E-title3": ["E-title3"], "E-equals": ["E-equals"],
    "E-eyepath": ["E-eyepath"], "E-question": ["E-question"], "A-guide": ["A-guide"], "A-card2": ["A-card2-ring"], "A-card3": ["A-card3-ring"],
    "A-card1": ["A-card1-wrap"],
}
for aid, els in U_E.items():
    a = Asset(aid, 0, 0, nature="样片 v9 定稿原样沿用（引用）", screen=["见样片制作卡"])
    a.ref(LAYOUT_V9, els, shift=SHIFT, note="样片 v9 定稿（主编认可），坐标整体平移 (+3000, +2300) 放进全片画布；路径类元素由底座画，图在 files/")

# ================================================================ U-F

a = strip("F-rams", 700, 180, [R("quote", "Less, but " + HW("better.", "hl-better"), 1.6, size=64), R("by", "— Dieter Rams", 0.7, size=26)],
          seed=701, screen=["Less, but better.", "— Dieter Rams"], box=[4940, 4283, 5640, 4463])
a.hl("hl-better")

# F-mini：淡复印小样页（标题、一句说明、一个按钮——都画成字块，不写字）；贴纸 6 张做 3 帧贴满、3 帧撕掉；核心圈、问号贴纸各一层
a = Asset("F-mini", 390, 637, box=[5670, 4283, 6060, 4920], screen=["Illustration"], nature="示意（彩色小样页）")
a.page("page", "<div style='position:absolute;inset:0;background:#fff'></div>"
       "<div class='abs' style='left:30px;top:70px;width:240px;height:26px;border-radius:6px;background:#1B2A4A'></div>"
       "<div class='abs' style='left:30px;top:110px;width:200px;height:26px;border-radius:6px;background:#1B2A4A'></div>"
       "<div class='abs' style='left:30px;top:162px;width:250px;height:10px;border-radius:5px;background:#9CA3AF'></div>"
       "<div class='abs' style='left:30px;top:182px;width:210px;height:10px;border-radius:5px;background:#9CA3AF'></div>"
       "<div class='abs' style='left:30px;top:226px;width:150px;height:46px;border-radius:10px;background:#2563EB'></div>"
       "<div class='tag br' style='right:8px;bottom:8px;font-size:9px;padding:2px 5px'>Illustration</div>",
       css=BASE_CSS, ink="dark", seed=702, group="base")
STK = [(40, 300, CORAL, "SALE!"), (190, 330, HL, "NEW"), (90, 420, "#D3B68A", "HOT"), (230, 450, CORAL, "★"), (50, 530, HL, "WOW"), (200, 540, INK, "50%")]


def stk(i):
    x, y, c, t = STK[i]
    fg = "#fff" if c in (CORAL, INK) else INK
    return (f"<g transform='translate({x + 50} {y + 32}) rotate({(i * 29) % 30 - 15})'><rect x='-52' y='-30' width='104' height='60' rx='12' fill='{c}' stroke='#fff' stroke-width='6'/>"
            f"<rect x='-52' y='-30' width='104' height='60' rx='12' fill='none' stroke='{INK}' stroke-width='1.5'/>"
            f"<text y='10' text-anchor='middle' font-family='Marker' font-size='26' fill='{fg}'>{t}</text></g>")


for f, n in enumerate((2, 4, 6)):
    a.add(SVG(f"fill-{f + 1}", 390, 637, "".join(stk(i) for i in range(n))))
    a.html(f"fill-{f + 1}", group="frame:fill", role=f"贴满第 {f + 1} 帧（{n} 张）")
for f, n in enumerate((4, 2, 0)):
    a.add(SVG(f"tear-{f + 1}", 390, 637, "".join(stk(i) for i in range(n)) + ("<g/>" if n == 0 else "")))
    a.html(f"tear-{f + 1}", group="frame:tear", role=f"撕掉第 {f + 1} 帧（剩 {n} 张）")
a.add(SVG("core-ring", 390, 637, loop(160, 170, 150, 130, seed=31)))
a.add(SVG("q-sticker", 390, 637, f"<g transform='translate(320 590) rotate(8)'><rect x='-40' y='-34' width='80' height='68' rx='10' fill='#F5F0E4' stroke='#fff' stroke-width='5'/>"
          f"<rect x='-40' y='-34' width='80' height='68' rx='10' fill='none' stroke='{INK}' stroke-width='1.5'/>"
          f"<text y='18' text-anchor='middle' font-family='Kalam' font-weight='700' font-size='52' fill='{CORAL}'>?</text></g>"))
a.html("core-ring", role="核心圈（珊瑚）").html("q-sticker", group="state", role="换图态：角落多一张珊瑚问号贴纸（叠在页上）")

strip("F-jobs", 700, 424, [
    R("line1", "every border", 1, size=54), R("line2", "every color", 1, size=54), R("line3", "every gap", 1, size=54),
    R("line3", "should have a job", 1, size=54),
], seed=703, screen=["every border", "every color", "every gap", "should have a job"], box=[4940, 4496, 5640, 4920], pad=(30, 22, 30, 22))

a = strip("F-rule", 1120, 90, [R("t", "Can't say what it's for? " + HW("Delete it.", "hl-delete"), 1, size=46)], seed=704,
          screen=["Can't say what it's for? Delete it."], box=[6540, 4275, 7660, 4365])
a.hl("hl-delete")

a = Asset("F-phones", 620, 539, box=[6540, 4398, 7160, 4937], screen=["Illustration"], nature="示意（彩色耳机商品页，自己生成）")
a.page("page", f"""<div style='position:absolute;inset:0;background:#fff'></div>
<svg class='abs' style='left:30px;top:40px' width='250' height='250' viewBox='0 0 190 190'><rect width='190' height='190' rx='12' fill='#FDEBD9'/>
 <path d='M45 110 V90 a50 50 0 0 1 100 0 V110' fill='none' stroke='#2F4A6D' stroke-width='9' stroke-linecap='round'/>
 <rect x='32' y='100' width='30' height='52' rx='12' fill='#E2683C'/><rect x='128' y='100' width='30' height='52' rx='12' fill='#E2683C'/></svg>
<div class='abs' style='left:310px;top:60px;width:200px;height:20px;border-radius:5px;background:#3B4252'></div>
<div class='abs' style='left:310px;top:92px;width:150px;height:20px;border-radius:5px;background:#3B4252'></div>
<div class='abs' style='left:310px;top:140px;font:800 30px Inter;color:#1B2A4A'>$</div>
<div class='abs' style='left:336px;top:148px;width:70px;height:18px;border-radius:4px;background:#8E949E'></div>
<div class='abs' style='left:310px;top:200px;width:200px;height:9px;border-radius:5px;background:#C2C7CF'></div>
<div class='abs' style='left:310px;top:218px;width:170px;height:9px;border-radius:5px;background:#C2C7CF'></div>
<div class='abs' style='left:310px;top:258px;width:170px;height:48px;border-radius:10px;background:#E2683C'></div>
<div class='abs' style='left:30px;top:330px;width:480px;height:9px;border-radius:5px;background:#D5D9E0'></div>
<div class='abs' style='left:30px;top:350px;width:420px;height:9px;border-radius:5px;background:#D5D9E0'></div>
<div class='tag br' style='right:8px;bottom:8px;font-size:9px;padding:2px 5px'>Illustration</div>""", css=BASE_CSS, ink="dark", seed=705)

# F-attn：中黑细框竖条，填充（小炸橘，T8）从底边对齐缩短三档，百分比各一层
a = Asset("F-attn", 440, 539, box=[7220, 4398, 7660, 4937], screen=["attention", "100%", "40%", "32%", "(illustration)"], nature="示意图")
FX, FY, FW, FH = 150, 70, 140, 380
a.add(T("frame", 40, 12, 360, 50, "attention", size=36, align="center"))
a.add(SVG("frame", 440, 539, f"<rect x='{FX}' y='{FY}' width='{FW}' height='{FH}' rx='6' fill='none' stroke='{INK}' stroke-width='3'/>"))
a.add(T("frame", 40, 505, 360, 28, "(illustration)", cls="sn", size=14, align="center", color="#6E675C"))
for p in (100, 40, 32):
    hh = (FH - 12) * p / 100
    a.add(SVG(f"fill-{p}", 440, 539, f"<rect x='{FX + 6}' y='{FY + FH - 6 - hh:.1f}' width='{FW - 12}' height='{hh:.1f}' rx='3' fill='{CORAL}' opacity='.9'/>"))
    a.add(T(f"pct-{p}", 300, FY + FH - 6 - hh - 22, 130, 44, f"{p}%", size=34))
a.html("frame", role="细框 + attention + (illustration)")
for p in (100, 40, 32):
    a.html(f"fill-{p}", group="frame:fill", role=f"填充 {p}%")
for p in (100, 40, 32):
    a.html(f"pct-{p}", group="frame:pct", role=f"数字 {p}%")

a = Asset("F-marquee", 620, 57, box=[6540, 4398, 7160, 4455], screen=["SALE · SALE · SALE"], nature="示意（跑马灯横条）")
for f in range(4):
    off = -f * 52
    a.add(DIV(f"f{f + 1}", 0, 0, 620, 57, f"<div style='position:absolute;left:{off}px;top:0;white-space:nowrap;font:400 34px/57px Marker;color:#F5F0E4;letter-spacing:.04em'>"
              + " · ".join(["SALE"] * 10) + "</div>", f"background:{CORAL};overflow:hidden;border-top:3px solid {INK};border-bottom:3px solid {INK}"))
    a.html(f"f{f + 1}", group="frame:marquee", role=f"左移第 {f + 1} 帧")

a = Asset("F-timer", 280, 98, box=[6860, 4757, 7140, 4855], screen=["00:59:59"], nature="示意（倒计时贴纸）")
a.add(DIV("sticker", 6, 6, 268, 86, "", f"background:{HL};border:4px solid #fff;outline:2px solid {INK};border-radius:14px;transform:rotate(-3deg)"))
a.html("sticker", role="贴纸底（弹出）")
for f, t in enumerate(("00:59:59", "00:59:58", "00:59:57", "00:59:56")):
    a.add(T(f"d{f + 1}", 14, 10, 252, 78, t, cls="mn", size=46, extra="font-weight:800;transform:rotate(-3deg)", align="center"))
    a.html(f"d{f + 1}", group="frame:digits", role=f"数字第 {f + 1} 帧")

# F-lumina：深色主角页 B2 印刷（印样深色 ≤ 62%）；五层装饰是 F-deco（同框对齐），这里的底页只有标题、说明、按钮、三个特点
LUMINA_CSS = """
.lu{position:absolute;inset:0;background:#141826;color:#E8EAF0}
.lu .feat{width:200px;height:96px;border-radius:10px;background:#DDE1EA;padding:12px 14px}
"""


def lumina_core():
    feats = "".join("<div class='feat'><div style='width:26px;height:26px;border-radius:7px;background:#2B3145'></div>"
                    "<div style='height:7px;width:120px;border-radius:4px;background:#8A91A3;margin-top:12px'></div>"
                    "<div style='height:7px;width:90px;border-radius:4px;background:#A9AFBD;margin-top:8px'></div></div>" for _ in range(3))
    return f"""<div class='lu'>
<div class='abs row' style='left:26px;top:18px;gap:9px'><div style='width:22px;height:22px;border-radius:6px;background:#E8EAF0'></div><div style='font:800 19px Inter'>Lumina</div></div>
<div class='abs' style='left:26px;top:96px;width:560px;font:800 38px/1.08 Inter;letter-spacing:-.015em'>Build the future of work with AI</div>
<div class='abs' style='left:26px;top:190px;width:430px;height:9px;border-radius:5px;background:#7C8396'></div>
<div class='abs' style='left:26px;top:208px;width:360px;height:9px;border-radius:5px;background:#7C8396'></div>
<div class='abs row' style='left:26px;top:244px;gap:12px'><div style='width:140px;height:42px;border-radius:9px;background:#E8EAF0'></div>
 <div style='width:124px;height:42px;border-radius:9px;border:1.5px solid #E8EAF0'></div></div>
<div class='abs row' style='left:26px;top:318px;gap:16px'>{feats}</div>
<div class='tag br dark'>Illustration</div></div>"""


a = Asset("F-lumina", 740, 540, box=[8140, 4340, 8880, 4880], screen=["Lumina", "Illustration"], nature="示意（Lumina 示意页，自己生成；B2 深色印样）")
a.note = "底页 = 删后的样子（标题、说明、按钮、三个特点）；删前的五样装饰是 F-deco 的五层，叠上去就是删前版本。after 态与底页同图，F14 换图时不跳"
a.page("page", lumina_core(), css=LUMINA_CSS, ink="dark", seed=711)
a.page("after", lumina_core(), css=LUMINA_CSS, ink="dark", seed=711, group="state")
a.page("faded", lumina_core(), css=LUMINA_CSS, ink="faded", seed=711, group="state")

# F-deco：五层装饰（假按钮、乱配色、背景渐变、多余边框、灰色小字），透明底 HTML 照同一套印法印出，和 Lumina 底页对齐
DECO = {
    "deco-1-fake-button": "<div class='abs' style='left:62px;top:56px;font:700 12px/1 Inter;letter-spacing:.08em;color:#fff;border:1.5px solid #fff;border-radius:999px;padding:7px 14px;background:rgba(255,255,255,.18)'>✦ NEW · Try it</div>",
    "deco-2-random-colors": "".join(f"<div class='abs' style='left:{62 + 216 * k}px;top:366px;width:26px;height:26px;border-radius:7px;background:{c}'></div>"
                                    for k, c in enumerate(("#F59E0B", "#22C55E", "#EC4899"))),
    "deco-3-background-gradient": "<div class='abs' style='left:36px;top:36px;width:668px;height:280px;background:radial-gradient(ellipse 60% 70% at 80% 10%,rgba(190,180,255,.55),transparent 70%),radial-gradient(ellipse 50% 60% at 10% 90%,rgba(120,220,255,.35),transparent 70%)'></div>",
    "deco-4-extra-borders": "".join(f"<div class='abs' style='left:{54 + 216 * k}px;top:346px;width:212px;height:108px;border:3px double #F5F5F5;border-radius:14px'></div>" for k in range(3)),
    "deco-5-tiny-gray-text": "<div class='abs' style='left:62px;top:466px;width:560px;font:400 8.5px/1.3 Inter;color:#B8BEC9'>"
                             + "▪▪▪▪▪ ▪▪▪ ▪▪▪▪▪▪ ▪▪▪▪ ▪▪▪▪▪ ▪▪ ▪▪▪▪▪▪▪ ▪▪▪ ▪▪▪▪ ▪▪▪▪▪ " * 3 + "</div>",
}
a = Asset("F-deco", 740, 540, box=[8140, 4340, 8880, 4880], nature="示意（Lumina 删前的五样装饰，每样一层）")


def deco_layer(html_):
    import v5_lib as L

    def fn(W, H):
        raw = L.WORK / "raw" / "F-deco" / f"{len(html_)}-{html_[:20].encode().hex()}.png"
        L.shoot(L.html_doc(740, 540, html_, css=BASE_CSS, clear=True), 740, 540, raw, L.WORK / "html" / "F-deco")
        im = Image.open(raw).convert("RGBA")
        return L.mb.print_b2(im, 713)
    return fn


for name, html_ in DECO.items():
    a.pil(name, deco_layer(html_), role=name.split("-", 2)[2].replace("-", " "))

FT = [("fake button", 60, 82), ("random colors", 140, 380), ("background gradient", 210, 150), ("extra borders", 290, 420), ("tiny gray text", 370, 470)]
parts = []
for k, (t, ty, py) in enumerate(FT):
    parts.append((f"tag-{k + 1}", hand(t, 40, ty, 26) + arrow([(36, ty - 8), (14, (ty + py) / 2 - 4), (2, py * 0 + ty - 4)], seed=40 + k, sw=3, head=10)))
ink("F-tags", 360, 540, parts, screen=[t for t, _, _ in FT], box=[8900, 4340, 9260, 4880])

strip("F-guess", 740, 53, [R("t", "What do you think we'll lose?", 1, size=30)], seed=721, pad=(14, 4, 14, 4),
      screen=["What do you think we'll lose?"], box=[8140, 4275, 8880, 4328])
a = strip("F-kept", 360, 540, [
    R("l1", "headline ✓", 1, size=40), R("l2", "subtitle ✓", 1, size=40), R("l2", "buttons ✓", 1, size=40),
    R("l3", "three features ✓", 1, size=40), R("l4", HW("— nothing lost", "hl-lost"), 1.1, size=40),
], seed=722, screen=["headline ✓", "subtitle ✓", "buttons ✓", "three features ✓", "— nothing lost"], box=[8900, 4340, 9260, 4880], pad=(22, 26, 18, 26))
a.hl("hl-lost")

# ================================================================ U-G

ink("G-bracket", 90, 400, [("bracket", path(wob([(14, 8), (40, 14), (44, 200), (66, 206), (44, 212), (40, 390), (14, 394)], 51, 1.0), CORAL, 4.5)
                            + hand("how it's built", 82, 330, 24, rot=-90))], screen=["how it's built"], box=[5160, 2760, 5250, 3160])
strip("G-who", 530, 70, [R("t", "who it's built for", 1, size=38)], seed=731, screen=["who it's built for"], box=[5230, 3300, 5760, 3370])

a = Asset("G-vig", 360, 327, box=[7560, 2733, 7920, 3060], screen=["Massimo Vignelli", "designed the NYC subway map"], nature="示意（名片，肖像是线稿）")
a.paper("news", seed=741)
a.add(SVG("portrait", 360, 327, f"<g fill='none' stroke='{INK}' stroke-width='3' stroke-linecap='round' stroke-linejoin='round'>"
          + path(wob([(140, 150), (128, 100), (150, 56), (206, 50), (234, 92), (226, 148), (196, 176), (162, 176)], 61, 1.0, closed=True), INK, 3)
          + f"<circle cx='166' cy='108' r='15' fill='none' stroke='{INK}' stroke-width='3'/><circle cx='206' cy='108' r='15' fill='none' stroke='{INK}' stroke-width='3'/>"
          + path("M181 108 L191 108", INK, 3) + path(wob([(170, 146), (188, 150), (204, 144)], 62, 0.5), INK, 3)
          + path(wob([(110, 222), (140, 186), (226, 186), (256, 222)], 63, 1.0), INK, 3) + "</g>"))
a.add(T("name", 20, 232, 320, 44, "Massimo Vignelli", size=34, align="center"))
a.add(T("role", 20, 278, 320, 36, "designed the NYC subway map", size=22, align="center"))
a.html("portrait", role="肖像线稿").html("name", role="名字").html("role", role="身份一行（逐字擦出）")

a = Asset("G-subway", 360, 285, box=[7560, 3085, 7920, 3370], screen=["Illustration"], nature="示意（地铁线路线稿，自己画）")
a.paper("news", seed=751)
LINES = [(CORAL, [(30, 60), (130, 60), (180, 110), (330, 110)]), (INK, [(40, 240), (40, 150), (120, 70), (220, 70), (300, 30)]),
         (CORAL, [(60, 200), (170, 200), (230, 140), (330, 240)])]
for k, (c, pts) in enumerate(LINES):
    d = "M" + " L".join(f"{x} {y}" for x, y in pts)
    dots = "".join(f"<circle cx='{x}' cy='{y}' r='6' fill='#F5F0E4' stroke='{INK}' stroke-width='2.5'/>" for x, y in pts[1:-1])
    a.add(SVG(f"line-{k + 1}", 360, 285, path(d, c, 9) + dots))
a.add(ILL("ill", 282, 264))
for k in range(3):
    a.html(f"line-{k + 1}", role=f"第 {k + 1} 条线路（描出）")
a.html("ill")

strip("G-3q-head", 540, 66, [R("t", "answer three questions", 1, size=36)], seed=761, screen=["answer three questions"], box=[6990, 2733, 7530, 2799])

a = Asset("G-3q", 540, 555, box=[6990, 2815, 7530, 3370], screen=["What is it?", "Who is it for?", "Where is it used?"], nature="屏显字（问题卡）")
a.note = "制作卡写各 720×200，素材框只有 540×555，按各 540×175 出（三张竖排，间距 15）；每张单独成图，at 是摆位"
for k, q in enumerate(("What is it?", "Who is it for?", "Where is it used?")):
    sub = Asset(f"G-3q-card-{k + 1}", 540, 175, reg=False)
    sub.paper("news", seed=771 + k)
    sub.add(T("n", 20, 18, 60, 140, str(k + 1), size=64, color=CORAL))
    sub.add(T("q", 90, 18, 430, 140, q, size=50))
    sub.html("n").html("q")
    a.layers.append({"name": f"card-{k + 1}", "kind": "sub", "sub": sub, "group": "layer", "at": (0, k * 190), "role": q})
a.add(SVG("stamp-q", 540, 555, "".join(f"<g transform='translate(470 {k * 190 + 88}) rotate(-12)'><circle r='38' fill='none' stroke='{CORAL}' stroke-width='5'/>"
                                      f"<text y='22' text-anchor='middle' font-family='Kalam' font-weight='700' font-size='60' fill='{CORAL}'>?</text></g>" for k in range(3))))
a.html("stamp-q", group="state", role="回访用的问号印章（三张卡各一个）")

a = Asset("G-med", 540, 555, box=[9090, 2750, 9630, 3305], screen=["3 times a day · after meals · 1 tablet", "Illustration"], nature="示意（药袋线稿）")
a.add(SVG("bag", 540, 555, f"<path d='{wob([(40, 70), (500, 66), (504, 540), (36, 544)], 81, 1.2, closed=True)}' fill='#FBFAF6' stroke='{INK}' stroke-width='4'/>"
          + path(wob([(40, 70), (80, 30), (460, 28), (500, 66)], 82, 1.0), INK, 4) + "".join(path(f"M{x} 36 L{x - 20} 66", INK, 2.5) for x in range(110, 470, 40))
          + f"<rect x='80' y='110' width='380' height='40' rx='6' fill='none' stroke='{INK}' stroke-width='3'/>"
          + path("M110 130 L300 130", INK, 7)))
a.add(T("dose", 70, 190, 400, 260, "3 times a day · after meals · 1 tablet", cls="sn", size=56, extra="font-weight:800;line-height:1.1", align="center"))
a.add(ILL("bag", 460, 526))
a.html("bag", group="base", role="药袋线稿（白底）").html("dose", role="剂量标签（粗黑大字，单独放大）")

strip("G-dose", 540, 66, [R("t", "patient: must read it", 1, size=36)], seed=791, screen=["patient: must read it"], box=[9090, 3321, 9630, 3387])

a = Asset("G-chip", 540, 555, box=[9200, 2750, 9740, 3305], screen=["NEW FLAVOR!", "Extra crunchy", "Illustration"], nature="示意（薯片袋，只用小炸橘和荧光黄）")
a.add(DIV("bag", 0, 0, 540, 555, f"""<svg width='540' height='555' viewBox='0 0 540 555' style='position:absolute;left:0;top:0'>
<path d='M60 40 L480 40 L500 70 L470 280 L500 500 L480 525 L60 525 L40 500 L70 280 L40 70 Z' fill='{CORAL}' stroke='{INK}' stroke-width='4' stroke-linejoin='round'/>
<path d='M60 40 L480 40 L500 70 L40 70 Z' fill='#B95F42'/><path d='M40 500 L500 500 L480 525 L60 525 Z' fill='#B95F42'/>
<path d='M70 300 L140 230 L200 280 L280 180 L360 260 L470 200 L470 360 L70 360 Z' fill='{HL}' stroke='{INK}' stroke-width='3'/>
<g transform='translate(390 140) rotate(14)'><path d='M0 -70 L18 -30 L64 -38 L34 -4 L58 38 L12 26 L0 70 L-12 26 L-58 38 L-34 -4 L-64 -38 L-18 -30 Z' fill='{HL}' stroke='{INK}' stroke-width='3'/></g>
</svg>
<div class='L' style='left:80px;top:96px;width:260px;font:400 50px/1 Marker;color:#FFF7E6;transform:rotate(-6deg)'>NEW FLAVOR!</div>
<div class='L' style='left:110px;top:390px;width:330px;font:400 38px/1 Marker;color:{INK};text-align:center'>Extra crunchy</div>
<div class='ill' style='left:410px;top:492px;color:#FFF7E6'>Illustration</div>"""))
a.html("bag", role="薯片袋（静止）")


def chip_frame(rot, dx, flash=False):
    def fn(W, H):
        im = Image.open(OUT / "G-chip" / "bag.png").convert("RGBA")
        if flash:
            from PIL import ImageEnhance
            rgb = ImageEnhance.Brightness(im.convert("RGB")).enhance(1.12).convert("RGBA")
            rgb.putalpha(im.split()[-1])
            im = rgb
        out = Image.new("RGBA", im.size, (0, 0, 0, 0))
        r = im.rotate(rot, resample=Image.BICUBIC, center=(im.width / 2, im.height * 0.95))
        out.paste(r, (dx, 0), r)
        return out
    return fn


for k, (rot, dx, fl) in enumerate(((4, -8, False), (-4, 8, True), (2, -4, False)), 1):
    a.pil(f"wobble-{k}", chip_frame(rot, dx, fl), group="frame:wobble", role=f"晃动第 {k} 帧" + ("（闪一下）" if fl else ""))

a = strip("G-eye", 540, 66, [], seed=801, screen=["shopper: must notice it", "1 sec"], box=[9200, 3321, 9740, 3387], layers=False)
a.add(T("t", 14, 6, 380, 54, "shopper: must notice it", size=32))
a.add(SVG("eye", 540, 66, path("M400 46 L430 20 L455 44 L480 18", CORAL, 3.5, dash="7 6") + hand("1 sec", 482, 50, 26)))
a.html("eye", role="珊瑚眼动虚线 + 1 sec").html("t", role="小纸条字")

a = Asset("G-vs", 1120, 21, box=[8620, 2725, 9740, 2746], screen=["people", "moment"], nature="珊瑚色手画（对照线和手写字），荧光笔两段各一层")
a.note = "素材框只有 21 高：手写字 19 号，对照线在中间"
a.add(T("hl-people", 120, 0, 120, 21, HW("people", "hl-people"), cls="hd", size=19, color=CORAL, align="center"))
a.add(T("hl-moment", 880, 0, 120, 21, HW("moment", "hl-moment"), cls="hd", size=19, color=CORAL, align="center"))
a.add(SVG("line", 1120, 21, path(wob([(260, 11), (560, 10), (860, 11)], 91, 0.6), CORAL, 3) + path("M560 2 L560 19", CORAL, 3)))
a.hl("hl-people").hl("hl-moment")
a.html("line", role="对照线").html("hl-people", role="手写 people").html("hl-moment", role="手写 moment")

a = strip("G-factors", 1120, 90, [], seed=811, screen=["the style depends on…", "positioning", "audience", "state of mind"], box=[10220, 2725, 11340, 2815], layers=False)
a.add(T("head", 16, 8, 330, 74, "the style depends on…", size=30))
for k, (w, x) in enumerate((("positioning", 360), ("audience", 620), ("state of mind", 840))):
    a.add(T(f"w{k + 1}", x, 8, 250 if k != 1 else 200, 74, w, size=40))
a.html("head", role="表头 the style depends on…")
for k, w in enumerate(("positioning", "audience", "state of mind")):
    a.html(f"w{k + 1}", role=w)

# G-medai：深色主角页 B2 印刷（印样深色 ≤ 62%），3D 人体 4 帧、99% 横幅一层、淡复印版
MEDAI_CSS = """
.md{position:absolute;inset:0;background:linear-gradient(180deg,transparent 420px,#DCE9FB 420px),linear-gradient(160deg,#0B3D91,#1565D8 55%,#0E4FB8);color:#F3F8FF}
"""


def body3d(rot):
    """3D 人体：线框人形，按转角压扁左右"""
    s = abs(math.cos(rot))
    cx = 160
    sk = f"transform='translate({cx} 0) scale({max(s, 0.35):.2f} 1) translate({-cx} 0)'"
    return (f"<svg class='abs' style='left:400px;top:60px' width='320' height='380' viewBox='0 0 320 380'><g {sk} fill='none' stroke='#7DE3FF' stroke-width='3'>"
            f"<ellipse cx='160' cy='50' rx='30' ry='36'/><path d='M110 100 Q160 84 210 100 L222 230 L196 236 L190 370 L166 370 L160 250 L154 370 L130 370 L124 236 L98 230 Z'/>"
            f"<path d='M110 100 L70 210 M210 100 L250 210' stroke-width='3'/><ellipse cx='160' cy='160' rx='46' ry='12' opacity='.6'/><ellipse cx='160' cy='220' rx='40' ry='10' opacity='.6'/></g></svg>")


def medai_page(rot=0.0, banner=False, show_body=True):
    return f"""<div class='md'>
<div class='abs row' style='left:26px;top:18px;gap:9px'><div style='width:22px;height:22px;border-radius:50%;border:3px solid #E6E9EF'></div><div style='font:800 21px Inter'>MediAI</div></div>
<div class='abs' style='left:26px;top:90px;width:360px;font:800 34px/1.1 Inter'>Your health, powered by AI</div>
<div class='abs' style='left:26px;top:180px;width:320px;height:9px;border-radius:5px;background:#8FB8F5'></div>
<div class='abs' style='left:26px;top:198px;width:260px;height:9px;border-radius:5px;background:#8FB8F5'></div>
<div class='abs' style='left:26px;top:236px;width:150px;height:42px;border-radius:9px;background:#22D3EE'></div>
<div class='abs' style='left:26px;top:310px;width:340px;height:110px;border-radius:10px;background:rgba(255,255,255,.16);border:1.5px solid rgba(255,255,255,.35)'></div>
{body3d(rot) if show_body else ''}
<div class='abs' style='left:26px;top:432px;font:600 13px Inter;color:#1E3A6E'>hypothetical · Illustration</div></div>"""


a = Asset("G-medai", 740, 539, box=[10220, 2848, 10960, 3387], screen=["MediAI", "99% AI accuracy", "hypothetical · Illustration"],
          nature="示意（假设的 MediAI 页面，自己生成；B2 深色印样）")
a.note = "底页不含 3D 人体；人体 4 帧和 99% 横幅各自成层（同框对齐，透明底照同一套印法印出）"
a.page("page", medai_page(show_body=False), css=MEDAI_CSS, ink="dark", seed=821)


def medai_overlay(html_, seed):
    import v5_lib as L

    def fn(W, H):
        raw = L.WORK / "raw" / "G-medai" / f"ov-{seed}.png"
        L.shoot(L.html_doc(740 - 72, 539 - 72, html_, css=BASE_CSS + MEDAI_CSS.replace("background:linear-gradient(180deg,#10151F 0,#10151F 420px,#D5DBE6 420px)", "background:transparent"), clear=True),
                740 - 72, 539 - 72, raw, L.WORK / "html" / "G-medai")
        im = Image.open(raw).convert("RGBA")
        out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        pr = L.mb.print_b2(im, seed)
        out.paste(pr, (72, 72), pr)
        return out
    return fn


for k, rot in enumerate((0, 0.9, 1.6, 2.3), 1):
    a.pil(f"body-{k}", medai_overlay(f"<div style='position:absolute;inset:0'>{body3d(rot)}</div>", 830 + k), group="frame:body", role=f"3D 人体第 {k} 帧")
a.pil("banner", medai_overlay("<div class='abs' style='left:380px;top:20px;width:270px;height:56px;border-radius:10px;background:#F2F4F8;color:#10151F;"
                              "font:800 26px/56px Inter;text-align:center;box-shadow:0 0 0 3px #10151F'>99% AI accuracy</div>", 835), role="99% AI accuracy 横幅（换图态出现）")
a.page("faded", medai_page(), css=MEDAI_CSS, ink="faded", seed=821, group="state")

a = Asset("G-patient", 350, 335, box=[10990, 2848, 11340, 3183], nature="示意线稿（皱眉、捂着手机）")
a.add(SVG("patient", 350, 335, path(wob([(130, 120), (120, 70), (150, 34), (200, 34), (226, 76), (216, 122), (176, 146)], 101, 1.0, closed=True), INK, 3.5)
          + path("M150 70 L168 76 M192 76 L210 70", INK, 3) + "<circle cx='160' cy='88' r='3.5' fill='#26231F'/><circle cx='200' cy='88' r='3.5' fill='#26231F'/>"
          + path(wob([(162, 118), (180, 112), (198, 118)], 102, 0.4), INK, 3)
          + path(wob([(120, 170), (176, 150), (232, 170), (250, 320)], 103, 1.0), INK, 3.5) + path(wob([(120, 170), (100, 320)], 104, 1.0), INK, 3.5)
          + path(wob([(232, 180), (262, 120), (236, 92)], 105, 1.0), INK, 3.5)
          + f"<rect x='222' y='70' width='30' height='52' rx='6' transform='rotate(14 237 96)' fill='#F5F0E4' stroke='{INK}' stroke-width='3'/>"
          + path("M262 64 L276 50 M268 82 L286 78", CORAL, 3)))
a.html("patient", role="病人线稿")

ink("G-strike", 740, 539, [("strike-1", path(wob([(420, 120), (700, 430)], 111, 2), CORAL, 6)), ("strike-2", path(wob([(390, 70), (690, 40)], 112, 2), CORAL, 6))],
    box=[10220, 2848, 10960, 3387])

strip("G-needs", 350, 180, [R("l1", "Emergency number", 1, size=34), R("l2", "Nearest doctor →", 1, size=34)], seed=841,
      screen=["Emergency number", "Nearest doctor →"], box=[10990, 3207, 11340, 3387], pad=(18, 16, 18, 16))
