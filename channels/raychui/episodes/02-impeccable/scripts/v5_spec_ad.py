"""卡 08 素材：U-A 到 U-D（P01–P17）。尺寸、层、屏显英文照《全片制作卡.md》第 2.1 节。"""

from __future__ import annotations

from PIL import Image, ImageEnhance

from v5_lib import (CORAL, HL, HW, ILL, INK, MEDIA, SCALE, SVG, Asset, DIV, R, T, arrow, check, h, hand, ink, jm, loop, ma, mb,
                    path, strip, wave, wob, WORK)

SB2 = MEDIA / "episodes/02-impeccable/sample-p18-p22/art/assets-b2"
V4 = MEDIA / "episodes/02-impeccable/assets"
TAG_TEST = "Illustration · recreated from a public test"

# ================================================================ U-A

strip("A-brief", 292, 190, [
    R("title", "the brief", 0.7, size=19),
    R("need", "Uptime monitor for solo engineers: 2 failed checks in a row → it calls your phone", 3.3, size=21),
], seed=501, screen=["the brief", "Uptime monitor for solo engineers: 2 failed checks in a row → it calls your phone"],
    box=[3810, 2895, 4277, 3199]).note = "开头以 1.6 倍显示，11.4 秒缩回 1.0 倍（成图 2 倍像素，1.6 倍下仍有 1.25 倍余量）"

# ---- A-generic：开场页各态。全部按样片 make_b2 的同一配方出（同一个撕边种子 201、印法种子 11），和样片 b2-page-crop 逐像素对齐
A_DISP = (760, 666)          # 画布上显示尺寸；成图 1626×1424（样片 b2-page-crop 原尺寸，显示时 ×0.9348）
CROP_W, CROP_H = ma.A_PAGE_W, ma.CROP_H + 34


def gen_body(name, covered=False):
    from make07_assets import generic_page, tag
    inner = (f"<div class='pagebox' style='position:absolute;left:0;top:0;width:{ma.A_PAGE_W}px;height:{ma.A_PAGE_H}px'>"
             f"{generic_page(name, covered)}</div>"
             f"<div class='abs' style='left:0;top:0;width:{ma.A_PAGE_W}px;height:{ma.CROP_H}px'>{tag(TAG_TEST, 'br', dark=True)}</div>")
    return jm.browser(ma.A_PAGE_W, CROP_H, inner, page_bg="#0B1022")


def gen_print(name, covered=False, faded=False):
    def fn(W, H):
        key = f"gen-{name}-{int(covered)}-{int(faded)}"
        work = WORK / "A-generic"
        raw = jm.shot(key, CROP_W, CROP_H, gen_body(name, covered), ma.CROP_CSS + ma.A_PAGE_BOOST, work, clear=False)
        (work / "torn").mkdir(parents=True, exist_ok=True)
        ma.edge(raw, work / "torn" / f"{key}.png", "torn", 201)
        im = Image.open(work / "torn" / f"{key}.png").convert("RGBA")
        return mb.print_b2(im, 11, ink=mb.FADED, grain=0.03) if faded else mb.print_b2(im, 11)
    return fn


a = Asset("A-generic", 813, 712, box=[3594, 2727, 4354, 3393], nature="示意（Illustration · recreated from a public test），按公开测试重建",
          screen=["UPTIME MONITORING FOR ONE-PERSON TEAMS", "Your site goes down at 3am. Your phone rings.", TAG_TEST])
a.note = ("成图 1626×1424（= 样片 b2-page-crop），画布上按 760×666 显示（×0.9348）。nightwatch 是样片 v9 的 b2-page-crop 原图；"
          "其余各态按样片 make_b2.py 同一配方（撕边种子 201、印法种子 11）补出，撕口和位置与它逐像素一致。")
