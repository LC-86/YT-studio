"""第 07 步（#13，全片素材 · ghj 区）：H、J 两章（P27–P30、P35–P37）的卡片、深色素材、翻面序列帧和小画。

    RAYCHUI_MEDIA_ROOT=… uv run --quiet --with pillow python -I scripts/make13_ghj.py

输出到 $RAYCHUI_MEDIA_ROOT/episodes/01-page-three/assets/full/ghj/，结束时打印 shasum 格式的清单行（路径相对
RAYCHUI_MEDIA_ROOT），由主制作者统一登记进期目录 media.sha256（本脚本不改它）。每张图先按“显示尺寸”排版，
再按 2 倍存平面原图（K = 2.0，即 2 倍超采样的原画；原来 1.25 倍），最后用部件库 `parts make edge` 加纸边与投影；坐标、字号都按显示尺寸写。
印刷字用 v11 素材里的 Inter，粉笔字和手写痕迹用 v11 字体目录里的 Kalam（SIL OFL）。屏上一律英文，依据《中英对照审稿》H、J 两节。

P27（名词变动词）
- web-index.png     行业索引卡盒（示意）：卡片竖插，后排三张页签 Film / Retail / Video，最前面抽起的一张 Web design，
                    卡上叠着三张几乎一样的首页缩略图（“要首页就得到一堆首页”）。透明底，diecut 贴纸边。
- book.png          书目卡（真实书名与作者，排版卡，不仿封面）：BOOK / The Art of Innovation / Tom Kelley and Jonathan Littman。藏青卡，撕边。
- noun-verb.png     名词／动词卡（示意）：NOUN 栏印 home page（主制作者划掉），VERB 栏两条空线（主制作者手写）。撕边。
P28–P29（借别的行业）
- trailer.png       深色电影胶片条（示意，显示约 440×158，4:3 的格子放不下 220 高）：4 格，第 1 格最亮（橙黄爆光里跃起的剪影），其余三格是暗的夜景。diecut。
- phone-video.png   竖屏手机放短视频（示意）：人物剪影、大字幕条 WAIT FOR IT…、进度条；不出现任何平台标志。diecut。
- window.png        百货橱窗（示意）：条纹遮阳篷、玻璃、两个模特、手袋和鞋，不画最抢眼的那件。撕边。
- window-flashy.png 那件最抢眼的摆设：一大团亮闪闪的气球（P29 小炸把它拿开），diecut；摆放位置写在 info.json。
P30（季报：拿掉名词）
- qr-front.png / qr-back.png   “Quarterly report” 名词卡与空白背面（三条写字的浅线）。撕边，同一撕口。
                    v2：正面是开头那张第三页的缩印（opening-v2/page3-sheet + opening/page3-q3，带 PAGE 3 页签和本季柱形），
                    上方藏青 NOUN 色带写 Quarterly report——观众一眼认出是开头的季报（v1 只有字）。
- qr-flip/f-000…f-027.png      名词卡沿左边铰链翻到背面：28 帧、60 fps（0.47 秒），第 14 帧换成背面；第 0 帧即 qr-front，第 27 帧即 qr-back。
                    v2：原来 14 帧、30 fps；正面换成深色缩印后每一步变化太大，检查工具判成画面突变，改成每 1/60 秒一帧。
P35（Dantzig）
- blackboard.png    深色黑板（示意）：两道统计题的粉笔草写（只是记号和式子，不是真题、不写结论，每道以 “= ?” 收尾），
                    上方留标题位置，右下角粉笔小字 Berkeley · 1939；木框左下角印 Illustration。撕边。
- bb-homework.png / bb-unsolved.png   标题粉笔字叠图：Homework? / Two unsolved statistics problems（与 blackboard.png 同尺寸、透明底、对齐）。
- notebook.png      打开的横线笔记本（空白），diecut；notebook-written.png 同尺寸透明底叠图：抄下来的两道题（蓝黑手写痕迹）。
P36（不可能被打破以后）
- track.png         卡一（真实事件，Felix 原文）：墨线跑道 + 秒表小画；三行 One mile / May 1954 / 46 days later（最后一行单独可遮）。撕边。
- marathon.png      卡二（真实成绩，世界田联赛事报道）：深色 LED 计时牌 London Marathon 2026 / Sabastian Sawe 1:59:30，第二行暗着；
                    marathon-row2.png 同尺寸透明底叠图：Yomif Kejelcha 1:59:41（点亮的 LED 和名字）。撕边。
- *-shadow.png      要压在别的白卡上的几张（web-index、book、noun-verb、qr、track、notebook）垫的深投影，做法同 make12 的 deep_shadow()；
                    qr-shadow.png 由 qr-front / qr-back 共用（同一撕口）。
- contact.png       总览（奶油底，每张下面标文件名；叠图画在各自的底图上）。
- info.json         每个文件一项：size、window、display_width、nature、segments、text、spots（坐标相对成图左上角，按显示宽度换算）。
"""

import hashlib
import json
import math
import os
import random
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # import make12 时不在 scripts/ 下留 __pycache__
sys.path.insert(0, str(Path(__file__).resolve().parent))
import make12_assets as m12  # noqa: E402
from make12_assets import CORAL, CREAM, FONTS, INK, LIGHT, MEDIA, NAVY, RULE, SS, WHITE, deep_shadow, font  # noqa: E402
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont  # noqa: E402

K = m12.HD_K  # 平面原图 = 显示尺寸 × 2（1080P 成片；原来 1.25）
K0 = 1.25  # 旧倍数：撕边、纸边、留白、投影的像素数按它生成，再放大 HS = K / K0 倍，显示几何不变
HS = K / K0
OUT_REL = "episodes/01-page-three/assets/full/ghj"
OUT = MEDIA / OUT_REL
WORK = Path(os.environ.get("TMPDIR", "/tmp")) / "yt13-ghj"
SHADOW_PAD = m12.SHADOW_PAD

INKC = (28, 28, 28, 255)  # v11 墨线
YELLOW = (242, 201, 76, 255)
SAGE = (163, 190, 156, 255)
KRAFT = (196, 152, 106, 255)
KRAFT_DK = (150, 108, 70, 255)
DARK1 = (21, 27, 38, 255)  # #151B26
DARK2 = (27, 42, 74, 255)  # #1B2A4A
CHALK = (238, 238, 226, 255)
PEN = (36, 54, 110, 255)  # 笔记本上的蓝黑笔迹
CLEAR = (0, 0, 0, 0)


def hand(size: float) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONTS / "Kalam-Bold.ttf"), int(round(size * SS)))


def text_w(s: str, f) -> float:
    return f.getlength(s) / SS


def fit(s: str, make, size: float, maxw: float):
    """字号从 size 往下减，直到宽度不超过 maxw。make(size) 返回字体。"""
    while size > 8 and text_w(s, make(size)) > maxw:
        size -= 0.5
    return make(size), size


def noise_l(w: int, h: int, seed: int) -> Image.Image:
    return Image.frombytes("L", (w, h), random.Random(seed).randbytes(w * h))


# ---------------------------------------------------------------- 画布（显示坐标，存图时 ×K）
class Cv(m12.Canvas):
    def __init__(self, w, h, bg=CREAM):
        super().__init__(w, h, bg)

    def out(self, k=K) -> Image.Image:
        return self.im.resize((round(self.w * k), round(self.h * k)), Image.LANCZOS)

    def save(self, path: Path, k=K):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.out(k).save(path)

    @staticmethod
    def P(pts):
        return [(x * SS, y * SS) for x, y in pts]

    def _layered(self, fn, *colors):
        """ImageDraw 在 RGBA 图上不混合半透明色（直接覆盖成半透明像素），半透明的画在单独一层再叠上来。"""
        if not any(c is not None and len(c) == 4 and 0 < c[3] < 255 for c in colors):
            return fn()
        layer = Image.new("RGBA", self.im.size, CLEAR)
        d0, self.d = self.d, ImageDraw.Draw(layer)
        try:
            fn()
        finally:
            self.d = d0
        self.im.alpha_composite(layer)

    def rect(self, x0, y0, x1, y1, fill=None, outline=None, width=1, radius=0):
        self._layered(lambda: m12.Canvas.rect(self, x0, y0, x1, y1, fill, outline, width, radius), fill, outline)

    def line(self, x0, y0, x1, y1, fill=RULE, width=1):
        self._layered(lambda: m12.Canvas.line(self, x0, y0, x1, y1, fill, width), fill)

    def poly(self, pts, fill=None):
        self._layered(lambda: self.d.polygon(self.P(pts), fill=fill), fill)

    def ellipse(self, box, fill=None, outline=None, width=1):
        self._layered(lambda: self.d.ellipse([v * SS for v in box], fill=fill, outline=outline, width=round(width * SS) if outline else 0), fill, outline)

    def ink(self, pts, width=4.0, fill=INKC, amp=0.8, seed=0, closed=False):
        self._layered(lambda: self._ink(pts, width, fill, amp, seed, closed), fill)

    def _ink(self, pts, width, fill, amp, seed, closed):
        """v11 那种黑墨手绘线：略抖、圆头。"""
        pts = wobble(list(pts) + ([pts[0]] if closed else []), random.Random(seed), amp)
        self.d.line(self.P(pts), fill=fill, width=max(1, round(width * SS)), joint="curve")
        r = width / 2
        for x, y in (pts[0], pts[-1]):
            self.d.ellipse([(x - r) * SS, (y - r) * SS, (x + r) * SS, (y + r) * SS], fill=fill)

    def ink_ellipse(self, cx, cy, rx, ry, width=4.0, fill=INKC, seed=0, a0=-0.6, over=0.22):
        n = 72
        pts = [(cx + rx * math.cos(a0 + (2 * math.pi + over) * i / n), cy + ry * math.sin(a0 + (2 * math.pi + over) * i / n)) for i in range(n + 1)]
        self.ink(pts, width, fill, amp=0.7, seed=seed)

    def paste(self, other: "Cv", x, y, rotate=0.0):
        im = other.im if not rotate else other.im.rotate(rotate, resample=Image.BICUBIC, expand=True)
        if rotate:
            x -= (im.width - other.im.width) / 2 / SS
            y -= (im.height - other.im.height) / 2 / SS
        self.im.alpha_composite(im, (round(x * SS), round(y * SS)))


