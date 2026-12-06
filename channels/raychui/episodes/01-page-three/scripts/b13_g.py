"""G 章（P22 末–P26，322.7–370.75）：看懂和愿意买，各用什么检验。

P22 末句“你还得有办法判断改了有没有用”：小炸在 HS_L 揭掉左边的客服卡、评论卡，拍上五秒秒表；举高教鞭把标题换成 5 秒测试用的那版，
     页边的 Why are sales down? 和气泡圈同时揭掉（“第一次来”的页面上不留我们的批注）。
P23：从页面完整显示（326.8）起镜头定住五秒（全片两处允许完全静止之一），秒表走一圈；遮纸在秒表走完后（331.85）才盖。
P24：小炸把牛皮纸盖下来（cover），在纸上写三个问题；左上点出计时牌 “Did they understand?”（挂在秒表上方，不压秒表）。
P25：走到 HS_R，先揭掉 E/F 章留在那里的化验单、止痛药、周报卡，再拍上拟议的 A/B 测试卡（缩到放得下，不压景深板）；
     新版旁绿勾；圈两格 “No results reported”。
P26：走到 G，在任务卡上补写两项检查；镜头在任务卡上多留 2.5 秒（小炸先在画内往左走），再跟着他一路走回 HS_L（H 章 P27 从那里开始）。

v2 回访规则：HS_L、HS_R、G 都是首访停留点，新的停留（迈步收回后）开始的那一刻镜头必须正好在首访取景（F_HSL / F_HSR / F_G）上。
"""

import b13_lib as L
from b13_e import (YH, HS_L, HS_R, G, HP_X, HP_Y, HP_K, UP, F_HSL, F_HSR, F_G, hp, hp_box, headline, blank_band, pointer_up, ring, frames,
                   fidget, sway, peel)
from b13_d import label
from b13_lib import L_, R_, W, NAVY, CORAL, GREEN, MUTED, r3

TIMER = {}


G_END = 372.6        # 小炸回到 HS_L 的时刻（H 章从这里接）


def _el(cx, sid, id_):
    return [e for e in cx.st[sid].elements if e.get("id") == id_][0]


