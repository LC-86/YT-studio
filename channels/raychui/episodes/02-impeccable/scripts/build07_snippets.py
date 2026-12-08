"""第二期第 07 步：给 112 个占位块写出写法片段（源数据格式），做便签纸，拼一份试用布局编译校验。

    cd channels/raychui/episodes/02-impeccable
    RAYCHUI_MEDIA_ROOT=… uv run --quiet --with pillow python -I scripts/build07_snippets.py [--check]

先跑 make07_assets.py 出图（本脚本读它的 info.json）。产出：
- 期目录《素材写法片段.json》：每个占位块一段元素，id、at、show、opacity 沿用占位块，第 08 步照抄进 source/layout.src.json 换掉同 id 的占位块；
- 大文件库 assets/paper-<占位块>.png：便签纸，高度按上面的字量出来（`parts make sticky`），并补进 info.json；
- --check：把片段换进 source/ 的临时副本，`npm run anchors -- compile` + `npm run validate`，临时目录用完即删（--keep 保留，打印路径）。

便签一律用部件 sticky-note，字写在 children 里（不用部件自带的 title/body）：底座的手写字体没有 → 这个字形，
带箭头的句子要拆成「字 + 画的箭头 + 字」排成一行；统一写法后字号、行距、内边距都由这里定，纸高按字量出来。
"""

from __future__ import annotations

import argparse
import json
import math
import random
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make07_lib import MEDIA, OUT, OUT_REL, REPO_CH, parts, pmap, work_root  # noqa: E402

from PIL import ImageFont  # noqa: E402

EP = Path(__file__).resolve().parents[1]
STAGE = REPO_CH / "stage"
INFO_PATH = OUT / "info.json"
INFO = json.loads(INFO_PATH.read_text())["files"]
SRC = json.loads((EP / "source/layout.src.json").read_text())
if not any(e.get("type") == "placeholder" for st in SRC["stations"] for e in st["elements"]):
    # 第 08 步起 source/ 里的占位块已换成片段；占位块改从第 07 步交付时的源数据读（同 build08.py 的 BASE）
    _rel = EP.relative_to(REPO_CH.parents[1]).as_posix()
    SRC = json.loads(subprocess.run(["git", "-C", str(EP), "show", f"4f1fd0a:{_rel}/source/layout.src.json"], capture_output=True, text=True, check=True).stdout)
PH = {e["id"]: {**e, "station": st["id"]} for st in SRC["stations"] for e in st["elements"] if e.get("type") == "placeholder"}

FONT_DIR = MEDIA / "stage/fonts"
FONT_FILE = {"marker": "PermanentMarker-Regular.ttf", "hand": "Kalam-Bold.ttf"}
_fonts: dict = {}


def font(family, size):
    k = (family, size)
    if k not in _fonts:
        _fonts[k] = ImageFont.truetype(str(FONT_DIR / FONT_FILE[family]), size)
    return _fonts[k]


def text_w(family, size, s):
    return font(family, size).getlength(s) * 1.04  # 浏览器排字和描边留 4% 余量


def wrap_lines(family, size, s, width):
    """贪心折行（和 CSS 一样按空格断），返回行数。"""
    n, cur = 0, ""
    for para in s.split("\n"):
        cur = ""
        n += 1
        for w in para.split(" "):
            t = w if not cur else cur + " " + w
            if text_w(family, size, t) <= width or not cur:
                cur = t
            else:
                n += 1
                cur = w
    return n


def asset(name):
    return f"{OUT_REL}/{INFO[name]['file']}"


def base(pid, **extra):
    """沿用占位块的 id、at、位置、show、opacity。"""
    p = PH[pid]
    b = {"id": pid}
    if "at" in p:
        b["at"] = p["at"]
    b["x"], b["y"] = p["x"], p["y"]
    for k in ("show", "opacity"):
        if k in p:
            b[k] = p[k]
    b.update(extra)
    return b


def ease_in(t0=0, t1=0.6, v0=0, v1=1):
    return {"keys": [{"t": t0, "v": v0}, {"t": t1, "v": v1, "ease": "cubic"}]}


# ---------------------------------------------------------------- 胶带

TAPE_W = {"sage": (200, 116), "kraft": (210, 112), "cream": (168, 82), "cream-long": (226, 78), "sage-flat": (178, 80)}


