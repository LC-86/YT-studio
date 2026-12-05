"""#13 v4 全景用的大号手绘图标：矢量线条（path 元素），任意缩放都清楚。笔触带轻微抖动，像马克笔徒手画。

每个图标返回一个 group 元素（x、y 为左上角，子元素坐标相对图标），宽高写在 group 上。
"""

import math
import random

INK = "#22324F"
CORAL = "#D9654B"
SAGE = "#8FA98B"
YELLOW = "#E9C46A"
NAVY = "#2B3A55"
CHALK = "#F3EFE2"
BOARD = "#34433A"
PAPER = "#FBF7EC"
SW = 18  # 主笔触宽（画布像素）；全景 0.14 倍下约 2.5 画面像素


class Pen:
    def __init__(self, seed):
        self.r = random.Random(seed)

    def j(self, v, amt=6):
        return v + self.r.uniform(-amt, amt)

    def line(self, pts, amt=5):
        """折线，每段中间加一个抖动点。"""
        out = []
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            out.append((self.j(x0, amt), self.j(y0, amt)))
            out.append((self.j((x0 + x1) / 2, amt), self.j((y0 + y1) / 2, amt)))
        out.append((self.j(pts[-1][0], amt), self.j(pts[-1][1], amt)))
        return "M " + " ".join(f"{x:.0f} {y:.0f}" for x, y in out)

    def rect(self, x, y, w, h, amt=5):
        return self.line([(x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y + 2)], amt)

    def ellipse(self, cx, cy, rx, ry, n=28, amt=4):
        pts = [(cx + rx * math.cos(2 * math.pi * i / n), cy + ry * math.sin(2 * math.pi * i / n)) for i in range(n + 1)]
        return "M " + " ".join(f"{self.j(x, amt):.0f} {self.j(y, amt):.0f}" for x, y in pts)

    def star(self, cx, cy, r, amt=2):
        pts = []
        for i in range(11):
            a = -math.pi / 2 + i * math.pi / 5
            rr = r if i % 2 == 0 else r * 0.45
            pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
        return "M " + " ".join(f"{self.j(x, amt):.0f} {self.j(y, amt):.0f}" for x, y in pts)


def stroke(d, color=INK, width=SW, fill=None):
    p = {"d": d, "stroke": color, "strokeWidth": width, "linecap": "round", "linejoin": "round"}
    if fill:
        p["fill"] = fill
    return p


def icon(id_, x, y, w, h, paths, texts=(), k=1.0):
    """k：整体缩放（viewBox 不变，元素框按 k 放大）。"""
    kids = [{"type": "path", "id": f"{id_}-ink", "x": 0, "y": 0, "width": round(w * k), "height": round(h * k), "viewBox": f"0 0 {w} {h}", "paths": paths}]
    for i, (t, tx, ty, size, color) in enumerate(texts):
        kids.append({"type": "text", "id": f"{id_}-t{i}", "text": t, "x": round(tx * k), "y": round(ty * k),
                     "font": {"family": "marker", "size": round(size * k), "color": color}, "style": {"whiteSpace": "nowrap"}})
    return {"type": "group", "id": id_, "x": x, "y": y, "width": round(w * k), "height": round(h * k), "children": kids}


def quarterly_report(id_, x, y, w=700, h=730, k=1.0, page_no=True):
    """季报第三页：纸页 + 折角 + 柱状图（最后一根掉下去）+ 珊瑚色下降箭头 + 页码 3（page_no=False 时不写页码）。"""
    p = Pen(31)
    paths = [
        stroke(p.line([(30, 20), (w - 150, 20), (w - 30, 140), (w - 30, h - 20), (30, h - 20), (30, 22)]), fill=PAPER),
        stroke(p.line([(w - 150, 20), (w - 150, 140), (w - 30, 140)])),
        stroke(p.line([(90, 110), (380, 110)]), width=14),
        stroke(p.line([(90, 170), (300, 170)]), color="#9AA3B5", width=12),
        stroke(p.rect(110, 430, 90, 210), fill="#C9D3E6"),
        stroke(p.rect(250, 330, 90, 310), fill="#C9D3E6"),
        stroke(p.rect(390, 480, 90, 160), fill="#F0B8A8"),
        stroke(p.line([(80, 650), (w - 80, 650)]), width=14),
        stroke(p.line([(300, 260), (450, 330), (520, 430)]), color=CORAL, width=20),
        stroke(p.line([(470, 420), (522, 436), (530, 380)]), color=CORAL, width=20),
    ]
    return icon(id_, x, y, w, h, paths, [("3", w - 120, h - 150, 110, CORAL)] if page_no else [], k=k)


