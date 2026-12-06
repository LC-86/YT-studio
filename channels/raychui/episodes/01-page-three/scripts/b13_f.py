"""F 章（P18–P22，267.0–326.9）：先找原因，再看人们说了什么、做了什么。

P18–P19 在 G：转述的 Claude 答复贴在任务卡上方，依次圈受众、速度、追踪码（I 章回访这里看“网站变慢”）。
P19 末走回首页右侧 HS_R：一周改五版标题的卡压在止痛药上。
P20 走到 HS_L：客服对话（左下）、评论（左上）；举高教鞭在首页上画访问录像的鼠标轨迹、铺热力图。
P21：揭掉热力图；客服卡里那句原话剪下来，飞到标题位置，成了新标题（Illustration）。
P22：LIFT 六项分两组出现在首页上方，走到 HS_R 圈出右下角的客服气泡（分心的候选）。
v3（F 后半取景 32 秒几乎不动）：新标题写出后小炸从 HS_L 走到 HS_R（“新访客认不认得这个问题”），镜头跟到 F_HSR；
    在 HS_R 举高教鞭点出 LIFT 两组（两排往下挪 30，F_HSR 画顶装得下）；圈客服气泡，“investigate” 时用笔在旁边画放大镜；
    再走回 HS_L 接 G 章。5:02 迈步改成往右（v2 往左迈，挡住客服卡右半）。
"""

import b13_lib as L
from b13_e import (YH, HS_L, HS_R, G, G2, HP_X, HP_Y, HP_K, UP, F_HSL, F_HSR, F_G, hp, hp_box, headline, blank_band, up_card, pointer_up, ring,
                   fidget, sway, peel, PEEL)
from b13_d import label
from b13_lib import L_, R_, W, NAVY, CORAL, MUTED, r3


def keys(pairs):
    return {"keys": [{"t": r3(t), "v": r3(v)} for t, v in pairs]}


REPLY = {}          # I 章回访 G2 用：答复卡元素、到达时的取景


