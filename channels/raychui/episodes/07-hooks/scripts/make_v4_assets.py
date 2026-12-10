"""第 7 期 v4 样段素材（第 3 章机器、第 5 章请求窗口和安检口、两处上下文）。

    RAYCHUI_MEDIA_ROOT=… uv run --quiet --with pillow --with numpy python -I scripts/make_v4_assets.py

画法照第一期 v8 道具脚本（make12_assets / make13_*）：墨线 #26231F 手抖、先按 2 倍超采样画再缩、纸色
（卡纸 #FFFDF8、新闻纸 #EFE9D8、牛皮纸 #D3B68A、牛皮签 #F4E6D4）、颗粒、投影 (40,30,20) 42% 偏移 (6,10)；
独立物件用 `parts make edge --style diecut` 加米白贴纸边。成图按显示尺寸 ×2 存（1080P 镜头 1.2 倍下不糊）。

输出到 $RAYCHUI_MEDIA_ROOT/episodes/07-hooks/v4/{ctx,c3,c5}/，另写 v4/info.json：每张图的显示总尺寸 (w,h)
和物件本体在图里的位置 (wx,wy,cw,ch)（显示像素），以及要对位的坐标（等宽字行里的高亮位置、灯位等）。
最后打印 shasum 格式清单行（相对 RAYCHUI_MEDIA_ROOT），抄进期目录 media.sha256。
"""

import hashlib
import zlib
import json
import math
import os
import random
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

MEDIA = Path(os.environ["RAYCHUI_MEDIA_ROOT"])
FONTS = MEDIA / "reference/v11/assets/fonts"
OUT_REL = "episodes/07-hooks/v4"
OUT = MEDIA / OUT_REL
TMP = Path(os.environ.get("RAYCHUI_TMP", "/Volumes/MySSD/80-Runtime/tmp")) / "ep07-v4-assets"
PARTS = Path(__file__).resolve().parents[3] / "parts" / "parts"

K = 2  # 存图倍数（显示 1 像素 = 成图 2 像素）
SS = 2  # 再超采样
D = K * SS

INK = (38, 35, 31, 255)  # #26231F
MUTED = (107, 100, 92, 255)  # #6B645C
CARD = (255, 253, 248, 255)
NEWS = (239, 233, 216, 255)
KRAFT = (211, 182, 138, 255)
KTAG = (244, 230, 212, 255)
CORAL = (217, 119, 87, 255)
YEL = (255, 210, 63, 255)
DARK = (38, 35, 31, 255)
LIGHT = (243, 238, 226, 255)  # #F3EEE2 深底上的字
DIMTXT = (154, 147, 138, 255)  # #9A938A
GREYLINE = (138, 131, 120, 255)  # #8a8378
METAL = (231, 225, 211, 255)  # #E7E1D3
CLEAR = (0, 0, 0, 0)

INFO: dict = {}


def F(name, size):
    files = {"inter5": "Inter-500.ttf", "inter7": "Inter-700.ttf", "mono": "SpecialElite-Regular.ttf",
             "marker": "PermanentMarker-Regular.ttf", "hand": "Kalam-Bold.ttf", "cav": "Caveat-Bold.ttf"}
    return ImageFont.truetype(str(FONTS / files[name]), int(round(size * D)))


def tw(s, f):
    return f.getlength(s) / D


# ---------------------------------------------------------------- 线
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


# ---------------------------------------------------------------- 画板（显示坐标）
class Pic:
    def __init__(self, w, h, bp=False, seed=1):
        self.w, self.h, self.bp = w, h, bp
        self.im = Image.new("RGBA", (math.ceil(w * D), math.ceil(h * D)), CLEAR)
        self.rnd = random.Random(seed)
        self.seed = seed

    def layer(self):
        return Image.new("RGBA", self.im.size, CLEAR)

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


# ---------------------------------------------------------------- 存图
def rel(area, name):
    return f"{OUT_REL}/{area}/{name}.png"


def record(area, name, im: Image.Image, wx, wy, cw, ch, **extra):
    path = MEDIA / rel(area, name)
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path, optimize=True)
    INFO[name] = dict(src=rel(area, name), w=im.width / K, h=im.height / K, wx=wx, wy=wy, cw=cw, ch=ch, **extra)


def save_plain(area, name, pic: Pic, **extra):
    record(area, name, pic.out(), 0, 0, pic.w, pic.h, **extra)


SH_PAD, SH_OFF, SH_BLUR, SH_ALPHA = 24, (6, 10), 7, 0.42


def save_shadow(area, name, pic: Pic, alpha=SH_ALPHA, blur=SH_BLUR, off=SH_OFF, **extra):
    fg = pic.out()
    p = SH_PAD * K
    W, H = fg.width + 2 * p, fg.height + 2 * p
    a = Image.new("L", (W, H), 0)
    a.paste(fg.split()[-1].point(lambda v: int(v * alpha)), (p + off[0] * K, p + off[1] * K))
    sh = Image.new("RGBA", (W, H), (40, 30, 20, 0))
    sh.putalpha(a.filter(ImageFilter.GaussianBlur(blur * K)))
    sh.alpha_composite(fg, (p, p))
    record(area, name, sh, SH_PAD, SH_PAD, pic.w, pic.h, **extra)


def save_diecut(area, name, pic: Pic, **extra):
    TMP.mkdir(parents=True, exist_ok=True)
    raw = TMP / f"{name}-flat.png"
    fo = pic.out()  # 四周留 1 显示像素的透明边（diecut 要带透明的图）
    flat = Image.new("RGBA", (fo.width + 2 * K, fo.height + 2 * K), CLEAR)
    flat.alpha_composite(fo, (K, K))
    flat.save(raw)
    dst = MEDIA / rel(area, name)
    dst.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([str(PARTS), "make", "edge", "--style", "diecut", "--in", str(raw), "--height", str(pic.h + 2),
                    "--scale", str(K), "--out", str(dst)], check=True, capture_output=True)
    im = Image.open(dst)
    pad = (im.width / K - pic.w) / 2
    INFO[name] = dict(src=rel(area, name), w=im.width / K, h=im.height / K, wx=pad, wy=(im.height / K - pic.h) / 2,
                      cw=pic.w, ch=pic.h, **extra)


