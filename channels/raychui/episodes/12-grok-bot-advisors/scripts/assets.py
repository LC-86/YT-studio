"""第 12 期《私人智囊团会议桌》定调小样与关键帧手帐贴图（2x 高清输出 · v2 真人头像 + 官方 Grok Bot 样式）。
严格遵守 手帐材质规范 T1–T8 / P1–P9、主编红线 R4/R11/R14/R15/R16：
- T1: 手帐字与墨线用 #26231F，不铺纯黑块
- T4: 保留自然彩色设计（牛皮纸、米白、鼠尾草绿、暖金黄铜、天蓝、珊瑚线），不洗灰
- T6: #D97757 珊瑚色只做手绘线与小点缀，不铺大底块
- T7: 主角卡底下垫撕边牛皮纸 #D3B68A
- T8: 标题条/标签用新闻纸 #EFE9D8 + Permanent Marker 中黑大写
- R14: 名人顾问统一采用真人高清彩照 + 右下角官方 Grok Bot 彩色小徽章
- R15: 写实应用窗口左上角清晰呈现红(#FF5F57)/黄(#FFBD2E)/绿(#28C840)三点，右上角标 Illustration
"""
from pathlib import Path
import math
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

EP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(EP.parents[1] / "parts"))
from paperkit.drawing import Pic, F, INK, MUTED, CARD, paper_card, shadow, rrect_pts  # noqa: E402
from paperkit.media import root  # noqa: E402

OUT = root() / "episodes" / EP.name / "assets"
SRC = root() / "episodes" / EP.name / "sources"
OUT.mkdir(parents=True, exist_ok=True)


def col(h):
    return tuple(bytes.fromhex(h)) + (255,)


# 频道自然手帐色盘（T1 / T4 / T7 / T8）
INK_C = col("26231F")      # T1 中黑墨色
MUTED_C = col("6B645C")    # 暖灰次文字
CREAM = col("FAF5E8")      # 米白纸
NEWS = col("EFE9D8")       # T8 新闻纸
KRAFT = col("D3B68A")      # T7 主角牛皮垫纸
SAGE = col("CFE3D5")       # 鼠尾草绿卡
SKY = col("D7E6F2")        # 柔和天蓝（Evian / 顾问色）
BLUSH = col("F5DFD6")      # 浅暖粉（工作流 2 衬纸）
GOLD = col("F2C85B")       # 暖黄铜/金徽章
TEAL = col("1B6E68")       # 深青绿强调
NAVY_UI = col("2A4D7A")    # 界面深蓝强调
STAMP_RED = col("B83A2D")  # 印章砖红
CORAL_LINE = col("D97757") # T6 珊瑚手绘线
WIN_BG = col("FAFCFF")     # 写实应用窗浅底
WIN_BAR = col("E6EBF1")    # macOS 标题栏灰白
WIN_LINE = col("BCC6D2")


def save(pic_or_img, name, drop=True, alpha=0.36, off=(6, 9), blur=7):
    if drop:
        img = shadow(pic_or_img, alpha=alpha, off=off, blur=blur)
    else:
        img = pic_or_img.out() if isinstance(pic_or_img, Pic) else pic_or_img
    img.save(OUT / f"{name}.png")
    return img


def make_dim_mask(pic, name, tint=(38, 35, 31, 255)):
    m = pic.out()
    dim = Image.new("RGBA", (m.width + 96, m.height + 96), (0, 0, 0, 0))
    dim.paste(tint, (48, 48, 48 + m.width, 48 + m.height), m.getchannel("A"))
    dim.save(OUT / f"{name}.png")


def sheet(w, h, fill=CREAM, seed=12, grain=10, amp=2.2):
    p = Pic(w, h, seed=seed)
    paper_card(p, w, h, fill, grain=grain, amp=amp)
    return p


def add_tape_patch(img, cx, cy, angle=-8, w=132, h=34, color=(232, 200, 134, 172)):
    pw, ph = int(w * 2), int(h * 2)
    patch = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    d = ImageDraw.Draw(patch)
    pts = [(6 + (i % 2) * 5, int(i * ph / 14)) for i in range(15)]
    pts += [(pw - 6 - (i % 2) * 5, int(i * ph / 14)) for i in reversed(range(15))]
    d.polygon(pts, color)
    for k in range(12, pw - 12, 7):
        d.line((k, 2, k + 4, ph - 2), (255, 255, 255, 48), 1)
    patch = patch.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)
    img.alpha_composite(patch, (int(cx * 2 - patch.width / 2), int(cy * 2 - patch.height / 2)))


