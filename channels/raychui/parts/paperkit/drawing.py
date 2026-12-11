"""频道手帐贴图，坐标用显示像素，Pic.out() 输出双倍尺寸。"""
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .media import root

K = 2  # 存图倍数（显示 1 像素 = 成图 2 像素）
SS = 2  # 再超采样
D = K * SS
INK = (38, 35, 31, 255)  # #26231F
MUTED = (107, 100, 92, 255)  # #6B645C
CARD = (255, 253, 248, 255)
DIMTXT = (154, 147, 138, 255)  # #9A938A
CLEAR = (0, 0, 0, 0)
TRAFFIC = (((255, 95, 86, 255), (224, 68, 62, 255)), ((255, 189, 46, 255), (222, 161, 35, 255)), ((39, 201, 63, 255), (26, 171, 41, 255)))
SH_PAD, SH_OFF, SH_BLUR, SH_ALPHA = 24, (6, 10), 7, 0.42
TERM = (43, 39, 36, 255)  # #2B2724 终端、信息屏、请求窗口深底
TBAR = (58, 53, 49, 255)  # #3A3531


def F(name, size):
    files = {"inter4": "Inter-400.ttf", "inter5": "Inter-500.ttf", "inter7": "Inter-700.ttf", "mono": "SpecialElite-Regular.ttf",
             "marker": "PermanentMarker-Regular.ttf", "hand": "Kalam-Bold.ttf", "cav": "Caveat-Bold.ttf"}
    return ImageFont.truetype(str(root() / "reference/v11/assets/fonts" / files[name]), int(round(size * D)))


def dense(pts, step=3.0):
    out = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / step))
        out += [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n) for i in range(n)]
    out.append(pts[-1])
    return out


def wobble(pts, rnd, amp=0.8, step=5.0):
    p = dense(pts, step)
    raw = [(rnd.uniform(-amp, amp), rnd.uniform(-amp, amp)) for _ in p]
    sm = []
    for i in range(len(p)):
        a, b, c = raw[max(0, i - 1)], raw[i], raw[min(len(p) - 1, i + 1)]
        sm.append(((a[0] + b[0] + c[0]) / 3, (a[1] + b[1] + c[1]) / 3))
    return [(x + dx, y + dy) for (x, y), (dx, dy) in zip(p, sm)]


def bez(p0, p1, p2, p3, n=28):
    out = []
    for i in range(n + 1):
        t = i / n
        a, b, c, d = (1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t * t, t ** 3
        out.append((a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0], a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]))
    return out


def arc(cx, cy, r, a0, a1, n=48, ry=None):
    ry = r if ry is None else ry
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n)))
            for i in range(n + 1)]


def rrect_pts(x0, y0, x1, y1, r, n=8):
    pts = []
    for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        pts += arc(cx, cy, r, a0, a0 + 90, n)
    return pts + [pts[0]]


def noise(w, h, seed):
    return Image.frombytes("L", (w, h), random.Random(seed).randbytes(w * h))


