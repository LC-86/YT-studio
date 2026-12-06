"""第 07 步（#13，C、D 两章 P06–P13）：卡片、深色素材、索引分隔卡和墨线小画（素材区 cd）。

    RAYCHUI_MEDIA_ROOT=… uv run --quiet --with pillow python -I scripts/make13_cd.py

输出到 $RAYCHUI_MEDIA_ROOT/episodes/01-page-three/assets/full/cd/，结束时打印 shasum 格式的清单行（相对 RAYCHUI_MEDIA_ROOT）。
不改期目录的 media.sha256（由主制作者统一登记）。依据《中英对照审稿.md》C、D 两节的英文正文和「画面与读法」。

做法：平面原图按显示大小的 1.25 倍画（make12 的 Canvas，2 倍超采样后缩小），再加纸边和投影：
撕边 torn / 剪边 scissor / 贴纸边 diecut 用部件库 `parts make edge`；自带外形的实物（小票的锯齿口、文件夹、索引分隔卡）
透明底画好外形，投影按 diecut 的参数（偏移 5,7、模糊 5、不透明度 58）自己加，不加奶油色贴纸边。
压在别的卡上用的，另出 `<名>-shadow.png`（make12 deep_shadow 的做法，留白按 1.25 倍放大）。
印刷字一律 v11 的 Inter；黑板上的粉笔字用 v11 的 Kalam（手写体，它有 ∫ ∑ π √）；印章字是部件库的 Permanent Marker。
所有图的性质都是示意（illustration），屏上没有真实数据；只有文件夹口袋上的文章名和作者是真实出处（审稿 P07）。

P06
- receipt.png          热敏小票：MONTHLY PLAN / AI model subscription / Billed monthly / TOTAL $ — / mo，金额不写数；上下锯齿撕口
- email.png            邮件草稿的打印剪片：To / Subject: Re: the deadline / “We needed this yesterday.”，下面两行空白给手写
- breakthrough.png     深色黑板：左半 DNA 双螺旋、分子环、病毒小画，右半通用公式（∫ f(x) dx、a² + b² = c²、∑ 1/n² = ?）、
                       证明草图、几何图；上方留一条空给手写。没有任何可当成真实成果的具体结论
P07
- ambition.png         An idea from the startup world / AMBITION → what you’ll attempt / WHAT YOU KNOW → how much you’ll ask of the model
- complex-jobs.png     深色项目看板：PLAN / BUILD / TEST / SHIP 四列小卡带依赖线，标题 Complex jobs
- searchbox.png        搜索框剪片：放大镜、占位字 Search…
- typing-aid.png       自动补全剪片：See you + 灰色补全 tomorrow + Tab 键帽，标题 Typing aid
P08
- folder-back.png / folder-front.png   牛皮纸文件夹的背板和前口袋（两张同尺寸、同原点叠放，卡插在两张之间）；
                       口袋标签印 How to be more ambitious · Felix Rieseberg（真实文章名与作者，审稿 P07）
- tab-speed / tab-altitude / tab-depth / tab-range.png   四张索引分隔卡：SPEED · less time、ALTITUDE · the outcome、
                       DEPTH · expert methods、RANGE · borrow across fields（审稿 P08），藏青 / 珊瑚 / 绿 / 芥末黄，标签头错开
P09
- routine.png          Every Monday 例行清单（四行打勾）+ 齿轮墨线小画
- stamp-suppose.png    珊瑚色方章 SUPPOSE…（审稿 P09 的“假设”角标）
P11
- step-paragraph.png   一段文字带红色修订（删字、插入）
- step-letter.png      一封信：Dear …, 几行灰条、Best regards, 签名线
- step-code.png        深色代码片：行号、return summ 下面红色波浪线（示意的拼写错误）
P12
- crash-dialog.png     中性对话框：The app quit unexpectedly. / Report… / Reopen（不仿任何真实系统）
- crash-reports.png    深色底上三张错开叠放的崩溃报告打印件（CRASH REPORT、Thread 0 crashed、at render() …），标题 Crash reports
- version-commit.png   App version v2.4.1 —— Git commit 3f9c2e1，下面两行淡色同类对应；示意的版本号和提交号，右下角印 Illustration
- os-windows / os-macos / os-linux.png   三张标题栏各不相同的小窗口卡，大字 Windows / macOS / Linux，小字 reproduce · check a fix；
                       没有任何商标图形
- tag-felix-account.png   小标签 Felix’s account（审稿 P12 的署名）
P13
- staircase.png        纸上的墨线台阶（五级），每级正面留出写字位置，不印字、不画箭头
- moneybag.png         墨线钱袋（芥末黄填色、$），diecut 贴纸边

另出：info.json（每个文件的尺寸、内容窗、建议显示宽度、性质、用在哪段、印了哪些字、要叠画或对准的点）、contact.png（总览）。
"""

import hashlib
import json
import math
import os
import random
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # 导入 make12 时不在脚本目录留 __pycache__
sys.path.insert(0, str(Path(__file__).resolve().parent))
import make12_assets as m12  # noqa: E402
from make12_assets import CORAL, CREAM, GREEN, GREY, INK, LIGHT, NAVY, PAPER, RED, RULE, WHITE, Canvas, font, parts_make  # noqa: E402
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps  # noqa: E402

MEDIA = m12.MEDIA
OUT_REL = "episodes/01-page-three/assets/full/cd"
OUT = MEDIA / OUT_REL
WORK = Path(os.environ.get("TMPDIR", "/tmp")) / "yt13-cd"
K = m12.HD_K  # 成图像素 / 显示像素（1080P 成片按 2.0 存；原来 1.25）
K0 = 1.25  # 旧版倍数：撕边、纸边、留白、投影的像素数按它生成，再放大 S = K / K0 倍，显示几何不变
S = K / K0
m12.SAVE_K = K
SS = m12.SS

DARK = (21, 27, 38, 255)  # #151B26
DEEP = (27, 42, 74, 255)  # #1B2A4A
MUSTARD = (214, 166, 52, 255)
YELLOW = (242, 198, 76, 255)
INKC = (30, 30, 32, 255)
FAINT = (236, 238, 241, 255)
SOFT = (200, 208, 224, 255)  # 深底上的浅字
KALAM = m12.FONTS / "Kalam-Bold.ttf"

WARN = []


# ---------------------------------------------------------------- 小工具
def fit(s: str, weight: int, size: float, maxw: float, minsize: float):
    """字号从 size 往下缩到放得进 maxw（显示像素）；缩到 minsize 还放不下就记一条警告。"""
    while size > minsize and font(weight, size).getlength(s) / SS > maxw:
        size -= 0.5
    if font(weight, size).getlength(s) / SS > maxw:
        WARN.append(f"放不下：{s!r} {size}px > {maxw}")
    return font(weight, size)


def tw(s: str, f) -> float:
    return f.getlength(s) / SS


def bbox(c: Canvas, xy, s, f, anchor="la"):
    b = c.d.textbbox((xy[0] * SS, xy[1] * SS), s, font=f, anchor=anchor)
    return [v / SS for v in b]


def runs(c: Canvas, x, y, parts):
    """同一行里接着画几段不同颜色、字重的字，返回每段的 (x0, x1) 和行尾 x。"""
    spans = []
    for s, f, fill in parts:
        c.text((x, y), s, f, fill)
        spans.append((x, x + tw(s, f)))
        x += tw(s, f)
    return spans, x


def mono(c: Canvas, x, y, s, size, fill, weight=500, cell=None):
    """等宽排字（Inter 逐字放进固定宽度的格子），代码和提交号用。返回每格宽。"""
    f = font(weight, size)
    cell = cell or size * 0.62
    for i, ch in enumerate(s):
        if ch != " ":
            c.text((x + i * cell + cell / 2, y), ch, f, fill, anchor="ma")
    return cell


def noise(size, seed) -> Image.Image:
    return Image.frombytes("L", size, random.Random(seed).randbytes(size[0] * size[1]))


def grain(c: Canvas, seed, amp=14, color=(70, 52, 30), blur=0.7):
    """纸纹：确定性的噪点，压暗一点点，只落在不透明处。"""
    n = ImageOps.autocontrast(noise(c.im.size, seed).filter(ImageFilter.GaussianBlur(blur)))
    a = ImageChops.multiply(n.point(lambda v: v * amp // 255), c.im.split()[-1])
    layer = Image.new("RGBA", c.im.size, color + (0,))
    layer.putalpha(a)
    c.im.alpha_composite(layer)


def chalkify(layer: Image.Image, seed) -> Image.Image:
    """粉笔：笔画的不透明度乘一层颗粒，边缘发虚、中间有缺口。"""
    n = ImageOps.autocontrast(noise(layer.size, seed).filter(ImageFilter.GaussianBlur(0.9)))
    grit = n.point(lambda v: 0 if v < 70 else min(255, (v - 70) * 3))
    a = ImageChops.multiply(layer.split()[-1], grit)
    out = layer.copy()
    out.putalpha(a)
    return out


def _dense(pts, step):
    out = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / step))
        out += [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n) for i in range(n)]
    out.append(pts[-1])
    return out