def tapes_for(w, h, seed, n=2):
    """贴片两个上角各一条胶带（坐标相对贴片图，撕边纸面从 36 起）。"""
    r = random.Random(seed)
    colors = [["sage", "kraft"], ["cream", "sage"], ["kraft", "cream"], ["sage-flat", "kraft"]][seed % 4]
    tw = 92 if w > 300 else 74
    out = []
    corners = [(36, 36), (w - 36, 36)] if n == 2 else [(w / 2, 36)]
    for k, (cx, cy) in enumerate(corners):
        c = colors[k % 2]
        th = tw * TAPE_W[c][1] / TAPE_W[c][0]
        rot = (-24 if k == 0 else 22) + r.uniform(-5, 5) if n == 2 else r.uniform(-6, 6)
        out.append({"color": c, "x": round(cx - tw / 2 + (8 if k == 0 else -8), 1), "y": round(cy - th / 2 - 4, 1), "width": tw, "rotate": round(rot, 1), "z": 4})
    return out


# ---------------------------------------------------------------- 贴片


def patch(pid, states=None, name=None, overlays=(), tapes=2, children=(), center=True, **extra):
    """states：[(时刻, 状态名)]，时刻是数（相对 at）或表达式字符串；状态名 '' 是默认图。"""
    name = name or pid
    p = PH[pid]
    first = name if not states else (name if states[0][1] == "" else f"{name}-{states[0][1]}")
    rec = INFO[first]
    w, h = rec["display_width"], rec["display_height"]
    b = base(pid, **extra)
    if center:
        b["x"] = round(p["x"] + (p["width"] - w) / 2, 1)
        b["y"] = round(p["y"] + (p["height"] - h) / 2, 1)
    src = asset(first) if not states else {"steps": [{"t": t, "v": asset(name if s == "" else f"{name}-{s}")} for t, s in states]}
    kids = []
    win = rec["window"]
    for oname, anim in overlays:
        o = INFO[f"{name}-ov" + (f"-{oname}" if oname else "")]
        el = {"type": "image", "src": f"{OUT_REL}/{o['file']}", "x": round(win["x"] / 2 + o["content_x"], 1), "y": round(win["y"] / 2 + o["content_y"], 1), "width": o["width"]}
        el.update(anim)
        kids.append(el)
    kids += list(children)
    params = {"src": src, "width": w}
    if tapes:
        params["tapes"] = tapes_for(w, h, sum(map(ord, pid)), n=tapes)
    if kids:
        params["children"] = kids
    return {"type": "part", "part": "patch", **b, "params": params}


# ---------------------------------------------------------------- 便签

CORAL_PAPER = "#F7D9CC"
PAPER_COLOR = {"yellow": "#FFF0A0", "kraft": "#EAD7B8", "mint": "#CDEBD9", "coral": CORAL_PAPER}
PAD_X, PAD_TOP, PAD_BOTTOM_IMG = 36, 36, 30  # 内容框在便签图里的位置：左 36、上 36；纸面左缘约在 16、右缘约在图宽 − 13，下缘约在图高 − 15
ARROW = object()
PAPERS: dict[str, tuple] = {}  # pid → (图宽, 图高, 纸色)
LH = {"marker": 1.15, "hand": 1.2}


def row_text(family, size, color, s, gap=0, stroke=False, align=None):
    f = {"family": family, "size": size, "color": color, "lineHeight": LH[family]}
    if stroke:
        f["stroke"] = {"width": 1.2, "color": color}
    el = {"type": "text", "text": s, "font": f}
    st = {}
    if gap:
        st["marginTop"] = gap
    if align:
        st["textAlign"] = align
    if st:
        el["style"] = st
    return el


def arrow_el(size, color):
    w, h = round(size * 1.25), round(size * 0.62)
    return {
        "type": "path",
        "width": w,
        "height": h,
        "viewBox": f"0 0 {w} {h}",
        "paths": [{"d": f"M2 {h / 2:.1f} H{w - 4} M{w - 4 - h * 0.45:.1f} {h * 0.12:.1f} L{w - 3} {h / 2:.1f} L{w - 4 - h * 0.45:.1f} {h * 0.88:.1f}", "stroke": color, "strokeWidth": max(2.4, size / 9), "linecap": "round", "linejoin": "round"}],
    }


def rot_of(pid):
    return [-1.2, 0.8, -0.6, 1.1, -0.9][sum(map(ord, pid)) % 5]


