"""K 章（P38–P39，550.9–587.5）：业余天文爱好者——说得清做到哪一步、还剩什么没定。

P38：K1（第三页正下方的下排）拍上 Gizmodo 报道题页（真实来源），点出作者署名；右上点出产品经理（Spain），右下拍上“没有望远镜”；
     走到 K2，左边拍上星图（示意），笔在右下压暗处写 126,000+ stars（依据见制作记录）。
P39：右边拍上三张工具签，圈 Claude Code；举高教鞭，扫描线扫过星图，上方点出光变曲线（示意），依次圈四个等间隔凹陷；
     右边拍上核对清单，笔逐项打勾；绿圈一个凹陷（one signal）；在星图上盖 PLANET CANDIDATE / FOLLOW-UP NEEDED 章；
     随后沿下排往左走、爬回第三页右边 6200（L 章）。
"""

import b13_lib as L
from b13_e import YH, up_card, pointer_up, ring
from b13_i import YL, seat, hl
from b13_j import K1
from b13_d import label
from b13_lib import L_, R_, W, CORAL, GREEN, r3

K2 = 9400
S1 = 6200                  # L 章第一站：开头 15.85 秒停过的位置
CREAM = "#fdf3dc"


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
    t0 = W.s("P38", "product") - 0.3
    pointer_up(cx, t0, R_, 1.2)
    e, pmb = up_card(cx, st, "K-pm", "ikl", "pm", t0, R_, (K1, YL), right_of_tip=120, rot=2)
    cx.act("shrug", R_, W.s("P38", "no") - 0.1, W.e("P38", "astronomy") - 0.05)
    t = cx.slap(W.s("P38", "telescope") - 0.3, R_)
    nt, ntb = cx.slap_sheet(st, "K-no-telescope", "ikl", "no-telescope", t, R_, rot=-2)
    cx.walk(K2, 559.75, 562.1, facing=L_)
    t = cx.slap(562.15, L_)
    sf, sfb = cx.slap_sheet(st, "K-starfield", "ikl", "starfield", t, L_, rot=0.6,
                            tapes=[L.tape("cream", 50, -10, 100, -4), L.tape("cream", 450, -10, 100, 5)])
    na = L.asset("ikl", "starfield")["spots"]["number_area"]
    t0 = W.s("P38", "thousand") - 0.3
    cx.point(t0, t0 + 1.2, L_, "pen")
    nx, ny = sf["x"] + na["at"][0] - 24, sf["y"] + na["at"][1] + 16
    n_lab = label("K-126k", "126,000+ stars", nx, ny, 32, CREAM, t0 + 0.25)
    n_lab["wipe"] = L.wipe(t0 + 0.25, 0.6)
    cx.put(st, n_lab, (nx, ny - 2, nx + na["width"] - 10, ny + 40), t0 + 0.25)

    # ------------------------------------------------------------------ P39：工具、扫描、光变曲线、自己核对、候选
    t = cx.slap(W.s("P39", "several") - 0.2, R_)
    tags = {}
    for i, (name, rot) in enumerate([("tool-jev", -3), ("tool-claude-code", 2), ("tool-codex", -1)]):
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
    lc, lcb = up_card(cx, st, "K-lightcurve", "ikl", "lightcurve", t_lc, L_, (K2, YL), right_of_tip=460, lift=130, rot=-0.8)   # 往右多伸出：L 章结尾从 S3 看过来，卡在字幕带右边之外
    dips = L.asset("ikl", "lightcurve")["spots"]
    for k in range(1, 5):
        d = dips[f"dip_{k}"]
        cx.put(st, ring(f"K-dip{k}", (lc["x"] + d["at"][0], lc["y"] + d["at"][1]), d["radius"] + 8, d["radius"] + 8,
                        W.s("P39", "regular") - 0.1 + (k - 1) * 0.18, 82 + k, w=4, dur=0.22))
    t = cx.slap(W.s("P39", "chose") - 0.3, R_, d=0.55)
    ck, ckb = cx.slap_sheet(st, "K-checklist", "ikl", "checklist", t, R_, rot=1.5, tapes=[L.tape("kraft", 140, -10, 90, -4)])
    cx.point(t + 0.3 - 0.3 + 0.6, W.s("P39", "candidates") + 0.4, R_, "pen")
    for i, word in enumerate(["tests", "candidates"]):
        bxy = L.asset("ikl", "checklist")["spots"][f"box_{i + 1}"]["at"]
        cxk, cyk = ck["x"] + bxy[0], ck["y"] + bxy[1]
        tw = W.s("P39", word) + 0.05
        cx.put(st, L.path(f"K-tick{i + 1}", cxk - 18, cyk - 26, 44, 40, [L.stroke("M 4 20 L 16 34 L 40 4", GREEN, 6, t=tw, dur=0.25)], show=L.show(tw)))
    t0 = W.s("P39", "One", after=575) - 0.3
    pointer_up(cx, t0, L_, 1.1)
    d = dips["dip_3"]
    cx.put(st, ring("K-dip-one", (lc["x"] + d["at"][0], lc["y"] + d["at"][1]), d["radius"] + 18, d["radius"] + 18, t0 + 0.3, 89, color=GREEN, w=6))
    t = cx.slap(W.s("P39", "planet") - 0.6, L_)
    w, h, dx, dy, cw, ch, _ = L.sheet_box("main", "stamp-candidate-coral")
    sx0 = sfb[2] - cw - 14
    stamp = L.image("K-stamp", L.FULL + "main/stamp-candidate-coral.png", sx0, sfb[1] + 24, w)   # 深色星图上藏青看不见，用珊瑚红
    stamp.update(L.slapped(t, rot1=-6, s0=1.3))
    cx.put(st, stamp, (sx0, sfb[1] + 24, sx0 + cw, sfb[1] + 24 + ch), t)

    # ------------------------------------------------------------------ 回第三页：沿下排往左，在 A0 爬上去
    tw0 = r3(t + 0.55)
    cx.walk_pts([(7400, YL), (S1, YH)], tw0, 588.2, L_)

    # ------------------------------------------------------------------ 镜头
    k1 = seat(L.frame_box((gb[0] - 40, pmb[1] - 30, max(pmb[2], ntb[2]) + 40, YL - 10), zig=(K1, YL), s_max=1.0))
    cam.beats(551.4, 559.75, k1, [(551.6, -60, -20, 0.03), (552.4, -90, -30, 0.05), (553.9, 30, -50, 0.06), (555.8, -10, -10, 0.07),
                                  (557.4, 50, 10, 0.08), (558.6, 90, 30, 0.09)], move=0.8)
    k2 = seat(L.frame_box((sfb[0] - 40, lcb[1] - 30, ckb[2] + 30, YL - 10), zig=(K2, YL), s_max=1.0))
    cam.beats(562.1, tw0, k2, [(562.3, -60, 30, 0.04), (564.3, -80, 60, 0.1), (566.4, 40, 50, 0.1), (567.8, 90, 40, 0.11),
                               (569.0, -30, -20, 0.1), (570.5, -60, -80, 0.1), (571.8, 0, -20, 0.1), (572.9, 90, 30, 0.11),
                               (574.4, 60, 40, 0.12), (575.6, -40, -50, 0.12), (577.0, -20, -20, 0.12), (578.2, -40, 0, 0.12)], move=0.8)
    cam.via(584.0, (6600, 2350, 0.45))                # 往左走、上坡：拉远看见第三页
    return {"K2": K2}
