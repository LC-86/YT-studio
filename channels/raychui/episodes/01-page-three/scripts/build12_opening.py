"""第 08 步（#12，开头部分 P01–P05）：在全片数据上重排开头 0–71.95 秒，并把回访 L 改停到新的停留点。

    python3 scripts/build12_opening.py            # 写 layout.json、route.json，打印自查
    python3 scripts/build12_opening.py --check    # 只自查，不写文件

输入是 #11 交付时的全片数据（Git 提交 02c1aa3），输出写回期目录；P06 起（71.95 秒以后）原样保留，只有：
- 回访 L（580.2 秒起）改停到开头新的停留点（同一位置、同一取景），L 的四个占位块挪到第三页旁边；
- P10、P30 回访 c15 的位置和取景不变（开头最后一站仍停 c15、取景相同），它们的六个占位块挪到小炸右侧空处。
之后的修改直接改两份 JSON，不必再跑本脚本（再跑会从 02c1aa3 重来）。

画面（画布像素，地面线 y=2050，小炸画出来约 325 高、手在脚底上方约 158）：
- A 第三页（P01–P03）：一张撕下来的季度复盘第 3 页（4700–5852 × 1335–2007），本季一栏由 AI 写进去；
  小炸在页右侧和页前走动：指数字、贴老板的便签、画出空栏、退到页边想、推开幻灯片露出背后的记录、把三项写进空栏。
- C 三项决定（P04）：THEN 章 + 标题，三张正反理由卡叠着贴在页边，小炸走进“会议室”门，指出分歧。
- D 再问一次（P05）：NEXT 章 + 季度日历（标出早期的问题和季末会议），逐日检查一格格画出来，报警落在早期那天；
  走到 c15，历史回测、并行一季两张卡，盖 PROPOSED 章，提前天数和误报率留空。
"""

import json
import math
import random
import subprocess
import sys
from pathlib import Path

EP = Path(__file__).resolve().parents[1]
EP_REL = "channels/raychui/episodes/01-page-three"
BASE_REV = "02c1aa3"
OUT_T = 71.95  # 开头部分到此为止（之后是 P06 原样）
L_T = 580.2  # 回访 L 从这一刻起重排

G = 2050
A = "episodes/01-page-three/assets/opening/"
V = "reference/v11/assets/"
REG = (380, 1265)  # page3 站点区域左上角

INK, NAVY, CORAL, RED, MUTED = "#1A1A1A", "#1B2A4A", "#D97757", "#E03A2F", "#6B645C"


def base(name):
    out = subprocess.check_output(["git", "show", f"{BASE_REV}:{EP_REL}/{name}"], cwd=EP)
    return json.loads(out)


def r3(v):
    return round(v, 3)


# ======================================================================
# 动画轨道小工具
# ======================================================================
def fade(t, d=0.35, to=1.0):
    return {"keys": [{"t": r3(t), "v": 0}, {"t": r3(t + d), "v": to, "ease": "cubic"}]}


def wipe(t, d=0.6):
    return {"keys": [{"t": r3(t), "v": 0}, {"t": r3(t + d), "v": 1}]}


def draw(t, d=0.5):
    return {"keys": [{"t": r3(t), "v": 0}, {"t": r3(t + d), "v": 1}]}


def spring(t, frm, to, damping=12, stiffness=220, mass=0.45):
    return {"spring": {"start": r3(t), "damping": damping, "stiffness": stiffness, "mass": mass}, "from": frm, "to": to}


def show(t):
    return [{"from": r3(t)}]


def pop(t, s0=0.7):
    """贴上去：不透明度和缩放用同一个弹簧（v11 胶带、便签的写法）。"""
    return {"opacity": spring(t, 0, 1), "scale": spring(t, s0, 1), "show": show(t)}


def slam(t, rot):
    """盖章：0.12 秒从大到小压下。"""
    return {
        "opacity": {"keys": [{"t": r3(t), "v": 0}, {"t": r3(t + 0.1), "v": 0.95, "ease": "cubic"}]},
        "scale": {"keys": [{"t": r3(t), "v": 1.45}, {"t": r3(t + 0.14), "v": 1, "ease": "cubic"}]},
        "rotate": rot,
        "show": show(t),
    }


def land(t, dy=-40, rot0=-10, rot1=-2):
    """便签落下：v11 更新便签的写法。"""
    return {
        "opacity": {"keys": [{"t": r3(t), "v": 0}, {"t": r3(t + 0.3), "v": 1, "ease": "cubic"}]},
        "translateY": {"keys": [{"t": r3(t), "v": dy}, {"t": r3(t + 0.3), "v": 0, "ease": "cubic"}]},
        "rotate": {"keys": [{"t": r3(t), "v": rot0}, {"t": r3(t + 0.3), "v": rot1, "ease": "cubic"}]},
        "scale": {"keys": [{"t": r3(t), "v": 1.12}, {"t": r3(t + 0.3), "v": 1, "ease": "cubic"}]},
        "show": show(t),
    }


# ======================================================================
# 元素小工具（坐标写画布坐标，进站点时减去区域左上角）
# ======================================================================
def st(e):
    """画布坐标 → page3 站点内坐标。"""
    e = dict(e)
    if isinstance(e.get("x"), (int, float)):
        e["x"] = r3(e["x"] - REG[0])
    if isinstance(e.get("y"), (int, float)):
        e["y"] = r3(e["y"] - REG[1])
    return e


def text(id_, s, x, y, family="marker", size=30, color=NAVY, **kw):
    font = {"family": family, "size": size, "color": color}
    font.update(kw.pop("font", {}))
    e = {"type": "text", "id": id_, "text": s, "font": font, "x": x, "y": y, "style": {"whiteSpace": "pre-line"}}
    e.update(kw)
    return e


def image(id_, src, x, y, width, **kw):
    e = {"type": "image", "id": id_, "src": src, "x": x, "y": y, "width": width}
    e.update(kw)
    return e


def path(id_, x, y, w, h, strokes, **kw):
    e = {"type": "path", "id": id_, "x": x, "y": y, "width": w, "height": h, "viewBox": f"0 0 {w} {h}", "paths": strokes}
    e.update(kw)
    return e


def stroke(d, color=INK, width=4, t=None, dur=0.5, opacity=None):
    s = {"d": d, "stroke": color, "strokeWidth": width, "linecap": "round", "linejoin": "round"}
    if t is not None:
        s["draw"] = draw(t, dur)
    if opacity is not None:
        s["opacity"] = opacity
    return s


def pts_d(pts):
    return "M " + " ".join(f"{x:.1f} {y:.1f}" for x, y in pts)


def wobbly_ellipse(cx, cy, rx, ry, seed, turns=1.08, n=48):
    rnd = random.Random(seed)
    pts = []
    for i in range(n + 1):
        a = -2.2 + 2 * math.pi * turns * i / n
        k = 1 + rnd.uniform(-0.04, 0.04)
        pts.append((cx + rx * k * math.cos(a), cy + ry * k * math.sin(a)))
    return pts_d(pts)


def wobbly_line(x0, y0, x1, y1, seed, n=10, amp=1.6):
    rnd = random.Random(seed)
    pts = [(x0 + (x1 - x0) * i / n + rnd.uniform(-amp, amp), y0 + (y1 - y0) * i / n + rnd.uniform(-amp, amp)) for i in range(n + 1)]
    return pts_d(pts)


def scribble(x0, y, length, seed, amp=4.5, step=9):
    """一行手写字的样子（看不清字的波浪线）。"""
    rnd = random.Random(seed)
    pts, x = [], x0
    while x < x0 + length:
        pts.append((x, y + rnd.uniform(-amp, amp)))
        x += step * rnd.uniform(0.7, 1.3)
    return pts_d(pts)