def sticky(pid, img_w, color, rows, ink="navy", title_ink="coral", at_xy=None, rotate=None, cover=None):
    """cover：盖在另一张便签上时填那张的 pid，纸的宽高和倾角取那张的，免得底下的字从边上露出来。"""
    """rows：[(种类, 内容, 字号)]，种类 title / head / body / arrow（内容是 [字, ARROW, 字] 的列表，排成一行）。"""
    tw = img_w - PAD_X - 29
    kids, hgt = [], 0.0
    for k, (kind, content, size) in enumerate(rows):
        gap = 0 if k == 0 else (4 if kind == "body" and rows[k - 1][0] == "body" else 8)
        if kind == "arrow":
            segs = []
            total = 0.0
            for s in content:
                if s is ARROW:
                    segs.append(arrow_el(size, ink))
                    total += size * 1.25
                else:
                    segs.append(row_text("hand", size, ink, s))
                    total += text_w("hand", size, s)
            total += 10 * (len(content) - 1)
            assert total <= tw, f"{pid}: 箭头行太宽 {total:.0f} > {tw}"
            el = {"type": "group", "style": {"display": "flex", "alignItems": "center", "gap": 10, **({"marginTop": gap} if gap else {})}, "children": segs}
            kids.append(el)
            hgt += gap + size * LH["hand"]
            continue
        fam, col, stroke = {"title": ("marker", title_ink, False), "head": ("marker", ink, True), "body": ("hand", ink, False)}[kind]
        kids.append(row_text(fam, size, col, content, gap, stroke))
        n = wrap_lines(fam, size, content, tw)
        hgt += gap + n * size * LH[fam]
    img_h = math.ceil(PAD_TOP + hgt + PAD_BOTTOM_IMG)
    if cover:
        cw, ch, _ = PAPERS[cover]
        assert img_w == cw and img_h <= ch, f"{pid} 盖不住 {cover}"
        img_h, rotate = ch, rot_of(cover)
    PAPERS[pid] = (img_w, img_h, PAPER_COLOR[color])
    p = PH[pid]
    b = base(pid)
    if at_xy:
        b["x"], b["y"] = at_xy
    if rotate is None:
        rotate = rot_of(pid)
    b["rotate"] = rotate
    if img_h > p["height"] + 12 and not at_xy:
        print(f"  提醒：{pid} 便签高 {img_h}，占位块高 {p['height']:.0f}", file=sys.stderr)
    params = {"src": f"{OUT_REL}/paper-{pid}.png", "width": img_w, "children": [{"type": "group", "x": PAD_X, "y": PAD_TOP, "width": tw, "children": kids}]}
    return {"type": "part", "part": "sticky-note", **b, "params": params}


# ---------------------------------------------------------------- 珊瑚色圈画（回访）


def loop_path(w, h, seed, m=12, overshoot=0.42):
    """围住 w×h 矩形的手画圈（起笔在左上，多绕一点收尾），返回 (d, 宽, 高, 偏移)。"""
    r = random.Random(seed)
    rx, ry = w / 2 + m + min(w, 400) * 0.04, h / 2 + m
    cx, cy = rx + 6, ry + 6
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
    return d, 2 * cx, 2 * cy, (cx - w / 2, cy - h / 2)


def loop(x, y, w, h, seed, t0=0, dur=0.6, sw=5, color="coral", el_id=None, m=12, **extra):
    """station 坐标里圈住 (x, y, w, h)，m 是圈和矩形之间的留白。"""
    d, W, H, (ox, oy) = loop_path(w, h, seed, m=m)
    el = {
        "type": "path",
        "x": round(x - ox, 1),
        "y": round(y - oy, 1),
        "width": round(W, 1),
        "height": round(H, 1),
        "viewBox": f"0 0 {W:.1f} {H:.1f}",
        "paths": [{"d": d, "stroke": color, "strokeWidth": sw, "linecap": "round", "linejoin": "round", "draw": {"keys": [{"t": t0, "v": 0}, {"t": t0 + dur, "v": 1, "ease": "cubic"}]}}],
    }
    if el_id:
        el["id"] = el_id
    el.update(extra)
    return el


def group(pid, children, **extra):
    b = base(pid)
    b["x"], b["y"] = 0, 0  # 子元素用站点坐标
    b.update(extra)
    return {"type": "group", **b, "children": children}


def stamp(name, x, y, rotate=-6, **extra):
    rec = INFO[f"stamp-{name}"]
    el = {"type": "part", "part": "stamp", "x": x, "y": y, "width": rec["display_width"], "rotate": rotate, "params": {"src": f"{OUT_REL}/{rec['file']}"}}
    el.update(extra)
    return el


