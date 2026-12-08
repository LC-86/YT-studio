# /// script
# requires-python = ">=3.11"
# dependencies = ["pillow==13.0.0"]
# ///
"""缩略图叠字：在无字底图上按频道模板和构图骨架叠大字、高亮框、小标签和官方标志，自动排版并自检。

两个子命令（用法见同目录 README.md）：

    uv run tools/thumbnail/compose.py text    --template T --base B --line1 '…' --line2 '… [框] …' --out-dir D --name a
    uv run tools/thumbnail/compose.py compare --template T --out-dir D

把缩略图放进真实搜索结果页对比，用 tools/youtube-research/research.mjs mock。

版式、颜色、字体、高亮框的参数都在频道模板 JSON 里，本脚本不含任何频道的设定。
"""

from __future__ import annotations

import argparse
import html
import json
import math
import re
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageColor, ImageDraw, ImageFilter, ImageFont, ImageOps, ImageStat

BADGE_RE = re.compile(r"^(?P<pre>[^\[\]]*)\[(?P<badge>[^\[\]]+)\](?P<post>[^\[\]]*)$")


class Fail(Exception):
    pass


# ---------- 模板 ----------

def load_template(path: Path) -> dict:
    try:
        t = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        raise Fail(f"读不出模板 {path}：{e}") from e
    font = (path.parent / t["font"]).resolve()
    if not font.is_file():
        raise Fail(f"模板里的字体不存在：{font}")
    t["_font"] = font
    t["_dir"] = path.parent.resolve()
    return t


def rgb(value: str) -> tuple[int, int, int]:
    return ImageColor.getrgb(value)[:3]


# ---------- 量字 ----------

class Typeset:
    """某个字号、某个字距下的一行字：宽度和逐字位置（保留字偶距）。"""

    def __init__(self, font_path: Path, size: int, tracking: float):
        self.font = ImageFont.truetype(str(font_path), size)
        self.size = size
        self.tracking = tracking
        box = self.font.getbbox("H")
        self.cap_top = box[1]
        self.cap = box[3] - box[1]

    def width(self, s: str) -> float:
        if not s:
            return 0.0
        return self.font.getlength(s) + self.tracking * (len(s) - 1)

    def draw(self, layer: Image.Image, s: str, x: float, cap_top_y: float, color) -> None:
        d = ImageDraw.Draw(layer)
        for i, ch in enumerate(s):
            cx = x + self.font.getlength(s[:i]) + self.tracking * i
            d.text((cx, cap_top_y - self.cap_top), ch, font=self.font, fill=color)


def size_for_cap(font_path: Path, cap: float) -> int:
    lo, hi = 10, 600
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if Typeset(font_path, mid, 0).cap <= cap:
            lo = mid
        else:
            hi = mid - 1
    return lo


# ---------- 底图里的“墨”：角色、道具，字不能压上去 ----------

def ink_mask(base: Image.Image, t: dict) -> Image.Image:
    rule = t["ink"]
    rgbim = base.convert("RGB")
    r, g, b = rgbim.split()
    lum = Image.eval(rgbim.convert("L"), lambda v: 255 if v < rule["max_luminance"] else 0)
    warm = ImageChops.subtract(r, b)
    sat = Image.eval(warm, lambda v: 255 if v > rule["min_red_minus_blue"] else 0)
    mask = ImageChops.lighter(lum, sat)
    grow = rule.get("grow", 0)
    if grow:
        mask = mask.filter(ImageFilter.MaxFilter(grow * 2 + 1))
    return mask


def free_right(mask: Image.Image, x0: int, y0: int, y1: int, limit: int) -> int:
    """从 x0 往右，在 y0–y1 这条带里第一处有墨的 x；没有就是 limit。"""
    box = mask.crop((x0, max(0, y0), limit, min(mask.height, y1))).getbbox()
    return limit if box is None else x0 + box[0]


# ---------- 排版 ----------

def ink_in(mask: Image.Image, rect) -> bool:
    x0, y0, x1, y1 = rect
    box = (max(0, int(x0)), max(0, int(y0)), min(mask.width, math.ceil(x1)), min(mask.height, math.ceil(y1)))
    return box[0] < box[2] and box[1] < box[3] and mask.crop(box).getbbox() is not None


def layout_of(t: dict, name: str) -> dict:
    try:
        return t["layouts"][name]
    except KeyError:
        raise Fail(f"模板里没有版式 {name}（有 {'、'.join(t.get('layouts', {}))}）") from None


