"""E 章（P14–P17，203.605–267.0）：首页一排（地面 y=2050）。

D 章下坡落在首页左侧 HS_L。P14 全在首页：左侧上格分析卡、下格提示词卡 → 追踪代码卡，标题换成更漂亮的；
末尾走到首页右侧 HS_R（首页第一次来访的两个停留点都在 P14 里走到，后面回首页只停这两处）。
P15 起往右：止痛药、化验单 → 四问板（左侧翻 1、2，走到右侧翻 3、4）→ 任务卡。F 章 P18 的转述答复贴在任务卡上方。
"""

import b13_lib as L
from b13_c import sticky
from b13_d import label
from b13_lib import L_, R_, W, NAVY, CORAL, MUTED, GREEN, r3

YH = 2050                 # 首页一排地面
HAND_H = YH - 158         # 手高 1892
LOWH = YH - 118           # 纸卡默认下沿 1932
HP_W = 852.48             # 首页剪报显示宽（info 建议 1065.6 的 0.8）
HP_K = HP_W / 1065.6      # spots（按 1065.6 显示宽给的）换算倍数
HS_L = 20940              # 首页左侧停留点（D 章下坡落点）
HP_X = HS_L + 140         # 首页成图左上角
HP_Y = YH - 595           # 让标题带下沿比举高教鞭的尖高 20
HS_R = 22046              # 首页右侧停留点
E3 = 22650                # 四问板左侧
G = 23510                 # 四问板右侧（任务卡）
G2 = G - 90               # F 章退开半步，在这里点出转述答复、圈三问（I 章回访这里）
BOARD_Y = 1480            # 四问板成图上沿（上排两格对举高教鞭尖、下排两格对平举教鞭尖）
UP = YH + L.UP_TIP[1]     # 举高教鞭尖的高度 1724
PT = YH + L.POINTER_TIP[1]


def hp(x, y):
    """首页 spots（1065.6 显示坐标）→ 画布坐标。"""
    return HP_X + x * HP_K, HP_Y + y * HP_K


def hp_box(name):
    s = L.spot("homepage", "home-base", name)
    x0, y0 = hp(s["x"], s["y"])
    return x0, y0, x0 + s["w"] * HP_K, y0 + s["h"] * HP_K


def headline(id_, name, t=None, local=False):
    """标题条（hl-*.png）：贴在首页标题带，换标题时从左往右擦出盖住旧的。local：作首页的子元素（相对成图左上角）。"""
    x, y = (64.0 * HP_K, 155.2 * HP_K) if local else hp(64.0, 155.2)
    e = L.image(id_, L.FULL + f"homepage/{name}.png", x, y, 572 * HP_K)
    if t is not None:
        e.update({"wipe": L.wipe(t, 0.45), "show": L.show(t)})
    return e


def up_card(cx, sid, id_, area, name, t0, facing, feet, right_of_tip=120, lift=14, rot=-1.5, width=None, until=None, kids=()):
    """举高教鞭点出来的纸卡：卡面下沿在教鞭尖上方 lift，朝向一侧伸出 right_of_tip。返回 (元素, 卡面外框)。"""
    w, h, dx, dy, cw, ch, k = L.sheet_box(area, name, width)
    tx, ty = L.tip(feet, facing, L.UP_TIP)
    if facing == R_:
        fx0 = tx - (cw - right_of_tip)
    else:
        fx0 = tx + right_of_tip - cw
    fy0 = ty - lift - ch
    e, box = L.sheet(id_, area, name, fx0 - dx, fy0 - dy, width, children=kids, shadow=True)
    e.update({"wipe": L.wipe(t0 + 0.3, 0.45), "show": L.show(t0 + 0.3), "rotate": rot})
    cx.put(sid, e, box, t0 + 0.3, until)
    return e, box


def pointer_up(cx, t0, facing, d=1.3):
    cx.act("point", facing, t0, t0 + d)
    cx.r.hold("pointer-up", t0 + 0.05, t0 + d - 0.05)


def ring(id_, cxy, rx, ry, t, seed, color=CORAL, w=5, dur=0.5):
    x, y = cxy
    return L.path(id_, x - rx - 10, y - ry - 10, 2 * rx + 20, 2 * ry + 20,
                  [L.stroke(L.wobbly_ellipse(rx + 10, ry + 10, rx, ry, seed), color, w, t=t, dur=dur)], show=L.show(t))


