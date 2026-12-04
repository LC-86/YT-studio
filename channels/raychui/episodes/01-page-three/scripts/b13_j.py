"""J 章（P35–P37，496.6–550.9）：知道有人做到过，就敢去试。

P35：走到 J1，左边拍上黑板（Berkeley · 1939，示意），右边拍上空本子；举高教鞭，黑板标题写出 “Homework?”；笔在本子上抄两道题；
     交卷（呈上）；再举高教鞭，黑板标题换成 “Two unsolved statistics problems”；吃惊。
     v3：交卷做实——本子写完读满 2.5 秒后，小炸把它从墙上取下、拿着走到右边地上的 HOMEWORK IN 收件盘、放进去；
     回身举高教鞭，黑板标题才换成 “Two unsolved…”（口播 no one had solved）；吃惊后走回黑板前。
P36：走到 J2（黑板左边），拍上一英里卡（One mile / May 1954 / 46 days later，留 3 秒）；圈 46 days later；
     左上点出伦敦马拉松计时牌（Sawe 1:59:30），第二名那行（Kejelcha 1:59:41）在 finished second 亮起（留 5 秒）。
P37：想；举高教鞭圈第二行（a person who's already tried）；随后一路往左走到第三页正下方（K 章），途中经过一小块星空。
"""

import b13_lib as L
from b13_c import sticky
from b13_d import label
from b13_e import up_card, pointer_up, ring, peel
from b13_i import YL, seat
from b13_lib import L_, R_, W, MUTED, NAVY, CORAL, GREEN, r3

K1 = 10370                 # K 章第一站（第三页正下方的下排）

J1, J2 = 15550, 13620


def overlay(cx, st, id_, name, base, t, d=0.6, area="ghj"):
    """与底图同尺寸、对齐的换图（黑板换标题、本子写字、计时牌亮第二行）：从左往右擦出。"""
    e, box = L.sheet(id_, area, name, base["x"], base["y"], None, tapes=base["params"].get("tapes", ()))   # 胶带照抄，盖上去看不出
    e.update({"wipe": L.wipe(t, d), "show": L.show(t)})
    if base.get("rotate") is not None:
        e["rotate"] = base["rotate"]["keys"][-1]["v"] if isinstance(base["rotate"], dict) else base["rotate"]
    cx.put(st, e, box, t)
    return e, box


def _circle(cx_, cy_, r):
    return f"M {cx_ - r} {cy_} a {r} {r} 0 1 0 {2 * r} 0 a {r} {r} 0 1 0 {-2 * r} 0 Z"


def _fill(d, color, opacity=None):
    f = {"d": d, "fill": color, "stroke": color, "strokeWidth": 3, "linejoin": "round"}
    if opacity is not None:
        f["opacity"] = opacity
    return f


PAPER = "#FBF8F1"
TRAY_X, TRAY_Y, TRAY_W, TRAY_H = 15790, 2792, 240, 106     # v3：收件盘（墙上本子的正下方，地上）
KRAFT, KRAFT_D = "#C8965F", "#8E6238"


def tray(cx, st, t_drop):
    """v3：HOMEWORK IN 收件盘，一直在地上（不算新内容）；t_drop 起本子从上面滑进盘里（夹在盘的后板和前板之间）。"""
    w, h = TRAY_W, TRAY_H
    back = [_fill(f"M 14 0 L {w - 14} 0 L {w - 10} {h} L 10 {h} Z", KRAFT_D)]
    cx.put(st, L.path("J-tray-back", TRAY_X, TRAY_Y, w, h, back))
    nw = 270
    _, _, dx, dy, cw, ch, _ = L.sheet_box("ghj", "notebook", nw)
    for id_, name in (("J-tray-notebook", "notebook"), ("J-tray-notebook-written", "notebook-written")):   # 本子 + 写的字（同尺寸叠图）
        e, box = L.sheet(id_, "ghj", name, TRAY_X + (w - cw) / 2 - dx, TRAY_Y - 78 - dy, nw, shadow=False)
        e["rotate"] = -3
        e["show"] = L.show(t_drop)
        e["opacity"] = {"keys": [{"t": r3(t_drop), "v": 0}, {"t": r3(t_drop + 0.08), "v": 1}]}
        e["translateY"] = {"keys": [{"t": r3(t_drop), "v": -70}, {"t": r3(t_drop + 0.3), "v": 0, "ease": "cubic"}]}
        cx.put(st, e, box, t_drop)
    front = [_fill(f"M 0 40 L {w} 40 L {w - 10} {h} L 10 {h} Z", KRAFT),
             L.stroke(f"M 0 40 L {w} 40", KRAFT_D, 5)]
    cx.put(st, L.path("J-tray-front", TRAY_X, TRAY_Y, w, h, front))
    lab = [_fill(f"M 0 0 L 204 0 L 204 38 L 0 38 Z", PAPER)]
    cx.put(st, L.path("J-tray-label", TRAY_X + 18, TRAY_Y + 54, 204, 38, lab))
    cx.put(st, label("J-tray-text", "HOMEWORK IN", TRAY_X + 30, TRAY_Y + 58, 23, NAVY, None, 0))
    return (TRAY_X, TRAY_Y - 78, TRAY_X + w, TRAY_Y + h)