def wobble(pts, rnd, amp=0.8, step=6.0):
    out, j = [], 0.0
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        if L == 0:
            continue
        nx, ny = -(y1 - y0) / L, (x1 - x0) / L
        n = max(1, int(L / step))
        for i in range(n):
            t = i / n
            j = 0.6 * j + rnd.uniform(-amp, amp) * 0.7
            out.append((x0 + (x1 - x0) * t + nx * j, y0 + (y1 - y0) * t + ny * j))
    out.append(pts[-1])
    return out


def rrect_mask(w, h, r) -> Image.Image:
    m = Image.new("L", (w * SS, h * SS), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w * SS - 1, h * SS - 1], radius=r * SS, fill=255)
    return m


def vgrad(w, h, top, bottom) -> Image.Image:
    im = Image.new("RGBA", (w * SS, h * SS))
    d = ImageDraw.Draw(im)
    for y in range(h * SS):
        t = y / max(1, h * SS - 1)
        d.line([(0, y), (w * SS, y)], fill=tuple(round(a + (b - a) * t) for a, b in zip(top, bottom)))
    return im


# ---------------------------------------------------------------- 粉笔
def chalkify(mask: Image.Image, seed: int, color=CHALK) -> Image.Image:
    """把白字蒙版变成粉笔字：细碎的掉粉 + 一块块轻重不匀。"""
    w, h = mask.size
    speck = noise_l(w, h, seed).point(lambda v: 255 if v > 75 else int(v * 2.6))
    speck = speck.filter(ImageFilter.GaussianBlur(0.6))
    low = noise_l(w // 18 + 2, h // 18 + 2, seed + 1).resize((w, h), Image.BICUBIC).point(lambda v: int(165 + v * 90 / 255))
    a = ImageChops.multiply(ImageChops.multiply(mask, speck), low)
    layer = Image.new("RGBA", (w, h), color)
    layer.putalpha(a)
    return layer


def formula(d: ImageDraw.ImageDraw, x, y, s: str, f, fs, fill=255):
    """在 (x, y)（显示坐标，基线）写一行式子：'_c' 下标、'^c' 上标（一个字符）。返回行宽。"""
    cx = x * SS
    i = 0
    while i < len(s):
        ch = s[i]
        if ch in "_^" and i + 1 < len(s):
            dy = 0.28 if ch == "_" else -0.42
            d.text((cx, (y + dy * f.size / SS) * SS), s[i + 1], font=fs, fill=fill, anchor="ls")
            cx += fs.getlength(s[i + 1])
            i += 2
            continue
        d.text((cx, y * SS), ch, font=f, fill=fill, anchor="ls")
        cx += f.getlength(ch)
        i += 1
    return cx / SS - x


def formula_w(s: str, f, fs) -> float:
    w, i = 0.0, 0
    while i < len(s):
        if s[i] in "_^" and i + 1 < len(s):
            w += fs.getlength(s[i + 1])
            i += 2
        else:
            w += f.getlength(s[i])
            i += 1
    return w / SS


# 两道题：只是记号和式子的草写，不是真题，不写任何结论（每道以 “= ?” 收尾）
PROBLEMS = [
    ["1.", "x_1, x_2, … x_n  ~  f(x, a)", "E[ t(X) ] = ∫ t(x) f(x, a) dx", "t(x) = ?"],
    ["2.", "P( T > c | H ) ≤ k", "max  ∫_R  g(x) dx", "R = ?"],
]


# 笔记本一页窄，抄的时候把长的那行折成两行
NB_PROBLEMS = [
    ["1.", "x_1 … x_n  ~  f(x, a)", "E[ t(X) ] =", "   ∫ t(x) f(x, a) dx", "t(x) = ?"],
    PROBLEMS[1],
]


def write_problems(d, cols, y0, size, line_h, maxw, curve_at=None, width=3.0, problems=PROBLEMS):
    """把两道题写进 cols=[x1, x2]，每行按 maxw 自动缩字号。"""
    maxws = maxw if isinstance(maxw, (list, tuple)) else [maxw] * len(cols)
    for x, lines, maxw in zip(cols, problems, maxws):
        for j, s in enumerate(lines):
            sz = size * (1.25 if j == 0 else 1.0)
            f = hand(sz)
            while formula_w(s, f, hand(sz * 0.62)) > maxw and sz > 10:
                sz -= 0.5
                f = hand(sz)
            formula(d, x + (0 if j == 0 else 14), y0 + j * line_h, s, f, hand(sz * 0.62))
    if curve_at:  # 第 2 题旁边一条钟形曲线，右尾打斜线
        cx, cy, w, h = curve_at
        pts = [(cx + w * (i / 40 - 0.5), cy - h * math.exp(-((i / 40 - 0.5) * 5) ** 2)) for i in range(41)]
        d.line([(px * SS, py * SS) for px, py in pts], fill=255, width=round(width * SS), joint="curve")
        d.line([((cx - w / 2) * SS, cy * SS), ((cx + w / 2) * SS, cy * SS)], fill=255, width=round(width * 0.8 * SS))
        for i in range(29, 40, 2):
            px, py = pts[i]
            d.line([(px * SS, (py + 2) * SS), ((px + 4) * SS, cy * SS)], fill=255, width=round(width * 0.6 * SS))


# ================================================================ P27
def draw_thumb(c: Cv, x, y, w, h, hero, seed):
    """一张首页缩略图：导航条、主图块、标题条、按钮、三栏。三张几乎一样，只差一点主图块的色。"""
    t = Cv(w, h, bg=WHITE)
    t.rect(0, 0, w, 12, fill=(232, 234, 238, 255))
    t.ellipse((5, 3, 11, 9), fill=NAVY)
    for k in range(3):
        t.rect(w - 44 + k * 13, 5, w - 36 + k * 13, 7, fill=LIGHT)
    t.rect(5, 17, w - 5, 17 + h * 0.42, fill=hero)
    t.rect(11, 25, w * 0.58, 30, fill=WHITE)
    t.rect(11, 34, w * 0.42, 37, fill=(255, 255, 255, 200))
    t.rect(11, 42, 38, 49, fill=CORAL, radius=3)
    cw = (w - 20) / 3
    for k in range(3):
        cx = 5 + k * (cw + 5)
        t.rect(cx, h - 22, cx + cw, h - 18, fill=(200, 204, 212, 255))
        t.rect(cx, h - 14, cx + cw * 0.8, h - 11, fill=(222, 225, 230, 255))
    t.rect(0, 0, w, h, outline=(150, 156, 168, 255), width=1)
    c.paste(t, x, y, rotate=(4, -2, 1)[seed % 3])


def web_index(path: Path):
    w, h = 440, 300
    c = Cv(w, h, bg=CLEAR)
    # 盒子里侧的后壁（比正面暗）
    c.poly([(40, 150), (400, 150), (412, 196), (28, 196)], fill=KRAFT_DK)
    # 后排三张卡：越往后越高，页签错开
    back = [  # (卡顶, 页签左, 页签右, 字, 页签色, 卡色)
        (92, 326, 392, "Video", CORAL, (250, 247, 240, 255)),
        (108, 262, 324, "Retail", YELLOW, (240, 244, 250, 255)),
        (124, 326, 392, "Film", SAGE, (250, 247, 240, 255)),
    ]
    for k, (top, t0, t1, label, tab, body) in enumerate(back):
        c.rect(t0, top - 28, t1, top + 2, fill=tab, radius=5)
        c.rect(48, top, 392, 200, fill=body)
        c.ink([(t0, top), (t0 + 2, top - 26), (t1 - 2, top - 26), (t1, top)], 3, seed=20 + k)
        c.ink([(48, 200), (48, top), (t0, top)], 3, seed=30 + k)
        c.ink([(t1, top), (392, top), (392, 200)], 3, seed=40 + k)
        c.text(((t0 + t1) / 2, top - 13), label, font(700, 15), INK, anchor="mm")
    # 最前面抽起的一张：Web design，卡上三张很像的首页
    fc = Cv(222, 214, bg=CLEAR)
    fc.rect(0, 40, 222, 214, fill=WHITE)
    fc.rect(10, 4, 162, 42, fill=NAVY, radius=6)
    fc.text((86, 23), "Web design", font(800, 22), WHITE, anchor="mm")
    fc.ink([(0, 214), (0, 40), (10, 40), (12, 6), (160, 6), (162, 40), (222, 40), (222, 214)], 3.5, seed=50)
    for k, (tx, ty, hero) in enumerate([(12, 58, (122, 150, 196, 255)), (68, 66, (112, 142, 192, 255)), (124, 56, (126, 154, 200, 255))]):
        draw_thumb(fc, tx, ty, 84, 82, hero, k)
    c.paste(fc, 26, 26, rotate=5)
    # 盒子正面：牛皮纸色，标签牌 INDUSTRIES，拉环
    c.poly([(24, 194), (416, 194), (404, 294), (36, 294)], fill=KRAFT)
    c.ink([(24, 194), (416, 194), (404, 294), (36, 294)], 4, seed=60, closed=True)
    c.ink([(30, 206), (410, 206)], 2, fill=(120, 84, 50, 255), seed=61)
    c.rect(160, 224, 280, 254, fill=(232, 230, 222, 255), radius=4)
    c.ink([(160, 224), (280, 224), (280, 254), (160, 254)], 2.5, seed=62, closed=True)
    c.text((220, 239), "INDUSTRIES", font(800, 14), NAVY, anchor="mm", spacing=0)
    c.d.arc([206 * SS, 256 * SS, 234 * SS, 282 * SS], 0, 180, fill=INKC, width=3 * SS)
    c.save(path)
    return {"text": ["Web design", "Film", "Retail", "Video", "INDUSTRIES"]}


def book_card(path: Path):
    w, h = 340, 200
    c = Cv(w, h, bg=NAVY)
    c.rect(0, 0, 14, h, fill=CORAL)
    c.text((34, 22), "BOOK", font(800, 15), (240, 160, 130, 255), spacing=2.0)
    ft, _ = fit("Innovation", lambda s: font(800, s), 38, w - 60)
    c.text((34, 44), "The Art of", ft, WHITE)
    c.text((34, 88), "Innovation", ft, WHITE)
    c.line(34, 142, 90, 142, CORAL, 3)
    fa, _ = fit("Jonathan Littman", lambda s: font(600, s), 20, w - 60)
    c.text((34, 150), "Tom Kelley and", fa, (206, 214, 230, 255))
    c.text((34, 174), "Jonathan Littman", fa, (206, 214, 230, 255))
    c.save(path)
    return {"text": ["BOOK", "The Art of Innovation", "Tom Kelley and Jonathan Littman"]}


def noun_verb(path: Path):
    w, h = 460, 220
    c = Cv(w, h, bg=CREAM)
    c.rect(0, 0, 96, 104, fill=NAVY)
    c.rect(0, 104, 96, h, fill=CORAL)
    c.text((48, 52), "NOUN", font(800, 22), WHITE, anchor="mm", spacing=0)
    c.text((48, 162), "VERB", font(800, 22), WHITE, anchor="mm", spacing=0)
    c.line(96, 104, w, 104, RULE, 2)
    f = font(700, 46)
    c.text((122, 52), "home page", f, INK, anchor="lm")
    x0, y0, x1, y1 = f.getbbox("home page", anchor="lm")
    noun_box = (122 + x0 / SS, 52 + y0 / SS, (x1 - x0) / SS, (y1 - y0) / SS)
    lines = [(122, 152, 314), (122, 198, 314)]
    for x, y, lw in lines:
        c.line(x, y, x + lw, y, LIGHT, 2)
    c.save(path)
    return {"text": ["NOUN", "home page", "VERB"], "noun_box": noun_box, "verb_lines": lines}


# ================================================================ P28–P29
def film_frame(kind: int, w=100, h=86) -> Cv:
    f = Cv(w, h, bg=(14, 16, 22, 255))
    if kind == 0:  # 最亮的一格：橙黄爆光，跃起的剪影
        f.im = vgrad(w, h, (255, 214, 92, 255), (245, 120, 52, 255))
        f.d = ImageDraw.Draw(f.im)
        cx, cy = 54, 40
        for i in range(16):
            a0 = i * math.pi / 8
            f.poly([(cx, cy), (cx + 120 * math.cos(a0), cy + 120 * math.sin(a0)), (cx + 120 * math.cos(a0 + 0.2), cy + 120 * math.sin(a0 + 0.2))],
                   fill=(255, 238, 170, 150) if i % 2 else (255, 190, 80, 110))
        for r, col in ((30, (255, 244, 200, 200)), (17, (255, 253, 240, 255))):
            f.ellipse((cx - r, cy - r, cx + r, cy + r), fill=col)
        blk = (20, 18, 22, 255)
        f.ellipse((45, 14, 57, 26), fill=blk)  # 头
        f.ink([(50, 28), (46, 50)], 9, blk, amp=0.2, seed=1)  # 身
        f.ink([(48, 34), (34, 24), (26, 16)], 5, blk, amp=0.2, seed=2)  # 手臂上扬
        f.ink([(49, 34), (64, 28), (74, 18)], 5, blk, amp=0.2, seed=3)
        f.ink([(46, 50), (34, 60), (28, 74)], 6, blk, amp=0.2, seed=4)  # 腿
        f.ink([(47, 50), (62, 58), (72, 52)], 6, blk, amp=0.2, seed=5)
        for k in range(3):
            f.line(10, 50 + k * 9, 24 - k * 3, 50 + k * 9, (255, 252, 236, 230), 2)
        f.rect(0, h - 10, w, h, fill=(60, 30, 20, 120))
    elif kind == 1:  # 夜里的城市
        f.im = vgrad(w, h, (22, 30, 50, 255), (12, 16, 28, 255))
        f.d = ImageDraw.Draw(f.im)
        f.ellipse((72, 10, 82, 20), fill=(120, 124, 120, 255))
        rnd = random.Random(7)
        x = 0
        while x < w:
            bw, bh = rnd.randint(12, 20), rnd.randint(26, 56)
            f.rect(x, h - bh, x + bw, h, fill=(30, 38, 58, 255))
            for _ in range(3):
                wx, wy = x + rnd.randint(3, bw - 5), h - bh + rnd.randint(5, bh - 8)
                f.rect(wx, wy, wx + 3, wy + 3, fill=(118, 102, 56, 255))
            x += bw + 2
    elif kind == 2:  # 夜路，两盏车灯
        f.im = vgrad(w, h, (18, 20, 28, 255), (26, 26, 32, 255))
        f.d = ImageDraw.Draw(f.im)
        f.poly([(40, 38), (60, 38), (w, h), (0, h)], fill=(36, 36, 42, 255))
        for k in range(3):
            y = 46 + k * 13
            f.rect(48, y, 52, y + 6 + k * 2, fill=(84, 80, 62, 255))
        for x in (36, 64):
            f.ellipse((x - 5, 62, x + 5, 70), fill=(130, 118, 74, 255))
    else:  # 夜里的海和月亮
        f.im = vgrad(w, h, (20, 26, 38, 255), (14, 20, 30, 255))
        f.d = ImageDraw.Draw(f.im)
        f.rect(0, 52, w, h, fill=(14, 22, 34, 255))
        f.ellipse((44, 18, 58, 32), fill=(112, 116, 116, 255))
        for k in range(4):
            f.line(46 - k * 2, 58 + k * 6, 56 + k * 2, 58 + k * 6, (70, 76, 82, 255), 2)
    return f


FILM = {"x0": 12, "w": 100, "gap": 4, "y": 36, "h": 86}


def trailer(path: Path):
    w, h = 440, 158
    c = Cv(w, h, bg=CLEAR)
    c.rect(0, 4, w, h - 4, fill=(16, 16, 18, 255), radius=3)
    for x in range(10, w - 8, 21):  # 齿孔（透明，贴纸边会把它们垫成奶油色）
        for y in (12, h - 24):
            c.d.rounded_rectangle([x * SS, y * SS, (x + 11) * SS, (y + 12) * SS], radius=2 * SS, fill=CLEAR)
    for k in range(4):
        x = FILM["x0"] + k * (FILM["w"] + FILM["gap"])
        c.paste(film_frame(k), x, FILM["y"])
    c.save(path)
    return {"text": [], "frame1": (FILM["x0"], FILM["y"], FILM["w"], FILM["h"])}


def phone_video(path: Path):
    w, h = 180, 320
    c = Cv(w, h, bg=CLEAR)
    c.rect(6, 4, w - 6, h - 4, fill=(26, 26, 30, 255), radius=28)
    c.rect(6, 4, w - 6, h - 4, outline=(78, 78, 86, 255), width=2, radius=28)
    c.rect(w - 6, 76, w - 3, 112, fill=(60, 60, 66, 255), radius=1)
    sw, sh = w - 28, h - 28
    s = Cv(sw, sh, bg=CLEAR)
    s.im = vgrad(sw, sh, (246, 168, 120, 255), (186, 84, 92, 255))
    s.d = ImageDraw.Draw(s.im)
    s.ellipse((sw / 2 - 64, 60, sw / 2 + 64, 188), fill=(255, 214, 160, 120))
    sil = (34, 30, 44, 255)
    s.ellipse((sw / 2 - 25, 82, sw / 2 + 25, 136), fill=sil)
    s.d.chord([(sw / 2 - 58) * SS, 140 * SS, (sw / 2 + 58) * SS, 270 * SS], 180, 360, fill=sil)
    s.rect(10, 196, sw - 10, 240, fill=YELLOW, radius=6)
    ft, _ = fit("WAIT FOR IT…", lambda z: font(800, z), 19, sw - 30)
    s.text((sw / 2, 218), "WAIT FOR IT…", ft, INK, anchor="mm")
    s.rect(12, sh - 18, sw - 12, sh - 14, fill=(255, 255, 255, 110), radius=2)
    s.rect(12, sh - 18, 56, sh - 14, fill=(255, 255, 255, 255), radius=2)
    s.ellipse((52, sh - 21, 60, sh - 11), fill=WHITE)
    s.ellipse((sw / 2 - 4, 8, sw / 2 + 4, 16), fill=(10, 10, 12, 255))
    c.im.paste(s.im, (14 * SS, 14 * SS), rrect_mask(sw, sh, 20))
    c.save(path)
    return {"text": ["WAIT FOR IT…"]}


def window_scene(path: Path):
    w, h = 440, 300
    c = Cv(w, h, bg=(50, 62, 94, 255))
    c.rect(0, 0, w, 12, fill=(36, 44, 68, 255))
    c.rect(0, h - 30, w, h, fill=(196, 192, 184, 255))
    for x in range(0, w, 56):
        c.line(x, h - 30, x - 12, h, (170, 166, 158, 255), 2)
    # 玻璃和橱窗框
    c.rect(34, 90, 406, 268, fill=(24, 28, 40, 255))
    glass = Cv(356, 162, bg=CLEAR)
    glass.im = vgrad(356, 162, (214, 232, 238, 255), (180, 206, 216, 255))
    glass.d = ImageDraw.Draw(glass.im)
    glass.rect(0, 132, 356, 162, fill=(236, 224, 204, 255))  # 展台
    glass.line(0, 132, 356, 132, (200, 186, 162, 255), 2)
    c.paste(glass, 42, 98)
    # 两个模特（墨线、平涂）
    for mx, dress, seed in ((112, CORAL, 1), (330, (70, 110, 92, 255), 2)):
        c.ellipse((mx - 11, 120, mx + 11, 144), fill=(236, 214, 190, 255))
        c.ink_ellipse(mx, 132, 11, 12, 3, seed=seed)
        c.ink([(mx, 144), (mx, 150)], 3, seed=seed + 1)
        body = [(mx - 14, 150), (mx + 14, 150), (mx + 26, 214), (mx - 26, 214)]
        c.poly(body, fill=dress)
        c.ink(body, 3, seed=seed + 2, closed=True)
        c.ink([(mx, 214), (mx, 234)], 3, seed=seed + 3)
        c.ink([(mx - 16, 236), (mx + 16, 236)], 4, seed=seed + 4)
    # 中间的小台子和手袋，右边一双鞋、左边帽盒
    c.rect(196, 212, 244, 234, fill=(250, 246, 236, 255))
    c.ink([(196, 234), (196, 212), (244, 212), (244, 234)], 3, seed=11)
    bag = [(204, 212), (236, 212), (232, 190), (208, 190)]
    c.poly(bag, fill=YELLOW)
    c.ink(bag, 3, seed=12, closed=True)
    c.d.arc([211 * SS, 178 * SS, 229 * SS, 200 * SS], 180, 360, fill=INKC, width=3 * SS)
    for sx in (262, 284):
        shoe = [(sx, 232), (sx + 18, 232), (sx + 18, 226), (sx + 8, 222), (sx, 214)]
        c.poly(shoe, fill=(176, 62, 54, 255))
        c.ink(shoe, 2.5, seed=sx, closed=True)
    for k, (y0, y1, col) in enumerate(((210, 234, (200, 214, 232, 255)), (192, 210, (236, 196, 120, 255)))):
        c.rect(150 - (2 - k) * 4, y0, 178 + (2 - k) * 4, y1, fill=col)
        c.ink([(150 - (2 - k) * 4, y0), (178 + (2 - k) * 4, y0), (178 + (2 - k) * 4, y1), (150 - (2 - k) * 4, y1)], 2.5, seed=70 + k, closed=True)
    # 玻璃反光
    refl = Cv(356, 162, bg=CLEAR)  # 只画在玻璃范围里
    for x0, wd in ((40, 26), (80, 10), (262, 30), (304, 10)):
        refl.poly([(x0, 0), (x0 + wd, 0), (x0 + wd - 60, 132), (x0 - 60, 132)], fill=(255, 255, 255, 50))
    c.paste(refl, 42, 98)
    c.ink([(34, 90), (406, 90), (406, 268), (34, 268)], 4, seed=80, closed=True)
    # 条纹遮阳篷（扇形下摆）
    aw = Cv(w, 96, bg=CLEAR)
    top, bot = (44, 396, 16), (22, 418, 64)
    n = 16
    for i in range(n):
        xa0 = top[0] + (top[1] - top[0]) * i / n
        xa1 = top[0] + (top[1] - top[0]) * (i + 1) / n
        xb0 = bot[0] + (bot[1] - bot[0]) * i / n
        xb1 = bot[0] + (bot[1] - bot[0]) * (i + 1) / n
        col = CORAL if i % 2 == 0 else (252, 244, 230, 255)
        aw.poly([(xa0, top[2]), (xa1, top[2]), (xb1, bot[2]), (xb0, bot[2])], fill=col)
        aw.d.chord([xb0 * SS, (bot[2] - 12) * SS, xb1 * SS, (bot[2] + 12) * SS], 0, 180, fill=col)
        aw.d.arc([xb0 * SS, (bot[2] - 12) * SS, xb1 * SS, (bot[2] + 12) * SS], 0, 180, fill=INKC, width=3 * SS)
    aw.ink([(bot[0], bot[2]), (top[0], top[2]), (top[1], top[2]), (bot[1], bot[2])], 4, seed=90)
    c.paste(aw, 0, 6)
    c.rect(40, 16, 400, 24, fill=(36, 44, 68, 255))
    c.save(path)
    return {"text": []}


def balloons(path: Path):
    """那件最抢眼的摆设：一大团亮闪闪的气球，绳子收在中间台子的手袋上。和 window_scene 同一坐标系。"""
    w, h = 440, 300
    c = Cv(w, h, bg=CLEAR)
    knot = (220, 186)
    dy = 10  # 整团往下挪，最上面那只不碰橱窗上框
    bl = [(x, y + dy, rx, ry, col) for x, y, rx, ry, col in [  # (中心 x, y, 半径 x, y, 颜色)
        (178, 136, 21, 25, (230, 64, 64, 255)), (220, 120, 23, 27, YELLOW), (262, 134, 21, 25, (236, 92, 160, 255)),
        (198, 166, 19, 23, (80, 140, 230, 255)), (244, 164, 19, 23, CORAL), (156, 170, 17, 21, (250, 176, 40, 255)),
        (286, 168, 17, 21, (120, 200, 120, 255)), (222, 150, 18, 21, (176, 104, 228, 255)),
    ]]
    for k, (x, y, rx, ry, col) in enumerate(bl):
        c.ink([(x + (k % 3 - 1) * 2, y + ry + 4), ((x + knot[0]) / 2 + (k % 2) * 6 - 3, (y + ry + knot[1]) / 2), knot], 2, seed=100 + k)
    for k, (x, y, rx, ry, col) in enumerate(bl):
        c.ellipse((x - rx, y - ry, x + rx, y + ry), fill=col)
        c.poly([(x - 4, y + ry + 4), (x + 4, y + ry + 4), (x, y + ry - 1)], fill=col)
        c.ink_ellipse(x, y, rx, ry, 3, seed=110 + k)
        c.ellipse((x - rx * 0.55, y - ry * 0.62, x - rx * 0.15, y - ry * 0.12), fill=(255, 255, 255, 190))
    for sx, sy, r in ((150, 124, 9), (300, 122, 11), (246, 104, 8), (304, 196, 7), (140, 200, 7)):  # 闪光
        c.poly([(sx, sy - r), (sx + r * 0.28, sy - r * 0.28), (sx + r, sy), (sx + r * 0.28, sy + r * 0.28), (sx, sy + r), (sx - r * 0.28, sy + r * 0.28), (sx - r, sy), (sx - r * 0.28, sy - r * 0.28)],
               fill=(255, 250, 210, 255))
    c.save(path)
    return {"text": []}


# ================================================================ P30
QR = (460, 330)
QR_LINES = [(36, 112, 388), (36, 190, 388), (36, 268, 388)]  # 背面三行：左、基线 y、宽
P3_DIR = MEDIA / "episodes/01-page-three/assets"


def mini_page3(width: float) -> Image.Image:
    """开头第三页（本季数字已写进去的样子）缩到显示宽 width，超采样 SS 倍；撕边纸连同投影一起缩。"""
    sheet = Image.open(P3_DIR / "opening-v2/page3-sheet.png").convert("RGBA")
    q3 = Image.open(P3_DIR / "opening/page3-q3.png").convert("RGBA")
    win = json.loads((P3_DIR / "opening-v2/info.json").read_text())["page3-sheet"]["window"]  # 撕边图里纸面的位置（成图像素）
    assert q3.width == win["width"], (q3.size, win)  # 两张都按同一倍数存（make12 的 HD_K）
    sheet.alpha_composite(q3, (win["x"], win["y"]))
    w = round(width * SS)
    return sheet.resize((w, round(sheet.height * w / sheet.width)), Image.LANCZOS)


def qr_front(path: Path):
    w, h = QR
    c = Cv(w, h, bg=CREAM)
    c.rect(0, 0, w, 52, fill=NAVY)
    c.text((20, 26), "NOUN", font(800, 15), (196, 206, 226, 255), anchor="lm", spacing=1.5)
    c.text((86, 26), "Quarterly report", font(800, 27), WHITE, anchor="lm")
    mw = 404
    mini = mini_page3(mw)
    mx, my = (w - mw) / 2, 62
    c.im.alpha_composite(mini, (round(mx * SS), round(my * SS)))
    # 缩印上的 PAGE 3 页签放大一号贴在原处（缩到这么小原页签的字只有 8 像素，认不出）
    tx1, ty0 = mx + mw * 1082 / 1152, my + mw * 40 / 1152
    tf = font(800, 17)
    tw = text_w("PAGE 3", tf)
    c.rect(tx1 - tw - 22, ty0, tx1, ty0 + 30, fill=NAVY, radius=6)
    c.text((tx1 - 11 - tw, ty0 + 15), "PAGE 3", tf, WHITE, anchor="lm")
    c.save(path)
    return {"text": ["NOUN", "Quarterly report", "PAGE 3", "Q3 BUSINESS REVIEW", "Orders & revenue", "3,910", "$1.18M"]}


def qr_back(path: Path):
    w, h = QR
    c = Cv(w, h, bg=(250, 246, 236, 255))
    for x, y, lw in QR_LINES:
        c.line(x, y, x + lw, y, (214, 207, 192, 255), 2)
    c.save(path)
    return {"text": []}


def solve(A, B):
    n = len(B)
    M = [row[:] + [b] for row, b in zip(A, B)]
    for i in range(n):
        p = max(range(i, n), key=lambda r: abs(M[r][i]))
        M[i], M[p] = M[p], M[i]
        for r in range(n):
            if r != i:
                f = M[r][i] / M[i][i]
                M[r] = [a - f * b for a, b in zip(M[r], M[i])]
    return [M[i][n] / M[i][i] for i in range(n)]


def persp(im: Image.Image, dst, src) -> Image.Image:
    A, B = [], []
    for (x, y), (u, v) in zip(dst, src):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y])
        B.append(u)
        A.append([0, 0, 0, x, y, 1, -v * x, -v * y])
        B.append(v)
    return im.transform(im.size, Image.PERSPECTIVE, solve(A, B), Image.BICUBIC)


