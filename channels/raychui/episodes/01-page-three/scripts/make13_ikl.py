"""第 07 步（#13，全片素材 · 区 ikl）：I、K、L 三章（P31–P34、P38–P42）的卡片、深色素材、替代引用卡、印章和墨线小画。

    RAYCHUI_MEDIA_ROOT=… uv run --quiet --with pillow python -I scripts/make13_ikl.py

输出到 $RAYCHUI_MEDIA_ROOT/episodes/01-page-three/assets/full/ikl/，最后打印 shasum 格式的清单行（相对 RAYCHUI_MEDIA_ROOT），
由主制作者统一登记进期目录 media.sha256（本脚本不改它）。复用 make12_assets.py 的 Canvas（2 倍超采样）、font()（v11 的 Inter）、
配色、band_card()、deep_shadow()、parts_make()（部件库贴图工序：撕边 torn / 剪边 scissor / 贴纸边 diecut）。

所有卡片按显示大小的 2 倍存平面原图（K = 2.0，即 2 倍超采样的原画；原来 1.25 倍），再加纸边与投影；info.json 里 display_width = 成图宽 / K，
spots 的坐标都按显示宽度换算（相对成图左上角）。屏上一律英文；数字、署名、确定程度以《中英对照审稿》I、K、L 三节为准。

P32（比较它想出的几种办法，再实测）—— 示意
- approach-1/2/3.png   三张“办法”卡：APPROACH n 色带 + 小画 + 一个短词 trim / cache / rebuild（泛指改法的方向，不写具体技术），
                       色带右角印 Illustration；撕边投影。显示约 240×160。
- load-meter.png       实测卡：Measured load time: 后面一条空线（主制作者写或不写），秒表墨线小画；撕边投影。显示约 320×150。

P33–P34（人的类比；Fast；够不着的东西）—— 示意，文字取自审稿 P33「画面与读法」
- journals.png         一摞期刊和论文打印件（俯视：书脊、页边），最上面一张印 35 years of goal-setting research · people /
                       Edwin Locke & Gary Latham；墨线描边，贴纸边（diecut）。显示约 420×280。
- self-efficacy.png    注释卡 Self-efficacy: belief in your ability to do the task（荧光笔底）；撕边投影。显示约 400×130。
- fast-tag.png         藏青标签条 Ambitious goals, tight deadlines, human achievements（贴在 Fast 网页截图下面）；撕边投影。显示约 440×100。
- fast-card.png        替代卡（截不到 Fast 网页时用）：大字 Fast、Patrick Collison / patrickcollison.com/fast、fast-tag 那句；
                       排版卡，不仿网站外观；撕边投影。显示约 440×240。
- out-of-reach.png     墨线小画：高架子上的罐子，下面一个踮脚够不着的小人（无五官），虚线标出够不着的距离；diecut。显示约 300×260。

P38–P39（没有望远镜的产品经理；周期性变暗；行星候选）—— 示意，文字取自审稿 P38、P39
- pm.png               墨线人物：穿黄色卫衣、拿打开的笔记本电脑的年轻人（无五官，黑发；和小炸的卷发、眼镜、珊瑚衬衫明显不同），
                       旁边珊瑚色地图钉，钉下小牌 Spain；diecut。显示约 220×300。
- no-telescope.png     墨线望远镜（三脚架），上面一个红色大叉；diecut。显示约 220×170。
- starfield.png        深色巡天视野：密密的星点（大小、亮度、色温不一，几颗亮星带光晕和衍射芒），淡淡的巡天分区线；
                       右下角留一块暗处给主制作者写 126,000+ stars；左下角印 Illustration；剪边加衬纸（scissor）。显示约 540×330。
- scanline.png         透明底的发光竖线（扫描线），高度等于 starfield 的画面高度，主制作者让它从左往右扫过去。
- lightcurve.png       深色示意光变曲线：横轴 Time、纵轴 Brightness，带噪声的平线上 4 个等间隔的小凹陷；右下角 Illustration；
                       撕边投影。显示约 540×290。spots：每个凹陷的中心（主制作者依次圈）。
- tool-claude-code.png / tool-jev.png / tool-codex.png   工具小签 Claude Code / Jev / Codex（写法照审稿）；深藏青标签，diecut。显示宽约 180。
- checklist.png        他的核对清单：CHECKLIST 色带，Choose the tests / Check the candidates，两行前面空框（主制作者打勾）；撕边投影。显示约 340×170。
- stamp-candidate.png  藏青两行方章 PLANET CANDIDATE / FOLLOW-UP NEEDED，中间一道分隔线（parts make stamp 的方章只收一行、
                       椭圆章两行长字会顶到边，所以在部件库环境里照 rect_stamp 排两行，套同一个 stamp_texture）。显示宽约 300。

P40–P42（回到第三页；先问一个问题的代价；片尾问句）
- email-l.png          邮件剪片：EMAIL 色带，From Somebody，正文 Could you update these numbers for tomorrow?（审稿 P40 英文）；撕边投影。显示约 420×200。
- altman-card.png      替代卡：Sam Altman / How to Be Successful / §5: Make it easy to take risks（审稿 P41「画面与读法」）；撕边投影。显示约 460×160。
- cost-receipt.png     热敏小票：窄长奶油纸、上下锯齿撕口、Inter 600 大写抬头 FIRST QUESTION、虚线分隔，两行 a few minutes / a few tokens，
                       不写金额；与 C 章月费小票同款做法；自带投影。显示约 200×300。
- final-card.png       片尾问句卡：Who will use this page, / and what will they decide?（审稿 P42「画面与读法」），大字两行，
                       厚卡纸（看得见两层纸板的厚度边）；自带投影。显示约 760×240。
- *-shadow.png         撕边卡、小票、片尾卡各一张深投影（deep_shadow 做法：卡面模糊放大），压在别的白卡上时垫在下面（z: -1）。
- contact.png          总览图（不进成片，不在清单里）。
"""

import hashlib
import json
import math
import os
import random
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # import make12 时不在期目录留 __pycache__
sys.path.insert(0, str(Path(__file__).resolve().parent))
import make12_assets as m12  # noqa: E402
from make12_assets import (  # noqa: E402
    CORAL,
    CREAM,
    GREEN,
    GREY,
    INK,
    LIGHT,
    MEDIA,
    NAVY,
    RED,
    RULE,
    WHITE,
    Canvas,
    band_card,
    deep_shadow,
    font,
    parts_make,
)
from PIL import Image, ImageChops, ImageDraw, ImageFilter  # noqa: E402

ZONE = "ikl"
OUT_REL = f"episodes/01-page-three/assets/full/{ZONE}"
OUT = MEDIA / OUT_REL
WORK = Path(os.environ.get("TMPDIR", "/tmp")) / "yt13-ikl"
K = m12.HD_K  # 平面原图 = 显示大小 × 2（1080P 成片；原来 1.25）
K0 = 1.25  # 旧倍数：撕边、纸边、留白、投影的像素数按它生成，再放大 HS = K / K0 倍，显示几何不变
HS = K / K0
SS = m12.SS
CLEAR = (0, 0, 0, 0)

INKC = (28, 28, 28, 255)  # v11 墨线
YELLOW = (242, 210, 70, 255)  # v11 黄色贴纸
HILITE = (255, 233, 128, 255)  # 荧光笔
WOOD = (214, 172, 112, 255)  # 和教鞭同一木色
SKIN = (250, 238, 224, 255)
STEEL = (226, 230, 236, 255)
FAINT = (236, 238, 241, 255)
DARK = (21, 27, 38, 255)  # #151B26
DEEP = (27, 42, 74, 255)  # #1B2A4A
ON_DARK = (226, 232, 240, 255)
ON_DARK_DIM = (146, 158, 178, 255)
THERMAL = (250, 247, 236, 255)

