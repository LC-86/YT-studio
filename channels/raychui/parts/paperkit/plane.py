"""纸飞机道具（01-page-three #13，全片只用一次）：方格纸折的纸飞机，小炸站在里面飞。

分两层出图，大小相同、叠在一起就是整架飞机：
  back.png   远侧机翼（翘起的内侧面），画在小炸身后
  front.png  机身侧板和近侧机翼，画在小炸身前（挡住他的小腿，他的手扶在折痕上）
画布底座把两层都挂在小炸的脚底点上（route.json zig.source.items 的 anchor: "feet"，back 另写 behind: true），
所以它随小炸走、按朝向翻面，可以整体按 holds[].rotate 俯仰。

几何用小炸引擎的单位（canvas/kids.py：小炸身高约 207，脚底在原点，x 朝机头，y 向上），与动作库里
plane_takeoff / plane_fly / plane_land 的姿势对齐：前层的上沿是两翼与机身的折痕，在他身前 x≈28 处高约 34
（zigkit/plane_poses.py 的 GRIP，他的手扶在这里），机身下沿在脚底附近。手绘笔触照引擎：线条按 7 单位一段加正弦抖动、一实一虚两笔，墨色同小炸。
纸面是奶油色方格纸，格子每 15 单位一格（小炸显示高 500 时约 24 画布像素，同画布纸张的方格），格线随各片纸面的方向。
"""
from __future__ import annotations

import math
import random

import numpy as np
from PIL import Image, ImageDraw

INK = (34, 30, 27)
PAPER = (255, 253, 248)
GRID = (178, 196, 210)

# 引擎单位，脚底在原点、y 向上、机头朝 +x
NOSE = (148.0, 26.0)
ROOT = (-138.0, 46.0)  # 两翼与机身的折痕在机尾的一端
FAR_TIP = (-160.0, 94.0)  # 远侧机翼的翼尖（翘起）
NEAR_TIP = (-172.0, 20.0)  # 近侧机翼的翼尖（朝观众略向下，露出整片翼面）
KEEL = (-124.0, -14.0)  # 机身下沿在机尾的一端
BOX = (-178.0, -22.0, 158.0, 108.0)  # 出图范围 x0, y0, x1, y1
GRID_STEP = 15.0
SC = 2.8  # 动作库精灵：1 引擎单位 = 2.8 精灵像素（zigkit/draw.py）
SPRITE_H = 874


def _wob(pts, seed, amp=1.2, closed=False):
    """引擎 Painter.wob 的做法：每 7 单位一段，叠两个正弦抖动。"""
    if closed:
        pts = pts + [pts[0]]
    out = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / 7.0))
        out += [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n) for i in range(n)]
    out.append(pts[-1])
    r = random.Random(seed * 7919)
    p1, p2 = r.random() * 6.28, r.random() * 6.28
    return [(x + amp * math.sin(i * .31 + p1) + amp * .5 * math.sin(i * .83 + p2),
             y + amp * math.cos(i * .27 + p2) + amp * .5 * math.sin(i * .71 + p1)) for i, (x, y) in enumerate(out)]


