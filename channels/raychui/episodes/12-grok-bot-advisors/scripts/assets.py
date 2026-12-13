"""第 12 期《私人智囊团会议桌》定调小样与关键帧手帐贴图（2x 高清输出）。
严格遵守 手帐材质规范 T1–T8 / P1–P9、主编红线 R4/R11/R14/R15/R16：
- T1: 手帐字与墨线用 #26231F，不铺纯黑块
- T4: 保留自然彩色设计（牛皮纸、米白、鼠尾草绿、暖金黄铜、天蓝、珊瑚线），不洗灰
- T6: #D97757 珊瑚色只做手绘线与小点缀，不铺大底块
- T7: 主角卡底下垫撕边牛皮纸 #D3B68A
- T8: 标题条/标签用新闻纸 #EFE9D8 + Permanent Marker 中黑大写
- R15: 写实应用窗口左上角清晰呈现红(#FF5F57)/黄(#FFBD2E)/绿(#28C840)三点，右上角标 Illustration
"""
from pathlib import Path
import math
import random
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

EP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(EP.parents[1] / "parts"))
from paperkit.drawing import Pic, F, INK, MUTED, CARD, paper_card, shadow, rrect_pts  # noqa: E402
from paperkit.media import root  # noqa: E402

OUT = root() / "episodes" / EP.name / "assets"
OUT.mkdir(parents=True, exist_ok=True)


def col(h):
    return tuple(bytes.fromhex(h)) + (255,)


# 频道自然手帐色盘（T1 / T4 / T7 / T8）
INK_C = col("26231F")      # T1 中黑墨色
MUTED_C = col("6B645C")    # 暖灰次文字
CREAM = col("FAF5E8")      # 米白纸
NEWS = col("EFE9D8")       # T8 新闻纸
KRAFT = col("D3B68A")      # T7 主角牛皮垫纸
KRAFT_LT = col("E9D7B9")   # 浅牛皮便签
SAGE = col("CFE3D5")       # 鼠尾草绿卡
SKY = col("D7E6F2")        # 柔和天蓝（Evian / 顾问色）
BLUSH = col("F5DFD6")      # 浅暖粉（工作流 2 衬纸）
GOLD = col("F2C85B")       # 暖黄铜/金徽章
TEAL = col("1B6E68")       # 深青绿强调
NAVY_UI = col("2A4D7A")    # 界面深蓝强调（仅用于界面/徽章，守 T1）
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
    """生成与原卡片逐像素同轮廓的压暗叠层（投影不参与压暗）。"""
    m = pic.out()
    dim = Image.new("RGBA", (m.width + 96, m.height + 96), (0, 0, 0, 0))
    dim.paste(tint, (48, 48, 48 + m.width, 48 + m.height), m.getchannel("A"))
    dim.save(OUT / f"{name}.png")


def sheet(w, h, fill=CREAM, seed=12, grain=10, amp=2.2):
    p = Pic(w, h, seed=seed)
    paper_card(p, w, h, fill, grain=grain, amp=amp)
    return p


def add_tape_patch(img, cx, cy, angle=-8, w=132, h=34, color=(232, 200, 134, 172)):
    """在 2x RGBA 图上贴一条半透明带齿边手帐胶带（F1）。"""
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


def make_graph_paper():
    """温暖米白实验室手帐方格底纸（1440×960 无缝平铺）。"""
    w, h = 1440, 960
    rng = np.random.default_rng(120)
    base = np.zeros((h, w, 3), dtype=np.float32)
    base[:, :, 0] = 247.0
    base[:, :, 1] = 242.0
    base[:, :, 2] = 231.0
    # 细微纸纤维颗粒
    n1 = rng.normal(0, 2.2, (h, w, 1)).astype(np.float32)
    base = np.clip(base + n1, 0, 255).astype(np.uint8)
    im = Image.fromarray(base, "RGB")
    d = ImageDraw.Draw(im)
    minor = (231, 224, 210)
    major = (218, 210, 194)
    for x in range(0, w, 40):
        d.line([(x, 0), (x, h)], fill=major if x % 200 == 0 else minor, width=1)
    for y in range(0, h, 40):
        d.line([(0, y), (w, y)], fill=major if y % 200 == 0 else minor, width=1)
    im.save(OUT / "graphPaper.png")


