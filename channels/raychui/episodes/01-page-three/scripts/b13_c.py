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
    c1 = 12640
    cx.walk_pts([(12490, YU), (c1, YU)], 71.95, 76.25, R_)
    # 镜头：开头最后一帧 → 爬坡途中拉远看见上排 → 到站
    cam.via(74.1, (11980, 1640, 0.68))   # y 不再往上提太多：拉远时左下季报卡的下沿不扫进字幕带

    # ------------------------------------------------------------------ P06：账单、邮件，同样的钱有人在做突破
    t = cx.slap(W.s("P06", "pay") - 0.3, L_)
    E["receipt"] = cx.slap_sheet(st, "P06-receipt", "cd", "receipt", t, L_, rot=-3,
                                 tapes=[L.tape("cream", 70, -6, 110, -4)])
    t = cx.slap(W.s("P06", "email") - 0.3, R_)
    e, box = cx.slap_sheet(st, "P06-email", "cd", "email", t, R_, rot=1.5, tapes=[L.tape("sage", 180, -8, 120, 3)])
    # 笔：划掉狠话、写一句软的（spots 是成图左上角起的显示坐标）
    ex, ey = e["x"], e["y"]
    sp = L.spot("cd", "email", "strike")
    t0 = W.s("P06", "harsher") - 0.25
    cx.point(t0, t0 + 1.0, R_, "pen")
    x0, y0 = ex + sp["x"] - 4, ey + sp["y"] + sp["height"] * 0.55
    cx.put(st, L.path("P06-strike", x0, y0 - 10, sp["width"] + 8, 20,
                      [L.stroke(L.wobbly_line(2, 10, sp["width"] + 6, 9, 61), RED, 5, t=t0 + 0.2, dur=0.45)], show=L.show(t0 + 0.2)))
    sw = L.spot("cd", "email", "write")
    t0 = W.s("P06", "soften") - 0.3
    cx.point(t0, t0 + 1.1, R_, "pen")
    cx.put(st, L.text("P06-soft", "Could we find a new date?", ex + sw["x"] + 2, ey + sw["lines_y"][0] - 30, "hand", 25, NAVY,
                      wipe=L.wipe(t0 + 0.2, 0.8), show=L.show(t0 + 0.2)),
           (ex + sw["x"], ey + sw["lines_y"][0] - 32, ex + sw["x"] + 330, ey + sw["lines_y"][0] + 4), t0 + 0.2)
    f1 = L.frame_box((12290, 700, 13170, LOW), zig=(c1, YU), s_max=0.98)
    cam.beats(76.25, 84.65, f1, [(77.7, -70, 0, 0), (80.4, 70, 0, 0), (81.45, 80, -10, 0.018), (83.55, 100, -15, 0.035)])

    # 走到 c2：另一个人、同样的账单，突破
    c2 = 13460
    cx.walk(c2, 84.65, 86.9)
    t = cx.slap(W.s("P06", "bill") - 0.3, L_)
    cx.slap_sheet(st, "P06-receipt2", "cd", "receipt", t, L_, rot=4, tapes=[L.tape("kraft", 60, -8, 110, 6)])
    t = cx.slap(W.s("P06", "medical") - 0.3, R_)
    E["bt"] = cx.slap_sheet(st, "P06-breakthrough", "cd", "breakthrough", t, R_, rot=-1.5,
                            tapes=[L.tape("cream", 40, -10, 120, -8), L.tape("cream", 520, -6, 110, 7)])
    f2 = L.frame_box((13120, 660, 14160, LOW), zig=(c2, YU), s_max=0.98)
    cam.beats(86.9, 89.45, f2, [(87.2, -60, 0, 0), (88.3, 70, 0, 0)])

    # ------------------------------------------------------------------ P07：抱负与了解；Felix 的文章；复杂任务 vs 搜索框；X 帖 5.4m
    c3 = 14330
    cx.walk(c3, 89.45, 92.0)
    t = cx.slap(93.3, R_)
    e, box = cx.slap_sheet(st, "P07-ambition", "cd", "ambition", t, R_, rot=1, tapes=[L.tape("sage", 200, -8, 120, -3)])
    # 教鞭举高点第一行（AMBITION），平举点第二行（WHAT YOU KNOW）
    cx.act("point", R_, 94.45, 96.35)
    cx.r.hold("pointer-up", 94.5, 96.3)
    cx.point(97.0, 100.3, R_, "pointer")
    t = cx.slap(100.56, L_)
    E["essay"] = cx.slap_sheet(st, "P07-essay", "sources", "essay-title", t, L_, rot=-2, gap=-10,
                               tapes=[L.tape("kraft", 30, -10, 120, -10), L.tape("kraft", 470, -8, 110, 9)])
    f3 = L.frame_box((13660, 680, 14910, LOW), zig=(c3, YU), s_max=1.0)
    cam.beats(92.0, 102.8, f3, [(93.2, 80, 0, 0), (94.5, 100, -10, 0.04), (97.0, 110, 10, 0.04), (100.4, -30, 0, 0.04)])

    c4 = 15150
    cx.walk(c4, 102.8, 105.0)
    t = cx.slap(W.s("P07", "complex") - 0.3, L_)
    cx.slap_sheet(st, "P07-complex", "cd", "complex-jobs", t, L_, rot=-1.5, tapes=[L.tape("cream", 180, -10, 120, 4)])
    t = cx.slap(W.s("P07", "search") - 0.3, R_)
    cx.slap_sheet(st, "P07-search", "cd", "searchbox", t, R_, rot=2, tapes=[L.tape("sage", 130, -12, 90, -6)])
    from b13_e import up_card, pointer_up     # b13_e 引用本模块，只能在这里取
    t0 = W.s("P07", "typing") - 0.35
    pointer_up(cx, t0, R_, 0.9)
    # 举到头顶上方贴住：随后他往右走到 X 帖，从卡下面过，不挡字
    up_card(cx, st, "P07-typing", "cd", "typing-aid", t0, R_, (c4, YU), right_of_tip=120, lift=20, rot=-2.5)
    f4 = L.frame_box((14590, 650, 15620, LOW), zig=(c4, YU), s_max=1.0)
    cam.beats(105.0, 110.45, f4, [(105.3, -80, 0, 0), (108.55, 60, 0, 0)])

    c5 = 15680
    cx.walk(c5, 110.45, 111.85)
    t = cx.slap(111.87, R_)
    XW = 640
    e, box = cx.slap_sheet(st, "P07-xpost", "sources", "xpost", t, R_, width=XW, rot=0.8,
                           tapes=[L.tape("cream", 60, -10, 130, -6), L.tape("cream", 470, -8, 120, 8)])
    L.BLOCKS.items[-1]["box"] = (box[0], box[1] + 120, box[2], box[3])  # 要读的是帖子下半（正文和 5.4m Views），上半配图可以出画
    k = XW / 560
    circ = L.spot("sources", "xpost", "views_5.4m")["circle"]
    ccx, ccy = e["x"] + circ["center"][0] * k, e["y"] + circ["center"][1] * k
    rx, ry = circ["rx"] * k + 8, circ["ry"] * k + 8
    t0 = W.s("P07", "views") - 0.45
    cx.point(t0, t0 + 1.3, R_, "pen")
    cx.put(st, L.path("P07-views-ring", ccx - rx - 10, ccy - ry - 10, 2 * rx + 20, 2 * ry + 20,
                      [L.stroke(L.wobbly_ellipse(rx + 10, ry + 10, rx, ry, 71), CORAL, 5, t=t0 + 0.2, dur=0.55)], show=L.show(t0 + 0.2)))
    f5 = L.frame_box((15770, box[1] + 120, box[2] + 20, LOW), zig=(c5, YU), s_max=0.95)
    cam.hold(111.85, t0, f5)
    # “five million views”：笔圈数字时镜头推近（他在指），停 3 秒
    fz = (r3(ccx - 60), r3(ccy - 40), 1.32)
    cam.hold(t0 + 0.75, 116.0, fz)

    # ------------------------------------------------------------------ P08：文件夹里的四张分隔卡
    c6 = 16400
    cx.walk(c6, 116.0, 117.8)
    t = cx.slap(117.9, R_)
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
    f6 = L.frame_box((c6 + 100, pocket - 176 - 125 - 10, c6 + 760, LOW), zig=(c6, YU), s_max=0.9)
    cam.beats(117.8, 127.55, f6, [(118.0, 40, 0, 0), (123.7, 60, -20, 0.03), (126.0, 90, -30, 0.045)])

    # ------------------------------------------------------------------ P09：两小时 → 五分钟（时间尺），例行工作
    RW = 600  # 时间尺显示宽（素材 760，缩小，刻度与单位照旧）
    R0 = 17200
    c7 = R0 + RW + 110
    cx.walk(c7, 127.55, 131.3)
    t = cx.slap(131.3, L_)
    rk = RW / 760
    stamp = {"type": "part", "part": "stamp", "id": "P09-suppose", "x": RW * 0.36, "y": -66, "width": 170, "rotate": -5,
             "params": {"src": L.FULL + "cd/stamp-suppose.png"}}
    e, rbox = L.sheet("P09-ruler", "main", "ruler-2h", R0, LOW - 96 * rk, RW, children=[stamp], shadow=True,
                      tapes=[L.tape("kraft", -26, 30, 64, -62), L.tape("kraft", RW - 36, 30, 64, 60)])
    e.update(L.slapped(t, rot1=-0.6))
    cx.put(st, e, (rbox[0], rbox[1] - 64, rbox[2], rbox[3]), t)
    x_of = lambda sec: R0 + (40 + (RW / rk - 80) * sec / 7200) * rk  # noqa: E731
    t = cx.slap(132.1, L_)
    m2 = x_of(7200)
    cx.put(st, sticky("P09-flag-2h", c7 - 110 - 170, rbox[1] - 158, 170, headline="2 hours", body="writing it yourself", t=t, rot=-3,
                      kids=[L.path("P09-flag-2h-arrow", 170 - 18 - (c7 - 110 - m2), 128, 30, 40,
                                   [L.stroke("M 15 2 L 15 34 M 5 24 L 15 36 L 25 24", NAVY, 4)])]),
           (c7 - 110 - 170, rbox[1] - 158, c7 - 110, rbox[1] - 10), t)
    c7b = R0 + 250
    cx.walk(c7b, 133.0, 134.6)
    t = cx.slap(W.s("P09", "five") - 0.3, L_)
    m5 = x_of(300)
    cx.put(st, sticky("P09-flag-5m", c7b - 110 - 180, rbox[1] - 158, 180, headline="~5 minutes", body="with Claude", paper="mint", t=t, rot=3,
                      kids=[L.path("P09-flag-5m-arrow", m5 - (c7b - 110 - 180) - 15, 128, 30, 40,
                                   [L.stroke("M 15 2 L 15 34 M 5 24 L 15 36 L 25 24", NAVY, 4)])]),
           (c7b - 110 - 180, rbox[1] - 158, c7b - 110, rbox[1] - 10), t)
    # 例行工作：举高教鞭从 5 分钟旗上方点出来
    t0 = W.s("P09", "routine") - 0.35
    cx.act("point", L_, t0, t0 + 1.2)
    cx.r.hold("pointer-up", t0 + 0.05, t0 + 1.15)
    tipx, tipy = L.tip((c7b, YU), L_, L.UP_TIP)
    rw_, rh_, rdx, rdy, rcw, rch, _ = L.sheet_box("cd", "routine")
    e, box = L.sheet("P09-routine", "cd", "routine", tipx + 140 - rcw - rdx, tipy - 40 - rch - rdy, None, shadow=True,
                     tapes=[L.tape("sage", 80, -10, 100, -5)])
    e.update({"wipe": L.wipe(t0 + 0.3, 0.5), "show": L.show(t0 + 0.3), "rotate": -2})
    cx.put(st, e, box, t0 + 0.3)
    f7 = L.frame_box((box[0] - 20, box[1] - 20, c7 + 60, LOW), zig=(c7, YU), s_max=0.92)
    cam.beats(131.3, 138.3, f7, [(131.4, 50, 0, 0), (133.0, -70, 0, 0), (136.5, -90, -40, 0)])

    # ------------------------------------------------------------------ P10：高度——从填模板到为决定做准备
    c8 = 18160
    cx.walk(c8, 138.3, 140.05)
    t = cx.slap(140.13, R_)
    TW = 380
    tk = TW / 1152
    e, tbox = L.sheet("P10-template", "opening-v2", "page3-sheet", c8 + 110 - 36 * tk, LOW - 600 * tk - 36 * tk, TW, shadow=False,
                      tapes=[L.tape("cream", 20, -6, 90, -8), L.tape("cream", TW - 110, -6, 90, 8)])
    e.update(L.slapped(t, rot1=1.2))
    cx.put(st, e, tbox, t)
    # 笔：在模板上打勾、写 “filled-in template”
    t0 = W.s("P10", "filled-in") - 0.3
    cx.point(t0, t0 + 1.0, R_, "pen")
    px, py = L.tip((c8, YU), R_, L.PEN_TIP)
    cx.put(st, L.path("P10-tick", px - 6, py - 30, 60, 46, [L.stroke("M 4 24 L 20 40 L 56 4", GREEN, 6, t=t0 + 0.15, dur=0.35)], show=L.show(t0 + 0.15)))
    cx.put(st, L.text("P10-tpl-label", "filled-in template", tbox[0] + 6, tbox[3] + 6, "marker", 24, MUTED,
                      wipe=L.wipe(t0 + 0.45, 0.5), show=L.show(t0 + 0.45)), (tbox[0], tbox[3] + 4, tbox[0] + 230, tbox[3] + 36), t0 + 0.45)
    # 举高教鞭：模板上方点出三张决定卡（开头那三张，缩小）和 “ALTITUDE ↑”
    t0 = W.s("P10", "help") - 0.35
    cx.act("point", R_, t0, t0 + 1.5)
    cx.r.hold("pointer-up", t0 + 0.05, t0 + 1.45)
    ux, uy = L.tip((c8, YU), R_, L.UP_TIP)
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
    t = cx.slap(W.s("P10", "model") - 0.3, L_)
    cx.put(st, sticky("P10-need", c8 - 110 - 230, LOW - 180, 230, headline="What would\nthe model need?", t=t, rot=-4),
           (c8 - 110 - 230, LOW - 180, c8 - 110, LOW), t)
    f8 = L.frame_box((c8 - 360, gy - 60, ax + 80, LOW), zig=(c8, YU), s_max=0.95)
    cam.beats(140.05, t_end, f8, [(140.1, 60, 0, 0), (143.2, 80, 10, 0.03), (145.3, 90, -30, 0.03), (147.9, -30, -20, 0.03)])
    return {"c8": c8, "f8": f8}
