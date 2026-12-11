"""字幕挡道具扫描：每隔 step 秒，把字幕胶带框和每个道具 / 文字元素的屏上框求交，列出挡住一个道具超过 cover 比例、持续超过 min_dur 秒的段。

用法（仓库根目录）：
  PYTHONPATH=channels/raychui/checks uv run -q --project channels/raychui/checks --with pillow \
    python channels/raychui/episodes/07-hooks/scripts/check_caption_cover.py <数据目录> \
    [--step 0.5] [--cover 0.15] [--min-dur 0.3] [--from 0] [--to 本期结束语前] [--json 报告.json] [--ignore id1,id2]

需要环境变量 RAYCHUI_MEDIA_ROOT（频道大文件库，读贴图的不透明范围和字体）。有挡住的段时退出码 1。
不分期：任何用画布底座三份数据（layout.json / route.json / words.json）的期都能跑。

算法（都和底座的画法对齐，见 stage/src/Captions.tsx、theme.ts、elements.tsx）：
- 字幕框：句子 [start − preRoll, end) 内显示（进退场的淡入淡出不扣）；宽 = 各行字宽最大值（caption-glyphs.json 的字宽 × 字号，
  每个词两侧各 0.11em、每字 0.01em 字距）+ 左右内边距；高 = 行数 × 字号 × 1.16 + 上下内边距；
  贴底 bottom，水平居中，再按 1.4° 旋转成斜的四边形，和道具框求交用这个四边形。像素量按 720 高定义，乘 k = 画面高 / 720。
- 道具框：站点 region 原点 + 元素 x/y，组内子元素相对组；图片按贴图里不透明像素（alpha > 40）的范围收紧；
  scale 绕 transformOrigin（默认中心）、再加 translate；文字用对应字体量宽；路径取当前亮着的那几笔的点的范围。
  看得见 = 自身和所有上级的 show 窗口内、opacity / wipe / scale > 0（弹簧取终值，0.5 秒采样够用）。
- 小炸不在 layout 里，不参与；地平线（id 含 ground）和占画面一半以上的大底板不算道具。
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
from bisect import bisect_left
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageFont

from checkkit.episode import eval_track, sample_keys, step_value

ROOT = Path(__file__).resolve().parents[5]
STAGE = ROOT / "channels/raychui/stage"
GLYPHS = json.loads((STAGE / "src/caption-glyphs.json").read_text())
CAP = dict(bottom=16, max_width=1100, rotate=1.4, size=44, line_h=1.16, pad_t=8, pad_b=10, pad_x=28, pre=0.02)
FONT_FILES = {"hand": "Kalam-Bold.ttf", "marker": "PermanentMarker-Regular.ttf", "caption": "Caveat-SemiBold.ttf"}
EPS = 1e-3


def media_root() -> Path:
    m = os.environ.get("RAYCHUI_MEDIA_ROOT")
    if not m:
        sys.exit("缺环境变量 RAYCHUI_MEDIA_ROOT")
    return Path(m)


# ---------------------------------------------------------------- 字幕框
def glyph_w(ch: str) -> float:
    return GLYPHS["widths"].get(ch, GLYPHS["fallback"]) / GLYPHS["unitsPerEm"]


def caption_box(sentence: dict, k: float, fw: int, fh: int):
    """字幕胶带的四个角（画面像素，顺时针），已按 rotate 绕中心转过（CSS rotate 正值顺时针）。"""
    fs = CAP["size"] * k
    widths = []
    for line in sentence["lines"]:
        w = 0.0
        for word in line:
            txt = word["text"]
            w += sum(glyph_w(c) for c in txt) * fs + 0.01 * fs * len(txt) + 0.22 * fs
        widths.append(w)
    max_w = min(CAP["max_width"] * k, fw - 2 * 40 * k)
    bw = min(max(widths) + 2 * CAP["pad_x"] * k, max_w)
    bh = len(sentence["lines"]) * fs * CAP["line_h"] + (CAP["pad_t"] + CAP["pad_b"]) * k
    cx, cy = fw / 2, fh - CAP["bottom"] * k - bh / 2
    a = math.radians(CAP["rotate"])
    ca, sa = math.cos(a), math.sin(a)
    return [(cx + dx * ca - dy * sa, cy + dx * sa + dy * ca)
            for dx, dy in ((-bw / 2, -bh / 2), (bw / 2, -bh / 2), (bw / 2, bh / 2), (-bw / 2, bh / 2))]


def poly_bbox(poly):
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    return (min(xs), min(ys), max(xs), max(ys))


def poly_area(poly):
    return abs(sum(poly[i][0] * poly[i - 1][1] - poly[i - 1][0] * poly[i][1] for i in range(len(poly)))) / 2


def clip_rect(poly, r):
    """Sutherland–Hodgman：凸多边形 poly 和轴对齐矩形 r 的交。"""
    def clip(pts, inside, cross):
        out = []
        for i in range(len(pts)):
            a, b = pts[i - 1], pts[i]
            if inside(b):
                if not inside(a):
                    out.append(cross(a, b))
                out.append(b)
            elif inside(a):
                out.append(cross(a, b))
        return out
    def cx(x):
        return lambda a, b: (x, a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0]))
    def cy(y):
        return lambda a, b: (a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]), y)
    pts = poly
    for inside, cross in ((lambda p: p[0] >= r[0], cx(r[0])), (lambda p: p[0] <= r[2], cx(r[2])),
                          (lambda p: p[1] >= r[1], cy(r[1])), (lambda p: p[1] <= r[3], cy(r[3]))):
        pts = clip(pts, inside, cross)
        if not pts:
            return []
    return pts


def caption_at(sentences, t):
    for s in sentences:
        if s["start"] <= t < s["end"]:
            return s
    for s in sentences:
        if s["start"] - CAP["pre"] <= t < s["start"]:
            return s
    return None


# ---------------------------------------------------------------- 元素框
@lru_cache(maxsize=None)
def image_info(src: str):
    """(原图宽, 原图高, 不透明范围 (x0,y0,x1,y1) 按原图像素)。"""
    m = media_root()
    p = m / "paper" / src[len("@paper/"):] if src.startswith("@paper/") else m / src
    im = Image.open(p)
    w, h = im.size
    if im.mode in ("RGBA", "LA") or "transparency" in im.info:
        a = im.convert("RGBA").getchannel("A").point(lambda v: 255 if v > 40 else 0)
        bb = a.getbbox() or (0, 0, 0, 0)
    else:
        bb = (0, 0, w, h)
    return w, h, bb


@lru_cache(maxsize=None)
def font(family: str, size: int):
    return ImageFont.truetype(str(media_root() / "stage/fonts" / FONT_FILES.get(family, FONT_FILES["hand"])), size)


def text_size(el: dict):
    f = el["font"]
    runs = el["text"] if isinstance(el["text"], list) else [el["text"]]
    txt = "".join(r if isinstance(r, str) else r["text"] for r in runs)
    lines = txt.split("\n") if (el.get("style") or {}).get("whiteSpace") == "pre-line" else [txt]
    ft = font(f["family"], int(f["size"]))
    w = max(ft.getlength(l) for l in lines) * (1 + f.get("letterSpacing", 0) * 0)
    lh = f.get("lineHeight", 1.35) * f["size"]
    return w + f.get("letterSpacing", 0) * f["size"] * len(txt), lh * len(lines)


NUM = re.compile(r"-?\d+(?:\.\d+)?")


def path_box(el: dict, t: float):
    pts = []
    for p in el["paths"]:
        if any((v := eval_track(p.get(f), t)) is not None and v <= EPS for f in ("opacity", "draw")):
            continue
        nums = [float(n) for n in NUM.findall(re.sub(r"[AaHhVv][^A-Za-z]*", " ", p["d"]))]
        pts += list(zip(nums[0::2], nums[1::2]))
    if not pts:
        return None
    vb = [float(v) for v in el.get("viewBox", f"0 0 {el['width']} {el['height']}").split()]
    sx, sy = el["width"] / vb[2], el["height"] / vb[3]
    xs = [(x - vb[0]) * sx for x, _ in pts]
    ys = [(y - vb[1]) * sy for _, y in pts]
    pad = 3
    return (min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad)


def num(v, t, default=0.0):
    if v is None:
        return default
    if isinstance(v, str):
        return default
    r = eval_track(v, t)
    return default if r is None else r


def visible(el: dict, t: float) -> bool:
    show = el.get("show")
    if show and not any(w.get("from", 0) <= t < (w.get("to") if w.get("to") is not None else float("inf")) for w in show):
        return False
    for f in ("opacity", "wipe", "scale"):
        v = eval_track(el.get(f), t)
        if v is not None and v <= 0.05:
            return False
    return True


def origin(el, w, h):
    o = (el.get("style") or {}).get("transformOrigin")
    if not o:
        return w / 2, h / 2
    parts = o.split()
    def one(s, full):
        if s.endswith("%"):
            return float(s[:-1]) / 100 * full
        if s.endswith("px"):
            return float(s[:-2])
        return {"left": 0, "top": 0, "center": full / 2, "right": full, "bottom": full}.get(s, full / 2)
    return one(parts[0], w), one(parts[1] if len(parts) > 1 else "center", h)


def transform(el, t, box, size):
    """把元素自身坐标系里的框变到父坐标系：先绕 origin 缩放，再平移到 left/top + translate。"""
    x0, y0, x1, y1 = box
    s = num(el.get("scale"), t, 1.0)
    ox, oy = origin(el, *size)
    x0, x1 = ox + (x0 - ox) * s, ox + (x1 - ox) * s
    y0, y1 = oy + (y0 - oy) * s, oy + (y1 - oy) * s
    dx = num(el.get("x"), t) + num(el.get("translateX"), t)
    dy = num(el.get("y"), t) + num(el.get("translateY"), t)
    return (x0 + dx, y0 + dy, x1 + dx, y1 + dy)


def leaf_boxes(el, t, out, name="?"):
    """返回 [(id, 父坐标系里的框)]；组递归，组变换作用到子元素上。"""
    if not visible(el, t):
        return
    typ = el["type"]
    if typ == "group":
        kids = []
        for i, ch in enumerate(el.get("children", [])):
            leaf_boxes(ch, t, kids, ch.get("id") or f"{name}[{i}]")
        size = (el.get("width", 0), el.get("height", 0))
        for cid, b in kids:
            out.append((cid, transform(el, t, b, size)))
        return
    if typ == "image":
        src = el["src"]
        if isinstance(src, dict):  # 换图：取 t 时那一张
            src = step_value(src["steps"], t)
        w0, h0, bb = image_info(src)
        w = el.get("width") or w0
        h = el.get("height") or w * h0 / w0
        sx, sy = w / w0, h / h0
        box = (bb[0] * sx, bb[1] * sy, bb[2] * sx, bb[3] * sy)
        if box[2] <= box[0]:
            return
        size = (w, h)
    elif typ == "text":
        w, h = text_size(el)
        box, size = (0, 0, w, h), (w, h)
    elif typ == "path":
        box = path_box(el, t)
        if box is None:
            return
        size = (el["width"], el["height"])
    else:
        return
    wp = eval_track(el.get("wipe"), t)
    if wp is not None and wp < 1:
        box = (box[0], box[1], box[0] + (box[2] - box[0]) * max(0.0, wp), box[3])
    out.append((el.get("id") or name, transform(el, t, box, size)))


# ---------------------------------------------------------------- 扫描
def area(r):
    return max(0.0, r[2] - r[0]) * max(0.0, r[3] - r[1])


def inter(a, b):
    return (max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3]))


def scan(data: Path, step: float, cover: float, min_dur: float, t0: float, t1: float | None, ignore: set[str]):
    layout = json.loads((data / "layout.json").read_text())
    route = json.loads((data / "route.json").read_text())
    words = json.loads((data / "words.json").read_text())["sentences"]
    fw, fh = route["frame"]["width"], route["frame"]["height"]
    k = fh / 720
    keys = route["camera"]["keys"]
    kt = [c["t"] for c in keys]
    if t1 is None:
        t1 = words[-1]["end"]
    hits: dict[str, list] = {}
    n = int(round((t1 - t0) / step))
    for i in range(n + 1):
        t = round(t0 + i * step, 4)
        s = caption_at(words, t)
        if not s:
            continue
        cap = caption_box(s, k, fw, fh)
        j = bisect_left(kt, t)
        cx, cy, cs = (sample_keys(keys[max(0, j - 1):j + 1], t, f) for f in ("x", "y", "scale"))
        vx0, vy0 = cx - fw / 2 / cs, cy - fh / 2 / cs
        for st in layout["stations"]:
            if not visible(st, t):
                continue
            rx, ry = st["region"]["x"], st["region"]["y"]
            boxes = []
            for i, el in enumerate(st["elements"]):
                leaf_boxes(el, t, boxes, el.get("id") or f"{st['id']}[{i}]")
            for eid, b in boxes:
                if "ground" in eid or eid in ignore:
                    continue
                sb = ((b[0] + rx - vx0) * cs, (b[1] + ry - vy0) * cs, (b[2] + rx - vx0) * cs, (b[3] + ry - vy0) * cs)
                on = inter(sb, (0, 0, fw, fh))
                a_on = area(on)
                if a_on < 400 or a_on > 0.5 * fw * fh:  # 出画、太小、或大底板
                    continue
                cut = clip_rect(cap, on)
                frac = (poly_area(cut) if len(cut) >= 3 else 0.0) / a_on
                if frac > cover:
                    hits.setdefault(eid, []).append((t, frac, [round(v) for v in on], [round(v) for v in poly_bbox(cap)], st["id"]))
    runs = []
    for eid, hs in hits.items():
        cur = [hs[0]]
        for h in hs[1:]:
            if h[0] - cur[-1][0] <= step + 1e-6:
                cur.append(h)
            else:
                runs.append((eid, cur))
                cur = [h]
        runs.append((eid, cur))
    out = []
    for eid, r in runs:
        dur = len(r) * step
        if dur > min_dur:
            worst = max(r, key=lambda h: h[1])
            out.append(dict(id=eid, station=worst[4], start=r[0][0], end=round(r[-1][0] + step, 3), seconds=round(dur, 2),
                            max_cover=round(worst[1], 3), at=worst[0], prop_box=worst[2], caption_box=worst[3]))
    out.sort(key=lambda d: (d["start"], d["id"]))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("data", type=Path)
    ap.add_argument("--step", type=float, default=0.5)
    ap.add_argument("--cover", type=float, default=0.15)
    ap.add_argument("--min-dur", type=float, default=0.3)
    ap.add_argument("--from", dest="t0", type=float, default=0.0)
    ap.add_argument("--to", dest="t1", type=float, default=None)
    ap.add_argument("--ignore", default="", help="逗号分隔的元素 id，确认可以留的写这里")
    ap.add_argument("--json", type=Path)
    a = ap.parse_args()
    res = scan(a.data.resolve(), a.step, a.cover, a.min_dur, a.t0, a.t1, set(filter(None, a.ignore.split(","))))
    for r in res:
        print(f"{r['start']:7.2f}–{r['end']:7.2f} 秒（{r['seconds']} 秒）{r['station']} › {r['id']}：最多挡住 {r['max_cover']:.0%}"
              f"（{r['at']} 秒，道具框 {r['prop_box']}，字幕框 {r['caption_box']}）")
    print(f"字幕挡道具：{len(res)} 段（每 {a.step} 秒采样，挡住 > {a.cover:.0%}、持续 > {a.min_dur} 秒）")
    if a.json:
        a.json.write_text(json.dumps(res, ensure_ascii=False, indent=1))
    sys.exit(1 if res else 0)


if __name__ == "__main__":
    main()
