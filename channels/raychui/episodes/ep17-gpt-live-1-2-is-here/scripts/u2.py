"""U2（P05–P10）全双工直觉：三条轨的时间板。
对讲机轨：小炸手持对讲机按键说话，YOU/AI 两块只能轮流；电话轨：两块同时铺开，mm-hmm 插进去；视频轨：胶片格一路擦出。
P08 会修东西的朋友在视频里喊“Stop. Wrong screw.”；P09 官方原理剪报 + 流向图（说话点和画面格流进 LIVE MODEL，难题分给 FRONTIER）；
P10 两条轨各盖一章：ASSISTANT / COACH。

lanes 站内坐标：地面 y=705。板子左上 (300, 60)。
"""
import fk
from fk import *

BX, BY = 300, 60
LY = [BY + 14 + y for y in (150, 320, 490)]     # 三条轨中线
TX = BX + 16 + 250                               # 轨道起点 x

ITEMS = {"walkie": dict(src=A["walkie"]["src"], hand="R", dx=-34, dy=-96, width=84),
         "walkie_tx": dict(src=A["walkie_tx"]["src"], hand="R", dx=-34, dy=-96, width=84),
         "screw": dict(src=A["screw"]["src"], hand="R", dx=-14, dy=-40, width=46)}


def hold(z, item, a, b):
    z.hold.append(dict(item=item, start=round(a, 3), end=round(b, 3)))


