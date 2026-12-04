"""F 章（P18–P22，267.0–326.9）：先找原因，再看人们说了什么、做了什么。

P18–P19 在 G：转述的 Claude 答复贴在任务卡上方，依次圈受众、速度、追踪码（I 章回访这里看“网站变慢”）。
P19 末走回首页右侧 HS_R：一周改五版标题的卡压在止痛药上。
P20 走到 HS_L：客服对话（左下）、评论（左上）；举高教鞭在首页上画访问录像的鼠标轨迹、铺热力图。
P21：揭掉热力图；客服卡里那句原话剪下来，飞到标题位置，成了新标题（Illustration）。
P22：LIFT 六项分两组出现在首页上方，走到 HS_R 圈出右下角的客服气泡（分心的候选）。
"""

import b13_lib as L
from b13_e import (YH, HS_L, HS_R, G, G2, HP_X, HP_Y, HP_K, UP, F_HSL, F_HSR, F_G, hp, hp_box, headline, up_card, pointer_up, ring)
from b13_d import label
from b13_lib import L_, R_, W, NAVY, CORAL, MUTED, r3


def keys(pairs):
    return {"keys": [{"t": r3(t), "v": r3(v)} for t, v in pairs]}


REPLY = {}          # I 章回访 G2 用：答复卡元素、到达时的取景