# 贴片里内容的站点坐标：贴片左上 + 撕边 36 + 内容坐标
def in_patch(pid, cx, cy, name=None):
    p = PH[pid]
    rec = INFO[name or pid]
    w, h = rec["display_width"], rec["display_height"]
    px = p["x"] + (p["width"] - w) / 2
    py = p["y"] + (p["height"] - h) / 2
    return px + rec["window"]["x"] / 2 + cx, py + rec["window"]["y"] / 2 + cy


# ================================================================ 片段

S: dict[str, dict] = {}
WIPE = lambda keys: {"wipe": {"keys": [{"t": t, "v": v, **({"ease": "cubic"} if e else {})} for t, v, e in keys]}}  # noqa: E731

# ---------------- A
S["A-brief"] = sticky(
    "A-brief", 780, "yellow",
    [("title", "the brief", 22), ("body", "Uptime monitor for solo engineers:", 30), ("arrow", ["2 failed checks in a row", ARROW, "it calls your phone"], 30)],
)
S["A-generic"] = patch(
    "A-generic",
    states=[(0, ""), ("P03:pingpal", "pingpal"), ("P03:nightowl", "nightowl"), ("P04:so", ""), ("P56:generic", "upalert"), ("P56:any", "wakecall"), ("P57:it", ""), ("P65:name", "covered")],
)
S["A-2min"] = sticky("A-2min", 520, "mint", [("head", "under 2 minutes", 40), ("body", "(as reported)", 24)])
S["A-parts"] = patch("A-parts")
# 换名测试：名字在 A-generic 的贴图里按口播换（src 分步）；这里在名字上画一个圈，读图时看清只换了名字
nx, ny = in_patch("A-generic", 26, 18)
S["A-names"] = group("A-names", [loop(nx - 4, ny - 2, 200, 28, seed=31, dur=0.4)], show=[{"from": 0, "to": "P04:so"}])
S["A-checks4"] = sticky("A-checks4", 640, "yellow", [("head", "So what gives it away?", 36), ("body", "four checks that catch it", 26)])
S["A-teaser"] = sticky(
    "A-teaser", 680, "kraft",
    [("title", "the same brief through a skill", 24), ("body", "about two minutes for the plain page,", 30), ("body", "more than an hour with the skill", 30), ("body", "(as reported)", 22)],
)
px, py = in_patch("A-generic", 26, 104)
S["A-r17"] = group("A-r17", [loop(px, py, 322, 26, seed=17)])
cx_, cy_ = in_patch("A-generic", 26, 448)
S["A-r22"] = group("A-r22", [loop(cx_, cy_, 688, 128, seed=22, m=10)])
S["A-r55"] = sticky("A-r55", 560, "coral", [("body", "both dark, with similar headlines", 28)], ink="coralDark")
# 遮名两处（v4 返修）：P56 胶带贴稳那一刻起胶带下的名字换成实心色块，胶带开始淡出时换回；
# P65 便签贴上时和一般版（手机来电上的名字一起）同时去名，直到片尾。只换贴图，位置、显现不变。
S["A-impec"] = patch("A-impec", states=[(0, ""), ("P56:covered-0.05", "covered"), ("@k049+0.15", ""), ("P65:name", "covered")])
S["A-marks"] = patch(
    "A-marks",
    overlays=[
        ("", WIPE([("P55:each", 0, False), ("P55:fifteen", 556 / 596, False), ("P55:fail", 556 / 596, False), ("P55:fail+0.25", 576 / 596, True), ("P55:fail#2", 576 / 596, False), ("P55:fail#2+0.25", 1, True)])),
        ("count", {"opacity": {"keys": [{"t": "P55:phone", "v": 0}, {"t": "P55:phone+0.3", "v": 1, "ease": "cubic"}]}}),
    ],
)
tx, ty = in_patch("A-impec", 45, 12)
S["A-r56"] = group(
    "A-r56",
    [
        {**sticky("A-r56", 330, "coral", [("body", "same brief — generic version fits any name, this one doesn't", 22)], ink="coralDark", at_xy=(1955, 160)), "id": "A-r56-note"},
        {"type": "part", "part": "tape", "id": "A-r56-cover", "at": "P56:covered-0.3", "x": round(tx - 22, 1), "y": round(ty - 12, 1), "width": 130, "rotate": -4, "params": {"color": "cream-long"}, "opacity": ease_in(0, 0.25)},
    ],
)
S["A-small"] = patch("A-small", tapes=1)
nx2, ny2 = in_patch("A-generic", 20, 10)
S["A-r65"] = sticky("A-r65", 360, "coral", [("head", "Cover the name.", 34)], ink="coralDark", at_xy=(round(nx2 - 14, 1), round(ny2 - 18, 1)), rotate=-3)