def arrow_head(x, y, ang, size=16):
    a1, a2 = ang + math.radians(150), ang - math.radians(150)
    return f"M {x + size * math.cos(a1):.1f} {y + size * math.sin(a1):.1f} L {x:.1f} {y:.1f} L {x + size * math.cos(a2):.1f} {y + size * math.sin(a2):.1f}"


def curve_arrow(p0, p1, bend, seed):
    """二次曲线箭头，返回 (线, 箭头)。"""
    (x0, y0), (x1, y1) = p0, p1
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    nx, ny = -(y1 - y0), (x1 - x0)
    ln = math.hypot(nx, ny) or 1
    cx, cy = mx + nx / ln * bend, my + ny / ln * bend
    rnd = random.Random(seed)
    pts = []
    for i in range(25):
        u = i / 24
        x = (1 - u) ** 2 * x0 + 2 * (1 - u) * u * cx + u * u * x1 + rnd.uniform(-0.8, 0.8)
        y = (1 - u) ** 2 * y0 + 2 * (1 - u) * u * cy + u * u * y1 + rnd.uniform(-0.8, 0.8)
        pts.append((x, y))
    ang = math.atan2(y1 - cy, x1 - cx)
    return pts_d(pts), arrow_head(x1, y1, ang)


# ======================================================================
# 第三页（A）：纸的位置和纸上内容的坐标
# ======================================================================
SHEET = (4700, 1335)  # 撕边图左上角（画布）
WIN = 36  # 撕边图里原图内容的偏移
SHIFT = -80  # P03 小炸把幻灯片推开的距离


def C(x, y):
    """第三页内容坐标（原图 1080×600 里的像素）→ 纸这个组里的坐标。"""
    return WIN + x, WIN + y


def canvas_of(x, y, shifted=False):
    """第三页内容坐标 → 画布坐标（不计 1° 的转角）。"""
    return SHEET[0] + WIN + x + (SHIFT if shifted else 0), SHEET[1] + WIN + y


# 本季一栏 “3,910” 在内容坐标 (610–705, 432–470)
NUM = (657, 452)
# 空栏（Why?）在内容坐标 765–1040 × 352–566
COL = (765, 352, 1040, 566)


def page3_elements():
    kids = [image("P01-sheet-paper", A + "page3-sheet.png", 0, 0, 1152)]
    # 本季的数字由 AI 写进去（“this quarter’s numbers”）
    kids.append(image("P01-q3", A + "page3-q3.png", WIN, WIN, 1080, wipe=wipe(3.4, 1.0), show=show(3.4)))
    # 首帧就在：假设的季度会议
    x, y = C(468, 70)
    kids.append(text("P01-hypothetical", "HYPOTHETICAL\nQUARTERLY MEETING", x, y, size=30, color=CORAL, rotate=-3,
                     font={"lineHeight": 0.95}))
    # 填好了：本季表头旁打个勾
    x, y = C(706, 380)
    kids.append(image("P01-filled", V + "props/check.png", x, y, 44, rotate=10, **pop(4.5)))
    # 指着这个数字：圈出来，写 −19%
    w, h = 190, 96
    cx, cy = C(*NUM)
    kids.append(path("P01-circle", cx - w / 2, cy - h / 2, w, h,
                     [stroke(wobbly_ellipse(w / 2, h / 2, 82, 36, 5), CORAL, 5, t=7.45, dur=0.45)], show=show(7.45)))
    x, y = C(612, 392)
    kids.append(text("P01-drop", "−19%", x - 70, y - 4, size=26, color=CORAL, rotate=-8, **pop(7.95)))
    # 老板的问题：便签贴在页右上空白处
    x, y = C(785, 132)
    sticky = {"type": "part", "part": "sticky-note", "id": "P01-ask", "x": x, "y": y,
              "params": {"paper": "yellow", "width": 250, "title": "your boss asks:", "headline": "Why did\nthis drop?", "ink": "navy"}}
    sticky.update(land(8.9, dy=-36, rot0=-8, rot1=4))
    kids.append(sticky)
    # 两个季度都在页上：表头下划线
    for i, (x0, x1) in enumerate([(372, 490), (576, 700)]):
        a, b = C(x0, 418)
        kids.append(path(f"P01-both-{i}", a - 4, b - 8, x1 - x0 + 8, 16,
                         [stroke(wobbly_line(4, 8, x1 - x0 + 4, 8, 20 + i), CORAL, 4, t=11.1 + 0.3 * i, dur=0.35)],
                         show=show(11.1 + 0.3 * i)))
    # 连写原因的一栏都没有：画出空栏，写 Why?
    x0, y0, x1, y1 = COL
    a, b = C(x0, y0)
    w, h = x1 - x0, y1 - y0
    box = [(3, 3), (w - 3, 4), (w - 2, h - 3), (4, h - 2), (3, 3)]
    kids.append(path("P01-why-col", a, b, w, h,
                     [stroke(pts_d(box), NAVY, 4, t=13.9, dur=0.7), stroke(wobbly_line(6, 52, w - 6, 52, 31), NAVY, 3, t=14.5, dur=0.3)],
                     show=show(13.9)))
    kids.append(text("P01-why", "Why?", a + 14, b + 6, size=34, color=CORAL, wipe=wipe(14.42, 0.42), show=show(14.42)))
    # P03 写进空栏：Change / Possible cause / Action，下面各一行模型写的字
    for i, (label, t) in enumerate([("Change", 30.0), ("Possible cause", 31.56), ("Action", 32.86)]):
        ry = b + 62 + i * 50
        kids.append(text(f"P03-{label.split()[-1].lower()}", label, a + 14, ry, size=24, color=NAVY, wipe=wipe(t, 0.5), show=show(t)))
        kids.append(path(f"P03-{label.split()[-1].lower()}-line", a + 14, ry + 30, w - 30, 14,
                         [stroke(scribble(2, 7, w - 40, 40 + i, amp=3.2, step=8), MUTED, 2.4, t=t + 0.45, dur=0.45)], show=show(t + 0.45)))
    # 能拿数字检验：从“可能的原因”拉一条线回到数字，打勾
    p0 = (x0 - 4, y0 + 135)
    p1 = (NUM[0] + 52, NUM[1] + 14)
    ln, hd = curve_arrow((p0[0] - 600, p0[1] - 380), (p1[0] - 600, p1[1] - 380), 26, 9)
    ox, oy = C(600, 380)
    kids.append(path("P03-check-arrow", ox, oy, 200, 140, [stroke(ln, CORAL, 4, t=36.0, dur=0.35), stroke(hd, CORAL, 4, t=36.3, dur=0.12)],
                     show=show(36.0)))
    x, y = C(990, 452)
    kids.append(image("P03-check-1", V + "props/check.png", x, y, 42, rotate=-8, **pop(36.15)))
    x, y = C(700, 520)
    kids.append(image("P03-check-2", V + "props/check.png", x, y, 38, rotate=12, **pop(36.45)))
    # 页脚：Felix 的季度复盘示例（胶带标签）
    x, y = C(430, 578)
    kids.append({"type": "group", "id": "P03-felix", "x": x, "y": y, "width": 640, "height": 56, "rotate": -2.5,
                 "children": [image("P03-felix-tape", "@paper/tape/cream-long.png", 0, -10, 640, height=76, style={"objectFit": "fill"}),
                              text("P03-felix-text", "Quarterly review example · Felix Rieseberg", 34, 8, family="hand", size=24, color=NAVY)],
                 **pop(22.45, 0.85)})
    # 页上的小东西（首帧就在）
    kids.append(image("P01-clip", V + "props/paperclip.png", 120, -26, 34, rotate=12))
    kids.append(image("P01-tab-coral", V + "props/tab-coral.png", -20, 190, 36, rotate=-90))
    kids.append(image("P01-tab-yellow", V + "props/tab-yellow.png", -18, 290, 34, rotate=-86))
    group = {
        "type": "group", "id": "P01-page3", "x": SHEET[0], "y": SHEET[1], "width": 1152, "height": 672,
        "rotate": {"keys": [{"t": 25.6, "v": -0.8}, {"t": 26.2, "v": -1.6, "ease": "cubic"}]},
        "translateX": {"keys": [{"t": 25.6, "v": 0}, {"t": 26.2, "v": SHIFT, "ease": "cubic"}]},
        "children": kids,
    }
    return group


