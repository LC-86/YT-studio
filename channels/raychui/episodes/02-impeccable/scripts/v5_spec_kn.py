"""卡 08 素材：U-K、U-L、U-M、U-N（P49–P65）。"""

from __future__ import annotations

import math
import re

from PIL import Image, ImageDraw

from make07_lib import BASE_CSS
from v5_lib import (CORAL, EP, HL, HW, ILL, INK, MEDIA, SVG, WORK, Asset, DIV, R, T, arrow, check, hand, ink, jm, loop, ma, mb, path, strip, wave, wob)
from v5_spec_hj import window

V4 = MEDIA / "episodes/02-impeccable/assets"
TAG_TEST = "Illustration · recreated from a public test"

# ================================================================ U-K

BANS = ["no card soup", "no gradient text", "no decorative eyebrow labels"]
a = Asset("K-craft", 610, 400, box=[5380, 2730, 5990, 3130], screen=["craft-floor.md"] + BANS + ["Illustration"], nature="示意（浅色文件页）")
a.add(DIV("page", 0, 0, 610, 400, "<div class='ill' style='right:12px;bottom:10px'>Illustration</div>", f"background:#FBFAF6;border:3px solid {INK};border-radius:6px"))
a.add(T("page", 30, 20, 540, 60, "craft-floor.md", cls="mn", size=40, extra="font-weight:700"))
a.html("page", group="base", role="文件页 + 标题")
for f in range(3):
    a.add("".join(T(f"bans-{f + 1}", 40, 110 + k * 82, 540, 70, "✗ " + BANS[k], size=38) for k in range(f + 1)))
    a.html(f"bans-{f + 1}", group="frame:bans", role=f"禁令第 {f + 1} 帧（{f + 1} 行）")

for aid, t, w, h_, box in (("K-ban1", BANS[0], 660, 150, [3640, 3190, 4300, 3340]), ("K-ban2", BANS[1], 650, 120, [3650, 2930, 4300, 3050]),
                           ("K-ban3", BANS[2], 330, 80, [3620, 2850, 3950, 2930])):
    a = Asset(aid, w, h_, box=box, screen=[t], nature="珊瑚色印章（路径）")
    a.add(DIV("stamp", 8, 8, w - 16, h_ - 16, T("stamp", 6, 0, w - 28, h_ - 16, t.upper(), size=h_ * 0.42, align="center", color=CORAL),
              f"border:{max(3, h_ // 28)}px solid {CORAL};border-radius:10px;transform:rotate(-3deg);opacity:.92"))
    a.html("stamp")

ink("K-name", 350, 60, [("name", hand("eyebrow", 60, 42, 32) + hand("kicker", 230, 42, 32) + arrow([(40, 30), (6, 50)], seed=1201, sw=3, head=9))],
    screen=["eyebrow", "kicker"], box=[3950, 2840, 4300, 2900])
a = strip("K-log", 292, 190, [
    R("t", "agent log", 0.6, cls="mn", size=18),
    R("t", "eyebrow/kicker is absolutely " + HW("forbidden", "hl-forbidden"), 2.6, size=28),
    R("t", "Illustration", 0.35, cls="sn", size=10, color="#6E675C", align="right"),
], seed=1211, screen=["agent log", "eyebrow/kicker is absolutely forbidden", "Illustration"], box=[3283, 2730, 3575, 2920])
a.hl("hl-forbidden")

strip("K-rev1", 470, 310, [
    R("title", "Review 1: did it do what it promised?", 1.3, size=30),
    R("q1", "Is it quiet normally?", 1, size=28), R("q2", "Can you find the failure?", 1, size=28),
    R("q3", "Can you tell severity?", 1, size=28), R("q4", "Is the next step clear?", 1, size=28),
], seed=1221, screen=["Review 1: did it do what it promised?", "Is it quiet normally?", "Can you find the failure?", "Can you tell severity?", "Is the next step clear?"],
    box=[5260, 2730, 5730, 3040], pad=(20, 14, 18, 14))
ink("K-link", 100, 441, [("link", path(wob([(90, 20), (40, 60), (30, 220), (40, 400), (90, 430)], 1231, 1.5), CORAL, 4)
                          + "".join(path(f"M36 {110 + 58 * k} L96 {110 + 58 * k}", CORAL, 3.5) for k in range(4)))], box=[5160, 2828, 5260, 3269])