# ---------------- B1
S["B1-years"] = patch("B1-years")
for y in ("2022", "2025", "2026"):
    S[f"B1-{y}"] = patch(f"B1-{y}", tapes=1)
S["B1-67"] = patch("B1-67")
S["B1-cyan"] = patch("B1-cyan")
S["B1-skill"] = sticky("B1-skill", 610, "mint", [("arrow", ["your field's know-how", ARROW, "your SKILL.md"], 28)])
gx, gy = in_patch("B1-67", 16, 30)
S["B1-r64"] = group(
    "B1-r64",
    [
        loop(gx - 4, gy - 4, 300, 74, seed=64),
        # 旁边一个手画的循环箭头：清单年年变
        {
            "type": "path",
            "x": round(gx + 330, 1),
            "y": round(gy - 6, 1),
            "width": 70,
            "height": 70,
            "viewBox": "0 0 70 70",
            "paths": [
                {"d": "M56 24 A24 24 0 1 0 60 44", "stroke": "coral", "strokeWidth": 5, "linecap": "round", "draw": {"keys": [{"t": 0.5, "v": 0}, {"t": 1.0, "v": 1, "ease": "cubic"}]}},
                {"d": "M44 22 L57 24 L60 11", "stroke": "coral", "strokeWidth": 5, "linecap": "round", "linejoin": "round", "draw": {"keys": [{"t": 1.0, "v": 0}, {"t": 1.15, "v": 1}]}},
            ],
        },
    ],
)

# ---------------- B2
for k in range(1, 6):
    S[f"B2-ex{k}"] = patch(f"B2-ex{k}", tapes=1)
S["B2-guess"] = sticky("B2-guess", 560, "yellow", [("head", "Who do you think made them?", 32)])
S["B2-ai"] = sticky("B2-ai", 600, "mint", [("head", "Also AI.", 40), ("body", "Impeccable official examples, AI-generated", 24)])
S["B2-q"] = sticky("B2-q", 620, "yellow", [("head", "Which design principles do these pages break?", 30)])

# ---------------- C
S["C-taste"] = sticky(
    "C-taste", 500, "kraft",
    [("title", "design is partly taste", 24), ("body", "a busy, rich page / minimal", 24), ("body", "older readers / teenagers", 24), ("body", "these aren't the only rules", 24)],
)
S["C-def"] = sticky(
    "C-def", 1080, "yellow",
    [("title", "the idea in one sentence", 20), ("body", "good design lets people understand with the least effort, spot what matters at a glance, and get what they expect every time they act. Then add the piece that matters most: it's made for this product and these people.", 21)],
)
for k, label in enumerate(["Does what it looks like", "One clear hero", "Nothing without a job", "Made for these people"], 1):
    S[f"C-l{k}"] = sticky(f"C-l{k}", 252, "yellow", [("title", str(k), 24), ("body", label, 24)])
for k, (pid, lab) in enumerate([("C-r13", "C-l1"), ("C-r19", "C-l2"), ("C-r24", "C-l3"), ("C-r29", "C-l4")]):
    p = PH[lab]
    lw, lh, _ = PAPERS[lab]  # 圈住整张便签纸（纸面约在图内 x 16..w-13、y 20..h-15）
    S[pid] = group(pid, [loop(p["x"] + 18, p["y"] + 20, lw - 34, lh - 38, seed=13 + k, m=8)])
