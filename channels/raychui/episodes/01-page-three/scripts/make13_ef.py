"""第 07 步（#13 全片，区名 ef）：烤出 E、F 两章（P14–P22）的卡片、深色素材、翻面卡序列帧和小画。

    RAYCHUI_MEDIA_ROOT=… uv run --quiet --with pillow python -I scripts/make13_ef.py

输出到 $RAYCHUI_MEDIA_ROOT/episodes/01-page-three/assets/full/ef/，结束时打印 shasum 格式的清单行（路径相对
RAYCHUI_MEDIA_ROOT），由主制作者统一登记进期目录 media.sha256（本脚本不改它）。假设首页本身、LIFT 标签、热图、
访问录屏不在这里（另一个子任务）。

印刷字用 v11 素材里的 Inter（复用 make12_assets 的 Canvas、font、配色、deep_shadow、parts_make）。每张卡按显示
大小的 2 倍存图（K = 2.0，即 2 倍超采样的原画；原来 1.25 倍，成片改 1080P 后重出），再用部件库 `parts make edge` 加纸边与投影。屏上文字以《中英对照审稿》
E、F 两节为准；自编的示意内容不写具体数，烤上 Illustration / Hypothetical 小字。

P14
- analytics.png       深色分析面板打印件：Conversion rate 折线，轴名 purchases per 100 visitors，最近几周下跌（下跌段
                      珊瑚色），不写数值；角上 Hypothetical。撕边。假设（hypothetical）
- role-prompt.png     打印的提示词剪片：PROMPT 页签，“Act as a marketing expert with ten years of experience.” /
                      “Rewrite the home page.”（审稿 P14 画面与读法、英文正文）。剪边（scissor）。示意
- tracking-code.png   深色代码片 “Tracking code”：通用的购买追踪代码，track("purchase" 那一行缺右括号，红底、红波浪线、
                      红叉。撕边。示意
P15
- painkiller.png      一板止痛片（铝箔泡罩，墨线手绘、珊瑚色胶囊，一格已按破），无字。贴纸边（diecut）。示意
- lab-results.png     化验单打印件 TEST RESULTS：项目名和日期是灰条，结果写 “—”，第 3 行留给主制作者高亮；
                      右下 Illustration。撕边。示意
P16
- depth-board.png     软木板，题 “Felix’s depth questions”（审稿 P16 角标），2×2 四个空位放 dq 卡，右上角留 DEPTH 标签的
                      位置。贴纸边（diecut）。示意
- dq-1 … dq-4         四张翻面卡：背面牛皮纸大号数字 1–4，正面关键词 Extra step / Original material / Tools /
                      Outside evidence（审稿 P16 画面与读法）加一行问题短写（审稿 P16 英文正文四问）。撕边。
                      dq-N/f-000…f-013.png 沿上边翻面的序列帧（14 帧，30 fps，第 7 帧起是正面），
                      另出 dq-N-back.png、dq-N-front.png（与帧同画布）。示意
P17 / P26
- assignment.png      横线纸卡 THE ASSIGNMENT，第一行印原任务 “Rewrite the home page.”，下面 6 条空行留给主制作者写字。
                      撕边。示意
P18–P19
- reply.png           打印出来的一张纸 “Claude’s reply, as reported”：Before rewriting, look for the cause: 三问（审稿 P19
                      英文正文）和 Then look at what people actually said and did.（P20 口播）。无人名、无第一人称。
                      撕边。据转述（real-source，as reported）
- week.png            一周计划条 MON–FRI，headline v1–v5，前四个划掉；右下 Illustration。撕边。示意
P20–P21
- support-chat.png    客服对话打印件（无品牌，Customer / Support 气泡），最后一句是 P21 的客户原话；Illustration。撕边。示意
- support-chat-cut.png 同上，原话那一格被剪走（P21 小炸把原话拿走以后换上）。示意
- reviews.png         三条用户评论（星级、通用短评）；Illustration。撕边。示意
- quote.png           从客服对话剪下的原话纸条 “I still reconcile everything by hand.”，角上 Illustration（审稿 P21）。
                      剪边（scissor）。示意

另出 *-shadow.png（贴在首页或别的白卡上的那几张，做法同 make12 deep_shadow），info.json（每个文件的尺寸、内容窗、
建议显示宽、性质、段落、卡上文字、要叠画的点），contact.png（总览）。
"""

import hashlib
import json
import math
import os
import random
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # 导入 make12_assets 时不在期目录里留 __pycache__
sys.path.insert(0, str(Path(__file__).resolve().parent))
import make12_assets as m12  # noqa: E402
from make12_assets import (  # noqa: E402
    CORAL,
    GREY,
    INK,
    LIGHT,
    NAVY,
    PAPER,
    RED,
    ROWBAR,
    RULE,
    SS,
    WHITE,
    Canvas,
    deep_shadow,
    font,
    parts_make,
)
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont  # noqa: E402

K = m12.HD_K  # 存图倍数：平面原图按显示大小的 2 倍（1080P 成片；原来 1.25）
K0 = 1.25  # 旧倍数：撕边、纸边、留白、投影的像素数按它生成，再放大 HS = K / K0 倍，显示几何不变
HS = K / K0  # 高清放大倍数（S 在本文件里已是别的函数）
m12.SAVE_K = K
MEDIA = m12.MEDIA
OUT_REL = "episodes/01-page-three/assets/full/ef"
OUT = MEDIA / OUT_REL
WORK = Path(os.environ.get("TMPDIR", "/tmp")) / "yt13-ef"

DARK = (21, 27, 38, 255)  # #151B26 深色素材底
DARK2 = (27, 42, 74, 255)  # #1B2A4A 深色标题条
ON_DARK = (232, 236, 243, 255)
DIM = (132, 144, 166, 255)
GRID = (46, 56, 76, 255)
SKY = (150, 184, 240, 255)
CORAL_LT = (242, 138, 108, 255)  # 深底上的珊瑚
MINT = (150, 212, 168, 255)
RED_LT = (255, 104, 92, 255)
TORN_CREAM = (255, 253, 248, 255)  # 撕边工序的纸色（paperkit CREAM），翻面卡正面用它，纸边和卡面连成一片
KRAFT = (201, 163, 112, 255)
KRAFT_INK = (98, 66, 36, 255)
BUBBLE = (233, 236, 242, 255)
INKC = (28, 28, 28, 255)  # 墨线小画（同 make12 教鞭）
FOIL = (206, 211, 219, 255)
YELLOW = (240, 182, 52, 255)
BLUE_RULE = (176, 199, 230, 255)
MARGIN_RED = (230, 140, 128, 255)

INFO: list[dict] = []


# ---------------------------------------------------------------- 小工具
def tw(s: str, f) -> float:
    """字串在显示坐标里的宽。"""
    return f.getlength(s) / SS