def split_line(line: str):
    """一行 → (框前, 框里, 框后)；没有框返回 None。"""
    m = BADGE_RE.match(line)
    return (m["pre"].rstrip(), m["badge"].strip(), m["post"].lstrip()) if m else None


def plan(t: dict, name: str, texts: list[str], mask: Image.Image, logo: Image.Image | None = None) -> dict:
    spec = layout_of(t, name)
    if len(texts) != spec["lines"]:
        raise Fail(f"{name} 是{'两' if spec['lines'] == 2 else '一'}行版式，"
                   + ("--line1 和 --line2 都要给" if spec["lines"] == 2 else "只给 --line1，不给 --line2"))
    badge_line = spec["lines"] - 1
    parsed = [split_line(s) for s in texts]
    if not parsed[badge_line] or any("[" in s or "]" in s for s in texts[:badge_line]):
        if spec["lines"] == 2:
            raise Fail("第 2 行要有且只有一个 [高亮框]，第 1 行不能有方括号，例如 --line2 'TRY [0.2s]'")
        raise Fail("一行版式要有且只有一个 [高亮框]，例如 --line1 'DEFAULT IS [MEDIUM]'")

    text = t["text"]
    box_t = t["badge"]
    font = t["_font"]
    W, H = t["canvas"]
    left, max_right = spec["left"], spec["max_right"]
    center = spec["align"] == "center"
    g, v = text["ink_gap"], text["ink_gap_vertical"]
    shadow = box_t["shadow"]

    size = size_for_cap(font, spec["cap_height"])
    min_size = size_for_cap(font, spec["min_cap_height"])
    tracking_floor = text["min_tracking_em"]

    def layout(size: int, tracking: float) -> dict:
        ts = Typeset(font, size, tracking)
        cap = ts.cap
        gap = round(cap * spec.get("badge_gap_cap", box_t["gap_cap"]))  # 一行版式字和框之间留一个词距
        pad_x = round(cap * box_t["pad_x_cap"])
        pad_y = round(cap * box_t["pad_y_cap"])
        pitch = cap * spec["line_pitch_cap"]
        logo_w = round(cap * logo.width / logo.height) if logo is not None else 0
        logo_gap = gap if logo is not None else 0

        def place(i: int, x: float):
            """第 i 行从 x 起排：返回 (段, 框, 右缘)。"""
            top = spec["line1_cap_top"] + pitch * i  # 第 1 行顶固定；字变小时往下留空，不往道具那里沉
            if i == 0 and logo is not None:
                x += logo_w + logo_gap
            if parsed[i] is None:
                return [("text", texts[i], x, ts.width(texts[i]))], None, x + ts.width(texts[i])
            pre, badge, post = parsed[i]
            segs = []
            if pre:
                segs.append(("text", pre, x, ts.width(pre)))
                x += ts.width(pre) + gap
            bw = ts.width(badge) + 2 * pad_x
            box = (x, top - pad_y, x + bw, top + cap + pad_y)
            segs.append(("badge", badge, x + pad_x, ts.width(badge)))
            x += bw
            if post:
                x += gap
                segs.append(("text", post, x, ts.width(post)))
                x += ts.width(post)
            return segs, box, max(x, box[2] + shadow)

        lines, box, fits = [], None, True
        for i in range(spec["lines"]):
            x0 = left
            if center:
                x0 = (left + max_right - (place(i, 0)[2])) / 2
            segs, line_box, right = place(i, x0)
            top = spec["line1_cap_top"] + pitch * i
            # 一行里每段字和框各是一个矩形（框比字高，不能拿框高去要求整行）
            rects = [(sx, top, sx + sw, top + cap) for kind, _s, sx, sw in segs if kind == "text"]
            if line_box:
                rects.append((line_box[0], line_box[1], line_box[2] + shadow, line_box[3] + shadow))
            if i == 0 and logo is not None:
                rects.append((x0, top, x0 + logo_w, top + cap))
            # 左对齐只往右留间隙，居中两边都留；矩形里不许有墨
            ok = x0 >= left and right <= max_right and not any(
                ink_in(mask, (r[0] - g if center else r[0], int(r[1] - v), r[2] + g, int(r[3] + v))) for r in rects)
            limit = max_right
            for r in rects:
                first = free_right(mask, int(r[0]), int(r[1] - v), int(r[3] + v), W)
                if first < r[2] + g:  # 这一段会压墨：报告里写它允许到哪
                    limit = min(limit, first - g)
            if ok:
                limit = min(max_right, min(free_right(mask, int(r[0]), int(r[1] - v), int(r[3] + v), W) for r in rects) - g)
            lines.append(dict(text=texts[i], top=top, x=x0, right=right, segs=segs, rects=rects, limit=limit))
            box = line_box or box
            fits = fits and ok
        return dict(ts=ts, cap=cap, lines=lines, box=box, logo_w=logo_w, logo_gap=logo_gap, fits=fits)

    tracking = 0.0
    lay = layout(size, tracking)
    while not lay["fits"]:
        floor = tracking_floor * size
        if tracking > floor + 1e-9:
            tracking = max(floor, tracking - 1)
        elif size > min_size:
            size -= 2
            tracking = 0.0
        else:
            need = "，".join(f"第 {i} 行需 {l['right']:.0f}/{l['limit']:.0f} px" for i, l in enumerate(lay["lines"], 1))
            raise Fail(f"文案太长：字高降到下限 {spec['min_cap_height']} px、字距缩到 {tracking_floor} em 仍放不下或会压墨"
                       f"（{need}）。请缩短文案")
        lay = layout(size, tracking)
    lay.update(size=size, tracking=tracking, layout=name, spec=spec)
    return lay


