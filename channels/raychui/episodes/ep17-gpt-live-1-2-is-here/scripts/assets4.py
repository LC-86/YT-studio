"""U4（P16–P24）证据墙素材：X 帖、Hacker News 评论、Be My Eyes 引语、官方成绩剪报（全部真截图剪报）；
深蹲→弓步小人卡、五样尝试清单、游戏电视与手柄、秒表、成绩板、客户条形图、路由器、急切度旋钮、语音数便签。
第三方品牌没有注册图标的一律只写字，不画仿冒标志。
"""
from __future__ import annotations

from assets import BLUE, REDPEN, add, brand_img, card, clip, illus
from assets2 import ORANGE, stamp, word
from kit import CREAM, GREEN, WARM, board, ink, svg, tape

S = f"stroke='{WARM}' stroke-width='5' fill='none' stroke-linecap='round' stroke-linejoin='round'"


def clips4():
    clip("clip_squats", "x-squats", "x.com", width=400)
    clip("clip_hn", "hn-gaming", "news.ycombinator.com/item?id=50955382", width=900, crop=(0, 34, 961, 52))  # 整段评论（双审：原先只裁一行半截字）
    clip("clip_danielle", "oa-danielle", "openai.com/index/introducing-gpt-live-1-2", width=400, crop=(0, 63, 299, 188))
    clip("clip_evals", "oa-evals", "openai.com/index/introducing-gpt-live-1-2", width=560)
    clip("clip_plans", "oa-plans", "openai.com/index/introducing-gpt-live-1-2", width=660)


def figure(pose):
    if pose == "squat":
        body = (f"<circle cx='110' cy='40' r='18' {S}/><path d='M110 58 L104 110 M106 74 L60 80 M106 74 L156 80 M104 110 L70 120 L74 170 M104 110 L140 122 L136 170' {S}/>"
                f"<path d='M50 172 L170 172' {S}/>")
    else:
        body = (f"<circle cx='110' cy='34' r='18' {S}/><path d='M110 52 L108 110 M109 70 L80 96 M109 70 L140 96 M108 110 L60 138 L52 172 M108 110 L150 140 L176 170' {S}/>"
                f"<path d='M30 172 L190 172' {S}/>")
    lab = "squat" if pose == "squat" else "lunge!"
    col = WARM if pose == "squat" else REDPEN
    add(f"fig_{pose}", 240, 260, card(220, 240, 171, fill="#fffdf6", x=10, y=10, inner=svg(220, 190, body, 0, 6)
        + f"<div class='marker a' data-zone='demo' style='left:0;width:220px;text-align:center;top:190px;font-size:30px;color:{col}'>{lab}</div>"))


def tries():
    for i, t in enumerate(("count fingers", "teach guitar", "draw a horse", "call a Bears game")):
        word(f"try{i + 1}", t, 32, WARM, "kalam")
    add("eye_mini", 64, 48, svg(60, 44, f"<path d='M4 22 Q30 0 56 22 Q30 44 4 22Z' fill='#fffdf6' {S.replace('5', '4', 1)}/><circle cx='30' cy='22' r='7' fill='{BLUE}'/>"))
    stamp("st_now", "FEEDBACK NOW", GREEN, 34, -3)
    word("w_later", "...not afterward", 28, "#8a7d68", "kalam")


