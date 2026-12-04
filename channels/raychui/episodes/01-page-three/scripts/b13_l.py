"""L 章（P40–P42，587.5–630）：回到第三页——轮到你。

三站都是开头第一次来过的停留点（位置、到达时的镜头与开头完全一样）：
S1 = 6200（开头 15.85 s）：左边拍上邮件（贴在第三页右侧，挨着那些数字），教鞭点着两行涂黄；
     “What do you ask them first?” 想（留白）；右边拍上宽便签，笔写我们的问法。
S2 = 6860（开头 38.7 s）：举高教鞭点出 Altman 博客题页（真实截图），右边拍上第 5 节截段（真实截图），点着涂黄小标题和第一句；
     想（一件拖着的小事）；左上点出“first question”小票，打勾。
S3 = 8590（开头 54.0 s）：右边拍上宽便签，笔写三步，“Check it” 打大绿勾（分量）；
     左边拍上片尾卡，镜头推近后完全定住 5 秒；挥手，围着片尾卡拉远看全貌。
"""

import b13_lib as L
from b13_c import sticky
from b13_d import label
from b13_e import YH, up_card, pointer_up
from b13_i import hl
from b13_lib import L_, R_, W, NAVY, CORAL, GREEN, r3

S1, S2, S3 = 6200, 6860, 8590
FULL_VIEW = (12400, 1650, 0.052)          # 全貌：24500 宽的画布整条放进画面
OPENING_END = 72.0
EMAIL_W = 432                              # 邮件显示宽（建议 477.6；缩一点，左沿不压第三页的 WHY 卡）


def op_cam(cx, x):
    """开头第一次停在 x 时、停留里第一个镜头关键帧的取景（同 check_revisits 的口径）。"""
    path = [p for p in cx.r.path if p["t"] < OPENING_END]
    stops = []
    for a, c in zip(path, path[1:]):
        if a["x"] == c["x"] and a["y"] == c["y"] and c["t"] > a["t"]:
            if stops and stops[-1][1] == a["t"] and stops[-1][2] == a["x"]:
                stops[-1][1] = c["t"]
            else:
                stops.append([a["t"], c["t"], a["x"], a["y"]])
    for t0, t1, sx, sy in stops:
        if sx == x and sy == YH and t1 - t0 >= 0.5:
            k = next((k for k in cx.cam.keys if t0 <= k["t"] <= t1), None)
            return tuple(L.cam_at(cx.cam.keys, k["t"] if k else t1))
    raise SystemExit(f"开头没有停在 {x} 的停留点")


def lines(prefix, rows, x, y0, step, size, color=NAVY):
    """便签上笔写的几行：rows = [(字, 起笔时刻, 写多久)]，坐标相对便签左上角。"""
    out = []
    for i, (s, t, d) in enumerate(rows):
        e = label(f"{prefix}{i + 1}", s, x, y0 + i * step, size, color, t)
        e["wipe"] = L.wipe(t, d)
        out.append(e)
    return out


