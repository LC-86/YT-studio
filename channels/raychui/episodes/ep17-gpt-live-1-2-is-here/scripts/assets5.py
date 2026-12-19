"""U5（P25–P31）冷水角素材：官方限制剪报、X 上 mhm 帖（真截图）；DON'T COUNT ON IT 板与四张便签；
钱的警告、三张小字标签 + 放大镜（放大了还是糊）、mhm 气泡三态、手机摄像头关/开、厨房取景框和路人、想事情的云、插嘴气泡、说明便签、CHECK IT 章。
"""
from __future__ import annotations

from assets import BLUE, REDPEN, SH, SW, add, bubble, card, clip, illus, screen
from assets2 import stamp, word
from kit import GREEN, WARM, board, ink, svg, tape

S = f"stroke='{WARM}' stroke-width='5' fill='none' stroke-linecap='round' stroke-linejoin='round'"


def blur_lines(n, w, size=9, gap=13, x=0, y=0, px=1.3):
    txt = ("Take 1 tablet every 6 hours with food. Do not exceed 4 doses. " * 4)[: int(w / size * 1.9)]
    return "".join(f"<div class='ui a' data-zone='ui' style='left:{x}px;top:{y + i * gap}px;width:{w}px;font-size:{size}px;color:#3c352c;white-space:nowrap;overflow:hidden;filter:blur({px}px)'>{txt}</div>" for i in range(n))


def dont():
    W, H = 620, 600
    add("board_dont", W + 40, H + 40, board(16, 14, W, H, ("#e4ebf1", "#cbd7e2"), seed=301, edge=10, noise=.5, inner=
        f"<div class='marker a' data-zone='demo' style='left:24px;top:16px;font-size:50px;color:{REDPEN}'>DON'T COUNT ON IT</div>"
        f"<div class='kalam a' data-zone='demo' style='left:28px;top:84px;font-size:25px;color:#3f5468'>where live video can slip</div>")
        + tape("sagef", 70, 0, 120, -5) + tape("cream", W - 150, 4, 120, 6))
    for n, t in (("tiny", "tiny print"), ("timing", "bad timing"), ("precise", "precise first try"), ("camera", "on camera")):
        add(f"d_{n}", 280, 130, f"<div class='a' style='left:10px;top:10px;width:256px;height:104px;background:linear-gradient(170deg,#fde7e2,#f6cfc6);"
            f"box-shadow:3px 7px 7px rgba(40,28,14,.26)'></div>" + tape("creams", 100, 0, 80, -4)
            + f"<div class='marker a' data-zone='demo' style='left:10px;width:256px;text-align:center;top:40px;font-size:32px;color:{REDPEN}'>{t}</div>")
    # 双审：板子空 36 秒 → 官方列的三种出错一念到就变成小纸片飞进板底
    for n, t_ in (("quick", "quick moves"), ("small", "small text"), ("skip", "skipped step")):
        add(f"c_{n}", 196, 74, card(176, 54, {"quick": 311, "small": 312, "skip": 313}[n], fill="#fdebe6", x=10, y=10, inner=
            f"<div class='kalam a' data-zone='demo' style='left:0;width:176px;text-align:center;top:8px;font-size:26px;color:{REDPEN}'>{t_}</div>"),
            kind="paper")
    stamp("st_check", "CHECK IT", REDPEN, 64, -2)