class Pic:
    def __init__(self, w, h, bp=False, seed=1):
        self.w, self.h, self.bp = w, h, bp
        self.im = Image.new("RGBA", (math.ceil(w * D), math.ceil(h * D)), CLEAR)
        self.rnd = random.Random(seed)
        self.seed = seed

    def layer(self):
        return Image.new("RGBA", self.im.size, CLEAR)

    def part(self, on):
        """分层出图用：on 为假时这一笔画到草稿上（随机数照样消耗，叠齐后和整张一致）。"""
        pic = self

        class _C:
            def __enter__(self):
                if not on:
                    self.keep = pic.im
                    pic.im = Image.new("RGBA", pic.im.size, CLEAR)

            def __exit__(self, *a):
                if not on:
                    pic.im = self.keep
        return _C()

    @staticmethod
    def P(pts):
        return [(x * D, y * D) for x, y in pts]

    # 填色（带颗粒），bp 时不填
    def fill(self, pts, color, grain=14, fibers=False):
        if self.bp or color is None:
            return
        L = self.layer()
        ImageDraw.Draw(L).polygon(self.P(pts), fill=color)
        if grain:
            self._grain(L, grain, fibers)
        self.im.alpha_composite(L)

    def _grain(self, L, amp, fibers=False):
        w, h = L.size
        self.seed += 1
        n = noise(w, h, self.seed).filter(ImageFilter.GaussianBlur(0.9 * SS))
        n = Image.eval(n, lambda v: max(0, min(255, (v - 128) * 3 + 128)))
        low = noise(w // 40 + 2, h // 40 + 2, self.seed + 7).resize((w, h), Image.BICUBIC)
        arr = np.asarray(L).astype(np.int16)
        g = (np.asarray(n).astype(np.int16) - 128) * amp // 128 + (np.asarray(low).astype(np.int16) - 128) * amp // 300
        if fibers:
            fib = np.zeros((h, w), np.int16)
            r = random.Random(self.seed)
            img = Image.new("L", (w, h), 0)
            dd = ImageDraw.Draw(img)
            for _ in range(int(w * h / 9000)):
                x, y = r.uniform(0, w), r.uniform(0, h)
                a = r.uniform(0, math.pi)
                ln = r.uniform(6, 22) * SS
                dd.line([x, y, x + ln * math.cos(a), y + ln * math.sin(a)], fill=r.randint(40, 90), width=1)
            fib = np.asarray(img).astype(np.int16) // 4
            g = g - fib
        mask = arr[..., 3] > 0
        for c in range(3):
            ch = arr[..., c]
            ch[mask] = np.clip(ch[mask] + g[mask], 0, 255)
        L.paste(Image.fromarray(arr.astype(np.uint8), "RGBA"))

    # 墨线：手抖、圆头；bp 时画铅笔虚线
    def ink(self, pts, w=6.0, color=INK, closed=False, amp=None, dash=None):
        pts = list(pts) + ([pts[0]] if closed else [])
        if self.bp:
            self._dash(pts, 2.5, MUTED, (10, 9))
            return
        amp = amp if amp is not None else min(1.4, 0.35 + w * 0.12)
        p = wobble(pts, self.rnd, amp)
        if closed:
            p[-1] = p[0]
        L = self.layer() if color[3] < 255 else None
        d = ImageDraw.Draw(L or self.im)
        if dash:
            self._dash(p, w, color, dash, d)
        else:
            d.line(self.P(p), fill=color, width=max(1, round(w * D)), joint="curve")
            r = w * D / 2
            for x, y in (p[0], p[-1]):
                d.ellipse([x * D - r, y * D - r, x * D + r, y * D + r], fill=color)
        if L:
            self.im.alpha_composite(L)

    def _dash(self, pts, w, color, pat, d=None):
        d = d or ImageDraw.Draw(self.im)
        p = dense(pts, 1.0)
        on, off = pat
        acc, seg = 0.0, []
        for a, b in zip(p, p[1:]):
            if acc % (on + off) < on:
                seg.append(a)
            elif seg:
                seg.append(a)
                if len(seg) > 1:
                    d.line(self.P(seg), fill=color, width=max(1, round(w * D)), joint="curve")
                seg = []
            acc += math.hypot(b[0] - a[0], b[1] - a[1])
        if len(seg) > 1:
            d.line(self.P(seg), fill=color, width=max(1, round(w * D)), joint="curve")

    def shape(self, pts, fill=None, w=6.0, grain=14, fibers=False, color=INK):
        self.fill(pts, fill, grain, fibers)
        self.ink(pts, w, color, closed=True)

    def circle(self, cx, cy, r, fill=None, w=6.0, color=INK, grain=10):
        pts = arc(cx, cy, r, 0, 360, max(24, int(r * 1.2)))
        self.fill(pts, fill, grain)
        if w:
            self.ink(arc(cx, cy, r, -30, 345, max(24, int(r * 1.2))), w, color)

    def dot(self, cx, cy, r, color=INK):
        if self.bp:
            self._dash(arc(cx, cy, r, 0, 360, 24), 2.5, MUTED, (10, 9))
            return
        ImageDraw.Draw(self.im).ellipse([(cx - r) * D, (cy - r) * D, (cx + r) * D, (cy + r) * D], fill=color)

    def text(self, xy, s, f, color=INK, anchor="la", rotate=0.0):
        if self.bp:
            return
        if rotate:
            L = self.layer()
            ImageDraw.Draw(L).text((xy[0] * D, xy[1] * D), s, font=f, fill=color, anchor=anchor)
            L = L.rotate(-rotate, resample=Image.BICUBIC, center=(xy[0] * D, xy[1] * D))
            self.im.alpha_composite(L)
            return
        ImageDraw.Draw(self.im).text((xy[0] * D, xy[1] * D), s, font=f, fill=color, anchor=anchor)

    def rect(self, x0, y0, x1, y1, fill, r=0):
        if self.bp:
            return
        ImageDraw.Draw(self.im).rounded_rectangle([x0 * D, y0 * D, x1 * D, y1 * D], radius=r * D, fill=fill)

    def out(self):
        return self.im.resize((round(self.w * K), round(self.h * K)), Image.LANCZOS)


def cut_edge(w, h, seed, amp=1.0, step=40, jag=None):
    """纸片外形：剪得不太直的四边（jag：撕口幅度）。"""
    r = random.Random(seed)
    a = jag if jag is not None else amp
    st = step if jag is None else 8
    pts = []
    for x in np.arange(0, w + 0.01, st):
        pts.append((x, max(0, r.uniform(-a, a) + a * 0.5)))
    for y in np.arange(0, h + 0.01, st):
        pts.append((w - max(0, r.uniform(-a, a) + a * 0.5), y))
    for x in np.arange(w, -0.01, -st):
        pts.append((x, h - max(0, r.uniform(-a, a) + a * 0.5)))
    for y in np.arange(h, -0.01, -st):
        pts.append((max(0, r.uniform(-a, a) + a * 0.5), y))
    return pts


def paper_card(p, w, h, color=CARD, grain=10, amp=1.0):
    pts = cut_edge(w, h, p.seed, amp=amp, step=40)
    p.fill(pts, color, grain=grain)
    return pts


def illus(pic, x, y, dark=False, size=15):
    pic.text((x, y), "Illustration", F("inter5", size), DIMTXT if dark else MUTED, anchor="rs")


def traffic(p, x0, y, r, gap):
    """窗口 / 终端 / 浏览器标题栏左上角的红黄绿三键：圆心 (x0 + i·gap, y)、半径 r。
    画完把手抖随机数退回原状态，后面各部件的笔触和改前一模一样。"""
    st = p.rnd.getstate()
    for i, (fill, rim) in enumerate(TRAFFIC):
        p.circle(x0 + i * gap, y, r, fill, max(1.0, r * .22), rim, grain=0)
    p.rnd.setstate(st)


def term_screen(w, h, title, seed=1):
    """深色终端 / 请求窗口：深底 #2B2724、标题栏 #3A3531、三个点、标题、右下 Illustration。"""
    p = Pic(w, h, seed=seed)
    p.fill(rrect_pts(0, 0, w, h, 12, 4), TERM, grain=6)
    p.rect(2, 2, w - 2, 44, TBAR, 10)
    p.rect(2, 24, w - 2, 44, TBAR, 0)
    p.ink([(0, 44), (w, 44)], 1.5, (80, 74, 66, 255), amp=.2)
    traffic(p, 24, 22, 6, 22)
    p.text((96, 22), title, F("inter5", 18), DIMTXT, anchor="lm")
    illus(p, w - 18, h - 16, dark=True)
    return p


def shadow(pic: Pic, alpha=SH_ALPHA, blur=SH_BLUR, off=SH_OFF):
    fg = pic.out()
    p = SH_PAD * K
    W, H = fg.width + 2 * p, fg.height + 2 * p
    a = Image.new("L", (W, H), 0)
    a.paste(fg.split()[-1].point(lambda v: int(v * alpha)), (p + off[0] * K, p + off[1] * K))
    sh = Image.new("RGBA", (W, H), (40, 30, 20, 0))
    sh.putalpha(a.filter(ImageFilter.GaussianBlur(blur * K)))
    sh.alpha_composite(fg, (p, p))
    return sh
