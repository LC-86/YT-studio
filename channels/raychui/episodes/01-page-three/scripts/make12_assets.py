"""第 07 步（#12，开头部分 P01–P05）：烤出开头要用的本期素材。

    RAYCHUI_MEDIA_ROOT=… uv run --with pillow python -I scripts/make12_assets.py

输出到 $RAYCHUI_MEDIA_ROOT/episodes/01-page-three/assets/opening/，打印 shasum 格式的清单行（相对 RAYCHUI_MEDIA_ROOT），
抄进期目录 media.sha256。印出来的字用 v11 素材里的 Inter（SIL OFL），纸边和印章用部件库的贴图工序（parts make）。

- page3-sheet.png   第三页（假设的季度复盘第 3 页）：上季数字、柱形和表格，本季一栏空着，右侧留白；撕边与投影
- page3-q3.png      本季的柱形和数字（透明底，叠在 page3-sheet 的 window 上，用 wipe 写进去）
- records-orders.png / records-tickets.png   幻灯片背后的记录（两张打印件，只有标题可读，行是灰条）；撕边与投影
- calendar-q3.png   季度日历：JUL / AUG / SEP 三个月逐周格子，季末一格是 QUARTERLY MEETING；撕边与投影
- stamp-proposed.png  红色方章 PROPOSED（v11 七枚印章里没有这个词，本期新做）
- pointer.png       教鞭：小炸手上的道具（route.json 的 zig.source.items），和 v11 的笔同一画法，本期新做

全部数字为示意（假设的季度会议），页脚印 “Illustrative figures”。

第 2 版（按《成片检查记录》返工）加 --v2，只新增文件，输出到 assets/opening-v2/，第 1 版的图不动：

    RAYCHUI_MEDIA_ROOT=… uv run --with pillow python -I scripts/make12_assets.py --v2

- page3-sheet.png   同第 1 版，右上角页码换成藏青色 PAGE 3 页签
- card-ask.png      P02 要问 AI 的输入框（倒带图形、手写字和问号由布局叠上去）
- card-meeting.png  P04 会议邀请；card-decision-1/2/3.png  三张决定卡（FOR / AGAINST 两栏）
- card-backtest.png / card-parallel.png   P05 末两张卡（提前天数、误报率留空）
- calendar-q3.png   季度日历第 2 版（藏青标题条，季会一格实心）；calendar-q4.png  下一季日历（末段拼贴）
- past-q1.png / past-q2.png   往季复盘缩略图（末段拼贴，示意柱形）
卡片和日历按显示大小存图（SAVE_K 倍），都做撕边与投影。

第 3 版（按第二次复查）加 --v3，只新增文件，输出到 assets/opening-v3/，第 1、2 版的图不动：

    RAYCHUI_MEDIA_ROOT=… uv run --with pillow python -I scripts/make12_assets.py --v3

- card-decision-1/2/3.png   决定卡第 3 版：FOR 在上、AGAINST 在下，都靠左（三张叠着摊开时两个表头都露全）
- *-shadow.png              41–72 秒各张白卡下面垫的深投影（卡面模糊放大，比撕边图自带的投影深、散得开）

#13 全片第 6 版（主编对 v5 第 1 条：开场第一帧不要摆满）加 --v6，只新增文件，输出到 assets/opening-v6/：

    RAYCHUI_MEDIA_ROOT=… uv run --with pillow --with numpy python -I scripts/make12_assets.py --v6

- page3-sheet-base.png  第三页空模板（表头、空图表、表格行名；撕边同第 2 版）
- page3-last.png        上季的柱形和数字（透明底）；page3-tab.png  PAGE 3 页签（透明底，只有页签）
"""

import json
import os
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

MEDIA = Path(os.environ["RAYCHUI_MEDIA_ROOT"])
FONTS = MEDIA / "reference/v11/assets/fonts"
OUT_REL = "episodes/01-page-three/assets/opening"
OUT = MEDIA / OUT_REL
WORK = Path(os.environ.get("TMPDIR", "/tmp")) / "yt12-assets"
PARTS = Path(__file__).resolve().parents[3] / "parts" / "parts"

SS = 2  # 先按 2 倍画，再缩小，字边更干净
SAVE_K = 1.0  # 存图时再放大的倍数（第 2 版的卡片按显示大小存，仍是从 2 倍缩下来）
# 成片 1080P（镜头放大 1.5 倍）后，画面上放得大的图按 HD_K 倍存（SS = 2，所以 2.0 是不缩小的原画）。
# 显示几何不变：存图倍数从旧倍数 k0 升到 k 时，`parts make edge --scale k/k0`，撕口、纸边、留白、投影按 k0 时的样子放大。
HD_K = 2.0
PAPER = (253, 252, 248, 255)
NAVY = (27, 42, 74, 255)
INK = (40, 44, 52, 255)
GREY = (107, 114, 128, 255)
LIGHT = (156, 163, 175, 255)
RULE = (209, 213, 219, 255)
LAST = (168, 179, 199, 255)
THIS = (47, 74, 122, 255)
ROWBAR = (222, 225, 230, 255)


