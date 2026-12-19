"""U1（P01–P04）开场：手机靠在一箱书架零件上，小炸装到一半被它插话纠正；揭牌 GPT-Live 1.2；
“长了眼睛的 ChatGPT”被划掉，换成 TIMING；路线图四步写在说明书页上。

bench 站内坐标：地面 y=705。左边剪报区，中间纸箱 + 手机，右边侧板与书架。
"""
from fk import *

SX, SY = 16, 46            # 手机屏幕在手机图里的位置
PH = {}                    # 手机与屏幕（后面几段还会换屏幕：screen(t, 名字)）


def screen(t, name):
    PH["steps"].append((t, A[name]["src"]))
    PH["scr"].d["src"] = steps(*PH["steps"])


def play(z, S):
    b = S["bench"]
    # ---------------------------------------------------------------- 常驻：地板、纸箱、书架
    b.put("floor", 640, 640)
    box = b.put("box", 700, 405)
    shelf = PH["shelf"] = b.put("shelf1", 1800, 152.75, sc=1.35)
    # 手机：靠到纸箱上（P01 第一句），屏幕亮起取景画面
    t_ph = w(1, "phone")
    PH["steps"] = [(0, A["scr_cam"]["src"]), (w(1, "backwards") + 1.15, A["scr_cam_ok"]["src"]), (w(2, "share") + .1, A["scr_share"]["src"]),
                   (w(2, "sees") + .1, A["scr_cam_ok"]["src"])]
    scr = el("scr_cam", SX, SY, t_ph + .5, "cut", src=steps(*PH["steps"]))
    PH["scr"] = scr
    scr.tr["opacity"] = [(t_ph + .5, 0, "linear"), (t_ph + .8, 1, "linear")]
    phone = PH["phone"] = b.group("phone_g", 1060, 270, 216, 440, [el("phone", 0, 0), scr], t_ph, "slide", .45, rot=-2, style=dict(transformOrigin="50% 95%"))
    sfx(t_ph + .2, "card_place", .7, 3)

    # 侧板：先平躺在地上，小炸把它立起来（倒着立：箭头朝下），被提醒后翻正
    panel = b.put("panel", 1600, 470 - 235 + 190, None, rot=90)
    panel.now["rotate"] = 90
    panel.tr["rotate"] = [(0.0, 90, "linear")]
    panel.to(.45, .85, x=1590, y=235, rot=180, ease="cubic")

    # ---------------------------------------------------------------- P01
    t_cut = w(1, "cuts")
    bub = b.put("bub_hold", 1000, 92, t_cut, "pop", .32)
    sfx(t_cut, "card_slide", .9, 9)
    t_back = w(1, "backwards")
    ring = b.ring(1640, 496, 46, 84, t_back - .05, sw=7, seed=21)
    t_flip = t_back + .45
    panel.to(t_flip, .75, rot=360, arc=70)
    ring.fade(t_flip)
    sfx(t_flip + .72, "card_place", 1, 8)
    t_tap = w(1, "tap")
    bub.fade(t_tap - .1, .3)
    tap = b.put("tap", 1112, 452, t_tap, "pop", .25)
    b.cross(1124, 470, w(1, "thing"), 80, sw=9)
    tap.fade(w(1, "listening") - .2, .3)
    b.els[-1].fade(w(1, "listening") - .2, .3)
    senses = []
    for i, (n, word) in enumerate((("ear", "listening"), ("eye", "watching"), ("mouth", "talking"))):
        t_on = w(1, word)
        senses.append(b.put(f"sense_{n}_off", 830 + i * 150, 36, w(1, "listening") - .45 + i * .08, "pop", .3,
              src=steps((0, A[f"sense_{n}_off"]["src"]), (t_on, A[f"sense_{n}_on"]["src"]))))
        b.els[-1].to(t_on, .12, sc=1.12).to(t_on + .12, .18, sc=1.0)
    away(w(2, "That's") - .5, *senses, dy=-420, gap=.07)

    # ---------------------------------------------------------------- P02 揭牌
    t_gl = w(2, "GPT-Live")
    CY, CX = -40, 190
    clip = b.put("clip_title", CX, CY, t_gl, "slide", .45, rot=-1.2)
    sfx(t_gl + .3, "card_place", 1, 9)
    mk = A["clip_title"]["marks"]["full-duplex video"][0]
    logo = b.put("logo_openai", CX + 654, CY - 30, w(2, "OpenAI"), "stamp", .3, rot=8)
    t_dec = w(2, "December")
    b.under(CX + mk[0] - 4, CX + mk[0] + mk[2] + 6, CY + mk[1] + mk[3] + 6, t_dec - .25, sw=6)
    dec = b.put("dec18", CX + 250, 300, t_dec, "wipe", .4)
    und = b.els[-2]
    lc = b.put("lab_cam", 860, 296, w(2, "camera"), "wipe", .3)
    a1 = b.arrow([(1000, 334), (1040, 352), (1066, 372)], w(2, "camera") + .3, .25, BLUE, 5, 18, seed=31)
    ls = b.put("lab_scr", 860, 352, w(2, "share"), "wipe", .3)
    tp = w(2, "Point")
    phone.to(tp + .15, .35, rot=-9).to(tp + .9, .5, rot=-3)
    for tt in (w(2, "share") - .05, w(2, "sees") - .05):
        phone.to(tt, .1, sc=.97).to(tt + .1, .15, sc=1.0)
    m2 = A["clip_title"]["marks"]["listen, speak, and see all at once"]
    u2 = b.under(CX + m2[0][0] - 2, CX + m2[-1][0] + m2[-1][2] + 4, CY + m2[0][1] + m2[0][3] + 5, w(2, "real") - .1, sw=6, seed=13)

    # ---------------------------------------------------------------- P03 长了眼睛？不，是时机
    t_eyes = w(3, "ChatGPT")
    fade(t_eyes - .6, lc, ls, a1)
    away(t_eyes - 1.0, clip, und, u2, dec, logo, dy=-560, gap=.06)
    sfx(t_eyes - 1.0, "page_turn", .7, 3)
    NX, NY = 1740, 250          # 便利贴贴在书架左立柱上：小炸自己拍上去、自己划掉
    note = PH["note"] = b.put("sticky_eyes", NX, NY, t_eyes, "stamp", .3, rot=2)
    sfx(t_eyes + .05, "card_place", .8, 4)
    b.strike(NX + 28, NY + 114, NX + 236, NY + 100, w(3, "aren't") + .1, sw=8)
    t_tim = w(3, "timing")
    timing = PH["timing"] = b.put("timing", NX - 20, NY + 176, t_tim, "stamp", .3, rot=-3)
    sfx(t_tim + .05, "stamp_hit", .8, 9)
    lanes = b.put("overlap", 1230, 14, w(3, "speak"), "wipe", .5)
    red = b.pen([(1465, 36), (1465, 134)], w(3, "mid-sentence"), .2, REDPEN, 6)
    a2 = b.put("arrow2", 1300, 130, w(3, "both"), "pop", .3)
    fade(w(4, "plan") - .3, lanes, red, a2)

    # ---------------------------------------------------------------- 小炸：P02 走到剪报边上，P03 回到侧板旁
    z.walk(t_gl - .3, t_gl + .3, b, 1385, "present", "left")
    z.walk(w(3, "describe") - .6, t_eyes - .2, b, 1580, "present", "right")
    z.seq((0.4, "push", "right"), (1.35, "point", "left"), (w(1, "start") - .1, "talk", "left"),
          (t_cut - .05, "surprise", "left"), (w(1, "side") - .2, "think", "right"), (t_back - .15, "oops", "right"),
          (t_flip - .05, "flip", "right"), (t_tap - .1, "shrug", "left"), (w(1, "listening") - .1, "point", "left"),
          (w(1, "once") + .2, "nod", "left"),
          (w(2, "new"), "talk", "left"), (w(2, "OpenAI") - .1, "point", "left"),
          (t_dec + .4, "nod", "left"), (w(2, "Point") - .05, "push", "left"), (w(2, "Point") + 1.0, "present", "left"),
          (w(2, "share") - .25, "push", "left"), (w(2, "share") + .45, "talk", "left"),
          (w(2, "sees") - .25, "push", "left"), (w(2, "sees") + .45, "talk", "right"),
          (w(3, "tempting") - .1, "think", "left"), (t_eyes - .15, "slap", "right"), (w(3, "But") - .1, "talk", "left"),
          (w(3, "aren't") - .05, "point", "right"), (w(3, "important", 2) - .2, "talk", "left"), (t_tim - .1, "push", "right"), (t_tim + .5, "talk", "left"),
          (w(3, "speak") - .05, "point", "right"), (w(3, "And") - .05, "shrug", "right"))

    # ---------------------------------------------------------------- 镜头
    cut(0, b, 1830, 1.2)
    move(.35, 1.7, b, 1380, 1.18)
    drift(1.75, t_cut - .4, dx=-30, ds=.03)
    move(t_cut - .3, t_cut + .8, b, 1210, 1.26)
    move(t_back - .3, t_back + .5, b, 1330, 1.24)
    move(t_tap, t_tap + 1.1, b, 1180, 1.2)
    move(t_gl - .4, t_gl + 1.0, b, 1080, 1.04)
    drift(t_gl + 1.1, w(2, "Point") - .3, dx=-12, ds=0)
    drift(w(2, "Point") - .2, w(2, "sees"), dx=-12, ds=0)
    move(w(3, "describe") - .2, t_eyes + .3, b, 1500, 1.2)
    drift(t_eyes + .4, w(3, "speak") - .5, dx=-30, ds=.03)
    move(w(3, "speak") - .4, w(3, "speak") + .8, b, 1450, 1.16)
    p4(z, S)


def p4(z, S):
    """P04 路线图：四步写在一张说明书页上（素材在 u1 之后补）。"""
    b = S["bench"]
    t = w(4, "plan")
    man = PH["roadmap"] = b.put("roadmap", 2350, 150, t - .2, "slide", .45, rot=1)
    sfx(t, "card_slide", .8, 6)
    for i, word in enumerate(("what", "where", "mistakes", "quick")):
        PH.setdefault("rm", []).append(b.put(f"rm{i + 1}", 2350 + 98, 150 + 12 + 112 + i * 76, w(4, word) + .05, "wipe", .55))
    PH["rm"].append(b.tick(2350 + 10 + 580 - 70, 150 + 12 + 108, we(4, "on") - .1, .9))
    z.walk(t - .6, t + 2.4, b, 2275, "present", "right")
    z.seq((w(4, "where") - .1, "point", "right"), (w(4, "mistakes") - .1, "talk", "right"), (w(4, "quick") - .1, "point", "right"),
          (we(4, "on") - .2, "nod", "right"))
    move(t - .1, t + 1.3, b, 2330, 1.16)
    drift(t + 1.4, p1(4), dx=40, ds=.04)
