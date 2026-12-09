"""第二期样片 P18–P22（231.0–294.8 秒）：照分镜（../storyboard/storyboard.json）和《样片制作卡.md》写出源数据，再编译成 data/。

    cd channels/raychui/episodes/02-impeccable/sample-p18-p22
    RAYCHUI_MEDIA_ROOT=… uv run --quiet --with numpy python -I scripts/build.py

- 写 source/layout.src.json、source/route.src.json：时间全部跟词走（表达式照抄分镜，或写成相对它的秒数）；坐标照制作卡，都是画布像素。
- source/script.txt 是本期 ../source/script.txt 的链接（编译命令要求配音稿和源数据在同一目录），不另存副本。
- 编译：npm run anchors -- compile --episode . --words ../data/words.json --out data；data/words.json 换成指向本期 ../../data/words.json 的链接。
- 音效音量按分镜的 relDb（相对人声，K 加权，频道档案「频道声音」）用本期 sound/soundlib.py 算，写进路线。
"""

from __future__ import annotations

import copy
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
    # v6：B2 开场页放大到宽 760（A_PAGE），区域跟着往左上扩；右缘收到 1430，不再和 C 区重叠。脚点 z1（1250, 1170）、z5 见 A_SPOT
    "A": (150, 280, 1290, 1000),
    "C": (1440, 380, 1100, 860),     # 检查清单（1480, 410）–（1732, 1057）和原则板（2040, 440）–（2480, 980），脚点 z2（1910, 1170）
    "E": (2740, 420, 760, 820),      # 报纸（2800, 470）–（3340, 890），脚点 z3（3440, 1170）
    "E-ai": (1720, 1060, 980, 820),  # AI 功能区（1760, 1095）–（2530, 1660），脚点 z4（2650, 1830）
}
TITLES = {"A": "A 开场页", "C": "C 检查清单和原则板", "E": "E 报纸", "E-ai": "E′ AI 功能区"}

# ---------------------------------------------------------------- v6 返修（主编 v5 意见第 3 条）的整体摆位
# 结尾（P22）要三张卡居中、放大，小炸站在卡旁边指着来电卡。小炸从 AI 功能区走过来只有 3 秒左右（走路上限约 420 像素/秒），
# 原来的摆法（开场页贴着画布左缘、AI 功能区在右下）他只走得到画面右侧，中间就空了。三处一起改：
#   1. B2 开场页放大：宽 660 → 760（卡大约 15%）。右缘仍在 954（下一镜 C 站取景左缘 960 一点不露）；上沿 427.5，
#      开场一镜（F0）整页加上方关键词纸条都在字幕胶带上方，镜头推到 1.2 倍时页底也压不到胶带。
#   2. 整张画布往右加宽 DX：B2 的页更宽、卡更靠左，结尾把三卡放在画面正中时取景左缘会出画布，世界整体右移 DX 补上。
#      所有站点区域、镜头、小炸脚点在最后统一加 DX（下面的坐标都按右移前写）。
#   3. AI 功能区整站连同小炸在那里的站位往左挪 DX_EAI（取景、元素一起平移，构图不变），小炸到结尾的路缩短到约 1280 像素；
#      B11、B16 两段走路只改到达时间（出发时间照分镜），速度都在 400 像素/秒以内。
DX = 400
DX_EAI = -450
A_PAGE = {"PW": 760, "AY": 427.5, "ROT": -2.0}   # B2 开场页：宽、上沿、转角（art/scripts/build.py 的 station_A 照这里摆）


def a_page_geom():
    """B2 开场页在画布上的几何（右移前）：页框、三张卡的范围。卡片坐标按 b2-page-crop 的 info（窗口 72，内容按 2 倍）算"""
    pw, ay = A_PAGE["PW"], A_PAGE["AY"]
    k = pw / 1626
    ax = 954 - pw
    card = lambda cx, cy: (ax + (72 + 2 * cx) * k, ay + (72 + 2 * cy) * k)  # noqa: E731
    l, t = card(26, 482)
    r, b = card(714, 610)
    return {"ax": ax, "ay": ay, "pw": pw, "ph": 1424 * k, "k": k, "cards": (l, t, r, b), "cx": (l + r) / 2, "cy": (t + b) / 2}


