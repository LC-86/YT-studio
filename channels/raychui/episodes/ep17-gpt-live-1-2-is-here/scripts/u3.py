"""U3（P11–P15）回到书架：小炸坐纸飞机飞回工作台；官方例子“装家具”，第二块隔板卡进去；
打字的聊天框里三个问题被红笔划掉（摄像头直接看）；EARNS IT 板上拍五张用途便利贴；屏幕共享的放大草图；订阅贴纸。

bench 站内坐标：地面 y=705。手机 (1060,270)，书架 1742–2188，便利贴 (1740,250)，EARNS IT 板接替路线图放在 (2400,60)。
"""
import u1
from fk import *

PH = u1.PH


def play(z, S):
    b = S["bench"]
    shelf, note = PH["shelf"], PH["note"]
    # ---------------------------------------------------------------- P11 飞回书架
    t_back = w(11, "Back")
    away(t_back + .3, PH["roadmap"], *PH["rm"], dy=-640, gap=.03)
    z.fly(t_back - .9, b, 2290, t_back + 2.4, "present", "left", lift=260, cam=(1.02, -440))
    t_oa = w(11, "OpenAI's")
    tag = b.put("tag_example", 1310, 30, t_oa, "slide", .4, rot=-1.5)
    logo = b.put("logo_openai", 1190, 6, t_oa + .2, "stamp", .3, rot=-8)
    sfx(t_oa + .2, "card_place", .8, 5)
    t_pt = w(11, "Point")
    PH["phone"].to(t_pt, .35, rot=4).to(w(11, "furniture") + .2, .4, rot=-2)
    arw = b.arrow([(1290, 430), (1500, 380), (1712, 520)], w(11, "camera") - .05, .45, BLUE, 6, 24, seed=111)
    ring = b.ring(1530, 108, 210, 38, w(11, "furniture") - .05, seed=112)
    bub = b.put("bub_step", 1290, 168, w(11, "live") - .05, "pop", .3)
    t_step = w(11, "each")
    shelf.d["src"] = steps((0, A["shelf1"]["src"]), (t_step + .25, A["shelf2"]["src"]))
    shelf.to(t_step + .25, .1, sc=1.375).to(t_step + .35, .2, sc=1.35)
    sfx(t_step + .25, "card_place", 1, 8)
    z.seq((t_oa + .2, "point", "left"), (w(11, "live") - .1, "talk", "left"), (t_step - .2, "push", "left"), (t_step + .7, "nod", "left"))
    drift(t_back + 2.8, p1(11), dx=-40, ds=.02)

    # ---------------------------------------------------------------- P12 打字描述 vs 直接看
    t12 = p0(12)
    fade(t12 - .1, tag, logo, ring, bub, arw)
    z.walk(t12 + .1, t12 + 3.1, b, 1470, "present", "left")
    move(t12 + .1, t12 + 2.4, b, 1250, 1.06)
    cb = b.put("chat_box", 520, -40, w(12, "regular") - .1, "slide", .45, rot=-1)
    sfx(w(12, "regular"), "card_slide", .8, 6)
    qs, ys = [], (60, 112, 164)
    for i, (word, n) in enumerate((("Which", 1), ("Which", 2), ("Upside", 1))):
        qs.append(b.put(f"q_{i + 1}", 560, ys[i], w(12, word, n) - .05, "wipe", .45))
    t_dis = w(12, "describing")
    strikes = [b.strike(556, ys[i] + 26, 556 + A[f"q_{i + 1}"]["w"] - 20, ys[i] + 22, t_dis + i * .3, sw=7) for i in range(3)]
    away(w(12, "disappears") + .35, cb, *qs, *strikes, dy=-560, gap=.03)
    t_look = w(12, "looks") - .4
    eye = b.put("sense_eye_on", 1104, 150, t_look, "pop", .3)
    sfx(t_look, "card_place", .7, 5)
    ring2 = b.ring(1168, 460, 128, 196, t_look + .25, BLUE, 6, seed=113)
    z.seq((w(12, "describe") - .15, "talk", "left"), (w(12, "Which") - .1, "think", "left"), (w(12, "With", 2) - .1, "point", "left"),
          (t_dis - .1, "push", "left"), (t_look - .1, "point", "left"))
    drift(t12 + 2.5, p1(12), dx=-30, ds=.02)

    # ---------------------------------------------------------------- P13 EARNS IT：五张用途便利贴
    t13 = p0(13)
    fade(t13 - .2, eye, ring2)
    board = b.put("earns_board", 2400, 60, t13, "slide", .5, rot=.6)
    sfx(t13 + .3, "card_slide", .8, 6)
    z.walk(t13 + .2, t13 + 3.3, b, 2300, "present", "right")
    move(t13 + .1, t13 + 2.6, b, 2560, 1.08)
    slots = dict(dish=(2440, 196), tire=(2700, 196), recipe=(2440, 346), yoga=(2700, 346), menu=(2572, 496))
    rots = dict(dish=-3, tire=2, recipe=1.5, yoga=-2, menu=2.5)
    nts = {}
    for n, word in (("dish", "dishwasher"), ("tire", "tire"), ("recipe", "recipe"), ("yoga", "form"), ("menu", "menu")):  # 瑜伽贴念到 form 就上板，slip 时才看得到它歪
        t = w(13, word) - .05
        nts[n] = b.put(f"n_{n}", *slots[n], t, "stamp", .28, rot=rots[n])
        z.act(t - .2, "slap", "right")
        z.act(t + .55, "present", "right")
    sfx(w(13, "dishwasher"), "card_place", .9, 7)
    sfx(w(13, "form"), "card_place", .8, 6)
    # 贴上之后贴纸本身要变（双审：150–170 秒只有贴图入场）：坏洗碗机被红笔圈出；瑜伽小人念到 slip 时歪掉、
    # 念到 session 被纠正回正（原歪姿留淡影）；菜单念到 translate 时灰行变成绿色英文。
    dish_ring = b.ring(2565, 286, 138, 100, w(13, "dishwasher") + .4, REDPEN, 6, seed=131)  # 贴稳之后再圈
    nts["yoga"].d["src"] = steps((0, A["n_yoga"]["src"]), (w(13, "slip") - .05, A["n_yoga_slip"]["src"]),
                                 (w(13, "session") + .15, A["n_yoga_fix"]["src"]))
    nts["yoga"].wob(w(13, "slip") - .05, w(13, "session") + .1, 5, .3)
    nts["menu"].d["src"] = steps((0, A["n_menu"]["src"]), (w(13, "translate") + .05, A["n_menu_en"]["src"]))
    nts["menu"].to(w(13, "translate"), .12, sc=1.08).to(w(13, "translate") + .12, .2, sc=1.0)
    z.seq((w(13, "watching") - .1, "talk", "right"), (w(13, "slip") - .3, "oops", "right"), (w(13, "abroad") - .1, "think", "right"),
          (w(13, "translate") - .1, "point", "right"))
    drift(t13 + 2.7, p1(13), dx=30, ds=.02)

    # ---------------------------------------------------------------- P14 屏幕共享
    t14 = w(14, "Screen")
    dish_ring.fade(t14 - .4, .3)
    z.walk(t14 - .7, t14 + 2.3, b, 1460, "present", "left")
    move(t14 - .6, t14 + 1.9, b, 1080, 1.1)
    u1.screen(t14 + .4, "scr_form")
    PH["phone"].to(t14 + .35, .1, sc=.97).to(t14 + .45, .15, sc=1.0)
    co = b.put("card_form", 590, -90, w(14, "beginners") - .2, "slide", .45, rot=-1.5,
               src=steps((0, A["card_form"]["src"]), (w(14, "setting") - .05, A["card_settings"]["src"])))
    sfx(w(14, "beginners"), "card_slide", .8, 6)
    co.to(w(14, "setting") - .1, .1, sc=1.04).to(w(14, "setting"), .2, sc=1.0)
    tk = b.tick(918, 128, w(14, "insurance") + .1, .8)
    rc = b.ring(735, 4, 128, 32, w(14, "car") - .1, seed=114)
    tk.gone(w(14, "setting") - .05)
    rc.fade(w(14, "setting") - .2, .2)
    u1.screen(w(14, "setting") + .05, "scr_share")
    rp = b.ring(934, 246, 52, 30, w(14, "unfamiliar") - .05, BLUE, 6, seed=115)
    bt = b.put("bub_tap", 1250, 36, w(14, "talk") - .1, "pop", .3)
    z.seq((w(14, "useful") - .1, "point", "left"), (w(14, "You") - .1, "talk", "left"), (w(14, "car") - .2, "point", "left"),
          (w(14, "setting") - .2, "push", "left"), (w(14, "talk") + .3, "nod", "left"))
    drift(t14 + 2.0, p1(14), dx=-30, ds=.02)

    # ---------------------------------------------------------------- P15 订阅
    t15 = p0(15)
    away(t15 - .1, co, rp, bt, dy=-600, gap=.05)
    t_sub = w(15, "subscribe")
    sub = b.put("sub_sticker", 1560, 437, t_sub - .5, "pop", .3, rot=-2)
    sfx(t_sub, "bell", .06, 8)  # 频道惯例 bell-ding ≈ 0.05（原件 -12 LUFS）
    z.seq((t15 + .1, "talk", "left"), (w(15, "next") - .1, "point", "left"), (t_sub - .9, "present", "right"), (t_sub - .6, "press_subscribe", "right"))
    sub.to(t_sub, .1, sc=.94).to(t_sub + .1, .2, sc=1.0)
    PH["sub"] = sub
