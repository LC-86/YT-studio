"""卡 08 素材：制作卡 2.2 节沿用的 34 项。

- 样片 v9 已做好的（开头拼贴 O-*、A-backing、清单便签、A-key、长尾夹、E-guides-note）：引用样片布局的元素源数据（ref.json），图拷进 files/。
- v4 素材（《素材交接.md》的文件）：照 2.2 节转成 B2 印法（T4：网页印样两色、样页淡复印），按显示尺寸出图；
  原图比例和显示框差得多的，按原图比例放进框里居中（不拉伸）。2.2 节要另出的帧（门 4 帧、状态灯 3 帧、打字 3 帧、呼吸 4 帧）
  和单独一层的小纸条、荧光笔、粗边框在这里一起做。
"""

from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

from make07_lib import BASE_CSS
from v5_lib import ASSETS, CORAL, EP, HL, INK, MEDIA, SCALE, SVG, Asset, DIV, T, hand, mb, path, wob

V4 = MEDIA / "episodes/02-impeccable/assets"
OPEN = EP / "sample-p18-p22/art/b2-open/data/layout.json"
V9 = EP / "sample-p18-p22/art/b2/data/layout.json"
OPEN_NOTE = "样片 art/b2-open 开头拼贴定稿，按 1/1.2 等比缩放后放进整张画布（制作卡 2.2 节）"
V9_NOTE = "样片 v9 定稿，整体平移 (+3000, +2300) 放进全片画布"

REFS = {
    "O-q": (OPEN, ["O-q"], OPEN_NOTE), "O-page": (OPEN, ["O-backing", "O-page-nightowl"], OPEN_NOTE),
    "O-copies": (OPEN, ["O-page-nightwatch", "O-page-pingpal"], OPEN_NOTE),
    "O-fg": (OPEN, ["O-fg-pencil-shadow", "O-fg-pencil", "O-fg-clip-shadow", "O-fg-clip"], OPEN_NOTE),
    "O-name": (OPEN, ["O-name1", "O-name2", "O-name3"], OPEN_NOTE), "O-brief": (OPEN, ["O-brief", "O-brief-clip-shadow", "O-brief-clip"], OPEN_NOTE),
    "O-watch": (OPEN, ["O-watch", "O-watch-note"], OPEN_NOTE), "O-star": (OPEN, ["O-star1", "O-star2"], OPEN_NOTE),
    "O-zigq": (OPEN, ["O-q-mark"], OPEN_NOTE), "O-backing": (OPEN, ["O-backing"], OPEN_NOTE),
    "A-backing": (V9, ["A-backing", "A-star"], V9_NOTE), "C-l-rest-board": (V9, ["C-l-rest-board"], V9_NOTE),
    "C-l-rest-1": (V9, ["C-l-rest-1"], V9_NOTE), "C-l2": (V9, ["C-l-rest-l2"], V9_NOTE + "；v4 便签原图 paper-C-l2.png 另拷一份"),
    "C-l-rest-4": (V9, ["C-l-rest-4"], V9_NOTE), "A-key": (V9, ["A-key", "A-fg-clip-shadow", "A-fg-clip"], V9_NOTE),
    "C-l-rest": (V9, ["C-l-rest"], V9_NOTE + "；v4 便签原图 paper-C-l1/l3/l4.png 另拷一份"), "A-fg-clip": (V9, ["A-fg-clip-shadow", "A-fg-clip"], V9_NOTE),
    "E-guides-note": (V9, ["E-guides-note"], V9_NOTE),
}
for aid, (lay, els, note) in REFS.items():
    a = Asset(aid, 0, 0, nature="样片定稿原样沿用（引用）")
    a.ref(lay, els, shift=None if lay == OPEN else [3000, 2300], note=note)