def both(area, name, build, w, h, mode="diecut", **extra):
    """上墨图 + 同尺寸蓝图（淡铅笔虚线）。蓝图放在上墨图本体的同一位置。"""
    ink = Pic(w, h, seed=zlib.crc32(name.encode()) % 997)
    build(ink)
    (save_diecut if mode == "diecut" else save_shadow)(area, name, ink, **extra)
    bp = Pic(w, h, bp=True, seed=zlib.crc32(name.encode()) % 997)
    build(bp)
    save_plain(area, name + "-bp", bp)


# ---------------------------------------------------------------- 等宽字、手写字的一行（字形不够的符号用墨线画）
SYM_W = {"x": 0.62, "v": 0.62, "box": 0.78, "->": 1.15}


def run_line(parts, size, color, family="mono", pad=4, h=None, sym_w=3.0):
    """parts：字符串或 ('x'|'v'|'box'|'->',) 符号。返回 Pic 和每段的 x 起点。"""
    f = F(family, size)
    widths = [tw(p, f) if isinstance(p, str) else SYM_W[p[0]] * size for p in parts]
    W = sum(widths) + 2 * pad
    H = h or size * 1.45
    pic = Pic(W, H, seed=int(size * 10) + len(parts))
    x = pad
    xs = []
    base = H * 0.5
    for p, wd in zip(parts, widths):
        xs.append(x)
        if isinstance(p, str):
            pic.text((x, base), p, f, color, anchor="lm")
        else:
            k, s = p[0], size
            cy = base
            if k == "x":
                pic.ink([(x + s * .08, cy - s * .3), (x + s * .46, cy + s * .26)], sym_w, color, amp=.3)
                pic.ink([(x + s * .44, cy - s * .32), (x + s * .1, cy + s * .28)], sym_w, color, amp=.3)
            elif k == "v":
                pic.ink([(x + s * .06, cy - s * .02), (x + s * .22, cy + s * .24), (x + s * .52, cy - s * .36)], sym_w, color, amp=.3)
            elif k == "box":
                pic.ink(rrect_pts(x + s * .08, cy - s * .3, x + s * .58, cy + s * .2, 1.5, 2), max(2, sym_w * .8), color, amp=.35)
            elif k == "->":
                pic.ink([(x + s * .12, cy), (x + s * .98, cy)], sym_w * .8, color, amp=.3)
                pic.ink([(x + s * .72, cy - s * .2), (x + s * .98, cy), (x + s * .72, cy + s * .2)], sym_w * .8, color, amp=.3)
        x += wd
    return pic, xs


def mono_line(area, name, s, size, color, family="mono", **extra):
    parts = []
    for tok in s.split("§"):
        if tok in SYM_W:
            parts.append((tok,))
        elif tok:
            parts.append(tok)
    pic, xs = run_line(parts, size, color, family, sym_w=max(2.2, size * .11))
    save_plain(area, name, pic, **extra)
    return pic, xs


def illus(pic, x, y, dark=False, size=15):
    pic.text((x, y), "Illustration", F("inter5", size), DIMTXT if dark else MUTED, anchor="rs")


# ---------------------------------------------------------------- 新闻纸条 / 牛皮签代码牌
def strip(area, name, word, fs, h, w=None, zig=None, seed=1):
    f = F("marker", fs)
    w = w or tw(word, f) + 46
    pic = Pic(w, h, seed=seed)
    pts = cut_edge(w, h, seed, jag=2.6)
    if zig:  # 剪刀锯齿边：一侧是锯齿，其余三边轻撕
        r = random.Random(seed)
        teeth = 7
        zz = [(10 if i % 2 else 0, h * i / (teeth * 2)) for i in range(teeth * 2 + 1)]
        top = [(x, r.uniform(0, 2.4)) for x in np.arange(12, w - 12, 8)]
        bot = [(x, h - r.uniform(0, 2.4)) for x in np.arange(w - 12, 12, -8)]
        rag = [(r.uniform(0, 2.4), y) for y in np.arange(h, 0, -8)]
        if zig == "right":
            pts = top + [(w - x, y) for x, y in zz] + bot + rag
        else:
            pts = top + [(w - r.uniform(0, 2.4), y) for y in np.arange(0, h, 8)] + bot + [(x, y) for x, y in zz[::-1]]
    pic.fill(pts, NEWS, grain=16, fibers=True)
    # 印刷底纹：几条很淡的横线（旧报纸栏线）
    L = pic.layer()
    d = ImageDraw.Draw(L)
    for i in range(3):
        y = (h * (0.2 + 0.3 * i)) * D
        d.line([(6 * D, y), ((w - 6) * D, y)], fill=(120, 110, 95, 22), width=D)
    pic.im.alpha_composite(L)
    pic.text(((w - (10 if zig == "right" else 0) + (10 if zig == "left" else 0)) / 2, h / 2 + fs * 0.05), word, f, INK, anchor="mm")
    save_shadow(area, name, pic)


def code_tag(area, name, s, fs=19, h=46, family="mono", w=None):
    """牛皮签代码牌：左边金属扣眼，一根挂绳从扣眼往左上方；图的上方留 40 给绳子。挂点 = (14, 0)。"""
    f = F(family, fs)
    w = w or tw(s, f) + 46
    top = 40
    pic = Pic(w + 4, h + top, seed=len(s) * 7 + fs)
    pts = [(p[0], p[1] + top) for p in cut_edge(w, h, len(s), amp=1.2, step=30)]
    pic.fill(pts, KTAG, grain=12, fibers=True)
    pic.ink([(x, y) for x, y in pts], 1.6, (120, 96, 60, 170), closed=False, amp=.4)
    # 扣眼
    pic.circle(16, top + h / 2, 7.5, (250, 246, 236, 255), 2.6, (138, 117, 80, 255), grain=0)
    pic.circle(16, top + h / 2, 3.2, (205, 192, 168, 255), 0, grain=0)
    # 绳子
    pic.ink(bez((16, top + h / 2 - 4), (12, top - 10), (20, 18), (14, 0)), 2.6, INK, amp=.5)
    pic.text((32, top + h / 2 + 1), s, f, INK, anchor="lm")
    save_shadow(area, name, pic, alpha=0.34, blur=5, off=(4, 7), hang=[14, 0], tag_top=top)