def wrap(s: str, f, maxw: float) -> list[str]:
    lines, cur = [], ""
    for word in s.split():
        t = f"{cur} {word}".strip()
        if not cur or tw(t, f) <= maxw:
            cur = t
        else:
            lines.append(cur)
            cur = word
    lines.append(cur)
    return lines


def word_box(f, line: str, x: float, y: float, sub: str, pad: float = 4) -> list[float]:
    """一行字按 anchor la 画在 (x, y)，返回其中 sub 的外接框（显示坐标）。"""
    i = line.index(sub)
    x0 = x + tw(line[:i], f)
    l, t, r, b = f.getbbox(sub, anchor="la")
    return [x0 + l / SS - pad, y + t / SS - pad, x0 + r / SS + pad, y + b / SS + pad]


def S(pts):
    return [(x * SS, y * SS) for x, y in pts]


def rrect_pts(x0, y0, x1, y1, r, rnd, amp=0.8, step=5.0):
    """圆角矩形的轮廓点，沿法向加一点低频抖动（墨线手绘）。"""
    pts = []
    segs = [((x0 + r, y0), (x1 - r, y0)), None, ((x1, y0 + r), (x1, y1 - r)), None,
            ((x1 - r, y1), (x0 + r, y1)), None, ((x0, y1 - r), (x0, y0 + r)), None]
    arcs = [(x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)]
    for k in range(4):
        (ax, ay), (bx, by) = segs[2 * k]
        n = max(1, int(math.hypot(bx - ax, by - ay) / step))
        pts += [(ax + (bx - ax) * i / n, ay + (by - ay) * i / n) for i in range(n)]
        cx, cy, a0 = arcs[k]
        n = max(2, int(r * math.pi / 2 / step))
        pts += [(cx + r * math.cos(math.radians(a0 + 90 * i / n)), cy + r * math.sin(math.radians(a0 + 90 * i / n))) for i in range(n)]
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    p1, p2 = rnd.uniform(0, 6.3), rnd.uniform(0, 6.3)
    out, s = [], 0.0
    for i, (x, y) in enumerate(pts):
        if i:
            s += math.hypot(x - pts[i - 1][0], y - pts[i - 1][1])
        d = amp * math.sin(s / 21 + p1) + 0.5 * amp * math.sin(s / 8 + p2)
        L = math.hypot(x - mx, y - my) or 1
        out.append((x + d * (x - mx) / L, y + d * (y - my) / L))
    return out


def oval_pts(cx, cy, rx, ry, rnd, amp=0.7, n=64):
    p1, p2 = rnd.uniform(0, 6.3), rnd.uniform(0, 6.3)
    pts = []
    for k in range(n):
        t = 2 * math.pi * k / n
        d = amp * math.sin(3 * t + p1) + 0.5 * amp * math.sin(7 * t + p2)
        pts.append((cx + (rx + d) * math.cos(t), cy + (ry + d) * math.sin(t)))
    return pts


def ink(c: Canvas, pts, width=4.0, closed=True, color=INKC):
    """v11 那种黑墨线：圆头、圆角接头。"""
    p = S(pts + [pts[0]] if closed else pts)
    c.d.line(p, fill=color, width=max(1, int(width * SS)), joint="curve")
    r = width * SS / 2
    for x, y in (p[0], p[-1]):
        c.d.ellipse([x - r, y - r, x + r, y + r], fill=color)


def star(c: Canvas, cx, cy, r, fill):
    pts = []
    for k in range(10):
        a = -math.pi / 2 + k * math.pi / 5
        rr = r if k % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    c.d.polygon(S(pts), fill=fill)


def red_x(c: Canvas, cx, cy, r=11, fill=RED_LT):
    c.d.ellipse([(cx - r) * SS, (cy - r) * SS, (cx + r) * SS, (cy + r) * SS], fill=fill)
    k = r * 0.42
    c.line(cx - k, cy - k, cx + k, cy + k, WHITE, 2.6)
    c.line(cx - k, cy + k, cx + k, cy - k, WHITE, 2.6)


def label_illustration(c: Canvas, w, h, text="Illustration", fill=LIGHT, size=14):
    c.text((w - 16, h - 22), text, font(500, size), fill, anchor="ra")


# ---------------------------------------------------------------- P14
def draw_analytics(path: Path):
    w, h = 460, 280
    c = Canvas(w, h, bg=DARK)
    c.text((20, 16), "Conversion rate", font(700, 26), ON_DARK)
    c.text((20, 52), "purchases per 100 visitors", font(500, 15), DIM)
    c.text((w - 18, 20), "Hypothetical", font(500, 14), DIM, anchor="ra")
    x0, x1, y0, y1 = 22, w - 22, 96, 232
    for k in range(4):
        y = y0 + (y1 - y0) * k / 3
        c.line(x0, y, x1, y, GRID, 1)
    vals = [0.70, 0.74, 0.69, 0.75, 0.71, 0.76, 0.72, 0.74, 0.72, 0.55, 0.40, 0.27]
    drop = 8  # 从第 9 个点开始往下掉
    n = len(vals)
    pts = [(x0 + 14 + (x1 - x0 - 28) * i / (n - 1), y1 - (y1 - y0) * v) for i, v in enumerate(vals)]
    area = Image.new("RGBA", c.im.size, (0, 0, 0, 0))
    ImageDraw.Draw(area).polygon(S(pts + [(pts[-1][0], y1), (pts[0][0], y1)]), fill=(150, 184, 240, 34))
    c.im.alpha_composite(area)
    c.d.line(S(pts[: drop + 1]), fill=SKY, width=4 * SS, joint="curve")
    c.d.line(S(pts[drop:]), fill=CORAL_LT, width=5 * SS, joint="curve")
    for i, (x, y) in enumerate(pts):
        r = 5 if i > drop else 4
        c.d.ellipse([(x - r) * SS, (y - r) * SS, (x + r) * SS, (y + r) * SS], fill=CORAL_LT if i > drop else SKY, outline=DARK, width=2 * SS)
    c.line(x0, y1, x1, y1, DIM, 2)
    c.text((x0, y1 + 12), "12 weeks ago", font(500, 14), DIM)
    c.text((x1, y1 + 12), "This week", font(600, 14), ON_DARK, anchor="ra")
    c.save(path)
    seg = pts[drop:]
    xs, ys = [p[0] for p in seg], [p[1] for p in seg]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    r = max(math.hypot(x - cx, y - cy) for x, y in seg) + 14
    texts = ["Conversion rate", "purchases per 100 visitors", "Hypothetical", "12 weeks ago", "This week"]
    return texts, {"drop": {"center": [cx, cy], "r": r, "note": "下跌那一段（最后 4 个点，珊瑚色）的圆心和半径，主制作者在这里圈"}}