def records_elements():
    """幻灯片背后的记录：一开始整张藏在第三页后面，P03 小炸一推，从页右边滑出来，停在小炸头顶上方。"""
    out = []
    for i, (name, fx, fy, rot, sx, sy) in enumerate([("orders", 5785, 1392, -5, 5420, 1420), ("tickets", 5985, 1446, 4, 5470, 1480)]):
        t0 = 25.7 + 0.1 * i
        out.append(image(f"P03-records-{name}", A + f"records-{name}.png", fx, fy, 280,
                         translateX={"keys": [{"t": t0, "v": sx - fx}, {"t": t0 + 0.55, "v": 0, "ease": "cubic"}]},
                         translateY={"keys": [{"t": t0, "v": sy - fy}, {"t": t0 + 0.55, "v": 0, "ease": "cubic"}]},
                         rotate={"keys": [{"t": t0, "v": 0}, {"t": t0 + 0.55, "v": rot, "ease": "cubic"}]}))
    return out


def zone_a_extras():
    out = []
    # 页边：LAB NOTES 章、咖啡渍（首帧就在）
    out.append({"type": "part", "part": "stamp", "id": "A-lab", "x": 4545, "y": 1400, "width": 128, "rotate": -9,
                "opacity": 0.9, "params": {"src": V + "props/stamp-lab.png"}})
    out.append(image("A-coffee", V + "props/coffee-ring.png", 4505, 1835, 190, opacity=0.45, rotate=20))
    # 记录 → 空栏的箭头（P03 “use those records”）
    p0 = (5800, 1610)
    col_top = canvas_of(COL[2] - 30, COL[1] + 8, shifted=True)
    ln, hd = curve_arrow((p0[0] - 5560, p0[1] - 1560), (col_top[0] - 5560, col_top[1] - 1560), 40, 3)
    out.append(path("P03-records-arrow", 5560, 1560, 300, 220, [stroke(ln, CORAL, 5, t=28.7, dur=0.5), stroke(hd, CORAL, 5, t=29.2, dur=0.12)],
                    show=show(28.7)))
    # P02 倒回去：小炸边走，上方写出 Rewind.；他头顶上一只空着的提问框（光标在闪），旁边落下问题便签
    out.append(path("P02-rewind-icon", 6380, 1462, 92, 56,
                    [stroke("M 44 6 L 6 28 L 44 50 Z", NAVY, 5, t=15.9, dur=0.25), stroke("M 86 6 L 48 28 L 86 50 Z", NAVY, 5, t=16.1, dur=0.25)],
                    show=show(15.9)))
    out.append(text("P02-rewind", "Rewind.", 6484, 1444, size=60, color=NAVY, wipe=wipe(15.95, 0.5), show=show(15.95),
                    font={"stroke": {"width": 1.8, "color": NAVY}}, rotate=-3))
    blink = [{"t": 16.75, "v": 0}, {"t": 16.95, "v": 1}]
    tt = 17.45
    while tt < 23.0:
        blink += [{"t": r3(tt), "v": 1}, {"t": r3(tt + 0.04), "v": 0}, {"t": r3(tt + 0.45), "v": 0}, {"t": r3(tt + 0.49), "v": 1}]
        tt += 0.9
    box = [
        text("P02-ask-label", "Ask AI", 22, 12, family="hand", size=24, color=MUTED),
        path("P02-ask-line", 20, 100, 400, 12, [stroke(wobbly_line(2, 6, 398, 6, 91), INK, 3)]),
        path("P02-ask-cursor", 30, 52, 8, 44, [stroke("M 4 2 L 4 42", NAVY, 4)], opacity={"keys": blink}),
        text("P02-ask-q", "?", 380, 40, size=52, color=CORAL, rotate=8, wipe=wipe(18.3, 0.3), show=show(18.3)),
    ]
    out.append({"type": "inkCard", "id": "P02-ask", "x": 6392, "y": 1546, "width": 440, "height": 140, "seed": 41, "fill": "card",
                "strokeWidth": 4, "jag": 3, "rotate": -1.5, "children": box,
                "opacity": spring(16.75, 0, 1), "scale": spring(16.75, 0.8, 1), "translateY": spring(16.75, -20, 0), "show": show(16.75)})
    out.append(image("P02-blot", V + "paper/ink-blot.png", 6290, 1925, 60, rotate=18, **{"opacity": fade(16.4, 0.4, 0.55), "show": show(16.4)}))
    sticky = {"type": "part", "part": "sticky-note", "id": "P02-prepare", "x": 6872, "y": 1452,
              "params": {"paper": "kraft", "width": 262, "title": "rewind…", "headline": "What could\nyou have asked\nthe AI to prepare?", "ink": "navy"}}
    sticky.update(land(18.44, dy=-30, rot0=4, rot1=-4))
    out.append(sticky)
    out.append(image("P02-star", V + "props/sticker-star-coral.png", 7108, 1440, 52, rotate=12, **pop(18.9)))
    return out


# ======================================================================
# C 三项决定（P04）
# ======================================================================
CARDS = [(7250, 1572, -6, 43.51), (7505, 1548, 2, 43.95), (7755, 1580, 5.5, 44.40)]


def decision_card(i, x, y, rot, t):
    w, h = 300, 400
    kids = [
        text(f"P04-card{i}-title", f"DECISION {i + 1}", 24, 20, size=30, color=NAVY),
        path(f"P04-card{i}-rule", 18, 66, w - 36, 12, [stroke(wobbly_line(2, 6, w - 38, 6, 60 + i), INK, 3)]),
        text(f"P04-card{i}-for", "For", 28, 82, family="hand", size=26, color="#3E7C59"),
        text(f"P04-card{i}-against", "Against", 160, 82, family="hand", size=26, color=RED),
        path(f"P04-card{i}-split", 146, 84, 10, 290, [stroke(wobbly_line(5, 2, 5, 288, 70 + i, amp=1.2), INK, 3)]),
    ]
    for j in range(3):
        kids.append(path(f"P04-card{i}-for{j}", 26, 132 + j * 44, 112, 16,
                         [stroke(scribble(2, 8, 104 - 14 * (j % 2), 80 + 10 * i + j, amp=3, step=8), MUTED, 2.6, t=48.21 + 0.12 * j + 0.1 * i, dur=0.3)],
                         show=show(48.21 + 0.12 * j + 0.1 * i)))
        kids.append(path(f"P04-card{i}-ag{j}", 160, 132 + j * 44, 116, 16,
                         [stroke(scribble(2, 8, 108 - 18 * ((j + 1) % 2), 90 + 10 * i + j, amp=3, step=8), MUTED, 2.6, t=48.99 + 0.12 * j + 0.1 * i, dur=0.3)],
                         show=show(48.99 + 0.12 * j + 0.1 * i)))
    # 分歧：红色闪电压在正反两栏的分界上（P04 “where people might disagree”）
    td = 51.95 + 0.28 * i
    kids.append(path(f"P04-card{i}-clash", 116, 250, 70, 110,
                     [stroke("M 40 4 L 16 50 L 44 52 L 22 104", RED, 6, t=td, dur=0.25)], show=show(td)))
    card = {"type": "inkCard", "id": f"P04-card{i}", "x": x, "y": y, "width": w, "height": h, "seed": 21 + i, "fill": "card",
            "strokeWidth": 4, "jag": 3, "children": kids, "rotate": rot,
            "opacity": spring(t, 0, 1), "scale": spring(t, 0.75, 1),
            "translateY": spring(t, -28, 0), "show": show(t)}
    return card