def build(cx, t_end=370.75):
    cam, st = cx.cam, "home"

    # ------------------------------------------------------------------ P22 末：回 HS_L，拍上秒表，换 5 秒测试用的标题
    # v3：小炸 F 章末从 HS_R 走回 HS_L（325.1 到站）
    for id_ in ("P20-chat", "P21-chat-cut", "P20-reviews"):      # v2：先揭掉左边的旧卡，秒表贴在干净的纸面上
        peel(_el(cx, st, id_), 325.05)
    t = cx.slap(325.42, L_, d=0.55)
    sw_k = 289.6 / 362
    hand = L.image("G-sw-hand", L.FULL + "homepage/stopwatch-hand.png", 56.8, 100.8, 176)
    t5 = 326.8                     # 页面完整显示
    hand["rotate"] = {"keys": [{"t": t5, "v": 0}, {"t": t5 + 5.0, "v": 360}]}
    e, swb = cx.slap_sheet(st, "G-stopwatch", "homepage", "stopwatch", t, L_, rot=-3, children=[hand], gap=10)
    t0 = 326.0
    pointer_up(cx, t0, R_, 1.3)
    blank_band(cx, st, "G-hl-5s", t0 + 0.05, 270)   # v2 盖纸换字
    for id_ in ("P14-why", "P22-bubble", "P22-magnifier"):   # v2：五秒首页是“第一次来”的视角，页上不留批注（v3 加放大镜）
        peel(_el(cx, st, id_), t0 + 0.05)
    cx.put(st, headline("G-hl-5s", "hl-5s", t0 + 0.35), hp_box("headline_band"), t0 + 0.35)
    f5 = L.frame_box((swb[0] - 30, HP_Y - 10, HP_X + 852.48 + 20, YH - 5), zig=(HS_L, YH), s_max=1.0)
    ox, oy, oz = (f5[0] - F_HSL[0]) * F_HSL[2], (f5[1] - F_HSL[1]) * F_HSL[2], f5[2] / F_HSL[2] - 1
    cam.beats(325.4, t0 + 0.05, F_HSL, [])
    cam.hold(t5, t5 + 5.0, f5, still=True)          # 五秒首页：完全定住

    # ------------------------------------------------------------------ P24：盖上牛皮纸，写三个问题
    tcov = t5 + 5.0 + 0.05          # v2：秒表走完（331.8）才盖，页面完整可读满 5 秒
    cx.act("cover", R_, tcov, tcov + 0.7)
    # 盖完迈一步收回（拆开长站）；同时镜头从五秒取景缓缓退回 F_HSL，收回那一刻正好在 F_HSL（回访规则）
    tf1 = tcov + 0.75
    fidget(cx, tf1, -70)
    cam.hold(t5 + 5.0, tf1 + 0.8, f5, F_HSL)
    fx, fy = HP_X - 80 * HP_K, HP_Y - 44 * HP_K
    flap = frames("G-flap", L.FULL + "homepage/flap-close/f-%03d.png", fx, fy, 1224 * HP_K, tcov, count=15)
    flap["show"] = L.show(tcov)
    cx.put(st, flap, (fx + 76 * HP_K, fy + 40 * HP_K, fx + (76 + 1072) * HP_K, fy + (40 + 692) * HP_K), tcov + 0.3)
    wa = (fx + 166 * HP_K, fy + 130 * HP_K)
    tp = max(W.s("P24", "what") - 0.3, tf1 + 0.85)
    t_pen1 = W.e("P24", "it", after=335.9) + 0.25
    cx.point(tp, t_pen1, R_, "pen")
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
    lx, ly = tx + 120 - lw, min(ty - 14 - lh, swb[1] - 12 - 150 * tk)   # v2：挂在秒表上方，不压秒表
    lab = frames("G-timer", L.FULL + "homepage/timer-label/f-%03d.png", lx, ly, 388 * HP_K, 999.0, count=14)
    lab.update({"wipe": L.wipe(t0 + 0.3, 0.45), "show": L.show(t0 + 0.3), "rotate": -2})
    cx.put(st, lab, (lx + 44 * tk, ly + 26 * tk, lx + 344 * tk, ly + 150 * tk), t0 + 0.3)
    TIMER["el"] = lab
    # 写三问时镜头在 F_HSL 上缓摆；写完再迈一步收回（收回时正好在 F_HSL），然后往左上看计时牌
    tf2 = t_pen1 + 0.05
    sway(cam, tf1 + 0.8, tf2 + 0.8, F_HSL, 12)
    fidget(cx, tf2, -70)
    cam.beats(tf2 + 0.8, 343.25, F_HSL, [(338.4, -30, 10, 0.0), (340.9, -90, -20, 0.018), (342.1, -60, -10, 0.018)], move=1.0)

    # ------------------------------------------------------------------ P25：A/B 测试（拟议的，没有结果）
    cx.walk(HS_R, 343.25, 346.25, facing=R_)
    # v2：E/F 章留在 HS_R 右边的化验单、高亮、止痛药、周报卡先揭掉，A/B 卡贴在干净的墙上（v1 被它们压住大半）
    for id_ in ("P15-lab", "P15-hl", "P15-painkiller", "P19-week", "P19-v5"):
        peel(_el(cx, "ef", id_), 345.95)
    t = cx.slap(346.28, R_)
    AB_W = 600                                         # 卡面宽约 556：右缘停在景深板左边（v1 777.6，伸进景深板底下）
    s_ab = AB_W / L.asset("homepage", "ab-test")["display_width"]
    e, ab = cx.slap_sheet(st, "G-ab", "homepage", "ab-test", t, R_, feet=(HS_R, YH), gap=30, rot=-1, width=AB_W,
                          tapes=[L.tape("cream", 280 * s_ab, -12, 110 * s_ab, 3)])
    cc = L.spot("homepage", "ab-test", "check_center")
    ccx, ccy = e["x"] + cc["x"] * s_ab, e["y"] + cc["y"] * s_ab
    # 迈一步收回（拆开 HS_R 的长站）：收回的 348.8 镜头正好在 F_HSR
    tf3 = 348.0
    fidget(cx, tf3, -70)
    t0 = W.s("P25", "new") - 0.35
    cx.point(t0, t0 + 1.1, R_, "pointer")
    cw_ = 149.6 * s_ab
    ck = L.image("G-ab-check", L.FULL + "homepage/ab-check.png", ccx - 74.8 * s_ab, ccy - 68.8 * s_ab, cw_)
    ck.update({"show": L.show(t0 + 0.3), "scale": {"keys": [{"t": r3(t0 + 0.3), "v": 0.4}, {"t": r3(t0 + 0.5), "v": 1.1}, {"t": r3(t0 + 0.62), "v": 1}]}})
    cx.put(st, ck, (ccx - 40, ccy - 40, ccx + 40, ccy + 40), t0 + 0.3)
    cx.act("present", R_, t0 + 1.25, W.e("P25", "group.") + 0.1)    # “compare the share who buy in each group”
    cx.act("shrug", R_, W.s("P25", "may") - 0.1, W.e("P25", "winner") + 0.2)
    cx.act("nod", R_, W.s("P25", "proposed") - 0.1, W.e("P25", "test.") + 0.1)
    for i, key in enumerate(["orders_old", "orders_new"]):
        r = L.spot("homepage", "ab-test", key)
        rx, ry, rw, rh = (v * s_ab for v in (r["x"], r["y"], r["w"], r["h"]))
        tw = W.s("P25", "results") + 0.05 + i * 0.5
        cx.put(st, ring(f"G-ab-ring{i}", (e["x"] + rx + rw / 2, e["y"] + ry + rh / 2), rw / 2 + 10, rh / 2 + 8, tw, 41 + i, dur=0.45))
    t0 = W.s("P25", "results") - 0.3
    cx.point(t0, t0 + 1.4, R_, "pointer")
    fab = L.frame_box((HS_R - 90, ab[1] - 30, ab[2] + 30, YH - 5), zig=(HS_R, YH), s_max=1.05)
    ax_, ay_, az_ = (fab[0] - F_HSR[0]) * F_HSR[2], (fab[1] - F_HSR[1]) * F_HSR[2], fab[2] / F_HSR[2] - 1
    sway(cam, 346.25, tf3 + 0.8, F_HSR, 30)
    tw0 = 358.3                                       # 走向 G
    # 推近分两步（教鞭指新版、摊手比两组），每步约 15%，不一下扎进去
    hz = ((1 + az_) ** 0.5) - 1
    cam.beats(tf3 + 0.8, tw0, F_HSR, [(tf3 + 0.95, ax_ * 0.5, ay_ * 0.5, hz), (350.3, ax_, ay_, az_), (352.7, ax_ - 20, ay_ + 10, az_),
                                      (354.6, ax_ + 10, ay_, az_), (356.8, ax_ - 10, ay_ + 20, az_)], move=1.2)

    # ------------------------------------------------------------------ P26：把两项检查写进任务卡（G）
    ta = 362.0
    cx.walk(G, tw0, ta, facing=R_)
    a = _el(cx, "ef", "P17-assignment")
    blank = L.spot("ef", "assignment", "blank_lines")
    bx0 = a["x"] + blank["point"][0]
    for i, (s, word, dt) in enumerate([("+ 5-second test: did they get it?", "understanding", -0.65), ("+ A/B test: share who buy", "and", 0.0)]):
        tw = W.s("P26", word, after=362.0) + dt
        cx.point(tw - 0.2, tw + 0.9, R_, "pen")
        by = a["y"] + blank["baselines"][1 + i]
        w_ = label(f"G-assign-{i + 1}", s, bx0, by - 27, 22, CORAL, tw)
        w_["wipe"] = L.wipe(tw, 0.8)
        cx.put("ef", w_, (bx0, by - 29, bx0 + 380, by + 2), tw)
    # v2：取景放宽到左边留出小炸往外走的路——他先在画内走，镜头在任务卡上多留到 367.7（两行写完后约 2.9 秒），再跟着走
    tl = 366.0
    t_hold = 367.7
    fa = L.frame_box((G - 810, 1500, a["x"] + 530, YH - 5), zig=(G, YH), s_max=1.0)   # 上沿留高：推近像推近，不往下平移
    gx, gy, gz = (fa[0] - F_G[0]) * F_G[2], (fa[1] - F_G[1]) * F_G[2], fa[2] / F_G[2] - 1
    cam.beats(ta, t_hold, F_G, [(ta + 0.15, gx, gy, gz)], move=1.5)    # 推近读任务卡：1.5 秒缓推，不猛扎
    # “But how do you get a stranger to give you those five seconds…”：一路走回 HS_L
    cx.walk(HS_L, tl, G_END, facing=L_)
    return {}