a.copy("nightwatch", SB2 / "b2-page-crop.png", group="base", resize=False, role="深色主角页 Nightwatch（样片 v9 原图）")
a.pil("pingpal", gen_print("PingPal"), group="state", role="换图态：PingPal（深色）")
a.pil("nightowl", gen_print("Nightowl"), group="state", role="换图态：Nightowl（深色）")
a.pil("covered", gen_print("Nightwatch", covered=True), group="state", role="遮名态（深色，页眉和手机上的名字换成实心色块）")
a.pil("wakecall", gen_print("WakeCall"), group="state", role="换图态：WakeCall（深色，M10 画外换回）")
a.pil("nightwatch-faded", gen_print("Nightwatch", faded=True), group="state", role="淡复印版 Nightwatch（T4，L01 画外换）")
a.pil("upalert-faded", gen_print("UpAlert", faded=True), group="state", role="淡复印版 UpAlert（L08）")
a.pil("wakecall-faded", gen_print("WakeCall", faded=True), group="state", role="淡复印版 WakeCall（L08）")
# 遮名胶带上三个名字（N13 序列帧）：盖在页眉名字上，层和底图同大、对齐
TAPE = ("background:rgba(222,205,160,.93);box-shadow:0 1px 2px rgba(60,40,10,.25);transform:rotate(-2deg);"
        "clip-path:polygon(0 4%,3% 0,97% 3%,100% 0,99% 50%,100% 100%,96% 97%,3% 100%,0 96%,1% 50%)")
for k, nm in enumerate(("Nightwatch", "PingPal", "Nightowl"), 1):
    a.add(DIV(f"tape-{k}", 80, 80, 200, 42, T(f"tape-{k}", 0, 0, 200, 42, nm, size=26, align="center"), TAPE))
    a.html(f"tape-{k}", group="frame:tape", role=f"遮名胶带上的名字 {nm}")

# 手机样机层（A06 抖动）和胶囊小标层（D18、K06 放大）：从深色印样裁出，单独成图，info 里记下它在开场页上的位置
S = 760 / 813


def crop_of(box_px, conv=None):
    def fn(W, H):
        im = Image.open(SB2 / "b2-page-crop.png").convert("RGBA").crop(box_px)
        return conv(im) if conv else im
    return fn


PHONE_PX = (1028, 278, 1486, 994)       # 内容 (486, 112)–(698, 452) 外扩 8
PILL_PX = (114, 336, 770, 412)          # 内容 (21, 132)–(349, 170)：胶囊和它的外发光


def shake(dx, rot, dim=1.0):
    def conv(im):
        if dim != 1.0:
            rgb = ImageEnhance.Brightness(im.convert("RGB")).enhance(dim).convert("RGBA")
            rgb.putalpha(im.split()[-1])
            im = rgb
        big = Image.new("RGBA", (im.width + 40, im.height + 40), (0, 0, 0, 0))
        big.paste(im, (20 + dx, 20), im)
        return big.rotate(rot, resample=Image.BICUBIC, center=(big.width / 2, big.height * 0.85))
    return conv


a = Asset("A-phone", (PHONE_PX[2] - PHONE_PX[0]) / SCALE, (PHONE_PX[3] - PHONE_PX[1]) / SCALE,
          box=[round(3594 + PHONE_PX[0] / 2 * S), round(2727 + PHONE_PX[1] / 2 * S), round(3594 + PHONE_PX[2] / 2 * S), round(2727 + PHONE_PX[3] / 2 * S)],
          screen=["3:12", "INCOMING CALL", "app.yourproject.com is down"], nature="示意，从 A-generic 深色印样裁出")
a.note = "与开场页对齐：按开场页同一缩放（×0.9348）显示在 box；抖动 3 帧四周各多 10 显示像素，中心与静止层一致"
a.pil("phone", crop_of(PHONE_PX), group="base", role="手机样机层（与底图对齐）")
for k, (dx, rot, dim) in enumerate(((-6, 1.6, 1.0), (6, -1.6, 0.72), (-3, 0.8, 1.0)), 1):
    a.pil(f"shake-{k}", crop_of(PHONE_PX, shake(dx, rot, dim)), group="frame:shake", role=f"抖动第 {k} 帧" + ("（INCOMING CALL 暗）" if dim < 1 else ""))

a = Asset("A-pill", (PILL_PX[2] - PILL_PX[0]) / SCALE, (PILL_PX[3] - PILL_PX[1]) / SCALE,
          box=[round(3594 + PILL_PX[0] / 2 * S), round(2727 + PILL_PX[1] / 2 * S), round(3594 + PILL_PX[2] / 2 * S), round(2727 + PILL_PX[3] / 2 * S)],
          screen=["UPTIME MONITORING FOR ONE-PERSON TEAMS"], nature="示意，从 A-generic 深色印样裁出")