def zone_c():
    out = [{"type": "part", "part": "stamp", "id": "P04-then", "x": 7120, "y": 1376, "width": 138, "params": {"src": V + "props/stamp-then.png"},
            **slam(38.83, -7)}]
    out.append(text("P04-title", "What happens after that?", 7290, 1362, size=72, color=INK, wipe=wipe(38.95, 0.9), show=show(38.95),
                    font={"stroke": {"width": 2.2, "color": INK}, "letterSpacing": 0.01}))
    # “called a meeting to make decisions”：一张会议邀请先贴上来，议程三行空着；三张决定卡随后叠在它前面
    inv = [text("P04-invite-title", "MEETING", 20, 12, size=30, color=NAVY),
           text("P04-invite-when", "Thu 10:00 · decisions", 20, 52, family="hand", size=22, color=MUTED)]
    for j in range(3):
        tj = 42.03 + 0.14 * j
        inv.append(text(f"P04-invite-n{j}", f"{j + 1}.", 22, 88 + j * 30, family="hand", size=22, color=NAVY, wipe=wipe(tj, 0.12), show=show(tj)))
        inv.append(path(f"P04-invite-l{j}", 48, 104 + j * 30, 200, 8, [stroke(wobbly_line(2, 4, 198, 4, 97 + j, amp=1), MUTED, 2.4, t=tj + 0.05, dur=0.2)],
                        show=show(tj + 0.05)))
    out.append({"type": "inkCard", "id": "P04-invite", "x": 7560, "y": 1478, "width": 300, "height": 190, "seed": 45, "fill": "card",
                "strokeWidth": 3, "jag": 2, "rotate": 2.5, "children": inv,
                "opacity": spring(41.45, 0, 1), "scale": spring(41.45, 0.75, 1), "translateY": spring(41.45, -24, 0), "show": show(41.45)})
    for i, (x, y, rot, t) in enumerate(CARDS):
        out.append(decision_card(i, x, y, rot, t))
    # 会议室的门：“called a meeting” 时画出来；“You can walk in” 时小炸走进去
    out.append(path("P04-door", 8360, 1640, 190, 410,
                    [stroke("M 8 408 L 10 8 L 180 6 L 182 408", INK, 5, t=41.37, dur=0.4),
                     stroke("M 150 220 m -7 0 a 7 7 0 1 0 14 0 a 7 7 0 1 0 -14 0", INK, 4, t=41.72, dur=0.1)],
                    show=show(41.37)))
    out.append(text("P04-door-label", "MEETING\nROOM", 8388, 1662, size=26, color=NAVY, font={"lineHeight": 0.95}, wipe=wipe(41.5, 0.35),
                    show=show(41.5)))
    out.append(image("C-dot", V + "props/sticker-dot-yellow.png", 8196, 1404, 30, rotate=-8, **pop(39.6)))
    out.append(image("C-tab", V + "props/tab-navy.png", 8062, 1556, 36, rotate=14, **pop(44.6)))
    return out


# ======================================================================
# D 再问一次（P05）
# ======================================================================
CAL = (9080, 1440)  # 日历撕边图左上角
CAL_W = 1020
CAL_K = CAL_W / 992


def cal_xy(x, y):
    """日历原图内容坐标（920×270）→ 画布坐标。"""
    return CAL[0] + (36 + x) * CAL_K, CAL[1] + (36 + y) * CAL_K


def week_x(i):
    return cal_xy(30 + (700 - 30) * i / 13, 0)[0]


def zone_d():
    out = [{"type": "part", "part": "stamp", "id": "P05-next", "x": 9100, "y": 1372, "width": 140, "params": {"src": V + "props/stamp-next.png"},
            **slam(53.82, -6)}]
    out.append(text("P05-title", "Ask it once more.", 9270, 1366, size=56, color=INK, wipe=wipe(53.95, 0.8), show=show(53.95),
                    font={"stroke": {"width": 2, "color": INK}}))
    out.append(image("P05-calendar", A + "calendar-q3.png", CAL[0], CAL[1], CAL_W, rotate=-0.6, **pop(55.1, 0.85)))
    gy0, gy1 = cal_xy(0, 92)[1], cal_xy(0, 222)[1]
    # 早期的问题（W3）
    fx = week_x(2.35)
    out.append(path("P05-flag", fx - 6, gy0 + 4, 60, 72,
                    [stroke("M 6 70 L 6 4", INK, 4), {"d": "M 8 6 L 50 16 L 8 30 Z", "stroke": RED, "strokeWidth": 3, "fill": RED, "linejoin": "round"}],
                    **pop(56.36, 0.6)))
    out.append(text("P05-trouble", "trouble starts", fx + 50, gy0 + 6, family="hand", size=26, color=RED, rotate=-2, **pop(56.6, 0.85)))
    # 为什么要等到季末开会？
    mx0, my0 = cal_xy(722, 92)
    mx1, my1 = cal_xy(890, 222)
    ox, oy = 9250, 1420
    ln, hd = curve_arrow((fx + 60 - ox, gy0 - 22 - oy), (mx0 + 20 - ox, my0 - 14 - oy), -46, 12)
    out.append(path("P05-wait-arrow", ox, oy, 800, 300, [stroke(ln, CORAL, 4, t=59.0, dur=0.7), stroke(hd, CORAL, 4, t=59.7, dur=0.12)],
                    show=show(59.0)))
    out.append(text("P05-wait", "why wait?", 9545, 1462, family="hand", size=28, color=CORAL, rotate=-2, wipe=wipe(59.05, 0.5), show=show(59.05)))
    w, h = (mx1 - mx0) + 60, (my1 - my0) + 50
    out.append(path("P05-meeting-ring", mx0 - 30, my0 - 25, w, h,
                    [stroke(wobbly_ellipse(w / 2, h / 2, w / 2 - 6, h / 2 - 6, 14), CORAL, 5, t=59.94, dur=0.45)], show=show(59.94)))
    # 逐日检查：13 周 × 5 天的小勾一格格画出来
    ticks = []
    gx0, gx1 = week_x(0), week_x(13)
    for d in range(65):
        x = gx0 + (gx1 - gx0) * (d + 0.5) / 65 - gx0 + 6
        ticks.append(f"M {x - 3:.1f} 70 L {x:.1f} 78 L {x + 5:.1f} 60")
    out.append(path("P05-daily", gx0 - 6, gy0 + 6, gx1 - gx0 + 12, 96, [stroke(" ".join(ticks), NAVY, 2.6, t=62.12, dur=1.2)], show=show(62.12)))
    out.append(text("P05-daily-label", "daily check", week_x(10.2), gy0 + 90, family="hand", size=24, color=NAVY, wipe=wipe(62.4, 0.4), show=show(62.4)))
    # 只在重要变化时报警：落在早期那一天
    ax = gx0 + (gx1 - gx0) * (11 + 0.5) / 65
    out.append({"type": "group", "id": "P05-alert", "x": ax - 24, "y": gy0 + 52, "width": 48, "height": 48,
                "children": [path("P05-alert-dot", 0, 0, 48, 48, [{"d": "M 24 3 a 21 21 0 1 0 0.1 0 Z", "stroke": RED, "strokeWidth": 3, "fill": RED}]),
                             text("P05-alert-mark", "!", 16, 2, size=34, color="#FFFDF8")],
                **pop(63.10, 0.5)})
    out.append(text("P05-alert-label", "alert!", ax + 28, gy0 + 92, family="marker", size=24, color=RED, rotate=-4, **pop(63.3, 0.8)))
    # “early enough to move people or money”：小炸把便签拍在身旁、日历下方
    sticky = {"type": "part", "part": "sticky-note", "id": "P05-move", "x": 9124, "y": 1786,
              "params": {"paper": "yellow", "width": 236, "title": "early enough to", "headline": "move people\nor money", "ink": "navy"}}
    sticky.update(land(57.62, dy=-26, rot0=6, rot1=3))
    out.append(sticky)
    w2, h2 = 92, 92
    out.append(path("P05-alert-ring", ax - w2 / 2, gy0 + 76 - h2 / 2, w2, h2,
                    [stroke(wobbly_ellipse(w2 / 2, h2 / 2, 40, 40, 16), CORAL, 4, t=64.6, dur=0.4)], show=show(64.6)))
    return out


