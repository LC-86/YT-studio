"""第九期整片素材（设计诊所：① 病人页及疗后补丁、② 分诊台、③ 专科走廊、④ 选样台、⑤ 装订台、⑥ 原则卡）。复用 paperkit.drawing。
    RAYCHUI_MEDIA_ROOT=… uv run --quiet --with pillow --with numpy python -I scripts/film_assets.py
写到 $RAYCHUI_MEDIA_ROOT/episodes/09-impeccable-workflow/assets/（规范编号见《视觉设计稿.md》第 5、6 节）。定调小样的素材在 sample/assets/，不再改。"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "parts"))
from paperkit.drawing import (CARD, INK, MUTED, TERM, F, Pic, illus, paper_card, rrect_pts, shadow, term_screen,  # noqa: E402
                              traffic, cut_edge)
from paperkit.media import root  # noqa: E402

OUT = root() / "episodes/09-impeccable-workflow/assets"
NAVY, NAVY2, AMBER, PALE, GREYBLUE = (20, 33, 61, 255), (34, 51, 90, 255), (242, 165, 65, 255), (245, 241, 232, 255), (141, 162, 192, 255)
KRAFT, MINT, SIGNINK = (211, 182, 138, 255), (207, 232, 220, 255), (31, 58, 95, 255)
SEV = [((214, 69, 69, 255), "P0", "Checkout flow breaks"), ((232, 137, 58, 255), "P1", "Sign-up gives no feedback"),
       ((233, 196, 106, 255), "P2", "Pricing: too many choices"), ((138, 166, 193, 255), "P3", "Footer spacing uneven")]
RX = ["/impeccable harden", "/impeccable harden", "/impeccable distill", "/impeccable layout"]


def save(p, name, shade=True):
    OUT.mkdir(parents=True, exist_ok=True)
    p.out().save(OUT / f"{name}.png")
    if shade:
        shadow(p).save(OUT / f"{name}-shadow.png")


def page(skeleton=False):
    """Nightwatch 初版网页（1000×600，浏览器框，红黄绿三点；R15、R16 自然配色）。skeleton=只有骨架占位块（第 0 帧）。"""
    W, H = 1000, 600
    p = Pic(W, H, seed=3)
    p.fill(rrect_pts(0, 0, W, H, 10, 4), NAVY, grain=5)
    p.rect(1, 1, W - 1, 40, (233, 228, 216, 255), 9)
    p.rect(1, 20, W - 1, 40, (233, 228, 216, 255))
    traffic(p, 22, 20, 6, 20)
    p.rect(110, 10, 520, 30, (255, 255, 255, 255), 10)
    p.text((124, 20), "nightwatch.app", F("inter4", 14), MUTED, anchor="lm")
    blk = (52, 68, 102, 255)
    if skeleton:
        for box in ((40, 60, 200, 84), (60, 110, 520, 150), (60, 162, 440, 202), (60, 250, 240, 300), (620, 80, 940, 330),
                    (60, 350, 330, 420), (350, 350, 620, 420), (640, 350, 910, 420), (60, 440, 700, 500)):
            p.rect(*box, blk, 8)
        illus(p, W - 14, H - 12, dark=True)
        return p
    p.circle(50, 72, 9, AMBER, 0)
    p.text((68, 72), "Nightwatch", F("inter7", 20), PALE, anchor="lm")
    for i, s in enumerate(("Features", "Pricing", "Docs", "Log in")):
        p.text((640 + i * 88, 72), s, F("inter4", 15), GREYBLUE, anchor="lm")
    p.text((60, 108), "Know before", F("inter7", 42), PALE)
    p.text((60, 158), "your users do.", F("inter7", 42), PALE)
    p.text((60, 218), "A phone call when your site fails twice in a row.", F("inter4", 17), GREYBLUE)
    p.rect(60, 250, 240, 300, AMBER, 10)
    p.text((150, 275), "Start free", F("inter7", 18), NAVY, anchor="mm")
    p.fill([(760, 120), (800, 120), (818, 330), (742, 330)], (230, 224, 210, 255), grain=6)  # 灯塔
    p.rect(752, 96, 808, 122, AMBER, 4)
    p.fill([(780, 108), (948, 70), (948, 150)], (242, 165, 65, 110), grain=0)
    p.fill([(780, 108), (612, 80), (612, 140)], (242, 165, 65, 70), grain=0)
    for i, t in enumerate(("Checks every 30s", "Calls on 2nd fail", "Status history")):
        x = 60 + i * 290
        p.rect(x, 350, x + 270, 420, NAVY2, 8)
        p.text((x + 16, 385), t, F("inter5", 16), PALE, anchor="lm")
    p.text((60, 470), "Pricing", F("inter7", 16), PALE, anchor="lm")
    for i, t in enumerate(("Free", "Hobby", "Pro", "Team", "Business", "Enterprise")):
        x = 160 + i * 90
        p.rect(x, 448, x + 84, 492, NAVY2, 6)
        p.text((x + 42, 470), t, F("inter4", 12), PALE, anchor="mm")
    p.text((60, 560), "© Nightwatch · Status · Privacy", F("inter4", 12), GREYBLUE, anchor="lm")
    illus(p, W - 14, H - 12, dark=True)
    return p


def kraft(w, h, seed):
    p = Pic(w, h, seed=seed)
    p.fill(cut_edge(w, h, seed, jag=5), KRAFT, grain=14, fibers=True)
    return p


def tag(text, w, h, color=KRAFT, size=26, seed=5):
    p = Pic(w, h, seed=seed)
    paper_card(p, w, h, color, amp=1.5)
    p.circle(22, h / 2, 7, CARD, 2.5)
    p.text((44, h / 2), text, F("marker", size), INK, anchor="lm")
    return p


def sign(text, arrow, seed):
    """医院方向牌：薄荷底藏青字（第 5 节）。arrow：箭头方向向量。"""
    w, h = 300, 96
    p = Pic(w, h, seed=seed)
    p.shape(rrect_pts(4, 4, w - 4, h - 4, 12), MINT, 4, grain=8, color=SIGNINK)
    p.text((24, h / 2), text, F("marker", 40), SIGNINK, anchor="lm")
    cx, cy, (dx, dy) = 245, h / 2, arrow
    p.ink([(cx - dx * 26, cy - dy * 26), (cx + dx * 26, cy + dy * 26)], 6, SIGNINK)
    nx, ny = -dy, dx
    tip = (cx + dx * 26, cy + dy * 26)
    p.ink([(tip[0] - dx * 14 + nx * 12, tip[1] - dy * 14 + ny * 12), tip, (tip[0] - dx * 14 - nx * 12, tip[1] - dy * 14 - ny * 12)], 6, SIGNINK)
    return p


def chart():
    """分诊病历夹（470×640）：牛皮夹板 + 白纸，P0–P3 急诊分级色签，每条下方处方签。"""
    w, h = 470, 640
    p = Pic(w, h, seed=11)
    p.shape(rrect_pts(0, 0, w, h, 16), KRAFT, 5, grain=14, fibers=True)
    sheet = [(x + 20, y + 36) for x, y in cut_edge(w - 40, h - 52, 12, amp=1.2)]
    p.fill(sheet, CARD, grain=8)
    p.shape(rrect_pts(170, -6, 300, 40, 8), (120, 124, 130, 255), 4, grain=4)  # 夹子
    p.text((40, 78), "TRIAGE · home page", F("marker", 26), INK, anchor="lm")
    for i, ((col, lab, issue), rx) in enumerate(zip(SEV, RX)):
        y = 120 + i * 120
        p.shape(rrect_pts(40, y, 130, y + 44, 8), col, 3, grain=6)
        p.text((85, y + 22), lab, F("marker", 26), CARD if i < 2 else INK, anchor="mm")
        p.text((145, y + 22), issue, F("hand", 21), INK, anchor="lm")
        p.ink([(145, y + 56), (440, y + 56)], 1.5, (190, 182, 170, 255), dash=(6, 5))
        p.text((150, y + 78), "→ " + rx, F("mono", 19), (46, 90, 140, 255), anchor="lm")
    illus(p, w - 26, h - 22)
    return p


def badge(title, sub, strip, seed):
    w, h = 230, 170
    p = Pic(w, h, seed=seed)
    p.shape(rrect_pts(0, 0, w, h, 12), CARD, 4, grain=8)
    p.fill(rrect_pts(0, 0, w, 44, 10), strip, grain=6)
    p.rect(95, 10, 135, 18, (90, 84, 78, 255), 4)
    p.text((w / 2, 82), title, F("marker", 22), INK, anchor="mm")
    p.text((w / 2, 120), sub, F("hand", 18), MUTED, anchor="mm")
    return p


def card(lines, w, h, seed, size=20):
    p = Pic(w, h, seed=seed)
    paper_card(p, w, h, CARD, amp=1.5)
    for i, s in enumerate(lines):
        p.text((18, 26 + i * (size + 10)), s, F("hand", size), INK, anchor="lm")
    return p


def terminal():
    p = term_screen(600, 300, "zsh — nightwatch", seed=21)
    green, amber, dim = (126, 231, 135, 255), (242, 165, 65, 255), (154, 147, 138, 255)
    p.text((28, 84), "$", F("mono", 22), dim, anchor="lm")
    p.text((52, 84), "/impeccable critique", F("mono", 22), green, anchor="lm")
    p.text((52, 116), "src/pages/home.tsx", F("mono", 22), amber, anchor="lm")
    p.text((52, 166), "- design director: browsing...", F("mono", 18), dim, anchor="lm")
    p.text((52, 196), "- rule scanner: reading code...", F("mono", 18), dim, anchor="lm")
    return p


# ---------- 整片新增 ----------
CREAM, FOREST, LAV, PURPLE, COBALT = (255, 247, 230, 255), (47, 107, 79, 255), (237, 231, 246, 255), (75, 59, 143, 255), (59, 91, 165, 255)
CORALC, GREEN, DIM = (217, 119, 87, 255), (126, 231, 135, 255), (154, 147, 138, 255)
WHITE = (255, 255, 255, 255)


def patch(w, h, draw, color=NAVY, seed=90):
    """病人页局部补丁（页内像素，盖在原处）：同底色，画上治好后的样子。"""
    p = Pic(w, h, seed=seed)
    p.rect(0, 0, w, h, color)
    draw(p)
    return p


def p_distill(p):
    p.text((20, 40), "Pricing", F("inter7", 16), PALE, anchor="lm")
    for i, t in enumerate(("Free", "Pro", "Team")):
        x = 120 + i * 170
        p.rect(x, 16, x + 150, 64, AMBER if t == "Pro" else NAVY2, 8)
        p.text((x + 75, 40), t, F("inter7", 15), NAVY if t == "Pro" else PALE, anchor="mm")


def p_typeset(p):
    p.text((20, 0), "Know before", F("inter7", 44), PALE)
    p.text((20, 52), "your users do.", F("inter7", 44), PALE)
    p.text((20, 118), "A phone call when your site fails twice in a row.", F("inter4", 20), GREYBLUE)


def p_live(p):
    for i, (n, pr) in enumerate((("Free", "$0"), ("Pro", "$12/mo"), ("Team", "$39/mo"))):
        x = 20 + i * 310
        p.shape(rrect_pts(x, 6, x + 290, 104, 10), CREAM, 2.5, grain=4, color=AMBER if i == 1 else (214, 196, 160, 255))
        p.text((x + 18, 34), n, F("inter7", 18), NAVY, anchor="lm")
        p.text((x + 18, 72), pr, F("inter7", 24), (176, 108, 24, 255), anchor="lm")


def tok(text, color, size=22):
    p = Pic(int(len(text) * size * 0.62) + 12, int(size * 1.6), seed=7)
    p.text((4, size * 0.8), text, F("mono", size), color, anchor="lm")
    return p


def window(w, h, title, bg=CARD, seed=3):
    """浅色窗口框：标题栏 + 红黄绿三点（R15）+ 右下 Illustration。"""
    p = Pic(w, h, seed=seed)
    p.shape(rrect_pts(0, 0, w, h, 10, 4), bg, 3, grain=5)
    p.rect(2, 2, w - 2, 36, (233, 228, 216, 255), 8)
    p.rect(2, 20, w - 2, 36, (233, 228, 216, 255))
    traffic(p, 20, 19, 6, 19)
    p.rect(80, 9, min(w - 20, 80 + len(title) * 9 + 30), 29, WHITE, 8)
    p.text((92, 19), title, F("inter4", 13), MUTED, anchor="lm")
    return p


def icon(p, kind, x, y, s=1.0, c=INK):
    """手绘小图标（线稿）：spinner eye undo phone glass contrast tooth arm user empty wifi"""
    if kind == "spinner":
        p.ink([(x + 18 * s * __import__("math").cos(a / 10), y + 18 * s * __import__("math").sin(a / 10)) for a in range(0, 50)], 4, c)
    elif kind == "eye":
        p.ink([(x - 24 * s, y), (x, y - 13 * s), (x + 24 * s, y), (x, y + 13 * s), (x - 24 * s, y)], 3.5, c)
        p.circle(x, y, 6 * s, c, 0)
    elif kind == "undo":
        p.ink([(x + 18 * s, y + 14 * s), (x + 18 * s, y - 4 * s), (x - 14 * s, y - 4 * s)], 4, c)
        p.ink([(x - 4 * s, y - 14 * s), (x - 16 * s, y - 4 * s), (x - 4 * s, y + 6 * s)], 4, c)
    elif kind == "phone":
        p.shape(rrect_pts(x - 12 * s, y - 20 * s, x + 12 * s, y + 20 * s, 4), None, 3.5, color=c)
        p.ink([(x - 20 * s, y - 6 * s), (x + 22 * s, y + 8 * s)], 3, CORALC)
    elif kind == "glass":
        p.ink([(x - 12 * s, y - 18 * s), (x + 12 * s, y - 18 * s), (x - 12 * s, y + 18 * s), (x + 12 * s, y + 18 * s), (x - 12 * s, y - 18 * s)], 3.5, c)
    elif kind == "contrast":
        p.rect(x - 22 * s, y - 14 * s, x + 22 * s, y + 14 * s, (200, 196, 188, 255), 4)
        p.text((x, y), "Aa", F("inter7", 16 * s), (176, 172, 164, 255), anchor="mm")
    elif kind == "tooth":
        p.ink([(x - 14 * s, y - 12 * s), (x - 8 * s, y + 16 * s), (x, y + 4 * s), (x + 8 * s, y + 16 * s), (x + 14 * s, y - 12 * s), (x, y - 16 * s), (x - 14 * s, y - 12 * s)], 3.5, c)
    elif kind == "arm":
        p.ink([(x - 20 * s, y + 10 * s), (x, y - 6 * s), (x + 20 * s, y - 14 * s)], 9, (240, 236, 226, 255))
        p.ink([(x - 20 * s, y + 10 * s), (x, y - 6 * s), (x + 20 * s, y - 14 * s)], 3, c)
    elif kind == "user":
        p.circle(x, y - 6 * s, 8 * s, None, 3, c)
        p.ink([(x - 14 * s, y + 16 * s), (x - 8 * s, y + 6 * s), (x + 8 * s, y + 6 * s), (x + 14 * s, y + 16 * s)], 3, c)
    elif kind == "empty":
        p.shape(rrect_pts(x - 18 * s, y - 14 * s, x + 18 * s, y + 14 * s, 4), None, 3, color=c)
        p.ink([(x - 8 * s, y), (x + 8 * s, y)], 3, c)
    elif kind == "wifi":
        for r in (8, 16):
            p.ink([(x - r * s, y - r * s * .3), (x, y - r * s * .8), (x + r * s, y - r * s * .3)], 3, c)
        p.ink([(x - 18 * s, y + 10 * s), (x + 18 * s, y - 20 * s)], 3, CORALC)


def note_card(lines, w, h, seed, ic=None, size=20, color=CARD):
    p = Pic(w, h, seed=seed)
    paper_card(p, w, h, color, amp=1.5)
    x0 = 64 if ic else 18
    if ic:
        icon(p, ic, 34, h / 2)
    for i, s in enumerate(lines):
        p.text((x0, h / 2 + (i - (len(lines) - 1) / 2) * (size + 8)), s, F("hand", size), INK, anchor="lm")
    return p


def code_win():
    p = window(480, 250, "home.tsx", (250, 248, 242, 255), seed=24)
    rows = [("<section class=\"hero\">", INK), ("  <div class=\"card\">", (46, 90, 140, 255)), ("    <div class=\"card\">", (46, 90, 140, 255)),
            ("  <h1 class=\"grad-text\">", (140, 60, 140, 255)), ("  <Button pulse />", (176, 108, 24, 255)), ("</section>", INK)]
    for i, (t, c) in enumerate(rows):
        p.text((22, 60 + i * 28), f"{i + 1:>2}  " + t, F("mono", 15), c, anchor="lm")
    illus(p, 466, 240)
    return p


def report():
    w, h = 300, 220
    p = Pic(w, h, seed=33)
    p.shape(rrect_pts(0, 0, w, h, 12), KRAFT, 4, grain=12, fibers=True)
    p.fill([(x + 14, y + 26) for x, y in cut_edge(w - 28, h - 38, 34, amp=1.2)], CARD, grain=6)
    p.shape(rrect_pts(110, -5, 190, 28, 6), (120, 124, 130, 255), 3, grain=3)
    p.text((28, 52), "ENGINEERING REPORT", F("marker", 17), INK, anchor="lm")
    for i, (ic, t) in enumerate((("phone", "breaks on phone"), ("glass", "slow load · 4.2 s"), ("contrast", "contrast 2.1 : 1"))):
        icon(p, ic, 46, 92 + i * 40, 0.8)
        p.text((80, 92 + i * 40), t, F("hand", 18), INK, anchor="lm")
    illus(p, w - 20, h - 16, size=12)
    return p


def numdot(n, color):
    p = Pic(70, 70, seed=40 + n)
    p.circle(35, 35, 30, color, 4)
    p.text((35, 37), str(n), F("marker", 34), WHITE, anchor="mm")
    return p


def board(name, seed):
    w, h = 300, 96
    p = Pic(w, h, seed=seed)
    p.shape(rrect_pts(4, 4, w - 4, h - 4, 12), MINT, 4, grain=8, color=SIGNINK)
    p.rect(22, 30, 58, 66, (217, 119, 87, 255), 4)
    p.rect(34, 18, 46, 78, (217, 119, 87, 255), 3)
    p.text((78, h / 2), name, F("marker", 34), SIGNINK, anchor="lm")
    return p


def doctor():
    p = note_card([], 300, 200, 51)
    p.text((150, 36), "ONE DOCTOR, ONE VISIT?", F("marker", 19), INK, anchor="mm")
    for i, (ic, t) in enumerate((("tooth", "teeth"), ("eye", "eyes"), ("arm", "arm"))):
        icon(p, ic, 60 + i * 90, 106, 1.3)
        p.text((60 + i * 90, 160), t, F("hand", 19), MUTED, anchor="mm")
    return p


def slip(text, dark=False, w=300):
    p = Pic(w, 56, seed=len(text))
    if dark:
        p.fill(rrect_pts(0, 0, w, 56, 12, 4), TERM, grain=5)
        p.text((18, 28), text, F("mono", 19), GREEN, anchor="lm")
    else:
        paper_card(p, w, 56, KRAFT, amp=1.2)
        p.text((18, 28), text, F("mono", 19), (40, 70, 120, 255), anchor="lm")
    return p


def stamp(text, w=560, h=150):
    p = Pic(w, h, seed=77)
    p.shape(rrect_pts(8, 8, w - 8, h - 8, 10), None, 7, color=CORALC)
    p.shape(rrect_pts(20, 20, w - 20, h - 20, 8), None, 3, color=CORALC)
    p.text((w / 2, h / 2), text, F("marker", 50), CORALC, anchor="mm")
    return p


def mat():
    w, h = 1100, 560
    p = Pic(w, h, seed=81)
    p.shape(rrect_pts(0, 0, w, h, 14), (58, 120, 92, 255), 3, grain=8, color=(36, 84, 62, 255))
    for x in range(40, w, 40):
        p.ink([(x, 14), (x, h - 14)], 1.2 if x % 200 else 2.4, (120, 176, 146, 255), amp=.1)
    for y in range(40, h, 40):
        p.ink([(14, y), (w - 14, y)], 1.2 if y % 200 else 2.4, (120, 176, 146, 255), amp=.1)
    return p


def proto(kind):
    bg = {"a": CREAM, "b": WHITE, "c": LAV}[kind]
    p = window(320, 230, "pricing · " + {"a": "cards", "b": "table", "c": "quiz"}[kind], bg, seed=90 + ord(kind))
    if kind == "a":
        for i, (n, pr) in enumerate((("Free", "$0"), ("Pro", "$12"), ("Team", "$39"))):
            x = 16 + i * 98
            p.shape(rrect_pts(x, 56, x + 90, 190, 8), WHITE, 2.5, grain=3, color=AMBER if i == 1 else (214, 196, 160, 255))
            p.text((x + 45, 84), n, F("inter7", 15), NAVY, anchor="mm")
            p.text((x + 45, 124), pr, F("inter7", 22), (176, 108, 24, 255), anchor="mm")
            p.rect(x + 14, 156, x + 76, 178, AMBER, 6)
    elif kind == "b":
        p.rect(16, 52, 304, 78, FOREST, 4)
        for j, h in enumerate(("", "Free", "Pro", "Team")):
            p.text((60 + j * 70, 65), h, F("inter7", 13), WHITE, anchor="mm")
        for i, f in enumerate(("Checks", "Calls", "History")):
            y = 98 + i * 34
            p.text((24, y), f, F("inter5", 13), INK, anchor="lm")
            for j in range(3):
                p.text((130 + j * 70, y), "✓" if j >= i else "–", F("inter7", 15), FOREST, anchor="mm")
    else:
        p.text((160, 74), "What do you need?", F("inter7", 17), PURPLE, anchor="mm")
        for i, t in enumerate(("Just me", "A small team", "Many sites")):
            p.shape(rrect_pts(50, 98 + i * 38, 270, 128 + i * 38, 10), WHITE, 2.5, grain=3, color=PURPLE)
            p.text((160, 113 + i * 38), t, F("inter5", 14), PURPLE, anchor="mm")
    illus(p, 308, 222, size=11)
    return p


def cursor():
    p = Pic(44, 60, seed=5)
    pts = [(4, 4), (4, 48), (16, 37), (25, 56), (33, 52), (24, 34), (40, 34), (4, 4)]
    p.shape(pts, WHITE, 3.5, grain=0)
    return p


def binder():
    w, h = 540, 560
    p = Pic(w, h, seed=101)
    p.shape(rrect_pts(0, 0, w - 30, h, 14), COBALT, 4, grain=10)
    p.fill([(x + 46, y + 22) for x, y in cut_edge(w - 110, h - 44, 102, amp=1.0)], CARD, grain=6)
    for i in range(6):
        p.circle(34, 60 + i * 88, 11, (200, 204, 212, 255), 3)
    for i, (t, c) in enumerate((("Colors", (178, 200, 170, 255)), ("Type", KRAFT), ("Buttons", CREAM))):
        p.shape(rrect_pts(w - 64, 70 + i * 120, w - 2, 170 + i * 120, 8), c, 3, grain=6)
        p.text((w - 33, 120 + i * 120), t, F("hand", 16), INK, anchor="mm", rotate=-90)
    p.text((76, 64), "DESIGN.md", F("marker", 36), COBALT, anchor="lm")
    rows = [("Colors", None), ("navy #14213D · amber #F2A541", 0), ("Type scale", None), ("H1   42px", 0), ("Body   16px", 0),
            ("Buttons", None), ("amber · radius 10px", 0)]
    for i, (t, sub) in enumerate(rows):
        p.text((88 if sub is not None else 76, 130 + i * 52), t, F("hand", 21 if sub is not None else 24), MUTED if sub is not None else INK, anchor="lm")
    illus(p, w - 80, h - 34)
    return p


def faq(fixed=False):
    p = window(600, 380, "nightwatch.app/faq", NAVY, seed=111)
    p.text((40, 76), "FAQ", F("inter7", 30), PALE, anchor="lm")
    qs = ("How often do you check my site?", "When do you call me?", "Can I pause alerts at night?", "What counts as a failure?")
    size, gap = (19, 64) if fixed else (11, 30)
    for i, q in enumerate(qs):
        p.text((40, 120 + i * gap), q, F("inter7", size), PALE, anchor="lm")
        p.text((40, 120 + i * gap + size + 4), "Every 30 seconds, from three regions.", F("inter4", size - 3), GREYBLUE, anchor="lm")
    illus(p, 586, 370, dark=True)
    return p


def book(title, sub, color, seed):
    p = Pic(280, 170, seed=seed)
    p.shape(rrect_pts(0, 0, 280, 170, 10), color, 4, grain=10)
    p.rect(14, 0, 30, 170, (0, 0, 0, 40))
    p.text((150, 66), title, F("marker", 22), CARD, anchor="mm")
    p.text((150, 112), sub, F("marker", 30), (255, 214, 120, 255), anchor="mm")
    return p


def beam():
    p = Pic(1100, 90, seed=9)
    for i in range(18):
        p.rect(0, i * 5, 1100, i * 5 + 5, (120, 210, 190, int(90 * (1 - abs(i - 9) / 9))))
    return p


def pcard():
    w, h = 720, 440
    p = Pic(w, h, seed=121)
    paper_card(p, w, h, CARD, amp=1.2)
    for y in range(120, h - 20, 52):
        p.ink([(20, y), (w - 20, y)], 1.6, (160, 190, 220, 255), amp=.2)
    p.ink([(80, 14), (80, h - 14)], 2, (232, 140, 140, 255), amp=.2)
    p.text((104, 70), "Principles", F("marker", 44), INK, anchor="lm")
    return p


def lighthouse():
    w, h = 240, 400
    p = Pic(w, h, seed=131)
    body = [(96, 110), (144, 110), (170, 370), (70, 370)]
    p.shape(rrect_pts(10, 10, w - 10, h - 10, 30), CARD, 3, grain=4, color=(220, 210, 190, 255))
    p.fill([(120, 80), (230, 40), (230, 130)], (242, 165, 65, 120), grain=0)
    p.shape(body, NAVY, 3, grain=6)
    p.rect(98, 70, 142, 110, AMBER, 6)
    for y in (180, 260):
        p.rect(84 + (y - 110) * 26 // 260, y, 156 - (y - 110) * 26 // 260, y + 22, (230, 224, 210, 255))
    return p


def polaroid(kind, seed):
    p = Pic(200, 220, seed=seed)
    paper_card(p, 200, 220, CARD, amp=1.0)
    p.rect(14, 14, 186, 170, {"alarm": (230, 222, 206, 255), "night": NAVY, "pager": (214, 226, 218, 255)}[kind])
    if kind == "alarm":
        p.circle(100, 92, 44, WHITE, 4)
        p.circle(100, 92, 9, (214, 69, 69, 255), 0)
    elif kind == "night":
        p.circle(140, 54, 18, (245, 230, 180, 255), 0)
        p.rect(40, 100, 110, 160, (60, 80, 120, 255))
        p.rect(56, 112, 92, 140, AMBER)
    else:
        p.shape(rrect_pts(50, 50, 150, 140, 10), (60, 64, 70, 255), 4, grain=4)
        p.rect(64, 64, 136, 96, (170, 210, 150, 255), 4)
        p.text((100, 80), "SITE DOWN", F("inter7", 10), INK, anchor="mm")
    p.text((100, 194), {"alarm": "smoke alarm", "night": "night shift", "pager": "on-call pager"}[kind], F("hand", 17), MUTED, anchor="mm")
    return p


def film():
    sv = lambda f, n, sh=True: save(f, n, sh)  # noqa: E731
    sv(patch(940, 85, p_distill), "patch-distill", False)
    sv(patch(680, 150, p_typeset), "patch-typeset", False)
    sv(patch(940, 112, p_live), "patch-live", False)
    sv(tag("v2 · HEALTHY", 260, 64, MINT), "wristband-v2")
    t = term_screen(600, 300, "zsh — nightwatch", seed=21)
    t.text((28, 84), "$", F("mono", 22), DIM, anchor="lm")
    sv(t, "term-base")
    for n, s_, c in (("skill", "/impeccable", GREEN), ("cmd", "critique", GREEN), ("target", "<target>", AMBER),
                     ("path", "src/pages/home.tsx", AMBER), ("out1", "- design director: browsing...", DIM), ("out2", "- rule scanner: reading code...", DIM)):
        sv(tok(s_, c, 18 if n.startswith("out") else 22), "tok-" + n, False)
    b = window(220, 140, "browser", seed=31)
    icon(b, "eye", 110, 88, 1.4)
    sv(b, "mini-browser")
    for i, (ic, lines) in enumerate((("spinner", ["Show what's", "happening"]), ("eye", ["Show it, don't", "make them remember"]),
                                     ("undo", ["Easy undo,", "easy recovery"]))):
        sv(note_card(lines, 270, 110, 70 + i, ic, 19), f"heur-{i + 1}")
    sv(card(["Jakob Nielsen ·", "10 Usability Heuristics"], 300, 92, 75, size=19), "heur-src")
    for i, c in enumerate(("Plan A", "Add-on", "Trial", "Bundle", "Promo", "Extra")):
        sv(note_card([c], 130, 50, 140 + i, size=18, color=(250, 236, 214, 255)), f"chip-{i}")
    sv(code_win(), "code-win")
    sv(card(["BLACKLIST", "× nested cards", "× gradient text", "× fake buttons", "× pulsing dots"], 220, 190, 80, size=19), "blacklist")
    sv(report(), "report")
    sv(numdot(1, CORALC), "num-1")
    sv(numdot(2, MUTED), "num-2")
    sv(note_card(["1. ____________", "2. ____________", "3. ____________"], 260, 150, 150, size=20), "list-card")
    for i, n in enumerate(("distill", "typeset", "layout", "quieter", "bolder", "clarify", "harden")):
        sv(board(n, 160 + i), "board-" + n)
    sv(doctor(), "doctor")
    sv(slip("/impeccable typeset"), "rx-typeset")
    sv(slip("/impeccable ▌", True, 220), "rx-blank")
    for i, n in enumerate(("distill", "layout", "clarify")):
        sv(slip("/impeccable " + n, w=270), f"rx-s{i}")
    sv(slip("/impeccable document", True, 330), "pill-doc")
    sv(stamp("TWEAK, DON'T REBUILD", w=700), "stamp-tweak")
    for i, (ic, s_) in enumerate((("user", "Alexandria-Montgomery-Fitz…"), ("empty", "No checks yet · add a site"), ("wifi", "Offline · retrying in 5 s"))):
        sv(note_card([s_], 330, 64, 170 + i, ic, 18), f"edge-{i + 1}")
    sv(mat(), "mat")
    for k in "abc":
        sv(proto(k), "proto-" + k)
    sv(cursor(), "cursor")
    sv(binder(), "binder")
    sv(faq(), "faq")
    sv(patch(560, 270, lambda p: [p.text((0, 10 + i * 64), q, F("inter7", 19), PALE) or p.text((0, 36 + i * 64), "Every 30 seconds, from three regions.", F("inter4", 16), GREYBLUE)
                                  for i, q in enumerate(("How often do you check my site?", "When do you call me?", "Can I pause alerts at night?", "What counts as a failure?"))]), "faq-fixed", False)
    sv(book("Employee Handbook", "2023", (120, 84, 60, 255), 181), "book-2023")
    sv(book("Employee Handbook", "TODAY", COBALT, 182), "book-today")
    sv(beam(), "beam", False)
    sv(pcard(), "pcard")
    sv(lighthouse(), "lighthouse")
    for i, k in enumerate(("alarm", "night", "pager")):
        sv(polaroid(k, 190 + i), f"ref-{i + 1}")


def main():
    save(page(True), "page-skel")
    save(page(), "page-full", shade=False)
    save(kraft(1050, 630, 31), "page-kraft")
    save(tag("PATIENT · v1", 250, 64), "wristband")
    for name, arrow, seed in (("FIND", (-0.7, -0.7), 41), ("FIX", (1, 0), 42), ("LOCK", (0, 1), 43)):
        save(sign(name, arrow, seed), f"sign-{name.lower()}")
    save(chart(), "chart")
    save(kraft(510, 690, 51), "chart-kraft")
    save(terminal(), "terminal")
    save(badge("DESIGN DIRECTOR", "browser · 10 heuristics", (156, 201, 184, 255), 61), "badge-director")
    save(badge("RULE SCANNER", "code · blacklist", (232, 210, 176, 255), 62), "badge-scanner")
    for i, lines in enumerate((["Show what's", "happening"], ["Show it, don't make", "people remember"], ["Easy undo,", "easy recovery"])):
        save(card(lines, 250, 92, 70 + i), f"heur-{i + 1}")
    save(card(["Jakob Nielsen ·", "10 Usability Heuristics"], 300, 92, 75, size=19), "heur-src")
    save(card(["BLACKLIST", "× nested cards", "× gradient text", "× fake buttons", "× pulsing dots"], 220, 190, 80, size=19), "blacklist")
    film()
    print("写出", OUT)


if __name__ == "__main__":
    main()
