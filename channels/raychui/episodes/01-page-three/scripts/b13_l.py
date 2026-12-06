"""L 章（P40–P42，587.5–623.3）：回到第三页——轮到你。

停的都是开头第一次来过的停留点（位置、到达时的镜头与开头完全一样）：
S1 = 6200（开头 15.85 s）：K 章一路走回来；左边拍上邮件（贴在第三页右侧，挨着那些数字，回答出现前独留 4 秒），教鞭点着两行涂黄；
     “What do you ask them first?” 想（留白）；右边拍上宽便签，笔写我们的问法。
S2 = 6860（开头 38.7 s）：举高教鞭点出 Altman 博客题页（真实截图），右边拍上第 5 节截段（真实截图），点着涂黄小标题和第一句；
     想（一件拖着的小事）；左上点出“first question”小票，打勾。
S1：回来揭掉邮件和 ASK FIRST，原处拍上 THEN 便签，笔写三步，“Check it” 打大绿勾（分量）。
S0 = 5960（开头第一个画面）：拍上片尾卡，盖在第三页下半（数字表上），镜头就是开头第一个画面——PAGE 3 标签、柱状图都在；
     独留 5 秒；挥手时镜头围着片尾卡缓缓拉远一点，停住收尾。最后一个词 620.23 结束，片长 623.3。
v1 片尾拉到整张画布（最后一帧一道细带、纸外露底），9.7 秒静音；v2 改为停在开头画面，静音约 3 秒。
"""

import b13_lib as L
from b13_c import sticky
from b13_d import label
from b13_e import YH, up_card, pointer_up, peel
from b13_i import hl
from b13_lib import L_, R_, W, NAVY, CORAL, GREEN, r3

S0, S1, S2 = 5960, 6200, 6860
DURATION = 623.3                          # 最后一个词 620.23 结束；片尾卡从 618.3 起独留 5 秒
FINAL_TOP = 1786                          # 片尾卡卡面上沿：柱状图下沿（约 1776）之下，盖住数字表
END_SCALE = 0.70                          # 片尾拉远到的缩放：围着片尾卡拉远到第三页左沿（4700）整张进画、四边仍是纸
OPENING_END = 72.0
EMAIL_W = 432                              # 邮件显示宽（建议 477.6；缩一点，左沿不压第三页的 WHY 卡）


def op_cam(cx, x, after=0.0):
    """开头停在 x（从 after 秒起第一次）时、停留里第一个镜头关键帧的取景（同 check_revisits 的口径）。"""
    path = [p for p in cx.r.path if p["t"] < OPENING_END]
    stops = []
    for a, c in zip(path, path[1:]):
        if a["x"] == c["x"] and a["y"] == c["y"] and c["t"] > a["t"]:
            if stops and stops[-1][1] == a["t"] and stops[-1][2] == a["x"]:
                stops[-1][1] = c["t"]
            else:
                stops.append([a["t"], c["t"], a["x"], a["y"]])
    for t0, t1, sx, sy in stops:
        if sx == x and sy == YH and t1 - t0 >= 0.5 and t0 >= after:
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