def final_cards():
    out = []
    bt = [
        text("P05-bt-title", "HISTORICAL\nBACKTEST", 26, 20, size=32, color=NAVY, font={"lineHeight": 0.95}),
        text("P05-bt-sub", "try it against past data", 26, 100, family="hand", size=22, color=MUTED),
        path("P05-bt-rule", 20, 138, 340, 10, [stroke(wobbly_line(2, 5, 338, 5, 81), INK, 3)]),
        text("P05-bt-lead", "Lead time:  ____ days", 26, 166, family="hand", size=28, color=NAVY),
        text("P05-bt-false", "False alarms:  ____", 26, 226, family="hand", size=28, color=NAVY),
        text("P05-bt-note", "to be measured", 26, 300, family="hand", size=22, color=CORAL),
    ]
    out.append({"type": "inkCard", "id": "P05-backtest", "x": 10175, "y": 1452, "width": 380, "height": 380, "seed": 51, "fill": "card",
                "strokeWidth": 4, "jag": 3, "rotate": -3, "children": bt,
                "opacity": spring(66.6, 0, 1), "scale": spring(66.6, 0.75, 1), "translateY": spring(66.6, -28, 0), "show": show(66.6)})
    sb = [
        text("P05-sb-title", "RUN SIDE BY SIDE", 26, 20, size=30, color=NAVY),
        text("P05-sb-sub", "for one quarter", 26, 62, family="hand", size=24, color=MUTED),
        path("P05-sb-rule", 20, 100, 360, 10, [stroke(wobbly_line(2, 5, 358, 5, 82), INK, 3)]),
        text("P05-sb-daily", "Daily check", 26, 124, family="hand", size=28, color=NAVY),
        text("P05-sb-daily-n", "caught:  ____", 46, 160, family="hand", size=26, color=NAVY),
        text("P05-sb-q", "Quarterly report", 26, 214, family="hand", size=28, color=NAVY),
        text("P05-sb-q-n", "caught:  ____", 46, 250, family="hand", size=26, color=NAVY),
        path("P05-sb-compare", 300, 150, 60, 130, [stroke("M 10 14 Q 52 64 10 116", CORAL, 4, t=70.7, dur=0.35),
                                                   stroke(arrow_head(10, 14, math.radians(-120), 12), CORAL, 4, t=71.0, dur=0.1),
                                                   stroke(arrow_head(10, 116, math.radians(120), 12), CORAL, 4, t=71.0, dur=0.1)],
             show=show(70.7)),
    ]
    out.append({"type": "inkCard", "id": "P05-parallel", "x": 10585, "y": 1466, "width": 400, "height": 360, "seed": 52, "fill": "card",
                "strokeWidth": 4, "jag": 3, "rotate": 2.5, "children": sb,
                "opacity": spring(68.1, 0, 1), "scale": spring(68.1, 0.75, 1), "translateY": spring(68.1, -28, 0), "show": show(68.1)})
    out.append({"type": "part", "part": "stamp", "id": "P05-proposed", "x": 10700, "y": 1392, "width": 236,
                "params": {"src": A + "stamp-proposed.png"}, **slam(69.6, -6)})
    out.append(image("D-clip", V + "props/paperclip.png", 10230, 1428, 30, rotate=-14, **pop(66.75)))
    return out


# ======================================================================
# 路线：小炸的走位、动作、道具，镜头
# ======================================================================
class Plan:
    def __init__(self, x0):
        self.path = [{"t": 0, "x": x0, "y": G}]
        self.acts = []
        self.holds = []
        self.cam = []
        self.sfx = []

    @property
    def x(self):
        return self.path[-1]["x"]

    def walk(self, x, t0, t1, y=G):
        last = self.path[-1]
        if last["t"] < t0:
            self.path.append({"t": r3(t0), "x": last["x"], "y": last["y"]})
        self.path.append({"t": r3(t1), "x": r3(x), "y": y, "ease": "linear"})
        self.act("walk", "right" if x > last["x"] else "left", t0, t1)

    def stay(self, t):
        last = self.path[-1]
        if last["t"] < t:
            self.path.append({"t": r3(t), "x": last["x"], "y": last["y"]})

    def act(self, name, facing, t0, t1):
        self.acts.append({"action": name, "facing": facing, "start": r3(t0), "end": r3(t1)})

    def hold(self, item, t0, t1):
        self.holds.append({"item": item, "start": r3(t0), "end": r3(t1)})

    def key(self, t, x, y, s, ease=None):
        k = {"t": r3(t), "x": r3(x), "y": r3(y), "scale": round(s, 4)}
        if ease:
            k["ease"] = ease
        self.cam.append(k)
        return k

    def glide(self, t1, x, y, sc, step=0.1):
        """从上一个镜头关键帧平滑漂到 (x, y, sc)：密集的 linear 关键帧，按 smoothstep 走（两端慢、中段快，不顿）。"""
        k0 = self.cam[-1]
        t0 = k0["t"]
        n = max(2, int(round((t1 - t0) / step)))
        for i in range(1, n + 1):
            u = i / n
            e = u * u * (3 - 2 * u)
            self.key(t0 + (t1 - t0) * u, k0["x"] + (x - k0["x"]) * e, k0["y"] + (y - k0["y"]) * e,
                     k0["scale"] + (sc - k0["scale"]) * e, "linear")

    def sound(self, at, name, vol):
        self.sfx.append({"src": V + f"sfx/{name}.wav", "at": r3(at), "volume": vol})


A0, A1, A2, A4, A5 = 5960, 5725, 6620, 5880, 6100
C1a, C1, C1d = 7150, 8230, 8455
D1, D2, C15 = 9000, 10150, 11210
C15_FRAME = (10847.5, 1737.5, 0.8)
END_FRAME = (10934.228, 1737.591, 0.8504)  # P06 起第一帧镜头（71.95 秒，原样保留）


