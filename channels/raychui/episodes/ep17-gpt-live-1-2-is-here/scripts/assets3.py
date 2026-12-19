"""U3（P11–P15）素材：回到书架、打字的聊天框被划掉、EARNS IT 用途板和五张便利贴、屏幕共享的放大草图、订阅小贴纸。
界面一律是手绘草图（铅笔框 + 手写字 + ILLUSTRATION），不仿真界面。
"""
from __future__ import annotations

from assets import REDPEN, SH, SW, add, bubble, card, illus, screen
from assets2 import mk, stamp, word
from kit import GREEN, MINT, WARM, board, ink, svg, tape

INK2 = "#3c352c"


def sketch_rows(rows, w, y0=0, gap=44, size=22, bx=130):
    """铅笔描的表单行：歪框 + 手写标签。rows=[(标签, 'box'|'on'|'off'|'check')]."""
    out = ""
    for i, (t, kind) in enumerate(rows):
        y = y0 + i * gap
        out += f"<div class='kalam a' data-zone='demo' style='left:14px;top:{y}px;font-size:{size}px;color:{INK2}'>{t}</div>"
        if kind == "box":
            out += svg(w - bx - 20, 32, ink([(2, 3), (w - bx - 24, 1), (w - bx - 22, 29), (1, 30)], seed=70 + i, w=(2, 3.2)), bx, y - 2)
        elif kind in ("on", "off"):
            on = kind == "on"
            out += svg(56, 32, f"<rect x='3' y='3' width='48' height='24' rx='12' fill='{'#7cc68f' if on else 'none'}' stroke='{INK2}' stroke-width='3'/>"
                               f"<circle cx='{39 if on else 15}' cy='15' r='9' fill='#fffdf6' stroke='{INK2}' stroke-width='3'/>", w - 76, y)
        elif kind == "check":
            out += svg(34, 34, ink([(3, 3), (30, 2), (31, 30), (2, 31)], seed=80 + i, w=(2.4, 3.4)), w - 64, y - 2)
    return out


def share_bar(w):
    return (svg(w, 34, f"<path d='M0 3 L{w} 0 L{w} 31 L0 34Z' fill='#f1a29a' stroke='{REDPEN}' stroke-width='3'/>", 0, 0)
            + f"<div class='kalam a' data-zone='demo' style='left:0;width:{w}px;top:3px;text-align:center;font-size:19px;color:#8e2219'>sharing screen</div>")


def callout(name, title, rows, seed, gap=48):
    W, H = 400, 470
    inner = (f"<div class='a' style='left:20px;top:18px;width:{W - 40}px;height:34px'>{share_bar(W - 40)}</div>"
             + f"<div class='marker a' data-zone='demo' style='left:22px;top:62px;font-size:30px;color:{WARM}'>{title}</div>"
             + f"<div class='a' style='left:10px;top:120px;width:{W - 20}px;height:300px'>{sketch_rows(rows, W - 30, 0, gap)}</div>"
             + illus(22, H - 26, "#8a7d68", 11))
    add(name, W + 30, H + 30, card(W, H, seed, fill="#fbf8f0", x=10, y=8, inner=inner) + tape("cream", W / 2 - 50, -2, 100, 3))


def chat_box():
    W, H = 560, 300
    pill = (f"<div class='a' style='left:22px;top:18px;padding:2px 16px;border-radius:16px;border:3px solid {INK2};background:#eef3f6'>"
            f"<div class='kalam' data-zone='demo' style='font-size:22px;color:{INK2}'>regular chatbot</div></div>")
    typing = (svg(W - 60, 52, ink([(2, 4), (W - 64, 2), (W - 62, 48), (1, 50)], seed=95, w=(2.5, 3.5)), 30, H - 76)
              + f"<div class='kalam a' data-zone='demo' style='left:48px;top:{H - 66}px;font-size:22px;color:#9a8f7e'>type it all out...</div>"
              + f"<div class='a' style='left:{W - 92}px;top:{H - 64}px;width:4px;height:30px;background:{INK2}'></div>")
    add("chat_box", W + 30, H + 30, card(W, H, 131, fill="#fbf8f0", x=10, y=8, inner=pill + typing + illus(W - 150, 24, "#8a7d68", 11)))
    for i, t in enumerate(("Which panel?", "Which hole?", "Upside down compared to what?")):
        word(f"q_{i + 1}", t, 30, INK2, "kalam")