def ticket(area, name, s, w=92, h=42, fs=22, family="inter7", hole=True):
    pic = Pic(w, h, seed=len(s) * 13 + w)
    pts = cut_edge(w, h, len(s) * 3 + w, amp=1.0, step=23)
    pic.fill(pts, CARD, grain=10)
    pic.ink(pts, 1.3, (60, 52, 44, 110), amp=.35)
    if hole:
        pic.circle(12, h / 2, 4.6, (233, 226, 210, 255), 1.6, (185, 176, 160, 255), grain=0)
    f = F(family, fs)
    pic.text(((w + (10 if hole else 0)) / 2, h / 2 + 1), s, f, INK, anchor="mm")
    save_shadow(area, name, pic, alpha=0.36, blur=5, off=(4, 7))


# ================================================================ 上下文 A（C2 收尾）
def ctx_a():
    # 台阶块：牛皮纸，正面手写 MUST HAPPEN
    w, h = 520, 310
    p = Pic(w, h, seed=31)
    body = [(0, 0), (w, 0), (w, h), (0, h)]
    p.shape(body, KRAFT, 6, grain=18, fibers=True)
    p.ink([(30, 30), (w - 30, 30)], 2, (38, 35, 31, 90))
    for i, x in enumerate((60, 190, 330, 460)):  # 纸板压痕
        p.ink([(x, 52), (x + 6, h - 20)], 1.4, (120, 90, 50, 60), amp=.6)
    p.text((w / 2, 92), "MUST HAPPEN", F("marker", 34), INK, anchor="mm")
    save_shadow("ctx", "ctx-step3", p, alpha=.3)

    # 闹钟 + 铁钩
    def hook(p):
        p.circle(90, 90, 76, CARD, 7)
        for k in range(12):
            a = math.radians(k * 30)
            p.ink([(90 + 64 * math.cos(a), 90 + 64 * math.sin(a)), (90 + 70 * math.cos(a), 90 + 70 * math.sin(a))], 3 if k % 3 else 4.5)
        p.ink([(90, 90), (90, 40)], 7)
        p.ink([(90, 90), (124, 108)], 7)
        p.dot(90, 90, 6)
        p.ink([(190, 20), (190, 140)] + bez((190, 140), (190, 196), (110, 196), (110, 150))[1:], 18, amp=.6)
        p.ink([(190, 70), (190, 140)] + bez((190, 140), (190, 190), (115, 190), (115, 152))[1:], 7, (107, 100, 92, 255), amp=.4)
        p.ink([(178, 20), (202, 20)], 6)
    p = Pic(220, 210, seed=33)
    hook(p)
    save_diecut("ctx", "ctx-hook", p)
    strip("ctx", "ctx-hook-strip", "HOOK", 30, 56, seed=85)

    # settings.json 文件卡
    w, h = 500, 500
    p = Pic(w, h, seed=37)
    pts = cut_edge(w, h, 37, amp=1.0, step=40)
    p.fill(pts, CARD, grain=10)
    p.rect(0, 0, w, 46, DARK, 0)
    for i, c in enumerate(((120, 112, 100, 255),) * 3):
        p.dot(22 + i * 20, 23, 5.5, c)
    p.text((88, 24), ".claude/settings.json", F("inter5", 17), LIGHT, anchor="lm")
    lines = ['{', '  "hooks": {', '    "PostToolUse": [', '      {', '        "matcher": "Edit|Write",', '        "hooks": [',
             '          { "type": "command",', '            "command": "npm run lint" }', '        ]', '      }', '    ]', '  }', '}', '']
    fm = F("mono", 18.5)
    y0, lh = 66, 29.5
    for i, s in enumerate(lines):
        p.text((26, y0 + i * lh), s, fm, (52, 48, 42, 255), anchor="lt")
    def box(rows, span_first, span_last, n):
        r0, r1 = rows
        x0 = 26 + tw(lines[r0][: lines[r0].index(span_first)], fm) - 6
        x1 = max(26 + tw(lines[r][: lines[r].index(span_last) + len(span_last)], fm) for r in (r1,)) + 6
        ya, yb = y0 + r0 * lh - 5, y0 + (r1 + 1) * lh - 7
        p.ink(rrect_pts(x0, ya, x1, yb, 5, 3), 3.5, CORAL, amp=.6)
        p.circle(x1 + 14, ya + 2, 11, CORAL, 0, grain=0)
        p.text((x1 + 14, ya + 3), str(n), F("inter7", 14), CARD, anchor="mm")
    box((2, 2), '"PostToolUse"', '"PostToolUse"', 1)
    box((4, 4), '"matcher"', '"Edit|Write"', 2)
    box((6, 7), '{', '}', 3)
    illus(p, w - 16, h - 14)
    save_shadow("ctx", "ctx-settings", p)