a.note = "与开场页对齐（×0.9348 显示），放大以左缘中点为轴"
a.pil("pill", crop_of(PILL_PX), group="base", role="胶囊小标层")

strip("A-2min", 292, 190, [
    R("watch", "", 1.0),
    R("text", "under 2 minutes (as reported)", 0.8, size=22, align="center"),
], seed=502, screen=["under 2 minutes (as reported)"], box=[3283, 2945, 3575, 3135], layers=False)
a = __import__("v5_lib").ASSETS["A-2min"]
a.add(SVG("watch", 292, 190, path(wob([(146 - 3, 22), (146 + 3, 22)], 1), INK, 4) + path("M146 22 V30", INK, 4)
          + path(wob([(146 + 40 * __import__('math').cos(t / 20 * 6.283), 72 + 40 * __import__('math').sin(t / 20 * 6.283)) for t in range(21)], 2, 0.6), INK, 3.5)
          + path("M146 72 L146 46 M146 72 L166 82", INK, 3.5)))
a.html("watch", role="秒表线稿（中黑）").html("text")

TICKS = [("headline", 418, 52), ("phone", 610, 24), ("cards", 300, 352), ("pricing", 660, 440)]
ink("A-ticks", 710, 495, [(f"tick-{n}", check(x, y, 1.0, seed=k + 3)) for k, (n, x, y) in enumerate(TICKS)], box=[3620, 2850, 4330, 3345])

a = Asset("A-price", 230, 180, box=[4240, 3150, 4470, 3330], screen=["Pricing", "$", "$", "$", "Illustration"], nature="示意（淡复印件剪片）")
a.page("price", f"""<div style='position:absolute;inset:0;background:#fff'></div>
<div class='abs' style='left:10px;top:6px;font:800 15px Inter;color:#1B2A4A'>Pricing</div>
<div class='abs' style='left:8px;top:30px;display:flex;gap:6px'>""" + "".join(
    f"<div style='width:46px;height:62px;border-radius:6px;border:1.5px solid {'#7C3AED' if k == 1 else '#C9CED6'};padding:5px'><div style='font:800 15px Inter;color:#1B2A4A'>$</div>"
    f"<div style='height:5px;border-radius:3px;background:#D5D9E0;margin-top:6px;width:30px'></div><div style='height:5px;border-radius:3px;background:#D5D9E0;margin-top:5px;width:24px'></div></div>"
    for k in range(3)) + "</div><div class='tag br' style='right:4px;bottom:3px;font-size:7.5px;padding:2px 4px'>Illustration</div>",
    css=__import__("make07_lib").BASE_CSS, ink="faded", seed=503)

ink("A-ok", 120, 70, [("ok", check(14, 8, 1.75, seed=9, sw=5))], box=[4200, 2760, 4320, 2830])

strip("A-checks4", 700, 131, [R("line1", "So what gives it away?", 1.1, size=40), R("line2", "four checks that catch it", 0.9, size=30)],
      seed=504, screen=["So what gives it away?", "four checks that catch it"], box=[4850, 2738, 5550, 2869])

strip("A-teaser", 710, 188, [
    R("line1", "the same brief through a skill", 1.1, size=30),
    R("line2", "about two minutes for the plain page,", 1, size=26),
    R("line3", "more than an hour with the skill", 1, size=26),
    R("line4", "(as reported)", 0.75, size=19),
], seed=505, screen=["the same brief through a skill", "about two minutes for the plain page,", "more than an hour with the skill", "(as reported)"],
    box=[4850, 2910, 5560, 3098])

# A-cost：两根中黑细框时长条。框 370×417 里放不下 420 高的长条再加标签，长条按 330 高画（比例照旧：短条 60 : 长条 ≥ 5 倍）
a = Asset("A-cost", 370, 417, box=[5620, 2771, 5990, 3188], screen=["2 min", "60+ min", "(as reported)"], nature="示意图（中黑细框时长条）")
a.note = "制作卡写长条 420 高，但素材框只有 417 高还要放标签，长条画成 330 高（短条 60）；长条单独一层，从底边长出"
BASE_Y = 380
a.add(SVG("axis-short", 370, 417, path(f"M20 {BASE_Y} L350 {BASE_Y}", INK, 3) +
          f"<rect x='60' y='{BASE_Y - 60}' width='120' height='60' fill='none' stroke='{INK}' stroke-width='3'/>"))
