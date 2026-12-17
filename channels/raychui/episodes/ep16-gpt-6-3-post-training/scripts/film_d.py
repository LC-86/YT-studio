"""P33–P50：偷懒的裁判 → 回机器前重跑、对比、改坏 → 刷分 → 锁住的 API → 人坐在最后一道 → 结尾三问。"""
from film_kit import *
from film_a import ILL, house, lampdot, movie, ext
from film_b import quote_ring, nose_svg, body_svg, NW
from film_c import MB, part, mkeys, lamp, dome, needle, waver, press, rollers, mshake, feed, beam, onmachine, mini_sheet, lines, robot
from machine_kit import scene3d, screw

JUDGE = "#6a4fa0"          # 裁判盖的章一律紫色：绿色只留给真正合格


def gauge(name, label, wid=380):
    """半圆表盘，左红右绿；指针另放。"""
    r = wid / 2 - 34
    cx, cy = wid / 2, wid / 2 - 6
    arc = lambda a, b, c: f"<path d='M{cx - r * math.cos(a):.1f} {cy - r * math.sin(a):.1f} A{r} {r} 0 0 1 {cx - r * math.cos(b):.1f} {cy - r * math.sin(b):.1f}' fill='none' stroke='{c}' stroke-width='26'/>"
    lib.add(name, wid, wid / 2 + 90, f"<div class='a' style='left:8px;top:6px;width:{wid - 28}px;height:{wid / 2 + 66}px;border-radius:{wid / 2}px {wid / 2}px 16px 16px;background:linear-gradient(170deg,#fffdf6,#ece0c8);border:7px solid {WARM};box-shadow:5px 8px 7px rgba(40,28,14,.32)'></div>"
            + svg(wid, wid / 2 + 40, f"<g transform='translate(0 18)'>{arc(.1, 1.0, '#d0512f')}{arc(1.06, 2.05, '#e9c25a')}{arc(2.11, 3.04, '#3f9e60')}</g>") + T(0, wid / 2 + 22, label, 34, wid=wid - 10, align="center"))


def seat_html():
    """人坐在纸板椅上：断笔手绘，字写在椅背顶上的牌子里。"""
    line = lambda pts, s, wd=8, c=WARM: f"<path d='{hand_d(pts, seed=s, amp=1.6, step=14)}' fill='none' stroke='{c}' stroke-width='{wd}' stroke-linecap='round' stroke-linejoin='round'/>"
    ring = lambda x, y, rx, ry, s, wd, f="none": f"<path d='{ell(x, y, rx, ry, seed=s)}' fill='{f}' stroke='{WARM}' stroke-width='{wd}' stroke-linecap='round'/>"
    chair = "".join(board(x, 96, 24, 384, KRAFT, seed=640 + k, edge=0, line=(4, 6)) for k, x in enumerate((44, 230))) + board(30, 372, 238, 34, KRAFT, seed=643, edge=8)
    sign = board(16, 12, 264, 112, CREAM, seed=644, edge=8, inner=T(0, 10, "HUMAN<br>REVIEW", 41, wid=264, align="center")) + screw(34, 30) + screw(262, 30)
    hair = "".join(line([(104 + i * 11, 186 - (i % 3) * 5), (110 + i * 10, 148 + (i % 2) * 9), (122 + i * 9, 176 - (i % 2) * 10)], 650 + i, 5) for i in range(8)) + line([(98, 208), (92, 186), (106, 164)], 660, 5) + line([(200, 206), (206, 184), (192, 162)], 661, 5)
    body = f"<path d='M112 268 L186 264 L198 372 L100 374Z' fill='#78aac0'/>" + ink([(112, 268), (186, 264), (198, 372), (100, 374)], seed=662, w=(5, 8)) + "".join(line([(112 + i * 15, 280 + i % 2 * 8), (106 + i * 17, 362 - i % 3 * 8)], 663 + i, 3, "#3d6c84") for i in range(6))
    arms = line([(114, 284), (82, 318), (90, 350)], 671, 8) + line([(186, 282), (222, 312), (216, 344)], 672, 8) + ring(92, 356, 10, 9, 673, 6, "#fffdf6") + ring(214, 350, 10, 9, 674, 6, "#fffdf6") + line([(206, 366), (232, 318)], 675, 9, "#C93A2E")
    legs = line([(124, 376), (112, 420), (116, 468)], 676, 9) + line([(176, 376), (186, 420), (182, 468)], 677, 9) + "".join(f"<ellipse cx='{x}' cy='474' rx='22' ry='9' fill='{WARM}'/>" for x in (108, 190))
    face = ring(149, 212, 50, 50, 678, 6, "#fffdf6") + ring(148, 213, 47, 51, 679, 3) + "".join(ring(x, 208, 13, 13, 680 + x, 4, "#fffdf6") + f"<circle cx='{x + 2}' cy='210' r='5' fill='{WARM}'/>" for x in (130, 168)) + line([(143, 208), (155, 207)], 690, 4) + line([(128, 236), (148, 246), (172, 234)], 691, 6)
    return chair + sign + svg(300, 506, legs + body + arms + face + hair)


def hand_on(st, gx, gy, t, wid=380, sc=1.0):
    """表盘上的指针。"""
    return st.put("ghand", gx + wid / 2 - 12, gy + wid / 2 + 12 - 122, t, "cut", rot=-78, sc=sc, style=dict(transformOrigin="50% 93%"))