def tab_folder(id_, x, y, w=740, h=520, k=1.0):
    """四个页签的文件夹（速度、高度、深度、广度），页签用 C 章那四种颜色。"""
    p = Pen(7)
    paths = [stroke(p.rect(20, 120, w - 40, h - 140), fill="#E6C48F")]
    colors = [YELLOW, CORAL, SAGE, NAVY]
    tw = (w - 80) / 4
    for i, c in enumerate(colors):
        tx = 40 + i * tw
        ty = 30 + (i % 2) * 22
        paths.append(stroke(p.rect(tx + 6, ty, tw - 18, 110), fill=c))
    paths.append(stroke(p.rect(20, 180, w - 40, h - 200), fill="#F1D6A6"))
    paths.append(stroke(p.line([(90, 290), (w - 160, 290)]), color="#9C7A45", width=12))
    paths.append(stroke(p.line([(90, 360), (w - 260, 360)]), color="#9C7A45", width=12))
    return icon(id_, x, y, w, h, paths, k=k)


def stairs(id_, x, y, w=820, h=470, k=1.0):
    """一级一级往上的台阶，顶上一面小旗。"""
    p = Pen(13)
    n = 4
    sw, sh = (w - 120) / n, (h - 130) / n
    pts = [(20, h - 20)]
    for i in range(n):
        x0 = 20 + i * sw
        y0 = h - 20 - (i + 1) * sh
        pts += [(x0, y0), (x0 + sw, y0)]
    pts += [(20 + n * sw, h - 20), (20, h - 20)]
    top = (20 + (n - 0.5) * sw, h - 20 - n * sh)
    paths = [
        stroke(p.line(pts), fill="#E7E1D3"),
        stroke(p.line([top, (top[0], top[1] - 110)]), width=14),
        stroke(p.line([(top[0], top[1] - 110), (top[0] + 90, top[1] - 85), (top[0], top[1] - 60)]), color=CORAL, width=14, fill=CORAL),
    ]
    return icon(id_, x, y, w, h, paths, k=k)


def browser(id_, x, y, w=900, h=540, k=1.0):
    """网站首页：浏览器窗口、标题条、按钮。"""
    p = Pen(21)
    paths = [
        stroke(p.rect(20, 20, w - 40, h - 40), fill=PAPER),
        stroke(p.line([(20, 100), (w - 20, 100)])),
        stroke(p.ellipse(70, 60, 14, 14), color=CORAL, width=12, fill=CORAL),
        stroke(p.ellipse(115, 60, 14, 14), color=YELLOW, width=12, fill=YELLOW),
        stroke(p.ellipse(160, 60, 14, 14), color=SAGE, width=12, fill=SAGE),
        stroke(p.line([(110, 190), (w - 200, 190)]), width=30),
        stroke(p.line([(110, 260), (w - 320, 260)]), color="#9AA3B5", width=14),
        stroke(p.rect(110, 330, 230, 90), fill=CORAL),
        stroke(p.rect(w - 330, 300, 210, 160), color="#9AA3B5", width=12),
    ]
    return icon(id_, x, y, w, h, paths, k=k)


