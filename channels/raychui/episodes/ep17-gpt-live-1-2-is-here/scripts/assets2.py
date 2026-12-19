"""U2（P05–P10）素材：三条轨的时间板（对讲机 / 电话 / 视频）、对讲机、修东西的朋友、底层原理剪报与流向图。"""
from __future__ import annotations

from assets import BLUE, REDPEN, YEL, add, bubble, card, clip
from kit import CREAM, KRAFT, WARM, board, ink, svg, tape

ORANGE = "#E07A3F"
LANE_Y = (150, 320, 490)        # 三条轨中线（板内坐标）
BW, BH = 1250, 600


def mk(text, size, color=WARM, font="marker"):
    return f"<div class='{font} a' data-zone='demo' style='left:6px;top:2px;font-size:{size}px;color:{color}'>{text}</div>"


def word(name, text, size=34, color=WARM, font="marker", w=None):
    k = .66 if font == "marker" else .52
    add(name, w or len(text) * size * k + 24, size * 1.45, mk(text, size, color, font))


def block(name, w, color, label=""):
    add(name, w + 12, 54, f"<div class='a' style='left:4px;top:6px;width:{w}px;height:38px;border-radius:19px;background:{color};border:4px solid {WARM};"
        f"box-shadow:2px 4px 3px rgba(40,28,14,.22)'></div>"
        + (f"<div class='marker a' data-zone='demo' style='left:18px;top:8px;font-size:22px;color:#fffdf6'>{label}</div>" if label else ""))


def stamp(name, text, color=REDPEN, size=46, rot=-4):
    w = len(text) * size * .7 + 50
    add(name, w + 20, size * 1.9, f"<div class='a' style='left:10px;top:8px;width:{w}px;height:{size * 1.55}px;border:6px solid {color};border-radius:10px;transform:rotate({rot}deg);"
        f"background:rgba(255,253,246,.55)'><div class='marker a' data-zone='demo' style='left:22px;top:{size * .12}px;font-size:{size}px;color:{color};letter-spacing:.04em'>{text}</div></div>")


def tag(name, text, sub, color=BLUE, seed=81):
    w = max(len(text) * 30 * .66, len(sub) * 24 * .52) + 60
    add(name, w + 30, 120, card(w, 92, seed, x=10, y=14, inner=
        f"<div class='a' style='left:-8px;top:30px;width:22px;height:22px;border-radius:50%;background:#fffdf6;border:4px solid {WARM}'></div>"
        f"<div class='marker a' data-zone='demo' style='left:26px;top:8px;font-size:30px;color:{color}'>{text}</div>"
        f"<div class='kalam a' data-zone='demo' style='left:26px;top:50px;font-size:24px;color:#5a5044'>{sub}</div>"))