# ---------- 官方标志（白色小牌）和卡片小标签 ----------

def load_logo(path: Path) -> Image.Image:
    try:
        with Image.open(path) as src:
            logo = src.convert("RGBA")
    except OSError as e:
        raise Fail(f"读不了标志 {path}（要透明底 PNG）：{e}") from e
    return logo.crop(logo.getchannel("A").getbbox() or (0, 0, logo.width, logo.height))


def numbers(value: str) -> list[int] | None:
    try:
        return [int(n) for n in value.split(",")]
    except ValueError:
        return None


def place_logo(t: dict, spec: dict, arg: str) -> dict:
    """PNG@槽位名 或 PNG@x,y[,标志高]：x、y 是小牌左上角。"""
    path, _, where = arg.rpartition("@")
    slot = spec.get("logo_slots", {}).get(where) or numbers(where)
    if not slot or len(slot) not in (2, 3):
        raise Fail(f"标志位置看不懂：{where}（用槽位名 {'、'.join(spec.get('logo_slots', {})) or '（本版式没有）'} 或 x,y[,高]）")
    rule = t["logo"]
    art = load_logo(Path(path))
    height = slot[2] if len(slot) == 3 else rule["min_height"]
    width = max(1, round(height * art.width / art.height))
    x, y = slot[0], slot[1]
    edge = rule["outline"] + rule["pad"]
    tile = (x, y, x + width + 2 * edge, y + height + 2 * edge)
    return {"file": str(Path(path).resolve()), "art": art.resize((width, height), Image.Resampling.LANCZOS),
            "height": height, "tile": tile, "at": (x + edge, y + edge)}


def draw_logo(t: dict, layer: Image.Image, logo: dict) -> None:
    rule = t["logo"]
    d = ImageDraw.Draw(layer)
    x0, y0, x1, y1 = logo["tile"]
    s = rule["shadow"]
    d.rounded_rectangle((x0 + s, y0 + s, x1 + s, y1 + s), rule["radius"], fill=rgb(rule["edge"]))
    d.rounded_rectangle(logo["tile"], rule["radius"], fill=rgb(rule["fill"]), outline=rgb(rule["edge"]),
                        width=rule["outline"])
    layer.alpha_composite(logo["art"], logo["at"])


LABEL_OPTIONS = ("cap", "color", "rotate", "font", "on")


