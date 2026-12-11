"""卡 08 素材：U-H、U-I、U-J（P33–P48）。"""

from __future__ import annotations

import math

from make07_lib import BASE_CSS
from v5_lib import (CORAL, HL, HW, ILL, INK, SVG, Asset, DIV, R, T, arrow, check, hand, ink, loop, path, strip, wave, wob)

PAPER_HEX = "#F5F0E4"
LIGHT_WIN = f"background:#FBFAF6;border:3px solid {INK};border-radius:10px"


def win_bar(w, title="", tabs=()):
    tab = "".join(f"<span style='margin-left:10px;font:600 13px Inter;color:{INK};border:2px solid {INK};border-radius:6px;padding:2px 8px'>{t}</span>" for t in tabs)
    dots = "".join(f"<span style='width:13px;height:13px;border-radius:50%;background:{c};box-shadow:inset 0 0 0 1px rgba(0,0,0,.18);margin-right:6px'></span>"
                   for c in ("#FF5F56", "#FFBD2E", "#27C93F"))  # 标准红黄绿，不用灰点
    return (f"<div style='position:absolute;left:0;top:0;width:{w}px;height:34px;border-bottom:3px solid {INK};display:flex;align-items:center;padding-left:12px'>"
            + dots + f"<span style='margin-left:12px;font:600 14px Menlo,monospace;color:{INK}'>{title}</span>{tab}</div>")


def window(a, name, w, h_, title="", tabs=(), ill=True, x=0, y=0):
    a.add(DIV(name, x, y, w, h_, win_bar(w - 6, title, tabs) + (f"<div class='ill' style='right:10px;bottom:6px'>Illustration</div>" if ill else ""), LIGHT_WIN))


# ================================================================ U-H

ink("H-why", 260, 261, [("q", hand("?", 130, 225, 250, anchor="middle"))], screen=["?"], box=[10460, 2897, 10720, 3158])

a = Asset("H-prompt", 360, 285, box=[7560, 3085, 7920, 3370], screen=["Build me a medical website. Make it professional."], nature="示意（输入框便签）")
a.paper("news", seed=901)
a.add(DIV("box", 22, 26, 316, 230, "", f"border:3px solid {INK};border-radius:10px;background:rgba(255,255,255,.35)"))
a.add(SVG("box", 360, 285, f"<circle cx='310' cy='230' r='14' fill='{INK}'/><path d='M304 230 L316 230 M311 225 L316 230 L311 235' stroke='#F5F0E4' stroke-width='2.5' fill='none'/>"))
a.html("box", role="输入框")
FULL = "Build me a medical website. Make it professional."
for k in range(6):
    n = round(len(FULL) * (k + 1) / 6)
    a.add(T(f"type-{k + 1}", 40, 40, 280, 170, FULL[:n] + ("|" if k < 5 else ""), size=30, extra="justify-content:flex-start"))
    a.html(f"type-{k + 1}", group="frame:type", role=f"逐字打出第 {k + 1} 帧")

a = Asset("H-stamp", 540, 555, box=[6990, 2815, 7530, 3370], screen=["not answered"], nature="珊瑚色问号印章（路径），依次盖上")
for k in range(3):
    y = k * 190 + 88
    a.add(SVG(f"stamp-{k + 1}", 540, 555, f"<g transform='translate(440 {y}) rotate(-10)'><rect x='-80' y='-60' width='160' height='120' rx='14' fill='none' stroke='{CORAL}' stroke-width='5'/>"
              f"<text y='18' text-anchor='middle' font-family='Kalam' font-weight='700' font-size='70' fill='{CORAL}'>?</text>"
              f"<text y='48' text-anchor='middle' font-family='Kalam' font-weight='700' font-size='19' fill='{CORAL}'>not answered</text></g>"))
    a.html(f"stamp-{k + 1}", role=f"第 {k + 1} 个问号印章")

strip("H-ctx", 360, 57, [R("t", "these three = context", 1, size=28)], seed=903, pad=(12, 4, 12, 4), screen=["these three = context"], box=[7560, 2733, 7920, 2790])

