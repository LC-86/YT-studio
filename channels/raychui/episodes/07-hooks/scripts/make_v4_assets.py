"""第 7 期 v4 素材：样段（第 3 章机器、第 5 章请求窗口和安检口、两处上下文）+ 整片新做的各章（o c1 c2 c4 c6 c7 c8 end）。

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
# 窗口左上角红黄绿三键（macOS 标准色 #FF5F56 / #FFBD2E / #27C93F，描边用同色系深一档，深浅标题栏上都认得出）
TRAFFIC = (((255, 95, 86, 255), (224, 68, 62, 255)), ((255, 189, 46, 255), (222, 161, 35, 255)), ((39, 201, 63, 255), (26, 171, 41, 255)))

INFO: dict = {}


def F(name, size):
    files = {"inter4": "Inter-400.ttf", "inter5": "Inter-500.ttf", "inter7": "Inter-700.ttf", "mono": "SpecialElite-Regular.ttf",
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


# ---------------------------------------------------------------- 存图
def rel(area, name):
    return f"{OUT_REL}/{area}/{name}.png"


def ikey(area, name):
    """info.json 的键：样段素材用名字本身，整片新素材用「区/名字」（不同区有同名图，如 o/terminal）。"""
    return name if area in KEEP else f"{area}/{name}"


KEEP = {"ctx", "c3", "c5"}  # 样段素材：已有的文件一个字节都不动，只重算 info.json 里的尺寸
HOLD = None  # 分层出图时把成图收到这里，不写盘


def record(area, name, im: Image.Image, wx, wy, cw, ch, **extra):
    path = MEDIA / rel(area, name)
    if HOLD is not None:
        HOLD.append(im)
    elif not (area in KEEP and path.exists()):
        path.parent.mkdir(parents=True, exist_ok=True)
        im.save(path, optimize=True)
    INFO[ikey(area, name)] = dict(src=rel(area, name), w=im.width / K, h=im.height / K, wx=wx, wy=wy, cw=cw, ch=ch, **extra)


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
    if HOLD is not None:
        dst = TMP / f"{name}-hold.png"
    if HOLD is not None or not (area in KEEP and dst.exists()):
        dst.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run([str(PARTS), "make", "edge", "--style", "diecut", "--in", str(raw), "--height", str(pic.h + 2),
                        "--scale", str(K), "--out", str(dst)], check=True, capture_output=True)
    im = Image.open(dst)
    if HOLD is not None:
        HOLD.append(im.convert("RGBA"))
    pad = (im.width / K - pic.w) / 2
    INFO[ikey(area, name)] = dict(src=rel(area, name), w=im.width / K, h=im.height / K, wx=pad, wy=(im.height / K - pic.h) / 2,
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
SYM_W = {"x": 0.62, "v": 0.62, "box": 0.78, "->": 1.15, "dot": 0.75}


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
            elif k == "dot":
                pic.circle(x + s * .32, cy, s * .2, (170, 162, 150, 255), 0, grain=0)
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

    p = Pic(500, 500, seed=37)
    settings_card(p)
    save_shadow("ctx", "ctx-settings", p)


SET_PARTS = ["base", "title"] + [f"code-{i:02d}" for i in range(1, 15)] + ["box-1", "box-2", "box-3"]


def traffic(p, x0, y, r, gap):
    """窗口 / 终端 / 浏览器标题栏左上角的红黄绿三键：圆心 (x0 + i·gap, y)、半径 r。
    画完把手抖随机数退回原状态，后面各部件的笔触和改前一模一样。"""
    st = p.rnd.getstate()
    for i, (fill, rim) in enumerate(TRAFFIC):
        p.circle(x0 + i * gap, y, r, fill, max(1.0, r * .22), rim, grain=0)
    p.rnd.setstate(st)


def settings_card(p, on=lambda k: True):
    """settings.json 文件卡 500×500。on(部件名) 决定哪几层真画（分层出图用，见 layered()）。"""
    w, h = 500, 500
    with p.part(on("base")):
        pts = cut_edge(w, h, 37, amp=1.0, step=40)
        p.fill(pts, CARD, grain=10)
        p.rect(0, 0, w, 46, DARK, 0)
        traffic(p, 22, 23, 5.5, 20)
    with p.part(on("title")):
        p.text((88, 24), ".claude/settings.json", F("inter5", 17), LIGHT, anchor="lm")
    lines = ['{', '  "hooks": {', '    "PostToolUse": [', '      {', '        "matcher": "Edit|Write",', '        "hooks": [',
             '          { "type": "command",', '            "command": "npm run lint" }', '        ]', '      }', '    ]', '  }', '}', '']
    fm = F("mono", 18.5)
    y0, lh = 66, 29.5
    for i, s in enumerate(lines):
        with p.part(on(f"code-{i + 1:02d}")):
            p.text((26, y0 + i * lh), s, fm, (52, 48, 42, 255), anchor="lt")
    def box(rows, span_first, span_last, n):
        r0, r1 = rows
        x0 = 26 + tw(lines[r0][: lines[r0].index(span_first)], fm) - 6
        x1 = max(26 + tw(lines[r][: lines[r].index(span_last) + len(span_last)], fm) for r in (r1,)) + 6
        ya, yb = y0 + r0 * lh - 5, y0 + (r1 + 1) * lh - 7
        with p.part(on(f"box-{n}")):
            p.ink(rrect_pts(x0, ya, x1, yb, 5, 3), 3.5, CORAL, amp=.6)
            p.circle(x1 + 14, ya + 2, 11, CORAL, 0, grain=0)
            p.text((x1 + 14, ya + 3), str(n), F("inter7", 14), CARD, anchor="mm")
    box((2, 2), '"PostToolUse"', '"PostToolUse"', 1)
    box((4, 4), '"matcher"', '"Edit|Write"', 2)
    box((6, 7), '{', '}', 3)
    with p.part(on("base")):
        illus(p, w - 16, h - 14)


def layered(area, prefix, parts, build, ref):
    """同一张图分层：第 k 层 = 前 k 层叠出的整图和前 k−1 层整图不同的像素。每层同尺寸透明整幅，叠齐后等于整张图 ref。"""
    global HOLD
    stages = []
    for k in range(len(parts)):
        HOLD = []
        en = set(parts[: k + 1])
        build(lambda n: n in en)
        stages.append(np.asarray(HOLD[0].convert("RGBA")).copy())
    HOLD = None
    full = np.asarray(Image.open(MEDIA / ref).convert("RGBA"))
    assert stages[-1].shape == full.shape, (stages[-1].shape, full.shape)
    diff_full = int(np.abs(stages[-1].astype(int) - full.astype(int)).max())
    prev = np.zeros_like(stages[0])
    for k, nm in enumerate(parts):
        cur = stages[k]
        m = (cur != prev).any(-1)
        lay = np.zeros_like(cur)
        lay[m] = cur[m]
        im = Image.fromarray(lay, "RGBA")
        path = MEDIA / rel(area, f"{prefix}-{nm}")
        path.parent.mkdir(parents=True, exist_ok=True)
        im.save(path, optimize=True)
        a = INFO[Path(ref).stem]
        INFO[ikey(area, f"{prefix}-{nm}")] = dict(src=rel(area, f"{prefix}-{nm}"), w=im.width / K, h=im.height / K, wx=a["wx"], wy=a["wy"],
                                      cw=a["cw"], ch=a["ch"])
        prev = cur
    print(f"分层 {prefix}：{len(parts)} 层，整图和 {ref} 最大差 {diff_full}", file=sys.stderr)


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
STRIP_PARTS = ["base"] + [f"plug-{i}" for i in range(5)]


def plugstrip(p, on=lambda k: True):
    """五孔插线板 700×110。on(部件名) 决定哪几层真画（分层出图用）。"""
    W, H = 700, 110
    with p.part(on("base")):
        p.ink(bez((0, 60), (-20, 60), (-10, 104), (-2, 110)), 8)
        p.shape(rrect_pts(10, 30, 690, 104, 16, 5), KRAFT, 6, grain=18, fibers=True)
        p.ink([(26, 46), (674, 46)], 2, (38, 35, 31, 90))
    labs = ["command", "HTTP", "MCP tool", "prompt", "agent"]
    f = F("inter7", 15)
    for i, lab in enumerate(labs):
        cx = 84 + i * 133
        with p.part(on(f"plug-{i}")):
            p.shape(rrect_pts(cx - 40, 4, cx + 40, 60, 8, 3), CARD if i else (255, 236, 200, 255), 4.5)  # 插头
            p.ink([(cx - 14, 60), (cx - 14, 70)], 4)
            p.ink([(cx + 14, 60), (cx + 14, 70)], 4)
            p.text((cx, 33), lab, f, INK, anchor="mm")
            p.ink([(cx, 4), (cx, -2)], 5)
    with p.part(on("base")):
        for i in range(5):
            p.dot(84 + i * 133, 88, 4, (38, 35, 31, 200))
        p.circle(670, 80, 9, (220, 90, 70, 255), 3, grain=0)  # 电源灯


def ctx_b():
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
    traffic(p, 24, 20, 6.5, 22)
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


# ================================================================ 整片新素材（制作卡 card-full.md）
TERM = (43, 39, 36, 255)  # #2B2724 终端、信息屏、请求窗口深底
TBAR = (58, 53, 49, 255)  # #3A3531
TXT = (237, 230, 214, 255)  # #EDE6D6
STICKY = (243, 227, 161, 255)  # #F3E3A1 便签纸（纸色淡黄）
GREYK = (122, 114, 106, 255)  # #7A726A 铁钩
TWINE = (170, 138, 92, 255)
NAVY = (47, 75, 124, 255)
CANVASP = (246, 242, 233, 255)  # 纸面底色（卷角露出来的那块）


def kt(area, name, w, h, lines, fs, family="hand", hang=True, seed=None, extra_draw=None, tx=None):
    """牛皮签：上方留 22 挂绳，签身 KTAG + 扣眼；挂点 (w/2, 0)。lines 是一行或几行字。"""
    seed = seed or zlib.crc32(name.encode()) % 997
    p = Pic(w, h, seed=seed)
    top = 22 if hang else 0
    pts = [(x, y + top) for x, y in cut_edge(w, h - top, seed, amp=1.2, step=30)]
    p.fill(pts, KTAG, grain=12, fibers=True)
    p.ink(pts, 1.6, (120, 96, 60, 170), amp=.4)
    if hang:
        p.circle(w / 2, top + 11, 6, (250, 246, 236, 255), 2.4, (138, 117, 80, 255), grain=0)
        p.ink(bez((w / 2 - 3, top + 8), (w / 2 - 12, top - 8), (w / 2 + 10, 10), (w / 2, 0)), 2.4, INK, amp=.4)
    f = F(family, fs)
    ls = lines if isinstance(lines, list) else [lines]
    body_top = top + (18 if hang else 0)
    lh = (h - body_top) / len(ls)
    for i, s in enumerate(ls):
        p.text((tx or w / 2, body_top + lh * (i + 0.5)), s, f, INK, anchor="mm")
    if extra_draw:
        extra_draw(p, top)
    save_shadow(area, name, p, alpha=.34, blur=5, off=(4, 7), hang=[w / 2, 0])


def circled(p, x, y, r, n, fs=None):
    p.circle(x, y, r, None, 2.2)
    p.text((x, y + 1), str(n), F("inter7", fs or r * 1.2), INK, anchor="mm")


def bubble(area, name, w, h, lines, fs, kind="speech", tail="ll", family="hand", fill=CARD):
    """对话泡 / 想法泡（米白、墨线）。tail：尾巴方向 ll 左下、lr 右下。"""
    p = Pic(w, h, seed=zlib.crc32(name.encode()) % 997)
    bh = h - 22
    if kind == "speech":
        body = rrect_pts(4, 4, w - 4, bh, 18, 6)
        p.fill(body, fill, grain=8)
        if tail == "ll":
            tp = [(34, bh - 2), (20, h - 2), (64, bh - 2)]
        else:
            tp = [(w - 64, bh - 2), (w - 20, h - 2), (w - 34, bh - 2)]
        p.fill(tp, fill, grain=0)
        p.ink(body, 3.4)
        p.ink(tp, 3.4)
        L = p.layer()  # 盖掉尾巴根部的那段框线
        ImageDraw.Draw(L).line(Pic.P([(tp[0][0] + 5, bh - 2), (tp[2][0] - 5, bh - 2)]), fill=fill, width=round(5 * D))
        p.im.alpha_composite(L)
    else:
        cx, cy, rx, ry = w / 2, bh / 2 + 2, w / 2 - 22, bh / 2 - 18
        n = 12
        cs = []
        for i in range(n):
            a = math.radians(360 * i / n + 8)
            r = min(rx, ry) * (0.5 if i % 2 else 0.58)
            cs.append((cx + rx * math.cos(a), cy + ry * math.sin(a), r))
        p.fill(arc(cx, cy, rx, 0, 360, 40, ry=ry), fill, grain=0)
        for x, y, r in cs:
            p.circle(x, y, r, None, 3.4)
        for x, y, r in cs:
            p.circle(x, y, r - 1.9, fill, 0, grain=0)
        p.fill(arc(cx, cy, rx, 0, 360, 40, ry=ry), fill, grain=0)
        bx = 26 if tail == "ll" else w - 26
        p.circle(bx, h - 16, 8, fill, 2.6, grain=0)
        p.circle(bx + (-10 if tail == "ll" else 10), h - 5, 4.5, fill, 2.2, grain=0)
    f = F(family, fs)
    ls = lines if isinstance(lines, list) else [lines]
    lh = fs * 1.25
    y0 = bh / 2 + 2 - lh * (len(ls) - 1) / 2
    for i, s in enumerate(ls):
        if s:
            p.text((w / 2, y0 + lh * i), s, f, INK, anchor="mm")
    save_shadow(area, name, p, alpha=.3, blur=5, off=(4, 7))


def polaroid_frame(p, w, h, ph_h):
    pts = cut_edge(w, h, p.seed, amp=.8, step=30)
    p.fill(pts, CARD, grain=8)
    p.ink(pts, 1.4, (60, 52, 44, 90), amp=.3)
    p.fill([(14, 14), (w - 14, 14), (w - 14, ph_h), (14, ph_h)], (236, 231, 219, 255), grain=10)
    p.ink([(14, 14), (w - 14, 14), (w - 14, ph_h), (14, ph_h)], 1.4, (60, 52, 44, 120), closed=True, amp=.3)


def paper_card(p, w, h, color=CARD, grain=10, amp=1.0):
    pts = cut_edge(w, h, p.seed, amp=amp, step=40)
    p.fill(pts, color, grain=grain)
    return pts


def ruled(p, x0, x1, ys, col=(201, 211, 224, 255), w=1.6):
    for y in ys:
        p.ink([(x0, y), (x1, y)], w, col, amp=.3)


def plug_draw(p, cx, top, lab, fill=(255, 236, 200, 255), fs=15, wd=80, ht=56):
    p.shape(rrect_pts(cx - wd / 2, top, cx + wd / 2, top + ht, 8, 3), fill, 4.5)
    p.ink([(cx - 14, top + ht), (cx - 14, top + ht + 10)], 4)
    p.ink([(cx + 14, top + ht), (cx + 14, top + ht + 10)], 4)
    p.text((cx, top + ht / 2 + 1), lab, F("inter7", fs), INK, anchor="mm")


def parts_stamp(area, name, width, *args):
    """部件库印章，按显示宽 width 记进 info。"""
    dst = MEDIA / rel(area, name)
    dst.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([str(PARTS), "make", "stamp", *args, "--out", str(dst)], check=True, capture_output=True)
    im = Image.open(dst)
    h = width * im.height / im.width
    INFO[ikey(area, name)] = dict(src=rel(area, name), w=width, h=h, wx=0, wy=0, cw=width, ch=h)


def term_screen(area, name, w, h, title, seed):
    """深色终端 / 请求窗口：深底 #2B2724、标题栏 #3A3531、三个点、标题、右下 Illustration。"""
    p = Pic(w, h, seed=seed)
    p.fill(rrect_pts(0, 0, w, h, 12, 4), TERM, grain=6)
    p.rect(2, 2, w - 2, 44, TBAR, 10)
    p.rect(2, 24, w - 2, 44, TBAR, 0)
    p.ink([(0, 44), (w, 44)], 1.5, (80, 74, 66, 255), amp=.2)
    traffic(p, 24, 22, 6, 22)
    p.text((96, 22), title, F("mono", 22) if "claude" in title else F("inter5", 18), DIMTXT, anchor="lm")
    illus(p, w - 18, h - 16, dark=True)
    save_shadow(area, name, p, alpha=.45, blur=9)


