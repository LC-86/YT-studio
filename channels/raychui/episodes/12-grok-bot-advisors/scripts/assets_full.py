"""第 12 期《私人智囊团会议桌》整片（U1–U7）高清 2x 手帐贴图生成器。
- 复用 scripts/assets.py 的色彩、材质、官方 Grok Bot 图标引擎、6 位名人实拍真人头像贴纸引擎；
- 严格遵守 T1–T8 / R4 / R11 / R14 / R15 / R16：
  - 不铺大块纯黑（守 dark-fill < 15%）
  - 写实应用窗口统一 macOS 红黄绿三点 + 右上角 Illustration + 放大清晰 Grok Bot 图标
  - 6 位名人统一高清实拍真人圆形彩照 + 主题彩环 + 右下角官方 Grok Bot 彩色徽章
"""
from pathlib import Path
import sys
from PIL import Image, ImageDraw, ImageFont

EP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(EP / "scripts"))
sys.path.insert(0, str(EP.parents[1] / "parts"))

import assets as A  # noqa: E402
from paperkit.drawing import Pic, F, rrect_pts  # noqa: E402
from paperkit.media import root  # noqa: E402

OUT = A.OUT
col = A.col
sheet = A.sheet
save = A.save
make_dim_mask = A.make_dim_mask
add_tape_patch = A.add_tape_patch
draw_grok_bot = A.draw_grok_bot
sticker_wrap = A.sticker_wrap
make_expert_medallion = A.make_expert_medallion

INK_C = A.INK_C
MUTED_C = A.MUTED_C
CREAM = A.CREAM
NEWS = A.NEWS
KRAFT = A.KRAFT
SAGE = A.SAGE
SKY = A.SKY
BLUSH = A.BLUSH
GOLD = A.GOLD
TEAL = A.TEAL
NAVY_UI = A.NAVY_UI
STAMP_RED = A.STAMP_RED
CORAL_LINE = A.CORAL_LINE
WIN_BG = A.WIN_BG
WIN_BAR = A.WIN_BAR
WIN_LINE = A.WIN_LINE
AMBER_BG = col("F6E4C6")
RUST = col("B95835")
PINK_UI = col("BE185D")

FONT_INTER = str(root() / "reference/v11/assets/fonts/Inter-500.ttf")


