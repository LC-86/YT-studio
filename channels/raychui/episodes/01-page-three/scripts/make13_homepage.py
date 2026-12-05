"""第 07 步（#13 全片素材，区 homepage）：中间四章（E–H，P14–P27）共用的假设首页剪报，以及围着它的素材。

    RAYCHUI_MEDIA_ROOT=… uv run --quiet --with pillow python -I scripts/make13_homepage.py

输出到 $RAYCHUI_MEDIA_ROOT/episodes/01-page-three/assets/full/homepage/，结束时打印 shasum 格式的清单行
（路径相对 RAYCHUI_MEDIA_ROOT），由主制作者统一登记进期目录 media.sha256（本脚本不改它）。

尺寸约定：所有图都按显示大小的 2 倍存（K = 2.0，成图 1 像素 = 显示 0.5 像素；原来 1.25 倍），info.json 的 display_width = 成图宽 ÷ K，
spots 里的坐标是相对成图左上角、按显示大小换算后的画布像素。印刷字用 v11 素材里的 Inter（SIL OFL）；
纸边、贴纸边和投影用部件库的贴图工序（parts make edge）；盖板和标签卡的翻转是本脚本按透视投影逐帧烤出来的。

产品是虚构的小企业对账软件：页面上只有一个抽象标志（两块叠着的圆角方块加一个勾），不写品牌名；
地址栏是保留域名 example.com。所有内容都是示意或假设，不含真实数据，也没有编造任何数字（只有审稿要求的 50%）。

- home-base.png        假设首页剪报（hypothetical）：浏览器外框（地址栏 example.com）+ 页面：导航条（标志、Features / Pricing /
                       Sign in）、首屏标题区与副标题区（留成干净的底色带）、Start free trial 按钮、右侧对账列表小图（打勾）、
                       一排灰块信任标识、右下角一个珊瑚色在线客服气泡（P22 “分心因素”可指的候选）。剪刀剪边加衬纸与投影。
- hl-reconcile.png     标题叠图 “Reconcile your accounts”（P14 原标题；hypothetical）
- hl-harmony.png       标题叠图 “Effortless financial harmony”（P14 营销专家改的“更漂亮”的标题：细体 + 渐变字 + 小星星；illustration）
- hl-quote.png         标题叠图 “I still reconcile everything by hand”（P21 客户原话试放进标题，右下小字 Illustration；illustration）
- hl-5s.png            标题区 + 副标题区叠图 “Reconcile your accounts automatically every day” / “For small-business owners”（P23；hypothetical）
                       四张叠图与 home-base 同一张纸、同一道剪边工序（同一种子）裁出来，纸纹逐像素一致，盖上去看不出接缝。
- tag-hypothetical.png 贴纸签 “Hypothetical home page”（hypothetical）
- flap-close/f-000…014.png  牛皮纸盖板盖上（15 帧，30 fps）：第 0 帧盖板竖在上边、正对镜头只剩一条边，末帧完全盖住，末前一帧轻弹
- flap-open/f-000…014.png   牛皮纸盖板揭开（15 帧）：第 0 帧完全盖住，末帧竖起只剩一条边（与 flap-close 第 0 帧相同）
- flap-closed.png      盖住的静态图（与 flap-close 末帧相同）。三者同一画布；铰链在上边，顶上一条奶油色胶带（上半贴在桌面，下半贴在盖板上）
- stopwatch.png        墨线手绘秒表贴纸：表盘 0–5 秒（五秒一圈，顶上是 5），印 “5-second test”；diecut 贴纸边（illustration）
- stopwatch-hand.png   秒表指针（透明底，转轴在图正中）
- timer-label/f-000…013.png  计时器下面的标签卡翻面（14 帧）：正面 “Did they understand?”（藏青）→ 背面 “Would they stop?”（珊瑚）
- timer-label-front.png / timer-label-back.png  两面的静态图（与第 0 帧、末帧相同）
- ab-test.png          P25 拟议 A/B 测试卡（深藏青打印件，撕边）：Proposed A/B test、Visitors 分两路各 50%、Old page / New page
                       两张首页缩略图（hl-reconcile / hl-5s 版；v2 起新版用 P23 五秒测试那一版，审稿第 18 条“新版示意标题”）、两格 Orders · No results reported、角上 Illustration only
- ab-check.png         新版旁边的绿勾（单独一张，主制作者在口播时让它落下；卡上没烤这个勾）
- lift-title.png / lift-value-proposition.png / lift-relevance.png / lift-clarity.png / lift-anxiety.png /
  lift-distraction.png / lift-urgency.png     P22 LIFT 题签和六个吊牌（第一组藏青、第二组珊瑚；diecut）
- heatmap-overlay.png  与页面视口（浏览器外框以下）同大小的半透明热图层（热点在标题、按钮，往下渐冷；illustration）
- heatmap-card.png     深色“热图报告”打印件：缩小的首页 + 热图 + Heat map + More/Less 图例 + Illustration（撕边）
- session-rec.png      深色访问录屏播放器：缩小的首页上一条鼠标轨迹从页面上沿离开（红点）、时间轴、REC、Session recording、
                       Illustration（剪刀剪边）
- *-shadow.png         贴在首页（白纸）上的卡片垫的深投影（make12 的 deep_shadow 做法）
- contact.png          总览图
- info.json            每个文件的尺寸、内容位置、显示宽度、性质、用在哪段、印了哪些字、要叠画或对准的点
"""

import functools
import hashlib
import json
import math
import os
import random
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps

sys.dont_write_bytecode = True  # import make12 时不在脚本目录留 __pycache__
sys.path.insert(0, str(Path(__file__).resolve().parent))
import make12_assets as m12  # noqa: E402  复用 Inter 路径、配色、deep_shadow、parts_make

MEDIA = m12.MEDIA
FONTS = m12.FONTS
OUT_REL = "episodes/01-page-three/assets/full/homepage"
OUT = MEDIA / OUT_REL
WORK = Path(os.environ.get("TMPDIR", "/tmp")) / "yt13-homepage"

K = m12.HD_K  # 成图像素 / 显示像素（1080P 成片按 2.0 存；原来 1.25）
K0 = 1.25  # 旧倍数：撕边、纸边、留白、投影的像素数按它生成，再放大 HS = K / K0 倍，显示几何不变
HS = K / K0
SS = 2  # 再超采样一倍画，缩小后字边干净
F = K * SS  # 画布像素 / 显示像素
DISP = 1 / K  # 成图像素 → 显示像素

PAPER, NAVY, INK, GREY, LIGHT, RULE = m12.PAPER, m12.NAVY, m12.INK, m12.GREY, m12.LIGHT, m12.RULE
CREAM, CORAL, GREEN, RED, WHITE = m12.CREAM, m12.CORAL, m12.GREEN, m12.RED, m12.WHITE
INKLINE = (28, 28, 28, 255)  # v11 墨线
DARK = (21, 27, 38, 255)  # #151B26 深色打印件
YELLOW = (242, 193, 78, 255)
VIOLET = (150, 82, 170, 255)  # 只用在“更漂亮”的营销标题的渐变末端


# ---------------------------------------------------------------- 基础画法
@functools.lru_cache(None)
def _font(weight: int, px: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONTS / f"Inter-{weight}.ttf"), px)


def font(weight: int, size: float) -> ImageFont.FreeTypeFont:
    return _font(weight, round(size * F))


def tw(s: str, weight: int, size: float) -> float:
    return font(weight, size).getlength(s) / F


def tw0(s: str, weight: int, size: float) -> float:
    """按旧倍数 K0 量字宽：吊牌、标签的宽度向上取整到 4，用旧倍数量才与旧图宽度一致（高清下字宽的取整会差一点，跨过 4 的边界）。"""
    return _font(weight, round(size * K0 * SS)).getlength(s) / (K0 * SS)


class Cv:
    """按显示坐标画，内部按 F 倍画布像素，out() 缩到 1.25 倍成图。"""

    def __init__(self, w: float, h: float, bg=(0, 0, 0, 0)):
        self.w, self.h = w, h
        self.im = Image.new("RGBA", (round(w * F), round(h * F)), bg)
        self.d = ImageDraw.Draw(self.im)

    @staticmethod
    def p(pts):
        return [(x * F, y * F) for x, y in pts]

    @staticmethod
    def wpx(width):
        return max(1, round(width * F))

    def rect(self, x0, y0, x1, y1, fill=None, outline=None, width=1.0, radius=0):
        box = [x0 * F, y0 * F, x1 * F, y1 * F]
        if radius:
            self.d.rounded_rectangle(box, radius=radius * F, fill=fill, outline=outline, width=self.wpx(width))
        else:
            self.d.rectangle(box, fill=fill, outline=outline, width=self.wpx(width))

    def ellipse(self, cx, cy, rx, ry=None, fill=None, outline=None, width=1.0):
        ry = rx if ry is None else ry
        self.d.ellipse([(cx - rx) * F, (cy - ry) * F, (cx + rx) * F, (cy + ry) * F], fill=fill, outline=outline, width=self.wpx(width))

    def poly(self, pts, fill=None, outline=None, width=1.0):
        self.d.polygon(self.p(pts), fill=fill, outline=outline, width=self.wpx(width) if outline else 0)

    def line(self, pts, fill, width=1.0, caps=False):
        w = self.wpx(width)
        self.d.line(self.p(pts), fill=fill, width=w, joint="curve")
        if caps:
            r = w / 2
            for x, y in (pts[0], pts[-1]):
                self.d.ellipse([x * F - r, y * F - r, x * F + r, y * F + r], fill=fill)

    def text(self, xy, s, weight, size, fill=INK, anchor="la"):
        self.d.text((xy[0] * F, xy[1] * F), s, font=font(weight, size), fill=fill, anchor=anchor)
        return self.bbox(xy, s, weight, size, anchor)

    def bbox(self, xy, s, weight, size, anchor="la"):
        b = self.d.textbbox((xy[0] * F, xy[1] * F), s, font=font(weight, size), anchor=anchor)
        return tuple(v / F for v in b)

    def paste(self, im, x, y, w, h=None):
        h = h if h is not None else w * im.height / im.width
        sm = im.convert("RGBA").resize((round(w * F), round(h * F)), Image.LANCZOS)
        self.im.alpha_composite(sm, (round(x * F), round(y * F)))

    def shadow(self, box, radius=8, blur=6.0, alpha=60, off=(0, 4), color=(30, 30, 40)):
        layer = Image.new("L", self.im.size, 0)
        x0, y0, x1, y1 = box
        ImageDraw.Draw(layer).rounded_rectangle(
            [(x0 + off[0]) * F, (y0 + off[1]) * F, (x1 + off[0]) * F, (y1 + off[1]) * F], radius=radius * F, fill=alpha)
        layer = layer.filter(ImageFilter.GaussianBlur(blur * F))
        sh = Image.new("RGBA", self.im.size, color + (0,))
        sh.putalpha(layer)
        self.im.alpha_composite(sh)

    def out(self) -> Image.Image:
        return self.im.resize((round(self.w * K), round(self.h * K)), Image.LANCZOS)