FLIP_N, FLIP_FPS = 28, 60  # 帧数、帧率
FLIP_HINGE = round(18 * HS)  # 铰链 x（成图像素，即撕边纸的左沿 = 投影留白 18（K0 时）× HS）


def flip_frames(front: Path, back: Path, outdir: Path):
    """沿左边铰链翻：纸以左沿为轴往观众这边转，宽度按 cos 压扁，自由边略放大（透视），转到一半变暗最多；过半换成背面。"""
    outdir.mkdir(parents=True, exist_ok=True)
    for old in outdir.glob("f-*.png"):
        old.unlink()
    fa, ba = Image.open(front).convert("RGBA"), Image.open(back).convert("RGBA")
    W, H = fa.size
    swap = None
    for i in range(FLIP_N):
        t = i / (FLIP_N - 1)
        e = t * t * (3 - 2 * t)
        th = math.pi * e
        im = fa if th < math.pi / 2 else ba
        if im is ba and swap is None:
            swap = i
        c, s = abs(math.cos(th)), math.sin(th)
        if i in (0, FLIP_N - 1):
            fr = im.copy()
        else:
            xr = FLIP_HINGE + (W - FLIP_HINGE) * c
            grow = 0.07 * s * H / 2
            dst = [(FLIP_HINGE, 0), (xr, -grow), (xr, H + grow), (FLIP_HINGE, H)]
            src = [(FLIP_HINGE, 0), (W, 0), (W, H), (FLIP_HINGE, H)]
            fr = persp(im, dst, src)
            r, g, b, a = fr.split()
            k = 1 - 0.34 * s
            r, g, b = (ch.point(lambda v, k=k: round(v * k)) for ch in (r, g, b))
            fr = Image.merge("RGBA", (r, g, b, a))
        fr.save(outdir / f"f-{i:03d}.png")
    return swap


