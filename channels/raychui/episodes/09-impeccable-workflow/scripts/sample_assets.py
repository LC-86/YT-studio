"""第九期定调小样素材（设计诊所：病人页 ①、分诊台 ②、方向牌）。复用 paperkit.drawing。
    RAYCHUI_MEDIA_ROOT=… uv run --quiet --with pillow --with numpy python -I scripts/sample_assets.py
写到 $RAYCHUI_MEDIA_ROOT/episodes/09-impeccable-workflow/sample/assets/（规范编号见《视觉设计稿.md》第 5、6 节）。"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "parts"))
from paperkit.drawing import (CARD, INK, MUTED, F, Pic, illus, paper_card, rrect_pts, shadow, term_screen,  # noqa: E402
                              traffic, cut_edge)
from paperkit.media import root  # noqa: E402

OUT = root() / "episodes/09-impeccable-workflow/sample/assets"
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
    p.text((52, 166), "→ design director: browsing…", F("mono", 18), dim, anchor="lm")
    p.text((52, 196), "→ rule scanner: reading code…", F("mono", 18), dim, anchor="lm")
    return p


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
    print("写出", OUT)


if __name__ == "__main__":
    main()
