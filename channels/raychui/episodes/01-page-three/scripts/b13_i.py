"""I 章（P31–P34，436.4–496.6）：回到深度——更难的目标逼出不同的改法；人也一样。

P31：从 HS_L 一路走回 G2（途中拉远，看见首页一排），到达取景与 F 章第一次来时一样；教鞭再圈一次 “slowed down”。
     下坡到下排（地面 y=2900）I1，拍上时间尺（Current 10 s、Goal 5 s 两个标签随尺落下）；走到尺的 0 端，教鞭点出 Stretch: 200 ms。
P32：摊手（it says impossible）、想；教鞭来回点 Goal 和 Stretch；走到 I3 拍下三张改法卡一推摊开，圈一张；举高教鞭点出测加载时间卡（留空）。
P33：走到 I4 拍上 Rieseberg 文章截段（真实来源），举高教鞭依次标 Locke and / Latham / 35 years；右上点出研究页；点头；右侧拍上结论便签。
P34：走到 I5，右上点出 Self-efficacy 旁注，左边拍上 Collison 的 Fast 截图（下沿贴说明条）；想；走到 I6，举高教鞭点出“够不着”小画，随即起步走向 J 章。
"""

import b13_f
import b13_h
import b13_lib as L
from b13_c import sticky
from b13_e import YH, G2, up_card, pointer_up, ring, sway, fidget
from b13_d import label
from b13_lib import L_, R_, W, NAVY, CORAL, r3

YL = 2900                                   # 下排地面
I1, I2, I3, I4, I5, I6 = 22200, 21020, 20700, 19850, 18950, 18200   # v2：I2 在尺子左端外（v1 站在尺子前挡字）
YELLOW = "#f2c94c"


def seat(f, feet_y=540):
    """下排内容矮：frame_box 把内容顶到画面上沿，脚落在画面中间。把镜头上移到脚底在屏幕 feet_y（不让内容顶出画）。"""
    return (f[0], r3(min(f[1], YL - (feet_y - 360) / f[2])), f[2])


def hl(id_, x, y, w, h, t):
    """荧光笔：沿一行字涂一道半透明黄。"""
    return L.path(id_, x - 4, y - 3, w + 8, h + 6, [L.stroke(f"M 4 {h / 2 + 3:.1f} L {w + 4:.1f} {h / 2 + 3:.1f}", YELLOW, h + 4, t=t, dur=0.3)],
                  show=L.show(t), opacity=0.55)


def tick(id_, x, y0, y1, color, t=None, dur=0.25, w=4):
    return L.path(id_, x - 6, y0, 12, y1 - y0, [L.stroke(f"M 6 0 L 6 {y1 - y0:.1f}", color, w, t=t, dur=dur)], **({"show": L.show(t)} if t else {}))


