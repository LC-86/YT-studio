"""G 章（P22 末–P26，322.7–370.75）：看懂和愿意买，各用什么检验。

P22 末句“你还得有办法判断改了有没有用”：从 HS_R 走回 HS_L，拍上五秒秒表；举高教鞭把标题换成 5 秒测试用的那版。
P23：从页面完整显示（326.8）起镜头定住五秒（全片两处允许完全静止之一），秒表走一圈。
P24：小炸把牛皮纸盖下来（cover），在纸上写三个问题；左上点出计时牌 “Did they understand?”。
P25：走到 HS_R，拍上拟议的 A/B 测试卡；新版旁绿勾；圈两格 “No results reported”。
P26：走到 G，在任务卡上补写两项检查；随后一路走回 HS_L（H 章 P27 从那里开始）。
"""

import b13_lib as L
from b13_e import (YH, HS_L, HS_R, G, HP_X, HP_Y, HP_K, UP, F_HSL, F_HSR, F_G, hp, hp_box, headline, pointer_up, ring, frames)
from b13_d import label
from b13_lib import L_, R_, W, NAVY, CORAL, GREEN, MUTED, r3

TIMER = {}


def build(cx, t_end=370.75):
    cam, st = cx.cam, "home"

    # ------------------------------------------------------------------ P22 末：回 HS_L，拍上秒表，换 5 秒测试用的标题
    cx.walk(HS_L, 322.5, 325.4, facing=L_)              # 1106 像素 2.9 秒，按步子走
    t = cx.slap(325.42, L_, d=0.55)
    sw_k = 289.6 / 362
    hand = L.image("G-sw-hand", L.FULL + "homepage/stopwatch-hand.png", 56.8, 100.8, 176)
    t5 = 326.8                     # 页面完整显示
    hand["rotate"] = {"keys": [{"t": t5, "v": 0}, {"t": t5 + 5.0, "v": 360}]}
    e, swb = cx.slap_sheet(st, "G-stopwatch", "homepage", "stopwatch", t, L_, rot=-3, children=[hand], gap=10)
    t0 = 326.0
    pointer_up(cx, t0, R_, 1.3)
    cx.put(st, headline("G-hl-5s", "hl-5s", t0 + 0.3), hp_box("headline_band"), t0 + 0.3)
    f5 = L.frame_box((swb[0] - 30, HP_Y - 10, HP_X + 852.48 + 20, YH - 5), zig=(HS_L, YH), s_max=1.0)
    ox, oy, oz = (f5[0] - F_HSL[0]) * F_HSL[2], (f5[1] - F_HSL[1]) * F_HSL[2], f5[2] / F_HSL[2] - 1
    cam.beats(325.4, t0 + 0.05, F_HSL, [])
    cam.hold(t5, t5 + 5.0, f5, still=True)          # 五秒首页：完全定住

    # ------------------------------------------------------------------ P24：盖上牛皮纸，写三个问题
    tcov = t5 + 5.0 - 0.5
    cx.act("cover", R_, tcov, tcov + 1.1)
    fx, fy = HP_X - 80 * HP_K, HP_Y - 44 * HP_K
    flap = frames("G-flap", L.FULL + "homepage/flap-close/f-%03d.png", fx, fy, 1224 * HP_K, tcov, count=15)
    flap["show"] = L.show(tcov)
    cx.put(st, flap, (fx + 76 * HP_K, fy + 40 * HP_K, fx + (76 + 1072) * HP_K, fy + (40 + 692) * HP_K), tcov + 0.3)
    wa = (fx + 166 * HP_K, fy + 130 * HP_K)
    tp = W.s("P24", "what") - 0.3
    cx.point(tp, W.e("P24", "it", after=335.9) + 0.25, R_, "pen")
    for i, (s, word) in enumerate([("What does it do?", "product"), ("Who's it for?", "Who's"), ("Why choose it?", "Why")]):
        tw = W.s("P24", word) + 0.05
        q = label(f"G-q{i + 1}", s, wa[0] + 20, wa[1] + 150 + i * 78, 40, NAVY, tw)
        q["wipe"] = L.wipe(tw, 0.55)
        cx.put(st, q, (wa[0] + 20, wa[1] + 146 + i * 78, wa[0] + 420, wa[1] + 196 + i * 78), tw)
    # “how clearly the page gets its point across”：左上点出计时牌（正面 Did they understand?，P27 翻面）
    t0 = W.s("P24", "how") - 0.35
    pointer_up(cx, t0, L_, 1.3)
    tx, ty = L.tip((HS_L, YH), L_, L.UP_TIP)
    tk = 388 * HP_K / 485
    lw, lh = 388 * HP_K, 220 * tk
    lx, ly = tx + 120 - lw, ty - 14 - lh
    lab = frames("G-timer", L.FULL + "homepage/timer-label/f-%03d.png", lx, ly, 388 * HP_K, 999.0, count=14)
    lab.update({"wipe": L.wipe(t0 + 0.3, 0.45), "show": L.show(t0 + 0.3), "rotate": -2})
    cx.put(st, lab, (lx + 44 * tk, ly + 26 * tk, lx + 344 * tk, ly + 150 * tk), t0 + 0.3)
    TIMER["el"] = lab
    cam.beats(t5 + 5.0, 343.25, f5, [(332.6, -40, 10, 0.02), (334.2, -10, 20, 0.04), (335.8, -50, 30, 0.04), (337.4, -30, 0, 0.0),
                                     (338.9, -120, -20, 0.0), (340.4, -150, -40, 0.02), (342.0, -90, -10, 0.0)], move=1.0)

    # ------------------------------------------------------------------ P25：A/B 测试（拟议的，没有结果）
    cx.walk(HS_R, 343.25, 346.25, facing=R_)
    t = cx.slap(346.28, R_)
    e, ab = cx.slap_sheet(st, "G-ab", "homepage", "ab-test", t, R_, feet=(HS_R, YH), gap=30, rot=-1, tapes=[L.tape("cream", 280, -12, 110, 3)])
    k = 1.0
    cc = L.spot("homepage", "ab-test", "check_center")
    t0 = W.s("P25", "new") - 0.35
    cx.point(t0, t0 + 1.1, R_, "pointer")
    ck = L.image("G-ab-check", L.FULL + "homepage/ab-check.png", e["x"] + cc["x"] - 74.8, e["y"] + cc["y"] - 68.8, 149.6)
    ck.update({"show": L.show(t0 + 0.3), "scale": {"keys": [{"t": r3(t0 + 0.3), "v": 0.4}, {"t": r3(t0 + 0.5), "v": 1.1}, {"t": r3(t0 + 0.62), "v": 1}]}})
    cx.put(st, ck, (e["x"] + cc["x"] - 50, e["y"] + cc["y"] - 50, e["x"] + cc["x"] + 50, e["y"] + cc["y"] + 50), t0 + 0.3)
    cx.act("shrug", R_, W.s("P25", "may") - 0.1, W.e("P25", "winner") + 0.2)
    for i, key in enumerate(["orders_old", "orders_new"]):
        r = L.spot("homepage", "ab-test", key)
        tw = W.s("P25", "results") + 0.05 + i * 0.5
        cx.put(st, ring(f"G-ab-ring{i}", (e["x"] + r["x"] + r["w"] / 2, e["y"] + r["y"] + r["h"] / 2), r["w"] / 2 + 14, r["h"] / 2 + 10, tw, 41 + i, dur=0.45))
    t0 = W.s("P25", "results") - 0.3
    cx.point(t0, t0 + 1.4, R_, "pointer")
    fab = L.frame_box((ab[0] - 330, ab[1] - 40, ab[2] + 30, YH - 5), zig=(HS_R, YH), s_max=1.0)
    ax_, ay_, az_ = (fab[0] - F_HSR[0]) * F_HSR[2], (fab[1] - F_HSR[1]) * F_HSR[2], fab[2] / F_HSR[2] - 1
    cam.beats(346.25, 358.8, F_HSR, [(346.6, min(150, ax_), ay_ * 0.5, 0), (348.2, ax_, ay_, az_ * 0.5), (349.7, ax_ + 40, ay_ - 20, az_),
                                     (351.3, ax_ - 20, ay_, az_ * 0.5), (352.8, ax_ - 60, ay_ + 10, az_ * 0.5), (354.5, ax_, ay_ - 10, az_),
                                     (356.4, ax_ - 30, ay_ + 20, az_), (357.7, ax_ + 10, ay_ + 20, az_)], move=1.0)

    # ------------------------------------------------------------------ P26：把两项检查写进任务卡（G）
    cx.walk(G, 358.9, 362.5, facing=R_)
    a = [el for el in cx.st["ef"].elements if el.get("id") == "P17-assignment"][0]
    blank = L.spot("ef", "assignment", "blank_lines")
    bx0 = a["x"] + blank["point"][0]
    for i, (s, word, dt) in enumerate([("+ 5-second test: did they get it?", "understanding", -0.65), ("+ A/B test: share who buy", "measure", -0.6)]):
        tw = W.s("P26", word) + dt
        cx.point(tw - 0.2, tw + 0.9, R_, "pen")
        by = a["y"] + blank["baselines"][1 + i]
        w_ = label(f"G-assign-{i + 1}", s, bx0, by - 27, 22, CORAL, tw)
        w_["wipe"] = L.wipe(tw, 0.8)
        cx.put("ef", w_, (bx0, by - 29, bx0 + 380, by + 2), tw)
    fa = L.frame_box((G - 110, a["y"] + 20, a["x"] + 520, YH - 5), zig=(G, YH), s_max=1.0)
    gx, gy, gz = (fa[0] - F_G[0]) * F_G[2], (fa[1] - F_G[1]) * F_G[2], fa[2] / F_G[2] - 1
    cam.beats(362.5, 365.2, F_G, [(362.6, gx, gy, gz)], move=1.5)    # 推近读任务卡：1.5 秒缓推，不猛扎
    # “But how do you get a stranger to give you those five seconds…”：一路走回 HS_L
    cx.walk(HS_L, 365.25, 371.6, facing=L_)
    return {}
