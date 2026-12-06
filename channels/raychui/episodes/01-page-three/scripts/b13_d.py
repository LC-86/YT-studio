"""D 章（P11–P13，151.308–203.605）：上排接着往右；末尾从上排往左下走到首页左侧 HS_L（E 章开始）。

v2：P11 开头先拍“一步一步”便签；P12 署名改成对话框下的手写字（不再是便签里的小签，不被纸和胶带裁）；
前提五张卡都贴在小炸左边，齐了以后整组停够 4 秒，他往右走开时不从卡前经过；
P13 台阶放大、小炸一直站在台阶左边，X 在第三级、勾在第二级、“you can check here”写在台阶左上的空白里，FABLE 便签在钱袋右边。
"""

import b13_lib as L
from b13_c import YU, LOW, sticky
from b13_lib import L_, R_, W, NAVY, CORAL, RED, GREEN

HS_L = 20940  # 首页左侧停留点（首页一排 y=2050）；D 末尾下坡落到这里


def label(id_, s, x, y, size=22, color=NAVY, t=None, rot=0):
    e = L.text(id_, s, x, y, "marker", size, color, rotate=rot)
    if t is not None:
        e.update({"wipe": L.wipe(t, 0.45), "show": L.show(t)})
    return e


STAIR_W = 720  # 台阶卡显示宽（v1 617.6）：台阶字从 17–19 px 加到 23 px