a.add(T("axis-short", 60, BASE_Y + 4, 120, 30, "2 min", size=22, align="center"))
a.add(SVG("long", 370, 417, f"<rect x='210' y='{BASE_Y - 330}' width='120' height='330' fill='rgba(217,119,87,.16)' stroke='{INK}' stroke-width='3'/>"))
a.add(T("long", 196, 4, 150, 40, "60+ min", size=26, align="center"))
a.add(T("asrep", 196, BASE_Y + 4, 150, 30, "(as reported)", size=16, align="center"))
a.html("axis-short", role="坐标线 + 短条 2 min").html("long", role="长条 60+ min（从底边长出）").html("asrep", role="(as reported)")

# ================================================================ U-B

a = strip("B1-years", 1120, 90, [R("url", "", 1)], seed=511, screen=["impeccable.style", "2022", "2025", "2026", "Illustration"],
          box=[130, 1730, 1250, 1820], layers=False)
a.add(T("head", 20, 14, 300, 60, "impeccable.style", cls="mn", size=24))
for k, x in enumerate((420, 640, 860)):
    a.add(DIV("head", x, 16, 180, 56, "", f"border:3px solid {INK};border-radius:6px"))
for k, (yr, x) in enumerate((("2022", 420), ("2025", 640), ("2026", 860))):
    a.add(T(f"y{yr}", x, 16, 180, 56, yr, size=34, align="center"))
a.add(ILL("head", 1030, 70))
a.html("head", role="表头：网址 + 三个空年份格 + Illustration")
for yr in ("2022", "2025", "2026"):
    a.html(f"y{yr}", role=f"年份 {yr}")

for yr, cap, box in (("2022", "purple gradient + neon glow", [700, 2270, 1060, 2390]), ("2025", "cream paper + italics", [520, 2270, 880, 2390]),
                     ("2026", "thick borders, hard shadows, stickers", [910, 2270, 1270, 2390])):
    strip(f"B1-{yr}-tag", 360, 120, [R("year", yr, 1, size=34), R("caption", cap, 1, size=22)], seed=512 + int(yr) % 10,
          screen=[yr, cap], box=box)

# 贴纸 3 帧：每帧多两张（中黑、珊瑚、荧光黄、牛皮纸色，白边）
STICK = [("star", 40, 40, CORAL), ("smile", 210, 70, HL), ("bolt", 120, 170, "#D3B68A"), ("heart", 250, 220, CORAL), ("burst", 30, 260, HL), ("dot", 190, 300, INK)]


def sticker(kind, x, y, col, seed):
    shapes = {
        "star": "M0 -26 L7 -8 L26 -8 L11 4 L17 24 L0 12 L-17 24 L-11 4 L-26 -8 L-7 -8 Z",
        "bolt": "M-6 -28 L14 -28 L4 -6 L18 -6 L-10 28 L-2 4 L-16 4 Z",
        "heart": "M0 22 C-30 2 -22 -24 0 -10 C22 -24 30 2 0 22 Z",
        "burst": " ".join(("M" if i == 0 else "L") + f"{(26 if i % 2 == 0 else 15) * __import__('math').cos(i * 0.5236):.1f} {(26 if i % 2 == 0 else 15) * __import__('math').sin(i * 0.5236):.1f}" for i in range(12)) + " Z",
    }
    rot = (seed * 37) % 40 - 20
    if kind == "smile":
        inner = (f"<circle r='26' fill='{col}' stroke='#fff' stroke-width='6'/><circle r='26' fill='none' stroke='{INK}' stroke-width='2'/>"
                 f"<circle cx='-9' cy='-6' r='3.5' fill='{INK}'/><circle cx='9' cy='-6' r='3.5' fill='{INK}'/>"
                 f"<path d='M-12 6 Q0 18 12 6' fill='none' stroke='{INK}' stroke-width='3' stroke-linecap='round'/>")
    elif kind == "dot":
        inner = f"<circle r='22' fill='{col}' stroke='#fff' stroke-width='6'/><text y='7' text-anchor='middle' font-family='Marker' font-size='18' fill='#fff'>NEW</text>"
    else:
        inner = (f"<path d='{shapes[kind]}' fill='{col}' stroke='#fff' stroke-width='6' stroke-linejoin='round'/>"
                 f"<path d='{shapes[kind]}' fill='none' stroke='{INK}' stroke-width='1.6' stroke-linejoin='round'/>")
    return f"<g transform='translate({x + 30} {y + 30}) rotate({rot}) scale(1.25)'>{inner}</g>"


