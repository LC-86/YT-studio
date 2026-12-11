"""按字幕字宽和镜头投影预检站点矩形。图片透明边也算进外框。"""
import json
import math

import numpy as np

from .episode import FPS, eval_track
from .stage import STAGE

MIN_FRAMES = 6
MIN_SHARE = 0.005


def tape_bounds(ep, cue, glyphs):
    captions = ep.route.get("captions", {})
    scale = captions.get("scale", ep.k)

    def word_width(word):
        text = word["text"]
        units = sum(glyphs["widths"].get(ch, glyphs["fallback"]) for ch in text)
        return 44 * scale * (units / glyphs["unitsPerEm"] + .01 * len(text) + .22)

    w = 56 * scale + max((sum(map(word_width, line)) for line in cue["lines"]), default=0)
    h = (18 + len(cue["lines"]) * 44 * 1.16) * scale
    angle = math.radians(1.4)
    dx = (w * math.cos(angle) + h * math.sin(angle)) / 2
    dy = (w * math.sin(angle) + h * math.cos(angle)) / 2
    x, y = ep.frame_w / 2, ep.frame_h - captions.get("bottom", 16 * scale) - h / 2
    return x - dx, y - dy, x + dx, y + dy


def inspect_geometry(ep, result):
    from .rules import runs

    glyphs = json.loads((STAGE / "src/caption-glyphs.json").read_text())
    frames = ep.times[:-1]
    active = np.zeros(ep.n_frames, dtype=bool)
    screen = np.zeros((ep.n_frames, 4))
    for cue in ep.words["sentences"]:
        start, end = frames.searchsorted([cue["start"], cue["end"]])
        screen[start:end] = tape_bounds(ep, cue, glyphs)
        active[start:end] = True
    if ep.front_start is not None:
        active &= frames < ep.front_start
        result.notes.append(f"{ep.front_start:g} 秒起豁免片尾前景后的全景")
    cx, cy, zoom = ep.camera[:-1].T
    left, top, right, bottom = screen.T
    left, right = cx + (left - ep.frame_w/2)/zoom, cx + (right - ep.frame_w/2)/zoom
    top, bottom = cy + (top - ep.frame_h/2)/zoom, cy + (bottom - ep.frame_h/2)/zoom
    area = (right-left) * (bottom-top)
    unknown = set()

    def value(v):
        if not isinstance(v, dict):
            return v
        if set(v) == {"keys"}:
            keys = v["keys"]
            times = np.array([key["t"] for key in keys])
            values = np.array([key["v"] for key in keys])
            if len(keys) == 1:
                return values[0]
            end = np.clip(times.searchsorted(frames), 1, len(keys) - 1)
            progress = np.clip((frames - times[end-1]) / (times[end] - times[end-1]), 0, 1)
            cubic = np.array([key.get("ease") == "cubic" for key in keys])[end]
            eased = np.where(progress < .5, 4 * progress**3, 1 - 4 * (1-progress)**3)
            return values[end-1] + (values[end] - values[end-1]) * np.where(cubic, eased, progress)
        return np.array([eval_track(v, t) for t in frames])

    def walk(el, label, ox, oy, visible):
        show = el.get("show")
        if show is not None:
            shown = np.zeros_like(active)
            for win in show:
                shown |= (frames >= win.get("from", 0)) & (frames < win.get("to", math.inf))
            visible = visible & shown
        for key in ("opacity", "wipe", "scale"):
            if key in el:
                visible = visible & (value(el[key]) > 0)
        if not np.any(visible):
            return
        style = el.get("style", {})
        if (any(k in el for k in ("right", "bottom"))
                or set(style) - {"objectFit", "textAlign", "transformOrigin", "display"}
                or style.get("display") == "flex"
                or any(isinstance(el.get(k), str) for k in ("x", "y"))):
            unknown.add(label)
            return
        x = ox + value(el.get("x", 0)) + value(el.get("translateX", 0))
        y = oy + value(el.get("y", 0)) + value(el.get("translateY", 0))
        w, h = el.get("width"), el.get("height")
        if isinstance(w, (float, int)) and isinstance(h, (float, int)):
            # 制作数据的卡片以顶层元素外框登记。绕 CSS 原点旋转后取包围矩形。
            try:
                parts = style.get("transformOrigin", "50% 50%").split()
                px, py = [float(part[:-1]) * size / 100 if part.endswith("%")
                          else float(part.removesuffix("px")) for part, size in zip(parts, (w, h))]
            except ValueError:
                unknown.add(label)
                return
            scale = value(el.get("scale", 1))
            angle = np.radians(value(el.get("rotate", 0)))
            cos, sin = np.cos(angle) * scale, np.sin(angle) * scale
            shown_w = w * np.clip(value(el.get("wipe", 1)), 0, 1)
            dx, dy = shown_w / 2 - px, h / 2 - py
            mid_x = x + px + dx * cos - dy * sin
            mid_y = y + py + dx * sin + dy * cos
            half_w = (shown_w * abs(cos) + h * abs(sin)) / 2
            half_h = (shown_w * abs(sin) + h * abs(cos)) / 2
            width = np.maximum(0, np.minimum(right, mid_x + half_w) - np.maximum(left, mid_x - half_w))
            height = np.maximum(0, np.minimum(bottom, mid_y + half_h) - np.maximum(top, mid_y - half_h))
            overlap = width * height
            for run in runs(np.flatnonzero(visible & (overlap > area * MIN_SHARE)).tolist()):
                if len(run) >= MIN_FRAMES:
                    share = np.max(overlap[run] / area[run])
                    result.fail(run[0]/FPS, (run[-1]+1)/FPS,
                                f"{label} 外框占字幕胶带最多 {share:.1%}，第 {run[0]}–{run[-1]} 帧（广角、掠过按段复核）")
            return
        if el["type"] != "group" or "background" in el or not el.get("children"):
            unknown.add(label)
        if "scale" in el or "rotate" in el:
            unknown.add(label)
            return
        for i, child in enumerate(el.get("children", [])):
            walk(child, f"{label}/{child.get('id', i)}", x, y, visible)

    for station in ep.layout["stations"]:
        for i, el in enumerate(station["elements"]):
            walk(el, f"{station['id']}/{el.get('id', i)}", station["region"]["x"], station["region"]["y"], active)
    result.geometry_checked = True
    result.notes.append(f"数据几何预检覆盖 {int(active.sum())} 个字幕帧，按单个元素外框估算")
    if unknown:
        result.notes.append(f"{len(unknown)} 个元素需视频复核（尺寸或 CSS 变换）：{'、'.join(sorted(unknown)[:8])}")
        if result.status == "pass":
            result.status = "manual"