# ================================================================ P35
BB = (640, 380)
BB_SURF = (18, 18, 622, 336)
BB_TITLE = (320, 66)


def blackboard(path: Path):
    w, h = BB
    c = Cv(w, h, bg=(118, 80, 50, 255))
    rnd = random.Random(35)
    for k in range(26):  # 木纹
        y = rnd.uniform(0, h)
        c.line(0, y, w, y + rnd.uniform(-3, 3), (104, 70, 44, 255), 1)
    x0, y0, x1, y1 = BB_SURF
    c.rect(x0 - 6, y0 - 6, x1 + 6, y1 + 6, fill=(86, 58, 36, 255))
    surf = Cv(x1 - x0, y1 - y0, bg=(38, 52, 46, 255))
    sw, sh = surf.im.size
    low = noise_l(sw // 40 + 2, sh // 40 + 2, 7).resize((sw, sh), Image.BICUBIC).point(lambda v: int(v * 0.10))
    surf.im.alpha_composite(Image.merge("RGBA", (Image.new("L", (sw, sh), 230),) * 3 + (low,)))
    smear = Image.new("L", (sw, sh), 0)
    sd = ImageDraw.Draw(smear)
    for _ in range(7):  # 板擦擦过的灰印
        cx, cy = rnd.uniform(0, sw), rnd.uniform(0, sh)
        sd.ellipse([cx - 160 * SS / 2, cy - 40 * SS / 2, cx + 160 * SS / 2, cy + 40 * SS / 2], fill=rnd.randint(14, 26))
    smear = smear.filter(ImageFilter.GaussianBlur(24 * SS / 2))
    surf.im.alpha_composite(Image.merge("RGBA", (Image.new("L", (sw, sh), 220),) * 3 + (smear,)))
    c.paste(surf, x0, y0)
    # 粉笔：两道题 + 钟形曲线 + 角上小字
    m = Image.new("L", (w * SS, h * SS), 0)
    d = ImageDraw.Draw(m)
    write_problems(d, [46, 350], 136, 23, 44, [244, 250], curve_at=(540, 296, 110, 34))
    d.line([(328 * SS, 120 * SS), (332 * SS, 296 * SS)], fill=150, width=2 * SS)  # 两题之间一道淡淡的分隔
    d.text((604 * SS, 324 * SS), "Berkeley · 1939", font=hand(18), fill=255, anchor="rs")
    c.im.alpha_composite(chalkify(m, 351))
    # 粉笔槽、粉笔头、板擦
    c.rect(10, 338, 630, 356, fill=(150, 108, 70, 255))
    c.line(10, 338, 630, 338, (176, 132, 90, 255), 2)
    c.rect(96, 330, 132, 338, fill=(244, 242, 234, 255), radius=3)
    c.rect(150, 332, 168, 338, fill=(240, 224, 150, 255), radius=2)
    c.rect(230, 322, 300, 338, fill=(58, 60, 66, 255), radius=3)
    c.rect(230, 322, 300, 328, fill=(150, 124, 92, 255), radius=3)
    c.text((22, 366), "Illustration", font(500, 13), (226, 206, 176, 255), anchor="lm")
    c.save(path)
    return {"text": ["Berkeley · 1939", "Illustration", "(chalk formulas, illustrative)"]}


def bb_title(path: Path, s: str, size: float, seed: int):
    w, h = BB
    c = Cv(w, h, bg=CLEAR)
    m = Image.new("L", (w * SS, h * SS), 0)
    f, _ = fit(s, hand, size, 560)
    ImageDraw.Draw(m).text((BB_TITLE[0] * SS, BB_TITLE[1] * SS), s, font=f, fill=255, anchor="mm")
    c.im.alpha_composite(chalkify(m, seed))
    x0, y0, x1, y1 = f.getbbox(s, anchor="mm")
    c.save(path)
    return {"text": [s], "box": (BB_TITLE[0] + x0 / SS, BB_TITLE[1] + y0 / SS, (x1 - x0) / SS, (y1 - y0) / SS)}


NB = (360, 250)


def notebook(path: Path):
    w, h = NB
    c = Cv(w, h, bg=CLEAR)
    cover = [(4, 16), (180, 26), (356, 16), (356, 244), (180, 250), (4, 244)]
    c.poly(cover, fill=NAVY)
    c.ink(cover, 3, seed=1, closed=True)
    for side, pts in ((0, [(12, 12), (180, 22), (180, 240), (12, 234)]), (1, [(180, 22), (348, 12), (348, 234), (180, 240)])):
        c.poly(pts, fill=(253, 251, 245, 255))
        for k in range(10):
            y = 50 + k * 19
            c.line(pts[0][0] + 8 if side == 0 else 186, y, 174 if side == 0 else pts[1][0] - 8, y, (178, 202, 228, 255), 1.4)
        mx = 36 if side == 0 else 204
        c.line(mx, 24 if side else 18, mx, 236, (232, 150, 150, 255), 1.4)
        c.ink(pts, 3, seed=2 + side, closed=True)
    sh = Cv(36, 220, bg=CLEAR)  # 书脊处的阴影
    for i in range(36):
        a = round(70 * (1 - abs(i - 18) / 18) ** 2)
        sh.line(i, 0, i, 220, (60, 50, 40, a), 1)
    c.paste(sh, 162, 22)
    c.ink([(180, 22), (180, 240)], 2.5, seed=4)
    c.save(path)
    return {"text": []}


def notebook_written(path: Path):
    w, h = NB
    c = Cv(w, h, bg=CLEAR)
    m = Image.new("L", (w * SS, h * SS), 0)
    d = ImageDraw.Draw(m)
    write_problems(d, [42, 210], 66, 15, 19, [112, 118], curve_at=(300, 188, 60, 18), width=1.8, problems=NB_PROBLEMS)
    layer = Image.new("RGBA", m.size, PEN)
    layer.putalpha(m)
    c.im.alpha_composite(layer)
    c.save(path)
    return {"text": ["(hand-copied formulas, illustrative)"]}


# ================================================================ P36
def track_card(path: Path):
    w, h = 420, 260
    c = Cv(w, h, bg=CREAM)
    c.rect(0, 0, w, 10, fill=NAVY)
    # 跑道：珊瑚色跑道面，绿色内场，墨线
    cx, cy = 100, 152
    c.ellipse((cx - 86, cy - 62, cx + 86, cy + 62), fill=(222, 128, 96, 255))
    c.ellipse((cx - 54, cy - 32, cx + 54, cy + 32), fill=SAGE)
    c.ink_ellipse(cx, cy, 86, 62, 4, seed=1)
    c.ink_ellipse(cx, cy, 54, 32, 4, seed=2)
    c.ink_ellipse(cx, cy, 70, 47, 1.6, fill=(255, 240, 230, 220), seed=3, over=0.05)
    c.ink([(cx + 2, cy + 32), (cx + 3, cy + 62)], 3, fill=WHITE, seed=4)  # 起终点线
    # 秒表
    sx, sy, r = 150, 70, 34
    c.ellipse((sx - r, sy - r, sx + r, sy + r), fill=(253, 252, 248, 255))
    c.ink([(sx - 6, sy - r - 10), (sx + 6, sy - r - 10)], 5, seed=5)
    c.ink([(sx, sy - r - 9), (sx, sy - r)], 4, seed=6)
    c.ink([(sx + 22, sy - r + 2), (sx + 28, sy - r - 4)], 4, seed=7)
    c.ink_ellipse(sx, sy, r, r, 4, seed=8)
    for k in range(12):
        a = k * math.pi / 6
        c.line(sx + (r - 7) * math.sin(a), sy - (r - 7) * math.cos(a), sx + (r - 3) * math.sin(a), sy - (r - 3) * math.cos(a), INKC, 2)
    c.ink([(sx, sy), (sx - 7, sy - 22)], 3.5, fill=CORAL, seed=9)
    c.ellipse((sx - 3, sy - 3, sx + 3, sy + 3), fill=INKC)
    # 三行字，分开排；46 days later 在最下面，可单独遮住再揭开
    tx, maxw = 210, w - 210 - 16
    rows = []
    for s, wt, sz, col, y in (("One mile", 800, 40, NAVY, 30), ("May 1954", 700, 32, INK, 104), ("46 days later", 800, 30, CORAL, 186)):
        f, _ = fit(s, lambda z, wt=wt: font(wt, z), sz, maxw)
        c.text((tx, y), s, f, col)
        x0, y0, x1, y1 = f.getbbox(s)
        rows.append((s, (tx + x0 / SS, y + y0 / SS, (x1 - x0) / SS, (y1 - y0) / SS)))
    c.line(tx, 168, w - 18, 168, RULE, 2)
    c.save(path)
    return {"text": ["One mile", "May 1954", "46 days later"], "rows": rows}


SEG = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd", "6": "afgedc", "7": "abc", "8": "abcdefg", "9": "abcdfg"}
LED_ON, LED_OFF = (255, 178, 40, 255), (40, 30, 22, 255)
MR = {"w": 480, "h": 240, "rows": (78, 160), "row_h": 66, "dig_w": 25, "dig_h": 44, "gap": 7, "colon": 12, "right": 452}


def seg_polys(x, y, w, h, t):
    sk = lambda px, py: (px + (y + h / 2 - py) * 0.08, py)  # noqa: E731  略斜
    g = 1.2
    hm = y + h / 2

    def hs(yc):
        return [sk(*p) for p in [(x + t * 0.5 + g, yc), (x + t + g, yc - t / 2), (x + w - t - g, yc - t / 2), (x + w - t * 0.5 - g, yc), (x + w - t - g, yc + t / 2), (x + t + g, yc + t / 2)]]

    def vs(xc, a, b):
        return [sk(*p) for p in [(xc, a + t * 0.5 + g), (xc + t / 2, a + t + g), (xc + t / 2, b - t - g), (xc, b - t * 0.5 - g), (xc - t / 2, b - t - g), (xc - t / 2, a + t + g)]]

    return {"a": hs(y + t / 2), "g": hs(hm), "d": hs(y + h - t / 2), "f": vs(x + t / 2, y, hm), "b": vs(x + w - t / 2, y, hm),
            "e": vs(x + t / 2, hm, y + h), "c": vs(x + w - t / 2, hm, y + h)}


def led_time(c: Cv, s: str, y, lit: bool, glow: bool):
    """右对齐到 MR['right'] 写一串 LED 字（数字和冒号）。lit=False 时全部画成暗着的段。"""
    dw, dh, gap, cw = MR["dig_w"], MR["dig_h"], MR["gap"], MR["colon"]
    total = sum(cw if ch == ":" else dw for ch in s) + gap * (len(s) - 1)
    x = MR["right"] - total
    on_layer = Cv(MR["w"], MR["h"], bg=CLEAR)
    for ch in s:
        if ch == ":":
            for yy in (y + dh * 0.3, y + dh * 0.7):
                box = (x + cw / 2 - 3, yy - 3, x + cw / 2 + 3, yy + 3)
                (on_layer if lit else c).rect(*box, fill=LED_ON if lit else LED_OFF)
            x += cw + gap
            continue
        polys = seg_polys(x, y, dw, dh, 5)
        for name, p in polys.items():
            if lit and name in SEG[ch]:
                on_layer.poly(p, fill=LED_ON)
            elif not lit:
                c.poly(p, fill=LED_OFF)
        x += dw + gap
    if lit:
        if glow:
            g = on_layer.im.filter(ImageFilter.GaussianBlur(7 * SS))
            c.im.alpha_composite(g)
            c.im.alpha_composite(g)
        c.im.alpha_composite(on_layer.im)


def marathon_base(c: Cv, row1: bool):
    w, h = MR["w"], MR["h"]
    c.rect(0, 0, w, h, fill=DARK1)
    c.rect(6, 6, w - 6, h - 6, outline=(48, 56, 72, 255), width=2, radius=6)
    for bx, by in ((14, 14), (w - 14, 14), (14, h - 14), (w - 14, h - 14)):
        c.ellipse((bx - 3, by - 3, bx + 3, by + 3), fill=(70, 78, 94, 255))
    f, _ = fit("London Marathon 2026", lambda z: font(800, z), 28, w - 60)
    c.text((28, 38), "London Marathon 2026", f, (244, 242, 236, 255), anchor="lm")
    c.line(28, 62, 120, 62, CORAL, 3)
    for y in MR["rows"]:
        c.rect(18, y - 6, w - 18, y + MR["row_h"] - 6, fill=(9, 11, 16, 255), radius=4)
    led_time(c, "8:88:88", MR["rows"][0], False, False)
    if row1:
        y = MR["rows"][0]
        c.text((32, y + MR["dig_h"] / 2), "Sabastian Sawe", font(600, 22), (232, 234, 238, 255), anchor="lm")
        led_time(c, "1:59:30", y, True, True)
    led_time(c, "8:88:88", MR["rows"][1], False, False)  # 第二行：暗着的空 LED


def marathon(path: Path):
    c = Cv(MR["w"], MR["h"], bg=DARK1)
    marathon_base(c, True)
    c.save(path)
    return {"text": ["London Marathon 2026", "Sabastian Sawe", "1:59:30"]}


def marathon_row2(path: Path):
    c = Cv(MR["w"], MR["h"], bg=CLEAR)
    y = MR["rows"][1]
    c.text((32, y + MR["dig_h"] / 2), "Yomif Kejelcha", font(600, 22), (232, 234, 238, 255), anchor="lm")
    led_time(c, "1:59:41", y, True, True)
    c.save(path)
    return {"text": ["Yomif Kejelcha", "1:59:41"]}


# ================================================================ 工序与登记
def edge(flat: Path, out: Path, style: str, seed: str, flat_h: int | None = None) -> dict:
    args = ["edge", "--style", style, "--in", str(flat), "--seed", seed, *m12.scale_args(K, K0), "--out", str(out)]
    if style == "diecut":
        args += ["--height", repr(flat_h / HS)]
    made = m12.parts_make(*args)
    if style == "diecut" and "window" not in made:
        # diecut 不报 window：物件按 --height 缩放后，四周各留 18（贴纸边）+ 18（投影）（K0 时的像素数，乘 HS）
        src = Image.open(flat)
        pad = 2 * round(18 * HS)
        made["window"] = {"x": pad, "y": pad, "width": int(src.width * flat_h / src.height), "height": flat_h}
    return made


class Reg:
    """记下每个文件的 size / window / display_width，并把显示尺寸里的坐标换算到成图上。"""

    def __init__(self):
        self.items, self.geo = [], {}

    def add(self, name, made: dict, flat_px_w: int, **kw):
        size = list(made["size"])
        win = made["window"]
        dispw = round(size[0] / K)
        self.geo[name] = (size, win, dispw, win["width"] / flat_px_w)
        item = {"file": f"{name}.png", "size": size, "window": win, "display_width": dispw}
        item.update(kw)
        self.items.append(item)
        return item

    def pt(self, name, x, y):
        size, win, dispw, sc = self.geo[name]
        s = dispw / size[0]
        return round((win["x"] + x * K * sc) * s, 1), round((win["y"] + y * K * sc) * s, 1)

    def box(self, name, label, x, y, w, h, **kw):
        size, win, dispw, sc = self.geo[name]
        s = dispw / size[0]
        X, Y = self.pt(name, x, y)
        return {"what": label, "x": X, "y": Y, "w": round(w * K * sc * s, 1), "h": round(h * K * sc * s, 1), **kw}

    def line(self, name, label, x, y, w):
        size, win, dispw, sc = self.geo[name]
        X, Y = self.pt(name, x, y)
        return {"what": label, "x": X, "y_baseline": Y, "w": round(w * K * sc * dispw / size[0], 1)}


def overlay_full(flat: Path, base_png: Path, win: dict, out: Path):
    """把透明底的平面叠图放进与底图成图同尺寸的透明画布，位置 = 底图的 window。"""
    base = Image.open(base_png)
    ov = Image.open(flat).convert("RGBA")
    if ov.width != win["width"]:
        ov = ov.resize((win["width"], win["height"]), Image.LANCZOS)
    full = Image.new("RGBA", base.size, CLEAR)
    full.alpha_composite(ov, (win["x"], win["y"]))
    full.save(out)


def contact(reg: Reg, out: Path):
    tiles = []
    bases = {"bb-homework.png": "blackboard.png", "bb-unsolved.png": "blackboard.png", "notebook-written.png": "notebook.png", "marathon-row2.png": "marathon.png"}
    for it in reg.items:
        f = it["file"]
        if f.startswith("qr-flip") or f.endswith("-shadow.png"):
            continue
        im = Image.open(OUT / f).convert("RGBA")
        label = f
        if f in bases:
            b = Image.open(OUT / bases[f]).convert("RGBA")
            b.alpha_composite(im)
            im, label = b, f"{f} (on {bases[f]})"
        if f == "window-flashy.png":
            b = Image.open(OUT / "window.png").convert("RGBA")
            p = it["place_on_window"]
            s = it["display_width"] / it["size"][0]
            b.alpha_composite(im, (round(p["x"] / s), round(p["y"] / s)))
            tiles.append((Image.open(OUT / f).convert("RGBA"), f, it["display_width"]))
            im, label = b, "window.png + window-flashy.png"
        tiles.append((im, label, it["display_width"]))
    for k in (0, 8, 12, 14, 18, 27):
        tiles.append((Image.open(OUT / f"qr-flip/f-{k:03d}.png").convert("RGBA"), f"qr-flip/f-{k:03d}.png", 230))
    sheet_w, pad, lab_h = 2200, 26, 30
    lf = ImageFont.truetype(str(FONTS / "Inter-500.ttf"), 17)
    rows, row, x = [], [], pad
    for im, label, dw in tiles:
        tw = dw
        th = round(im.height * tw / im.width)
        slot = max(tw, round(lf.getlength(label)) + 8)
        if x + slot + pad > sheet_w and row:
            rows.append(row)
            row, x = [], pad
        row.append((im, label, tw, th, x))
        x += slot + pad
    rows.append(row)
    H = pad + sum(max(t[3] for t in r) + lab_h + pad for r in rows)
    sheet = Image.new("RGBA", (sheet_w, H), (246, 240, 226, 255))
    d = ImageDraw.Draw(sheet)
    lf = ImageFont.truetype(str(FONTS / "Inter-500.ttf"), 17)
    y = pad
    for r in rows:
        rh = max(t[3] for t in r)
        for im, label, tw, th, x in r:
            sheet.alpha_composite(im.resize((tw, th), Image.LANCZOS), (x, y))
            d.text((x, y + rh + 6), label, font=lf, fill=(70, 70, 76, 255))
        y += rh + lab_h + pad
    sheet.convert("RGB").save(out)


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    reg = Reg()

    def flat(name, fn):
        p = WORK / f"{name}-flat.png"
        meta = fn(p)
        im = Image.open(p)
        return p, meta, im.width, im.height

    # ---- P27
    p, meta, fw, fh = flat("web-index", web_index)
    it = reg.add("web-index", edge(p, OUT / "web-index.png", "diecut", "131", fh), fw, nature="illustration", segments=["P27"], text=meta["text"],
                 spots=[], note="透明底 diecut 贴纸边。后排页签 Film / Retail / Video 预告 P28 的三个行业。")
    it["spots"] = [reg.box("web-index", "front card face (Web design + three look-alike home pages), rotated +5° in the art", 26, 66, 226, 130)]

    p, meta, fw, fh = flat("book", book_card)
    reg.add("book", edge(p, OUT / "book.png", "torn", "132"), fw, nature="real-source", segments=["P27"], text=meta["text"], spots=[],
            source="Tom Kelley and Jonathan Littman, The Art of Innovation（审稿 P27 英文正文与画面与读法）", note="也当首页页脚小标签用；缩到 240 宽时书名约 27 像素、作者约 14 像素。")

    p, meta, fw, fh = flat("noun-verb", noun_verb)
    reg.add("noun-verb", edge(p, OUT / "noun-verb.png", "torn", "133"), fw, nature="illustration", segments=["P27"], text=meta["text"])
    reg.items[-1]["spots"] = [reg.box("noun-verb", "NOUN: 'home page' text box (strike through)", *meta["noun_box"])] + [
        reg.line("noun-verb", f"VERB blank line {k + 1} (handwrite 'get a stranger to stop' / 'and get curious')", *ln) for k, ln in enumerate(meta["verb_lines"])]

    # ---- P28–P29
    p, meta, fw, fh = flat("trailer", trailer)
    reg.add("trailer", edge(p, OUT / "trailer.png", "diecut", "134", fh), fw, nature="illustration", segments=["P28", "P29"], text=[])
    x, y, w_, h_ = meta["frame1"]
    cx, cy = reg.pt("trailer", x + w_ / 2, y + h_ / 2)
    reg.items[-1]["spots"] = [reg.box("trailer", "frame 1 (brightest; circle 'first frame' in P29)", x, y, w_, h_, circle={"cx": cx, "cy": cy, "r": round(w_ * 0.62, 1)})]

    p, meta, fw, fh = flat("phone-video", phone_video)
    reg.add("phone-video", edge(p, OUT / "phone-video.png", "diecut", "135", fh), fw, nature="illustration", segments=["P28"], text=meta["text"], spots=[])

    p, meta, fw, fh = flat("window", window_scene)
    reg.add("window", edge(p, OUT / "window.png", "torn", "136"), fw, nature="illustration", segments=["P28", "P29"], text=[], spots=[])
    # 抢眼的摆设：同一坐标系画，裁到外形，再 diecut
    bp = WORK / "window-flashy-full.png"
    balloons(bp)
    full = Image.open(bp)
    # 裁框按 K0 倍数的图量（高清图里极淡的光晕也算不透明，会把框撑大），再按 HS 放回高清图上裁
    small = full.resize((round(full.width / HS), round(full.height / HS)), Image.LANCZOS) if HS != 1 else full
    bb = small.getchannel("A").getbbox()
    bx0, by0 = max(0, bb[0] - 4), max(0, bb[1] - 4)
    box0 = (bx0, by0, min(small.width, bb[2] + 4), min(small.height, bb[3] + 4))
    crop = full.crop(tuple(round(v * HS) for v in box0))
    bx0, by0 = round(bx0 * HS), round(by0 * HS)
    cp = WORK / "window-flashy-flat.png"
    crop.save(cp)
    made = edge(cp, OUT / "window-flashy.png", "diecut", "137", crop.height)
    it = reg.add("window-flashy", made, crop.width, nature="illustration", segments=["P28", "P29"], text=[], spots=[],
                 note="P29 “What would the window designer leave out?” 时小炸把它拿开（可以拽着气球绳）。")
    wsize, wwin, wdisp, _ = reg.geo["window"]
    sw_ = wdisp / wsize[0]
    sf = it["display_width"] / it["size"][0]
    it["place_on_window"] = {"x": round((wwin["x"] + bx0 - made["window"]["x"]) * sw_, 1), "y": round((wwin["y"] + by0 - made["window"]["y"]) * sw_, 1),
                             "note": "window-flashy.png 左上角相对 window.png 左上角的位置（显示坐标；两张都按各自 display_width 显示）"}
    assert abs(sw_ - sf) < 0.01

    # ---- P30
    p, meta, fw, fh = flat("qr-front", qr_front)
    made_f = edge(p, OUT / "qr-front.png", "torn", "138")
    reg.add("qr-front", made_f, fw, nature="illustration", segments=["P30"], text=meta["text"], spots=[])
    p, meta, fw, fh = flat("qr-back", qr_back)
    reg.add("qr-back", edge(p, OUT / "qr-back.png", "torn", "138"), fw, nature="illustration", segments=["P30"], text=[],
            note="与 qr-front 同一撕口、同尺寸，原地换。")
    words = ["half an hour", "understand the cause", "decide under uncertainty"]
    reg.items[-1]["spots"] = [reg.line("qr-back", f"line {k + 1}: handwrite '{words[k]}'", *ln) for k, ln in enumerate(QR_LINES)]
    swap = flip_frames(OUT / "qr-front.png", OUT / "qr-back.png", OUT / "qr-flip")
    reg.items.append({"file": "qr-flip/f-%03d.png", "size": made_f["size"], "window": made_f["window"], "display_width": round(made_f["size"][0] / K),
                      "nature": "illustration", "segments": ["P30"], "text": ["NOUN", "Quarterly report"],
                      "frames": FLIP_N, "fps": FLIP_FPS, "swap_frame": swap, "frame_first": "f-000 = qr-front.png", "frame_last": f"f-{FLIP_N - 1:03d} = qr-back.png",
                      "hinge": f"left edge of the paper (x = {FLIP_HINGE} px in the frame)", "spots": reg.items[-1]["spots"],
                      "note": f"沿左边铰链翻，中间压扁、变暗，自由边略放大；第 {swap} 帧起是背面。同 qr-front 的位置和 display_width 摆放。"})

    # ---- P35
    p, meta, fw, fh = flat("blackboard", blackboard)
    reg.add("blackboard", edge(p, OUT / "blackboard.png", "torn", "139"), fw, nature="illustration", segments=["P35"], text=meta["text"])
    reg.items[-1]["spots"] = [reg.box("blackboard", "title space (bb-homework / bb-unsolved go here)", 40, 30, 560, 72)]
    bsize, bwin, _, _ = reg.geo["blackboard"]
    for name, s, size, seed in (("bb-homework", "Homework?", 52, 352), ("bb-unsolved", "Two unsolved statistics problems", 44, 353)):
        fp = WORK / f"{name}-flat.png"
        meta = bb_title(fp, s, size, seed)
        overlay_full(fp, OUT / "blackboard.png", bwin, OUT / f"{name}.png")
        reg.add(name, {"size": bsize, "window": bwin}, fw, nature="illustration", segments=["P35"], text=meta["text"], aligned_with="blackboard.png",
                spots=[reg.box("blackboard", "chalk title box", *meta["box"])])
    reg.items[-1]["note"] = "交卷后换下 bb-homework（同位置）。"

    p, meta, fw, fh = flat("notebook", notebook)
    made_n = edge(p, OUT / "notebook.png", "diecut", "140", fh)
    reg.add("notebook", made_n, fw, nature="illustration", segments=["P35"], text=[], spots=[])
    fp = WORK / "notebook-written-flat.png"
    notebook_written(fp)
    overlay_full(fp, OUT / "notebook.png", made_n["window"], OUT / "notebook-written.png")
    reg.add("notebook-written", {"size": made_n["size"], "window": made_n["window"]}, fw, nature="illustration", segments=["P35"],
            text=["(hand-copied formulas, illustrative)"], aligned_with="notebook.png",
            spots=[reg.box("notebook", "left page writing (problem 1), wipe left→right", 38, 50, 136, 100),
                   reg.box("notebook", "right page writing (problem 2), wipe left→right", 206, 50, 136, 150)])

    # ---- P36
    p, meta, fw, fh = flat("track", track_card)
    reg.add("track", edge(p, OUT / "track.png", "torn", "141"), fw, nature="real-source", segments=["P36"], text=meta["text"],
            source="Felix Rieseberg 文中记述（审稿 P36、改稿选材清单 26）", note="示意小画（跑道、秒表）+ 真实事件的三行字。")
    reg.items[-1]["spots"] = [reg.box("track", f"text row: {s}", *b) for s, b in meta["rows"]]
    p, meta, fw, fh = flat("marathon", marathon)
    reg.add("marathon", edge(p, OUT / "marathon.png", "torn", "142"), fw, nature="real-source", segments=["P36"], text=meta["text"],
            source="审稿 P36 画面与读法；世界田联赛事报道（2026-04-26）：Sabastian Sawe 1:59:30，Yomif Kejelcha 1:59:41",
            note="计时牌外观是示意，成绩是真实的。第二行是暗着的空 LED，等 marathon-row2 显出。")
    msize, mwin, _, _ = reg.geo["marathon"]
    fp = WORK / "marathon-row2-flat.png"
    meta = marathon_row2(fp)
    overlay_full(fp, OUT / "marathon.png", mwin, OUT / "marathon-row2.png")
    reg.add("marathon-row2", {"size": msize, "window": mwin}, fw, nature="real-source", segments=["P36"], text=meta["text"], aligned_with="marathon.png",
            spots=[reg.box("marathon", "row 2 (name + LED time)", 18, MR["rows"][1] - 6, MR["w"] - 36, MR["row_h"])])

    # ---- 深投影（压在别的白卡上时垫在下面）
    for name, sh in (("web-index", "web-index"), ("book", "book"), ("noun-verb", "noun-verb"), ("qr-front", "qr"), ("track", "track"), ("notebook", "notebook")):
        deep_shadow(OUT / f"{name}.png", OUT / f"{sh}-shadow.png", shrink=HS)  # 深投影不要高清，仍按 K0 存
        im = Image.open(OUT / f"{sh}-shadow.png")
        base = next(i for i in reg.items if i["file"] == f"{name}.png")
        s = 1 / K0
        reg.items.append({"file": f"{sh}-shadow.png", "size": list(im.size), "display_width": round(im.width * s), "nature": base["nature"],
                          "segments": base["segments"], "text": [], "spots": [],
                          "place": {"x": round(-SHADOW_PAD * s + 6, 1), "y": round(-SHADOW_PAD * s + 10, 1), "z": -1,
                                    "note": f"相对 {'qr-front / qr-back / qr-flip 首尾帧' if sh == 'qr' else name + '.png'} 左上角（显示坐标），垫在卡下面；"
                                            "同 make12 第 3 版：模糊 8、不透明度 0.42、向右下偏 (6, 10)"}})

    (OUT / "info.json").write_text(json.dumps({"scale_note": f"平面原图 = 显示尺寸 × {K:g}；display_width = 成图宽 ÷ {K:g}；spots 坐标相对成图左上角、按 display_width 换算",
                                               "files": reg.items}, ensure_ascii=False, indent=1) + "\n")
    contact(reg, OUT / "contact.png")
    for p in sorted(OUT.rglob("*")):
        if p.is_file():
            print(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {OUT_REL}/{p.relative_to(OUT).as_posix()}")


if __name__ == "__main__":
    main()
