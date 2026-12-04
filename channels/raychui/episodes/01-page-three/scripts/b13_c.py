"""C 章（P06–P10，71.95–151.308）：上排（地面 y=YU），从第三页尾 c15 往右上爬坡，一路往右。

每张卡都是小炸贴上去、笔写上去、教鞭点出来的，落在他手边。镜头：走路时跟，到站后停住缓移。
"""

import math

import b13_lib as L
from b13_lib import L_, R_, W, NAVY, CORAL, RED, MUTED, INK, GREEN, r3

YU = 1150  # 上排地面
HAND = YU + L.HAND_DY  # 手的高度 992
LOW = HAND + 40  # 贴卡默认下沿 1032
V2 = "episodes/01-page-three/assets/opening-v2/"
V3 = "episodes/01-page-three/assets/opening-v3/"


def sticky(id_, x, y, width, headline=None, body=None, title=None, paper="yellow", ink="navy", rot=0.0, t=None, kids=(), anim=None):
    p = {"paper": paper, "width": width, "ink": ink}
    if headline:
        p["headline"] = headline
    if body:
        p["body"] = body
    if title:
        p["title"] = title
    if kids:
        p["children"] = list(kids)
    e = {"type": "part", "part": "sticky-note", "id": id_, "x": r3(x), "y": r3(y), "params": p}
    if anim is not None:
        e.update(anim)
    elif t is not None:
        e.update(L.slapped(t, rot1=rot))
    return e