GEO = a_page_geom()
# 结尾一镜（FAP）：v6 是 1.3 倍、三张卡中线在画面 y 390（深色 15.9%），结果上沿切掉大标题字顶、页底到字幕隔约 340 像素空纸
# （v6 独立复检第 1 条）。v7 协调者定：整页入画，标题完整、页底贴字幕胶带、卡偏下也行，这一镜深色上限放宽到 24%。
# 取景上沿放在画布 y A_TOP：压过页上沿那张「fails the first check」纸条（下沿约 460），纸条整条出画，不露半截；
# 大标题完整，页底（1093）落在字幕胶带上沿附近。1.3 倍时来电卡放大、另两张压暗那几秒深色到 24.5%，超过这一镜放宽后的 24%；
# 1.27 倍（协调者给的整页取景）逐帧最高 23.46%，按不取整的灰度算 24.0%，贴线；取 1.25 倍留出余量。小炸画面高 625（分镜 650，差 4%）
# v8（v7 独立复检第 3 条）：466 时页转 −2° 后右上角的纸边和浏览器三个点仍在画外约 26–32 像素。上沿再提 42（画面约 52 像素），
# 整条纸边和三个点进画；那张关键词纸条改成镜头离开开场页后收起（art 的 A-key，P22 回来时本来就不该再出现），不再露半截。
# 页底（含垫纸阴影）跟着下移约 52 像素，到画面约 y 850，仍在两行字幕胶带（上沿约 880）上方，以 check_tape 实测为准
# v9（v8 独立检查）：页转 −2° 后右上角纸边离画顶只有约 10 像素，K2 要 ≥30。镜头拉远到 1.2 倍、上沿再提到 395，
# 整组纸（网页和垫在下面的牛皮纸）离画顶 30 以上，页底仍在字幕胶带上方；实测见制作记录 v9
A_ZOOM, A_TOP = 1.2, 395
# 结尾小炸站位：三张卡右边。按 v6 渲出来的「指」实测：手在脚点左约 131、上约 161（画布像素）；
# 站在这里手停在第 3 张卡右缘、和卡排中线同高，顺着这一排指向左边放大的「A phone call」
A_HAND = (131, 161)
A_SPOT = (round(GEO["cards"][2] + 6 + A_HAND[0]), round(GEO["cy"] + A_HAND[1]))


def world(layout):
    """站点区域整体右移 DX，AI 功能区再左移 DX_EAI；画布加宽 DX。元素坐标都相对区域，所以跟着区域一起动"""
    layout["canvas"]["width"] += DX
    for st in layout["stations"]:
        st["region"]["x"] += DX + (DX_EAI if st["id"] == "E-ai" else 0)
    return layout


def world_route(route):
    """镜头、小炸脚点整体右移 DX（AI 功能区那几处已在写的时候加了 DX_EAI）"""
    for seg in route["camera"]["segments"]:
        for key in ("drift", "samples"):
            for smp in seg.get(key, []):
                smp[1] = round(smp[1] + DX, 3)
    for k in route["zig"]["path"]:
        k["x"] = round(k["x"] + DX, 3)
    return route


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
# v2 返修：开场页从（160, 470）宽 1090 缩到（470, 400）宽 780，右缘仍在 1250。这样开场整页（含底部价格区和右下角标）
# 能在字幕胶带上方完整入画（独立检查 B01 两条）。下面三卡、圈框、尺寸线仍按原宽 1090 时量的坐标写，经 amap 换算。
A_X, A_Y, A_W = 470, 400, 780
s = A_W / 1626
K_A = A_W / 1090


def amap(x, y):
    return round(A_X + (x - 160) * K_A, 1), round(A_Y + (y - 470) * K_A, 1)


def a_guide(x1, x2, y):
    (ax1, ay), (ax2, _) = amap(x1, y), amap(x2, y)
    return f"M{ax1} {ay - 12} L{ax1} {ay + 12} {dashed(ax1, ay, ax2, ay)} M{ax2} {ay - 12} L{ax2} {ay + 12}"


def a_rect(x1, y1, x2, y2, seed):
    return hand_rect(*amap(x1, y1), *amap(x2, y2), seed)