class _Sheet:
    def __init__(self, width: int, ss: int = 3):
        x0, y0, x1, y1 = BOX
        self.k = width / (x1 - x0)  # 出图像素 / 引擎单位
        self.ss = ss
        self.size = (width, round((y1 - y0) * self.k))
        self.im = Image.new("RGBA", (self.size[0] * ss, self.size[1] * ss), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)

    def px(self, p):
        x0, _, _, y1 = BOX
        return ((p[0] - x0) * self.k * self.ss, (y1 - p[1]) * self.k * self.ss)

    def panel(self, pts, shade: float, grid_dir, seed: int):
        """一片纸：奶油色（乘 shade）铺底，方格线沿 grid_dir 方向，裁在这片纸里。"""
        poly = [self.px(p) for p in _wob(list(pts), seed, amp=.8, closed=True)]
        mask = Image.new("L", self.im.size, 0)
        ImageDraw.Draw(mask).polygon(poly, fill=255)
        fill = tuple(round(c * shade) for c in PAPER) + (255,)
        layer = Image.new("RGBA", self.im.size, fill)
        g = ImageDraw.Draw(layer)
        ux, uy = grid_dir
        n = math.hypot(ux, uy)
        ux, uy = ux / n, uy / n
        vx, vy = -uy, ux
        span = 400.0
        gw = max(1, round(.55 * self.k * self.ss))
        col = tuple(round(c * shade) for c in GRID) + (255,)
        for i in range(-30, 31):
            o = i * GRID_STEP
            for (ax, ay), (bx, by) in (
                ((ux * -span + vx * o, uy * -span + vy * o), (ux * span + vx * o, uy * span + vy * o)),
                ((vx * -span + ux * o, vy * -span + uy * o), (vx * span + ux * o, vy * span + uy * o)),
            ):
                g.line([self.px((ax, ay)), self.px((bx, by))], fill=col, width=gw)
        self.im.paste(layer, (0, 0), mask)

    def line(self, pts, w: float, seed: int, closed=False, color=INK, amp=1.2):
        """引擎 sk()：一笔实线、一笔细而松的虚线。w 是引擎单位的线宽（已按小炸的笔重）。"""
        for width, s, a in ((w, seed, amp), (max(.45, w * .3), seed + 777, amp * 1.5)):
            p = [self.px(q) for q in _wob(list(pts), s, a, closed)]
            ww = max(1, round(width * self.k * self.ss))
            self.d.line(p, fill=INK + (255,) if color == INK else color + (255,), width=ww, joint="curve")
            r = ww / 2
            for x, y in (p[0], p[-1]):
                self.d.ellipse([x - r, y - r, x + r, y + r], fill=color + (255,))

    def done(self) -> Image.Image:
        return self.im.resize(self.size, Image.LANCZOS)


def _dir(a, b):
    return (b[0] - a[0], b[1] - a[1])


def paper_plane(width: int = 1400, seed: int = 13) -> tuple[Image.Image, Image.Image, dict]:
    """(front, back, meta)。meta：出图大小、脚底点在图里的位置（像素）、每引擎单位多少像素。"""
    pen = 3.0  # 小炸的实线约 6 × 0.5（canvas/kids.py 的笔重）
    back = _Sheet(width)
    back.panel([NOSE, FAR_TIP, ROOT], .9, _dir(ROOT, NOSE), seed)  # 远侧机翼的内侧面，背光略暗
    back.line([ROOT, FAR_TIP, NOSE], pen, seed + 1)
    back.line([ROOT, NOSE], pen * .7, seed + 2)

    front = _Sheet(width)
    front.panel([NOSE, ROOT, KEEL], .95, _dir(KEEL, NOSE), seed + 3)  # 机身侧板
    front.panel([NOSE, NEAR_TIP, ROOT], 1.0, _dir(ROOT, NOSE), seed + 4)  # 近侧机翼
    # 近侧机翼上一道浅折痕（纸飞机第二折），交代是折出来的
    fold = (ROOT[0] + (NEAR_TIP[0] - ROOT[0]) * .45, ROOT[1] + (NEAR_TIP[1] - ROOT[1]) * .45)
    front.line([fold, (NOSE[0] - 14, NOSE[1] - 1)], pen * .45, seed + 5, color=(120, 112, 104), amp=.8)
    front.line([KEEL, NOSE, NEAR_TIP, ROOT, KEEL], pen, seed + 6)
    front.line([ROOT, NOSE], pen * .8, seed + 7)  # 折痕

    fb, bb = front.done(), back.done()
    meta = dict(size=list(fb.size), feet=[round(-BOX[0] * front.k, 2), round(BOX[3] * front.k, 2)],
                pxPerUnit=round(front.k, 6))
    return fb, bb, meta


def item_params(meta: dict, zig_height: float) -> dict:
    """画布底座 zig.source.items 的写法（两层相同，back 另加 behind: true）：小炸显示高 zig_height 时纸飞机多宽、
    怎样挂在脚底点上，转动中心也在脚底点。"""
    canvas_per_unit = SC * zig_height / SPRITE_H
    w, h = meta["size"]
    width = w / meta["pxPerUnit"] * canvas_per_unit
    fx, fy = meta["feet"]
    s = width / w
    return dict(anchor="feet", dx=round(-fx * s, 2), dy=round(-fy * s, 2), width=round(width, 2),
                transformOrigin=f"{fx / w * 100:.3f}% {fy / h * 100:.3f}%")


def preview(front: Image.Image, back: Image.Image) -> Image.Image:
    out = Image.new("RGBA", front.size, PAPER + (255,))
    out.alpha_composite(back)
    out.alpha_composite(front)
    return out


def ink_ratio(im: Image.Image) -> float:
    a = np.array(im)
    return float(((a[..., 3] > 200) & (a[..., :3].max(axis=2) < 90)).mean())