def deco(cx, st):
    """v2 页边小件：三段长走路经过的空纸上放和故事有关的小东西（一直在墙上，不算新内容；开头 0–72 秒看不到）。
    v2 复查：细线小画墨量太少（497–500、548–552 仍有 3 秒多几乎白纸），换成实心的：
    I→J 路上一面 Berkeley 1939 三角旗和一只“迟到”挂钟（口播 turned up late … at Berkeley in 1939）；
    J1→J2 路上一段跑道线（一英里）；J→K 路上一小块星空（K 章业余天文，“an unlikely place”）。
    摆在 J1、J2、K1 三处取景的画外（夹缝里），只在走路时看得见。"""
    # 三角旗：16470–16900，挂在小炸头顶上方；上沿低于 J1 取景上沿（2264），走近黑板时不被切
    px, py = 16470, 2300
    flag = [_fill("M 8 10 Q 210 52 418 92 Q 210 132 8 176 Q 0 92 8 10 Z", NAVY),
            L.stroke("M 2 -6 L 2 236", MUTED, 7)]
    cx.put(st, L.path("J-deco-pennant", px, py, 430, 240, flag))
    cx.put(st, label("J-deco-pennant-1", "BERKELEY", px + 34, py + 44, 40, PAPER, None, 6))
    cx.put(st, label("J-deco-pennant-2", "1939", px + 60, py + 96, 32, PAPER, None, 6))
    # 挂钟：圆心 (16340, 2400)，九点过一刻，旁边珊瑚色 late!
    ccx, ccy, r = 92, 92, 84
    ticks = " ".join(f"M {ccx + 58 * dx} {ccy + 58 * dy} L {ccx + 70 * dx} {ccy + 70 * dy}" for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)))
    clock = [_fill(_circle(ccx, ccy, r), NAVY), _fill(_circle(ccx, ccy, r - 17), PAPER),
             L.stroke(ticks, NAVY, 6), L.stroke(f"M {ccx} {ccy} L {ccx} {ccy - 50}", NAVY, 9), L.stroke(f"M {ccx} {ccy} L {ccx + 40} {ccy + 8}", NAVY, 9),
             _fill(_circle(ccx, ccy, 9), CORAL)]
    cx.put(st, L.path("J-deco-clock", 16340 - ccx, 2400 - ccy, 2 * ccx, 2 * ccy, clock))
    cx.put(st, label("J-deco-late", "late!", 16190, 2492, 34, CORAL, None, -6))
    # 跑道：14270–14590（J2 取景右沿 14240 与 J1 取景左沿 14630 之间的夹缝），珊瑚色跑道圈、绿色内场，同一英里卡上的小图
    tw, th = 320, 140
    track = [_fill(f"M 42 {th / 2} a 118 34 0 1 0 236 0 a 118 34 0 1 0 -236 0 Z", GREEN),
             {"d": f"M 22 {th / 2} a 138 52 0 1 0 276 0 a 138 52 0 1 0 -276 0 Z", "stroke": CORAL, "strokeWidth": 34},
             {"d": f"M 22 {th / 2} a 138 52 0 1 0 276 0 a 138 52 0 1 0 -276 0 Z", "stroke": PAPER, "strokeWidth": 2, "opacity": 0.8}]
    cx.put(st, L.path("J-deco-track", 14270, 2215, tw, th, track))
    cx.put(st, label("J-deco-mile", "1 mile = 4 laps", 14320, 2372, 24, NAVY, None, -2))
    # 星空：11150–11610，深蓝底、奶油色星和连线、一弯黄月
    sw, sh = 460, 262
    sky = [_fill(f"M 14 6 Q {sw / 2} 0 {sw - 10} 10 Q {sw} {sh / 2} {sw - 6} {sh - 12} Q {sw / 2} {sh} 10 {sh - 6} Q 0 {sh / 2} 14 6 Z", NAVY)]
    stars = [(70, 170), (150, 96), (238, 150), (318, 74), (392, 128)]
    sky.append(L.stroke("M " + " L ".join(f"{x} {y}" for x, y in stars), PAPER, 3, opacity=0.55))
    for x, y in stars:
        sky.append(L.stroke(f"M {x - 11} {y} L {x + 11} {y} M {x} {y - 11} L {x} {y + 11}", PAPER, 5))
    for x, y in ((40, 60), (210, 40), (280, 220), (430, 210), (120, 230), (360, 30)):
        sky.append(_fill(_circle(x, y, 4), PAPER))
    sky.append(_fill(f"M 400 34 a 30 30 0 1 0 22 52 a 24 24 0 1 1 -22 -52 Z", "#F2C14E"))
    cx.put(st, L.path("J-deco-stars", 11150, 2205, sw, sh, sky))