INFO: dict[str, dict] = {}


# ---------------------------------------------------------------- 小工具
def mix(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3)) + (255,)


def tw(s: str, f) -> float:
    return f.getlength(s) / SS


def fit(s: str, weight: int, max_w: float, size: float, min_size: float):
    """字号从 size 往下减，直到放得进 max_w；到 min_size 还放不下就报出来（不偷偷缩到更小）。"""
    while size > min_size and tw(s, font(weight, size)) > max_w:
        size -= 0.5
    f = font(weight, size)
    if tw(s, f) > max_w + 0.5:
        print(f"注意：{s!r} 在 {size}px 仍宽 {tw(s, f):.0f} > {max_w:.0f}", file=sys.stderr)
    return f, size


def _dense(pts, step=5.0):
    out = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / step))
        out += [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n) for i in range(n)]
    out.append(pts[-1])
    return out


def wob(pts, rnd, amp=0.8):
    """手抖：把折线切细，每点加一点平滑的随机偏移。"""
    jx = jy = 0.0
    res = []
    for x, y in _dense(list(pts)):
        jx = 0.6 * jx + rnd.uniform(-amp, amp)
        jy = 0.6 * jy + rnd.uniform(-amp, amp)
        res.append((x + jx, y + jy))
    return res


def ink(c: Canvas, pts, rnd, w=4.0, color=INKC, closed=False, amp=0.8, raw=False):
    """v11 那种黑墨线：略抖、圆头圆角。pts 是显示坐标。"""
    pts = list(pts)
    if closed:
        pts = pts + [pts[0]]
    p = pts if raw else wob(pts, rnd, amp)
    if closed and not raw:
        p[-1] = p[0]
    sp = [(x * SS, y * SS) for x, y in p]
    c.d.line(sp, fill=color, width=max(1, round(w * SS)), joint="curve")
    r = w * SS / 2
    for x, y in (sp[0], sp[-1]):
        c.d.ellipse([x - r, y - r, x + r, y + r], fill=color)


def fill(c: Canvas, pts, color):
    c.d.polygon([(x * SS, y * SS) for x, y in pts], fill=color)


def shape(c: Canvas, pts, rnd, color, w=4.0, amp=0.8):
    fill(c, pts, color)
    ink(c, pts, rnd, w, closed=True, amp=amp)


def ell(cx, cy, rx, ry, a0=0.0, a1=360.0, n=48):
    return [
        (cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n)))
        for i in range(n + 1)
    ]


def rrect(cx, cy, w, h, deg):
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    return [(cx + x * ca - y * sa, cy + x * sa + y * ca) for x, y in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]


def local(cx, cy, deg):
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    return lambda x, y: (cx + x * ca - y * sa, cy + x * sa + y * ca)


def arrow_head(c, tip, frm, rnd, size=8.0, w=3.5, color=INKC):
    ang = math.atan2(tip[1] - frm[1], tip[0] - frm[0])
    for s in (-1, 1):
        a = ang + math.pi + s * 0.5
        ink(c, [tip, (tip[0] + size * math.cos(a), tip[1] + size * math.sin(a))], rnd, w, color, amp=0.3)


def dashed(c, x0, y, x1, color=INK, w=1.5, dash=6, gap=4):
    x = x0
    while x < x1:
        c.line(x, y, min(x + dash, x1), y, color, w)
        x += dash + gap


def overlay(c: Canvas, draw_fn, blur=0.0):
    """在一张透明层上画（可带半透明色），模糊后叠回画布。draw_fn(ImageDraw) 用超采样坐标。"""
    layer = Image.new("RGBA", c.im.size, CLEAR)
    draw_fn(ImageDraw.Draw(layer))
    if blur:
        layer = layer.filter(ImageFilter.GaussianBlur(blur * SS))
    c.im.alpha_composite(layer)


def text_rot(c: Canvas, center, s, f, color, deg=90):
    w = int(f.getlength(s)) + 8
    h = int(f.size * 1.5)
    t = Image.new("RGBA", (w, h), CLEAR)
    ImageDraw.Draw(t).text((4, h / 2), s, font=f, fill=color, anchor="lm")
    t = t.rotate(deg, expand=True, resample=Image.BICUBIC)
    c.im.alpha_composite(t, (int(center[0] * SS - t.width / 2), int(center[1] * SS - t.height / 2)))


def save_flat(c: Canvas, name: str) -> Path:
    m12.SAVE_K = K
    p = WORK / f"{name}-flat.png"
    c.save(p)
    m12.SAVE_K = 1.0
    return p


def at(win: dict, x: float, y: float) -> list[float]:
    """平面原图里的显示坐标 → 成图左上角起、按显示宽度换算的坐标。"""
    return [round(win["x"] / K + x, 1), round(win["y"] / K + y, 1)]


def register(name, size, window, nature, segments, text, spots=None, note=None):
    INFO[name] = {
        "file": f"{name}.png",
        "size": list(size),
        "window": window,
        "display_width": round(size[0] / K, 1),
        "nature": nature,
        "segments": segments,
        "text": text,
        "spots": spots or {},
    }
    if note:
        INFO[name]["note"] = note


def edge(c: Canvas, name: str, style: str, seed: int) -> dict:
    flat = save_flat(c, name)
    out = OUT / f"{name}.png"
    if style == "diecut":
        h = Image.open(flat).height
        r = parts_make("edge", "--style", "diecut", "--in", str(flat), "--height", repr(h / HS), "--seed", str(seed), *m12.scale_args(K, K0), "--out", str(out))
        # diecut：物件四周先留 18 像素（贴纸边在里面），投影再留 18 像素（K0 时的像素数，乘 HS）
        pad = 2 * round(18 * HS)
        r["window"] = {"x": pad, "y": pad, "width": Image.open(flat).width, "height": h}
    else:
        r = parts_make("edge", "--style", style, "--in", str(flat), "--seed", str(seed), *m12.scale_args(K, K0), "--out", str(out))
    return r


def with_shadow(name: str):
    deep_shadow(OUT / f"{name}.png", OUT / f"{name}-shadow.png", shrink=HS)  # 深投影不要高清，仍按 K0 存


def card(name, c, seed, nature, segments, text, spots_fn=None, note=None, style="torn", shadow=True):
    r = edge(c, name, style, seed)
    win = r["window"]
    register(name, r["size"], win, nature, segments, text, spots_fn(win) if spots_fn else None, note)
    if shadow:
        with_shadow(name)
    return r


# ---------------------------------------------------------------- 墨线小件
def doodle_scissors(c, cx, cy, rnd):
    p = (cx + 2, cy + 4)
    ta, tb = (cx + 30, cy - 28), (cx + 36, cy - 6)
    shape(c, [(p[0] - 4, p[1] - 3), ta, (p[0] + 4, p[1] + 3)], rnd, STEEL, 3.5)
    shape(c, [(p[0] - 2, p[1] - 5), tb, (p[0] + 1, p[1] + 5)], rnd, STEEL, 3.5)
    for hx, hy in ((cx - 22, cy + 20), (cx - 4, cy + 30)):
        ink(c, [p, (hx + (p[0] - hx) * 0.35, hy + (p[1] - hy) * 0.35)], rnd, 4)
        shape(c, ell(hx, hy, 10, 10), rnd, CORAL, 4)
        shape(c, ell(hx, hy, 4.5, 4.5), rnd, CREAM, 3)
    c.d.ellipse([(p[0] - 2.5) * SS, (p[1] - 2.5) * SS, (p[0] + 2.5) * SS, (p[1] + 2.5) * SS], fill=INKC)