def assets():
    W_ = lib.add
    ITEMS["mag2"] = dict(src=A["magnifier"]["src"], hand="R", dx=-150, dy=-138, width=170, transformOrigin="70% 70%")
    # ---- P33–P36 裁判
    W_("belt", 1330, 110, board(12, 12, 1290, 46, ("#5c5348", "#3f382f"), seed=501, edge=12) + "".join(f"<div class='a' style='left:{60 + i * 226}px;top:56px;width:44px;height:44px;border-radius:50%;background:#d9d2c4;border:7px solid {WARM}'></div>" for i in range(6)))
    house("jh_bad", 190, 160, .05, None, seed=503)
    house("jh_ok", 190, 160, 1.0, None, seed=504)
    mini_sheet("jr_bad", T(14, 8, "refund: $0", 38, "#3c352c", "kalam") + lines(22, 66, (140, 110), 26), 505, w_=190, h=140)
    mini_sheet("jr_blank", T(14, 8, "Hi [NAME]", 38, "#3c352c", "kalam") + lines(22, 66, (120, 150), 26), 506, w_=190, h=140)
    W_("pstamp", 150, 190, f"<div class='a' style='left:62px;top:0;width:26px;height:92px;border-radius:12px;background:linear-gradient(90deg,#a98ad2,#6a4fa0);border:6px solid {WARM}'></div><div class='a' style='left:10px;top:92px;width:120px;height:46px;border-radius:8px;background:linear-gradient(180deg,#8a6cc0,#5a4190);border:6px solid {WARM}'></div>")
    W_("pmark", 180, 92, f"<div class='a' style='left:10px;top:8px;padding:0 14px;height:60px;border:7px solid {JUDGE};border-radius:10px;transform:rotate(-6deg);opacity:.94'><div class='anton' style='font-size:46px;line-height:60px;color:{JUDGE};letter-spacing:.05em'>PASS</div></div>")
    word("bigq", "?", 120, RED)
    for n, g in (("mgood", True), ("mbad", False)):
        W_(n, 104, 92, paper(6, 6, 84, 74, f"<svg class='a' style='left:0;top:0' width='84' height='74'><path d='{'M22 40 L36 54 L62 18' if g else 'M24 18 L60 56 M60 18 L24 56'}' fill='none' stroke='{GREENPEN if g else REDPEN}' stroke-width='10' stroke-linecap='round'/></svg>", 509, "#fffdf6" if g else "#ffe6dd", line=True))
    W_("pm", 74, 40, f"<div class='anton a' style='left:6px;top:2px;font-size:25px;line-height:30px;color:{JUDGE};border:4px solid {JUDGE};border-radius:6px;padding:0 5px;transform:rotate(-7deg)'>PASS</div>")
    gauge("g_acc", "ACCURACY")
    gauge("g_fail", "FAILURES CAUGHT", 420)
    gauge("g_pass", "PASSES APPROVED", 420)
    W_("ghand", 24, 132, f"<svg width='24' height='132'><path d='M12 122 L12 12' stroke='{WARM}' stroke-width='10' stroke-linecap='round'/><path d='M3 26 L12 5 L21 26' fill='{WARM}'/><circle cx='12' cy='122' r='10' fill='{WARM}'/></svg>")
    word("n95", "95%", 110, "#2f5c78")
    slip("gex", "the guide's example", 42, seed=511, tp="sage")
    wood("caught0", "FAILURES CAUGHT: 0", 620, 88, 50, seed=512, tone=("#fbe3d8", "#f0c6b4"))
    wood("gold_t", "GOLD SET", 300, 78, 48, seed=513, tone=("#f6dc86", "#e0b444"))
    scrib("gold_s", "labeled by a human expert", 44)
    for i, ok in enumerate((True, False, True)):
        mini_sheet(f"gold{i}", lines(22, 28, (130, 160, 110), 28) + f"<svg class='a' style='left:100px;top:74px' width='90' height='80'><path d='{'M12 42 L32 62 L72 12' if ok else 'M14 12 L68 64 M68 12 L14 64'}' fill='none' stroke='{GREENPEN if ok else REDPEN}' stroke-width='13' stroke-linecap='round'/></svg>", 515 + i, "#fff8de", 200, 160)
    W_("jprompt", 400, 420, paper(14, 16, 360, 376, T(0, 14, "JUDGE PROMPT", 40, wid=360, align="center") + f"<div class='a' style='left:24px;top:72px;width:312px;height:4px;background:#d98b7c'></div>" + T(26, 88, "PASS looks like", 34, GREEN, "kalam") + T(26, 232, "FAIL looks like", 34, RED, "kalam"), 519) + tape("sage", 130, 2, 110, -3))
    word("val_t", "VALIDATION SET", 46)
    for i in range(2):
        W_(f"vm{i}", 90, 70, f"<svg width='90' height='70'><path d='{'M12 36 L32 56 L74 10' if i else 'M16 10 L68 60 M68 10 L16 60'}' fill='none' stroke='{JUDGE}' stroke-width='11' stroke-linecap='round'/></svg>")
        mini_sheet(f"vs{i}", lines(16, 20, (90, 70), 24) + f"<svg class='a' style='left:6px;top:64px' width='70' height='56'><path d='{'M8 30 L24 46 L56 8' if i else 'M12 8 L52 46 M52 8 L12 46'}' fill='none' stroke='{GREENPEN if i else REDPEN}' stroke-width='10' stroke-linecap='round'/></svg>", 521 + i, w_=132, h=124)
    W_("jdial", 90, 90, f"<div class='a' style='left:6px;top:6px;width:66px;height:66px;border-radius:50%;background:#fffdf6;border:6px solid {WARM}'></div><div class='a' style='left:40px;top:14px;width:10px;height:34px;border-radius:5px;background:{RED}'></div>")
    W_("envelope", 330, 220, board(12, 12, 296, 180, ("#efd9a8", "#d8b878"), seed=523, edge=0) + svg(330, 220, f"<path d='M16 18 L160 116 L304 18' fill='none' stroke='{WARM}' stroke-width='7'/>") + f"<div class='a' style='left:140px;top:86px;width:40px;height:40px;border-radius:50%;background:#b6422d;border:5px solid {WARM}'></div>" + T(12, 138, "HELD-OUT SET", 38, wid=296, align="center"))
    slip("nevert", "NEVER TUNED ON", 42, 430, cls="marker", seed=524, tone="#ffe1d6", color=RED, tp=None)
    W_("repcard", 330, 300, paper(14, 14, 290, 262, T(0, 14, "REPORT CARD", 38, wid=290, align="center") + lines(26, 84, (230, 190, 220, 160), 40, "#3f9e60", 14), 526, "#eef7ea", line=True))
    # ---- P37–P41 机器前
    for k, (a, b, c) in enumerate((("PROMPT A", "PROMPT B", "PROMPT C"), ("MODEL 1", "MODEL 2", ""), ("SETTINGS", "SETTINGS ✱", ""))):
        wood(f"ta{k}", a, 330, 84, 50, seed=531 + k, tone=MINT)
        wood(f"tb{k}", b, 360, 84, 50, seed=534 + k, tone=("#f6dc86", "#ebc65a"))
    wood("tc0", "PROMPT C", 340, 84, 50, seed=539, tone=("#e4c7ea", "#c9a2d4"))
    for n, t, tn in (("colA", "RUN A", "#fffdf6"), ("colB", "RUN B", "#fff8de")):
        W_(n, 320, 480, paper(12, 12, 290, 446, T(0, 12, t, 52, wid=290, align="center") + "".join(f"<div class='a' style='left:24px;top:{92 + i * 68}px;width:242px;height:4px;background:{WARM};opacity:.4'></div>" for i in range(5)) + "".join(T(26, 106 + i * 68, f"case {i + 1}", 36, "#3c352c", "kalam") for i in range(5)), 541, tn, line=True))
    for n, g in (("rtick", True), ("rcross", False)):
        W_(n, 80, 64, f"<svg width='80' height='64'><path d='{'M10 34 L28 52 L68 10' if g else 'M16 8 L62 54 M62 8 L16 54'}' fill='none' stroke='{GREENPEN if g else REDPEN}' stroke-width='12' stroke-linecap='round'/></svg>")
    word("bestw", "BEST RUN", 56, GREEN, hl=True, hlc="#cfe9cf")
    slip("of", "old failures", 46, seed=543, tone="#ffe1d6", tp=None)
    slip("pc", "passing cases", 46, seed=544, tone="#dff0df", tp=None)
    W_("wasok", 420, 330, paper(14, 14, 380, 290, T(0, 18, "ORDER STATUS", 42, wid=380, align="center") + lines(34, 90, (300, 250), 34) + T(34, 168, "used to work", 44, "#3c352c", "kalam"), 545, line=True))
    word("regr", "REGRESSION", 66, RED, hl=True, hlc="#ffd9cf")
    slip("ci", "runs on every change", 44, seed=546, tone="#e4eef3", tp="sage")
    W_("live", 560, 150, paper(10, 14, 530, 112, "".join(f"<div class='a' style='left:{20 + i * 168}px;top:22px;width:146px;height:68px;border-radius:12px;border:5px solid {WARM};background:{c}'></div>" + T(20 + i * 168, 32, t, 38, WARM, "kalam", 146, "center") for i, (t, c) in enumerate((("ask", "#e4eef3"), ("reply", "#e4eef3"), ("new!", "#ffd9cf")))), 547))
    word("livew", "LIVE DATA", 54, "#2f5c78")
    mini_sheet("rarec", T(0, 18, "rare failure", 42, RED, "kalam", 250, "center") + lines(26, 90, (190, 150), 30), 549, "#fff0ea", 250, 180)
    mini_sheet("synth", T(0, 18, "synthetic", 42, "#4d3a86", "kalam", 250, "center") + lines(26, 90, (190, 150), 30, "#a893d2"), 550, "#ece6f8", 250, 180)
    word("raret", "RARE", 70, RED)
    scrib("extra", "an extra, not the main set", 46)
    mini_sheet("miss", T(0, 14, "Hi [NAME]", 46, "#3c352c", "kalam", 270, "center") + lines(28, 86, (200, 160, 180), 28), 551, w_=270, h=180)
    word("missw", "MISSED THIS", 52, RED)
    slip("datan", "RESPOND WITH DATA<br>rerun: [NAME] is caught", 46, cls="marker", seed=552, tone="#eef7ea", color=GREEN)
    scrib("guess", "guesswork", 50)
    W_("reality", 440, 100, f"<div class='a' style='left:8px;top:10px;width:420px;height:72px;background:repeating-linear-gradient(92deg,rgba(255,255,255,.14) 0 3px,transparent 3px 9px),linear-gradient(180deg,#ea5a41,#c93a2e);clip-path:polygon(0 8%,2% 30%,0 48%,2% 70%,0 96%,98% 100%,100% 78%,98% 55%,100% 33%,98% 0);filter:drop-shadow(3px 6px 4px rgba(0,0,0,.4))'></div>" + T(8, 16, "REALITY CHECK", 50, "#fff6e6", wid=420, align="center"))
    W_("rh", 440, 210, board(16, 12, 390, 160, ("#f7b9a6", "#e58a70"), seed=553, edge=8, noise=.4, inner=T(0, 14, "REWARD<br>HACKING", 56, wid=390, align="center")))
    robot("cheat", 260, 360, ("#c9564a", "#97352b"), eyes="sly", extra=f"<div class='a' style='left:44px;top:112px;width:172px;height:34px;background:#2b2722;opacity:.0'></div>")
    mini_sheet("sneak", T(0, 12, "TASK", 40, wid=230, align="center") + T(0, 66, "all done ;)", 44, "#3c352c", "kalam", 230, "center"), 555, w_=230, h=150)
    mini_sheet("sneak2", T(0, 12, "TASK", 40, wid=230, align="center") + T(0, 66, "NOT done", 46, RED, "kalam", 230, "center"), 556, "#fff0ea", 230, 150)
    # ---- P42–P43 刷分
    slip("proto", "ONE DEVELOPER'S<br>PROTOTYPE", 50, cls="marker", seed=561, tp="kraft")
    slip("osrc", "open source", 46, seed=562, tone="#dff0df", tp=None)
    slip("limits", "KNOWN LIMITS<br>see README", 42, seed=563, tone="#fff6cf", color=RED, tp=None)
    W_("trace2", 1130, 210, paper(10, 14, 1100, 170, T(22, 8, "agent run log", 34, "#6b6052", "kalam") + "".join(f"<div class='a' style='left:{22 + i * 270}px;top:60px;width:222px;height:82px;border-radius:12px;border:5px solid {WARM};background:{c}'></div>" + T(22 + i * 270, 78, t, 40, WARM, "kalam", 222, "center") + (T(250 + i * 270, 70, "→", 46, WARM, "kalam") if i < 3 else "") for i, (t, c) in enumerate((("read task", "#e4eef3"), ("edit code", "#e4eef3"), ("edit test ?", "#ffd9cf"), ("all pass", "#e4eef3")))), 564))
    ic = dict(exit=f"<path d='M20 12 H80 V100 H20Z' fill='#c9a06c' stroke='{WARM}' stroke-width='6'/><circle cx='68' cy='58' r='5' fill='{WARM}'/><path d='M90 58 H150 M128 36 L152 58 L128 80' fill='none' stroke='{REDPEN}' stroke-width='10' stroke-linecap='round'/>",
              test=f"<path d='M22 10 H110 V104 H22Z' fill='#fffdf6' stroke='{WARM}' stroke-width='6'/><path d='M36 34 H96 M36 56 H96 M36 78 H76' stroke='#8d806c' stroke-width='7'/><path d='M60 96 L138 22' stroke='{REDPEN}' stroke-width='15' stroke-linecap='round'/>",
              copy=f"<path d='M14 10 H82 V92 H14Z' fill='#dff0df' stroke='{WARM}' stroke-width='6'/><path d='M76 26 H146 V108 H76Z' fill='#fffdf6' stroke='{WARM}' stroke-width='6'/><path d='M90 52 H130 M90 74 H120 M28 36 H62 M28 56 H62' stroke='#8d806c' stroke-width='7'/>",
              patch=f"<circle cx='80' cy='58' r='46' fill='#fffdf6' stroke='{WARM}' stroke-width='7'/><path d='M58 60 L74 76 L104 40' fill='none' stroke='{JUDGE}' stroke-width='11' stroke-linecap='round'/><path d='M36 88 L126 30' stroke='#e9a08f' stroke-width='26'/><path d='M36 88 L126 30' stroke='{REDPEN}' stroke-width='4' stroke-dasharray='0'/>")
    for i, (k, t) in enumerate((("exit", "sys.exit(0)"), ("test", "test rewritten"), ("copy", "answer copied"), ("patch", "validator patched"))):
        W_(f"trick{i}", 290, 250, paper(10, 12, 262, 216, f"<svg class='a' style='left:48px;top:14px' width='170' height='116'>{ic[k]}</svg>" + T(0, 148, t, 35 if i < 3 else 31, WARM, "kalam", 262, "center"), 566 + i, "#fff0ea", line=True) + tape("cream", 90, 2, 90, -4 + i * 3))
    movie("roofslip", 444, 384, [paper(10, 10, 420, 360, f"<div class='a' style='left:14px;top:14px;width:388px;height:328px;border:5px solid {WARM};overflow:hidden'>{scene3d(378, 318, 1 - .72 * i / 29, scale=64, line=3)}</div>", 571) for i in range(30)])
    W_("pmark_b", 330, 150, f"<div class='a' style='left:14px;top:18px;padding:0 22px;height:98px;border:10px solid {JUDGE};border-radius:14px;transform:rotate(-8deg)'><div class='anton' style='font-size:78px;line-height:98px;color:{JUDGE};letter-spacing:.05em'>PASS</div></div>")
    W_("score_py", 640, 280, f"<div class='a' style='left:14px;top:12px;width:606px;height:244px;border-radius:14px;background:#171b2a;box-shadow:5px 9px 10px rgba(40,28,14,.35)'></div><div class='a' style='left:14px;top:12px;width:606px;height:44px;border-radius:14px 14px 0 0;background:#262c40'></div>"
       + "".join(f"<div class='a' style='left:{32 + i * 24}px;top:26px;width:15px;height:15px;border-radius:50%;background:{c}'></div>" for i, c in enumerate(("#ff5f57", "#febc2e", "#28c840"))) + T(0, 20, "scoring script", 24, "#aab2c8", "ui", 640, "center") + T(330, 218, "ILLUSTRATION", 24, "#d6dcf0", "ui", 270, "right", "font-weight:700;letter-spacing:.06em"))
    for n, t in (("sl0", "score = check(render)"), ("sl1", "print(score)"), ("sl2", "score = <b>100</b>")):
        W_(n, 580, 64, f"<div class='mono c a' style='left:4px;top:4px;font-size:42px;font-weight:500;color:#e6eaf7'>{t}</div>", css=lib.CODE_CSS)
    for c in ("off", "green"):
        W_(f"glamp_{c}", 460, 400, f"<div class='a' style='left:170px;top:290px;width:90px;height:60px;background:linear-gradient(90deg,#8a6238,#c9a06c);border:6px solid {WARM};border-radius:8px'></div><div class='a' style='left:150px;top:160px;{bulb(130, c, c != 'off')}'></div>")
    word("means0", "MEANS NOTHING", 44, RED)
    scrib("stillb", "drawing still broken", 48, RED)
    # ---- P44–P46 替身、一家之言、锁住的 API
    slip("mazda2", "OpenAI × Mazda report", 46, seed=581, icon=True, tp="sage")
    gauge("g_narrow", "ONE NARROW SCORE", 420)
    W_("surro", 470, 400, board(20, 20, 420, 340, ("#b9d4df", "#8fb3c4"), seed=583, edge=12) + T(20, 38, "FAST STAND-IN", 46, wid=420, align="center") + T(20, 96, "surrogate model", 40, "#2f5c78", "kalam", 420, "center")
       + f"<svg class='a' style='left:110px;top:150px' width='260' height='200' viewBox='-10 60 290 220'>{nose_svg(.6, sw=9)}</svg>")
    W_("crack", 130, 260, f"<svg width='130' height='260'><path d='M96 6 L58 62 L92 104 L40 158 L74 196 L30 252' fill='none' stroke='{WARM}' stroke-width='20' stroke-linejoin='round'/><path d='M96 6 L58 62 L92 104 L40 158 L74 196 L30 252' fill='none' stroke='#fff2c2' stroke-width='7' stroke-linejoin='round'/></svg>")
    word("errw", "ITS ERRORS", 46, RED)
    W_("nosep", 290, 290, f"<svg width='290' height='290' viewBox='-10 -10 290 290'>{nose_svg(1)}</svg>")
    word("realair", "REAL AIR: STILL MESSY", 50, RED)
    slip("another", "another developer", 48, seed=585, tp="kraft")
    slip("onep", "ONE PERSON'S EXPERIENCE", 50, cls="marker", seed=586, tone="#fff6cf", color=RED)
    word("ctrl", "CONTROLLED STUDY", 56)
    wood("rh2", "REWARD HACKING", 580, 92, 52, seed=587, tone=("#f7b9a6", "#e58a70"))
    scrib("bigch", "biggest challenge, says one developer", 44)
    W_("sign", 420, 330, f"<div class='a' style='left:190px;top:120px;width:24px;height:196px;background:linear-gradient(90deg,#8a6238,#c9a06c);border:5px solid {WARM}'></div>" + board(14, 14, 380, 128, CREAM, seed=588, edge=9, inner=T(0, 34, "DON'T CHEAT", 52, RED, wid=380, align="center")))
    W_("wall", 150, 640, board(16, 12, 112, 600, KRAFT, seed=591, edge=12) + "".join(f"<div class='a' style='left:16px;top:{60 + i * 74}px;width:112px;height:5px;background:{WARM};opacity:.5'></div><div class='a' style='left:{50 if i % 2 else 92}px;top:{(60 + i * 74) - 69}px;width:5px;height:69px;background:{WARM};opacity:.5'></div>" for i in range(8)))
    for n, c, g in (("api_off", "#a99c85", "none"), ("api_on", "#4f93b5", "0 0 26px 10px rgba(79,147,181,.55)")):
        W_(n, 260, 190, f"<div class='a' style='left:26px;top:26px;width:200px;height:130px;border-radius:16px;background:linear-gradient(160deg,#fffdf6,#e6dcc6);border:8px solid {WARM}'></div><div class='a' style='left:52px;top:50px;width:148px;height:82px;border-radius:14px;background:{c};border:6px solid {WARM};box-shadow:{g}'></div>" + T(52, 60, "API", 50, "#fffdf6", wid=160, align="center"))
    W_("gcode", 560, 330, f"<div class='a' style='left:14px;top:12px;width:526px;height:290px;border-radius:14px;background:#171b2a;box-shadow:5px 9px 10px rgba(40,28,14,.35)'></div><div class='a' style='left:14px;top:12px;width:526px;height:44px;border-radius:14px 14px 0 0;background:#262c40'></div>" + T(0, 20, "grader code", 24, "#aab2c8", "ui", 560, "center")
       + "".join(f"<div class='mono c a' style='left:44px;top:{76 + i * 66}px;font-size:40px;font-weight:500;color:#e6eaf7'>{t}</div>" for i, t in enumerate(("check(reply)", "compare(truth)", "return score"))), css=lib.CODE_CSS)
    W_("cover", 590, 360, board(14, 12, 556, 318, ("#b9854f", "#8f6234"), seed=593, edge=10) + "".join(f"<div class='a' style='left:{14 + x}px;top:12px;width:10px;height:318px;background:{WARM};opacity:.28'></div>" for x in (139, 278, 417)))
    W_("lock", 170, 210, f"<svg class='a' style='left:0;top:0' width='170' height='120'><path d='M44 110 V66 Q44 18 84 18 Q124 18 124 66 V110' fill='none' stroke='{WARM}' stroke-width='26'/><path d='M44 110 V66 Q44 18 84 18 Q124 18 124 66 V110' fill='none' stroke='#d9d2c4' stroke-width='13'/></svg><div class='a' style='left:16px;top:88px;width:124px;height:92px;border-radius:14px;background:linear-gradient(160deg,#f3cf62,#cf9a2a);border:7px solid {WARM};box-shadow:4px 7px 6px rgba(40,28,14,.35)'></div><div class='a' style='left:76px;top:118px;width:18px;height:36px;border-radius:9px;background:{WARM}'></div>")
    mini_sheet("reqs", T(0, 14, "request", 38, "#2f5c78", "kalam", 170, "center") + lines(22, 70, (120, 90), 22), 595, w_=170, h=120)
    mini_sheet("ress", T(0, 14, "score", 38, GREEN, "kalam", 170, "center") + lines(22, 70, (120, 90), 22, "#3f9e60"), 596, "#eef7ea", 170, 120)
    W_("hpath", 640, 100, f"<div class='a' style='left:10px;top:16px;width:610px;height:62px;background:linear-gradient(180deg,#e9d9ae,#d8c188);border:6px solid {WARM};border-radius:12px'></div>" + T(34, 20, "HONEST PATH →", 46, GREEN))
    for i in range(3):
        W_(f"crump{i}", 110, 100, f"<svg width='110' height='100'><path d='M16 50 L34 18 L62 12 L92 28 L98 62 L74 88 L36 86Z' fill='{('#fffdf6', '#f3ead6', '#ffe1d6')[i]}' stroke='{WARM}' stroke-width='6' stroke-linejoin='round'/><path d='M34 18 L52 48 L92 28 M52 48 L36 86 M52 48 L98 62' fill='none' stroke='{WARM}' stroke-width='4'/></svg>")
    word("shortw", "SHORTCUT", 50, RED)
    # ---- P47–P49 人坐在最后一道
    W_("ans", 420, 300, paper(14, 16, 380, 256, T(0, 16, "ONE REPLY", 46, wid=380, align="center") + T(34, 82, "Sorry for the wait!<br>We'll look into it.", 44, "#3c352c", "kalam"), 601) + tape("cream", 150, 2, 110, -4))
    slip("pa_", "person A: pass", 44, seed=602, tone="#eef7ea", color=GREEN, tp=None)
    slip("pb_", "person B: fail", 44, seed=603, tone="#fff0ea", color=RED, tp=None)
    W_("cmp", 500, 420, paper(14, 14, 460, 386, T(176, 16, "judge", 42, JUDGE) + T(312, 16, "expert", 42, GREEN) + "".join(f"<div class='a' style='left:20px;top:{78 + i * 74}px;width:420px;height:4px;background:{WARM};opacity:.5'></div>" + T(26, 94 + i * 74, f"reply {i + 1}", 38, "#3c352c", "kalam") for i in range(4)), 605, line=True))
    W_("seat", 300, 506, seat_html())
    for c in ("off", "on"):
        W_(f"dlamp_{c}", 240, 240, (f"<div class='a' style='left:10px;top:90px;width:210px;height:150px;background:radial-gradient(ellipse at 50% 0,rgba(255,214,110,.85),rgba(255,214,110,0) 70%)'></div>" if c == "on" else "") + f"<svg class='a' style='left:0;top:0' width='240' height='240'><path d='M115 4 V40' stroke='{WARM}' stroke-width='9'/><path d='M60 96 Q66 40 115 38 Q164 40 170 96Z' fill='#3f9e60' stroke='{WARM}' stroke-width='8'/><ellipse cx='115' cy='100' rx='26' ry='12' fill='{'#fff2c2' if c == 'on' else '#a99c85'}' stroke='{WARM}' stroke-width='5'/></svg>")
    W_("signoff", 330, 110, f"<div class='a' style='left:12px;top:12px;padding:0 16px;height:66px;border:8px solid {GREENPEN};border-radius:12px;transform:rotate(-5deg)'><div class='marker' style='font-size:42px;line-height:64px;color:{GREENPEN}'>SIGNED OFF</div></div>")
    slip("smallw", "START SMALL: one weekly task", 46, seed=611, tp="sage")
    W_("shouldc", 480, 290, paper(14, 16, 440, 246, T(26, 14, "should have said", 42, GREEN, "kalam"), 613, "#eef7ea", line=True))
    scrib("sh0", "Your $40 refund", 50)
    scrib("sh1", "arrives Friday.", 50)
    slip("js2", "judge: fail", 46, seed=615, tone="#e9e4f0", color=JUDGE, tp=None)
    slip("hs2", "human: fail", 46, seed=616, tone="#eef7ea", color=GREEN, tp=None)
    word("agree", "MATCH, SO TRUST GROWS", 46, GREEN)
    W_("qcard", 760, 270, paper(14, 16, 716, 222, T(28, 16, "BEFORE YOU AUTOMATE", 44, RED), 617) + tape("cream", 320, 2, 110, -2))
    scrib("qc0", "1. Can a machine grade it cleanly?", 41)
    scrib("qc1", "2. Obvious shortcuts locked down?", 41)
    slip("yesw", "YES → repeatable grader", 46, seed=619, tone="#dff0df", color=GREEN, tp=None)
    slip("now", "NO → human seat", 46, seed=620, tone="#ffe1d6", color=RED, tp=None)
    # ---- P50
    slip("hasnt", "OpenAI hasn't said why", 48, seed=631, icon=True, tp="kraft")
    for i, (t, tn) in enumerate((("DID IT RUN?", CREAM), ("DID IT MATCH?", CREAM), ("COULD IT CHEAT?", MINT))):
        wood(f"card{i}", t, 450, 84, 44, seed=633 + i, tone=tn)
        wood(f"cardh{i}", t, 450, 84, 44, seed=633 + i, tone=("#ffe98f", "#ffcf3a"))
    W_("ans_s", 300, 220, paper(12, 12, 270, 186, T(0, 14, "REPLY", 40, wid=270, align="center") + lines(28, 74, (200, 170, 190), 30), 637, line=True))


