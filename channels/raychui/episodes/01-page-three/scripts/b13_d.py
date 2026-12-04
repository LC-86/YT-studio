"""D 章（P11–P13，151.308–203.605）：上排接着往右；末尾从上排往左下走到首页左侧 HS_L（E 章开始）。"""

import b13_lib as L
from b13_c import YU, LOW, sticky
from b13_lib import L_, R_, W, NAVY, CORAL, RED, MUTED, GREEN, r3

HS_L = 20940  # 首页左侧停留点（首页一排 y=2050）；D 末尾下坡落到这里


def label(id_, s, x, y, size=22, color=NAVY, t=None, rot=0):
    e = L.text(id_, s, x, y, "marker", size, color, rotate=rot)
    if t is not None:
        e.update({"wipe": L.wipe(t, 0.45), "show": L.show(t)})
    return e


def build(cx, t_end=203.605):
    cam, st = cx.cam, "d"

    # ------------------------------------------------------------------ P11：一步一步——改段落、写信、修代码
    d1 = 18820
    cx.walk(d1, 150.7, 152.75)
    cam.via(151.75, (18480, 900, 0.62))  # 章间：走的时候拉远，看见 C 章的整排和前面的空纸
    z = d1
    steps = [("paragraph", "Edit"), ("letter", "Write"), ("code", "Fix")]
    for i, (nm, word) in enumerate(steps):
        tl = W.s("P11", word)
        if i:
            cx.walk(z + 290, max(cx.r.acts[-1]["end"], tl - 1.1), tl - 0.3)
            z += 290
        t = cx.slap(tl - 0.3, R_, d=0.6)
        cx.slap_sheet(st, f"P11-{nm}", "cd", f"step-{nm}", t, R_, feet=(z, YU), rot=[-1.5, 1.2, -0.8][i],
                      tapes=[L.tape(["cream", "sage", "kraft"][i], 110, -10, 90, [-5, 4, -3][i])])
    # “carries a guess”：举高教鞭，在代码卡上方点出便签
    t0 = W.s("P11", "guess") - 0.45
    cx.act("point", R_, t0, t0 + 1.3)
    cx.r.hold("pointer-up", t0 + 0.05, t0 + 1.25)
    ux, uy = L.tip((z, YU), R_, L.UP_TIP)
    cx.put(st, sticky("P11-guess", ux - 120, uy - 14 - 190, 250, headline="Each request\n= your guess\nat the fix", paper="kraft",
                      anim={"wipe": L.wipe(t0 + 0.3, 0.45), "show": L.show(t0 + 0.3), "rotate": 3}),
           (ux - 120, uy - 204, ux + 130, uy - 14), t0 + 0.3)
    f1 = L.frame_box((d1 + 100, uy - 220, z + 420, LOW), zig=(d1, YU), s_max=0.95)
    cam.beats(152.75, 164.9, f1, [(155.6, -60, 0, 0), (157.0, 0, 0, 0), (158.3, 60, 0, 0), (162.0, 90, -50, 0.03)])

    # ------------------------------------------------------------------ P12：从修一个崩溃到让应用少崩溃；三项前提
    d2 = z + 700
    cx.walk(d2, 164.9, 167.0)
    t = cx.slap(W.s("P12", "crash") - 0.3, R_)
    e, dlg = cx.slap_sheet(st, "P12-dialog", "cd", "crash-dialog", t, R_, rot=-1, tapes=[L.tape("cream", 140, -10, 100, -4)])
    t0 = W.s("P12", "keep") - 0.4
    cx.act("point", R_, t0, t0 + 1.4)
    cx.r.hold("pointer-up", t0 + 0.05, t0 + 1.35)
    ux, uy = L.tip((d2, YU), R_, L.UP_TIP)
    tag = L.image("P12-felix", L.FULL + "cd/tag-felix-account.png", -30, -46, 230, rotate=-6)
    gx, gy = ux - 110, uy - 14 - 200
    cx.put(st, sticky("P12-goal", gx, gy, 280, title="Goal", headline="keep the apps\nfrom crashing", paper="yellow", kids=[tag],
                      anim={"wipe": L.wipe(t0 + 0.3, 0.45), "show": L.show(t0 + 0.3), "rotate": -2}),
           (gx - 30, gy - 46, gx + 280, gy + 200), t0 + 0.3)
    f2a = L.frame_box((dlg[0] - 60, gy - 60, dlg[2] + 80, LOW), zig=(d2, YU), s_max=0.95)
    cam.beats(167.0, 173.0, f2a, [(167.7, 40, 0, 0), (171.0, 60, -40, 0.02)])

    d3 = d2 + 650
    cx.walk(d3, 173.0, 174.9)
    t = cx.slap(W.s("P12", "reports") - 0.68, R_)
    e, rep = cx.slap_sheet(st, "P12-reports", "cd", "crash-reports", t, R_, rot=1.5, tapes=[L.tape("kraft", 150, -12, 110, 5)])
    t = cx.slap(W.s("P12", "match") - 0.3, L_)
    e, ver = cx.slap_sheet(st, "P12-version", "cd", "version-commit", t, L_, rot=-1.2, tapes=[L.tape("sage", 170, -12, 110, -6)])
    d4 = d3 + 600
    cx.walk(d4, 179.4, 180.9)
    os_ = []
    for i, (nm, word, gap, top) in enumerate([("windows", "Windows", 0, None), ("macos", "macOS", 235, None), ("linux", "Linux", 118, LOW - 150 - 160)]):
        tl = W.s("P12", word)
        t = cx.slap(tl - 0.3, R_, d=0.55)
        e, b = cx.slap_sheet(st, f"P12-os-{nm}", "cd", f"os-{nm}", t, R_, feet=(d4, YU), gap=gap, top=top, rot=[-2, 2.5, -1][i])
        os_.append(b)
    cx.act("present", R_, 183.2, 184.9)
    f2b = L.frame_box((ver[0] - 30, gy - 50, os_[1][2] + 40, LOW), zig=(d4, YU), s_max=0.8)
    cam.beats(174.9, 184.9, f2b, [(175.3, 40, 0, 0), (177.0, -50, 0, 0), (179.4, 0, 0, 0), (181.3, 60, 0, 0), (183.3, 40, 0, 0.03)])

    # ------------------------------------------------------------------ P13：台阶——一直问下一步；做不到就退回能检查的那一级
    d5 = d4 + 500
    cx.walk(d5, 184.9, 186.75)
    t = cx.slap(W.s("P13", "asking") - 0.2, R_)
    sw, sh, sdx, sdy, scw, sch, sk = L.sheet_box("cd", "staircase")
    sx, sy = d5 + 110 - sdx, LOW - sch - sdy
    kids = []
    labels = ["fix one crash", "keep apps\nstable", "…", "…", ""]
    for k, s in enumerate(labels):
        if not s:
            continue
        spt = L.spot("cd", "staircase", f"step{k + 1}")
        kids.append(L.text(f"P13-step{k + 1}", s, spt["x"] + 2, spt["y"] - 2, "marker", 17 if "\n" in s else 19, NAVY,
                           style={"whiteSpace": "pre-line", "lineHeight": 0.95}))
    e, stair = L.sheet("P13-stairs", "cd", "staircase", sx, sy, None, children=kids, shadow=True,
                       tapes=[L.tape("cream", 30, -8, 110, -6), L.tape("cream", sw - 140, -8, 110, 6)])
    e.update(L.slapped(t, rot1=0))
    cx.put(st, e, stair, t)

    def step_xy(k):
        spt = L.spot("cd", "staircase", f"step{k}")
        return sx + spt["x"], sy + spt["y"]

    # “what comes next”：走到台阶顶
    top_z = d5 + 350
    cx.walk(top_z, 188.1, 189.15)
    t0 = W.s("P13", "deliver") - 0.6
    cx.act("point", R_, t0, t0 + 1.2)
    cx.r.hold("pointer-up", t0 + 0.05, t0 + 1.15)
    ux, uy = L.tip((top_z, YU), R_, L.UP_TIP)
    cx.put(st, L.path("P13-cant", ux - 26, uy - 60, 52, 52,
                      [L.stroke("M 6 6 L 46 46", RED, 6, t=t0 + 0.3, dur=0.2), L.stroke("M 46 6 L 6 46", RED, 6, t=t0 + 0.5, dur=0.2)],
                      show=L.show(t0 + 0.3)))
    # “step back to the last level where you can check its work”：退回第二级，笔打勾
    s2x, s2y = step_xy(2)
    back_z = s2x + 30 - L.PEN_TIP[0]
    cx.walk(back_z, 190.45, 191.45)
    t0 = W.s("P13", "check") - 0.5
    cx.point(t0, t0 + 1.0, R_, "pen")
    px, py = L.tip((back_z, YU), R_, L.PEN_TIP)
    cx.put(st, L.path("P13-ok", px - 10, py - 40, 60, 48, [L.stroke("M 4 26 L 22 42 L 56 4", GREEN, 6, t=t0 + 0.15, dur=0.3)], show=L.show(t0 + 0.15)))
    cx.put(st, label("P13-ok-word", "you can check here", px + 50, py - 26, 20, GREEN, t0 + 0.4), (px + 50, py - 28, px + 260, py), t0 + 0.4)
    # “Go make me a million dollars”：回到台阶顶，举高教鞭在最上一级放钱袋
    cx.walk(top_z, 193.2, 193.95)
    t0 = W.s("P13", "million") - 0.4
    cx.act("point", R_, t0, t0 + 1.2)
    cx.r.hold("pointer-up", t0 + 0.05, t0 + 1.15)
    bw, bh, bdx, bdy, bcw, bch, _ = L.sheet_box("cd", "moneybag")
    s5x, s5y = step_xy(5)
    bx, by = ux - bcw * 0.45 - bdx, s5y - 16 - bch - bdy
    e, bag = L.sheet("P13-moneybag", "cd", "moneybag", bx, by, None)
    e.update({"wipe": L.wipe(t0 + 0.3, 0.4), "show": L.show(t0 + 0.3), "rotate": 4})
    cx.put(st, e, bag, t0 + 0.3)
    cx.put(st, label("P13-1m", "“make me $1M”", bag[0] - 10, bag[1] - 34, 22, CORAL, t0 + 0.5), (bag[0] - 10, bag[1] - 36, bag[0] + 200, bag[1]), t0 + 0.5)
    # “Fable three hundred”：便签拍在身旁一闪（玩笑）
    t = cx.slap(W.s("P13", "Fable") - 0.3, R_)
    cx.put(st, sticky("P13-fable", top_z + 110, LOW - 150, 210, headline="Fable 300?", body="(joke)", paper="mint", t=t, rot=5),
           (top_z + 110, LOW - 150, top_z + 320, LOW), t)
    f3 = L.frame_box((stair[0] - 40, bag[1] - 50, top_z + 340, LOW), zig=(top_z, YU), s_max=0.9)
    cam.beats(186.75, 200.4, f3, [(187.0, -40, 0, 0), (188.1, 30, 0, 0), (189.3, 50, -30, 0.02), (190.45, -40, 0, 0.02),
                                 (193.2, 40, -30, 0.02), (196.0, 80, 0, 0.02)])

    # ------------------------------------------------------------------ 下坡到首页左侧（E 章 P14 从这里开始）
    cx.walk_pts([(HS_L, 2050)], 200.4, 203.6, L_)
    return {"HS_L": HS_L}