S["C-norman"] = patch("C-norman")
S["C-williams"] = patch("C-williams")
S["C-rams"] = patch("C-rams")
S["C-vignelli"] = patch("C-vignelli", tapes=1)
S["C-3q"] = sticky("C-3q", 252, "mint", [("title", "paraphrase", 20), ("body", "What is it?", 22), ("body", "Who is it for?", 22), ("body", "Where is it used?", 22)])
S["C-prompt"] = patch("C-prompt", overlays=[("", WIPE([(0.3, 0, False), (1.8, 1, False)]))])
q = PH["C-3q"]
S["C-r34"] = group(
    "C-r34",
    [
        stamp("missing", q["x"] + 118, q["y"] + 16, rotate=-8, opacity=ease_in(0, 0.2), scale={"keys": [{"t": 0, "v": 1.4}, {"t": 0.2, "v": 1, "ease": "cubic"}]}),
        row_text("marker", 20, "coralDark", "these three = context") | {"x": q["x"] + 22, "y": q["y"] + PAPERS["C-3q"][1] - 8, "style": {"whiteSpace": "nowrap"}, "opacity": ease_in(0.5, 0.9)},
    ],
)
S["C-curve"] = patch("C-curve", overlays=[("", WIPE([(0.2, 0, False), (1.4, 1, True)]))])
S["C-r39"] = sticky(
    "C-r39", 520, "coral",
    [("body", "asked: features, non-features, user task, no-go zones", 23), ("body", "not asked: colors, fonts", 23)],
    ink="navy", title_ink="coralDark",
)
S["C-r45"] = sticky("C-r45", 520, "coral", [("head", "left alone, AI picks the peak", 28), ("body", "tech blue, a few cards, a generic dashboard", 22)], ink="coralDark")
S["C-f45"] = patch("C-f45", tapes=1)
S["C-r52"] = sticky(
    "C-r52", 1080, "coral",
    [("title", "The first asks:", 20), ("body", "Is it quiet normally? Can you find the failure? Can you tell severity? Is the next step clear?", 24)],
    ink="navy", title_ink="coralDark",
)
S["C-p62"] = sticky("C-p62", 1080, "kraft", [("head", "No secret weapon", 34), ("body", "Don Norman · Dieter Rams · Massimo Vignelli", 24)], cover="C-def")
S["C-r62"] = sticky("C-r62", 252, "coral", [("title", "the interview", 20), ("body", "Product interview", 22), ("arrow", [ARROW, "facts first"], 22)], ink="navy", title_ink="coralDark", cover="C-3q")
S["C-f63"] = patch("C-f63", tapes=1)
S["C-r63"] = sticky("C-r63", 540, "coral", [("arrow", ["Rules + two reviews", ARROW, "fight the average"], 23), ("body", "two lines of defense", 20)], ink="navy")

# ---------------- D
S["D-door"] = patch("D-door")
S["D-afford"] = sticky("D-afford", 520, "yellow", [("head", "affordance", 34), ("body", "what an object's shape tells you to do with it", 22)])
S["D-mug"] = patch("D-mug", tapes=1)
S["D-chair"] = patch("D-chair", tapes=1)
S["D-rule1"] = patch("D-rule1", states=[(0, ""), ("P15:click", "pressed")])
S["D-rule2"] = patch("D-rule2")
S["D-rule3"] = patch("D-rule3", overlays=[("caret", {"opacity": {"value": 0.5, "wave": {"fn": "sin", "freq": 9, "amp": 0.5, "from": 0, "to": 600}}})])
S["D-pill"] = patch("D-pill", states=[(0, ""), ("P16:nothing", "clicked")])
S["D-dot"] = patch(
    "D-dot",
    overlays=[("dot", {"scale": {"value": 1, "wave": {"fn": "sin", "freq": 5, "amp": 0.18, "from": 0, "to": 600}}, "opacity": {"value": 0.8, "wave": {"fn": "sin", "freq": 5, "amp": 0.2, "from": 0, "to": 600}}, "style": {"transformOrigin": "center"}})],
)
S["D-card"] = patch("D-card")
pp = PH["D-pill"]
pl_x, pl_y = in_patch("D-pill", 38, 30)
log = INFO["D-r51-log"]
S["D-r51"] = group(
    "D-r51",
    [
        loop(pl_x, pl_y, 81, 37, seed=51, m=9),
        {"type": "path", "x": round(pl_x - 8, 1), "y": round(pl_y - 6, 1), "width": 97, "height": 50, "viewBox": "0 0 97 50", "paths": [{"d": "M4 46 L93 4", "stroke": "coral", "strokeWidth": 5, "linecap": "round", "draw": {"keys": [{"t": 0.6, "v": 0}, {"t": 0.85, "v": 1, "ease": "cubic"}]}}]},
        {
            "type": "part",
            "part": "patch",
            "id": "D-r51-log",
            "x": round(pp["x"] + 40, 1),
            "y": round(pp["y"] + pp["height"] - log["display_height"] + 30, 1),
            "opacity": ease_in(0.9, 1.2),
            "params": {"src": asset("D-r51-log"), "width": log["display_width"], "tapes": tapes_for(log["display_width"], log["display_height"], 51, n=1)},
        },
    ],
)

# ---------------- E
S["E-news"] = patch("E-news")
S["E-hero"] = sticky("E-hero", 600, "yellow", [("head", "a page gets one hero", 28), ("body", "everything else makes room for it", 20)])
for k in (1, 2, 3):
    S[f"E-card{k}"] = patch(f"E-card{k}", tapes=1)