def lanes():
    tracks = "".join(f"<div class='a' style='left:250px;top:{y - 26}px;width:{BW - 300}px;height:52px;border-radius:26px;background:rgba(255,253,246,.75);"
                     f"border:3px solid rgba(41,36,31,.55)'></div>" for y in LANE_Y)
    add("board_lanes", BW + 40, BH + 40, board(16, 14, BW, BH, KRAFT, seed=91, edge=10, noise=.6, inner=tracks)
        + tape("sage", 40, 0, 120, -10) + tape("cream", BW - 130, 4, 120, 8) + tape("kraft", BW / 2 - 60, BH - 10, 120, -3))
    word("lab_walkie", "WALKIE-TALKIE", 26)
    word("lab_call", "PHONE CALL", 26)
    word("lab_video", "LIVE VIDEO", 26)
    word("lab_you", "YOU", 22, ORANGE)
    word("lab_ai", "AI", 22, BLUE)
    for n, w, c, l in (("you_a", 300, ORANGE, "talk"), ("ai_a", 260, BLUE, "answer"), ("you_b", 170, ORANGE, ""),
                       ("you_c", 520, ORANGE, "you talk..."), ("ai_c", 430, BLUE, "...it talks too"), ("ai_d", 150, BLUE, "")):
        block(f"blk_{n}", w, c, l)
    add("chip_mhm", 150, 56, f"<div class='a' style='left:4px;top:4px;width:136px;height:44px;border-radius:12px;background:#fff3c4;border:4px solid {ORANGE}'></div>"
        + mk("mm-hmm", 24, ORANGE, "kalam").replace("left:6px;top:2px", "left:20px;top:6px"))
    add("arrow_one", 460, 90, svg(460, 90, f"<path d='M10 62 Q220 52 420 60' fill='none' stroke='{WARM}' stroke-width='6' stroke-linecap='round'/>"
                                           f"<path d='M396 40 L428 60 L396 80' fill='none' stroke='{WARM}' stroke-width='6' stroke-linecap='round' stroke-linejoin='round'/>")
        + f"<div class='kalam a' data-zone='demo' style='left:96px;top:6px;font-size:28px;color:{WARM}'>one way at a time</div>")
    add("arrow_two", 300, 70, svg(300, 70, f"<path d='M30 36 Q150 26 270 36' fill='none' stroke='{WARM}' stroke-width='6' stroke-linecap='round'/>"
                                          f"<path d='M50 18 L24 36 L50 54 M250 18 L276 36 L250 54' fill='none' stroke='{WARM}' stroke-width='6' stroke-linecap='round' stroke-linejoin='round'/>"))
    stamp("st_duplex", "FULL-DUPLEX")
    stamp("st_assist", "ASSISTANT", BLUE, 40, -3)
    stamp("st_coach", "COACH", REDPEN, 46, 4)
    tag("tag_live1", "earlier GPT-Live", "voice only", BLUE, 82)
    tag("tag_live12", "GPT-Live 1.2", "+ live video", REDPEN, 83)
    # 胶片：一格格小画面（书架零件的速写），沿第三条轨擦出
    cells = "".join(f"<div class='a' style='left:{24 + i * 104}px;top:14px;width:86px;height:58px;background:#f4ead2;border-radius:4px'>"
                    + svg(86, 58, ink([(20 + i * 6, 46), (36 + i * 5, 12), (44 + i * 5, 12), (30 + i * 6, 46)], seed=90 + i, w=(2.5, 3.5)))
                    + "</div>" for i in range(7))
    add("filmstrip", 760, 86, f"<div class='a' style='left:6px;top:4px;width:744px;height:78px;background:#3b342d;border-radius:6px'></div>"
        + "".join(f"<div class='a' style='left:{14 + i * 34}px;top:7px;width:16px;height:7px;background:#e9e2d2;border-radius:2px'></div>"
                  f"<div class='a' style='left:{14 + i * 34}px;top:74px;width:16px;height:7px;background:#e9e2d2;border-radius:2px'></div>" for i in range(22)) + cells)