def build(cx, t_end=326.9):
    cam, st = cx.cam, "ef"

    # ------------------------------------------------------------------ P18：转述的答复（在 G，任务卡上方）
    # 退开半步（镜头随之拉远到答复那一片），举高教鞭点出答复
    cx.walk(G2, 266.5, 268.45, facing=L_)              # v2 从 G+120 退 210 像素；提早起步让镜头慢一点；到达时刻不变（I 章回访同一取景）
    t0 = W.s("P18", "home") - 0.3
    pointer_up(cx, t0, R_, 1.3)
    e, rep = up_card(cx, st, "P18-reply", "ef", "reply", t0, R_, (G2, YH), right_of_tip=440, lift=24, rot=-0.8)
    fr = L.frame_box((G2 - 140, rep[1] - 40, rep[2] + 40, YH - 10), zig=(G2, YH), s_max=1.1)
    REPLY.update(fr=fr, el=e)
    cam.beats(268.45, 280.15, fr, [(272.4, 40, -20, 0.02), (274.6, -10, 0, 0.0), (276.4, 50, 0, 0.03), (278.0, 60, 10, 0.04),
                                   (279.05, 40, 10, 0.03)], move=1.0)   # v2：与上一拍隔开（v1 两拍首尾相接，连成一次）

    # v2：再退半步（G2 不再原地站 11.7 秒），从这里举教鞭圈三问
    cx.walk(G2 - 70, 272.3, 272.95, facing=L_)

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
    # v2：放到 ef 站（止痛药之后画），整张压在止痛药上面（v1 在 home 站，反被止痛药盖住左半，只露 THU、FRI）
    e2, wk = cx.slap_sheet("ef", "P19-week", "ef", "week", t, R_, feet=(HS_R, YH), gap=30, rot=-2, tapes=[L.tape("kraft", 150, -10, 100, -5)])
    v5 = L.spot("ef", "week", "v5")["rect"]
    t0 = max(t - 0.3 + 0.83, W.s("P19", "headline") - 0.35)
    cx.point(t0, t0 + 1.1, R_, "pointer")
    cx.put("ef", ring("P19-v5", (e2["x"] + (v5[0] + v5[2]) / 2, e2["y"] + (v5[1] + v5[3]) / 2 - 6), 46, 44, t0 + 0.3, 17))   # 圈小一点，不压 Illustration
    # v2：一次推近后静住（G 章 P25 前要揭掉这张周报卡，它只在这里读得到，要静 2.5 秒以上）
    cam.beats(tw - 0.02, 287.6, F_HSR, [(tw + 0.4, 115, 15, 0.03)], move=1.0)

    # ------------------------------------------------------------------ P20：回到人们说了什么、做了什么
    # v2：首页是回访站，小炸只停在首访停过的 HS_L、HS_R；长站用“迈一步再收回”拆开（停顿不到 0.5 秒），
    # 每次收回的那一刻镜头正好回到 F_HSL（calm 段末回到基准，迈步期间镜头定住）
    st = "home"
    B = F_HSL

    def calm(t0, t1, marks):
        cam.beats(t0, t1, B, marks, move=1.0)

    def still(t0, t1):
        cam.hold(t0, t1, B, still=True)

    cx.walk(HS_L, 287.3, 290.25, facing=L_)   # 2.95 秒走 1106 像素，步子跟得上（2.65 秒会滑步）
    # “going back to what people actually said and did”：先把 P14 留在左边的分析卡、提示词卡、追踪代码卡揭掉（v1 新卡压旧卡，左边一堆半截字）
    cx.act("flip", L_, 290.3, 291.5)
    for el in PEEL:
        peel(el, 290.55)
    t = cx.slap(W.s("P20", "support") - 0.3, L_)
    e3, chat = cx.slap_sheet(st, "P20-chat", "ef", "support-chat", t, L_, rot=-1.5, tapes=[L.tape("cream", 130, -12, 100, 4)])
    # 评论卡：摊手，卡落在客服卡正上方（举高一点，不压客服卡标题；不用教鞭，v1 教鞭横穿客服气泡）
    t0 = W.s("P20", "reviews") - 0.35
    cx.act("present", L_, t0, t0 + 1.0)
    up_card(cx, st, "P20-reviews", "ef", "reviews", t0, L_, (HS_L, YH), right_of_tip=120, lift=52, rot=1.5)
    calm(290.25, 294.45, [(291.0, -40, 10, 0), (292.2, -80, 20, 0), (293.4, 0, 0, 0)])
    still(294.5, 295.4)
    fidget(cx, 294.6, 70)
    # 访问录像：举高教鞭在首页上画出鼠标轨迹，在右上角离开；热力图铺满页面
    t0 = W.s("P20", "session") - 0.35
    pointer_up(cx, t0, R_, 297.9 - t0)      # v2：热力图一出就放下教鞭，不挡“session recording”
    ts, th = t0 + 0.3, W.s("P20", "heat") + 0.05
    sx0, sy0 = hp(150, 420)
    sx1, sy1 = hp(1000, 62)
    vp = L.spot("homepage", "home-base", "page_viewport")
    hx, hy = hp(vp["x"], vp["y"])
    heat = L.image("P20-heat", L.FULL + "homepage/heatmap-overlay.png", hx, hy, vp["w"] * HP_K)
    t_peel = 300.7                     # v2：晚揭 0.6 秒，两个手写标签留够 2.5 秒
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
    cx.act("flip", R_, t_peel - 0.25, t_peel + 0.75)   # 1.0 秒，后面迈步要 0.8 秒
    # 朝客服卡迈半步再收回，摊手指向原话那一格（不用教鞭，v1 教鞭横穿气泡）
    calm(295.4, 301.75, [(296.9, 60, -10, 0), (t_peel, 0, 0, 0)])
    still(301.8, 302.3)
    fidget(cx, 301.5, 70)    # 70 像素 0.3 秒一步（40 像素 0.15 秒会滑步）；v3 往右迈，不挡客服卡
    t0 = 302.35
    cx.act("present", L_, t0, t0 + 1.0)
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
    tf0 = W.s("P21", "headline") - 0.5     # v2：原话多停 0.25 秒再飞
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
    blank_band(cx, st, "P21-hl-quote", tf1 - 0.4)   # v2 盖纸换字：飞来的原话落下前先刷掉旧标题（画在原话下面）
    cx.put(st, quote)
    pointer_up(cx, tf0 - 0.3, R_, 1.35)
    cx.put(st, headline("P21-hl-quote", "hl-quote", tf1 - 0.05), hb, tf1)
    # “Illustration” 加大一号（v1 图里的小字在画面上约 6 px）：先刷一小块空白盖住小字，再手写大一号
    ix0, iy0 = hb[2] - 104, hb[1] + 104
    cx.put(st, L.path("P21-illus-blank", ix0, iy0, 104, 26,
                      [{"d": "M 0 13 L 104 13", "stroke": "#FBFAF6", "strokeWidth": 24, "linecap": "butt", "linejoin": "round",
                        "draw": L.b.draw(tf1 + 0.35, 0.15)}], show=L.show(tf1 + 0.35)))
    il = L.text("P21-illus", "Illustration", ix0 + 2, iy0 - 4, "hand", 20, MUTED)
    il.update({"wipe": L.wipe(tf1 + 0.45, 0.3), "show": L.show(tf1 + 0.45)})
    cx.put(st, il, (ix0 + 2, iy0 - 4, ix0 + 104, iy0 + 26), tf1 + 0.45)
    # 原话揭起、飞向标题这几秒镜头只缓摆（原话气泡要静着读 2.5 秒）
    sway(cam, 302.3, 306.6, B, 12)
    # v3 “Would a new visitor recognize that problem?”：沿首页下沿走到 HS_R 看新标题，镜头跟到 F_HSR（到站那一刻正好 F_HSR，回访规则）
    cx.walk(HS_R, 306.6, 309.55, facing=R_)
    cam.hold(306.6, 309.55, B, F_HSR)
    cx.act("think", L_, 309.6, 310.6)

    # ------------------------------------------------------------------ P22：LIFT 六项分两组出现在首页上方
    # v2：两排都在“Hypothetical home page”章以上、以左（v1 第二排压章）；主标签和第一组一起点出，单独留 4 秒；
    # 第二组在 “pulling your eye away” 点出，单独留到 G 章秒表。小炸一直在 HS_L（回访只停首访的位置），镜头只做缓摆
    TK = 0.85                         # 标签缩小一档，两排都放得进章的左边

    def tag(nm, fx, fy, rot, t):
        w0 = L.sheet_box("homepage", nm)[0]
        dx = L.sheet_box("homepage", nm, w0 * TK)[2]
        e, box = L.sheet(f"P22-{nm}", "homepage", nm, fx - dx, fy - dx, w0 * TK, shadow=True)
        e.update(L.slapped(t, rot1=rot, dy=-18, s0=1.1))
        cx.put(st, e, box, t)
        return box

    t0 = W.s("P22", "LIFT") - 0.45
    pointer_up(cx, t0, L_, 1.5)       # v3：在 HS_R 朝左上举
    r1, r2 = 1356, 1412               # v3：两排卡面上沿往下挪（F_HSR 画顶 1330）；章的卡面约 21703–21901 × 1432–1502，第二排只到 21675
    tag("lift-title", 21119, r1, -3, t0 + 0.3)
    tag("lift-value-proposition", 21296, r1 + 4, 2, t0 + 0.56)
    tag("lift-relevance", 21558, r1, -2, t0 + 0.76)
    tag("lift-clarity", 21742, r1 + 4, 3, t0 + 0.96)
    BR = F_HSR
    cam.hold(309.55, 311.8, BR, still=True)
    sway(cam, 311.8, 316.3, BR, -14)
    fidget(cx, 315.5, -70)            # “pick one”：朝页面探一步再收回（收回那一刻镜头正好 F_HSR）
    t1 = 316.95
    pointer_up(cx, t1, L_, 1.0)
    tag("lift-anxiety", 21130, r2, -2, t1 + 0.3)
    tag("lift-distraction", 21314, r2 + 4, 2, t1 + 0.5)
    tag("lift-urgency", 21505, r2, -3, t1 + 0.7)
    # “pulling your eye away”：教鞭朝左下一指，圈出就在身旁的客服气泡（分心的候选）
    cb = L.spot("homepage", "home-base", "chat_bubble")
    bx, by = hp(cb["x"], cb["y"])
    t0 = t1 + 1.3
    cx.point(t0, t0 + 1.2, L_, "pointer")
    cx.put(st, ring("P22-bubble", (bx, by), cb["r"] * HP_K + 22, cb["r"] * HP_K + 18, t0 + 0.3, 23))
    # v3 “a specific thing to investigate”：用笔在气泡圈左上画一个放大镜
    t0 = W.s("P22", "specific") - 0.1
    cx.point(t0, t0 + 0.5, L_, "pen")
    mx, my, mr = bx - 70, by - 62, 22
    mag = [L.stroke(f"M {mr + 12} 12 a {mr} {mr} 0 1 0 0.1 0", CORAL, 5, t=t0 + 0.1, dur=0.25),
           L.stroke(f"M {12 + mr - mr * 0.72} {12 + mr + mr * 0.72} L {12 + mr - mr * 0.72 - 26} {12 + mr + mr * 0.72 + 26}", CORAL, 7, t=t0 + 0.35, dur=0.12)]
    cx.put(st, L.path("P22-magnifier", mx - mr - 12, my - mr - 12, 2 * mr + 50, 2 * mr + 50, mag, show=L.show(t0 + 0.1)))
    sway(cam, 316.3, 322.15, BR, -12)
    # “You still need a way to tell whether changing it helped”：走回 HS_L 接 G 章（到站那一刻镜头正好 F_HSL）
    cx.walk(HS_L, 322.15, 325.1, facing=L_)
    cam.hold(322.15, 325.1, BR, B)
    cam.hold(325.1, 325.4, B, still=True)
    return {}
