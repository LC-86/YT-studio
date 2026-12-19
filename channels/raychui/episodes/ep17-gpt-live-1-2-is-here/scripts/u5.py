"""U5（P25–P31）冷水角（第二行 cold 站）：小炸走过来，左边立 DON'T COUNT ON IT 板，右边轮换证据。
官方限制剪报圈三处；小书架掉螺丝、晃；$ 便签；三张小字标签 + 放大镜（放大了还是糊）→ tiny print 进板；
X 上 mhm 帖、气泡 mhm → … → 空、Dec 16 旧模型条 → bad timing 进板；手机摄像头从关到开、厨房取景框、信件、路人走过；
想事情的云被“Have you tried…?”戳破；说明便签 + 旋钮拧低；precise first try、on camera 进板，盖 CHECK IT。
"""
import u4
from fk import *

SLOTS = [(70, 196), (370, 196), (70, 340), (370, 340)]


def into(st, name, x, y, t_pop, t_fly, slot, rot):
    n = st.put(name, x, y, t_pop, "pop", .28, rot=rot)
    sx, sy = SLOTS[slot]
    n.to(t_fly, .7, x=sx, y=sy, rot=(-2, 2, 1.5, -1.5)[slot], arc=90)
    sfx(t_fly + .7, "card_place", .8, 6)
    return n