def build(cx, t_end=496.6):
    cam, st = cx.cam, "i"
    fr, rep = b13_f.REPLY["fr"], b13_f.REPLY["el"]

    # ------------------------------------------------------------------ P31：回 G2，再圈 slowed down
    # v3：从首页左侧 HS_L 走回 G2（2480 像素，8.9 秒）；到达取景与 F 章第一次来时一样，教鞭圈完镜头静住 2.6 秒
    ta = 441.7
    cx.walk(G2, b13_h.T_LEAVE, ta, facing=R_)
    cam.via(437.9, L.frame_box((21000, 1300, 23500, YH - 10)))          # 途中拉远：首页、四问板、任务卡一排
    t0 = ta + 0.02
    pointer_up(cx, t0, R_, 1.25)
    r = L.spot("ef", "reply", "slowed_down")["rect"]
    cx.put("ef", ring("I-slow-ring", (rep["x"] + (r[0] + r[2]) / 2, rep["y"] + (r[1] + r[3]) / 2), (r[2] - r[0]) / 2 + 20, (r[3] - r[1]) / 2 + 14,
                      t0 + 0.3, 61, w=7, dur=0.4))
    td = 443.8
    sway(cam, ta, td, fr, 10)

    # 下坡到下排，拍上时间尺
    t1 = td + 3.65
    cx.walk_pts([(I1, YL)], td, t1, L_)
    zx, zy = G2 + (I1 - G2) * 0.5, YH + (YL - YH) * 0.5
    cam.via((td + t1) / 2, L.frame_for((zx, zy), s=0.78, feet_y=470))        # 下坡途中镜头跟上小炸
    t = cx.slap(t1 + 0.05, L_)
    inf = L.asset("main", "ruler-10s")
    x0r, x1r = inf["x0"], inf["x1"]

    def at_s(sec):
        return x0r + (x1r - x0r) * sec / inf["total"]

    kids = [label("I-ruler-cur", "Current: 10 s", at_s(10) - 214, -52, 29, NAVY), tick("I-ruler-cur-t", at_s(10), -14, 20, NAVY),
            label("I-ruler-goal", "Goal: 5 s", at_s(5) - 70, -52, 29, NAVY), tick("I-ruler-goal-t", at_s(5), -14, 20, NAVY)]
    ru, rb = cx.slap_sheet(st, "I-ruler", "main", "ruler-10s", t, L_, rot=-0.5, children=kids,
                           tapes=[L.tape("cream", 120, -8, 90, -4), L.tape("cream", 690, -8, 90, 5)])
    cx.act("think", L_, t1 + 0.9, t1 + 1.85)
    # 走到尺的 0 端外侧（不挡尺）：Stretch: 200 ms
    t2 = 452.7
    cx.walk(I2, t1 + 1.95, t2, facing=L_)
    t0 = max(W.s("P31", "two", after=452) - 0.35, t2 + 0.05)
    cx.point(t0, t0 + 1.2, R_, "pointer")
    sx = ru["x"] + at_s(0.2)
    cx.put(st, tick("I-stretch-t", sx, rb[1] - 52, rb[1] + 14, CORAL, t=t0 + 0.3, w=5))
    s_lab = label("I-stretch", "Stretch: 200 ms", sx - 100, rb[1] - 100, 32, CORAL, t0 + 0.4)
    cx.put(st, s_lab, (sx - 96, rb[1] - 94, sx + 140, rb[1] - 58), t0 + 0.4)
    BLK = (ru["x"] + at_s(5) - 60, rb[1] - 48, ru["x"] + at_s(10) + 6, rb[1] - 18)
    L.BLOCKS.add("I-ruler-labels", BLK, t, None, st, True)

    # ------------------------------------------------------------------ P32：说做不到就问要改什么；比较改法；测
    cx.act("shrug", R_, W.s("P32", "says") - 0.1, W.e("P32", "impossible") + 0.15)
    cx.act("think", R_, W.s("P32", "ask"), 459.15)
    fidget(cx, 459.2, 70)                                            # 往尺子那边迈一小步再收回（拆开长站；70 像素 0.3 秒，步子踩得实）
    t0 = W.s("P32", "seconds") - 0.4
    pointer_up(cx, t0, R_, 1.1)
    cx.put(st, ring("I-goal-ring", (ru["x"] + at_s(5), rb[1] - 33), 78, 26, t0 + 0.3, 62, dur=0.4))
    t0 = W.s("P32", "fifth") - 0.3
    cx.point(t0, t0 + 1.0, R_, "pointer")
    cx.put(st, ring("I-stretch-ring", (sx + 22, rb[1] - 76), 132, 30, t0 + 0.3, 63, dur=0.4))
    cx.walk(I3, 463.9, 466.0, facing=L_)
    t = cx.slap(466.05, L_)
    step, x_r = 250, I3 - 110
    for k, rot in ((3, -1.0), (2, 2.0), (1, -3.0)):
        w, h, dx, dy, cw, ch, _ = L.sheet_box("ikl", f"approach-{k}")
        fx0 = x_r - cw - (3 - k) * step
        e, box = L.sheet(f"I-approach-{k}", "ikl", f"approach-{k}", fx0 - dx, YL - 118 - ch - dy, None, shadow=True)
        e.update(L.slapped(t, rot1=rot))
        off = (3 - k) * step
        if off:
            e["translateX"] = {"keys": [{"t": r3(t), "v": off}, {"t": r3(t + 0.95), "v": off}, {"t": r3(t + 1.35), "v": 0, "ease": "cubic"}]}
        cx.put(st, e, box, t if not off else t + 1.35)
        if k == 3:
            a3 = box
    cx.act("push", L_, 466.86, 467.66)
    t0 = W.s("P32", "one", after=468) - 0.3
    cx.point(t0, t0 + 1.1, L_, "pointer")
    cx.put(st, ring("I-approach-ring", ((a3[0] + a3[2]) / 2, (a3[1] + a3[3]) / 2), (a3[2] - a3[0]) / 2 + 14, (a3[3] - a3[1]) / 2 + 12, t0 + 0.3, 64))
    t0 = W.s("P32", "measure") - 0.3
    pointer_up(cx, t0, R_, 1.1)
    up_card(cx, st, "I-load-meter", "ikl", "load-meter", t0, R_, (I3, YL), right_of_tip=120, lift=26, rot=1.5)

    # ------------------------------------------------------------------ P33：人也一样——文章截段、研究页、结论
    t4 = 475.05                                       # v2：加载表落下后多留 2.6 秒再走
    cx.walk(I4, 472.8, t4, facing=L_)
    t = cx.slap(t4 + 0.05, L_, d=0.5)
    ew = 640
    es, eb = cx.slap_sheet(st, "I-essay", "sources", "essay-excerpt", t, L_, width=ew, rot=-0.8, gap=50,   # v3：离小炸头发远一点
                           tapes=[L.tape("cream", 40, -10, 110, -6), L.tape("cream", ew - 150, -10, 110, 5)])
    sk = ew / 560
    pointer_up(cx, t4 + 0.6, L_, 477.1 - (t4 + 0.6))
    for i, (key, word) in enumerate([("locke_words", "Locke"), ("latham_word", "Latham"), ("35_years", "thirty-five")]):
        bx, by, bw, bh = L.asset("sources", "essay-excerpt")["spots"][key]["box"]
        cx.put(st, hl(f"I-essay-hl{i + 1}", es["x"] + bx * sk, es["y"] + by * sk, bw * sk, bh * sk, max(W.s("P33", word) + 0.05, t4 + 0.45)))
    t0 = W.s("P33", "research") - 0.3
    pointer_up(cx, t0, R_, 1.3)
    e, jb = up_card(cx, st, "I-journals", "ikl", "journals", t0, R_, (I4, YL), right_of_tip=120, rot=1.2)
    # v3：结论便签缩到字的大小（宽备忘纸 330），贴在文章截段上方、研究页左边的空处——不压截图（v2 压住截图右半 10 秒）
    t0 = W.s("P33", "specific") - 0.4
    pointer_up(cx, t0, L_, 1.2)
    t = t0 + 0.3
    gw = 330
    gh = round(gw * 258 / 448)                    # 宽备忘纸 448×258
    gx0, gy1 = jb[0] - 36 - gw, eb[1] - 12
    nt = sticky("I-goal-note", gx0, gy1 - gh, gw, headline="Specific,\ndifficult goal", body="often beat “do your best”",
                paper="wide", t=t, rot=2)
    cx.put(st, nt, (gx0, gy1 - gh, gx0 + gw, gy1), t)
    cx.act("nod", L_, W.s("P33", "instruction") - 0.2, 483.65)

    # ------------------------------------------------------------------ P34：Rieseberg 把它用在模型上；我们自己呢
    cx.walk(I5, 483.75, 486.3, facing=L_)
    t0 = W.s("P34", "idea") - 0.05
    pointer_up(cx, t0, R_, 1.0)
    up_card(cx, st, "I-self-efficacy", "ikl", "self-efficacy", t0, R_, (I5, YL), right_of_tip=120, lift=150, rot=-1.5)   # v3：抬高，不压截图左上角
    t = cx.slap(W.s("P34", "target") - 0.3, L_)
    tag = L.image("I-fast-tag", L.FULL + "ikl/fast-tag.png", 11.0, 148.8, 497.6, rotate=-1.5)
    fe, fb = cx.slap_sheet(st, "I-fast", "sources", "fast", t, L_, top=2460, rot=1.2, children=[tag],
                           tapes=[L.tape("kraft", 200, -10, 100, -3)])
    L.BLOCKS.add("I-fast-tag", (fb[0], fb[3] - 40, fb[2], fb[3] + 60), t, None, st, True)
    cx.act("think", L_, W.s("P34", "It") - 0.6, 490.9)
    t6 = 493.0
    cx.walk(I6, 490.9, t6, facing=L_)                 # v2：Fast 截图落下后多留到 491（3 秒）
    t0 = t6 + 0.05
    pointer_up(cx, t0, L_, 0.95)
    e, ob = up_card(cx, st, "I-out-of-reach", "ikl", "out-of-reach", t0, L_, (I6, YL), right_of_tip=120, rot=-2)

    # ------------------------------------------------------------------ 镜头
    f1 = seat(L.frame_box((rb[0] - 40, rb[1] - 120, I1 + 160, YL - 10), zig=(I1, YL), s_max=1.0))
    cam.beats(t1, t1 + 1.95, f1, [(t1 + 0.3, 30, 0, 0.015), (t1 + 1.2, 60, 0, 0.03)], move=0.7)
    f2 = seat(L.frame_box((rb[0] - 60, rb[1] - 120, rb[2] + 40, YL - 10), zig=(I2, YL), s_max=1.0))
    cam.beats(t2, 463.9, f2, [(t2 + 0.2, -60, -10, 0.03), (455.2, -20, 0, 0.03), (460.6, 10, 0, 0.03)], move=0.9)
    # v2：每站镜头少动——卡落下后静住让人读（v1 每 1–1.5 秒一摆，几项都读不满）
    f3 = seat(L.frame_box((I3 - 900, 2370, I3 + 440, YL - 10), zig=(I3, YL), s_max=1.0))
    cam.beats(466.0, 473.0, f3, [(466.2, -40, 10, 0.02), (467.1, -100, 10, 0.03), (468.4, 0, 10, 0.03)], move=0.8)
    f4 = seat(L.frame_box((eb[0] - 40, jb[1] - 30, jb[2] + 50, YL - 10), zig=(I4, YL), s_max=1.0))
    cam.beats(t4, 483.75, f4, [(t4 + 0.2, -60, 10, 0.03), (476.2, -110, 10, 0.04), (477.6, -20, -30, 0.04)], move=0.8)
    f5 = seat(L.frame_box((fb[0] - 40, min(2300, gy1 - gh - 30), eb[2] + 40, YL - 10), zig=(I5, YL), s_max=1.0))   # v3：带上便签
    cam.beats(486.3, 491.0, f5, [(486.45, 30, -20, 0.03)], move=0.8)
    # 够不着的小画落下后镜头静住 2.8 秒；小炸 494.3 起步往左走，先在画内走两秒（取景左边留出他的路）
    f6 = seat(L.frame_box((17280, ob[1] - 30, I6 + 120, YL - 10), zig=(I6, YL), s_max=1.0))
    cam.beats(t6, 496.4, f6, [(t6 + 0.1, -30, -10, 0.0)], move=0.8)
    return {"I6": I6, "YL": YL}