def earns_board():
    W, H = 600, 600
    check = svg(70, 60, f"<path d='M8 32 L26 50 L62 8' fill='none' stroke='{GREEN}' stroke-width='9' stroke-linecap='round' stroke-linejoin='round'/>")
    head = (f"<div class='a' style='left:24px;top:18px'>{check}</div>"
            f"<div class='marker a' data-zone='demo' style='left:104px;top:14px;font-size:58px;color:{GREEN}'>EARNS IT</div>"
            f"<div class='kalam a' data-zone='demo' style='left:106px;top:88px;font-size:24px;color:#2f5144'>where live video helps</div>")
    add("earns_board", W + 40, H + 40, board(16, 14, W, H, ("#e3efe6", "#c9dccf"), seed=141, edge=10, noise=.5, inner=head)
        + tape("sage", 60, 2, 120, -6) + tape("cream", W - 140, 6, 120, 5))


def doodle(kind):
    s = f"stroke='{WARM}' stroke-width='4.5' fill='none' stroke-linecap='round' stroke-linejoin='round'"
    return dict(
        dish=f"<rect x='16' y='6' width='70' height='72' rx='6' {s}/><circle cx='51' cy='46' r='20' {s}/><path d='M22 20 L80 20' {s}/>"
             f"<path d='M90 60 q6 10 0 16 M98 48 q6 10 0 16' stroke='{REDPEN}' stroke-width='4' fill='none' stroke-linecap='round'/>",
        tire=f"<path d='M14 66 Q8 20 50 14 Q92 20 86 66 Z' {s}/><circle cx='50' cy='44' r='14' {s}/><path d='M8 70 L92 70' {s}/>"
             f"<path d='M92 30 q8 -6 14 0' stroke='{REDPEN}' stroke-width='4' fill='none' stroke-linecap='round'/>",
        recipe=f"<path d='M12 40 L88 40 Q86 76 50 76 Q14 76 12 40Z' {s}/><path d='M34 30 q-6 -10 0 -20 M52 30 q-6 -10 0 -20 M70 30 q-6 -10 0 -20' {s}/>",
        yoga=f"<circle cx='50' cy='12' r='8' {s}/><path d='M50 20 L50 46 M50 28 L20 22 M50 28 L82 22 M50 46 L24 74 M50 46 L84 70' {s}/>",
        menu=f"<rect x='12' y='6' width='56' height='68' rx='4' {s}/><path d='M22 22 L58 22 M22 36 L54 36 M22 50 L50 50' {s}/>"
             f"<path d='M74 40 L98 40 M90 32 L99 40 L90 48' stroke='{GREEN}' stroke-width='4.5' fill='none' stroke-linecap='round' stroke-linejoin='round'/>"
             "",
        # 瑜伽：重心滑偏（身体以髋为轴歪 20°，红色晃动弧）→ 纠正回正（绿色立正，原歪姿留淡影）
        yoga_slip=f"<circle cx='50' cy='12' r='8' {s} transform='rotate(20 50 46)'/>"
                  f"<path d='M50 20 L50 46 M50 28 L20 22 M50 28 L82 22' {s} transform='rotate(20 50 46)'/><path d='M50 46 L24 74 M50 46 L84 70' {s}/>"
                  f"<path d='M86 8 q12 10 4 26' stroke='{REDPEN}' stroke-width='4' fill='none' stroke-linecap='round'/>"
                  f"<path d='M84 30 L90 36 L96 28' stroke='{REDPEN}' stroke-width='4' fill='none' stroke-linecap='round' stroke-linejoin='round'/>",
        yoga_fix=f"<g opacity='.28'><circle cx='50' cy='12' r='8' {s} transform='rotate(20 50 46)'/>"
                 f"<path d='M50 20 L50 46 M50 28 L20 22 M50 28 L82 22' {s} transform='rotate(20 50 46)'/></g>"
                 + f"<circle cx='50' cy='12' r='8' {s}/><path d='M50 20 L50 46 M50 28 L20 22 M50 28 L82 22 M50 46 L24 74 M50 46 L84 70' {s}/>".replace(WARM, GREEN)
                 + f"<path d='M94 8 L100 15 L110 0' stroke='{GREEN}' stroke-width='5' fill='none' stroke-linecap='round' stroke-linejoin='round'/>",
        # 菜单：灰色看不懂的行 → 绿色英文
        menu_en=f"<rect x='12' y='6' width='56' height='68' rx='4' {s}/>"
                f"<path d='M74 40 L98 40 M90 32 L99 40 L90 48' stroke='{GREEN}' stroke-width='4.5' fill='none' stroke-linecap='round' stroke-linejoin='round'/>",
    )[kind]