strip("K-rev2", 730, 57, [R("t", "Review 2: did it avoid what it shouldn't?", 1, size=32)], seed=1241, pad=(14, 4, 14, 4),
      screen=["Review 2: did it avoid what it shouldn't?"], box=[5260, 3057, 5990, 3114])

a = Asset("K-detect", 730, 213, box=[5260, 3122, 5990, 3335], screen=["$ impeccable detect index.html", "nested cards", "decorative labels", "gradients", "Illustration"],
          nature="示意（浅色终端卡）")
window(a, "window", 730, 213, title="terminal")
a.add(T("window", 24, 44, 680, 40, "$ impeccable detect index.html", cls="mn", size=24))
a.html("window", group="base", role="终端卡 + 命令")
for f in range(3):
    a.add(DIV(f"scan-{f + 1}", 24 + f * 220, 92, 220, 8, "", f"background:{CORAL};border-radius:4px;opacity:.85"))
    a.html(f"scan-{f + 1}", group="frame:scan", role=f"扫描条第 {f + 1} 帧")
for k, t in enumerate(("nested cards", "decorative labels", "gradients")):
    a.add(T(f"item-{k + 1}", 24 + k * 230, 112, 220, 60, "▸ " + t, cls="mn", size=22))
    a.html(f"item-{k + 1}", role=t)
a.add(DIV("noreport", 20, 106, 690, 72, T("noreport", 4, 0, 680, 72, "(no report shown in that test)", cls="mn", size=24, color="#6E675C"), "background:#FBFAF6"))
a.html("noreport", group="state", role="换图态：结果区 (no report shown in that test)")

a = strip("K-rule", 730, 57, [R("t", "not done until everything flagged is " + HW("fixed", None, "wave-fixed"), 1, size=32)], seed=1251, pad=(14, 4, 14, 4),
          screen=["not done until everything flagged is fixed"], box=[5260, 3343, 5990, 3400])
a.wavy("wave-fixed")

# ================================================================ U-L

# I-page：A-impec 重印成 B2，和开场页同一套框（浏览器框、裁到 606 高、撕边），印样深色压到 49% 以下：
# 页眉和大标题那一截保持深色，下面的面板区留纸色（制作卡 1.7 节的做法）。名字条、刻度行、电话图标从印样裁出，遮名胶带另画一层。
IP_CSS = """
.imp{background:linear-gradient(180deg,#15171C 0,#15171C 186px,#E2DED5 186px)}
.imp .panel{border-color:#9A9488!important}
.imp .panel div{color:#3A3F4A!important}
.imp .tiny{background:#A39D91}
"""
CROP_W, CROP_H = ma.A_PAGE_W, ma.CROP_H + 34
PHONE_ICON = ("<div class='abs' style='left:606px;top:146px;width:96px;height:84px;border-radius:12px;border:2px solid #3A3F4A;display:flex;align-items:center;justify-content:center;background:#F3F0EA'>"
              "<svg width='44' height='44' viewBox='0 0 24 24'><path d='M7 3h4l2 5-2.5 1.5a11 11 0 0 0 6 6L18 13l5 2v4a2 2 0 0 1-2 2A18 18 0 0 1 5 5a2 2 0 0 1 2-2z' fill='none' stroke='#15171C' stroke-width='2' stroke-linejoin='round'/></svg></div>")


IP_TAG = (f"<div class='abs' style='right:12px;top:{ma.CROP_H - 30}px;font:600 10px Inter,sans-serif;padding:2px 6px;border:1px solid #9A9488;"
          f"border-radius:4px;color:#3A3F4A;background:#F3F0EA'>{TAG_TEST}</div>")  # 原页面的角标在 606 裁切线以下，补一个在可见区右下角


def ip_body(covered=False):
    from make07_assets import IMP_CSS, impeccable_page
    page = impeccable_page(covered)
    page = page[:page.rfind("</div>")] + PHONE_ICON + IP_TAG + "</div>"
    inner = f"<div class='pagebox' style='position:absolute;left:0;top:0;width:{ma.A_PAGE_W}px;height:{ma.A_PAGE_H}px'>{page}</div>"
    return jm.browser(ma.A_PAGE_W, CROP_H, inner, page_bg="#15171C"), IMP_CSS