# ================================================================ C3 机器
def c3():
    # 闹钟 240×660，表盘中心 (120, 200)
    def clock(p):
        cx, cy = 120, 200
        p.shape([(54, 640), (186, 640), (178, 618), (62, 618)], KRAFT, 5)  # 底座
        p.shape([(110, 318), (130, 318), (132, 618), (108, 618)], NEWS, 5)  # 立杆
        p.ink([(70, 318), (170, 318)], 6)
        for bx in (50, 190):  # 两只铃
            p.circle(bx, 92, 38, NEWS, 6)
            p.ink(arc(bx, 92, 26, 200, 300), 2.4, (38, 35, 31, 120))
        p.ink([(50, 92), (78, 120)], 5)
        p.ink([(190, 92), (162, 120)], 5)
        p.ink(bez((70, 54), (90, 22), (150, 22), (170, 54)), 6)  # 提手
        p.ink([(120, 72), (120, 96)], 6)
        p.dot(120, 64, 8)
        p.ink([(54, 292), (36, 326)], 7)  # 钟脚
        p.ink([(186, 292), (204, 326)], 7)
        p.circle(cx, cy, 104, CARD, 7)
        p.circle(cx, cy, 84, None, 2.5)
        for k in range(60):
            a = math.radians(k * 6)
            r0 = 74 if k % 5 else 68
            p.ink([(cx + r0 * math.cos(a), cy + r0 * math.sin(a)), (cx + 80 * math.cos(a), cy + 80 * math.sin(a))],
                  1.4 if k % 5 else 3.4, amp=.2)
        p.dot(cx, cy, 5)
    both("c3", "clock", clock, 240, 660)
    # 指针（单独一层，160×160，表盘中心在图中心）
    p = Pic(160, 160, seed=41)
    p.ink([(80, 80), (80, 22)], 6.5)  # 分针
    p.ink([(80, 80), (118, 102)], 7.5)  # 时针
    p.dot(80, 80, 8)
    p.dot(80, 80, 3.5, CORAL)
    save_plain("c3", "clock-hands", p)
    pic, _ = run_line(["PostToolUse"], 17, INK, "inter7", pad=2)
    save_plain("c3", "clock-label", pic)

    strip("c3", "sign-when", "WHEN?", 38, 68, seed=21)
    strip("c3", "sign-which", "WHICH?", 38, 68, seed=23)
    strip("c3", "sign-what", "WHAT?", 32, 62, seed=25)
    code_tag("c3", "tag-post", '"PostToolUse"')
    code_tag("c3", "tag-match", '"Edit|Write"')
    code_tag("c3", "tag-lint", '"npm run lint"', fs=18)

    # 料斗 + 漏斗 420×620（显示位置 (10890, 2140)；颈口 172–228 × 380–450）
    def funnel(p):
        p.ink([(42, 230), (20, 618)], 8)
        p.ink([(338, 230), (360, 618)], 8)
        p.ink([(190, 452), (190, 618)], 6)
        p.ink([(30, 470), (350, 470)], 6)
        for x in (20, 360, 190):
            p.ink([(x - 16, 618), (x + 16, 618)], 6)
        # 斜槽（右）：从料斗右沿到废票箱口
        p.shape([(352, 132), (372, 128), (414, 486), (394, 490)], NEWS, 5)
        p.ink([(360, 150), (400, 476)], 2, (38, 35, 31, 90))
        # 漏斗身
        body = [(30, 170), (350, 170), (228, 380), (228, 452), (172, 452), (172, 380)]
        p.shape(body, NEWS, 7, grain=16, fibers=True)
        p.ink([(52, 186), (330, 186)], 2, (38, 35, 31, 80))
        for y, x0, x1 in ((222, 75, 305), (272, 108, 272), (322, 140, 240)):
            p.ink([(x0, y), (x1, y)], 3, (38, 35, 31, 140), dash=(10, 9))
        p.ink([(172, 412), (228, 412)], 3)
        for x in (60, 320):
            p.dot(x, 178, 3.4)
        # 料斗托盘（牛皮纸）
        p.shape([(10, 88), (380, 88), (360, 142), (30, 142)], KRAFT, 6, grain=18, fibers=True)
        p.ink([(40, 108), (80, 108)], 3, (38, 35, 31, 120))
        p.ink([(124, 110), (172, 110)], 3, (38, 35, 31, 120))
        p.ink([(220, 108), (262, 108)], 3, (38, 35, 31, 120))
        p.ink([(300, 110), (340, 110)], 3, (38, 35, 31, 120))
        p.ink([(30, 142), (36, 170)], 5)
        p.ink([(360, 142), (344, 170)], 5)
    both("c3", "funnel", funnel, 420, 620)
    for s, w in (("Edit", 92), ("Write", 100), ("Read", 92), ("Grep", 92), ("Bash", 92)):
        ticket("c3", f"t-{s.lower()}", s, w=w)

    # 废票箱：背（箱口内侧，压在票下面）+ 前（箱身，压在票上面）
    p = Pic(110, 130, seed=51)
    p.fill(arc(55, 6, 50, 0, 360, 40, ry=8), (120, 96, 60, 255), grain=8)
    save_plain("c3", "bin-back", p)

    def binf(p):
        body = [(0, 4), (110, 4), (100, 130), (10, 130)]
        p.shape(body, KRAFT, 6, grain=18, fibers=True)
        p.ink([(4, 18), (106, 18)], 2, (38, 35, 31, 110))
        p.text((55, 58), "walks", F("marker", 19), INK, anchor="mm")
        p.text((55, 82), "past", F("marker", 19), INK, anchor="mm")
    p = Pic(110, 130, seed=53)
    binf(p)
    save_shadow("c3", "bin-front", p, alpha=.3, blur=5, off=(4, 7))

    # 终端 460×460
    LAMP = {}

    def term(p):
        pts = cut_edge(460, 460, 41, amp=1.0, step=40)
        p.fill(pts, KTAG, grain=12, fibers=True)
        p.ink(rrect_pts(0, 0, 460, 460, 10, 4), 4.5)
        p.rect(22, 22, 438, 234, DARK, 8)
        if not p.bp:
            L = p.layer()  # 屏上的反光
            ImageDraw.Draw(L).polygon(Pic.P([(300, 22), (438, 22), (438, 90), (380, 22 + 0)]), fill=(255, 255, 255, 14))
            p.im.alpha_composite(L)
        p.ink(rrect_pts(22, 22, 438, 234, 8, 3), 3.2)
        f = F("inter7", 17)
        x = 28
        for lab in ("WHEN", "WHICH"):
            p.circle(x + 7, 257, 7, (239, 233, 216, 255), 2.5, grain=0)
            LAMP[lab] = [x, 250]
            p.text((x + 22, 257), lab, f, INK, anchor="lm")
            x += 22 + tw(lab, f) + 22
        for sx, sy in ((12, 12), (448, 12), (12, 448), (448, 448)):
            p.circle(sx, sy, 5, (205, 192, 168, 255), 2, grain=0)
            p.ink([(sx - 3, sy - 3), (sx + 3, sy + 3)], 1.4, amp=.1)
        for i in range(6):  # 散热口
            p.ink([(300 + i * 18, 300), (300 + i * 18, 360)], 3, (38, 35, 31, 150))
        p.circle(14, 438, 13, NEWS, 4)  # 进口（管子接在这里）
        if not p.bp:
            illus(p, 446, 452)
    both("c3", "terminal", term, 460, 460, mode="shadow")
    INFO["terminal"]["lamps"] = LAMP
    for n in ("lamp-when", "lamp-which"):
        p = Pic(14, 14, seed=61)
        p.circle(7, 7, 6.2, YEL, 2.5, grain=0)
        save_plain("c3", n, p)

    def bell(p):
        p.shape(arc(60, 60, 42, 180, 360, 36), KRAFT, 6)
        p.ink(arc(60, 60, 30, 205, 250, 12), 2.5, (255, 253, 248, 200))
        p.shape([(8, 58), (112, 58), (110, 68), (10, 68)], NEWS, 5)
        p.ink([(60, 18), (60, 10)], 5)
        p.dot(60, 8, 6.5)
    p = Pic(120, 70, seed=71)
    bell(p)
    save_diecut("c3", "bell", p)

    # 终端屏上的四行（等宽 22，行高 34）
    mono_line("c3", "term-l1", "$ npm run lint", 22, LIGHT)
    mono_line("c3", "term-l2", "§x§ auth.ts:12  missing ;", 22, LIGHT)
    mono_line("c3", "term-l3", "§x§ auth.ts:30  'x' unused", 22, LIGHT)
    mono_line("c3", "term-l4", "2 mistakes caught", 22, YEL)

    # auth.ts 小代码卡 180×120
    w, h = 180, 120
    p = Pic(w, h, seed=81)
    pts = cut_edge(w, h, 81, amp=1.0, step=30)
    p.fill(pts, CARD, grain=10)
    p.rect(0, 0, w, 28, (233, 226, 210, 255))
    p.ink([(0, 28), (w, 28)], 1.6, (38, 35, 31, 120))
    p.ink([(12, 8), (12, 21), (22, 21), (22, 11), (19, 8), (12, 8)], 1.6)
    p.text((30, 15), "auth.ts", F("inter7", 15), INK, anchor="lm")
    bars = [(14, 44, 96), (24, 62, 140), (24, 80, 118), (14, 98, 70)]
    for x, y, L in bars:
        p.rect(x, y - 4, x + L, y + 4, (190, 183, 170, 255), 3)
    save_shadow("c3", "authts", p, waves=[[24, 70, 120], [24, 88, 70]])

    # 小订阅贴纸 230×86：频道头像涂鸦 + Subscribe
    def sub(p):
        p.circle(43, 43, 34, (255, 253, 248, 255), 4)
        r = random.Random(5)
        for i in range(14):  # 头发：乱线圈
            a = math.radians(200 + i * 10)
            cx, cy = 43 + 26 * math.cos(a), 38 + 20 * math.sin(a)
            p.ink(arc(cx, cy, 6 + r.uniform(-1, 2), 0, 330, 10), 1.8, amp=.5)
        p.circle(34, 46, 6.5, None, 2.4)
        p.circle(52, 46, 6.5, None, 2.4)
        p.ink([(40.5, 46), (45.5, 46)], 2)
        p.dot(34, 47, 2)
        p.dot(52, 47, 2)
        p.ink(bez((34, 60), (40, 66), (48, 66), (54, 60)), 2.4)
        p.rect(84, 22, 222, 64, CORAL, 10)
        p.ink(rrect_pts(84, 22, 222, 64, 10, 3), 3)
        p.text((153, 44), "Subscribe", F("marker", 22), CARD, anchor="mm")
    p = Pic(230, 86, seed=91)
    sub(p)
    save_diecut("c3", "sub-sticker", p)


