"""K 章（P38–P39，550.9–591.35）：业余天文爱好者——说得清做到哪一步、还剩什么没定。

P38：K1（第三页正下方的下排）拍上 Gizmodo 报道题页（真实来源），点出作者署名；右上点出产品经理（Spain），右下拍上“没有望远镜”（两张一起留 2.5 秒）；
     走到 K2，左边拍上星图（示意），笔在右下压暗处写 126,000+ stars（依据见制作记录；写完镜头静住 3 秒）。
P39：右边拍上三张工具签（按审稿排 Claude Code / Jev / Codex），圈 Claude Code；举高教鞭，扫描线扫过星图，上方点出光变曲线（示意），
     依次圈四个凹陷、下面画一条等距刻度线（看得出“每隔一段”）；右边拍上核对清单，笔逐项打勾；绿圈一个凹陷（one signal）；
     在星图上盖 PLANET CANDIDATE / FOLLOW-UP NEEDED 章，镜头和小炸都不动，独留 4 秒；
     “the question that's still open”：耸肩，光变曲线上冒出一个问号；随后往左上走回第三页，镜头先拉远，
     问句 “what's causing that star to dim?” 说的时候画面里还是光变曲线、问号和印章（v1 配的是白纸）。
v2：K1、K2 各用一两次小挪步拆开长站（v1 在 K2 原地站 17 秒）。
v3：K2 不再“迈一步再收回”：工具、扫描、光变曲线在 K2 讲完，走到清单右边（K2R）贴清单、逐项打勾，再走回 K2 圈信号、盖章；
    星图往左挪 50（小炸头发不再压星图右缘）。
"""

import b13_lib as L
from b13_e import YH, up_card, pointer_up, ring, fidget
from b13_i import YL, seat, hl
from b13_j import K1
from b13_d import label
from b13_lib import L_, R_, W, CORAL, GREEN, r3

K2 = 9400
K2R = 10000                # v3：清单右边（头发不压清单）
S1 = 6200                  # L 章第一站：开头 15.85 秒停过的位置
CREAM = "#fdf3dc"
T_ARR_L = 591.35           # 走到 S1 的时刻：L 章邮件要在回答（ASK FIRST）出现前独留 4 秒