def notes():
    for i, (n, label) in enumerate((("dish", "broken dishwasher"), ("tire", "flat tire"), ("recipe", "new recipe"),
                                    ("yoga", "yoga form"), ("menu", "menus &amp; signs"),
                                    ("yoga_slip", "yoga form"), ("yoga_fix", "yoga form"), ("menu_en", "menus &amp; signs"))):
        i = (0, 1, 2, 3, 4, 3, 3, 4)[i]  # 变体沿用原贴的倾角
        words = ("".join(f"<div class='kalam a' data-zone='demo' style='left:90px;top:{34 + k * 17}px;font-size:15px;color:{GREEN}'>{x}</div>"
                         for k, x in enumerate(("soup", "rice", "tea"))) if n == "menu_en" else "")
        add(f"n_{n}", 250, 180, f"<div class='a' style='left:10px;top:12px;width:226px;height:150px;background:linear-gradient(170deg,#fff3a8,#f9de6a);"
            f"transform:rotate({(-2, 2, -1, 1.5, -2.5)[i]}deg);box-shadow:3px 7px 7px rgba(40,28,14,.28)'></div>"
            + svg(110, 84, doodle(n), 66, 22)
            + (f"<div class='kalam a' data-zone='demo' style='left:138px;top:72px;font-size:18px;color:{GREEN}'>EN</div>" if n.startswith("menu") else "")
            + words
            + f"<div class='kalam a' data-zone='demo' style='left:10px;width:226px;text-align:center;top:108px;font-size:26px;color:{WARM}'>{label}</div>")


def u3_bits():
    add("tag_example", 440, 120, card(410, 96, 151, fill="#fffdf6", x=10, y=10, inner=
        f"<div class='kalam a' data-zone='demo' style='left:20px;top:8px;font-size:24px;color:#5a5044'>OpenAI's own example:</div>"
        f"<div class='marker a' data-zone='demo' style='left:20px;top:42px;font-size:32px;color:{WARM}'>assembling furniture</div>"))
    bubble("bub_step", "Good. Now slide in <span style='color:#2f7d4f'>board #2</span>.", 330, 128, tail="left", size=29)
    bubble("bub_tap", "Tap <span style='color:#2C5D8F'>Privacy</span>, then scroll down.", 330, 128, tail="left", size=29)
    callout("card_form", "Car insurance", [("Name", "box"), ("VIN", "box"), ("Coverage", "check"), ("Deductible", "box"), ("Add driver", "check")], 161)
    callout("card_settings", "Settings", [("Wi-Fi", "on"), ("Bluetooth", "on"), ("Focus", "off"), ("Display", "off"), ("Privacy", "off")], 162)
    rows = sketch_rows([("Name", "box"), ("VIN", "box"), ("Cover", "check"), ("Driver", "check")], SW + 8, 0, 40, 15, bx=58)
    screen("scr_form", share_bar(SW).replace("font-size:19px", "font-size:13px")
           + f"<div class='kalam a' data-zone='demo' style='left:12px;top:36px;font-size:19px;color:#29241F'>Car insurance</div>"
           + f"<div class='a' style='left:0;top:76px;width:{SW}px;height:200px'>{rows.replace('left:14px', 'left:8px')}</div>")
    bell = svg(60, 60, f"<path d='M14 44 Q14 16 30 14 Q46 16 46 44 Z' fill='#FFD23F' stroke='{WARM}' stroke-width='4.5' stroke-linejoin='round'/>"
                       f"<path d='M8 44 L52 44' stroke='{WARM}' stroke-width='4.5' stroke-linecap='round'/><circle cx='30' cy='51' r='5' fill='{WARM}'/>")
    add("sub_sticker", 300, 100, f"<div class='a' style='left:8px;top:10px;width:270px;height:76px;border-radius:38px;background:#e5483a;border:5px solid {WARM};"
        f"box-shadow:3px 7px 6px rgba(40,28,14,.3);transform:rotate(-3deg)'></div>"
        f"<div class='marker a' data-zone='demo' style='left:32px;top:24px;font-size:34px;color:#fff;transform:rotate(-3deg)'>SUBSCRIBE</div>"
        f"<div class='a' style='left:224px;top:16px;transform:rotate(12deg)'>{bell}</div>")
    stamp("st_next", "GOOD PART NEXT", GREEN, 38, -3)


def build():
    chat_box()
    earns_board()
    notes()
    u3_bits()