def draw_role(path: Path):
    w, h = 480, 160
    c = Canvas(w, h, bg=PAPER)
    ft = font(800, 14)
    tab_w = tw("PROMPT", ft) + 1.5 * 6 + 24
    c.rect(20, 16, 20 + tab_w, 42, fill=NAVY, radius=5)
    c.text((32, 29), "PROMPT", ft, WHITE, anchor="lm", spacing=1.5)
    f1 = font(700, 23)
    y = 54
    lines = wrap("Act as a marketing expert with ten years of experience.", f1, w - 44)
    for ln in lines:
        c.text((22, y), ln, f1, INK)
        y += 30
    y += 8
    c.text((22, y), "Rewrite the home page.", f1, CORAL)
    c.save(path)
    return ["PROMPT", *lines, "Rewrite the home page."], {}


def draw_tracking(path: Path):
    w, h = 340, 200
    c = Canvas(w, h, bg=DARK)
    c.rect(0, 0, w, 42, fill=DARK2)
    c.text((16, 21), "Tracking code", font(700, 22), ON_DARK, anchor="lm")
    fc, fn = font(500, 17), font(500, 14)
    y0, lh, gx, cx0, ind = 56, 33, 24, 40, 20
    rows = [
        (0, [("function ", CORAL_LT), ("onPaid", SKY), ("(order) {", ON_DARK)]),
        (1, [("save", SKY), ("(order);", ON_DARK)]),
        (1, [("track", SKY), ("(", ON_DARK), ('"purchase"', MINT)]),
        (0, [("}", ON_DARK)]),
    ]
    broken = 2
    ry0 = y0 + broken * lh - 7
    c.rect(0, ry0, w, ry0 + lh, fill=(74, 30, 36, 255))
    c.rect(0, ry0, 4, ry0 + lh, fill=RED_LT)
    spots = {}
    for i, (lvl, toks) in enumerate(rows):
        y = y0 + i * lh
        c.text((gx, y + 2), str(i + 1), fn, RED_LT if i == broken else DIM, anchor="ra")
        x = cx0 + lvl * ind
        xs = x
        for s, col in toks:
            c.text((x, y), s, fc, col)
            x += tw(s, fc)
        if i == broken:  # 红波浪线：缺了右括号
            pts, k, yy = [], 0, y + 25
            xx = xs
            while xx <= x + 10:
                pts.append((xx, yy + (2.2 if k % 2 else -2.2)))
                xx += 4
                k += 1
            c.d.line(S(pts), fill=RED_LT, width=2 * SS, joint="curve")
            red_x(c, w - 28, y + 10, 12)
            spots["broken_line"] = {"rect": [0, ry0, w, ry0 + lh], "note": "断掉的那一行（缺右括号）整行的框"}
            spots["red_x"] = {"center": [w - 28, y + 10], "r": 12, "note": "红叉"}
    c.save(path)
    texts = ["Tracking code", "function onPaid(order) {", "save(order);", 'track("purchase"', "}"]
    return texts, spots


# ---------------------------------------------------------------- P15
def draw_painkiller(path: Path):
    """一板止痛片：铝箔泡罩，2×4 格胶囊（珊瑚色半截），右上一格已按破。墨线手绘，透明底，交给 diecut 加贴纸边。"""
    w, h = 240, 170
    c = Canvas(w, h, bg=(0, 0, 0, 0))
    rnd = random.Random(15)
    foil = rrect_pts(8, 10, 232, 160, 16, rnd, amp=0.9)
    c.d.polygon(S(foil), fill=FOIL)
    for xa, ya, xb, yb in ((22, 150, 70, 20), (34, 154, 80, 30), (150, 152, 196, 22)):  # 铝箔反光
        c.line(xa, ya, xb, yb, (236, 239, 244, 255), 5)
    c.line(120, 22, 120, 148, (176, 182, 192, 255), 1.5)  # 中间的压痕
    for row, cy in enumerate((51, 119)):
        for col, cx in enumerate((38, 92, 148, 202)):
            if (row, col) == (0, 3):  # 按破的一格
                hole = [(cx - 15, cy - 20), (cx - 4, cy - 25), (cx + 9, cy - 21), (cx + 17, cy - 9), (cx + 14, cy + 8),
                        (cx + 18, cy + 18), (cx + 4, cy + 24), (cx - 9, cy + 21), (cx - 18, cy + 10), (cx - 14, cy - 4)]
                c.d.polygon(S(hole), fill=(150, 156, 168, 255))
                ink(c, hole, 3)
                flap = [(cx + 14, cy + 8), (cx + 30, cy + 2), (cx + 26, cy + 20), (cx + 18, cy + 18)]
                c.d.polygon(S(flap), fill=(226, 230, 236, 255))
                ink(c, flap, 2.5)
                continue
            bub = oval_pts(cx, cy, 21, 27, rnd)
            c.d.polygon(S(bub), fill=(238, 241, 246, 255))
            top = rrect_pts(cx - 10, cy - 20, cx + 10, cy + 20, 10, rnd, amp=0.4, step=3)
            c.d.polygon(S(top), fill=CORAL)
            c.rect(cx - 10.5, cy, cx + 10.5, cy + 10, fill=TORN_CREAM)
            c.d.rounded_rectangle([(cx - 10.5) * SS, cy * SS, (cx + 10.5) * SS, (cy + 20.5) * SS], radius=10 * SS, fill=TORN_CREAM)
            ink(c, top, 2.5)
            ink(c, [(cx - 10, cy), (cx + 10, cy + 0.6)], 2.5, closed=False)
            c.line(cx - 4, cy - 14, cx - 4, cy - 6, (255, 220, 205, 255), 2.4)  # 胶囊高光
            ink(c, bub, 3)
            c.d.arc([(cx - 15) * SS, (cy - 21) * SS, (cx + 9) * SS, (cy + 9) * SS], 200, 250, fill=WHITE, width=3 * SS)
    ink(c, foil, 4)
    c.save(path)
    return [], {}