def make_props():
    # 回形针（F2）
    p = Pic(64, 150, seed=1)
    p.ink([(14, 96), (13, 28), (22, 12), (42, 10), (52, 24), (53, 122),
           (42, 138), (27, 138), (19, 122), (20, 42), (30, 31), (40, 41), (40, 108)], 5.5, MUTED_C)
    save(p, "paperclip", alpha=0.28, off=(3, 5), blur=4)

    # 长尾夹（F3）
    p = Pic(106, 118, seed=2)
    for dx in (0, 4):
        p.ink([(28 + dx, 58), (22 + dx, 18), (36 + dx, 7), (66 + dx, 10), (72 + dx, 64)], 4.5, MUTED_C)
    p.shape([(8, 56), (98, 56), (86, 106), (20, 106)], INK_C, 3)
    p.ink([(26, 68), (80, 67)], 3.5, CREAM)
    save(p, "binderClip", alpha=0.32, off=(4, 6), blur=5)


def make_station1_entrance():
    """Station 1（P01–P02）：席位入口骨架 + 双卡对比 + 原则底座。"""
    # 1. 第 0 帧骨架 A：桌面浅牛皮会议垫（宽框留空，让第 0 帧有清晰结构又不堆满，守 V01/R5）
    p = sheet(1160, 560, KRAFT, seed=11, grain=14, amp=2.6)
    p.ink(rrect_pts(16, 16, 1144, 544, 14), 2.5, (148, 116, 76, 180))
    # 左侧与右侧虚线空席位槽（在垫纸上标出明确结构，内容随口播填入）
    for bx, label in ((54, "SEAT 01 · DEFAULT"), (606, "SEAT 02 · ADVISORY BOARD")):
        # 虚线框
        x0, y0, x1, y1 = bx, 72, bx + 498, 424
        for x in range(x0, x1, 22):
            p.ink([(x, y0), (min(x + 11, x1), y0)], 2.2, (115, 88, 56, 160))
            p.ink([(x, y1), (min(x + 11, x1), y1)], 2.2, (115, 88, 56, 160))
        for y in range(y0, y1, 22):
            p.ink([(x0, y), (x0, min(y + 11, y1))], 2.2, (115, 88, 56, 160))
            p.ink([(x1, y), (x1, min(y + 11, y1))], 2.2, (115, 88, 56, 160))
        p.text((bx + 249, 48), label, F("mono", 18), (94, 70, 44, 210), anchor="mm")
    # 底部原则卡槽虚线栏
    p.ink(rrect_pts(54, 448, 1104, 524, 10), 2.2, (115, 88, 56, 175))
    p.text((579, 486), "THINKING PRINCIPLES SLOT  ·  EMPTY", F("mono", 19), (98, 74, 46, 185), anchor="mm")
    save(p, "boardMat", alpha=0.30, off=(7, 10), blur=8)

    # 2. 第 0 帧骨架 B：上方新闻纸标题条（T8：#EFE9D8 + Permanent Marker 中黑大写）
    p = sheet(720, 96, NEWS, seed=12, grain=12, amp=2.0)
    p.text((360, 50), "SAME AI MODELS · DIFFERENT RESULTS", F("marker", 31), INK_C, anchor="mm")
    img = save(p, "headerStrip", alpha=0.34, off=(5, 7), blur=6)
    add_tape_patch(img, 92, 34, -18, 108, 30, (226, 188, 116, 175))
    add_tape_patch(img, 678, 36, 14, 108, 30, (132, 188, 168, 165))
    img.save(OUT / "headerStrip.png")

    # 3. 左侧卡片：Generic AI（随 P01 口播拍入）
    p = sheet(474, 326, col("EDF2F7"), seed=13, grain=9, amp=2.0)
    p.shape(rrect_pts(20, 20, 454, 72, 8), col("D6E1EC"), 2.0, color=col("8DA2B8"))
    p.text((237, 46), "GENERIC AI CHAT", F("marker", 26), INK_C, anchor="mm")
    # 礼貌点头小人简笔画图标
    p.circle(110, 176, 48, CREAM, 3.5, color=INK_C)
    p.dot(94, 166, 4.5, INK_C)
    p.dot(126, 166, 4.5, INK_C)
    p.ink([(92, 188), (110, 200), (128, 188)], 3.5, INK_C)
    # 右侧三条敷衍文字
    p.text((186, 134), "• Polite & agreeable", F("hand", 26), INK_C, anchor="lm")
    p.text((186, 178), "• Middle-of-the-road", F("hand", 26), INK_C, anchor="lm")
    p.text((186, 222), "• Just nods along...", F("hand", 26), MUTED_C, anchor="lm")
    p.ink([(34, 266), (440, 266)], 1.8, col("B9C6D4"))
    p.text((237, 294), "NO REAL STANCE · NO PUSHBACK", F("mono", 17), MUTED_C, anchor="mm")
    img = save(p, "cardGeneric", alpha=0.36, off=(5, 8), blur=6)
    add_tape_patch(img, 260, 28, -5, 116, 28, (226, 188, 116, 168))
    img.save(OUT / "cardGeneric.png")
    make_dim_mask(p, "dimGeneric")

    # 4. 右侧主角卡：Private Advisory Board（随 P02 标题锚点亮起）
    p = sheet(486, 336, CREAM, seed=14, grain=10, amp=2.2)
    p.shape(rrect_pts(18, 18, 468, 76, 9), GOLD, 2.6, color=INK_C)
    p.text((243, 48), "PRIVATE ADVISORY BOARD", F("marker", 27), INK_C, anchor="mm")
    # 三枚手绘专家席位圆章（彩色+各自特征简笔肖像，守 T4/R14）
    experts = [
        (98, "HORMOZI", "Offers", col("F3D3B8"), col("B95835"), "hormozi"),
        (243, "NAVAL", "Leverage", col("CFE3D5"), TEAL, "naval"),
        (388, "CLEAR", "Habits", col("D7E6F2"), NAVY_UI, "clear"),
    ]
    for cx, nm, tag, bg, ring, kind in experts:
        p.circle(cx, 152, 46, bg, 3.6, color=ring)
        # 简笔肖像：头+肩+各自辨识特征
        p.circle(cx, 141, 15, CREAM, 2.6, color=INK_C)
        p.ink([(cx - 24, 178), (cx - 18, 161), (cx, 158), (cx + 18, 161), (cx + 24, 178)], 2.8, INK_C)
        if kind == "hormozi":
            # 棒球帽檐 + 络腮胡
            p.ink([(cx - 16, 130), (cx, 124), (cx + 18, 130), (cx + 24, 132)], 3.2, INK_C)
            p.ink([(cx - 10, 148), (cx, 157), (cx + 10, 148)], 3.4, INK_C)
        elif kind == "naval":
            # 眼镜框 + 短发
            p.circle(cx - 5, 141, 4.5, CREAM, 2.0, color=INK_C)
            p.circle(cx + 5, 141, 4.5, CREAM, 2.0, color=INK_C)
            p.ink([(cx - 12, 128), (cx, 124), (cx + 12, 128)], 2.8, INK_C)
        else:
            # 侧分短发 + 微笑
            p.ink([(cx - 13, 132), (cx - 4, 124), (cx + 12, 129)], 3.0, INK_C)
            p.ink([(cx - 5, 148), (cx, 151), (cx + 5, 148)], 2.2, INK_C)
        p.text((cx, 222), nm, F("marker", 19), INK_C, anchor="mm")
        p.text((cx, 248), tag, F("mono", 15), ring, anchor="mm")
    p.ink([(34, 276), (452, 276)], 2.0, col("D4C5AE"))
    p.text((243, 304), "GROK BOT · WORLD-CLASS FRAMEWORKS", F("mono", 17), TEAL, anchor="mm")
    img = save(p, "cardBoard", alpha=0.40, off=(6, 9), blur=7)
    add_tape_patch(img, 108, 30, -14, 104, 28, (130, 188, 168, 172))
    add_tape_patch(img, 424, 30, 13, 104, 28, (232, 194, 122, 172))
    img.save(OUT / "cardBoard.png")

    # 5. 底部点亮的原则卡槽（P02 结尾滑入）
    p = sheet(1040, 74, SAGE, seed=15, grain=8, amp=1.8)
    p.ink(rrect_pts(8, 8, 1032, 66, 8), 2.4, TEAL)
    p.text((520, 38), "THINKING PRINCIPLES LOADED  ·  BUILT TO PUSH BACK", F("marker", 24), INK_C, anchor="mm")
    save(p, "principleRail", alpha=0.34, off=(4, 7), blur=5)

    # 6. 印章：PUSH BACK（P02 末尾回弹盖下）
    p = Pic(288, 96, seed=16)
    p.shape(rrect_pts(8, 8, 280, 88, 10), CREAM, 5.5, color=STAMP_RED)
    p.ink(rrect_pts(16, 16, 272, 80, 7), 2.0, STAMP_RED)
    p.text((144, 49), "PUSH BACK", F("marker", 34), STAMP_RED, anchor="mm")
    save(p, "stampPushBack", alpha=0.28, off=(4, 6), blur=4)