def place_label(t: dict, spec: dict, arg: str) -> dict:
    """文字@槽位名 或 文字@x,y,宽,高，后面可接 :cap=24,color=#FFFFFF,rotate=-8,font=mono,on=fill。"""
    text, sep, rest = arg.rpartition("@")
    where, _, extra = rest.partition(":")
    if not sep or not text:
        raise Fail(f"--label 要写成 文字@槽位：{arg}")
    slot = spec.get("label_slots", {}).get(where) or numbers(where)
    if not slot or len(slot) != 4:
        raise Fail(f"标签位置看不懂：{where}（用槽位名 {'、'.join(spec.get('label_slots', {})) or '（本版式没有）'} 或 x,y,宽,高）")
    options = dict(item.partition("=")[::2] for item in extra.split(",") if item)
    if set(options) - set(LABEL_OPTIONS) or options.get("on", "paper") not in ("paper", "fill"):
        raise Fail(f"--label 的选项只认 {'、'.join(LABEL_OPTIONS)}（on 是 paper 或 fill）：{extra}")
    rule = t["label"]
    family = options.get("font", "anton")
    if family not in rule["fonts"]:
        raise Fail(f"标签字体只认 {'、'.join(rule['fonts'])}：{family}")
    font = (t["_dir"] / rule["fonts"][family]).resolve()
    if not font.is_file():
        raise Fail(f"标签字体不存在：{font}")
    try:
        wanted = int(options.get("cap", rule["cap_height"]))
        angle = float(options.get("rotate", 0))
        color = rgb(options.get("color", rule["color"]))
    except ValueError as e:
        raise Fail(f"--label 的选项值不对：{extra}（{e}）") from e
    x, y, w, h = slot
    floor = rule["min_cap_height"]
    if wanted < floor:
        raise Fail(f"标签 {text}：字高 {wanted} px 低于下限 {floor} px")
    size = size_for_cap(font, wanted)
    ts = Typeset(font, size, 0)
    while (ts.width(text) > w or ts.cap > h) and size > 1:
        size -= 1
        ts = Typeset(font, size, 0)
    if ts.cap < floor - 1:  # 字号取整会让字高差 1 px
        raise Fail(f"标签 {text}：放进 {w}×{h} 的槽位要缩到字高 {ts.cap} px，低于下限 {floor} px")
    tx = x + (w - ts.width(text)) / 2
    ty = y + (h - ts.cap) / 2
    return {"text": text, "ts": ts, "x": tx, "y": ty, "cap": ts.cap, "color": color, "rotate": angle,
            "on": options.get("on", "paper"), "center": (x + w / 2, y + h / 2)}


def label_layer(t: dict, label: dict) -> Image.Image:
    layer = Image.new("RGBA", tuple(t["canvas"]))
    label["ts"].draw(layer, label["text"], label["x"], label["y"], label["color"])
    if label["rotate"]:
        layer = layer.rotate(label["rotate"], resample=Image.Resampling.BICUBIC, center=label["center"])
    return layer


# ---------- 画 ----------

def render(t: dict, base: Image.Image, lay: dict, logo: Image.Image | None = None,
           logos: list[dict] = (), labels: list[dict] = ()) -> tuple[Image.Image, Image.Image, Image.Image]:
    W, H = t["canvas"]
    bt = t["badge"]
    ts: Typeset = lay["ts"]
    out = base.convert("RGBA")
    ink = rgb(t["colors"]["ink"])
    x0, y0, x1, y1 = lay["box"]

    layer = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(layer)
    edge = rgb(bt["edge"])
    s = bt["shadow"]
    d.rounded_rectangle((x0 + s, y0 + s, x1 + s, y1 + s), bt["radius"], fill=edge)
    d.rounded_rectangle((x0, y0, x1, y1), bt["radius"], fill=rgb(bt["fill"]), outline=edge, width=bt["outline"])
    hatch = bt.get("hatch")
    if hatch:
        h = y1 - y0
        stripes = Image.new("L", (W, H))
        sd = ImageDraw.Draw(stripes)
        for x in range(int(x0 - h), int(x1) + 1, hatch["spacing"]):
            sd.line((x, y1, x + h, y0), fill=hatch["alpha"], width=hatch["width"])
        inside = Image.new("L", (W, H))
        o = bt["outline"]
        ImageDraw.Draw(inside).rounded_rectangle((x0 + o, y0 + o, x1 - o, y1 - o), max(1, bt["radius"] - o), fill=255)
        hink = Image.new("RGBA", (W, H), rgb(hatch["color"]))
        hink.putalpha(ImageChops.multiply(stripes, inside))
        layer.alpha_composite(hink)
    glyphs = Image.new("RGBA", (W, H))
    for line in lay["lines"]:
        for kind, s_, x, _w in line["segs"]:
            if kind == "badge":
                ts.draw(glyphs, s_, x, line["top"], rgb(bt["text"]))
    layer.alpha_composite(glyphs)
    center = ((x0 + x1) / 2, (y0 + y1) / 2)
    angle = bt["rotate_deg"]
    layer = layer.rotate(angle, resample=Image.Resampling.BICUBIC, center=center)
    glyphs = glyphs.rotate(angle, resample=Image.Resampling.BICUBIC, center=center)
    out.alpha_composite(layer)

    words = Image.new("RGBA", (W, H))
    if logo is not None:
        first = lay["lines"][0]
        mark = logo.resize((lay["logo_w"], lay["cap"]), Image.Resampling.LANCZOS)
        words.alpha_composite(mark, (int(first["x"]), int(round(first["top"]))))
    for line in lay["lines"]:
        for kind, s_, x, _w in line["segs"]:
            if kind == "text":
                ts.draw(words, s_, x, line["top"], ink)
    out.alpha_composite(words)
    for item in logos:
        draw_logo(t, out, item)
    for item in labels:
        out.alpha_composite(label_layer(t, item))
    return out.convert("RGB"), layer, ImageChops.lighter(words.getchannel("A"), glyphs.getchannel("A"))