def doodle_cache(c, cx, cy, rnd):
    rx, ry, hh = 30, 8, 15
    y0 = cy - 22
    for i, col in ((2, YELLOW), (1, YELLOW), (0, mix(YELLOW, WHITE, 0.35))):
        ty = y0 + i * 18
        body = [(cx - rx, ty), (cx - rx, ty + hh)] + ell(cx, ty + hh, rx, ry, 180, 0, 24) + [(cx + rx, ty)] + ell(cx, ty, rx, ry, 0, -180, 24)
        shape(c, body, rnd, col, 3.5)
        ink(c, ell(cx, ty, rx, ry, 0, 180, 24), rnd, 3.5)


def doodle_blocks(c, cx, cy, rnd):
    shape(c, [(cx - 30, cy), (cx - 2, cy), (cx - 2, cy + 28), (cx - 30, cy + 28)], rnd, CORAL, 3.5)
    shape(c, [(cx + 2, cy), (cx + 30, cy), (cx + 30, cy + 28), (cx + 2, cy + 28)], rnd, YELLOW, 3.5)
    shape(c, [(cx - 22, cy - 28), (cx + 6, cy - 28), (cx + 6, cy - 2), (cx - 22, cy - 2)], rnd, m12.LAST, 3.5)
    arc = ell(cx + 8, cy - 4, 34, 34, -150, -60, 16)
    ink(c, arc, rnd, 3.5, amp=0.4)
    arrow_head(c, arc[-1], arc[-3], rnd, 8, 3.5)


def stopwatch(c, cx, cy, r, rnd):
    shape(c, [(cx - 7, cy - r - 13), (cx + 7, cy - r - 13), (cx + 7, cy - r + 2), (cx - 7, cy - r + 2)], rnd, CORAL, 3.5)
    ink(c, [(cx - 11, cy - r - 15), (cx + 11, cy - r - 15)], rnd, 4.5)
    bx, by = cx + r * math.cos(math.radians(-45)), cy + r * math.sin(math.radians(-45))
    ink(c, [(bx, by), (bx + 9, by - 9)], rnd, 5)
    shape(c, ell(cx, cy, r, r), rnd, YELLOW, 4)
    shape(c, ell(cx, cy, r - 8, r - 8), rnd, CREAM, 3)
    for k in range(12):
        a = math.radians(k * 30)
        r0 = r - 15 if k % 3 == 0 else r - 13
        ink(c, [(cx + r0 * math.cos(a), cy + r0 * math.sin(a)), (cx + (r - 10) * math.cos(a), cy + (r - 10) * math.sin(a))], rnd, 2.2, amp=0.2)
    a = math.radians(-55)
    ink(c, [(cx, cy), (cx + (r - 16) * math.cos(a), cy + (r - 16) * math.sin(a))], rnd, 3.5, amp=0.3)
    c.d.ellipse([(cx - 3.5) * SS, (cy - 3.5) * SS, (cx + 3.5) * SS, (cy + 3.5) * SS], fill=INKC)
    for j, dy in enumerate((-12, 0, 12)):  # 速度线
        ink(c, [(cx - r - 26 + j * 4, cy + dy), (cx - r - 10, cy + dy)], rnd, 3, amp=0.3)


# ---------------------------------------------------------------- P32
APPROACHES = [(1, "trim", NAVY, doodle_scissors), (2, "cache", CORAL, doodle_cache), (3, "rebuild", GREEN, doodle_blocks)]


def approach_card(n, word, band, doodle):
    w, h = 240, 160
    rnd = random.Random(100 + n)
    c = Canvas(w, h, bg=CREAM)
    c.rect(0, 0, w, 34, fill=band)
    c.text((14, 17), f"APPROACH {n}", font(800, 15), WHITE, anchor="lm", spacing=1.2)
    c.text((w - 12, 17), "Illustration", font(500, 13), mix(band, WHITE, 0.72), anchor="rm")
    doodle(c, 184, 80, rnd)
    f, _ = fit(word, 800, 150, 38, 30)
    c.text((16, 138), word, f, INK, anchor="ls")
    c.rect(16, 146, 16 + min(tw(word, f), 96), 151, fill=band)
    return c


def load_meter():
    w, h = 320, 150
    rnd = random.Random(7)
    c = Canvas(w, h, bg=CREAM)
    c.rect(0, 0, 10, h, fill=NAVY)
    f, _ = fit("Measured load time:", 800, 270, 25, 22)
    c.text((28, 20), "Measured load time:", f, NAVY)
    c.line(28, 118, 200, 118, INK, 2)
    stopwatch(c, 262, 104, 31, rnd)
    return c