def build(cx, t_end=587.5):
    cam, st = cx.cam, "k"

    # ------------------------------------------------------------------ P38：报道、人、没有望远镜
    t = cx.slap(551.45, L_, d=0.55)
    gw = 540
    gz, gb = cx.slap_sheet(st, "K-gizmodo", "sources", "gizmodo", t, L_, width=gw, rot=-0.8,
                           tapes=[L.tape("cream", 60, -10, 110, -5), L.tape("cream", gw - 160, -10, 110, 4)])
    gk = gw / 620
    t0 = 552.05
    cx.point(t0, t0 + 0.95, L_, "pointer")
    bx, by, bw, bh = L.asset("sources", "gizmodo")["spots"]["byline"]["box"]
    cx.put(st, hl("K-byline-hl", gz["x"] + bx * gk, gz["y"] + by * gk, bw * gk, bh * gk, t0 + 0.25))
    fidget(cx, 553.05, 60, d=0.78)                                   # 拆开 K1 的站（v2）
    t0 = W.s("P38", "product") - 0.3
    pointer_up(cx, t0, R_, 1.2)
    e, pmb = up_card(cx, st, "K-pm", "ikl", "pm", t0, R_, (K1, YL), right_of_tip=120, rot=2)
    cx.act("shrug", R_, W.s("P38", "no") - 0.1, W.e("P38", "astronomy") - 0.05)
    t = cx.slap(W.e("P38", "astronomy"), R_, d=0.55)                # v2：提前 0.4 秒，两张卡一起留够 2.5 秒再走
    nt, ntb = cx.slap_sheet(st, "K-no-telescope", "ikl", "no-telescope", t, R_, rot=-2)
    t_k2 = 563.95
    cx.walk(K2, 561.6, t_k2, facing=L_)
    t = cx.slap(t_k2 + 0.05, L_, d=0.55)
    sf, sfb = cx.slap_sheet(st, "K-starfield", "ikl", "starfield", t, L_, rot=0.6, gap=50,
                            tapes=[L.tape("cream", 50, -10, 100, -4), L.tape("cream", 450, -10, 100, 5)])
    na = L.asset("ikl", "starfield")["spots"]["number_area"]
    t0 = t_k2 + 0.65
    cx.point(t0, t0 + 0.9, L_, "pen")
    nx, ny = sf["x"] + na["at"][0] - 24, sf["y"] + na["at"][1] + 16
    n_lab = label("K-126k", "126,000+ stars", nx, ny, 32, CREAM, t0 + 0.25)
    n_lab["wipe"] = L.wipe(t0 + 0.25, 0.6)
    cx.put(st, n_lab, (nx, ny - 2, nx + na["width"] - 10, ny + 40), t0 + 0.25)

    # ------------------------------------------------------------------ P39：工具、扫描、光变曲线、自己核对、候选
    t = cx.slap(W.s("P39", "several") - 0.2, R_, d=0.55)
    tags = {}
    for i, (name, rot) in enumerate([("tool-claude-code", -3), ("tool-jev", 2), ("tool-codex", -1)]):   # v2：照审稿的顺序
        w, h, dx, dy, cw, ch, _ = L.sheet_box("ikl", name)
        fx, fy = K2 + 110, YL - 118 - 3 * 62 + 8 + i * 62
        e, box = L.sheet(f"K-{name}", "ikl", name, fx - dx, fy - dy, None)
        e.update(L.slapped(t + i * 0.06, rot1=rot))
        cx.put(st, e, box, t + i * 0.06)
        tags[name] = box
    t0 = W.s("P39", "Claude") - 0.3
    cx.point(t0, t0 + 1.05, R_, "pointer")
    b_ = tags["tool-claude-code"]
    cx.put(st, ring("K-cc-ring", ((b_[0] + b_[2]) / 2, (b_[1] + b_[3]) / 2), (b_[2] - b_[0]) / 2 + 14, (b_[3] - b_[1]) / 2 + 10, t0 + 0.3, 81))
    t0 = t0 + 1.12
    pointer_up(cx, t0, L_, 2.25)
    sc = L.asset("ikl", "starfield")["spots"]["scan"]
    t_s0, t_s1 = t0 + 0.28, W.s("P39", "dimmed") + 0.4
    scan = L.image("K-scanline", L.FULL + "ikl/scanline.png", sf["x"] + sc["from"][0] - 32, sf["y"] + sc["from"][1], 64.0)
    scan.update({"translateX": {"keys": [{"t": r3(t_s0), "v": 0}, {"t": r3(t_s1), "v": sc["to"][0] - sc["from"][0]}]},
                 "show": [{"from": r3(t_s0), "to": r3(t_s1 + 0.05)}], "rotate": 0.6})
    cx.put(st, scan)
    t_lc = W.s("P39", "dimmed") - 0.3
    # v2：往上多提 60，卡下沿不再压住星图上沿（v1 压住，星图 + 126,000+ 读不满 3 秒）
    lc, lcb = up_card(cx, st, "K-lightcurve", "ikl", "lightcurve", t_lc, L_, (K2, YL), right_of_tip=460, lift=190, rot=-0.8)
    dips = L.asset("ikl", "lightcurve")["spots"]
    t_reg = W.s("P39", "regular") - 0.1
    for k in range(1, 5):
        d = dips[f"dip_{k}"]
        cx.put(st, ring(f"K-dip{k}", (lc["x"] + d["at"][0], lc["y"] + d["at"][1]), d["radius"] + 8, d["radius"] + 8,
                        t_reg + (k - 1) * 0.18, 82 + k, w=4, dur=0.22))
    # v2：四个凹陷下面一条等距刻度线（审稿“圈出周期性变暗”：看得出间隔一样）
    x0, x3 = dips["dip_1"]["at"][0], dips["dip_4"]["at"][0]
    gap = (x3 - x0) / 3
    ty = dips["dip_1"]["at"][1] + 40
    ticks = [L.stroke(f"M 10 20 L {x3 - x0 + 10:.1f} 20", CORAL, 3, t=t_reg + 0.75, dur=0.45)] + [
        L.stroke(f"M {10 + i * gap:.1f} 8 L {10 + i * gap:.1f} 30", CORAL, 3, t=t_reg + 0.75 + i * 0.12, dur=0.15) for i in range(4)]
    cx.put(st, L.path("K-dip-ticks", lc["x"] + x0 - 10, lc["y"] + ty - 20, x3 - x0 + 20, 40, ticks, show=L.show(t_reg + 0.75)))
    # v3：走到清单右边，朝左贴清单（位置同 v2：盖在工具签上），笔逐项打勾
    cx.walk(K2R, 571.4, 572.95, facing=R_)
    t = cx.slap(573.0, L_, d=0.55)
    ck, ckb = cx.slap_sheet(st, "K-checklist", "ikl", "checklist", t, L_, feet=(K2R, YL), gap=11, rot=1.5, tapes=[L.tape("kraft", 140, -10, 90, -4)])
    cx.point(t + 0.25, W.s("P39", "candidates") + 0.4, L_, "pen")
    for i, word in enumerate(["tests", "candidates"]):
        bxy = L.asset("ikl", "checklist")["spots"][f"box_{i + 1}"]["at"]
        cxk, cyk = ck["x"] + bxy[0], ck["y"] + bxy[1]
        tw = max(W.s("P39", word) + 0.05, t + 0.35)
        cx.put(st, L.path(f"K-tick{i + 1}", cxk - 18, cyk - 26, 44, 40, [L.stroke("M 4 20 L 16 34 L 40 4", GREEN, 6, t=tw, dur=0.25)], show=L.show(tw)))
    # v3：走回 K2，举高教鞭在光变曲线上绿圈一个凹陷（“promising”）
    cx.walk(K2, 574.95, 576.5, facing=L_)
    t0 = 576.55
    pointer_up(cx, t0, L_, 1.1)
    d = dips["dip_3"]
    cx.put(st, ring("K-dip-one", (lc["x"] + d["at"][0], lc["y"] + d["at"][1]), d["radius"] + 18, d["radius"] + 18, t0 + 0.3, 89, color=GREEN, w=6))
    # 印章：v2 提前到 “possible” 落下，镜头和小炸都不动，独留 4 秒（v1 落下 0.5 秒镜头就走）
    t = cx.slap(578.05, L_, d=0.55)
    w, h, dx, dy, cw, ch, _ = L.sheet_box("main", "stamp-candidate-coral")
    sx0 = sfb[2] - cw - 14
    stamp = L.image("K-stamp", L.FULL + "main/stamp-candidate-coral.png", sx0, sfb[1] + 24, w)   # 深色星图上藏青看不见，用珊瑚红
    stamp.update(L.slapped(t, rot1=-6, s0=1.3))
    cx.put(st, stamp, (sx0, sfb[1] + 24, sx0 + cw, sfb[1] + 24 + ch), t)
    # “right down to the question that's still open”：耸肩，光变曲线上冒出问号（还没定的那个问题）
    t_q = W.s("P39", "question") - 0.1
    cx.act("shrug", L_, 582.7, 583.35)
    qx, qy = lc["x"] + d["at"][0] + 40, lc["y"] + 34
    q = label("K-question", "?", qx, qy, 64, CORAL, t_q)
    q["wipe"] = L.wipe(t_q, 0.3)
    cx.put(st, q, (qx, qy - 4, qx + 40, qy + 70), t_q)

    # ------------------------------------------------------------------ 回第三页：往左上走到 S1
    tw0 = 583.4
    cx.walk_pts([(S1, YH)], tw0, T_ARR_L, L_)

    # ------------------------------------------------------------------ 镜头
    # v2：节拍少、慢（1.4–1.6 秒挪 30–40 画面像素，画面速度不到 60 px/s），卡片落下后都读得住
    k1 = seat(L.frame_box((gb[0] - 40, pmb[1] - 30, max(pmb[2], ntb[2]) + 40, YL - 10), zig=(K1, YL), s_max=1.0))
    cam.beats(551.4, 561.6, k1, [(551.6, -30, -10, 0.02), (553.9, 0, -40, 0.04), (556.6, 30, -30, 0.05)], move=1.4)
    k2 = seat(L.frame_box((sfb[0] - 40, lcb[1] - 30, ckb[2] + 30, YL - 10), zig=(K2, YL), s_max=1.0))
    # v3：小炸去清单右边时镜头往右带一点，回来再带回；印章落下（578.35）前停稳
    cam.beats(t_k2, tw0, k2, [(t_k2 + 0.15, -30, 20, 0.02), (568.9, -10, -10, 0.03), (571.5, 40, 0, 0.03),
                              (575.0, 0, -25, 0.04), (576.6, -15, -5, 0.04)], move=1.5)
    # 往左上走：先拉远，问句时画面里还有光变曲线、问号、印章；再跟着走到第三页
    cam.via(586.2, (8850, 2640, 0.62))               # 星图下沿在字幕带之上；上沿在会议室门底以下（v1 门和卡片在画顶露半截）
    cam.via(587.4, (7850, 2480, 0.55))               # 星图先移出字幕带右端，镜头再往上抬
    cam.via(588.4, (7300, 2160, 0.5))                 # “Back to page three”：第三页这一排开头的卡整张进画（v1 在画顶切半截）
    return {"K2": K2}
