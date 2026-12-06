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
BOARD_Y = 1380            # 四问板成图上沿：上排卡的下沿（YH−355）高过小炸头顶，他从板前走过只经过下排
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


def blank_band(cx, sid, id_, t, h_img=195):
    """盖纸换字的第一步：在标题带上从左往右刷一条空白（0.25 秒），盖住旧标题。"""
    x, y = hp(64.0, 155.2)
    w = 572 * HP_K
    hh = max(h_img, 195) * w / 715
    cx.put(sid, L.path(f"{id_}-blank", x, y, w, hh,
                       [{"d": f"M 0 {hh / 2:.1f} L {w:.1f} {hh / 2:.1f}", "stroke": "#FBFAF6", "strokeWidth": r3(hh), "linecap": "butt",
                         "linejoin": "round", "draw": L.b.draw(t, 0.25)}], show=L.show(t)))


def swap_headline(cx, sid, id_, name, t, box, h_img=195):
    """盖纸换字：先刷空白，0.3 秒后从左往右擦出新标题。
    过渡帧里只有半截旧字或半截新字（v1 直接擦出，新旧半截拼成“Efforncile your finanunts”）。"""
    blank_band(cx, sid, id_, t, h_img)
    cx.put(sid, headline(id_, name, t + 0.3), box, t + 0.3)


def fidget(cx, t0, dx, d=0.8):
    """回访站点里拆开长站：往旁边迈一步再收回。中间停顿 0.2 秒（不到 0.5 秒，预演报告不算停留点，回访仍只停在首访的位置）。"""
    x0 = cx.r.path[-1]["x"]
    out = (d - 0.2) / 2
    cx.walk(x0 + dx, t0, t0 + out)
    cx.walk(x0, t0 + out + 0.2, t0 + d)
    return t0 + d


def sway(cam, t0, t1, f, dx=10):
    """回访站点里镜头的缓摆：t0、t1 两头正好在取景 f 上（回访停留点要和首访同一取景），中间横移 dx 画面像素再回来。"""
    tm = (t0 + t1) / 2
    fm = (f[0] + dx / f[2], f[1], f[2])
    cam.hold(t0, tm, f, fm)
    cam.hold(tm, t1, fm, f)


PEEL = []   # P20 开头小炸揭掉的 P14 左侧旧卡（分析卡、圈、提示词卡、追踪代码卡）


def peel(e, t, d=0.35):
    """揭掉：t 起 d 秒里往上提一点、淡出。e 已有不透明度关键帧时接在后面。"""
    op = e.get("opacity")
    if isinstance(op, dict) and "keys" in op:
        op["keys"] += [{"t": r3(t), "v": 1}, {"t": r3(t + d), "v": 0}]
    else:
        e["opacity"] = {"keys": [{"t": r3(t), "v": 1}, {"t": r3(t + d), "v": 0}]}
    ty = e.get("translateY")
    if isinstance(ty, dict) and "keys" in ty:
        ty["keys"] += [{"t": r3(t), "v": 0}, {"t": r3(t + d), "v": -24}]
    else:
        e["translateY"] = {"keys": [{"t": r3(t), "v": 0}, {"t": r3(t + d), "v": -24}]}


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
F_E3 = L.frame_box((22150, BOARD_Y + 20, 23420, YH - 10), zig=(E3, YH), s_max=0.95)
F_G = L.frame_box((22740, 1300, 24220, YH - 10), zig=(G, YH), s_max=0.9)