def draw_lab(path: Path):
    w, h = 320, 260
    c = m12.band_card(path, w, h, NAVY, "TEST RESULTS", 20, band_h=44)
    f14 = font(600, 14)
    c.text((18, 56), "Patient", f14, GREY)
    c.rect(80, 61, 168, 69, fill=ROWBAR, radius=4)
    c.text((188, 56), "Date", f14, GREY)
    c.rect(226, 61, 302, 69, fill=ROWBAR, radius=4)
    c.line(18, 86, w - 18, 86, RULE, 2)
    fh = font(700, 14)
    for x, s in ((18, "TEST"), (166, "RESULT"), (238, "RANGE")):
        c.text((x, 94), s, fh, LIGHT, spacing=1.0)
    c.line(18, 116, w - 18, 116, RULE, 1)
    fr = font(700, 17)
    names, ranges = (96, 122, 84, 110, 92), (54, 42, 60, 48, 56)
    spots = {}
    for i in range(5):
        y = 124 + i * 24
        c.rect(18, y + 6, 18 + names[i], y + 14, fill=ROWBAR, radius=4)
        c.text((176, y + 10), "—", fr, INK, anchor="lm")
        c.rect(238, y + 6, 238 + ranges[i], y + 14, fill=ROWBAR, radius=4)
        if i == 2:
            spots["highlight_row"] = {"rect": [12, y - 2, w - 12, y + 22], "note": "留给主制作者高亮的一行（第 3 行）"}
    label_illustration(c, w, h)
    c.save(path)
    return ["TEST RESULTS", "Patient", "Date", "TEST", "RESULT", "RANGE", "— ×5", "Illustration"], spots


# ---------------------------------------------------------------- P16 软木板与翻面卡
BOARD_W, BOARD_H, FRAME = 620, 464, 16
SLOT_W, SLOT_H = 270, 180
SLOTS = [(32, 76), (318, 76), (32, 264), (318, 264)]  # 四个空位左上角（板子原图的显示坐标）
DEPTH_SPOT = [372, 18, 594, 70]