a = Asset("B1-stickers", 320, 360, box=[930, 1870, 1250, 2230], nature="示意贴纸（压在 2026 样页上）")
for f in range(3):
    a.add(SVG(f"f{f + 1}", 320, 360, "".join(sticker(*STICK[i], seed=i + 1) for i in range(2 * f + 2))))
    a.html(f"f{f + 1}", group="frame:stickers", role=f"第 {f + 1} 帧：{2 * f + 2} 张贴纸")

# B1-67：v4 原图转 B2 印法缩到 670×430；「67」荧光笔一层；「68?」换图态
a = Asset("B1-67", 670, 430, box=[2145, 1730, 2815, 2160], screen=["impeccable.style", "67", "AI design tells", "count at time of capture", "Illustration"],
          nature="示意（v4 B1-67.png 转 B2 两色印）")
a.copy("page", V4 / "B1-67.png", conv=lambda im: mb.print_b2(im, 61), role="目录页（v4 原图，B2 印法）")
a.note = "「67」在原图里的位置按 v4 版式量出（见 v5_spec_ad.py B67_BOX），荧光笔层和 68? 层都对齐那一格"
B67_BOX = (56, 72, 90, 62)   # 显示坐标：「67」大字所在格（x, y, w, h），按 670×430 显示量
a.add(DIV("hl-67", B67_BOX[0], B67_BOX[1], B67_BOX[2], B67_BOX[3], "", "background:rgba(255,210,63,.82);mix-blend-mode:multiply;border-radius:3px"))
a.add(DIV("n68", B67_BOX[0] - 2, B67_BOX[1] - 2, B67_BOX[2] + 26, B67_BOX[3] + 4,
          T("n68", 0, 0, B67_BOX[2] + 26, B67_BOX[3] + 4, "68?", cls="sn", size=42, extra="font-weight:800", align="left"),
          "background:#F5F0E4"))
a.html("hl-67", role="「67」黄荧光笔").html("n68", group="state", role="换图态：「68?」（数目会变）")

strip("B2-guess", 580, 100, [R("q", "Who do you think made them?", 1, size=36)], seed=521, screen=["Who do you think made them?"], box=[3320, 2180, 3900, 2280])
a = strip("B2-ai", 530, 120, [R("t", "Also AI.", 1, size=66, align="center")], seed=522, screen=["Also AI."], box=[3930, 2170, 4460, 2290])
a.add(DIV("stamp", 30, 14, 470, 92, "", f"border:4px solid {INK};border-radius:8px;transform:rotate(-2deg);opacity:.9"))
a.html("stamp", role="盖章框")
strip("B2-ai-label", 530, 50, [R("t", "Impeccable official examples, AI-generated", 1, size=22)], seed=523, pad=(12, 6, 12, 6),
      screen=["Impeccable official examples, AI-generated"], box=[3930, 2300, 4460, 2350])

ink("B2-pick", 290, 90, [("pick", hand("hand-picked", 92, 56, 34)
                          + path(wob([(20, 70), (16, 44), (24, 30), (30, 46), (32, 22), (40, 24), (42, 48), (50, 30), (58, 34), (56, 60), (46, 78), (26, 80)], 4, 0.6), CORAL, 3.5))],
    screen=["hand-picked"], box=[3320, 2300, 3610, 2390])