def lerp(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(len(a)))


def noise(w: int, h: int, seed: int) -> Image.Image:
    """可复现的均匀噪声（不用 effect_noise，它每次跑都不一样）。"""
    return Image.frombytes("L", (w, h), random.Random(seed).randbytes(w * h))


def gradient_text(c: Cv, xy, s, weight, size, c0, c1, anchor="ls"):
    f = font(weight, size)
    pos = (xy[0] * F, xy[1] * F)
    x0, y0, x1, y1 = [int(v) for v in c.d.textbbox(pos, s, font=f, anchor=anchor)]
    bw, bh = x1 - x0 + 4, y1 - y0 + 4
    mask = Image.new("L", (bw, bh), 0)
    ImageDraw.Draw(mask).text((pos[0] - x0 + 2, pos[1] - y0 + 2), s, font=f, fill=255, anchor=anchor)
    row = Image.new("RGBA", (bw, 1))
    row.putdata([lerp(c0, c1, i / (bw - 1)) for i in range(bw)])
    layer = row.resize((bw, bh))
    layer.putalpha(mask)
    c.im.alpha_composite(layer, (x0 - 2, y0 - 2))
    return tuple(v / F for v in (x0, y0, x1, y1))


def wobble_circle(cx, cy, r, rnd, amp=1.0, sweep=370, n=160):
    a0 = rnd.uniform(0, 2 * math.pi)
    p1, p2, p3 = (rnd.uniform(0, 2 * math.pi) for _ in range(3))
    drift = rnd.uniform(-1.2, 1.2)
    pts = []
    for i in range(n + 1):
        t = i / n
        a = a0 + math.radians(sweep) * t
        rr = r + amp * (0.6 * math.sin(2 * a + p1) + 0.4 * math.sin(3 * a + p2) + 0.25 * math.sin(5 * a + p3)) + drift * t
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return pts


def wobble_line(p0, p1, rnd, amp=0.6, n=10):
    (x0, y0), (x1, y1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0) or 1
    nx, ny = -(y1 - y0) / L, (x1 - x0) / L
    ph = rnd.uniform(0, 6.28)
    pts = []
    for i in range(n + 1):
        t = i / n
        o = amp * math.sin(t * math.pi * 1.5 + ph) * math.sin(t * math.pi)
        pts.append((x0 + (x1 - x0) * t + nx * o, y0 + (y1 - y0) * t + ny * o))
    return pts


def cut_mask(w: int, h: int, seed: int, jag: float, segs_x=16, segs_y=10) -> Image.Image:
    """剪刀剪的边（部件库 scissor_mask 的同一做法，纯 Pillow）。"""
    rng = random.Random(seed)
    pts = []

    def edge(count, fn):
        for i in range(count):
            j = jag * (2.2 if rng.random() < 0.14 else 1.0)
            pts.append(fn(i, rng.uniform(-j, j)))

    x0, y0, x1, y1 = jag * 2.4, jag * 2.4, w - 1 - jag * 2.4, h - 1 - jag * 2.4
    edge(segs_x, lambda i, r: (x0 + (x1 - x0) * i / segs_x + r * 0.25, y0 + r))
    edge(segs_y, lambda i, r: (x1 + r, y0 + (y1 - y0) * i / segs_y + r * 0.25))
    edge(segs_x, lambda i, r: (x1 - (x1 - x0) * i / segs_x + r * 0.25, y1 + r))
    edge(segs_y, lambda i, r: (x0 + r, y1 - (y1 - y0) * i / segs_y + r * 0.25))
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).polygon(pts, fill=255)
    return m.filter(ImageFilter.GaussianBlur(0.8))


def shade(im: Image.Image, b: float) -> Image.Image:
    r, g, bl, a = im.split()
    lut = [min(255, round(v * b)) for v in range(256)]
    return Image.merge("RGBA", (r.point(lut), g.point(lut), bl.point(lut), a))


def persp_coeffs(dst, src):
    """Image.PERSPECTIVE 的 8 个系数：把输出四边形 dst 映到输入四边形 src。"""
    m = []
    for (x, y), (u, v) in zip(dst, src):
        m.append([x, y, 1, 0, 0, 0, -u * x, -u * y, u])
        m.append([0, 0, 0, x, y, 1, -v * x, -v * y, v])
    n = 8
    for i in range(n):
        p = max(range(i, n), key=lambda r: abs(m[r][i]))
        m[i], m[p] = m[p], m[i]
        piv = m[i][i]
        m[i] = [v / piv for v in m[i]]
        for r in range(n):
            if r != i and m[r][i]:
                f = m[r][i]
                m[r] = [a - f * b for a, b in zip(m[r], m[i])]
    return [m[i][n] for i in range(n)]