def build(cx, t_end=267.0):
    cam, st = cx.cam, "home"

    # ------------------------------------------------------------------ P14：假设的首页
    # 到达 HS_L（203.6，朝左）→ 回身把首页剪报拍在右边：原标题 Reconcile your accounts、Hypothetical 角标随页落下
    t = cx.slap(202.6, R_)   # v2：提前 1 秒，小炸一落地就拍（v1 202–203.6 秒是空纸）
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
    dring = ring("P14-drop-ring", dc, drop["r"] + 6, drop["r"] - 14, W.s("P14", "drop") + 0.05, 31)
    cx.put(st, dring)
    PEEL.extend([e, dring])

    # “fewer purchases per hundred visitors”：笔在首页下边写页边问题（一直留着）
    t0 = W.s("P14", "fewer") - 0.2
    cx.point(t0, t0 + 1.3, R_, "pen")
    px, py = L.tip((HS_L, YH), R_, L.PEN_TIP)
    q = label("P14-why", "Why are sales down?", px - 4, 1810, 26, CORAL, t0 + 0.2, rot=-2)
    q["wipe"] = L.wipe(t0 + 0.2, 0.9)
    cx.put(st, q, (px - 4, 1808, px + 276, 1844), t0 + 0.2)

    # “act like a marketing expert … rewrite the home page”：往左走一步，提示词卡拍在左下（v2：走开再回来，P14 不再原地站 19 秒；
    # 提示词卡也离追踪代码卡远一些，后者只压住它右边一小半）
    hs_p = HS_L - 150
    cx.walk(hs_p, 209.15, 209.75, facing=L_)
    t = cx.slap(W.s("P14", "ask") - 0.3, L_)
    e, _ = cx.slap_sheet(st, "P14-prompt", "ef", "role-prompt", t, L_, feet=(hs_p, YH), rot=-1.5, tapes=[L.tape("sage", 150, -12, 110, -4)])
    PEEL.append(e)
    cx.walk(HS_L, 213.6, 214.2, facing=R_)
    # “a slicker headline”：回身举高教鞭点标题，盖纸换字
    t0 = W.s("P14", "slicker") - 0.4
    pointer_up(cx, t0, R_, 1.2)
    swap_headline(cx, st, "P14-hl-harmony", "hl-harmony", t0 + 0.3, hp_box("headline_band"))
    # “if your tracking code broke”：追踪代码卡拍在左下，压住提示词卡右边；推到 broke，新标题单独留够 2 秒
    t = cx.slap(W.s("P14", "broke") + 0.1, L_, d=0.6)
    e, _ = cx.slap_sheet(st, "P14-tracking", "ef", "tracking-code", t, L_, rot=2.0, tapes=[L.tape("kraft", 120, -12, 100, 5)])
    PEEL.append(e)
    # “can a prettier headline tell you that?”：再点一下标题，摊手
    t0 = W.s("P14", "prettier") - 0.35
    pointer_up(cx, t0, R_, 1.0)
    t1 = W.e("P14", "that", after=220.5)
    cx.act("shrug", R_, t0 + 1.1, 221.5)
    cam.beats(202.45, 222.0, F_HSL, [(204.3, -40, 10, 0), (205.5, -60, -20, 0.02), (207.1, 30, 20, 0.02), (208.7, 60, 10, 0.02),
                                    (210.4, -40, 20, 0), (212.2, -70, 20, 0.02), (213.9, -10, 0, 0), (215.5, 90, -30, 0.05)], move=1.0)
    # v2：换标题后镜头不再动——新标题单独留 2 秒、追踪代码卡落下后留 2.5 秒都要镜头静止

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
    # 第 n 问放在哪一格（slot 1 左上、2 右上、3 左下、4 右下）。小炸在左边翻 1、2，读第 2 问时走到右边（从板前走过，只经过已读的 2 和还没翻的 4，
    # 上排在头顶以上不挡），再翻 3、4
    # v3：按读的顺序摆——1 左上、2 右上、3 左下、4 右下。读第 2 问时它在上排（高过小炸头顶），他走向右边只经过还没翻的下排两张
    #     （v2 第 2 问在左下，小炸念到它时正好从它前面走过）
    order = {1: 1, 2: 2, 3: 3, 4: 4}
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
    def flip_at(n, word, facing, up, d=1.3):
        t0 = W.s("P16", word) - (0.0 if n == 3 else 0.45)
        if up:
            pointer_up(cx, t0, facing, d)
        else:
            cx.point(t0, t0 + 1.0, facing, "pointer")
        return t0 + 0.3

    # v2：板落下后退开一步看全板（E3 不再原地站 16 秒）；1 号在左上（举高教鞭）、2 号在左下（平指），再走到右边翻 3、4
    cx.walk(E3 - 60, 238.6, 239.2, facing=L_)
    flip_t[1] = flip_at(1, "expert", R_, True)
    flip_t[2] = flip_at(2, "original", R_, True, d=0.95)     # v3：第 2 问在右上，举高教鞭
    t_m = W.s("P16", "methods") + 0.3
    cx.walk(G, flip_t[2] + 0.7, t_m - 0.05, facing=R_)
    cx.point(t_m, t_m + 1.0, L_, "pointer")                  # v3：第 3 问在左下，平指
    flip_t[3] = t_m + 0.3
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
    ta = t_m - 0.05    # 到达 G 的时刻（回访同一取景）
    fg2 = L.frame_box((bbox[0] + 250, bbox[1] - 20, G + 120, bbox[3] + 10), zig=(G, YH), s_max=1.05)
    gx, gy, gz = (fg2[0] - F_G[0]) * F_G[2], (fg2[1] - F_G[1]) * F_G[2], fg2[2] / F_G[2] - 1
    # v2：第 4 问翻开后微调一次（DEPTH 标签留在画内），四问齐静住 4 秒（v1 一直漂、往下压，DEPTH 标签出顶，四问齐连续读不满 4 秒）
    cam.beats(ta, 257.6, F_G, [(ta + 0.3, gx, gy, gz), (flip_t[4] - 0.2, gx - 40, gy - 20, gz), (256.5, gx + 130, gy - 10, gz + 0.02)], move=1.0)

    # ------------------------------------------------------------------ P17：用这些答案重写任务
    # v2：往右挪一步再拍任务卡（G 不再原地站 18 秒）
    ga = G + 120
    cx.walk(ga, 257.6, 258.7, facing=R_)
    t = cx.slap(W.s("P17", "rewrite") - 0.3, R_, d=0.55)
    aw, ah, adx, ady, acw, ach, ak = L.sheet_box("ef", "assignment")
    blank = L.spot("ef", "assignment", "blank_lines")
    a_top_img = 1850 - blank["baselines"][0]
    e, abx = cx.slap_sheet(st, "P17-assignment", "ef", "assignment", t, R_, feet=(ga, YH), top=a_top_img + ady, rot=-1,
                           tapes=[L.tape("cream", 60, -10, 100, -5), L.tape("cream", aw - 170, -10, 100, 4)])
    t0 = t - 0.3 + 0.58
    cx.point(t0, t0 + 1.3, R_, "pen")
    tx0, by0 = e["x"] + blank["point"][0], e["y"] + blank["baselines"][0]
    w_ = label("P17-rewrite", "Rewrite the assignment", tx0, by0 - 30, 26, CORAL, t0 + 0.2)
    w_["wipe"] = L.wipe(t0 + 0.2, 0.9)
    cx.put(st, w_, (tx0, by0 - 32, tx0 + 330, by0 + 2), t0 + 0.2)
    # “Watch what happens to the very first step”
    t0 = W.s("P17", "Watch") + 0.1
    cx.act("present", R_, t0, t0 + 1.2)                       # v3：摊手指向任务卡（v2 教鞭横过 Rewrite the assignment）
    fa = L.frame_box((ga - 110, abx[1] - 40, abx[2] + 30, YH - 10), zig=(ga, YH), s_max=1.08)
    # v2：任务卡写完先静住（独留 2 秒连续读满），再慢挪两拍
    cam.beats(259.6, 266.5, fa, [(262.8, 40, 10, 0.0), (265.25, 0, 10, 0)], move=1.2)
    return {"HS_L": HS_L, "HS_R": HS_R, "G": G, "E3": E3}