def blog_page(p, w, h, title_fs, sub_fs, body_fs, lh, x0, y0, lines, draw_lines=True, on=lambda k: True):
    with p.part(on("base")):
        pts = paper_card(p, w, h, CARD, 8, .8)
        p.rect(2, 2, w - 2, 22, (236, 231, 219, 255), 0)
        p.ink([(0, 22), (w, 22)], 1.2, (60, 52, 44, 90), amp=.2)
        traffic(p, 14, 12, 4, 14)
        p.text((x0, y0 - 2.6 * title_fs), "Why hooks beat notes", F("inter7", title_fs), INK, anchor="ls")
        p.text((x0, y0 - 1.5 * title_fs), "draft · blog post", F("inter4", sub_fs), MUTED, anchor="ls")
        illus(p, w - 14, h - 12, size=13)
    f = F("inter4", body_fs)
    pos = []
    for i, s in enumerate(lines):
        with p.part(on(f"line-{i + 1:02d}") and draw_lines):
            p.text((x0, y0 + lh * i), s, f, (74, 69, 63, 255), anchor="ls")
        pos.append([x0, y0 + lh * i, x0 + tw(s, f)])
    return pos


BLOG = ["It's not a rule, it's a promise.", "Hooks run every time you edit.", "It's not magic, it's timing.", "Notes can be read or skipped.",
        "It's not a setting, it's a guard.", "It's not slow, it's careful.", "Write the moment, not the wish.", "It's not code, it's a habit.",
        "It's not hard, it's two lines.", "It's not a trick, it's a tool."]
BLOG_REV = ["A rule only helps if it runs.", "Hooks run every time you edit.", "Timing does the work here.", "Notes can be read or skipped.",
            "A guard runs on every edit.", "Careful beats fast.", "Write the moment, not the wish.", "A habit you don't have to keep.",
            "Two lines in a settings file.", "A tool you can check."]