def play(z, S):
    c = S["cold"]
    # ---------------------------------------------------------------- P25 冷水：官方自己列的三种出错
    t25 = p0(25)
    away(t25 - .9, *u4.U4["keep"][-2:], dy=-640, gap=.02)
    z.walk(t25 - .8, t25 + 4.0, c, 790, "present", "right")
    move(t25 - .7, t25 + 3.2, c, 900, 1.05)
    brd = c.put("board_dont", 40, 60, t25 + .2, "slide", .5, rot=-.5)
    sfx(t25 + .5, "card_slide", .8, 6)
    LX, LY = 930, -50
    lim = c.put("clip_limits", LX, LY, w(25, "launch") - .3, "slide", .45, rot=.8)
    rings = [x for i, (m, word) in enumerate((("missing quick movements", "miss"), ("misreading small text", "misread"),
                                              ("claiming you completed a step you actually skipped", "claim")))
             for x in u4.mark_under(c, LX, LY, "clip_limits", m, w(25, word) - .1, sw=7)]
    # 三种出错一划线就变成小纸片，从剪报飞进板底（双审：板子空置 36 秒）
    CH = [(62, 486), (252, 494), (442, 486)]
    chips = []
    for i, (n, m, word) in enumerate((("quick", "missing quick movements", "miss"), ("small", "misreading small text", "misread"),
                                      ("skip", "claiming you completed a step you actually skipped", "claim"))):
        r = u4.rects("clip_limits", m)[0]
        t_pop = w(25, word) + .35
        ch = c.put(f"c_{n}", LX + r[0] + 10, LY + r[1] + r[3] + 18, t_pop, "pop", .25, rot=(-3, 2, -2)[i])
        ch.to(t_pop + .45, .65, x=CH[i][0], y=CH[i][1], rot=(-3, 2, -2)[i], arc=80)
        sfx(t_pop + 1.1, "card_place", .6, 5)
        chips.append(ch)
    z.seq((t25 + 4.0, "present", "right"), (w(25, "lists") - .1, "point", "right"), (w(25, "miss") - .1, "talk", "right"),
          (w(25, "misread") + .3, "push", "left"), (w(25, "claim") - .1, "point", "right"))
    # ---------------------------------------------------------------- P26 没拧紧的螺丝
    mini = c.put("shelf2", 1000, 340, p0(26) + .2, "pop", .3, sc=.55)
    scr = c.put("screw", 1210, 440, w(26, "never") - .05, "cut", sc=.6, rot=20)
    t_ti = w(26, "screws")
    scr.to(t_ti, .2, x=1250, y=420, rot=60).to(t_ti + .2, .5, x=1310, y=630, rot=170, ease="linear")
    mini.wob(t_ti, t_ti + 1.4, 4, .25)
    sfx(t_ti + .6, "card_place", .6, 4)
    mon = c.put("note_money", 1400, 300, w(26, "real") - .1, "pop", .3, rot=4)
    z.seq((w(26, "Think") - .1, "think", "right"), (w(26, "shelf") - .1, "point", "right"), (t_ti - .1, "oops", "right"),
          (w(26, "annoying") - .1, "shrug", "right"), (w(26, "real") - .1, "panic", "right"))
    # ---------------------------------------------------------------- P27 小字
    t27 = p0(27)
    away(t27 - .3, mini, scr, mon, dy=-600, gap=.04)
    labs = [c.put(n, x, y, w(27, word) - .1, "pop", .3) for n, x, y, word in
            (("lab_med", 960, 380, "Medicine"), ("lab_serial", 1200, 420, "serial"), ("lab_parking", 1450, 320, "parking"))]
    mg = c.put("magnifier", 900, 330, w(27, "Those") - .1, "slide", .35, rot=-10)
    mg.to(w(27, "Those") + .4, .7, x=1170, y=360).to(w(27, "people") + .2, .7, x=1420, y=300)
    blur = c.put("w_blur", 1430, 260, w(27, "exactly", 2) - .1, "wipe", .4)
    tiny = into(c, "d_tiny", 1120, 230, w(27, "says") - .3, w(27, "slip") - .2, 0, 3)
    z.seq((w(27, "Small") - .1, "talk", "right"), (w(27, "Medicine") - .1, "point", "right"), (w(27, "Those") - .1, "push", "right"),
          (w(27, "exactly", 2) - .1, "shrug", "right"), (w(27, "slip") - .2, "push", "left"))
    # ---------------------------------------------------------------- P28 mhm 之后的沉默
    t28 = p0(28)
    away(t28 - .2, lim, *rings, *labs, mg, blur, dy=-640, gap=.03)
    MX, MY = 930, -50
    xm = c.put("clip_mhm", MX, MY, w(28, "X") - .2, "slide", .45, rot=-1)
    sfx(w(28, "X"), "card_place", .8, 6)
    mu = u4.mark_under(c, MX, MY, "clip_mhm", "All i got as a responces was", w(28, "All") - .1)
    bub = c.put("bub_mhm", 1480, 60, w(28, "mhm") - .2, "pop", .3,
                src=steps((0, A["bub_mhm"]["src"]), (w(28, "stopped") + .1, A["bub_dots"]["src"]), (w(28, "silence") - .2, A["bub_empty"]["src"])))
    dec = c.put("tag_dec16", 1000, 400, w(28, "couple") - .1, "slide", .4, rot=-3)
    bad = into(c, "d_timing", 1500, 330, w(28, "wrong") - .4, w(28, "moment") + .1, 1, -3)
    z.seq((w(28, "user") - .1, "point", "right"), (w(28, "help") - .1, "talk", "right"), (w(28, "mhm") - .2, "nod", "right"),
          (w(28, "stopped") - .1, "think", "right"), (w(28, "awkward") - .1, "shrug", "right"), (w(28, "couple") - .1, "point", "right"),
          (w(28, "catch") - .1, "talk", "right"), (w(28, "wrong") - .3, "push", "left"))
    # ---------------------------------------------------------------- P29 摄像头本身：取景框里的都会被看到
    t29 = p0(29)
    away(t29 - .2, xm, *mu, bub, dec, dy=-640, gap=.04)
    t_on = w(29, "turn")
    scr2 = el("scr_off", 16, 46, None, src=steps((0, A["scr_off"]["src"]), (t_on + .2, A["scr_rec"]["src"])))
    ph = c.group("phone_c", 930, 250, 216, 440, [el("phone", 0, 0), scr2], w(29, "camera") - .2, "slide", .4, sc=.8, rot=-3)
    ph.to(t_on + .1, .1, sc=.77).to(t_on + .2, .15, sc=.8)
    sfx(t_on + .2, "bell", .05, 5)  # 频道惯例 bell-ding ≈ 0.05
    kt = c.put("kitchen", 1200, -30, w(29, "whatever") - .3, "slide", .45, rot=.5)
    fr = c.put("frame_br", 1180, -50, w(29, "frame") - .05, "stamp", .3)
    sfx(w(29, "frame"), "stamp_hit", .6, 6)
    mr = c.ring(1600, 230, 90, 44, w(29, "mail") - .1, seed=291)
    pb = c.put("passerby", 1230, 140, w(29, "person") - .3, "cut", op=.9)
    pb.to(w(29, "person") - .2, 1.6, x=1640, ease="linear")
    pr = c.ring(1640 + 65, 265, 90, 150, w(29, "behind") - .1, seed=292)
    z.seq((w(29, "camera") - .1, "point", "right"), (w(29, "OpenAI") - .1, "talk", "right"), (t_on - .1, "push", "right"),
          (w(29, "reassuring") - .1, "nod", "right"), (w(29, "whatever") - .1, "point", "right"), (w(29, "kitchen") - .1, "talk", "right"),
          (w(29, "person") - .2, "surprise", "right"))
    drift(t29, p1(29), dx=40, ds=.03)
    # ---------------------------------------------------------------- P30 插嘴：想事情的时候被打断；说明 + 拧低
    t30 = p0(30)
    away(t30 - .2, ph, kt, fr, mr, pb, pr, dy=-640, gap=.04)
    move(t30, t30 + 1.4, c, 900, 1.08)
    # 声纹卡（双审：470–490 秒右半边空）：缠成一团 → 分两路 → 叫它的那一路点亮
    vc = c.put("voices_0", 1240, 250, w(30, "says") - .2, "slide", .45, rot=1.2,
               src=steps((0, A["voices_0"]["src"]), (w(30, "between") - .05, A["voices_1"]["src"]), (w(30, "addressed") - .05, A["voices_2"]["src"])))
    sfx(w(30, "says"), "card_slide", .8, 6)
    vc.to(w(30, "between") - .1, .1, sc=1.03).to(w(30, "between"), .2, sc=1.0)
    vc.to(w(30, "addressed") - .1, .1, sc=1.03).to(w(30, "addressed"), .2, sc=1.0)
    # 想事情的云提前到 jump in 出现；被 "Have you tried…?" 挤到一边、压扁，念到 interruption 揉掉
    t_th = w(30, "jump") - .2
    cloud = c.put("think_me", 830, -40, t_th, "pop", .3)
    tried = c.put("bub_tried", 1260, 40, w(30, "interrupt") - .3, "pop", .25)
    tried.to(w(30, "interrupt"), .4, x=880, y=-20, ease="cubic")  # 气泡直接占掉思考云的位置
    cloud.to(w(30, "interrupt") + .2, .4, x=600, y=30, sc=.78, rot=-16, ease="cubic")  # 云被撞开、歪到板边
    cloud.to(w(30, "interruption") - .1, .3, sc=.25, rot=-30).fade(w(30, "interruption") + .15, .2)
    sfx(w(30, "interrupt") + .3, "card_slide", .8, 7)
    away(w(30, "solution") - .2, vc, dy=-640)
    ins = c.put("note_instr", 1010, 270, w(30, "Explain") - .1, "slide", .4, rot=-2)
    dl = c.put("dial", 1430, 150, w(30, "Explain") + .3, "slide", .4)
    nd = c.put("dial_needle", 1430 + 173, 150 + 158, w(30, "Explain") + .4, "cut", rot=60, style=dict(transformOrigin="50% 94%"))
    nd.to(w(30, "quiet") - .3, .6, rot=-70)
    tried.to(w(30, "quiet") - .2, .5, sc=.45).fade(w(30, "quiet") + .3, .3)
    tk = c.tick(1300, 300, w(30, "following") + .2, .9)
    z.seq((w(30, "timing") - .1, "talk", "right"), (w(30, "distinguish") - .1, "point", "right"), (w(30, "addressed") - .1, "point", "right"),
          (t_th - .1, "think", "right"), (w(30, "interrupt") + .3, "surprise", "right"), (w(30, "some") - .1, "shrug", "right"), (w(30, "solution") - .1, "talk", "right"),
          (w(30, "Explain") - .1, "point", "right"), (w(30, "quiet") - .3, "push", "right"), (w(30, "following") - .1, "nod", "right"))
    # ---------------------------------------------------------------- P31 谁先别用：便签进板，盖 CHECK IT
    t31 = p0(31)
    away(t31 - .3, ins, dl, nd, tk, dy=-640, gap=.04)
    move(t31 - .2, t31 + 1.4, c, 760, 1.08)
    pre = into(c, "d_precise", 1000, 260, w(31, "precise") - .3, w(31, "attempt") - .2, 2, -2)
    tiny.to(w(31, "tiny") - .05, .12, sc=1.1).to(w(31, "tiny") + .1, .2, sc=1.0)
    cam_ = into(c, "d_camera", 1000, 260, w(31, "visible") - .3, w(31, "camera") - .1, 3, 2)
    t_ck = w(31, "mistakes") - .3
    ck = c.put("st_check", 250, 556, t_ck, "stamp", .3, rot=-6)  # 让开板底三张小纸片
    sfx(t_ck + .05, "stamp_hit", 1, 9)
    z.seq((w(31, "who") - .1, "think", "left"), (w(31, "precise") - .3, "push", "left"), (w(31, "tiny") - .1, "point", "left"),
          (w(31, "visible") - .3, "push", "left"), (w(31, "watch") - .1, "talk", "left"), (t_ck - .2, "slap", "left"))
    U5["c"] = c


U5 = {}
