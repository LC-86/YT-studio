"""U4（P16–P24）证据墙（第二行 evidence 站，左→右）：小炸坐纸飞机飞下来。
X 帖 + 深蹲→弓步小人卡 + 五样尝试 → 每行画眼睛、FEEDBACK NOW；HN 评论 + 游戏电视、手柄自己按；
Be My Eyes 引语 + 秒表 SPEED + 两件小事；官方成绩板 4/5 4/5 盖 THEIR OWN SCOREBOARD；客户条形图长出来、HIGHLIGHT REEL；
路由器插线、第一张仪表板、急切度旋钮左右拧；套餐剪报两道红线、Quip、API、41 voices；最后 Video earns it when 圈绿。
"""
import u3
from fk import *


def rects(c, mark):
    return A[c]["marks"][mark]


def mark_under(st, ex, ey, c, mark, t, color=REDPEN, gap=.18, sw=6):
    out = []
    for i, (x, y, w_, h) in enumerate(rects(c, mark)):
        out.append(st.under(ex + x - 2, ex + x + w_ + 4, ey + y + h + 3, t + i * gap, color, sw, seed=200 + i))
    return out


def mark_ring(st, ex, ey, c, mark, t, color=REDPEN, pad=14, seed=210):
    rs = rects(c, mark)
    x0, y0 = min(r[0] for r in rs), min(r[1] for r in rs)
    x1, y1 = max(r[0] + r[2] for r in rs), max(r[1] + r[3] for r in rs)
    return st.ring(ex + (x0 + x1) / 2, ey + (y0 + y1) / 2, (x1 - x0) / 2 + pad, (y1 - y0) / 2 + pad * .7, t, color, 6, seed=seed)