def ip_print(covered=False, faded=False):
    def fn(W, H):
        body, css = ip_body(covered)
        key = f"ip-{int(covered)}-{int(faded)}"
        work = WORK / "I-page"
        raw = jm.shot(key, CROP_W, CROP_H, body, jm.BROWSER_CSS + css + IP_CSS, work, clear=False)
        (work / "torn").mkdir(parents=True, exist_ok=True)
        ma.edge(raw, work / "torn" / f"{key}.png", "torn", 202)
        im = Image.open(work / "torn" / f"{key}.png").convert("RGBA")
        return mb.print_b2(im, 12, ink=mb.FADED, grain=0.03) if faded else mb.print_b2(im, 12)
    return fn


def ip_crop(content_box):
    """内容坐标（页面里，不含浏览器栏）→ 印样像素：撕边窗口 72 + 2 ×（坐标 + 栏高 34）"""
    x, y, w, h_ = content_box
    box = (72 + 2 * x, 72 + 2 * (y + 34), 72 + 2 * (x + w), 72 + 2 * (y + h_ + 34))

    def fn(W, H):
        from v5_lib import OUT
        src = Image.open(OUT / "I-page" / "page.png").convert("RGBA")
        out = Image.new("RGBA", src.size, (0, 0, 0, 0))
        out.paste(src.crop(box), box[:2])
        return out
    return fn


a = Asset("I-page", 813, 712, box=[2100, 2727, 2860, 3393], nature="示意（Illustration · recreated from a public test），按公开测试重建（A-impec 的 B2 重印）",
          screen=["Every mark is one check, thirty seconds apart. All thirty marks are fifteen minutes.", "28 checks up / 2 failed", "One failure is not enough to call.", TAG_TEST])
a.note = ("成图 1626×1424，画布上按 760×666 显示（同开场页）。页眉和大标题深色、面板区留纸色，印样深色见 info 的 dark_share（上限 49%）。"
          "名字条、刻度行、电话图标是从 page 裁出的对齐层（同大，只那块不透明）；遮名胶带另画")
a.pil("page", ip_print(), group="base", role="深色主角页（Nightwatch）")
a.pil("covered", ip_print(covered=True), group="state", role="遮名态（页眉名字换成实心色块）")
a.pil("covered-faded", ip_print(covered=True, faded=True), group="state", role="遮名态淡复印版（T4，M02 画外换）")
a.pil("name-strip", ip_crop((18, 6, 160, 30)), role="名字条（裁出）")
a.pil("marks", ip_crop((30, 228, 690, 50)), role="刻度行（裁出）")
a.pil("phone-icon", ip_crop((602, 142, 104, 92)), role="电话图标（裁出）")
TAPE = ("background:rgba(222,205,160,.95);box-shadow:0 1px 2px rgba(60,40,10,.25);transform:rotate(-2deg);"
        "clip-path:polygon(0 4%,3% 0,97% 3%,100% 0,99% 50%,100% 100%,96% 97%,3% 100%,0 96%,1% 50%)")
a.add(DIV("tape", 48, 74, 160, 38, "", TAPE))
a.html("tape", role="遮名胶带（盖在页眉名字上）")


a = Asset("I-marks", 660, 60, box=[2150, 3050, 2810, 3110], nature="示意（刻度行 30 格）")
CELL = 660 / 30


def cells(lit=0, fails=0):
    out = ""
    for k in range(30):
        x = k * CELL + 2
        if k < lit:
            out += f"<rect x='{x:.1f}' y='6' width='{CELL - 5:.1f}' height='48' rx='2' fill='#E9E3D3'/>"
        if 28 <= k < 28 + fails:
            out += f"<rect x='{x:.1f}' y='6' width='{CELL - 5:.1f}' height='48' rx='2' fill='{CORAL}'/>"
    return out


a.add(SVG("cells", 660, 60, "".join(f"<rect x='{k * CELL + 2:.1f}' y='6' width='{CELL - 5:.1f}' height='48' rx='2' fill='none' stroke='#968F85' stroke-width='2'/>" for k in range(30))))
a.html("cells", group="base", role="30 格空框")
for f, lit in enumerate((7, 14, 21, 28), 1):
    a.add(SVG(f"lit-{f}", 660, 60, cells(lit)))
    a.html(f"lit-{f}", group="frame:lit", role=f"亮格第 {f} 帧（{lit} 格）")