# ---------- 自检 ----------

def lum(c) -> float:
    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = c[:3]
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(a, b) -> float:
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def mean_color(img: Image.Image, mask: Image.Image):
    if mask.getbbox() is None:
        return (0, 0, 0)
    return tuple(ImageStat.Stat(img.convert("RGB"), mask.point(lambda v: 255 if v > 127 else 0)).mean[:3])


def count_on(mask: Image.Image) -> int:
    return sum(mask.point(lambda v: 255 if v else 0).histogram()[1:])


def solid(alpha: Image.Image) -> Image.Image:
    return alpha.point(lambda v: 255 if v > 24 else 0)


def rect_mask(size, rect) -> Image.Image:
    m = Image.new("L", size)
    x0, y0, x1, y1 = rect
    ImageDraw.Draw(m).rectangle((int(x0), int(y0), math.ceil(x1) - 1, math.ceil(y1) - 1), fill=255)
    return m


def around(rect_area: Image.Image, glyph: Image.Image) -> Image.Image:
    """矩形里去掉字（连同字边的过渡像素）剩下的底。"""
    return ImageChops.subtract(rect_area, glyph.point(lambda v: 255 if v > 8 else 0).filter(ImageFilter.MaxFilter(5)))


def checks(t: dict, base: Image.Image, final: Image.Image, badge_layer: Image.Image,
           glyph_alpha: Image.Image, lay: dict, mask: Image.Image,
           logos: list[dict] = (), labels: list[dict] = ()) -> list[dict]:
    W, H = t["canvas"]
    c = t["checks"]
    spec = lay["spec"]
    res = []

    def add(name, ok, detail, level="fail"):
        res.append({"check": name, "ok": bool(ok), "level": "ok" if ok else level, "detail": detail})

    cap = lay["cap"]
    lo, hi = spec["cap_range"]
    hard = spec["min_cap_height"]
    if cap < hard:
        add("字高", False, f"{cap} px，低于下限 {hard} px")
    else:
        add("字高", lo <= cap <= hi, f"{cap} px（范围 {lo}–{hi}，下限 {hard}）；字号 {lay['size']}，字距 {lay['tracking']:+.0f} px",
            level="warn")

    big = solid(ImageChops.lighter(glyph_alpha, badge_layer.getchannel("A")))
    ink = mask.point(lambda v: 255 if v else 0)
    shapes, glyphs_of = [], []
    for item in logos:
        shadow = t["logo"]["shadow"]
        x0, y0, x1, y1 = item["tile"]
        shapes.append(rect_mask((W, H), (x0, y0, x1 + shadow, y1 + shadow)))
    for item in labels:
        glyphs_of.append(label_layer(t, item).getchannel("A"))
    occupied = big
    for extra in [*shapes, *map(solid, glyphs_of)]:
        occupied = ImageChops.lighter(occupied, extra)
    bbox = occupied.getbbox()
    m = c["edge_margin"]
    inside = bbox and bbox[0] >= m and bbox[1] >= m and bbox[2] <= W - m and bbox[3] <= H - m
    add("出界：画面边", inside, f"字、框、标志和标签占 {bbox}，离画面边至少 {m} px")
    dz = c["duration_zone"]
    zone = occupied.crop(tuple(dz)).getbbox()
    add("出界：时长标签区", zone is None, f"时长标签区 {dz} {'无字' if zone is None else '有字、框、标志或标签'}")
    text_area = big
    for line in lay["lines"]:
        for rect in line["rects"]:
            text_area = ImageChops.lighter(text_area, rect_mask((W, H), rect))
    n = count_on(ImageChops.multiply(text_area, ink))
    add("出界：压到角色或道具", n <= c["max_ink_overlap_px"],
        f"大字的文字矩形和框压到底图里角色或道具的像素 {n} 个（允许 {c['max_ink_overlap_px']}）")

    if logos:
        floor = t["logo"]["min_height"]
        small = [item["height"] for item in logos if item["height"] < floor]
        add("标志高度", not small, f"标志高 {'、'.join(str(i['height']) for i in logos)} px（下限 {floor}）")
        limits = t["logo"]["max_count"]
        most = limits.get(lay["layout"], limits["default"])
        add("标志个数", len(logos) <= most, f"{len(logos)} 个（{lay['layout']} 最多 {most}）")
    for number, (item, area) in enumerate(zip(logos, shapes), 1):
        n = count_on(ImageChops.multiply(area, ink))
        add(f"标志 {number} 压墨", n <= c["max_ink_overlap_px"], f"小牌和投影压到墨 {n} 个像素")
        hit = count_on(ImageChops.multiply(area, big))
        add(f"标志 {number} 压大字", not hit, f"和大字、框重叠 {hit} 个像素")
    for item, alpha in zip(labels, glyphs_of):
        name = f"标签 {item['text']}"
        box = solid(alpha).getbbox() or (0, 0, 1, 1)
        area = rect_mask((W, H), (box[0] - 1, box[1] - 1, box[2] + 1, box[3] + 1))
        if item["on"] == "paper":
            bg_mask = around(area, alpha)
        else:  # 色块可能是爆炸贴这类不规则形状：只看字形（外扩 2 px）脚下
            bg_mask = solid(alpha).filter(ImageFilter.MaxFilter(5))
        bg = mean_color(base, bg_mask)
        ratio = contrast(bg, item["color"])
        if item["on"] == "paper":
            n = count_on(ImageChops.multiply(area, ink))
            add(f"{name} 压墨", n <= c["max_ink_overlap_px"], f"字高 {item['cap']} px；文字矩形压到墨 {n} 个像素")
        else:
            # 叠在色块上（例如红色爆炸贴）：脚下必须是一整块平色，不能跨过线条或色块边
            spread = max(ImageStat.Stat(base.convert("RGB"), bg_mask.point(lambda v: 255 if v > 127 else 0)).stddev)
            add(f"{name} 压墨", spread <= 24, f"字高 {item['cap']} px；脚下色块的颜色起伏 {spread:.0f}（要求 ≤ 24）")
        add(f"{name} 对比度", ratio >= c["min_label_contrast"],
            f"{ratio:.2f}:1（要求 ≥ {c['min_label_contrast']}）")
        hit = count_on(ImageChops.multiply(solid(alpha), big))
        add(f"{name} 压大字", not hit, f"和大字、框重叠 {hit} 个像素")

    # 框内对比度：框里去掉字的部分取平均色，和框内字色比
    x0, y0, x1, y1 = lay["box"]
    o = t["badge"]["outline"] + 2
    inner = Image.new("L", (W, H))
    ImageDraw.Draw(inner).rectangle((x0 + o, y0 + o, x1 - o, y1 - o), fill=255)
    inner = inner.rotate(t["badge"]["rotate_deg"], center=((x0 + x1) / 2, (y0 + y1) / 2))
    bg_only = ImageChops.subtract(inner, glyph_alpha.point(lambda v: 255 if v > 8 else 0).filter(ImageFilter.MaxFilter(5)))
    bg = mean_color(final, bg_only)
    cr = contrast(bg, rgb(t["badge"]["text"]))
    add("框内对比度", cr >= c["min_badge_contrast"], f"框底平均色 #{''.join(f'{round(v):02X}' for v in bg)} 对框内字 {t['badge']['text']}：{cr:.2f}:1（要求 ≥ {c['min_badge_contrast']}）")

    # 大字对纸底：每个文字区单独算（框里的字另算在上面）
    for number, line in enumerate(lay["lines"], 1):
        spans = [(x, x + w) for kind, _s, x, w in line["segs"] if kind == "text"]
        if not spans:
            continue
        area = Image.new("L", (W, H))
        for x0, x1 in spans:
            area = ImageChops.lighter(area, rect_mask((W, H), (x0, line["top"], x1, line["top"] + cap)))
        # 框旋转后会伸进相邻的文字矩形，不算纸底
        area = ImageChops.subtract(area, solid(badge_layer.getchannel("A")))
        pc = mean_color(final, around(area, glyph_alpha))
        ratio = contrast(pc, rgb(t["colors"]["ink"]))
        add(f"大字对比度（第 {number} 行）", ratio >= c["min_text_contrast"],
            f"字周围纸底对大字：{ratio:.2f}:1（要求 ≥ {c['min_text_contrast']}）")
    return res