for aid, files in (("C-l2", ["paper-C-l2.png"]), ("C-l-rest", ["paper-C-l1.png", "paper-C-l3.png", "paper-C-l4.png"])):
    a = ASSETS[aid]
    for f in files:
        a.copy(f.removesuffix(".png"), V4 / f, group="state", resize=False, role="v4 便签原图（现有）")


# ---------------------------------------------------------------- v4 转 B2


def b2(im, seed, faded=False):
    return mb.print_b2(im, seed, ink=mb.FADED, grain=0.03) if faded else mb.print_b2(im, seed)


def contain(im, W, H):
    """按原图比例放进 W×H 居中（透明边），返回新图和摆放框"""
    s = min(W / im.width, H / im.height)
    r = im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS)
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ox, oy = (W - r.width) // 2, (H - r.height) // 2
    out.paste(r, (ox, oy), r)
    return out, (ox, oy, s)


def v4b2(name, seed, faded=False, crop=None):
    def fn(W, H):
        im = Image.open(V4 / f"{name}.png").convert("RGBA")
        if crop:
            x0, y0, x1, y1 = crop
            im = im.crop((round(x0 * im.width), round(y0 * im.height), round(x1 * im.width), round(y1 * im.height)))
        return contain(b2(im, seed, faded), W, H)[0]
    return fn


def find_color(im, rgb, tol=40):
    a = np.asarray(im.convert("RGB")).astype(int)
    m = (np.abs(a - np.array(rgb)).sum(-1) < tol)
    ys, xs = np.nonzero(m)
    return (xs.mean(), ys.mean(), max(np.ptp(xs), np.ptp(ys))) if len(xs) else None


def pulse(name, seed, rgb, scale, alpha, crop=None, glow=(34, 197, 94)):
    """在原图里找到那个彩色圆点，叠一层放大/变淡的同色光晕（默认状态灯绿），和底图同框对齐"""
    def fn(W, H):
        src = Image.open(V4 / f"{name}.png").convert("RGBA")
        if crop:
            x0, y0, x1, y1 = crop
            src = src.crop((round(x0 * src.width), round(y0 * src.height), round(x1 * src.width), round(y1 * src.height)))
        c = find_color(src, rgb)
        _, (ox, oy, s) = contain(src, W, H)
        out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        if c:
            cx, cy, d = (float(v) for v in c)
            r = max(6, d / 2 * scale) * s
            dr = ImageDraw.Draw(out)
            X, Y = ox + cx * s, oy + cy * s
            dr.ellipse((X - r, Y - r, X + r, Y + r), fill=(*glow, round(255 * alpha)))
            out = out.filter(ImageFilter.GaussianBlur(r * 0.25))
        return out
    return fn


def year_page(year):
    title = "Build faster with intelligent workflows"
    if year == "2022":
        body = (f"<div style='position:absolute;inset:0;background:radial-gradient(ellipse 80% 50% at 70% 10%,#E879F9,transparent 70%),linear-gradient(180deg,#4C1D95,#1E1B4B)'></div>"
                f"<div class='abs' style='left:22px;top:60px;width:240px;font:800 30px/1.1 Inter;color:#fff'>{title}</div>"
                "<div class='abs' style='left:22px;top:230px;width:140px;height:40px;border-radius:20px;background:#E879F9;box-shadow:0 0 30px #E879F9'></div>")
    elif year == "2025":
        body = (f"<div style='position:absolute;inset:0;background:#F3ECDD'></div><div class='abs' style='left:22px;top:30px;font:600 10px Inter;letter-spacing:.2em;color:#7A6E5A'>VOL. III · ESSAYS</div>"
                f"<div class='abs' style='left:22px;top:46px;width:250px;border-top:1px solid #7A6E5A'></div>"
                f"<div class='abs' style='left:22px;top:66px;width:250px;font:italic 400 30px/1.15 Georgia,serif;color:#2A2520'>{title}</div>"
                "<div class='abs' style='left:22px;top:250px;width:120px;height:36px;border:1.5px solid #2A2520'></div>")
    else:
        body = (f"<div style='position:absolute;inset:0;background:#FFF6DC'></div>"
                f"<div class='abs' style='left:22px;top:146px;width:240px;font:800 21px/1.12 Inter;color:#111'>{title}</div>"
                "<div class='abs' style='left:30px;top:40px;width:60px;height:60px;border-radius:50%;background:#FACC15;border:4px solid #111'></div>"
                "<div class='abs' style='left:120px;top:56px;width:80px;height:40px;background:#F472B6;border:4px solid #111;transform:rotate(10deg)'></div>"
                "<div class='abs' style='left:22px;top:260px;width:130px;height:38px;background:#FACC15;border:4px solid #111;box-shadow:5px 5px 0 #111'></div>")
    return body + "<div class='tag br' style='right:8px;bottom:8px;font-size:9px;padding:2px 5px'>Illustration</div>"