a.add(SVG("fail-1", 660, 60, cells(28, 1)))
a.add(SVG("fail-2", 660, 60, cells(28, 2)))
a.html("fail-1", group="state", role="第 1 个失败格变色").html("fail-2", group="state", role="第 2 个失败格变色")

ink("L-alike", 150, 100, [("alike", hand("≈", 75, 92, 120, anchor="middle"))], screen=["≈"], box=[3150, 2950, 3300, 3050])
ink("L-head1", 700, 30, [("underline", path(wob([(10, 16), (350, 12), (690, 17)], 1301, 1.0), CORAL, 4.5))], box=[2150, 2850, 2850, 2880])
ink("L-head2", 650, 30, [("underline", path(wob([(10, 16), (320, 12), (640, 17)], 1302, 1.0), CORAL, 4.5))], box=[3650, 2950, 4300, 2980])
ink("L-30s", 180, 50, [("bracket", path("M6 6 L6 18 L40 18 L40 6", CORAL, 3.5) + hand("30 s", 54, 34, 30))], screen=["30 s"], box=[2150, 3120, 2330, 3170])
ink("L-15m", 660, 50, [("bracket", path("M6 4 L6 16 L654 16 L654 4", CORAL, 3.5) + hand("= 15 min", 330, 46, 30, anchor="middle"))], screen=["= 15 min"],
    box=[2150, 3170, 2810, 3220])

a = Asset("I-phone", 110, 90, box=[2700, 2950, 2810, 3040], nature="示意（电话图标 3 帧响铃）")
for f, rot in enumerate((-12, 12, 0), 1):
    a.add(SVG(f"ring-{f}", 110, 90, f"<g transform='rotate({rot} 55 45)'><rect x='22' y='10' width='66' height='66' rx='12' fill='#F3F0EA' stroke='{INK}' stroke-width='3'/>"
              f"<g transform='translate(33 21) scale(1.8)'><path d='M7 3h4l2 5-2.5 1.5a11 11 0 0 0 6 6L18 13l5 2v4a2 2 0 0 1-2 2A18 18 0 0 1 5 5a2 2 0 0 1 2-2z' fill='none' stroke='{INK}' stroke-width='1.6' stroke-linejoin='round'/></g></g>"
              + (path("M8 20 L16 26 M102 20 L94 26 M6 60 L15 56 M104 60 L95 56", CORAL, 3) if f != 3 else "")))
    a.html(f"ring-{f}", group="frame:ring", role=f"响铃第 {f} 帧")

strip("L-noword", 450, 60, [R("t", "no words needed", 1, size=34)], seed=1311, pad=(14, 4, 14, 4), screen=["no words needed"], box=[2150, 2740, 2600, 2800])
strip("L-recog", 660, 50, [R("t", "still recognizable with the name covered", 1, size=28)], seed=1312, pad=(14, 4, 14, 4),
      screen=["still recognizable with the name covered"], box=[2150, 3240, 2810, 3290])
ink("L-link", 700, 400, [("arrows", arrow([(380, 30), (200, 80), (90, 140)], seed=1321, sw=3.5) + arrow([(390, 50), (300, 200), (260, 300)], seed=1322, sw=3.5)
                          + arrow([(420, 50), (540, 180), (600, 330)], seed=1323, sw=3.5) + hand("from the interview", 400, 30, 30))],
    screen=["from the interview"], box=[2150, 2900, 2850, 3300])

a = Asset("L-mag", 300, 220, box=[2500, 2780, 2800, 3000], screen=["9.5px"], nature="示意（放大镜贴纸）")
a.add(SVG("glass", 300, 220, f"<circle cx='120' cy='100' r='84' fill='#FBFAF6' stroke='#fff' stroke-width='10'/><circle cx='120' cy='100' r='84' fill='none' stroke='{INK}' stroke-width='6'/>"
          + path("M182 160 L270 206", INK, 16) + path("M182 160 L270 206", "#fff", 4)))
a.add(T("lens", 50, 70, 140, 60, "9.5px", cls="sn", size=24, extra="font-weight:800", align="center"))
a.html("glass", role="放大镜贴纸").html("lens", role="镜片里放大的小字（长大到 2 倍）")
ink("L-tiny", 700, 540, [(f"ring-{k + 1}", path(wob(__import__("v5_lib").loop_pts(x, y, 70, 34, seed=1330 + k), 1330 + k, 0.6), CORAL, 3.5, dash="8 7"))
                         for k, (x, y) in enumerate(((120, 60), (560, 110), (150, 380), (560, 470)))], box=[2150, 2760, 2850, 3300])