TALLY = "".join(path(f"M{18 + 14 * k} 22 L{18 + 14 * k} 70", CORAL, 4) for k in range(3))
ink("B2-tries", 260, 90, [("tries", TALLY + hand("how many tries?", 70, 56, 23))], screen=["how many tries?"], box=[3640, 2300, 3900, 2390])

# B-alike：四张一般 AI 落地页淡复印件（各 420×300，各一层），第二态换成 2025 米白杂志风、2026 粗边框贴纸风
ALIKE = [("#4C1D95", "#22D3EE", "Ship faster with AI"), ("#0F172A", "#F472B6", "Automate everything"), ("#1E3A8A", "#A3E635", "Work smarter, not harder"),
         ("#3B0764", "#FB923C", "The future of your workflow")]


def alike_body(k, second=False):
    bg, accent, title = ALIKE[k]
    if second and k % 2 == 0:   # 2025：米白纸 + 衬线斜体
        return (f"<div style='position:absolute;inset:0;background:#F6F0E2'></div><div class='abs' style='left:24px;top:22px;font:italic 400 13px Georgia,serif;color:#6B5E4A'>VOL. III · ESSAYS</div>"
                f"<div class='abs' style='left:24px;top:52px;width:320px;font:italic 400 34px/1.1 Georgia,serif;color:#2A2520'>{title}</div>"
                f"<div class='abs' style='left:24px;top:180px;display:flex;gap:10px'><div style='width:120px;height:34px;border:1.5px solid #2A2520'></div><div style='width:100px;height:34px;border-bottom:1.5px solid #2A2520'></div></div>")
    if second:                  # 2026：粗边框 + 硬投影 + 贴纸
        return (f"<div style='position:absolute;inset:0;background:#FFF8E7'></div><div class='abs' style='left:20px;top:22px;width:340px;height:120px;border:4px solid #111;box-shadow:8px 8px 0 #111;background:#fff;padding:14px;font:800 30px/1.05 Inter;color:#111'>{title}</div>"
                f"<div class='abs' style='left:20px;top:176px;display:flex;gap:14px'><div style='width:130px;height:38px;border:4px solid #111;box-shadow:5px 5px 0 #111;background:#FDE047'></div><div style='width:110px;height:38px;border:4px solid #111;background:#fff'></div></div>"
                f"<div class='abs' style='left:300px;top:150px;width:60px;height:60px;border-radius:50%;background:#F472B6;border:4px solid #111;transform:rotate(14deg)'></div>")
    return (f"<div style='position:absolute;inset:0;background:radial-gradient(ellipse 70% 60% at 75% 0%,{accent}55,transparent 70%),linear-gradient(180deg,{bg},#0B1022)'></div>"
            f"<div class='abs' style='left:24px;top:56px;width:340px;font:800 32px/1.08 Inter;color:#fff'>{title}</div>"
            f"<div class='abs' style='left:24px;top:180px;display:flex;gap:12px'><div style='width:130px;height:38px;border-radius:9px;background:{accent}'></div><div style='width:110px;height:38px;border-radius:9px;border:1.5px solid rgba(255,255,255,.4)'></div></div>")


a = Asset("B-alike", 1130, 457, box=[4860, 2771, 5990, 3228], screen=["Illustration"], nature="示意（四张一般 AI 落地页淡复印件，自己生成）")
a.note = "每张 420×300 单独成图（在 1130×457 框里先错落摆着，at 是预览摆位）；第二态四张同尺寸"
POS = [(0, 20), (236, 150), (472, 0), (708, 140)]
for k in range(4):
    a.page(f"page-{k + 1}", alike_body(k) + f"<div class='tag br' style='right:6px;bottom:5px;font-size:8px;padding:2px 4px'>Illustration</div>",
           css=__import__("make07_lib").BASE_CSS, ink="faded", seed=531 + k, size=(420, 300), at=POS[k], group="layer")
for k in range(4):
    a.page(f"page-{k + 1}-b", alike_body(k, True) + f"<div class='tag br' style='right:6px;bottom:5px;font-size:8px;padding:2px 4px'>Illustration</div>",
           css=__import__("make07_lib").BASE_CSS, ink="faded", seed=531 + k, size=(420, 300), at=POS[k], group="state")

