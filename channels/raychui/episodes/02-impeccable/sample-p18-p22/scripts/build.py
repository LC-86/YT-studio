"""第二期样片 P18–P22（231.0–294.8 秒）：照分镜（../storyboard/storyboard.json）和《样片制作卡.md》写出源数据，再编译成 data/。

    cd channels/raychui/episodes/02-impeccable/sample-p18-p22
    RAYCHUI_MEDIA_ROOT=… uv run --quiet --with numpy python -I scripts/build.py

- 写 source/layout.src.json、source/route.src.json：时间全部跟词走（表达式照抄分镜，或写成相对它的秒数）；坐标照制作卡，都是画布像素。
- source/script.txt 是本期 ../source/script.txt 的链接（编译命令要求配音稿和源数据在同一目录），不另存副本。
- 编译：npm run anchors -- compile --episode . --words ../data/words.json --out data；data/words.json 换成指向本期 ../../data/words.json 的链接。
- 音效音量按分镜的 relDb（相对人声，K 加权，频道档案「频道声音」）用本期 sound/soundlib.py 算，写进路线。
"""

from __future__ import annotations

import json
import math
import os
import random
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SAMPLE = HERE.parent
EPISODE = SAMPLE.parent
STAGE = EPISODE.parent.parent / "stage"
sys.path.insert(0, str(EPISODE / "sound"))

MEDIA = Path(os.environ["RAYCHUI_MEDIA_ROOT"])
REL = "episodes/02-impeccable/sample-p18-p22"
V4 = "episodes/02-impeccable/assets"
NEW = f"{REL}/assets"
INFO = json.loads((MEDIA / NEW / "info.json").read_text())["files"]

CORAL = dict(stroke="coral", strokeWidth=5, linecap="round", linejoin="round")


def keys(*pairs, ease="cubic"):
    """[(t, v), …] → 关键帧；第一个之后的都带缓动"""
    out = []
    for i, (t, v) in enumerate(pairs):
        k = {"t": t, "v": v}
        if i and ease != "linear":
            k["ease"] = ease
        out.append(k)
    return {"keys": out}


def draw(t0, dur):
    return {"keys": [{"t": t0, "v": 0}, {"t": round(t0 + dur, 4), "v": 1, "ease": "cubic"}]}


# ================================================================ 站点（坐标都是画布像素，写进站点时换成相对区域左上角）
# 区域包住站内内容和小炸在这一站的脚点（检查工具按区域判断小炸、镜头到了哪一站）
REGIONS = {
    "A": (140, 440, 1420, 1220),     # 开场页（160, 470）–（1250, 1571），脚点 z1（1365, 1170）、z5（1500, 1600）
    "C": (1440, 380, 1100, 860),     # 检查清单（1480, 410）–（1732, 1057）和原则板（2040, 440）–（2480, 980），脚点 z2（1910, 1170）
    "E": (2740, 420, 760, 820),      # 报纸（2800, 470）–（3340, 890），脚点 z3（3440, 1170）
    "E-ai": (1720, 1060, 980, 820),  # AI 功能区（1760, 1095）–（2530, 1660），脚点 z4（2650, 1830）
}
TITLES = {"A": "A 开场页", "C": "C 检查清单和原则板", "E": "E 报纸", "E-ai": "E′ AI 功能区"}


def at(region, x, y):
    rx, ry, _, _ = REGIONS[region]
    return round(x - rx, 2), round(y - ry, 2)


def place(region, el, x, y):
    el["x"], el["y"] = at(region, x, y)
    return el


def image(region, eid, src, x, y, width, **extra):
    el = {"type": "image", "id": eid, "src": src, "width": width}
    place(region, el, x, y)
    el.update(extra)
    return el