strip("L-95", 660, 80, [R("t", "smallest text 9.5px (as measured in that test)", 1, size=34)], seed=1341, screen=["smallest text 9.5px (as measured in that test)"],
      box=[2150, 3300, 2810, 3380])
ink("L-loop", 280, 200, [("loop", arrow([(60, 120), (40, 60), (110, 26), (200, 50), (210, 120), (140, 150), (100, 110), (150, 80)], seed=1351, sw=4)
                          + hand("back-and-forth", 140, 190, 30, anchor="middle"))], screen=["back-and-forth"], box=[2870, 2740, 3150, 2940])

# ================================================================ U-M

strip("M-worth", 390, 65, [R("t", "worth the hour?", 1, size=36)], seed=1401, pad=(14, 4, 14, 4), screen=["worth the hour?"], box=[5670, 1725, 6060, 1790])
a = Asset("M-design", 390, 343, box=[5670, 1815, 6060, 2158], screen=["DESIGN.md", "Illustration"], nature="示意（浅色文件页）")
a.add(DIV("page", 0, 0, 390, 343, T("page", 24, 18, 340, 56, "DESIGN.md", cls="mn", size=36, extra="font-weight:700")
          + "".join(f"<div class='L' style='left:24px;top:{100 + k * 36}px;width:{300 - (k * 37) % 90}px;height:10px;border-radius:5px;background:#B7AE9C'></div>" for k in range(5))
          + "".join(f"<div class='L' style='left:{24 + k * 50}px;top:290px;width:40px;height:26px;border-radius:4px;border:2px solid {INK};background:{c}'></div>"
                    for k, c in enumerate(("#3B3732", "#968F85", "#D3B68A", "#F5F0E4")))
          + "<div class='ill' style='right:10px;bottom:6px'>Illustration</div>", f"background:#FBFAF6;border:3px solid {INK};border-radius:6px"))
a.html("page")

a = Asset("M-pages", 730, 196, box=[4910, 2191, 5640, 2387], screen=["PRODUCT.md + DESIGN.md → every page follows", "Illustration"], nature="示意")
a.add(T("text", 10, 150, 620, 40, "PRODUCT.md + DESIGN.md → every page follows", size=26))
a.add(ILL("text", 650, 178))
a.html("text", role="一行字 + Illustration")
MP = lambda x: (f"<div class='L' style='left:{x}px;top:6px;width:200px;height:136px;background:#FBFAF6;border:3px solid {INK};border-radius:6px'>"
                f"<div style='margin:14px;height:16px;width:120px;background:#3B3732;border-radius:3px'></div><div style='margin:0 14px;height:8px;width:150px;background:#B7AE9C;border-radius:4px'></div>"
                f"<div style='margin:14px;height:28px;width:80px;background:{CORAL};border-radius:6px'></div></div>")
for f in range(3):
    a.add(DIV(f"pages-{f + 1}", 0, 0, 730, 196, "".join(MP(10 + 240 * k) for k in range(f + 1))))
    a.html(f"pages-{f + 1}", group="frame:pages", role=f"第 {f + 1} 帧（{f + 1} 张小页）")

a = Asset("M-clash", 390, 204, box=[5670, 2183, 6060, 2387], screen=["pages that clash", "Illustration"], nature="示意线稿 + 珊瑚叉")
a.add(SVG("draw", 390, 204, f"<rect x='20' y='10' width='160' height='150' fill='#FBFAF6' stroke='{INK}' stroke-width='3'/>"
          f"<rect x='40' y='30' width='120' height='30' fill='#3B3732'/><rect x='30' y='80' width='60' height='60' rx='30' fill='none' stroke='{INK}' stroke-width='3' stroke-dasharray='6 5'/>"
          f"<rect x='100' y='76' width='70' height='70' fill='#D3B68A' stroke='{INK}' stroke-width='3' transform='rotate(8 135 111)'/>"
          + path(wob([(30, 20), (170, 150)], 1411, 1), CORAL, 6) + path(wob([(170, 20), (30, 150)], 1412, 1), CORAL, 6)))