def opening_route():
    p = Plan(A0)
    L, R = "left", "right"
    # ---- P01 -------------------------------------------------------
    p.key(0, 5250, 1800, 0.78)  # 首帧：第三页居中
    p.act("talk", L, 0, 1.5)
    p.act("present", L, 1.5, 3.2)
    p.glide(1.6, 5340, 1800, 0.78)  # 开口时镜头缓缓往小炸这边带
    p.act("point", L, 3.2, 4.75)
    p.key(4.7, 5450, 1820, 0.88, "cubic")  # 推近：AI 把本季数字写进模板
    p.act("talk", L, 4.75, 5.3)
    p.walk(A1, 5.3, 6.9)  # 走到页前，教鞭够得着那个数字
    p.key(7.3, 5480, 1835, 1.0, "cubic")
    p.act("point", L, 6.9, 8.6)
    p.hold("pointer", 6.9, 8.55)
    p.key(8.6, 5482, 1836, 1.03)
    p.act("slap", L, 8.6, 9.4)  # 老板的便签拍上去（8.9）
    p.act("point", L, 9.4, 10.85)
    p.hold("pointer", 9.45, 10.85)
    p.glide(9.7, 5530, 1820, 1.03)  # 便签拍上去时镜头往便签那边带
    p.walk(A0, 10.85, 11.95)  # 退开 → 拉远
    p.key(12.3, 5360, 1800, 0.80, "cubic")
    p.act("present", L, 11.95, 13.4)
    p.glide(13.4, 5410, 1798, 0.81)
    p.act("point", L, 13.4, 15.75)
    p.hold("pen", 13.45, 15.6)
    p.key(15.0, 5560, 1800, 0.90, "cubic")  # 推近空栏
    # ---- P02 -------------------------------------------------------
    p.glide(15.75, 5590, 1800, 0.90)
    p.walk(A2, 15.75, 17.65)
    p.key(17.95, 6560, 1790, 0.82, "cubic")
    p.act("think", L, 17.65, 20.45)
    p.glide(20.45, 6690, 1780, 0.82)  # 想的时候镜头慢慢移向问题便签
    # ---- P03 -------------------------------------------------------
    p.walk(A0, 20.45, 22.15)
    p.key(22.45, 5400, 1800, 0.80, "cubic")
    p.act("slap", L, 22.15, 23.05)  # Felix 的标签拍上去（22.45）
    p.act("talk", L, 23.05, 25.45)
    p.key(25.45, 5470, 1800, 0.80)  # 讲话时缓缓平移
    p.act("push", L, 25.45, 26.6)  # 推开幻灯片，背后的记录滑出来
    p.key(26.7, 5620, 1790, 0.86, "cubic")
    p.walk(A4, 26.6, 27.3)
    p.key(27.6, 5600, 1795, 0.865, "cubic")
    p.act("talk", L, 27.3, 28.4)
    p.act("point", R, 28.4, 29.45)  # 指身后的记录，箭头连到空栏
    p.glide(29.45, 5630, 1780, 0.90)
    p.act("point", L, 29.45, 34.05)
    p.hold("pen", 29.55, 33.5)
    p.key(33.4, 5560, 1810, 0.98, "cubic")  # 写进空栏时推近
    p.key(34.05, 5560, 1810, 0.98)
    p.walk(A5, 34.05, 34.9)  # 退开 → 拉远
    p.key(35.2, 5480, 1795, 0.78, "cubic")
    p.act("talk", L, 34.9, 35.7)
    p.act("point", L, 35.7, 36.75)
    p.key(36.75, 5640, 1795, 0.80, "cubic")  # 打勾时镜头往右带一点，给下一段走路留出画面
    # ---- P04 -------------------------------------------------------
    p.walk(C1a, 36.75, 39.4)
    p.key(39.7, 7600, 1790, 0.80, "cubic")
    p.act("present", R, 39.4, 40.5)
    p.key(40.5, 7610, 1790, 0.80)
    p.walk(C1, 40.5, 43.2)  # 走向会议室，门和议程在前面画出来
    p.key(43.5, 7880, 1790, 0.80, "cubic")
    p.act("present", L, 43.2, 45.4)
    p.act("talk", L, 45.4, 47.6)
    p.key(47.6, 7870, 1792, 0.82)
    p.act("point", L, 47.6, 50.1)
    p.hold("pen", 47.65, 50.0)
    p.key(49.8, 7820, 1800, 0.94, "cubic")
    p.act("idle", L, 50.1, 50.6)
    p.glide(50.6, 7852, 1795, 0.94)
    p.walk(C1d, 50.6, 51.4)  # 走进“会议室”
    p.key(51.7, 7930, 1795, 0.86, "cubic")
    p.act("point", L, 51.4, 52.7)  # 回头指出分歧
    p.key(52.7, 7940, 1795, 0.86)
    # ---- P05 -------------------------------------------------------
    p.walk(D1, 52.7, 55.0)
    p.key(55.3, 9420, 1790, 0.80, "cubic")
    p.act("present", R, 55.0, 56.1)
    p.act("point", R, 56.1, 57.3)
    p.key(57.3, 9440, 1790, 0.80)
    p.act("slap", R, 57.3, 58.4)  # 拍上“move people or money”（57.6）
    p.key(58.4, 9452, 1790, 0.80)
    p.walk(D2, 58.4, 61.2)
    p.key(61.5, 9700, 1790, 0.80, "cubic")
    p.act("talk", L, 61.2, 61.6)
    p.act("point", L, 61.6, 65.0)
    p.hold("pen", 61.65, 63.45)
    p.key(63.6, 9660, 1790, 0.92, "cubic")
    p.act("talk", L, 65.0, 65.6)
    p.key(65.6, 9800, 1795, 0.92)  # 讲话时镜头往右带，给走去 c15 留出画面
    p.walk(C15, 65.6, 68.4)
    p.key(68.4, *C15_FRAME, "cubic")
    p.act("present", L, 68.4, 69.4)
    p.act("point", L, 69.4, 70.8)
    p.act("talk", L, 70.8, OUT_T)
    p.key(OUT_T, *END_FRAME, "cubic")
    p.stay(OUT_T)

    # ---- 音效（v11 的五种，跟手和镜头走） -------------------------
    for at, name, vol in [
        (3.45, "pop", 0.26), (4.5, "pop-hi", 0.3), (5.35, "whoosh", 0.22), (7.45, "pop", 0.3), (8.9, "thump", 0.46),
        (11.1, "pop", 0.22), (13.9, "pop", 0.28), (14.45, "pop-hi", 0.3), (15.85, "whoosh", 0.36), (16.75, "pop", 0.24), (18.44, "pop", 0.32),
        (18.9, "pop-hi", 0.22), (20.5, "whoosh", 0.3), (22.45, "thump", 0.42), (25.55, "whoosh", 0.34), (25.95, "pop", 0.3),
        (28.7, "pop", 0.24), (30.0, "pop", 0.26), (31.56, "pop-hi", 0.24), (32.86, "pop", 0.26), (36.15, "pop-hi", 0.34),
        (36.45, "pop", 0.24), (36.85, "whoosh", 0.3), (38.83, "thump", 0.48), (43.51, "pop", 0.34), (43.95, "pop", 0.3),
        (44.4, "pop-hi", 0.32), (48.21, "pop", 0.22), (48.99, "pop", 0.22), (41.37, "click", 0.36), (41.45, "pop", 0.3), (42.03, "pop-hi", 0.2), (51.95, "pop-hi", 0.26),
        (52.23, "pop-hi", 0.24), (52.51, "pop-hi", 0.24), (52.8, "whoosh", 0.32), (53.82, "thump", 0.48), (55.1, "pop", 0.32),
        (56.36, "pop-hi", 0.32), (57.62, "thump", 0.42), (58.45, "whoosh", 0.3), (59.94, "pop", 0.26), (62.12, "click", 0.36), (63.1, "pop-hi", 0.38),
        (64.6, "pop", 0.24), (65.65, "whoosh", 0.3), (66.6, "pop", 0.32), (68.1, "pop", 0.32), (69.6, "thump", 0.5),
        (70.7, "pop", 0.22),
    ]:
        p.sound(at, name, vol)
    return p