def build(cx, t_end=550.9):
    cam, st = cx.cam, "j"
    deco(cx, st)

    # ------------------------------------------------------------------ P35：Dantzig
    tj = 500.55
    cx.walk(J1, 494.1, tj, facing=L_)
    # 换章：镜头跟着小炸走，三角旗和挂钟在画里（v1/v2 初版拉远到 ×0.55，画面几乎白纸）
    cam.via(498.4, L.frame_box((16180, 2290, 16900, YL), zig=(16450, YL), s_max=0.72))
    t = cx.slap(tj + 0.05, L_)
    bb, bbb = cx.slap_sheet(st, "J-blackboard", "ghj", "blackboard", t, L_, rot=-0.6,
                            tapes=[L.tape("cream", 60, -8, 110, -5), L.tape("cream", 560, -8, 110, 4)])
    t = cx.slap(W.s("P35", "problems") - 0.2, R_, d=0.55)
    nb, nbb = cx.slap_sheet(st, "J-notebook", "ghj", "notebook", t, R_, rot=2, tapes=[L.tape("kraft", 150, -10, 90, -4)])
    t0 = W.s("P35", "took") - 0.05
    pointer_up(cx, t0, L_, 0.65)
    hw, _ = overlay(cx, st, "J-bb-homework", "bb-homework", bb, t0 + 0.3, 0.45)
    # v3：笔在 “homework, and solved them” 时抄题（比 v2 早 0.5 秒写完），本子写完后读满 2.5 秒
    t0 = W.s("P35", "homework") + 0.2
    cx.point(t0, t0 + 1.2, R_, "pen")
    nw_, _ = overlay(cx, st, "J-notebook-written", "notebook-written", nb, t0 + 0.1, 0.85)
    # 交卷：取下本子，拿着走到收件盘，放进去
    t_take = 510.1
    cx.act("push", R_, t_take, t_take + 0.3)
    peel(nb, t_take + 0.1, 0.2)
    peel(nw_, t_take + 0.1, 0.2)
    for item in ("notebook", "notebook-written"):    # 本子和抄的题（同尺寸叠图）一起拿在手里，后加的画在上面
        cx.r.hold(item, t_take + 0.15, 511.1)
    xd = TRAY_X - 95
    cx.walk(xd, t_take + 0.3, 511.0, facing=R_)
    cx.act("push", R_, 511.0, 511.4)
    tray(cx, st, 511.1)
    # 交上去之后才知道：回身举高教鞭，黑板标题换成 Two unsolved…（口播 no one had solved）
    t0 = 511.55
    pointer_up(cx, t0, L_, 1.0)
    hw["show"] = [{"from": hw["show"][0]["from"], "to": r3(t0 + 0.3)}]      # 擦掉 Homework?，再写新标题
    overlay(cx, st, "J-bb-unsolved", "bb-unsolved", bb, t0 + 0.3, 0.5)
    cx.act("surprise", L_, W.s("P35", "either") + 0.1, 513.7)
    cx.walk(J1, 513.75, 514.45, facing=L_)

    # ------------------------------------------------------------------ P36：一英里、马拉松
    tj2 = 519.7                                       # v2：黑板新标题写出（512.9）后留到 515.0 再走，读满 2.5 秒
    cx.walk(J2, 515.0, tj2, facing=L_)
    cam.via(517.5, (14480, 2720, 0.6))                # 走向 J2 时略拉远：黑板还在画里，J2 那片墙也进来（不再是小炸一个人在白纸上）
    cam.via(518.6, (13880, 2668, 0.72))               # 黑板出画后经过跑道小画
    t = cx.slap(tj2 + 0.05, L_)
    tr, trb = cx.slap_sheet(st, "J-track", "ghj", "track", t, L_, rot=-1, tapes=[L.tape("cream", 170, -10, 110, -3)])
    sp = L.asset("ghj", "track")["spots"][2]
    t0 = W.s("P36", "Forty-six") - 0.3
    cx.point(t0, t0 + 1.1, L_, "pointer")
    cx.put(st, ring("J-46-ring", (tr["x"] + sp["x"] + sp["w"] / 2, tr["y"] + sp["y"] + sp["h"] / 2), sp["w"] / 2 + 16, sp["h"] / 2 + 10, t0 + 0.3, 71))
    cx.walk(J2 - 60, t0 + 1.25, t0 + 1.65, facing=L_)                  # 在一英里卡和比分牌之间挪一步
    t0 = W.s("P36", "London") - 0.3
    pointer_up(cx, t0, L_, 1.1)
    # v2：比分牌往上提 45（v1 压住一英里卡上缘）
    mr, mrb = up_card(cx, st, "J-marathon", "ghj", "marathon", t0, L_, (J2, YL), right_of_tip=120, lift=95, rot=1)
    cx.walk(J2 - 130, 530.4, 530.8, facing=L_)
    t0 = W.s("P36", "finished") - 0.3
    pointer_up(cx, t0, L_, 1.0)
    overlay(cx, st, "J-marathon-row2", "marathon-row2", mr, t0 + 0.3, 0.5)

    # ------------------------------------------------------------------ P37：找一个已经试过的人
    cx.walk(J2 - 60, 536.6, 537.0, facing=R_)
    cx.act("think", L_, W.s("P37", "So") + 0.1, W.e("P37", "league") - 0.1)
    t0 = W.s("P37", "person") - 0.3
    pointer_up(cx, t0, L_, 1.2)
    r2 = L.asset("ghj", "marathon-row2")["spots"][0]
    cx.put(st, ring("J-row2-ring", (mr["x"] + r2["x"] + r2["w"] / 2, mr["y"] + r2["y"] + r2["h"] / 2), r2["w"] / 2 + 12, r2["h"] / 2 + 8, t0 + 0.3, 72))
    # “How far did they actually get? There's a good example in an unlikely place.”：一路往左走到 K 章（第三页正下方）
    cx.walk(K1, 543.55, 551.4, facing=L_)
    # 换章：镜头跟着走，经过那一小块星空；上沿压在第三页那一排下面（v1 拉远到 ×0.5，第三页的卡被上沿切成半截）
    cam.via(549.2, (11350, 2637, 0.72))

    # ------------------------------------------------------------------ 镜头
    # v2：镜头少动——黑板标题、一英里卡、比分牌各自落下后静住让人读
    fj1 = seat(L.frame_box((bbb[0] - 40, bbb[1] - 30, nbb[2] + 40, YL - 10), zig=(J1, YL), s_max=1.0))
    # 黑板标题在卡面最上沿：镜头只横移、略往上（v1 推近把标题顶出画面上沿）
    # v3：小炸拿本子往右走时镜头跟过去一点，回身指黑板时带回来
    cam.beats(tj, 515.0, fj1, [(tj + 0.1, -70, -40, 0.0), (504.6, 50, -40, 0.0), (507.0, 0, -40, 0.0),
                               (510.4, 70, -40, 0.0), (511.45, -30, -50, 0.0)], move=0.9)
    fj2 = seat(L.frame_box((mrb[0] - 40, mrb[1] - 30, J2 + 160, YL - 10), zig=(J2, YL), s_max=1.0))
    cam.beats(tj2, 543.55, fj2, [(tj2 + 0.1, -50, 20, 0.04), (523.9, -20, 30, 0.05), (527.2, 10, -50, 0.06),
                                 (533.0, -50, -40, 0.08), (537.2, -40, -20, 0.08), (541.9, -70, -40, 0.1)], move=0.9)
    return {"J2": J2}