ink("B-tag", 1000, 409, [(f"tag-{k + 1}", hand("AI-made?", 30 + 262 * k, 44, 34, rot=-4 + 3 * k)) for k in range(4)], screen=["AI-made?"],
    box=[4900, 2779, 5900, 3188])

a = strip("B2-q", 840, 41, [R("q", "Which design " + HW("principles", None, "wave") + " do these pages break?", 1, size=26)], seed=541,
          pad=(12, 3, 12, 3), screen=["Which design principles do these pages break?"], box=[4860, 2730, 5700, 2771])
a.wavy("wave")

# ================================================================ U-C

strip("C-taste", 730, 188, [
    R("line1", "design is partly taste", 1.1, size=30),
    R("line2", "a busy, rich page / minimal", 1, size=26),
    R("line3", "older readers / teenagers", 1, size=26),
    R("line4", "these aren't the only rules", 1, size=26),
], seed=551, screen=["design is partly taste", "a busy, rich page / minimal", "older readers / teenagers", "these aren't the only rules"],
    box=[5260, 2730, 5990, 2918])


def mini_page(kind):
    if kind == "busy":
        inner = ("<div style='position:absolute;inset:0;background:#fff'></div>" + "".join(
            f"<div class='abs' style='left:{8 + (k % 3) * 52}px;top:{14 + (k // 3) * 46}px;width:46px;height:40px;border-radius:4px;background:{c}'></div>"
            for k, c in enumerate(["#F59E0B", "#3B82F6", "#EF4444", "#10B981", "#8B5CF6", "#F472B6", "#0EA5E9", "#F97316", "#22C55E", "#6366F1", "#EAB308", "#EC4899"])))
    elif kind == "minimal":
        inner = ("<div style='position:absolute;inset:0;background:#fff'></div><div class='abs' style='left:16px;top:40px;width:120px;height:8px;background:#9CA3AF'></div>"
                 "<div class='abs' style='left:16px;top:58px;width:80px;height:5px;background:#D1D5DB'></div>")
    elif kind == "large":
        inner = ("<div style='position:absolute;inset:0;background:#fff'></div><div class='abs' style='left:12px;top:24px;width:140px;font:800 30px/1.05 Inter;color:#111'>Big, clear type</div>"
                 "<div class='abs' style='left:12px;top:150px;width:130px;height:40px;border-radius:8px;background:#1B2A4A'></div>")
    else:
        inner = ("<div style='position:absolute;inset:0;background:#FFF8E7'></div><div class='abs' style='left:12px;top:20px;font:800 20px/1.1 Inter;color:#111'>Drop</div>"
                 + "".join(f"<div class='abs' style='left:{x}px;top:{y}px;width:40px;height:40px;border-radius:50%;background:{c};border:3px solid #111;transform:rotate({r}deg)'></div>"
                           for x, y, c, r in ((20, 70, "#F472B6", 10), (90, 90, "#FDE047", -12), (40, 150, "#22D3EE", 20), (100, 190, "#FB923C", 0))))
    return inner + "<div class='tag br' style='right:4px;bottom:4px;font-size:7px;padding:2px 3px'>Illustration</div>"


a = Asset("C-pair", 360, 286, box=[5260, 2934, 5620, 3220], screen=["Illustration"], nature="示意（两张淡复印小样页）")
a.note = "制作卡写各 170×330，素材框只有 286 高，按 170×280 出图（宽不变）"
for k, (k1, k2) in enumerate((("busy", "large"), ("minimal", "sticker"))):
    a.page(f"page-{k + 1}", mini_page(k1), css=__import__("make07_lib").BASE_CSS, ink="faded", seed=561 + k, size=(170, 280), at=(6 + 184 * k, 3), group="layer")
for k, (k1, k2) in enumerate((("busy", "large"), ("minimal", "sticker"))):
    a.page(f"page-{k + 1}-b", mini_page(k2), css=__import__("make07_lib").BASE_CSS, ink="faded", seed=561 + k, size=(170, 280), at=(6 + 184 * k, 3), group="state")