def build(cx, t_end=203.605):
    cam, st = cx.cam, "d"
    from b13_e import up_card, pointer_up     # b13_e 引用本模块的 label，只能在这里取

    # ------------------------------------------------------------------ P11：一步一步——改段落、写信、修代码
    d1 = 18820
    cx.walk(d1, 150.55, 152.75)
    # “walk them through one step at a time”：先在手边拍一张便签（v1 这 3.4 秒只有他一个人）
    t = cx.slap(152.85, R_)
    ox0, oy0 = d1 + 112, LOW - 190
    cx.put(st, sticky("P11-onestep", ox0, oy0, 250, title="Earlier models", headline="one step\nat a time", paper="yellow", rot=-2, t=t),
           (ox0, oy0, ox0 + 250, LOW), t)
    z = d1
    steps = [("paragraph", "Edit"), ("letter", "Write"), ("code", "Fix")]
    # 每一步举高教鞭把步骤卡举到头顶上方贴住，再从卡下面走到下一步：卡在头顶以上，走过去不挡字（口播三句只隔 1.3–1.4 秒，走不远）
    for i, (nm, word) in enumerate(steps):
        tl = W.s("P11", word)
        if i:
            cx.walk(z + 290, cx.r.acts[-1]["end"], tl - 0.35)
            z += 290
        t0 = tl - 0.35
        pointer_up(cx, t0, R_, [0.6, 0.55, 1.2][i])
        up_card(cx, st, f"P11-{nm}", "cd", f"step-{nm}", t0, R_, (z, YU), right_of_tip=120, lift=16, rot=[-1.5, 1.2, -0.8][i])
    # “carries a guess”：在手边拍上便签（代码卡在头顶上方，便签在它下面）；提前到 carries，多留 0.5 秒
    t = cx.slap(W.s("P11", "carries") - 0.3, R_)
    gx0, gy0 = z + 112, LOW - 190
    cx.put(st, sticky("P11-guess", gx0, gy0, 250, headline="Each request\n= your guess\nat the fix", paper="kraft", rot=3, t=t),
           (gx0, gy0, gx0 + 250, LOW), t)
    ux, uy = L.tip((z, YU), R_, L.UP_TIP)
    f1 = L.frame_box((d1 + 40, uy - 236, z + 420, LOW), zig=(d1, YU), s_max=0.95)
    cam.beats(152.75, 164.9, f1, [(152.75, -150, 0, 0), (155.6, -60, 0, 0), (157.0, 0, 0, 0), (158.3, 60, 0, 0), (162.0, 90, -50, 0.03)])

    # ------------------------------------------------------------------ P12：从修一个崩溃到让应用少崩溃
    d2 = z + 760
    cx.walk(d2, 164.9, 167.0)
    t = cx.slap(W.s("P12", "crash") - 0.3, R_)
    e, dlg = cx.slap_sheet(st, "P12-dialog", "cd", "crash-dialog", t, R_, rot=-1, tapes=[L.tape("cream", 140, -10, 100, -4)])
    # 署名：对话框下沿手写“— Felix's account”（v1 是便签里 8 px 的小签，被便签纸和胶带裁掉一半）
    fx, fy = dlg[0] + 6, dlg[3] + 12
    cx.put(st, label("P12-felix", "— Felix's account", fx, fy, 24, NAVY, t + 0.25, rot=-1.5), (fx, fy - 2, fx + 215, fy + 32), t + 0.25)
    # “Eventually he asked it to help keep the apps from crashing”：朝右上摊手，目标便签贴上（弹出，不用擦除）
    # 用摊手不用教鞭：举高的教鞭会从对话框左上斜穿过去（v1 挡字 1.6 秒）；便签整张在对话框上沿以上
    t0 = W.s("P12", "Eventually") + 0.1
    cx.act("present", R_, t0, t0 + 1.4)
    ux, uy = L.tip((d2, YU), R_, L.UP_TIP)
    gx, gy = ux - 110, uy - 14 - 250
    cx.put(st, sticky("P12-goal", gx, gy, 280, title="Goal", headline="keep the apps\nfrom crashing", paper="yellow",
                      anim={**L.slapped(t0 + 0.3, rot1=-2)}),
           (gx, gy, gx + 280, gy + 200), t0 + 0.3)
    # 取景带上 P11 的代码卡和 guess 便签（v1 168–171.5 秒只有一张对话框）
    f2a = L.frame_box((z + 60, gy - 50, dlg[2] + 40, LOW), zig=(d2, YU), s_max=0.95)
    cam.beats(167.0, 173.0, f2a, [(167.7, 40, 0, 0), (170.3, 60, -30, 0.015)])   # v2：镜头晚走 0.2 秒，GOAL 便签读满 2.5 秒

    # ------------------------------------------------------------------ 三项前提：都贴在小炸左边，齐了以后整组停 4 秒以上
    d3 = d2 + 1100
    cx.walk(d3, 172.8, 175.9)
    t = cx.slap(175.9, L_)   # “crash reports”
    e, rep = cx.slap_sheet(st, "P12-reports", "cd", "crash-reports", t, L_, gap=-20, rot=1.5, tapes=[L.tape("kraft", 150, -12, 110, 5)])
    # “match each app version to the Git commit”：举高教鞭把版本↔提交卡举到报告卡上方
    t0 = W.s("P12", "version") - 0.55
    pointer_up(cx, t0, L_, 1.1)
    e, ver = up_card(cx, st, "P12-version", "cd", "version-commit", t0, L_, (d3, YU), right_of_tip=150, lift=74, rot=-1.2)
    d4 = d3 + 500
    cx.walk(d4, 178.75, 180.2)
    os_ = []
    for i, (nm, t0, gap, top) in enumerate([("windows", 181.25, 0, None), ("macos", 181.85, 235, None), ("linux", 182.4, 118, LOW - 150 - 160)]):
        t = cx.slap(t0, L_, d=0.55)
        e, b = cx.slap_sheet(st, f"P12-os-{nm}", "cd", f"os-{nm}", t, L_, feet=(d4, YU), gap=gap, top=top, rot=[2, -2.5, 1][i])
        os_.append(b)
    cx.act("present", L_, 183.2, 184.9)
    f2b = L.frame_box((ver[0] - 20, ver[1] - 20, d4 + 60, LOW), zig=(d4, YU), s_max=0.8)
    cam.beats(175.9, 186.75, f2b, [(177.7, -30, 0, 0), (181.2, 0, 0, 0)])

    # ------------------------------------------------------------------ P13：台阶——一直问下一步；做不到就退回能检查的那一级
    d5 = d4 + 440
    cx.walk(d5, 186.75, 187.9)
    t = cx.slap(187.95, R_)   # “what comes next”
    sw, sh, sdx, sdy, scw, sch, sk = L.sheet_box("cd", "staircase", STAIR_W)
    sx, sy = d5 + L.SLAP_REACH - sdx, LOW - sch - sdy

    def img(px, py):
        """台阶成图像素 → 卡内坐标。"""
        return px * sk, py * sk

    def cv(px, py):
        return sx + px * sk, sy + py * sk

    # 各级立面的浅色部分（成图像素）：一级 65–190 × 400–475，往上每级右移约 125、上移 75
    fronts = [(65, 400), (190, 325), (318, 250), (440, 175), (565, 100)]
    labels = ["fix one\ncrash", "keep apps\nstable", "next?", "…", ""]
    kids = []
    for k, s in enumerate(labels):
        if not s:
            continue
        lx, ly = img(fronts[k][0] + 7, fronts[k][1] + 6)
        kids.append(L.text(f"P13-step{k + 1}", s, lx, ly, "marker", 23, NAVY, style={"whiteSpace": "pre-line", "lineHeight": 0.95}))
    e, stair = L.sheet("P13-stairs", "cd", "staircase", sx, sy, STAIR_W, children=kids, shadow=True,
                       tapes=[L.tape("cream", 30, -8, 110, -6), L.tape("cream", sw - 140, -8, 110, 6)])
    e.update(L.slapped(t, rot1=0))
    cx.put(st, e, stair, t)
    tread = {k + 1: cv(fronts[k][0], fronts[k][1] - 20)[1] for k in range(5)}  # 各级踏面上沿（画布 y）

    # “If the model can't deliver”：举高教鞭指向上面，第三级上方打红叉（在教鞭的延长线上）
    t0 = 188.95
    pointer_up(cx, t0, R_, 1.1)
    ux, uy = L.tip((d5, YU), R_, L.UP_TIP)
    x3 = cv(fronts[2][0] + 40, 0)[0]
    cx.put(st, L.path("P13-cant", x3 - 4, tread[3] - 58, 52, 52,
                      [L.stroke("M 6 6 L 46 46", RED, 6, t=t0 + 0.3, dur=0.2), L.stroke("M 46 6 L 6 46", RED, 6, t=t0 + 0.5, dur=0.2)],
                      show=L.show(t0 + 0.3)))
    # “step back to the last level where you can check its work”：教鞭尖落在第二级上，打勾；台阶左上空白处写“you can check here”
    t0 = W.s("P13", "check") - 0.75
    pointer_up(cx, t0, R_, 1.2)
    cx.put(st, L.path("P13-ok", ux + 4, tread[2] - 50, 60, 48, [L.stroke("M 4 26 L 22 42 L 56 4", GREEN, 6, t=t0 + 0.3, dur=0.3)],
                      show=L.show(t0 + 0.3)))
    wx, wy = stair[0] + 10, tread[2] - 112
    cx.put(st, label("P13-ok-word", "you can\ncheck here", wx, wy, 24, GREEN, t0 + 0.55), (wx, wy - 2, wx + 132, wy + 50), t0 + 0.55)
    # “Go make me a million dollars”：欢呼跳起，最上一级冒出钱袋（镜头随之拉远，把钱袋和右边留给 FABLE 的位置带进来）
    t0 = W.s("P13", "Go") - 0.05
    cx.act("cheer", R_, t0, t0 + 1.25)
    bw, bh, bdx, bdy, bcw, bch, _ = L.sheet_box("cd", "moneybag", 206)
    s5x = cv(fronts[4][0] + 62, 0)[0]
    bx, by = s5x - bcw / 2 - bdx, tread[5] + 4 - bch - bdy
    e, bag = L.sheet("P13-moneybag", "cd", "moneybag", bx, by, 206)
    e.update({"wipe": L.wipe(t0 + 0.35, 0.4), "show": L.show(t0 + 0.35), "rotate": 4})
    cx.put(st, e, bag, t0 + 0.35)
    cx.put(st, label("P13-1m", "“make me $1M”", bag[0] - 30, bag[1] - 40, 28, CORAL, t0 + 0.6), (bag[0] - 30, bag[1] - 42, bag[0] + 160, bag[1]), t0 + 0.6)
    # “might have to wait for Fable three hundred”：朝右上一摊手，便签落在钱袋右边（玩笑）
    t0 = W.s("P13", "might") - 0.3
    cx.act("present", R_, t0, t0 + 1.2)
    fbx, fby = bag[2] + 24, bag[1] + 10
    cx.put(st, sticky("P13-fable", fbx, fby, 210, headline="Fable 300?", body="(joke)", paper="mint",
                      anim=L.b.land(t0 + 0.3, rot1=5)), (fbx, fby, fbx + 210, fby + 170), t0 + 0.3)
    f3a = L.frame_box((os_[0][0] - 10, stair[1] - 20, stair[2] + 20, LOW), zig=(d5, YU), s_max=0.8)
    f3b = L.frame_box((os_[0][0] - 10, bag[1] - 56, fbx + 250, LOW), zig=(d5, YU), s_max=0.8)
    cam.beats(188.85, 193.6, f3a, [(190.0, 40, -15, 0.012)])
    cam.hold(194.75, 198.25, f3b)                       # v2：晚走 0.35 秒，FABLE 300? 读满 2.5 秒

    # ------------------------------------------------------------------ 下坡到首页左侧（E 章 P14 从这里开始）
    cx.walk_pts([(HS_L, 2050)], 197.8, 202.45, L_)
    # 下坡途中拉远：上排 D 章的整排卡（对话框到台阶）和下坡的小炸同在画里，不再是一段空纸（v1 202–203.6 秒）
    tv = 200.3
    zx = d5 + (HS_L - d5) * (tv - 197.8) / (202.45 - 197.8)
    zy = YU + (2050 - YU) * (tv - 197.8) / (202.45 - 197.8)
    cam.via(tv, L.frame_box((ver[0], stair[1], stair[2], zy), zig=(zx, zy), s_max=0.6))
    return {"HS_L": HS_L}