# ---------------------------------------------------------------- P33–P34
def journals():
    """俯视的一摞：两本期刊（藏青、珊瑚封面，左侧书脊，下沿露页边），两张打印件，最上面一张印题目。"""
    w, h = 420, 280
    rnd = random.Random(33)
    c = Canvas(w, h, bg=CLEAR)

    def slab(cx, cy, sw, sh, deg, face, thick, spine=None, pages=(244, 240, 228, 255)):
        lo = local(cx, cy, deg)
        base = rrect(cx + thick * 0.3, cy + thick, sw, sh, deg)
        shape(c, base, rnd, pages, 3)
        for k in range(1, int(thick / 3.2) + 1):  # 页边细线
            dx, dy = thick * 0.3 * k / (thick / 3.2 + 1), thick * k / (thick / 3.2 + 1)
            a, b = lo(-sw / 2 + 6, sh / 2), lo(sw / 2, sh / 2)
            c.line(a[0] + dx, a[1] + dy, b[0] + dx, b[1] + dy, (196, 190, 176, 255), 1)
        top = rrect(cx, cy, sw, sh, deg)
        fill(c, top, face)
        if spine:
            fill(c, [lo(-sw / 2, -sh / 2), lo(-sw / 2 + 26, -sh / 2), lo(-sw / 2 + 26, sh / 2), lo(-sw / 2, sh / 2)], spine)
            for yy in (-sh / 2 + 24, sh / 2 - 24):  # 书脊上的两道金线
                a, b = lo(-sw / 2 + 4, yy), lo(-sw / 2 + 22, yy)
                c.line(a[0], a[1], b[0], b[1], (222, 190, 110, 255), 2)
        ink(c, top, rnd, 3, closed=True)

    slab(204, 158, 380, 178, 3.6, NAVY, 13, spine=(16, 26, 48, 255))
    slab(214, 150, 372, 176, -3.0, CORAL, 10, spine=(176, 88, 62, 255))
    slab(214, 128, 350, 190, 1.6, (250, 249, 244, 255), 4)
    slab(206, 124, 352, 190, -1.2, (252, 251, 247, 255), 3)
    x0, y0, x1, y1 = 34, 16, 386, 208
    slab((x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0, 0, CREAM, 3)
    # 最上面一张
    mx = x0 + 20
    avail = x1 - x0 - 40
    f, size = fit("35 years of goal-setting", 800, avail, 27, 22)
    c.text((mx, y0 + 16), "35 years of goal-setting", f, NAVY)
    y2 = y0 + 16 + size * 1.22
    c.text((mx, y2), "research · ", f, NAVY)
    c.text((mx + tw("research · ", f), y2), "people", f, CORAL)
    yn = y2 + size * 1.22 + 14
    fn, _ = fit("Edwin Locke & Gary Latham", 600, avail, 22, 22)
    c.text((mx, yn), "Edwin Locke & Gary Latham", fn, INK)
    yr = yn + 36
    c.line(mx, yr, x1 - 20, yr, RULE, 2)
    r2 = random.Random(5)
    for j in range(3):
        yy = yr + 16 + j * 15
        if yy > y1 - 12:
            break
        c.rect(mx, yy, mx + r2.randint(int(avail * 0.6), int(avail * 0.95)), yy + 6, fill=m12.ROWBAR, radius=3)
    return c, {"title_y": y0 + 16, "names_y": yn, "x": mx}


def self_efficacy():
    w, h = 400, 130
    c = Canvas(w, h, bg=CREAM)
    f, _ = fit("Self-efficacy:", 800, w - 40, 30, 24)
    tw0 = tw("Self-efficacy:", f)
    c.d.polygon([(14 * SS, 19 * SS), ((24 + tw0) * SS, 16 * SS), ((26 + tw0) * SS, 50 * SS), (16 * SS, 52 * SS)], fill=HILITE)
    c.text((20, 34), "Self-efficacy:", f, NAVY, anchor="lm")
    fd, _ = fit("belief in your ability", 500, w - 40, 23, 22)
    c.text((20, 64), "belief in your ability", fd, INK)
    c.text((20, 94), "to do the task", fd, INK)
    return c


FAST_LINES = ("Ambitious goals, tight deadlines,", "human achievements")


def fast_tag():
    w, h = 440, 100
    c = Canvas(w, h, bg=NAVY)
    c.rect(0, 0, 8, h, fill=CORAL)
    f, _ = fit(FAST_LINES[0], 700, w - 46, 25, 22)
    c.text((26, 32), FAST_LINES[0], f, CREAM, anchor="lm")
    c.text((26, 66), FAST_LINES[1], f, CREAM, anchor="lm")
    return c


def fast_card():
    w, h = 440, 240
    c = Canvas(w, h, bg=CREAM)
    big = font(800, 84)
    c.text((22, 104), "Fast", big, NAVY, anchor="ls")
    xr = 22 + tw("Fast", big) + 22
    c.text((xr, 64), "Patrick Collison", font(700, 19), INK, anchor="ls")
    fu, _ = fit("patrickcollison.com/fast", 500, w - xr - 16, 16, 14)
    c.text((xr, 92), "patrickcollison.com/fast", fu, GREY, anchor="ls")
    c.rect(22, 124, 92, 129, fill=CORAL)
    f, _ = fit(FAST_LINES[0], 700, w - 44, 24, 22)
    c.text((22, 144), FAST_LINES[0], f, INK)
    c.text((22, 176), FAST_LINES[1], f, INK)
    return c


def out_of_reach():
    w, h = 300, 260
    rnd = random.Random(34)
    c = Canvas(w, h, bg=CLEAR)
    # 架子和罐子
    shape(c, [(150, 84), (292, 84), (292, 97), (150, 97)], rnd, WOOD, 4)
    for bx, s in ((172, 1), (270, -1)):
        shape(c, [(bx, 97), (bx, 124), (bx + 24 * s, 97)], rnd, (190, 196, 206, 255), 3.5)
    shape(c, [(198, 36), (250, 36), (252, 84), (196, 84)], rnd, YELLOW, 4)
    shape(c, [(192, 22), (256, 22), (256, 37), (192, 37)], rnd, CORAL, 4)
    shape(c, [(207, 50), (241, 50), (241, 70), (207, 70)], rnd, CREAM, 3)
    # 踮脚的小人（无五官）
    ink(c, [(40, 254), (140, 254)], rnd, 3.5)
    ink(c, [(86, 166), (90, 212)], rnd, 4)
    ink(c, [(90, 212), (80, 240), (84, 252)], rnd, 4)
    ink(c, [(90, 212), (102, 238), (106, 251)], rnd, 4)
    ink(c, [(87, 174), (68, 198)], rnd, 4)
    ink(c, [(87, 172), (112, 144), (134, 120)], rnd, 4)
    shape(c, ell(138, 115, 6, 6), rnd, SKIN, 3.5)
    shape(c, ell(85, 150, 16, 16), rnd, SKIN, 4)
    for a in (-120, -80, -40):  # 使劲的小短线
        r0, r1 = 12, 20
        aa = math.radians(a)
        ink(c, [(138 + r0 * math.cos(aa), 115 + r0 * math.sin(aa)), (138 + r1 * math.cos(aa), 115 + r1 * math.sin(aa))], rnd, 3, amp=0.3)
    # 够不着的距离：虚线
    x0, y0, x1, y1 = 148, 106, 200, 92
    n = 7
    for i in range(n):
        x = x0 + (x1 - x0) * i / (n - 1)
        y = y0 + (y1 - y0) * i / (n - 1)
        c.d.ellipse([(x - 2.2) * SS, (y - 2.2) * SS, (x + 2.2) * SS, (y + 2.2) * SS], fill=CORAL)
    return c


# ---------------------------------------------------------------- P38–P39
def pm_figure():
    w, h = 220, 300
    rnd = random.Random(38)
    c = Canvas(w, h, bg=CLEAR)
    pants = (52, 64, 92, 255)
    shape(c, [(58, 194), (81, 194), (79, 270), (61, 270)], rnd, pants, 4)
    shape(c, [(85, 194), (108, 194), (110, 270), (92, 270)], rnd, pants, 4)
    shape(c, ell(68, 276, 13, 6), rnd, INKC, 3)
    shape(c, ell(103, 276, 13, 6), rnd, INKC, 3)
    ink(c, [(83, 92), (83, 106)], rnd, 4)
    shape(c, [(54, 104), (112, 104), (120, 200), (46, 200)], rnd, YELLOW, 4)
    ink(c, [(76, 108), (74, 124)], rnd, 2.5, amp=0.3)
    ink(c, [(90, 108), (92, 124)], rnd, 2.5, amp=0.3)
    shape(c, ell(83, 66, 23, 26), rnd, SKIN, 4)
    hair = ell(83, 66, 25, 28, 178, 362, 24) + [(104, 60), (96, 50), (84, 56), (72, 48), (62, 60)]
    shape(c, hair, rnd, INKC, 3)
    for pts in ([(56, 112), (42, 148), (38, 176)], [(110, 112), (124, 148), (126, 176)]):  # 袖子
        p = wob(pts, rnd, 0.6)
        ink(c, p, rnd, 17, raw=True)
        ink(c, p, rnd, 9, color=YELLOW, raw=True)
    shape(c, [(46, 124), (120, 124), (118, 170), (48, 170)], rnd, (205, 222, 238, 255), 4)
    for j, ln in enumerate((40, 26, 34)):
        c.line(58, 136 + j * 10, 58 + ln, 136 + j * 10, NAVY, 3)
    shape(c, [(40, 170), (126, 170), (134, 184), (32, 184)], rnd, (196, 200, 208, 255), 4)
    shape(c, ell(37, 180, 7, 7), rnd, SKIN, 3)
    shape(c, ell(129, 180, 7, 7), rnd, SKIN, 3)
    # 地图钉和 Spain 小牌
    shape(c, [(178, 108)] + ell(178, 62, 21, 21, 150, 390, 32), rnd, CORAL, 4)
    shape(c, ell(178, 62, 7.5, 7.5), rnd, CREAM, 3)
    f, _ = fit("Spain", 800, 64, 23, 22)
    sw = tw("Spain", f)
    shape(c, [(178 - sw / 2 - 10, 118), (178 + sw / 2 + 10, 118), (178 + sw / 2 + 10, 150), (178 - sw / 2 - 10, 150)], rnd, CREAM, 3)
    c.text((178, 134), "Spain", f, INK, anchor="mm")
    return c


def no_telescope():
    w, h = 220, 170
    rnd = random.Random(39)
    c = Canvas(w, h, bg=CLEAR)
    A, B = (50, 108), (168, 50)
    L = math.hypot(B[0] - A[0], B[1] - A[1])
    u = ((B[0] - A[0]) / L, (B[1] - A[1]) / L)
    n = (-u[1], u[0])

    def P(t, s):  # 沿镜筒 t 像素、垂直方向 s 像素
        return (A[0] + u[0] * t + n[0] * s, A[1] + u[1] * t + n[1] * s)

    M = P(L * 0.52, 18)
    for foot in ((80, 162), (116, 166), (152, 158)):
        ink(c, [M, foot], rnd, 4)
    shape(c, ell(M[0], M[1], 7, 7), rnd, (190, 196, 206, 255), 3.5)
    shape(c, [P(-14, -5), P(2, -5), P(2, 5), P(-14, 5)], rnd, (90, 96, 110, 255), 3.5)
    shape(c, [P(0, -9), P(L, -15), P(L, 15), P(0, 9)], rnd, YELLOW, 4)
    shape(c, [P(L - 16, -15.5), P(L + 2, -16.5), P(L + 2, 16.5), P(L - 16, 15.5)], rnd, CORAL, 4)
    for a, b in (((26, 24), (194, 150)), ((194, 22), (28, 152))):  # 红色大叉
        ink(c, [a, b], rnd, 10, RED, amp=1.2)
    return c


def starfield():
    """深色巡天视野（示意）：按显示大小 540×330 画。右下角一块压暗、几乎没有星，留给 126,000+ stars。"""
    w, h = 540, 330
    rnd = random.Random(126)
    c = Canvas(w, h, bg=DARK)
    W, H = c.im.size
    g = Image.linear_gradient("L").resize((W, H)).filter(ImageFilter.GaussianBlur(4))
    g2 = Image.linear_gradient("L").rotate(90).resize((W, H))
    mask = ImageChops.add(g.point(lambda v: v // 2), ImageChops.invert(g2).point(lambda v: v // 2))
    c.im = Image.composite(Image.new("RGBA", (W, H), DEEP), c.im, mask)
    # 星云：低分辨率噪声放大模糊
    neb = Image.merge("RGB", [noise((27, 17), 126 + i, 60).resize((W, H), Image.BICUBIC) for i in range(3)])
    neb = neb.filter(ImageFilter.GaussianBlur(30 * SS)).convert("RGBA")
    tint = Image.new("RGBA", (W, H), (70, 90, 150, 255))
    neb = ImageChops.multiply(neb, tint)
    neb.putalpha(70)
    c.im.alpha_composite(neb)
    c.d = ImageDraw.Draw(c.im)
    keep = (296, 240, 528, 318)  # 右下角留白

    kcx, kcy = (keep[0] + keep[2]) / 2, (keep[1] + keep[3]) / 2
    krx, kry = (keep[2] - keep[0]) / 2 + 22, (keep[3] - keep[1]) / 2 + 16

    def in_keep(x, y):
        return ((x - kcx) / krx) ** 2 + ((y - kcy) / kry) ** 2 < 1

    # 巡天分区线
    def grid(d):
        for x in range(0, w + 1, 108):
            d.line([(x * SS, 0), (x * SS, H)], fill=(110, 140, 200, 34), width=SS)
        for y in range(0, h + 1, 110):
            d.line([(0, y * SS), (W, y * SS)], fill=(110, 140, 200, 34), width=SS)

    overlay(c, grid)
    tints = [(255, 255, 255), (205, 222, 255), (255, 236, 206), (190, 210, 255)]
    stars = []
    for _ in range(2300):
        x, y = rnd.uniform(0, w), rnd.uniform(0, h)
        u = rnd.random()
        if u < 0.82:
            r, b = rnd.uniform(0.35, 0.8), rnd.randint(70, 170)
        elif u < 0.975:
            r, b = rnd.uniform(0.8, 1.4), rnd.randint(150, 235)
        else:
            r, b = rnd.uniform(1.5, 2.4), 255
        if in_keep(x, y) and (r > 0.7 or b > 110):
            continue
        stars.append((x, y, r, b, rnd.choice(tints)))
    bright = [s for s in stars if s[2] >= 1.5]

    def glow(d):
        for x, y, r, _b, t in bright:
            R = r * 4.2
            d.ellipse([(x - R) * SS, (y - R) * SS, (x + R) * SS, (y + R) * SS], fill=t + (95,))

    overlay(c, glow, blur=3)

    def spikes(d):
        for x, y, r, _b, t in bright[:7]:
            L = r * 7
            d.line([((x - L) * SS, y * SS), ((x + L) * SS, y * SS)], fill=t + (150,), width=SS)
            d.line([(x * SS, (y - L) * SS), (x * SS, (y + L) * SS)], fill=t + (150,), width=SS)

    overlay(c, spikes, blur=0.4)

    def cores(d):
        for x, y, r, b, t in stars:
            d.ellipse([(x - r) * SS, (y - r) * SS, (x + r) * SS, (y + r) * SS], fill=t + (b,))

    overlay(c, cores)

    def keep_dark(d):
        d.ellipse([(kcx - krx) * SS, (kcy - kry) * SS, (kcx + krx) * SS, (kcy + kry) * SS], fill=(8, 11, 18, 105))

    overlay(c, keep_dark, blur=18)
    c.text((14, h - 12), "Illustration", font(500, 13), ON_DARK_DIM, anchor="ls")
    return c, keep


def scanline(height_px: int):
    """发光竖线：透明底，宽 80（显示 64），高与 starfield 画面相同（成图像素）。宽和笔触是 K0 时的像素数，乘 HS。"""
    w = round(80 * HS)
    im = Image.new("RGBA", (w * SS, height_px * SS), CLEAR)
    cx = w * SS / 2
    for width, alpha, blur in ((44 * HS, 46, 14 * HS), (16 * HS, 120, 5 * HS), (5 * HS, 230, 1.2 * HS)):
        layer = Image.new("RGBA", im.size, CLEAR)
        ImageDraw.Draw(layer).rectangle([cx - width * SS / 2, 0, cx + width * SS / 2, im.height], fill=(130, 200, 255, alpha))
        im.alpha_composite(layer.filter(ImageFilter.GaussianBlur(blur * SS)))
    ImageDraw.Draw(im).rectangle([cx - 1.2 * HS * SS, 0, cx + 1.2 * HS * SS, im.height], fill=(232, 246, 255, 255))
    return im.resize((w, height_px), Image.LANCZOS)


LC = {"x0": 76, "x1": 520, "y_top": 34, "y_axis": 240, "base": 96, "depth": 64, "dips": (0.17, 0.39, 0.61, 0.83)}


def lightcurve():
    w, h = 540, 290
    rnd = random.Random(39)
    c = Canvas(w, h, bg=DARK)
    x0, x1, yt, ya = LC["x0"], LC["x1"], LC["y_top"], LC["y_axis"]
    for k in range(1, 4):  # 淡网格
        y = yt + (ya - yt) * k / 4
        c.line(x0, y, x1, y, (40, 50, 68, 255), 1)
    c.line(x0, yt - 6, x0, ya, ON_DARK_DIM, 2)
    c.line(x0, ya, x1 + 6, ya, ON_DARK_DIM, 2)
    for tip, frm in (((x0, yt - 12), (x0, yt + 10)), ((x1 + 12, ya), (x1 - 10, ya))):
        a = math.atan2(tip[1] - frm[1], tip[0] - frm[0])
        pts = [tip] + [(tip[0] + 9 * math.cos(a + math.pi + s * 0.45), tip[1] + 9 * math.sin(a + math.pi + s * 0.45)) for s in (-1, 1)]
        fill(c, pts, ON_DARK_DIM)
    ft = font(600, 20)
    c.text(((x0 + x1) / 2, ya + 12), "Time", ft, ON_DARK, anchor="ma")
    text_rot(c, (x0 - 26, (yt + ya) / 2), "Brightness", ft, ON_DARK)
    c.text((w - 12, h - 10), "Illustration", font(500, 14), ON_DARK_DIM, anchor="rs")
    # 数据点
    span = x1 - 16 - (x0 + 14)
    half_in, half_out = 0.016, 0.030

    def depth(t):
        d = 0.0
        for tc in LC["dips"]:
            dt = abs(t - tc)
            if dt < half_in:
                d = 1.0
            elif dt < half_out:
                d = max(d, 1 - (dt - half_in) / (half_out - half_in))
        return d

    pts = []
    N = 300
    for i in range(N):
        t = i / (N - 1)
        x = x0 + 14 + span * t
        y = LC["base"] + LC["depth"] * depth(t) + rnd.gauss(0, 4.2)
        pts.append((x, y))

    def dots(d):
        for x, y in pts:
            d.ellipse([(x - 2.3) * SS, (y - 2.3) * SS, (x + 2.3) * SS, (y + 2.3) * SS], fill=(214, 226, 244, 235))

    overlay(c, dots)
    centers = [(x0 + 14 + span * tc, LC["base"] + LC["depth"] * 0.8) for tc in LC["dips"]]
    return c, centers


TOOLS = [("tool-claude-code", "Claude Code", CORAL), ("tool-jev", "Jev", YELLOW), ("tool-codex", "Codex", (120, 190, 150, 255))]


def tool_tag(label, accent):
    w, h = 184, 54
    c = Canvas(w, h, bg=CLEAR)
    c.rect(2, 2, w - 2, h - 2, fill=DEEP, radius=10)
    c.rect(2, 2, 14, h - 2, fill=accent, radius=6)
    c.rect(9, 2, 14, h - 2, fill=accent)
    f, _ = fit(label, 700, w - 44, 24, 22)
    c.text((14 + (w - 14) / 2, h / 2 + 1), label, f, CREAM, anchor="mm")
    return c


def checklist():
    w, h = 340, 170
    c = band_card(None, w, h, NAVY, "CHECKLIST", 17, band_h=38)
    boxes = []
    for j, item in enumerate(("Choose the tests", "Check the candidates")):
        cy = 76 + j * 52
        c.rect(20, cy - 14, 48, cy + 14, outline=INK, width=3, radius=3)
        f, _ = fit(item, 600, w - 62 - 14, 24, 22)
        c.text((62, cy), item, f, INK, anchor="lm")
        c.line(62, cy + 22, w - 18, cy + 22, FAINT, 1)
        boxes.append((34, cy))
    return c, boxes


# 两行方章：parts make stamp 的方章只收一行字，椭圆章两行长字会顶到边，所以在部件库的 Python 环境里
# 照 recipes.rect_stamp 的画法排两行，再套同一个 stamp_texture（墨色缺口、颗粒、轻重不匀），和库里的印章一个样子。
STAMP_CODE = r"""
import json, random, sys
from PIL import Image, ImageDraw, ImageFont
from paperkit import media, recipes
lines, out, size, rot, seed = json.loads(sys.argv[1])
ink = recipes.INKS["navy"]
f = ImageFont.truetype(str(media.font("PermanentMarker-Regular.ttf")), size)
d0 = ImageDraw.Draw(Image.new("L", (8, 8)))
boxes = [d0.textbbox((0, 0), s, font=f) for s in lines]
tw = max(b[2] - b[0] for b in boxes)
lh = max(b[3] - b[1] for b in boxes)
gap, padx, pady = 22, 24, 16
w, h = tw + padx * 2, lh * len(lines) + gap * (len(lines) - 1) + pady * 2 + 6
im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
d = ImageDraw.Draw(im)
rng = random.Random(seed)
def rect(inset, width):
    x0, y0, x1, y1 = inset, inset, w - 1 - inset, h - 1 - inset
    pts = [(x + rng.uniform(-1.4, 1.4), y + rng.uniform(-1.4, 1.4)) for x, y in [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]]
    d.line(pts + [pts[0]], fill=ink + (255,), width=width)
rect(3, 4)
rect(8, 2)
y = pady + 3
for i, (s, b) in enumerate(zip(lines, boxes)):
    d.text(((w - (b[2] - b[0])) / 2 - b[0], y - b[1]), s, font=f, fill=ink + (255,))
    y += lh + gap
    if i < len(lines) - 1:
        my = y - gap / 2
        d.line([(14, my + rng.uniform(-1, 1)), (w - 15, my + rng.uniform(-1, 1))], fill=ink + (255,), width=2)
im = recipes.stamp_texture(im, ink, seed=seed)
im = im.rotate(rot, expand=True, resample=Image.Resampling.BICUBIC)
im.save(out)
print(json.dumps({"out": out, "size": list(im.size)}))
"""


def stamp_two_lines(lines, out: Path, size=31, rotate=-4, seed=7) -> dict:
    import subprocess

    parts_dir = m12.PARTS.parent
    env = dict(os.environ, PYTHONPATH=str(parts_dir))
    if sys.platform == "darwin" and Path("/opt/homebrew/lib").is_dir():
        env["DYLD_FALLBACK_LIBRARY_PATH"] = "/opt/homebrew/lib"
    r = subprocess.run(
        ["uv", "run", "--project", str(parts_dir), "--locked", "--quiet", "python", "-B", "-c", STAMP_CODE,
         json.dumps([lines, str(out), size, rotate, seed])],
        capture_output=True, text=True, env=env,
    )
    if r.returncode != 0:
        sys.exit(r.stderr or r.stdout)
    return json.loads(r.stdout.strip().splitlines()[-1])


# ---------------------------------------------------------------- P40–P42
def email_l():
    w, h = 420, 200
    c = band_card(None, w, h, CORAL, "EMAIL", 17, band_h=38)
    c.text((18, 64), "From", font(500, 16), GREY, anchor="ls")
    c.text((66, 65), "Somebody", font(700, 22), INK, anchor="ls")
    c.line(18, 80, w - 18, 80, RULE, 2)
    lines = ("Could you update these", "numbers for tomorrow?")
    f, size = fit(lines[0], 600, w - 36, 27, 22)
    f, size = fit(lines[1], 600, w - 36, size, 22)
    ys = (96, 96 + size * 1.32)
    for y, s in zip(ys, lines):
        c.text((18, y), s, f, NAVY)
    return c, (18, ys[0], 18 + max(tw(s, f) for s in lines), ys[1] + size * 1.1)


def altman_card():
    w, h = 460, 160
    c = Canvas(w, h, bg=CREAM)
    c.rect(0, 0, w, 6, fill=NAVY)
    c.text((20, 42), "Sam Altman", font(700, 18), GREY, anchor="ls")
    f, size = fit("How to Be Successful", 800, w - 40, 32, 24)
    c.text((20, 84), "How to Be Successful", f, NAVY, anchor="ls")
    pill = font(800, 19)
    pw = tw("§5", pill) + 18
    c.rect(20, 104, 20 + pw, 134, fill=CORAL, radius=8)
    c.text((20 + pw / 2, 119), "§5", pill, WHITE, anchor="mm")
    fs, _ = fit("Make it easy to take risks", 700, w - 40 - pw - 12, 23, 22)
    c.text((20 + pw + 12, 119), "Make it easy to take risks", fs, INK, anchor="lm")
    return c


def drop_shadow_on(paper: Image.Image, pad=22, off=(5, 7), blur=4.5, alpha=0.30) -> tuple[Image.Image, dict]:
    """自己画外形的纸（小票、厚卡纸）：加一圈留白和柔和投影，和撕边工序的投影同一手感。pad、off、blur 是 K0 时的像素数，这里乘 HS。"""
    pad, off, blur = round(pad * HS), (round(off[0] * HS), round(off[1] * HS)), blur * HS
    a = paper.split()[-1]
    canvas = Image.new("RGBA", (paper.width + pad * 2, paper.height + pad * 2), CLEAR)
    sh = Image.new("RGBA", paper.size, (40, 30, 20, 255))
    sh.putalpha(a.point(lambda v: round(v * alpha)))
    sh_c = Image.new("RGBA", canvas.size, CLEAR)
    sh_c.paste(sh, (pad + off[0], pad + off[1]))
    canvas.alpha_composite(sh_c.filter(ImageFilter.GaussianBlur(blur)))
    canvas.alpha_composite(paper, (pad, pad))
    return canvas, {"x": pad, "y": pad, "width": paper.width, "height": paper.height}


def noise(size, seed, sigma) -> Image.Image:
    """固定种子的灰度噪声（Image.effect_noise 不受种子控制，重出会不一样）。"""
    rnd = random.Random(seed)
    im = Image.new("L", size)
    im.putdata([max(0, min(255, round(rnd.gauss(128, sigma)))) for _ in range(size[0] * size[1])])
    return im


def paper_grain(im: Image.Image, amount=10, seed=1) -> Image.Image:
    n = noise(im.size, seed, amount)
    rgb = ImageChops.overlay(im.convert("RGB"), Image.merge("RGB", [n, n, n]))
    out = rgb.convert("RGBA")
    out.putalpha(im.split()[-1])
    return out


def cost_receipt():
    w, h = 200, 300
    c = Canvas(w, h, bg=CLEAR)
    tooth, dep = 10, 5
    top = [(i * tooth / 2, dep if i % 2 == 0 else 0) for i in range(int(w / tooth * 2) + 1)]
    bot = [(w - i * tooth / 2, h - dep if i % 2 == 0 else h) for i in range(int(w / tooth * 2) + 1)]
    fill(c, top + bot, THERMAL)
    fh = font(600, 27)
    c.text((w / 2, 22), "FIRST", fh, INK, anchor="ma", spacing=0)
    c.text((w / 2, 54), "QUESTION", fh, INK, anchor="ma", spacing=0)
    dashed(c, 14, 98, w - 14)
    fi, _ = fit("a few minutes", 500, w - 30, 22, 22)
    c.text((16, 114), "a few minutes", fi, INK)
    c.text((16, 150), "a few tokens", fi, INK)
    dashed(c, 14, 194, w - 14)
    rnd = random.Random(41)
    x = 34
    while x < w - 34:
        bw = rnd.choice((1, 1, 2, 3))
        c.rect(x, 210, x + bw, 248, fill=INK)
        x += bw + rnd.choice((1, 2, 2, 3))
    m12.SAVE_K = K
    flat = WORK / "cost-receipt-flat.png"
    c.save(flat)
    m12.SAVE_K = 1.0
    paper = paper_grain(Image.open(flat).convert("RGBA"), 8, 41)
    return paper


def final_card():
    w, h = 760, 240
    c = Canvas(w, h, bg=(255, 249, 234, 255))
    c.rect(0, 0, 16, h, fill=CORAL)
    lines = ("Who will use this page,", "and what will they decide?")
    avail = w - 56 - 40
    f, size = fit(lines[1], 800, avail, 54, 40)
    lh = size * 1.28
    y0 = h / 2 - lh / 2
    bases = []
    for j, s in enumerate(lines):
        y = y0 + j * lh + size * 0.36
        c.text((56, y), s, f, NAVY, anchor="ls")
        bases.append((56, y, tw(s, f)))
    m12.SAVE_K = K
    flat = WORK / "final-card-flat.png"
    c.save(flat)
    m12.SAVE_K = 1.0
    face = paper_grain(Image.open(flat).convert("RGBA"), 6, 42)
    rad = round(7 * K)
    m = Image.new("L", face.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, face.width - 1, face.height - 1], radius=rad, fill=255)
    face.putalpha(m)
    # 厚卡纸：两层纸板错开露出厚度
    t1, t2 = (round(3 * HS), round(5 * HS)), (round(6 * HS), round(10 * HS))  # K0 时的像素数乘 HS
    board = Image.new("RGBA", (face.width + t2[0], face.height + t2[1]), CLEAR)
    for off, col in ((t2, (190, 172, 138, 255)), (t1, (226, 210, 178, 255))):
        layer = Image.new("RGBA", face.size, col)
        layer.putalpha(m)
        board.alpha_composite(layer, off)
    board.alpha_composite(face, (0, 0))
    return board, bases, size


# ---------------------------------------------------------------- 总览
def contact(names: list[str], n_shadows: int):
    pad, gap, label_h, max_w = 30, 28, 30, 2000
    items = []
    for n in names:
        im = Image.open(OUT / n).convert("RGBA")
        s = 0.8 / K  # 按显示大小的 0.8 倍排
        items.append((n, im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS)))
    rows, row, x = [], [], pad
    lf = font(500, 9)
    for n, im in items:
        if x + im.width > max_w - pad and row:
            rows.append(row)
            row, x = [], pad
        row.append((n, im))
        x += max(im.width, round(lf.getlength(n))) + gap
    rows.append(row)
    H = pad + sum(max(im.height for _, im in r) + label_h + gap for r in rows) + pad + 20
    sheet = Image.new("RGBA", (max_w, H), (246, 241, 230, 255))
    d = ImageDraw.Draw(sheet)
    y = pad
    for r in rows:
        rh = max(im.height for _, im in r)
        x = pad
        for n, im in r:
            if n.startswith("scanline"):
                d.rectangle([x, y, x + im.width, y + im.height], fill=DARK)
            sheet.alpha_composite(im, (x, y))
            d.text((x, y + rh + 6), n, font=lf, fill=INK)
            x += max(im.width, round(lf.getlength(n))) + gap
        y += rh + label_h + gap
    d.text((pad, H - pad), f"+ {n_shadows} *-shadow.png (deep shadows, not shown) · shown at 0.8x display size", font=lf, fill=GREY)
    sheet.convert("RGB").save(OUT / "contact.png")


# ---------------------------------------------------------------- 出图
def main():
    WORK.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)

    # P32
    for (n, word, band, doodle), seed in zip(APPROACHES, (41, 42, 43)):
        name = f"approach-{n}"
        card(
            name, approach_card(n, word, band, doodle), seed, "illustration", ["P32"], [f"APPROACH {n}", word, "Illustration"],
            lambda win: {
                "tick": {"at": at(win, 214, 56), "note": "选中这张时在色带下方右上角打勾的位置"},
                "card_center": {"at": at(win, 120, 80), "note": "圈整张卡时的圆心，半径约 130"},
            },
            note="三张泛指不同方向的改法（修剪、缓存、重建），不代表具体技术方案；示意。",
        )
    card(
        "load-meter", load_meter(), 44, "hypothetical", ["P32"], ["Measured load time:"],
        lambda win: {"write_value": {"at": at(win, 28, 84), "width": 172, "height": 34, "note": "空线上方写实测值的区域左上角、宽、高（主制作者写或不写）；空线在 y+34"}},
        note="假设的页面加载任务（审稿 P31 “Suppose…”），只留空不写数。",
    )

    # P33–P34
    jc, jpos = journals()
    card(
        "journals", jc, 61, "illustration", ["P33"], ["35 years of goal-setting", "research · people", "Edwin Locke & Gary Latham"],
        lambda win: {
            "title": {"at": at(win, jpos["x"], jpos["title_y"]), "note": "题目第一行左上角（下划线或圈 35 years 用）"},
            "names": {"at": at(win, jpos["x"], jpos["names_y"]), "note": "署名行左上角"},
        },
        note="题目与署名照审稿 P33「画面与读法」；期刊外观是画的，不是哪本真实期刊。",
        style="diecut", shadow=False,
    )
    card(
        "self-efficacy", self_efficacy(), 45, "illustration", ["P33"], ["Self-efficacy:", "belief in your ability", "to do the task"],
        note="审稿 P33 旁注原文 “Self-efficacy: belief in your ability to do the task”，排成三行。",
    )
    card("fast-tag", fast_tag(), 46, "illustration", ["P33"], list(FAST_LINES), note="贴在 Fast 网页截图下沿；文字照审稿 P33。")
    card(
        "fast-card", fast_card(), 47, "illustration", ["P33"], ["Fast", "Patrick Collison", "patrickcollison.com/fast", *FAST_LINES],
        note="替代卡：截不到 patrickcollison.com/fast 时用；排版卡，不仿网站外观。",
    )
    card(
        "out-of-reach", out_of_reach(), 62, "illustration", ["P34"], [],
        lambda win: {"gap": {"at": at(win, 174, 99), "note": "指尖和架子之间虚线的中点（可在这里画问号）"}},
        style="diecut", shadow=False,
    )

    # P38–P39
    card(
        "pm", pm_figure(), 63, "illustration", ["P38"], ["Spain"],
        lambda win: {"pin": {"at": at(win, 178, 62), "note": "地图钉圆心"}},
        note="人物无五官、黑直发、黄色卫衣，和小炸区分开；Spain 指居住地（审稿 P38）。",
        style="diecut", shadow=False,
    )
    card("no-telescope", no_telescope(), 64, "illustration", ["P38"], [], style="diecut", shadow=False)
    sc, keep = starfield()
    r = card(
        "starfield", sc, 52, "illustration", ["P38"], ["Illustration"],
        lambda win: {
            "number_area": {"at": at(win, keep[0], keep[1]), "width": keep[2] - keep[0], "height": keep[3] - keep[1],
                            "note": "右下角压暗留白：写 126,000+ stars 的区域左上角、宽、高（深底，用浅色笔或贴便签）"},
            "scan": {"from": at(win, 0, 0), "to": at(win, 540, 0), "height": 330,
                     "note": "scanline.png 顶边对齐这里的 y，x 从 from 扫到 to（扫描线中心）"},
        },
        note="星点是画的，不是真实巡天数据；屏显星数由第 07 步按来源定（审稿写 126,000+，口播 “more than a hundred and twenty thousand”）。",
        style="scissor",
    )
    win = r["window"]
    sl = scanline(win["height"])
    sl.save(OUT / "scanline.png")
    register(
        "scanline", sl.size, {"x": 0, "y": 0, "width": sl.width, "height": sl.height}, "illustration", ["P38"], [],
        {"center_x": {"at": [round(sl.width / 2 / K, 1), 0], "note": "发光线中心在图里的 x（显示坐标）"}},
        note="透明底；高度等于 starfield 画面高度（成图像素），显示时和 starfield 用同一缩放。",
    )
    lc, centers = lightcurve()
    card(
        "lightcurve", lc, 51, "illustration", ["P39"], ["Time", "Brightness", "Illustration"],
        lambda win: {f"dip_{i + 1}": {"at": at(win, x, y), "radius": 24, "note": f"第 {i + 1} 个凹陷中心（依次圈）"} for i, (x, y) in enumerate(centers)},
        note="示意光变曲线：4 个等间隔凹陷，不对应任何真实恒星的数据。",
    )
    for (name, label, accent), seed in zip(TOOLS, (65, 66, 67)):
        card(name, tool_tag(label, accent), seed, "illustration", ["P39"], [label], note="工具名照审稿 P39 “Claude Code / Jev / Codex”。", style="diecut", shadow=False)
    ck, boxes = checklist()
    card(
        "checklist", ck, 48, "illustration", ["P39"], ["CHECKLIST", "Choose the tests", "Check the candidates"],
        lambda win: {f"box_{j + 1}": {"at": at(win, x, y), "size": 28, "note": "空框中心（打勾）"} for j, (x, y) in enumerate(boxes)},
        note="对应审稿 P39 “He chose which tests to run and checked the candidates himself.”",
    )
    st = stamp_two_lines(["PLANET CANDIDATE", "FOLLOW-UP NEEDED"], OUT / "stamp-candidate.png", size=31, rotate=-4, seed=7)
    register(
        "stamp-candidate", st["size"], {"x": 0, "y": 0, "width": st["size"][0], "height": st["size"][1]}, "illustration", ["P39"],
        ["PLANET CANDIDATE", "FOLLOW-UP NEEDED"], note="藏青两行方章（中间一道分隔线）；确定程度照审稿 P39 “Planet candidate · follow-up needed”。",
    )

    # P40–P42
    ec, body = email_l()
    card(
        "email-l", ec, 49, "hypothetical", ["P40"], ["EMAIL", "From", "Somebody", "Could you update these", "numbers for tomorrow?"],
        lambda win: {"body": {"at": at(win, body[0], body[1]), "width": round(body[2] - body[0], 1), "height": round(body[3] - body[1], 1),
                              "note": "正文两行的范围（下划线或圈 tomorrow 用）"}},
        note="假设的邮件；正文照审稿 P40 英文。",
    )
    card(
        "altman-card", altman_card(), 50, "illustration", ["P41"], ["Sam Altman", "How to Be Successful", "§5", "Make it easy to take risks"],
        note="替代卡：截不到 blog.samaltman.com/how-to-be-successful 时用；审稿 P41 “Sam Altman · How to Be Successful · §5: Make it easy to take risks”。",
    )
    paper = cost_receipt()
    im, win = drop_shadow_on(paper)
    im.save(OUT / "cost-receipt.png")
    register(
        "cost-receipt", im.size, win, "illustration", ["P41"], ["FIRST", "QUESTION", "a few minutes", "a few tokens"],
        {"tick": {"at": at(win, 176, 140), "note": "两行右侧空处（可画勾或箭头）"}},
        note="不写金额；与 C 章 MONTHLY PLAN 小票同款做法（窄长奶油纸、上下锯齿、Inter 600 大写抬头、虚线分隔）。",
    )
    with_shadow("cost-receipt")
    board, bases, size = final_card()
    im, win = drop_shadow_on(board, pad=28, off=(8, 12), blur=7, alpha=0.32)
    im.save(OUT / "final-card.png")
    register(
        "final-card", im.size, win, "illustration", ["P42"], ["Who will use this page,", "and what will they decide?"],
        {
            "line_1": {"at": at(win, bases[0][0], bases[0][1] - size * 0.78), "width": round(bases[0][2], 1), "height": round(size, 1),
                       "note": "第一行字的范围（从左往右揭开用）"},
            "line_2": {"at": at(win, bases[1][0], bases[1][1] - size * 0.78), "width": round(bases[1][2], 1), "height": round(size, 1),
                       "note": "第二行字的范围"},
            "underline": {"at": at(win, bases[1][0] + bases[1][2] - 150, bases[1][1] + 10), "width": 150,
                          "note": "decide? 下方手写下划线的起点和长度（可选）"},
        },
        note="片尾这一句画面停 5 秒；厚卡纸（两层纸板的厚度边 + 投影）。",
    )
    with_shadow("final-card")

    (OUT / "info.json").write_text(json.dumps(INFO, indent=1, ensure_ascii=False) + "\n")
    pngs = sorted(p.name for p in OUT.glob("*.png") if p.name != "contact.png")
    contact([n for n in pngs if not n.endswith("-shadow.png")], sum(n.endswith("-shadow.png") for n in pngs))
    for name in pngs + ["info.json"]:
        p = OUT / name
        print(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {OUT_REL}/{name}")


if __name__ == "__main__":
    main()