def small_print():
    add("note_money", 240, 220, card(210, 190, 311, fill="#fff3c4", rot=4, x=14, y=12, inner=
        f"<div class='marker a' data-zone='demo' style='left:0;width:210px;text-align:center;top:-4px;font-size:110px;color:{REDPEN}'>$</div>"
        f"<div class='kalam a' data-zone='demo' style='left:0;width:210px;text-align:center;top:134px;font-size:28px;color:{WARM}'>real money</div>"))
    add("lab_med", 220, 260, svg(200, 250, f"<rect x='40' y='8' width='120' height='34' rx='6' fill='#fffdf6' {S}/><path d='M30 42 L170 42 L170 236 Q100 248 30 236Z' fill='#f0a64a' {S}/>", 10, 0)
        + f"<div class='a' style='left:50px;top:80px;width:120px;height:130px;background:#fffdf6;border:3px solid {WARM}'></div>"
        + blur_lines(8, 104, x=58, y=88) + f"<div class='kalam a' data-zone='demo' style='left:0;width:220px;text-align:center;top:216px;font-size:24px;color:{WARM}'></div>")
    add("lab_serial", 260, 160, f"<div class='a' style='left:10px;top:20px;width:236px;height:120px;border-radius:10px;background:linear-gradient(160deg,#d9dde1,#a8b0b8);border:4px solid {WARM}'></div>"
        + "".join(f"<div class='a' style='left:{18 + k * 210}px;top:{28 + j * 96}px;width:10px;height:10px;border-radius:50%;background:#5d6670'></div>" for k in range(2) for j in range(2))
        + blur_lines(6, 190, 10, 15, 32, 40, 1.2))
    add("lab_parking", 240, 330, svg(240, 330, f"<path d='M118 200 L118 326' stroke='#6d7378' stroke-width='12'/>", 0, 0)
        + f"<div class='a' style='left:20px;top:6px;width:196px;height:200px;border-radius:8px;background:#fffdf6;border:5px solid {BLUE}'></div>"
        + f"<div class='marker a' data-zone='demo' style='left:30px;top:10px;font-size:48px;color:{BLUE}'>P</div>"
        + blur_lines(9, 170, 9, 14, 34, 70, 1.2))
    add("magnifier", 230, 300, svg(230, 300, f"<path d='M150 170 L214 288' stroke='#6b4a2e' stroke-width='22' stroke-linecap='round'/>", 0, 0)
        + "<div class='a' style='left:10px;top:10px;width:180px;height:180px;border-radius:50%;overflow:hidden;background:rgba(235,246,255,.55)'>"
        + blur_lines(7, 180, 17, 24, 6, 14, 2.4) + "</div>"
        + svg(200, 200, f"<circle cx='100' cy='100' r='90' fill='none' stroke='{WARM}' stroke-width='12'/><path d='M50 56 Q66 36 92 30' stroke='#fff' stroke-width='7' fill='none' stroke-linecap='round'/>", 0, 0))
    word("w_blur", "still blurry", 30, REDPEN, "kalam")


def mhm():
    for n, t in (("mhm", "mhm... mhm..."), ("dots", ". . ."), ("empty", "&nbsp;")):
        bubble(f"bub_{n}", t, 300, 128, tail="left", size=36)
    add("tag_dec16", 440, 90, card(410, 64, 321, fill="#fffdf6", rot=-3, x=10, y=10, inner=
        f"<div class='kalam a' data-zone='demo' style='left:18px;top:10px;font-size:30px;color:{REDPEN}'>Dec 16 · older voice model</div>") + tape("creams", 140, 0, 70, 4))
    clip("clip_limits", "oa-limits", "openai.com/index/introducing-gpt-live-1-2", width=780)
    clip("clip_mhm", "x-mhm", "x.com", width=500)


