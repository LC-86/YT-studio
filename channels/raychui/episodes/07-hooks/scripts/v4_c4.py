"""第 7 期 v4 第 4 章（209.80–280.30）：信息屏 → 机场走廊五道关口 → 五孔插线板，停在样段 B 第一帧。制作卡 card-full.md §7。
另返回给样段 B 上下文站 ctx-c4 的入场轨道（enter），由 build_v4_full.py 传给 v4_c5.c5()。"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from v4lib import *  # noqa: E402,F403
from v4lib import INFO  # noqa: E402

HAND = 280.30
LIFT_B = 90  # C4 尾到样段 B 斜走前镜头上提的画布单位（1.2 倍下约 108 px）


def namecard(st, key, X, Y, t, eid, sub, sx, sy, st_t):
    """导轨上荡下来的名牌 + 下面一行手写说明。"""
    return [ctag(st, key, X, Y, 0, t, eid), txt(st, eid + "-sub", sub, sx, sy, "hand", 22, wipe=wipe(st_t, 0.5))]


def c4():
    b = Station("c4-board", "C4-⑪ 起飞信息屏", 8200, 4250, 9400, 5050)
    E = b.add
    E(ground(b, 8200, 9400, 5000, 131))
    appear = {"opacity": keys((213.20, 0), (213.60, 1, "cubic"))}
    E(b.path("c4-legs", [(hand_d([(8640, 4770), (8636, 5000)], 3, .6), INK, 7), (hand_d([(9180, 4770), (9184, 5000)], 4, .6), INK, 7),
                         (hand_d([(8610, 5000), (8666, 5000)], 5, .4), INK, 5), (hand_d([(9154, 5000), (9214, 5000)], 6, .4), INK, 5)], **appear))
    flips = [{"t": T(213.60 + 0.25 * k), "v": INFO[f"c4/flaps-{k}"]["src"]} for k in range(9)]
    kids = [b.img("c4/board", 0, 0, local=True, eid="c4-board-img"),
            b.img("c4/flaps-0", 0, 0, local=True, eid="c4-flaps", src={"steps": flips}, show=win((213.60, None)),
                  opacity=keys((217.22, 1), (217.72, 0.3, "cubic")))]
    key_t = {"sessionstart": 0, "pretooluse": 3, "posttooluse": 5, "stop": 7}
    for i, (k, blk) in enumerate(key_t.items()):
        x, y = INFO[f"c4/row-{k}"]["cell"]
        t = 213.60 + 0.25 * blk
        kids.append(b.img(f"c4/row-{k}", x, y, local=True, eid=f"c4-key-{i + 1}", opacity=keys((t, 0), (t + 0.15, 0.6), (218.58, 0.6), (218.88, 1))))
        kids.append(local_path(f"c4-tick-{i + 1}", 700, 440, [(f"M{x - 8} {y + 1} L{x - 8} {y + 16}", CORAL, 4, wipe(218.58 + 0.1 * i, 0.1))]))
    kids.append(txt(b, "c4-31", "31", 600, 4, "marker", 56, LIGHTTXT, local=True, scale=keys((216.06, 1.3), (216.26, 1, "cubic")),
                    opacity=keys((216.06, 0), (216.21, 1))))
    E(b.group("c4-board-g", 8560, 4330, 700, 440, kids, **appear))
    E(txt(b, "c4-asof", "as of Aug 2026", 8680, 4790, "hand", 22, MUTED, wipe=wipe(214.14, 0.6)))

    h = Station("c4-hall", "C4 机场走廊：值机台 → 安检拱门 → 航段 → 海关台 → 出口门", 9400, 4250, 12820, 5050)
    E = h.add
    E(ground(h, 9400, 12820, 5000, 132))
    rail = [(hand_d([(9420, 4330), (12760, 4330)], 7, 1.0), INK, 5, wipe(219.21, 1.2))]
    rail += [(f"M{x} 4322 C{x - 8} 4340 {x + 8} 4340 {x} 4322", INK, 3, wipe(219.21 + 1.2 * (x - 9420) / 3340, 0.05)) for x in range(9600, 12760, 300)]
    E(h.path("c4-rail", rail))
    E(txt(h, "c4-time", "time →", 9440, 4345, "marker", 30, wipe=wipe(219.40, 0.4)))
    # A：值机台、安检拱门
    E(h.img("c4/checkin", 9950, 4750, eid="c4-g1", translateY=spring(220.99, 40, 0), opacity=fade_in(220.99, 0.15)))
    for e in namecard(h, "c4/tag-sessionstart", 10010, 4390, 220.99, "c4-g1-name", "session begins", 10010, 4455, 223.10):
        E(e)
    for nm, X, Y, t in (("pass-begin", 10000, 4700, 223.10), ("pass-resume", 10100, 4690, 223.86)):
        E(h.img(f"c4/{nm}", X, Y, eid=f"c4-{nm}", translateX=keys((t, -60), (t + 0.3, 0, "cubic")), opacity=fade_in(t, 0.2), rotate=-4 if "begin" in nm else 5))
    E(h.img("c4/arch", 10600, 4580, eid="c4-g2", wipe=wipe(224.73, 0.5)))
    for e in namecard(h, "c4/tag-pretooluse", 10640, 4390, 224.73, "c4-g2-name", "tool picked, not used yet", 10640, 4455, 226.68):
        E(e)
    E(h.img("c4/ticket-bash", 10690, 4780, eid="c4-bash", scale=spring(226.68, 0.6, 1), opacity=fade_in(226.68, 0.15),
            translateX=keys((231.48, 0), (231.60, -12, "cubic"), (231.80, -12))))
    wv = lambda y: "M" + " L".join(f"{10625 + i * 10:.0f} {y + (5 if i % 2 else -5)}" for i in range(26))
    E(h.path("c4-scan", [(wv(4650 + 32 * i), INK, 2.5, wipe(229.72 + 0.2 * i, 0.2)) for i in range(3)]))
    E(h.path("c4-bar", [(hand_d([(10620, 4760), (10880, 4760)], 8, .5), CORAL, 5, wipe(231.48, 0.25))], z=4))
    # B：航段、海关台
    arc_pts = bez_pts((10950, 4940), (11180, 4640), (11600, 4640), (11800, 4900), 40)
    E(h.path("c4-arc", [(" ".join(dashes(*arc_pts[i], *arc_pts[i + 1], 10, 8) for i in range(40)), INK, 3, wipe(233.40, 0.6))]))
    pk = []
    tt = [233.60 + 0.2 * i for i in range(9)] + [235.34]
    for i, t in enumerate(tt):
        u = min(1, (t - 233.60) / (235.34 - 233.60))
        uu = u * u * (3 - 2 * u)
        j = min(39, int(uu * 40))
        (x0, y0), (x1, y1) = arc_pts[j], arc_pts[j + 1]
        f = uu * 40 - j
        pk.append((t, x0 + (x1 - x0) * f, y0 + (y1 - y0) * f, math.degrees(math.atan2(y1 - y0, x1 - x0))))
    E(h.img("c4/plane-mini", 10950 - 35, 4940 - 20, eid="c4-mplane",
            translateX=keys(*[(t, round(x - 10950, 1)) for t, x, y, r in pk]), translateY=keys(*[(t, round(y - 4940, 1)) for t, x, y, r in pk]),
            rotate=keys(*[(t, round(r, 1)) for t, x, y, r in pk]), opacity=keys((233.60, 0), (233.75, 1), (235.60, 1), (235.85, 0)),
            show=win((233.60, 235.9))))
    E(h.path("c4-posts", [(hand_d([(11815, 4720), (11815, 4800)], 9, .4), INK, 6), (hand_d([(12105, 4720), (12105, 4800)], 10, .4), INK, 6)],
             opacity=fade_in(233.29, 0.3)))
    E(h.img("c4/customs", 11820, 4800, eid="c4-g3", translateY=spring(233.29, 40, 0), opacity=fade_in(233.29, 0.15)))
    for e in namecard(h, "c4/tag-posttooluse", 11840, 4390, 233.29, "c4-g3-name", "right after it succeeds", 11840, 4455, 235.34):
        E(e)
    E(txt(h, "c4-quick", "quick checks", 11850, 4770, "hand", 22, wipe=wipe(237.30, 0.5), z=3))
    # C：出口门
    E(h.img("c4/exit", 12480, 4580, eid="c4-g4", wipe=wipe(238.96, 0.5)))
    for e in namecard(h, "c4/tag-stop", 12520, 4390, 238.96, "c4-g4-name", "last checkpoint", 12520, 4455, 243.16):
        E(e)
    E(h.img("c4/folder", 12560, 4850, eid="c4-folder", translateX=keys((244.10, 0), (244.60, 150, "cubic")),
            opacity=keys((244.10, 0), (244.20, 1), (244.60, 1), (245.40, 0)), show=win((244.10, 245.45))))
    # D：海关台上的贴纸、灯、文件票、放大镜
    E(h.group("c4-sticker-g", 11870, 4860, 160, 90, [
        h.img("c4/c3-mini", 0, 0, local=True, eid="c4-sticker"),
        local_path("c4-bell", 160, 90, [(f"M{x0} {y0} L{x1} {y1}", CORAL, 3, wipe(262.70 + 0.05 * i, 0.12))
                                        for i, (x0, y0, x1, y1) in enumerate(((158, 26, 170, 18), (160, 38, 174, 38), (158, 50, 170, 58)))]),
    ], scale=spring(246.18, 1.3, 1), opacity=fade_in(246.18, 0.12), z=3))
    E(h.path("c4-ring", [(ell(11950, 4905, 100, 62, 11), CORAL, 4, wipe(246.58, 0.4))], z=4))
    for i, (X, t) in enumerate(((10740, 250.89), (12620, 251.18))):
        E(h.img(f"c4/flag-{i + 1}", X, 4490, eid=f"c4-flag-{i + 1}", scale=spring(t, 0, 1), style={"transformOrigin": "8% 100%"}))
    for i, (X, lab, lx, t) in enumerate(((11802, "matcher", 11745, 254.48), (12092, "script", 12045, 256.78))):
        on = 261.34 if i == 0 else 261.68
        E(h.img("c4/lamp-off", X, 4694, eid=f"c4-lamp-{i + 1}", opacity=fade_in(t, 0.2),
                src={"steps": [{"t": 0, "v": INFO["c4/lamp-off"]["src"]}, {"t": T(on), "v": INFO["c4/lamp-on"]["src"]}]}))
        E(txt(h, f"c4-lamp-lab-{i + 1}", lab, lx, 4660, "hand", 20, wipe=wipe(t, 0.3)))
    rots = (-6, 3, -2, 5, -4)
    for i, nm in enumerate(("t-auth", "t-readme", "t-api", "t-logo", "t-util")):
        t = 255.70 + 0.1 * i
        op = keys((t, 0), (t + 0.2, 1))
        if nm in ("t-readme", "t-logo"):
            op = keys((t, 0), (t + 0.2, 1), (260.43, 1), (260.73, 0.35))
        E(h.img(f"c4/{nm}", 11830 + 42 * i, 4746 + 2.5 * i, eid=f"c4-{nm}", rotate=rots[i], opacity=op, translateX=keys((t, -120), (t + 0.3, 0, "cubic")), z=2))
    E(h.path("c4-ticks-ts", [(check_d(11860 + 42 * i, 4762, 0.9), CORAL, 4, wipe(260.43 + 0.08 * j, 0.12)) for j, i in enumerate((0, 2, 4))], z=4))
    E(h.img("c4/magnifier", 11790, 4660, eid="c4-mag", translateX=keys((258.51, 0), (260.43, 290, "cubic")),
            opacity=keys((258.51, 0), (258.7, 1), (260.43, 1), (260.8, 0)), show=win((258.51, 260.85)), z=5))

    # 尾：分层插线板（样段 B 的 ctx-strip 交接前由它演）
    t = Station("c4-tail", "C4 尾：分层插线板（交接前）", 12850, 4300, 14350, 5100)
    t.d["z"] = 1  # 整站压在样段 ctx 站上面：样段里腿/线画在卡/插线板下面，分层件也得这样，交接才对得上
    E = t.add
    show = win((0, HAND))
    E(t.img("c4/strip-base", 13150, 4885, eid="c4-strip-base", show=show, translateY=spring(267.30, 30, 0), opacity=fade_in(267.30, 0.2)))
    E(t.img("c4/strip-plug-0", 13150, 4885, eid="c4-strip-plug-0", show=show, translateY=spring(267.65, -20, 0), opacity=fade_in(267.65, 0.25),
            scale=keys((279.12, 1), (279.32, 1.08, "cubic"), (279.52, 1, "cubic")), style={"transformOrigin": origin("c4/strip-plug-0", 84, 32)}))
    # 卡 §16 退路（事件密度）：command 单独插，其余四个 268.29 一起插（四层同尺寸同位置，整组动和各自动一样）
    E(t.group("c4-strip-plugs", t.x0, t.y0, t.w, t.h, [t.img(f"c4/strip-plug-{i}", 13150, 4885, eid=f"c4-strip-plug-{i}") for i in range(1, 5)],
              show=show, translateY=spring(268.29, -20, 0), opacity=fade_in(268.29, 0.25)))
    cables = [keys((271.86 + 0.14 * i, 0), (272.36 + 0.14 * i, 1)) for i in range(4)] + [keys((276.73, 0), (277.18, 1))]
    enter = {
        "ctx-cables": {"draw": cables},
        "ctx-table": {"draw": [keys((277.58 + 0.15 * i, 0), (277.73 + 0.15 * i, 1)) for i in range(3)]},
        "ctx-cloud": {"scale": spring(273.14, 0.7, 1), "opacity": fade_in(273.14, 0.15)},
        "ctx-laptop": {"scale": spring(277.58, 0.8, 1), "opacity": fade_in(277.58, 0.15)},
        "ctx-workhorse": {"rotate": spring(275.28, -40, -6), "opacity": fade_in(275.28, 0.12)},
        "ctx-strip": {"show": win((HAND, None))},
    }
    # 审片前自查（字幕挡道具）：三行字幕 264.43–271.31 压在插线板上。插线板一入场镜头就上提 LIFT_B，
    # 插线板底离三行字幕顶 ≥ 24 px；样段 B 开头的镜头在 build_v4_full.py 里跟着提（只动整片）
    cam = [(209.80, 11215, 2470, 1.08)] + follow(209.80, 215.20, (11215, 2470), (9020, 4733), 1.08, 1.2) + \
        [(219.80, 9020, 4733, 1.2), (222.30, 10420, 4733, 1.2, "cubic"), (233.30, 10420, 4733, 1.2), (237.90, 11690, 4742, 1.24, "cubic"),
         (238.90, 11690, 4742, 1.24), (240.60, 12960, 4733, 1.2, "cubic"), (245.20, 12960, 4733, 1.2), (246.80, 11690, 4742, 1.24, "cubic"),
         (249.30, 11690, 4742, 1.24), (250.60, 11365, 4515, 0.66, "cubic"), (252.50, 11365, 4515, 0.66), (253.40, 11690, 4742, 1.24, "cubic"),
         (263.80, 11690, 4742, 1.24), (268.00, 13600, 4733 + LIFT_B, 1.2, "cubic")]
    path = [(209.80, 11490, 2760), (215.00, 9400, 5000, "linear"), (219.60, 9400, 5000), (222.10, 10420, 5000, "linear"), (233.10, 10420, 5000),
            (237.70, 12300, 5000, "linear"), (238.70, 12300, 5000), (240.40, 12950, 5000, "linear"), (245.00, 12950, 5000),
            (246.60, 12300, 5000, "linear"), (249.20, 12300, 5000), (249.80, 12420, 5000, "linear"), (252.40, 12420, 5000),
            (253.00, 12300, 5000, "linear"), (263.60, 12300, 5000), (267.80, 14000, 5000, "linear")]
    L, R = "left", "right"
    acts = [(209.80, 215.00, "walk", L), (215.00, 216.80, "surprise", L), (216.80, 218.40, "shrug", L), (218.40, 219.60, "point", L),
            (219.60, 222.10, "walk", R), (222.10, 224.50, "present", L), (224.50, 226.40, "point", R), (226.40, 231.30, "talk", R),
            (231.30, 233.10, "point", R), (233.10, 237.70, "walk", R), (237.70, 238.70, "nod", L), (238.70, 240.40, "walk", R),
            (240.40, 242.40, "point", L), (242.40, 245.00, "talk", L), (245.00, 246.60, "walk", L), (246.60, 247.60, "point", L),
            (247.60, 249.20, "talk", L), (249.20, 249.80, "walk", R), (249.80, 252.40, "present", L), (252.40, 253.00, "walk", L),
            (253.00, 255.60, "talk", L), (255.60, 258.40, "think", L), (258.40, 260.60, "point", L), (260.60, 262.40, "nod", L),
            (262.40, 263.60, "cheer", L), (263.60, 267.80, "walk", R), (267.80, 270.90, "present", L), (270.90, 274.90, "talk", L),
            (274.90, 275.80, "cheer", L), (275.80, 277.80, "point", L), (277.80, 280.30, "talk", L)]
    sfx = [("sfx/kenney/card-shove-1.wav", 210.00, -15), ("reference/v11/assets/sfx/click.wav", 231.48, -22),
           ("sfx/kenney/card-place-4.wav", 246.58, -16), ("sfx/kenney/ui-click-3.wav", 260.43, -22), ("sfx/kenney/card-place-3.wav", 275.28, -16)]
    return [b, h, t], cam, path, acts, sfx, enter