def play(z, S):
    v, b = S["evidence"], S["bench"]
    # ---------------------------------------------------------------- P16 飞下第二行；X 帖
    t16 = p0(16)
    u3.PH["sub"].fade(t16 - .2)
    z.fly(t16 + .05, v, 1000, t16 + 3.0, "present", "left", lift=120, cam=(1.14, -330))
    t_x = w(16, "On")
    CX, CY = 40, -40
    xc = v.put("clip_squats", CX, CY, t_x - .2, "slide", .45, rot=-1)
    sfx(t_x, "card_place", .9, 7)
    fig = v.put("fig_squat", 560, 300, w(16, "squats") - .2, "pop", .3, rot=2,
                src=steps((0, A["fig_squat"]["src"]), (w(16, "lunge") + .05, A["fig_lunge"]["src"])))
    fig.to(w(16, "lunge"), .1, sc=1.06).to(w(16, "lunge") + .12, .2, sc=1.0)
    und = mark_under(v, CX, CY, "clip_squats", "coach my squats, then threw in a lunge to see if it would catch me", w(16, "coach") - .1)
    tk = v.tick(740, 300, w(16, "notice") + .1, 1.1)
    ys = (-20, 36, 92, 148)
    tries = [v.put(f"try{i + 1}", 560, ys[i], w(16, word) - .05, "wipe", .45) for i, word in enumerate(("count", "guitar", "horse", "Bears"))]
    z.seq((t16 + 3.0 + 1.2, "present", "left"), (w(16, "coach") - .1, "point", "left"), (w(16, "lunge") - .2, "surprise", "left"),
          (w(16, "notice") - .1, "nod", "left"), (w(16, "count") - .1, "talk", "left"), (w(16, "Bears") - .1, "cheer", "left"))
    # ---------------------------------------------------------------- P17 看得见 + 当下的反馈
    eyes = [v.put("eye_mini", 560 + A[f"try{i + 1}"]["w"] + 4, ys[i] + 2, w(17, "see") - .7 + i * .18, "pop", .2) for i in range(4)]
    now = v.put("st_now", 556, 214, w(17, "moment") - .05, "stamp", .3, rot=-2)
    sfx(w(17, "moment"), "stamp_hit", .7, 7)
    z.seq((w(17, "Look") - .1, "point", "left"), (w(17, "Every") - .1, "talk", "left"), (w(17, "moment") - .2, "slap", "left"),
          (w(17, "moment") + .6, "talk", "left"))
    drift(t16 + 3.4, p1(17), dx=-40, ds=.03)

    # ---------------------------------------------------------------- P18 HN：游戏搭子
    t18 = p0(18)
    away(t18 - .3, xc, fig, tk, *und, *tries, *eyes, now, dy=-620, gap=.02)
    z.walk(t18 - .1, t18 + 1.5, v, 1300, "present", "right")
    move(t18 - .2, t18 + 1.8, v, 1680, 1.05)
    HX, HY = 1250, -60
    hn = v.put("clip_hn", HX, HY, w(18, "Hacker") - .2, "slide", .45, rot=.8)
    sfx(w(18, "Hacker"), "card_place", .8, 6)
    hr = mark_under(v, HX, HY, "clip_hn", "it's a proper gaming companion", w(18, "proper") - .1)  # 整段三行，圈会压邻行，改划线
    t_w, t_town = w(18, "walk"), w(18, "town")
    tv = v.put("tv_0", 1480, 230, w(18, "gaming") - .2, "slide", .4,
               src=steps((0, A["tv_0"]["src"]), (t_w + .2, A["tv_1"]["src"]), (t_town - .1, A["tv_2"]["src"])))
    t_take = w(18, "take")
    seq_ = [(0, A["ctl_0"]["src"])] + [(t_take + .25 * k, A[("ctl_a", "ctl_b")[k % 2]]["src"]) for k in range(int((t_town - t_take) / .25))] + [(t_town + .1, A["ctl_0"]["src"])]
    ctl = v.put("ctl_0", 1900, 420, w(18, "summoned") - .2, "pop", .3, src=steps(*seq_))
    ctl.wob(t_take, t_town, 3, .25)
    z.seq((w(18, "Hacker") - .1, "point", "right"), (w(18, "hooked") - .1, "talk", "right"), (w(18, "proper") - .1, "point", "right"),
          (w(18, "full") - .1, "talk", "right"), (t_take - .1, "surprise", "right"), (t_town + .1, "cheer", "right"))
    drift(t18 + 1.9, p1(18), dx=40, ds=.02)

    # ---------------------------------------------------------------- P19 Be My Eyes
    t19 = p0(19)
    away(t19 - .3, hn, *hr, tv, ctl, dy=-620, gap=.04)
    z.walk(t19 - .2, t19 + 3.8, v, 2300, "present", "right")
    move(t19 - .1, t19 + 3.0, v, 2330, 1.02)
    lab = v.put("lab_bme", 1880, -40, w(19, "Be") - .1, "slide", .4, rot=-1.5)
    DX, DY = 2440, -40
    dan = v.put("clip_danielle", DX, DY, w(19, "In") - .1, "slide", .45, rot=1)
    sfx(w(19, "In"), "card_place", .8, 6)
    du = mark_under(v, DX, DY, "clip_danielle", "live video walked me through a lighter smoky eye", w(19, "lighter") - .3)
    pal = v.put("palette", 2930, 150, w(19, "eyeshadow") - .1, "pop", .3, rot=-6)
    t_sp = w(19, "speed")
    sp = v.put("speed_note", 1880, 140, t_sp - .1, "stamp", .3, rot=-2)
    sfx(t_sp, "stamp_hit", .8, 8)
    nd = v.put("needle", 2005, 124, t_sp + .1, "cut", style=dict(transformOrigin="50% 93%"))
    nd.to(t_sp + .2, .8, rot=90).to(w(19, "react") - .1, 1.4, rot=90 + 720, ease="linear")
    bm1 = v.put("bme1", 1880, 420, w(19, "homework") - .1, "wipe", .4)
    t1_ = v.tick(1880 + A["bme1"]["w"] + 6, 418, w(19, "homework") + .4, .8)
    bm2 = v.put("bme2", 1880, 478, w(19, "taxi") - .1, "wipe", .4)
    t2_ = v.tick(1880 + A["bme2"]["w"] + 6, 476, w(19, "taxi") + .4, .8)
    z.seq((w(19, "Be") - .1, "point", "left"), (w(19, "In") - .1, "point", "right"), (w(19, "says") - .1, "talk", "right"),
          (w(19, "lighter") - .3, "point", "right"), (w(19, "advised") - .1, "talk", "right"), (t_sp - .2, "slap", "left"),
          (w(19, "As") - .1, "talk", "left"), (w(19, "react") - .1, "surprise", "left"), (w(19, "CEO") - .1, "talk", "right"),
          (w(19, "homework") - .2, "point", "left"), (w(19, "taxi") - .2, "nod", "left"))
    drift(t19 + 3.1, p1(19), dx=40, ds=.03)

    # ---------------------------------------------------------------- P20 官方成绩：自己的记分板
    t20 = p0(20)
    away(t20 - .3, lab, dan, *du, pal, sp, nd, bm1, t1_, bm2, t2_, dy=-640, gap=.02)
    z.walk(t20 - .1, t20 + 2.3, v, 2860, "present", "right")
    move(t20 - .1, t20 + 2.4, v, 3250, 1.05)
    brd = v.put("board_num", 3000, 120, w(20, "numbers") - .1, "slide", .5, rot=.5)
    sfx(w(20, "numbers") + .2, "card_slide", .8, 6)
    EX, EY = 3020, -70
    ev = v.put("clip_evals", EX, EY, w(20, "scoreboard") - .3, "slide", .4, rot=-1)
    eu = mark_under(v, EX, EY, "clip_evals", "4 out of 5 video benchmarks", w(20, "4") - .1)
    n1 = v.put("num45a", 3075, 330, w(20, "4") - .05, "wipe", .6)
    n2 = v.put("num45b", 3395, 330, w(20, "4", 2) - .05, "wipe", .6)
    sfx(w(20, "4"), "pencil", .8, 5)
    st = v.put("st_board", 3010, 300, w(20, "keeping") - .05, "stamp", .3, rot=-4)
    sfx(w(20, "keeping"), "stamp_hit", 1, 9)
    z.seq((w(20, "scoreboard") - .1, "point", "right"), (w(20, "scored") - .1, "talk", "right"), (w(20, "4") - .2, "point", "right"),
          (w(20, "voice") - .1, "talk", "right"), (w(20, "4", 2) - .2, "point", "right"), (w(20, "picking") - .1, "shrug", "right"),
          (w(20, "keeping") - .2, "slap", "right"), (w(20, "Useful") - .1, "talk", "right"))
    drift(t20 + 2.5, p1(20), dx=30, ds=.02)

    # ---------------------------------------------------------------- P21 客户故事：两根条长出来，盖 HIGHLIGHT REEL
    t21 = p0(21)
    z.walk(t21 - .2, t21 + 3.5, v, 3780, "present", "right")
    move(t21 - .1, t21 + 2.8, v, 3700, 1.05)
    bars = v.put("bars_card", 3880, 80, t21 + .1, "slide", .45, rot=-.8)
    sfx(t21 + .3, "card_slide", .7, 5)
    b1 = v.put("bar_hub", 3916, 230, w(21, "79") - .1, "wipe", 1.2)
    v1 = v.put("v_hub", 3930, 232, w(21, "79") + 1.0, "pop", .25)
    b2 = v.put("bar_sable", 3916, 384, w(21, "94%") - .3, "wipe", 1.2)
    v2 = v.put("v_sable", 3930, 386, w(21, "94%") + .8, "pop", .25)
    reel = v.put("tag_reel", 3900, 270, w(21, "highlight") - .05, "stamp", .3, rot=-5)
    sfx(w(21, "highlight"), "card_place", 1, 8)
    z.seq((w(21, "HubSpot") - .1, "point", "right"), (w(21, "79") - .2, "point", "right"), (w(21, "Sable") - .1, "talk", "right"),
          (w(21, "94%") - .2, "point", "right"), (w(21, "Those") - .1, "shrug", "right"), (w(21, "highlight") - .2, "slap", "right"))
    drift(t21 + 2.9, p1(21), dx=-30, ds=.02)

    # ---------------------------------------------------------------- P22 开发者例子：路由器、仪表板、急切度旋钮
    t22 = p0(22)
    away(t22 - .3, brd, ev, *eu, n1, n2, st, bars, b1, v1, b2, v2, reel, dy=-640, gap=.02)
    rt = v.put("router", 3060, 300, w(22, "agent") - .1, "slide", .4, rot=1)
    t_c = w(22, "cables")
    cab = v.pen([(2960, 700), (3000, 600), (3100, 560), (3197, 500)], t_c - .1, .6, WARM, 7, seed=221)
    plug = v.put("plug", 3167, 480, t_c + .4, "pop", .2)
    plug.to(t_c + .6, .35, y=432)
    sfx(t_c + .9, "card_place", .7, 6)
    dash = v.put("dash_card", 3020, -50, w(22, "dashboard") - .5, "slide", .4, rot=-1.5)
    dl = v.put("dial", 3940, 100, w(22, "eagerness") - .3, "slide", .4)
    ndl = v.put("dial_needle", 4113, 258, w(22, "eagerness"), "cut", style=dict(transformOrigin="50% 94%"))
    ndl.to(w(22, "Turn") + .1, .45, rot=70).to(w(22, "down") - .1, .6, rot=-70)
    z.seq((w(22, "agent") - .1, "point", "left"), (t_c - .2, "push", "left"), (w(22, "dashboard") - .4, "point", "left"),
          (w(22, "eagerness") - .1, "point", "right"), (w(22, "Turn") - .1, "push", "right"), (w(22, "down") - .2, "push", "right"),
          (w(22, "think") - .3, "think", "right"))
    drift(t22 + .1, p1(22), dx=20, ds=.03)

    # ---------------------------------------------------------------- P23 谁能用：套餐剪报两道线，Quip、API、41 voices
    t23 = p0(23)
    away(t23 - .3, rt, cab, plug, dash, dl, ndl, dy=-640, gap=.03)
    move(t23 - .2, t23 + 1.6, v, 3560, 1.02)
    PX, PY = 2930, -60
    pl = v.put("clip_plans", PX, PY, w(23, "default") - .3, "slide", .45, rot=-.6)
    sfx(w(23, "default"), "card_place", .8, 6)
    pu = mark_under(v, PX, PY, "clip_plans", "Plus, Pro, Business, and Enterprise", w(23, "Plus") - .1)
    wp = v.put("w_paid", 2930, 340, w(23, "Enterprise"), "slide", .4, rot=-1.5)
    sfx(w(23, "Enterprise") + .1, "card_place", .7, 5)
    pr = mark_under(v, PX, PY, "clip_plans", "Free and Go users", w(23, "Free") - .1)  # 圈会压邻行字，改划线
    wq = v.put("w_quip", 3300, 350, w(23, "Quip") - .4, "slide", .4, rot=1.5)
    api = v.put("tag_api", 2960, 470, w(23, "API") - .2, "stamp", .3, rot=-3)
    vo = v.put("note_voices", 3930, 120, w(23, "41") - .1, "stamp", .3, rot=2)
    sfx(w(23, "41"), "card_place", .8, 6)
    z.seq((w(23, "who") - .1, "talk", "left"), (w(23, "Plus") - .2, "point", "left"), (w(23, "Free") - .2, "point", "left"),
          (w(23, "Developers") - .1, "talk", "left"), (w(23, "41") - .2, "slap", "right"), (w(23, "11") + .2, "cheer", "right"))
    # ---------------------------------------------------------------- P24 最适合的时候
    t24 = p0(24)
    vo.fade(t24 - .1)
    sh = v.put("card_shine", 3920, 90, w(24, "shine") - .2, "slide", .45, rot=-1)
    sfx(w(24, "shine"), "card_slide", .8, 6)
    gr = v.ring(4165, 245, 250, 170, w(24, "act") - .1, GREENPEN, 7, seed=241)
    z.seq((w(24, "where") - .1, "think", "right"), (w(24, "shine") + .1, "point", "right"), (w(24, "act") - .2, "nod", "right"))
    U4["keep"] = [pl, *pu, wp, *pr, wq, api, sh, gr]


U4 = {}