a = Asset("H-bell", 1120, 540, box=[8140, 690, 9260, 1230], screen=["most common", "Illustration"], nature="示意图（中黑细线钟形曲线）")
pts = [(40 + 1040 * i / 80, 480 - 380 * math.exp(-((i / 80 - 0.5) ** 2) / 0.018)) for i in range(81)]
a.add(SVG("curve", 1120, 540, path("M30 482 L1090 482", INK, 3) + path("M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts), INK, 4)))
a.add(T("label", 470, 40, 180, 50, "most common", size=28, align="center"))
a.add(SVG("label", 1120, 540, path("M560 92 L560 112", INK, 3)))
a.add(ILL("curve", 1030, 515))
a.html("curve", role="钟形曲线（按描线画出）").html("label", role="顶点小标 most common")

a = Asset("H-fill", 440, 326, box=[8480, 797, 8920, 1123], screen=["Get started"], nature="示意（渐层块和假按钮贴纸，一张张堆上来）")
BLOCKS = [(40, 200, 220, 90, "linear-gradient(135deg,#B9A7F5,#8FD8EA)", ""), (180, 150, 220, 90, "linear-gradient(135deg,#F2B8C6,#C7B8F5)", ""),
          (90, 90, 230, 60, CORAL, "Get started"), (250, 200, 170, 80, "linear-gradient(135deg,#9FE3D0,#B9C6F5)", "")]
for f in range(4):
    html_ = "".join(f"<div class='L' style='left:{x}px;top:{y}px;width:{w}px;height:{hh}px;border-radius:14px;background:{bg};border:4px solid #fff;outline:2px solid {INK};"
                    f"transform:rotate({(k * 7) % 12 - 6}deg);font:400 26px/{hh - 8}px Marker;color:#fff;text-align:center'>{t}</div>" for k, (x, y, w, hh, bg, t) in enumerate(BLOCKS[:f + 1]))
    a.add(DIV(f"stack-{f + 1}", 0, 0, 440, 326, html_))
    a.html(f"stack-{f + 1}", group="frame:stack", role=f"第 {f + 1} 帧（{f + 1} 张）")

strip("H-ask", 440, 57, [R("t", "make it ask first?", 1, size=30)], seed=905, pad=(12, 4, 12, 4), screen=["make it ask first?"], box=[8140, 625, 8580, 682])
strip("H-gh", 490, 65, [R("t", "Impeccable <span style='font-size:.62em'>a front-end design skill</span>", 1, size=34)], seed=906, pad=(12, 4, 12, 4),
      screen=["Impeccable", "a front-end design skill"], box=[8110, 1725, 8600, 1790])
strip("H-link", 490, 49, [R("t", "github.com/pbakaus/impeccable", 1, cls="mn", size=22)], seed=907, pad=(12, 4, 12, 4),
      screen=["github.com/pbakaus/impeccable"], box=[8110, 1799, 8600, 1848])

a = Asset("H-chat", 1150, 523, box=[8110, 1864, 9260, 2387], screen=["install the skill from this link", "✓ installed", "Illustration"], nature="示意（对话窗口线稿）")
window(a, "window", 1150, 523, tabs=("Claude Code", "Codex"))
a.add(DIV("window", 600, 70, 500, 60, T("window", 0, 0, 500, 60, "install the skill from this link", cls="hd", size=28, align="center"),
          f"border:2.5px solid {INK};border-radius:14px"))
for f, (t, pct) in enumerate((("installing…", 0.25), ("installing…", 0.7), ("✓ installed", 1.0))):
    bar = f"<div style='position:absolute;left:0;top:44px;width:400px;height:16px;border:2.5px solid {INK};border-radius:8px'><div style='width:{pct * 100:.0f}%;height:100%;background:{CORAL};border-radius:6px'></div></div>"
    a.add(DIV(f"install-{f + 1}", 60, 170, 420, 70, T(f"install-{f + 1}", 0, 0, 400, 40, t, cls="mn", size=24) + bar))
    a.html(f"install-{f + 1}", group="frame:install", role=f"安装进度第 {f + 1} 帧")
a.html("window", group="base", role="窗口边框 + Claude Code / Codex 标签 + 用户消息")
a.layers.insert(0, a.layers.pop())

# ================================================================ U-I

a = Asset("I-regular", 570, 286, box=[8510, 1864, 9080, 2150], screen=["regular AI", "glance → build"], nature="示意线稿")
a.add(T("draw", 20, 10, 300, 44, "regular AI", size=32))
a.add(T("draw", 20, 236, 400, 40, "glance → build", size=28))
a.add(SVG("draw", 570, 286, path(wob([(40, 140), (90, 100), (140, 140), (90, 180), (40, 140)], 911, 0.8), INK, 3.5) + f"<circle cx='90' cy='140' r='14' fill='{INK}'/>"
          + path("M190 140 L250 140", INK, 3.5) + path("M240 130 L254 140 L240 150", INK, 3.5)
          + path(wob([(300, 200), (360, 110)], 912, 0.5), INK, 6) + f"<rect x='330' y='86' width='70' height='36' rx='5' transform='rotate(34 365 104)' fill='none' stroke='{INK}' stroke-width='3.5'/>"))
for f in range(3):
    bl = "".join(f"<rect x='{430 + (i % 2) * 52 - (i // 2 % 2) * 26}' y='{200 - (i // 2) * 40}' width='50' height='38' fill='{CORAL if i % 3 == 0 else '#F5F0E4'}' stroke='{INK}' stroke-width='3'/>"
                 for i in range(2 * (f + 1)))
    a.add(SVG(f"blocks-{f + 1}", 570, 286, bl))
a.html("draw", role="眼睛和锤子线稿 + 字")
for f in range(3):
    a.html(f"blocks-{f + 1}", group="frame:blocks", role=f"积木第 {f + 1} 帧")

a = Asset("I-steps", 620, 114, box=[8640, 1725, 9260, 1839], screen=["1 Confirm product facts", "2 Choose a visual direction", "3 Build"], nature="屏显字（B2 横条）")
a.paper("news", seed=921)
for k, t in enumerate(("1 Confirm product facts", "2 Choose a visual direction", "3 Build")):
    x = 12 + k * 200
    a.add(DIV(f"step-{k + 1}", x, 14, 192, 86, T(f"step-{k + 1}", 8, 0, 176, 86, t, size=24, align="center"), f"border:2.5px solid {INK};border-radius:8px"))
    a.add(SVG(f"tick-{k + 1}", 620, 114, check(x + 150, 10, 1.0, seed=930 + k, sw=5)))
    a.add(SVG(f"ring-{k + 1}", 620, 114, loop(x + 96, 57, 104, 52, seed=935 + k)))
for k in range(3):
    a.html(f"step-{k + 1}", role=f"第 {k + 1} 格")
for k in range(3):
    a.html(f"tick-{k + 1}", role=f"第 {k + 1} 格的珊瑚勾").html(f"ring-{k + 1}", role=f"第 {k + 1} 格的珊瑚圈")

a = Asset("I-term", 1150, 213, box=[8110, 2174, 9260, 2387], screen=["/impeccable", "Uptime monitor for solo engineers…", "Four questions before building anything.", "Illustration"],
          nature="示意（浅色终端）")
window(a, "window", 1150, 213, title="terminal")
a.html("window", group="base", role="终端窗口")
STEPS = ["> /imp", "> /impeccable", "> /impeccable Uptime", "> /impeccable Uptime monitor for", "> /impeccable Uptime monitor for solo", "> /impeccable Uptime monitor for solo engineers…"]
for f, t in enumerate(STEPS):
    a.add(T(f"type-{f + 1}", 30, 56, 1080, 50, t + "▌", cls="mn", size=28))
    a.html(f"type-{f + 1}", group="frame:type", role=f"打字第 {f + 1} 帧")
a.add(T("asking", 30, 56, 1080, 50, "> /impeccable Uptime monitor for solo engineers…", cls="mn", size=28))
a.add(T("asking", 30, 116, 1080, 50, "Four questions before building anything.", cls="mn", size=28, color="#8A4A33"))
a.html("asking", group="state", role="换图态：停下来提问的那一屏")

Q4 = ["What real material can the page use?", "What should happen when someone presses the main button?", "What else does it do?",
      "What would make it " + HW("feel wrong", "hl-feel") + "?"]
ANS = ["Sample data is fine if labeled", "Collect email + URL on the page", "Just this one thing", "No enterprise-SaaS look, but not bare either"]
a = Asset("I-4q", 1150, 458, box=[6510, 1725, 7660, 2183],
          screen=["What real material can the page use?", "What should happen when someone presses the main button?", "What else does it do?", "What would make it feel wrong?", "Illustration"],
          nature="示意（对话窗口）")
a.note = "回答 3 帧：第 1 帧前两条，第 2 帧前三条，第 3 帧四条全有（回答原文同 v4 I-qs 的写法）"
window(a, "window", 1150, 458, title="impeccable")
a.html("window", group="base", role="对话窗口")
for k, q in enumerate(Q4):
    a.add(T(f"q{k + 1}", 30, 52 + k * 98, 640, 80, f"{k + 1}. " + q, cls="sn", size=26, extra="font-weight:700"))
    a.html(f"q{k + 1}", role=f"第 {k + 1} 问")
a.hl("hl-feel")
for f in range(3):
    n = f + 2
    html_ = "".join(T(f"ans-{f + 1}", 700, 52 + k * 98, 420, 80, "→ " + ANS[k], cls="hd", size=24, color="#8A4A33") for k in range(n))
    a.add(html_)
    a.html(f"ans-{f + 1}", group="frame:answers", role=f"回答第 {f + 1} 帧（{n} 条）")

strip("I-notasked", 770, 180, [R("t", "asked: features, non-features, user task, no-go zones", 1, size=44)], seed=941,
      screen=["asked: features, non-features, user task, no-go zones"], box=[6510, 2207, 7280, 2387], pad=(20, 16, 20, 16))
a = Asset("I-swatch", 350, 180, box=[7310, 2207, 7660, 2387], screen=["not asked: colors, fonts", "Aa"], nature="示意线稿 + 珊瑚划线")
a.add(SVG("draw", 350, 180, "".join(f"<rect x='{20 + k * 62}' y='60' width='54' height='54' rx='6' fill='{c}' stroke='{INK}' stroke-width='3'/>"
                                   for k, c in enumerate(("#F5F0E4", "#D3B68A", "#968F85")))
          + f"<text x='225' y='112' font-family='Inter' font-weight='800' font-size='56' fill='none' stroke='{INK}' stroke-width='2.5'>Aa</text>"))
a.add(T("draw", 14, 128, 320, 40, "not asked: colors, fonts", size=24))
a.add(T("draw", 14, 8, 320, 40, "", size=10))
a.add(SVG("strike", 350, 180, path(wob([(14, 120), (180, 70), (330, 58)], 951, 1.2), CORAL, 6)))
a.html("draw", role="三格色块 + Aa 线稿 + 字").html("strike", role="珊瑚划线")
ink("I-why", 470, 57, [("why", hand("problem first → colors later", 8, 42, 34))], screen=["problem first → colors later"], box=[6510, 1725, 6980, 1782])

a = Asset("I-pmd", 730, 662, box=[5140, 1725, 5870, 2387],
          screen=["PRODUCT.md", "Users: Solo engineers maintaining side projects", "Confirmed: 30-second checks, two failures, phone call",
                  "Explicitly NOT built: quiet hours, SMS, status pages", "Illustration"], nature="示意（浅色文件页）")
a.add(DIV("page", 0, 0, 730, 662, f"<div class='ill' style='right:12px;bottom:10px'>Illustration</div>", f"background:#FBFAF6;border:3px solid {INK};border-radius:6px"))
a.add(T("page", 34, 24, 600, 70, "PRODUCT.md", cls="mn", size=46, extra="font-weight:700"))
a.html("page", group="base", role="文件页 + 标题")
a.add(T("users", 34, 120, 660, 110, "<b>Users:</b> Solo engineers maintaining side projects", cls="sn", size=32))
a.add(T("confirmed", 34, 246, 660, 110, "<b>Confirmed:</b> 30-second checks, two failures, phone call", cls="sn", size=32))
a.add(DIV("stamp", 34, 384, 520, 64, T("stamp", 0, 0, 520, 64, "Explicitly NOT built", size=40, align="center", color=CORAL),
          f"border:4px solid {CORAL};border-radius:8px;transform:rotate(-2deg)"))
a.html("users", role="Users 一段").html("confirmed", role="Confirmed 一段").html("stamp", role="Explicitly NOT built 印章")
NOS = ["no quiet hours", "no SMS", "no status pages"]
for f in range(3):
    a.add("".join(T(f"no-{f + 1}", 60 + k * 210, 470, 200, 150, "✗ " + NOS[k], size=30) for k in range(f + 1)))
    a.add(T(f"no-{f + 1}", 34, 610, 640, 1, "", size=6))
    a.html(f"no-{f + 1}", group="frame:no", role=f"第 {f + 1} 帧（{f + 1} 条 no）")

a = Asset("I-tip", 270, 66, box=[5670, 1733, 5940, 1799], screen=["our tip"], nature="珊瑚色小贴纸")
a.add(DIV("tip", 4, 4, 262, 58, T("tip", 0, 0, 262, 58, "our tip", size=34, align="center", color="#FFF7E6"),
          f"background:{CORAL};border:4px solid #fff;outline:2px solid {INK};border-radius:12px;transform:rotate(-2deg)"))
a.html("tip")
strip("I-agents", 390, 343, [
    R("l1", "AGENTS.md", 0.7, cls="mn", size=30),
    R("l2", "Before changing the front end, read PRODUCT.md. Use the impeccable skill for design.", 2.4, cls="hd", size=30),
    R("l2", "(illustration)", 0.35, cls="sn", size=13, color="#6E675C"),
], seed=961, screen=["AGENTS.md", "Before changing the front end, read PRODUCT.md. Use the impeccable skill for design.", "(illustration)"],
    box=[5670, 1815, 6060, 2158], pad=(22, 18, 22, 14))
ink("I-arrow", 420, 131, [("arrow", arrow([(400, 20), (300, 100), (120, 110), (14, 60)], seed=971, sw=4.5, head=16))], box=[5640, 2174, 6060, 2305])

# ================================================================ U-J

a = Asset("J-solo", 640, 475, box=[7020, 625, 7660, 1100], screen=["solo engineers"], nature="示意线稿（一个人、一台笔记本）")
a.add(SVG("draw", 640, 475, path(wob([(270, 150), (262, 100), (290, 66), (340, 66), (362, 104), (354, 150), (318, 170), (290, 166)], 981, 1.0, closed=True), INK, 3.5)
          + path(wob([(230, 300), (250, 200), (316, 180), (384, 200), (404, 300)], 982, 1.0), INK, 3.5)
          + path("M160 330 L480 330 L520 400 L120 400 Z", INK, 3.5) + f"<rect x='200' y='230' width='240' height='100' rx='8' fill='#FBFAF6' stroke='{INK}' stroke-width='3.5'/>"
          + path("M230 260 L330 260 M230 285 L300 285", INK, 3) + f"<circle cx='410' cy='262' r='8' fill='{CORAL}'/>"))
a.add(T("draw", 120, 410, 400, 56, "solo engineers", size=40, align="center"))
a.html("draw")

strip("J-feel", 470, 85, [R("t", "Core feeling:", 1, size=46)], seed=991, screen=["Core feeling:"], box=[6510, 625, 6980, 710])
a = strip("J-nw", 470, 155, [R("t", "night watch", 1, size=58, align="center")], seed=992, screen=["night watch"], box=[6510, 725, 6980, 880])
a.add(DIV("stamp", 18, 16, 434, 122, "", f"border:6px solid {INK};border-radius:10px;transform:rotate(-2deg)"))
a.html("stamp", role="印章框（中黑粗）")

a = Asset("J-quiet", 470, 387, box=[6510, 900, 6980, 1287], screen=["quiet the rest of the time"], nature="示意线稿")
a.add(SVG("moon", 470, 387, path(wob([(300, 40), (260, 70), (250, 120), (276, 162), (330, 176), (296, 140), (290, 92), (300, 40)], 1001, 0.6), INK, 3.5)))
a.add(SVG("line", 470, 387, path("M20 250 L450 250", INK, 4)))
a.add(T("moon", 20, 300, 430, 60, "quiet the rest of the time", size=32, align="center"))
a.html("moon", role="月亮 + 字").html("line", role="平线（按描线画出）")

a = strip("J-3am", 260, 167, [], seed=1011, screen=["3 a.m."], box=[7020, 1120, 7280, 1287], layers=False)
a.add(SVG("t", 260, 167, f"<circle cx='70' cy='86' r='44' fill='none' stroke='{INK}' stroke-width='4'/>" + path("M70 86 L70 58 M70 86 L90 98", INK, 4)
          + path("M36 46 L52 34 M104 46 L88 34 M46 128 L38 142 M94 128 L102 142", INK, 4)))
a.add(T("t", 128, 50, 120, 70, "3 a.m.", size=40))
a.html("t", role="闹钟线稿 + 3 a.m.")

a = Asset("J-loud", 360, 167, box=[7300, 1120, 7660, 1287], screen=["loud as a fire alarm"], nature="示意线稿（珊瑚色警铃，3 帧震动）")
for f, rot in enumerate((-8, 8, -4)):
    a.add(SVG(f"bell-{f + 1}", 360, 167, f"<g transform='rotate({rot} 70 70)'>" + path("M40 100 Q40 30 70 26 Q100 30 100 100 Z", CORAL, 4) + path("M30 104 L110 104", CORAL, 4)
              + f"<circle cx='70' cy='116' r='7' fill='{CORAL}'/></g>" + (path("M118 40 L134 30 M122 70 L142 70 M20 40 L6 30", CORAL, 3.5) if f != 2 else "")))
    a.html(f"bell-{f + 1}", group="frame:bell", role=f"震动第 {f + 1} 帧")
a.add(T("label", 150, 50, 205, 70, "loud as a fire alarm", cls="hd", size=28, color=CORAL))
a.html("label")

strip("J-world", 1150, 57, [R("t", "real-world systems that do the same job", 1, size=32)], seed=1021, pad=(14, 4, 14, 4),
      screen=["real-world systems that do the same job"], box=[4910, 625, 6060, 682])

a = Asset("J-signal", 640, 321, box=[5420, 699, 6060, 1020], screen=["watch quietly for hours", "raise the signal fast", "Illustration"], nature="示意图（中黑细线）")
a.add(SVG("line", 640, 321, path("M20 230 L440 230 L470 60 L500 230 L620 230", INK, 4)))
a.add(T("line", 30, 246, 380, 40, "watch quietly for hours", size=26))
a.add(T("line", 380, 10, 250, 40, "raise the signal fast", size=24, align="right"))
a.add(ILL("line", 550, 300))
a.add(SVG("ring", 640, 321, loop(470, 110, 44, 64, seed=1031)))
a.html("line", role="平线 + 冲高（按描线画出）+ 两行字").html("ring", role="冲高处珊瑚圈")

ROWS7 = ["1 hospital night-shift chart", "2 telephone switchboard", "3 fire alarm panel", "4 lighthouse keeper's log", "5 seismograph drum",
         "6 broadcast tally light", "7 hotel wake-up note"]
a = Asset("J-table", 1150, 255, box=[4910, 1040, 6060, 1295], screen=ROWS7 + ["Illustration"], nature="示意（表格纸）")
a.paper("news", seed=1041)
for k, t in enumerate(ROWS7):
    a.add(T(f"row-{k + 1}", 30, 10 + k * 33, 700, 32, t, size=24))
    a.add(SVG(f"row-{k + 1}", 1150, 255, path(f"M24 {42 + k * 33} L1126 {42 + k * 33}", "#B7AE9C", 1.5)))
a.add(ILL("ill", 1060, 236))
for k in range(7):
    a.html(f"row-{k + 1}", role=ROWS7[k] + ("（可单独放大）" if k == 3 else ""))
a.html("ill")
for k in (1, 3, 4):
    a.add(SVG(f"ring-{k}", 1150, 255, loop(250, 26 + (k - 1) * 33, 240, 19, seed=1050 + k)))
    a.html(f"ring-{k}", role=f"第 {k} 行的珊瑚圈")
TICKROWS = [2, 5, 6, 7]
for f in range(4):
    a.add(SVG(f"ticks-{f + 1}", 1150, 255, "".join(check(740, 10 + (r - 1) * 33, 0.7, seed=1060 + r) for r in TICKROWS[:f + 1])))
    a.html(f"ticks-{f + 1}", group="frame:ticks", role=f"小勾第 {f + 1} 帧")

strip("J-quote", 490, 141, [R("t", "silent 99.99% of the time, deafening once", 1, size=40)], seed=1071, screen=["silent 99.99% of the time, deafening once"],
      box=[4910, 699, 5400, 840], pad=(18, 12, 18, 12))

PIPS = {1: [(2, 2)], 2: [(1, 1), (3, 3)], 3: [(1, 1), (2, 2), (3, 3)], 4: [(1, 1), (3, 1), (1, 3), (3, 3)], 5: [(1, 1), (3, 1), (2, 2), (1, 3), (3, 3)], 6: [(1, 1), (3, 1), (1, 2), (3, 2), (1, 3), (3, 3)]}


def die(face, rot, dx=0):
    pips = "".join(f"<circle cx='{20 + 25 * x}' cy='{20 + 25 * y}' r='8' fill='{INK}'/>" for x, y in PIPS[face])
    return f"<g transform='translate({25 + dx} 25) rotate({rot} 50 50)'><rect x='0' y='0' width='100' height='100' rx='16' fill='#FBFAF6' stroke='{INK}' stroke-width='4'/>{pips}</g>"


a = Asset("J-die", 150, 150, box=[5830, 1070, 5980, 1220], screen=["4"], nature="示意线稿（骰子）")
for f, (face, rot) in enumerate(((2, 20), (5, 55), (3, 100), (6, 150)), 1):
    a.add(SVG(f"roll-{f}", 150, 150, die(face, rot)))
    a.html(f"roll-{f}", group="frame:roll", role=f"滚动第 {f} 帧")
a.add(SVG("landed-4", 150, 150, die(4, 0)))
a.html("landed-4", group="state", role="停在 4 点")
ink("J-main", 180, 50, [("main", hand("main proposal", 4, 36, 26))], screen=["main proposal"], box=[5880, 1230, 6060, 1280])
a = Asset("J-dicelog", 490, 165, box=[4910, 855, 5400, 1020],
          screen=["Ran concept-seed direction roll → #4 lighthouse log / light characteristic (seed c6f35674)", "Illustration"], nature="示意（浅色终端纸条）")
a.add(DIV("log", 0, 0, 490, 165, T("log", 16, 10, 458, 128, "Ran concept-seed direction roll → #4 lighthouse log / light characteristic (seed c6f35674)", cls="mn", size=21)
          + "<div class='ill' style='right:10px;bottom:6px'>Illustration</div>", f"background:#FBFAF6;border:3px solid {INK};border-radius:8px"))
a.html("log")

a = Asset("J-ball", 200, 147, box=[8580, 690, 8780, 837], nature="示意（小球沿曲线滚回顶点）")
for f, (x, y) in enumerate(((20, 120), (70, 80), (120, 45), (170, 24)), 1):
    a.add(SVG(f"ball-{f}", 200, 147, f"<circle cx='{x}' cy='{y}' r='14' fill='{CORAL}' stroke='{INK}' stroke-width='3'/>"))
    a.html(f"ball-{f}", group="frame:ball", role=f"第 {f} 帧")

a = Asset("J-peak", 580, 65, box=[8680, 625, 9260, 690], screen=["tech blue", "a few cards", "generic dashboard"], nature="示意小贴纸")
for k, (t, x, w) in enumerate((("tech blue", 0, 150), ("a few cards", 160, 170), ("generic dashboard", 340, 236))):
    a.add(DIV(f"sticker-{k + 1}", x + 3, 5, w - 6, 55, T(f"sticker-{k + 1}", 0, 0, w - 6, 55, t, size=24, align="center"),
              f"background:{HL if k != 1 else '#F5F0E4'};border:3px solid #fff;outline:2px solid {INK};border-radius:10px;transform:rotate({(k - 1) * 3}deg)"))
    a.html(f"sticker-{k + 1}", role=t)

a = Asset("J-edge", 3900, 1100, box=[4400, 1000, 8300, 2100], screen=["edges · few pages go"], nature="珊瑚色长虚线 + 手写字（路径）")
a.note = "整张画布 0.3 倍下线宽约 4 像素：显示线宽 13"
a.add(SVG("edge", 3900, 1100, path(wob([(3880, 40), (3000, 300), (1800, 700), (600, 1000), (60, 1060)], 1081, 6), CORAL, 13, dash="50 34")
          + hand("edges · few pages go", 1900, 560, 110, rot=-17)))
a.html("edge")

strip("J-arg", 1150, 74, [R("t", "landing on the lighthouse ≠ a lighthouse website", 1, size=42)], seed=1091,
      screen=["landing on the lighthouse ≠ a lighthouse website"], box=[9710, 625, 10860, 699])

a = Asset("J-toss", 640, 334, box=[10220, 723, 10860, 1057], screen=["too bold", "not allowed"], nature="示意线稿（废纸篓和纸团）")
a.add(SVG("draw", 640, 334, path("M200 120 L440 120 L410 320 L230 320 Z", INK, 4) + "".join(path(f"M{240 + 40 * k} 140 L{250 + 34 * k} 300", INK, 2) for k in range(5))
          + "".join(f"<circle cx='{x}' cy='{y}' r='28' fill='#FBFAF6' stroke='{INK}' stroke-width='3'/>" + path(f"M{x - 16} {y - 6} L{x + 10} {y + 10} M{x - 8} {y + 14} L{x + 14} {y - 12}", INK, 2)
                    for x, y in ((280, 100), (360, 86), (480, 280)))))
a.add(T("draw", 20, 30, 200, 60, "too bold", size=40))
a.add(SVG("strike", 640, 334, path(wob([(14, 66), (210, 52)], 1101, 1.5), CORAL, 6) + hand("not allowed", 20, 140, 36)))
a.html("draw", role="废纸篓 + 纸团 + too bold").html("strike", role="划掉 + not allowed")

a = Asset("J-flash", 230, 237, box=[9710, 723, 9940, 960], screen=["flashing rhythm"], nature="示意线稿（灯塔，3 帧光束）")
a.add(SVG("tower", 230, 237, path("M96 190 L106 70 L126 70 L136 190 Z", INK, 3.5) + f"<rect x='100' y='48' width='32' height='22' fill='none' stroke='{INK}' stroke-width='3.5'/>"
          + path("M96 40 L116 24 L136 40", INK, 3.5) + path("M60 190 L172 190", INK, 3.5) + path("M100 110 L132 100 M98 150 L134 140", INK, 2.5)))
a.add(T("tower", 10, 200, 210, 34, "flashing rhythm", size=24, align="center"))
a.html("tower", role="灯塔线稿 + 字")
for f, op in enumerate((1, 0.35, 1)):
    a.add(SVG(f"beam-{f + 1}", 230, 237, f"<path d='M116 59 L10 20 L10 100 Z M116 59 L222 20 L222 100 Z' fill='{HL}' opacity='{op * 0.7}' stroke='{CORAL}' stroke-width='2'/>"))
    a.html(f"beam-{f + 1}", group="frame:beam", role=f"光束第 {f + 1} 帧")

a = Asset("J-night", 220, 237, box=[9960, 723, 10180, 960], screen=["dark night"], nature="示意（夜色小块；深色主角 + 淡复印版）")
NIGHT = ("<div style='position:absolute;inset:0;background:linear-gradient(180deg,#141B3C,#26305E)'></div>"
         + "".join(f"<div class='abs' style='left:{x}px;top:{y}px;width:4px;height:4px;border-radius:50%;background:#F5F0E4'></div>" for x, y in ((30, 30), (110, 22), (60, 70), (130, 90), (20, 110)))
         + "<div class='abs' style='left:100px;top:40px;width:36px;height:36px;border-radius:50%;box-shadow:-9px 4px 0 0 #FFE08A'></div>"
         + "<div class='abs' style='left:0;right:0;bottom:16px;text-align:center;font:400 26px Marker;color:#F5F0E4'>dark night</div>")
a.page("night", NIGHT, ink="dark", seed=1111, edge=False)
a.page("faded", NIGHT, ink="faded", seed=1111, group="state", edge=False)

ink("J-warn", 470, 240, [("warn", "".join(path(wob([(50 + 55 * k, 40 + 20 * k), (80 + 60 * k, 120), (50 + 55 * k, 200 - 20 * k)], 1121 + k, 1.0), CORAL, 4) for k in range(3))
                          + hand("distant warning", 245, 130, 26))], screen=["distant warning"], box=[9710, 980, 10180, 1220])
strip("J-faster", 1150, 60, [R("t", "help an engineer understand the product faster?", 1, size=34)], seed=1131, pad=(14, 4, 14, 4),
      screen=["help an engineer understand the product faster?"], box=[9710, 1235, 10860, 1295])

a = Asset("J-dec", 1150, 670, box=[9710, 1725, 10860, 2395], screen=["Keep it, take an alternate, or re-roll", "Illustration"], nature="示意（浅色浏览器框）")
window(a, "frame", 1150, 670, title="decision.html")
a.add(T("frame", 30, 46, 900, 44, "Keep it, take an alternate, or re-roll", cls="sn", size=30, extra="font-weight:800"))
a.html("frame", group="base")

a = Asset("J-cards", 580, 482, box=[9740, 1815, 10320, 2297], screen=["Lighthouse log", "First viewport", "The case", "Risk"], nature="示意（主提案卡）")
a.add(DIV("card", 0, 0, 580, 482, T("card", 24, 16, 530, 60, "Lighthouse log", cls="sn", size=40, extra="font-weight:800"), f"background:#FBFAF6;border:3px solid {INK};border-radius:12px"))
a.html("card", group="base", role="卡片 + 标题")
for k, t in enumerate(("First viewport", "The case", "Risk")):
    y = 100 + k * 120
    a.add(T(f"sec-{k + 1}", 24, y, 530, 40, t, cls="sn", size=28, extra="font-weight:700"))
    a.add(DIV(f"sec-{k + 1}", 24, y + 50, 480, 10, "", "background:#B7AE9C;border-radius:5px"))
    a.add(DIV(f"sec-{k + 1}", 24, y + 70, 380, 10, "", "background:#B7AE9C;border-radius:5px"))
    a.html(f"sec-{k + 1}", role=t)
a.add(SVG("passed", 580, 482, path(wob([(30, 440), (550, 40)], 1141, 2), CORAL, 6) + hand("passed", 400, 470, 36)))
a.html("passed", role="斜划一笔 + passed")

a = Asset("J-rivals", 490, 482, box=[10350, 1815, 10840, 2297], screen=["RIVAL", "Dark-First Developer Console", "Illustration"], nature="示意（三张叠放的对手卡，不编名字）")
for k in (2, 1):
    a.add(DIV(f"rival-{k + 1}", 30 + k * 30, 20 + k * 26, 390, 380, f"<div class='L' style='left:14px;top:14px;font:400 18px Marker;color:{CORAL}'>RIVAL</div>"
              f"<div class='L' style='left:20px;top:56px;width:220px;height:24px;border-radius:6px;background:#B7AE9C'></div>",
              f"background:#F5F0E4;border:3px solid {INK};border-radius:12px;transform:rotate({k * 3}deg)"))
a.add(DIV("dark-first", 0, 80, 400, 380, f"<div class='L' style='left:14px;top:14px;font:400 18px Marker;color:{CORAL}'>RIVAL</div>"
          + T("dark-first", 20, 50, 360, 90, "Dark-First Developer Console", cls="sn", size=32, extra="font-weight:800")
          + f"<div class='L' style='left:20px;top:160px;width:360px;height:180px;border-radius:8px;background:#3B3732'></div>"
          + "<div class='ill' style='right:10px;bottom:6px'>Illustration</div>", f"background:#FBFAF6;border:3px solid {INK};border-radius:12px"))
a.html("rival-3", role="后面第 3 张").html("rival-2", role="后面第 2 张").html("dark-first", role="Dark-First Developer Console（可放大）")
for f, on in enumerate((1, 2, 3)):
    a.add(SVG(f"light-{f + 1}", 490, 482, "".join(f"<circle cx='{60 + 30 * i}' cy='{290}' r='9' fill='{CORAL if i < on else '#6E675C'}'/>" for i in range(3))))
    a.html(f"light-{f + 1}", group="frame:light", role=f"状态灯第 {f + 1} 帧")

a = Asset("J-btns", 1100, 74, box=[9740, 2313, 10840, 2387], screen=["Keep it", "Take an alternate", "Re-roll"], nature="示意（三颗按钮）")
for k, (t, x, w) in enumerate((("Keep it", 20, 260), ("Take an alternate", 330, 380), ("Re-roll", 760, 260))):
    a.add(DIV(f"btn-{k + 1}", x, 8, w, 58, T(f"btn-{k + 1}", 0, 0, w, 58, t, cls="sn", size=26, extra="font-weight:800", align="center",
                                             color="#FBFAF6" if k == 0 else INK), f"background:{INK if k == 0 else '#FBFAF6'};border:3px solid {INK};border-radius:10px"))
    a.html(f"btn-{k + 1}", role=t)

ink("J-person", 150, 82, [("person", path(wob([(14, 8), (14, 46), (24, 38), (32, 56), (40, 52), (32, 34), (46, 34)], 1151, 0.4, closed=True), CORAL, 3)
                           + f"<text x='56' y='34' font-family='Kalam' font-weight='700' font-size='17' fill='{CORAL}'>a person</text>"
                           + f"<text x='22' y='74' font-family='Kalam' font-weight='700' font-size='17' fill='{CORAL}'>makes the call</text>")],
    screen=["a person makes the call"], box=[10690, 2223, 10840, 2305])
strip("J-why2", 490, 74, [R("t", "engineers feel at home", 1, size=24), R("t", "quiet the rest of the time", 1, size=24)], seed=1161, pad=(14, 4, 14, 4), gap=0,
      screen=["engineers feel at home", "quiet the rest of the time"], box=[10350, 1725, 10840, 1799])

a = Asset("J-qbar", 1100, 74, box=[9740, 2313, 10840, 2387], screen=["graphite base", "1px hairline dividers", "syntax colors only for status"], nature="屏显字（B2 横条）")
a.paper("news", seed=1171)
a.add(DIV("swatch", 14, 18, 38, 38, "", f"background:#3B3732;border:2px solid {INK};border-radius:4px"))
a.html("swatch", role="石墨色样块")
for k, (t, x, w) in enumerate((("graphite base", 64, 260), ("1px hairline dividers", 340, 330), ("syntax colors only for status", 690, 400))):
    a.add(T(f"seg-{k + 1}", x, 6, w, 62, t, size=28))
    a.html(f"seg-{k + 1}", role=t)