# ---------- 子命令 ----------

def save_png_under(img: Image.Image, path: Path, limit: int) -> Path:
    img.save(path, optimize=True)
    if path.stat().st_size <= limit:
        return path
    jpg = path.with_suffix(".jpg")
    for q in (92, 88, 84, 80):
        img.save(jpg, quality=q, optimize=True)
        if jpg.stat().st_size <= limit:
            path.unlink()
            return jpg
    raise Fail(f"{path.name} 压到 JPG 80 仍超过 {limit} 字节")


def cmd_text(a) -> int:
    t = load_template(a.template)
    W, H = t["canvas"]
    with Image.open(a.base) as src:
        base = ImageOps.fit(src.convert("RGB"), (W, H), Image.Resampling.LANCZOS)
    mask = ink_mask(base, t)
    spec = layout_of(t, a.layout)
    inline = [v for v in a.logo or [] if "@" not in v]
    if len(inline) > 1:
        raise Fail("不带 @位置 的 --logo（放在第 1 行字前）只能给一个")
    logo = load_logo(Path(inline[0])) if inline else None
    logos = [place_logo(t, spec, v) for v in a.logo or [] if "@" in v]
    labels = [place_label(t, spec, v) for v in a.label or []]
    texts = [a.line1.strip()] + ([a.line2.strip()] if a.line2 is not None else [])
    lay = plan(t, a.layout, texts, mask, logo)
    final, badge_layer, glyph_alpha = render(t, base, lay, logo, logos, labels)
    res = checks(t, base, final, badge_layer, glyph_alpha, lay, mask, logos, labels)

    a.out_dir.mkdir(parents=True, exist_ok=True)
    full = save_png_under(final, a.out_dir / f"{a.name}.png", t["checks"]["max_bytes"])
    sw, sh = t["small"]
    final.resize((sw, sh), Image.Resampling.LANCZOS).save(a.out_dir / f"{a.name}-{sw}.png", optimize=True)
    report = {
        "name": a.name, "file": full.name, "small": f"{a.name}-{sw}.png", "base": str(Path(a.base).resolve()),
        "layout": a.layout, "line1": texts[0], "line2": texts[1] if len(texts) > 1 else "",
        "inline_logo": str(Path(inline[0]).resolve()) if inline else None,
        "logos": [{"file": i["file"], "height": i["height"], "tile": list(i["tile"])} for i in logos],
        "labels": [{"text": i["text"], "cap_height_px": i["cap"]} for i in labels],
        "bytes": full.stat().st_size,
        "font_size": lay["size"], "tracking_px": lay["tracking"], "cap_height_px": lay["cap"],
        "badge_box": [round(v) for v in lay["box"]],
        "limits": {f"line{i}": l["limit"] for i, l in enumerate(lay["lines"], 1)},
        "checks": res,
    }
    (a.out_dir / f"{a.name}-check.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    write_compare(a.out_dir, t)

    failed = [r for r in res if r["level"] == "fail"]
    print(f"已写出 {full}（{full.stat().st_size / 1e6:.2f} MB）和 {a.name}-{sw}.png")
    print(f"  版式 {a.layout}；字号 {lay['size']}、字高 {lay['cap']} px、字距 {lay['tracking']:+.0f} px；高亮框 {report['badge_box']}；"
          "可用右边界 " + "、".join(f"第 {i} 行 {l['limit']}" for i, l in enumerate(lay["lines"], 1)))
    for r in res:
        mark = {"ok": "通过", "warn": "提醒", "fail": "不通过"}[r["level"]]
        print(f"  {mark}　{r['check']}：{r['detail']}")
    print(f"  对比页：{(a.out_dir / 'compare.html').resolve()}")
    return 1 if failed else 0


def write_compare(out_dir: Path, t: dict) -> None:
    reports = []
    for p in sorted(out_dir.glob("*-check.json")):
        try:
            reports.append(json.loads(p.read_text(encoding="utf-8")))
        except (OSError, json.JSONDecodeError):
            continue
    sw, sh = t["small"]
    dur = t.get("preview", {}).get("duration_label", "10:37")

    def card(r, w, h):
        src = html.escape(r["file"] if w > sw else r["small"])
        return (f'<div class="th" style="width:{w}px;height:{h}px"><img src="{src}" width="{w}" height="{h}" alt="">'
                f'<span class="dur">{html.escape(dur)}</span></div>')

    rows = []
    for r in reports:
        status = "".join(
            f'<li class="{c["level"]}">{html.escape(c["check"])}：{html.escape(c["detail"])}</li>' for c in r["checks"])
        rows.append(f"""
<section>
 <h2>{html.escape(r['name'])}　{html.escape(r.get('layout', 'K1'))}　{" / ".join(f"<code>{html.escape(r[k])}</code>" for k in ("line1", "line2") if r.get(k))}</h2>
 <img class="full" src="{html.escape(r['file'])}" alt="">
 <div class="pair">
  <div class="bg light"><b>YouTube 浅色</b>{card(r, sw, sh)}{card(r, 360, 202)}</div>
  <div class="bg dark"><b>YouTube 深色</b>{card(r, sw, sh)}{card(r, 360, 202)}</div>
 </div>
 <ul>{status}</ul>
</section>""")
    page = f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>缩略图对比</title>
<style>
:root{{color-scheme:light;font:15px/1.5 system-ui,sans-serif;background:#f4f1ea;color:#141414}}
body{{margin:0}} main{{max-width:1320px;margin:auto;padding:20px 16px 48px}}
section{{margin:0 0 36px}} h2{{font-size:17px;margin:0 0 8px}} code{{background:#fff;padding:1px 5px;border-radius:4px}}
.full{{width:100%;max-width:1280px;height:auto;display:block;border-radius:8px}}
.pair{{display:flex;flex-wrap:wrap;gap:12px;margin-top:10px}}
.bg{{display:flex;align-items:flex-end;gap:16px;padding:14px;border-radius:10px;flex:1 1 560px;overflow-x:auto}}
.bg b{{writing-mode:vertical-rl;font-size:12px;font-weight:600}}
.light{{background:#fff;color:#0f0f0f}} .dark{{background:#0f0f0f;color:#f1f1f1}}
.th{{position:relative;flex:0 0 auto;border-radius:8px;overflow:hidden}} .th img{{display:block}}
.dur{{position:absolute;right:4px;bottom:4px;background:rgba(0,0,0,.8);color:#fff;font:600 12px/1 system-ui;padding:3px 4px;border-radius:4px}}
ul{{margin:8px 0 0;padding-left:18px}} .ok{{color:#1a7f37}} .warn{{color:#9a6700}} .fail{{color:#cf222e;font-weight:600}}
</style>
<main><h1 style="font-size:20px">缩略图对比（{sw}×{sh} 与 360×202，浅色 / 深色）</h1>
<p>右下角的时长标签按 YouTube 的样子叠上去，看它是不是只盖到衣服。</p>
{''.join(rows) if rows else '<p>还没有出图。</p>'}
</main></html>"""
    (out_dir / "compare.html").write_text(page, encoding="utf-8")


def cmd_compare(a) -> int:
    t = load_template(a.template)
    write_compare(a.out_dir, t)
    print(f"已写出 {(a.out_dir / 'compare.html').resolve()}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("text", help="叠字、出 168 小图、自检、更新对比页")
    p.add_argument("--template", type=Path, required=True, help="频道模板 JSON")
    p.add_argument("--base", type=Path, required=True, help="无字底图")
    p.add_argument("--layout", default="K1", help="构图骨架 K1–K6，按模板的 layouts；默认 K1")
    p.add_argument("--line1", required=True, help="第 1 行文字；一行版式的高亮框写在这里")
    p.add_argument("--line2", help="两行版式的第 2 行，高亮框里的字用方括号括起，如 'TRY [0.2s]'")
    p.add_argument("--logo", action="append",
                   help="官方标志（透明底 PNG），可重复。PNG@槽位 或 PNG@x,y[,高]：放在白色小牌上；不带 @：放在第 1 行字前")
    p.add_argument("--label", action="append", help="卡片小标签，可重复：文字@槽位 或 文字@x,y,宽,高[:cap=,color=,rotate=,font=,on=]")
    p.add_argument("--out-dir", type=Path, required=True)
    p.add_argument("--name", required=True, help="输出文件名前缀，如 a")
    p.set_defaults(fn=cmd_text)
    p = sub.add_parser("compare", help="按输出目录里已有的出图重写对比页")
    p.add_argument("--template", type=Path, required=True)
    p.add_argument("--out-dir", type=Path, required=True)
    p.set_defaults(fn=cmd_compare)
    a = ap.parse_args(argv)
    try:
        return a.fn(a)
    except Fail as e:
        print(f"错误：{e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