a = strip("C-def", 350, 303, [
    R("title", "the idea in one sentence", 0.8, size=20),
    R("line1", "good design lets people understand with the least effort,", 1.1, cls="hd", size=19),
    R("line2", "spot what matters at a glance,", 0.8, cls="hd", size=19),
    R("line3", "and get what they expect every time they act.", 1.1, cls="hd", size=19),
    R("line4", "Then add the piece that matters most: " + HW("it's made for this product and these people.", "hl-line4"), 1.6, cls="hd", size=19),
], seed=571, screen=["the idea in one sentence", "good design lets people understand … it's made for this product and these people."], box=[5640, 2934, 5990, 3237])
a.hl("hl-line4")

a = strip("C-l-rest-3", 252, 116, [], seed=581, screen=["3", "Nothing without a job"], box=[4900, 3038, 5152, 3154], layers=False)
a.add(T("n", 16, 10, 40, 50, "3", size=40))
a.add(T("t", 60, 14, 180, 88, HW("Nothing without a job", "hl-t"), size=24))
a.html("n").html("t").hl("hl-t")
a.note = "现有：样片 v9 的 C-l-rest-3 由底座按 b2-strip 排字；这里补一张同版式的成图（底 + 字），荧光笔一层用于 F01 换图"

# ================================================================ U-D

ink("C-r13", 280, 144, [("ring", loop(140, 72, 124, 58, seed=13))], box=[4886, 2756, 5166, 2900])
strip("C-norman-title", 410, 66, [R("t", "— often called the father of modern UX", 1, size=21)], seed=591, pad=(12, 6, 12, 6),
      screen=["— often called the father of modern UX"], box=[5580, 2746, 5990, 2812])
a = strip("D-quote", 410, 237, [
    R("quote", "<span style='font-family:Inter;font:700 11px Inter;color:#B0543A;border:1.5px solid #D97757;border-radius:999px;padding:2px 8px'>paraphrase</span><br>"
               "“how a thing looks should tell you how to use it”", 2.4, size=26),
    R("nomanual", "No manual needed.", 0.8, size=26),
], seed=592, screen=["“how a thing looks should tell you how to use it”", "No manual needed."], box=[5580, 2836, 5990, 3073])

a = Asset("D-door-sign", 190, 60, box=[3920, 4380, 4110, 4440], screen=["PUSH"], nature="示意（门牌）")
a.add(DIV("sign", 4, 4, 182, 52, T("sign", 0, 0, 182, 52, "PUSH", cls="sn", size=32, extra="font-weight:800;letter-spacing:.12em", align="center"),
          f"background:#F5F0E4;border:3px solid {INK};border-radius:6px;box-shadow:0 2px 0 rgba(38,35,31,.35)"))
a.html("sign", role="门牌")

a = strip("D-afford", 440, 240, [R("word", "", 1.2), R("def", "what an object's shape tells you to do with it", 1, size=26)], seed=601,
          screen=["affordance", "what an object's shape tells you to do with it"], box=[3310, 4300, 3750, 4540], layers=False)
a.body = ""
a.add(T("blank", 16, 18, 408, 100, "______", size=56, align="center"))
a.add(T("word", 16, 18, 408, 100, "affordance", size=60, align="center"))
a.add(T("def", 16, 128, 408, 96, "what an object's shape tells you to do with it", size=28, align="center"))
a.html("blank", group="frame:word", role="大字位置的空格 ______").html("word", group="frame:word", role="大字 affordance（换图）").html("def", role="释义（两行）")

strip("D-head", 1120, 55, [R("t", "three rules", 1, size=32)], seed=611, pad=(18, 5, 18, 5), screen=["three rules"], box=[1720, 4280, 2840, 4335])
ink("D-dot-line", 530, 110, [("line", path("M14 56 L330 56", CORAL, 4, dash="12 10") + path(wob([(340, 26), (400, 24), (402, 86), (338, 88)], 5, 1.2, closed=True), CORAL, 4)
                              + hand("Nothing.", 412, 66, 27))], screen=["Nothing."], box=[700, 4685, 1230, 4795])
ink("A-arrow", 160, 120, [("arrow", arrow([(12, 16), (70, 40), (146, 104)], seed=21, sw=5, head=20))], box=[3900, 2760, 4060, 2880])
ink("A-r17", 305, 45, [("ring", loop(152, 22, 144, 18, seed=17))], box=[3630, 2870, 3935, 2915])
