"""Material checks for stage layouts and an optional directory of UI PNGs."""
import json
import re

import numpy as np
from PIL import Image

from .episode import sample_keys

LIGHTS = ((255, 95, 86), (255, 189, 46), (39, 201, 63))


def traffic(path):
    with Image.open(path) as img:
        pixels = np.asarray(img.convert("RGBA"), dtype=np.int16)
    # Require visible pixels in order on a common scanline, not just three unrelated colours.
    right = -1
    rows = np.full(pixels.shape[0], right)
    for color in LIGHTS:
        mask = (np.abs(pixels[:, :, :3] - color) <= 12).all(axis=2) & (pixels[:, :, 3] >= 128)
        mask &= np.arange(mask.shape[1]) > rows[:, None]
        rows = np.where(mask.any(axis=1), mask.argmax(axis=1), mask.shape[1])
    return bool((rows < pixels.shape[1]).any())


def bounds(value):
    if not isinstance(value, dict):
        return value, value
    if "spring" in value:
        values = [value["from"], value["to"]]
    elif "value" in value:
        values = [value["value"]]
    else:
        values = [k["v"] for k in value.get("keys", value.get("steps", []))]
    if not values:
        raise ValueError(f"无法识别轨道 {value}")
    return min(values), max(values)


def views(layout, route):
    keys = route.get("camera", {}).get("keys")
    if not keys:
        canvas = layout.get("canvas", {})
        yield 0, 0, canvas.get("width", 1920), canvas.get("height", 1080)
        return
    frame = route.get("frame", {"width": 1280, "height": 720})
    for t in np.arange(0, route.get("duration", keys[-1]["t"]) + .001, 1/60):
        x, y, zoom = (sample_keys(keys, t, f) for f in ("x", "y", "scale"))
        w, h = frame["width"]/zoom, frame["height"]/zoom
        yield x-w/2, y-h/2, w, h


def audit(layout, route):
    errors = []
    cameras = np.array(list(views(layout, route))).T

    def visit(node, label, decor, x=0, y=0, banner=False):
        if isinstance(node, list):
            return sum(visit(item, f"{label}/{i}", decor, x, y, banner) for i, item in enumerate(node))
        if not isinstance(node, dict):
            return 0
        ident = str(node.get("id", ""))
        label += ":" + ident
        kind = " ".join(str(node.get(k, "")) for k in ("role", "type", "kind", "id", "src")).lower()
        banner |= bool(re.search(r"banner|masthead|top[-_ ]story|栏标", kind))
        w = bounds(node.get("width", node.get("w", 0)))[1]
        h = bounds(node.get("height", node.get("h", 0)))[1]
        strokes = 0
        for key in ("stroke", "fill", "background", "color"):
            color = str(node.get(key, "")).lower()
            if key == "stroke" and color in ("highlight", "#ffd23f"):
                strokes += 1
            if color in ("bannerred", "#b23a2b") and not banner:
                errors.append(f"T6 {label} 栏标红")
            if (color in ("coral", "#d97757") and key in ("background", "fill")
                    and ident not in ("C-square-L", "C-square-R")
                    and (not w or w >= 300 or h >= 300)):
                errors.append(f"T6 {label} 珊瑚铺面")
        if re.search(r"sticker|label|stamp|clip|贴纸|印章", kind):
            rule = ("R3", 3, 20)
        elif re.search(r"card|paper|note|便签|卡片", kind) or ("rotate" in node and w and "tape" not in kind):
            rule = ("R1", .5, 2.5) if w >= 300 else ("R2", 1, 5)
        else:
            rule = None
        if rule:
            code, low, high = rule
            a, b = bounds(node.get("rotate", 0))
            if not (low <= a <= b <= high or -high <= a <= b <= -low):
                errors.append(f"{code} {label} 角度应为 ±{low}–{high}")
        x += bounds(node.get("x", 0))[0]
        y += bounds(node.get("y", 0))[0]
        if decor and "y" in node and not node.get("elements"):
            left, top, width, height = cameras
            if ((x+w >= left) & (x < left+width) & (y+h >= top+height*880/1080)
                    & (y < top+height)).any():
                errors.append(f"D5 {label} 进入字幕带")
        return strokes + sum(visit(child, label, decor, x, y, banner)
                             for key, child in node.items() if key in ("elements", "children", "paths", "items", "layers", "strokes", "decor", "cards", "style", "content", "groups"))

    for i, station in enumerate(layout["stations"]):
        if visit(station, str(i), False) > 2:
            errors.append(f"T5 station {i} 荧光笔超过两笔")
    visit(layout.get("decor", []), "decor", True)
    return errors


def inspect(data, images=None, *, no_images=False):
    layout = json.loads((data / "layout.json").read_text())
    route = data / "route.json"
    errors = audit(layout, json.loads(route.read_text()) if route.exists() else {})
    if no_images:
        return errors
    if images is not None:
        files = sorted(images.rglob("*.png"))
        if not files:
            raise ValueError("没有 UI PNG")
    else:
        window = re.compile("browser|terminal|chrome|macos|终端|浏览器", re.I)
        files = sorted(p for root in (data, data.parent) for p in (root / "assets").rglob("*")
                       if p.suffix.lower() == ".png" and window.search(p.stem) and p.is_file())
    errors.extend(f"M1/R15 {p} 缺红黄绿灯" for p in files if not traffic(p))
    return errors