def camera():
    off = (f"<div class='a' style='inset:0;background:#15181c'></div>"
           + svg(SW, SH, f"<rect x='{SW / 2 - 30}' y='{SH / 2 - 20}' width='44' height='36' rx='7' fill='none' stroke='#8d949b' stroke-width='5'/>"
                         f"<path d='M{SW / 2 + 14} {SH / 2 - 8} L{SW / 2 + 32} {SH / 2 - 18} L{SW / 2 + 32} {SH / 2 + 26} L{SW / 2 + 14} {SH / 2 + 16}Z' fill='#8d949b'/>"
                         f"<path d='M{SW / 2 - 44} {SH / 2 + 40} L{SW / 2 + 44} {SH / 2 - 40}' stroke='#e5483a' stroke-width='6' stroke-linecap='round'/>")
           + f"<div class='kalam a' data-zone='demo' style='left:0;width:{SW}px;text-align:center;top:{SH / 2 + 44}px;font-size:16px;color:#c9c2b4'>camera off</div>")
    screen("scr_off", off, dark=True)
    rec = (f"<div class='a' style='inset:0;background:linear-gradient(180deg,#e9dcc0 0 58%,#b98b55 58%)'></div>"
           + svg(SW, SH, f"<rect x='20' y='60' width='60' height='80' fill='#fffdf6' {S.replace('5', '3', 1)}/><rect x='92' y='130' width='50' height='34' fill='#fffdf6' {S.replace('5', '3', 1)}/>")
           + f"<div class='a' style='left:10px;top:8px;width:16px;height:16px;border-radius:50%;background:#e5483a;box-shadow:0 0 8px #e5483a'></div>"
           + f"<div class='marker a' data-zone='demo' style='left:32px;top:4px;font-size:15px;color:#e5483a'>LIVE</div>")
    screen("scr_rec", rec)
    # 厨房一角（手绘）：橱柜、台面、台面上的信件；路人另画一张好走过去
    W, H = 600, 430
    kit_ = svg(W, H, f"<path d='M20 250 L580 250 L580 330 L20 330Z' fill='#e6c897' {S}/>"
                     f"<rect x='40' y='40' width='200' height='130' fill='#fbf4e4' {S}/><path d='M140 40 L140 170' {S}/>"
                     f"<rect x='300' y='60' width='150' height='110' fill='#d7e6f2' {S}/><path d='M375 60 L375 170 M300 115 L450 115' {S}/>"
                     f"<path d='M70 250 L80 210 L120 210 L130 250' fill='#c3cad1' {S}/>"
                     f"<rect x='360' y='222' width='70' height='30' fill='#fffdf6' transform='rotate(-6 395 237)' {S.replace('5', '4', 1)}/>"
                     f"<rect x='380' y='212' width='70' height='30' fill='#fffdf6' transform='rotate(5 415 227)' {S.replace('5', '4', 1)}/>"
                     f"<path d='M384 216 L415 232 L446 216' {S.replace('5', '3', 1)}/>", 0, 0)
    add("kitchen", W + 30, H + 30, card(W, H, 331, fill="#fbf8f0", x=10, y=10, inner=kit_ + illus(20, H - 22, "#8a7d68", 10)
        + f"<div class='kalam a' data-zone='demo' style='left:400px;top:340px;font-size:26px;color:{WARM}'>the mail</div>"))
    add("passerby", 130, 250, svg(130, 250, f"<circle cx='65' cy='36' r='26' fill='#9aa3ab' {S}/><path d='M24 240 L30 110 Q65 70 100 110 L106 240Z' fill='#9aa3ab' {S}/>"))
    add("frame_br", 660, 490, svg(660, 490, "".join(f"<path d='{d}' stroke='{REDPEN}' stroke-width='11' fill='none' stroke-linecap='round' stroke-linejoin='round'/>"
                                                    for d in ("M10 80 L10 10 L80 10", "M580 10 L650 10 L650 80", "M650 410 L650 480 L580 480", "M80 480 L10 480 L10 410"))))


def thinking():
    add("think_me", 320, 190, svg(310, 180, f"<path d='M50 90 Q36 40 98 38 Q122 8 172 24 Q234 12 248 62 Q292 82 260 122 Q254 156 196 146 Q154 168 116 146 Q60 156 56 122 Q22 112 50 90Z' "
                                            f"fill='#fffdf6' stroke='{WARM}' stroke-width='5'/><circle cx='40' cy='160' r='10' fill='#fffdf6' stroke='{WARM}' stroke-width='4'/>", 5, 5)
        + f"<div class='kalam a' data-zone='demo' style='left:74px;top:66px;font-size:30px;color:{WARM}'>let me think...</div>")
    bubble("bub_tried", "Have you tried...?", 300, 120, tail="left", size=32, color=BLUE)
    add("note_instr", 420, 210, card(390, 180, 341, fill="#fffdf6", rot=-2, x=12, y=12, inner=
        f"<div class='kalam a' data-zone='demo' style='left:22px;top:14px;font-size:24px;color:#5a5044'>my instructions:</div>"
        f"<div class='marker a' data-zone='demo' style='left:22px;top:52px;font-size:32px;line-height:1.15;color:{WARM}'>Keep it short.<br>Wait till I ask.</div>") + tape("sage", 150, 0, 100, -3))


def check():
    W, H = 600, 520
    q = lambda y, t: (f"<div class='kalam a' data-zone='demo' style='left:28px;top:{y}px;width:450px;white-space:normal;font-size:32px;line-height:1.15;color:{WARM}'>{t}</div>"
                      + svg(64, 64, ink([(4, 4), (60, 2), (62, 60), (2, 62)], seed=350 + y, w=(4, 6)), 500, y + 10))
    add("q_card", W + 40, H + 40, card(W, H, 351, fill="#fbf8f0", x=10, y=8, inner=
        f"<div class='marker a' data-zone='demo' style='left:28px;top:20px;font-size:38px;color:{BLUE}'>BEFORE THE CAMERA</div>"
        f"<div class='kalam a' data-zone='demo' style='left:30px;top:74px;font-size:24px;color:#5a5044'>two honest questions</div>")
        + tape("sage", W - 110, 2, 110, 8))
    for i, t in enumerate(("Would I let a friend watch over my shoulder?", "If it slips, would I notice right away?")):
        add(f"cq{i + 1}", 480, 90, f"<div class='kalam a' data-zone='demo' style='left:4px;top:2px;width:470px;white-space:normal;font-size:32px;line-height:1.15;color:{WARM}'>{t}</div>")
    add("cbox", 76, 76, svg(70, 70, ink([(4, 4), (64, 2), (66, 64), (2, 66)], seed=355, w=(4.5, 6.5)), 3, 3))
    clip("clip_vicon", "oa-video-icon", "openai.com/index/introducing-gpt-live-1-2", width=580)
    clip("clip_share", "oa-share", "openai.com/index/introducing-gpt-live-1-2", width=580)
    add("note_low", 360, 180, f"<div class='a' style='left:12px;top:12px;width:330px;height:150px;background:linear-gradient(170deg,#fff3a8,#f9de6a);transform:rotate(-2deg);"
        f"box-shadow:3px 7px 7px rgba(40,28,14,.28)'></div>"
        f"<div class='kalam a' data-zone='demo' style='left:32px;top:30px;width:300px;white-space:normal;font-size:28px;line-height:1.15;color:{WARM};transform:rotate(-2deg)'>start low-stakes: that phone setting you never find</div>")
    bubble("bub_done", "Step done!", 280, 120, tail="left", size=36)
    word("qmark", "?", 120, REDPEN, "marker")