# ---------- 官方 Grok Bot 头像样式与名人真人贴纸引擎 ----------
def draw_grok_bot(shape: str, color: str, size: int = 128, gift: bool = False, outline: str | None = None) -> Image.Image:
    """按原片官方 Grok Bot 造型绘制超采样高清透明图标（2x 抗锯齿）。"""
    S = size * 2
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx, cy = S // 2, S // 2
    r = int(S * 0.36)
    if shape == "circle":
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=color, outline=outline, width=4 if outline else 0)
    elif shape == "blob4":
        offs = [(-0.34, -0.26, 0.62), (0.32, -0.34, 0.58), (-0.28, 0.34, 0.58), (0.34, 0.24, 0.60)]
        for ox, oy, rr in offs:
            rr_px = int(r * rr)
            d.ellipse((cx + int(ox * r) - rr_px, cy + int(oy * r) - rr_px,
                       cx + int(ox * r) + rr_px, cy + int(oy * r) + rr_px), fill=color)
        d.ellipse((cx - int(r * 0.65), cy - int(r * 0.65), cx + int(r * 0.65), cy + int(r * 0.65)), fill=color)
    elif shape == "heart":
        rr = int(r * 0.58)
        d.ellipse((cx - int(r * 0.45) - rr, cy - int(r * 0.22) - rr, cx - int(r * 0.45) + rr, cy - int(r * 0.22) + rr), fill=color)
        d.ellipse((cx + int(r * 0.45) - rr, cy - int(r * 0.22) - rr, cx + int(r * 0.45) + rr, cy - int(r * 0.22) + rr), fill=color)
        d.polygon([(cx - int(r * 0.96), cy - int(r * 0.02)), (cx + int(r * 0.96), cy - int(r * 0.02)), (cx, cy + int(r * 0.98))], fill=color)
    elif shape == "egg":
        d.ellipse((cx - int(r * 0.88), cy - int(r * 0.60), cx + int(r * 0.88), cy + int(r * 0.96)), fill=color)
        d.polygon([(cx - int(r * 0.80), cy + int(r * 0.02)), (cx - int(r * 0.16), cy - int(r * 1.02)), (cx + int(r * 0.78), cy - int(r * 0.02))], fill=color)
        d.ellipse((cx - int(r * 0.42), cy - int(r * 1.02), cx + int(r * 0.18), cy - int(r * 0.42)), fill=color)
    elif shape == "flower":
        for i in range(6):
            ang = math.radians(i * 60 + 15)
            fx, fy = cx + int(r * 0.56 * math.cos(ang)), cy + int(r * 0.56 * math.sin(ang))
            pr = int(r * 0.48)
            d.ellipse((fx - pr, fy - pr, fx + pr, fy + pr), fill=color)
        d.ellipse((cx - int(r * 0.62), cy - int(r * 0.62), cx + int(r * 0.62), cy + int(r * 0.62)), fill=color)
    elif shape == "app":
        # 官方黑底圆角方形 Grok Bot App 图标（参考原片 11-grok-logo，铺满画布确保小尺寸下清晰）
        ra = int(S * 0.44)
        d.rounded_rectangle((cx - ra, cy - ra, cx + ra, cy + ra), int(ra * 0.46), fill="#232326", outline="#44444A", width=4)
        d.ellipse((cx - int(ra * 0.78), cy - int(ra * 0.50), cx + int(ra * 0.78), cy + int(ra * 0.96)), fill="#F8FAFC")
        ew, eh = int(ra * 0.12), int(ra * 0.24)
        d.ellipse((cx - int(ra * 0.22) - ew, cy + int(ra * 0.04) - eh, cx - int(ra * 0.22) + ew, cy + int(ra * 0.04) + eh), fill="#18181B")
        d.ellipse((cx + int(ra * 0.18) - ew, cy - int(ra * 0.02) - eh, cx + int(ra * 0.18) + ew, cy - int(ra * 0.02) + eh), fill="#18181B")
        return im.resize((size, size), Image.Resampling.LANCZOS)

    # 经典竖椭圆双眼
    ew, eh = int(r * 0.14), int(r * 0.28)
    ex_off = int(r * 0.25)
    ey = cy - int(r * 0.04) if shape != "heart" else cy - int(r * 0.10)
    d.ellipse((cx - ex_off - ew, ey - eh, cx - ex_off + ew, ey + eh), fill="#18181B")
    d.ellipse((cx + ex_off - ew, ey - eh, cx + ex_off + ew, ey + eh), fill="#18181B")
    if gift:
        gx0, gy0, gx1, gy1 = cx - int(r * 0.44), cy - int(r * 1.24), cx + int(r * 0.34), cy - int(r * 0.72)
        d.rounded_rectangle((gx0, gy0, gx1, gy1), 8, fill="#26231F", outline="#FFFFFF", width=5)
        d.line([((gx0 + gx1) // 2, gy0), ((gx0 + gx1) // 2, gy1)], fill="#F97316", width=7)
        d.line([(gx0, (gy0 + gy1) // 2), (gx1, (gy0 + gy1) // 2)], fill="#F97316", width=6)
    return im.resize((size, size), Image.Resampling.LANCZOS)


def sticker_wrap(im: Image.Image, rim_px: int = 7, shadow_alpha: int = 84) -> Image.Image:
    """给任意透明图标加白边贴纸框与暖棕柔和投影（适配浅色手帐纸面）。"""
    pad = rim_px + 14
    out = Image.new("RGBA", (im.width + pad * 2, im.height + pad * 2), (0, 0, 0, 0))
    a = im.getchannel("A")
    # 白色刀模边
    rim = Image.new("RGBA", out.size, (0, 0, 0, 0))
    rim.paste((255, 253, 248, 255), (pad, pad), a.filter(ImageFilter.MaxFilter(rim_px * 2 + 1)))
    rim.alpha_composite(im, (pad, pad))
    # 投影
    sh = Image.new("RGBA", out.size, (0, 0, 0, 0))
    sh.paste((44, 34, 22, shadow_alpha), (4, 6), rim.getchannel("A").filter(ImageFilter.GaussianBlur(5)))
    sh.alpha_composite(rim, (0, 0))
    return sh


def load_portrait_circle(filename: str, diam: int, top_bias: float = 0.2) -> Image.Image:
    """裁出居中正脸圆形真人肖像（2x 抗锯齿）。"""
    im = Image.open(SRC / filename).convert("RGB")
    w, h = im.size
    side = min(w, h)
    left = (w - side) // 2
    top = int((h - side) * top_bias)
    sq = im.crop((left, top, left + side, top + side)).resize((diam, diam), Image.Resampling.LANCZOS).convert("RGBA")
    mask = Image.new("L", (diam, diam), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, diam, diam), fill=255)
    out = Image.new("RGBA", (diam, diam), (0, 0, 0, 0))
    out.paste(sq, (0, 0), mask)
    return out


def make_expert_medallion(filename: str, top_bias: float, ring_hex: str, bot_shape: str, bot_color: str, size: int = 232) -> Image.Image:
    """合成「真人圆形彩照 + 彩环白边 + 右下角官方 Grok Bot 彩色小徽章」手帐贴纸（尺寸以 2x 像素计）。"""
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d_outer = int(size * 0.80)
    ox, oy = int(size * 0.06), int(size * 0.05)
    # 白色贴纸外环 + 主题彩环
    ring = Image.new("RGBA", (d_outer, d_outer), (0, 0, 0, 0))
    rd = ImageDraw.Draw(ring)
    rd.ellipse((0, 0, d_outer - 1, d_outer - 1), fill="#FFFDF8")
    rd.ellipse((7, 7, d_outer - 8, d_outer - 8), fill=ring_hex)
    face_d = d_outer - 26
    face = load_portrait_circle(filename, face_d, top_bias)
    ring.alpha_composite(face, (13, 13))
    out.alpha_composite(ring, (ox, oy))
    # 右下角官方 Grok Bot 小徽章（放大更醒目，带白边防融色）
    mini_sz = int(size * 0.45)
    mini = draw_grok_bot(bot_shape, bot_color, size=mini_sz, outline="#D4C9B8" if bot_color.upper() == "#FFFFFF" else None)
    mini_wrap = sticker_wrap(mini, rim_px=4, shadow_alpha=72)
    out.alpha_composite(mini_wrap, (size - mini_wrap.width, size - mini_wrap.height))
    # 整体柔和投影
    sh = Image.new("RGBA", (size + 16, size + 16), (0, 0, 0, 0))
    sh.paste((44, 34, 22, 86), (10, 12), out.getchannel("A").filter(ImageFilter.GaussianBlur(5)))
    sh.alpha_composite(out, (6, 4))
    return sh


def make_graph_paper():
    w, h = 1440, 960
    rng = np.random.default_rng(120)
    base = np.zeros((h, w, 3), dtype=np.float32)
    base[:, :, 0], base[:, :, 1], base[:, :, 2] = 247.0, 242.0, 231.0
    n1 = rng.normal(0, 2.2, (h, w, 1)).astype(np.float32)
    im = Image.fromarray(np.clip(base + n1, 0, 255).astype(np.uint8), "RGB")
    d = ImageDraw.Draw(im)
    for x in range(0, w, 40):
        d.line([(x, 0), (x, h)], fill=(218, 210, 194) if x % 200 == 0 else (231, 224, 210), width=1)
    for y in range(0, h, 40):
        d.line([(0, y), (w, y)], fill=(218, 210, 194) if y % 200 == 0 else (231, 224, 210), width=1)
    im.save(OUT / "graphPaper.png")


def make_props():
    p = Pic(64, 150, seed=1)
    p.ink([(14, 96), (13, 28), (22, 12), (42, 10), (52, 24), (53, 122),
           (42, 138), (27, 138), (19, 122), (20, 42), (30, 31), (40, 41), (40, 108)], 5.5, MUTED_C)
    save(p, "paperclip", alpha=0.28, off=(3, 5), blur=4)

    p = Pic(106, 118, seed=2)
    for dx in (0, 4):
        p.ink([(28 + dx, 58), (22 + dx, 18), (36 + dx, 7), (66 + dx, 10), (72 + dx, 64)], 4.5, MUTED_C)
    p.shape([(8, 56), (98, 56), (86, 106), (20, 106)], INK_C, 3)
    p.ink([(26, 68), (80, 67)], 3.5, CREAM)
    save(p, "binderClip", alpha=0.32, off=(4, 6), blur=5)


def make_station1_entrance():
    """Station 1（P01–P02）：席位入口骨架 + 双卡对比（真人顾问 + 官方 Grok Bot 徽章）+ 原则底座。"""
    # 1. 第 0 帧骨架 A：牛皮会议垫
    p = sheet(1160, 560, KRAFT, seed=11, grain=14, amp=2.6)
    p.ink(rrect_pts(16, 16, 1144, 544, 14), 2.5, (148, 116, 76, 180))
    for bx, label in ((54, "SEAT 01 · DEFAULT"), (606, "SEAT 02 · ADVISORY BOARD")):
        x0, y0, x1, y1 = bx, 72, bx + 498, 424
        for x in range(x0, x1, 22):
            p.ink([(x, y0), (min(x + 11, x1), y0)], 2.2, (115, 88, 56, 160))
            p.ink([(x, y1), (min(x + 11, x1), y1)], 2.2, (115, 88, 56, 160))
        for y in range(y0, y1, 22):
            p.ink([(x0, y), (x0, min(y + 11, y1))], 2.2, (115, 88, 56, 160))
            p.ink([(x1, y), (x1, min(y + 11, y1))], 2.2, (115, 88, 56, 160))
        p.text((bx + 249, 48), label, F("mono", 18), (94, 70, 44, 210), anchor="mm")
    p.ink(rrect_pts(54, 448, 1104, 524, 10), 2.2, (115, 88, 56, 175))
    p.text((579, 486), "THINKING PRINCIPLES SLOT  ·  EMPTY", F("mono", 19), (98, 74, 46, 185), anchor="mm")
    save(p, "boardMat", alpha=0.30, off=(7, 10), blur=8)

    # 2. 第 0 帧骨架 B：新闻纸标题条
    p = sheet(720, 96, NEWS, seed=12, grain=12, amp=2.0)
    p.text((360, 50), "SAME AI MODELS · DIFFERENT RESULTS", F("marker", 31), INK_C, anchor="mm")
    img = save(p, "headerStrip", alpha=0.34, off=(5, 7), blur=6)
    add_tape_patch(img, 92, 34, -18, 108, 30, (226, 188, 116, 175))
    add_tape_patch(img, 678, 36, 14, 108, 30, (132, 188, 168, 165))
    img.save(OUT / "headerStrip.png")

    # 3. 右侧主角卡：Private Advisory Board（接入 3 位真人高清彩照 + 右下角官方 Grok Bot 彩色徽章！）
    p = sheet(492, 348, CREAM, seed=14, grain=10, amp=2.2)
    p.shape(rrect_pts(18, 18, 474, 76, 9), GOLD, 2.6, color=INK_C)
    p.text((246, 48), "PRIVATE ADVISORY BOARD", F("marker", 27), INK_C, anchor="mm")
    # 留出中部贴 3 张真人贴纸，文字标在下方
    labels = [
        (98, "HORMOZI", "Offers", col("B95835")),
        (246, "NAVAL", "Leverage", TEAL),
        (394, "CLEAR", "Habits", NAVY_UI),
    ]
    for cx, nm, tag, tc in labels:
        p.text((cx, 240), nm, F("marker", 18), INK_C, anchor="mm")
        p.text((cx, 265), tag, F("mono", 15), tc, anchor="mm")
    p.ink([(34, 286), (458, 286)], 2.0, col("D4C5AE"))
    p.text((274, 317), "GROK BOT · WORLD-CLASS FRAMEWORKS", F("mono", 16), TEAL, anchor="mm")

    img = save(p, "cardBoard", alpha=0.40, off=(6, 9), blur=7)
    # 2x 坐标叠加 3 枚真人肖像 + 官方 Grok Bot 小徽章（含 shadow pad +48px 偏移）
    medallions = [
        (98, "portrait-hormozi.jpg", 0.50, "#D97757", "circle", "#F97316"),
        (246, "portrait-naval.jpg", 0.15, "#1B6E68", "blob4", "#FFFFFF"),
        (394, "portrait-clear.jpg", 0.08, "#2A4D7A", "heart", "#14B8A6"),
    ]
    for cx, fn, bias, ring_h, b_shape, b_col in medallions:
        med = make_expert_medallion(fn, bias, ring_h, b_shape, b_col, size=244)
        mx = int((cx + 24) * 2 - med.width / 2)
        my = int((152 + 24) * 2 - med.height / 2)
        img.alpha_composite(med, (mx, my))
    # 底部左侧放一枚放大清晰的官方 Grok Bot App 图标（带柔和白边与投影）
    app_ic = sticker_wrap(draw_grok_bot("app", "#232326", size=96), rim_px=3, shadow_alpha=64)
    img.alpha_composite(app_ic, (int((66 + 24) * 2 - app_ic.width / 2), int((317 + 24) * 2 - app_ic.height / 2)))
    add_tape_patch(img, 108, 30, -14, 104, 28, (130, 188, 168, 172))
    add_tape_patch(img, 430, 30, 13, 104, 28, (232, 194, 122, 172))
    img.save(OUT / "cardBoard.png")

    # 4. 底部原则卡槽
    p = sheet(1040, 74, SAGE, seed=15, grain=8, amp=1.8)
    p.ink(rrect_pts(8, 8, 1032, 66, 8), 2.4, TEAL)
    p.text((520, 38), "THINKING PRINCIPLES LOADED  ·  BUILT TO PUSH BACK", F("marker", 24), INK_C, anchor="mm")
    save(p, "principleRail", alpha=0.34, off=(4, 7), blur=5)

    # 5. 印章：PUSH BACK
    p = Pic(288, 96, seed=16)
    p.shape(rrect_pts(8, 8, 280, 88, 10), CREAM, 5.5, color=STAMP_RED)
    p.ink(rrect_pts(16, 16, 272, 80, 7), 2.0, STAMP_RED)
    p.text((144, 49), "PUSH BACK", F("marker", 34), STAMP_RED, anchor="mm")
    save(p, "stampPushBack", alpha=0.28, off=(4, 6), blur=4)


def make_station2_roadmap():
    """Station 2（P03）：两套实用工作流路线图（配官方 Grok Bot 彩色图标 + 粉色选礼大师 Bot）。"""
    p = sheet(690, 92, NEWS, seed=21, grain=12, amp=2.0)
    p.text((345, 48), "TWO PRACTICAL WORKFLOWS", F("marker", 33), INK_C, anchor="mm")
    img = save(p, "mapHeader", alpha=0.34, off=(5, 7), blur=6)
    add_tape_patch(img, 96, 30, -16, 104, 28, (230, 192, 120, 172))
    add_tape_patch(img, 646, 30, 14, 104, 28, (230, 192, 120, 172))
    img.save(OUT / "mapHeader.png")

    p = sheet(560, 466, KRAFT, seed=22, grain=14, amp=2.6)
    save(p, "wf1Kraft", alpha=0.30, off=(6, 9), blur=7)

    # 工作流 1 档案卡：Expert Advisory Board（每行左侧放对应的官方 Grok Bot 小头像！）
    p = sheet(524, 434, CREAM, seed=23, grain=9, amp=2.2)
    p.shape(rrect_pts(20, 20, 504, 82, 8), SAGE, 2.5, color=TEAL)
    p.text((42, 51), "01", F("marker", 34), TEAL, anchor="lm")
    p.text((104, 51), "EXPERT ADVISORY BOARD", F("marker", 25), INK_C, anchor="lm")
    rows = [
        ("Single Advisor", "Real frameworks & pushback", col("F6E4C6")),
        ("Daily Routine Coach", "8:00 AM active check-ins", col("D8EAE0")),
        ("2-Expert Debate Room", "Expose hidden blind spots", col("DCE9F5")),
    ]
    for i, (title, sub, bg) in enumerate(rows):
        y0 = 100 + i * 87
        p.shape(rrect_pts(22, y0, 502, y0 + 75, 9), bg, 2.0, color=col("B2A796"))
        p.text((138, y0 + 26), title, F("hand", 25), INK_C, anchor="lm")
        p.text((138, y0 + 55), sub, F("mono", 14), MUTED_C, anchor="lm")
    p.shape(rrect_pts(22, 368, 502, 414, 7), NEWS, 2.0, color=STAMP_RED)
    p.text((262, 391), "+ 3 PICK RULES  ·  WHEN TO SKIP CELEBRITIES", F("mono", 15), STAMP_RED, anchor="mm")
    img = save(p, "wf1Card", alpha=0.38, off=(6, 8), blur=6)
    # 贴上放大的官方 Grok Bot 头像（橙圆 / 绿心 / 橙圆+白花辩论双头像，铺满左侧图标列）
    ic1 = sticker_wrap(draw_grok_bot("circle", "#F97316", size=148), rim_px=4, shadow_alpha=64)
    ic2 = sticker_wrap(draw_grok_bot("heart", "#14B8A6", size=148), rim_px=4, shadow_alpha=64)
    ic3a = sticker_wrap(draw_grok_bot("circle", "#F97316", size=112), rim_px=3, shadow_alpha=56)
    ic3b = sticker_wrap(draw_grok_bot("blob4", "#FFFFFF", size=112, outline="#CBD5E1"), rim_px=3, shadow_alpha=56)
    img.alpha_composite(ic1, (int((76 + 24) * 2 - ic1.width / 2), int((138 + 24) * 2 - ic1.height / 2)))
    img.alpha_composite(ic2, (int((76 + 24) * 2 - ic2.width / 2), int((225 + 24) * 2 - ic2.height / 2)))
    img.alpha_composite(ic3a, (int((56 + 24) * 2 - ic3a.width / 2), int((307 + 24) * 2 - ic3a.height / 2)))
    img.alpha_composite(ic3b, (int((96 + 24) * 2 - ic3b.width / 2), int((319 + 24) * 2 - ic3b.height / 2)))
    add_tape_patch(img, 126, 28, -11, 110, 28, (130, 188, 168, 168))
    img.save(OUT / "wf1Card.png")
    make_dim_mask(p, "dimWf1")

    # 工作流 2 档案卡：Personal Taste Bot（粉色官方选礼大师 Grok Bot + Evian 瓶插画并列！）
    p = sheet(452, 434, BLUSH, seed=24, grain=10, amp=2.2)
    p.shape(rrect_pts(20, 20, 432, 82, 8), SKY, 2.5, color=NAVY_UI)
    p.text((42, 51), "02", F("marker", 34), NAVY_UI, anchor="lm")
    p.text((104, 51), "PERSONAL TASTE BOT", F("marker", 25), INK_C, anchor="lm")
    # 右侧手绘 Evian 矿泉水瓶徽章
    p.shape(rrect_pts(238, 108, 378, 294, 14), CREAM, 2.5, color=col("A8B9C8"))
    p.shape(rrect_pts(292, 124, 324, 140, 3), col("D95C7A"), 2.0, color=INK_C)
    p.shape([(296, 140), (320, 140), (336, 174), (336, 272), (280, 272), (280, 174)], SKY, 2.8, color=INK_C)
    p.shape(rrect_pts(284, 198, 332, 240, 4), CREAM, 1.8, color=col("D95C7A"))
    p.ink([(290, 224), (302, 210), (312, 220), (322, 208), (328, 224)], 2.4, col("D95C7A"))
    # 左侧留位贴官方粉红四叶花选礼大师 Grok Bot，中间加轻量加号
    p.text((212, 202), "+", F("marker", 34), MUTED_C, anchor="mm")
    p.text((226, 326), "THE EVIAN PHILOSOPHY", F("marker", 24), INK_C, anchor="mm")
    p.text((226, 360), "Top of a tiny category,", F("hand", 23), INK_C, anchor="mm")
    p.text((226, 392), "not bottom of a big one.", F("hand", 23), NAVY_UI, anchor="mm")
    img = save(p, "wf2Card", alpha=0.38, off=(6, 8), blur=6)
    gift_bot = sticker_wrap(draw_grok_bot("blob4", "#EC4899", size=264, gift=True), rim_px=7, shadow_alpha=76)
    img.alpha_composite(gift_bot, (int((126 + 24) * 2 - gift_bot.width / 2), int((202 + 24) * 2 - gift_bot.height / 2)))
    add_tape_patch(img, 360, 28, 12, 108, 28, (232, 194, 122, 172))
    img.save(OUT / "wf2Card.png")


def make_station3_comparison():
    """写实 macOS Generic AI Chat 窗口（带官方默认白圆脸 Grok Bot 头像 + R15 红黄绿三点 + Illustration）。"""
    w, h = 580, 456
    im = Image.new("RGBA", (w * 2, h * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    px = lambda *vals: tuple(round(v * 2) for v in vals)
    d.rounded_rectangle(px(2, 2, w - 2, h - 2), 28, WIN_BG, WIN_LINE, 3)
    d.rounded_rectangle(px(4, 4, w - 4, 56), 26, WIN_BAR)
    d.rectangle(px(4, 30, w - 4, 56), WIN_BAR)
    d.line(px(4, 56, w - 4, 56), WIN_LINE, 2)
    for j, c_hex in enumerate(["#FF5F57", "#FFBD2E", "#28C840"]):
        cx = 28 + j * 26
        d.ellipse(px(cx - 8, 20, cx + 8, 36), c_hex, "#A5A09A", 2)
    # 标题栏放放大的官方默认白圆脸小图标 + 标题（垂直居中对齐）
    bot_sm = draw_grok_bot("circle", "#FFFFFF", size=72, outline="#94A3B8")
    im.alpha_composite(bot_sm, (px(186, 10)))
    f_title = ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", 30, index=1)
    f_illus = ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", 24, index=0)
    d.text(px(306, 29), "Generic AI Chat", font=f_title, fill="#26231F", anchor="mm")
    d.text(px(w - 22, 29), "Illustration", font=f_illus, fill="#607080", anchor="rm")
    # 用户提问气泡
    d.rounded_rectangle(px(140, 78, w - 26, 134), 22, "#DBEAFE", "#93C5FD", 2)
    f_ui = ImageFont.truetype(str(root() / "reference/v11/assets/fonts/Inter-500.ttf"), 36)
    d.text(px(164, 106), "Is my pricing strategy solid?", font=f_ui, fill="#1E3A5F", anchor="lm")
    # 底部输入框
    d.rounded_rectangle(px(24, h - 58, w - 24, h - 18), 16, "#F1F5F9", "#CBD5E1", 2)
    d.text(px(44, h - 38), "Ask anything...", font=f_illus, fill="#94A3B8", anchor="lm")

    canvas = Image.new("RGBA", (w * 2 + 96, h * 2 + 96), (0, 0, 0, 0))
    mask = Image.new("L", canvas.size, 0)
    mask.paste(im.getchannel("A"), (58, 64))
    mask = mask.filter(ImageFilter.GaussianBlur(14)).point(lambda v: round(v * 0.32))
    canvas.paste((44, 36, 26, 255), (0, 0, *canvas.size), mask)
    canvas.alpha_composite(im, (48, 48))
    add_tape_patch(canvas, 336, 18, -6, 114, 24, (226, 188, 116, 170))
    canvas.save(OUT / "internWin.png")

    dim = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    dim.paste((38, 35, 31, 255), (48, 48), im.getchannel("A"))
    dim.save(OUT / "dimIntern.png")

    # 3 条礼貌回复（左侧配官方默认白圆脸 Bot 头像！）
    msgs = [
        ("internMsg0", "Great question! You make strong points.", "#F1F5F9", "#CBD5E1", "#334155"),
        ("internMsg1", "Pros: Flexible, friendly, low friction.", "#ECFDF5", "#A7F3D0", "#065F46"),
        ("internMsg2", "Cons: Could go either way — depends!", "#FFFBEB", "#FDE68A", "#92400E"),
    ]
    bot_msg = draw_grok_bot("circle", "#FFFFFF", size=102, outline="#94A3B8")
    for name, text_s, bg_h, bd_h, fg_h in msgs:
        mw, mh = 524, 60
        m = Image.new("RGBA", (mw * 2, mh * 2), (0, 0, 0, 0))
        md = ImageDraw.Draw(m)
        m.alpha_composite(bot_msg, (2, (mh * 2 - bot_msg.height) // 2))
        md.rounded_rectangle((102, 4, mw * 2 - 4, mh * 2 - 4), 20, bg_h, bd_h, 2)
        f_m = ImageFont.truetype(str(root() / "reference/v11/assets/fonts/Inter-500.ttf"), 30)
        md.text((124, mh), text_s, font=f_m, fill=fg_h, anchor="lm")
        pad = Image.new("RGBA", (mw * 2 + 96, mh * 2 + 96), (0, 0, 0, 0))
        pad.alpha_composite(m, (48, 48))
        pad.save(OUT / f"{name}.png")


def make_bonus_evian_preview():
    p = sheet(1040, 560, CREAM, seed=41, grain=10, amp=2.2)
    p.shape(rrect_pts(20, 20, 1020, 80, 8), NEWS, 2.2, color=INK_C)
    p.text((520, 50), "THE EVIAN PHILOSOPHY  ·  SAME BUDGET, DIFFERENT LADDER", F("marker", 25), INK_C, anchor="mm")
    p.text((260, 126), "BIG CATEGORY: COFFEE", F("marker", 23), MUTED_C, anchor="mm")
    for idx, (lbl, bg) in enumerate([("Specialty Craft", col("EDE6D8")), ("Cafe Chain", col("F3ECE0")), ("Convenience Store", col("FCEAE4"))]):
        y = 160 + idx * 108
        p.shape(rrect_pts(110, y, 410, y + 84, 8), bg, 2.2, color=STAMP_RED if idx == 2 else MUTED_C)
        p.text((260, y + 42), lbl, F("hand", 26), STAMP_RED if idx == 2 else INK_C, anchor="mm")
    p.text((780, 126), "TINY CATEGORY: WATER", F("marker", 23), TEAL, anchor="mm")
    for idx, (lbl, bg) in enumerate([("Evian · TOP CEILING", col("D7EFE2")), ("Imported", col("EDF4F8")), ("Standard", col("F2F2EE"))]):
        y = 160 + idx * 108
        p.shape(rrect_pts(630, y, 930, y + 84, 8), bg, 2.6 if idx == 0 else 2.0, color=TEAL if idx == 0 else MUTED_C)
        p.text((780, y + 42), lbl, F("marker" if idx == 0 else "hand", 24), TEAL if idx == 0 else INK_C, anchor="mm")
    p.ink([(418, 418), (470, 418), (572, 202), (620, 202)], 5.2, CORAL_LINE)
    p.ink([(602, 190), (620, 202), (602, 214)], 5.2, CORAL_LINE)
    p.shape(rrect_pts(448, 286, 592, 344, 10), GOLD, 2.6, color=INK_C)
    p.text((520, 315), "SAME $2", F("marker", 27), INK_C, anchor="mm")
    save(p, "evianPreviewCard", alpha=0.36, off=(6, 8), blur=6)


def make():
    make_graph_paper()
    make_props()
    make_station1_entrance()
    make_station2_roadmap()
    make_station3_comparison()
    make_bonus_evian_preview()
    print("Generated all ep12 v2 assets (real portraits + official Grok Bot styles) in", OUT)


if __name__ == "__main__":
    make()