def frames(id_, src, x, y, width, t, count=14, fps=30, rot=0.0):
    e = {"type": "frames", "id": id_, "src": src, "fps": fps, "count": count,
         "clock": {"start": r3(t), "end": r3(t + count / fps)}, "x": r3(x), "y": r3(y), "width": width}
    if rot:
        e["rotate"] = rot
    return e


# 首页两个停留点到达时的取景（回访必须一模一样）
F_HSL = L.frame_box((20270, 1330, 21990, YH - 10), zig=(HS_L, YH), s_max=0.9)
F_HSR = L.frame_box((21200, 1360, 22720, YH - 10), zig=(HS_R, YH), s_max=0.9)
F_E3 = L.frame_box((22150, 1420, 23420, YH - 10), zig=(E3, YH), s_max=0.95)
F_G = L.frame_box((22740, 1300, 24220, YH - 10), zig=(G, YH), s_max=0.9)


def build(cx, t_end=267.0):
    cam, st = cx.cam, "home"

    # ------------------------------------------------------------------ P14：假设的首页
    # 到达 HS_L（203.6，朝左）→ 回身把首页剪报拍在右边：原标题 Reconcile your accounts、Hypothetical 角标随页落下
    t = cx.slap(203.62, R_)
    tag = L.image("P14-hypo", L.FULL + "homepage/tag-hypothetical.png", 600, -46, 244.5, rotate=4)
    home, hbox = L.sheet("P14-home", "homepage", "home-base", HP_X, HP_Y, HP_W, shadow=True,
                         children=[headline("P14-hl-reconcile", "hl-reconcile", local=True), tag],
                         tapes=[L.tape("cream", 40, -10, 110, -5), L.tape("cream", HP_W * 0.52, -10, 110, 6)])
    home.update(L.slapped(t, rot1=0))
    cx.put(st, home, hbox, t)

    # “analytics show a drop”：举高教鞭在左上点出分析卡，圈住下跌那一段
    t0 = max(204.45, W.s("P14", "show") - 0.6)
    pointer_up(cx, t0, L_, 1.45)
    e, abox = up_card(cx, st, "P14-analytics", "ef", "analytics", t0, L_, (HS_L, YH), right_of_tip=120, rot=-1.2)
    drop = L.spot("ef", "analytics", "drop")
    ax0, ay0 = e["x"], e["y"]
    dc = (ax0 + drop["center"][0], ay0 + drop["center"][1])
    cx.put(st, ring("P14-drop-ring", dc, drop["r"] + 6, drop["r"] - 14, W.s("P14", "drop") + 0.05, 31))

    # “fewer purchases per hundred visitors”：笔在首页下边写页边问题（一直留着）
    t0 = W.s("P14", "fewer") - 0.2
    cx.point(t0, t0 + 1.3, R_, "pen")
    px, py = L.tip((HS_L, YH), R_, L.PEN_TIP)
    q = label("P14-why", "Why are sales down?", px - 4, 1810, 26, CORAL, t0 + 0.2, rot=-2)
    q["wipe"] = L.wipe(t0 + 0.2, 0.9)
    cx.put(st, q, (px - 4, 1808, px + 276, 1844), t0 + 0.2)

    # “act like a marketing expert … rewrite the home page”：提示词卡拍在左下
    t = cx.slap(W.s("P14", "ask") - 0.3, L_)
    cx.slap_sheet(st, "P14-prompt", "ef", "role-prompt", t, L_, rot=-1.5, tapes=[L.tape("sage", 150, -12, 110, -4)])
    # “a slicker headline”：回身举高教鞭点标题，新标题从左往右擦出
    t0 = W.s("P14", "slicker") - 0.4
    pointer_up(cx, t0, R_, 1.2)
    cx.put(st, headline("P14-hl-harmony", "hl-harmony", t0 + 0.3), hp_box("headline_band"), t0 + 0.3)
    # “if your tracking code broke”：追踪代码卡拍在左下，压住提示词卡大半
    t = cx.slap(W.s("P14", "tracking") - 0.42, L_)
    cx.slap_sheet(st, "P14-tracking", "ef", "tracking-code", t, L_, rot=2.0, tapes=[L.tape("kraft", 120, -12, 100, 5)])
    # “can a prettier headline tell you that?”：再点一下标题，摊手
    t0 = W.s("P14", "prettier") - 0.45
    pointer_up(cx, t0, R_, 1.05)
    t1 = W.e("P14", "that", after=220.5)
    cx.act("shrug", R_, t0 + 1.1, 221.5)
    cam.beats(203.6, 221.5, F_HSL, [(204.3, -40, 10, 0), (205.5, -60, -20, 0.02), (207.1, 30, 20, 0.02), (208.7, 60, 10, 0.02),
                                    (210.4, -40, 20, 0), (212.2, -70, 20, 0.02), (213.9, -10, 0, 0), (215.5, 90, -30, 0.05),
                                    (217.8, -50, 20, 0.02), (219.4, 60, -20, 0.04), (220.4, 20, 0, 0.0)], move=1.0)

    # 走到首页右侧（P15 开头）
    cx.walk(HS_R, 221.52, 224.2, facing=R_)

    # ------------------------------------------------------------------ P15：头痛找止痛药；专科医生要看化验单
    st = "ef"
    t = cx.slap(W.s("P15", "painkiller") - 0.25, R_)
    cx.slap_sheet(st, "P15-painkiller", "ef", "painkiller", t, R_, feet=(HS_R, YH), rot=3, gap=30, tapes=[L.tape("cream", 90, -10, 90, -6)])
    t0 = W.s("P15", "test") - 0.5
    pointer_up(cx, t0, R_, 229.55 - t0)
    e, lab = up_card(cx, st, "P15-lab", "ef", "lab-results", t0, R_, (HS_R, YH), right_of_tip=240, rot=1.2)
    row = L.spot("ef", "lab-results", "highlight_row")["rect"]
    lx0, ly0 = e["x"] + row[0] - 4, e["y"] + row[1]
    th = W.s("P15", "work", after=228.0)
    cx.put(st, L.path("P15-hl", lx0, ly0 - 4, row[2] - row[0] + 8, row[3] - row[1] + 8,
                      [L.stroke(f"M 4 {(row[3] - row[1]) / 2 + 4} L {row[2] - row[0] + 4} {(row[3] - row[1]) / 2 + 4}", "#F5D547", 22, t=th, dur=0.5, opacity=0.55)],
                      show=L.show(th)))
    cam.beats(224.2, 229.6, F_HSR, [(224.8, 60, 0, 0), (226.9, 100, -40, 0.03), (228.4, 130, -30, 0.04)], move=1.0)

    # “That extra piece of work … what the specialist would do”：走到右边空墙前，想
    cx.walk(E3, 229.6, 231.1)
    t0 = W.s("P15", "don't") - 0.1
    cx.act("think", R_, t0, W.e("P15", "do", after=234.5) + 0.1)
    # “That's what Rieseberg means by depth”：四问板拍上墙，四张卡背面朝上（编号 1–4），DEPTH 标签沿用 C 章文件夹那张
    t = cx.slap(W.s("P15", "depth") - 0.4, R_)
    bw, bh, bdx, bdy, bcw, bch, bk = L.sheet_box("ef", "depth-board")
    bx = E3 + L.SLAP_REACH - bdx
    kids = []
    slots = {}
    for i in range(1, 5):
        r = L.spot("ef", "depth-board", f"slot_{i}")["rect"]
        slots[i] = r
    order = {1: 1, 2: 3, 3: 2, 4: 4}  # 第 n 问放在哪一格：小炸先在左边翻左列两张，走到右边翻右列两张
    flip_t = {}
    for n in range(1, 5):
        r = slots[order[n]]
        cxs, cys = (r[0] + r[2]) / 2, (r[1] + r[3]) / 2
        flip_t[n] = None
        kids.append({"n": n, "x": cxs - 166, "y": cys - 120})
    lab_d = L.spot("ef", "depth-board", "depth_label")["rect"]
    dtab = sticky("P15-depth-tab", lab_d[0] + 40, lab_d[1] - 30, 150, headline="DEPTH", paper="kraft", rot=3)
    dtab["rotate"] = 3
    board_t = t

    # ------------------------------------------------------------------ P16：四个问题，按口播一张张翻开
    def flip_at(n, word, facing, up):
        t0 = W.s("P16", word) - (0.0 if n == 3 else 0.45)
        if up:
            pointer_up(cx, t0, facing, 1.3)
        else:
            cx.point(t0, t0 + 1.0, facing, "pointer")
        return t0 + 0.3

    flip_t[1] = flip_at(1, "expert", R_, True)
    flip_t[2] = flip_at(2, "original", R_, False)
    cx.walk(G, flip_t[2] + 0.7, W.s("P16", "methods"), facing=R_)
    flip_t[3] = flip_at(3, "methods", L_, True)
    flip_t[4] = flip_at(4, "evidence", L_, False)
    cards = [frames(f"P16-dq{c['n']}", L.FULL + f"ef/dq-{c['n']}/f-%03d.png", c["x"], c["y"], 332, flip_t[c["n"]],
                    rot=[0, -1.2, 0.8, 1.0, -0.6][c["n"]]) for c in kids]
    board, bbox = L.sheet("P15-board", "ef", "depth-board", bx, BOARD_Y, None, children=cards + [dtab], shadow=True)
    board.update(L.slapped(board_t, rot1=0))
    cx.put(st, board, bbox, board_t)
    for n in range(1, 5):
        r = slots[order[n]]
        L.BLOCKS.add(f"P16-dq{n}-read", (bx + r[0], BOARD_Y + r[1], bx + r[2], BOARD_Y + r[3]), flip_t[n] + 0.4, None, st)
    cam.beats(231.1, flip_t[2] + 0.7, F_E3, [(232.3, 60, 0, 0), (233.9, 20, -20, 0.02), (235.5, -40, 0, 0.0), (237.4, 0, 10, 0),
                                             (238.9, 60, 10, 0.02), (240.4, 30, -10, 0.0), (241.8, 70, -20, 0.02),
                                             (flip_t[1] - 0.2, 40, -50, 0.05), (244.8, 80, -30, 0.04), (flip_t[2] - 0.35, 40, 40, 0.06)], move=1.0)
    # 走到右侧 G：取景 F_G（F 章、I 章回访都用它）
    ta = W.s("P16", "methods")
    fg2 = L.frame_box((bbox[0] + 250, bbox[1] - 20, G + 120, bbox[3] + 10), zig=(G, YH), s_max=1.05)
    gx, gy, gz = (fg2[0] - F_G[0]) * F_G[2], (fg2[1] - F_G[1]) * F_G[2], fg2[2] / F_G[2] - 1
    cam.beats(ta, 258.8, F_G, [(ta + 0.3, gx, gy, gz), (flip_t[4] - 0.2, gx - 50, gy + 30, gz + 0.02), (253.4, gx - 20, gy, gz),
                               (255.1, gx - 80, gy - 10, gz + 0.02), (256.9, gx + 10, gy, gz)], move=1.0)

    # ------------------------------------------------------------------ P17：用这些答案重写任务
    t = cx.slap(W.s("P17", "assignment") - 0.3, R_, d=0.55)
    aw, ah, adx, ady, acw, ach, ak = L.sheet_box("ef", "assignment")
    blank = L.spot("ef", "assignment", "blank_lines")
    a_top_img = 1850 - blank["baselines"][0]
    e, abx = cx.slap_sheet(st, "P17-assignment", "ef", "assignment", t, R_, feet=(G, YH), top=a_top_img + ady, rot=-1,
                           tapes=[L.tape("cream", 60, -10, 100, -5), L.tape("cream", aw - 170, -10, 100, 4)])
    t0 = t - 0.3 + 0.58
    cx.point(t0, t0 + 1.3, R_, "pen")
    tx0, by0 = e["x"] + blank["point"][0], e["y"] + blank["baselines"][0]
    w_ = label("P17-rewrite", "Rewrite the assignment", tx0, by0 - 30, 26, CORAL, t0 + 0.2)
    w_["wipe"] = L.wipe(t0 + 0.2, 0.9)
    cx.put(st, w_, (tx0, by0 - 32, tx0 + 330, by0 + 2), t0 + 0.2)
    sub = label("P17-rewrite-sub", "(use the four answers)", tx0 + 6, by0 + 8, 18, MUTED, t0 + 1.1)
    cx.put(st, sub, (tx0 + 6, by0 + 6, tx0 + 250, by0 + 32), t0 + 1.1)
    # “Watch what happens to the very first step”
    t0 = W.s("P17", "Watch") + 0.1
    cx.point(t0, t0 + 1.2, R_, "pointer")
    fa = L.frame_box((G - 110, abx[1] - 40, abx[2] + 30, YH - 10), zig=(G, YH), s_max=1.08)
    cam.beats(259.9, t_end, fa, [(260.4, 30, 10, 0.02), (261.9, 80, 20, 0.03), (263.3, 20, 0, 0.0), (264.4, 60, 30, 0.03), (265.8, 0, 10, 0)], move=1.0)
    return {"HS_L": HS_L, "HS_R": HS_R, "G": G, "E3": E3}