# ---------------------------------------------------------------- O 开场
def o():
    term_screen("o", "terminal", 880, 450, "claude — my-app", 201)
    for i, (s, col) in enumerate((("> refactor the login form", TXT), ("§dot§ Edit  src/login.tsx", TXT), ("§dot§ Edit  src/auth.ts", TXT),
                                  ("§v§ Done. 2 files changed.", TXT), (None, None), ("  tests: skipped", (184, 174, 156, 255)))):
        if s:
            mono_line("o", f"term-l{i + 1}", s, 30, col)
    f = F("mono", 30)
    INFO["o/term-l6"]["word"] = [4 + tw("  ", f), 4 + tw("  tests: skipped", f)]
    # 6 行字合成一张（和终端组同尺寸、按 v4_o 里各行的位置叠好）：首帧算 1 件；608.40 起换回逐行（结尾要逐行淡掉）
    comp = Image.new("RGBA", (880 * K, 450 * K), (0, 0, 0, 0))
    for i in (0, 1, 2, 3, 5):
        a = INFO[f"o/term-l{i + 1}"]
        im = Image.open(MEDIA / a["src"]).convert("RGBA")
        comp.alpha_composite(im, (round((40 - a["wx"]) * K), round((60 + 46 * i - a["wy"]) * K)))
    record("o", "term-lines", comp, 0, 0, 880, 450)

    def sticky(p, curl):
        w, h = 210, 200
        pts = cut_edge(w, h, 211, amp=1.0, step=30)
        if curl:
            pts = [q for q in pts if not (q[0] + q[1] > w + h - 58)] + []
            pts = [q for q in pts if q[0] < w - 1 or q[1] < h - 58] + [(w, h - 58), (w - 58, h)]
            pts.sort(key=lambda q: math.atan2(q[1] - h / 2, q[0] - w / 2))
        p.fill(pts, STICKY, grain=12)
        p.text((20, 34), "CLAUDE.md", F("marker", 30), INK, anchor="lm")
        p.text((20, 96), "Always run", F("hand", 30), INK, anchor="lm")
        p.text((20, 138), "the tests.", F("hand", 30), INK, anchor="lm")
        if curl:
            fold = [(w, h - 58), (w - 58, h), (w - 50, h - 50)]
            p.fill(fold, (226, 206, 130, 255), grain=8)
            p.ink(fold, 2.2, (120, 100, 40, 200), closed=True, amp=.3)
    for nm, c in (("sticky", False), ("sticky-curl", True)):
        p = Pic(210, 200, seed=211)
        sticky(p, c)
        save_diecut("o", nm, p)

    # 铁钩 170×600：麻绳 350（上端 120 渐隐）+ 铁钩 250，钩底在 y≈590
    p = Pic(170, 600, seed=213)
    rope = Pic(170, 600, seed=214)
    rope.ink([(85, -4), (85, 352)], 9, (120, 96, 60, 255), amp=.6)
    rope.ink([(85, -4), (85, 352)], 6, TWINE, amp=.5)
    for y in range(8, 350, 14):
        rope.ink([(81, y), (89, y + 8)], 1.4, (110, 86, 54, 200), amp=.2)
    a = np.asarray(rope.im).copy()
    H = a.shape[0]
    ramp = np.clip(np.arange(H) / (120 * D), 0, 1)
    a[..., 3] = (a[..., 3] * ramp[:, None]).astype(np.uint8)
    p.im.alpha_composite(Image.fromarray(a, "RGBA"))
    p.circle(85, 362, 13, None, 7, INK)
    p.circle(85, 362, 13, None, 3.5, GREYK)
    hook = [(85, 374), (85, 500)] + bez((85, 500), (85, 600), (20, 600), (22, 520))[1:]
    p.ink(hook, 20, INK, amp=.3)
    p.ink(hook, 12, GREYK, amp=.3)
    p.ink([(88, 390), (88, 490)], 2.5, (190, 184, 176, 200), amp=.2)
    p.ink([(22, 520), (14, 532)], 9, INK, amp=.2)
    save_shadow("o", "iron-hook", p, alpha=.32)

    def gate_photo(p):
        p.ink([(50, 200), (50, 70), (130, 70), (130, 200)], 5)
        p.ink([(60, 80), (120, 80)], 2.5, (38, 35, 31, 140))
        p.ink([(20, 200), (220, 200)], 5)
        p.ink([(20, 214), (220, 214)], 3)
        for x in (40, 100, 160, 200):
            p.circle(x, 207, 4, None, 2)
        p.fill([(150, 150), (200, 150), (200, 196), (150, 196)], CARD, grain=4)
        p.ink([(150, 150), (200, 150), (200, 196), (150, 196)], 2.5, closed=True)
        p.text((175, 166), ".env", F("mono", 14), INK, anchor="mm")
        p.ink([(158, 174), (192, 194)], 4, (190, 40, 40, 255), amp=.3)
        p.ink([(192, 174), (158, 194)], 4, (190, 40, 40, 255), amp=.3)

    def gavel_photo(p):
        page = [(46, 120), (190, 112), (196, 214), (52, 220)]
        p.shape(page, CARD, 3, grain=4)
        for i in range(5):
            p.ink([(62, 136 + i * 16), (176 - (i % 2) * 30, 132 + i * 16)], 2, (120, 112, 100, 200), amp=.3)
        p.ink([(120, 40), (170, 92)], 7)  # 柄
        p.shape([(84, 70), (124, 30), (148, 54), (108, 94)], KRAFT, 4)  # 槌头
        for q in ((70, 110), (92, 104), (60, 96)):
            p.ink([(q[0], q[1]), (q[0] - 10, q[1] - 6)], 2.4)
    for nm, fn, cap in (("polaroid-gate", gate_photo, "stop a secrets file"), ("polaroid-gavel", gavel_photo, "judge the writing")):
        p = Pic(240, 280, seed=zlib.crc32(nm.encode()) % 997)
        polaroid_frame(p, 240, 280, 226)
        fn(p)
        p.text((120, 254), cap, F("hand", 20), INK, anchor="mm")
        save_shadow("o", nm, p, alpha=.36, blur=6)
    kt("o", "tag-judge", 230, 86, ["? the script", "doesn't judge"], 22)