for year, box, seed in (("2022", [700, 1850, 1060, 2250], 1601), ("2025", [520, 1850, 880, 2250], 1602), ("2026", [910, 1850, 1270, 2250], 1603)):
    a = Asset(f"B1-{year}", 360, 400, box=box, screen=(["VOL. III · ESSAYS"] if year == "2025" else []) + ["Build faster with intelligent workflows", "Illustration"],
              nature=f"示意（v4 B1-{year}.png 的样页部分改成竖版淡复印件，同一示例标题）")
    a.page("page", year_page(year), css=BASE_CSS, ink="dark", seed=seed)  # v8：三个年代的网页是主角，彩色印
    if year == "2026":
        a.add(SVG("border", 360, 400, f"<rect x='44' y='176' width='264' height='88' fill='none' stroke='#111' stroke-width='6'/>"
                  + path("M308 182 L314 182 L314 270 L50 270 L50 264", "#111", 6)))
        a.html("border", role="粗边框（单独一层，按描线画出）")

a = Asset("B1-cyan", 670, 210, box=[2145, 2190, 2815, 2400], screen=["2022", "purple gradient + bright cyan", "Illustration"], nature="示意（v4 B1-cyan.png，B2 两色印）")
a.pil("page", v4b2("B1-cyan", 1611), group="base")

a = Asset("B2-ex", 1140, 400, box=[3320, 1740, 4460, 2140],
          screen=["Journeys worth remembering", "Make ideas tactile", "MUSIC MADE CLEAR", "See the patterns", "Every brick has a place", "Illustration"],
          nature="示意（v4 B2-ex1–5.png，B2 两色印，各缩到 210×330）")
a.note = "五张各 210×330 单独成图（全框大小、各自位置），一排五张，间距 22"


def ex_layer(k):
    def fn(W, H):
        im = b2(Image.open(V4 / f"B2-ex{k}.png").convert("RGBA"), 1620 + k)
        c, _ = contain(im, 210 * SCALE, 330 * SCALE)
        out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        out.paste(c, (round((8 + (k - 1) * 228) * SCALE), round(35 * SCALE)), c)
        return out
    return fn


for k in range(1, 6):
    a.pil(f"ex-{k}", ex_layer(k), role=f"范例 {k}")

a = Asset("C-norman", 280, 442, box=[5280, 2746, 5560, 3188], screen=["Don Norman", "paraphrase", "Illustration"], nature="示意（v4 C-norman.png 的 B2 版名片，肖像线稿）")
a.pil("card", v4b2("C-norman", 1631), group="base")
a.add(f"<div class='L ill' data-l='ill' style='left:22px;top:412px'>Illustration</div>")
a.html("ill", role="角上 Illustration 小字")

# D-door：门改竖版 470×600（从 v4 图裁出门），推拉 4 帧另出
DOOR_CROP = (0.17, 0.08, 0.53, 0.93)