def make_station2_roadmap():
    """Station 2（P03）：两套实用工作流路线图（手帐档案卡，非 PPT 三图模板）。"""
    # 顶部新闻纸横幅
    p = sheet(690, 92, NEWS, seed=21, grain=12, amp=2.0)
    p.text((345, 48), "TWO PRACTICAL WORKFLOWS", F("marker", 33), INK_C, anchor="mm")
    img = save(p, "mapHeader", alpha=0.34, off=(5, 7), blur=6)
    add_tape_patch(img, 96, 30, -16, 104, 28, (230, 192, 120, 172))
    add_tape_patch(img, 646, 30, 14, 104, 28, (230, 192, 120, 172))
    img.save(OUT / "mapHeader.png")

    # 主角垫纸（牛皮纸 T7）
    p = sheet(560, 466, KRAFT, seed=22, grain=14, amp=2.6)
    save(p, "wf1Kraft", alpha=0.30, off=(6, 9), blur=7)

    # 工作流 1 档案卡：Expert Advisory Board
    p = sheet(524, 434, CREAM, seed=23, grain=9, amp=2.2)
    p.shape(rrect_pts(20, 20, 504, 82, 8), SAGE, 2.5, color=TEAL)
    p.text((42, 51), "01", F("marker", 34), TEAL, anchor="lm")
    p.text((104, 51), "EXPERT ADVISORY BOARD", F("marker", 25), INK_C, anchor="lm")
    # 三个可推进条目（Advisor / Daily Coach / 2-Expert Debate）
    rows = [
        ("1", "Single Advisor", "Real frameworks & pushback", col("F6E4C6")),
        ("2", "Daily Routine Coach", "8:00 AM active check-ins", col("D8EAE0")),
        ("3", "2-Expert Debate Room", "Expose hidden blind spots", col("DCE9F5")),
    ]
    for i, (num, title, sub, bg) in enumerate(rows):
        y0 = 104 + i * 86
        p.shape(rrect_pts(24, y0, 500, y0 + 72, 9), bg, 2.0, color=col("B2A796"))
        p.circle(60, y0 + 36, 20, CREAM, 2.2, color=INK_C)
        p.text((60, y0 + 37), num, F("marker", 22), INK_C, anchor="mm")
        p.text((98, y0 + 25), title, F("hand", 26), INK_C, anchor="lm")
        p.text((98, y0 + 53), sub, F("mono", 15), MUTED_C, anchor="lm")
    # 底部挑选与边界条
    p.shape(rrect_pts(24, 368, 500, 414, 7), NEWS, 2.0, color=STAMP_RED)
    p.text((262, 391), "+ 3 PICK RULES  ·  WHEN TO SKIP CELEBRITIES", F("mono", 15), STAMP_RED, anchor="mm")
    img = save(p, "wf1Card", alpha=0.38, off=(6, 8), blur=6)
    add_tape_patch(img, 126, 28, -11, 110, 28, (130, 188, 168, 168))
    img.save(OUT / "wf1Card.png")
    make_dim_mask(p, "dimWf1")

    # 工作流 2 档案卡：Personal Taste Bot (Evian Philosophy)
    p = sheet(452, 434, BLUSH, seed=24, grain=10, amp=2.2)
    p.shape(rrect_pts(20, 20, 432, 82, 8), SKY, 2.5, color=NAVY_UI)
    p.text((42, 51), "02", F("marker", 34), NAVY_UI, anchor="lm")
    p.text((104, 51), "PERSONAL TASTE BOT", F("marker", 25), INK_C, anchor="lm")
    # 手绘 Evian 矿泉水瓶徽章插画（彩色，守 T4）
    p.shape(rrect_pts(156, 108, 296, 294, 14), CREAM, 2.5, color=col("A8B9C8"))
    # 瓶盖 + 瓶颈 + 瓶身 + 粉山脉标
    p.shape(rrect_pts(210, 124, 242, 140, 3), col("D95C7A"), 2.0, color=INK_C)
    p.shape([(214, 140), (238, 140), (254, 174), (254, 272), (198, 272), (198, 174)], SKY, 2.8, color=INK_C)
    p.shape(rrect_pts(202, 198, 250, 240, 4), CREAM, 1.8, color=col("D95C7A"))
    p.ink([(208, 224), (220, 210), (230, 220), (240, 208), (246, 224)], 2.4, col("D95C7A"))
    p.text((226, 326), "THE EVIAN PHILOSOPHY", F("marker", 24), INK_C, anchor="mm")
    p.text((226, 360), "Top of a tiny category,", F("hand", 23), INK_C, anchor="mm")
    p.text((226, 392), "not bottom of a big one.", F("hand", 23), NAVY_UI, anchor="mm")
    img = save(p, "wf2Card", alpha=0.38, off=(6, 8), blur=6)
    add_tape_patch(img, 360, 28, 12, 108, 28, (232, 194, 122, 172))
    img.save(OUT / "wf2Card.png")