a.add(T("draw", 196, 50, 186, 80, "pages that clash", size=30))
a.add(ILL("draw", 300, 186))
a.html("draw")

a = Asset("M-aud", 370, 261, box=[4910, 1897, 5280, 2158], screen=["study the audience first"], nature="示意线稿贴纸")
a.add(SVG("draw", 370, 261, "".join(path(wob([(x - 22, 160), (x - 20, 120), (x, 104), (x + 20, 120), (x + 22, 160)], 1420 + k, 0.8), INK, 3) + f"<circle cx='{x}' cy='86' r='16' fill='none' stroke='{INK}' stroke-width='3'/>"
                                   for k, x in enumerate((70, 140, 210)))
          + f"<circle cx='270' cy='90' r='50' fill='none' stroke='{INK}' stroke-width='5'/>" + path("M306 126 L350 170", INK, 10)))
a.add(T("draw", 14, 196, 340, 50, "study the audience first", size=28, align="center"))
a.html("draw")

a = strip("M-more", 730, 147, [R("l1", "more steps: polish · check · improve", 1, size=40), R("l1", HW("not covered here", "hl-not"), 0.8, size=34)], seed=1431,
          screen=["more steps: polish · check · improve", "not covered here"], box=[4910, 1725, 5640, 1872], pad=(18, 12, 18, 12))
a.hl("hl-not")
strip("M-span", 340, 82, [R("t", "interview <span style='letter-spacing:.2em'>· · · · →</span> reviews", 1, size=30)], seed=1441, screen=["interview → reviews"],
      box=[5260, 3032, 5600, 3114])
strip("A-cost2", 340, 73, [R("t", "far more tokens", 1, size=36)], seed=1442, screen=["far more tokens"], box=[5260, 2771, 5600, 2844])
strip("M-unk", 340, 155, [R("l1", "includes answering & choosing?", 1.3, size=32), R("l1", "not stated", 0.8, size=32, color="#8A4A33")], seed=1443,
      screen=["includes answering & choosing?", "not stated"], box=[5260, 2861, 5600, 3016], pad=(18, 12, 18, 12))


def mcard(aid, w, t, box, seed):
    a = Asset(aid, w, 408, box=box, screen=[t, "Illustration"], nature="示意（B2 卡片）")
    a.paper("news", seed=seed)
    a.add(DIV("card", 30, 30, w - 60, 250, "".join(f"<div style='margin:{14 if k == 0 else 8}px 16px 0;height:{24 if k == 0 else 10}px;width:{(w - 140) - k * 40}px;"
                                                 f"background:{'#3B3732' if k == 0 else '#B7AE9C'};border-radius:4px'></div>" for k in range(4)),
              f"border:3px solid {INK};border-radius:8px;background:#FBFAF6"))
    a.add(T("card", 30, 300, w - 60, 70, t, size=36, align="center"))
    a.add(ILL("card", w - 90, 384))
    a.html("card")


mcard("M-home", 570, "your company's home page", [3310, 5465, 3880, 5873], 1451)
mcard("M-tool", 550, "a tool only you use", [3910, 5465, 4460, 5873], 1452)
strip("M-v1", 570, 147, [R("t", "worth an hour: homepage, landing page, first impression", 1, size=38)], seed=1461,
      screen=["worth an hour: homepage, landing page, first impression"], box=[3310, 5890, 3880, 6037], pad=(18, 12, 18, 12))
strip("M-v2", 550, 147, [R("t", "two minutes is fine: internal tools", 1, size=38)], seed=1462, screen=["two minutes is fine: internal tools"],
      box=[3910, 5890, 4460, 6037], pad=(18, 12, 18, 12))
a = Asset("M-simple", 510, 392, box=[3930, 5473, 4440, 5865], screen=["Illustration"], nature="示意（淡复印示意页，自己生成）")
a.page("page", "<div style='position:absolute;inset:0;background:#fff'></div>"
       "<div class='abs' style='left:24px;top:22px;width:160px;height:18px;border-radius:4px;background:#1B2A4A'></div>"
       + "".join(f"<div class='abs' style='left:24px;top:{70 + 40 * k}px;width:390px;height:28px;border-radius:5px;border:1.5px solid #C9CED6'></div>" for k in range(4))
       + "<div class='abs' style='left:24px;top:240px;width:120px;height:34px;border-radius:7px;background:#1B2A4A'></div>"
       + "<div class='tag br' style='right:8px;bottom:8px;font-size:9px;padding:2px 5px'>Illustration</div>", css=BASE_CSS, ink="faded", seed=1471)