# ================================================================ 上下文 B（C4 尾）
def ctx_b():
    def plugstrip(p):
        W, H = 700, 110
        p.ink(bez((0, 60), (-20, 60), (-10, 104), (-2, 110)), 8)
        p.shape(rrect_pts(10, 30, 690, 104, 16, 5), KRAFT, 6, grain=18, fibers=True)
        p.ink([(26, 46), (674, 46)], 2, (38, 35, 31, 90))
        labs = ["command", "HTTP", "MCP tool", "prompt", "agent"]
        f = F("inter7", 15)
        for i, lab in enumerate(labs):
            cx = 84 + i * 133
            p.shape(rrect_pts(cx - 40, 4, cx + 40, 60, 8, 3), CARD if i else (255, 236, 200, 255), 4.5)  # 插头
            p.ink([(cx - 14, 60), (cx - 14, 70)], 4)
            p.ink([(cx + 14, 60), (cx + 14, 70)], 4)
            p.text((cx, 33), lab, f, INK, anchor="mm")
            p.ink([(cx, 4), (cx, -2)], 5)
        for i in range(5):
            p.dot(84 + i * 133, 88, 4, (38, 35, 31, 200))
        p.circle(670, 80, 9, (220, 90, 70, 255), 3, grain=0)  # 电源灯
    p = Pic(700, 110, seed=101)
    plugstrip(p)
    save_diecut("ctx", "ctx-strip", p, plugs=[84 + i * 133 for i in range(5)])

    def cloud(p):
        pts = arc(70, 86, 46, 90, 250) + arc(140, 52, 52, 195, 330) + arc(232, 50, 56, 210, 345) + arc(300, 92, 42, 270, 450) + \
            [(70, 132)]
        p.shape(pts, NEWS, 6, grain=16, fibers=True)
        p.text((178, 84), "outside service", F("hand", 21), INK, anchor="mm")
        p.text((178, 110), "· another AI ·", F("hand", 18), MUTED, anchor="mm")
    p = Pic(350, 140, seed=103)
    cloud(p)
    save_diecut("ctx", "ctx-cloud", p)

    def laptop(p):
        p.shape([(30, 8), (190, 8), (190, 106), (30, 106)], DARK, 5, grain=0)
        p.shape([(40, 18), (180, 18), (180, 96), (40, 96)], (60, 56, 50, 255), 0, grain=0)
        p.text((110, 44), "your", F("hand", 22), LIGHT, anchor="mm")
        p.text((110, 72), "machine", F("hand", 22), LIGHT, anchor="mm")
        p.shape([(10, 108), (210, 108), (220, 132), (0, 132)], KRAFT, 5)
        p.ink([(90, 120), (130, 120)], 3)
    p = Pic(220, 140, seed=105)
    laptop(p)
    save_diecut("ctx", "ctx-laptop", p)
    code_tag("ctx", "ctx-workhorse", "WORKHORSE", fs=20, family="marker")

    w, h = 260, 150
    p = Pic(w, h, seed=107)
    pts = cut_edge(w, h, 107, jag=3.2)
    p.fill(pts, CARD, grain=12)
    fm = F("mono", 17)
    for i, s in enumerate(['{ "hooks": {', '  "PreToolUse": [', '   { "matcher": "Bash",', '     "hooks": [ …']):
        p.text((16, 24 + i * 30), s, fm, (80, 74, 66, 255), anchor="lm")
    save_shadow("ctx", "json-scrap", p)