def make_station3_comparison():
    """Station 3（P04）：礼貌实习生（写实 macOS 聊天窗 Illustration + R15 三点）vs. 真正专家（红笔原则卡）。"""
    # 1. 左侧：写实 macOS 聊天窗（红黄绿三点 R15 + Illustration 角标 + 保留自然彩色 R16）
    w, h = 580, 456
    im = Image.new("RGBA", (w * 2, h * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    px = lambda *vals: tuple(round(v * 2) for v in vals)
    d.rounded_rectangle(px(2, 2, w - 2, h - 2), 28, WIN_BG, WIN_LINE, 3)
    d.rounded_rectangle(px(4, 4, w - 4, 56), 26, WIN_BAR)
    d.rectangle(px(4, 30, w - 4, 56), WIN_BAR)
    d.line(px(4, 56, w - 4, 56), WIN_LINE, 2)
    # 红、黄、绿三点（R15 严格规范！）
    for j, c_hex in enumerate(["#FF5F57", "#FFBD2E", "#28C840"]):
        cx = 28 + j * 26
        d.ellipse(px(cx - 8, 20, cx + 8, 36), c_hex, "#A5A09A", 2)
    f_title = ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", 30, index=1)
    f_illus = ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", 24, index=0)
    d.text(px(w / 2 - 22, 29), "Generic AI Chat", font=f_title, fill="#26231F", anchor="mm")
    d.text(px(w - 22, 29), "Illustration", font=f_illus, fill="#607080", anchor="rm")
    # 顶部用户提问气泡（淡蓝）
    d.rounded_rectangle(px(140, 78, w - 26, 134), 22, "#DBEAFE", "#93C5FD", 2)
    f_ui = ImageFont.truetype(str(root() / "reference/v11/assets/fonts/Inter-500.ttf"), 36)
    d.text(px(164, 106), "Is my pricing strategy solid?", font=f_ui, fill="#1E3A5F", anchor="lm")
    # 下方输入框装饰条
    d.rounded_rectangle(px(24, h - 58, w - 24, h - 18), 16, "#F1F5F9", "#CBD5E1", 2)
    d.text(px(44, h - 38), "Ask anything...", font=f_illus, fill="#94A3B8", anchor="lm")
    # 加柔和纸面投影 + 顶部胶带
    canvas = Image.new("RGBA", (w * 2 + 96, h * 2 + 96), (0, 0, 0, 0))
    mask = Image.new("L", canvas.size, 0)
    mask.paste(im.getchannel("A"), (58, 64))
    mask = mask.filter(ImageFilter.GaussianBlur(14)).point(lambda v: round(v * 0.32))
    canvas.paste((44, 36, 26, 255), (0, 0, *canvas.size), mask)
    canvas.alpha_composite(im, (48, 48))
    add_tape_patch(canvas, 336, 18, -6, 114, 24, (226, 188, 116, 170))
    canvas.save(OUT / "internWin.png")

    # 压暗层（在讲到 Real Specialist 时压暗左侧，守留旧比新！）
    dim = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    dim.paste((38, 35, 31, 255), (48, 48), im.getchannel("A"))
    dim.save(OUT / "dimIntern.png")

    # 聊天窗内逐条出现的 3 条敷衍回复气泡（过程型擦出，防静态堆满）
    msgs = [
        ("internMsg0", "Great question! You make strong points.", "#F1F5F9", "#CBD5E1", "#334155"),
        ("internMsg1", "Pros: Flexible, friendly, low friction.", "#ECFDF5", "#A7F3D0", "#065F46"),
        ("internMsg2", "Cons: Could go either way — depends!", "#FFFBEB", "#FDE68A", "#92400E"),
    ]
    for name, text_s, bg_h, bd_h, fg_h in msgs:
        mw, mh = 508, 60
        m = Image.new("RGBA", (mw * 2, mh * 2), (0, 0, 0, 0))
        md = ImageDraw.Draw(m)
        md.rounded_rectangle((4, 4, mw * 2 - 4, mh * 2 - 4), 20, bg_h, bd_h, 2)
        f_m = ImageFont.truetype(str(root() / "reference/v11/assets/fonts/Inter-500.ttf"), 34)
        md.text((34, mh), text_s, font=f_m, fill=fg_h, anchor="lm")
        # padding 48px to match helper add() offset
        pad = Image.new("RGBA", (mw * 2 + 96, mh * 2 + 96), (0, 0, 0, 0))
        pad.alpha_composite(m, (48, 48))
        pad.save(OUT / f"{name}.png")

    # 2. 右侧主角垫纸（T7 牛皮纸）
    p = sheet(556, 488, KRAFT, seed=31, grain=14, amp=2.6)
    save(p, "specKraft", alpha=0.32, off=(6, 9), blur=7)

    # 3. 右侧主角卡：Real Specialist Written Standards（横线索引卡风格 P2）
    p = sheet(518, 452, CREAM, seed=32, grain=9, amp=2.2)
    # 浅蓝横线 + 左侧珊瑚竖线（P2 经典手帐横线卡）
    for y in range(118, 424, 46):
        p.ink([(24, y), (494, y)], 1.6, col("C7D9E8"))
    p.ink([(62, 86), (62, 434)], 2.2, (217, 119, 87, 175))
    p.shape(rrect_pts(18, 18, 500, 78, 8), GOLD, 2.5, color=INK_C)
    p.text((259, 49), "REAL SPECIALIST", F("marker", 30), INK_C, anchor="mm")
    p.text((82, 106), "WRITTEN STANDARDS", F("mono", 20), TEAL, anchor="lm")
    p.text((82, 152), "1. Test offer against clear bar", F("hand", 24), INK_C, anchor="lm")
    p.text((82, 198), "2. Reject vague assumptions", F("hand", 24), INK_C, anchor="lm")
    p.text((82, 244), "3. Point straight at weak spot", F("hand", 24), INK_C, anchor="lm")
    # 醒目破绽栏（手绘红叉 + 居中留足边距，防 R11 溢出）
    p.shape(rrect_pts(76, 286, 486, 366, 9), col("FCEAE4"), 2.4, color=STAMP_RED)
    p.ink([(96, 316), (114, 336)], 4.0, STAMP_RED)
    p.ink([(114, 316), (96, 336)], 4.0, STAMP_RED)
    p.text((130, 327), "WHERE YOUR PLAN BREAKS", F("marker", 21), STAMP_RED, anchor="lm")
    p.text((82, 404), "CLEAR STANCE · ZERO FLATTERY", F("mono", 17), MUTED_C, anchor="lm")
    img = save(p, "specialistCard", alpha=0.40, off=(6, 9), blur=7)
    add_tape_patch(img, 420, 28, 11, 114, 28, (130, 188, 168, 172))
    img.save(OUT / "specialistCard.png")

    # 4. 结论红章：STRAIGHT TALK（P04 结尾卡点盖下）
    p = Pic(328, 98, seed=33)
    p.shape(rrect_pts(8, 8, 320, 90, 10), CREAM, 5.5, color=STAMP_RED)
    p.ink(rrect_pts(16, 16, 312, 82, 7), 2.0, STAMP_RED)
    p.text((164, 50), "STRAIGHT TALK", F("marker", 32), STAMP_RED, anchor="mm")
    save(p, "stampDirect", alpha=0.30, off=(4, 6), blur=5)


def make_bonus_evian_and_panorama_previews():
    """生成 2 张用于定调参考的静帧/示意草图（放 RAYCHUI_TMP/ep12-sample/frames/）：
    1) 全片高光站预览：Evian 哲学双阶梯标尺示意卡；
    2) 片尾全景单元级大纲示意草图（按 workflows/02 第 2 节要求注明）。
    """
    # 仅生成小样内可能用或供关键帧参考的 Evian 双阶梯示意卡（同样保留自然彩色 T4）
    p = sheet(1040, 560, CREAM, seed=41, grain=10, amp=2.2)
    p.shape(rrect_pts(20, 20, 1020, 80, 8), NEWS, 2.2, color=INK_C)
    p.text((520, 50), "THE EVIAN PHILOSOPHY  ·  SAME BUDGET, DIFFERENT LADDER", F("marker", 25), INK_C, anchor="mm")
    # 左梯：Coffee
    p.text((260, 126), "BIG CATEGORY: COFFEE", F("marker", 23), MUTED_C, anchor="mm")
    for idx, (lbl, bg) in enumerate([("Specialty Craft", col("EDE6D8")), ("Cafe Chain", col("F3ECE0")), ("Convenience Store", col("FCEAE4"))]):
        y = 160 + idx * 108
        p.shape(rrect_pts(110, y, 410, y + 84, 8), bg, 2.2, color=STAMP_RED if idx == 2 else MUTED_C)
        p.text((260, y + 42), lbl, F("hand", 26), STAMP_RED if idx == 2 else INK_C, anchor="mm")
    # 右梯：Bottled Water
    p.text((780, 126), "TINY CATEGORY: WATER", F("marker", 23), TEAL, anchor="mm")
    for idx, (lbl, bg) in enumerate([("evian · TOP CEILING", col("D7EFE2")), ("Imported", col("EDF4F8")), ("Standard", col("F2F2EE"))]):
        y = 160 + idx * 108
        p.shape(rrect_pts(630, y, 930, y + 84, 8), bg, 2.6 if idx == 0 else 2.0, color=TEAL if idx == 0 else MUTED_C)
        p.text((780, y + 42), lbl, F("marker" if idx == 0 else "hand", 24), TEAL if idx == 0 else INK_C, anchor="mm")
    # 橙色预算线连接左右两梯外沿（绝不压文字，守 R11！）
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
    make_bonus_evian_and_panorama_previews()
    print("Generated all ep12 sample assets in", OUT)


if __name__ == "__main__":
    make()