def friend_bits():
    # 对讲机（手持）：平时 / 按下按键发射
    def walkie(name, on):
        waves = (svg(90, 70, f"<path d='M50 40 Q62 26 50 12 M62 48 Q82 28 62 6' fill='none' stroke='{REDPEN}' stroke-width='5' stroke-linecap='round'/>", 48, 0) if on else "")
        add(name, 150, 200, f"<div class='a' style='left:40px;top:0;width:10px;height:56px;border-radius:5px;background:#3b342d'></div>"
            f"<div class='a' style='left:22px;top:48px;width:78px;height:146px;border-radius:16px;background:{'#E07A3F' if on else '#d9a441'};border:5px solid {WARM}'></div>"
            f"<div class='a' style='left:36px;top:66px;width:50px;height:44px;border-radius:6px;background:#3b342d'></div>"
            + "".join(f"<div class='a' style='left:38px;top:{122 + k * 12}px;width:46px;height:5px;border-radius:3px;background:{WARM}'></div>" for k in range(4))
            + f"<div class='a' style='left:{8 if on else 4}px;top:96px;width:16px;height:40px;border-radius:5px;background:{'#C93A2E' if on else '#8a3326'};border:4px solid {WARM}'></div>" + waves)
    walkie("walkie", False)
    walkie("walkie_tx", True)
    # 会修东西的朋友：视频通话里的一张脸（手绘示意）
    face = svg(200, 200, f"<circle cx='100' cy='92' r='58' fill='#f6dcc3' stroke='{WARM}' stroke-width='6'/>"
                         f"<path d='M44 76 Q60 22 100 26 Q146 24 158 78 Q130 56 100 60 Q72 58 44 76Z' fill='#6b4a2e' stroke='{WARM}' stroke-width='5'/>"
                         f"<circle cx='80' cy='96' r='7' fill='{WARM}'/><circle cx='122' cy='96' r='7' fill='{WARM}'/>"
                         f"<path d='M78 124 Q100 140 124 122' fill='none' stroke='{WARM}' stroke-width='6' stroke-linecap='round'/>"
                         f"<path d='M40 196 Q46 150 100 150 Q156 150 162 196' fill='#5d84a8' stroke='{WARM}' stroke-width='6'/>"
                         f"<path d='M150 150 L186 112 M180 104 L194 118 L186 126 L172 112Z' stroke='{WARM}' stroke-width='7' fill='#a7b0b8' stroke-linecap='round'/>", 0, 0)
    add("friend", 260, 290, card(236, 270, 101, fill="#e8f1f6", x=10, y=6, inner=f"<div class='a' style='left:18px;top:18px'>{face}</div>"
        "<div class='kalam a' data-zone='demo' style='left:0;width:236px;text-align:center;top:204px;font-size:27px;color:#29241F'>handy friend</div>")
        + tape("cream", 80, 0, 100, -4) + f"<div class='ui a' data-zone='ui' style='left:26px;top:250px;font-size:10px;font-weight:700;letter-spacing:.16em;color:#8a7d68'>ILLUSTRATION</div>")
    add("screw", 70, 120, svg(70, 120, f"<path d='M14 14 L56 14 L50 34 L20 34Z' fill='#c3cad1' stroke='{WARM}' stroke-width='5' stroke-linejoin='round'/>"
                                       f"<path d='M22 34 L35 108 L48 34' fill='#c3cad1' stroke='{WARM}' stroke-width='5' stroke-linejoin='round'/>"
                                       f"<path d='M22 50 L48 44 M24 64 L46 58 M27 78 L43 72 M30 92 L40 88' stroke='{WARM}' stroke-width='3.5'/>"
                                       f"<path d='M26 22 L44 22' stroke='{WARM}' stroke-width='4'/>"))
    bubble("bub_stop", "Stop. <span style='color:#C93A2E'>Wrong screw.</span>", 300, 128, tail="left", size=34)
    add("think_hmm", 260, 150, svg(250, 140, f"<path d='M40 70 Q30 30 80 30 Q100 6 140 20 Q190 10 200 50 Q236 66 210 96 Q206 124 160 116 Q126 134 96 116 Q50 124 46 96 Q18 88 40 70Z' "
                                            f"fill='#fffdf6' stroke='{WARM}' stroke-width='5'/><circle cx='34' cy='126' r='8' fill='#fffdf6' stroke='{WARM}' stroke-width='4'/>", 5, 5)
        + "<div class='kalam a' data-zone='demo' style='left:62px;top:50px;font-size:29px;color:#29241F'>this one...?</div>")


def hood():
    clip("clip_hood", "oa-hood", "openai.com/index/introducing-gpt-live-1-2", width=600)

    def mbox(name, title, sub, tone, w, h, seed):
        add(name, w + 40, h + 40, board(16, 14, w, h, tone, seed=seed, edge=8, noise=.4, inner=
            f"<div class='marker a' data-zone='demo' style='left:0;width:{w}px;text-align:center;top:{h / 2 - 40}px;font-size:32px;color:{WARM}'>{title}</div>"
            f"<div class='kalam a' data-zone='demo' style='left:0;width:{w}px;text-align:center;top:{h / 2 + 4}px;font-size:24px;color:#5a5044'>{sub}</div>"))
    mbox("box_live", "LIVE MODEL", "listens + watches", CREAM, 250, 140, 111)
    mbox("box_frontier", "FRONTIER", "bigger models", ("#dfe8ef", "#c5d4e0"), 240, 150, 112)
    add("dot_speech", 40, 40, f"<div class='a' style='left:6px;top:6px;width:26px;height:26px;border-radius:50%;background:{ORANGE};border:4px solid {WARM}'></div>")
    add("sq_frame", 46, 40, f"<div class='a' style='left:5px;top:5px;width:34px;height:26px;border-radius:3px;background:#f4ead2;border:4px solid {BLUE}'></div>")
    add("card_hard", 190, 80, card(170, 64, 121, fill="#fff3c4", x=8, y=6, inner=mk("hard part", 26, REDPEN, "marker").replace("left:6px;top:2px", "left:18px;top:12px")))
    word("w_speak", "when to speak", 28, WARM, "kalam")
    word("w_hand", "when to hand off", 28, WARM, "kalam")


def build():
    lanes()
    friend_bits()
    hood()