# ================================================================ C5 请求窗口站
def c5_req():
    strip("c5", "half-when", "WHEN", 40, 64, w=200, zig="right", seed=91)
    strip("c5", "half-do", "DO", 40, 64, w=140, zig="left", seed=93)

    # 门印章：部件库椭圆章 + 门涂鸦（同一印泥色）
    TMP.mkdir(parents=True, exist_ok=True)
    st = TMP / "door-stamp-text.png"
    subprocess.run([str(PARTS), "make", "stamp", "--shape", "oval", "--text", "the door", "--ink", "coral", "--size", "48",
                    "--rotate", "0", "--seed", "3", "--out", str(st)], check=True, capture_output=True)
    s = Image.open(st).convert("RGBA")
    W = s.width
    H = s.height + int(W * 0.62)
    p = Pic(W / D, H / D, seed=111)
    p.im.alpha_composite(s, (0, H - s.height))
    col = (200, 95, 70, 235)
    u = W / D
    dx0, dx1, dy0, dy1 = u * .36, u * .64, u * .06, u * .58
    p.ink([(dx0, dy1), (dx0, dy0), (dx1, dy0), (dx1, dy1)], u * .035, col)
    p.ink([(dx0 + u * .05, dy1), (dx0 + u * .05, dy0 + u * .05), (dx1 - u * .05, dy0 + u * .05), (dx1 - u * .05, dy1)], u * .02, col)
    p.dot(dx1 - u * .09, (dy0 + dy1) / 2, u * .018, col)
    p.ink([(u * .2, dy1), (u * .8, dy1)], u * .03, col)
    nz = noise(p.im.width, p.im.height, 9).filter(ImageFilter.GaussianBlur(1.2)).point(lambda v: 255 if v > 70 else 120)
    a = ImageChops.multiply(p.im.split()[-1], nz)
    p.im.putalpha(a)
    pic = Pic(110, 110 * H / W, seed=1)
    pic.im = p.im.resize((math.ceil(pic.w * D), math.ceil(pic.h * D)), Image.LANCZOS)
    save_plain("c5", "door-stamp", pic)

    # 请求窗口 1000×420
    w, h = 1000, 420
    p = Pic(w, h, seed=121)
    p.fill(rrect_pts(0, 0, w, h, 12, 4), DARK, grain=6)
    p.rect(0, 0, w, 40, (52, 48, 43, 255), 0)
    p.ink([(0, 40), (w, 40)], 1.5, (80, 74, 66, 255), amp=.2)
    for i in range(3):
        p.dot(24 + i * 22, 20, 6.5, (120, 112, 100, 255))
    p.text((100, 20), "request to Claude Code", F("inter5", 18), (190, 182, 170, 255), anchor="lm")
    illus(p, w - 18, h - 16, dark=True)
    save_shadow("c5", "req-card", p, alpha=.45, blur=9)
    lines = ["Add a hook to my global settings.", "Whenever you're about to run git commit,", "check what's being committed.",
             "If there's a .env file, or something that looks", "like an API key, block the commit and say which file.",
             "If not, let it through.", "Then test both cases."]
    fm = F("mono", 27)
    HL = {}
    for i, s in enumerate(lines):
        mono_line("c5", f"req-l{i + 1}", s, 27, YEL if i == 6 else LIGHT)
        for key, word in (("hl-git", "git commit"), ("hl-block", "block the commit")):
            if word in s:
                x = 4 + tw(s[: s.index(word)], fm)
                HL[key] = dict(line=i + 1, x=x, word_w=tw(word, fm), word=word)
    for key, v in HL.items():
        pic, _ = run_line([v["word"]], 27, INK, "mono", pad=4)
        bg = Pic(pic.w, pic.h, seed=3)
        L = bg.layer()
        r = random.Random(4)
        pts = [(0 + r.uniform(0, 2), 4 + r.uniform(-1, 1)), (pic.w - r.uniform(0, 2), 3), (pic.w, pic.h - 3), (1, pic.h - 4)]
        ImageDraw.Draw(L).polygon(Pic.P(pts), fill=YEL)
        bg.im.alpha_composite(L)
        bg.im.alpha_composite(pic.im)
        save_plain("c5", key, bg, **v)

    # 两格勾选（卡纸 470×112，两行各一张图）
    w, h = 470, 112
    p = Pic(w, h, seed=131)
    pts = cut_edge(w, h, 131, amp=1.0, step=40)
    p.fill(pts, CARD, grain=10)
    for y in (46, 80):
        p.ink([(14, y + 6), (w - 14, y + 6)], 1.2, (130, 160, 190, 90), amp=.3)
    save_shadow("c5", "checklist", p)
    mono_line("c5", "check-1", "§box§ commit with .env §->§ blocked", 22, INK, family="hand")
    mono_line("c5", "check-2", "§box§ clean commit §->§ goes through", 22, INK, family="hand")

    # GLOBAL 伞牌 250×180 + 三个小文件夹
    def umb(p):
        pts = cut_edge(250, 180, 133, amp=1.0, step=30)
        p.fill(pts, KTAG, grain=12, fibers=True)
        p.ink(pts, 1.6, (120, 96, 60, 170), amp=.4)
        p.circle(228, 20, 7, (250, 246, 236, 255), 2.5, (138, 117, 80, 255), grain=0)
        p.text((16, 24), "GLOBAL", F("marker", 20), INK, anchor="lm")
        canopy = bez((40, 82), (70, 20), (180, 20), (210, 82)) + [(185, 76), (160, 84), (125, 76), (90, 84), (65, 76), (40, 82)]
        p.shape(canopy, NEWS, 5)
        p.ink([(125, 40), (125, 76)], 2, (38, 35, 31, 120))
        p.ink([(125, 26), (125, 18)], 4)
        p.ink([(125, 80), (125, 104)] + bez((125, 104), (125, 118), (112, 118), (110, 108))[1:], 5)
    p = Pic(250, 180, seed=135)
    umb(p)
    save_shadow("c5", "umbrella", p)
    for i in range(3):
        p = Pic(40, 30, seed=140 + i)
        p.shape([(2, 28), (2, 6), (14, 6), (18, 2), (38, 2), (38, 28)], KRAFT, 3, grain=10)
        p.ink([(2, 10), (38, 10)], 2)
        save_plain("c5", f"folder-{i + 1}", p)