def font(weight: int, size: float) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONTS / f"Inter-{weight}.ttf"), int(round(size * SS)))


class Canvas:
    def __init__(self, w: int, h: int, bg=PAPER):
        self.w, self.h = w, h
        self.im = Image.new("RGBA", (w * SS, h * SS), bg)
        self.d = ImageDraw.Draw(self.im)

    def text(self, xy, s, f, fill=INK, anchor="la", spacing=0.0):
        x, y = xy
        if spacing:
            # 字距：逐字画
            cx = x * SS
            for ch in s:
                self.d.text((cx, y * SS), ch, font=f, fill=fill, anchor=anchor)
                cx += f.getlength(ch) + spacing * SS
            return
        self.d.text((x * SS, y * SS), s, font=f, fill=fill, anchor=anchor)

    def rect(self, x0, y0, x1, y1, fill=None, outline=None, width=1, radius=0):
        box = [x0 * SS, y0 * SS, x1 * SS, y1 * SS]
        if radius:
            self.d.rounded_rectangle(box, radius=radius * SS, fill=fill, outline=outline, width=width * SS)
        else:
            self.d.rectangle(box, fill=fill, outline=outline, width=width * SS)

    def line(self, x0, y0, x1, y1, fill=RULE, width=1):
        self.d.line([x0 * SS, y0 * SS, x1 * SS, y1 * SS], fill=fill, width=max(1, int(width * SS)))

    def save(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.im.resize((round(self.w * SAVE_K), round(self.h * SAVE_K)), Image.LANCZOS).save(path)


# ---------------------------------------------------------------- 第三页
SHEET_W, SHEET_H = 1080, 600
ORDERS = (4820, 3910)
REVENUE = (1.21, 1.18)
CUSTOMERS = (640, 655)
TABLE = [("Orders", "4,820", "3,910"), ("Revenue", "$1.21M", "$1.18M"), ("New customers", "640", "655")]
# 表格的列：指标 40–300，上季右对齐 490，本季右对齐 700
COL_LAST_R, COL_THIS_R = 490, 700
ROW_Y0, ROW_H = 432, 44  # 第一行数字的上沿、行高
CHARTS = [  # (标题, 左, 右, 上季值, 本季值, 刻度上限, 写法)
    ("Orders", 40, 360, ORDERS[0], ORDERS[1], 6000, lambda v: f"{v:,}"),
    ("Revenue", 400, 720, REVENUE[0], REVENUE[1], 1.5, lambda v: f"${v:.2f}M"),
]
CH_TOP, CH_BASE = 168, 358  # 柱形区上沿和底线


def bar_geom(left, right):
    mid = (left + right) / 2
    return (mid - 92, mid - 12), (mid + 12, mid + 92)  # 上季柱、本季柱的左右


def page3_sheet(path: Path, last: bool = True, page_no: bool = True):
    """last=False：不画上季的柱形和数字（#13 v6 开场的空模板，上季数字另做一层 page3_last）；page_no=False：右上角不印小页码。"""
    c = Canvas(SHEET_W, SHEET_H)
    c.text((40, 22), "Q3 BUSINESS REVIEW", font(600, 17), GREY, spacing=2.2)
    if page_no:
        c.text((SHEET_W - 40, 22), "Page 3", font(600, 17), GREY, anchor="ra")
    c.line(40, 56, SHEET_W - 40, 56, RULE, 2)
    c.text((40, 74), "Orders & revenue", font(700, 34), NAVY)
    # 图例
    c.rect(40, 130, 56, 146, fill=LAST)
    c.text((64, 129), "Last quarter", font(500, 15), GREY)
    c.rect(186, 130, 202, 146, fill=THIS)
    c.text((210, 129), "This quarter", font(500, 15), GREY)
    last_on = last
    for title, left, right, last, _this, top, fmt in CHARTS:
        c.text((left, CH_TOP - 4), title, font(600, 16), GREY)
        for k in range(1, 4):  # 浅色刻度线
            y = CH_BASE - (CH_BASE - CH_TOP - 24) * k / 3
            c.line(left, y, right, y, (236, 238, 241, 255), 1)
        c.line(left, CH_BASE, right, CH_BASE, RULE, 2)
        if last_on:
            _last_bar(c, left, right, last, top, fmt)
    # 表格
    c.text((COL_LAST_R, 396), "Last quarter", font(600, 16), GREY, anchor="ra")
    c.text((COL_THIS_R, 396), "This quarter", font(600, 16), GREY, anchor="ra")
    c.line(40, 422, 720, 422, RULE, 2)
    for i, (name, last, _this) in enumerate(TABLE):
        y = ROW_Y0 + i * ROW_H
        c.text((40, y + 4), name, font(500, 22), INK)
        if last_on:
            c.text((COL_LAST_R, y), last, font(600, 26), INK, anchor="ra")
        c.line(40, y + ROW_H - 6, 720, y + ROW_H - 6, (236, 238, 241, 255), 1)
    c.text((40, SHEET_H - 34), "Illustrative figures", font(500, 17), LIGHT)
    c.text((SHEET_W - 40, SHEET_H - 34), "3", font(600, 17), LIGHT, anchor="ra")
    c.save(path)


def _last_bar(c, left, right, last, top, fmt):
    (l0, l1), _ = bar_geom(left, right)
    h = (CH_BASE - CH_TOP - 24) * last / top
    c.rect(l0, CH_BASE - h, l1, CH_BASE, fill=LAST)
    c.text(((l0 + l1) / 2, CH_BASE - h - 6), fmt(last), font(600, 16), GREY, anchor="md")


def page3_last(path: Path):
    """#13 v6：上季的柱形和数字，和 page3_sheet 同尺寸、同坐标，透明底（同 page3_q3 的叠法）。"""
    c = Canvas(SHEET_W, SHEET_H, bg=(0, 0, 0, 0))
    for _title, left, right, last, _this, top, fmt in CHARTS:
        _last_bar(c, left, right, last, top, fmt)
    for i, (_name, last, _this) in enumerate(TABLE):
        c.text((COL_LAST_R, ROW_Y0 + i * ROW_H), last, font(600, 26), INK, anchor="ra")
    c.save(path)


def page3_q3(path: Path):
    """本季的柱形和数字，和 page3_sheet 同尺寸、同坐标，透明底。"""
    c = Canvas(SHEET_W, SHEET_H, bg=(0, 0, 0, 0))
    for _title, left, right, _last, this, top, fmt in CHARTS:
        _, (t0, t1) = bar_geom(left, right)
        h = (CH_BASE - CH_TOP - 24) * this / top
        c.rect(t0, CH_BASE - h, t1, CH_BASE, fill=THIS)
        c.text(((t0 + t1) / 2, CH_BASE - h - 6), fmt(this), font(700, 16), NAVY, anchor="md")
    for i, (_name, _last, this) in enumerate(TABLE):
        y = ROW_Y0 + i * ROW_H
        c.text((COL_THIS_R, y), this, font(700, 26), NAVY, anchor="ra")
    c.save(path)


# ---------------------------------------------------------------- 幻灯片背后的记录
def records(path: Path, title: str, sub: str, cols: list[tuple[str, int]], seed: int):
    w, h = 380, 250
    c = Canvas(w, h)
    c.text((22, 18), title, font(700, 22), NAVY)
    c.text((22, 48), sub, font(500, 14), GREY)
    c.line(22, 74, w - 22, 74, RULE, 2)
    x = 22
    for name, cw in cols:
        c.text((x, 82), name, font(600, 12), LIGHT)
        x += cw
    import random

    rnd = random.Random(seed)
    for r in range(8):
        y = 106 + r * 17
        x = 22
        for _name, cw in cols:
            c.rect(x, y, x + rnd.randint(int(cw * 0.35), int(cw * 0.8)), y + 7, fill=ROWBAR, radius=3)
            x += cw
    c.save(path)


# ---------------------------------------------------------------- 季度日历
CAL_W, CAL_H = 920, 270
CAL_X0, CAL_X1 = 30, 700  # 13 周的格子
CAL_WEEKS = 13
CAL_ROW = (92, 222)  # 格子上下沿
MEET_BOX = (722, 92, 890, 222)


def week_x(i: float) -> float:
    return CAL_X0 + (CAL_X1 - CAL_X0) * i / CAL_WEEKS


def calendar(path: Path):
    c = Canvas(CAL_W, CAL_H)
    c.text((30, 18), "Q3 CALENDAR", font(700, 22), NAVY, spacing=1.5)
    c.text((CAL_W - 30, 22), "Jul – Sep", font(500, 16), GREY, anchor="ra")
    c.line(30, 54, CAL_W - 30, 54, RULE, 2)
    months = [("JUL", 0, 4.33), ("AUG", 4.33, 8.66), ("SEP", 8.66, 13)]
    for name, a, b in months:
        c.text(((week_x(a) + week_x(b)) / 2, 64), name, font(700, 16), GREY, anchor="ma")
    for i in range(CAL_WEEKS + 1):
        x = week_x(i)
        c.line(x, CAL_ROW[0], x, CAL_ROW[1], RULE, 2 if i in (0, CAL_WEEKS) else 1)
    for y in CAL_ROW:
        c.line(CAL_X0, y, CAL_X1, y, RULE, 2)
    for i in range(CAL_WEEKS):
        c.text((week_x(i) + 6, CAL_ROW[0] + 6), f"W{i + 1}", font(500, 11), LIGHT)
    x0, y0, x1, y1 = MEET_BOX
    c.rect(x0, y0, x1, y1, fill=(238, 242, 248, 255), outline=THIS, width=2, radius=6)
    c.text(((x0 + x1) / 2, (y0 + y1) / 2 - 16), "QUARTERLY", font(700, 19), NAVY, anchor="mm")
    c.text(((x0 + x1) / 2, (y0 + y1) / 2 + 12), "MEETING", font(700, 19), NAVY, anchor="mm")
    c.text((30, CAL_H - 32), "Illustrative timeline", font(500, 14), LIGHT)
    c.save(path)


# ---------------------------------------------------------------- 教鞭（小炸手上的道具，和 v11 的笔同一画法）
def pointer(path: Path):
    """平涂、粗黑边的木头教鞭：左端握把（珊瑚色缠带），右端黑色鞭尖。原图 560×64，握点在左起约 9%。"""
    import random

    rnd = random.Random(4)
    w, h = 560, 64
    im = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    k = SS

    def wob(pts):
        return [((x + rnd.uniform(-1.2, 1.2)) * k, (y + rnd.uniform(-1.2, 1.2)) * k) for x, y in pts]

    body = wob([(10, 20), (150, 18), (300, 22), (470, 25), (520, 27), (520, 37), (470, 39), (300, 42), (150, 46), (10, 44)])
    d.polygon(body, fill=(214, 172, 112, 255))
    d.line(body + [body[0]], fill=(28, 28, 28, 255), width=7 * k, joint="curve")
    grip = wob([(14, 21), (92, 19), (92, 45), (14, 43)])
    d.polygon(grip, fill=(217, 119, 87, 255))
    d.line(grip + [grip[0]], fill=(28, 28, 28, 255), width=5 * k, joint="curve")
    tip = wob([(512, 24), (548, 29), (550, 35), (512, 40)])
    d.polygon(tip, fill=(28, 28, 28, 255))
    d.line([(120 * k, 28 * k), (440 * k, 31 * k)], fill=(250, 246, 236, 220), width=2 * k)  # 高光，同笔
    im.resize((w, h), Image.LANCZOS).save(path)


# ---------------------------------------------------------------- 第 2 版（#12 返工）：纸卡、日历、第三页页码
# 只新增文件，放在 assets/opening-v2/，第 1 版的图一张不动（第 1 版成片仍能按原数据重渲）。
CREAM = (255, 253, 246, 255)
CORAL = (217, 119, 87, 255)
GREEN = (62, 124, 89, 255)
RED = (224, 58, 47, 255)
WHITE = (255, 255, 255, 255)


def page3_sheet_v2(path: Path):
    """同第 1 版，只把右上角的页码做成藏青色的 PAGE 3 页签（口播 “turns to page three” 时一眼能读到）。"""
    page3_sheet(path)
    c = Canvas(SHEET_W, SHEET_H)
    c.im = Image.open(path).convert("RGBA").resize((SHEET_W * SS, SHEET_H * SS), Image.LANCZOS)
    c.d = ImageDraw.Draw(c.im)
    c.rect(SHEET_W - 200, 8, SHEET_W - 30, 50, fill=PAPER)  # 盖掉原来的小页码
    c.rect(SHEET_W - 176, 6, SHEET_W - 34, 50, fill=NAVY, radius=8)
    c.text((SHEET_W - 105, 28), "PAGE 3", font(800, 24), WHITE, anchor="mm", spacing=0)
    c.save(path)


def band_card(path: Path, w: int, h: int, band, title: str, title_size=20, band_h=44):
    """一张白卡：顶上一条色带，带上印白字标题。返回画布，调用方再画其余内容。"""
    c = Canvas(w, h, bg=CREAM)
    c.rect(0, 0, w, band_h, fill=band)
    c.text((18, band_h / 2), title, font(800, title_size), WHITE, anchor="lm", spacing=1.2)
    return c


def card_ask(path: Path):
    """P02：倒回去时要问 AI 的那个输入框（像截下来的一小块界面）。手写的 Rewind. 和问号由布局叠上去。"""
    w, h = 420, 190
    c = Canvas(w, h, bg=CREAM)
    c.text((20, 78), "Ask AI", font(600, 16), GREY)
    c.rect(16, 102, w - 16, 166, fill=WHITE, outline=LIGHT, width=2, radius=14)
    c.d.ellipse([(w - 58) * SS, 114 * SS, (w - 22) * SS, 150 * SS], fill=NAVY)
    ax, ay = w - 40, 132
    c.d.polygon([((ax - 7) * SS, (ay + 6) * SS), (ax * SS, (ay - 7) * SS), ((ax + 7) * SS, (ay + 6) * SS)], fill=WHITE)
    c.save(path)


def card_meeting(path: Path):
    w, h = 300, 236
    c = band_card(path, w, h, CORAL, "MEETING", 20)
    c.text((18, 58), "Thu 10:00 · Room 3", font(600, 16), INK)
    c.text((18, 84), "Q3 review", font(500, 14), GREY)
    c.line(18, 110, w - 18, 110, RULE, 2)
    c.text((18, 120), "AGENDA", font(700, 12), LIGHT, spacing=1.5)
    for j in range(3):
        y = 150 + j * 28
        c.text((20, y), f"{j + 1}.", font(700, 16), NAVY, anchor="lm")
        c.line(44, y + 9, w - 24, y + 9, RULE, 1)
    c.save(path)


def card_decision(path: Path, n: int):
    w, h = 250, 330
    c = band_card(path, w, h, NAVY, f"DECISION {n}", 21)
    c.text((18, 62), "FOR", font(800, 15), GREEN, spacing=1.2)
    c.text((136, 62), "AGAINST", font(800, 15), RED, spacing=1.2)
    c.line(124, 60, 124, h - 18, RULE, 2)
    for j in range(5):
        y = 120 + j * 40
        c.line(16, y, 112, y, (236, 238, 241, 255), 1)
        c.line(136, y, w - 16, y, (236, 238, 241, 255), 1)
    c.save(path)


def card_backtest(path: Path):
    w, h = 300, 236
    c = band_card(path, w, h, NAVY, "HISTORICAL BACKTEST", 17)
    c.text((18, 58), "against past data", font(500, 14), GREY)
    c.line(18, 84, w - 18, 84, RULE, 2)
    c.text((18, 104), "Lead time", font(700, 17), INK)
    c.line(124, 124, 214, 124, INK, 2)
    c.text((222, 104), "days", font(500, 16), GREY)
    c.text((18, 150), "False alarms", font(700, 17), INK)
    c.line(150, 170, 240, 170, INK, 2)
    c.save(path)


def card_parallel(path: Path):
    w, h = 280, 236
    c = band_card(path, w, h, CORAL, "RUN SIDE BY SIDE", 17)
    c.text((18, 58), "for one quarter", font(500, 14), GREY)
    c.line(18, 84, w - 18, 84, RULE, 2)
    for j, name in enumerate(["Daily check", "Quarterly report"]):
        y = 100 + j * 62
        c.text((18, y), name, font(700, 17), INK)
        c.text((30, y + 26), "caught:", font(500, 15), GREY)
        c.line(96, y + 42, 190, y + 42, INK, 2)
    c.save(path)


CAL2_W, CAL2_H = 640, 200
CAL2_X0, CAL2_X1 = 24, 456  # 13 周的格子
CAL2_ROW = (78, 190)
CAL2_MEET = (476, 78, 616, 190)


def cal2_week_x(i: float) -> float:
    return CAL2_X0 + (CAL2_X1 - CAL2_X0) * i / CAL_WEEKS


def calendar_v2(path: Path, title="Q3 CALENDAR", months=("JUL", "AUG", "SEP"), note="Jul – Sep · illustrative"):
    """季度日历第 2 版：字放大；格子底边正好在小炸举高教鞭能点到的高度（按 1.25 倍存）。"""
    c = Canvas(CAL2_W, CAL2_H)
    c.rect(0, 0, CAL2_W, 42, fill=NAVY)  # 藏青色的标题条（和卡片一套）
    c.text((24, 21), title, font(800, 22), WHITE, anchor="lm", spacing=1.5)
    c.text((CAL2_W - 24, 21), note, font(500, 14), (200, 208, 224, 255), anchor="rm")
    for name, a, b in zip(months, (0, 4.33, 8.66), (4.33, 8.66, 13)):
        c.text(((cal2_week_x(a) + cal2_week_x(b)) / 2, 54), name, font(700, 15), GREY, anchor="ma")
    for i in range(CAL_WEEKS + 1):
        x = cal2_week_x(i)
        c.line(x, CAL2_ROW[0], x, CAL2_ROW[1], RULE, 2 if i in (0, CAL_WEEKS) else 1)
    for y in CAL2_ROW:
        c.line(CAL2_X0, y, CAL2_X1, y, RULE, 2)
    for i in range(CAL_WEEKS):
        c.text((cal2_week_x(i) + 4, CAL2_ROW[0] + 4), f"W{i + 1}", font(600, 11), LIGHT)
    x0, y0, x1, y1 = CAL2_MEET
    c.rect(x0, y0, x1, y1, fill=THIS, outline=NAVY, width=2, radius=8)  # 季会那一格实心，一眼看到“要等到这天”
    c.text(((x0 + x1) / 2, (y0 + y1) / 2 - 12), "QUARTERLY", font(800, 16), WHITE, anchor="mm")
    c.text(((x0 + x1) / 2, (y0 + y1) / 2 + 12), "MEETING", font(800, 16), WHITE, anchor="mm")
    c.save(path)


def past_report(path: Path, q: str, bars):
    """P05 “against past data”：往季的复盘页缩略图（钉在回测卡上方，一开始就在纸上）。"""
    w, h = 340, 230
    c = Canvas(w, h)
    c.text((18, 14), f"{q} BUSINESS REVIEW", font(800, 17), NAVY, spacing=1.0)
    c.text((w - 18, 18), "illustrative", font(500, 12), LIGHT, anchor="ra")
    c.line(18, 42, w - 18, 42, RULE, 2)
    base = 150
    for i, (a, b) in enumerate(bars):
        x = 34 + i * 92
        c.rect(x, base - a, x + 30, base, fill=LAST)
        c.rect(x + 34, base - b, x + 64, base, fill=THIS)
    c.line(24, base, w - 24, base, RULE, 2)
    for j in range(3):
        y = 172 + j * 18
        c.line(24, y, 150, y, ROWBAR, 6)
        c.line(220, y, 300, y, ROWBAR, 6)
    c.save(path)


def main_v2():
    out_rel = "episodes/01-page-three/assets/opening-v2"
    out = MEDIA / out_rel
    out.mkdir(parents=True, exist_ok=True)
    WORK.mkdir(parents=True, exist_ok=True)
    info = {}
    global SAVE_K
    # (名字, 画法, 撕边种子, 存图倍数 k, 旧版存图倍数 k0)：k 比 k0 高的，撕边按 k0 的样子放大 k/k0 倍（--scale）
    jobs = [
        ("page3-sheet", page3_sheet_v2, "3", HD_K, 1.0),
        ("card-ask", card_ask, "21", HD_K, 1.0),
        ("card-meeting", card_meeting, "22", HD_K, 1.1),
        ("card-decision-1", lambda p: card_decision(p, 1), "23", 1.12, 1.12),
        ("card-decision-2", lambda p: card_decision(p, 2), "24", 1.12, 1.12),
        ("card-decision-3", lambda p: card_decision(p, 3), "25", 1.12, 1.12),
        ("card-backtest", card_backtest, "26", HD_K, 1.25),
        ("card-parallel", card_parallel, "27", HD_K, 1.25),
        ("calendar-q3", calendar_v2, "28", HD_K, 1.25),
        ("calendar-q4", lambda p: calendar_v2(p, "Q4 CALENDAR", ("OCT", "NOV", "DEC"), "Oct – Dec · illustrative"), "29", 1.4, 0.8),
        ("past-q1", lambda p: past_report(p, "Q1", [(70, 84), (52, 60), (88, 80)]), "30", HD_K, 1.0),
        ("past-q2", lambda p: past_report(p, "Q2", [(84, 96), (60, 66), (80, 92)]), "31", HD_K, 1.0),
    ]
    for name, fn, seed, k, k0 in jobs:
        flat = WORK / f"v2-{name}-flat.png"
        SAVE_K = k
        fn(flat)
        SAVE_K = 1.0
        info[name] = parts_make("edge", "--style", "torn", "--in", str(flat), "--seed", seed, *scale_args(k, k0), "--out", str(out / f"{name}.png"))
    (out / "info.json").write_text(json.dumps(info, indent=1) + "\n")
    print(json.dumps({k: {"size": v["size"], "window": v["window"]} for k, v in info.items()}), file=sys.stderr)
    import hashlib

    for p in sorted(out.glob("*.png")):
        print(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {out_rel}/{p.name}")


# ---------------------------------------------------------------- 第 3 版（#12 第二次复查）：决定卡上下排、白卡的深投影
# 只新增文件，放在 assets/opening-v3/，第 1、2 版的图一张不动。
DEC_VISIBLE = 168  # 三张决定卡叠着摊开时，被下一张压住之前露出来的宽度（卡面原尺寸，留出转角的余量）
SHADOW_PAD, SHADOW_BLUR, SHADOW_ALPHA = 30, 8, 0.42  # 深投影：留白、模糊半径、最深处的不透明度


def card_decision_v3(path: Path, n: int):
    """决定卡第 3 版：FOR 在上、AGAINST 在下，都靠左写在露出来的那一条里，叠着时两个表头也都露全。"""
    w, h = 250, 330
    c = band_card(path, w, h, NAVY, f"DECISION {n}", 21)
    faint = (236, 238, 241, 255)
    c.text((18, 58), "FOR", font(800, 15), GREEN, spacing=1.2)
    for y in (98, 128, 158):
        c.line(18, y, DEC_VISIBLE, y, faint, 1)
    c.line(16, 176, w - 16, 176, RULE, 2)
    c.text((18, 190), "AGAINST", font(800, 15), RED, spacing=1.2)
    for y in (230, 260, 290):
        c.line(18, y, DEC_VISIBLE, y, faint, 1)
    c.save(path)


def deep_shadow(card: Path, out: Path, shrink: float = 1.0):
    """白卡叠白卡时的深投影：取卡面（撕边图里不透明的部分），放大留白后模糊，存成一张垫在卡下面的图。
    shrink > 1：卡图是高清重出的（像素多 shrink 倍），先缩回旧倍数再做——投影不要高清，几何和旧图一致。"""
    im = Image.open(card).convert("RGBA")
    if shrink != 1:
        im = im.resize((round(im.width / shrink), round(im.height / shrink)), Image.LANCZOS)
    paper = im.split()[-1].point(lambda a: 255 if a >= 128 else 0)
    p = SHADOW_PAD
    mask = Image.new("L", (im.width + 2 * p, im.height + 2 * p), 0)
    mask.paste(paper, (p, p))
    mask = mask.filter(ImageFilter.GaussianBlur(SHADOW_BLUR)).point(lambda a: round(a * SHADOW_ALPHA))
    sh = Image.new("RGBA", mask.size, (40, 30, 20, 0))
    sh.putalpha(mask)
    sh.save(out)


def main_v3():
    out_rel = "episodes/01-page-three/assets/opening-v3"
    out = MEDIA / out_rel
    v2 = MEDIA / "episodes/01-page-three/assets/opening-v2"
    out.mkdir(parents=True, exist_ok=True)
    WORK.mkdir(parents=True, exist_ok=True)
    info = {}
    global SAVE_K
    for n, seed in ((1, "23"), (2, "24"), (3, "25")):  # 撕口种子同第 2 版，纸边形状不变
        name = f"card-decision-{n}"
        flat = WORK / f"v3-{name}-flat.png"
        SAVE_K = HD_K  # 原来 1.12；画面上放大到 1.51 倍
        card_decision_v3(flat, n)
        SAVE_K = 1.0
        info[name] = parts_make("edge", "--style", "torn", "--in", str(flat), "--seed", seed, *scale_args(HD_K, 1.12), "--out", str(out / f"{name}.png"))
    for name in ("card-meeting", "card-backtest", "card-parallel", "calendar-q3", "calendar-q4", "past-q1", "past-q2"):
        deep_shadow(v2 / f"{name}.png", out / f"{name}-shadow.png")
    for n in (1, 2, 3):
        deep_shadow(out / f"card-decision-{n}.png", out / f"card-decision-{n}-shadow.png")
    info["shadow"] = {"pad": SHADOW_PAD, "blur": SHADOW_BLUR, "alpha": SHADOW_ALPHA}
    (out / "info.json").write_text(json.dumps(info, indent=1) + "\n")
    import hashlib

    for p in sorted(out.glob("*.png")):
        print(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {out_rel}/{p.name}")


# ---------------------------------------------------------------- #13 全片 v6：开场第三页拆层
# 主编对全片 v5 第 1 条：第一帧不能已经摆满报表。把第 2 版第三页拆成三层，开场由小炸逐项带出：
# - page3-sheet-base.png  纸、撕边、投影、表头和空的图表与表格（没有上季数字、没有页签）；撕边种子和存图倍数同第 2 版，纸边形状不变
# - page3-last.png        上季的柱形和数字（透明底，叠在 window 上，同 page3-q3 的叠法）
# - page3-tab.png         藏青色 PAGE 3 页签，只有页签那一小块（透明底），布局里单独放
# 三层叠起来和第 2 版的 page3-sheet.png 一样（main_v6 里逐像素核对）。只新增文件，第 1–3 版的图不动。
TAB_BOX = (SHEET_W - 176, 6, SHEET_W - 34, 50)  # 页签在第三页上的位置（同 page3_sheet_v2）


def page3_tab(path: Path):
    x0, y0, x1, y1 = TAB_BOX
    c = Canvas(x1 - x0, y1 - y0, bg=(0, 0, 0, 0))
    c.rect(0, 0, x1 - x0, y1 - y0, fill=NAVY, radius=8)
    c.text((SHEET_W - 105 - x0, 28 - y0), "PAGE 3", font(800, 24), WHITE, anchor="mm", spacing=0)
    c.save(path)


def main_v6():
    out_rel = "episodes/01-page-three/assets/opening-v6"
    out = MEDIA / out_rel
    out.mkdir(parents=True, exist_ok=True)
    WORK.mkdir(parents=True, exist_ok=True)
    global SAVE_K
    flat = WORK / "v6-page3-base-flat.png"
    SAVE_K = HD_K
    page3_sheet(flat, last=False, page_no=False)
    page3_last(out / "page3-last.png")
    page3_tab(out / "page3-tab.png")
    SAVE_K = 1.0
    info = {"page3-sheet-base": parts_make("edge", "--style", "torn", "--in", str(flat), "--seed", "3", *scale_args(HD_K, 1.0),
                                           "--out", str(out / "page3-sheet-base.png"))}
    # 核对：三层叠起来和第 2 版整张第三页的差
    v2 = Image.open(MEDIA / "episodes/01-page-three/assets/opening-v2/page3-sheet.png").convert("RGBA")
    base = Image.open(out / "page3-sheet-base.png").convert("RGBA")
    win = info["page3-sheet-base"]["window"]
    comp = base.copy()
    comp.alpha_composite(Image.open(out / "page3-last.png").convert("RGBA"), (win["x"], win["y"]))
    k = win["width"] / SHEET_W
    comp.alpha_composite(Image.open(out / "page3-tab.png").convert("RGBA"), (win["x"] + round(TAB_BOX[0] * k), win["y"] + round(TAB_BOX[1] * k)))
    import numpy as np  # noqa: PLC0415

    d = np.abs(np.asarray(comp, dtype=np.int16) - np.asarray(v2, dtype=np.int16)).max(axis=2)
    info["check"] = {"maxDiff": int(d.max()), "pixelsOver16": int((d > 16).sum()), "pixelsOver48": int((d > 48).sum())}
    (out / "info.json").write_text(json.dumps(info, indent=1) + "\n")
    print(json.dumps(info), file=sys.stderr)
    import hashlib

    for p in sorted(out.glob("*.png")):
        print(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {out_rel}/{p.name}")


# ---------------------------------------------------------------- 工序
def scale_args(k: float, k0: float) -> list:
    """存图倍数从 k0 升到 k：撕边按 k0 时的样子放大 k/k0 倍；没升就不加参数（输出与以前逐字节相同）。"""
    return [] if k == k0 else ["--scale", repr(k / k0)]


def parts_make(*args: str) -> dict:
    r = subprocess.run([str(PARTS), "make", *args], capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(r.stderr or r.stdout)
    return json.loads(r.stdout.strip().splitlines()[-1])


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    info = {}
    page3_sheet(WORK / "page3-flat.png")
    info["page3-sheet"] = parts_make("edge", "--style", "torn", "--in", str(WORK / "page3-flat.png"), "--seed", "3", "--out", str(OUT / "page3-sheet.png"))
    global SAVE_K
    SAVE_K = HD_K  # page3-q3 叠在第三页上，画面上放大到 1.46 倍，按 2 倍存（原来 1 倍）
    page3_q3(OUT / "page3-q3.png")
    SAVE_K = 1.0
    records(WORK / "orders-flat.png", "ORDER RECORDS", "Jul – Sep · every order", [("DATE", 70), ("ORDER", 90), ("REGION", 90), ("AMOUNT", 90)], 7)
    info["records-orders"] = parts_make("edge", "--style", "torn", "--in", str(WORK / "orders-flat.png"), "--seed", "11", "--out", str(OUT / "records-orders.png"))
    records(WORK / "tickets-flat.png", "SUPPORT TICKETS", "Jul – Sep · customer notes", [("DATE", 70), ("TOPIC", 150), ("STATUS", 120)], 13)
    info["records-tickets"] = parts_make("edge", "--style", "torn", "--in", str(WORK / "tickets-flat.png"), "--seed", "17", "--out", str(OUT / "records-tickets.png"))
    calendar(WORK / "calendar-flat.png")
    info["calendar-q3"] = parts_make("edge", "--style", "torn", "--in", str(WORK / "calendar-flat.png"), "--seed", "5", "--out", str(OUT / "calendar-q3.png"))
    pointer(OUT / "pointer.png")
    info["stamp-proposed"] = parts_make("stamp", "--text", "PROPOSED", "--ink", "red", "--size", "40", "--rotate", "-6", "--out", str(OUT / "stamp-proposed.png"))
    (OUT / "info.json").write_text(json.dumps(info, indent=1) + "\n")
    print(json.dumps(info, indent=1), file=sys.stderr)
    import hashlib

    for p in sorted(OUT.glob("*.png")):
        print(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {OUT_REL}/{p.name}")


if __name__ == "__main__":
    main_v6() if "--v6" in sys.argv else main_v3() if "--v3" in sys.argv else main_v2() if "--v2" in sys.argv else main()