def game():
    for i, cx in enumerate((40, 130, 222)):
        man = (f"<rect x='{cx}' y='150' width='22' height='22' fill='#e5483a'/><rect x='{cx + 4}' y='128' width='14' height='22' fill='#f6dcc3'/>"
               f"<rect x='{cx}' y='172' width='8' height='18' fill='#3b342d'/><rect x='{cx + 14}' y='172' width='8' height='18' fill='#3b342d'/>")
        town = (f"<path d='M300 190 L300 130 L330 104 L360 130 L360 190Z' fill='#f4d58a' stroke='#3b342d' stroke-width='4'/>"
                f"")
        scr = (f"<div class='a' style='left:22px;top:22px;width:336px;height:210px;border-radius:10px;background:linear-gradient(180deg,#6fa8d6 0 62%,#7cc68f 62%);overflow:hidden'>"
               + svg(336, 210, town + man + "<path d='M0 190 L336 190' stroke='#3b342d' stroke-width='4'/>") + "</div>")
        add(f"tv_{i}", 400, 320, f"<div class='a' style='left:6px;top:6px;width:376px;height:252px;border-radius:18px;background:#3b342d;box-shadow:5px 9px 8px rgba(40,28,14,.3)'></div>"
            + scr + svg(400, 320, f"<path d='M150 262 L130 306 M250 262 L270 306 M110 306 L290 306' {S}/>") + illus(36, 236, "#e9e2d2", 10) + f"<div class='marker a' data-zone='demo' style='left:306px;top:100px;font-size:17px;color:#fffdf6'>TOWN</div>")
    for n, (a, bb) in dict(ctl_0=(0, 0), ctl_a=(1, 0), ctl_b=(0, 1)).items():
        add(n, 260, 170, svg(260, 170, f"<path d='M40 40 Q130 20 220 40 Q256 60 244 130 Q236 156 210 140 L180 110 L80 110 L50 140 Q24 156 16 130 Q4 60 40 40Z' fill='#d9d2c4' {S}/>"
                                        f"<path d='M62 70 L62 100 M47 85 L77 85' stroke='{WARM}' stroke-width='9' stroke-linecap='round'/>"
                                        f"<circle cx='180' cy='{74 + a * 4}' r='{12 - a * 2}' fill='{'#e5483a' if a else '#f1a29a'}' stroke='{WARM}' stroke-width='4'/>"
                                        f"<circle cx='206' cy='{96 + bb * 4}' r='{12 - bb * 2}' fill='{BLUE if bb else '#9fb8cf'}' stroke='{WARM}' stroke-width='4'/>"
                                        + (f"<path d='M150 30 l10 -16 M180 26 l0 -18 M210 30 l-10 -16' stroke='{REDPEN}' stroke-width='4' stroke-linecap='round'/>" if (a or bb) else "")))
    word("lab_hn", "a commenter on Hacker News", 26, "#5a5044", "kalam")


def bme():
    add("lab_bme", 520, 130, card(490, 108, 181, fill="#fffdf6", x=10, y=10, inner=
        f"<div class='marker a' data-zone='demo' style='left:22px;top:6px;font-size:40px;color:{BLUE}'>Be My Eyes</div>"
        f"<div class='kalam a' data-zone='demo' style='left:24px;top:60px;font-size:24px;color:#5a5044'>an app for blind &amp; low-vision users</div>"))
    add("palette", 190, 130, svg(180, 120, f"<path d='M20 70 Q10 20 70 14 Q150 8 166 56 Q176 96 130 92 Q104 90 108 108 Q104 120 70 112 Q24 104 20 70Z' fill='#fbf4e4' {S}/>"
                                           f"<circle cx='56' cy='50' r='12' fill='#b48ac0'/><circle cx='92' cy='38' r='12' fill='#d9a07a'/><circle cx='128' cy='50' r='12' fill='#8f6a5a'/>"))
    add("speed_note", 280, 250, card(250, 220, 182, fill="#fff3c4", x=10, y=10, inner=
        svg(140, 150, f"<circle cx='70' cy='84' r='56' fill='#fffdf6' {S}/><path d='M58 20 L82 20 M70 20 L70 28' {S}/>"
                      + "".join(f"<path d='M70 {36 if k % 3 == 0 else 40} L70 32' transform='rotate({k * 30} 70 84)' stroke='{WARM}' stroke-width='4'/>" for k in range(12)), 55, 2)
        + f"<div class='marker a' data-zone='demo' style='left:0;width:250px;text-align:center;top:158px;font-size:40px;color:{REDPEN}'>SPEED</div>"))
    add("needle", 20, 120, svg(20, 120, f"<path d='M10 112 L10 14' stroke='{REDPEN}' stroke-width='6' stroke-linecap='round'/><circle cx='10' cy='112' r='7' fill='{WARM}'/>"))
    word("bme1", "homework help", 30, WARM, "kalam")
    word("bme2", "taxi pulls up", 30, WARM, "kalam")