# ---------------------------------------------------------------- C1
def c1():
    w, h = 640, 560
    p = Pic(w, h, seed=221)
    paper_card(p, w, h, CARD, 8)
    ruled(p, 10, w - 10, [92 + 56 * k for k in range(9)])
    p.ink([(56, 6), (56, h - 6)], 2, (232, 180, 168, 255), amp=.3)
    p.text((84, 52), "CLAUDE.md", F("marker", 40), INK, anchor="lm")
    save_diecut("c1", "claude-md", p)
    INFO["c1/claude-md"]["rules_y"] = [92 + 56 * k for k in range(9)]
    kt("c1", "tag-every", 180, 86, "every session", 26)
    # 卷起的纸角 150×150（叠在纸右下角）：露出的纸面 + 翻过来的角
    p = Pic(150, 150, seed=223)
    p.fill([(150, 30), (150, 150), (30, 150)], CANVASP, grain=6)
    flap = [(150, 30)] + bez((150, 30), (110, 60), (60, 110), (30, 150))[1:] + [(42, 70), (150, 30)]
    flap = [(150, 30), (30, 150)] + bez((30, 150), (50, 100), (70, 60), (150, 30))[1:]
    p.fill([(150, 30), (30, 150), (64, 64)], (240, 234, 220, 255), grain=8)
    p.ink([(150, 30), (64, 64), (30, 150)], 2.6, amp=.4)
    p.ink([(150, 30), (30, 150)], 1.6, (38, 35, 31, 110), amp=.3)
    save_shadow("c1", "paper-curl", p, alpha=.28, blur=5, off=(4, 6))

    def sign(p):
        p.shape(cut_edge(860, 110, 225, amp=1.2, step=40), KRAFT, 5, grain=18, fibers=True)
        p.ink([(20, 16), (840, 16)], 2, (38, 35, 31, 80))
        p.text((430, 60), "OPEN 24H", F("marker", 64), INK, anchor="mm")
    p = Pic(860, 110, seed=225)
    sign(p)
    save_diecut("c1", "sign-open", p)
    # 门框 800×570：顶梁 50、两侧框、地轨
    p = Pic(800, 570, seed=227)
    AL = (217, 212, 204, 255)
    p.shape([(0, 0), (800, 0), (800, 50), (0, 50)], AL, 5, grain=8)
    p.shape([(0, 50), (20, 50), (20, 570), (0, 570)], AL, 4, grain=8)
    p.shape([(780, 50), (800, 50), (800, 570), (780, 570)], AL, 4, grain=8)
    p.shape([(0, 555), (800, 555), (800, 570), (0, 570)], (190, 184, 174, 255), 4, grain=6)
    p.ink([(400, 8), (400, 42)], 2, (38, 35, 31, 90))
    for x in (30, 770):
        p.circle(x, 25, 4, (190, 184, 174, 255), 1.6, grain=0)
    save_shadow("c1", "door-frame", p, alpha=.28)
    for nm, hx in (("glass-l", 360), ("glass-r", 20)):
        p = Pic(380, 500, seed=zlib.crc32(nm.encode()) % 997)
        p.fill([(0, 0), (380, 0), (380, 500), (0, 500)], (220, 230, 232, 178), grain=4)
        p.ink([(2, 2), (378, 2), (378, 498), (2, 498)], 5, closed=True, amp=.4)
        p.ink([(60, 120), (150, 30)], 3, (255, 255, 255, 200), amp=.4)
        p.ink([(80, 170), (200, 50)], 2, (255, 255, 255, 160), amp=.4)
        p.shape([(hx - 5, 200), (hx + 5, 200), (hx + 5, 300), (hx - 5, 300)], (190, 184, 174, 255), 3, grain=0)
        save_plain("c1", nm, p)
    p = Pic(90, 40, seed=229)
    p.shape(rrect_pts(0, 0, 90, 40, 6, 3), (138, 129, 120, 255), 3.5, grain=8)
    p.circle(45, 26, 9, (90, 86, 82, 255), 2.4, grain=0)
    p.dot(42, 23, 2.5, (230, 226, 218, 255))
    save_plain("c1", "sensor", p)
    code_tag("c1", "tag-sensor", "SENSOR")
    p = Pic(500, 30, seed=231)
    p.shape(rrect_pts(0, 0, 500, 30, 6, 3), (155, 165, 142, 255), 3.5, grain=12)
    for x in range(20, 490, 16):
        p.ink([(x, 8), (x, 22)], 1.2, (90, 100, 80, 160), amp=.2)
    save_plain("c1", "mat", p)
    bubble("c1", "thought-empty", 200, 130, [""], 26, kind="thought", tail="lr")
    bubble("c1", "bubble-shut", 220, 120, "stay shut?", 30, tail="lr")
    kt("c1", "tag-hook", 170, 100, "HOOK", 40, family="marker")
    for nm, w, side in (("strip-l", 520, "right"), ("strip-r", 470, "left")):
        p = Pic(w, 150, seed=zlib.crc32(nm.encode()) % 997)
        pts = cut_edge(w, 150, p.seed, jag=3.0)
        if side == "right":
            pts = [(min(x, w - 1) if x > w - 6 else x, y) for x, y in pts]
            pts = [(w if x > w - 6 else x, y) for x, y in pts]
        else:
            pts = [(0 if x < 6 else x, y) for x, y in pts]
        p.fill(pts, NEWS, grain=16, fibers=True)
        L = p.layer()
        d = ImageDraw.Draw(L)
        for i in range(3):
            y = (150 * (0.2 + 0.3 * i)) * D
            d.line([(6 * D, y), ((w - 6) * D, y)], fill=(120, 110, 95, 22), width=D)
        p.im.alpha_composite(L)
        save_shadow("c1", nm, p)
    p = Pic(60, 40, seed=233)
    p.circle(12, 28, 9, None, 3)
    p.circle(30, 32, 9, None, 3)
    p.ink([(18, 22), (56, 4)], 3.5)
    p.ink([(26, 24), (58, 14)], 3.5)
    save_plain("c1", "scissors", p)

    def model(p):
        p.ink([(150, 250), (150, 320)], 6)  # 脖子 + 身体
        p.shape([(110, 300), (190, 300), (200, 400), (100, 400)], NEWS, 5, grain=12)
        p.circle(150, 140, 112, CARD, 6.5)
        for q in ((112, 120), (188, 120)):
            p.dot(*q, 9)
        p.ink(bez((120, 186), (140, 200), (160, 200), (180, 186)), 4)
        for q in ((88, 168), (212, 168)):
            p.fill(arc(q[0], q[1], 18, 0, 360, 20, ry=10), (236, 170, 150, 160), grain=0)
        for k in range(9):  # 脑袋上的乱线（在想）
            a = math.radians(210 + k * 14)
            p.ink([(150 + 100 * math.cos(a), 140 + 100 * math.sin(a)), (150 + 120 * math.cos(a), 140 + 120 * math.sin(a))], 2.2, (38, 35, 31, 120))
        note = [(70, 300), (230, 296), (234, 370), (74, 374)]
        p.shape(note, CARD, 3.5, grain=6)
        p.text((152, 336), "CLAUDE.md", F("marker", 22), INK, anchor="mm")
        for q in ((70, 330), (230, 326)):
            p.circle(*q, 12, CARD, 3.5, grain=0)
    p = Pic(300, 400, seed=235)
    model(p)
    save_diecut("c1", "model", p)
    code_tag("c1", "tag-model", "THE MODEL", family="marker", fs=20)
    bubble("c1", "bubble-later", 220, 110, "maybe later…", 26, kind="thought", tail="ll")

    def lever(p):
        p.shape(cut_edge(260, 380, 237, amp=1.0, step=30), KRAFT, 5, grain=18, fibers=True)
        p.text((130, 30), "RUN THE", F("marker", 24), INK, anchor="mm")
        p.text((130, 58), "TESTS", F("marker", 24), INK, anchor="mm")
        for k in range(9):
            a = math.radians(-150 + k * 15)
            p.ink([(130 + 92 * math.cos(a), 190 + 92 * math.sin(a)), (130 + 108 * math.cos(a), 190 + 108 * math.sin(a))], 3 if k % 4 else 4.5)
        p.ink(arc(130, 190, 100, -150, -30, 40), 2, (38, 35, 31, 140))
        p.shape(rrect_pts(118, 180, 142, 330, 10, 3), (120, 96, 60, 255), 3, grain=0)  # 槽
        p.circle(130, 190, 14, (190, 184, 174, 255), 4, grain=0)
        p.text((130, 352), "always", F("hand", 22), INK, anchor="mm")
    p = Pic(260, 380, seed=237)
    lever(p)
    save_shadow("c1", "lever", p, alpha=.3)
    p = Pic(40, 200, seed=239)
    p.shape(rrect_pts(14, 30, 26, 200, 5, 2), (170, 164, 156, 255), 3.5, grain=0)
    p.circle(20, 20, 17, (200, 70, 60, 255), 4, grain=0)
    p.dot(15, 15, 4, (250, 220, 210, 255))
    save_plain("c1", "lever-arm", p)
    for nm, R, n in (("gear-big", 80, 12), ("gear-small", 50, 8)):
        p = Pic(2 * R, 2 * R, seed=R)
        pts = []
        for k in range(n):
            a0 = 360 * k / n
            st = 360 / n
            pts += arc(R, R, R * 0.8, a0, a0 + st * .3, 3) + arc(R, R, R * 0.98, a0 + st * .38, a0 + st * .62, 3) + \
                arc(R, R, R * 0.8, a0 + st * .7, a0 + st, 3)
        p.shape(pts, (217, 212, 204, 255), 4.5, grain=8)
        p.circle(R, R, R * .32, None, 3)
        p.circle(R, R, R * .12, (120, 112, 100, 255), 2.4, grain=0)
        save_plain("c1", nm, p)
    code_tag("c1", "tag-software", "THE SOFTWARE", family="marker", fs=20)
    p = Pic(150, 140, seed=241)
    p.shape([(0, 30), (150, 30), (150, 140), (0, 140)], KRAFT, 5, grain=18, fibers=True)
    p.shape([(0, 30), (20, 10), (170 - 20, 10), (150, 30)], (196, 166, 120, 255), 4, grain=10)
    p.shape([(40, 16), (110, 16), (110, 24), (40, 24)], (90, 74, 50, 255), 2.5, grain=0)
    p.text((75, 92), "VOTE", F("marker", 26), INK, anchor="mm")
    save_shadow("c1", "ballot", p, alpha=.3, blur=5, off=(4, 7))
    p = Pic(90, 50, seed=243)
    paper_card(p, 90, 50, CARD, 6)
    p.ink([(0, 0), (90, 0), (90, 50), (0, 50)], 1.4, (60, 52, 44, 110), closed=True, amp=.3)
    p.text((45, 26), "model's vote", F("hand", 14), INK, anchor="mm")
    save_plain("c1", "ballot-slip", p)
    parts_stamp("c1", "stamp-novote", 180, "--text", "NO VOTE", "--ink", "red", "--rotate", "-8", "--seed", "7")

    def mapp(p, torn):
        w, h = 340, 290
        polaroid_frame(p, w, h, 250)
        p.text((170, 42), "Claude Code", F("marker", 22), INK, anchor="mm")
        p.ink(rrect_pts(96, 26, 244, 58, 8, 3), 2.4)
        rows = ["Skills", "Subagents", "MCP", "Hooks", "Plugins"]
        for i, s in enumerate(rows):
            y = 90 + i * 32
            if s == "Hooks" and torn:
                r = random.Random(5)
                top = [(18, y - 18 + r.uniform(-3, 3)) for _ in range(1)]
                pts = [(x, y - 18 + r.uniform(-4, 4)) for x in range(18, w - 17, 8)] + \
                      [(x, y + 18 + r.uniform(-4, 4)) for x in range(w - 18, 17, -8)]
                p.fill(pts, CANVASP, grain=4)
                p.ink(pts[: len(pts) // 2], 1.4, (60, 52, 44, 140), amp=.3)
                p.ink(pts[len(pts) // 2:], 1.4, (60, 52, 44, 140), amp=.3)
                continue
            p.ink([(170, 58), (60, y)], 1.4, (38, 35, 31, 90), amp=.3)
            p.dot(52, y, 3.5)
            p.text((66, y), s, F("hand", 22), INK, anchor="lm")
        illus(p, w - 18, 244, size=12)
    for nm, t in (("map-polaroid", False), ("map-polaroid-torn", True)):
        p = Pic(340, 290, seed=245)
        mapp(p, t)
        save_shadow("c1", nm, p, alpha=.36, blur=6, hooks_y=90 + 3 * 32)
    p = Pic(300, 40, seed=247)
    r = random.Random(4)
    p.fill([(2, 4 + r.uniform(-1, 1)), (298, 3), (300, 37), (1, 36)], (255, 210, 63, 150), grain=0)
    save_plain("c1", "map-hl", p)
    p = Pic(300, 46, seed=249)
    r = random.Random(5)
    pts = [(x, r.uniform(0, 4)) for x in range(0, 301, 8)] + [(x, 46 - r.uniform(0, 4)) for x in range(300, -1, -8)]
    p.fill(pts, CARD, grain=8)
    p.fill([(6, 7), (294, 6), (295, 39), (5, 38)], (255, 210, 63, 150), grain=0)
    p.dot(36, 23, 3.5)
    p.text((50, 23), "Hooks", F("hand", 22), INK, anchor="lm")
    save_shadow("c1", "map-row", p, alpha=.3, blur=4, off=(3, 5))


# ---------------------------------------------------------------- C2
def step_block(area, name, w, h, label, seed, fs=34):
    p = Pic(w, h, seed=seed)
    p.shape([(0, 0), (w, 0), (w, h), (0, h)], KRAFT, 6, grain=18, fibers=True)
    p.ink([(30, 30), (w - 30, 30)], 2, (38, 35, 31, 90))
    for x in (60, 190, 330, 460):
        p.ink([(x, 52 if h > 120 else 40), (x + 6, h - 14)], 1.4, (120, 90, 50, 60), amp=.6)
    p.text((w / 2, min(92, h / 2 + 12)), label, F("marker", fs), INK, anchor="mm")
    save_shadow(area, name, p, alpha=.3)


def c2():
    step_block("c2", "step1", 520, 110, "ONE-OFF", 251, 30)
    step_block("c2", "step2", 520, 210, "PROJECT RULE", 253, 30)
    bubble("c2", "bubble-chat", 280, 140, ["Just this once —", "use tabs here."], 26)
    p = Pic(260, 250, seed=255)
    paper_card(p, 260, 250, CARD, 8)
    ruled(p, 6, 254, [70 + 34 * k for k in range(6)], w=1.3)
    p.ink([(28, 4), (28, 246)], 1.6, (232, 180, 168, 255), amp=.3)
    p.text((40, 32), "CLAUDE.md", F("marker", 22), INK, anchor="lm")
    save_shadow("c2", "mini-page", p, alpha=.32, blur=5, off=(4, 7))
    p = Pic(260, 250, seed=257)
    for i, s in enumerate(("- use pnpm", "- API in /server", "- prefer tabs", "- small PRs")):
        p.text((40, 66 + 34 * i), s, F("hand", 20), INK, anchor="ls")
    save_plain("c2", "mini-lines", p)
    p = Pic(160, 60, seed=259)
    p.shape([(0, 60), (8, 8), (20, 0), (140, 0), (152, 8), (160, 60)], KRAFT, 3.5, grain=16, fibers=True)
    p.text((80, 30), ".claude/", F("hand", 26), INK, anchor="mm")
    save_plain("c2", "folder-tab", p)
    p = Pic(120, 60, seed=261)
    p.shape(rrect_pts(2, 6, 118, 58, 6, 3), CARD, 3.2, grain=6)
    for r in range(3):
        for c in range(7 - (r == 2) * 2):
            x = 10 + c * 15 + r * 4
            p.ink(rrect_pts(x, 14 + r * 14, x + 11, 24 + r * 14, 2, 2), 1.4, amp=.2)
    p.ink(rrect_pts(34, 46, 86, 54, 2, 2), 1.4, amp=.2)
    save_plain("c2", "keyboard-x", p)

    def bs(on):
        q = Pic(500, 500, seed=37)
        settings_card(q, on)
        save_shadow("c2", "_x", q)
    layered("c2", "settings", SET_PARTS, bs, "episodes/07-hooks/v4/ctx/ctx-settings.png")


# ---------------------------------------------------------------- C4
ROWS = 16
ROW_H = 20.5


def board_cell(col, row):
    x0 = 24 if col == 0 else 360
    return x0, 76 + row * ROW_H, x0 + 316, 76 + row * ROW_H + ROW_H - 3


KEYROWS = {"sessionstart": (0, 0, "SessionStart"), "pretooluse": (0, 5, "PreToolUse"), "posttooluse": (0, 6, "PostToolUse"),
           "stop": (1, 1, "Stop")}
NAMED = {(0, 2): "Notification", (0, 9): "UserPromptSubmit", (1, 4): "SubagentStop", (1, 8): "PreCompact", (1, 12): "SessionEnd"}


def c4():
    p = Pic(700, 440, seed=271)
    p.fill(rrect_pts(0, 0, 700, 440, 10, 4), TERM, grain=6)
    p.text((24, 36), "DEPARTURES · EVENTS", F("mono", 22), TXT, anchor="lm")
    p.ink(rrect_pts(578, 10, 688, 64, 6, 3), 2.4, (154, 147, 138, 255), amp=.3)
    for c in range(2):
        for r in range(ROWS):
            x0, y0, x1, y1 = board_cell(c, r)
            p.rect(x0, y0, x1, y1, (54, 50, 46, 255), 3)
            p.ink([(x0 + 2, (y0 + y1) / 2), (x1 - 2, (y0 + y1) / 2)], 1, (34, 31, 28, 255), amp=.05)
    illus(p, 688, 434, dark=True, size=13)
    save_shadow("c4", "board", p, alpha=.45, blur=9)
    cells = [(c, r) for r in range(ROWS) for c in range(2) if (c, r) not in {(v[0], v[1]) for v in KEYROWS.values()}]
    rnd = random.Random(7)
    order = cells[:]
    rnd.shuffle(order)
    blocks = [order[i::9] for i in range(9)]
    f = F("mono", 18)
    shown = []
    for k in range(9):
        shown += blocks[k]
        p = Pic(700, 440, seed=273)
        for c, r in shown:
            x0, y0, x1, y1 = board_cell(c, r)
            p.rect(x0, y0, x1, y1, (74, 68, 62, 255), 3)
            p.ink([(x0 + 2, (y0 + y1) / 2), (x1 - 2, (y0 + y1) / 2)], 1, (40, 37, 33, 255), amp=.05)
            if (c, r) in NAMED:
                p.text((x0 + 12, (y0 + y1) / 2 + 1), NAMED[(c, r)], f, TXT, anchor="lm")
            else:
                for j in range(int((x1 - x0 - 24) / 16)):
                    xx = x0 + 12 + j * 16
                    p.ink([(xx + 3, y0 + 4), (xx + 3, y1 - 4)], 1, (96, 90, 82, 255), amp=.05)
        save_plain("c4", f"flaps-{k}", p)
    for k, (c, r, s) in KEYROWS.items():
        x0, y0, x1, y1 = board_cell(c, r)
        p = Pic(316, ROW_H - 3, seed=275)
        p.rect(0, 0, 316, ROW_H - 3, (74, 68, 62, 255), 3)
        p.text((12, (ROW_H - 3) / 2 + 1), s, f, TXT, anchor="lm")
        save_plain("c4", f"row-{k}", p, cell=[x0, y0])

    def checkin(p):
        p.shape([(0, 96), (320, 96), (320, 250), (0, 250)], KRAFT, 5, grain=18, fibers=True)
        p.shape([(-4, 84), (324, 84), (324, 98), (-4, 98)], CARD, 4, grain=6)
        p.ink([(20, 130), (300, 130)], 2, (38, 35, 31, 80))
        p.text((160, 190), "CHECK-IN", F("inter7", 22), (38, 35, 31, 200), anchor="mm")
        p.shape([(30, 64), (120, 64), (120, 84), (30, 84)], (200, 194, 184, 255), 3.5, grain=0)  # 行李秤
        p.ink(rrect_pts(40, 30, 110, 62, 6, 3), 3, )
        p.ink([(75, 46), (92, 38)], 2.4)
        p.shape(arc(250, 80, 22, 180, 360, 20), NEWS, 3.5, grain=0)  # 小桌铃
        p.dot(250, 54, 4)
    p = Pic(320, 250, seed=277)
    checkin(p)
    save_diecut("c4", "checkin", p)
    for nm, s in (("sessionstart", "SessionStart"), ("pretooluse", "PreToolUse"), ("posttooluse", "PostToolUse"), ("stop", "Stop")):
        code_tag("c4", f"tag-{nm}", s)
    ticket("c4", "pass-begin", "BEGIN", w=90, h=50, fs=16, family="mono")
    ticket("c4", "pass-resume", "RESUME", w=90, h=50, fs=14, family="mono")
    GRA = (207, 200, 190, 255)
    p = Pic(300, 420, seed=279)
    p.shape([(0, 40), (300, 40), (300, 420), (260, 420), (260, 100), (40, 100), (40, 420), (0, 420)], GRA, 5.5, grain=8)
    p.ink([(10, 70), (290, 70)], 2, (38, 35, 31, 80))
    for q in ((20, 120), (20, 400), (280, 120), (280, 400)):
        p.circle(*q, 4, (230, 226, 218, 255), 1.6, grain=0)
    p.shape(rrect_pts(130, 14, 170, 40, 6, 3), (240, 236, 226, 255), 3.5, grain=0)
    p.circle(150, 27, 6, (200, 190, 170, 255), 2, grain=0)
    save_shadow("c4", "arch", p, alpha=.32)
    ticket("c4", "ticket-bash", "Bash", w=110, h=56, fs=22, family="mono")

    def plane(p, w, h):
        body = [(0, h * .55), (w, h * .2), (w * .35, h * .95)]
        p.shape(body, CARD, 2.4, grain=4)
        p.ink([(0, h * .55), (w * .42, h * .62), (w, h * .2)], 1.8, amp=.2)
        for x in range(8, int(w), 8):
            p.ink([(x, h * .25), (x, h * .9)], .6, (130, 160, 190, 90), amp=.1)
    p = Pic(70, 40, seed=281)
    plane(p, 70, 40)
    save_plain("c4", "plane-mini", p)
    p = Pic(300, 200, seed=283)
    p.shape([(-4, 0), (304, 0), (304, 18), (-4, 18)], CARD, 4.5, grain=6)
    p.shape([(10, 18), (290, 18), (290, 200), (10, 200)], KRAFT, 5, grain=18, fibers=True)
    p.ink([(24, 50), (276, 50)], 2, (38, 35, 31, 80))
    p.shape(rrect_pts(220, -14, 280, 0, 4, 2), (90, 74, 70, 255), 3, grain=0)  # 印台
    p.text((150, 140), "CUSTOMS", F("inter7", 20), (38, 35, 31, 200), anchor="mm")
    save_shadow("c4", "customs", p, alpha=.3)
    p = Pic(300, 420, seed=285)
    p.shape([(0, 0), (300, 0), (300, 60), (0, 60)], GRA, 5, grain=8)
    p.shape(rrect_pts(90, 12, 210, 48, 6, 3), (245, 241, 232, 255), 3.5, grain=0)  # 空白小灯箱
    p.shape([(20, 60), (280, 60), (280, 420), (20, 420)], KRAFT, 5.5, grain=18, fibers=True)
    p.ink(rrect_pts(50, 90, 250, 230, 6, 3), 2.6, (38, 35, 31, 120))
    p.ink(rrect_pts(50, 260, 250, 400, 6, 3), 2.6, (38, 35, 31, 120))
    p.circle(250, 250, 9, (200, 194, 184, 255), 3, grain=0)
    save_shadow("c4", "exit", p, alpha=.32)
    p = Pic(140, 100, seed=287)
    p.shape([(0, 14), (50, 14), (58, 2), (100, 2), (106, 14), (140, 14), (140, 100), (0, 100)], KRAFT, 4, grain=16, fibers=True)
    p.ink([(0, 30), (140, 30)], 2, (38, 35, 31, 100))
    p.text((70, 66), "work", F("hand", 22), INK, anchor="mm")
    save_shadow("c4", "folder", p, alpha=.3, blur=5, off=(4, 7))

    def c3mini(p):
        p.circle(30, 34, 20, CARD, 3)  # 闹钟
        p.ink([(30, 34), (30, 22)], 2.5)
        p.ink([(30, 34), (38, 40)], 2.5)
        for bx in (14, 46):
            p.circle(bx, 14, 7, NEWS, 2.2, grain=0)
        p.ink([(30, 54), (30, 80)], 2.5)
        p.shape([(60, 20), (104, 20), (88, 48), (88, 62), (76, 62), (76, 48)], NEWS, 2.6, grain=0)  # 漏斗
        p.shape(rrect_pts(112, 22, 154, 70, 4, 2), KTAG, 2.6, grain=0)  # 终端
        p.fill(rrect_pts(116, 26, 150, 50, 3, 2), DARK, grain=0)
        p.ink([(110, 74), (156, 74)], 2.6)
        p.ink([(0, 84), (160, 84)], 2)
    p = Pic(160, 90, seed=289)
    c3mini(p)
    save_diecut("c4", "c3-mini", p, term=[133, 38])
    for i in (1, 2):
        p = Pic(70, 90, seed=290 + i)
        p.ink([(6, 0), (6, 90)], 4)
        p.shape([(8, 4), (66, 10), (62, 48), (8, 44)], YEL, 3.2, grain=6)
        p.text((36, 26), f"#{i}", F("marker", 22), INK, anchor="mm")
        save_plain("c4", f"flag-{i}", p)
    for nm, col in (("lamp-off", (230, 224, 210, 255)), ("lamp-on", YEL)):
        p = Pic(26, 26, seed=293)
        p.circle(13, 13, 11, col, 2.6, grain=0)
        if nm == "lamp-on":
            p.dot(10, 10, 3, (255, 245, 210, 255))
        save_plain("c4", nm, p)
    for nm, s in (("t-auth", "auth.ts"), ("t-readme", "README.md"), ("t-api", "api.ts"), ("t-logo", "logo.png"), ("t-util", "util.ts")):
        ticket("c4", nm, s, w=90, h=44, fs=14 if len(s) > 7 else 16, family="mono", hole=False)
    p = Pic(120, 120, seed=295)
    p.ink([(78, 78), (114, 114)], 10)
    p.circle(50, 50, 40, (225, 230, 230, 120), 7, grain=0)
    p.ink(arc(50, 50, 28, 200, 250, 10), 3, (255, 255, 255, 220))
    save_plain("c4", "magnifier", p)

    def bst(on):
        q = Pic(700, 110, seed=101)
        plugstrip(q, on)
        save_diecut("c4", "_y", q)
    layered("c4", "strip", STRIP_PARTS, bst, "episodes/07-hooks/v4/ctx/ctx-strip.png")


# ---------------------------------------------------------------- C6
def c6():
    p = Pic(520, 540, seed=301)
    pos = blog_page(p, 520, 540, 28, 15, 19, 40, 32, 150, BLOG, draw_lines=False)
    save_shadow("c6", "blog-base", p, alpha=.36, lines=pos, nots=[i for i, s in enumerate(BLOG) if s.startswith("It's not")])
    for i in range(10):
        q = Pic(520, 540, seed=301)
        blog_page(q, 520, 540, 28, 15, 19, 40, 32, 150, BLOG, on=lambda k, i=i: k == f"line-{i + 1:02d}")
        q.im = q.im  # 只有这一行
        p2 = Pic(520, 540, seed=1)
        p2.im = q.im
        out = Image.new("RGBA", (round((520 + 2 * SH_PAD) * K), round((540 + 2 * SH_PAD) * K)), CLEAR)
        out.alpha_composite(p2.out(), (SH_PAD * K, SH_PAD * K))
        record("c6", f"blog-line-{i + 1:02d}", out, SH_PAD, SH_PAD, 520, 540)
    kt("c6", "tag-ai", 200, 70, "reads like AI", 24)
    p = Pic(200, 40, seed=303)
    p.shape(rrect_pts(0, 8, 200, 32, 10, 3), (170, 130, 84, 255), 4, grain=14, fibers=True)
    for x in (4, 196):
        p.circle(x, 20, 9, (140, 104, 64, 255), 3, grain=0)
    save_plain("c6", "scroll-roll", p)
    p = Pic(180, 480, seed=305)
    p.fill(cut_edge(180, 480, 305, jag=2), CARD, grain=8)
    r = random.Random(9)
    lines = ["Don't say", "'it's not A…'", "Don't open with", "a question", "Don't use", "'delve'", "Don't …", "Don't …", "Don't …"]
    for i, s in enumerate(lines):
        p.text((14 + r.uniform(-2, 6) * i / 3, 30 + 50 * i), s, F("hand", 20), INK, anchor="lm", rotate=r.uniform(-2, 2) * (1 + i / 3))
    save_plain("c6", "scroll-paper", p)
    term_screen("c6", "req-card", 940, 420, "request to Claude Code", 307)
    rq = ["Add a hook.", "Whenever you finish a blog post", "and are about to stop,", "start an agent. It reads the post and uses",
          "a humanizer skill to check for AI-sounding writing.", "Send back flagged paragraphs and reasons.", "Keep revising until it passes."]
    for i, s in enumerate(rq):
        mono_line("c6", f"req-l{i + 1}", s, 25, TXT)
    pic, _ = run_line([rq[6]], 25, INK, "mono", pad=4)
    bg = Pic(pic.w, pic.h, seed=3)
    L = bg.layer()
    r = random.Random(4)
    ImageDraw.Draw(L).polygon(Pic.P([(r.uniform(0, 2), 4), (pic.w - 2, 3), (pic.w, pic.h - 3), (1, pic.h - 4)]), fill=YEL)
    bg.im.alpha_composite(L)
    bg.im.alpha_composite(pic.im)
    save_plain("c6", "hl-keep", bg)

    def proj(p, top):
        p.shape([(16, top + 30), (16, top + 58), (52, top + 58), (52, top + 30), (36, top + 30), (32, top + 25), (16, top + 25)], KRAFT, 2.4, grain=0)
    kt("c6", "tag-project", 200, 90, "PROJECT", 28, family="marker", extra_draw=proj, tx=122)
    p = Pic(280, 140, seed=309)
    p.fill(cut_edge(280, 140, 309, amp=.8, step=40), METAL, grain=8)
    p.ink(rrect_pts(8, 8, 272, 132, 8, 3), 3)
    for i, lab in enumerate(("WHEN", "WHICH", "WHAT")):
        p.text((22, 34 + i * 38), lab, F("marker", 20), INK, anchor="lm")
    p.ink([(104, 72), (134, 72)], 2.4, MUTED, amp=.3)
    save_shadow("c6", "plate", p, alpha=.36)
    p = Pic(70, 80, seed=311)
    col = (200, 95, 70, 235)
    p.ink([(18, 70), (18, 14), (52, 14), (52, 70)], 3.5, col)
    p.ink([(10, 70), (60, 70)], 3, col)
    p.dot(45, 44, 3, col)
    p.ink(rrect_pts(4, 4, 66, 76, 8, 3), 2.6, col)
    save_plain("c6", "stamp-exit", p)
    p = Pic(80, 60, seed=313)
    plug_draw(p, 40, 2, "command", fs=11, wd=74, ht=42)
    save_plain("c6", "plug-cmd", p)

    def booth(p):
        p.shape([(10, 60), (330, 60), (330, 470), (10, 470)], CARD, 6, grain=10)
        for i in range(8):  # 条纹雨棚
            x = i * 42.5
            p.fill([(x, 10), (x + 42.5, 10), (x + 46, 60), (x - 4 + (i == 0) * 4, 60)], KRAFT if i % 2 else NEWS, grain=10)
        p.ink([(0, 10), (340, 10), (346, 60), (-6, 60), (0, 10)], 5)
        p.fill([(40, 140), (300, 140), (300, 290), (40, 290)], (220, 230, 232, 255), grain=4)
        p.ink([(40, 140), (300, 140), (300, 290), (40, 290)], 4.5, closed=True)
        p.ink([(70, 160), (110, 140)], 2.4, (255, 255, 255, 220))
        p.shape([(220, 320), (300, 320), (300, 470), (220, 470)], NEWS, 4, grain=8)  # 门
        p.circle(232, 400, 4, None, 2)
        p.shape([(150, 330), (200, 330), (206, 344), (144, 344)], (110, 110, 130, 255), 3, grain=0)  # 守卫帽
        p.fill(arc(175, 330, 22, 180, 360, 16), (110, 110, 130, 255), grain=0)
        p.ink(arc(175, 330, 22, 180, 360, 16), 3)
    p = Pic(340, 470, seed=315)
    booth(p)
    save_diecut("c6", "booth", p)
    p = Pic(160, 200, seed=317)
    p.shape(rrect_pts(0, 10, 160, 200, 8, 3), KRAFT, 4, grain=16, fibers=True)
    p.fill([(12, 26), (148, 26), (148, 192), (12, 192)], CARD, grain=6)
    p.shape(rrect_pts(50, 0, 110, 22, 5, 2), (170, 164, 156, 255), 3, grain=0)
    p.text((80, 42), "ATTENDANCE", F("inter7", 16), INK, anchor="mm")
    save_shadow("c6", "clipboard", p, alpha=.32, blur=5, off=(4, 7))
    mono_line("c6", "clip-l1", "changed & not passed:", 17, INK, family="hand")
    mono_line("c6", "clip-l2", "§box§ hooks-guide.md", 17, INK, family="hand")
    mono_line("c6", "clip-l3", "§v§ intro.md", 17, INK, family="hand")

    def bench(p):
        wig = arc(260, 110, 80, 180, 360, 30) + [(340, 170), (180, 170)]
        p.shape(wig, (138, 129, 120, 255), 4.5, grain=8)
        for k in range(6):
            p.ink(arc(196 + k * 26, 150, 12, 0, 180, 10), 2.4, (80, 74, 66, 255))
        p.shape([(0, 170), (520, 170), (520, 470), (0, 470)], KRAFT, 6, grain=18, fibers=True)
        p.shape([(-8, 160), (528, 160), (528, 184), (-8, 184)], (196, 166, 120, 255), 5, grain=10)
        for y in (240, 310, 380):
            p.ink([(16, y), (504, y)], 2, (38, 35, 31, 80))
        p.text((260, 214), "· COURT ·", F("inter7", 18), (38, 35, 31, 170), anchor="mm")
    p = Pic(520, 470, seed=319)
    bench(p)
    save_diecut("c6", "bench", p)
    p = Pic(140, 90, seed=321)
    p.ink([(8, 80), (84, 34)], 8)
    p.shape(rrect_pts(70, 4, 136, 50, 10, 3), (196, 166, 120, 255), 4, grain=8)
    p.ink([(86, 6), (86, 48)], 2, (38, 35, 31, 120))
    p.ink([(120, 6), (120, 48)], 2, (38, 35, 31, 120))
    save_plain("c6", "gavel", p)
    code_tag("c6", "tag-guard", "THE GUARD", fs=17)
    code_tag("c6", "tag-judge", "THE JUDGE", fs=17)
    kt("c6", "tag-taste", 150, 70, "TASTE", 28, family="marker")
    kt("c6", "tag-rule", 150, 70, "RULE", 28, family="marker")
    p = Pic(1000, 600, seed=323)
    p.shape([(0, 0), (1000, 0), (1000, 600), (0, 600)], (150, 112, 72, 255), 6, grain=14, fibers=True)
    p.shape([(26, 26), (974, 26), (974, 574), (26, 574)], KRAFT, 4, grain=22, fibers=True)
    r = random.Random(3)
    for _ in range(40):
        x, y = r.uniform(40, 960), r.uniform(40, 560)
        p.dot(x, y, r.uniform(1, 2.2), (120, 90, 50, 120))
    save_shadow("c6", "wall", p, alpha=.32)
    big = dict(title_fs=21, sub_fs=12, body_fs=15.5, lh=34, x0=26, y0=128)
    for nm, ls in (("blog-big", BLOG), ("blog-big-rev", BLOG_REV)):
        p = Pic(420, 520, seed=325)
        pos = blog_page(p, 420, 520, big["title_fs"], big["sub_fs"], big["body_fs"], big["lh"], big["x0"], big["y0"], ls)
        save_shadow("c6", nm, p, alpha=.34, lines=pos, nots=[i for i, s in enumerate(BLOG) if s.startswith("It's not")])
    p = Pic(200, 90, seed=327)
    p.fill(cut_edge(200, 90, 327, jag=2.4), NEWS, grain=16, fibers=True)
    p.text((18, 32), "ROUND", F("marker", 28), INK, anchor="lm")
    save_shadow("c6", "round", p)
    p = Pic(120, 180, seed=329)
    p.shape([(0, 0), (120, 0), (120, 26), (0, 26)], GRA2 := (207, 200, 190, 255), 3.5, grain=6)
    p.shape([(8, 26), (112, 26), (112, 180), (8, 180)], KRAFT, 4, grain=14, fibers=True)
    p.circle(98, 104, 5, (200, 194, 184, 255), 2, grain=0)
    p.text((60, 13), "EXIT", F("inter7", 12), INK, anchor="mm")
    save_shadow("c6", "door-mini", p, alpha=.3, blur=5, off=(4, 7))
    parts_stamp("c6", "stamp-fail", 200, "--text", "FAIL", "--ink", "red", "--rotate", "-9", "--seed", "11")
    parts_stamp("c6", "stamp-pass", 200, "--text", "PASS", "--ink", "navy", "--rotate", "6", "--seed", "12")
    p = Pic(110, 110, seed=331)
    r = random.Random(11)
    blob = [(55 + (48 + r.uniform(-5, 4)) * math.cos(math.radians(a)), 55 + (48 + r.uniform(-5, 4)) * math.sin(math.radians(a))) for a in range(0, 360, 12)]
    p.fill(blob, (168, 71, 58, 255), grain=10)
    p.ink(blob, 2.4, (120, 46, 36, 255), closed=True, amp=.5)
    p.ink(arc(55, 55, 30, 0, 360, 30), 3, (200, 110, 96, 255), amp=.4)
    p.text((55, 56), "OK", F("inter7", 22), (210, 130, 116, 255), anchor="mm")
    save_shadow("c6", "seal", p, alpha=.32, blur=4, off=(3, 5))

    def review(p):
        polaroid_frame(p, 240, 200, 150)
        page = [(30, 40), (82, 36), (86, 118), (34, 122)]
        p.shape(page, CARD, 2.6, grain=4)
        for i in range(4):
            p.ink([(40, 54 + i * 15), (74, 52 + i * 15)], 1.6, (120, 112, 100, 200), amp=.2)
        p.shape(rrect_pts(162, 52, 212, 104, 10, 3), NEWS, 3, grain=0)  # 机器人
        p.dot(178, 74, 4)
        p.dot(196, 74, 4)
        p.ink([(180, 92), (194, 92)], 2.4)
        p.ink([(187, 52), (187, 38)], 2.4)
        p.dot(187, 36, 4, CORAL)
        p.ink([(170, 104), (166, 126)], 3)
        p.ink([(204, 104), (208, 126)], 3)
        cap, _ = run_line(["Stop hook ", ("->",), " second model review"], 15, INK, "hand", pad=2)
        p.im.alpha_composite(cap.im, (round((120 - cap.w / 2) * D), round((176 - cap.h / 2) * D)))
    p = Pic(240, 200, seed=333)
    review(p)
    save_shadow("c6", "polaroid-review", p, alpha=.36, blur=6, arrow=[[92, 80], [156, 80]], cap=[24, 186, 216])
    p = Pic(70, 70, seed=335)
    p.circle(35, 35, 32, CARD, 3.5, grain=6)
    p.shape([(26, 20), (52, 35), (26, 50)], None, 4)
    save_diecut("c6", "play", p)


# ---------------------------------------------------------------- C7
def c7():
    def tree(p):
        p.ink(bez((200, 640), (210, 460), (190, 320), (215, 200)), 18)
        p.ink(bez((206, 330), (250, 280), (300, 260), (340, 230)), 9)
        p.ink(bez((200, 380), (160, 330), (110, 310), (80, 290)), 8)
        crown = bez((40, 210), (10, 110), (120, 20), (200, 50)) + bez((200, 50), (280, 0), (400, 60), (370, 160))[1:] + \
            bez((370, 160), (410, 240), (320, 300), (250, 270))[1:] + bez((250, 270), (190, 310), (60, 300), (40, 210))[1:]
        p.shape(crown, NEWS, 6, grain=16, fibers=True)
        for q in ((120, 120), (230, 100), (300, 190), (160, 220)):
            p.ink(arc(*q, 22, 200, 320, 10), 2.2, (38, 35, 31, 100))
    p = Pic(400, 640, seed=341)
    tree(p)
    save_diecut("c7", "tree", p)

    def door(p, w=360, h=600):
        p.shape([(0, 0), (w, 0), (w, h), (0, h)], (230, 224, 212, 255), 6, grain=8)
        p.shape([(20, 20), (w - 20, 20), (w - 20, h), (20, h)], CARD, 5, grain=8)
        p.ink(rrect_pts(50, 50, w - 50, 280, 6, 3), 3.4, (38, 35, 31, 150))
        p.ink(rrect_pts(50, 320, w - 50, h - 40, 6, 3), 3.4, (38, 35, 31, 150))
        p.dot(w - 52, 310, 11)
    p = Pic(360, 600, seed=343)
    door(p)
    save_diecut("c7", "door", p)
    p = Pic(70, 110, seed=345)
    p.shape(rrect_pts(0, 0, 70, 110, 14, 4), CARD, 5, grain=6)
    p.circle(35, 60, 18, KRAFT, 4.5, grain=8)
    save_plain("c7", "bell", p)
    for i, m in enumerate(("JAN", "APR", "AUG")):
        p = Pic(150, 170, seed=347)
        p.shape([(6, 22), (144, 22), (150, 170), (0, 170)], CARD, 4.5, grain=6)
        p.fill([(6, 22), (144, 22), (144, 64), (6, 64)], (220, 160, 140, 255), grain=6)
        for x in (40, 110):
            p.ink([(x, 6), (x, 34)], 5)
        p.text((75, 46), m, F("marker", 30), INK, anchor="mm")
        for r_ in range(3):
            for c in range(5):
                p.ink(rrect_pts(16 + c * 24, 82 + r_ * 26, 34 + c * 24, 98 + r_ * 26, 2, 2), 1.4, (38, 35, 31, 140), amp=.2)
        save_shadow("c7", f"cal-{i + 1}", p, alpha=.3, blur=5, off=(4, 7))
    for nm, n, s in (("tag-scope", 1, "scope"), ("tag-stop", 2, "stop")):
        kt("c7", nm, 120, 60, s, 24, extra_draw=lambda p, top, n=n: circled(p, 24, top + 26, 11, n), tx=72)
    for i, (nm, sk) in enumerate((("leaf-a", 0), ("leaf-b", 1), ("leaf-c", 2))):
        p = Pic(50, 40, seed=351 + i)
        bulge = (14, 18, 22)[i]
        pts = bez((2, 20), (14, 20 - bulge), (38, 20 - bulge), (48, 20)) + bez((48, 20), (38, 20 + bulge), (14, 20 + bulge), (2, 20))[1:]
        p.shape(pts, (KRAFT, (200, 160, 100, 255), (220, 180, 120, 255))[i], 2.8, grain=6)
        p.ink([(2, 20), (46, 20)], 1.6)
        save_plain("c7", nm, p)
    p = Pic(120, 140, seed=355)
    p.shape([(4, 20), (116, 20), (72, 86), (72, 130), (48, 130), (48, 86)], NEWS, 4.5, grain=12, fibers=True)
    p.shape([(0, 6), (120, 6), (116, 22), (4, 22)], KRAFT, 4, grain=10)
    p.ink([(30, 46), (90, 46)], 2.4, (38, 35, 31, 140), dash=(8, 7))
    save_diecut("c7", "funnel-mini", p)

    def c5mini(p):
        p.ink([(20, 62), (20, 14), (64, 14), (64, 62)], 3)
        p.ink([(6, 62), (154, 62)], 3.4)
        p.ink([(6, 70), (154, 70)], 2)
        p.fill([(96, 36), (130, 36), (130, 60), (96, 60)], CARD, grain=0)
        p.ink([(96, 36), (130, 36), (130, 60), (96, 60)], 2, closed=True)
    p = Pic(160, 100, seed=357)
    c5mini(p)
    pic, _ = run_line(["Bash ", ("->",), " git commit"], 16, INK, "hand", pad=2)
    p.im.alpha_composite(pic.im, (round((80 - pic.w / 2) * D), round(74 * D)))
    save_diecut("c7", "c5-mini", p)
    # 旋转门：后半圈、门扇四帧、前半圈玻璃，360×600，中轴 x=180
    p = Pic(360, 600, seed=359)
    p.shape([(0, 0), (360, 0), (360, 40), (0, 40)], (207, 200, 190, 255), 5, grain=8)
    p.ink([(10, 40), (10, 600)], 6)
    p.ink([(350, 40), (350, 600)], 6)
    p.fill(arc(180, 584, 172, 0, 360, 60, ry=18), (230, 224, 212, 255), grain=6)
    p.ink(arc(180, 584, 172, 180, 360, 40, ry=18), 3, (38, 35, 31, 140))
    save_shadow("c7", "rev-back", p, alpha=.3)
    for k in range(4):
        p = Pic(360, 600, seed=361 + k)
        p.ink([(180, 44), (180, 586)], 7)
        for j in range(4):
            a = math.radians(k * 22.5 + j * 90 + 10)
            x = 180 + 160 * math.cos(a)
            front = math.sin(a) > 0
            if abs(x - 180) < 6:
                continue
            col = (236, 240, 238, 230) if front else (214, 222, 222, 180)
            p.fill([(180, 60), (x, 60), (x, 570), (180, 570)], col, grain=0)
            p.ink([(180, 60), (x, 60), (x, 570), (180, 570)], 4 if front else 2.6, INK if front else (38, 35, 31, 140), closed=True, amp=.4)
        save_plain("c7", f"rev-wing-{k}", p)
    p = Pic(360, 600, seed=365)
    p.fill([(12, 44), (348, 44), (348, 590), (12, 590)], (220, 232, 236, 70), grain=0)
    p.ink(arc(180, 584, 170, 0, 180, 40, ry=18), 4)
    p.ink(arc(180, 46, 170, 0, 180, 40, ry=14), 3)
    p.ink([(60, 140), (110, 90)], 3, (255, 255, 255, 200))
    p.ink([(270, 300), (320, 250)], 3, (255, 255, 255, 200))
    save_plain("c7", "rev-front", p)
    p = Pic(50, 70, seed=367)
    cur = [(10, 2), (10, 44), (20, 34), (28, 50), (34, 47), (27, 32), (40, 32)]
    p.shape(cur, CARD, 3, grain=0)
    p.dot(16, 22, 2.6)
    p.dot(23, 24, 2.6)
    p.ink([(18, 46), (14, 66)], 2.6)
    p.ink([(26, 50), (30, 66)], 2.6)
    p.ink([(10, 66), (16, 66)], 2.6)
    p.ink([(28, 66), (34, 66)], 2.6)
    save_plain("c7", "cursor", p)
    p = Pic(130, 210, seed=369)
    p.shape(rrect_pts(0, 60, 60, 210, 6, 3), (207, 200, 190, 255), 4.5, grain=8)
    p.ink([(60, 100), (128, 90)], 6)
    p.ink([(60, 120), (124, 130)], 6)
    p.ink([(60, 140), (110, 170)], 6)
    p.fill(arc(30, 100, 16, 0, 360, 20), (168, 71, 58, 255), grain=6)
    p.ink(arc(30, 100, 16, 0, 360, 20), 2, (120, 46, 36, 255))
    p.ink([(0, 30), (60, 30)], 4)
    p.text((30, 20), "PASS", F("inter7", 12), INK, anchor="mm")
    save_shadow("c7", "gate", p, alpha=.3, blur=5, off=(4, 7))
    for nm, seal in (("page-sealed", True), ("page-plain", False)):
        p = Pic(90, 110, seed=371)
        p.shape([(4, 4), (70, 4), (86, 20), (86, 106), (4, 106)], CARD, 3, grain=4)
        for i in range(5):
            p.ink([(14, 26 + i * 14), (72 - (i % 2) * 18, 26 + i * 14)], 1.6, (120, 112, 100, 200), amp=.2)
        if seal:
            p.fill(arc(66, 88, 15, 0, 360, 20), (168, 71, 58, 255), grain=6)
            p.ink(arc(66, 88, 15, 0, 360, 20), 2, (120, 46, 36, 255))
        save_shadow("c7", nm, p, alpha=.3, blur=4, off=(3, 5))
    p = Pic(180, 60, seed=373)
    p.shape([(0, 14), (180, 14), (180, 60), (0, 60)], CARD, 3.5, grain=4)
    for i in range(3):
        p.ink([(i * 60, 14), (i * 60, 60)], 3)
        p.text((i * 60 + 30, 8), str(i + 1), F("inter7", 11), INK, anchor="mm")
    save_plain("c7", "counter", p, boxes=[[30 + 60 * i, 37] for i in range(3)])
    for nm, op in (("side-closed", False), ("side-open", True)):
        p = Pic(110, 200, seed=375)
        p.shape([(0, 0), (110, 0), (110, 200), (0, 200)], (207, 200, 190, 255), 4.5, grain=8)
        if op:
            p.fill([(10, 10), (100, 10), (100, 200), (10, 200)], (150, 140, 128, 255), grain=8)
            p.shape([(100, 10), (130, 0), (130, 214), (100, 200)], CARD, 3.5, grain=4)
        else:
            p.shape([(10, 10), (100, 10), (100, 200), (10, 200)], CARD, 3.5, grain=4)
            p.dot(88, 110, 5)
        save_plain("c7", nm, p)
    p = Pic(120, 80, seed=377)
    p.shape([(0, 22), (40, 22), (40, 64), (0, 64)], (47, 75, 124, 200), 3, grain=6)  # 袖口
    hand = [(40, 26), (90, 22), (112, 30), (110, 40), (86, 40), (104, 48), (100, 58), (80, 56), (76, 66), (40, 62)]
    p.shape(hand, (246, 230, 214, 255), 3, grain=4)
    p.ink([(86, 40), (60, 44)], 1.6, (38, 35, 31, 140))
    save_plain("c7", "hand", p)


# ---------------------------------------------------------------- C8
def c8():
    for nm, lab in (("pedestal-cc", "Claude Code"), ("pedestal-codex", "Codex")):
        p = Pic(340, 160, seed=zlib.crc32(nm.encode()) % 997)
        p.shape([(20, 0), (320, 0), (340, 30), (0, 30)], (196, 166, 120, 255), 5, grain=14)
        p.shape([(0, 30), (340, 30), (340, 160), (0, 160)], KRAFT, 5.5, grain=18, fibers=True)
        p.shape(rrect_pts(70, 62, 270, 128, 6, 3), CARD, 3.5, grain=4)
        p.text((170, 96), lab, F("marker", 28), INK, anchor="mm")
        save_shadow("c8", nm, p, alpha=.3)
    p = Pic(220, 150, seed=381)
    paper_card(p, 220, 150, CARD, 8)
    for i, s in enumerate(['{ "hooks": {', '  "PostToolUse": [', '   { "matcher":', '     "Edit|Write",', '     … } ] } }']):
        p.text((14, 22 + i * 25), s, F("mono", 16), (80, 74, 66, 255), anchor="lm")
    save_shadow("c8", "json-card", p, alpha=.34, blur=5, off=(4, 7))
    for nm, n, s in (("tag-events", 1, "events"), ("tag-handlers", 2, "handlers")):
        kt("c8", nm, 200, 60, s, 22, family="marker", extra_draw=lambda p, top, n=n: circled(p, 30, top + 26, 12, n), tx=114)
    for nm, nb, hh in (("stack-cc", 4, 95), ("stack-cx", 2, 65)):
        nc = 8 if nm == "stack-cc" else 6
        for b in range(nb):
            p = Pic(280, hh, seed=383 + b + nb)
            r = random.Random(b * 7 + nb)
            step = (hh - 8) / nc
            for i in range(nc):
                y = hh - 8 - i * step
                dx = r.uniform(-6, 6)
                p.shape([(4 + dx, y - step), (272 + dx, y - step), (272 + dx, y + 4), (4 + dx, y + 4)],
                        CARD if i % 2 else KTAG, 2.6, grain=4)
            save_plain("c8", f"{nm}-{b + 1}", p)
    for nm, s in (("card-pre-cc", "PreToolUse"), ("card-stop-cc", "Stop"), ("card-pre-cx", "PreToolUse"), ("card-stop-cx", "Stop")):
        ticket("c8", nm, s, w=220, h=52, fs=20, family="mono", hole=False)
    bubble("c8", "bubble-moment", 260, 110, "when a post is done…", 24, tail="lr")
    p = Pic(120, 90, seed=387)
    p.shape(rrect_pts(0, 0, 120, 90, 12, 4), CARD, 4.5, grain=6)
    p.fill(rrect_pts(40, 18, 80, 54, 6, 3), (90, 84, 76, 255), grain=0)
    p.ink([(52, 28), (52, 44)], 3.5, CARD)
    p.ink([(68, 28), (68, 44)], 3.5, CARD)
    p.text((60, 72), "command", F("hand", 18), INK, anchor="mm")
    save_shadow("c8", "socket", p, alpha=.3, blur=5, off=(4, 7))
    p = Pic(160, 110, seed=389)
    plug_draw(p, 60, 4, "command", fs=15, wd=90, ht=56)
    p.ink(bez((100, 20), (130, 10), (140, 40), (130, 60)), 2, INK)
    p.fill([(104, 62), (156, 58), (158, 104), (106, 106)], KTAG, grain=8)
    p.ink([(104, 62), (156, 58), (158, 104), (106, 106)], 1.6, (120, 96, 60, 170), closed=True, amp=.3)
    p.text((131, 76), "#2 writing", F("hand", 12), INK, anchor="mm")
    p.text((131, 94), "hook", F("hand", 12), INK, anchor="mm")
    save_plain("c8", "plug-writing", p)
    for nm, on in (("bulb-off", False), ("bulb-on", True)):
        p = Pic(80, 120, seed=391)
        if on:
            p.fill(arc(40, 46, 38, 0, 360, 30), (255, 240, 200, 170), grain=0)
            for a in (200, 240, 270, 300, 340):
                ra = math.radians(a)
                p.ink([(40 + 30 * math.cos(ra), 46 + 30 * math.sin(ra)), (40 + 38 * math.cos(ra), 46 + 38 * math.sin(ra))], 3, CORAL)
        p.shape(arc(40, 44, 24, 150, 390, 30) + [(52, 74), (28, 74)], (255, 246, 214, 255) if on else CARD, 4, grain=0)
        p.shape([(28, 76), (52, 76), (50, 100), (30, 100)], (190, 184, 174, 255), 3.5, grain=0)
        for y in (84, 92):
            p.ink([(30, y), (50, y)], 1.6)
        p.ink([(34, 58), (40, 48), (46, 58)], 2, (38, 35, 31, 160))
        save_plain("c8", nm, p)
    kt("c8", "tag-skill", 90, 44, "skill", 18, hang=False)
    p = Pic(200, 180, seed=393)
    p.fill(cut_edge(200, 180, 393, amp=1.0, step=30), STICKY, grain=12)
    p.text((100, 70), "describe", F("hand", 28), INK, anchor="mm")
    p.text((100, 112), "the problem", F("hand", 28), INK, anchor="mm")
    save_diecut("c8", "sticky-problem", p)
    p = Pic(260, 200, seed=395)
    for k in range(3):
        o_ = 12 * (2 - k)
        paper_card(p, 260, 200, CARD, 6)
        pts = [(o_, o_), (260 - 24 + o_ - 12, o_), (260 - 24 + o_ - 12, 200 - 24 + o_ - 12), (o_, 200 - 24 + o_ - 12)]
        p.fill(pts, CARD, grain=4)
        p.ink(pts, 2, (60, 52, 44, 140), closed=True, amp=.3)
    for i, s in enumerate(['"hooks": {', '  "PostToolUse": [{', '    "matcher": "Edit",', '    "hooks": [{', '      "type": "command",', '      … }]}]}']):
        p.text((34, 44 + i * 22), s, F("mono", 14), (80, 74, 66, 255), anchor="lm")
    save_shadow("c8", "config-stack", p, alpha=.3, blur=5, off=(4, 7))


# ---------------------------------------------------------------- 结尾
def end():
    for i, (s, col) in enumerate((("§dot§ hook  PostToolUse §->§ npm test", TXT), ("§v§ 14 tests passed", YEL), ("§v§ Done. 2 files changed.", TXT))):
        pic, xs = mono_line("end", f"term-e{i + 1}", s, 30, col)
        if i == 0:
            f = F("mono", 30)
            INFO["end/term-e1"]["word"] = [xs[1] + tw(" hook  ", f), xs[1] + tw(" hook  PostToolUse", f)]
    p = Pic(80, 80, seed=401)
    star = []
    for k in range(8):
        r = 36 if k % 2 == 0 else 9
        a = math.radians(k * 45 - 90)
        star.append((40 + r * math.cos(a), 40 + r * math.sin(a)))
    p.shape(star, CARD, 2.6, grain=0)
    save_plain("end", "glint", p)
    for nm, q, a in (("ans-when", "WHEN?", "PostToolUse"), ("ans-which", "WHICH?", "Edit|Write"), ("ans-what", "WHAT?", "npm test")):
        p = Pic(230, 90, seed=zlib.crc32(nm.encode()) % 997)
        p.fill(cut_edge(230, 90, p.seed, jag=2.6), NEWS, grain=16, fibers=True)
        p.text((14, 30), q, F("marker", 26), INK, anchor="lm")
        p.text((20, 66), a, F("mono", 20), INK, anchor="lm")
        save_shadow("end", nm, p)

    def recipe(p, side):
        w, h = 470, 330
        paper_card(p, w, h, CARD, 8)
        ruled(p, 8, w - 8, [96 + 56 * k for k in range(5)], w=1.3)
        p.ink([(8, 60), (w - 8, 60)], 3, (38, 35, 31, 200), amp=.3)
        if side == "front":
            p.text((24, 36), "your first hook", F("marker", 28), INK, anchor="lm")
        else:
            p.text((24, 36), "Which one first?", F("marker", 30), INK, anchor="lm")
    for side in ("front", "back"):
        p = Pic(470, 330, seed=403)
        recipe(p, side)
        save_shadow("end", f"recipe-{side}", p, alpha=.34)
    p = Pic(470, 330, seed=405)
    p.shape([(223, 0), (247, 6), (247, 324), (223, 330)], CARD, 3, grain=4)
    save_shadow("end", "recipe-mid", p, alpha=.34)
    bubble("end", "comment", 150, 110, "…", 40, tail="ll")


def main():
    ctx_a()
    c3()
    ctx_b()
    c5_req()
    c5_xray()
    for fn in (o, c1, c2, c4, c6, c7, c8, end):
        fn()
    (OUT / "info.json").write_text(json.dumps(INFO, ensure_ascii=False, indent=1))
    rows = []
    for f in sorted(OUT.rglob("*.png")) + [OUT / "info.json"]:
        rows.append(f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.relative_to(MEDIA)}")
    print("\n".join(rows))


main()
