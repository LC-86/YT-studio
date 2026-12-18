"""窗口三灯、闭合空虚线框和首帧冷色块。不依赖 OCR、模型或 OpenCV。"""
from itertools import combinations
import re
from xml.etree import ElementTree

import numpy as np
from PIL import Image

from ..baseline import spans
from ..material import LIGHTS


def components(mask):
    """四连通域：按行合并连续段，只保留当前行仍接触的块。返回 xywh 和像素数。"""
    previous = []
    for y, row in enumerate(mask):
        current = []
        for start, end in spans(row):
            x, right = int(start), int(end)
            block = [x, y, right, right - x]
            joined = {id(b): b for l, r, b in previous if l < right and r > x}
            for left, top, end_x, count in joined.values():
                block = [min(left, block[0]), min(top, block[1]), max(end_x, block[2]), count + block[3]]
            if joined:
                for run in previous + current:
                    if id(run[2]) in joined:
                        run[2] = block
            current.append([x, right, block])
        active = {id(b) for _, _, b in current}
        for _, _, b in previous:
            if id(b) not in active:
                active.add(id(b))
                yield [b[0], b[1], b[2] - b[0], y - b[1]], b[3]
        previous = current
    for b in {id(b): b for _, _, b in previous}.values():
        yield [b[0], b[1], b[2] - b[0], len(mask) - b[1]], b[3]