def build(cx, t_end=630.0):
    cam, st = cx.cam, "l"
    f1, f2, f3 = op_cam(cx, S1), op_cam(cx, S2), op_cam(cx, S3)
    t_arr = cx.r.path[-1]["t"]                       # K 章的上坡走到 S1

    # ------------------------------------------------------------------ P40：邮件；你先问什么；我们的问法
    t = cx.slap(W.s("P40", "emails") - 0.45, L_)
    body = L.asset("ikl", "email-l")["spots"]["body"]
    lh = body["height"] / 2
    ke = EMAIL_W / 477.6                             # spots 按 477.6 显示宽给的
    hls = [hl(f"L-email-hl{i + 1}", body["at"][0] * ke, (body["at"][1] + i * lh + 4) * ke, (body["width"] - (60 if i == 0 else 0)) * ke, (lh - 8) * ke,
              W.s("P40", word) + 0.05) for i, word in enumerate(["update", "numbers"])]
    em, emb = cx.slap_sheet(st, "L-email", "ikl", "email-l", t, L_, width=EMAIL_W, rot=-1.5, gap=-15, children=hls,
                            tapes=[L.tape("cream", 170, -10, 110, -3)])
    t0 = W.s("P40", "update") - 0.3
    cx.point(t0, t0 + 1.35, L_, "pointer")
    cx.act("think", L_, W.s("P40", "What") - 0.1, W.s("P40", "I'd") - 0.15)
    t = cx.slap(W.s("P40", "I'd") - 0.15, R_, d=0.55)
    sw = 400
    sh = sw * 258 / 448
    sx0, sy0 = S1 + 110, YH - 118 - sh
    ask = lines("L-ask-", [("Who’s going to use", W.s("P40", "Who's"), 0.6), ("this page tomorrow,", W.s("P40", "this", after=597.5), 0.6),
                           ("and what do they need", W.s("P40", "and", after=599), 0.6), ("to decide?", W.s("P40", "to", after=599.9), 0.3)],
                22, 48, 40, 29)
    note = sticky("L-ask", sx0, sy0, sw, title="ASK FIRST", paper="wide", rot=1.5, t=t, kids=ask)
    cx.put(st, note, (sx0, sy0, sx0 + sw, sy0 + sh), t)
    T1 = 600.45                                      # 最后一行 “to decide?” 写完
    cx.point(t + 0.27, T1, R_, "pen")

    # ------------------------------------------------------------------ P41：Altman 第 5 节；拖着的小事；几分钟、几个 token
    t2 = 602.15
    cx.walk(S2, T1 + 0.05, t2, facing=R_)
    t0 = t2 + 0.02
    pointer_up(cx, t0, R_, 1.0)
    ti, tib = up_card(cx, st, "L-altman-title", "sources", "altman-title", t0, R_, (S2, YH), right_of_tip=120, lift=14, rot=-1, width=560)
    t = cx.slap(r3(t0 + 1.03), R_)
    ka = 600 / 520                                   # spots 按 520 显示宽给的
    a5 = []
    for i, (key, tt) in enumerate([("heading", t + 0.35), ("first_sentence", W.s("P41", "Try") + 0.05)]):
        bx, by, bw, bh = L.asset("sources", "altman")["spots"][key]["box"]
        a5.append(hl(f"L-altman-hl{i + 1}", bx * ka, by * ka, bw * ka, bh * ka, tt))
    al, alb = cx.slap_sheet(st, "L-altman", "sources", "altman", t, R_, width=600, rot=1, children=a5,
                            tapes=[L.tape("cream", 240, -10, 110, 3)])
    t0 = W.s("P41", "Try") - 0.3
    cx.point(t0, t0 + 1.4, R_, "pointer")
    cx.act("think", R_, W.s("P41", "one", after=605) - 0.15, W.s("P41", "A", after=607.5) - 0.35)
    t0 = W.s("P41", "A", after=607.5) - 0.3
    T2 = 610.7
    pointer_up(cx, t0, L_, T2 - t0)
    tk = L.asset("ikl", "cost-receipt")["spots"]["tick"]["at"]
    tick = L.path("L-receipt-tick", tk[0] - 18, tk[1] - 30, 44, 40, [L.stroke("M 4 20 L 16 34 L 40 4", CORAL, 5, t=W.s("P41", "tokens.") - 0.05, dur=0.25)],
                  show=L.show(W.s("P41", "tokens.") - 0.05))
    rc, rcb = up_card(cx, st, "L-receipt", "ikl", "cost-receipt", t0, L_, (S2, YH), right_of_tip=120, lift=14, rot=-2, kids=[tick])

    # ------------------------------------------------------------------ P42：另一项决定；看、查、再决定；片尾一行
    t_s3 = 615.0
    cx.walk(S3, T2 + 0.05, t_s3, facing=R_)
    t = cx.slap(t_s3 + 0.02, R_, d=0.55)
    sx0, sy0 = S3 + 110, YH - 118 - sh
    t_chk = W.s("P42", "check")
    steps = lines("L-step-", [("1  Look at what comes back", t + 0.33, 0.5), ("2  Check it", t_chk + 0.03, 0.3),
                              ("3  Decide how much", W.s("P42", "decide"), 0.6)], 22, 52, 42, 25)
    s4 = label("L-step-4", "to hand over", 22 + 30, 52 + 3 * 42, 25, NAVY, W.s("P42", "of") - 0.1)   # 第三步太长，折成两行写
    s4["wipe"] = L.wipe(W.s("P42", "of") - 0.1, 0.5)
    steps.append(s4)
    big = L.path("L-step-check", 196, 82, 80, 64, [L.stroke("M 6 34 L 28 58 L 74 6", GREEN, 8, t=t_chk + 0.38, dur=0.22)], show=L.show(t_chk + 0.38))
    note3 = sticky("L-steps", sx0, sy0, sw, title="THEN", paper="wide", rot=-1, t=t, kids=steps + [big])
    cx.put(st, note3, (sx0, sy0, sx0 + sw, sy0 + sh), t)
    cx.sound(t_chk + 0.45, "pop-hi", 0.3)
    t_pen_end = W.e("P42", "over.") - 1.2
    cx.point(t + 0.27, t_pen_end, R_, "pen")
    t = cx.slap(W.e("P42", "over.") - 0.55, L_)
    fw, fh, fdx, fdy, fcw, fch, _ = L.sheet_box("ikl", "final-card")
    fc, fcb = cx.slap_sheet(st, "L-final", "ikl", "final-card", t, L_, top=YH - 310, rot=-0.8,
                            tapes=[L.tape("cream", 90, -10, 120, -4), L.tape("cream", fw - 220, -10, 120, 3)])
    t_p = r3(t - 0.3 + 0.8)
    cx.act("present", L_, t_p, t_p + 0.9)
    t_hold = r3(t_p + 0.7)                          # 从拍卡起约 1.3 秒推近片尾卡，再完全定住
    t_wave = r3(t_hold + 5.0)
    cx.act("idle", L_, t_p + 0.9, t_wave)
    cx.act("wave", R_, t_wave, 629.9)
    cx.act("idle", R_, 629.9, t_end)

    # ------------------------------------------------------------------ 镜头
    cam.beats(t_arr, T1 + 0.05, f1,
              [(588.4, -30, 10, 0.01), (589.5, -60, 10, 0.02), (590.7, -90, 0, 0.04), (592.3, -70, -10, 0.04), (593.7, -40, 0, 0.04),
               (595.0, 0, 0, 0.04), (596.2, 80, 10, 0.04), (597.5, 110, 0, 0.06), (599.0, 110, 10, 0.06)], move=0.8)
    cam.beats(t2, T2 + 0.05, f2,
              [(602.2, 140, 0, 0.0), (603.1, 280, -10, 0.0), (604.0, 420, -20, 0.0), (605.0, 440, -20, 0.0), (606.0, 400, -10, 0.0),
               (607.0, 370, -30, 0.0), (607.95, 360, -60, 0.015), (609.3, 350, -40, 0.03)], move=0.8)
    t_fc = t                                            # 片尾卡拍上的时刻
    cam.beats(t_s3, r3(t_fc - 0.2), f3, [(t_s3 + 0.1, 30, 0, 0.01), (615.9, 50, -10, 0.03), (617.2, 30, 0, 0.035), (618.5, -60, 60, 0.035)], move=0.8)
    fb = L.frame_box((fcb[0] - 30, fcb[1] - 20, fcb[2] + 30, fcb[3] + 10), zig=(S3, YH), s_max=1.25)
    y_mid = (min(fcb[1] - 20, YH - L.ZIG_TOP) + YH) / 2              # 卡片顶到脚底的中线放在画面正中偏上（此时没有字幕，屏幕 y≈340）
    f_fin = (fb[0], r3(y_mid + (360 - 340) / fb[2]), fb[2])
    cam.hold(t_hold, t_wave, f_fin, still=True)        # 片尾一行：完全定住 5 秒
    P = ((fcb[0] + fcb[2]) / 2, (fcb[1] + fcb[3]) / 2)
    sp0 = L.to_screen(f_fin, *P)
    sp1 = L.to_screen(FULL_VIEW, *P)

    def pull(u):
        e = L.smootherstep(u)
        s = f_fin[2] * (FULL_VIEW[2] / f_fin[2]) ** e
        sx, sy = sp0[0] + (sp1[0] - sp0[0]) * e, sp0[1] + (sp1[1] - sp0[1]) * e
        return (P[0] - (sx - 640) / s, P[1] - (sy - 360) / s, s)

    cam.curve(t_wave, t_end, pull)
    return {"S3": S3}