S["E-same"] = sticky("E-same", 620, "kraft", [("head", "They all look equally important", 26), ("body", "so after reading all three, you still don't know what the product does best", 20)])

# ---------------- F
S["F-rule"] = sticky("F-rule", 620, "yellow", [("head", "Can't say what it's for? Delete it.", 34)])
S["F-head"] = patch("F-head", states=[(0, ""), ("P25:banner", "banner"), ("P25:countdown", "timer")])
S["F-lumina"] = patch("F-lumina", states=[(0, ""), ("P27:delete", "after")])
S["F-tags"] = sticky(
    "F-tags", 640, "kraft",
    [("title", "what do you think we'll lose?", 22)] + [("body", f"{k} {t}", 22) for k, t in enumerate(["fake button", "random colors", "background gradient", "extra borders", "tiny gray text"], 1)],
)
S["F-del"] = patch("F-del", states=[(0, "s0"), ("P27:headline's", "s1"), ("P27:subtitle", "s2"), ("P27:buttons", "s3"), ("P27:features", "s4"), ("P27:nothing", "done")])

# ---------------- G
S["G-med"] = patch("G-med", tapes=1)
S["G-chip"] = patch("G-chip", tapes=1)
S["G-both"] = sticky("G-both", 700, "yellow", [("body", "patient: must read it / shopper: must notice it", 26)])
S["G-factors"] = sticky("G-factors", 640, "mint", [("body", "positioning · audience · state of mind", 26)])
S["G-medai"] = patch("G-medai")
S["G-need"] = patch("G-need")

# ---------------- I
S["I-gh"] = patch("I-gh")
S["I-install"] = patch("I-install", states=[(0, ""), ("P35:next", "done")])
S["I-regular"] = sticky("I-regular", 540, "kraft", [("head", "A regular AI", 30), ("body", "glances at the brief and starts building", 22)])
S["I-track"] = patch("I-track", states=[(0, "s1"), ("P36:choose", "s2"), ("P36:build", "s3"), ("P37:the", "s1"), ("P47:then", "s2"), ("P50:before", "s3")], tapes=0)
S["I-dialog"] = patch("I-dialog", states=[(0, ""), ("P37:four", "asked")])
S["I-qs"] = patch("I-qs", states=[(0, "q1"), ("P38:what#2", "q2"), ("P38:besides", "q3"), ("P38:and#2", "q4")])
S["I-product"] = patch("I-product")
S["I-agents"] = patch("I-agents", overlays=[("", WIPE([(0.3, 0, False), (2.0, 1, False)]))])
S["I-decision"] = patch("I-decision")
# 三步进度标的第 2、3 格（I-track 内容：左右各留 14，三格等宽，中间两个 60 宽的箭头）
TRK = INFO["I-track-s1"]
chip_w = (TRK["content"][0] - 28 - 120) / 3
for pid, k, sd in (("I-r47", 1, 47), ("I-r50", 2, 50)):
    x0, y0 = in_patch("I-track", 14 + k * (chip_w + 60), 10, name="I-track-s1")
    S[pid] = group(pid, [loop(x0, y0, chip_w, 52, seed=sd, m=8)])
S["I-choice"] = patch("I-choice", tapes=1)
S["I-console"] = patch("I-console")
S["I-craft"] = patch("I-craft", states=[(0, "s0"), ("P50:no", "s1"), ("P50:no#2", "s2"), ("P50:no#3", "s3")])
S["I-f50"] = patch("I-f50", tapes=1)
S["I-detect"] = patch("I-detect", states=[(0, ""), ("P53:against", "scan")], overlays=[("", WIPE([(0.2, 0, False), (1.0, 1, False)]))])
ip = PH["I-product"]
S["I-r59"] = sticky("I-r59", 520, "coral", [("body", "PRODUCT.md + DESIGN.md", 26), ("arrow", [ARROW, "every page follows"], 26)], ink="navy", at_xy=(ip["x"] + 30, ip["y"] + 290))

# ---------------- J
S["J-feel"] = sticky("J-feel", 700, "yellow", [("head", "Core feeling: night watch —", 28), ("body", "quiet normally, loud when it breaks", 24)])
S["J-seven"] = patch("J-seven", states=[(0, ""), ("P43:fire", "fire")])
S["J-fire"] = patch("J-fire", states=[(0, ""), ("P43:deafening", "ring")])
S["J-dice"] = patch("J-dice", states=[(0, "roll1"), ("P44:whatever", "roll2"), ("P44:landed", "")])
S["J-light"] = patch("J-light", overlays=[("beam", {"opacity": {"value": 0.55, "wave": {"fn": "sin", "freq": 2.4, "amp": 0.45, "from": 0, "to": 600}}})])
S["J-not"] = sticky("J-not", 700, "kraft", [("body", "main proposal: lighthouse ≠ a lighthouse website", 26)])