def canvas_path(region, eid, paths, **extra):
    """画满整个站点区域的 path 元素，d 用画布坐标写好后换算到区域内"""
    rx, ry, w, h = REGIONS[region]
    el = {"type": "path", "id": eid, "x": 0, "y": 0, "width": w, "height": h, "viewBox": f"0 0 {w} {h}", "paths": []}
    for d, extra_p in paths:
        el["paths"].append({"d": shift_d(d, rx, ry), **CORAL, **extra_p})
    el.update(extra)
    return el


def shift_d(d, dx, dy):
    """d 里的坐标是画布坐标（只用绝对命令 M L C Q 和成对的数），减去区域原点"""
    out, nums, cmd = [], [], None
    tokens = d.replace(",", " ").split()
    for tok in tokens:
        if tok[0].isalpha():
            cmd = tok[0]
            out.append(cmd)
            tok = tok[1:]
            if not tok:
                continue
        nums.append(float(tok))
        if len(nums) == 2:
            out.append(f"{nums[0] - dx:.1f} {nums[1] - dy:.1f}")
            nums = []
    return " ".join(out)


def dashed(x1, y1, x2, y2, on=16, off=11):
    n = math.hypot(x2 - x1, y2 - y1)
    ux, uy = (x2 - x1) / n, (y2 - y1) / n
    d, s = [], 0.0
    while s < n:
        e = min(n, s + on)
        d.append(f"M{x1 + ux * s:.1f} {y1 + uy * s:.1f} L{x1 + ux * e:.1f} {y1 + uy * e:.1f}")
        s = e + off
    return " ".join(d)