# ================================================================ C5 安检口
def c5_xray():
    # 传送带 1380×170（带顶 0–44，滚轮；右段下面是机柜，挡住掉下去的票；两条腿到地）
    def conv(p):
        p.ink([(60, 44), (60, 170)], 8)
        p.ink([(40, 170), (80, 170)], 6)
        p.shape([(820, 40), (1350, 40), (1350, 170), (820, 170)], KRAFT, 6, grain=18, fibers=True)  # 机柜
        p.ink([(840, 90), (1330, 90)], 2, (38, 35, 31, 90))
        for x in (900, 1080, 1260):
            p.circle(x, 132, 7, NEWS, 3, grain=0)
        p.text((1085, 66), "CHECKPOINT  ·  LANE 1", F("inter7", 15), (38, 35, 31, 170), anchor="mm")
        p.shape(rrect_pts(0, 0, 1380, 44, 22, 8), NEWS, 6, grain=14, fibers=True)
        for i in range(7):
            p.circle(40 + i * 216, 22, 10, (90, 84, 76, 255), 3, grain=0)
            p.dot(40 + i * 216, 22, 3, LIGHT)
        p.ink([(24, 8), (1356, 8)], 1.6, (38, 35, 31, 80))
    p = Pic(1380, 170, seed=151)
    conv(p)
    save_shadow("c5", "conveyor", p, alpha=.3)

    def tunnel(p):
        p.shape([(0, 0), (420, 0), (420, 250), (0, 250)], KRAFT, 7, grain=18, fibers=True)
        p.shape([(50, 250), (50, 110), (370, 110), (370, 250)], DARK, 5, grain=4)
        for i in range(8):
            x = 66 + i * 38
            p.ink([(x, 120), (x + 14, 246)], 10, (74, 69, 63, 255), amp=.5)
        p.text((210, 62), "X-RAY", F("inter7", 34), INK, anchor="mm")
        p.circle(28, 24, 6, (220, 90, 70, 255), 2.5, grain=0)
        p.circle(392, 24, 6, (120, 170, 100, 255), 2.5, grain=0)
        p.ink([(18, 96), (402, 96)], 2, (38, 35, 31, 100))
    p = Pic(420, 250, seed=153)
    tunnel(p)
    save_diecut("c5", "tunnel", p)

    # 监视器 540×330
    w, h = 540, 330
    p = Pic(w, h, seed=155)
    p.fill(cut_edge(w, h, 155, amp=1.0, step=40), DARK, grain=6)
    p.ink(rrect_pts(22, 24, 272, 224, 14, 4), 4, GREYLINE, amp=.4)
    p.ink([(282, 24), (282, 224)], 1.5, (80, 74, 66, 255), amp=.3)
    p.text((40, 40), "SCAN", F("inter7", 12), (120, 112, 100, 255), anchor="lm")
    p.dot(w - 22, 22, 4.5, (120, 200, 110, 255))
    illus(p, w - 14, h - 10, dark=True)
    save_shadow("c5", "monitor", p, alpha=.45, blur=9)
    mono_line("c5", "mon-ask", "is this a git commit?", 24, LIGHT)
    for i, (nm, lab, fs) in enumerate((("auth", "auth.ts", 16), ("env", ".env", 20), ("readme", "README", 16))):
        p = Pic(70, 116, seed=160 + i)
        col = GREYLINE if nm != "env" else (200, 192, 180, 255)
        p.ink([(6, 4), (48, 4), (64, 20), (64, 86), (6, 86), (6, 4)], 3.5, col, amp=.4)
        p.ink([(48, 4), (48, 20), (64, 20)], 2.5, col, amp=.3)
        for y in (34, 48, 62):
            p.ink([(16, y), (54, y)], 2, (110, 104, 96, 255), amp=.2)
        p.text((35, 104), lab, F("mono", fs), (184, 176, 162, 255) if nm != "env" else LIGHT, anchor="mm")
        save_plain("c5", f"mon-file-{nm}", p)
    p = Pic(84, 104, seed=165)
    p.ink(rrect_pts(4, 4, 80, 100, 6, 3), 6, CORAL, amp=.6)
    save_plain("c5", "mon-env-bad", p)
    mono_line("c5", "mon-list-0", "looking for:", 19, LIGHT)
    for i, s in enumerate(("env files", "private keys", "certificates", "API keys")):
        mono_line("c5", f"mon-list-{i + 1}", f"§v§ {s}", 19, LIGHT)
    mono_line("c5", "mon-scan", "scanning…", 24, LIGHT)
    mono_line("c5", "mon-blocked", "§x§ BLOCKED — .env", 24, YEL)
    mono_line("c5", "mon-clean", "§v§ clean — go ahead", 24, (190, 226, 170, 255))

    # 铭牌 420×190
    w, h = 420, 190
    p = Pic(w, h, seed=171)
    p.fill(cut_edge(w, h, 171, amp=.8, step=40), METAL, grain=8)
    L = p.layer()  # 拉丝
    d = ImageDraw.Draw(L)
    r = random.Random(3)
    for _ in range(140):
        y = r.uniform(4, h - 4) * D
        x0 = r.uniform(0, w * .6) * D
        d.line([(x0, y), (x0 + r.uniform(40, 200) * D, y)], fill=(255, 255, 255, r.randint(18, 50)), width=1)
    p.im.alpha_composite(L)
    p.ink(rrect_pts(10, 10, w - 10, h - 10, 9, 3), 3)
    for x, y in ((20, 20), (400, 20), (20, 170), (400, 170)):
        p.circle(x, y, 7, (190, 183, 170, 255), 2, grain=0)
    f = F("inter7", 19)
    for i, lab in enumerate(("WHEN", "WHICH", "WHAT")):
        p.text((30, 36 + i * 37), lab, f, INK, anchor="lm")
    save_shadow("c5", "plate", p)
    mono_line("c5", "plate-v1", "PreToolUse", 19, INK)
    mono_line("c5", "plate-v2", "Bash", 19, INK)
    mono_line("c5", "plate-v3a", "command §->§", 17, INK)
    mono_line("c5", "plate-v3", "git-commit-secret-guard", 15, INK)
    p = Pic(16, 16, seed=175)
    p.circle(8, 8, 6.5, (150, 143, 132, 255), 2.4, grain=0)
    p.dot(6, 6, 1.8, (230, 226, 218, 255))
    save_plain("c5", "rivet", p)

    for s in ("ls", "npm test", "git status", "git commit"):
        ticket("c5", "cmd-" + s.replace(" ", ""), s, w=115, h=40, fs=18, family="mono")

    for nm, a, b in (("bag-1", "commit · 3 files", None), ("bag-2", "commit · try 2", "2 files")):
        w, h = 210, 120
        p = Pic(w, h, seed=181 + len(nm))
        p.shape(rrect_pts(0, 8, w, h, 8, 3), KRAFT, 5, grain=18, fibers=True)
        p.ink([(0, 40), (w, 40)], 2, (38, 35, 31, 120))
        p.shape([(90, 8), (120, 8), (120, h), (90, h)], (196, 166, 120, 255), 2.5, grain=10)  # 胶带
        p.ink(bez((96, 8), (80, -8), (130, -8), (114, 8)), 3)  # 提手
        p.fill([(14, 56), (82, 56), (82, 104), (14, 104)], CARD, grain=6)
        p.ink([(14, 56), (82, 56), (82, 104), (14, 104)], 1.6, closed=True, amp=.3)
        top, bot = (a.split(" · ")[0], a.split(" · ")[1]) if b is None else (a, b)
        if b is None:
            p.text((48, 72), "commit", F("inter7", 15), INK, anchor="mm")
            p.text((48, 92), "3 files", F("inter5", 14), INK, anchor="mm")
        else:
            p.text((48, 72), "try 2", F("inter7", 15), INK, anchor="mm")
            p.text((48, 92), "2 files", F("inter5", 14), INK, anchor="mm")
        p.text((165, 80), "git", F("marker", 18), (38, 35, 31, 200), anchor="mm")
        save_shadow("c5", nm, p, alpha=.35, blur=5, off=(4, 7))

    p = Pic(34, 360, seed=191)
    p.shape([(0, 0), (34, 0), (34, 360), (0, 360)], CARD, 6, grain=8)
    p.shape([(-6, 344), (40, 344), (40, 360), (-6, 360)], KRAFT, 4)
    p.dot(17, 30, 6)
    save_shadow("c5", "barrier-post", p, alpha=.3)
    p = Pic(360, 40, seed=193)
    p.fill([(0, 0), (360, 0), (360, 40), (0, 40)], CARD, grain=8)
    for i in range(4):
        x = 40 + i * 80
        p.fill([(x, 0), (x + 22, 0), (x + 62, 40), (x + 40, 40)], CORAL, grain=10)
    p.ink([(0, 0), (360, 0), (360, 40), (0, 40)], 6, closed=True)
    save_shadow("c5", "barrier-arm", p, alpha=.3, blur=5, off=(4, 7))

    st = TMP / "blocked-raw.png"
    subprocess.run([str(PARTS), "make", "stamp", "--text", "BLOCKED · .env", "--ink", "red", "--rotate", "-7", "--size", "88",
                    "--seed", "5", "--out", str(st)], check=True, capture_output=True)
    s = Image.open(st).convert("RGBA")
    pic = Pic(380, 380 * s.height / s.width, seed=1)
    pic.im = s.resize((math.ceil(pic.w * D), math.ceil(pic.h * D)), Image.LANCZOS)
    save_plain("c5", "stamp-blocked", pic)

    code_tag("c5", "tag-script", "SCRIPT", fs=20, family="marker", w=120)

    w, h = 200, 34
    p = Pic(w, h, seed=197)
    p.shape([(0, 0), (w, 0), (w, h), (0, h)], KRAFT, 3.5, grain=16, fibers=True)
    for i in range(1, 40):
        x = i * 5
        L = 14 if i % 10 == 0 else 9 if i % 5 == 0 else 5
        p.ink([(x, 0), (x, L)], 1.4 if L < 14 else 2, amp=.1)
    for i in range(1, 4):
        p.text((i * 50, 24), str(i), F("inter7", 10), INK, anchor="mm")
    save_shadow("c5", "ruler", p, alpha=.32, blur=4, off=(3, 6))


def main():
    ctx_a()
    c3()
    ctx_b()
    c5_req()
    c5_xray()
    (OUT / "info.json").write_text(json.dumps(INFO, ensure_ascii=False, indent=1))
    rows = []
    for f in sorted(OUT.rglob("*.png")) + [OUT / "info.json"]:
        rows.append(f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.relative_to(MEDIA)}")
    print("\n".join(rows))


main()