# ---------------- M
S["M-cost"] = patch("M-cost", overlays=[("", WIPE([(0.2, 0, False), ("P60:hour", 1, True)]))])
S["M-tokens"] = sticky("M-tokens", 620, "mint", [("head", "far more tokens", 32), ("body", "The tester didn't say whether that hour includes the time spent answering questions and choosing.", 20)])
S["M-worth"] = sticky(
    "M-worth", 620, "yellow",
    [("title", "Our take", 22), ("body", "worth an hour: homepage, landing page, first impression", 24), ("body", "two minutes is fine: internal tools", 24)],
)
S["M-simple"] = patch("M-simple")


# ================================================================ 出纸、写文件、校验


def make_paper(item):
    pid, (w, h, color) = item
    out = OUT / f"paper-{pid}.png"
    info = parts("make", "sticky", "--color", color, "--width", str(w - 28), "--height", str(h - 28), "--seed", "5", "--out", str(out))
    assert info["size"] == [w, h], (pid, info["size"], w, h)
    return f"paper-{pid}", {"file": out.name, "size": info["size"], "display_width": w, "display_height": h, "made_with": f"parts make sticky --color '{color}' --width {w - 28} --height {h - 28} --seed 5"}


def splice(layout, snippets):
    out = json.loads(json.dumps(layout))
    for st in out["stations"]:
        st["elements"] = [snippets.get(e.get("id"), e) if e.get("type") == "placeholder" else e for e in st["elements"]]
    return out


def npm(*args, cwd=STAGE):
    r = subprocess.run(["npm", "run", "--silent", *args], cwd=cwd, capture_output=True, text=True)
    return r.returncode, (r.stdout + r.stderr).strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--keep", action="store_true")
    a = ap.parse_args()
    missing = sorted(set(PH) - set(S))
    extra = sorted(set(S) - set(PH))
    assert not missing and not extra, (missing, extra)
    # 便签纸
    info = json.loads(INFO_PATH.read_text())
    for old in OUT.glob("paper-*.png"):
        if old.stem.removeprefix("paper-") not in PAPERS:
            old.unlink()
            info["files"].pop(old.stem, None)
    for name, rec in pmap(make_paper, list(PAPERS.items())):
        info["files"][name] = rec
    info["files"] = dict(sorted(info["files"].items()))
    INFO_PATH.write_text(json.dumps(info, ensure_ascii=False, indent=1) + "\n")
    # 片段
    ordered = {pid: S[pid] for pid in PH}
    doc = {
        "说明": "第二期第 07 步交付的写法片段：每个占位块一段，源数据格式（at、表达式时刻见 stage/docs/source-format.md）。第 08 步照抄进 source/layout.src.json，换掉同 id 的占位块；id、at、show、opacity 沿用占位块。素材路径相对频道大文件库。由 scripts/build07_snippets.py 生成，别手改。",
        "elements": ordered,
    }
    (EP / "素材写法片段.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n")
    print(f"写法片段 {len(ordered)} 段，便签纸 {len(PAPERS)} 张")
    if not a.check:
        return
    tmp = work_root() / "yt-ep02-step07" / "trial-episode"
    shutil.rmtree(tmp, ignore_errors=True)
    shutil.copytree(EP / "source", tmp / "source")
    shutil.copytree(EP / "data", tmp / "data")
    (tmp / "source/layout.src.json").write_text(json.dumps(splice(SRC, ordered), ensure_ascii=False, indent=1) + "\n")
    rc, out = npm("anchors", "--", "compile", "--episode", str(tmp), "--out", str(tmp / "compiled"))
    print("compile:", rc, out[-3000:])
    if rc == 0:
        for f in ("route.json", "words.json"):
            if not (tmp / "compiled" / f).exists():
                shutil.copy(tmp / "data" / f, tmp / "compiled" / f)
        rc, out = npm("validate", "--", "--data", str(tmp / "compiled"), "--assets", str(MEDIA))
        print("validate:", rc, out[-3000:])
    print(tmp if a.keep else "（临时目录已删）")
    if not a.keep:
        shutil.rmtree(tmp, ignore_errors=True)
    sys.exit(rc)


if __name__ == "__main__":
    main()