def numbers():
    W, H = 660, 440
    box = lambda x, t: (svg(296, 300, ink([(4, 4), (292, 2), (294, 296), (2, 298)], seed=190 + x, w=(4, 6)), x, 110)
                        + f"<div class='marker a' data-zone='demo' style='left:{x}px;width:296px;text-align:center;top:122px;font-size:32px;color:{BLUE}'>{t}</div>")
    add("board_num", W + 40, H + 40, board(16, 14, W, H, CREAM, seed=191, edge=10, noise=.5, inner=
        f"<div class='marker a' data-zone='demo' style='left:26px;top:22px;font-size:40px;color:{WARM}'>OpenAI's scoreboard</div>"
        + f"<div class='kalam a' data-zone='demo' style='left:28px;top:70px;font-size:22px;color:#5a5044'>beat or tied every model it evaluated on...</div>"
        + box(22, "VIDEO evals") + box(342, "VOICE evals")) + tape("kraft", W / 2 - 40, 2, 120, 3))
    word("num45a", "4/5", 100, REDPEN, "marker")
    word("num45b", "4/5", 100, REDPEN, "marker")
    stamp("st_board", "THEIR OWN SCOREBOARD", REDPEN, 40, -2)
    # 客户故事：两根条（框 + 单独的填充条，好让它“长”出来）
    W2, H2 = 520, 440
    add("bars_card", W2 + 30, H2 + 30, card(W2, H2, 192, fill="#fbf8f0", x=10, y=10, inner=
        f"<div class='marker a' data-zone='demo' style='left:24px;top:16px;font-size:34px;color:{WARM}'>Customer stories</div>"
        f"<div class='kalam a' data-zone='demo' style='left:26px;top:96px;font-size:25px;color:{WARM}'>HubSpot: requests handed to Breeze</div>"
        + svg(460, 60, ink([(2, 4), (456, 2), (458, 56), (1, 58)], seed=193, w=(3.5, 5)), 26, 140)
        + f"<div class='kalam a' data-zone='demo' style='left:26px;top:250px;font-size:25px;color:{WARM}'>Sable: Aidan's live clicks on time</div>"
        + svg(460, 60, ink([(2, 4), (456, 2), (458, 56), (1, 58)], seed=194, w=(3.5, 5)), 26, 294)))
    for n, f, c in (("bar_hub", 79 / 80, GREEN), ("bar_sable", .94, BLUE)):
        add(n, int(452 * f) + 8, 56, f"<div class='a' style='left:4px;top:4px;width:{int(452 * f)}px;height:46px;border-radius:8px;background:{c};opacity:.85'></div>")
    word("v_hub", "79 / 80", 40, "#fffdf6", "marker")
    word("v_sable", "94%", 40, "#fffdf6", "marker")
    reel = svg(90, 90, f"<circle cx='45' cy='45' r='38' fill='#3b342d'/>" + "".join(
        f"<circle cx='{45 + 20 * __import__('math').cos(k * 1.2566):.1f}' cy='{45 + 20 * __import__('math').sin(k * 1.2566):.1f}' r='8' fill='#e9e2d2'/>" for k in range(5)))
    add("tag_reel", 540, 130, card(510, 104, 195, fill="#fff3c4", rot=-3, x=14, y=12, inner=f"<div class='a' style='left:12px;top:6px'>{reel}</div>"
        f"<div class='marker a' data-zone='demo' style='left:116px;top:26px;font-size:42px;color:{REDPEN}'>HIGHLIGHT REEL</div>"))