def dashed_curve(pts, on=18, off=12):
    """折线 pts（已密采样）按弧长切成虚线"""
    d, acc, drawing, seg = [], 0.0, True, [pts[0]]
    limit = on
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        pos = 0.0
        while pos < L:
            step = min(L - pos, limit - acc)
            pos += step
            acc += step
            px, py = x0 + (x1 - x0) * pos / L, y0 + (y1 - y0) * pos / L
            if drawing:
                seg.append((px, py))
            if acc >= limit - 1e-9:
                if drawing:
                    d.append("M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in seg))
                drawing = not drawing
                acc, limit = 0.0, (on if drawing else off)
                seg = [(px, py)]
    if drawing and len(seg) > 1:
        d.append("M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in seg))
    return " ".join(d)


def catmull(points, n=24):
    out = []
    P = [points[0], *points, points[-1]]
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            t = k / n
            out.append(tuple(0.5 * (2 * p1[j] + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t * t
                                    + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t ** 3) for j in range(2)))
    out.append(points[-1])
    return out


def loop_d(x, y, w, h, seed, m=6, overshoot=0.42):
    """手画圈（同本期 build07_snippets.loop_path）：圈住画布上 (x, y, w, h)，返回画布坐标的 d"""
    r = random.Random(seed)
    rx, ry = w / 2 + m + min(w, 400) * 0.04, h / 2 + m
    cx, cy = x + w / 2, y + h / 2
    pts = []
    n = 26
    a0 = math.radians(200)
    for i in range(n + 1):
        a = a0 + (2 * math.pi + overshoot) * i / n
        k = 1 + r.uniform(-0.035, 0.035) + (0.05 if i > n - 3 else 0)
        pts.append((cx + rx * k * math.cos(a), cy + ry * k * math.sin(a)))
    d = f"M{pts[0][0]:.1f} {pts[0][1]:.1f}"
    for i in range(1, len(pts) - 1):
        x0, y0 = pts[i - 1]
        x1, y1 = pts[i]
        x2, y2 = pts[i + 1]
        x3, y3 = pts[i + 2] if i + 2 < len(pts) else pts[i + 1]
        c1 = (x1 + (x2 - x0) / 6, y1 + (y2 - y0) / 6)
        c2 = (x2 - (x3 - x1) / 6, y2 - (y3 - y1) / 6)
        d += f" C{c1[0]:.1f} {c1[1]:.1f} {c2[0]:.1f} {c2[1]:.1f} {x2:.1f} {y2:.1f}"
    return d


def hand_rect(x1, y1, x2, y2, seed):
    """手画框：从左上起笔顺时针一圈，边略弯，收笔多过一点"""
    r = random.Random(seed)
    j = lambda: r.uniform(-2.5, 2.5)  # noqa: E731
    pts = [(x1 + 6, y1 + j()), (x2 + j(), y1 + j()), (x2 + j(), y2 + j()), (x1 + j(), y2 + j()), (x1 + j(), y1 + 4), (x1 + 30, y1 + j())]
    d = f"M{pts[0][0]:.1f} {pts[0][1]:.1f}"
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        mx, my = (ax + bx) / 2 + j(), (ay + by) / 2 + j()
        d += f" Q{mx:.1f} {my:.1f} {bx:.1f} {by:.1f}"
    return d


def sticky(eid, n, x, y, text, **extra):
    el = {"type": "part", "part": "sticky-note", "id": eid, "x": x, "y": y,
          "params": {"src": f"{V4}/paper-C-l{n}.png", "width": 252, "children": [{"type": "group", "x": 36, "y": 36, "width": 187, "children": [
              {"type": "text", "text": str(n), "font": {"family": "marker", "size": 24, "color": "coral", "lineHeight": 1.15}},
              {"type": "text", "text": text, "font": {"family": "hand", "size": 24, "color": "navy", "lineHeight": 1.2}, "style": {"marginTop": 8}}]}]}}
    el["x"], el["y"] = at("C", x, y)
    el.update(extra)
    return el


# ---------------------------------------------------------------- A 开场页
A_W = 1090
s = A_W / 1626
CROP = INFO["A-card1"]["crop"]
A = [
    image("A", "A-generic", f"{V4}/A-generic.png", 160, 470, A_W),
    canvas_path("A", "A-guide", [(f"M236 1098 L236 1122 {dashed(236, 1110, 1172, 1110)} M1172 1098 L1172 1122", {"draw": draw(0, 0.6)}),
                                 (f"M236 1286 L236 1310 {dashed(236, 1298, 1172, 1298)} M1172 1286 L1172 1310", {"draw": draw(0, 0.6)})],
                at="P22:equal", show=[{"from": 0}]),
    canvas_path("A", "A-card1-ring", [(hand_rect(235, 1111, 545, 1297, 221), {"draw": draw(0, 0.5)})], at="P22:phone", show=[{"from": 0}]),
    canvas_path("A", "A-card2-ring", [(hand_rect(550, 1111, 859, 1297, 222), {"draw": draw(0, 0.5)})], at="P22:checks", show=[{"from": 0}]),
    canvas_path("A", "A-card3-ring", [(hand_rect(863, 1111, 1173, 1297, 223), {"draw": draw(0, 0.5)})], at="P22:two", show=[{"from": 0}]),
    image("A", "A-card1", f"{NEW}/A-card1.png", round(160 + CROP[0] * s, 2), round(470 + CROP[1] * s, 2), round((CROP[2] - CROP[0]) * s, 2),
          at="P22:best", scale={"keys": [{"t": 0, "v": 1}, {"t": 0.5, "v": 1.25, "ease": "cubic"},
                                         {"t": "P22:same#2+0.06", "v": 1.25}, {"t": "P22:same#2+0.46", "v": 1, "ease": "cubic"}]},
          style={"transformOrigin": "50% 50%"}),
]

# ---------------------------------------------------------------- C 检查清单和原则板
DIAL = ("M80 36 C116.5 36 146 65.5 146 102 C146 138.5 116.5 168 80 168 C43.5 168 14 138.5 14 102 C14 65.5 43.5 36 80 36 "
        "M72 36 L72 24 L88 24 L88 36 M66 16 L94 16 "
        "M123 52 L134 41 M130 37 L139 46 "
        + " ".join(f"M{80 + 57 * math.sin(math.radians(a)):.1f} {102 - 57 * math.cos(math.radians(a)):.1f} "
                   f"L{80 + (49 if a % 90 == 0 else 52) * math.sin(math.radians(a)):.1f} {102 - (49 if a % 90 == 0 else 52) * math.cos(math.radians(a)):.1f}"
                   for a in range(0, 360, 30)))
cx, cy = at("C", 2320, 440)
C = [
    {"type": "group", "id": "C-l-rest", "x": 0, "y": 0, "at": "P18:most", "children": [
        sticky(f"C-l-rest-{n}", n, 1480, y0, text, scale=keys((0, 1), (0.5, 0.75)), opacity=keys((0, 1), (0.5, 0.55)), style={"transformOrigin": "0% 50%"})
        for n, y0, text in [(1, 410, "Does what it looks like"), (3, 725, "Nothing without a job"), (4, 897, "Made for these people")]]},
    sticky("C-l2", 2, 1480, 582, "One clear hero", at="P18:matters", scale=keys((0, 1), (0.5, 1.3)), style={"transformOrigin": "0% 50%"}),
    {"type": "group", "id": "stopwatch", "x": cx, "y": cy, "width": 160, "height": 180, "at": "P19:within",
     "show": [{"from": 0, "to": "P19:in+0.3"}], "opacity": {"keys": [{"t": "P19:in", "v": 1}, {"t": "P19:in+0.3", "v": 0}]},
     "children": [
         {"type": "path", "id": "stopwatch-dial", "x": 0, "y": 0, "width": 160, "height": 180, "viewBox": "0 0 160 180",
          "paths": [{"d": DIAL, "stroke": "navy", "strokeWidth": 5, "linecap": "round", "linejoin": "round", "draw": draw(0, 0.5)}]},
         {"type": "image", "id": "stopwatch-hand", "x": 0, "y": 0, "width": 160,
          "src": {"steps": [{"t": 0, "v": f"{NEW}/stopwatch-hand-0.png"}, {"t": "P19:seconds", "v": f"{NEW}/stopwatch-hand-1.png"},
                            {"t": "P19:seconds+1", "v": f"{NEW}/stopwatch-hand-2.png"}, {"t": "P19:seconds+2", "v": f"{NEW}/stopwatch-hand-3.png"}]}},
     ]},
    image("C", "williams-cover", f"{NEW}/williams-cover.png", 2040, 440, 180, at="P19:nondesigner's", show=[{"from": 0}],
          opacity=keys((0, 0), (0.12, 1), ease="linear"), scale={"keys": [{"t": 0, "v": 0.85}, {"t": 0.15, "v": 1.05, "ease": "cubic"}, {"t": 0.25, "v": 1, "ease": "cubic"}]}),
    image("C", "williams-name", f"{NEW}/williams-name.png", 2240, 450, 240, at="P19:robin", show=[{"from": 0}], wipe=keys((0, 0), (0.8, 1), ease="linear")),
    image("C", "williams-note", f"{NEW}/williams-note.png", 2240, 520, 240, at="P19:not", show=[{"from": 0}], wipe=keys((0, 0), (0.6, 1), ease="linear")),
    {"type": "group", "id": "williams-contrast", "x": 0, "y": 0, "at": "P19:contrast", "show": [{"from": 0}], "children": [
        image("C", "williams-contrast-word", f"{NEW}/williams-contrast.png", 2240, 580, 240, wipe=keys((0, 0), (0.5, 1), ease="linear")),
        canvas_path("C", "williams-contrast-ring", [(loop_d(2240, 580, 240, 70, 247), {"draw": {"keys": [{"t": "P19:core", "v": 0}, {"t": "P19:core+0.6", "v": 1, "ease": "cubic"}]}})]),
    ]},
    {"type": "group", "id": "C-squares", "x": at("C", 2090, 880)[0], "y": at("C", 2090, 880)[1], "width": 350, "height": 100, "at": "P19:two",
     "show": [{"from": 0}], "opacity": keys((0, 0), (0.1, 1), ease="linear"),
     "scale": {"keys": [{"t": 0, "v": 0.8}, {"t": 0.13, "v": 1.06, "ease": "cubic"}, {"t": 0.2, "v": 1, "ease": "cubic"}]},
     "children": [
         {"type": "group", "id": "C-square-L", "x": 0, "y": 0, "width": 100, "height": 100, "background": "navy",
          "scale": keys(("P19:big", 1), ("P19:big+0.6", 2.1)), "style": {"transformOrigin": "0% 100%"}},
         {"type": "group", "id": "C-square-R", "x": 250, "y": 0, "width": 100, "height": 100, "background": "navy",
          "scale": keys(("P19:big", 1), ("P19:big+0.6", 0.5)), "style": {"transformOrigin": "100% 100%"}},
     ]},
]

# ---------------------------------------------------------------- E 报纸
sheet = INFO["news-sheet"]
pad = sheet["edge_pad"]
EYE0 = (2949, 840)  # 258.84 秒时小炸眼睛的位置（走路中，朝右）
EYE1 = (EYE0[0] + 60, EYE0[1] - 250)
EYE_SPEED = 760 / 1.93  # zN → z3 走路的平均横向速度
nx, ny = at("E", 2800, 470)
E = [
    {"type": "group", "id": "news-sheet", "x": nx, "y": ny, "width": 540, "height": 420, "at": "P20:newspaper", "show": [{"from": 0}],
     "translateX": keys((0, 600), (0.8, 0)),
     "children": [
         {"type": "image", "id": "news-sheet-base", "src": f"{NEW}/news-sheet.png", "x": -pad, "y": -pad, "width": sheet["display"][0]},
         {"type": "image", "id": "news-small", "src": f"{NEW}/news-small.png", "x": 20, "y": 285, "width": 500,
          "scale": keys(("P20:makes", 1), ("P20:makes+0.6", 0.7)), "style": {"transformOrigin": "50% 100%"}},
     ]},
    image("E", "news-headline", f"{NEW}/news-headline.png", 2820, 545, 500, at="P20:top", show=[{"from": 0}], wipe=keys((0, 0), (0.6, 1), ease="linear"),
          scale=keys(("P20:hero", 1), ("P20:hero+0.6", 1.15)), style={"transformOrigin": "50% 0%"}),
    canvas_path("E", "eye-line", [(dashed(*EYE0, *EYE1, on=10, off=8), {"draw": draw(0, 0.4)})], at="P20:glance",
                show=[{"from": 0, "to": "P20:once~+0.3"}], opacity={"keys": [{"t": "P20:once~", "v": 1}, {"t": "P20:once~+0.3", "v": 0}]},
                translateX={"keys": [{"t": 0, "v": 0}, {"t": "P20:once~+0.3", "v": round(EYE_SPEED * (259.98 - 258.84), 1)}]}),
]

# ---------------------------------------------------------------- E′ AI 功能区
EAI = [image("E-ai", "E-frame", f"{NEW}/E-frame.png", 1760, 1095, 770, at="P21:features", show=[{"from": 0}], wipe=keys((0, 0), (0.6, 1), ease="linear"))]
for k, x in enumerate((1800, 2040, 2280), 1):
    EAI.append(image("E-ai", f"E-card{k}", f"{NEW}/E-card{k}.png", x, 1150, 200, at=f"P21:cards+{0.15 * (k - 1):.2f}", show=[{"from": 0}],
                     opacity=keys((0, 0), (0.45, 1)), translateY=keys((0, -120), (0.45, 0))))
for k, (x, word) in enumerate(((1810, "lightning"), (2050, "enterprise"), (2290, "built")), 1):
    EAI.append(image("E-ai", f"E-title{k}", f"{NEW}/E-title{k}.png", x, 1165, 180, at=f"P21:{word}", show=[{"from": 0}], wipe=keys((0, 0), (0.5, 1), ease="linear")))
EAI += [
    canvas_path("E-ai", "E-guides", [(f"M1790 1128 L1790 1152 {dashed(1790, 1140, 2490, 1140)} M2490 1128 L2490 1152", {"draw": draw(0, 0.6)}),
                                     (f"M1790 1623 L1790 1647 {dashed(1790, 1635, 2490, 1635)} M2490 1623 L2490 1647", {"draw": draw(0, 0.6)})],
                at="P21:same", show=[{"from": 0}]),
    canvas_path("E-ai", "E-icons", [(loop_d(cxk - 24, 1265 - 24, 48, 48, 260 + k, m=10), {"draw": draw(0.2 * k, 0.2)}) for k, cxk in enumerate((1900, 2140, 2380))],
                at="P21:little", show=[{"from": 0}]),
    canvas_path("E-ai", "E-equals", [(f"M{cxk - 15} {1400 + dy - 1} Q{cxk} {1400 + dy + 1.5} {cxk + 15} {1400 + dy - 0.5}", {"draw": draw(0.125 * i, 0.125)})
                                     for i, (cxk, dy) in enumerate(((2020, -5), (2020, 5), (2260, -5), (2260, 5)))],
                at="P21:equally", show=[{"from": 0}]),
    canvas_path("E-ai", "E-eyepath", [(dashed_curve(catmull([(1900, 1430), (2010, 1330), (2140, 1440), (2280, 1330), (2400, 1420), (2370, 1540),
                                                             (2190, 1500), (2080, 1560), (1900, 1520), (1850, 1400), (1960, 1300), (2140, 1360),
                                                             (2300, 1480), (2440, 1380)])), {"draw": draw(0, 1.8)})],
                at="P21:after", show=[{"from": 0}]),
    canvas_path("E-ai", "E-question", [("M2105 1305 C2103 1270 2178 1262 2178 1302 C2178 1332 2140 1333 2140 1368", {"draw": draw(0, 0.3)}),
                                       ("M2140 1396 L2140 1402", {"draw": draw(0.3, 0.1)})],
                at="P21:best", show=[{"from": 0}]),
]


def station(sid, elements):
    x, y, w, h = REGIONS[sid]
    return {"id": sid, "title": TITLES[sid], "region": {"x": x, "y": y, "width": w, "height": h}, "elements": elements}


LAYOUT = {
    "version": 1,
    "canvas": {"width": 4160, "height": 2340, "color": "paper",
               "paper": {"src": "reference/v11/assets/paper/lab-notes-canvas.png", "tile": {"width": 3192, "height": 1800}}},
    "decor": [],
    "stations": [station("A", A), station("C", C), station("E", E), station("E-ai", EAI)],
}

# ================================================================ 路线
# 小炸脚点（制作卡第 1 节）：走路出发跟分镜的 walk 动作，到达 = 出发 + 时长
PATH = [
    {"id": "k00", "t": "=0", "x": 1365, "y": 1170},
    {"id": "k01", "t": "P18:now", "x": 1365, "y": 1170},
    {"id": "k02", "t": "@k01+1.62", "x": 1910, "y": 1170, "ease": "linear"},
    {"id": "k03", "t": "P19:once~+0.07", "x": 1910, "y": 1170},
    {"id": "k04", "t": "@k03+2.1", "x": 2680, "y": 1170, "ease": "linear"},
    {"id": "k05", "t": "P20:walk", "x": 2680, "y": 1170},
    {"id": "k06", "t": "@k05+1.93", "x": 3440, "y": 1170, "ease": "linear"},
    {"id": "k07", "t": "P20:it~+0.06", "x": 3440, "y": 1170},
    {"id": "k08", "t": "@k07+2.6", "x": 2650, "y": 1830, "ease": "linear"},
    {"id": "k09", "t": "P21:best~+0.02", "x": 2650, "y": 1830},
    {"id": "k10", "t": "@k09+2.98", "x": 1500, "y": 1600, "ease": "linear"},
]
# 元素 id 用分镜 id；一个分镜对象拆成几层时写「分镜 id-部件」（如 stopwatch-hand、A-card1-ring、C-l-rest-1），分镜对照按它归类。
# 动作（分镜的 zig 全部照抄；空当用 talk 补满，朝向跟下一拍）
R, L = "right", "left"
ACTIONS = [
    ("talk", L, "P18:now-2.5"),
    ("walk", R, "@k01"),                       # B01 z1
    ("talk", L, "@k02"),
    ("slap", L, "P18:matters-0.3"),            # B02 z1
    ("talk", R, "@a03+1"),
    ("think", R, "P19:ask"),                   # B03 z1
    ("talk", R, "@a05+1.8"),
    ("slap", R, "P19:nondesigner's-0.3"),      # B04 z1
    ("talk", R, "@a07+1"),
    ("point", R, "P19:robin-0.2"),             # B04 z2
    ("shrug", R, "P19:designer"),              # B04 z3
    ("talk", R, "@a10+1"),
    ("present", R, "P19:makes"),               # B05 z1
    ("talk", R, "@a12+1.4"),
    ("slap", R, "P19:principles~+0.02"),       # B06 z1
    ("talk", R, "@a14+1"),
    ("push", R, "P19:big-0.25"),               # B06 z2
    ("walk", R, "@k03"),                       # B07 z1
    ("talk", R, "@k04"),
    ("slap", R, "P20:top-0.3"),                # B08 z1
    ("talk", R, "@a19+1"),
    ("walk", R, "@k05"),                       # B09 z1
    ("nod", L, "@k06"),                        # B09 z2（分镜 P20:what，到站即点头，差 0.05 秒）
    ("talk", L, "@a22+1.2"),
    ("push", L, "P20:hero-0.2"),               # B10 z1
    ("talk", L, "@a24+1.2"),
    ("walk", L, "@k07"),                       # B11 z1
    ("talk", L, "@k08"),
    ("slap", L, "P21:three-0.15"),             # B12 z1
    ("point", L, "P21:all"),                   # B12 z2
    ("talk", L, "@a29+1.4"),
    ("cheer", L, "P21:lightning-0.2"),         # B13 z1
    ("talk", L, "@a31+1.2"),
    ("cheer", L, "P21:built-0.3"),             # B13 z2
    ("shrug", L, "P21:they"),                  # B14 z1
    ("talk", L, "@a34+1"),
    ("think", L, "P21:so"),                    # B15 z1
    ("talk", L, "@a36+1.8"),
    ("walk", L, "@k09"),                       # B16 z1
    ("surprise", L, "@k10"),                   # B17 z1（分镜 P22:three，到站即吃惊，差 0.06 秒）
    ("nod", L, "P22:a"),                       # B18 z1
    ("talk", L, "@a40+1.2"),
    ("nod", L, "P22:checks-0.1"),              # B18 z2
    ("nod", L, "P22:two-0.1"),                 # B18 z3
    ("talk", L, "@a43+1.2"),
    ("present", L, "P22:its"),                 # B19 z1
    ("cover", L, "P22:gets"),                  # B19 z2
    ("shrug", L, "P22:as"),                    # B19 z3，保持到样片结束
]
actions = [{"id": f"a{i:02d}", "action": a, "facing": f, "start": t} for i, (a, f, t) in enumerate(ACTIONS)]
actions[-1]["end"] = "P22:$+1.5"


# 镜头（制作卡第 4 节）：停留段 + 直线缓入缓出的运动段
def hold(x, y, z, sid=None):
    seg = {"kind": "hold", "drift": [[0, x, y, z], [1, x, y, z]]}
    if sid:
        seg["id"] = sid
    return seg


def move(sid, start, dur, a, b):
    return {"id": sid, "kind": "move", "start": start, "samples": [[0, *a], [dur, *b, "cubic"]]}


F0, FC, FCE, FE, FEAI, FAP = (946, 840, 1.17), (1760, 840, 1.2), (2560, 840, 1.16), (3170, 840, 1.2), (2250, 1500, 1.2), (900, 1240, 1.3)
CAMERA = [
    hold(*F0, "c00"), move("c01", "@k01+0.02", 1.8, F0, FC),          # 1：B01 walk 引出，231.6–233.4
    hold(*FC), move("c03", "@k03", 2.3, FC, FCE),                     # 2：B07 walk，252.9–255.2
    hold(*FCE), move("c05", "@k05-0.02", 2.2, FCE, FE),               # 3：B09 walk，258.2–260.4
    hold(*FE), move("c07", "@k07", 2.75, FE, FEAI),                   # 4：B11 walk，264.85–267.6
    # 5：B16 walk 引出，一路跟走到开场页三卡并推近到 FA′+，281.0–285.0（制作卡原第 5、6 次合并：硬规则 2 不认吃惊引出推近）
    hold(*FEAI), move("c09", "@k09-0.02", 4.0, FEAI, FAP),
    hold(*FAP),
]


def sfx_volumes():
    import soundlib as S
    audio = [{"src": "episodes/02-impeccable/narration/full.wav"}]
    ref, lift = S.levels(MEDIA, audio, 877.795)
    out = []
    for sid, src, t, rel in SFX:
        x = S.load(MEDIA / src, ch=2)
        vol = 10 ** ((rel + ref - S.peak_db(x)) / 20) / 10 ** (lift / 20)
        out.append({"id": sid, "src": src, "at": t, "volume": round(float(vol), 4)})
    return out, ref, lift


# 音效（制作卡第 3 节、分镜 sfx）：(id, 文件, 开始, 相对人声 dB)
SFX = [
    ("s01", "sfx/kenney/book-place-1.wav", "P18:matters-0.07", -15),
    ("s02", f"{REL}/sfx/made/stopwatch-tick3.wav", "P19:seconds", -22),
    ("s03", "sfx/kenney/card-shove-1.wav", "P20:newspaper-0.1", -21),
    ("s04", f"{REL}/sfx/made/cards-drop3.wav", "P21:cards", -22),
    ("s05", "sfx/kenney/card-place-3.wav", "P22:gets+0.17", -16),
]


def main():
    sfx, ref, lift = sfx_volumes()
    route = {
        "version": 1,
        "events": {"outro": "P65:$+3"},
        "duration": "@outro+13.635",  # 沿用全片时间轴（和本期 data/route.json 同长），样片只渲 231.0–294.8 秒
        "frame": {"width": 1920, "height": 1080},
        "camera": {"segments": CAMERA},
        "zig": {"height": 500, "path": PATH, "actions": actions, "source": {"kind": "library"}},
        "audio": [{"src": "episodes/02-impeccable/narration/full.wav"}],
        "sfx": sfx,
    }
    src = SAMPLE / "source"
    src.mkdir(exist_ok=True)
    (src / "layout.src.json").write_text(json.dumps(LAYOUT, ensure_ascii=False, indent=1) + "\n")
    (src / "route.src.json").write_text(json.dumps(route, ensure_ascii=False, indent=1) + "\n")
    script = src / "script.txt"
    if not script.is_symlink():
        script.unlink(missing_ok=True)
        script.symlink_to("../../source/script.txt")
    data = SAMPLE / "data"
    words = data / "words.json"
    if words.is_symlink():
        words.unlink()
    r = subprocess.run(["npm", "run", "--silent", "anchors", "--", "compile", "--episode", str(SAMPLE), "--words", str(EPISODE / "data/words.json"), "--out", str(data)],
                       cwd=STAGE, text=True)
    if r.returncode:
        raise SystemExit(r.returncode)
    words.unlink()
    words.symlink_to("../../data/words.json")
    print(json.dumps({"voice_speech_dbfs": round(float(ref), 2), "chain_lift_db": round(float(lift), 2), "sfx": sfx}, ensure_ascii=False))


if __name__ == "__main__":
    main()