def build(cx, t_end=326.9):
    cam, st = cx.cam, "ef"

    # ------------------------------------------------------------------ P18：转述的答复（在 G，任务卡上方）
    # 退开半步（镜头随之拉远到答复那一片），举高教鞭点出答复
    cx.walk(G2, 267.35, 268.45, facing=L_)             # 90 像素：最慢的步子也要 1.1 秒；到达时刻不变（I 章回访同一取景）
    t0 = W.s("P18", "home") - 0.3
    pointer_up(cx, t0, R_, 1.3)
    e, rep = up_card(cx, st, "P18-reply", "ef", "reply", t0, R_, (G2, YH), right_of_tip=440, lift=24, rot=-0.8)
    fr = L.frame_box((G2 - 140, rep[1] - 40, rep[2] + 40, YH - 10), zig=(G2, YH), s_max=1.1)
    REPLY.update(fr=fr, el=e)
    cam.beats(268.45, 280.15, fr, [(272.4, 40, -20, 0.02), (274.6, -10, 0, 0.0), (276.4, 50, 0, 0.03), (278.0, 60, 10, 0.04),
                                   (279.0, 40, 10, 0.03)], move=1.0)

    # ------------------------------------------------------------------ P19：依次圈三个问题
    t0 = W.s("P19", "audience") - 0.55
    pointer_up(cx, t0, R_, 280.15 - t0)
    for i, (key, word, seed) in enumerate([("audience", "audience", 11), ("slowed_down", "slowed", 12), ("tracking_code", "tracking", 13)]):
        r = L.spot("ef", "reply", key)["rect"]
        c = (e["x"] + (r[0] + r[2]) / 2, e["y"] + (r[1] + r[3]) / 2)
        cx.put(st, ring(f"P19-ring-{i + 1}", c, (r[2] - r[0]) / 2 + 14, (r[3] - r[1]) / 2 + 10, W.s("P19", word) + 0.05, seed, dur=0.45))

    # 走回首页右侧：一周改五版标题的卡压在止痛药上
    tw = W.s("P19", "week") - 0.3
    cx.walk(HS_R, 280.18, tw - 0.02, facing=L_)
    t = cx.slap(tw, R_)
    e2, wk = cx.slap_sheet("home", "P19-week", "ef", "week", t, R_, feet=(HS_R, YH), gap=30, rot=-2, tapes=[L.tape("kraft", 150, -10, 100, -5)])
    v5 = L.spot("ef", "week", "v5")["rect"]
    t0 = max(t - 0.3 + 0.83, W.s("P19", "headline") - 0.35)
    cx.point(t0, t0 + 1.1, R_, "pointer")
    cx.put("home", ring("P19-v5", (e2["x"] + (v5[0] + v5[2]) / 2, e2["y"] + (v5[1] + v5[3]) / 2), 50, 56, t0 + 0.3, 17))
    cam.beats(tw - 0.02, 287.6, F_HSR, [(tw + 0.4, 70, 10, 0.02), (t0 + 0.1, 130, 20, 0.04), (286.6, 90, 0, 0.02)], move=1.0)

    # ------------------------------------------------------------------ P20：回到人们说了什么、做了什么
    st = "home"
    cx.walk(HS_L, 287.6, 290.25, facing=L_)
    t = cx.slap(W.s("P20", "support") - 0.3, L_)
    e3, chat = cx.slap_sheet(st, "P20-chat", "ef", "support-chat", t, L_, rot=-1.5, tapes=[L.tape("cream", 130, -12, 100, 4)])
    t0 = W.s("P20", "reviews") - 0.35
    pointer_up(cx, t0, L_, 1.2)
    up_card(cx, st, "P20-reviews", "ef", "reviews", t0, L_, (HS_L, YH), right_of_tip=120, rot=1.5)
    # 访问录像：举高教鞭在首页上画出鼠标轨迹，在右上角离开；热力图铺满页面
    t0 = W.s("P20", "session") - 0.35
    pointer_up(cx, t0, R_, W.e("P20", "maps") + 0.3 - t0)
    ts, th = t0 + 0.3, W.s("P20", "heat") + 0.05
    sx0, sy0 = hp(150, 420)
    sx1, sy1 = hp(1000, 62)
    vp = L.spot("homepage", "home-base", "page_viewport")
    hx, hy = hp(vp["x"], vp["y"])
    heat = L.image("P20-heat", L.FULL + "homepage/heatmap-overlay.png", hx, hy, vp["w"] * HP_K)
    t_peel = W.s("P21", "Say") + 0.25
    heat.update({"wipe": L.wipe(th, 0.6), "show": L.show(th), "opacity": keys([(t_peel, 1), (t_peel + 0.35, 0)])})
    cx.put(st, heat, (hx, hy, hx + vp["w"] * HP_K, hy + vp["h"] * HP_K), th, until=t_peel + 0.35, read=False)
    w, h = sx1 - sx0 + 40, sy0 - sy1 + 40
    trail = L.path("P20-trail", sx0 - 20, sy1 - 20, w, h,
                   [L.stroke(f"M 20 {h - 20} C {w * 0.25} {h * 0.2}, {w * 0.45} {h * 0.95}, {w * 0.62} {h * 0.45} S {w * 0.9} {h * 0.1}, {w - 20} 20",
                             "#E9A23B", 5, t=ts, dur=0.8)],
                   show=L.show(ts))
    trail["opacity"] = keys([(t_peel, 1), (t_peel + 0.35, 0)])
    cx.put(st, trail)
    dot = L.path("P20-exit", sx1 - 14, sy1 - 14, 28, 28, [L.stroke("M 14 6 A 8 8 0 1 1 13.9 6", "#D9483B", 9, t=ts + 0.75, dur=0.15)],
                 show=L.show(ts + 0.75), opacity=keys([(t_peel, 1), (t_peel + 0.35, 0)]))
    cx.put(st, dot)
    sub = hp_box("subtitle_band")
    l1 = label("P20-rec-label", "session recording", sub[0] + 6, sub[1] + 6, 22, CORAL, ts)
    l2 = label("P20-heat-label", "+ heat map", sub[0] + 236, sub[1] + 6, 22, CORAL, th)
    for lb in (l1, l2):
        lb["opacity"] = keys([(t_peel, 1), (t_peel + 0.35, 0)])
    cx.put(st, l1, (sub[0] + 6, sub[1] + 4, sub[0] + 226, sub[1] + 32), ts, until=t_peel)
    cx.put(st, l2, (sub[0] + 236, sub[1] + 4, sub[0] + 380, sub[1] + 32), th, until=t_peel)

    # ------------------------------------------------------------------ P21：揭掉热力图；顾客原话剪下来当标题
    cx.act("flip", R_, W.s("P21", "Say") - 0.15, W.s("P21", "Say") + 1.25)
    t0 = W.s("P21", "reconciling") - 0.4
    cx.point(t0, t0 + 1.2, L_, "pointer")
    tc = t0 + 0.3
    cut = L.image("P21-chat-cut", L.FULL + "ef/support-chat-cut.png", e3["x"], e3["y"], L.sheet_box("ef", "support-chat")[0])
    cut.update({"show": L.show(tc), "rotate": -1.5})
    cx.put(st, cut)
    qb = L.spot("ef", "support-chat", "quote_bubble")["rect"]
    qq = L.spot("ef", "quote", "bubble")["rect"]
    kq = (qb[2] - qb[0]) / (qq[2] - qq[0])
    qw = L.sheet_box("ef", "quote")[0] * kq
    qx, qy = e3["x"] + qb[0] - qq[0] * kq, e3["y"] + qb[1] - qq[1] * kq
    # 飞到标题：先揭起一点，再随举高教鞭飞过去、放大到标题大小
    hb = hp_box("headline_band")
    tf0 = W.s("P21", "headline") - 0.75
    tf1 = W.s("P21", "headline")
    sc = (hb[2] - hb[0]) / ((qq[2] - qq[0]) * kq) * 0.85
    qh = qw * 242 / 532
    cc = (qw / 2, qh / 2)
    bb = ((qq[0] + qq[2]) / 2 * kq, (qq[1] + qq[3]) / 2 * kq)
    H = ((hb[0] + hb[2]) / 2, (hb[1] + hb[3]) / 2)
    dx = H[0] - qx - cc[0] - (bb[0] - cc[0]) * sc
    dy = H[1] - qy - cc[1] - (bb[1] - cc[1]) * sc
    quote = L.image("P21-quote", L.FULL + "ef/quote.png", qx, qy, qw)
    quote.update({"show": [{"from": r3(tc), "to": r3(tf1 + 0.1)}],
                  "translateY": keys([(tc, 0), (tc + 0.25, -26), (tf0, -26), (tf0 + 0.35, dy * 0.5 - 120), (tf1, dy)]),
                  "translateX": keys([(tf0, 0), (tf0 + 0.35, dx * 0.5), (tf1, dx)]),
                  "scale": keys([(tf0, 1), (tf1, sc)]), "rotate": keys([(tc, -1.5), (tc + 0.25, 4), (tf1, 0)])})
    cx.put(st, quote)
    pointer_up(cx, tf0 - 0.3, R_, 1.35)
    cx.put(st, headline("P21-hl-quote", "hl-quote", tf1 - 0.05), hb, tf1)
    # P20、P21 同在左边这一站，镜头节拍连成一段（分两段时 299.4–299.5 之间会硬跳回基准取景）
    cam.beats(290.25, 309.0, F_HSL, [(291.0, -40, 10, 0), (292.2, -80, 20, 0.02), (293.6, -60, -20, 0.03), (295.2, 0, 0, 0),
                                     (296.2, 60, -20, 0.02), (297.5, 80, -10, 0.0), (298.6, 40, 0, 0),
                                     (300.0, 40, -10, 0.02), (301.8, -60, 20, 0.02), (303.4, -90, 30, 0.03), (tf0 - 0.2, 20, -20, 0.03),
                                     (306.6, 80, -40, 0.03), (307.9, 0, 0, 0.015)], move=1.0)

    # ------------------------------------------------------------------ P22：LIFT 六项分两组出现在首页上方
    t0 = W.s("P22", "LIFT") - 0.45
    pointer_up(cx, t0, R_, 1.3)
    tags = [("lift-title", 21090, 1290, -3, t0 + 0.3)]
    t1 = W.s("P22", "checks") - 0.35
    pointer_up(cx, t1, R_, 1.35)
    tags += [("lift-value-proposition", 21310, 1300, 2, t1 + 0.3), ("lift-relevance", 21640, 1292, -2, t1 + 0.6), ("lift-clarity", 21880, 1302, 3, t1 + 0.9)]
    tw0 = t1 + 1.38
    tw1 = tw0 + 2.84                 # 1106 像素按步子走（≤ 395 像素/秒），不滑步
    cx.walk(HS_R, tw0, tw1, facing=R_)
    tags += [("lift-anxiety", 21300, 1375, -2, tw0 + 0.5), ("lift-distraction", 21560, 1382, 2, tw0 + 1.2), ("lift-urgency", 21810, 1376, -3, tw0 + 1.9)]
    for nm, x, y, rot, t in tags:
        e, box = L.sheet(f"P22-{nm}", "homepage", nm, x, y, None, shadow=True)
        e.update(L.slapped(t, rot1=rot, dy=-18, s0=1.1))
        cx.put(st, e, box, t)
    # “pulling your eye away”：笔圈右下角的客服气泡
    cb = L.spot("homepage", "home-base", "chat_bubble")
    bx, by = hp(cb["x"], cb["y"])
    t0 = tw1 + 0.03
    cx.point(t0, t0 + 0.8, L_, "pen")
    cx.put(st, ring("P22-bubble", (bx, by), cb["r"] * HP_K + 22, cb["r"] * HP_K + 18, t0 + 0.2, 23))
    # “what the product does?”：举高教鞭点产品图
    t0 = max(tw1 + 0.86, W.s("P22", "trying") - 0.1)
    pointer_up(cx, t0, L_, 1.3)
    t0 = W.s("P22", "specific") - 0.2
    cx.act("nod", L_, t0, t0 + 1.0)
    ft = L.frame_box((21040, 1250, 22040, YH - 10), zig=(HS_L, YH), s_max=0.9)
    gx, gy, gz = (ft[0] - F_HSL[0]) * F_HSL[2], (ft[1] - F_HSL[1]) * F_HSL[2], ft[2] / F_HSL[2] - 1
    cam.beats(309.3, tw0, F_HSL, [(310.0, 0, -30, 0), (311.4, gx * 0.5, gy * 0.6, gz * 0.5), (t1 - 0.1, gx, gy, gz)], move=1.0)
    fr2 = L.frame_box((21100, 1260, 22500, YH - 10), zig=(HS_R, YH), s_max=0.9)
    ox, oy, oz = (fr2[0] - F_HSR[0]) * F_HSR[2], (fr2[1] - F_HSR[1]) * F_HSR[2], fr2[2] / F_HSR[2] - 1
    cam.beats(tw1, 322.5, F_HSR, [(tw1 + 0.2, ox, oy, oz), (320.2, ox - 40, oy - 10, oz), (321.4, ox + 10, oy - 10, oz)], move=1.0)
    return {}