def make_stamp(name: str, text: str, color=STAMP_RED, w: int = 330, h: int = 94, font_sz: int = 30, seed: int = 31):
    p = Pic(w, h, seed=seed)
    p.shape(rrect_pts(8, 8, w - 8, h - 8, 10), CREAM, 5.2, color=color)
    p.ink(rrect_pts(16, 16, w - 16, h - 16, 7), 2.0, color)
    p.text((w // 2, h // 2 + 2), text, F("marker", font_sz), color, anchor="mm")
    save(p, name, alpha=0.30, off=(4, 6), blur=4)


def make_header(name: str, text: str, w: int = 720, h: int = 92, font_sz: int = 30, fill=NEWS, seed: int = 41):
    p = sheet(w, h, fill, seed=seed, grain=12, amp=2.0)
    p.text((w // 2, h // 2 + 2), text, F("marker", font_sz), INK_C, anchor="mm")
    img = save(p, name, alpha=0.34, off=(5, 7), blur=6)
    add_tape_patch(img, 88, 30, -16, 104, 28, (226, 188, 116, 172))
    add_tape_patch(img, w - 40, 32, 14, 104, 28, (132, 188, 168, 166))
    img.save(OUT / f"{name}.png")


def make_principle_card(name: str, num: str, headline: str, sub: str, bot_shape: str, bot_color: str, seed: int):
    w, h = 580, 152
    p = sheet(w, h, GOLD, seed=seed, grain=11, amp=2.2)
    p.ink(rrect_pts(10, 10, w - 10, h - 10, 10), 2.6, col("784814"))
    p.text((132, 36), f"PRINCIPLE CARD #{num}", F("mono", 17), col("784814"), anchor="lm")
    p.text((132, 78), headline, F("marker", 27), INK_C, anchor="lm")
    p.text((132, 118), sub, F("mono", 15), col("4A3516"), anchor="lm")
    img = save(p, name, alpha=0.38, off=(6, 9), blur=6)
    ic = sticker_wrap(draw_grok_bot(bot_shape, bot_color, size=144, outline="#CBD5E1" if bot_color.upper() == "#FFFFFF" else None), rim_px=4, shadow_alpha=68)
    img.alpha_composite(ic, (int((68 + 24) * 2 - ic.width / 2), int((76 + 24) * 2 - ic.height / 2)))
    img.save(OUT / f"{name}.png")


def make_mac_window(
    name: str, w: int, h: int, title: str,
    rows: list[tuple[str, str, str, str, str]],
    bot_shape: str = "circle", bot_color: str = "#F97316",
    gift: bool = False, make_dim: bool = False,
):
    """写实 macOS 风格窗口（R15 红黄绿三点 + 右上角 Illustration + 放大清晰 Grok Bot 图标）。"""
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
    bot_top = draw_grok_bot(bot_shape, bot_color, size=66, gift=gift, outline="#94A3B8" if bot_color.upper() == "#FFFFFF" else None)
    im.alpha_composite(bot_top, px(112, 12))
    f_title = ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", 28, index=1)
    f_illus = ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", 22, index=0)
    f_row = ImageFont.truetype(FONT_INTER, 30)
    f_tag = ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", 22, index=1)
    d.text(px(154, 29), title, font=f_title, fill="#26231F", anchor="lm")
    d.text(px(w - 20, 29), "Illustration", font=f_illus, fill="#607080", anchor="rm")

    y = 74
    for kind, label, bg_h, bd_h, fg_h in rows:
        rh = 64 if len(rows) <= 4 else 54
        if kind == "user":
            d.rounded_rectangle(px(110, y, w - 24, y + rh), 20, bg_h, bd_h, 2)
            d.text(px(130, y + rh / 2), label, font=f_row, fill=fg_h, anchor="lm")
        elif kind == "bot":
            b_ic = draw_grok_bot(bot_shape, bot_color, size=86, gift=gift, outline="#94A3B8" if bot_color.upper() == "#FFFFFF" else None)
            im.alpha_composite(b_ic, (round(18 * 2), round((y + rh / 2) * 2 - b_ic.height / 2)))
            d.rounded_rectangle(px(74, y, w - 24, y + rh), 20, bg_h, bd_h, 2)
            d.text(px(94, y + rh / 2), label, font=f_row, fill=fg_h, anchor="lm")
        else:
            d.rounded_rectangle(px(24, y, w - 24, y + rh), 16, bg_h, bd_h, 2)
            d.text(px(44, y + rh / 2), label, font=f_tag if kind == "tag" else f_row, fill=fg_h, anchor="lm")
        y += rh + 14

    canvas = Image.new("RGBA", (w * 2 + 96, h * 2 + 96), (0, 0, 0, 0))
    mask = Image.new("L", canvas.size, 0)
    mask.paste(im.getchannel("A"), (58, 64))
    mask = mask.filter(A.ImageFilter.GaussianBlur(14)).point(lambda v: round(v * 0.32))
    canvas.paste((44, 36, 26, 255), (0, 0, *canvas.size), mask)
    canvas.alpha_composite(im, (48, 48))
    add_tape_patch(canvas, w // 2 + 24, 18, -5, 114, 24, (226, 188, 116, 168))
    canvas.save(OUT / f"{name}.png")
    if make_dim:
        dim = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        dim.paste((38, 35, 31, 255), (48, 48), im.getchannel("A"))
        dim.save(OUT / f"{name}Dim.png")


def make_advisor_card(name: str, portrait_fn: str, bias: float, ring_hex: str, bot_shape: str, bot_color: str,
                      person: str, role: str, book: str, bullet1: str, bullet2: str, bg_fill, accent_c, seed: int):
    w, h = 380, 446
    p = sheet(w, h, bg_fill, seed=seed, grain=10, amp=2.2)
    p.shape(rrect_pts(18, 18, w - 18, 68, 8), CREAM, 2.2, color=accent_c)
    p.text((w // 2, 43), role.upper(), F("mono", 16), accent_c, anchor="mm")
    p.text((w // 2, 268), person, F("marker", 25), INK_C, anchor="mm")
    p.text((w // 2, 298), book, F("mono", 14), accent_c, anchor="mm")
    p.ink([(28, 320), (w - 28, 320)], 2.0, col("C9BFA8"))
    p.text((w // 2, 356), bullet1, F("hand", 21), INK_C, anchor="mm")
    p.text((w // 2, 396), bullet2, F("hand", 21), MUTED_C, anchor="mm")
    img = save(p, name, alpha=0.38, off=(6, 9), blur=6)
    med = make_expert_medallion(portrait_fn, bias, ring_hex, bot_shape, bot_color, size=286)
    img.alpha_composite(med, (int((w // 2 + 24) * 2 - med.width / 2), int((164 + 24) * 2 - med.height / 2)))
    add_tape_patch(img, w // 2 + 24, 24, -8 if seed % 2 else 8, 108, 26, (230, 192, 120, 168))
    img.save(OUT / f"{name}.png")


# ==================== U1 补充（P04 实习生 vs. 专家对比桌） ====================
def build_u1_extra():
    p = sheet(1080, 520, KRAFT, seed=101, grain=14, amp=2.6)
    p.ink(rrect_pts(16, 16, 1064, 504, 14), 2.4, (148, 116, 76, 180))
    p.text((284, 48), "ORDINARY AI · GENERALIST INTERN", F("mono", 17), (94, 70, 44, 215), anchor="mm")
    p.text((796, 48), "EXPERT BOT · REAL SPECIALIST", F("mono", 17), (94, 70, 44, 215), anchor="mm")
    save(p, "u1_contrastMat", alpha=0.30, off=(7, 10), blur=8)

    p = sheet(450, 396, CREAM, seed=102, grain=10, amp=2.2)
    p.shape(rrect_pts(18, 18, 432, 74, 8), NEWS, 2.2, color=MUTED_C)
    p.text((225, 46), "POLITE GENERALIST INTERN", F("marker", 22), INK_C, anchor="mm")
    p.text((225, 224), "Smiles & Nods Along", F("hand", 27), MUTED_C, anchor="mm")
    p.shape(rrect_pts(32, 264, 418, 316, 8), col("EDF4F8"), 1.8, color=col("A8B9C8"))
    p.text((225, 290), "Pros: Nice & balanced...", F("mono", 16), NAVY_UI, anchor="mm")
    p.shape(rrect_pts(32, 326, 418, 378, 8), AMBER_BG, 1.8, color=col("C8B28E"))
    p.text((225, 352), "Cons: Depends on both sides", F("mono", 16), RUST, anchor="mm")
    img = save(p, "u1_internSticky", alpha=0.36, off=(6, 8), blur=6)
    ic = sticker_wrap(draw_grok_bot("circle", "#FFFFFF", size=148, outline="#94A3B8"), rim_px=5, shadow_alpha=68)
    img.alpha_composite(ic, (int((225 + 24) * 2 - ic.width / 2), int((140 + 24) * 2 - ic.height / 2)))
    img.save(OUT / "u1_internSticky.png")
    make_dim_mask(p, "u1_internStickyDim")

    p = sheet(474, 396, SAGE, seed=103, grain=10, amp=2.2)
    p.shape(rrect_pts(18, 18, 456, 74, 8), GOLD, 2.5, color=INK_C)
    p.text((237, 46), "WRITTEN STANDARDS", F("marker", 26), INK_C, anchor="mm")
    rows = [
        ("1. Clear Operating Bar", "No mushy hedging"),
        ("2. Real Tradeoffs", "Names what breaks first"),
        ("3. Direct Pushback", "Tells you straight"),
    ]
    for i, (t1, t2) in enumerate(rows):
        y = 104 + i * 90
        p.shape(rrect_pts(26, y, 448, y + 74, 8), CREAM, 2.0, color=TEAL)
        p.text((44, y + 26), t1, F("hand", 24), INK_C, anchor="lm")
        p.text((44, y + 54), t2, F("mono", 14), TEAL, anchor="lm")
    img = save(p, "u1_writtenStd", alpha=0.38, off=(6, 9), blur=6)
    add_tape_patch(img, 102, 26, -12, 102, 26, (232, 194, 122, 170))
    add_tape_patch(img, 420, 26, 12, 102, 26, (132, 188, 168, 168))
    img.save(OUT / "u1_writtenStd.png")
    make_stamp("u1_stampStraight", "TELLS YOU STRAIGHT", STAMP_RED, 370, 90, 26, seed=104)


# ==================== U2 · Hormozi 分润谈判沙盘（P05–P16） ====================
def build_u2():
    make_header("u2_header", "REAL BUSINESS IMPACT", 620, 88, 30, NEWS, seed=201)
    # 三柱业务标尺
    for name, num, title, sub, fill, stroke, sd in [
        ("u2_p1", "01", "GROW REVENUE", "Real dollars in", SAGE, TEAL, 202),
        ("u2_p2", "02", "BUSINESS MODEL", "Pricing & leverage", SKY, NAVY_UI, 203),
        ("u2_p3", "03", "NEGOTIATION", "Hold up with clients", AMBER_BG, RUST, 204),
    ]:
        p = sheet(290, 286, fill, seed=sd, grain=9, amp=2.0)
        p.ink(rrect_pts(14, 14, 276, 272, 10), 2.4, stroke)
        p.text((145, 76), num, F("marker", 42), stroke, anchor="mm")
        p.text((145, 148), title, F("marker", 23), INK_C, anchor="mm")
        p.text((145, 202), sub, F("hand", 22), MUTED_C, anchor="mm")
        save(p, name, alpha=0.34, off=(5, 8), blur=6)

    p = sheet(330, 286, BLUSH, seed=205, grain=10, amp=2.2)
    p.ink(rrect_pts(14, 14, 316, 272, 10), 2.5, STAMP_RED)
    p.text((165, 96), "SHINY TOYS", F("marker", 30), STAMP_RED, anchor="mm")
    p.text((165, 158), "Cool demos only", F("hand", 23), INK_C, anchor="mm")
    p.text((165, 204), "Zero business impact", F("mono", 15), MUTED_C, anchor="mm")
    save(p, "u2_shinyToys", alpha=0.34, off=(5, 8), blur=6)

    # Alex Hormozi 大名片 + 3 战绩标签 + ON CALL 卡
    p = sheet(440, 446, CREAM, seed=206, grain=10, amp=2.2)
    p.shape(rrect_pts(18, 18, 422, 72, 8), AMBER_BG, 2.4, color=RUST)
    p.text((220, 45), "OFFERS & ACQUISITION", F("mono", 17), RUST, anchor="mm")
    p.text((220, 344), "ALEX HORMOZI", F("marker", 30), INK_C, anchor="mm")
    p.text((220, 386), "Public Scaling Playbook", F("hand", 23), MUTED_C, anchor="mm")
    img = save(p, "u2_hormoziCard", alpha=0.38, off=(6, 9), blur=6)
    med = make_expert_medallion("portrait-hormozi.jpg", 0.50, "#D97757", "circle", "#F97316", size=340)
    img.alpha_composite(med, (int((220 + 24) * 2 - med.width / 2), int((196 + 24) * 2 - med.height / 2)))
    add_tape_patch(img, 120, 24, -12, 104, 26, (232, 194, 122, 170))
    img.save(OUT / "u2_hormoziCard.png")

    for name, t1, t2, fill, stroke, sd in [
        ("u2_gymsTag", "BUILT GYMS FIRST", "Repeatable pricing & acquisition", AMBER_BG, RUST, 207),
        ("u2_stat100m", "$100M+ / YEAR", "Companies scaled past $100M", GOLD, INK_C, 208),
        ("u2_stat4m", "4M+ YOUTUBE SUBS", "Teaching founders how to scale", SAGE, TEAL, 209),
    ]:
        p = sheet(460, 114, fill, seed=sd, grain=9, amp=1.9)
        p.ink(rrect_pts(10, 10, 450, 104, 8), 2.2, stroke)
        p.text((230, 44), t1, F("marker", 25), INK_C, anchor="mm")
        p.text((230, 80), t2, F("mono", 15), stroke, anchor="mm")
        save(p, name, alpha=0.32, off=(5, 7), blur=5)

    p = sheet(460, 108, SKY, seed=210, grain=9, amp=1.9)
    p.ink(rrect_pts(10, 10, 450, 98, 8), 2.4, NAVY_UI)
    p.text((266, 54), "ON CALL INSIDE GROK BOT", F("marker", 22), NAVY_UI, anchor="mm")
    img = save(p, "u2_onCallSlot", alpha=0.34, off=(5, 7), blur=5)
    app_ic = sticker_wrap(draw_grok_bot("app", "#232326", size=120), rim_px=4, shadow_alpha=64)
    img.alpha_composite(app_ic, (int((56 + 24) * 2 - app_ic.width / 2), int((54 + 24) * 2 - app_ic.height / 2)))
    img.save(OUT / "u2_onCallSlot.png")

    # dr eggbot v2 写实 macOS 窗 + 3 条反问勾选卡
    make_mac_window(
        "u2_eggWin", 640, 420, "dr eggbot v2 · MetaBot (Lauren Tan)",
        [
            ("user", "Build an Alex Hormozi business advisor bot", "#DBEAFE", "#93C5FD", "#1E3A5F"),
            ("bot", "Wait — let's clarify before writing a prompt:", "#F1F5F9", "#CBD5E1", "#26231F"),
        ],
        bot_shape="egg", bot_color="#F97316",
    )
    for name, label, bg_c, bd_c, sd in [
        ("u2_eggQ1", "[OK] 1. What are your exact business goals?", SAGE, TEAL, 211),
        ("u2_eggQ2", "[OK] 2. What boundaries must it respect?", SKY, NAVY_UI, 212),
        ("u2_eggQ3", "[OK] 3. Which Hormozi frameworks to enforce?", AMBER_BG, RUST, 213),
    ]:
        p = sheet(560, 62, bg_c, seed=sd, grain=7, amp=1.6)
        p.ink(rrect_pts(6, 6, 554, 56, 8), 2.0, bd_c)
        p.text((24, 31), label, F("mono", 17), INK_C, anchor="lm")
        save(p, name, alpha=0.28, off=(4, 5), blur=4)

    # 谈判僵局沙盘
    p = sheet(1040, 490, KRAFT, seed=214, grain=14, amp=2.6)
    p.ink(rrect_pts(16, 16, 1024, 474, 14), 2.4, (148, 116, 76, 180))
    p.text((520, 48), "REAL CLIENT NEGOTIATION · REVENUE-SHARE STALEMATE", F("mono", 18), (94, 70, 44, 215), anchor="mm")
    save(p, "u2_contractKraft", alpha=0.30, off=(7, 10), blur=8)

    p = sheet(430, 236, BLUSH, seed=215, grain=9, amp=2.0)
    p.ink(rrect_pts(12, 12, 418, 224, 10), 2.4, STAMP_RED)
    p.text((215, 70), "PUSH TOO HARD", F("marker", 27), STAMP_RED, anchor="mm")
    p.text((215, 134), "Scare the client off", F("hand", 24), INK_C, anchor="mm")
    p.text((215, 182), "Deal dies -> $0", F("mono", 17), STAMP_RED, anchor="mm")
    save(p, "u2_seesawL", alpha=0.34, off=(5, 7), blur=5)

    p = sheet(430, 236, AMBER_BG, seed=216, grain=9, amp=2.0)
    p.ink(rrect_pts(12, 12, 418, 224, 10), 2.4, RUST)
    p.text((215, 70), "GIVE TOO MUCH", F("marker", 27), RUST, anchor="mm")
    p.text((215, 134), "Your team gets burned", F("hand", 24), INK_C, anchor="mm")
    p.text((215, 182), "Stuck at low margin", F("mono", 17), RUST, anchor="mm")
    save(p, "u2_seesawR", alpha=0.34, off=(5, 7), blur=5)

    p = sheet(350, 120, NEWS, seed=217, grain=10, amp=2.0)
    p.ink(rrect_pts(10, 10, 340, 110, 8), 2.2, INK_C)
    p.text((175, 44), "MEETING NOTES", F("marker", 24), INK_C, anchor="mm")
    p.text((175, 82), "Fed straight into Hormozi Bot ->", F("mono", 14), TEAL, anchor="mm")
    save(p, "u2_notesSlip", alpha=0.34, off=(5, 7), blur=5)

    # $100M Offers + Market Rate Ceiling + Repackage 1 & 2
    p = sheet(320, 416, GOLD, seed=218, grain=11, amp=2.2)
    p.ink(rrect_pts(14, 14, 306, 402, 10), 2.8, INK_C)
    p.text((160, 62), "HORMOZI PLAYBOOK", F("mono", 15), col("784814"), anchor="mm")
    p.text((160, 158), "$100M", F("marker", 56), INK_C, anchor="mm")
    p.text((160, 226), "OFFERS", F("marker", 48), INK_C, anchor="mm")
    p.ink([(44, 272), (276, 272)], 2.4, col("784814"))
    p.text((160, 324), "Core Value Rule", F("hand", 24), INK_C, anchor="mm")
    p.text((160, 362), "Break market ceiling", F("mono", 15), col("784814"), anchor="mm")
    save(p, "u2_book100m", alpha=0.38, off=(6, 9), blur=6)

    p = sheet(630, 416, CREAM, seed=219, grain=10, amp=2.2)
    for x in range(36, 594, 26):
        p.ink([(x, 112), (min(x + 14, 594), 112)], 4.5, STAMP_RED)
    p.text((315, 72), "GOING MARKET RATE CEILING", F("marker", 26), STAMP_RED, anchor="mm")
    p.shape(rrect_pts(44, 160, 586, 368, 12), BLUSH, 2.4, color=STAMP_RED)
    p.text((315, 224), "STANDARDIZED LABOR", F("marker", 28), INK_C, anchor="mm")
    p.text((315, 276), "Just writing code or basic implementation", F("hand", 23), MUTED_C, anchor="mm")
    p.text((315, 326), "Anyone can replace you -> Cut always capped", F("mono", 16), STAMP_RED, anchor="mm")
    save(p, "u2_laborCard", alpha=0.38, off=(6, 9), blur=6)
    make_dim_mask(p, "u2_laborDim")

    p = sheet(470, 286, SAGE, seed=220, grain=10, amp=2.0)
    p.shape(rrect_pts(16, 16, 454, 70, 8), CREAM, 2.2, color=TEAL)
    p.text((235, 43), "01 · REMOVE PAIN & RISK", F("marker", 23), TEAL, anchor="mm")
    p.text((235, 144), "Take away operational", F("hand", 26), INK_C, anchor="mm")
    p.text((235, 184), "headaches & risk of", F("hand", 26), INK_C, anchor="mm")
    p.text((235, 224), "losing money", F("marker", 26), TEAL, anchor="mm")
    save(p, "u2_repack1", alpha=0.36, off=(6, 8), blur=6)

    p = sheet(470, 286, SKY, seed=221, grain=10, amp=2.0)
    p.shape(rrect_pts(16, 16, 454, 70, 8), CREAM, 2.2, color=NAVY_UI)
    p.text((235, 43), "02 · DELIVER THE RESULT", F("marker", 23), NAVY_UI, anchor="mm")
    p.text((235, 144), "Client gets business impact", F("hand", 25), INK_C, anchor="mm")
    p.text((235, 184), "without managing", F("hand", 25), INK_C, anchor="mm")
    p.text((235, 224), "every moving piece", F("marker", 24), NAVY_UI, anchor="mm")
    save(p, "u2_repack2", alpha=0.36, off=(6, 8), blur=6)

    # Move 1: 30% -> 40% 门槛阶梯图 + $0 Added Risk 高光带
    p = sheet(960, 440, CREAM, seed=222, grain=10, amp=2.2)
    p.shape(rrect_pts(18, 18, 942, 74, 8), SAGE, 2.4, color=TEAL)
    p.text((480, 46), "MOVE 01 · FIXED FEE FLAT + SALES THRESHOLD SPLIT", F("marker", 23), INK_C, anchor="mm")
    # 坐标轴
    p.ink([(76, 376), (892, 376)], 3.0, MUTED_C)
    p.ink([(76, 114), (76, 376)], 3.0, MUTED_C)
    # 门槛虚线
    for y in range(114, 376, 20):
        p.ink([(454, y), (454, min(y + 10, 376))], 3.2, CORAL_LINE)
    p.text((454, 102), "SALES THRESHOLD", F("mono", 15), CORAL_LINE, anchor="mm")
    # 30% -> 40% 折线（避开上方文字）
    p.ink([(86, 316), (454, 316), (454, 214), (874, 182)], 7.0, TEAL)
    p.text((266, 282), "30% BASELINE", F("marker", 26), INK_C, anchor="mm")
    p.text((684, 136), "40% ABOVE THRESHOLD", F("marker", 26), TEAL, anchor="mm")
    p.text((266, 404), "Client Building Up", F("mono", 15), MUTED_C, anchor="mm")
    p.text((684, 404), "Client Profitable & Scaling", F("mono", 15), TEAL, anchor="mm")
    save(p, "u2_stepChart", alpha=0.38, off=(6, 9), blur=6)

    p = sheet(360, 128, SAGE, seed=223, grain=8, amp=1.8)
    p.ink(rrect_pts(8, 8, 352, 120, 10), 2.8, TEAL)
    p.text((180, 48), "$0 ADDED RISK", F("marker", 28), TEAL, anchor="mm")
    p.text((180, 90), "Pay nothing extra until profitable", F("mono", 14), INK_C, anchor="mm")
    save(p, "u2_zeroRisk", alpha=0.34, off=(5, 7), blur=5)

    # Move 2: 增长胶带 + CODER -> REVENUE BUILDER + BATNA
    for name, title, sub, fill, stroke, sd in [
        ("u2_grow1", "MARKETING TESTS", "Run acquisition experiments", AMBER_BG, RUST, 224),
        ("u2_grow2", "DORMANT LEADS", "Reactivate old pipeline", SAGE, TEAL, 225),
        ("u2_grow3", "MONTHLY REVENUE", "Own the scoreboard", SKY, NAVY_UI, 226),
    ]:
        p = sheet(304, 168, fill, seed=sd, grain=9, amp=1.9)
        p.ink(rrect_pts(10, 10, 294, 158, 9), 2.2, stroke)
        p.text((152, 66), title, F("marker", 22), INK_C, anchor="mm")
        p.text((152, 114), sub, F("mono", 14), stroke, anchor="mm")
        save(p, name, alpha=0.32, off=(5, 7), blur=5)

    make_stamp("u2_coderOld", "CODER", MUTED_C, 250, 88, 30, seed=227)
    make_stamp("u2_stampRev", "REVENUE BUILDER", STAMP_RED, 410, 96, 30, seed=228)

    p = sheet(620, 110, GOLD, seed=229, grain=10, amp=2.0)
    p.ink(rrect_pts(10, 10, 610, 100, 9), 2.4, col("784814"))
    p.text((310, 38), "SANITY CHECK · KNOW YOUR BATNA", F("marker", 22), INK_C, anchor="mm")
    p.text((310, 74), "Do not blow up a strong partnership over 10%", F("mono", 16), col("5E3810"), anchor="mm")
    save(p, "u2_batna", alpha=0.36, off=(5, 8), blur=6)

    p = sheet(660, 146, SAGE, seed=230, grain=10, amp=2.0)
    p.ink(rrect_pts(10, 10, 650, 136, 9), 2.4, TEAL)
    p.text((330, 44), "ACTUAL STANCE · NO FLATTERY", F("marker", 26), INK_C, anchor="mm")
    p.text((330, 96), "Flags blind spots against a strict bar -> Sharp second opinion", F("mono", 15), TEAL, anchor="mm")
    save(p, "u2_anchorSummary", alpha=0.36, off=(5, 8), blur=6)

    make_principle_card("pcard_01", "01", "STANCE > FLATTERY", "Anchored to real operating principles", "circle", "#F97316", seed=231)

    # 轻巧片中订阅便签 S2
    p = sheet(350, 82, CREAM, seed=232, grain=8, amp=1.8)
    p.ink(rrect_pts(6, 6, 344, 76, 10), 2.4, STAMP_RED)
    p.text((175, 42), "NEXT BREAKDOWN · 1 CLICK", F("marker", 20), STAMP_RED, anchor="mm")
    save(p, "u2_subPill", alpha=0.32, off=(4, 6), blur=5)


# ==================== U3 · James Clear 08:00 排程教练席（P17–P19） ====================
def build_u3():
    make_header("u3_featHead", "2 BUILT-IN GROK BOT FEATURES", 660, 86, 28, NEWS, seed=301)

    p = sheet(430, 196, SAGE, seed=302, grain=10, amp=2.0)
    p.ink(rrect_pts(12, 12, 418, 184, 10), 2.6, TEAL)
    p.text((215, 64), "01 · SCHEDULED ROUTINE", F("marker", 24), TEAL, anchor="mm")
    p.text((215, 126), "Active daily accountability coach", F("hand", 23), INK_C, anchor="mm")
    save(p, "u3_feat1", alpha=0.36, off=(6, 8), blur=6)

    p = sheet(430, 196, SKY, seed=303, grain=10, amp=2.0)
    p.ink(rrect_pts(12, 12, 418, 184, 10), 2.2, NAVY_UI)
    p.text((215, 64), "02 · GROUP CHAT", F("marker", 24), NAVY_UI, anchor="mm")
    p.text((215, 126), "Two opposing experts debate live", F("hand", 23), MUTED_C, anchor="mm")
    save(p, "u3_feat2", alpha=0.32, off=(5, 7), blur=5)

    # James Clear 名片 + Ordinary AI vs. 08:00 Routine 窗
    make_advisor_card(
        "u3_clearCard", "portrait-clear.jpg", 0.08, "#1B6E68", "heart", "#14B8A6",
        "JAMES CLEAR", "Daily Habit Coach", "Atomic Habits",
        "08:00 AM active check-ins", "Environment & tiny steps",
        CREAM, TEAL, seed=304,
    )

    p = sheet(420, 390, CREAM, seed=305, grain=10, amp=2.2)
    p.shape(rrect_pts(18, 18, 402, 70, 8), NEWS, 2.0, color=MUTED_C)
    p.text((210, 44), "ORDINARY AI CHAT", F("marker", 24), MUTED_C, anchor="mm")
    for i, txt in enumerate(["1. Pick a time", "2. Make it obvious", "3. Track streaks", "4. Stay motivated", "5. Reward yourself"]):
        p.text((48, 112 + i * 42), txt, F("mono", 16), MUTED_C, anchor="lm")
    p.shape(rrect_pts(26, 320, 394, 372, 8), BLUSH, 2.0, color=STAMP_RED)
    p.text((210, 346), "CLOSE TAB -> FORGOTTEN DAY 2", F("mono", 15), STAMP_RED, anchor="mm")
    save(p, "u3_ordAI", alpha=0.34, off=(5, 8), blur=6)
    make_dim_mask(p, "u3_ordAIDim")

    p = sheet(510, 90, GOLD, seed=306, grain=9, amp=1.8)
    p.ink(rrect_pts(8, 8, 502, 82, 8), 2.4, TEAL)
    p.text((255, 45), "DAILY ROUTINE · 08:00 AM ACTIVE PING", F("marker", 22), INK_C, anchor="mm")
    save(p, "u3_alarm0800", alpha=0.36, off=(5, 7), blur=5)

    make_mac_window(
        "u3_clearWin", 560, 412, "James Clear Bot · 08:00 Daily",
        [
            ("tag", "08:00 AM DAILY ROUTINE · MESSAGES YOU FIRST", "#FEF3C7", "#F59E0B", "#92400E"),
            ("bot", "Morning — did you read today?", "#ECFDF5", "#6EE7B7", "#065F46"),
            ("bot", "✓ Tweak your environment (book on desk)", "#F1F5F9", "#CBD5E1", "#26231F"),
            ("bot", "✓ Shrink the next step to 2 minutes", "#F1F5F9", "#CBD5E1", "#26231F"),
        ],
        bot_shape="heart", bot_color="#14B8A6",
    )
    make_principle_card("pcard_02", "02", "ACTIVE COACH > SEARCH BOX", "Scheduled routines check your reps daily", "heart", "#14B8A6", seed=307)


# ==================== U4 · Hormozi vs. Naval 圆桌辩论席（P20–P27） ====================
def build_u4():
    make_header("u4_header", "EXTENSION 02 · TWO-EXPERT DEBATE ROOM", 760, 86, 27, NEWS, seed=401)

    p = sheet(450, 310, AMBER_BG, seed=402, grain=10, amp=2.2)
    p.shape(rrect_pts(16, 16, 434, 70, 8), CREAM, 2.2, color=RUST)
    p.text((225, 43), "OPTION A · CUSTOM CLIENT", F("marker", 22), RUST, anchor="mm")
    p.text((42, 128), "+ Solid upfront deposit", F("hand", 24), TEAL, anchor="lm")
    p.text((42, 178), "+ Quick cash flow now", F("hand", 24), TEAL, anchor="lm")
    p.text((42, 236), "- Eats up your calendar", F("hand", 24), STAMP_RED, anchor="lm")
    save(p, "u4_optA", alpha=0.36, off=(6, 8), blur=6)
    make_dim_mask(p, "u4_optADim")

    p = sheet(450, 310, SKY, seed=403, grain=10, amp=2.2)
    p.shape(rrect_pts(16, 16, 434, 70, 8), CREAM, 2.2, color=NAVY_UI)
    p.text((225, 43), "OPTION B · OWN AI PRODUCT", F("marker", 22), NAVY_UI, anchor="mm")
    p.text((42, 128), "- $0 instant money", F("hand", 24), STAMP_RED, anchor="lm")
    p.text((42, 178), "+ Way more upside", F("hand", 24), TEAL, anchor="lm")
    p.text((42, 236), "+ Scales if it takes off", F("hand", 24), TEAL, anchor="lm")
    save(p, "u4_optB", alpha=0.36, off=(6, 8), blur=6)

    p = Pic(110, 110, seed=404)
    p.shape(rrect_pts(10, 10, 100, 100, 45), STAMP_RED, 3.0, color=INK_C)
    p.text((55, 57), "VS", F("marker", 34), CREAM, anchor="mm")
    save(p, "u4_vsBadge", alpha=0.32, off=(4, 6), blur=5)

    # 群聊双专家窗口（含 Hormozi + Naval 真实彩照头像与官方 Grok Bot 角标！）
    make_mac_window(
        "u4_gcWin", 980, 460, "Grok Bot Group Chat · Option A vs. Option B",
        [
            ("tag", "Topic: Custom Client Project (Option A) vs. Independent AI Product (Option B)", "#FEF3C7", "#F59E0B", "#78350F"),
        ],
        bot_shape="circle", bot_color="#F97316",
    )
    # 单独两枚高质量大头像贴纸（直接复用 6 位真人彩照 + 放大官方角标）
    med_h = make_expert_medallion("portrait-hormozi.jpg", 0.50, "#D97757", "circle", "#F97316", size=290)
    med_h.save(OUT / "u4_hormoziMed.png")
    med_n = make_expert_medallion("portrait-naval.jpg", 0.15, "#1B6E68", "blob4", "#FFFFFF", size=290)
    med_n.save(OUT / "u4_navalMed.png")

    p = sheet(540, 260, AMBER_BG, seed=405, grain=9, amp=2.0)
    p.ink(rrect_pts(10, 10, 530, 250, 12), 2.5, RUST)
    p.text((30, 42), "HORMOZI BOT · BACK OPTION A (WITH GUARDRAILS)", F("mono", 15), RUST, anchor="lm")
    p.text((30, 96), "Paying client = cheapest market validation", F("hand", 23), INK_C, anchor="lm")
    p.text((30, 142), "1. Fund product  2. Cap hours  3. Reuse pieces", F("mono", 15), TEAL, anchor="lm")
    p.text((30, 198), "Building alone in a vacuum costs way more!", F("hand", 22), STAMP_RED, anchor="lm")
    save(p, "u4_hBubble1", alpha=0.34, off=(5, 7), blur=5)
    make_dim_mask(p, "u4_hBubble1Dim")

    p = sheet(540, 260, SKY, seed=406, grain=9, amp=2.0)
    p.ink(rrect_pts(10, 10, 530, 250, 12), 2.5, NAVY_UI)
    p.text((30, 42), "NAVAL BOT · PUSHBACK (LEVERAGE RULE)", F("mono", 15), NAVY_UI, anchor="lm")
    p.text((30, 96), "Custom work = still renting your hours", F("hand", 23), INK_C, anchor="lm")
    p.text((30, 142), "Project ends -> stops paying while you sleep", F("mono", 15), STAMP_RED, anchor="lm")
    p.text((30, 198), "Own code & media that scales without permission", F("hand", 22), TEAL, anchor="lm")
    save(p, "u4_nBubble1", alpha=0.34, off=(5, 7), blur=5)

    p = sheet(440, 104, BLUSH, seed=407, grain=9, amp=1.9)
    p.ink(rrect_pts(8, 8, 432, 96, 10), 2.6, STAMP_RED)
    p.text((220, 38), "HORMOZI FIRES BACK:", F("mono", 15), STAMP_RED, anchor="mm")
    p.text((220, 72), "\"Way too idealistic without traffic!\"", F("hand", 22), INK_C, anchor="mm")
    save(p, "u4_clashBubble", alpha=0.36, off=(5, 7), blur=5)

    p = sheet(540, 94, NEWS, seed=408, grain=10, amp=2.0)
    p.ink(rrect_pts(8, 8, 532, 86, 8), 2.2, MUTED_C)
    p.text((270, 48), "CHOOSE OPTION A OR OPTION B?", F("marker", 25), MUTED_C, anchor="mm")
    save(p, "u4_abBanner", alpha=0.32, off=(5, 7), blur=5)

    make_principle_card("pcard_03", "03", "WHAT STAYS YOURS?", "Reputation + reusable building blocks -> asset", "blob4", "#FFFFFF", seed=409)

    for name, title, sub, fill, stroke, sd in [
        ("u4_repBlock", "REAL REPUTATION", "Proof & trust you keep", SAGE, TEAL, 410),
        ("u4_reuseBlock", "REUSABLE BLOCKS", "Code modules -> own product", SKY, NAVY_UI, 411),
    ]:
        p = sheet(350, 118, fill, seed=sd, grain=9, amp=1.9)
        p.ink(rrect_pts(8, 8, 342, 110, 8), 2.2, stroke)
        p.text((175, 44), title, F("marker", 23), INK_C, anchor="mm")
        p.text((175, 82), sub, F("mono", 15), stroke, anchor="mm")
        save(p, name, alpha=0.32, off=(5, 7), blur=5)

    # 额度消耗油表 Token Burn Gauge
    p = sheet(540, 290, CREAM, seed=412, grain=10, amp=2.2)
    p.shape(rrect_pts(16, 16, 524, 70, 8), BLUSH, 2.4, color=STAMP_RED)
    p.text((270, 43), "REAL CATCH · USAGE LIMITS", F("marker", 24), STAMP_RED, anchor="mm")
    p.text((270, 114), "Every bot re-reads the entire thread!", F("hand", 24), INK_C, anchor="mm")
    # 油表槽（红低电量条）
    p.shape(rrect_pts(44, 152, 496, 206, 10), NEWS, 2.4, color=INK_C)
    p.shape(rrect_pts(50, 158, 174, 200, 7), STAMP_RED, 1.5, color=STAMP_RED)
    p.text((334, 179), "BURNING FAST!", F("mono", 19), STAMP_RED, anchor="mm")
    p.text((270, 246), "Keep debates tight if watching budget", F("mono", 16), MUTED_C, anchor="mm")
    save(p, "u4_tokenGauge", alpha=0.38, off=(6, 9), blur=6)
    make_stamp("u4_stampCap", "CAP: 2 ROUNDS + SUMMARY", STAMP_RED, 430, 92, 24, seed=413)


# ==================== U5 · 挑人三闸门、三大师名片与红章警戒墙（P28–P35） ====================
def build_u5():
    make_header("u5_gatesHead", "3 RULES TO PICK THE RIGHT EXPERTS", 740, 86, 28, NEWS, seed=501)
    # 共享牛皮纸检票底板（托住三道检票门卡，消除站内留白并强化纸压纸层次）
    p = sheet(1040, 386, KRAFT, seed=500, grain=13, amp=2.6)
    p.ink(rrect_pts(14, 14, 1026, 372, 12), 2.2, col("7A5C38"))
    for lx, tag in [(26, "SLOT 01 · FOOTPRINT"), (362, "SLOT 02 · SYSTEM"), (698, "SLOT 03 · WORLDVIEW")]:
        p.ink(rrect_pts(lx, 26, lx + 316, 358, 10), 1.8, col("8E6E46"), dash=(10, 7))
        p.text((lx + 158, 44), tag, F("mono", 12), col("6E5232"), anchor="mm")
    save(p, "u5_gatesMat", alpha=0.40, off=(7, 10), blur=7)

    p = sheet(310, 104, BLUSH, seed=502, grain=9, amp=1.9)
    p.ink(rrect_pts(8, 8, 302, 96, 8), 2.4, STAMP_RED)
    p.text((155, 52), "NOISY CARTOON ×", F("marker", 24), STAMP_RED, anchor="mm")
    save(p, "u5_cartoon", alpha=0.32, off=(4, 6), blur=5)

    for name, num, title, b1, b2, fill, stroke, sd in [
        ("u5_gate1", "RULE 01 · PASS", "DEEP PUBLIC FOOTPRINT", "Books, interviews, videos", "Not just viral quotes", SAGE, TEAL, 503),
        ("u5_gate2", "RULE 02 · PASS", "TEACHABLE SYSTEM", "Explicit clear frameworks", "Not vague inspiration", SKY, NAVY_UI, 504),
        ("u5_gate3", "RULE 03 · PASS", "RESPECT WORLDVIEW", "Chat a few rounds first", "Or advice feels like static", GOLD, col("784814"), 505),
    ]:
        p = sheet(316, 336, fill, seed=sd, grain=10, amp=2.0)
        p.shape(rrect_pts(14, 14, 302, 66, 8), CREAM, 2.2, color=stroke)
        p.text((158, 40), num, F("mono", 16), stroke, anchor="mm")
        p.text((158, 132), title, F("marker", 21), INK_C, anchor="mm")
        p.ink([(34, 168), (282, 168)], 2.0, stroke)
        p.text((158, 222), b1, F("hand", 22), INK_C, anchor="mm")
        p.text((158, 272), b2, F("mono", 14), stroke, anchor="mm")
        save(p, name, alpha=0.36, off=(6, 8), blur=6)

    make_header("u5_benchHead", "READY-TO-USE STARTING BENCH (3/3 PASS)", 760, 84, 26, SAGE, seed=506)

    # 三位现成高能大师真人名片（Chris Voss / Charlie Munger / Ray Dalio）
    make_advisor_card(
        "u5_vossCard", "portrait-voss.jpg", 0.14, "#2A4D7A", "flower", "#3B82F6",
        "CHRIS VOSS", "Negotiation", "Never Split the Difference",
        "Name hidden fear first", "Calm calibrated questions",
        SKY, NAVY_UI, seed=507,
    )
    make_advisor_card(
        "u5_mungerCard", "portrait-munger.jpg", 0.12, "#B95835", "egg", "#F59E0B",
        "CHARLIE MUNGER", "High-Stakes Decisions", "Inversion Habit",
        "List every way to fail", "Dodge avoidable disasters",
        AMBER_BG, RUST, seed=508,
    )
    make_advisor_card(
        "u5_dalioCard", "portrait-dalio.jpg", 0.14, "#1B6E68", "circle", "#14B8A6",
        "RAY DALIO", "Post-Mortems", "Principles",
        "Messy lessons -> clear rules", "Sharpen your own playbook",
        SAGE, TEAL, seed=509,
    )

    # 红章边界与双栏警戒墙
    p = sheet(920, 210, BLUSH, seed=510, grain=10, amp=2.2)
    p.ink(rrect_pts(14, 14, 906, 196, 10), 2.8, STAMP_RED)
    p.text((460, 62), "BOUNDARY: APPROXIMATION IS NOT REAL PERSON", F("marker", 25), STAMP_RED, anchor="mm")
    p.text((460, 118), "Never a substitute for licensed legal, medical, or financial advice", F("hand", 23), INK_C, anchor="mm")
    p.text((460, 162), "Built from public material -> fast, high-grade second opinion", F("mono", 16), TEAL, anchor="mm")
    save(p, "u5_approxCard", alpha=0.38, off=(6, 9), blur=6)

    make_stamp("u5_stampSecond", "HIGH-GRADE SECOND OPINION", NAVY_UI, 460, 88, 24, seed=511)

    p = sheet(454, 300, SKY, seed=512, grain=10, amp=2.0)
    p.shape(rrect_pts(16, 16, 438, 68, 8), CREAM, 2.2, color=NAVY_UI)
    p.text((227, 42), "WANT A SECOND OPINION?", F("marker", 22), NAVY_UI, anchor="mm")
    p.text((227, 138), "Use an Expert Bot", F("marker", 28), INK_C, anchor="mm")
    p.text((227, 196), "Challenge your own bias", F("hand", 23), MUTED_C, anchor="mm")
    p.text((227, 244), "Step outside comfort zone", F("mono", 15), NAVY_UI, anchor="mm")
    save(p, "u5_wallLeft", alpha=0.36, off=(6, 8), blur=6)

    p = sheet(466, 300, BLUSH, seed=513, grain=10, amp=2.0)
    p.shape(rrect_pts(16, 16, 450, 68, 8), CREAM, 2.4, color=STAMP_RED)
    p.text((233, 42), "STRICT OWN RULES?", F("marker", 22), STAMP_RED, anchor="mm")
    p.text((233, 132), "DO NOT FORCE A CELEBRITY", F("marker", 23), STAMP_RED, anchor="mm")
    p.text((233, 186), "Persona grabs the steering wheel", F("hand", 22), INK_C, anchor="mm")
    p.text((233, 238), "Write your own rules line by line", F("mono", 15), TEAL, anchor="mm")
    save(p, "u5_wallRight", alpha=0.36, off=(6, 8), blur=6)

    make_stamp("u5_stampCustom", "CUSTOM BOT ONLY", STAMP_RED, 340, 86, 26, seed=514)
    make_principle_card("pcard_04", "04", "RULES FIRST, PERSONA SECOND", "Strict execution -> dedicated custom bot", "flower", "#3B82F6", seed=515)


# ==================== U6 · Evian 哲学双阶梯标尺（同图换变量，P36–P41） ====================
def build_u6():
    make_header("u6_wf2Head", "WORKFLOW 02 · PERSONAL TASTE BOT", 700, 86, 28, BLUSH, seed=601)

    p = sheet(430, 350, BLUSH, seed=602, grain=10, amp=2.2)
    p.shape(rrect_pts(16, 16, 414, 70, 8), CREAM, 2.2, color=PINK_UI)
    p.text((215, 43), "GIFT CURATOR BOT", F("marker", 24), PINK_UI, anchor="mm")
    p.text((215, 294), "Birthday · Holiday · Client", F("mono", 17), INK_C, anchor="mm")
    img = save(p, "u6_giftBotCard", alpha=0.36, off=(6, 8), blur=6)
    gbot = sticker_wrap(draw_grok_bot("blob4", "#EC4899", size=280, gift=True), rim_px=7, shadow_alpha=74)
    img.alpha_composite(gbot, (int((215 + 24) * 2 - gbot.width / 2), int((176 + 24) * 2 - gbot.height / 2)))
    img.save(OUT / "u6_giftBotCard.png")

    # $2 咖啡 vs. $2 冰镇 Evian 故事对比卡
    p = sheet(420, 340, NEWS, seed=603, grain=10, amp=2.2)
    p.shape(rrect_pts(16, 16, 404, 68, 8), CREAM, 2.0, color=MUTED_C)
    p.text((210, 42), "$2 CONVENIENCE COFFEE", F("marker", 22), MUTED_C, anchor="mm")
    # 简笔咖啡纸杯
    p.shape([(164, 108), (256, 108), (242, 224), (178, 224)], col("DFD4C2"), 2.6, color=INK_C)
    p.shape(rrect_pts(154, 94, 266, 112, 4), CREAM, 2.2, color=INK_C)
    p.shape([(170, 146), (250, 146), (246, 186), (174, 186)], KRAFT, 2.0, color=INK_C)
    p.text((210, 262), "\"Thanks...\" (polite)", F("hand", 23), MUTED_C, anchor="mm")
    p.text((210, 302), "Forgotten 5 minutes later", F("mono", 15), STAMP_RED, anchor="mm")
    save(p, "u6_coffeeCard", alpha=0.34, off=(5, 8), blur=6)
    make_dim_mask(p, "u6_coffeeDim")

    p = sheet(440, 340, SKY, seed=604, grain=10, amp=2.2)
    p.shape(rrect_pts(16, 16, 424, 68, 8), CREAM, 2.4, color=TEAL)
    p.text((220, 42), "$2 CHILLED EVIAN", F("marker", 24), TEAL, anchor="mm")
    # 冰镇 Evian 矿泉水瓶
    p.shape(rrect_pts(200, 94, 240, 112, 3), col("D95C7A"), 2.0, color=INK_C)
    p.shape([(204, 112), (236, 112), (254, 148), (254, 232), (186, 232), (186, 148)], CREAM, 2.8, color=INK_C)
    p.shape(rrect_pts(192, 168), 0, CREAM) if False else None
    p.shape(rrect_pts(192, 164, 248, 204, 4), BLUSH, 1.8, color=col("D95C7A"))
    p.ink([(198, 190), (210, 176), (220, 186), (230, 174), (242, 190)], 2.4, col("D95C7A"))
    p.text((220, 266), "Whole impression flips!", F("marker", 23), INK_C, anchor="mm")
    p.text((220, 304), "Attentive & remarkably thoughtful", F("mono", 15), TEAL, anchor="mm")
    save(p, "u6_evianCard", alpha=0.38, off=(6, 9), blur=6)

    # 核心双阶梯标尺底座 + 两组可热替换的左右梯层（同图换变量！）
    p = sheet(1020, 460, CREAM, seed=605, grain=10, amp=2.2)
    p.shape(rrect_pts(18, 18, 1002, 72, 8), NEWS, 2.2, color=INK_C)
    p.text((510, 45), "THE EVIAN LADDER · SAME BUDGET, DIFFERENT CEILING", F("marker", 23), INK_C, anchor="mm")
    save(p, "u6_rulerBase", alpha=0.38, off=(6, 9), blur=6)

    # 左梯 A: Coffee
    p = sheet(350, 340, CREAM, seed=606, grain=8, amp=1.6)
    p.text((175, 22), "BIG CATEGORY: COFFEE", F("marker", 21), MUTED_C, anchor="mm")
    for idx, (lbl, bg, bc) in enumerate([
        ("Specialty Craft", col("EFE9D8"), MUTED_C),
        ("Cafe Chain", col("F4EEE2"), MUTED_C),
        ("Convenience Coffee", BLUSH, STAMP_RED),
    ]):
        y = 50 + idx * 94
        p.shape(rrect_pts(14, y, 336, y + 78, 8), bg, 2.4 if idx == 2 else 1.8, color=bc)
        p.text((175, y + 39), lbl, F("hand", 24), STAMP_RED if idx == 2 else INK_C, anchor="mm")
    save(p, "u6_leftCoffee", alpha=0.20, off=(3, 5), blur=4)

    # 右梯 A: Bottled Water (Evian Ceiling)
    p = sheet(350, 340, CREAM, seed=607, grain=8, amp=1.6)
    p.text((175, 22), "TINY CATEGORY: WATER", F("marker", 21), TEAL, anchor="mm")
    for idx, (lbl, bg, bc) in enumerate([
        ("Evian · TOP CEILING", SAGE, TEAL),
        ("Imported Water", SKY, MUTED_C),
        ("Standard Water", col("F2F0E8"), MUTED_C),
    ]):
        y = 50 + idx * 94
        p.shape(rrect_pts(14, y, 336, y + 78, 8), bg, 2.8 if idx == 0 else 1.8, color=bc)
        p.text((175, y + 39), lbl, F("marker" if idx == 0 else "hand", 22), TEAL if idx == 0 else INK_C, anchor="mm")
    save(p, "u6_rightWater", alpha=0.20, off=(3, 5), blur=4)

    # 中央预算连接桥 $2 vs $15-$30
    for name, label, sd in [("u6_budget2", "SAME $2", 608), ("u6_budget1530", "SAME $15–30", 609)]:
        p = Pic(210, 74, seed=sd)
        p.shape(rrect_pts(8, 8, 202, 66, 10), GOLD, 2.8, color=INK_C)
        p.text((105, 38), label, F("marker", 24), INK_C, anchor="mm")
        save(p, name, alpha=0.30, off=(4, 6), blur=4)

    p = sheet(960, 72, GOLD, seed=610, grain=9, amp=1.8)
    p.ink(rrect_pts(8, 8, 952, 64, 8), 2.4, col("784814"))
    p.text((480, 37), "RULE: TOP OF A TINY SUB-CATEGORY  >  AVERAGE OF A BIG ONE", F("marker", 22), INK_C, anchor="mm")
    save(p, "u6_evianRule", alpha=0.34, off=(5, 7), blur=5)

    # 实战 Brief 卡 + 左梯 B (Pickleball Main Gear) + 右梯 B (Carbon Fiber Paddle Eraser)
    p = sheet(960, 82, BLUSH, seed=611, grain=9, amp=1.8)
    p.ink(rrect_pts(8, 8, 952, 74, 8), 2.2, PINK_UI)
    p.text((480, 42), "REAL BRIEF: Departing Coworker · Low Profile · Pickleball · $15–$30", F("mono", 18), INK_C, anchor="mm")
    save(p, "u6_briefCard", alpha=0.34, off=(5, 7), blur=5)

    p = sheet(350, 340, CREAM, seed=612, grain=8, amp=1.6)
    p.text((175, 22), "BIG CATEGORY: MAIN GEAR", F("marker", 20), STAMP_RED, anchor="mm")
    for idx, lbl in enumerate(["× Paddle ($25 cheap)", "× Court Shoes", "× Gym Towel"]):
        y = 50 + idx * 94
        p.shape(rrect_pts(14, y, 336, y + 78, 8), BLUSH, 2.2, color=STAMP_RED)
        p.text((175, y + 39), lbl, F("hand", 23), STAMP_RED, anchor="mm")
    save(p, "u6_leftPickle", alpha=0.22, off=(3, 5), blur=4)

    make_stamp("u6_stampNoMain", "NO MAIN GEAR", STAMP_RED, 290, 82, 26, seed=613)

    p = sheet(370, 340, CREAM, seed=614, grain=8, amp=1.6)
    p.text((185, 22), "MICRO-NICHE: CARE TOOL", F("marker", 20), TEAL, anchor="mm")
    p.shape(rrect_pts(12, 50, 358, 178, 10), GOLD, 2.8, color=INK_C)
    p.text((185, 86), "FLAGSHIP TOP BRAND", F("mono", 15), col("784814"), anchor="mm")
    p.text((185, 126), "CARBON FIBER", F("marker", 23), INK_C, anchor="mm")
    p.text((185, 158), "PADDLE ERASER", F("marker", 23), TEAL, anchor="mm")
    p.shape(rrect_pts(12, 196, 358, 326, 10), SAGE, 2.2, color=TEAL)
    p.text((185, 240), "Unexpected · Useful", F("hand", 24), INK_C, anchor="mm")
    p.text((185, 286), "Unmistakably thoughtful", F("mono", 15), TEAL, anchor="mm")
    save(p, "u6_rightEraser", alpha=0.26, off=(4, 6), blur=5)

    make_principle_card("pcard_05", "05", "TOP OF A TINY CATEGORY", "Encode personal taste with the Evian ladder", "blob4", "#EC4899", seed=615)


# ==================== U7 · 中央原则档案盒与马蹄桌全景收束（P42–P44） ====================
def build_u7():
    p = sheet(720, 84, NEWS, seed=701, grain=10, amp=2.0)
    p.ink(rrect_pts(8, 8, 712, 76, 8), 2.0, MUTED_C)
    p.text((360, 43), "SAME AI MODELS & FEATURES · TOOL IS NOT THE EDGE", F("marker", 22), MUTED_C, anchor="mm")
    save(p, "u7_sameModelDim", alpha=0.28, off=(4, 6), blur=5)

    p = sheet(660, 128, GOLD, seed=702, grain=11, amp=2.2)
    p.ink(rrect_pts(10, 10, 650, 118, 10), 2.8, col("784814"))
    p.text((330, 46), "CENTRAL PRINCIPLE ARCHIVE BOX", F("marker", 27), INK_C, anchor="mm")
    p.text((330, 90), "What separates your setup = thinking principles inside", F("mono", 16), col("5E3810"), anchor="mm")
    save(p, "u7_archiveBox", alpha=0.38, off=(6, 9), blur=6)

    p = sheet(440, 290, BLUSH, seed=703, grain=10, amp=2.2)
    p.ink(rrect_pts(12, 12, 428, 278, 10), 2.4, STAMP_RED)
    p.text((220, 64), "BOOKS & MENTAL MODELS", F("marker", 22), INK_C, anchor="mm")
    p.text((220, 128), "Inspired for a weekend", F("hand", 24), MUTED_C, anchor="mm")
    p.text((220, 184), "-- 2 weeks later --", F("mono", 16), STAMP_RED, anchor="mm")
    p.text((220, 236), "Back to old habits", F("marker", 24), STAMP_RED, anchor="mm")
    save(p, "u7_booksForget", alpha=0.34, off=(5, 8), blur=6)

    make_stamp("u7_stampOnDuty", "STAY ON DUTY · 24/7", TEAL, 390, 90, 27, seed=704)

    p = sheet(430, 290, NEWS, seed=705, grain=10, amp=2.2)
    p.ink(rrect_pts(12, 12, 418, 278, 10), 2.2, MUTED_C)
    p.text((215, 92), "CLEVER PROMPT", F("marker", 28), MUTED_C, anchor="mm")
    p.text((215, 138), "TRICKS", F("marker", 28), MUTED_C, anchor="mm")
    p.text((215, 214), "Go stale in a few months", F("mono", 16), STAMP_RED, anchor="mm")
    save(p, "u7_tricksNote", alpha=0.32, off=(5, 7), blur=5)

    p = sheet(510, 290, SAGE, seed=706, grain=10, amp=2.2)
    p.ink(rrect_pts(12, 12, 498, 278, 10), 2.6, TEAL)
    p.text((255, 58), "CLEAR PRINCIPLES COMPOUND", F("marker", 23), TEAL, anchor="mm")
    p.ink([(54, 224), (168, 206), (294, 152), (446, 94)], 6.5, TEAL)
    p.text((255, 246), "-> YOUR OWN PRIVATE AI TEAM", F("marker", 23), INK_C, anchor="mm")
    save(p, "u7_compoundCard", alpha=0.38, off=(6, 9), blur=6)

    p = sheet(860, 134, GOLD, seed=707, grain=11, amp=2.2)
    p.ink(rrect_pts(10, 10, 850, 124, 10), 2.6, col("784814"))
    p.text((430, 44), "5-MINUTE FIRST STEP TODAY", F("marker", 26), INK_C, anchor="mm")
    p.text((430, 92), "1 Rule You Keep Forgetting  ->  1 Bot  ->  1 Real Decision This Week", F("mono", 17), col("4A3516"), anchor="mm")
    save(p, "u7_fiveMinCard", alpha=0.38, off=(6, 9), blur=6)


def build_accents():
    """6 枚轻量手帐角标贴片（供长段落紧贴卡片外角做自然节奏点缀，不遮挡文字）。"""
    import math
    ORANGE = col("E86A2C")

    def circle_pts(cx, cy, rx, ry, n=28):
        return [(cx + rx * math.cos(2 * math.pi * i / n), cy + ry * math.sin(2 * math.pi * i / n)) for i in range(n)]

    # 1. 橙色圆图钉贴纸
    p = Pic(52, 52, seed=801)
    pts = circle_pts(26, 26, 17, 17)
    p.fill(pts, ORANGE)
    p.ink(pts + [pts[0]], 2.4, col("8E3B16"))
    p.fill(circle_pts(21, 21, 5, 4, 16), (255, 255, 255, 135))
    save(p, "acc_pin_orange", alpha=0.28, off=(3, 4), blur=4)

    # 2. 蓝绿对勾圆印贴纸
    p = Pic(52, 52, seed=802)
    pts = circle_pts(26, 26, 18, 18)
    p.fill(pts, SAGE)
    p.ink(pts + [pts[0]], 2.4, TEAL)
    p.ink([(17, 26), (23, 33), (36, 19)], 3.4, TEAL)
    save(p, "acc_pin_teal", alpha=0.28, off=(3, 4), blur=4)

    # 3. 暖金高亮星标贴片
    p = Pic(56, 56, seed=803)
    pts = []
    for k in range(10):
        ang = -math.pi / 2 + k * math.pi / 5
        r = 19 if k % 2 == 0 else 9
        pts.append((28 + r * math.cos(ang), 28 + r * math.sin(ang)))
    p.fill(pts, GOLD)
    p.ink(pts + [pts[0]], 2.2, col("8A5A16"))
    save(p, "acc_pin_gold", alpha=0.28, off=(3, 4), blur=4)

    # 4. 迷你斜贴和纸胶带角标
    p = sheet(78, 30, col("E4C98B"), seed=804, grain=7, amp=1.6)
    p.ink([(10, 15), (68, 15)], 1.6, col("B29155"))
    save(p, "acc_tape_tab", alpha=0.18, off=(2, 3), blur=3)

    # 5. 手绘墨水着重闪点贴片
    p = Pic(54, 54, seed=805)
    p.ink([(27, 8), (27, 20)], 3.2, ORANGE)
    p.ink([(11, 14), (20, 23)], 3.0, ORANGE)
    p.ink([(43, 14), (34, 23)], 3.0, ORANGE)
    p.ink([(8, 28), (19, 28)], 2.8, TEAL)
    p.ink([(46, 28), (35, 28)], 2.8, TEAL)
    save(p, "acc_spark_tick", alpha=0.14, off=(1, 2), blur=2)

    # 6. 迷你手帐箭头折角贴
    p = Pic(62, 42, seed=806)
    pts = [(6, 10), (42, 10), (56, 21), (42, 32), (6, 32)]
    p.fill(pts, CREAM)
    p.ink(pts + [pts[0]], 2.2, TEAL)
    p.ink([(14, 21), (42, 21)], 2.4, TEAL)
    p.ink([(36, 15), (44, 21), (36, 27)], 2.4, TEAL)
    save(p, "acc_arrow_tag", alpha=0.26, off=(3, 4), blur=3)


def make_all():
    A.make()
    build_u1_extra()
    build_u2()
    build_u3()
    build_u4()
    build_u5()
    build_u6()
    build_u7()
    build_accents()
    cnt = len(list(OUT.glob("*.png")))
    print(f"Generated ALL ep12 full-episode 2x assets cleanly ({cnt} PNGs in {OUT}).")


if __name__ == "__main__":
    make_all()