def draw_board(path: Path):
    c = Canvas(BOARD_W, BOARD_H, bg=(0, 0, 0, 0))
    rnd = random.Random(16)
    W, H = BOARD_W, BOARD_H
    c.rect(0, 0, W, H, fill=(150, 103, 62, 255), radius=12)
    for k in range(46):  # 木纹
        y = rnd.uniform(2, H - 2)
        pts = [(x, y + 1.6 * math.sin(x / rnd.uniform(30, 60) + k)) for x in range(4, W - 3, 8)]
        c.d.line(S(pts), fill=(128, 84, 48, 150), width=SS)
    c.rect(FRAME, FRAME, W - FRAME, H - FRAME, fill=(198, 152, 102, 255))
    speck = Image.new("RGBA", c.im.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(speck)
    for _ in range(5200):  # 软木颗粒
        x, y = rnd.uniform(FRAME, W - FRAME), rnd.uniform(FRAME, H - FRAME)
        r = rnd.uniform(0.5, 1.7) * SS
        col = rnd.choice([(150, 106, 62, 200), (166, 120, 74, 180), (222, 182, 132, 190), (120, 82, 46, 150)])
        sd.ellipse([x * SS - r, y * SS - r, x * SS + r, y * SS + r], fill=col)
    c.im.alpha_composite(speck)
    inner = Image.new("RGBA", c.im.size, (0, 0, 0, 0))  # 框在软木上的内阴影
    ImageDraw.Draw(inner).rectangle([FRAME * SS, FRAME * SS, (W - FRAME) * SS, (H - FRAME) * SS], outline=(70, 44, 22, 120), width=5 * SS)
    c.im.alpha_composite(inner.filter(ImageFilter.GaussianBlur(3 * SS)))
    c.rect(FRAME, FRAME, W - FRAME, H - FRAME, outline=(96, 62, 34, 255), width=2)
    c.rect(1, 1, W - 1, H - 1, outline=(78, 50, 28, 255), width=2, radius=12)
    ft = font(700, 22)
    title = "Felix’s depth questions"
    lw = tw(title, ft) + 30
    lab = Image.new("RGBA", c.im.size, (0, 0, 0, 0))
    ImageDraw.Draw(lab).rectangle([33 * SS, 28 * SS, (33 + lw) * SS, 68 * SS], fill=(40, 26, 12, 110))
    c.im.alpha_composite(lab.filter(ImageFilter.GaussianBlur(3 * SS)))
    c.rect(30, 24, 30 + lw, 64, fill=TORN_CREAM)
    c.text((45, 44), title, ft, NAVY, anchor="lm")
    c.save(path)
    spots = {f"slot_{i + 1}": {"rect": [x, y, x + SLOT_W, y + SLOT_H], "note": f"dq-{i + 1} 的空位（卡的纸面居中放进去）"} for i, (x, y) in enumerate(SLOTS)}
    spots["depth_label"] = {"rect": DEPTH_SPOT, "note": "右上角留给 DEPTH 标签（P15-depth 章）的位置"}
    return [title], spots


DQ_W, DQ_H = 236, 144  # 翻面卡印刷区（显示坐标）；加上撕边的纸边，整张纸约 265×173
DQ = [
    ("1", ["Extra step"], "What would an expert do here that I haven’t asked for?"),
    ("2", ["Original", "material"], "What original material would they want to see?"),
    ("3", ["Tools"], "Which methods and tools would they use?"),
    ("4", ["Outside", "evidence"], "What evidence outside this conversation would show the work was good?"),
]
DQ_FRAMES, DQ_FPS = 14, 30
DQ_MARGIN = round(24 * HS)  # 帧画布比撕边图四周各多 24 像素（K0 时；翻到中间时下沿变宽、投影拉长）


def draw_dq_front(path: Path, n: str, key: list[str], q: str):
    c = Canvas(DQ_W, DQ_H, bg=TORN_CREAM)
    fk, fq = font(800, 27), font(500, 14)
    for i, ln in enumerate(key):
        c.text((8, 2 + i * 31), ln, fk, NAVY)
    bx, by = DQ_W - 18, 18
    c.d.ellipse([(bx - 14) * SS, (by - 14) * SS, (bx + 14) * SS, (by + 14) * SS], fill=CORAL)
    c.text((bx, by + 0.5), n, font(800, 17), WHITE, anchor="mm")
    lines = wrap(q, fq, DQ_W - 12)
    y = DQ_H - 4 - 18 * len(lines)
    c.line(8, y - 8, 64, y - 8, CORAL, 2)
    for ln in lines:
        c.text((8, y), ln, fq, (70, 78, 92, 255))
        y += 18
    c.save(path)
    return lines


def paper_layer(im: Image.Image) -> Image.Image:
    """撕边图里只取纸面（去掉工序自带的投影）：投影最深 70，纸面 255，中间按比例收边。"""
    a = im.split()[-1].point(lambda v: max(0, min(255, round((v - 75) * 255 / 180))))
    out = im.copy()
    out.putalpha(a)
    return out


def torn_shadow(alpha: Image.Image, dx=5.0, dy=6.0, blur=4.0, strength=70) -> Image.Image:
    """同撕边工序（paperkit torn_photo）的投影：纸面外形 × 70/255，模糊 4，往右下偏 (5, 6)（K0 时的像素数，这里乘 HS）。"""
    dx, dy, blur = dx * HS, dy * HS, blur * HS
    a = alpha.point(lambda v: round(v * strength / 255))
    a = ImageChops.offset(a, round(dx), round(dy)).filter(ImageFilter.GaussianBlur(blur))
    sh = Image.new("RGBA", alpha.size, (40, 30, 20, 0))
    sh.putalpha(a)
    return sh


def kraft_back(paper: Image.Image, n: str, seed: int) -> Image.Image:
    """牛皮纸背面：外形同正面的纸，纤维纹理，大号数字居中。"""
    w, h = paper.size
    rnd = random.Random(seed)
    big = Image.new("RGBA", (w * SS, h * SS), KRAFT)
    d = ImageDraw.Draw(big)
    for _ in range(int(w * h / (90 * HS * HS))):  # 纤维的数量、长短、粗细按 K0 时的样子随 HS 放大
        x, y = rnd.uniform(0, w) * SS, rnd.uniform(0, h) * SS
        a, L = rnd.uniform(0, math.pi), rnd.uniform(3, 9) * SS * HS
        col = rnd.choice([(178, 140, 92, 120), (218, 184, 136, 120), (160, 122, 78, 90)])
        d.line([x, y, x + L * math.cos(a), y + L * math.sin(a)], fill=col, width=round(SS * HS))
    bb = paper.split()[-1].point(lambda v: 255 if v >= 128 else 0).getbbox()
    cx, cy = (bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2
    ins = 12 * K
    d.rectangle([(bb[0] + ins) * SS, (bb[1] + ins) * SS, (bb[2] - ins) * SS, (bb[3] - ins) * SS], outline=(170, 132, 86, 255), width=int(2 * SS))
    f = ImageFont.truetype(str(m12.FONTS / "Inter-800.ttf"), int(96 * K * SS))
    d.text((cx * SS, cy * SS), n, font=f, fill=KRAFT_INK, anchor="mm")
    back = big.resize((w, h), Image.LANCZOS)
    back.putalpha(paper.split()[-1])
    return back


def solve_perspective(dst, src):
    """PIL PERSPECTIVE 系数：输出坐标 dst 映射回输入坐标 src（各 4 点）。"""
    A, B = [], []
    for (x, y), (u, v) in zip(dst, src):
        A.append([x, y, 1, 0, 0, 0, -x * u, -y * u])
        B.append(u)
        A.append([0, 0, 0, x, y, 1, -x * v, -y * v])
        B.append(v)
    n = 8
    M = [row + [b] for row, b in zip(A, B)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(M[r][col]))
        M[col], M[piv] = M[piv], M[col]
        for r in range(n):
            if r != col:
                f = M[r][col] / M[col][col]
                M[r] = [a - f * b for a, b in zip(M[r], M[col])]
    return [M[i][n] / M[i][i] for i in range(n)]


def flip_frame(layer: Image.Image, theta: float, box) -> Image.Image:
    """把一面卡（画布大小、只有纸面）沿上边翻到角度 theta（0 平放，π/2 立起）：竖向压扁、下沿略变宽、变暗，投影拉长。"""
    W, H = layer.size
    x0, y0, x1, y1 = box
    s, sn = abs(math.cos(theta)), math.sin(theta)
    dx = 0.09 * sn * (x1 - x0) / 2
    yb = y0 + max(0.6, s * (y1 - y0))
    big = layer.convert("RGBa").resize((W * 2, H * 2), Image.LANCZOS)
    dst = [(x0 * 2, y0 * 2), (x1 * 2, y0 * 2), ((x1 + dx) * 2, yb * 2), ((x0 - dx) * 2, yb * 2)]
    src = [(x0 * 2, y0 * 2), (x1 * 2, y0 * 2), (x1 * 2, y1 * 2), (x0 * 2, y1 * 2)]
    card = big.transform(big.size, Image.Transform.PERSPECTIVE, solve_perspective(dst, src), Image.Resampling.BICUBIC)
    card = card.resize((W, H), Image.LANCZOS).convert("RGBA")
    r, g, b, a = card.split()
    k = 1 - 0.34 * sn
    r, g, b = (ch.point(lambda v: round(v * k)) for ch in (r, g, b))
    card = Image.merge("RGBA", (r, g, b, a))
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out.alpha_composite(torn_shadow(a, 5 + 7 * sn, 6 + 12 * sn, 4 + 4 * sn, round(70 * (1 - 0.25 * sn))))
    out.alpha_composite(card)
    return out


def make_dq(n: str, key: list[str], q: str, seed: int):
    flat = WORK / f"dq-{n}-front-flat.png"
    qlines = draw_dq_front(flat, n, key, q)
    raw_path = WORK / f"dq-{n}-front-torn.png"
    meta = parts_make("edge", "--style", "torn", "--in", str(flat), "--seed", str(seed), *m12.scale_args(K, K0), "--out", str(raw_path))
    raw = Image.open(raw_path).convert("RGBA")
    m = DQ_MARGIN
    W, H = raw.width + 2 * m, raw.height + 2 * m
    front_static = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    front_static.alpha_composite(raw, (m, m))
    front = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    front.alpha_composite(paper_layer(raw), (m, m))
    back = kraft_back(front, n, seed)
    back_static = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    back_static.alpha_composite(torn_shadow(back.split()[-1]))
    back_static.alpha_composite(back)
    box = front.split()[-1].point(lambda v: 255 if v >= 128 else 0).getbbox()  # 纸面外接框：上沿是铰链
    fdir = OUT / f"dq-{n}"
    fdir.mkdir(parents=True, exist_ok=True)
    for old in fdir.glob("f-*.png"):
        old.unlink()
    swap = None
    for i in range(DQ_FRAMES):
        t = i / (DQ_FRAMES - 1)
        theta = math.pi * (0.5 - 0.5 * math.cos(math.pi * t))
        if i == 0:
            im = back_static
        elif i == DQ_FRAMES - 1:
            im = front_static
        elif theta < math.pi / 2:
            im = flip_frame(back, theta, box)
        else:
            swap = i if swap is None else swap
            im = flip_frame(front, theta, box)
        im.save(fdir / f"f-{i:03d}.png")
    back_static.save(OUT / f"dq-{n}-back.png")
    front_static.save(OUT / f"dq-{n}-front.png")
    win = meta["window"]
    window = {"x": win["x"] + m, "y": win["y"] + m, "width": win["width"], "height": win["height"]}
    paper_disp = [box[0] / K, box[1] / K, box[2] / K, box[3] / K]
    common = {"size": [W, H], "window": window, "display_width": round(W / K, 1), "card_display": [DQ_W, DQ_H],
              "paper_display": [round(paper_disp[2] - paper_disp[0], 1), round(paper_disp[3] - paper_disp[1], 1)],
              "edge": "torn", "nature": "illustration", "segments": ["P16"]}
    front_text = [*key, n, *qlines]
    INFO.append({"file": f"dq-{n}/f-%03d.png", **common, "text": front_text + [f"（背面）{n}"],
                 "frames": DQ_FRAMES, "fps": DQ_FPS, "swap_frame": swap,
                 "first_frame": f"f-000 = 背面朝上平放（牛皮纸、大号 {n}），与 dq-{n}-back.png 逐像素相同",
                 "last_frame": f"f-{DQ_FRAMES - 1:03d} = 正面朝上平放，与 dq-{n}-front.png 逐像素相同",
                 "hinge": "沿纸的上沿翻（上沿不动，胶带贴在上沿正好当铰链）",
                 "spots": {"paper": {"rect": [round(v, 1) for v in paper_disp], "note": "纸面外接框（不含投影）"}}})
    INFO.append({"file": f"dq-{n}-back.png", **common, "text": [n], "spots": {}})
    INFO.append({"file": f"dq-{n}-front.png", **common, "text": front_text, "spots": {}})
    return paper_disp, (W, H)


# ---------------------------------------------------------------- P17 / P26
ASSIGN_LINES = 6


def draw_assignment(path: Path):
    w, h = 460, 340
    c = Canvas(w, h, bg=(253, 251, 243, 255))
    c.rect(0, 0, w, 48, fill=NAVY)
    c.text((20, 24), "THE ASSIGNMENT", font(800, 22), WHITE, anchor="lm", spacing=1.5)
    gap, base0, x_text = 38, 98, 58
    c.line(44, 48, 44, h, MARGIN_RED, 1.5)
    baselines = [base0 + gap * i for i in range(ASSIGN_LINES + 1)]
    for y in baselines:
        c.line(12, y + 4, w - 12, y + 4, BLUE_RULE, 1.2)
    f = font(700, 24)
    task = "Rewrite the home page."
    c.text((x_text, baselines[0]), task, f, INK, anchor="ls")
    l, t, r, b = f.getbbox(task, anchor="ls")
    spots = {
        "original_task": {"rect": [x_text + l / SS - 4, baselines[0] + t / SS - 4, x_text + r / SS + 4, baselines[0] + b / SS + 4], "note": "原任务那一行的外接框"},
        "blank_lines": {"point": [x_text, baselines[1] - gap + 8], "width": w - 16 - x_text, "line_gap": gap,
                        "baselines": baselines[1:], "count": ASSIGN_LINES,
                        "note": "第一条空行的左上角（写字区从这里起）、可写宽度、行距；baselines 是每条空行的字底线 y"},
    }
    c.save(path)
    return ["THE ASSIGNMENT", task], spots


# ---------------------------------------------------------------- P18–P19
def draw_reply(path: Path):
    w, h = 540, 400
    c = Canvas(w, h, bg=PAPER)
    c.rect(0, 0, w, 50, fill=NAVY)
    c.text((22, 25), "Claude’s reply, as reported", font(700, 22), WHITE, anchor="lm")
    fi, fb = font(700, 24), font(600, 23)
    c.text((22, 68), "Before rewriting, look for the cause:", fi, INK)
    items = [  # 手动断行，避免一个词单独落到第二行
        (["Did an ad campaign bring in", "a different audience?"], "audience"),
        (["Has the site slowed down?"], "slowed down"),
        (["Is the tracking code still counting", "purchases correctly?"], "tracking code"),
    ]
    y, tx, lh = 116, 62, 31
    spots, texts = {}, ["Claude’s reply, as reported", "Before rewriting, look for the cause:"]
    for k, (s, key) in enumerate(items):
        cy = y + 14
        c.d.ellipse([(36 - 14) * SS, (cy - 14) * SS, (36 + 14) * SS, (cy + 14) * SS], fill=CORAL)
        c.text((36, cy + 0.5), str(k + 1), font(800, 16), WHITE, anchor="mm")
        for ln in s:
            assert tw(ln, fb) <= w - tx - 18, ln
            c.text((tx, y), ln, fb, INK)
            if key in ln:
                spots[key.replace(" ", "_")] = {"rect": word_box(fb, ln, tx, y, key), "note": f"“{key}” 的外接框（主制作者第 {k + 1} 个圈）"}
            texts.append(ln)
            y += lh
        y += 14
    c.line(22, y + 2, w - 22, y + 2, RULE, 2)
    y += 16
    fc = font(600, 22)
    for ln in ("Then look at what people", "actually said and did."):
        c.text((22, y), ln, fc, NAVY)
        texts.append(ln)
        y += 30
    assert y <= h - 8, y
    c.save(path)
    return texts, spots


def draw_week(path: Path):
    w, h = 400, 150
    c = Canvas(w, h, bg=PAPER)
    days = ["MON", "TUE", "WED", "THU", "FRI"]
    cw = w / 5
    c.rect(0, 0, w, 34, fill=NAVY)
    for i, d in enumerate(days):
        x = i * cw
        c.text((x + cw / 2, 17), d, font(800, 15), WHITE, anchor="mm")
        if i:
            c.line(x, 34, x, 128, RULE, 1.5)
        c.text((x + cw / 2, 46), "headline", font(500, 14), GREY, anchor="ma")
        c.text((x + cw / 2, 68), f"v{i + 1}", font(800, 28), NAVY, anchor="ma")
        if i < 4:  # 前四版划掉
            c.line(x + 14, 104, x + cw - 14, 70, RED, 3)
    c.line(0, 128, w, 128, RULE, 1.5)
    c.text((w - 12, 132), "Illustration", font(500, 13), LIGHT, anchor="ra")
    c.save(path)
    return [*days, "headline v1 … headline v5（v1–v4 划掉）", "Illustration"], {
        "v5": {"rect": [4 * cw + 4, 40, w - 4, 124], "note": "唯一没划掉的 v5 一格（要圈可以圈这里）"}}


# ---------------------------------------------------------------- P20–P21
QUOTE_LINES = ["I still reconcile", "everything by hand."]


def draw_support(path: Path):
    w, h = 320, 230
    c = Canvas(w, h, bg=PAPER)
    c.rect(0, 0, w, 36, fill=DARK)
    c.text((14, 18), "SUPPORT CHAT", font(800, 15), ON_DARK, anchor="lm", spacing=1.2)
    c.text((w - 14, 18), "Illustration", font(500, 13), DIM, anchor="rm")
    fn, fm = font(600, 14), font(500, 15)
    msgs = [
        ("Customer", ["Does it connect to my bank?"]),
        ("Support", ["Yes. Which bank do you use?"]),
        ("Customer", QUOTE_LINES),
    ]
    y, spots = 44, {}
    for who, lines in msgs:
        left = who == "Customer"
        bw = max(tw(ln, fm) for ln in lines) + 22
        bh = 18 * len(lines) + 12
        if left:
            c.text((14, y), who, fn, GREY)
            bx0 = 12
        else:
            c.text((w - 14, y), who, fn, GREY, anchor="ra")
            bx0 = w - 12 - bw
        by0 = y + 18
        c.rect(bx0, by0, bx0 + bw, by0 + bh, fill=BUBBLE if left else NAVY, radius=12)
        for j, ln in enumerate(lines):
            c.text((bx0 + 11, by0 + 5 + j * 18), ln, fm, INK if left else WHITE)
        if lines is QUOTE_LINES:
            spots["quote_bubble"] = {"rect": [bx0, by0, bx0 + bw, by0 + bh], "note": "客户原话那一格（P21 从这里剪下 quote.png）"}
        y = by0 + bh + 6
    assert y <= h, y
    c.save(path)
    texts = ["SUPPORT CHAT", "Illustration", "Customer", "Does it connect to my bank?", "Support", "Yes. Which bank do you use?", *QUOTE_LINES]
    return texts, spots


def draw_reviews(path: Path):
    w, h = 320, 210
    c = Canvas(w, h, bg=PAPER)
    c.rect(0, 0, w, 36, fill=CORAL)
    c.text((14, 18), "CUSTOMER REVIEWS", font(800, 15), WHITE, anchor="lm", spacing=1.2)
    c.text((w - 14, 18), "Illustration", font(500, 13), (255, 232, 222, 255), anchor="rm")
    rows = [(5, "Clean and easy to set up."), (3, "Wish it synced with my bank."), (2, "Still matching invoices by hand.")]
    fm = font(500, 16)
    for i, (n, s) in enumerate(rows):
        y = 46 + i * 54
        for k in range(5):
            star(c, 22 + k * 19, y + 9, 8, YELLOW if k < n else (214, 218, 225, 255))
        c.text((14, y + 22), s, fm, INK)
        if i < 2:
            c.line(14, y + 50, w - 14, y + 50, RULE, 1)
    c.save(path)
    return ["CUSTOMER REVIEWS", "Illustration", *[f"{'★' * n}{'☆' * (5 - n)} {s}" for n, s in rows]], {}


def draw_quote(path: Path):
    w, h = 360, 130
    c = Canvas(w, h, bg=PAPER)
    c.text((18, 12), "Customer", font(600, 14), GREY)
    c.text((w - 16, 12), "Illustration", font(500, 13), LIGHT, anchor="ra")
    f = font(700, 25)
    bw = max(tw(ln, f) for ln in QUOTE_LINES) + 34
    x0, y0, y1 = 14, 36, 36 + 2 * 32 + 18
    c.rect(x0, y0, x0 + bw, y1, fill=BUBBLE, radius=16)
    for i, ln in enumerate(QUOTE_LINES):
        c.text((x0 + 17, y0 + 9 + i * 32), ln, f, INK)
    c.save(path)
    return ["Customer", *QUOTE_LINES, "Illustration"], {"bubble": {"rect": [x0, y0, x0 + bw, y1], "note": "原话气泡（贴到首页标题处时对准标题条）"}}


def cut_hole(card: Path, out: Path, rect_png, seed=9):
    """把客服对话里原话那一格剪走：剪刀口的窟窿，透出底下（带一点纸的投影）。"""
    im = Image.open(card).convert("RGBA")
    rnd = random.Random(seed)
    x0, y0, x1, y1 = rect_png
    pts = []
    for (ax, ay), (bx, by) in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        n = max(2, int(math.hypot(bx - ax, by - ay) / (26 * HS)))
        for i in range(n):
            pts.append((ax + (bx - ax) * i / n + rnd.uniform(-1.5, 1.5) * HS, ay + (by - ay) * i / n + rnd.uniform(-1.5, 1.5) * HS))
    mask = Image.new("L", im.size, 0)
    ImageDraw.Draw(mask).polygon(pts, fill=255)
    # 窟窿是透明的（透出底下的首页），只有左上两边落一道纸的投影
    paper = ImageChops.invert(mask)
    sh = ImageChops.darker(mask, ImageChops.offset(paper, round(3 * HS), round(4 * HS))).filter(ImageFilter.GaussianBlur(1.6 * HS))
    hole = Image.new("RGBA", im.size, (40, 30, 20, 0))
    hole.putalpha(sh.point(lambda v: round(v * 0.5)))
    Image.composite(hole, im, mask).save(out)


# ---------------------------------------------------------------- 出图
def to_display(spots: dict, ox: float, oy: float) -> dict:
    """平面原图的显示坐标 → 成图的显示坐标（成图像素 ÷ K）。"""
    out = {}
    for k, v in spots.items():
        v = dict(v)
        if "rect" in v:
            x0, y0, x1, y1 = v["rect"]
            v["rect"] = [round(x0 + ox, 1), round(y0 + oy, 1), round(x1 + ox, 1), round(y1 + oy, 1)]
        if "center" in v:
            v["center"] = [round(v["center"][0] + ox, 1), round(v["center"][1] + oy, 1)]
            v["r"] = round(v["r"], 1)
        if "point" in v:
            v["point"] = [round(v["point"][0] + ox, 1), round(v["point"][1] + oy, 1)]
            v["width"] = round(v["width"], 1)
        if "baselines" in v:
            v["baselines"] = [round(y + oy, 1) for y in v["baselines"]]
        out[k] = v
    return out


def card(name, fn, style, seed, nature, segments, shadow=False, notes=None):
    flat = WORK / f"{name}-flat.png"
    texts, spots = fn(flat)
    out = OUT / f"{name}.png"
    if style == "diecut":
        h = Image.open(flat).height
        meta = parts_make("edge", "--style", "diecut", "--in", str(flat), "--height", repr(h / HS), "--seed", str(seed), *m12.scale_args(K, K0), "--out", str(out))
        fw, fh = Image.open(flat).size
        pad = 2 * round(18 * HS)
        meta["window"] = {"x": pad, "y": pad, "width": fw, "height": fh}  # diecut：物件四周 18 留白 + 18 投影（K0 时的像素数）
        assert meta["size"] == [fw + 2 * pad, fh + 2 * pad], meta
    else:
        meta = parts_make("edge", "--style", style, "--in", str(flat), "--seed", str(seed), *m12.scale_args(K, K0), "--out", str(out))
    win = meta["window"]
    entry = {"file": f"{name}.png", "size": meta["size"], "window": win, "display_width": round(meta["size"][0] / K, 1),
             "card_display": [round(win["width"] / K), round(win["height"] / K)], "edge": style,
             "nature": nature, "segments": segments, "text": texts, "spots": to_display(spots, win["x"] / K, win["y"] / K)}
    if notes:
        entry["notes"] = notes
    INFO.append(entry)
    if shadow:
        add_shadow(name)
    return entry


def add_shadow(name):
    src = OUT / f"{name}.png"
    dst = OUT / f"{name}-shadow.png"
    deep_shadow(src, dst, shrink=HS)  # 深投影不要高清，仍按 K0 存
    im = Image.open(dst)
    INFO.append({"file": dst.name, "size": list(im.size), "window": None, "display_width": round(im.width / K0, 1),
                 "nature": "shadow", "segments": [], "text": [], "spots": {},
                 "notes": f"垫在 {name}.png 下面（z 低一层）：四周比卡图各大 {m12.SHADOW_PAD} 像素（显示 {m12.SHADOW_PAD / K0:g}），"
                          "与卡图同心放，再照开头做法往右下偏 (6, 10)"})


def disp(path: Path, k: float = 1.0) -> Image.Image:
    im = Image.open(path).convert("RGBA")
    return im.resize((round(im.width / K * k), round(im.height / K * k)), Image.LANCZOS)


def contact_sheet(placement: dict):
    """总览：所有静态图按显示大小排在奶油底上，下面标文件名；再拼一张“板子 + 四张卡”核对空位（1、2 正面，3、4 背面）；
    末行是 dq-1 的 14 帧（半尺寸）。"""
    fl = ImageFont.truetype(str(m12.FONTS / "Inter-600.ttf"), 15)
    items = [(disp(OUT / e["file"]), e["file"]) for e in INFO if e["nature"] != "shadow" and "%" not in e["file"]]
    board = disp(OUT / "depth-board.png")
    for n, side in (("1", "front"), ("2", "front"), ("3", "back"), ("4", "back")):
        x, y = placement[f"dq-{n}"]
        board.alpha_composite(disp(OUT / f"dq-{n}-{side}.png"), (round(x), round(y)))
    items.append((board, "check: depth-board + dq cards at dq_placement"))
    W, pad, x, y, rowh = 2200, 28, 28, 28, 0
    placed = []
    for im, name in items:
        if x + im.width > W - pad:
            x, y, rowh = pad, y + rowh + 40, 0
        placed.append((im, x, y, name))
        x += im.width + pad
        rowh = max(rowh, im.height)
    y += rowh + 70
    fims = [disp(f, 0.5) for f in sorted((OUT / "dq-1").glob("f-*.png"))]
    H = y + fims[0].height + 40
    sheet = Image.new("RGBA", (W, H), (246, 241, 230, 255))
    d = ImageDraw.Draw(sheet)
    for im, px, py, name in placed:
        sheet.alpha_composite(im, (px, py))
        d.text((px + 6, py + im.height + 4), name, font=fl, fill=(60, 60, 60, 255))
    d.text((pad, y - 28), f"dq-1/f-000 ... f-{len(fims) - 1:03d}  (half size, {DQ_FPS} fps)", font=fl, fill=(60, 60, 60, 255))
    for i, im in enumerate(fims):
        sheet.alpha_composite(im, (pad + i * (im.width - 6), y))
    sheet.convert("RGB").save(OUT / "contact.png")


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    card("analytics", draw_analytics, "torn", 41, "hypothetical", ["P14"], shadow=True)
    card("role-prompt", draw_role, "scissor", 42, "illustration", ["P14"], shadow=True,
         notes="提示词原文按审稿 P14 画面与读法（Act as a marketing expert with ten years of experience）和英文正文（rewrite the home page）")
    card("tracking-code", draw_tracking, "torn", 43, "illustration", ["P14"])
    card("painkiller", draw_painkiller, "diecut", 44, "illustration", ["P15"], notes="墨线小画，diecut 贴纸边，无字")
    card("lab-results", draw_lab, "torn", 45, "illustration", ["P15"], shadow=True)
    board = card("depth-board", draw_board, "diecut", 46, "illustration", ["P15", "P16"],
                 notes="软木板（实物），diecut 贴纸边。四个空位放 dq-1…dq-4（2×2，左上、右上、左下、右下），右上角留 DEPTH 标签")
    slots_png = {}
    for i, (n, key, q) in enumerate(DQ):
        paper, size = make_dq(n, key, q, 50 + i)
        sx, sy = board["spots"][f"slot_{i + 1}"]["rect"][:2]
        pcx, pcy = (paper[0] + paper[2]) / 2, (paper[1] + paper[3]) / 2
        slots_png[f"dq-{n}"] = [round(sx + SLOT_W / 2 - pcx, 1), round(sy + SLOT_H / 2 - pcy, 1)]
    board["dq_placement"] = {"note": "dq-N 的帧图（和 back/front 静态图）左上角放在板子成图里的这个位置（显示坐标），纸面正好居中进空位；两张图都按建议显示宽",
                             **slots_png}
    card("assignment", draw_assignment, "torn", 47, "illustration", ["P17", "P26"])
    card("reply", draw_reply, "torn", 48, "real-source", ["P18", "P19", "P20", "P31"],
         notes="据转述（as reported）：三问按审稿 P19 英文正文，末行按 P20 口播；不出现人名和第一人称，不是聊天截图界面。"
               "“Has the site slowed down?” 在 I 章 P31 回访")
    card("week", draw_week, "torn", 49, "illustration", ["P19"], shadow=True)
    sup = card("support-chat", draw_support, "torn", 60, "illustration", ["P20", "P21"], shadow=True)
    win = sup["window"]
    qr = sup["spots"]["quote_bubble"]["rect"]
    pad = 3 * HS
    rect_png = [qr[0] * K - pad, qr[1] * K - pad, qr[2] * K + pad, qr[3] * K + pad]
    cut_hole(OUT / "support-chat.png", OUT / "support-chat-cut.png", rect_png)
    INFO.append({**{k: sup[k] for k in ("size", "window", "display_width", "card_display", "edge", "nature")},
                 "file": "support-chat-cut.png", "segments": ["P21"], "text": sup["text"][:-2], "spots": {"hole": {"rect": [round(v / K, 1) for v in rect_png], "note": "被剪走的那一格"}},
                 "notes": "与 support-chat.png 同尺寸同位置；P21 小炸拿走原话的那一刻换上"})
    add_shadow("support-chat-cut")
    card("reviews", draw_reviews, "torn", 61, "illustration", ["P20"], shadow=True)
    card("quote", draw_quote, "scissor", 62, "illustration", ["P21"], shadow=True)
    doc = {"zone": "ef", "episode": "01-page-three", "issue": 13, "scale": K,
           "conventions": f"size/window 是成图像素；display_width 是整张成图的建议显示宽（画布像素，= 成图宽 ÷ {K:g}）；"
                          f"card_display 是卡面（window）的显示大小；spots 的坐标相对成图左上角、已按显示宽换算（成图像素 ÷ {K:g}）",
           "files": INFO}
    (OUT / "info.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n")
    contact_sheet(slots_png)
    for p in sorted(OUT.rglob("*")):
        if p.is_file():
            print(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {OUT_REL}/{p.relative_to(OUT).as_posix()}")


if __name__ == "__main__":
    main()