def build(cx, t_end=151.308):
    """cx：Ctx（路线、镜头、站点）。返回本章的停留点（供后面章节和回访用）。"""
    cam, st = cx.cam, "c"
    E = {}

    # ------------------------------------------------------------------ 进场：从 c15 往右上爬到上排
    # v2：坡顶举高教鞭点出一张“填好的模板”（问句“为什么停在填模板”），C 章开头不再是一个人站在白纸上
    from b13_e import up_card, pointer_up     # b13_e 引用本模块，只能在这里取
    c0 = 12490
    cx.walk_pts([(c0, YU)], 71.95, 75.85, R_)   # 坡上沿路程约 400 像素/秒（同 v1），不滑步
    cam.via(73.9, (11850, 1640, 0.68))   # 拉远时左边还留着第三页尾的几张卡；y 同 v1 不往上提太多：左下 PROPOSED 章的下沿不扫进字幕带（规则 7）
    t0 = 75.9
    pointer_up(cx, t0, L_, 0.95)
    # v3：模板卡放大（250 → 352）、挪到坡顶小炸身旁、收据左边（v2 小卡在左上角，宽约 80 画面像素，还被上沿切）；
    #     镜头在 76.1 就到 P06 的取景，卡一出来就整张在画内
    TW = 400
    tpl, tbox0 = up_card(cx, st, "P06-template", "opening-v2", "page3-sheet", t0, L_, (c0, YU), right_of_tip=56, lift=-10, rot=-1.5,
                         width=TW)
    # 卡下一行珊瑚色手写问句（v2 写成卡的子件，落在卡图外被裁掉，从没露出来）
    sx0, sy0 = tbox0[0] + 6, tbox0[3] + 6
    stop = L.text("P06-stop", "easy place to stop?", sx0, sy0, "marker", 26, CORAL, rotate=-3)
    stop.update({"wipe": L.wipe(t0 + 0.55, 0.5), "show": L.show(t0 + 0.55)})
    cx.put(st, stop, (sx0, sy0, sx0 + 270, sy0 + 34), t0 + 0.55)
    TB_V2 = (12030.04, 623.87, 12264.42, 754.07)     # v2 小卡的卡面：P06 取景照旧按它算（不动 P06 的画面）

    # ------------------------------------------------------------------ P06：账单、邮件，同样的钱有人在做突破
    c1 = 12640
    cx.walk(c1, 76.9, 77.45)
    t = cx.slap(W.s("P06", "pay") - 0.3, L_)
    E["receipt"] = cx.slap_sheet(st, "P06-receipt", "cd", "receipt", t, L_, rot=-3,
                                 tapes=[L.tape("cream", 70, -6, 110, -4)])
    t = cx.slap(W.s("P06", "email") - 0.3, R_)
    e, box = cx.slap_sheet(st, "P06-email", "cd", "email", t, R_, rot=1.5, tapes=[L.tape("sage", 180, -8, 120, 3)])
    # 笔：划掉狠话、接着写一句软的（v2：一口气写完，写完多留 2.6 秒再走）
    ex, ey = e["x"], e["y"]
    sp = L.spot("cd", "email", "strike")
    t0 = W.s("P06", "harsher") - 0.25
    cx.point(t0, t0 + 1.55, R_, "pen")
    x0, y0 = ex + sp["x"] - 4, ey + sp["y"] + sp["height"] * 0.55
    cx.put(st, L.path("P06-strike", x0, y0 - 10, sp["width"] + 8, 20,
                      [L.stroke(L.wobbly_line(2, 10, sp["width"] + 6, 9, 61), RED, 5, t=t0 + 0.2, dur=0.45)], show=L.show(t0 + 0.2)))
    sw = L.spot("cd", "email", "write")
    tw = t0 + 0.75
    cx.put(st, L.text("P06-soft", "Could we find a new date?", ex + sw["x"] + 2, ey + sw["lines_y"][0] - 30, "hand", 25, NAVY,
                      wipe=L.wipe(tw, 0.75), show=L.show(tw)),
           (ex + sw["x"], ey + sw["lines_y"][0] - 32, ex + sw["x"] + 330, ey + sw["lines_y"][0] + 4), tw)
    f1 = L.frame_box((TB_V2[0] - 10, TB_V2[1] - 10, box[2], LOW), zig=(c1, YU), s_max=0.98)
    cam.via(76.1, f1)
    cam.beats(77.45, 85.5, f1, [(77.55, -40, 0, 0), (80.3, 30, 0, 0), (81.45, 40, -10, 0.012)])
    fl, ft = f1[0] - 640 / f1[2], f1[1] - 360 / f1[2]
    print(f"v3 自查：P06 取景左上 ({fl:.0f}, {ft:.0f})，模板卡 {tuple(round(v) for v in tbox0)}")

    # 走到 c2：另一个人、同样的账单，突破（receipt2 不再压邮件右边）
    c2 = 13560
    cx.walk(c2, 85.5, 87.85)
    t = cx.slap(87.9, L_)
    cx.slap_sheet(st, "P06-receipt2", "cd", "receipt", t, L_, rot=4, tapes=[L.tape("kraft", 60, -8, 110, 6)])
    t = cx.slap(88.75, R_)
    E["bt"] = cx.slap_sheet(st, "P06-breakthrough", "cd", "breakthrough", t, R_, rot=-1.5,
                            tapes=[L.tape("cream", 40, -10, 120, -8), L.tape("cream", 520, -6, 110, 7)])
    f2 = L.frame_box((13195, 660, E["bt"][1][2], LOW), zig=(c2, YU), s_max=0.98)
    cam.beats(87.85, 91.7, f2, [(88.0, -30, 0, 0)])

    # ------------------------------------------------------------------ P07：抱负与了解；Felix 的文章；复杂任务 vs 搜索框；X 帖 5.4m
    c3 = 14330
    cx.walk(c3, 91.7, 93.75)   # v2：突破卡落下后留 2.8 秒再走
    t = cx.slap(93.8, R_, d=0.7)   # v2：缩到 0.7 秒，给后面退两步留够时间（不滑步）
    e, box = cx.slap_sheet(st, "P07-ambition", "cd", "ambition", t, R_, rot=1, tapes=[L.tape("sage", 200, -8, 120, -3)])
    amb = box
    # v2：退后两步再点：教鞭尖停在卡左边，不横在 AMBITION / WHAT YOU KNOW 上
    c3b = c3 - 200
    cx.walk(c3b, 94.5, 95.15, facing=L_)
    cx.act("point", R_, 95.2, 96.6)
    cx.r.hold("pointer-up", 95.25, 96.55)
    cx.point(97.0, 100.3, R_, "pointer")
    t = cx.slap(100.35, L_)
    E["essay"] = cx.slap_sheet(st, "P07-essay", "sources", "essay-title", t, L_, rot=-2, width=560, gap=-10,
                               tapes=[L.tape("kraft", 30, -10, 120, -10), L.tape("kraft", 430, -8, 110, 9)])
    f3 = L.frame_box((E["essay"][1][0], 680, amb[2], LOW), zig=(c3b, YU), s_max=1.0)
    # v2：最后一拍提早 0.25 秒停稳、镜头晚 0.15 秒走，文章卡读满 2.5 秒（v1 末尾整画布拉远时多算了 0.3 秒，实际只有 2.4）
    cam.beats(93.75, 103.55, f3, [(93.9, 40, 0, 0), (95.2, 50, -10, 0.015), (97.0, 30, 0, 0.015), (99.95, -20, 0, 0.0)])

    # 走到 c4：文章卡落下后留 2.7 秒（镜头比小炸晚走一点）
    c4 = 15150
    cx.walk(c4, 103.0, 105.65)
    t = cx.slap(105.7, L_)
    cx.slap_sheet(st, "P07-complex", "cd", "complex-jobs", t, L_, rot=-1.5, tapes=[L.tape("cream", 180, -10, 120, 4)])
    # v2：搜索框、打字助手都举到头顶上方贴住，他往右走到 X 帖时从卡下面过，不挡字
    t0 = W.s("P07", "search") - 0.45
    pointer_up(cx, t0, R_, 0.85)
    sbox = up_card(cx, st, "P07-search", "cd", "searchbox", t0, R_, (c4, YU), right_of_tip=160, lift=24, rot=2)[1]
    t0 = W.s("P07", "typing") - 0.35
    pointer_up(cx, t0, R_, 0.9)
    # 打字助手叠在搜索框上方（同一处，往上 lift），右边留给 X 帖
    tbox = up_card(cx, st, "P07-typing", "cd", "typing-aid", t0, R_, (c4, YU), right_of_tip=150, lift=24 + 89.6 + 22, rot=-2.5)[1]
    f4 = L.frame_box((14562, min(sbox[1], tbox[1]) - 10, tbox[2], LOW), zig=(c4, YU), s_max=1.0)
    cam.beats(105.9, 111.0, f4, [(106.0, -50, 0, 0), (108.4, 30, 0, 0)])

    c5 = 15680
    cx.walk(c5, 111.0, 112.35)
    t = cx.slap(112.38, R_, d=0.45)     # v3：拍得快一点，好让笔马上指上去、镜头推近
    XW = 560   # v2：整张帖子（含首行、账号）放得进画面
    e, box = cx.slap_sheet(st, "P07-xpost", "sources", "xpost", t, R_, width=XW, rot=0.8,
                           tapes=[L.tape("cream", 50, -10, 120, -6), L.tape("cream", 410, -8, 110, 8)])
    k = XW / 560
    circ = L.spot("sources", "xpost", "views_5.4m")["circle"]
    ccx, ccy = e["x"] + circ["center"][0] * k, e["y"] + circ["center"][1] * k
    rx, ry = circ["rx"] * k + 8, circ["ry"] * k + 8
    # v3：帖子落下就举高教鞭指着它（教鞭不横过 5.4m 那行），口播 “five” 时圈出 5.4m Views，镜头同时推近（v2 到 116.5 才推近）
    pointer_up(cx, 112.85, R_, 1.5)
    t0 = W.s("P07", "five") - 0.2
    cx.put(st, L.path("P07-views-ring", ccx - rx - 10, ccy - ry - 10, 2 * rx + 20, 2 * ry + 20,
                      [L.stroke(L.wobbly_ellipse(rx + 10, ry + 10, rx, ry, 71), CORAL, 5, t=t0 + 0.2, dur=0.55)], show=L.show(t0 + 0.2)))
    # v2：一个取景装下头顶两张卡和整张帖子（推近时帖子首行出画）
    f5 = L.frame_box((min(sbox[0], tbox[0]) - 10, e["y"] + 6, box[2] + 20, LOW), zig=(c5, YU), s_max=0.95)
    # v3：先推近 5.4m Views（这行字原图只有 9 像素高，要推近到 1.1 倍以上才读得清），停 3 秒；
    #     小炸往后退小半步看全帖，镜头随他拉回整张帖子，读 2.6 秒再走
    fz = (r3(ccx - 60), r3(ccy - 40), 1.15)
    cam.hold(112.35, 112.85, f5)
    cam.hold(113.33, 116.33, fz)
    cx.walk(c5 - 28, 116.33, 116.78, facing=L_)
    cam.hold(116.83, 119.33, f5)

    # ------------------------------------------------------------------ P08：文件夹里的四张分隔卡
    c6 = 16400
    cx.walk(c6, 119.33, 121.25)
    t = cx.slap(121.3, R_)
    FW = 635.2
    fb, fbox = L.sheet("P08-folder-back", "cd", "folder-back", c6 + 110 - 17.6, LOW - 380 - 17.6, FW, shadow=True)
    fb.update(L.slapped(t, rot1=0))
    cx.put(st, fb, fbox, t)
    fx, fy = fb["x"], fb["y"]
    pocket = fy + L.spot("cd", "folder-front", "pocket")["y"]
    tabs = [("speed", 0, 0), ("altitude", 1, 0), ("depth", 0, 1), ("range", 1, 1)]
    words = ["speed", "altitude", "depth", "range"]
    for name, col, row in tabs:
        tw, th, dx, dy, cw, ch, kk = L.sheet_box("cd", "tab-" + name)
        top = pocket - ch - (125 if row == 0 else 0)
        x = fx + 17.6 + 26 + col * 285
        ti = W.s("P08", words[words.index(name)])
        drop = pocket + 8 - top  # 藏在口袋里时往下挪的距离
        e, box = L.sheet("P08-tab-" + name, "cd", "tab-" + name, x - dx, top - dy, None, shadow=True)
        e.update({"translateY": {"keys": [{"t": r3(ti - 0.12), "v": r3(drop)}, {"t": r3(ti + 0.3), "v": 0, "ease": "cubic"}]},
                  "rotate": [-2.5, 1.5, 1.0, -1.8][words.index(name)], "show": L.show(ti - 0.12)})
        cx.put(st, e, box, ti)
    ff, _ = L.sheet("P08-folder-front", "cd", "folder-front", fx, fy, FW)
    ff.update(L.slapped(t, rot1=0))
    cx.put(st, ff)
    cx.point(W.s("P08", "speed") - 0.3, W.e("P08", "range") + 0.25, R_, "pointer")
    cx.walk(c6 - 90, 126.9, 127.95, facing=L_)   # v2：点完退半步（P08 一段不再原地站 10 秒以上）
    f6 = L.frame_box((c6 + 100, pocket - 176 - 125 - 10, c6 + 760, LOW), zig=(c6, YU), s_max=0.9)
    # v2：四张标签亮起前把镜头摆好，亮起时和亮完都不动（审稿留 3 秒）
    cam.beats(121.6, 129.45, f6, [(121.7, 40, 0, 0), (122.85, 70, -25, 0.04)])   # v2：镜头晚走 0.25 秒，四标签读满 3 秒

    # ------------------------------------------------------------------ P09：两小时 → 五分钟（时间尺），例行工作
    # v2：小炸一直站在尺子左边（标签亮完 3 秒后才从文件夹前走过去），不挡尺子、角标和两张旗；
    # 2 小时的旗用举高的教鞭点出来，5 分钟的旗就近贴，例行任务卡举到两张旗上方
    RW = 600  # 时间尺显示宽（素材 760，缩小，刻度与单位照旧）
    R0 = 17200
    c7 = R0 - 110
    cx.walk(c7, 129.2, 131.25)
    t = cx.slap(131.3, R_)
    rk = RW / 760
    stamp = {"type": "part", "part": "stamp", "id": "P09-suppose", "x": RW * 0.36, "y": -66, "width": 170, "rotate": -5,
             "params": {"src": L.FULL + "cd/stamp-suppose.png"}}
    e, rbox = L.sheet("P09-ruler", "main", "ruler-2h", R0, LOW - 96 * rk, RW, children=[stamp], shadow=True,
                      tapes=[L.tape("kraft", -26, 30, 64, -62), L.tape("kraft", RW - 36, 30, 64, 60)])
    e.update(L.slapped(t, rot1=-0.6))
    cx.put(st, e, (rbox[0], rbox[1] - 64, rbox[2], rbox[3]), t)
    x_of = lambda sec: R0 + (40 + (RW / rk - 80) * sec / 7200) * rk  # noqa: E731
    t0 = 132.12
    pointer_up(cx, t0, R_, 1.0)
    m2 = x_of(7200)
    fx2 = m2 + 18 - 170
    cx.put(st, sticky("P09-flag-2h", fx2, rbox[1] - 158, 170, headline="2 hours", body="writing it yourself", rot=-3,
                      anim={"wipe": L.wipe(t0 + 0.3, 0.4), "show": L.show(t0 + 0.3), "rotate": -3},
                      kids=[L.path("P09-flag-2h-arrow", 170 - 18 - 15, 128, 30, 40,
                                   [L.stroke("M 15 2 L 15 34 M 5 24 L 15 36 L 25 24", NAVY, 4)])]),
           (fx2, rbox[1] - 158, fx2 + 170, rbox[1] - 10), t0 + 0.3)
    t = cx.slap(W.s("P09", "five") - 0.3, R_)
    m5 = x_of(300)
    fx5 = c7 + 110 + 10
    # 5 分钟的旗比 2 小时的高 40（箭头长 40），举高的教鞭从它下面过
    cx.put(st, sticky("P09-flag-5m", fx5, rbox[1] - 198, 180, headline="~5 minutes", body="with Claude", paper="mint", t=t, rot=3,
                      kids=[L.path("P09-flag-5m-arrow", m5 - fx5 - 15, 128, 30, 80,
                                   [L.stroke("M 15 2 L 15 74 M 5 64 L 15 76 L 25 64", NAVY, 4)])]),
           (fx5, rbox[1] - 198, fx5 + 180, rbox[1] - 50), t)
    # 例行工作：先退一步（教鞭不从 5 分钟旗前面过），举高教鞭点出来，卡贴在两张旗上方
    # 例行工作：张开手“呈上”，卡出现在两张旗上方、他头顶右上（不用教鞭，免得教鞭从 5 分钟旗前面过）
    t0 = W.s("P09", "automating") - 0.1
    cx.act("present", R_, t0, t0 + 1.1)
    e, box = up_card(cx, st, "P09-routine", "cd", "routine", t0, R_, (c7, YU), right_of_tip=170, lift=92, rot=-2)
    f7 = L.frame_box((c7 - 120, box[1] - 20, rbox[2] + 30, LOW), zig=(c7, YU), s_max=0.92)
    cam.beats(131.25, 139.15, f7, [(131.4, 40, 0, 0), (133.4, 20, -10, 0)])      # v2：再晚 0.2 秒，例行任务卡读满 2.5 秒

    # ------------------------------------------------------------------ P10：高度——从填模板到为决定做准备
    c8 = 18160
    cx.walk(c8, 137.9, 140.95)   # 镜头晚走：例行任务卡、两张旗读完再跟
    t = cx.slap(141.0, R_)
    TW = 380
    tk = TW / 1152
    e, tbox = L.sheet("P10-template", "opening-v2", "page3-sheet", c8 + 110 - 36 * tk, LOW - 600 * tk - 36 * tk, TW, shadow=False,
                      tapes=[L.tape("cream", 20, -6, 90, -8), L.tape("cream", TW - 110, -6, 90, 8)])
    e.update(L.slapped(t, rot1=1.2))
    cx.put(st, e, tbox, t)
    c8p = c8   # v2：到站 140.95，P10 原地站 9.75 秒（不超过 10 秒），不用再挪
    # 笔：在模板上打勾、写 “filled-in template”
    t0 = W.s("P10", "filled-in") - 0.3
    cx.point(t0, t0 + 1.0, R_, "pen")
    px, py = L.tip((c8p, YU), R_, L.PEN_TIP)
    cx.put(st, L.path("P10-tick", px - 6, py - 30, 60, 46, [L.stroke("M 4 24 L 20 40 L 56 4", GREEN, 6, t=t0 + 0.15, dur=0.35)], show=L.show(t0 + 0.15)))
    cx.put(st, L.text("P10-tpl-label", "filled-in template", tbox[0] + 6, tbox[3] + 6, "marker", 24, MUTED,
                      wipe=L.wipe(t0 + 0.45, 0.5), show=L.show(t0 + 0.45)), (tbox[0], tbox[3] + 4, tbox[0] + 230, tbox[3] + 36), t0 + 0.45)
    # 举高教鞭：模板上方点出三张决定卡（开头那三张，缩小）和 “ALTITUDE ↑”
    t0 = W.s("P10", "help") - 0.35
    cx.act("point", R_, t0, t0 + 1.5)
    cx.r.hold("pointer-up", t0 + 0.05, t0 + 1.45)
    ux, uy = L.tip((c8p, YU), R_, L.UP_TIP)
    dk = 0.42
    kids = []
    for i in range(3):
        nm = f"card-decision-{i + 1}"
        kids.append(L.image(f"P10-dec-{i}", V3 + nm + ".png", 36 + i * 118, 6 + [10, 0, 14][i], 352 * dk * 1.0,
                            rotate=[-5, 2, 6][i]))
    grp_w, grp_h = 36 + 2 * 118 + 352 * dk, 442 * dk + 24
    gx, gy = ux - 30, uy - 14 - grp_h
    cx.put(st, {"type": "group", "id": "P10-decisions", "x": r3(gx), "y": r3(gy), "width": r3(grp_w), "height": r3(grp_h),
                "children": kids, "wipe": L.wipe(t0 + 0.3, 0.55), "show": L.show(t0 + 0.3)}, (gx + 30, gy, gx + grp_w, gy + grp_h), t0 + 0.3)
    cx.put(st, L.text("P10-dec-label", "preparing a decision", gx + 40, gy - 40, "marker", 26, NAVY,
                      wipe=L.wipe(t0 + 0.7, 0.5), show=L.show(t0 + 0.7)), (gx + 40, gy - 42, gx + 330, gy - 8), t0 + 0.7)
    ax = max(tbox[2], gx + grp_w) + 30
    cx.put(st, L.path("P10-alt-arrow", ax - 20, gy + 20, 40, tbox[1] + 60 - gy - 10,
                      [L.stroke(f"M 20 {tbox[1] + 60 - gy - 16:.0f} L 20 8 M 6 24 L 20 6 L 34 24", CORAL, 6, t=t0 + 0.35, dur=0.5)],
                      show=L.show(t0 + 0.35)))
    cx.put(st, L.text("P10-alt-word", "ALTITUDE", ax + 22, (gy + tbox[1]) / 2 + 30, "marker", 28, CORAL, rotate=-90,
                      wipe=L.wipe(t0 + 0.6, 0.4), show=L.show(t0 + 0.6)))
    # “What would the model need…?”：问题便签拍在身后
    t = cx.slap(W.s("P10", "What") - 0.3, L_)   # v2：从 model 提前到 What，镜头 150.55 起跟着走之前留够 2.5 秒
    cx.put(st, sticky("P10-need", c8p - 110 - 230, LOW - 180, 230, headline="What would\nthe model need?", t=t, rot=-4),
           (c8p - 110 - 230, LOW - 180, c8 - 110, LOW), t)
    f8 = L.frame_box((c8p - 360, gy - 60, ax + 80, LOW), zig=(c8p, YU), s_max=0.95)
    cam.beats(141.3, 150.55, f8, [(141.4, 60, 0, 0), (143.2, 80, 10, 0.03), (145.3, 90, -30, 0.03)])
    return {"c8": c8p, "f8": f8}