def play(z, S):
    fk.ITEMS = dict(getattr(fk, "ITEMS", {}), **ITEMS)
    L = S["lanes"]
    # ---------------------------------------------------------------- P05 对讲机：轮流
    t0 = p0(5)
    z.walk(t0 - .45, w(5, "walkie-talkie") - .1, L, 190, "present", "right")
    move(t0 - .3, t0 + 2.4, L, 790, 1.06)
    board = L.put("board_lanes", BX, BY, t0 + .2, "slide", .5)
    sfx(t0 + .45, "card_slide", .8, 6)
    L.put("lab_walkie", BX + 30, LY[0] - 22, w(5, "walkie-talkie"), "wipe", .4)
    tw = w(5, "walkie-talkie")
    hold(z, "walkie", tw, w(5, "press") - .05)
    hold(z, "walkie_tx", w(5, "press") - .05, w(5, "go") + .1)
    hold(z, "walkie", w(5, "go") + .1, w(5, "Everybody") - .2)
    you_a = L.put("blk_you_a", TX + 10, LY[0] - 27, w(5, "talk") - .25, "wipe", we(5, "go") - w(5, "talk") + .2)
    ai_a = L.put("blk_ai_a", TX + 360, LY[0] - 27, w(5, "answer") - .3, "wipe", .9)
    L.put("blk_you_b", TX + 670, LY[0] - 27, w(5, "turns") - .2, "wipe", .5)
    L.arrow([(TX + 40, LY[0] - 58), (TX + 400, LY[0] - 66), (TX + 820, LY[0] - 60)], w(5, "single") - .1, .55, WARM, 6, 22, seed=41)
    L.put("lab_you", TX + 4, LY[0] + 26, w(5, "talk"), "wipe", .25)
    L.put("lab_ai", TX + 364, LY[0] + 26, w(5, "answer"), "wipe", .25)
    z.seq((w(5, "press") - .15, "talk", "right"), (w(5, "go") - .1, "present", "right"), (w(5, "only") - .1, "point", "right"),
          (w(5, "Everybody") - .1, "talk", "right"), (w(5, "single") - .15, "point", "right"))
    drift(t0 + 2.5, p1(5), dx=20, ds=.02)

    # ---------------------------------------------------------------- P06 电话：同时说
    L.put("lab_call", BX + 30, LY[1] - 22, w(6, "phone") - .1, "wipe", .4)
    you_c = L.put("blk_you_c", TX + 10, LY[1] - 52, w(6, "talk") - .2, "wipe", 1.4)
    ai_c = L.put("blk_ai_c", TX + 90, LY[1] + 2, w(6, "talk") - .1, "wipe", 1.3)
    sfx(w(6, "phone"), "page_turn", .5, 3)
    mhm = L.put("chip_mhm", TX + 560, LY[1] - 56, w(6, "mm-hmm") - .05, "pop", .3)
    ai_c.to(w(6, "adjust") - .1, .3, x=TX + 70, rot=-1.5).to(w(6, "adjust") + .3, .3, rot=0)
    L.put("blk_ai_d", TX + 560, LY[1] + 2, w(6, "adjust"), "wipe", .5)
    L.put("st_duplex", TX + 330, LY[1] + 34, w(6, "full-duplex") - .05, "stamp", .3, rot=-3)
    sfx(w(6, "full-duplex"), "stamp_hit", .8, 8)
    z.seq((w(6, "phone") - .2, "point", "right"), (w(6, "Both") - .1, "present", "right"), (w(6, "murmur") - .1, "nod", "right"),
          (w(6, "while") - .1, "talk", "right"), (w(6, "full-duplex") - .2, "slap", "right"), (w(6, "full-duplex") + .6, "present", "right"))
    drift(w(6, "phone") - .4, p1(6), dx=30, ds=.02)

    # ---------------------------------------------------------------- P07 早期 GPT-Live 只管声音；1.2 加上视频
    tag1 = L.put("tag_live1", BX + 1290, LY[1] - 64, w(7, "earlier") - .1, "slide", .4, rot=2)
    sfx(w(7, "earlier"), "card_place", .8, 6)
    L.put("lab_video", BX + 30, LY[2] - 22, w(7, "Now"), "wipe", .4)
    tag2 = L.put("tag_live12", BX + 1290, LY[2] - 64, w(7, "GPT-Live", 2) - .1, "slide", .4, rot=-2)
    film = L.put("filmstrip", TX - 6, LY[2] - 43, w(7, "extends") - .1, "wipe", we(7, "video") - w(7, "extends") + .3)
    z.seq((w(7, "listen") - .1, "talk", "right"), (w(7, "Now") - .1, "point", "right"))
    move(w(7, "OpenAI's") - .3, w(7, "OpenAI's") + 1.2, L, 1000, 1.04)
    drift(w(7, "OpenAI's") + 1.3, p1(7), dx=40, ds=.02)

    # ---------------------------------------------------------------- P08 会修东西的朋友
    tp = w(8, "picture")
    fade(tp, tag1, tag2)
    z.walk(w(7, "GPT-Live", 2) - .3, w(8, "friend") + .3, L, 1640, "present", "right")
    friend = L.put("friend", 1840, 110, w(8, "friend") - .1, "slide", .45, rot=2)
    sfx(w(8, "friend"), "card_place", .8, 6)
    hold(z, "screw", w(8, "hands") - .3, w(8, "screw") + .15)
    hmm = L.put("think_hmm", 1440, 20, w(8, "thinking") - .1, "pop", .3)
    t_int = w(8, "interrupt")
    hmm.fade(t_int - .2)
    stop = L.put("bub_stop", 1880, 380, t_int - .05, "pop", .28)
    sfx(t_int, "card_slide", .9, 9)
    friend.to(t_int, .1, sc=1.06).to(t_int + .1, .2, sc=1.0)
    z.seq((w(8, "hands") - .3, "present", "right"), (w(8, "thinking") - .2, "think", "right"), (w(8, "politely") - .1, "talk", "right"),
          (t_int - .05, "surprise", "right"), (w(8, "screw") + .2, "oops", "right"))
    scr_drop = L.put("screw", 1700, 600, w(8, "screw") + .15, "cut", rot=30)
    scr_drop.to(w(8, "screw") + .15, .35, y=650, rot=95, ease="linear")
    move(tp - .3, tp + 1.6, L, 1720, 1.18)

    # ---------------------------------------------------------------- P09 底层原理（官方说法）+ 流向图
    th = w(9, "Here's")
    fade(th - .2, friend, stop, scr_drop, hmm)
    z.walk(th - .2, th + .8, L, 1560, "present", "right")
    hood = L.put("clip_hood", 1250, -10, w(9, "OpenAI") - .1, "slide", .45, rot=-1)
    sfx(w(9, "OpenAI"), "card_place", 1, 9)
    mk = A["clip_hood"]["marks"]
    live = L.put("box_live", 1820, 470, w(9, "During") - .1, "slide", .4)
    # 说话点、画面格依次流进 LIVE MODEL：一个个从左边进来，碰到盒子边就没入
    for i in range(6):
        ta = w(9, "speech") - .3 + i * .45
        name, yy = (("dot_speech", 540) if i % 2 == 0 else ("sq_frame", 600))
        if i >= 2 and i % 2 == 1:
            ta = w(9, "frames") - .3 + (i - 2) * .4
        e = L.put(name, 1690, yy, ta, "pop", .15)
        e.to(ta + .15, .8, x=1832, ease="linear").fade(ta + 1.0, .15)
    t_dec = w(9, "decides")
    r0 = mk["when to speak or when to delegate more complex reasoning tasks"][0]
    ring = L.ring(1250 + r0[0] + r0[2] / 2, -10 + r0[1] + r0[3] / 2, r0[2] / 2 + 14, r0[3] / 2 + 10, t_dec, seed=44)
    front = L.put("box_frontier", 2080, 190, w(9, "hand") - .2, "slide", .4)
    arw = L.arrow([(2000, 470), (2050, 420), (2130, 370)], w(9, "hand"), .4, REDPEN, 6, 22, seed=45)
    hard = L.put("card_hard", 1930, 420, w(9, "harder") - .1, "pop", .25)
    hard.to(w(9, "reasoning"), 1.2, x=2110, y=290, rot=-8, arc=40)
    hard.to(w(9, "frontier") + .1, .25, sc=.6).fade(w(9, "frontier") + .2, .25)
    front.to(w(9, "models") - .1, .12, sc=1.05).to(w(9, "models") + .02, .2, sc=1.0)
    z.seq((w(9, "OpenAI") - .1, "point", "right"), (w(9, "During") - .1, "talk", "right"), (w(9, "speech") - .2, "present", "right"),
          (t_dec - .1, "point", "right"), (w(9, "hand") - .2, "push", "right"), (w(9, "bigger") - .1, "talk", "right"))
    move(th - .1, th + 1.4, L, 1760, 1.06, dy=-30)

    # ---------------------------------------------------------------- P10 助手 vs 教练
    t1 = p0(10)
    away(t1 - .3, hood, ring, live, front, arw, dy=-640, gap=.08)
    L.put("st_assist", 1640, LY[0] - 50, w(10, "assistant") - .05, "stamp", .3, rot=-3)
    sfx(w(10, "assistant"), "stamp_hit", .7, 7)
    L.put("st_coach", 1660, LY[1] - 50, w(10, "coach") - .05, "stamp", .3, rot=3)
    sfx(w(10, "coach"), "stamp_hit", .9, 9)
    z.seq((w(10, "assistant") - .15, "slap", "right"), (w(10, "Cutting") - .1, "talk", "right"), (w(10, "coach") - .15, "slap", "right"),
          (w(10, "coach") + .6, "cheer", "right"))
    move(t1 - .5, t1 + 1.0, L, 1300, 1.06)