a = Asset("M-ok", 180, 66, box=[4280, 5440, 4460, 5506], screen=["decent ✓"], nature="珊瑚色小贴纸")
a.add(DIV("ok", 4, 4, 172, 58, T("ok", 0, 0, 172, 58, "decent ✓", size=30, align="center", color="#FFF7E6"),
          f"background:{CORAL};border:4px solid #fff;outline:2px solid {INK};border-radius:12px;transform:rotate(3deg)"))
a.html("ok")

# ================================================================ U-N

strip("N-title", 730, 65, [R("t", "No secret weapon", 1, size=40)], seed=1501, pad=(16, 4, 16, 4), screen=["No secret weapon"], box=[5260, 2730, 5990, 2795])
a = Asset("N-trio", 730, 179, box=[5260, 2812, 5990, 2991], screen=["Don Norman", "Dieter Rams", "Massimo Vignelli"], nature="屏显字（三张 B2 名字卡）")
a.note = "制作卡写各 230×220，素材框只有 179 高，按各 230×170 出；三帧依次多拍下一张（每帧一张卡单独成图）"
for k, n in enumerate(("Don Norman", "Dieter Rams", "Massimo Vignelli")):
    sub = Asset(f"N-trio-card-{k + 1}", 230, 170, reg=False)
    sub.paper("news", seed=1510 + k)
    sub.add(T("n", 16, 16, 198, 138, n, size=38, align="center"))
    sub.html("n")
    a.layers.append({"name": f"card-{k + 1}", "kind": "sub", "sub": sub, "group": "layer", "at": (5 + k * 245, 4), "role": f"第 {k + 1} 帧拍下：{n}"})

a = Asset("N-proc", 730, 131, box=[5260, 3008, 5990, 3139],
          screen=["Product interview → facts first", "Lighthouse, fire panel → borrow from real life", "Rules + two reviews → fight the average"], nature="屏显字（B2 横条）")
a.paper("news", seed=1521)
for k, t in enumerate(("Product interview → facts first", "Lighthouse, fire panel → borrow from real life", "Rules + two reviews → fight the average")):
    a.add(T(f"row-{k + 1}", 16, 8 + k * 39, 600, 37, t, size=25))
    a.html(f"row-{k + 1}", role=t)
for f in range(3):
    eye = f"<g transform='translate(670 64)'>" + (path("M-30 0 Q0 -24 30 0 Q0 24 -30 0", INK, 3) + f"<circle r='8' fill='{INK}'/>" if f == 0 else "") \
        + (path("M-30 0 Q0 -24 30 0 Q0 24 -30 0", INK, 3) + path("M0 -40 L0 -26", HL, 4) if f == 1 else "") \
        + (f"<circle cy='-6' r='22' fill='{HL}' stroke='{INK}' stroke-width='3'/>" + path("M-10 22 L10 22 M-8 30 L8 30", INK, 3) if f == 2 else "") + "</g>"
    a.add(SVG(f"doodle-{f + 1}", 730, 131, eye))
    a.html(f"doodle-{f + 1}", group="frame:doodle", role=["眼睛", "眼睛 → 灯泡", "灯泡"][f])

a = Asset("N-walls", 730, 245, box=[5260, 3155, 5990, 3400], screen=["the default template", "build"], nature="示意（build 格和淡灰箭头）")
a.paper("news", seed=1531)
a.add(DIV("build", 560, 70, 150, 110, T("build", 0, 0, 150, 110, "build", size=40, align="center"), f"border:3px solid {INK};border-radius:8px"))
a.html("build", role="中间一格 build")
for f, x2 in enumerate((260, 140, 168)):
    a.add(SVG(f"arrow-{f + 1}", 730, 245, path(f"M20 125 L{x2} 125", "#9A9488", 8) + path(f"M{x2 - 20} 105 L{x2} 125 L{x2 - 20} 145", "#9A9488", 8)))
    a.add(T(f"arrow-{f + 1}", 20, 150, 300, 40, "the default template", size=24, color="#7A746A"))
    a.html(f"arrow-{f + 1}", group="frame:arrow", role=f"箭头第 {f + 1} 帧（冲到第一道线前撞停）")
