"""U6（P32–P36）收尾：小炸坐纸飞机飞上第一行的 check 站，两问清单写出、打勾；官方剪报圈出视频图标和 Share screen；
再飞回工作台：书架装完、手机说“Step done!”、小炸亲手一颗颗查螺丝打绿勾；ChatGPT with eyes 便签再圈、TIMING 画两道；镜头拉远看全页。
"""
import u1
from fk import *

PH = u1.PH


def play(z, S):
    k, b = S["check"], S["bench"]
    # ---------------------------------------------------------------- P32 飞上清单站，写两问
    t32 = p0(32)
    z.fly(t32 - .5, k, 260, t32 + 2.3, "present", "right", lift=260, cam=(1.0, 690))
    card = k.put("q_card", 420, 40, w(32, "try") - .3, "slide", .45, rot=-.8)
    sfx(w(32, "try"), "card_slide", .8, 6)
    q1 = k.put("cq1", 456, 160, w(32, "Would") - .1, "wipe", 1.2)
    b1 = k.put("cbox", 940, 166, w(32, "Would") + .6, "pop", .2)
    q2 = k.put("cq2", 456, 320, w(32, "if") - .1, "wipe", 1.2)
    b2 = k.put("cbox", 940, 326, w(32, "if") + .6, "pop", .2)
    z.seq((w(32, "simple") - .1, "talk", "right"), (w(32, "Before") - .1, "point", "right"), (w(32, "Would") - .1, "think", "right"),
          (w(32, "if") - .1, "think", "right"), (w(32, "notice") - .1, "point", "right"))
    # ---------------------------------------------------------------- P33 两个都是 yes → 动手
    t_yes = w(33, "yes")
    t1 = k.tick(948, 160, t_yes - .5, 1.1)
    t2 = k.tick(948, 320, t_yes - .1, 1.1)
    sfx(t_yes, "pencil", .8, 6)
    VX, VY = 1110, -60
    vc = k.put("clip_vicon", VX, VY, w(33, "Start") - .2, "slide", .45, rot=1)
    sfx(w(33, "Start"), "card_place", .8, 6)
    import u4
    r1 = u4.mark_ring(k, VX, VY, "clip_vicon", "click the video icon in the top right corner", w(33, "video") - .2, seed=331, pad=10)
    SX_, SY_ = 1110, 190
    sc_ = k.put("clip_share", SX_, SY_, w(33, "Or") - .2, "slide", .45, rot=-1)
    r2 = u4.mark_under(k, SX_, SY_, "clip_share", "open the + menu during a voice conversation and select “Share screen.”", w(33, "plus") - .1)
    low = k.put("note_low", 1160, 420, w(33, "low") - .3, "stamp", .3, rot=-2)
    z.seq((t_yes - .6, "push", "right"), (t_yes + .3, "cheer", "right"), (w(33, "Start") - .1, "point", "right"), (w(33, "tap") - .1, "point", "right"),
          (w(33, "Or") - .1, "talk", "right"), (w(33, "low") - .2, "point", "right"))
    drift(t32 + 2.6, p1(33) - .6, dx=60, ds=.03)

    # ---------------------------------------------------------------- P34 飞回书架：装完，亲手查螺丝
    t34 = p0(34)
    z.fly(t34 - .7, b, 2290, t34 + 2.5, "present", "left", lift=300, cam=(1.05, -400))
    t_fl = w(34, "because")
    pr = b.ring(1640, 470, 70, 250, t_fl - .2, GREENPEN, 7, seed=341)
    t_up = w(34, "real")
    PH["shelf"].d["src"] = steps((0, A["shelf1"]["src"]), (w(11, "each") + .25, A["shelf2"]["src"]), (t_up + .2, A["shelf3"]["src"]))
    PH["shelf"].to(t_up + .2, .1, sc=1.375).to(t_up + .3, .2, sc=1.35)
    sfx(t_up + .2, "card_place", 1, 8)
    pr.fade(t_up - .3)
    t_an = w(34, "announce")
    done = b.put("bub_done", 1290, 140, t_an - .1, "pop", .3)
    dtk = b.tick(1510, 168, t_an + .3, .7)
    q = b.put("qmark", 2200, 70, w(34, "isn't") - .1, "pop", .25, rot=8)
    t_ck = w(34, "checking")
    ticks = [b.tick(2092, y - 30, t_ck + .1 + i * .45, .7) for i, y in enumerate((281, 403, 524))]
    sfx(t_ck + .2, "pencil", .8, 7)
    z.seq((t34 + 2.5 + 1.2, "present", "left"), (t_fl - .1, "point", "left"), (t_up - .2, "push", "left"), (t_up + .7, "cheer", "left"),
          (t_an - .1, "talk", "left"), (w(34, "isn't") - .2, "shrug", "left"), (w(34, "let") - .1, "nod", "left"), (w(34, "interrupt") - .1, "talk", "left"))
    for i in range(3):
        z.act(t_ck + i * .45, "push", "left")
    z.act(w(34, "yourself") + .1, "nod", "left")
    move(t_ck - .6, t_ck + .6, b, 2010, 1.16)
    # ---------------------------------------------------------------- P35 不是长了眼睛，是时机
    t35 = p0(35)
    fade(t35 - .2, done, dtk, q)
    rn = b.ring(1890, 336, 170, 96, w(35, "eyes") - .3, seed=351)
    b.under(1736, 2116, 528, w(35, "timing") - .1, REDPEN, 7, seed=352)
    b.under(1746, 2106, 546, w(35, "timing", 2) - .1, REDPEN, 7, seed=353)
    z.seq((w(35, "really") - .1, "think", "left"), (w(35, "eyes") - .3, "point", "left"), (w(35, "Not") - .1, "shrug", "left"),
          (w(35, "timing") - .2, "point", "left"), (w(35, "keep") - .1, "talk", "left"))
    move(t35, t35 + 1.2, b, 1980, 1.14)
    # ---------------------------------------------------------------- P36 拉远：整页
    t36 = p0(36)
    z.act(t36 + .2, "wave", "left")
    s_all = .27
    move(t36, t36 + 3.6, b, 3450, s_all, dy=950 - cy(s_all), n=60)
    # 双审：拉全景时证据区（第二行左边）几乎全空 → 拉远过程中把各章代表物依次钉回第二行，
    # 全景成一张完整手帐地图。都在第二行左侧，不碰右下角小炸跳出与按钮。
    v = S["evidence"]
    PIN = [("clip_squats", 60, 10, -1), ("fig_squat", 570, 380, 2), ("lab_bme", 860, 0, -1.5), ("clip_danielle", 880, 140, 1),
           ("clip_evals", 1450, 20, -1), ("st_board", 1460, 220, -4), ("tv_2", 1500, 320, 0),
           ("router", 1990, 350, 1), ("dash_card", 2470, 330, -1.5)]  # HN 剪报不钉回：会和评测剪报叠在一起
    for i, (n, x, y, r) in enumerate(PIN):
        v.put(n, x, y, t36 + .5 + i * .22, "stamp" if n == "st_board" else "pop", .25, rot=r)
    sfx(t36 + .6, "card_place", .5, 4)