CROP = INFO["A-card1"]["crop"]
A = [
    image("A", "A-generic", f"{V4}/A-generic.png", A_X, A_Y, A_W),
    canvas_path("A", "A-guide", [(a_guide(236, 1172, 1110), {"draw": draw(0, 0.6)}),
                                 (a_guide(236, 1172, 1298), {"draw": draw(0, 0.6)})],
                at="P22:equal", show=[{"from": 0}]),
    canvas_path("A", "A-card1-ring", [(a_rect(235, 1111, 545, 1297, 221), {"draw": draw(0, 0.5)})], at="P22:phone", show=[{"from": 0}]),
    canvas_path("A", "A-card2-ring", [(a_rect(550, 1111, 859, 1297, 222), {"draw": draw(0, 0.5)})], at="P22:checks", show=[{"from": 0}]),
    canvas_path("A", "A-card3-ring", [(a_rect(863, 1111, 1173, 1297, 223), {"draw": draw(0, 0.5)})], at="P22:two", show=[{"from": 0}]),
    image("A", "A-card1", f"{NEW}/A-card1.png", round(A_X + CROP[0] * s, 2), round(A_Y + CROP[1] * s, 2), round((CROP[2] - CROP[0]) * s, 2),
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
        sticky(f"C-l-rest-{n}", n, 1480, y0, text, scale=keys((0, 1), (0.5, 0.75)), opacity=keys((0, 1), (0.5, 0.55)), style={"transformOrigin": "0% 50%"},
               # v3（协调者定）：B16 小炸动身后，3、4 号便签整组往右滑出结尾取景，小炸停下时身后是空白纸面
               **({"translateX": keys(("P22:page", 0), ("P22:page+0.6", 360))} if n in (3, 4) else {}))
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
# v2 返修（独立检查 B09）：视线虚线逐帧从小炸眼睛连到头条。眼睛位置从 v1 成片量（258.90、259.40、259.90 秒三帧，
# 按 npm run where 的镜头换算到画布）：眼镜中心 ≈ 脚点 x − 42、y 915，脚点按 k05→k06 匀速走。每帧一条 path，用 draw 开关显示。
GLANCE, EYE_END = 258.84, 259.98     # P20:glance，P20:once~+0.3（v1 数据里的绝对时间，编译后核对）
WALK0, WALK1 = 258.22, 260.15        # k05、k06
HEADLINE = (2960, 612)               # 头条第二行 landfall 字底（两行字 2820–3116, 556–614）


def eye_at(t):
    u = min(1.0, max(0.0, (t - WALK0) / (WALK1 - WALK0)))
    return 2680 + 760 * u - 42, 915


def eye_paths():
    """每个渲染帧一条 path：在本帧 draw=1，前后一帧线性回到 0，所以渲染的每一帧只亮一条；
    相邻两条的过渡首尾相接，分镜对照把它算成一段连续变化，不是几十次跳变。"""
    out = []
    f0, f1 = math.ceil(GLANCE * 60), math.floor(EYE_END * 60)
    rel = lambda f: round(f / 60 - GLANCE, 5)  # noqa: E731
    for f in range(f0, f1 + 1):
        t = f / 60
        ex, ey = eye_at(t)
        tx, ty = HEADLINE
        L = math.hypot(tx - ex, ty - ey)
        ux, uy = (tx - ex) / L, (ty - ey) / L
        sx, sy = ex + ux * 95, ey + uy * 95          # 从头部轮廓外起笔，不画在脸上
        grow = min(1.0, (t - GLANCE) / 0.4)
        grow = 1 - (1 - grow) ** 3
        ex2, ey2 = sx + (tx - sx) * grow, sy + (ty - sy) * grow
        if math.hypot(ex2 - sx, ey2 - sy) < 12:
            ex2, ey2 = sx + ux * 12, sy + uy * 12
        # 第一条从出场时刻（相对 0）起就亮着，过渡段和出场连在一起，不另算变化
        k = [{"t": 0, "v": 1}] if f == f0 else [{"t": rel(f - 1), "v": 0}, {"t": rel(f), "v": 1}]
        k.append({"t": round(EYE_END - GLANCE + 0.1, 5), "v": 1} if f == f1 else {"t": rel(f + 1), "v": 0})
        out.append((dashed(sx, sy, ex2, ey2, on=10, off=8), {"draw": {"keys": k}}))
    return out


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
    canvas_path("E", "eye-line", eye_paths(), at="P20:glance",
                show=[{"from": 0, "to": "P20:once~+0.3"}], opacity={"keys": [{"t": "P20:once~", "v": 1}, {"t": "P20:once~+0.3", "v": 0}]}),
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
                                     (f"M1790 1663 L1790 1687 {dashed(1790, 1675, 2490, 1675)} M2490 1663 L2490 1687", {"draw": draw(0, 0.6)})],  # v2：挪到框外，不穿右下角标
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
    # v6：开场站位左移 115（离放大后的页近一些，开场一镜中间不空那么大一块），走到 C 的时间 1.62 → 1.8 秒，约 367 像素/秒
    {"id": "k00", "t": "=0", "x": 1250, "y": 1170},
    {"id": "k01", "t": "P18:now", "x": 1250, "y": 1170},
    {"id": "k02", "t": "@k01+1.8", "x": 1910, "y": 1170, "ease": "linear"},
    {"id": "k03", "t": "P19:once~+0.07", "x": 1910, "y": 1170},
    {"id": "k04", "t": "@k03+2.1", "x": 2680, "y": 1170, "ease": "linear"},
    {"id": "k05", "t": "P20:walk", "x": 2680, "y": 1170},
    {"id": "k06", "t": "@k05+1.93", "x": 3440, "y": 1170, "ease": "linear"},
    {"id": "k07", "t": "P20:it~+0.06", "x": 3440, "y": 1170},
    # v6：AI 功能区左移 450，站位跟着挪；路变长（约 1405 像素），到达 2.6 → 3.6 秒（P21:three 拍桌前 0.29 秒到），约 390 像素/秒
    {"id": "k08", "t": "@k07+3.6", "x": 2650 + DX_EAI, "y": 1830, "ease": "linear"},
    {"id": "k09", "t": "P21:best~+0.02", "x": 2650 + DX_EAI, "y": 1830},
    # v6：走到三张卡右边 A_SPOT（约 1340 像素，横向 1170），2.98 → 3.2 秒，横向约 365 像素/秒；到站即吃惊，比分镜 P22:three 晚 0.16 秒（容差 0.3）
    {"id": "k10", "t": "@k09+3.2", "x": A_SPOT[0], "y": A_SPOT[1], "ease": "linear"},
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
    ("point", L, "P22:phone#2-0.12"),          # v6（主编 v5 意见第 3 条）：念到「the phone call」指向三张卡（分镜外多加的动作）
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


def beta_cdf(u, a, b, n=400):
    """Beta(a, b) 的累积分布（数值积分），用作起步平滑、前快后慢的进度曲线"""
    f = lambda x: x ** (a - 1) * (1 - x) ** (b - 1)  # noqa: E731
    tot = sum(f((i + 0.5) / n) for i in range(n))
    m = round(u * n)
    return sum(f((i + 0.5) / n) for i in range(m)) / tot


def move_front(sid, start, dur, a, b, ax=(2, 4.5), ay=(3, 4), dip=0.2, step=0.1, dip_to=0.8):
    """前快后慢的一段：x 按 Beta(ax) 先走，y 和缩放按 Beta(ay) 稍后跟上，中途（前 dip_to，默认 80%）缩放先回落 dip 再推近；
    每 step 秒一个采样点、段内线性。先横移、后下移，是为了让 AI 功能区从右边出画，不从字幕胶带下面扫过；
    中途略拉远，是为了念到 page 后 0.5 秒时开场页三卡和小炸同在画内。"""
    samples, n = [], round(dur / step)
    for i in range(n + 1):
        u = i / n
        px, py = beta_cdf(u, *ax), beta_cdf(u, *ay)
        z = a[2] + (b[2] - a[2]) * py - (dip * math.sin(math.pi * u / dip_to) ** 2 if u < dip_to else 0)
        smp = [round(u * dur, 3), round(a[0] + (b[0] - a[0]) * px, 2), round(a[1] + (b[1] - a[1]) * py, 2), round(z, 4)]
        if i:
            smp.append("linear")
        samples.append(smp)
    return {"id": sid, "kind": "move", "start": start, "samples": samples}


# v6：B16 跟走推近的进度曲线参数（x 先走、y 和缩放后跟、中途略拉远），按新的摆位调过：念到 page（281.90）后 0.5 秒三卡和小炸同在画内，
#     取景一直在画布里；y 比 v5 再晚一点、中途多拉远一点（ay 3,4 → 4,3，dip 0.2 → 0.25），AI 功能区和它左下的木尺先从右边出画，
#     不从字幕胶带下面扫过（v6 第一次出片 55.15–55.30 秒木尺压胶带）
C09 = {"ax": (2, 4.5), "ay": (4, 3), "dip": 0.25}
# v6：B11 走到 AI 功能区那一段改成先往下、后往左（y 按 Beta(2, 4.5) 先走，x 按 Beta(4, 3) 后跟）。功能区左移后，
#     原来的直线缓入缓出让那页从左下斜着进画，页底从字幕胶带下面扫过（v6 第一次出片 39.25–39.58 秒，check_tape 不通过）；
#     先往下时镜头底下是空纸，再往左时那页从左边、在胶带上面进画
#     （v6 用 C07 = ax (4, 3)、ay (2, 4.5)、dip 0）
# v7（v6 独立复检）：v6 那组让功能区标题 Features 念到后 1.10 秒才入画（卡 05 要 0.5 秒内）。改成 y 更早走完（Beta(2, 8)）、
#     x 也提前（Beta(2.5, 6)），中途拉远 0.25：x 走到一半之前 y 已经到位，那页仍从胶带上方进画；标题 266.03 秒入画、
#     擦出后约 266.39 秒看得见，266.78 秒时只移动约 190 像素/秒；拉远让小炸全程留在画内（不拉远会出画约 1.1 秒）。
#     时长 3.65 → 3.6，和小炸走到功能区同一刻停（268.45）
# v8（v7 独立复检第 1 条）：v7 的拉远在走到 80% 前就收回（u 0.4 起推近），镜头又先一步落到功能区，小炸还没走到，
#     38.93–40.02 秒（266.48–267.57）右边框裁掉他 65 帧。x 进度不变（标题照样早到），拉远加深到 0.35、一直缓到这一段结束
#     （dip_to 1.0，268.45 才回到 1.2 倍）：按路线逐帧模拟，小炸右缘最近离画面右边约 90 像素，266.28 秒起功能区左缘就在画内
#     约 200 像素处。逐帧实测见 check_edges
C07 = {"ax": (2.5, 6), "ay": (2, 8), "dip": 0.35, "dip_to": 1.0}

# v2 返修：F0 缩到 1.0、整页入画（独立检查 B01）；FAP 按缩小后的开场页重算，角标留在字幕上方（独立检查 B19）
# v6：F0 跟着放大的页左移、y 840（和 C 站同高，B01 镜头只横移 + 推近，页底不往字幕里沉）；FEAI 跟 AI 功能区左移；
#     FAP 把三张卡放在画面正中（x 对准三卡中线），1.3 倍；页放大后三张卡一排约 840 像素（v5 约 765，放大的来电卡再宽 1.25 倍）；
#     v7 改成 1.25 倍、y 见 A_TOP（整页入画）
F0, FC, FCE, FE = (900, 840, 1.0), (1760, 840, 1.2), (2560, 840, 1.16), (3170, 840, 1.2)
FEAI = (2250 + DX_EAI, 1500, 1.2)
# v7：x 对准三卡中线（再左挪 12：1.25 倍时右缘露出一角牛皮纸），y 按取景上沿 A_TOP。
# v9：拉远到 1.2 倍后右缘又露出下一站的胶带角（画布 x≈1736），再左挪 33，右框回到 v8 的画布 x≈1729
FAP = (round(GEO["cx"] - 45, 1), round(A_TOP + 540 / A_ZOOM, 1), A_ZOOM)
CAMERA = [
    hold(*F0, "c00"), move("c01", "@k01+0.02", 1.8, F0, FC),          # 1：B01 walk 引出，231.6–233.4
    hold(*FC), move("c03", "@k03", 2.3, FC, FCE),                     # 2：B07 walk，252.9–255.2
    hold(*FCE), move("c05", "@k05-0.02", 2.2, FCE, FE),               # 3：B09 walk，258.2–260.4
    hold(*FE), move_front("c07", "@k07", 3.6, FE, FEAI, **C07),       # 4：B11 walk，264.85–268.45（v6：跟走路一起变长，先下后左；v7 见 C07）
    # 5：B16 walk 引出，一路跟走到开场页三卡并推近到 FA′+，281.0–285.0（制作卡原第 5、6 次合并：硬规则 2 不认吃惊引出推近）
    # v2 返修（独立检查 B16）：前快后慢，念到 page（281.90）后 0.5 秒内开场页三卡已入画；仍是同一段跟走推近，281.0–285.0
    hold(*FEAI), move_front("c09", "@k09-0.02", 4.0, FEAI, FAP, **C09),
    hold(*FAP),
]


def sfx_volumes():  # noqa: E302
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
    route = world_route(copy.deepcopy(route))   # v6：整体右移 DX（见 DX 那段说明）
    src = SAMPLE / "source"
    src.mkdir(exist_ok=True)
    (src / "layout.src.json").write_text(json.dumps(world(copy.deepcopy(LAYOUT)), ensure_ascii=False, indent=1) + "\n")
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