def voices():
    """双审：470–490 秒讲「分清说话人、知道是不是在叫它」时右半边空着。
    声纹卡三态：两个人的声音缠成一团 → 分成两路 → 叫它的那一路点亮（另一路变灰）。"""
    W, H = 500, 290
    ORANGE, GREY = "#E07A3F", "#b9b2a6"
    s = f"stroke='{WARM}' stroke-width='4.5' fill='#fffdf6' stroke-linecap='round' stroke-linejoin='round'"

    def head(cx, cy, color):
        return (f"<circle cx='{cx}' cy='{cy}' r='26' {s}/><circle cx='{cx - 8}' cy='{cy - 4}' r='3.5' fill='{WARM}'/>"
                f"<circle cx='{cx + 8}' cy='{cy - 4}' r='3.5' fill='{WARM}'/><path d='M{cx - 9} {cy + 9} q9 7 18 0' stroke='{color}' stroke-width='4' fill='none' stroke-linecap='round'/>")

    ear = (f"<rect x='402' y='96' width='62' height='102' rx='12' {s}/><circle cx='433' cy='147' r='16' fill='none' stroke='{BLUE}' stroke-width='4.5'/>"
           f"<circle cx='433' cy='147' r='5' fill='{BLUE}'/>")
    wave = lambda y0, y1, amp, color, sw, op=1: (f"<path d='M78 {y0} C130 {y0 - amp} 150 {y0 + amp} 200 {(y0 + y1) / 2} S300 {y1 - amp} 396 {y1}' "
                                                 f"stroke='{color}' stroke-width='{sw}' fill='none' stroke-linecap='round' opacity='{op}'/>")
    tangle = "".join(f"<path d='M78 {y} C140 {y - 40} 170 {y + 50} 230 147 S330 {147 + d} 396 147' stroke='{GREY}' stroke-width='5' fill='none' stroke-linecap='round'/>"
                     for y, d in ((92, -30), (202, 30), (130, 40)))
    noise = "".join(f"<path d='M{x} {y} l8 -8 l8 8 l8 -8' stroke='{GREY}' stroke-width='3' fill='none' stroke-linecap='round'/>" for x, y in ((150, 40), (330, 22), (250, 36)))
    heads = head(48, 92, BLUE) + head(48, 202, ORANGE)
    states = (
        (tangle + noise, "two voices, one tangle"),
        (wave(92, 128, 22, BLUE, 6) + wave(202, 166, 22, ORANGE, 6) + noise, "two speakers, two lanes"),
        (wave(202, 166, 22, GREY, 5, .6) + wave(92, 128, 26, BLUE, 9) + noise
         + f"<path d='M300 74 L316 90 L344 58' stroke='{GREEN}' stroke-width='6' fill='none' stroke-linecap='round' stroke-linejoin='round'/>",
         "only one is talking to it"),
    )
    for i, (inner, cap) in enumerate(states):
        add(f"voices_{i}", W + 40, H + 40, card(W, H, 351, fill="#fffdf6", x=10, y=12, inner=svg(480, 250, heads + inner + ear, 10, 4)
            + f"<div class='kalam a' data-zone='demo' style='left:0;width:{W}px;text-align:center;top:246px;font-size:26px;color:#5a5044'>{cap}</div>")
            + tape("cream", W / 2 - 40, 2, 110, -3), kind="paper")


def build():
    voices()
    dont()
    small_print()
    mhm()
    camera()
    thinking()
    check()