def door_frame(k):
    def fn(W, H):
        im = b2(Image.open(V4 / "D-door.png").convert("RGBA"), 1641)
        x0, y0, x1, y1 = DOOR_CROP
        door = im.crop((round(x0 * im.width), round(y0 * im.height), round(x1 * im.width), round(y1 * im.height)))
        c, (ox, oy, s) = contain(door, W - 40, H - 40)
        out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        if k == 0:
            out.paste(c, (20, 20), c)
            return out
        # 1：往外拉（门不动，抖一下）；2、3：推开（门板往里转，横向变窄，露出门洞）
        sq = {1: 1.0, 2: 0.72, 3: 0.42}[k]
        dx = {1: 6, 2: 0, 3: 0}[k]
        hole = ImageDraw.Draw(out)
        if k >= 2:
            hole.rectangle((20 + 40, 20 + 30, 20 + c.width - 40, 20 + c.height - 4), fill=(38, 35, 31, 255))
        r = c.resize((max(1, round(c.width * sq)), c.height), Image.LANCZOS)
        out.paste(r, (20 + dx, 20), r)
        return out
    return fn


a = Asset("D-door", 470, 600, box=[3780, 4300, 4250, 4900], screen=["PUSH", "pull", "push", "Illustration"], nature="示意（v4 D-door.png 的门，B2 两色印，改竖版）")
a.note = "v4 原图右半的 pull / push 两个手写词，竖版里改成珊瑚色手写单独一层（words），压在门下半；PUSH 门牌另见 D-door-sign。4 帧：静止、往外拉（抖）、推开一半、推开"
a.pil("door", door_frame(0), group="base", role="门（静止）")
for k, role in ((1, "拉：门抖一下"), (2, "推开一半"), (3, "推开")):
    a.pil(f"open-{k}", door_frame(k), group="frame:open", role=role)
a.add(f"<div class='L ill' data-l='ill' style='left:380px;top:578px'>Illustration</div>")
a.html("ill")
a.add(SVG("words", 470, 600, hand("pull", 160, 420, 40, rot=-6) + hand("push", 240, 470, 40, rot=5)))
a.html("words", role="pull / push 珊瑚色手写（单独一层）")


def split_label(name, seed, label_crop, keep_crop):
    def base(W, H):
        im = b2(Image.open(V4 / f"{name}.png").convert("RGBA"), seed)
        x0, y0, x1, y1 = keep_crop
        part = im.crop((round(x0 * im.width), round(y0 * im.height), round(x1 * im.width), round(y1 * im.height)))
        c, _ = contain(part, W, round(H * 0.68))
        out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        out.paste(c, (0, 0), c)
        return out

    def label(W, H):
        src = Image.open(V4 / f"{name}.png").convert("RGBA")
        x0, y0, x1, y1 = label_crop
        part = src.crop((round(x0 * src.width), round(y0 * src.height), round(x1 * src.width), round(y1 * src.height)))
        c, _ = contain(part, W - 20, round(H * 0.3))
        news = Image.new("RGBA", (W - 10, round(H * 0.3) + 10), (239, 233, 216, 255))
        out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        out.paste(news, (5, round(H * 0.68) - 5))
        out.paste(c, (10, round(H * 0.68)), c)
        return out
    return base, label


for aid, word, box, seed, lab, keep in (("D-mug", "hold here", [3310, 4570, 3520, 4900], 1651, (0.55, 0.2, 0.95, 0.65), (0.1, 0.1, 0.565, 0.9)),
                                        ("D-chair", "sit", [3540, 4570, 3750, 4900], 1652, (0.6, 0.3, 0.92, 0.6), (0.1, 0.1, 0.6, 0.9))):
    a = Asset(aid, 210, 330, box=box, screen=[word], nature=f"示意（v4 {aid}.png 改竖版，B2 两色印）")
    base, label = split_label(aid, seed, lab, keep)
    a.pil("object", base, group="base", role="物件")
    a.pil("label", label, role=f"{word} 小纸条（单独一层）")