def wobble(pts, rnd, amp=0.8, step=5):
    p = _dense(pts, step)
    raw = [(rnd.uniform(-amp, amp), rnd.uniform(-amp, amp)) for _ in p]
    sm = []
    for i in range(len(p)):
        a, b, d = raw[max(0, i - 1)], raw[i], raw[min(len(p) - 1, i + 1)]
        sm.append(((a[0] + b[0] + d[0]) / 3, (a[1] + b[1] + d[1]) / 3))
    return [(x + dx, y + dy) for (x, y), (dx, dy) in zip(p, sm)]


def ink(c, pts, rnd, w=4.0, color=INKC, closed=False, amp=0.8, draw=None):
    """v11 那种黑墨手绘线：略抖、圆头。pts 是显示像素。"""
    d = draw or c.d
    pts = list(pts) + ([pts[0]] if closed else [])
    p = wobble(pts, rnd, amp)
    if closed:
        p[-1] = p[0]
    P = [(x * SS, y * SS) for x, y in p]
    d.line(P, fill=color, width=max(1, round(w * SS)), joint="curve")
    r = w * SS / 2
    for x, y in (P[0], P[-1]):
        d.ellipse([x - r, y - r, x + r, y + r], fill=color)
    return p


def poly(c, pts, fill, draw=None):
    (draw or c.d).polygon([(x * SS, y * SS) for x, y in pts], fill=fill)


def bez(p0, p1, p2, p3, n=24):
    out = []
    for i in range(n + 1):
        t = i / n
        a, b, cc, d = (1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t * t, t ** 3
        out.append((a * p0[0] + b * p1[0] + cc * p2[0] + d * p3[0], a * p0[1] + b * p1[1] + cc * p2[1] + d * p3[1]))
    return out


def arc(cx, cy, r, a0, a1, n=40, ry=None):
    ry = r if ry is None else ry
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n)))
            for i in range(n + 1)]


def outline_inside(mask: Image.Image, px: int) -> Image.Image:
    """形状里沿边一圈 px 宽的环（做纸板的切口暗边）。"""
    return ImageChops.subtract(mask, mask.filter(ImageFilter.MinFilter(2 * px + 1)))