def first_key_in(plan_cam, t0, t1):
    for k in plan_cam:
        if t0 <= k["t"] <= t1:
            return k
    raise SystemExit(f"停留 {t0}–{t1} 里没有镜头关键帧")


def stops_of(path):
    """停留点：(起, 止, x)。"""
    out = []
    for a, b in zip(path, path[1:]):
        if a["x"] == b["x"] and a["y"] == b["y"] and b["t"] - a["t"] >= 0.5:
            if out and out[-1][1] == a["t"] and out[-1][2] == a["x"]:
                out[-1] = (out[-1][0], b["t"], a["x"])
            else:
                out.append((a["t"], b["t"], a["x"]))
    return out


def smoothstep(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def sample_path(path, t):
    if t <= path[0]["t"]:
        return path[0]["x"], path[0]["y"]
    for a, b in zip(path, path[1:]):
        if a["t"] <= t <= b["t"]:
            u = (t - a["t"]) / (b["t"] - a["t"]) if b["t"] > a["t"] else 1
            return a["x"] + (b["x"] - a["x"]) * u, a["y"] + (b["y"] - a["y"]) * u
    return path[-1]["x"], path[-1]["y"]


def follow(path, t0, t1, cam0, cam1, step=0.25):
    """镜头跟着小炸走：两端正好是 cam0、cam1，中段按小炸实际走到哪里补偿。返回 (t0, t1] 内的匀速关键帧。"""
    z0, z1 = sample_path(path, t0), sample_path(path, t1)
    keys = []
    n = max(2, int(round((t1 - t0) / step)))
    for i in range(1, n + 1):
        t = t0 + (t1 - t0) * i / n
        u = smoothstep((t - t0) / (t1 - t0))
        # 小炸实际位置（取前后 0.4 秒平均，免得起步时镜头一下子跟上）
        zs = [sample_path(path, t + d) for d in (-0.4, -0.2, 0, 0.2, 0.4)]
        zx, zy = sum(z[0] for z in zs) / 5, sum(z[1] for z in zs) / 5
        w = math.sin(math.pi * (t - t0) / (t1 - t0))
        x = cam0[0] + (cam1[0] - cam0[0]) * u + (zx - (z0[0] + (z1[0] - z0[0]) * u)) * w * 0.85
        y = cam0[1] + (cam1[1] - cam0[1]) * u + (zy - (z0[1] + (z1[1] - z0[1]) * u)) * w * 0.85
        s = cam0[2] + (cam1[2] - cam0[2]) * u
        if i == n:
            x, y, s = cam1
        keys.append({"t": r3(t), "x": r3(x), "y": r3(y), "scale": round(s, 4), "ease": "linear"})
    return keys


def l_route(op, base_route):
    """回访 L：580.2 秒起从 K 站走回第三页，停在开头来过的停留点（同位置、同取景）。"""
    stops = stops_of(op.path)
    frame = {}
    for t0, t1, x in stops:
        k = first_key_in(op.cam, t0, t1)
        frame.setdefault(x, (k["x"], k["y"], k["scale"]))
    p = Plan(0)
    p.path = []
    cam0 = next(k for k in base_route["camera"]["keys"] if abs(k["t"] - L_T) < 1e-6)
    cam0 = (cam0["x"], cam0["y"], cam0["scale"])
    # 从 K 站 (2851.4, 3350) 向右走，上坡回到第三页前 A0
    p.path = [{"t": L_T, "x": 2851.4, "y": 3350}]
    walk_pts = [(584.2, 4371.4, 3350), (587.6, 5650.0, G), (588.4, A0, G)]
    for t, x, y in walk_pts:
        p.path.append({"t": t, "x": x, "y": y, "ease": "linear"})
    p.act("walk", "right", L_T, 588.4)
    cams = follow(p.path, L_T, 588.4, cam0, frame[A0], step=0.25)
    # 镜头在走路途中贴着小炸：纵向按脚底位置留在画面下部
    p.cam.extend(cams)
    p.act("talk", "left", 588.4, 589.312)
    p.act("present", "left", 589.312, 590.512)
    p.act("talk", "left", 590.512, 593.568)
    p.act("point", "left", 593.568, 594.0)
    p.key(591.8, frame[A0][0] + 20, frame[A0][1], frame[A0][2] + 0.02, None)
    # 讲话时镜头慢慢漂（不推拉，平移不到 160 画面像素），免得长时间完全静止
    p.glide(596.4, frame[A0][0] + 110, frame[A0][1] - 6, frame[A0][2] + 0.02)
    p.stay(596.4)
    p.act("talk", "left", 594.0, 596.4)
    p.walk(A1, 596.4, 597.9)
    p.key(597.9, *frame[A1], "cubic")
    p.act("point", "left", 597.9, 599.362)
    p.hold("pen", 597.9, 599.362)
    p.act("talk", "left", 599.362, 600.6)
    p.glide(600.6, frame[A1][0] + 60, frame[A1][1] - 4, frame[A1][2])
    p.walk(A2, 600.6, 602.9)
    p.key(602.9, *frame[A2], "cubic")
    p.act("present", "left", 602.9, 603.4)
    p.act("talk", "left", 603.4, 604.12)
    p.act("point", "left", 604.12, 605.12)
    p.act("talk", "left", 605.12, 609.1)
    # 往左漂，正对接下来要走的方向；回 A4 的路放宽到 2.5 秒（296 像素/秒，步子跟得上）
    p.glide(609.1, frame[A2][0] - 110, frame[A2][1] + 4, frame[A2][2])
    p.walk(A4, 609.1, 611.6)
    p.key(611.6, *frame[A4], "cubic")
    p.act("talk", "left", 611.6, 613.157)
    p.act("point", "left", 613.157, 615.157)
    p.hold("pen", 613.157, 615.157)
    p.act("talk", "left", 615.157, 620.5)
    p.glide(616.0, frame[A4][0] + 90, frame[A4][1] - 6, frame[A4][2])
    p.glide(620.5, frame[A4][0] + 170, frame[A4][1] - 2, frame[A4][2])
    p.walk(A5, 620.5, 622.7)
    p.key(622.7, *frame[A5], "cubic")
    p.act("talk", "left", 622.7, 625.0)
    p.act("wave", "right", 625.0, 629.8)
    p.act("idle", "right", 629.8, 630.0)
    p.stay(630.0)
    p.glide(625.2, frame[A5][0] + 50, frame[A5][1] - 4, frame[A5][2])
    # 收尾全景：挥手时一路拉远到整张画布（原 L 的终点取景）
    f0, f1 = (p.cam[-1]["x"], p.cam[-1]["y"], p.cam[-1]["scale"]), (11100.0, 1850.0, 0.0601)
    n = 22
    for i in range(1, n + 1):
        u = i / n
        e = u * u * (3 - 2 * u)
        ls = math.log(f0[2]) + (math.log(f1[2]) - math.log(f0[2])) * e
        p.cam.append({"t": r3(625.2 + (629.8 - 625.2) * u), "x": r3(f0[0] + (f1[0] - f0[0]) * e), "y": r3(f0[1] + (f1[1] - f0[1]) * e),
                      "scale": round(math.exp(ls), 4), "ease": "linear"})
    return p


# ======================================================================
# 自查：小炸在不在画面里、走路速度、动作首尾相接
# ======================================================================
def sample_cam(keys, t):
    if t <= keys[0]["t"]:
        k = keys[0]
        return k["x"], k["y"], k["scale"]
    for a, b in zip(keys, keys[1:]):
        if a["t"] <= t <= b["t"]:
            u = (t - a["t"]) / (b["t"] - a["t"])
            if b.get("ease") == "cubic":
                u = 4 * u ** 3 if u < 0.5 else 1 - (-2 * u + 2) ** 3 / 2
            return tuple(a[c] + (b[c] - a[c]) * u for c in ("x", "y", "scale"))
    k = keys[-1]
    return k["x"], k["y"], k["scale"]


def selfcheck(route, t_from=0.0, t_to=OUT_T):
    probs = []
    acts = route["zig"]["actions"]
    for a, b in zip(acts, acts[1:]):
        if abs(a["end"] - b["start"]) > 1e-6:
            probs.append(f"动作不首尾相接：{a} → {b}")
    for a in acts:
        if a["action"] == "walk":
            x0 = sample_path(route["zig"]["path"], a["start"])[0]
            x1 = sample_path(route["zig"]["path"], a["end"])[0]
            v = abs(x1 - x0) / (a["end"] - a["start"])
            if not (60 <= v <= 420):
                probs.append(f"走路 {a['start']}–{a['end']} 速度 {v:.0f} 画布像素/秒，超出 60–420")
    t = t_from
    worst = []
    while t <= t_to:
        cx, cy, s = sample_cam(route["camera"]["keys"], t)
        zx, zy = sample_path(route["zig"]["path"], t)
        sx = (zx - cx) * s + 640
        head = (zy - 335 - cy) * s + 360
        feet = (zy - cy) * s + 360
        if sx < 70 or sx > 1210 or head < 0 or feet > 700:
            worst.append(f"{t:.2f}s 小炸在画面 x={sx:.0f} 头={head:.0f} 脚={feet:.0f}")
        t += 1 / 30
    if worst:
        probs.append(f"小炸出画 {len(worst)} 帧，例：" + "；".join(worst[:6]))
    return probs


# ======================================================================
def main():
    check_only = "--check" in sys.argv
    layout, route = base("layout.json"), base("route.json")

    # ---------------- 布局 ----------------
    layout["canvas"]["paper"]["tile"] = {"width": 3192, "height": 1800}
    page3 = next(s for s in layout["stations"] if s["id"] == "page3")
    keep = [e for e in page3["elements"] if not e.get("id", "").startswith(("P01-", "P02-", "P03-", "P04-", "P05-"))]
    moves = {  # 回访的占位块挪到不压开头内容、又在回访取景里的地方（画布坐标）；#13 再换正式内容
        "P10-altitude": (11290, 1310), "P10-need": (11290, 1612),
        "P30-card": (11310, 1310), "P30-blank": (11328, 1340),
        "P30-half": (11290, 1612), "P30-understand": (11290, 1706), "P30-decision": (11290, 1800),
        "P40-email": (6040, 1690), "P40-ours": (5300, 1395), "P41-altman": (6985, 1430), "P42-final": (4740, 1395),
    }
    for e in keep:
        if e.get("id") in moves:
            x, y = moves[e["id"]]
            e["x"], e["y"] = r3(x - REG[0]), r3(y - REG[1])
    new = [st(e) for e in records_elements()]
    new.append(st(page3_elements()))
    new += [st(e) for e in zone_a_extras() + zone_c() + zone_d() + final_cards()]
    page3["elements"] = new + keep

    # 小炸走过的笔迹（页边装饰，跟着小炸往右画出来）
    op = opening_route()
    xs, t_list = [], []
    t, xmax = 0.0, A0
    while t <= OUT_T + 1e-9:
        xmax = max(xmax, sample_path(op.path, t)[0])
        t_list.append(t)
        xs.append(xmax)
        t += 0.5
    x_start, x_end = 4560, C15 + 60
    rnd = random.Random(77)
    trail = [(x, 2072 + 5 * math.sin(x / 140) + rnd.uniform(-1.5, 1.5)) for x in range(x_start, int(x_end), 48)]
    trail_d = "M " + " ".join(f"{x - x_start:.1f} {y - 2000:.1f}" for x, y in trail)
    tk = []  # 首帧已画到小炸脚下，之后跟着他往右
    for tt, xm in zip(t_list, xs):
        v = round(min(1.0, max(0.0, (xm + 40 - x_start) / (x_end - x_start))), 4)
        if not tk or v > tk[-1]["v"] + 1e-4:
            if tk and tk[-1]["t"] < tt - 0.5 - 1e-6:
                tk.append({"t": r3(tt - 0.5), "v": tk[-1]["v"]})  # 原地时不画
            tk.append({"t": r3(tt), "v": v})
    trail_el = {"type": "path", "id": "trail-scribble", "x": x_start, "y": 2000, "width": int(x_end - x_start), "height": 140,
                "viewBox": f"0 0 {int(x_end - x_start)} 140",
                "paths": [{"d": trail_d, "stroke": "#C46A52", "strokeWidth": 6, "linecap": "round", "linejoin": "round", "opacity": 0.22,
                           "draw": {"keys": tk}}]}
    margins = [
        image("m-dot-coral", V + "props/sticker-dot-coral.png", 4610, 1355, 26, rotate=12),
        image("m-tab-yellow", V + "props/tab-yellow.png", 7180, 1968, 40, rotate=-12),
        image("m-smudge", V + "props/ink-smudge.png", 8680, 1968, 110, opacity=0.35, rotate=-8),
        text("m-p3", "p.3", 4580, 1950, size=22, color=MUTED, rotate=8, opacity=0.75),
        image("m-dot-navy", V + "props/sticker-dot-navy.png", 8620, 1480, 24, rotate=-14),
        image("m-star-yellow", V + "props/sticker-star-yellow.png", 10090, 1880, 40, rotate=16),
    ]
    layout["decor"] = [{"id": "trail", "elements": [trail_el]}, {"id": "margins", "elements": margins}]

    # ---------------- 路线 ----------------
    lp = l_route(op, route)
    cam = route["camera"]["keys"]
    route["camera"]["keys"] = op.cam + [k for k in cam if OUT_T < k["t"] <= L_T] + lp.cam
    z = route["zig"]
    z["path"] = op.path + [k for k in z["path"] if OUT_T < k["t"] < L_T] + lp.path
    # 原路线 71.95 处的停点和 580.2 处的停点由新路线给出
    z["actions"] = op.acts + [a for a in z["actions"] if a["start"] >= OUT_T - 1e-6 and a["end"] <= L_T + 1e-6] + lp.acts
    z["holds"] = op.holds + [h for h in z["holds"] if h["start"] >= OUT_T and h["end"] <= L_T] + lp.holds
    z["source"]["items"]["pointer"] = {"src": A + "pointer.png", "dx": -21, "dy": -13, "width": 230, "rotate": -22,
                                       "transformOrigin": "9% 50%"}
    route["sfx"] = sorted(op.sfx, key=lambda s: s["at"])

    probs = selfcheck(route) + selfcheck(route, 580.2, 625.0)
    for pr in probs:
        print("自查：", pr)
    print(f"开头：镜头关键帧 {len(op.cam)}，小炸路线 {len(op.path)}，动作 {len(op.acts)}，道具 {len(op.holds)}，音效 {len(op.sfx)}")
    print(f"第三页站点元素 {len(page3['elements'])}（新 {len(new)}、保留占位块 {len(keep)}）")
    if not check_only:
        (EP / "layout.json").write_text(json.dumps(layout, ensure_ascii=False, indent=1) + "\n")
        (EP / "route.json").write_text(json.dumps(route, ensure_ascii=False, indent=1) + "\n")
        print("已写 layout.json、route.json")


if __name__ == "__main__":
    main()