def soft_shadow_layer(size, quad, blur, alpha, color=(40, 30, 20)) -> Image.Image:
    """按四边形画一块模糊投影（在 1/4 分辨率上模糊再放大）。quad 为画布像素。"""
    q = 4
    small = Image.new("L", (size[0] // q + 1, size[1] // q + 1), 0)
    ImageDraw.Draw(small).polygon([(x / q, y / q) for x, y in quad], fill=round(255 * alpha))
    small = small.filter(ImageFilter.GaussianBlur(max(0.5, blur / q)))
    m = small.resize((small.width * q, small.height * q), Image.BILINEAR).crop((0, 0, size[0], size[1]))
    sh = Image.new("RGBA", size, color + (0,))
    sh.putalpha(m)
    return sh


def save(im: Image.Image, name: str) -> Path:
    p = OUT / name
    p.parent.mkdir(parents=True, exist_ok=True)
    im.save(p)
    return p


def parts_edge(flat: Path, name: str, style: str, seed: str) -> dict:
    out = OUT / name
    if style == "diecut":
        src = Image.open(flat)
        info = m12.parts_make("edge", "--style", "diecut", "--in", str(flat), "--height", repr(src.height / HS), "--seed", seed, *m12.scale_args(K, K0), "--out", str(out))
        pad = 2 * round(18 * HS)
        info["window"] = {"x": pad, "y": pad, "width": src.width, "height": src.height}  # diecut：内留白 18 + 投影留白 18（K0 时的像素数，乘 HS）
    else:
        info = m12.parts_make("edge", "--style", style, "--in", str(flat), "--seed", seed, *m12.scale_args(K, K0), "--out", str(out))
    info.pop("out", None)
    return info


def dsp(v: float) -> float:
    """成图像素 → 显示像素，保留一位小数。"""
    return round(v * DISP, 1)


def rect_spot(x0, y0, x1, y1, ox=0.0, oy=0.0):
    return {"x": round(ox + x0, 1), "y": round(oy + y0, 1), "w": round(x1 - x0, 1), "h": round(y1 - y0, 1)}


# ---------------------------------------------------------------- 假设首页
PAGE_W, PAGE_H = 1000, 620  # 显示大小（成图 1250×775）
CHROME_H = 44  # 浏览器外框
VIEWPORT = (0, CHROME_H, PAGE_W, PAGE_H)
PAGE_BG = PAPER
TEXT_X = 40
# 标题区、副标题区：叠图整块替换的范围（显示坐标，4 的倍数，乘 1.25 是整像素；字离边至少 8）
HL_BAND = (32, 124, 604, 280)
SUB_BAND = (32, 280, 604, 340)
HL5_BAND = (32, 124, 604, 340)
HL_TOP = 142  # 标题第一行大写字母的上沿
HL_MAXW = HL_BAND[2] - 8 - TEXT_X
CTA = (40, 356, 252, 410)
APP = (640, 128, 960, 420)
APP_CARD = (612, 372, 772, 440)
CHAT = (944, 584, 22)
TRUST = (40, 460, 960, 540)
NAV = {}  # 画首页时记下导航各项的位置（spots 和热图用）
LEAD = 1.1


def draw_page_base(c: Cv):
    # 浏览器外框
    c.rect(0, 0, PAGE_W, CHROME_H, fill=(236, 238, 242))
    c.line([(0, CHROME_H), (PAGE_W, CHROME_H)], (214, 218, 224), 1.2)
    for i, col in enumerate([(232, 124, 108), (236, 190, 92), (134, 190, 120)]):
        c.ellipse(22 + i * 20, 22, 6, fill=col)
    for x, s in ((98, 1), (122, -1)):  # 后退、前进
        c.line([(x + 4 * s, 16), (x - 3 * s, 22), (x + 4 * s, 28)], (150, 156, 166), 2)
    c.rect(300, 9, 700, 35, fill=WHITE, outline=(214, 218, 224), width=1, radius=13)
    c.rect(314, 20, 324, 29, fill=(120, 128, 140), radius=2)  # 小锁
    c.d.arc([315.5 * F, 14.5 * F, 322.5 * F, 25 * F], 180, 360, fill=(120, 128, 140), width=round(1.8 * F))
    c.text((332, 22.5), "example.com", 500, 15, (80, 88, 102), anchor="lm")
    NAV["address"] = (300, 9, 700, 35)
    for y in (15, 22, 29):
        c.ellipse(976, y, 1.8, fill=(150, 156, 166))
    # 导航条：抽象标志（不写品牌名）+ 三个链接
    c.rect(52, 54, 78, 80, fill=CORAL, radius=6)
    c.rect(40, 62, 68, 90, fill=NAVY, radius=7)
    c.line([(47, 76), (53, 82), (62, 70)], WHITE, 3.2, caps=True)
    NAV["logo"] = (40, 54, 78, 90)
    pill_w = tw("Sign in", 600, 17) + 36
    px1 = 960
    px0 = px1 - pill_w
    c.rect(px0, 57, px1, 89, outline=NAVY, width=1.6, radius=16)
    c.text(((px0 + px1) / 2, 73), "Sign in", 600, 17, NAVY, anchor="mm")
    NAV["Sign in"] = (px0, 57, px1, 89)
    x = px0 - 32
    for name in ("Pricing", "Features"):
        w = tw(name, 600, 17)
        c.text((x - w, 73), name, 600, 17, INK, anchor="lm")
        NAV[name] = (x - w, 62, x, 84)
        x = x - w - 32
    c.line([(0, 102), (PAGE_W, 102)], (236, 238, 242), 1)
    # 按钮
    x0, y0, x1, y1 = CTA
    c.shadow(CTA, radius=10, blur=5, alpha=60, off=(0, 4))
    c.rect(x0, y0, x1, y1, fill=NAVY, radius=10)
    c.text(((x0 + x1) / 2, (y0 + y1) / 2), "Start free trial", 700, 20, WHITE, anchor="mm")
    # 右侧产品界面小图：对账列表，一行行打勾
    ax0, ay0, ax1, ay1 = APP
    c.shadow(APP, radius=12, blur=10, alpha=70, off=(0, 8))
    c.rect(ax0, ay0, ax1, ay1, fill=WHITE, outline=(220, 224, 230), width=1, radius=12)
    c.rect(ax0 + 1, ay0 + 1, ax1 - 1, ay0 + 26, fill=(244, 245, 248), radius=11)
    c.rect(ax0 + 1, ay0 + 14, ax1 - 1, ay0 + 26, fill=(244, 245, 248))
    for i in range(3):
        c.ellipse(ax0 + 14 + i * 12, ay0 + 13, 3.5, fill=(206, 210, 218))
    c.rect(ax0 + 1, ay0 + 26, ax0 + 52, ay1 - 1, fill=(238, 242, 248))
    for i in range(5):
        c.rect(ax0 + 15, ay0 + 42 + i * 34, ax0 + 37, ay0 + 64 + i * 34, fill=NAVY if i == 1 else (210, 218, 232), radius=5)
    mx = ax0 + 66
    c.rect(mx, ay0 + 42, mx + 108, ay0 + 52, fill=(60, 68, 84), radius=4)
    c.rect(ax1 - 78, ay0 + 38, ax1 - 14, ay0 + 56, fill=(222, 239, 229), radius=9)
    c.ellipse(ax1 - 66, ay0 + 47, 4, fill=GREEN)
    c.rect(ax1 - 56, ay0 + 44, ax1 - 22, ay0 + 50, fill=(150, 196, 170), radius=3)
    rnd = random.Random(7)
    for r in range(6):
        y = ay0 + 72 + r * 33
        c.line([(mx, y), (ax1 - 14, y)], (238, 240, 243), 1)
        c.ellipse(mx + 8, y + 16, 7, fill=(226, 230, 236))
        c.rect(mx + 22, y + 12, mx + 22 + rnd.randint(70, 104), y + 20, fill=(205, 210, 218), radius=4)
        c.rect(ax1 - 92, y + 12, ax1 - 50, y + 20, fill=(178, 185, 196), radius=4)
        if r == 3:  # 一行还没对上
            c.ellipse(ax1 - 28, y + 16, 8, outline=(226, 168, 60), width=2.2)
        else:
            c.ellipse(ax1 - 28, y + 16, 9, fill=GREEN)
            c.line([(ax1 - 32, y + 16), (ax1 - 29, y + 19.5), (ax1 - 23.5, y + 12.5)], WHITE, 2.2)
    # 浮在小图左下的一张小卡：大勾 + 两条字
    bx0, by0, bx1, by1 = APP_CARD
    c.shadow(APP_CARD, radius=10, blur=8, alpha=80, off=(0, 6))
    c.rect(bx0, by0, bx1, by1, fill=WHITE, outline=(222, 226, 232), width=1, radius=10)
    c.ellipse(bx0 + 30, by0 + 34, 16, fill=GREEN)
    c.line([(bx0 + 22, by0 + 34), (bx0 + 28, by0 + 40), (bx0 + 39, by0 + 27)], WHITE, 3.6, caps=True)
    c.rect(bx0 + 56, by0 + 22, bx1 - 18, by0 + 31, fill=(70, 78, 94), radius=4)
    c.rect(bx0 + 56, by0 + 39, bx1 - 50, by0 + 47, fill=(200, 205, 214), radius=4)
    # 信任标识：一行小灰条 + 五块灰色“标志”
    c.rect(410, 464, 590, 472, fill=(214, 218, 224), radius=4)
    rnd = random.Random(11)
    gap = (TRUST[2] - TRUST[0] - 5 * 150) / 4
    for i in range(5):
        x = TRUST[0] + i * (150 + gap)
        col = (200, 205, 212) if i % 2 else (210, 214, 220)
        if i % 3 == 0:
            c.ellipse(x + 22, 514, 10, fill=col)
        else:
            c.rect(x + 12, 504, x + 32, 524, fill=col, radius=4)
        c.rect(x + 42, 509, x + 42 + rnd.randint(64, 96), 519, fill=col, radius=5)
    # 往下还有一节（被剪掉）
    c.rect(0, 556, PAGE_W, PAGE_H, fill=(245, 246, 249))
    c.rect(380, 586, 620, 600, fill=(222, 226, 232), radius=6)
    # 右下角在线客服气泡（会抢眼的小东西）
    cx, cy, r = CHAT
    c.shadow((cx - r, cy - r, cx + r, cy + r), radius=r, blur=5, alpha=80, off=(0, 4))
    c.ellipse(cx, cy, r, fill=CORAL)
    c.rect(cx - 11, cy - 9, cx + 11, cy + 6, fill=WHITE, radius=5)
    c.poly([(cx - 6, cy + 5), (cx - 7, cy + 12), (cx + 1, cy + 5)], fill=WHITE)
    for k in (-5, 0, 5):
        c.ellipse(cx + k, cy - 1.5, 1.7, fill=CORAL)


def fit_size(lines, weight, maxw, maxh, top_size, min_size=24):
    for size in range(top_size, min_size - 1, -1):
        h = size * (0.73 + LEAD * (len(lines) - 1) + 0.24)
        if max(tw(s, weight, size) for s in lines) <= maxw and h <= maxh:
            return size
    sys.exit(f"放不下：{lines}")


def headline_draw(c: Cv, variant: str) -> dict:
    """在标题区（5s 版是标题区 + 副标题区）里排字，返回印了什么字、字的外接框（显示坐标，相对页面）。"""
    boxes = []
    if variant == "reconcile":
        lines = ["Reconcile your", "accounts"]
        size = fit_size(lines, 800, HL_MAXW, HL_BAND[3] - 8 - HL_TOP, 62)
        for i, s in enumerate(lines):
            boxes.append(c.text((TEXT_X, HL_TOP + 0.73 * size + i * LEAD * size), s, 800, size, NAVY, anchor="ls"))
        text = ["Reconcile your accounts"]
    elif variant == "harmony":
        l1, l2 = "Effortless", "financial harmony"
        size = fit_size([l1, l2], 800, HL_MAXW - 10, HL_BAND[3] - 8 - HL_TOP, 62)
        b1 = c.text((TEXT_X, HL_TOP + 0.73 * size), l1, 400, size * 1.02, NAVY, anchor="ls")
        b2 = gradient_text(c, (TEXT_X, HL_TOP + 0.73 * size + LEAD * size), l2, 800, size, CORAL, VIOLET)
        # 小星星（四角星）
        sx, sy, sr = b1[2] + 18, b1[1] + 8, 13
        c.poly([(sx, sy - sr), (sx + sr * 0.28, sy - sr * 0.28), (sx + sr, sy), (sx + sr * 0.28, sy + sr * 0.28),
                (sx, sy + sr), (sx - sr * 0.28, sy + sr * 0.28), (sx - sr, sy), (sx - sr * 0.28, sy - sr * 0.28)], fill=CORAL)
        sx2, sy2, sr2 = sx + 22, sy + 20, 6
        c.poly([(sx2, sy2 - sr2), (sx2 + sr2 * 0.3, sy2 - sr2 * 0.3), (sx2 + sr2, sy2), (sx2 + sr2 * 0.3, sy2 + sr2 * 0.3),
                (sx2, sy2 + sr2), (sx2 - sr2 * 0.3, sy2 + sr2 * 0.3), (sx2 - sr2, sy2), (sx2 - sr2 * 0.3, sy2 - sr2 * 0.3)], fill=VIOLET)
        boxes += [b1, b2, (sx - sr, sy - sr, sx2 + sr2, sy2 + sr2)]
        text = ["Effortless financial harmony"]
    elif variant == "quote":
        lines = ["“I still reconcile", "everything by hand”"]
        size = fit_size(lines, 800, HL_MAXW, HL_BAND[3] - 26 - HL_TOP, 56)
        for i, s in enumerate(lines):
            y = HL_TOP + 0.73 * size + i * LEAD * size
            x = TEXT_X
            if s.startswith("“"):
                boxes.append(c.text((x, y), "“", 800, size, CORAL, anchor="ls"))
                x += tw("“", 800, size)
                s = s[1:]
            tail = s.endswith("”")
            body = s[:-1] if tail else s
            boxes.append(c.text((x, y), body, 800, size, NAVY, anchor="ls"))
            if tail:
                boxes.append(c.text((x + tw(body, 800, size), y), "”", 800, size, CORAL, anchor="ls"))
        boxes.append(c.text((HL_BAND[2] - 12, HL_BAND[3] - 11), "Illustration", 500, 14, GREY, anchor="rs"))
        text = ["“I still reconcile everything by hand”", "Illustration"]
    elif variant == "5s":
        lines = ["Reconcile your accounts", "automatically every day"]
        size = fit_size(lines, 800, HL_MAXW, 120, 50)
        for i, s in enumerate(lines):
            boxes.append(c.text((TEXT_X, HL_TOP + 0.73 * size + i * LEAD * size), s, 800, size, NAVY, anchor="ls"))
        sub_top = boxes[-1][3] + 22
        boxes.append(c.text((TEXT_X, sub_top + 0.73 * 26), "For small-business owners", 600, 26, (72, 80, 96), anchor="ls"))
        text = ["Reconcile your accounts automatically every day", "For small-business owners"]
    else:
        raise ValueError(variant)
    band = HL5_BAND if variant == "5s" else HL_BAND
    x0 = min(b[0] for b in boxes)
    y0 = min(b[1] for b in boxes)
    x1 = max(b[2] for b in boxes)
    y1 = max(b[3] for b in boxes)
    m = 5  # 字离叠图边至少 5 显示像素，缩图时的取样不会碰到叠图外面
    if not (x0 >= band[0] + m and y0 >= band[1] + m and x1 <= band[2] - m and y1 <= band[3] - m):
        sys.exit(f"{variant} 的字出了叠图范围：{(x0, y0, x1, y1)} / {band}")
    return {"text": text, "text_box": (x0, y0, x1, y1), "band": band}


def page_flat(variant=None) -> tuple[Image.Image, dict]:
    c = Cv(PAGE_W, PAGE_H, bg=PAGE_BG)
    draw_page_base(c)
    meta = headline_draw(c, variant) if variant else {}
    return c.out(), meta


# ---------------------------------------------------------------- 牛皮纸盖板
# 盖板的纸面（显示坐标，相对 home-base 成图左上角 ÷ 1.25）：盖住整张剪报的衬纸，四周多出约 16
FLAP_RECT = (-4, -4, 1068, 688)
FLAP_W, FLAP_H = FLAP_RECT[2] - FLAP_RECT[0], FLAP_RECT[3] - FLAP_RECT[1]
FC_OFF = (-80, -44)  # 帧画布左上角相对 home-base 左上角（显示坐标）
FC_W, FC_H = 1224, 764  # 帧画布（显示大小，成图 1530×955）
FX0, FY0 = FLAP_RECT[0] - FC_OFF[0], FLAP_RECT[1] - FC_OFF[1]  # 盖板在帧画布里的左上角
CAM = (FX0 + FLAP_W / 2, FY0 + FLAP_H / 2)  # 透视中心：剪报中部
CAM_D = 10 * FLAP_H  # 相机距离（透视放轻：竖起时远端只比铰链宽约 11%）
THETA_E = math.degrees(math.atan(2 * CAM_D / FLAP_H))  # 竖到这个角度时盖板正对视线，只剩一条边
KRAFT = (196, 156, 104)


def kraft_texture(w: int, h: int, seed: int) -> Image.Image:
    mot = noise(max(2, w // 320), max(2, h // 320), seed).resize((w, h), Image.BICUBIC).filter(ImageFilter.GaussianBlur(w / 60))
    mot = ImageOps.autocontrast(mot, cutoff=1).point(lambda v: round(128 + (v - 128) * 0.09))
    mid = noise(max(2, w // 48), max(2, h // 48), seed + 1).resize((w, h), Image.BICUBIC).filter(ImageFilter.GaussianBlur(6))
    mid = ImageOps.autocontrast(mid, cutoff=1).point(lambda v: round(128 + (v - 128) * 0.035))
    grain = noise(w, h, seed + 2).filter(ImageFilter.GaussianBlur(0.9))
    grain = ImageOps.autocontrast(grain, cutoff=1).point(lambda v: round(128 + (v - 128) * 0.09))
    n = ImageChops.add(ImageChops.add(mot, mid, 1.0, -128), grain, 1.0, -128)
    chans = [n.point(lambda v, b=b, k=k: max(0, min(255, round(b + (v - 128) * k)))) for b, k in zip(KRAFT, (1.0, 0.85, 0.65))]
    tex = Image.merge("RGBA", chans + [Image.new("L", (w, h), 255)])
    # 纸里的纤维
    fib = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(fib)
    rnd = random.Random(seed + 3)
    for _ in range(w * h // 2500):
        x, y = rnd.uniform(0, w), rnd.uniform(0, h)
        a = rnd.uniform(-0.5, 0.5) + (math.pi if rnd.random() < 0.5 else 0)
        L = rnd.uniform(6, 26)
        col = (232, 204, 156, rnd.randint(30, 64)) if rnd.random() < 0.6 else (136, 98, 58, rnd.randint(24, 50))
        d.line([(x, y), (x + L * math.cos(a), y + L * math.sin(a) + rnd.uniform(-3, 3))], fill=col, width=rnd.choice((1, 1, 2)))
    tex.alpha_composite(fib)
    return tex


def flap_assets():
    """盖板正面贴图（含剪边、边缘略暗、胶带下半截）和胶带上半截（静止贴在桌面）。画布像素。"""
    w, h = round(FLAP_W * F), round(FLAP_H * F)
    tex = kraft_texture(w, h, 31)
    mask = cut_mask(w, h, 31, jag=2.6 * F, segs_x=24, segs_y=16)
    edge = mask.filter(ImageFilter.GaussianBlur(10 * F)).point(lambda v: round(214 + v * 41 / 255))
    rgb = ImageChops.multiply(tex.convert("RGB"), Image.merge("RGB", (edge, edge, edge)))
    tex = rgb.convert("RGBA")
    tex.putalpha(mask)
    tape_png = WORK / "flap-tape.png"
    m12.parts_make("tape", "--color", "cream", "--length", "390", "--thickness", "50", "--angle", "0", "--seed", "5", "--out", str(tape_png))
    tape = Image.open(tape_png).convert("RGBA")
    tape = tape.resize((tape.width * SS, tape.height * SS), Image.BICUBIC)
    half = tape.height // 2
    tex.alpha_composite(tape.crop((0, half, tape.width, tape.height)), ((w - tape.width) // 2, 0))
    return tex, tape.crop((0, 0, tape.width, half))


def flap_frame(theta: float, tex: Image.Image, tape_top: Image.Image) -> Image.Image:
    cw, ch = round(FC_W * F), round(FC_H * F)
    th = math.radians(theta)
    z = FLAP_H * math.sin(th)
    yf = FY0 + FLAP_H * math.cos(th)

    def proj(x, y, zz):
        s = CAM_D / (CAM_D - zz)
        return ((CAM[0] + (x - CAM[0]) * s) * F, (CAM[1] + (y - CAM[1]) * s) * F)

    frame = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    # 投在剪报上的影子：光几乎从正上方来；盖板快竖直时淡掉，揭开后的那一帧页面上没有阴影
    fade = max(0.0, min(1.0, (THETA_E - theta) / 12))
    if fade > 0:
        sx, sy, ox, oy = 0.07, 0.14, 4, 6
        sq = [((FX0 + ox) * F, (FY0 + oy) * F), ((FX0 + FLAP_W + ox) * F, (FY0 + oy) * F),
              ((FX0 + FLAP_W + ox + z * sx) * F, (yf + oy + z * sy) * F), ((FX0 + ox + z * sx) * F, (yf + oy + z * sy) * F)]
        alpha = 0.30 * (1 - 0.45 * math.sin(th)) * fade
        frame.alpha_composite(soft_shadow_layer((cw, ch), sq, (4 + 0.035 * z) * F, alpha))
    q = [proj(FX0, FY0, 0), proj(FX0 + FLAP_W, FY0, 0), proj(FX0 + FLAP_W, yf, z), proj(FX0, yf, z)]
    if abs(q[3][1] - q[0][1]) > 0.6 * F:
        coeffs = persp_coeffs(q, [(0, 0), (tex.width, 0), (tex.width, tex.height), (0, tex.height)])
        warped = tex.transform((cw, ch), Image.PERSPECTIVE, coeffs, Image.BICUBIC)
        frame.alpha_composite(shade(warped, 0.68 + 0.32 * math.cos(th)))
    # 否则正对视线，盖板只剩一条看不见的边，只画胶带
    frame.alpha_composite(tape_top, (round(CAM[0] * F - tape_top.width / 2), round(FY0 * F) - tape_top.height))
    return frame.resize((round(FC_W * K), round(FC_H * K)), Image.LANCZOS)


def flap_thetas():
    n = 15
    close = []
    for i in range(n):
        if i <= 12:
            t = i / 12
            close.append(THETA_E * (1 - t * t))  # 像松手落下：越落越快
        elif i == 13:
            close.append(3.0)  # 落定前轻弹一下
        else:
            close.append(0.0)
    opened = []
    for i in range(n):
        t = i / (n - 1)
        opened.append(THETA_E * t * t * (3 - 2 * t))  # 揭开：慢起、加速、竖起前放慢
    return close, opened


# ---------------------------------------------------------------- 计时器标签卡（翻面）
TL_W, TL_H = 300, 124  # 卡面（显示）
TLC_W, TLC_H = 388, 176  # 帧画布
TL_X0, TL_Y0 = 44, 26  # 卡面在帧画布里的左上角
TL_RINGS = (TL_X0 + 72, TL_X0 + TL_W - 72)
TL_D = 5 * TL_H


def label_face(text_lines, bg) -> Image.Image:
    c = Cv(TL_W, TL_H, bg=(0, 0, 0, 0))
    c.rect(0, 0, TL_W, TL_H, fill=bg, radius=7)
    size = fit_size(text_lines, 800, TL_W - 40, TL_H - 34, 38)
    block = size * (0.73 + LEAD * (len(text_lines) - 1))
    top = 20 + (TL_H - 20 - block) / 2
    for i, s in enumerate(text_lines):
        c.text((TL_W / 2, top + 0.73 * size + i * LEAD * size), s, 800, size, WHITE, anchor="ms")
    for x in TL_RINGS:  # 穿环的孔
        c.ellipse(x - TL_X0, 11, 4.6, fill=(18, 20, 26, 255))
    im = c.im
    g = noise(im.width, im.height, 41).point(lambda v: round(128 + (v - 128) * 0.05))
    rgb = ImageChops.add(im.convert("RGB"), Image.merge("RGB", (g, g, g)), 1.0, -128)
    out = rgb.convert("RGBA")
    out.putalpha(im.split()[-1])
    return out, size


def label_frame(theta: float, front, back) -> Image.Image:
    cw, ch = round(TLC_W * F), round(TLC_H * F)
    th = math.radians(theta)
    face = front if theta <= 90 else back
    z = TL_H * abs(math.sin(th))
    yf = TL_Y0 + TL_H * abs(math.cos(th))
    cx, cy = TL_X0 + TL_W / 2, TL_Y0 + TL_H / 2

    def proj(x, y, zz):
        s = TL_D / (TL_D - zz)
        return ((cx + (x - cx) * s) * F, (cy + (y - cy) * s) * F)

    q = [proj(TL_X0, TL_Y0, 0), proj(TL_X0 + TL_W, TL_Y0, 0), proj(TL_X0 + TL_W, yf, z), proj(TL_X0, yf, z)]
    frame = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    card = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    if abs(q[3][1] - q[0][1]) > 0.6 * F:
        coeffs = persp_coeffs(q, [(0, 0), (face.width, 0), (face.width, face.height), (0, face.height)])
        card = face.transform((cw, ch), Image.PERSPECTIVE, coeffs, Image.BICUBIC)
        card = shade(card, 0.55 + 0.45 * abs(math.cos(th)))
    else:
        ImageDraw.Draw(card).line([q[0], q[1]], fill=(20, 24, 34, 255), width=round(2 * F))
    a = card.split()[-1]
    lift = abs(math.sin(th))
    sh = Image.new("RGBA", (cw, ch), (40, 30, 20, 0))
    sm = ImageChops.offset(a, round(3 * F), round((4 + 8 * lift) * F)).filter(ImageFilter.GaussianBlur((3 + 4 * lift) * F))
    sh.putalpha(sm.point(lambda v: round(v * 0.32)))
    frame.alpha_composite(sh)
    frame.alpha_composite(card)
    d = ImageDraw.Draw(frame)
    for x in TL_RINGS:  # 两个环（静止）
        box = [(x - 6.5) * F, (TL_Y0 - 16) * F, (x + 6.5) * F, (TL_Y0 + 13) * F]
        d.arc(box, 200, 160, fill=(40, 44, 52, 255), width=round(3.2 * F))
    return frame.resize((round(TLC_W * K), round(TLC_H * K)), Image.LANCZOS)


# ---------------------------------------------------------------- 秒表
SW_W, SW_H = 232, 276
SW_C = (116, 160)
SW_R = 104
HAND_S = 176  # 指针图（正方形，转轴在正中）


def stopwatch_flat(path: Path):
    c = Cv(SW_W, SW_H)
    rnd = random.Random(23)
    cx, cy = SW_C
    lw = 4.2
    # 顶上的挂环、表冠、侧键
    c.line(wobble_circle(cx, 15, 9.5, rnd, amp=0.5), INKLINE, 3.6)
    c.rect(108, 38, 124, 56, fill=CREAM, outline=INKLINE, width=3.2, radius=2)
    c.rect(98, 25, 134, 40, fill=CORAL, outline=INKLINE, width=3.6, radius=5)
    a = math.radians(-45)
    bx, by = cx + (SW_R + 9) * math.cos(a), cy + (SW_R + 9) * math.sin(a)
    ux, uy = math.cos(a), math.sin(a)
    vx, vy = -uy, ux
    pts = [(bx + ux * 12 + vx * 8, by + uy * 12 + vy * 8), (bx + ux * 12 - vx * 8, by + uy * 12 - vy * 8),
           (bx - ux * 10 - vx * 8, by - uy * 10 - vy * 8), (bx - ux * 10 + vx * 8, by - uy * 10 + vy * 8)]
    c.poly(pts, fill=CORAL)
    c.line(pts + [pts[0]], INKLINE, 3.4)
    # 表壳、表盘
    c.ellipse(cx, cy, SW_R, fill=(253, 251, 245, 255))
    c.line(wobble_circle(cx, cy, SW_R, rnd, amp=1.2), INKLINE, lw + 0.6)
    c.line(wobble_circle(cx, cy, SW_R - 12, rnd, amp=0.8), INKLINE, 2.4)
    for i in range(20):  # 每 0.25 秒一格，整秒长粗
        ang = math.radians(-90 + i * 18)
        major = i % 4 == 0
        r0, r1 = SW_R - 14, SW_R - (32 if major else 23)
        p0 = (cx + r0 * math.cos(ang), cy + r0 * math.sin(ang))
        p1 = (cx + r1 * math.cos(ang), cy + r1 * math.sin(ang))
        c.line(wobble_line(p0, p1, rnd, amp=0.3, n=4), INKLINE, 4.0 if major else 2.4, caps=True)
    for i in range(5):
        ang = math.radians(-90 + i * 72)
        r = SW_R - 50
        c.text((cx + r * math.cos(ang), cy + r * math.sin(ang)), "5" if i == 0 else str(i), 700, 22, INKLINE, anchor="mm")
    c.text((cx, cy + 24), "5-second test", 700, 15, INKLINE, anchor="mm")  # 在转轴和 2、3 之间
    c.out().save(path)


def stopwatch_hand(path: Path):
    c = Cv(HAND_S, HAND_S)
    m = HAND_S / 2
    c.line([(m, m + 18), (m, m - 76)], INKLINE, 4.4, caps=True)
    c.poly([(m, m - 82), (m - 5.5, m - 66), (m + 5.5, m - 66)], fill=INKLINE)
    c.ellipse(m, m, 8, fill=CORAL, outline=INKLINE, width=2.6)
    c.ellipse(m, m, 2.2, fill=INKLINE)
    c.out().save(path)


# ---------------------------------------------------------------- 小贴纸：Hypothetical 签、LIFT 吊牌、绿勾
def tag_hypothetical_flat(path: Path):
    W, H = 248, 88
    c = Cv(W, H)
    c.rect(0, 0, W, H, fill=(255, 253, 246, 255), radius=6)
    c.rect(6, 6, W - 6, H - 6, outline=CORAL, width=2.4, radius=4)
    c.rect(11, 11, W - 11, H - 11, outline=CORAL, width=1, radius=3)
    b1 = c.text((W / 2, 46), "Hypothetical", 800, 30, CORAL, anchor="ms")
    b2 = c.text((W / 2, 72), "home page", 700, 22, INK, anchor="ms")
    c.out().save(path)
    return {"Hypothetical": b1, "home page": b2}


LIFT = [  # (文件名, 字, 组)
    ("lift-value-proposition", "Value proposition", 1),
    ("lift-relevance", "Relevance", 1),
    ("lift-clarity", "Clarity", 1),
    ("lift-anxiety", "Anxiety", 2),
    ("lift-distraction", "Distraction", 2),
    ("lift-urgency", "Urgency", 2),
]
LIFT_SIZE, LIFT_H, LIFT_TX = 26, 64, 42


def lift_tag_flat(path: Path, text: str, group: int):
    col = NAVY if group == 1 else CORAL
    dark = (12, 20, 38, 255) if group == 1 else (120, 54, 34, 255)
    W = max(200, math.ceil((LIFT_TX + tw0(text, 700, LIFT_SIZE) + 22) / 4) * 4)
    H = LIFT_H
    c = Cv(W, H)
    c.rect(12, 0, W, H, fill=col, radius=9)
    c.poly([(0, 19), (18, 0), (18, H), (0, H - 19)], fill=col)
    c.ellipse(19, H / 2, 8.5, fill=(255, 253, 246, 255))
    c.ellipse(19, H / 2, 4.2, fill=dark)
    b = c.text((LIFT_TX, H / 2 + 1), text, 700, LIFT_SIZE, WHITE, anchor="lm")
    c.out().save(path)
    return W, H, b


def lift_title_flat(path: Path):
    W = math.ceil((20 + tw0("LIFT Model", 800, 28) + 20) / 4) * 4
    H = 56
    c = Cv(W, H)
    c.rect(0, 0, W, H, fill=YELLOW, radius=6)
    b = c.text((W / 2, H / 2 + 1), "LIFT Model", 800, 28, INK, anchor="mm")
    c.out().save(path)
    return W, H, b


AB_CHECK_W, AB_CHECK_H = 92, 80
AB_CHECK_C = (46, 40)  # 勾在自己图里的中心（显示，平面图坐标）


def ab_check_flat(path: Path):
    c = Cv(AB_CHECK_W, AB_CHECK_H)
    pts = [(14, 42), (35, 63), (80, 14)]
    c.line(pts, (24, 64, 40, 255), 17, caps=True)
    c.line(pts, GREEN, 11.5, caps=True)
    c.line([(18, 43), (35, 59.5), (76, 17)], (126, 186, 146, 255), 2.2)
    c.out().save(path)


# ---------------------------------------------------------------- 热图
def heat_intensity(w: int, h: int) -> Image.Image:
    """页面视口（显示 1000×576）上的热度，返回 w×h 的灰度图。热点在标题、按钮，往下渐冷。"""
    q = 5
    lw, lh = w // q, h // q
    sx, sy = lw / PAGE_W, lh / (PAGE_H - CHROME_H)
    vy = -CHROME_H
    pr, fe, si = NAV["Pricing"], NAV["Features"], NAV["Sign in"]
    blobs = [  # (中心 x, 中心 y, 半径 x, 半径 y, 热度) 页面显示坐标
        (250, 196, 230, 60, 1.0),  # 标题
        (146, 383, 118, 40, 0.98),  # 按钮
        (300, 300, 220, 34, 0.42),  # 标题下面
        ((pr[0] + pr[2]) / 2, 73, 44, 18, 0.55),
        ((fe[0] + fe[2]) / 2, 73, 44, 18, 0.32),
        ((si[0] + si[2]) / 2, 73, 52, 18, 0.42),
        (800, 260, 170, 120, 0.42),  # 产品小图
        (CHAT[0], CHAT[1], 30, 30, 0.40),  # 客服气泡
        (500, 514, 430, 34, 0.16),  # 信任标识
    ]
    acc = Image.new("L", (lw, lh), 0)
    for bx, by, rx, ry, v in blobs:
        layer = Image.new("L", (lw, lh), 0)
        ImageDraw.Draw(layer).ellipse([(bx - rx) * sx, (by + vy - ry) * sy, (bx + rx) * sx, (by + vy + ry) * sy], fill=round(210 * v))
        layer = layer.filter(ImageFilter.GaussianBlur(min(rx * sx, ry * sy) * 0.75))
        acc = ImageChops.add(acc, layer)
    fall = Image.new("L", (1, lh))
    fall.putdata([round(255 * (1 - 0.55 * y / lh)) for y in range(lh)])
    acc = ImageChops.multiply(acc, fall.resize((lw, lh)))
    wash = Image.new("L", (1, lh))
    wash.putdata([round(52 * (1 - y / lh) ** 1.4 + 6) for y in range(lh)])
    acc = ImageChops.add(acc, wash.resize((lw, lh)))
    return acc.resize((w, h), Image.BICUBIC).filter(ImageFilter.GaussianBlur(2))


HEAT_STOPS = [(0.0, (40, 80, 255)), (0.28, (0, 196, 236)), (0.48, (72, 214, 96)), (0.66, (255, 226, 0)), (0.82, (255, 140, 0)), (1.0, (232, 32, 30))]


def heat_color(t: float):
    for (t0, c0), (t1, c1) in zip(HEAT_STOPS, HEAT_STOPS[1:]):
        if t <= t1:
            return lerp(c0, c1, (t - t0) / (t1 - t0))
    return HEAT_STOPS[-1][1]


def heat_overlay(w: int, h: int, alpha_k=1.0) -> Image.Image:
    I = heat_intensity(w, h)
    cols = [heat_color(v / 255) for v in range(256)]
    r = I.point([c[0] for c in cols])
    g = I.point([c[1] for c in cols])
    b = I.point([c[2] for c in cols])
    a = I.point([min(255, round(alpha_k * 188 * min(1.0, (v / 255) / 0.55) ** 1.15)) for v in range(256)])
    return Image.merge("RGBA", (r, g, b, a))


# ---------------------------------------------------------------- 深色卡：A/B、热图报告、访问录屏
AB_W, AB_H = 720, 460
AB_OLD = (60, 198, 320, 359)
AB_NEW = (400, 198, 660, 359)
AB_CELLS = ((60, 374, 320, 430), (400, 374, 660, 430))
AB_PILLS = ((190, 136), (530, 136))
AB_CHECK_AT = (664, 200)  # 勾的中心（卡面显示坐标），压在新版缩略图右上角


def person(c: Cv, cx, cy, s, col, ring=None):
    if ring:
        c.ellipse(cx, cy - 9 * s, 5.5 * s + 2, fill=ring)
        c.rect(cx - 9 * s - 2, cy - 1 * s - 2, cx + 9 * s + 2, cy + 12 * s, fill=ring, radius=8 * s)
    c.ellipse(cx, cy - 9 * s, 5.5 * s, fill=col)
    c.rect(cx - 9 * s, cy - 1 * s, cx + 9 * s, cy + 12 * s, fill=col, radius=8 * s)


def ab_test_flat(path: Path, old: Image.Image, new: Image.Image) -> dict:
    c = Cv(AB_W, AB_H, bg=NAVY)
    line = (150, 166, 196, 255)
    t = c.text((28, 22), "Proposed A/B test", 800, 30, WHITE, anchor="lt")
    for dx, s in ((-20, 1.0), (20, 1.0)):
        person(c, 360 + dx, 44, s, (150, 166, 196, 255))
    person(c, 360, 48, 1.2, (214, 222, 236, 255), ring=NAVY)
    c.text((360, 80), "Visitors", 600, 15, (176, 188, 210, 255), anchor="mt")
    c.line([(360, 100), (360, 114)], line, 2.5)
    c.line([(190, 114), (530, 114)], line, 2.5)
    for x in (190, 530):
        c.line([(x, 114), (x, 158)], line, 2.5)
        c.poly([(x - 6, 156), (x + 6, 156), (x, 165)], fill=line)
    for x, y in AB_PILLS:
        c.rect(x - 36, y - 15, x + 36, y + 15, fill=(52, 72, 112, 255), outline=line, width=1.6, radius=15)
        c.text((x, y + 1), "50%", 800, 19, WHITE, anchor="mm")
    c.text((190, 182), "Old page", 800, 22, (214, 222, 236, 255), anchor="mm")
    c.text((530, 182), "New page", 800, 22, WHITE, anchor="mm")
    for (x0, y0, x1, y1), im in ((AB_OLD, old), (AB_NEW, new)):
        c.shadow((x0, y0, x1, y1), radius=4, blur=6, alpha=150, off=(0, 5), color=(5, 10, 22))
        c.paste(im, x0, y0, x1 - x0, y1 - y0)
        c.rect(x0, y0, x1, y1, outline=(200, 208, 222, 255), width=1)
    for x0, y0, x1, y1 in AB_CELLS:
        c.rect(x0, y0, x1, y1, fill=(36, 54, 92, 255), outline=(88, 106, 142, 255), width=1.5, radius=8)
        c.text((x0 + 14, y0 + 9), "Orders", 700, 15, (164, 178, 204, 255), anchor="lt")
        c.text((x0 + 14, y0 + 29), "No results reported", 700, 20, (242, 244, 248, 255), anchor="lt")
    c.text((AB_W - 16, AB_H - 12), "Illustration only", 500, 14, (156, 168, 192, 255), anchor="rs")
    c.out().save(path)
    return {"title": t}


HC_W, HC_H = 380, 264
HC_THUMB = (18, 52, 308, 232)
SR_W, SR_H = 400, 252
SR_SCREEN = (16, 46, 384, 196)
SR_PAGE_CROP = 408  # 录屏里只看页面上面 408（显示）
SR_TRAIL = [(120, 400), (190, 336), (290, 236), (420, 196), (560, 262), (720, 304), (806, 236), (784, 128), (790, 78),
            (852, 46), (884, 0)]  # 页面显示坐标，最后一点在页面上沿：离开


def heatmap_card_flat(path: Path, page: Image.Image) -> dict:
    c = Cv(HC_W, HC_H, bg=DARK)
    c.text((18, 28), "Heat map", 800, 22, WHITE, anchor="lm")
    x0, y0, x1, y1 = HC_THUMB
    thumb = page.copy()
    ov = heat_overlay(page.width, page.height - round(CHROME_H * K), alpha_k=1.08)
    thumb.alpha_composite(ov, (0, round(CHROME_H * K)))
    c.paste(thumb, x0, y0, x1 - x0, y1 - y0)
    c.rect(x0, y0, x1, y1, outline=(70, 80, 100, 255), width=1)
    # 图例
    gx0, gx1, gy0, gy1 = 330, 342, 72, 204
    bar = Image.new("RGBA", (1, 64))
    bar.putdata([heat_color(1 - i / 63) + (255,) for i in range(64)])
    c.paste(bar.resize((4, 64)), gx0, gy0, gx1 - gx0, gy1 - gy0)
    c.rect(gx0, gy0, gx1, gy1, outline=(90, 100, 120, 255), width=1)
    c.text(((gx0 + gx1) / 2, gy0 - 12), "More", 600, 14, (196, 204, 218, 255), anchor="mm")
    c.text(((gx0 + gx1) / 2, gy1 + 13), "Less", 600, 14, (196, 204, 218, 255), anchor="mm")
    c.text((HC_W - 14, HC_H - 10), "Illustration", 500, 14, (140, 150, 170, 255), anchor="rs")
    c.out().save(path)
    s = (x1 - x0) / PAGE_W
    return {"headline_hot": (x0 + 250 * s, y0 + 196 * s), "button_hot": (x0 + 146 * s, y0 + 383 * s)}


def catmull(pts, n=14):
    out = []
    P = [pts[0]] + pts + [pts[-1]]
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            t = k / n
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * (2 * p1[j] + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2
                                    + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in (0, 1)))
    out.append(pts[-1])
    return out


def session_rec_flat(path: Path, page: Image.Image) -> dict:
    c = Cv(SR_W, SR_H, bg=DARK)
    c.text((16, 26), "Session recording", 800, 20, WHITE, anchor="lm")
    c.ellipse(324, 26, 6, fill=RED)
    c.text((336, 26.5), "REC", 800, 15, (240, 90, 80, 255), anchor="lm")
    x0, y0, x1, y1 = SR_SCREEN
    crop = page.crop((0, 0, page.width, round(SR_PAGE_CROP * K)))
    c.paste(crop, x0, y0, x1 - x0, y1 - y0)
    s = (x1 - x0) / PAGE_W
    # 鼠标轨迹（画在单独一层，裁到屏幕里）
    layer = Cv(SR_W, SR_H)
    path_pts = [(x0 + px * s, y0 + py * s) for px, py in catmull(SR_TRAIL)]
    dash, gap, acc, on = 5.0, 3.6, 0.0, True
    seg = [path_pts[0]]
    for a, b in zip(path_pts, path_pts[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        acc += L
        seg.append(b)
        if acc >= (dash if on else gap):
            if on and len(seg) > 1:
                layer.line(seg, (255, 206, 84, 255), 2.4)
            seg, acc, on = [b], 0.0, not on
    for px, py in (SR_TRAIL[3], SR_TRAIL[6], SR_TRAIL[8]):  # 停留过的地方
        layer.ellipse(x0 + px * s, y0 + py * s, 3.6, outline=(255, 206, 84, 255), width=1.6)
    ex, ey = x0 + SR_TRAIL[-1][0] * s, y0 + 4
    layer.ellipse(ex, ey, 7, fill=RED, outline=WHITE, width=2)
    clip = Image.new("L", layer.im.size, 0)
    ImageDraw.Draw(clip).rectangle([x0 * F, y0 * F, x1 * F, y1 * F], fill=255)
    lay = layer.im
    lay.putalpha(ImageChops.multiply(lay.split()[-1], clip))
    c.im.alpha_composite(lay)
    c.rect(x0, y0, x1, y1, outline=(70, 80, 100, 255), width=1)
    # 时间轴
    ty = 214
    c.poly([(18, ty - 7), (18, ty + 7), (30, ty)], fill=WHITE)
    c.rect(44, ty - 3, 384, ty + 3, fill=(60, 70, 90, 255), radius=3)
    ph = 44 + 0.86 * 340
    c.rect(44, ty - 3, ph, ty + 3, fill=(200, 208, 222, 255), radius=3)
    c.ellipse(ph, ty, 6.5, fill=RED, outline=WHITE, width=2)
    c.text((SR_W - 16, SR_H - 10), "Illustration", 500, 14, (140, 150, 170, 255), anchor="rs")
    c.out().save(path)
    return {"exit_dot": (ex, ey), "playhead": (ph, ty)}


# ---------------------------------------------------------------- 总览图
def contact_sheet(items, path: Path):
    """items: [(图, 标签, 显示宽)]，按显示宽 × 0.5 排在奶油底上。"""
    W, pad, sc = 2400, 28, 0.5
    lab = ImageFont.truetype(str(FONTS / "Inter-600.ttf"), 15)
    rows, row, x = [], [], pad
    for im, name, dw in items:
        w = round(dw * sc)
        if row and x + w > W - pad:
            rows.append(row)
            row, x = [], pad
        row.append((im, name, w))
        x += w + pad
    rows.append(row)
    heights = [max(round(im.height * w / im.width) for im, _, w in r) + 30 for r in rows]
    sheet = Image.new("RGBA", (W, sum(heights) + pad * (len(rows) + 1)), (246, 241, 228, 255))
    d = ImageDraw.Draw(sheet)
    y = pad
    for r, h in zip(rows, heights):
        x = pad
        for im, name, w in r:
            t = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
            sheet.alpha_composite(t, (x, y))
            d.text((x, y + t.height + 6), name, font=lab, fill=(60, 60, 60))
            x += w + pad
        y += h + pad
    sheet.convert("RGB").save(path)


# ---------------------------------------------------------------- 主流程
def main():
    OUT.mkdir(parents=True, exist_ok=True)
    WORK.mkdir(parents=True, exist_ok=True)
    items = []  # info.json
    sheet = []  # 总览图

    def item(file, im_path, display_width=None, **kw):
        im = Image.open(OUT / file if im_path is None else im_path)
        e = {"file": file, "size": list(im.size), "display_width": display_width or dsp(im.width)}
        e.update(kw)
        items.append(e)
        return e

    # ---- 首页底图与四张标题叠图
    seed = "13"
    base_flat, _ = page_flat(None)
    base_flat.save(WORK / "home-flat.png")
    hb = parts_edge(WORK / "home-flat.png", "home-base.png", "scissor", seed)
    wx, wy = hb["window"]["x"], hb["window"]["y"]
    ox, oy = dsp(wx), dsp(wy)  # 页面左上角在 home-base 里的显示坐标
    hb_im = Image.open(OUT / "home-base.png")
    nav_spots = {k: rect_spot(*v, ox, oy) for k, v in NAV.items()}
    item("home-base.png", None, size_note="剪刀剪边加衬纸、投影；window 是页面（含浏览器外框）在成图里的位置",
         window=hb["window"], nature="hypothetical", segments="P14–P27（E–H 全程同一张；P29 口播“带回首页”）",
         text=["example.com", "Features", "Pricing", "Sign in", "Start free trial"],
         page_origin={"x": ox, "y": oy, "note": "页面左上角（显示坐标）；下面 spots 都已加上这个偏移"},
         spots={
             "headline_band": rect_spot(*HL_BAND, ox, oy), "subtitle_band": rect_spot(*SUB_BAND, ox, oy),
             "cta_button": rect_spot(*CTA, ox, oy), "product_image": rect_spot(*APP, ox, oy),
             "product_card": rect_spot(*APP_CARD, ox, oy), "trust_logos": rect_spot(*TRUST, ox, oy),
             "chat_bubble": {"x": ox + CHAT[0], "y": oy + CHAT[1], "r": CHAT[2],
                             "note": "右下角在线客服气泡，P22 问“有没有东西把视线引开”时可指它（Distraction 的候选）"},
             "page_viewport": rect_spot(*VIEWPORT, ox, oy), "address_bar": nav_spots.pop("address"),
             "logo": nav_spots.pop("logo"), **{f"nav_{k.replace(' ', '_').lower()}": v for k, v in nav_spots.items()},
         })
    overlays = {}
    for name, variant, nature, seg in (
        ("hl-reconcile", "reconcile", "hypothetical", "P14（原标题）；P25 旧版缩略图"),
        ("hl-harmony", "harmony", "illustration", "P14（营销专家改的“更漂亮”的标题，示意）"),
        ("hl-quote", "quote", "illustration", "P21（客户原话试放进标题，措辞示意）"),
        ("hl-5s", "5s", "hypothetical", "P23（五秒测试那一版，完整可见 5 秒）；P25 新版缩略图"),
    ):
        flat, meta = page_flat(variant)
        flat.save(WORK / f"{name}-flat.png")
        parts_edge(WORK / f"{name}-flat.png", f"_work-{name}.png", "scissor", seed)  # 同一种子：纸纹、剪口与底图逐像素一致
        alt = Image.open(OUT / f"_work-{name}.png")
        (OUT / f"_work-{name}.png").unlink()
        bx0, by0, bx1, by1 = meta["band"]
        box = (wx + round(bx0 * K), wy + round(by0 * K), wx + round(bx1 * K), wy + round(by1 * K))
        ov = alt.crop(box)
        # 叠图外的地方必须与底图一模一样（核对同一道工序可复现）
        diff = ImageChops.difference(alt.convert("RGB"), hb_im.convert("RGB"))
        diff.paste((0, 0, 0), box)
        if diff.getbbox():
            sys.exit(f"{name}：叠图范围外与 home-base 不一致 {diff.getbbox()}")
        save(ov, f"{name}.png")
        overlays[name] = (ov, box)
        tb = meta["text_box"]
        item(f"{name}.png", None, window={"x": 0, "y": 0, "width": ov.width, "height": ov.height}, nature=nature, segments=seg,
             text=meta["text"],
             position_in_home_base={"x_px": box[0], "y_px": box[1], "x": dsp(box[0]), "y": dsp(box[1]),
                                    "note": "不透明、底色同页面，整块盖在 home-base 这个位置上（同一显示比例 0.8）"},
             spots={"text_box": rect_spot(tb[0] - bx0, tb[1] - by0, tb[2] - bx0, tb[3] - by0),
                    "text_box_in_home_base": rect_spot(*tb, ox, oy)})

    # ---- Hypothetical 签
    tag_hypothetical_flat(WORK / "tag-hyp-flat.png")
    info = parts_edge(WORK / "tag-hyp-flat.png", "tag-hypothetical.png", "diecut", "51")
    item("tag-hypothetical.png", None, window=info["window"], nature="hypothetical", segments="P14 起（假设首页的标签，E–H 都在）",
         text=["Hypothetical home page"], spots={})

    # ---- 牛皮纸盖板
    tex, tape_top = flap_assets()
    close, opened = flap_thetas()
    for seq, thetas in (("flap-close", close), ("flap-open", opened)):
        for i, th in enumerate(thetas):
            save(flap_frame(th, tex, tape_top), f"{seq}/f-{i:03d}.png")
    closed = Image.open(OUT / "flap-close" / f"f-{len(close) - 1:03d}.png")
    save(closed, "flap-closed.png")
    canvas_off = {"x": FC_OFF[0], "y": FC_OFF[1], "x_px": round(FC_OFF[0] * K), "y_px": round(FC_OFF[1] * K),
                  "note": "帧画布左上角相对 home-base 成图左上角（显示坐标；_px 为成图像素）"}
    flap_rect_c = rect_spot(FX0, FY0, FX0 + FLAP_W, FY0 + FLAP_H)
    write_area = rect_spot(FX0 + 90, FY0 + 90, FX0 + FLAP_W - 90, FY0 + FLAP_H - 70)
    for seq, thetas, first, last in (
        ("flap-close", close, f"盖板竖在剪报上边、正对镜头只剩一条边（{THETA_E:.1f}°），只看得见胶带", "完全盖住（同 flap-closed.png）"),
        ("flap-open", opened, "完全盖住（同 flap-closed.png）", f"盖板竖起、只剩一条边（{THETA_E:.1f}°，同 flap-close 第 0 帧）"),
    ):
        im0 = Image.open(OUT / seq / "f-000.png")
        item(f"{seq}/f-%03d.png", OUT / seq / "f-000.png", count=len(thetas), fps=30, frame_size=list(im0.size),
             window={"x": 0, "y": 0, "width": im0.width, "height": im0.height}, nature="illustration",
             segments="P22 末–P27（盖住在 P24，之后揭开、再盖按主制作者的路线）", text=[],
             first_frame=first, last_frame=last, canvas_offset_in_home_base=canvas_off,
             angles_deg=[round(t, 1) for t in thetas],
             note="铰链在上边，顶上一条奶油色胶带（上半贴桌面、下半随盖板翻）；投影烤在帧里，盖板快竖直时投影淡掉",
             spots={"flap_paper": flap_rect_c})
    item("flap-closed.png", None, window={"x": 0, "y": 0, "width": closed.width, "height": closed.height}, nature="illustration",
         segments="P24 盖住后（问三问时）", text=[], canvas_offset_in_home_base=canvas_off,
         spots={"flap_paper": flap_rect_c, "writing_area": write_area})

    # ---- 秒表与指针
    stopwatch_flat(WORK / "stopwatch-flat.png")
    sw = parts_edge(WORK / "stopwatch-flat.png", "stopwatch.png", "diecut", "61")
    stopwatch_hand(OUT / "stopwatch-hand.png")
    piv_dial = (dsp(sw["window"]["x"] + SW_C[0] * K), dsp(sw["window"]["y"] + SW_C[1] * K))
    piv_hand = (HAND_S / 2, HAND_S / 2)
    item("stopwatch.png", None, window=sw["window"], nature="illustration", segments="P23（五秒走一圈）、P27（同一个计时器）",
         text=["1", "2", "3", "4", "5", "5-second test"],
         spots={"pivot": {"x": piv_dial[0], "y": piv_dial[1]}, "dial_radius": SW_R - 14,
                "hand_top_left": {"x": round(piv_dial[0] - piv_hand[0], 1), "y": round(piv_dial[1] - piv_hand[1], 1),
                                  "note": "stopwatch-hand.png 按同一比例（成图宽 × 0.8）放在这里，转轴就对上"}})
    item("stopwatch-hand.png", None, window={"x": 0, "y": 0, "width": round(HAND_S * K), "height": round(HAND_S * K)},
         nature="illustration", segments="P23", text=[],
         pivot_in_hand={"x": piv_hand[0], "y": piv_hand[1], "px": round(HAND_S * K / 2), "note": "转轴在图正中（transformOrigin 50% 50%）"},
         pivot_in_dial={"x": piv_dial[0], "y": piv_dial[1]},
         rotation="0° 指向顶上的 5（起点），顺时针 72°/秒，5 秒转满 360° 回到顶上", spots={})

    # ---- 计时器标签卡翻面
    front, fsize = label_face(["Did they", "understand?"], NAVY)
    back, _ = label_face(["Would they", "stop?"], CORAL)
    n = 14
    tl_thetas = []
    for i in range(n):
        t = i / (n - 1)
        tl_thetas.append(180 * t * t * (3 - 2 * t))
    switch = next(i for i, th in enumerate(tl_thetas) if th > 90)
    for i, th in enumerate(tl_thetas):
        save(label_frame(th, front, back), f"timer-label/f-{i:03d}.png")
    save(Image.open(OUT / "timer-label" / "f-000.png"), "timer-label-front.png")
    save(Image.open(OUT / "timer-label" / f"f-{n - 1:03d}.png"), "timer-label-back.png")
    card_spot = rect_spot(TL_X0, TL_Y0, TL_X0 + TL_W, TL_Y0 + TL_H)
    im0 = Image.open(OUT / "timer-label" / "f-000.png")
    item("timer-label/f-%03d.png", OUT / "timer-label" / "f-000.png", count=n, fps=30, frame_size=list(im0.size),
         window={"x": 0, "y": 0, "width": im0.width, "height": im0.height}, nature="illustration", segments="P27（看懂了吗 → 愿意停吗）",
         text=["Did they understand?", "Would they stop?"], first_frame="正面 Did they understand?（藏青）",
         last_frame="背面 Would they stop?（珊瑚）", switch_frame=switch, angles_deg=[round(t, 1) for t in tl_thetas],
         note=f"沿上边（两个环）翻，第 {switch} 帧起换成背面；三张同一画布，可直接换图",
         spots={"card": card_spot, "rings": [{"x": x, "y": TL_Y0} for x in TL_RINGS]})
    for nm, side, seg in (("timer-label-front.png", "Did they understand?", "P23–P27 翻面前"), ("timer-label-back.png", "Would they stop?", "P27 翻面后")):
        item(nm, None, window={"x": 0, "y": 0, "width": im0.width, "height": im0.height}, nature="illustration", segments=seg,
             text=[side], spots={"card": card_spot})

    # ---- A/B 测试卡与绿勾
    old_full, _ = page_flat("reconcile")
    new_full, _ = page_flat("5s")   # v2：新版 = P23 五秒测试那一版（审稿第 18 条），不再用 P21 客户原话版
    ab_test_flat(WORK / "ab-flat.png", old_full, new_full)
    ab = parts_edge(WORK / "ab-flat.png", "ab-test.png", "torn", "71")
    aox, aoy = dsp(ab["window"]["x"]), dsp(ab["window"]["y"])
    ab_check_flat(WORK / "ab-check-flat.png")
    ck = parts_edge(WORK / "ab-check-flat.png", "ab-check.png", "diecut", "72")
    ck_c = (dsp(ck["window"]["x"] + AB_CHECK_C[0] * K), dsp(ck["window"]["y"] + AB_CHECK_C[1] * K))
    ck_spot = (aox + AB_CHECK_AT[0], aoy + AB_CHECK_AT[1])
    ck_pos = {"x": round(ck_spot[0] - ck_c[0], 1), "y": round(ck_spot[1] - ck_c[1], 1)}
    item("ab-test.png", None, window=ab["window"], nature="illustration", segments="P25（拟议测试，没有报告结果）",
         text=["Proposed A/B test", "Visitors", "50%", "50%", "Old page", "New page", "Orders", "No results reported",
               "Orders", "No results reported", "Illustration only"],
         note="缩略图是 home-base + hl-reconcile（旧）和 hl-5s（新，同 P23）缩小；卡上没烤绿勾，绿勾单独一张 ab-check.png",
         spots={"check_center": {"x": ck_spot[0], "y": ck_spot[1]}, "old_thumb": rect_spot(*AB_OLD, aox, aoy),
                "new_thumb": rect_spot(*AB_NEW, aox, aoy), "pill_old": {"x": aox + AB_PILLS[0][0], "y": aoy + AB_PILLS[0][1]},
                "pill_new": {"x": aox + AB_PILLS[1][0], "y": aoy + AB_PILLS[1][1]},
                "orders_old": rect_spot(*AB_CELLS[0], aox, aoy), "orders_new": rect_spot(*AB_CELLS[1], aox, aoy)})
    item("ab-check.png", None, window=ck["window"], nature="illustration", segments="P25（原片新版旁的绿勾，示意）", text=[],
         position_in_ab_test={**ck_pos, "note": "ab-check.png 左上角放在 ab-test.png 的这个位置（同一比例），勾心落在新版缩略图右上角"},
         spots={"check_center": {"x": ck_c[0], "y": ck_c[1]}})

    # ---- LIFT
    W, H, b = lift_title_flat(WORK / "lift-title-flat.png")
    info = parts_edge(WORK / "lift-title-flat.png", "lift-title.png", "diecut", "80")
    item("lift-title.png", None, window=info["window"], nature="real-source", segments="P22", text=["LIFT Model"],
         source="LIFT Model 的名字按审稿 P22（原片转述的 Claude 答复）", spots={})
    for k, (nm, text, group) in enumerate(LIFT):
        W, H, b = lift_tag_flat(WORK / f"{nm}-flat.png", text, group)
        info = parts_edge(WORK / f"{nm}-flat.png", f"{nm}.png", "diecut", str(81 + k))
        lx, ly = dsp(info["window"]["x"]), dsp(info["window"]["y"])
        item(f"{nm}.png", None, window=info["window"], nature="real-source", segments=f"P22（第{'一' if group == 1 else '二'}组）",
             text=[text], group=group, color="navy" if group == 1 else "coral",
             source="LIFT 六项名称按审稿 P22", spots={"eyelet": {"x": round(lx + 19, 1), "y": round(ly + H / 2, 1)},
                                                  "tip": {"x": lx, "y": round(ly + H / 2, 1)}})

    # ---- 热图层、热图报告、访问录屏
    vp_w, vp_h = round(PAGE_W * K), round((PAGE_H - CHROME_H) * K)
    hov = heat_overlay(vp_w, vp_h)
    save(hov, "heatmap-overlay.png")
    pos = (wx, wy + round(CHROME_H * K))
    item("heatmap-overlay.png", None, window={"x": 0, "y": 0, "width": vp_w, "height": vp_h}, nature="illustration", segments="P20",
         text=[], position_in_home_base={"x_px": pos[0], "y_px": pos[1], "x": dsp(pos[0]), "y": dsp(pos[1]),
                                         "note": "盖在页面视口（浏览器外框以下）上"},
         spots={"headline_hot": {"x": 250, "y": 196 - CHROME_H}, "button_hot": {"x": 146, "y": 383 - CHROME_H}})
    ref_page, _ = page_flat("reconcile")
    hs = heatmap_card_flat(WORK / "heatmap-card-flat.png", ref_page)
    info = parts_edge(WORK / "heatmap-card-flat.png", "heatmap-card.png", "torn", "91")
    hx, hy = dsp(info["window"]["x"]), dsp(info["window"]["y"])
    item("heatmap-card.png", None, window=info["window"], nature="illustration", segments="P20", text=["Heat map", "More", "Less", "Illustration"],
         spots={"thumb": rect_spot(*HC_THUMB, hx, hy), "headline_hot": {"x": round(hx + hs["headline_hot"][0], 1), "y": round(hy + hs["headline_hot"][1], 1)},
                "button_hot": {"x": round(hx + hs["button_hot"][0], 1), "y": round(hy + hs["button_hot"][1], 1)}})
    ss_ = session_rec_flat(WORK / "session-rec-flat.png", ref_page)
    info = parts_edge(WORK / "session-rec-flat.png", "session-rec.png", "scissor", "92")
    sx, sy = dsp(info["window"]["x"]), dsp(info["window"]["y"])
    item("session-rec.png", None, window=info["window"], nature="illustration", segments="P20",
         text=["Session recording", "REC", "Illustration"],
         spots={"screen": rect_spot(*SR_SCREEN, sx, sy), "exit_dot": {"x": round(sx + ss_["exit_dot"][0], 1), "y": round(sy + ss_["exit_dot"][1], 1),
                                                                      "note": "鼠标在这里离开页面（红点）"},
                "playhead": {"x": round(sx + ss_["playhead"][0], 1), "y": round(sy + ss_["playhead"][1], 1)}})

    # ---- 贴在首页上的卡片垫的深投影
    for nm in ["tag-hypothetical", "stopwatch", "ab-test", "heatmap-card", "session-rec", "lift-title"] + [x[0] for x in LIFT]:
        m12.deep_shadow(OUT / f"{nm}.png", OUT / f"{nm}-shadow.png", shrink=HS)  # 深投影不要高清，仍按 K0 存
        im = Image.open(OUT / f"{nm}-shadow.png")
        p = m12.SHADOW_PAD
        item(f"{nm}-shadow.png", None, display_width=round(im.width / K0, 1), nature="illustration", segments="同 " + nm,
             note=f"垫在 {nm}.png 下面（z −1）：左上角放在卡片左上角往左、往上各 {round(p / K0, 1)} 显示像素处，再向右下偏 (6, 10)（同开头第 3 版的做法）",
             window={"x": p, "y": p, "width": im.width - 2 * p, "height": im.height - 2 * p}, text=[], spots={})

    # ---- 总览图（按 info.json 的位置合成，顺带核对对位）
    def on_base(*layers):
        im = hb_im.copy()
        for lay, (x, y) in layers:
            im.alpha_composite(lay, (x, y))
        return im

    for name in ("hl-reconcile", "hl-harmony", "hl-quote", "hl-5s"):
        ov, box = overlays[name]
        sheet.append((on_base((ov, box[:2])), f"home-base + {name}", dsp(hb_im.width)))
    sheet.append((on_base((overlays["hl-harmony"][0], overlays["hl-harmony"][1][:2]), (hov, pos)), "home-base + heatmap-overlay", dsp(hb_im.width)))
    sheet.append((hb_im, "home-base (headline band blank)", dsp(hb_im.width)))
    big = Image.new("RGBA", (hb_im.width - round(FC_OFF[0] * K) + 200, hb_im.height - round(FC_OFF[1] * K) + 200), (0, 0, 0, 0))
    for seq, idx in (("flap-close", (0, 3, 6, 9, 12, 13, 14)), ("flap-open", (4, 8, 11))):
        for i in idx:
            fr = Image.open(OUT / seq / f"f-{i:03d}.png")
            im = Image.new("RGBA", (fr.width, fr.height), (0, 0, 0, 0))
            im.alpha_composite(on_base((overlays["hl-5s"][0], overlays["hl-5s"][1][:2])), (-round(FC_OFF[0] * K), -round(FC_OFF[1] * K)))
            im.alpha_composite(fr)
            sheet.append((im, f"{seq} f-{i:03d}", dsp(fr.width) * 0.45))
    swi = Image.open(OUT / "stopwatch.png").copy()
    hand = Image.open(OUT / "stopwatch-hand.png").rotate(-144, resample=Image.BICUBIC)
    swi.alpha_composite(hand, (round((piv_dial[0] - piv_hand[0]) * K), round((piv_dial[1] - piv_hand[1]) * K)))
    sheet.append((swi, "stopwatch + hand (at 2 s)", dsp(swi.width)))
    for i in range(0, n):
        fr = Image.open(OUT / "timer-label" / f"f-{i:03d}.png")
        if i in (0, 3, 5, 6, 7, 8, 10, 13):
            sheet.append((fr, f"timer-label f-{i:03d}", dsp(fr.width) * 0.7))
    for nm in ["tag-hypothetical", "lift-title"] + [x[0] for x in LIFT]:
        im = Image.open(OUT / f"{nm}.png")
        sheet.append((im, nm, dsp(im.width)))
    abi = Image.open(OUT / "ab-test.png").copy()
    abi.alpha_composite(Image.open(OUT / "ab-check.png"), (round(ck_pos["x"] * K), round(ck_pos["y"] * K)))
    sheet.append((abi, "ab-test + ab-check", dsp(abi.width)))
    for nm in ("heatmap-card", "session-rec"):
        im = Image.open(OUT / f"{nm}.png")
        sheet.append((im, nm, dsp(im.width)))
    contact_sheet(sheet, OUT / "contact.png")
    item("contact.png", None, nature="illustration", segments="总览（不进片）", text=[], window=None, spots={})

    meta = {"scale": f"成图 1 像素 = 显示 {1 / K:g} 像素（所有图按显示大小 {K:g} 倍存；*-shadow.png 仍按 {K0:g} 倍）；display_width = 成图宽 ÷ {K:g}；spots 坐标是显示像素，相对成图左上角",
            "brand": "页面只有抽象标志，没有品牌名；地址栏 example.com（保留域名）",
            "script": "channels/raychui/episodes/01-page-three/scripts/make13_homepage.py"}
    (OUT / "info.json").write_text(json.dumps({"meta": meta, "items": items}, ensure_ascii=False, indent=1) + "\n")
    for p in sorted(x for x in OUT.rglob("*") if x.is_file()):
        print(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {OUT_REL}/{p.relative_to(OUT).as_posix()}")


if __name__ == "__main__":
    main()