def dev():
    add("router", 330, 240, card(300, 210, 201, fill="#fffdf6", x=10, y=10, inner=
        svg(300, 160, f"<rect x='40' y='70' width='220' height='70' rx='14' fill='#d9d2c4' {S}/><path d='M90 70 L70 14 M210 70 L230 14' {S}/>"
                      + "".join(f"<rect x='{70 + k * 44}' y='112' width='26' height='18' rx='3' fill='{('#fffdf6', '#f4d58a', '#9fd3b0', '#fffdf6')[k]}' stroke='{WARM}' stroke-width='3.5'/>" for k in range(4))
                      + f"<circle cx='86' cy='92' r='5' fill='{GREEN}'/><circle cx='106' cy='92' r='5' fill='{GREEN}'/>", 0, 0)
        + f"<div class='marker a' data-zone='demo' style='left:0;width:300px;text-align:center;top:158px;font-size:30px;color:{WARM}'>new router</div>"
        + illus(196, 192, "#8a7d68", 9)))
    add("plug", 60, 70, svg(60, 70, f"<rect x='14' y='24' width='32' height='30' rx='5' fill='#f4d58a' {S.replace('5', '4', 1)}/><path d='M22 24 L22 10 M38 24 L38 10' {S}/>"))
    add("dash_card", 380, 260, card(350, 230, 202, fill="#fffdf6", x=10, y=10, inner=
        f"<div class='kalam a' data-zone='demo' style='left:20px;top:10px;font-size:26px;color:{WARM}'>my first dashboard</div>"
        + svg(320, 150, "".join(f"<rect x='{30 + k * 56}' y='{130 - h}' width='36' height='{h}' fill='{c}' stroke='{WARM}' stroke-width='3.5'/>"
                                for k, (h, c) in enumerate(((40, '#9fb8cf'), (70, '#9fd3b0'), (56, '#f4d58a'), (100, '#f1a29a'), (84, '#9fb8cf'))))
                + f"<path d='M14 132 L310 132' {S}/>", 14, 50) + illus(230, 206, "#8a7d68", 9)))
    add("dial", 380, 380, card(350, 350, 203, fill="#fbf8f0", x=10, y=10, inner=
        f"<div class='marker a' data-zone='demo' style='left:0;width:350px;text-align:center;top:14px;font-size:30px;color:{WARM}'>speech eagerness</div>"
        + svg(350, 260, f"<path d='M65 210 A110 110 0 0 1 285 210' fill='none' stroke='{WARM}' stroke-width='7' stroke-linecap='round'/>"
                        + "".join(f"<path d='M175 110 L175 92' transform='rotate({a} 175 210)' stroke='{WARM}' stroke-width='5' stroke-linecap='round'/>" for a in range(-80, 81, 32))
                        + f"<circle cx='175' cy='210' r='16' fill='{WARM}'/>", 0, 60)
        + f"<div class='kalam a' data-zone='demo' style='left:16px;top:288px;font-size:25px;color:{BLUE}'>patient</div>"
        + f"<div class='kalam a' data-zone='demo' style='left:262px;top:288px;font-size:25px;color:{ORANGE}'>eager</div>"))
    add("dial_needle", 24, 130, svg(24, 130, f"<path d='M12 122 L12 12' stroke='{REDPEN}' stroke-width='8' stroke-linecap='round'/>"))


def plans():
    add("tag_api", 330, 110, card(300, 86, 211, fill="#fffdf6", x=10, y=10, inner=brand_img("openai", 18, 14, 56)
        + f"<div class='marker a' data-zone='demo' style='left:90px;top:18px;font-size:36px;color:{WARM}'>OpenAI API</div>"), kind="paper")
    # 双审：裸字标签漂在网格纸上 → 落到撕边纸签上（带胶带、小字写清给谁）
    for name, big, small, w_, seed in (("w_paid", "default voice model", "Plus · Pro · Business · Enterprise", 330, 233),
                                       ("w_quip", "GPT-Live 1.2 Quip", "Free · Go", 300, 234)):
        add(name, w_ + 40, 120, card(w_, 92, seed, fill="#fffdf6", x=10, y=14, inner=
            f"<div class='kalam a' data-zone='demo' style='left:16px;top:8px;font-size:30px;color:{REDPEN};white-space:nowrap'>{big}</div>"
            f"<div class='kalam a' data-zone='demo' style='left:18px;top:52px;font-size:19px;color:#5a5044;white-space:nowrap'>{small}</div>")
            + tape("cream", w_ / 2 - 30, 2, 80, -4), kind="paper")
    add("note_voices", 360, 220, f"<div class='a' style='left:12px;top:14px;width:330px;height:190px;background:linear-gradient(170deg,#fff3a8,#f9de6a);transform:rotate(2deg);"
        f"box-shadow:3px 7px 7px rgba(40,28,14,.28)'></div>"
        f"<div class='marker a' data-zone='demo' style='left:36px;top:40px;font-size:52px;color:{WARM};transform:rotate(2deg)'>41 voices</div>"
        f"<div class='kalam a' data-zone='demo' style='left:40px;top:114px;font-size:28px;color:{WARM};transform:rotate(2deg)'>11 languages · +15 new</div>")
    add("card_shine", 470, 310, card(440, 280, 212, fill="#e3efe6", x=10, y=10, inner=
        f"<div class='marker a' data-zone='demo' style='left:24px;top:14px;font-size:38px;color:{GREEN}'>Video earns it when</div>"
        f"<div class='kalam a' data-zone='demo' style='left:30px;top:90px;font-size:32px;color:{WARM}'>1. you can see the problem</div>"
        f"<div class='kalam a' data-zone='demo' style='left:30px;top:150px;font-size:32px;color:{WARM}'>2. you must act now</div>") + tape("sage", 330, 0, 110, 8))


def build():
    clips4()
    figure("squat")
    figure("lunge")
    tries()
    game()
    bme()
    numbers()
    dev()
    plans()