def play(z, S, keep):
    desk, jd, hack, api, light, feed_, train = (S[k] for k in ("desk", "judge", "hack", "api", "light", "feed", "train"))
    # ================= P33 什么都盖 PASS 的裁判
    z.walk(420.95, 422.2, jd, 300, "push", "right")
    cam(421, 422.4, jd, 830, 1.12)
    bl = jd.put("belt", 250, 584)
    rb = jd.put("judge", 1120, 262)
    jl = jd.put("lb_judge", 1060, 170)
    order = ("jh_bad", "jr_bad", "jh_ok", "jr_blank", "jh_bad")
    hits = [w("P33", "pass") + .02 + i * 1.5 for i in range(5)]
    sts = jd.put("pstamp", 930, 190, 421.0, "cut")
    pile = []
    for i, (n, h) in enumerate(zip(order, hits)):
        hh = A[n]["h"]
        e = jd.put(n, 390, 594 - hh + 14, h - 1.5 if i else 421.3, "cut" if i == 0 else "up", .3)
        pm = jd.put("pmark", 915, 594 - hh + 40, h, "cut")
        e.to(h - 1.1, .85, x=895) if i else e.to(422.4, h - 422.46, x=895)
        sts.to(h - .16, .14, y=594 - hh - 116).to(h + .06, .22, y=190)
        for q, dx in ((e, 0), (pm, 20)):
            q.to(h + .32, .6, x=1390 + dx + i * 12).to(h + .95, .2, dy=-i * 10)
            pile.append(q)
        if i:
            z.act(h - (1.4 if i % 2 else 1.3), "slap" if i % 2 else "push", "right")
    z.act(430.0, "shrug", "right")
    qb = jd.put("bigq", 1010, 250, w("P33", "trustworthy"), "stamp", .3, rot=8)
    # ================= P34 19 张过、1 张不过
    away(431.0, bl, sts, qb, gap=.05, dy=420)
    for i, e in enumerate(pile):
        e.to(431.3, .5, y=640, op=0).gone(431.9)
    rb.to(431.3, .4, y=336, ease="cubic"), jl.to(431.3, .4, y=253)
    cam(451.0, 452.2, jd, 910, 1.12)
    jl.to(450.7, .25, op=0).gone(451.0)
    jl = jd.put("lb_judge", 1010, 253, 451.15, "pop", .3)
    gx = jd.put("gex", -26, 250, w("P34", "guide's") - .1, "slide", .35, rot=-1.5)
    tm = w("P34", "far")
    z.act(tm - .1, "cheer", "right")
    mini = []
    for i in range(20):
        x, y = 290 + (i % 10) * 116, 0 + (i // 10) * 110
        e = jd.put("mbad" if i == 13 else "mgood", 1180, 420, tm - .25 + i * .07, "cut", sc=.6)
        e.to(tm - .25 + i * .07, .45, x=x, y=y, sc=1.0, arc=30)
        mini.append(e)
    ta = w("P34", "always")
    z.act(ta, "point", "right")
    pms = [jd.put("pm", 290 + (i % 10) * 116 + 34, (i // 10) * 110 + 52, ta + i * .05, "stamp", .2) for i in range(20)]
    t95 = w("P34", "95%")
    ga = jd.put("g_acc", 474, 270, w("P34", "might") - .35, "pop", .35)
    gh = hand_on(jd, 474, 270, w("P34", "might") - .1)
    gh.to(t95 - .05, .7, rot=74).to(t95 + .7, .2, rot=69)
    n95 = jd.put("n95", 838, 310, t95 + .5, "stamp", .3, rot=-3)
    z.act(440.1, "surprise", "right")
    c0 = jd.put("caught0", 420, 560, w("P34", "never"), "up", .4, rot=-.6)
    r0 = jd.ring(690 - 60 + 4 * 116 * 0 + 64, 154, 66, 58, w("P34", "catch"))
    r1 = jd.ring(994, 616, 50, 44, w("P34", "single"), seed=8)
    # ================= P35 对着专家的标准答案校准
    x0 = jd.cross(890, 330, w("P35", "mislead"), 130, REDPEN, 17)
    z.act(w("P35", "mislead") - .1, "shrug", "right")
    away(445.2, gx, ga, gh, n95, x0, c0, r0, r1, gap=.03, dy=-560)
    away(445.35, *mini, *pms, gap=.008, dy=-420)
    tg = w("P35", "gold")
    z.walk(446.6, 447.2, jd, 300, "present", "right")
    gt = jd.put("gold_t", 420, -14, tg, "stamp", .3)
    gs = [jd.put(f"gold{i}", 420 + i * 200, 130, tg + .25 + i * .2, "left", .45, rot=(-2, 1, -1)[i]) for i in range(3)]
    gl = jd.put("gold_s", 760, 2, w("P35", "labeled"), "wipe", .8)
    z.act(w("P35", "human"), "point", "right")
    z.walk(451.0, 452.0, jd, 1000, "present", "right")
    jp = jd.put("jprompt", 1362, 20, w("P35", "Show"), "down", .45, rot=1)
    jgold = []
    for i, (n, k) in enumerate((("gold0", "pass"), ("gold1", "fail"))):
        jgold.append(jd.put(n, 1462, (120, 268)[i], w("P35", k) - .1, "slide", .35, rot=-1, sc=.56))
    z.walk(454.1, 454.5, jd, 1122, "point", "left")          # 先站到右边，验证集再摆出来，不从它前面走
    dim(454.4, .4, gt, *gs, gl)
    vt = jd.put("val_t", 380, 306, w("P35", "disagreements") - .6, "wipe", .4)
    truth, said = (1, 0, 1, 1, 0), (1, 1, 1, 0, 0)
    vs, vm, vr = [], [], []
    for i in range(5):
        t = w("P35", "disagreements") - .4 + i * .08
        vs.append(jd.put(f"vs{truth[i]}", 380 + i * 132, 372, t, "up", .3))
        vm.append(jd.put(f"vm{said[i]}", 380 + i * 132 + 66, 372 + 70, t + .3, "stamp", .2))
        if truth[i] != said[i]:
            vr.append(jd.ring(380 + i * 132 + 78, 476, 76, 48, w("P35", "disagreements") + .45 + len(vr) * .5, seed=6 + i))
    tt = w("P35", "tune")
    z.act(456.9, "push", "right")
    dl = jd.put("jdial", 1210, 577, 431.8, "pop", .3)
    dl.to(tt, .45, rot=110).to(tt + .55, .45, rot=200)
    rb.to(tt + .1, .15, rot=2).to(tt + .3, .2, rot=0)
    for i in (1, 3):
        vm[i].to(458.0, .15, op=0)
        jd.put(f"vm{truth[i]}", 380 + i * 132 + 66, 442, 458.1 + i * .1, "stamp", .2).away(458.38, dy=-560, d=.45)
    for r_ in vr:
        r_.dim(458.2, 0, .2)
    z.walk(458.5, 459.35, jd, 130, "push", "right")
    away(458.28, vt, *vs, *vm, gap=.01, dy=-560, d=.45)
    env = jd.put("envelope", 190, 474, 459.0, "left", .3)
    g = z.glide(w("P35", "final"), w("P35", "final") + 1.1, jd, 430, "right")
    env.follow("x", [(a, 190 + v) for a, v in g])
    nt = jd.put("nevert", 480, 440, w("P35", "never"), "stamp", .3, rot=-4)
    z.act(w("P35", "never") - .28, "slap", "right")
    rc = jd.put("repcard", 500, 520, w("P35", "report") - .25, "cut")
    jd.els.remove(rc), jd.els.insert(jd.els.index(env), rc)
    rc.to(w("P35", "report") - .25, .6, y=336)
    away(w("P35", "report") - .2, jp, *jgold, gt, *gs, gl, gap=.02, dy=-420)          # 成绩单抽出来，提示纸和金标准一起收走
    z.act(w("P35", "report"), "cheer", "right")
    # ================= P36 两边都看
    GS = 1.3                                        # 两只表占满上半屏
    jl.to(464.2, .2, op=0)
    g1, g2 = jd.put("g_fail", 400, -2, w("P36", "both") - .3, "pop", .35, sc=GS), jd.put("g_pass", 1010, -2, w("P36", "both"), "pop", .35, sc=GS)
    h1, h2 = (hand_on(jd, x, -2 + 72 * (GS - 1), t, 420, GS) for x, t in ((400, w("P36", "both")), (1010, w("P36", "both") + .25)))
    z.act(464.6, "point", "right")
    h1.to(w("P36", "catches"), .8, rot=52).to(w("P36", "catches") + .85, .2, rot=46)
    z.walk(468.4, 469.0, jd, 985, "present", "right")
    h2.to(w("P36", "approves"), .8, rot=62).to(w("P36", "approves") + .85, .2, rot=56)

    # ================= P37 整摞题推进机器，换提示词重跑
    for i in range(3):
        lamp(i, (440, "off"))
    dome((440, "off"))
    needle((440, None), (440.1, 0))
    stack = keep["stack"]
    for i, e in enumerate(stack):
        e.to(440, .05, x=(20, 30, 42, 54)[i], y=(420, 440, 448, 456)[i], rot=0)
    z.walk(470.95, 472.5, desk, -50, "push", "right")
    cam(471, 472.8, desk, 560, 1.2)
    tr = w("P37", "ready") - .6
    g = z.glide(tr, tr + 1.2, desk, 420, "right")
    for i, e in enumerate(stack):
        x1 = e.now["x"]
        e.follow("x", [(a, x1 + v) for a, v in g])
        e.follow("y", [(tr, e.now["y"]), (tr + .5, e.now["y"]), (tr + .9, 250 + i * 8)]) if False else None
        e.to(tr + 1.2, .35, x=800, y=300 + i * 6, sc=.8).gone(tr + 1.56)
    mshake([(tr + 1.3, tr + 1.6, 3)])
    ks = (("prompt", 0), ("switch", 1), ("parameters", 2))
    ta_ = [desk.put(f"ta{i}", 60, 0 + i * 112, 474.0 + i * .12, "left", .35) for i in range(3)]
    tb = []
    z.walk(474.15, 474.6, desk, 530, "point", "left")
    for i, (k, _) in enumerate(ks):
        t = w("P37", k)
        tb.append(desk.put(f"tb{i}", 60, 0 + i * 112, t + .1, "stamp", .28, rot=(-1.5, 1, -1)[i]))
        ta_[i].gone(t + .2)
        z.act(t - .02, "present" if i % 2 else "point", "left")
    tp = w("P37", "same") - .05
    behind(477.25, tp - .25)
    z.walk(477.15, tp - .2, desk, 1352, "push", "left")
    cam(477.2, 478.6, desk, 860, 1.15)
    press(tp)
    rollers([(tp, 484.2, 1)]), mshake([(tp, 482.6, 1.1)])
    dome((tp, "amber"), (484.4, "off"))
    needle((tp, 0), *waver(tp + .1, 484.2), (484.4, 0))
    lamp(0, (tp + .1, "amber"), (484.4, "off"))          # 整摞题有对有错，机器只亮黄灯表示在跑；对错看右边两列
    lamp(1, (tp + .9, "amber"), (484.4, "off"))
    beam(0, "amber", tp + .05, tp + .8), beam(1, "amber", tp + .9, tp + 1.9)
    for i in range(4):
        feed("ttable", tp + i * .9, (tp + i * .9, -200), (tp + i * .9 + .6, 60), (tp + i * .9 + 1.1, 190), (tp + i * .9 + 1.7, 470))
    away(tp + .3, *tb, gap=.06, dy=-420)
    # 两次结果并排
    A_, B_ = (1, 0, 1, 0, 0), (1, 1, 1, 0, 1)
    tc = w("P37", "changed") - .35
    behind(tp + .54, tc + .33)
    z.walk(tp + .5, tc + .35, desk, 690, "point", "left")
    ca = desk.group("runA", 0, 20, 320, 480, [el("colA", 0, 0), *[el("rtick" if v else "rcross", 200, 96 + i * 68) for i, v in enumerate(A_)]], tc - .3, "left", .45)
    cb = desk.group("runB", 325, 20, 320, 480, [el("colB", 0, 0), *[el("rtick" if v else "rcross", 200, 96 + i * 68, w("P37", "changed") + .35 + i * .3, "stamp", .22) for i, v in enumerate(B_)]], tc + .1, "right", .5)
    ts = w("P37", "side")
    z.act(ts - .1, "present", "left")
    z.act(ts + .9, "point", "left")
    cam(ts + .2, ts + 1.4, desk, 640, 1.2)
    tbst = w("P37", "best")
    rb_ = desk.box(327, 24, 627, 474, tbst, "#2f9a55", 10, seed=66)
    bw = desk.put("bestw", 6, 500, tbst + .3, "wipe", .6)
    z.act(tbst, "cheer", "left")
    # ================= P38 新旧混着留；突然坏掉的要看得见
    away(487.75, ca, cb, rb_, bw, gap=.04)
    of = desk.put("of", -60, 20, 488.15, "slide", .3, rot=-2)
    pc = desk.put("pc", 370, 20, w("P38", "passing") - .6, "slide", .3, rot=2)
    z.walk(488.0, 488.4, desk, 766, "present", "left")
    L_ = [desk.put(f"bad{i}", -60 + i * 22, 290 + i * 34, 488.35 + i * .12, "left", .35, rot=(-4, 2, 5)[i]) for i in range(3)]
    R_ = [desk.put(n, 380 + i * 26, 290 + i * 34, w("P38", "passing") - .4 + i * .12, "down", .35, rot=(3, -2, 4)[i]) for i, n in enumerate(("jh_ok", "gold0", "gold2"))]
    tmx = w("P38", "your") - .1
    z.act(tmx - .4, "push", "left")
    g = z.glide(tmx - .15, tmx + .75, desk, 766 - 240, "left")          # 把通过的那一摞推过去，和老失败叠在一起
    for e in R_:
        x1 = e.now["x"]
        e.follow("x", [(a, x1 + v) for a, v in g])
    z.act(tmx + .95, "cheer", "left")
    tr = w("P38", "regressions")
    z.walk(tr - .6, tr - .1, desk, 786, "present", "left")
    away(tr - .35, of, pc, gap=.04, dy=-300)
    for e in (*L_, *R_):
        e.to(tr - .25, .4, op=.3, ease="linear")
    ok = desk.put("wasok", 330, 40, tr, "pop", .35)
    k1 = desk.tick(640, 210, w("P38", "used"), 1.6)
    z.act(w("P38", "used") - .1, "point", "left")
    tb_ = w("P38", "suddenly")
    ok.to(tb_, .1, rot=3).to(tb_ + .12, .1, rot=-3).to(tb_ + .25, .1, rot=1)
    k1.to(tb_, .15, op=0)
    k2 = desk.cross(630, 200, tb_ + .25, 80, REDPEN, 14)
    rg = desk.put("regr", 230, 370, w("P38", "broke"), "stamp", .3, rot=-3)
    z.act(tb_, "surprise", "left")
    # 每次改动都自动跑
    tci = w("P38", "continuous") - .2
    behind(497.16, tci - .25)
    z.walk(497.1, tci - .2, desk, 1352, "push", "left")
    cam(497.0, 498.6, desk, 860, 1.15)
    ci = desk.put("ci", 150, 60, tci + .1, "stamp", .3, rot=-1)
    ci.away(500.3)
    press(tci)
    rollers([(tci, 503.0, 1)]), mshake([(tci, 500.4, 1.1)])
    dome((tci, "amber"), (503.0, "off"))
    needle((tci, 0), *waver(tci + .1, 502.8), (503, 0))
    for i in range(4):          # 按一下，混好的那一摞从进卷口一张张过
        t = tci + .1 + i * 1.0
        feed("ttable", t, (t, -200), (t + .6, 60), (t + 1.1, 190), (t + 1.7, 470))
    away(tci + .05, *L_, *R_, ok, k2, rg, gap=.02, dy=-560)
    lamp(0, (tci + .2, "amber"), (503, "off")), beam(0, "amber", tci + .1, 502.8)
    # 线上日志
    tl = w("P38", "live")
    behind(499.6, tl - .2)
    z.walk(499.55, tl - .05, desk, 190, "push", "right")
    cam(499.6, 501.0, desk, 640, 1.15)
    lv = desk.put("live", 262, 400, tl - .1, "left", .25)
    lw = desk.put("livew", 60, 300, tl, "wipe", .4)
    g = z.glide(tl + .25, tl + 1.5, desk, 430, "right")
    lv.follow("x", [(a, 262 + v) for a, v in g])
    z.walk(503.1, 503.8, desk, 60, "present", "right")
    away(503.1, lv, lw, gap=.05, dy=-560)
    ra = desk.put("rarec", 120, 165, w("P38", "failure") - .1, "right", .45)
    rt = desk.put("raret", 150, 84, w("P38", "rare"), "stamp", .3, rot=-5)
    tsy = w("P38", "synthetic")
    z.act(tsy - .1, "cheer", "right")
    sy = [desk.put("synth", (410, 196, 462)[i], (84, 356, 300)[i], tsy + i * .25, "pop", .3, rot=(4, -3, 5)[i]) for i in range(3)]
    xt = desk.put("extra", 170, 4, w("P38", "extra"), "wipe", .6)
    # ================= P39 漏了就修关卡
    z.walk(509.2, 509.8, desk, 500, "point", "left")
    away(509.35, ra, rt, *sy, xt, gap=.03)
    a0 = desk.put("tb0", 60, 20, 510.0, "left", .35)
    tc_ = w("P39", "change")
    z.act(tc_ - .1, "present", "left")
    a1 = desk.put("tc0", 60, 20, tc_, "stamp", .3, rot=-1.5)
    a0.gone(tc_ + .1)
    tp = w("P39", "same") + .1
    behind(tc_ + .1, tp - .25)
    z.walk(tc_ + .05, tp - .2, desk, 1352, "push", "left")
    cam(tc_ + .1, tp + .2, desk, 860, 1.15)
    press(tp)
    rollers([(tp, 515.2, 1)]), mshake([(tp, 513.4, 1.2)])
    # 第一遍：没填姓名的信混过去了，全绿 —— 漏检
    dome((tp, "amber"), (tp + .95, "green"))
    needle((tp, 0), *waver(tp + .05, tp + .9), (tp + .95, 60))
    lamp(0, (tp + .05, "amber"), (tp + .4, "green")), lamp(1, (tp + .45, "amber"), (tp + .85, "green"))
    feed("jr_blank", tp, (tp, -200), (tp + .4, 60), (tp + .85, 190), (tp + 1.1, 470))
    behind(tp + .36, 513.86)
    z.walk(tp + .32, 513.84, desk, 702, "point", "left")          # 从机器后面绕到书堆这一侧
    tms = w("P39", "miss")
    MX, MY = 300, 300
    ms = desk.put("miss", 700, 480, tms - .1, "cut")
    desk.els.remove(ms), desk.els.insert(0, ms)
    ms.to(tms - .1, .5, x=MX, y=MY, rot=-3)
    mr = desk.ring(MX + 190, MY + 46, 92, 42, tms + .35)          # 红圈圈住没填的 [NAME]
    mw = desk.put("missw", MX - 60, MY - 90, tms + .5, "stamp", .3, rot=-2)
    # 补检查：胶带贴在管占位符的第一关，同一封信再过一次，这次抓住
    tf = w("P39", "refine")
    z.act(tf - .34, "cheer", "right")
    mkeys("gate1", "rotate", [(tf - .5, 0), (tf + .04, 0), (tf + .1, -1.4), (tf + .22, .8), (tf + .34, 0)])
    onmachine("tape_new", -17, 300, tf + .04, "stamp", .2, rot=-48)
    lamp(0, (tf - .05, "off"), (tf + .35, "amber"), (tf + .95, "red")), lamp(1, (tf - .05, "off"))
    dome((tf - .05, "off"), (tf + .35, "amber"), (tf + .95, "red")), needle((tf - .05, None), (tf + .1, 0), (tf + .95, 0), (tf + 1.07, -68), (tf + 1.2, -60))
    feed("jr_blank", tf + .2, (tf + .2, -200), (tf + .6, 60), (516.5, 60), (516.75, -200))
    beam(0, "amber", tf + .4, tf + .95)
    mw.to(tf + .5, .2, op=0, ease="linear").gone(tf + .72)
    z.act(tf + .75, "point", "left")
    xn = desk.cross(MX + 150, MY + 8, tf + 1.02, 76, REDPEN, 15)
    td = w("P39", "data")
    z.act(td - .1, "present", "left")
    away(516.3, ms, mr, xn, a1, gap=0)
    dn = desk.put("datan", 44, 20, td, "slide", .35, rot=-1)
    dd = desk.put("die", 70, 440, td + .5, "pop", .3, rot=12)
    gw = desk.put("guess", 36, 590, w("P39", "guesswork") - .3, "wipe", .3)
    dx = desk.cross(80, 450, w("P39", "guesswork") + .05, 106, REDPEN, 15)
    # ================= P40 变脸
    tw = w("P40", "wrong")
    z.walk(518.5, 519.1, desk, 690, "point", "right")
    away(518.6, dn, dd, gw, dx, gap=.04)
    dome(*[(tw + i * .16, ("red", "green")[i % 2]) for i in range(7)])
    needle(*[(tw + i * .16, (-60, 58)[i % 2]) for i in range(7)])
    mshake([(tw, tw + 1.2, 4)])
    z.act(tw + .1, "surprise", "right")
    desk.put("reality", 216, 26, w("P40", "reality"), "stamp", .3, rot=-4).gone(560)
    z.act(w("P40", "reality") - .08, "point", "left")
    # ================= P41 第三关：刷分
    z.act(523.2, "point", "right")
    cam(523.5, 525.4, desk, 900, 1.2)
    lamp(0, (523.4, "off")), lamp(1, (523.4, "off"))
    lamp(2, (w("P41", "cheat"), "amber"), (w("P41", "cheat") + .5, "off"), (w("P41", "cheat") + .8, "amber"), (w("P41", "cheat") + 1.2, "off"), (w("P41", "cheat") + 1.5, "amber"))
    beam(2, "amber", w("P41", "cheat"), 531)
    z.act(526.6, "present", "right")
    rh = desk.put("rh", 318, 150, w("P41", "reward"), "stamp", .3, rot=-2)
    z.act(w("P41", "reward") - .1, "present", "left")
    ch = desk.put("cheat", 1310, 120, w("P41", "agent") - .9, "right", .5)
    tq = w("P41", "shortcut")
    sn = desk.put("sneak", 1250, 140, w("P41", "takes") - .4, "pop", .3)
    ch.to(tq, .8, y=330), sn.to(tq, .25, x=1260, y=180).to(tq + .28, .7, x=1270, y=560)
    z.act(tq, "surprise", "right")
    tgf = w("P41", "grader")
    dome((tgf, "green")), needle((tgf, 58)), mshake([(tgf, tgf + .4, 3)])
    sn.to(tgf + .3, .5, x=1290, y=200)
    trl = w("P41", "real")
    sn.to(trl - .15, .15, sc=.1).gone(trl + .01)
    s2 = desk.put("sneak2", 1290, 200, trl, "cut", sc=.1)
    s2.to(trl, .2, sc=1.08).to(trl + .22, .1, sc=1.0)
    dome((trl + 1.4, "red")), needle((trl + 1.3, None), (trl + 1.4, -60))          # 绿灯一直亮着，牌子却写没做完：这才叫被骗
    for e in (rh, ch, s2):
        e.gone(560)

    # ================= P42 一位开发者的原型
    z.walk(534.95, 536.35, hack, 405, "present", "right")
    cam(535, 536.5, hack, 800, 1.15)
    pr = hack.put("proto", 20, 10, 536.35, "slide", .4, rot=-2)
    tra = hack.put("trace2", 500, 188, 535.3, "cut")          # 运行记录先在桌上，小炸一到就有东西看
    z.walk(w("P42", "detected") - .5, w("P42", "detected"), hack, 660, "cheer", "right")
    z.hold.append(dict(item="mag2", start=w("P42", "detected") + .05, end=543.2))
    g = z.glide(w("P42", "runtime"), w("P42", "runtime") + 2.4, hack, 1130, "right", act="cheer")
    rt = hack.ring(500 + 22 + 540 + 121, 188 + 115, 136, 62, w("P42", "trajectories"))
    os_ = hack.put("osrc", 60, 190, w("P42", "open-source"), "stamp", .3, rot=2)
    z.walk(543.3, 544.6, hack, 385, "point", "left")
    li = hack.put("limits", -20, 308, w("P42", "limitations"), "stamp", .3, rot=-2)
    z.act(w("P42", "limitations") - .1, "present", "left")
    hq = hack.put("bigq", 1010, 20, w("P42", "reward"), "stamp", .3, rot=6)
    away(548.4, tra, rt, hq, gap=.04)
    q4 = hack.put("q_cl04", 620, -56, w("P42", "wrote") - .6, "down", .5, rot=.4)
    z.act(549.6, "point", "right")
    r4 = quote_ring(hack, "CL04", 620, -56, w("P42", "It", 3) if len([x for x in SP["P42"] if norm(x["text"]) == "it"]) > 2 else w("P42", "catches"))
    tr4 = []
    for i, k in enumerate(("sys.exit(0)", "rewriting", "copying", "validator")):
        tr4.append(hack.put(f"trick{i}", 480 + i * 284, 400, w("P42", k), "stamp", .3, rot=(-2, 1.5, -1, 2)[i]))
        z.act(w("P42", k) - .1, ("present", "point")[i % 2], "right")
    # ================= P43 绿灯不等于修好
    away(557.75, q4, r4, *tr4, pr, os_, li, gap=.03, d=.4)
    z.walk(557.8, 558.2, hack, 210, "present", "right")
    hs = hack.add(E(dict(type="frames", id=_id("roofslip"), src=A["roofslip"]["src"], fps=24, count=30, width=444, height=384, x=300, y=40, clock=dict(start=w("P43", "broken"), end=w("P43", "broken") + 1.26)), 557.95, "left", .4))
    pb = hack.put("pmark_b", 360, 250, w("P43", "pass") + .05, "stamp", .28)
    z.act(w("P43", "broken") - .1, "surprise", "right")
    hs.to(w("P43", "broken"), .12, rot=2).to(w("P43", "broken") + .14, .12, rot=-2).to(w("P43", "broken") + .3, .12, rot=0)
    sp = hack.put("score_py", 880, 20, w("P43", "Even"), "right", .5)
    s0 = hack.put("sl0", 924, 96, w("P43", "our"), "wipe", .5)
    s1 = hack.put("sl1", 924, 178, w("P43", "our") + .4, "wipe", .4)
    ct = hack.put("cheat", 1370, 330, w("P43", "agent") - .5, "up", .4)
    te = w("P43", "edits")
    z.walk(562.4, 563.1, hack, 880, "point", "right")
    ct.to(te - .1, .3, dy=-50, dx=-60)
    st = hack.strike(926, 128, 1440, 124, te + .1, 10)
    s0.to(te + .55, .2, op=0), st.to(te + .55, .2, op=0)
    s2_ = hack.put("sl2", 924, 96, w("P43", "scoring"), "wipe", .5)
    ct.to(te + 1.2, .3, dy=50, dx=60)
    sb = hack.put("stillb", 220, 440, w("P43", "drawing") - .2, "wipe", .5)
    hr = hack.ring(520, 230, 190, 130, w("P43", "drawing") + .2, seed=8)
    tgr = w("P43", "green")
    gl_ = hack.put("glamp_off", 950, 230, tgr - .9, "pop", .3, src=dict(steps=[dict(t=0, v=A["glamp_off"]["src"]), dict(t=round(tgr - .35, 3), v=A["glamp_green"]["src"])]))
    xg = hack.cross(1100, 392, tgr + .12, 130, REDPEN, 18)
    z.act(tgr, "shrug", "right")
    mn = hack.put("means0", 965, 600, w("P43", "means"), "wipe", .4)

    for e in (gl_, xg, mn, ct):
        e.to(568.95, .22, op=.004, ease="linear").to(662, .1, op=1)

    # ================= P44 只盯一个分数
    z.walk(569.08, 570.2, api, 330, "point", "right")
    cam(569, 570.4, api, 800, 1.15)
    gn = api.put("g_narrow", 680, 60, 569.75, "pop", .35)
    nh = hand_on(api, 680, 60, 569.9, 420)
    nh.to(w("P44", "backfire"), .7, rot=66).to(w("P44", "backfire") + .72, .2, rot=58)
    mz = api.put("mazda2", 20, 0, w("P44", "Mazda") - .5, "slide", .4, rot=-1)
    z.walk(572.9, 573.6, api, 190, "present", "right")
    ts = w("P44", "surrogate")
    gn.to(576.4, .2, op=0).gone(576.62), nh.to(576.4, .2, op=0).gone(576.62)          # 表收走，在左边重新立起来，给替身让位
    gn = api.put("g_narrow", 20, 130, 576.75, "pop", .35)
    nh = hand_on(api, 20, 130, 576.95, 420)
    nh.to(576.96, .02, rot=58)
    z.walk(576.5, 577.2, api, 560, "push", "right")
    sg = api.put("surro", 640, 300, ts - .5, "down", .45)
    ck = api.put("crack", 1000, 400, w("P44", "errors") - 1.1, "wipe", .4)
    cb_ = api.put("cheat", 1330, 318, w("P44", "agents") - .2, "right", .5)
    tx = w("P44", "exploit")
    cb_.to(tx, .55, x=1060, rot=-9).to(tx + .6, .15, x=1080).to(tx + .8, .25, x=1048)
    sg.to(tx + .5, .1, rot=-1.5).to(tx + .7, .15, rot=0)
    nh.to(tx + .5, .3, rot=74)
    ew = api.put("errw", 1310, 400, w("P44", "errors"), "stamp", .3, rot=3)
    ti = w("P44", "instead")
    z.act(ti, "point", "right")
    ra_ = api.group("real", 430, -110, 1490, 410, [*[q for q in ()], el("nosep", 130, 60), el("carbody", 374, 60)], ti - .2, "right", .5, sc=.56)
    n_ = A["air_wake"]["frames"]
    t = ti
    while t < 583.6:
        e = el("air_wake", 0, 0, t, "cut", clock=t, fps=30)
        e.gone(min(583.9, t + n_ / 30))
        ra_.kids.append(e)
        t = round(t + n_ / 30, 4)
    rw = api.put("realair", 760, 222, w("P44", "real"), "wipe", .5)
    # ================= P45 一个人的经验
    z.walk(583.2, 583.9, api, 330, "present", "right")
    away(583.1, gn, nh, mz, sg, ck, cb_, ew, ra_, rw, gap=.03, dy=-640)
    an = api.put("another", 20, 0, w("P45", "Another"), "slide", .35, rot=-1.5)
    ag = [api.put(n, 520 + i * 270, 336, w("P45", "agents") + i * .25, "up", .4) for i, n in enumerate(("agent", "cheat", "judge"))]
    z.act(586.0, "point", "right")
    for k in range(3):
        for i, e in enumerate(ag):
            e.to(588.0 + k * .5 + i * .12, .2, dy=-12).to(588.22 + k * .5 + i * .12, .2, dy=12)
    op = api.put("onep", 480, 40, w("P45", "single"), "stamp", .3, rot=-2)
    z.act(w("P45", "single") - .1, "cheer", "right")
    cs = api.put("ctrl", 520, 210, w("P45", "controlled") - .4, "wipe", .4)
    cx = api.strike(530, 258, 1080, 250, w("P45", "study"), 9)
    tr_ = w("P45", "reward")
    ag[0].to(tr_ - .6, .5, op=0).gone(tr_), ag[2].to(tr_ - .6, .5, op=0).gone(tr_)
    away(tr_ - .5, cs, cx, gap=.03, dy=-420)
    rw2 = api.put("rh2", 420, 190, tr_, "stamp", .3, rot=1)
    bc = api.put("bigch", 430, 310, w("P45", "biggest"), "wipe", .5)
    br = api.ring(726, 250, 345, 76, w("P45", "biggest"))
    z.act(w("P45", "biggest") - .1, "point", "right")
    t5 = w("P45", "wrote") - .55
    away(t5 - .2, rw2, bc, br, op, gap=.03)
    q5 = api.put("q_cl05", 500, -10, t5, "down", .45, rot=-.4)
    r5 = quote_ring(api, "CL05", 500, -10, w("P45", "Instructions"))
    ag[1].to(t5, .6, x=1370)
    sgn = api.put("sign", 780, 362, w("P45", "help") - .2, "up", .4, style=dict(transformOrigin="50% 96%"))
    tso = w("P45", "don't")
    ag[1].to(tso, 1.1, x=640)
    for k in range(4):
        ag[1].to(tso + k * .28, .13, dy=-16).to(tso + k * .28 + .14, .13, dy=16)
    api.els.remove(sgn), api.els.append(sgn)
    sgn.to(w("P45", "solve") - .2, .4, rot=-72, sc=.72, dy=-70).to(w("P45", "solve") + .22, .14, rot=-66).to(w("P45", "solve") + .37, .12, rot=-70)
    z.act(w("P45", "solve"), "surprise", "right")
    # ================= P46 把判分代码关到墙后
    away(602.75, q5, r5, an, gap=.03)
    sgn.to(602.9, .5, op=0).gone(603.45)
    ag[1].to(602.95, .6, x=-60, y=336)                       # 作弊的退回左边，换成老实干活的
    ag[1].to(603.3, .25, op=0).gone(603.6)
    wk = api.put("agent", -20, 330, 603.5, "left", .45)
    gc = api.put("gcode", 1010, 60, w("P46", "personal"), "right", .5)
    z.walk(603.1, 604.4, api, 694, "present", "right")
    ti = w("P46", "isolation")
    wl = api.put("wall", 800, 60, ti - .2, "up", .55)
    z.act(ti - .2, "slap", "right")
    ap = api.put("api_off", 744, 250, w("P46", "use"), "pop", .3, src=dict(steps=[dict(t=0, v=A["api_off"]["src"]), dict(t=w("P46", "API"), v=A["api_on"]["src"])]))
    rq = api.put("reqs", 300, 200, w("P46", "API") - .35, "cut")
    rq.to(w("P46", "API") - .3, .7, x=700, y=262, arc=90).to(w("P46", "API") + .42, .15, op=0).gone(w("P46", "API") + .6)
    rs = api.put("ress", 700, 262, w("P46", "API") + .65, "cut")
    rs.to(w("P46", "API") + .65, .7, x=250, y=230, arc=90)
    z.act(w("P46", "API"), "point", "right")
    tcv = w("P46", "code")
    cv = api.put("cover", 996, 46, tcv, "down", .5)
    lk = api.put("lock", 1200, 130, w("P46", "behind") + .2, "stamp", .3)
    tcl = w("P46", "honest")
    hp = api.put("hpath", 250, 596, w("P46", "goal") - .4, "wipe", .5)
    cr = [api.put(f"crump{i}", 360 + i * 130, 572 - (i % 2) * 8, w("P46", "goal") - .2 + i * .08, "down", .3) for i in range(3)]
    z.walk(w("P46", "goal"), tcl - .25, api, 345, "push", "right")
    g = z.glide(tcl, tcl + .9, api, 700, "right")
    for i, e in enumerate(cr):
        x1 = e.now["x"]
        scoop(e, g, x1, 345 + 45, i * 46)          # 手往前推，纸团一个挨一个堆到手前面
        e.to(tcl + .75, .2, op=0, ease="linear")
    sw_ = api.put("shortw", 270, 20, w("P46", "path", 2) - .3, "wipe", .3)
    sl = api.pen([(580, 62), (690, 10), (800, -16), (970, 20)], w("P46", "path", 2) - .1, .35, REDPEN, 9, seed=16)
    tl = w("P46", "least")
    api.put("bigtape", 560, -30, tl, "stamp", .25, rot=-12, sc=.8) if False else None
    xs_ = api.cross(680, -30, tl, 90, REDPEN, 16)
    for e in (sw_, sl, xs_, rs, hp, wk):          # 小炸要从这里往上走：先淡掉，全景里再露面
        e.to(613.95, .2, op=.004, ease="linear").to(662, .1, op=1)
    z.act(tl - .05, "cheer", "right")

    # ================= P47 两个人都说不到一块，就得有人把关
    z.walk(614.1, 615.5, light, 20, "present", "right")
    cam(614.1, 615.7, light, 330, 1.2)
    an_ = light.put("ans", 146, 200, 614.4, "cut")
    a1 = light.put("pa_", 40, 30, w("P47", "disagree"), "slide", .3, rot=-3)
    k1 = light.tick(210, 400, w("P47", "disagree") + .2, 1.8)
    a2 = light.put("pb_", 420, 30, w("P47", "on") + .1, "slide", .3, rot=3)
    k2 = light.cross(400, 396, w("P47", "on") + .3, 80, REDPEN, 14)
    q_ = light.put("bigq", 630, 180, w("P47", "whose"), "stamp", .3, rot=7)
    z.act(w("P47", "whose") - .1, "shrug", "right")
    away(619.4, an_, a1, a2, k1, k2, q_, gap=.03)
    cp = light.put("cmp", 106, 130, w("P47", "guide") - .2, "slide", .4)
    jg = light.put("judge", 690, 345, w("P47", "LLM") - .5, "right", .5)
    J, X = (1, 1, 0, 1), (1, 0, 0, 1)
    m1 = [light.put(f"vm{J[i]}", 290, 224 + i * 74, w("P47", "LLM") + i * .16, "stamp", .2, sc=.85) for i in range(4)]
    z.act(w("P47", "LLM"), "point", "right")
    m2 = [light.put("rtick" if X[i] else "rcross", 436, 226 + i * 74, w("P47", "systematic") + i * .42, "stamp", .22, sc=.9) for i in range(4)]
    rr = light.ring(410, 330, 130, 40, w("P47", "human") , seed=7)
    tce = w("P47", "experts") - .2
    cam(tce - 1.0, tce + .1, light, 420, 1.15)
    jg.to(tce - 1.25, .25, op=0, ease="linear").gone(tce - .98)          # 裁判先退场，小炸再走过去
    OVER.append((light, tce - 1.12, tce - .3, [cp, *m1, *m2, rr]))          # 从对照表后面走过去，不挡字
    z.walk(tce - 1.1, tce - .1, light, 1165, "push", "left")
    chr_ = light.put("seat", 790, 196, tce - .05, "slide", .25)          # 人站定了，椅子才落到手边
    g = z.glide(tce + .25, tce + 1.25, light, 1015, "left")
    chr_.follow("x", [(a, 790 + v) for a, v in g])
    z.act(tce + 1.4, "point", "left")
    dk = light.put("dlamp_off", 690, -40, w("P47", "open-ended"), "down", .4, src=dict(steps=[dict(t=0, v=A["dlamp_off"]["src"]), dict(t=w("P47", "human", 2), v=A["dlamp_on"]["src"])]))
    z.act(w("P47", "human", 2) - .1, "present", "left")
    so = light.put("signoff", 190, 40, w("P47", "safeguard") - .1, "stamp", .3)
    # ================= P48 从一件每周的小事开始
    z.walk(631.5, 632.4, light, 20, "present", "right")
    cam(631.5, 633.0, light, 380, 1.2)
    away(631.3, cp, *m1, *m2, rr, so, gap=0, dy=-620)
    dk.away(631.3, dy=-320), chr_.to(631.22, .25, op=0, ease="linear").gone(631.5)          # 椅子先退淡，小炸再走过去
    sm = light.put("smallw", 90, -10, w("P48", "Start"), "slide", .35, rot=-1)
    wk_ = light.put("week", 90, 120, w("P48", "recurring") - .1, "down", .4, rot=-.6)
    z.act(w("P48", "recurring") - .1, "point", "right")
    wt = light.tick(330, 124, w("P48", "week"), 1.3)
    tb1 = w("P48", "bad")
    z.act(tb1 - .1, "present", "right")
    bd = light.put("bad0", 110, 290, tb1, "left", .45, rot=-2)
    sc_ = light.put("shouldc", 400, 270, w("P48", "Write"), "wipe", .5)
    z.walk(636.7, 637.4, light, 930, "point", "left")
    z.hold.append(dict(item="pen", start=637.45, end=638.9, rotate=bs.wig(637.5, 638.8, 9)))
    s_0 = light.put("sh0", 440, 352, w("P48", "should") - .1, "wipe", .5)
    s_1 = light.put("sh1", 440, 420, w("P48", "have") + .3, "wipe", .5)
    z.walk(639.0, 639.7, light, 20, "present", "right")
    tj = w("P48", "LLM")
    jg2 = light.put("judge", 882, 340, tj, "right", .5)
    js = light.put("js2", 560, 548, w("P48", "check"), "slide", .35, rot=-1)
    hs_ = light.put("hs2", 120, 548, w("P48", "human-labeled"), "slide", .35, rot=1)
    el_ = light.pen([(430, 592), (500, 598), (556, 592)], w("P48", "examples"), .25, GREENPEN, 10)
    z.act(w("P48", "human-labeled"), "point", "right")
    ok_ = light.tick(470, 514, w("P48", "trusting"), 1.5)
    # ================= P49 两个问题，两条路
    away(644.9, sm, wk_, wt, bd, sc_, s_0, s_1, js, hs_, el_, ok_, gap=.02)
    jg2.to(645.0, .5, dx=420, op=0).gone(645.55)
    qc = light.put("qcard", 10, -20, w("P49", "Before") + .25, "pop", .35)
    z.act(645.5, "present", "right")
    q0 = light.put("qc0", 40, 70, w("P49", "can"), "wipe", 1.0)
    q1 = light.put("qc1", 40, 150, w("P49", "have"), "wipe", 1.0)
    z.act(w("P49", "can"), "point", "right")
    kA = light.tick(700, 60, w("P49", "cleanly") + .25, 1.3)
    kB = light.tick(700, 144, w("P49", "shortcuts") + .3, 1.3)
    ty = w("P49", "yes")
    sA = light.put("ans_s", -300, 408, 650.2, "pop", .4, rot=-2)
    sB = light.put("ans_s", 430, 408, 650.35, "pop", .4, rot=2)
    z.act(ty - .1, "point", "left")
    yw = light.put("yesw", -390, 262, ty, "slide", .35, rot=-1)
    light.put("seat", 872, 196, 652.4, "right", .5)
    tn = w("P49", "not")
    z.walk(tn - .9, tn - .1, light, 350, "push", "right")
    g = z.glide(tn, tn + 1.0, light, 468, "right")
    sB.follow("x", [(a, 430 + v) for a, v in g])
    nw = light.put("now", 420, 262, tn + .2, "slide", .35, rot=1)

    # ================= P50 回到牌子和摊开的纸
    z.walk(657.0, 658.5, desk, 1745, "present", "left")
    cam(657.1, 658.7, desk, 1690, 1.15)
    away(657.1, qc, q0, q1, kA, kB, yw, sA, nw, sB, gap=.02, dy=-560)
    for k, (a, b, c, d) in enumerate(((1768, 248, 1900, 246), (2150, 248, 2330, 246))):
        desk.pen([(a, b), ((a + c) / 2, b + 4), (c, d)], w("P50", "3D" if k == 0 else "code"), .3, REDPEN, 9).to(672.35, .3, op=.004).to(677, .3, op=1)
    z.act(w("P50", "3D") - .1, "point", "right")
    hn = desk.put("hasnt", 1780, 20, w("P50", "hasn't"), "slide", .4, rot=-1)
    z.act(w("P50", "hasn't"), "shrug", "left")
    z.act(w("P50", "theory") - .3, "point", "left")
    keep["rg"].to(113.3, .3, op=0)
    rt2 = desk.ring(1560, 310, 190, 62, w("P50", "theory"), sw=9, seed=19)
    rp = desk.put("ans_s", 1790, 520, w("P50", "agent"), "right", .5, rot=-2) if False else desk.put("ans_s", 1400, 440, w("P50", "agent"), "down", .5, rot=-2)
    hn.to(672.35, .3, op=.004).to(677, .3, op=1)          # 镜头回到机器，右边的纸只剩半截，先收掉
    tk = w("P50", "keep")
    z.walk(672.4, 673.4, desk, 1352, "push", "left")
    cam(672.3, 674.2, desk, 1010, 1.12)
    cards = [desk.put(f"card{i}", 215, 40 + i * 130, w("P50", k), "slide", .35, rot=(-1, 1, -1)[i]) for i, k in enumerate(("questions", "desk", "run"))]
    tp = 673.75
    press(tp)
    rollers([(tp, 676.8, 1)]), mshake([(tp, 676.6, 1.1)])
    dome((600, "off"), (tp, "amber"))
    needle((600, 0), (tp, 0), *waver(tp + .1, 676.5))
    for i, k in enumerate(("run", "match", "cheat")):
        t = w("P50", k)
        lamp(i, (600 + i * .01, "off"), (max(tp + .1, t - .5), "amber"), (t + .05, "green"))
        beam(i, "amber", max(tp + .05, t - .6), t + .05)
        hc = desk.put(f"cardh{i}", 215, 40 + i * 130, t, "wipe", .22, rot=(-1, 1, -1)[i])          # 念到哪条，哪条划黄；不打勾
        hc.to(t, .16, sc=1.05).to(t + .2, .2, sc=1.0)
    tc = w("P50", "cheat")
    feed("ttable", tp, (tp, -262), (674.3, 20), (674.95, 40), (675.2, 170), (675.75, 180), (676.1, 320), (676.7, 330), (677.3, 470))
    dome((tc + .15, "green")), needle((tc + .1, 0), (tc + .25, 70), (tc + .4, 58), (tc + .5, 63))
    z.act(676.0, "point", "left")


def _id(n):
    import film_kit
    return film_kit._id(n)