def stopwatch(id_, x, y, w=520, h=600, k=1.0):
    p = Pen(17)
    cx, cy, r = w / 2, h / 2 + 50, min(w, h) / 2 - 60
    paths = [
        stroke(p.ellipse(cx, cy, r, r), fill=PAPER),
        stroke(p.rect(cx - 45, cy - r - 80, 90, 60), fill="#C9D3E6"),
        stroke(p.line([(cx, cy), (cx + r * 0.55, cy - r * 0.55)]), color=CORAL, width=20),
        stroke(p.ellipse(cx, cy, 16, 16), width=12, fill=INK),
    ]
    for i in range(12):
        a = 2 * math.pi * i / 12
        paths.append(stroke(p.line([(cx + r * 0.8 * math.cos(a), cy + r * 0.8 * math.sin(a)),
                                     (cx + r * 0.92 * math.cos(a), cy + r * 0.92 * math.sin(a))], amt=1), width=10))
    return icon(id_, x, y, w, h, paths, k=k)


def blackboard_track(id_, x, y, w=1700, h=560, k=1.0):
    """黑板（两道题）+ 跑道。"""
    p = Pen(41)
    bw = 900
    paths = [
        stroke(p.rect(20, 20, bw, h - 40), color="#6B4E2E", width=26, fill=BOARD),
        stroke(p.line([(90, 130), (500, 130)]), color=CHALK, width=12),
        stroke(p.line([(90, 200), (420, 200), (470, 170)]), color=CHALK, width=12),
        stroke(p.line([(90, 330), (560, 330)]), color=CHALK, width=12),
        stroke(p.line([(90, 400), (360, 400)]), color=CHALK, width=12),
        stroke(p.line([(620, 160), (700, 240), (820, 120)]), color=YELLOW, width=14),
        stroke(p.ellipse(bw + 400, h / 2, 330, 170), color=CORAL, width=40),
        stroke(p.ellipse(bw + 400, h / 2, 250, 105), color=PAPER, width=10),
        stroke(p.ellipse(bw + 400, h / 2, 180, 60), color=SAGE, width=24, fill="#BFD3B7"),
    ]
    return icon(id_, x, y, w, h, paths, k=k)


def chalkboard(id_, x, y, w=940, h=560, k=1.0):
    """一块小黑板：木框、两道粉笔题（只有线，不写字）。"""
    p = Pen(43)
    paths = [
        stroke(p.rect(20, 20, w - 40, h - 40), color="#6B4E2E", width=26, fill=BOARD),
        stroke(p.line([(90, 130), (520, 130)]), color=CHALK, width=12),
        stroke(p.line([(90, 200), (430, 200), (480, 170)]), color=CHALK, width=12),
        stroke(p.line([(90, 330), (580, 330)]), color=CHALK, width=12),
        stroke(p.line([(90, 400), (370, 400)]), color=CHALK, width=12),
        stroke(p.line([(w - 200, h - 70), (w - 90, h - 70)]), color=CHALK, width=16),  # 板槽上一截粉笔
    ]
    return icon(id_, x, y, w, h, paths, k=k)


def starfield(id_, x, y, w=900, h=560, k=1.0):
    """星空：深蓝底、星星、一条周期变暗的光变曲线。"""
    p = Pen(53)
    paths = [stroke(p.rect(20, 20, w - 40, h - 40), color=NAVY, width=14, fill="#1F2A44")]
    rnd = random.Random(5)
    for _ in range(max(13, round(13 * w / 900))):
        sx, sy, sr = rnd.uniform(70, w - 70), rnd.uniform(70, h * 0.55), rnd.uniform(14, 30)
        paths.append(stroke(p.star(sx, sy, sr), color=CHALK, width=6, fill=CHALK))
    curve = []
    n = max(40, round(40 * w / 900))
    period = 900 / max(1.0, w)  # 每 900 宽两次变暗
    for i in range(n + 1):
        u = i / n
        cx_ = 60 + u * (w - 120)
        ph = (u / period) % 1
        dip = 70 if (0.28 < ph < 0.36 or 0.68 < ph < 0.76) else 0
        curve.append((cx_, h * 0.72 + dip))
    paths.append(stroke(p.line(curve, amt=3), color=YELLOW, width=14))
    return icon(id_, x, y, w, h, paths, k=k)