for aid, files, box, screen in (("D-rule1", ["D-rule1", "D-rule1-pressed"], [1720, 4350, 2840, 4535], ["looks clickable → clicks", "Get started", "Illustration"]),
                                ("D-rule2", ["D-rule2"], [1720, 4550, 2840, 4735], ["looks live → is live", "Server OK · 119 ms", "Illustration"]),
                                ("D-rule3", ["D-rule3"], [1720, 4750, 2840, 4935], ["looks typeable → types", "Illustration"])):
    a = Asset(aid, 1120, 185, box=box, screen=screen, nature=f"示意（v4 {aid}.png，B2 两色印，按原比例放进框里居中）")
    for k, f in enumerate(files):
        a.pil("page" if k == 0 else "pressed", v4b2(f, 1660 + k), group="base" if k == 0 else "state", role="原图" if k == 0 else "按下态")
a = ASSETS["D-rule2"]
for k, (sc, al) in enumerate(((1.0, 0.0), (1.8, 0.45), (1.4, 0.25)), 1):
    a.pil(f"light-{k}", pulse("D-rule2", 1661, (47, 160, 90), sc, al), group="frame:light", role=f"状态灯第 {k} 帧")
a = ASSETS["D-rule3"]


def caret(k):
    def fn(W, H):
        src = Image.open(V4 / "D-rule3.png").convert("RGBA")
        _, (ox, oy, s) = contain(src, W, H)
        out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(out)
        x0, y = ox + 0.165 * src.width * s, oy + 0.43 * src.height * s
        hh = 0.12 * src.height * s
        w = [0, 0.12, 0.26][k - 1] * src.width * s
        if w:
            d.rounded_rectangle((x0, y + hh * 0.3, x0 + w, y + hh * 0.7), radius=4, fill=(150, 144, 133, 255))
        d.rectangle((x0 + w + 4, y, x0 + w + 8, y + hh), fill=(38, 35, 31, 255))
        return out
    return fn


for k in (1, 2, 3):
    a.pil(f"type-{k}", caret(k), group="frame:type", role=f"打字第 {k} 帧（字块，不写字）")

a = Asset("D-pill", 1120, 340, box=[120, 4310, 1240, 4650], screen=["NEW", "Nothing happens.", "Illustration"], nature="示意（v4 D-pill.png，B2 两色印）")
a.pil("page", v4b2("D-pill", 1671), group="base", role="原图")
a.pil("clicked", v4b2("D-pill-clicked", 1672), group="state", role="点后：Nothing happens.")
a = Asset("D-dot", 1120, 140, box=[120, 4670, 1240, 4810], screen=["Illustration"], nature="示意（v4 D-dot.png，B2 两色印）")
a.pil("page", v4b2("D-dot", 1673), group="base")
for k, (sc, al) in enumerate(((1.0, 0.0), (2.0, 0.5), (2.6, 0.3), (1.6, 0.15)), 1):
    a.pil(f"breath-{k}", pulse("D-dot", 1673, (140, 200, 160), sc, al), group="frame:breath", role=f"呼吸第 {k} 帧")
a = Asset("D-card", 1120, 110, box=[120, 4830, 1240, 4940], screen=["Pulsing status dot", "Source: Impeccable", "Illustration"], nature="示意（v4 D-card.png，B2 两色印）")
a.pil("page", v4b2("D-card", 1674), group="base")


def card_hl(W, H):
    src = Image.open(V4 / "D-card.png").convert("RGBA")
    _, (ox, oy, s) = contain(src, W, H)
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(out)
    d.rectangle((ox + 0.29 * src.width * s, oy + 0.17 * src.height * s, ox + 0.68 * src.width * s, oy + 0.33 * src.height * s), fill=(255, 210, 63, 150))
    return out


a.pil("hl-name", card_hl, role="卡名荧光笔")