def own_shadow(flat: Path, out: Path, pad=22, ox=5, oy=7, blur=5, alpha=58) -> dict:
    """自带外形的实物：不加贴纸边，只垫投影（参数同部件库 diecut，是 K0 时的像素数，这里乘 S）。返回和 parts make 一样的 size / window。"""
    pad, ox, oy, blur = round(pad * S), round(ox * S), round(oy * S), blur * S
    fg = Image.open(flat).convert("RGBA")
    W, H = fg.width + 2 * pad, fg.height + 2 * pad
    a = Image.new("L", (W, H), 0)
    a.paste(fg.split()[-1].point(lambda v: v * alpha // 255), (pad + ox, pad + oy))
    sh = Image.new("RGBA", (W, H), (40, 30, 20, 0))
    sh.putalpha(a.filter(ImageFilter.GaussianBlur(blur)))
    sh.alpha_composite(fg, (pad, pad))
    sh.save(out)
    return {"size": [W, H], "window": {"x": pad, "y": pad, "width": fg.width, "height": fg.height}}


DEEP_PAD, DEEP_BLUR, DEEP_ALPHA = 40, 10, 0.42  # K0 时的成图像素：显示时留白 32、模糊 8（同 make12 第 3 版的观感）。
# 深投影不要高清：*-shadow.png 仍按 K0 存（脚本里先把卡面缩回 K0 再做，几何同旧图；已出的旧图直接留用）
DEEP_OFF = (6, 10)  # 显示像素：深投影相对卡片的偏移（同 build12）


def deep_shadow(card: Path, out: Path) -> dict:
    im = Image.open(card).convert("RGBA")
    if S != 1:
        im = im.resize((round(im.width / S), round(im.height / S)), Image.LANCZOS)
    p = DEEP_PAD
    mask = Image.new("L", (im.width + 2 * p, im.height + 2 * p), 0)
    mask.paste(im.split()[-1].point(lambda a: 255 if a >= 128 else 0), (p, p))
    mask = mask.filter(ImageFilter.GaussianBlur(DEEP_BLUR)).point(lambda a: round(a * DEEP_ALPHA))
    sh = Image.new("RGBA", mask.size, (40, 30, 20, 0))
    sh.putalpha(mask)
    sh.save(out)
    return {"size": list(mask.size)}


# ---------------------------------------------------------------- P06
def receipt(path):
    """热敏小票：窄长奶油纸，上下锯齿撕口；金额不写数。"""
    w, h = 220, 330
    c = Canvas(w, h, bg=(0, 0, 0, 0))
    tooth, depth = 10, 7
    top = [(x, 0 if (x // tooth) % 2 == 0 else depth) for x in range(0, w + 1, tooth)]
    bot = [(x, h if (x // tooth) % 2 == 1 else h - depth) for x in range(w, -1, -tooth)]
    poly(c, top + bot, (250, 247, 237, 255))
    grain(c, 601, amp=16)
    tint = (58, 58, 64, 255)
    f = fit("MONTHLY PLAN", 600, 26, w - 28, 22)
    c.text((w / 2, 30), "MONTHLY PLAN", f, tint, anchor="ma")

    def dashes(y):
        x = 14
        while x < w - 14:
            c.line(x, y, min(x + 6, w - 14), y, (150, 150, 158, 255), 1.5)
            x += 10

    dashes(70)
    c.text((14, 86), "AI model subscription", font(500, 15), tint)
    c.text((14, 112), "Billed monthly", font(500, 15), GREY)
    dashes(146)
    c.text((14, 170), "TOTAL", font(700, 16), tint, anchor="lm")
    amt = bbox(c, (w - 14, 170), "$ — / mo", font(700, 22), anchor="rm")
    c.text((w - 14, 170), "$ — / mo", font(700, 22), tint, anchor="rm")
    dashes(198)
    rnd = random.Random(7)
    x = 24
    while x < w - 26:
        bw = rnd.choice((1.5, 1.5, 3, 4.5))
        c.rect(x, 220, x + bw, 276, fill=tint)
        x += bw + rnd.choice((2, 3, 4.5))
    c.save(path)
    return {"text": ["MONTHLY PLAN", "AI model subscription", "Billed monthly", "TOTAL", "$ — / mo"],
            "spots": {"amount": {"x": amt[0], "y": amt[1], "width": amt[2] - amt[0], "height": amt[3] - amt[1],
                                 "note": "金额“$ — / mo”的外接框（不写数）"}}}


def email(path):
    """邮件草稿的打印剪片：一句刺耳的话，下面两行空白给主制作者手写更柔和的说法。"""
    w, h = 400, 260
    c = Canvas(w, h, bg=PAPER)
    c.text((22, 18), "To:", font(600, 15), GREY)
    c.text((58, 18), "Client team", font(500, 15), INK)
    c.text((w - 22, 18), "DRAFT", font(700, 14), LIGHT, anchor="ra", spacing=0)
    c.text((22, 46), "Subject:", font(600, 15), GREY)
    c.text((22 + tw("Subject:", font(600, 15)) + 8, 40), "Re: the deadline", font(700, 22), INK)
    c.line(22, 80, w - 22, 80, RULE, 2)
    c.text((22, 96), "Hi all,", font(500, 17), INK)
    harsh = bbox(c, (22, 126), "We needed this yesterday.", font(700, 25))
    c.text((22, 126), "We needed this yesterday.", font(700, 25), INK)
    for y in (200, 238):
        c.line(22, y, w - 22, y, (214, 218, 225, 255), 1.5)
    c.save(path)
    return {"text": ["To:", "Client team", "DRAFT", "Subject:", "Re: the deadline", "Hi all,", "We needed this yesterday."],
            "spots": {"strike": {"x": harsh[0], "y": harsh[1], "width": harsh[2] - harsh[0], "height": harsh[3] - harsh[1],
                                 "note": "原句外接框，划线用"},
                      "write": {"x": 22, "y": 166, "width": w - 44, "height": 72, "lines_y": [200, 238],
                                "note": "两行空白：左上角、宽、高；lines_y 是两条横线（手写的基线）"}}}


def breakthrough(path):
    """深色黑板：左医学、右数学，粉笔画；上方一条留空。"""
    w, h = 580, 360
    c = Canvas(w, h, bg=(139, 98, 62, 255))  # 木框
    c.rect(3, 3, w - 3, h - 3, outline=(104, 70, 42, 255), width=2)
    board = (34, 46, 42, 255)
    c.rect(12, 12, w - 12, h - 12, fill=board)
    c.rect(12, 12, w - 12, h - 12, outline=(22, 30, 27, 255), width=3)
    grain(c, 611, amp=26, color=(0, 0, 0), blur=1.2)
    # 粉笔灰：擦过的痕迹
    dust = Image.new("RGBA", c.im.size, (0, 0, 0, 0))
    dd = ImageDraw.Draw(dust)
    rnd = random.Random(12)
    for _ in range(9):
        x, y = rnd.uniform(40, w - 40), rnd.uniform(30, h - 30)
        rx, ry = rnd.uniform(40, 110), rnd.uniform(10, 26)
        dd.ellipse([(x - rx) * SS, (y - ry) * SS, (x + rx) * SS, (y + ry) * SS], fill=(230, 232, 225, rnd.randint(10, 20)))
    dust = dust.filter(ImageFilter.GaussianBlur(14 * SS))
    c.im.alpha_composite(dust)

    chalk = Image.new("RGBA", c.im.size, (0, 0, 0, 0))
    cd = ImageDraw.Draw(chalk)
    CH = (238, 238, 228, 240)
    CY = (246, 214, 120, 235)  # 黄粉笔，少用
    lw = 3.2

    def line(pts, col=CH, width=lw, closed=False):
        ink(c, pts, rnd, width, col, closed=closed, amp=0.9, draw=cd)

    def say(xy, s, size, col=CH, anchor="la"):
        cd.text((xy[0] * SS, xy[1] * SS), s, font=ImageFont.truetype(str(KALAM), int(size * SS)), fill=col, anchor=anchor)

    # 左：DNA 双螺旋（斜放）
    cx0, cy0, cx1, cy1 = 70, 104, 150, 330
    n = 60
    s1, s2 = [], []
    for i in range(n + 1):
        t = i / n
        bx, by = cx0 + (cx1 - cx0) * t, cy0 + (cy1 - cy0) * t
        off = 26 * math.sin(t * math.pi * 3.2)
        s1.append((bx + off, by - off * 0.25))
        s2.append((bx - off, by + off * 0.25))
    for i in range(3, n - 1, 4):
        line([s1[i], s2[i]], width=2.2)
    line(s1)
    line(s2, col=CY)
    # 分子：两个并在一起的六元环，带几个原子
    def hexring(cx, cy, r, rot=30):
        return [(cx + r * math.cos(math.radians(rot + 60 * k)), cy + r * math.sin(math.radians(rot + 60 * k))) for k in range(6)]

    mx, my, mr = 204, 172, 28
    h1 = hexring(mx, my, mr)
    h2 = hexring(mx + mr * math.sqrt(3), my, mr)
    line(h1, closed=True)
    line(h2, closed=True)
    inner = hexring(mx, my, mr * 0.66)
    line([inner[0], inner[1]], width=2.2)
    line([inner[2], inner[3]], width=2.2)
    line([inner[4], inner[5]], width=2.2)
    line([h1[3], (h1[3][0] - 16, h1[3][1] - 18)])
    say((h1[3][0] - 48, h1[3][1] - 48), "OH", 22)
    line([h2[0], (h2[0][0] + 10, h2[0][1] + 18)])
    say((h2[0][0] + 4, h2[0][1] + 16), "N", 22)
    # 病毒 / 细胞小画
    vx, vy, vr = 214, 288, 28
    line(arc(vx, vy, vr, 0, 360, 48), closed=False)
    for k in range(10):
        a = math.radians(k * 36 + 8)
        p0 = (vx + vr * math.cos(a), vy + vr * math.sin(a))
        p1 = (vx + (vr + 13) * math.cos(a), vy + (vr + 13) * math.sin(a))
        line([p0, p1], width=2.4)
        cd.ellipse([(p1[0] - 3.2) * SS, (p1[1] - 3.2) * SS, (p1[0] + 3.2) * SS, (p1[1] + 3.2) * SS], fill=CH)
    line(arc(vx - 6, vy - 4, 9, 0, 360, 24), width=2.2)
    line(arc(vx + 10, vy + 8, 6, 0, 360, 20), width=2.2)
    # 右：通用公式、证明草图、几何图
    say((316, 96), "∫ f(x) dx", 30)
    say((316, 140), "a² + b² = c²", 28)
    say((316, 182), "∑ 1/n² = ?", 28, col=CY)
    say((326, 232), "Proof:", 22)
    for k, ww in enumerate((120, 96, 112)):
        y = 270 + k * 20
        pts = [(330 + i * 4, y + 2.2 * math.sin(i * 1.3 + k)) for i in range(int(ww / 4))]
        line(pts, width=2.2)
    cd.rectangle([440 * SS, 306 * SS, 450 * SS, 316 * SS], outline=CH, width=int(2 * SS))
    # 几何：三角形 + 外接圆 + 直角记号
    ox, oy, R = 521, 138, 36
    A = (ox + R * math.cos(math.radians(210)), oy + R * math.sin(math.radians(210)))
    B = (ox + R * math.cos(math.radians(330)), oy + R * math.sin(math.radians(330)))
    C = (ox + R * math.cos(math.radians(90)), oy + R * math.sin(math.radians(90)))
    line(arc(ox, oy, R, 0, 360, 56))
    line([A, B, C], closed=True, col=CY)
    say((A[0] - 16, A[1] - 22), "A", 18)
    say((B[0] + 4, B[1] - 22), "B", 18)
    say((C[0] - 5, C[1] + 2), "C", 18)
    # 小坐标轴和一条曲线
    line([(470, 330), (470, 250)], width=2.4)
    line([(462, 322), (556, 322)], width=2.4)
    line([(474, 316)] + [(474 + i * 4, 316 - 60 * (1 - math.exp(-i / 6))) for i in range(1, 21)], width=2.4)
    c.im.alpha_composite(chalkify(chalk, 613))
    c.save(path)
    return {"text": ["∫ f(x) dx", "a² + b² = c²", "∑ 1/n² = ?", "Proof:", "OH", "N", "A", "B", "C"],
            "spots": {"write": {"x": 28, "y": 22, "width": w - 56, "height": 62,
                                "note": "上方留空的一条（板面以内），给主制作者用粉笔色笔迹写字"}}}


# ---------------------------------------------------------------- P07
def ambition(path):
    w, h = 460, 260
    c = Canvas(w, h, bg=CREAM)
    c.text((24, 20), "An idea from the startup world", font(600, 16), GREY)
    rows = [("AMBITION", NAVY, "what you’ll attempt", 52), ("WHAT YOU KNOW", CORAL, "how much you’ll ask of the model", 146)]
    for chip, col, phrase, y in rows:
        fc = font(800, 25)
        cw = tw(chip, fc) + 1.2 * (len(chip) - 1) + 28
        c.rect(24, y, 24 + cw, y + 40, fill=col, radius=6)
        c.text((38, y + 20), chip, fc, WHITE, anchor="lm", spacing=1.2)
        fa = font(800, 24)
        c.text((24, y + 52), "→", fa, col)
        fp = fit(phrase, 700, 24, w - 24 - 58, 22)
        c.text((58, y + 52), phrase, fp, INK)
    c.save(path)
    return {"text": ["An idea from the startup world", "AMBITION", "→ what you’ll attempt", "WHAT YOU KNOW", "→ how much you’ll ask of the model"],
            "spots": {}}


def complex_jobs(path):
    w, h = 420, 280
    c = Canvas(w, h, bg=DARK)
    c.text((20, 16), "Complex jobs", font(800, 26), WHITE)
    c.rect(20, 54, 64, 58, fill=CORAL)
    cols = ["PLAN", "BUILD", "TEST", "SHIP"]
    x0, gap = 20, 10
    cw = (w - 2 * x0 - 3 * gap) / 4
    stripes = [CORAL, (147, 180, 230, 255), GREEN, MUSTARD]
    layout = [[0, 1, 2], [0, 1, 2], [0, 2], [1]]
    pos = {}
    rnd = random.Random(21)
    for i, name in enumerate(cols):
        x = x0 + i * (cw + gap)
        c.text((x + 2, 74), name, font(700, 14), (156, 163, 175, 255), spacing=1.0)
        c.line(x, 98, x + cw, 98, (52, 62, 82, 255), 1.5)
        for r in layout[i]:
            y = 108 + r * 54
            c.rect(x, y, x + cw, y + 42, fill=(36, 50, 79, 255), radius=6)
            c.rect(x, y, x + 5, y + 42, fill=stripes[(i + r) % 4], radius=2)
            c.rect(x + 14, y + 12, x + 14 + rnd.uniform(0.45, 0.7) * cw, y + 18, fill=(118, 130, 156, 255), radius=3)
            c.rect(x + 14, y + 25, x + 14 + rnd.uniform(0.25, 0.45) * cw, y + 30, fill=(80, 92, 118, 255), radius=3)
            pos[(i, r)] = (x, y, x + cw, y + 42)
    deps = [((0, 0), (1, 1)), ((0, 2), (1, 2)), ((1, 0), (2, 0)), ((1, 1), (2, 2)), ((2, 0), (3, 1)), ((2, 2), (3, 1))]
    for (a, b) in deps:
        ax0, ay0, ax1, ay1 = pos[a]
        bx0, by0, bx1, by1 = pos[b]
        p0, p3 = (ax1 - 2, (ay0 + ay1) / 2), (bx0 + 2, (by0 + by1) / 2)
        pts = bez(p0, (p0[0] + 14, p0[1]), (p3[0] - 14, p3[1]), p3, 16)
        c.d.line([(x * SS, y * SS) for x, y in pts], fill=(232, 150, 120, 255), width=int(2 * SS), joint="curve")
        for (x, y) in (p0, p3):
            c.d.ellipse([(x - 3.2) * SS, (y - 3.2) * SS, (x + 3.2) * SS, (y + 3.2) * SS], fill=(232, 150, 120, 255))
    c.save(path)
    return {"text": ["Complex jobs", "PLAN", "BUILD", "TEST", "SHIP"], "spots": {}}


def searchbox(path):
    w, h = 340, 90
    c = Canvas(w, h, bg=(242, 243, 246, 255))
    c.rect(14, 18, w - 14, 72, fill=WHITE, outline=(200, 205, 213, 255), width=2, radius=27)
    gx, gy = 44, 43
    c.d.ellipse([(gx - 10) * SS, (gy - 10) * SS, (gx + 10) * SS, (gy + 10) * SS], outline=(110, 116, 128, 255), width=int(3 * SS))
    c.line(gx + 7, gy + 7, gx + 15, gy + 15, (110, 116, 128, 255), 3.4)
    c.text((70, 45), "Search…", font(500, 24), (128, 134, 146, 255), anchor="lm")
    c.save(path)
    return {"text": ["Search…"], "spots": {}}


def typing_aid(path):
    w, h = 320, 130
    c = Canvas(w, h, bg=(242, 243, 246, 255))
    c.text((16, 14), "Typing aid", font(800, 22), NAVY)
    c.rect(14, 52, 236, 104, fill=WHITE, outline=(200, 205, 213, 255), width=2, radius=10)
    f = font(500, 22)
    _, x = runs(c, 26, 66, [("See you", f, INK)])
    c.line(x + 2, 64, x + 2, 92, NAVY, 2)
    c.text((x + 5, 66), " tomorrow", f, (164, 170, 182, 255))
    c.rect(248, 58, 306, 104, fill=(214, 218, 225, 255), radius=9)  # 键帽的侧面
    c.rect(248, 54, 306, 98, fill=(252, 252, 253, 255), outline=(176, 182, 194, 255), width=2, radius=9)
    c.text((277, 76), "Tab ⇥", font(700, 15), INK, anchor="mm")
    c.save(path)
    return {"text": ["Typing aid", "See you", "tomorrow（灰色补全）", "Tab ⇥"], "spots": {}}


# ---------------------------------------------------------------- P08 文件夹与索引分隔卡
FOLDER_W, FOLDER_H = 600, 380
POCKET_TOP = 150  # 前口袋上沿（显示像素，相对平面原图）
NOTCH_R = 42


def _kraft(c: Canvas, mask: Image.Image, base, seed, edge_col):
    layer = Image.new("RGBA", c.im.size, base)
    c2 = Canvas(FOLDER_W, FOLDER_H, bg=(0, 0, 0, 0))
    c2.im = layer
    c2.d = ImageDraw.Draw(layer)
    rnd = random.Random(seed)
    for _ in range(260):  # 纤维
        x, y = rnd.uniform(0, FOLDER_W), rnd.uniform(0, FOLDER_H)
        a = rnd.uniform(0, math.pi)
        L = rnd.uniform(4, 14)
        col = (base[0] - 26, base[1] - 24, base[2] - 20, 120) if rnd.random() < 0.6 else (base[0] + 18, base[1] + 16, base[2] + 14, 110)
        c2.d.line([x * SS, y * SS, (x + L * math.cos(a)) * SS, (y + L * math.sin(a)) * SS], fill=col, width=1)
    grain(c2, seed + 1, amp=18)
    edge = Image.new("RGBA", c.im.size, edge_col)
    layer.paste(edge, (0, 0), outline_inside(mask, int(2 * SS)))
    layer.putalpha(mask)
    c.im.alpha_composite(layer)


def folder(path_back: Path, path_front: Path):
    """牛皮纸文件夹：背板（含左上的页签）和前口袋，同尺寸、同原点。"""
    W, H = FOLDER_W, FOLDER_H
    back = Canvas(W, H, bg=(0, 0, 0, 0))
    m = Image.new("L", back.im.size, 0)
    md = ImageDraw.Draw(m)
    md.rounded_rectangle([0, 52 * SS, W * SS - 1, H * SS - 1], radius=10 * SS, fill=255)
    md.rounded_rectangle([44 * SS, 10 * SS, 226 * SS, 70 * SS], radius=10 * SS, fill=255)
    md.polygon([(24 * SS, 53 * SS), (48 * SS, 12 * SS), (48 * SS, 53 * SS)], fill=255)
    md.polygon([(246 * SS, 53 * SS), (222 * SS, 12 * SS), (222 * SS, 53 * SS)], fill=255)
    m = m.filter(ImageFilter.GaussianBlur(0.6))
    _kraft(back, m, (192, 150, 100, 255), 81, (150, 110, 68, 255))
    back.save(path_back)

    front = Canvas(W, H, bg=(0, 0, 0, 0))
    mf = Image.new("L", front.im.size, 0)
    fd = ImageDraw.Draw(mf)
    nx = W / 2
    # 上沿：中间一个往下凹的半月形缺口（拇指口）
    top = [(0, POCKET_TOP)] + [(nx + NOTCH_R * math.cos(math.radians(180 - 180 * i / 30)), POCKET_TOP + 30 * math.sin(math.radians(180 * i / 30)))
                                for i in range(31)] + [(W, POCKET_TOP)]
    shape = top + arc(W - 10, H - 10, 10, 0, 90, 8) + arc(10, H - 10, 10, 90, 180, 8)  # 下面两角同背板的圆角
    fd.polygon([(x * SS, y * SS) for x, y in shape], fill=255)
    mf = mf.filter(ImageFilter.GaussianBlur(0.6))
    _kraft(front, mf, (210, 170, 118, 255), 91, (156, 116, 72, 255))
    # 口袋上沿的切口亮边
    front.d.line([(x * SS, (y + 1.5) * SS) for x, y in top], fill=(236, 210, 166, 255), width=int(2.4 * SS), joint="curve")
    # 标签
    lx0, ly0, lx1, ly1 = 64, 272, W - 64, 318
    front.rect(lx0, ly0, lx1, ly1, fill=(250, 245, 232, 255), outline=(170, 132, 88, 255), width=1, radius=4)
    label = "How to be more ambitious · Felix Rieseberg"
    f = fit(label, 600, 19, lx1 - lx0 - 28, 16)
    front.text(((lx0 + lx1) / 2, (ly0 + ly1) / 2), label, f, NAVY, anchor="mm")
    front.save(path_front)
    return label


TABS = [  # (名字, 标签头, 卡身, 底色, 字色)
    ("speed", "SPEED", "less time", NAVY, WHITE),
    ("altitude", "ALTITUDE", "the outcome", CORAL, WHITE),
    ("depth", "DEPTH", "expert methods", GREEN, WHITE),
    ("range", "RANGE", "borrow across fields", MUSTARD, NAVY),
]
TAB_W, TAB_HEAD, TAB_BODY = 260, 46, 130


def tab_card(path, i):
    name, head, body, col, txt = TABS[i]
    W, H = TAB_W, TAB_HEAD + TAB_BODY
    c = Canvas(W, H, bg=(0, 0, 0, 0))
    fh = font(800, 27)
    hw = tw(head, fh) + 34
    tx = 14 + i / 3 * (W - 28 - hw)  # 四张的标签头错开，叠在一起时都露得出来
    m = Image.new("L", c.im.size, 0)
    md = ImageDraw.Draw(m)
    md.rounded_rectangle([0, TAB_HEAD * SS, W * SS - 1, H * SS - 1], radius=8 * SS, fill=255)
    md.rounded_rectangle([tx * SS, 0, (tx + hw) * SS, (TAB_HEAD + 12) * SS], radius=10 * SS, fill=255)
    md.polygon([((tx - 12) * SS, (TAB_HEAD + 1) * SS), ((tx + 2) * SS, 6 * SS), ((tx + 2) * SS, (TAB_HEAD + 1) * SS)], fill=255)
    md.polygon([((tx + hw + 12) * SS, (TAB_HEAD + 1) * SS), ((tx + hw - 2) * SS, 6 * SS), ((tx + hw - 2) * SS, (TAB_HEAD + 1) * SS)], fill=255)
    m = m.filter(ImageFilter.GaussianBlur(0.6))
    layer = Image.new("RGBA", c.im.size, col)
    hl = tuple(min(255, v + 34) for v in col[:3]) + (255,)
    dk = tuple(max(0, v - 30) for v in col[:3]) + (255,)
    layer.paste(Image.new("RGBA", c.im.size, dk), (0, 0), outline_inside(m, int(1.5 * SS)))
    layer.putalpha(m)
    c.im.alpha_composite(layer)
    c.line(4, TAB_HEAD + 3, W - 4, TAB_HEAD + 3, hl, 1.2)  # 卡身上沿一道亮线
    grain(c, 700 + i, amp=16, color=(0, 0, 0))
    c.text((tx + hw / 2, TAB_HEAD / 2 + 4), head, fh, txt, anchor="mm")
    fb = fit(body, 700, 27, W - 40, 22)
    c.text((20, TAB_HEAD + TAB_BODY / 2), body, fb, txt, anchor="lm")
    c.save(path)
    return {"text": [head, body],
            "spots": {"tab_head": {"x": tx, "y": 0, "width": hw, "height": TAB_HEAD, "note": "凸出的标签头（不含两侧斜边）"},
                      "body_top": {"y": TAB_HEAD, "note": "卡身上沿"}}}


# ---------------------------------------------------------------- P09
def gear(c, cx, cy, r, rnd, fill=YELLOW, teeth=8):
    pts = []
    for k in range(teeth * 4):
        a = 2 * math.pi * k / (teeth * 4)
        rr = r if (k % 4) in (1, 2) else r * 0.76
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    poly(c, pts, fill)
    ink(c, pts, rnd, 3.4, closed=True, amp=0.5)
    hole = arc(cx, cy, r * 0.3, 0, 360, 24)
    poly(c, hole, CREAM)
    ink(c, hole, rnd, 3.0, closed=True, amp=0.4)


def routine(path):
    w, h = 260, 190
    c = Canvas(w, h, bg=CREAM)
    c.text((18, 16), "Every Monday", font(800, 24), NAVY)
    rnd = random.Random(31)
    gear(c, 224, 32, 22, rnd)
    c.line(18, 56, w - 18, 56, RULE, 2)
    items = ["Pull weekly numbers", "Update the tracker", "Send status email", "Archive old files"]
    for j, s in enumerate(items):
        y = 68 + j * 29
        c.rect(18, y, 36, y + 18, outline=INK, width=2, radius=3)
        ink(c, [(20, y + 9), (26, y + 16), (40, y - 4)], rnd, 3.4, GREEN, amp=0.4)
        c.text((46, y + 9), s, font(500, 16), INK, anchor="lm")
    c.save(path)
    return {"text": ["Every Monday"] + items, "spots": {}}


# ---------------------------------------------------------------- P11
def step_paragraph(path):
    w, h = 300, 200
    c = Canvas(w, h, bg=PAPER)
    f = font(500, 16)
    fi = font(700, 15)
    red = RED
    lh, y0 = 40, 38
    # 第 1 行：删掉 “very really”
    spans, _ = runs(c, 20, y0, [("The new plan is ", f, INK), ("very really", f, INK), (" ready", f, INK)])
    a, b = spans[1]
    c.line(a - 1, y0 + 10, b + 1, y0 + 9, red, 2.2)
    # 第 2 行：插入 “now”
    y = y0 + lh
    spans, _ = runs(c, 20, y, [("to share. We ", f, INK), ("think it will", f, INK)])
    cx = spans[1][0] - 2
    c.line(cx - 5, y + 20, cx, y + 13, red, 1.8)
    c.line(cx, y + 13, cx + 5, y + 20, red, 1.8)
    c.text((cx, y - 14), "really", fi, red, anchor="ma")
    # 第 3 行：改错字 alot → a lot
    y = y0 + 2 * lh
    spans, _ = runs(c, 20, y, [("help ", f, INK), ("alot", f, INK), (" the whole team.", f, INK)])
    a, b = spans[1]
    c.line(a - 1, y + 10, b + 1, y + 9, red, 2.2)
    c.text(((a + b) / 2, y - 14), "a lot", fi, red, anchor="ma")
    # 第 4 行
    y = y0 + 3 * lh
    spans, _ = runs(c, 20, y, [("Let us know ", f, INK), ("what you think.", f, INK)])
    c.line(w - 18, y0 - 4, w - 18, y0 + 3 * lh + 22, (240, 170, 160, 255), 1.5)  # 页边的修订竖线
    c.save(path)
    return {"text": ["The new plan is very really ready", "to share. We think it will", "help alot the whole team.", "Let us know what you think.",
                     "红色修订：删 very really、插入 really、alot 改 a lot"], "spots": {}}


def step_letter(path):
    w, h = 300, 200
    c = Canvas(w, h, bg=CREAM)
    c.rect(20, 14, 64, 18, fill=NAVY)
    c.text((22, 30), "Dear …,", font(600, 22), INK)
    rnd = random.Random(41)
    for j in range(4):
        y = 76 + j * 20
        c.rect(22, y, 22 + rnd.uniform(0.7, 0.95) * (w - 44) if j < 3 else 22 + 0.48 * (w - 44), y + 7, fill=(208, 212, 219, 255), radius=3)
    c.text((160, 154), "Best regards,", font(500, 15), GREY)
    c.line(160, 186, w - 22, 186, (150, 156, 168, 255), 1.5)
    c.save(path)
    return {"text": ["Dear …,", "Best regards,"], "spots": {"signature": {"x": 160, "y": 166, "width": w - 22 - 160, "height": 20,
                                                                           "note": "签名线（空着）"}}}


def step_code(path):
    w, h = 300, 200
    c = Canvas(w, h, bg=DARK)
    c.rect(0, 0, w, 30, fill=(31, 38, 51, 255))
    c.rect(10, 6, 96, 30, fill=DARK, radius=4)
    c.text((22, 18), "total.py", font(500, 14), (156, 163, 175, 255), anchor="lm")
    KW, FN, NUM, TXT, LN = CORAL, (147, 180, 230, 255), (230, 190, 100, 255), (222, 226, 234, 255), (88, 98, 116, 255)
    lines = [
        [("def", KW), (" ", TXT), ("total", FN), ("(items):", TXT)],
        [("    sum = ", TXT), ("0", NUM)],
        [("    ", TXT), ("for", KW), (" item ", TXT), ("in", KW), (" items:", TXT)],
        [("        sum += item.price", TXT)],
        [("    ", TXT), ("return", KW), (" ", TXT), ("summ", TXT)],
    ]
    size, cell, x0, y0, lh = 15, 9.3, 46, 44, 27
    c.rect(0, y0 + 4 * lh - 5, w, y0 + 4 * lh + 21, fill=(58, 30, 36, 255))
    squig = None
    for j, segs in enumerate(lines):
        y = y0 + j * lh
        mono(c, 12, y, f"{12 + j:>2}", size, LN, cell=cell)
        col = 0
        for s, fill in segs:
            mono(c, x0 + col * cell, y, s, size, fill, cell=cell)
            if s == "summ":
                squig = (x0 + col * cell, x0 + (col + len(s)) * cell, y + 20)
            col += len(s)
    a, b, yy = squig
    pts = [(a + i * 2, yy + (2.2 if i % 2 else -0.6)) for i in range(int((b - a) / 2) + 1)]
    c.d.line([(x * SS, y * SS) for x, y in pts], fill=(240, 82, 70, 255), width=int(1.8 * SS), joint="curve")
    c.save(path)
    return {"text": ["total.py", "12 def total(items):", "13     sum = 0", "14     for item in items:", "15         sum += item.price",
                     "16     return summ（summ 下红色波浪线）"],
            "spots": {"squiggle": {"x": a, "y": yy - 22, "width": b - a, "height": 28, "note": "带红色波浪线的 summ（要圈可以圈这里）"}}}


# ---------------------------------------------------------------- P12
def crash_dialog(path):
    w, h = 360, 200
    c = Canvas(w, h, bg=DEEP)
    sh = Image.new("RGBA", c.im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([20 * SS, 22 * SS, 344 * SS, 190 * SS], radius=12 * SS, fill=(0, 0, 0, 120))
    c.im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6 * SS)))
    c.rect(16, 16, 344, 184, fill=(248, 249, 251, 255), radius=12)
    tri = [(56, 36), (80, 78), (32, 78)]
    poly(c, tri, (232, 168, 56, 255))
    c.d.line([(x * SS, y * SS) for x, y in tri + [tri[0]]], fill=(232, 168, 56, 255), width=int(5 * SS), joint="curve")
    c.text((56, 64), "!", font(800, 26), WHITE, anchor="mm")
    c.text((96, 34), "The app quit", font(700, 23), INK)
    c.text((96, 64), "unexpectedly.", font(700, 23), INK)
    c.rect(118, 128, 226, 164, fill=WHITE, outline=(190, 196, 206, 255), width=2, radius=8)
    c.text((172, 146), "Report…", font(600, 16), INK, anchor="mm")
    c.rect(236, 128, 328, 164, fill=NAVY, radius=8)
    c.text((282, 146), "Reopen", font(600, 16), WHITE, anchor="mm")
    c.save(path)
    return {"text": ["The app quit unexpectedly.", "Report…", "Reopen"],
            "spots": {"report_button": {"x": 172, "y": 146, "note": "Report… 按钮中心"}, "reopen_button": {"x": 282, "y": 146, "note": "Reopen 按钮中心"}}}


def _report_sheet(seed, top=True):
    sw, sh = 230, 176
    c = Canvas(sw, sh, bg=(241, 239, 233, 255))
    c.text((16, 14), "CRASH REPORT", font(800, 14), RED, spacing=1.4)
    c.line(16, 38, sw - 16, 38, (214, 210, 200, 255), 1.5)
    lines = [("Thread 0 crashed", INK), ("  at render()", GREY), ("  at layout()", GREY), ("  at update()", GREY), ("  at main()", GREY)]
    for j, (s, col) in enumerate(lines):
        mono(c, 16, 48 + j * 23, s, 14, col, weight=600 if j == 0 else 500, cell=8.6)
    grain(c, seed, amp=12)
    return c.im


def crash_reports(path):
    w, h = 380, 270
    c = Canvas(w, h, bg=DARK)
    c.text((20, 16), "Crash reports", font(800, 26), WHITE)
    c.rect(20, 54, 64, 58, fill=CORAL)
    for (x, y, rot, seed) in ((18, 84, 8, 801), (72, 78, -5, 802), (130, 74, 2.5, 803)):
        sheet = _report_sheet(seed)
        # 每张纸自己的软投影
        a = sheet.split()[-1]
        pad = 14 * SS
        base = Image.new("RGBA", (sheet.width + 2 * pad, sheet.height + 2 * pad), (0, 0, 0, 0))
        shm = Image.new("L", base.size, 0)
        shm.paste(a.point(lambda v: v * 150 // 255), (pad + 3 * SS, pad + 5 * SS))
        shl = Image.new("RGBA", base.size, (0, 0, 0, 0))
        shl.putalpha(shm.filter(ImageFilter.GaussianBlur(5 * SS)))
        base.alpha_composite(shl)
        base.alpha_composite(sheet, (pad, pad))
        r = base.rotate(rot, resample=Image.BICUBIC, expand=True)
        layer = Image.new("RGBA", c.im.size, (0, 0, 0, 0))  # paste 能贴到边外（裁掉），alpha_composite 不收负坐标
        layer.paste(r, (int(x * SS - (r.width - base.width) / 2 - pad), int(y * SS - (r.height - base.height) / 2 - pad)))
        c.im.alpha_composite(layer)
    c.save(path)
    return {"text": ["Crash reports", "CRASH REPORT", "Thread 0 crashed", "at render()", "at layout()", "at update()", "at main()"],
            "spots": {"link_right": {"x": w, "y": 150, "note": "往右连线的出发点（卡的右边中部）"}}}


def version_commit(path):
    w, h = 440, 210
    c = Canvas(w, h, bg=CREAM)
    L = (20, 22, 186, 112)
    R = (254, 22, 420, 112)
    c.rect(*L, fill=NAVY, radius=10)
    c.text((L[0] + 16, L[1] + 14), "App version", font(600, 15), SOFT)
    c.text((L[0] + 16, L[1] + 40), "v2.4.1", font(800, 32), WHITE)
    c.rect(*R, fill=DARK, radius=10)
    c.text((R[0] + 16, R[1] + 14), "Git commit", font(600, 15), SOFT)
    mono(c, R[0] + 16, R[1] + 42, "3f9c2e1", 28, WHITE, weight=700, cell=17.4)
    y = (L[1] + L[3]) / 2
    c.line(L[2] + 6, y, R[0] - 6, y, INK, 3.5)
    for x in (L[2] + 6, R[0] - 6):
        c.d.ellipse([(x - 6) * SS, (y - 6) * SS, (x + 6) * SS, (y + 6) * SS], fill=CORAL)
    for j, (v, cm) in enumerate((("v2.4.0", "8d1e07b"), ("v2.3.9", "c47a9f0"))):
        yy = 132 + j * 26
        c.text((L[0] + 16, yy), v, font(600, 17), GREY)
        mono(c, R[0] + 16, yy, cm, 17, GREY, weight=600, cell=10.6)
        x = L[0] + 16 + tw(v, font(600, 17)) + 10
        while x < R[0] + 6:
            c.line(x, yy + 11, min(x + 6, R[0] + 6), yy + 11, LIGHT, 1.5)
            x += 11
    c.text((w - 18, h - 30), "Illustration", font(500, 14), LIGHT, anchor="ra")
    c.save(path)
    return {"text": ["App version", "v2.4.1", "Git commit", "3f9c2e1", "v2.4.0 … 8d1e07b", "v2.3.9 … c47a9f0", "Illustration"],
            "spots": {"link_left": {"x": 0, "y": 67, "note": "从崩溃报告连过来的落点（卡左边中部）"},
                      "link_right": {"x": w, "y": 67, "note": "往三种系统连线的出发点（卡右边中部）"}}}


OS = {
    "windows": ("Windows", "bar-right"),
    "macos": ("macOS", "dots-left"),
    "linux": ("Linux", "dark"),
}


def os_card(path, key):
    word, style = OS[key]
    w, h = 220, 150
    dark = style == "dark"
    c = Canvas(w, h, bg=DARK if dark else (250, 250, 252, 255))
    if style == "bar-right":
        c.rect(0, 0, w, 28, fill=DEEP)
        g = (220, 226, 236, 255)
        c.line(w - 86, 15, w - 74, 15, g, 2)
        c.rect(w - 56, 9, w - 44, 21, outline=g, width=2)
        c.line(w - 24, 9, w - 12, 21, g, 2)
        c.line(w - 24, 21, w - 12, 9, g, 2)
        wc, sc = NAVY, GREY
    elif style == "dots-left":
        c.rect(0, 0, w, 28, fill=(228, 230, 235, 255))
        c.line(0, 28, w, 28, (206, 210, 218, 255), 1)
        for k, col in enumerate(((214, 112, 96, 255), (222, 178, 80, 255), (110, 168, 104, 255))):
            x = 18 + k * 20
            c.d.ellipse([(x - 6) * SS, 8 * SS, (x + 6) * SS, 20 * SS], fill=col)
        wc, sc = INK, GREY
    else:
        c.rect(0, 0, w, 28, fill=(40, 48, 62, 255))
        g = (170, 178, 192, 255)
        c.line(w - 24, 9, w - 12, 21, g, 2)
        c.line(w - 24, 21, w - 12, 9, g, 2)
        c.rect(w / 2 - 30, 12, w / 2 + 30, 16, fill=(70, 80, 98, 255), radius=2)
        mono(c, 14, 40, "$ _", 15, (120, 200, 130, 255), weight=700, cell=9)
        wc, sc = WHITE, (160, 168, 184, 255)
    c.text((w / 2, 84), word, font(800, 34), wc, anchor="mm")
    c.text((w / 2, 124), "reproduce · check a fix", font(500, 14), sc, anchor="mm")
    c.save(path)
    return {"text": [word, "reproduce · check a fix"], "spots": {"link_left": {"x": 0, "y": h / 2, "note": "连线落点（卡左边中部）"}}}


def tag_felix(path):
    w, h = 220, 52
    c = Canvas(w, h, bg=CREAM)
    c.rect(0, 0, 10, h, fill=CORAL)
    f = fit("Felix’s account", 700, 22, w - 36, 22)
    c.text((24, h / 2 + 1), "Felix’s account", f, NAVY, anchor="lm")
    c.save(path)
    return {"text": ["Felix’s account"], "spots": {}}


# ---------------------------------------------------------------- P13
STEPS, STEP_W, STEP_H, STEP_X0, STEP_BASE = 5, 100, 60, 24, 352
DX, DY = 20, -16  # 台面往后上方的进深（斜投影；台阶朝右上走，竖面朝左，看不见）


def staircase(path):
    """纸上的墨线台阶：侧墙是一整块台阶形，每级台面下方那一条留空写字，再往下是排线。"""
    w, h = 560, 380
    c = Canvas(w, h, bg=PAPER)
    rnd = random.Random(51)
    xs = [STEP_X0 + k * STEP_W for k in range(STEPS + 1)]
    tops = [STEP_BASE - (k + 1) * STEP_H for k in range(STEPS)]
    xr = xs[-1]
    prof = [(xs[0], STEP_BASE)]
    for k in range(STEPS):
        prof += [(xs[k], tops[k]), (xs[k + 1], tops[k])]
    prof.append((xr, STEP_BASE))
    poly(c, prof, (246, 242, 232, 255))
    # 每级写字条以下的部分排斜线
    under = [(xs[1], STEP_BASE)]
    for k in range(1, STEPS):
        under += [(xs[k], tops[k - 1]), (xs[k + 1], tops[k - 1])]
    under.append((xr, STEP_BASE))
    side = [(xr, tops[-1]), (xr + DX, tops[-1] + DY), (xr + DX, STEP_BASE + DY), (xr, STEP_BASE)]
    poly(c, side, (232, 227, 216, 255))
    mask = Image.new("L", c.im.size, 0)
    ImageDraw.Draw(mask).polygon([(x * SS, y * SS) for x, y in under], fill=255)
    ImageDraw.Draw(mask).polygon([(x * SS, y * SS) for x, y in side], fill=255)
    hatch = Image.new("RGBA", c.im.size, (0, 0, 0, 0))
    hd = ImageDraw.Draw(hatch)
    for x in range(-h, w + h, 13):
        ink(c, [(x, STEP_BASE + 4), (x + 150, STEP_BASE - 146), (x + 300, STEP_BASE - 296)], rnd, 1.6, (150, 144, 134, 255), amp=0.5, draw=hd)
    hatch.putalpha(ImageChops.multiply(hatch.split()[-1], mask))
    c.im.alpha_composite(hatch)
    spots = {}
    for k in range(STEPS):
        x0, x1, top = xs[k], xs[k + 1], tops[k]
        back_x = x1 + DX if k == STEPS - 1 else x1  # 台面后沿伸进下一级的侧墙后面就被挡住，只有最上一级露全
        tread = [(x0, top), (x1, top), (back_x, top + DY), (x0 + DX, top + DY)]
        poly(c, tread, YELLOW if k == STEPS - 1 else WHITE)
        ink(c, [(x0, top), (x0 + DX, top + DY), (back_x, top + DY)], rnd, 4)
        spots[f"step{k + 1}"] = {"x": x0 + 8, "y": top + 6, "width": STEP_W - 16, "height": STEP_H - 12,
                                 "note": f"第 {k + 1} 级（从左下往右上数）台面下方写字处：左上角、宽、高"}
    ink(c, prof[:-1], rnd, 4)
    ink(c, [(xr + DX, tops[-1] + DY), (xr + DX, STEP_BASE + DY), (xr, STEP_BASE)], rnd, 4)
    ink(c, [(xr, tops[-1]), (xr, STEP_BASE)], rnd, 4)
    ink(c, [(10, STEP_BASE), (xr + DX + 16, STEP_BASE)], rnd, 4)  # 地面
    c.save(path)
    return {"text": [], "spots": spots}


def moneybag(path):
    w, h = 200, 220
    c = Canvas(w, h, bg=(0, 0, 0, 0))
    rnd = random.Random(61)
    cx = w / 2
    body = (bez((cx - 22, 78), (cx - 110, 120), (cx - 96, 206), (cx, 206), 20)
            + bez((cx, 206), (cx + 96, 206), (cx + 110, 120), (cx + 22, 78), 20)[1:])
    poly(c, body, YELLOW)
    top = (bez((cx - 22, 78), (cx - 44, 50), (cx - 52, 30), (cx - 34, 22), 10)
           + [(cx - 18, 34), (cx, 18), (cx + 18, 34)]
           + bez((cx + 34, 22), (cx + 52, 30), (cx + 44, 50), (cx + 22, 78), 10))
    poly(c, top, YELLOW)
    ink(c, body, rnd, 4.2)
    ink(c, top, rnd, 4.2)
    ink(c, [(cx - 28, 74), (cx, 80), (cx + 28, 74)], rnd, 6, CORAL, amp=0.5)  # 扎口的绳
    ink(c, [(cx + 26, 76), (cx + 40, 96)], rnd, 4, CORAL, amp=0.4)
    ink(c, [(cx - 70, 150), (cx - 62, 186)], rnd, 2.6, (255, 240, 200, 255), amp=0.4)  # 高光
    f = ImageFont.truetype(str(m12.FONTS / "PermanentMarker-Regular.ttf"), int(84 * SS))
    c.d.text((cx * SS, 150 * SS), "$", font=f, fill=INKC, anchor="mm")
    c.save(path)
    return {"text": ["$"], "spots": {"center": {"x": cx, "y": 140, "note": "钱袋中心"}}}


# ---------------------------------------------------------------- 总装
JOBS = [  # (名字, 画法, 纸边, 种子, 性质, 段, 是否另出深投影)
    ("receipt", receipt, "own", None, "illustration", ["P06"], True),
    ("email", email, "scissor", 106, "illustration", ["P06"], True),
    ("breakthrough", breakthrough, "torn", 107, "illustration", ["P06"], True),
    ("ambition", ambition, "torn", 108, "illustration", ["P07"], True),
    ("complex-jobs", complex_jobs, "torn", 109, "illustration", ["P07"], True),
    ("searchbox", searchbox, "scissor", 110, "illustration", ["P07"], True),
    ("typing-aid", typing_aid, "scissor", 111, "illustration", ["P07"], True),
    ("routine", routine, "torn", 112, "illustration", ["P09"], True),
    ("step-paragraph", step_paragraph, "torn", 113, "illustration", ["P11"], True),
    ("step-letter", step_letter, "torn", 114, "illustration", ["P11"], True),
    ("step-code", step_code, "torn", 115, "illustration", ["P11"], True),
    ("crash-dialog", crash_dialog, "scissor", 116, "illustration", ["P12"], True),
    ("crash-reports", crash_reports, "torn", 117, "illustration", ["P12"], True),
    ("version-commit", version_commit, "torn", 118, "illustration", ["P12"], True),
    ("os-windows", lambda p: os_card(p, "windows"), "scissor", 119, "illustration", ["P12"], True),
    ("os-macos", lambda p: os_card(p, "macos"), "scissor", 120, "illustration", ["P12"], True),
    ("os-linux", lambda p: os_card(p, "linux"), "scissor", 121, "illustration", ["P12"], True),
    ("tag-felix-account", tag_felix, "scissor", 122, "illustration", ["P12"], False),
    ("staircase", staircase, "torn", 123, "illustration", ["P13"], True),
    ("moneybag", moneybag, "diecut", 124, "illustration", ["P13"], False),
] + [(f"tab-{t[0]}", (lambda i: lambda p: tab_card(p, i))(i), "own", None, "illustration",
      {"speed": ["P08", "P09"], "altitude": ["P08", "P10"], "depth": ["P08", "P15"], "range": ["P08", "P29"]}[t[0]], True)
     for i, t in enumerate(TABS)]


def disp(v: float) -> float:
    return round(v / K, 1)


def place(spots: dict, win: dict) -> dict:
    """平面原图上的点（显示像素）→ 成图左上角起、按显示宽度换算的画布像素。"""
    ox, oy = win["x"] / K, win["y"] / K
    out = {}
    for k, s in spots.items():
        s = dict(s)
        if "x" in s:
            s["x"] = round(s["x"] + ox, 1)
        if "y" in s:
            s["y"] = round(s["y"] + oy, 1)
        if "lines_y" in s:
            s["lines_y"] = [round(v + oy, 1) for v in s["lines_y"]]
        for key in ("width", "height"):
            if key in s:
                s[key] = round(s[key], 1)
        out[k] = s
    return out


def entry(name, res, nature, segments, text, spots):
    win = res["window"]
    return {"file": f"{name}.png", "size": res["size"], "window": win, "display_width": disp(res["size"][0]),
            "nature": nature, "segments": segments, "text": text, "spots": place(spots, win)}


def shadow_entry(name, card_entry, sres):
    return {"file": f"{name}-shadow.png", "size": sres["size"], "display_width": round(card_entry["display_width"] + 2 * DEEP_PAD / K0, 1),
            "under": card_entry["file"], "offset": [round(DEEP_OFF[0] - DEEP_PAD / K0, 1), round(DEEP_OFF[1] - DEEP_PAD / K0, 1)],
            "note": "垫在卡下面（z 比卡低），左上角放在卡图左上角 + offset（显示像素）"}


def contact(files: list[tuple[str, Path]], out: Path):
    ims = []
    for name, p in files:
        im = Image.open(p).convert("RGBA")
        ims.append((name, im.resize((round(im.width / K), round(im.height / K)), Image.LANCZOS)))
    maxw, gap = 2200, 26
    rows, row, x = [], [], gap
    for name, im in ims:
        if row and x + im.width > maxw:
            rows.append(row)
            row, x = [], gap
        row.append((name, im))
        x += im.width + gap
    rows.append(row)
    H = gap + sum(max(im.height for _, im in r) + 34 + gap for r in rows)
    sheet = Image.new("RGBA", (maxw, H), (238, 232, 218, 255))
    d = ImageDraw.Draw(sheet)
    y = gap
    for r in rows:
        rh = max(im.height for _, im in r)
        x = gap
        for name, im in r:
            sheet.alpha_composite(im, (x, y + rh - im.height))
            d.text((x + 4, y + rh + 8), name, font=ImageFont.truetype(str(m12.FONTS / "Inter-600.ttf"), 15), fill=(80, 80, 88, 255))
            x += im.width + gap
        y += rh + 34 + gap
    sheet.convert("RGB").save(out)


def main():
    only = set(sys.argv[1:])
    WORK.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    info = []
    shown = []
    for name, fn, edge, seed, nature, segs, want_shadow in JOBS:
        if only and name not in only:
            continue
        flat = WORK / f"{name}-flat.png"
        out = OUT / f"{name}.png"
        meta = fn(flat)
        if edge == "own":
            res = own_shadow(flat, out)
        elif edge == "diecut":
            hgt = Image.open(flat).height
            res = parts_make("edge", "--style", "diecut", "--in", str(flat), "--height", repr(hgt / S), "--seed", str(seed), *m12.scale_args(K, K0), "--out", str(out))
            fw = Image.open(flat).width
            res["window"] = {"x": 2 * round(18 * S), "y": 2 * round(18 * S), "width": fw, "height": hgt}
        else:
            res = parts_make("edge", "--style", edge, "--in", str(flat), "--seed", str(seed), *m12.scale_args(K, K0), "--out", str(out))
        e = entry(name, res, nature, segs, meta["text"], meta["spots"])
        e["edge"] = {"own": "自带外形 + 投影（无贴纸边）", "torn": "parts make edge --style torn", "scissor": "parts make edge --style scissor",
                     "diecut": "parts make edge --style diecut"}[edge] + (f"，seed {seed}" if seed else "")
        info.append(e)
        shown.append((name, out))
        if want_shadow:
            sres = deep_shadow(out, OUT / f"{name}-shadow.png")
            info.append(shadow_entry(name, e, sres))

    if not only or "folder" in only:
        fb, ff = WORK / "folder-back-flat.png", WORK / "folder-front-flat.png"
        label = folder(fb, ff)
        rb = own_shadow(fb, OUT / "folder-back.png")
        # 前口袋不另加投影（背板的投影已经包住同一外形），只补同样的留白，两张同尺寸、同原点
        pad = rb["window"]["x"]
        f_im = Image.open(ff).convert("RGBA")
        canvas = Image.new("RGBA", tuple(rb["size"]), (0, 0, 0, 0))
        canvas.alpha_composite(f_im, (pad, pad))
        canvas.save(OUT / "folder-front.png")
        win = rb["window"]
        pocket = {"pocket": {"x": 0, "y": POCKET_TOP, "width": FOLDER_W, "height": FOLDER_H - POCKET_TOP,
                             "note": "前口袋：上沿 y，左右 x 与宽；卡片顶边不高于这条线、底边不低于口袋下沿就整张藏在口袋里"},
                  "notch": {"x": FOLDER_W / 2, "y": POCKET_TOP, "r": NOTCH_R, "depth": 30, "note": "口袋上沿中间的半月形凹口（中心与半径）"},
                  "label": {"x": 64, "y": 272, "width": FOLDER_W - 128, "height": 46, "note": "口袋上印字的标签"}}
        eb = entry("folder-back", rb, "illustration", ["P08"], [], {"tab": {"x": 44, "y": 10, "width": 182, "height": 42, "note": "背板左上的空白页签"}})
        eb["edge"] = "自带外形 + 投影（无贴纸边）"
        eb["stack"] = "folder-back（最下）→ 四张索引分隔卡 → folder-front（最上），两张同尺寸、同原点（相对位置 0,0），显示宽度相同"
        ef = entry("folder-front", {"size": rb["size"], "window": win}, "illustration", ["P08"], [label], pocket)
        ef["edge"] = "自带外形，不另加投影（背板的投影包住同一外形）"
        ef["source"] = "文章名与作者：How to be more ambitious: A tutorial for humans with models / Felix Rieseberg（审稿 P07）；文件夹本身是示意"
        info += [eb, ef]
        shown += [("folder-back + folder-front", None)]

    if not only or "stamp-suppose" in only:
        r = parts_make("stamp", "--text", "SUPPOSE…", "--ink", "coral", "--size", "50", "--rotate", "-5", "--seed", "4",
                       "--out", str(OUT / "stamp-suppose.png"))
        info.append({"file": "stamp-suppose.png", "size": r["size"], "window": None, "display_width": round(r["size"][0] / K0, 1),  # 印章像素数与 K 无关，仍按 K0 折算
                     "nature": "illustration", "segments": ["P09"], "text": ["SUPPOSE…"], "spots": {},
                     "edge": "parts make stamp --ink coral --size 50 --rotate -5 --seed 4（印章自带墨色缺口，无纸边）"})
        shown.append(("stamp-suppose", OUT / "stamp-suppose.png"))

    # 总览：文件夹拼成插了卡的样子，另放单张
    if not only:
        fb_im = Image.open(OUT / "folder-back.png").convert("RGBA")
        comp = Image.new("RGBA", fb_im.size, (0, 0, 0, 0))
        comp.alpha_composite(fb_im)
        pad = round(22 * S)
        for i, t in enumerate(TABS):
            tab = Image.open(OUT / f"tab-{t[0]}.png").convert("RGBA")
            x = round(i * 110 * K)  # 两张图的投影留白都是 pad，卡面落在口袋 0–590 之间
            y = pad + round((POCKET_TOP - 120) * K)
            comp.alpha_composite(tab, (x, y))
        comp.alpha_composite(Image.open(OUT / "folder-front.png").convert("RGBA"))
        comp_p = WORK / "folder-composite.png"
        comp.save(comp_p)
        files = [(n, p) for n, p in shown if p is not None]
        files.insert(0, ("preview: folder-back + tab-* + folder-front", comp_p))
        files.insert(1, ("folder-back", OUT / "folder-back.png"))
        files.insert(2, ("folder-front", OUT / "folder-front.png"))
        contact(files, OUT / "contact.png")
        meta = {"display": f"成图像素 ÷ {K} = 显示像素（display_width 已换算）；spots 的坐标从成图左上角量、按显示像素",
                "shadow": {"pad_px": DEEP_PAD, "blur_px": DEEP_BLUR, "alpha": DEEP_ALPHA, "offset_display": list(DEEP_OFF)},
                "files": info}
        (OUT / "info.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False) + "\n")
    for wmsg in WARN:
        print("警告：" + wmsg, file=sys.stderr)
    for p in sorted(OUT.glob("*.png")):
        print(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {OUT_REL}/{p.name}")


if __name__ == "__main__":
    main()