def pixel_dots(image):
    # 多取半径的余量，最后用圆心判 ROI。灰底不能把灰点连成一整块。
    w, h = image.size
    a = np.asarray(image.crop((0, 0, round(.34*w), round(.3*h))).convert('RGBA'), dtype=np.int16)
    rgb, visible = a[:, :, :3], a[:, :, 3] >= 128
    masks = [(np.abs(rgb - color).max(axis=2) <= 26) for color in LIGHTS]
    peak = rgb.max(axis=2)
    gray = (peak - rgb.min(axis=2) < .15 * np.maximum(peak, 1)) & visible
    for tone in np.unique(peak[gray] // 24):
        masks.append(gray & (peak // 24 == tone))
    dots = []
    for mask in masks:
        if not mask.any():
            continue
        for box, count in components(mask & visible):
            x, y, width, height = box
            if min(width, height) >= 4 and .78 <= width / height <= 1.28 and .57 < count / (width * height) < .93:
                color = rgb[y + height // 2, x + width // 2].tolist()
                dots.append({'bbox': box, 'rgb': color})
    return dots


def lights(dots, width, height):
    candidates = []
    for dot in dots:
        x, y, w, h = dot['bbox']
        cx, cy = x + w / 2, y + h / 2
        if not (0 < cx <= width * .28 and 0 < cy <= height * .2 and w > 0 and .78 <= h / w <= 1.28):
            continue
        rgb = dot['rgb']
        match = next((i for i, c in enumerate(LIGHTS) if max(abs(a-b) for a, b in zip(rgb, c, strict=True)) <= 26), -1)
        if max(rgb) - min(rgb) < .15 * max(1, max(rgb)):
            match = 3
        candidates.append((cx, cy, w, match))
    error = 'RL1_MISSING_DOTS'
    for a, b, c in combinations(sorted(candidates), 3):
        size = a[2]
        if any(abs(d[1] - a[1]) > size * .32 or abs(d[2] - size) > size * .3 for d in (b, c)):
            continue
        if not all(.85 * size <= gap <= 3.5 * size for gap in (b[0]-a[0], c[0]-b[0])):
            continue
        order = [a[3], b[3], c[3]]
        if order == [3, 3, 3]:
            return 'RL1_GRAY_DOTS'
        if order == [0, 1, 2]:
            error = None
        elif sorted(order) == [0, 1, 2] and error:
            error = 'RL1_WRONG_ORDER'
    return error


def cool_boxes(image):
    small = image.convert('RGB')
    small.thumbnail((640, 360), Image.Resampling.NEAREST)
    hue, sat, _ = np.asarray(small.convert('HSV')).transpose(2, 0, 1)
    cool = (hue >= 120) & (hue <= 184) & (sat >= 14)
    rgb = np.asarray(small, dtype=np.int16)
    for (x, y, w, h), count in components(cool):
        if count < .12 * cool.size:
            continue
        patch = rgb[y:y+h, x:x+w]
        # 墨迹/镂空和显著偏离主体色的内容合计不到 6%。
        ink = (np.abs(patch - np.median(patch, axis=(0, 1))).max(axis=2) > 22).mean()
        if ink < .06:
            yield [round(v * scale) for v, scale in zip((x, y, w, h), (image.width/small.width, image.height/small.height)*2)]


def _dashed_lines(mask):
    # 一条边至少三划，间隔/线长近似周期；不会把整条实线或散落的字形当成边。
    for y in np.flatnonzero(np.count_nonzero(np.diff(mask, axis=1), axis=1) >= 5):
        runs = spans(mask[y])
        for i in range(len(runs) - 2):
            a, b = runs[i]
            step = runs[i+1][0] - a
            j = i + 1
            while j < len(runs) and abs(runs[j][0]-runs[j-1][0]-step) <= max(2, .3*step) and abs(runs[j][1]-runs[j][0]-(b-a)) <= max(2, .4*(b-a)):
                j += 1
            if j >= i + 3 and runs[j-1][1] - a >= 36:
                yield int(y), int(a), int(runs[j-1][1]), int(step)
                break


def dashed_boxes(image):
    # 局部对比找细线；必须上下、左右都闭合且内区无内容。
    view = image.convert('RGBA')
    view.thumbnail((1280, 1080))
    scale = image.width / view.width
    bg = Image.new('RGBA', view.size, 'white')
    bg.alpha_composite(view)
    a = np.asarray(bg.convert('L'), dtype=np.int16)
    edges = []
    for axis in (0, 1):
        diff = a - np.roll(a, 5, axis=axis)
        mask = (np.abs(diff) > 22) & (np.abs(np.roll(diff, -5, axis=axis)) > 22)
        edges.append(list(_dashed_lines(mask if axis == 0 else mask.T)))
    horizontal, vertical = edges
    for (y, x, right, step), (bottom, l, r, _) in combinations(horizontal, 2):
        if (bottom-y)*scale <= 48 or (right-x)*scale <= 48 or max(abs(l-x), abs(r-right)) > step:
            continue
        sides = [u for u, top, end, pitch in vertical if max(abs(top-y), abs(end-bottom)) <= pitch + 3]
        if not all(any(abs(u-v) <= step+3 for u in sides) for v in (x, right)):
            continue
        inner = a[y+6:bottom-6, x+6:right-6]
        if inner.size and np.ptp(inner) < 20:
            yield [round(v * scale) for v in (x, y, right-x, bottom-y)]
            return


def dashed_svg(file):
    root = ElementTree.parse(file).getroot()
    def number(el, key):
        return float(el.get(key, '0').removesuffix('px'))
    def tag(el):
        return el.tag.split('}')[-1]
    content = [(number(el, 'x'), number(el, 'y')) for el in root.iter() if tag(el) in ('text', 'image')]
    for el in root.iter():
        dash = el.get('stroke-dasharray', '') or el.get('style', '').partition('stroke-dasharray:')[2].split(';')[0]
        if not re.search(r'[1-9]', dash):
            continue
        if tag(el) == 'rect':
            x, y, w, h = (number(el, key) for key in ('x', 'y', 'width', 'height'))
        elif tag(el) in ('polygon', 'path'):
            points = el.get('points') if tag(el) == 'polygon' else el.get('d', '')
            if tag(el) == 'path' and not re.fullmatch(r'\s*M[0-9., LHV+\-\s]+[zZ]\s*', points):
                continue
            values = [float(n) for n in re.findall(r'[-+]?[\d.]+', points)]
            if len(values) in (5, 6) and re.search('[HV]', points):
                x, y, a, b = values[:4]
                w, h = abs(a-x), abs(b-y)
                x, y = min(x,a), min(y,b)
            elif len(values) in (8, 10):
                xs, ys = set(values[::2]), set(values[1::2])
                if len(xs) != 2 or len(ys) != 2:
                    continue
                x, y, w, h = min(xs), min(ys), max(xs)-min(xs), max(ys)-min(ys)
            else:
                continue
        else:
            continue
        if min(w, h) > 48 and not any(x <= a <= x+w and y <= b <= y+h for a, b in content):
            yield [x, y, w, h]