for aid, t1, t2, box in (("N-wall1", "bans", "before building", [5440, 3167, 5560, 3388]), ("N-wall2", "two reviews", "after", [5700, 3167, 5820, 3388])):
    ink(aid, 120, 221, [("wall", path(wob([(60, 10), (60, 150)], 1540, 1), CORAL, 10)
                         + hand(t1, 60, 180, 20, anchor="middle") + hand(t2, 60, 206, 15, anchor="middle"))], screen=[t1, t2], box=box)
strip("N-steal", 730, 41, [R("t", "worth stealing", 1, size=28)], seed=1551, pad=(14, 3, 14, 3), screen=["worth stealing"], box=[5260, 3155, 5990, 3196])
a = Asset("N-skill", 730, 196, box=[5260, 3204, 5990, 3400], screen=["your field's know-how → your SKILL.md"], nature="示意（B2 卡片）")
a.paper("news", seed=1561)
a.add(T("text", 20, 10, 690, 60, "your field's know-how → your " + HW("SKILL.md", "hl-skill"), size=36))
a.html("text").hl("hl-skill")
for k in range(3):
    a.add(DIV("rules", 70, 82 + k * 34, 400 - k * 60, 12, "", "background:#B7AE9C;border-radius:6px"))
    a.add(DIV("rules", 30, 76 + k * 34, 24, 24, "", f"border:2.5px solid {INK};border-radius:4px"))
a.html("rules", role="规则行（三行框）")
for f in range(3):
    a.add(SVG(f"ticks-{f + 1}", 730, 196, "".join(check(30, 66 + k * 34, 0.75, seed=1570 + k) for k in range(f + 1))))
    a.html(f"ticks-{f + 1}", group="frame:ticks", role=f"打勾第 {f + 1} 帧")
strip("N-tomorrow", 405, 240, [R("l1", "today: Impeccable", 1, size=40), R("l2", "tomorrow: something else", 1, size=40)], seed=1581,
      screen=["today: Impeccable", "tomorrow: something else"], box=[1710, 1840, 2115, 2080], pad=(22, 20, 22, 20))

# N-trail：全景里淡淡画出小炸一路走过、飞过的路线。路线点照《全片制作卡.md》4.1 节每次移动的小炸起止点连成；
# 显示框 10800×5400，0.16 倍下线宽约 3 像素 → 显示线宽 19；成图按 0.25 倍（显示 4 像素 = 成图 1 像素）
TRAIL_BOX = (700, 900, 11500, 6300)


def trail_points():
    card = (EP / "storyboard/全片制作卡.md").read_text()
    sec = card[card.index("### 4.1"):card.index("### 4.2")]
    pts = []
    for line in sec.splitlines():
        cells = line.split("|")
        if len(cells) < 7:
            continue
        for m in re.finditer(r"（(\d+), (\d+)）→（(\d+), (\d+)）", cells[6]):
            p1, p2 = (int(m[1]), int(m[2])), (int(m[3]), int(m[4]))
            if not pts or pts[-1] != p1:
                pts.append(p1)
            pts.append(p2)
    return pts


def trail(W, H):
    s = W / (TRAIL_BOX[2] - TRAIL_BOX[0])
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pts = [((x - TRAIL_BOX[0]) * s, (y - TRAIL_BOX[1]) * s) for x, y in trail_points()]
    col = (217, 119, 87, 200)
    dash, gap = 60 * s, 45 * s
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        L = math.hypot(x2 - x1, y2 - y1)
        t = 0.0
        while t < L:
            t2 = min(L, t + dash)
            d.line([(x1 + (x2 - x1) * t / L, y1 + (y2 - y1) * t / L), (x1 + (x2 - x1) * t2 / L, y1 + (y2 - y1) * t2 / L)], fill=col, width=max(1, round(19 * s)))
            t = t2 + gap
    return im


a = Asset("N-trail", TRAIL_BOX[2] - TRAIL_BOX[0], TRAIL_BOX[3] - TRAIL_BOX[1], box=list(TRAIL_BOX), nature="珊瑚色细虚线路线图（按 4.1 节小炸起止点连成）")
a.scale = 0.25
a.note = "成图按 0.25 倍（显示 4 像素 = 成图 1 像素），只在 0.16 倍全景里用；点列照制作卡 4.1 节小炸那一列"
a.pil("trail", trail, role="路线（细虚线）")