def build(cx, t_end=DURATION):
    cam, st = cx.cam, "l"
    # S0 用开头 22.15 s 那次停留的取景（同一站 5960；离 S1 的取景近，走过去镜头不用甩），落定后再拉远看全第三页
    f0, f1, f2 = op_cam(cx, S0, after=20.0), op_cam(cx, S1), op_cam(cx, S2)
    t_arr = cx.r.path[-1]["t"]                       # K 章走到 S1

    # ------------------------------------------------------------------ P40：邮件；你先问什么；我们的问法
    t = cx.slap(t_arr + 0.05, L_, d=0.55)
    body = L.asset("ikl", "email-l")["spots"]["body"]
    lh = body["height"] / 2
    ke = EMAIL_W / 477.6                             # spots 按 477.6 显示宽给的
    hls = [hl(f"L-email-hl{i + 1}", body["at"][0] * ke, (body["at"][1] + i * lh + 4) * ke, (body["width"] - (60 if i == 0 else 0)) * ke, (lh - 8) * ke,
              max(W.s("P40", word) + 0.05, t + 0.6 + i * 0.45)) for i, word in enumerate(["update", "numbers"])]
    em, emb = cx.slap_sheet(st, "L-email", "ikl", "email-l", t, L_, width=EMAIL_W, rot=-1.5, gap=-15, children=hls,
                            tapes=[L.tape("cream", 170, -10, 110, -3)])
    t0 = t + 0.3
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
    cx.point(t0, t0 + 0.9, R_, "pointer")                 # v2：点一下就收（v1 教鞭横在正文上 1.4 秒）
    cx.act("think", R_, W.s("P41", "one", after=605) - 0.15, W.s("P41", "A", after=607.5) - 0.35)
    t0 = W.s("P41", "A", after=607.5) - 0.3
    T2 = 610.7
    pointer_up(cx, t0, L_, T2 - t0)
    tk = L.asset("ikl", "cost-receipt")["spots"]["tick"]["at"]
    tick = L.path("L-receipt-tick", tk[0] - 18, tk[1] - 30, 44, 40, [L.stroke("M 4 20 L 16 34 L 40 4", CORAL, 5, t=W.s("P41", "tokens.") - 0.05, dur=0.25)],
                  show=L.show(W.s("P41", "tokens.") - 0.05))
    rc, rcb = up_card(cx, st, "L-receipt", "ikl", "cost-receipt", t0, L_, (S2, YH), right_of_tip=120, lift=14, rot=-2, kids=[tick])

    # ------------------------------------------------------------------ P42：另一项决定；看、查、再决定（回 S1，THEN 换下 ASK FIRST）
    t_s1 = 612.45
    cx.walk(S1, T2 + 0.05, t_s1, facing=L_)
    t = cx.slap(t_s1 + 0.05, R_, d=0.55)
    peel(note, t + 0.05)                             # THEN 原处换下 ASK FIRST，邮件也揭掉（P40 用完；片尾卡要盖第三页下半）
    peel(em, t + 0.15)
    t_chk = W.s("P42", "check")
    # 三步连着写完（第三步比口播早约 1 秒），大绿勾落在 “check it” 上；写完才走去拍片尾卡（片尾卡独留 5 秒，之后不再出新东西）
    t_l1 = W.s("P42", "Look")
    t_b = W.s("P42", "back,")
    steps = lines("L-step-", [("1  Look at what comes back", t_l1, 0.5), ("2  Check it", t_b + 0.1, 0.3),
                              ("3  Decide how much", t_b + 0.42, 0.28)], 22, 52, 42, 25)
    t_s4 = t_b + 0.7
    s4 = label("L-step-4", "to hand over", 22 + 30, 52 + 3 * 42, 25, NAVY, t_s4)   # 第三步太长，折成两行写
    s4["wipe"] = L.wipe(t_s4, 0.22)
    steps.append(s4)
    t_big = max(W.e("P42", "check") + 0.05, t_s4 + 0.25)              # “check it” 刚说完
    big = L.path("L-step-check", 196, 82, 80, 64, [L.stroke("M 6 34 L 28 58 L 74 6", GREEN, 8, t=t_big, dur=0.22)], show=L.show(t_big))
    note3 = sticky("L-steps", sx0, sy0, sw, title="THEN", paper="wide", rot=-1, t=t, kids=steps + [big])
    cx.put(st, note3, (sx0, sy0, sx0 + sw, sy0 + sh), t)
    cx.sound(t_big + 0.07, "pop-hi", 0.3)
    t_pen_end = r3(t_big + 0.3)
    cx.point(t_l1 - 0.25, t_pen_end, R_, "pen")

    # ------------------------------------------------------------------ 片尾：回开头第一个画面，片尾卡盖在第三页下半
    t_s0 = r3(t_pen_end + 1.05)                     # 240 px 走 1 秒：镜头从 S1 的取景移到 S0，不甩
    cx.walk(S0, t_pen_end + 0.05, t_s0, facing=L_)
    t = cx.slap(t_s0 + 0.02, L_, d=0.55)
    peel(note3, t)                                   # THEN 用完揭掉：片尾拉远时它会露半张在画面右沿
    fw, fh, fdx, fdy, fcw, fch, _ = L.sheet_box("ikl", "final-card")
    fc, fcb = cx.slap_sheet(st, "L-final", "ikl", "final-card", t, L_, top=FINAL_TOP, rot=-0.8,
                            tapes=[L.tape("cream", 90, -10, 120, -4), L.tape("cream", fw - 220, -10, 120, 3)])
    t_p = r3(t + 0.3)
    cx.act("present", L_, t_p, t_p + 0.9)
    t_wave = 620.0
    cx.act("idle", L_, t_p + 0.9, t_wave)
    cx.act("wave", R_, t_wave, 622.6)
    cx.act("idle", R_, 622.6, t_end)

    # ------------------------------------------------------------------ 镜头
    # v2：节拍少；邮件独留 4 秒、ASK FIRST、THEN 落下后都静住
    cam.beats(t_arr, T1 + 0.05, f1, [(t_arr + 0.15, -30, 10, 0.0), (595.9, 90, 0, 0.0)], move=1.2)
    # v2：三步移到题页和正文都在画内，然后静住让正文读满（v1 一直漂，正文只读得到 0.9 秒）；小票出来时往左让一点
    cam.beats(t2, T2 + 0.05, f2,
              [(602.2, 140, 0, 0.0), (603.1, 280, -10, 0.0), (604.0, 420, -20, 0.0), (607.6, 380, -20, 0.0)], move=0.8)
    cam.beats(t_s1, r3(t_pen_end + 0.05), f1, [(t_s1 + 0.1, 90, 0, 0.0)], move=0.9)
    assert t + 0.2 + 5.0 <= t_end, f"片尾卡独留不满 5 秒（落定约 {t + 0.2:.2f}）"   # 落纸后约 0.16 秒停稳
    # 到 S0：镜头就是开头第一个画面；片尾卡落定后静住，挥手时围着片尾卡缓缓拉远一点，停住收尾
    t_pull = 620.0                                     # 拉远 2.6 秒：片尾卡四角屏速不到 60 px/s，仍算读得住
    cam.hold(t_s0, t_pull, f0, still=True)
    P = ((fcb[0] + fcb[2]) / 2, (fcb[1] + fcb[3]) / 2)
    sp = L.to_screen(f0, *P)

    END_LEFT = 70                                      # v3：拉远时再往左带 70 画布像素，最后一帧 Q3 BUSINESS REVIEW 标题完整（开头不动）

    def ease(u, a=0.25):
        """匀加速、匀速、匀减速（v3：多了往左带，换成峰值低的缓动，片尾卡四角屏速仍不到 60 px/s）。"""
        vm = 1 / (1 - a)
        if u < a:
            return vm * u * u / (2 * a)
        if u > 1 - a:
            return 1 - vm * (1 - u) ** 2 / (2 * a)
        return vm * (u - a / 2)

    def pull(u):
        e = ease(u)
        s = f0[2] * (END_SCALE / f0[2]) ** e
        return (P[0] - (sp[0] - 640) / s - END_LEFT * e, P[1] - (sp[1] - 360) / s, s)

    t_pull_end = 622.6
    cam.curve(t_pull, t_pull_end, pull)
    cam.hold(t_pull_end, t_end, pull(1.0), still=True)
    return {"S0": S0}
