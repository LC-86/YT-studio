"""第 7 期 v4 第 3 章 + 片中订阅（样段 A，147.80–209.80）：站点、镜头、路线、动作、音效。从 build_v4_samples.py 原样搬来。"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from v4lib import *  # noqa: E402,F403
from v4lib import INFO, T, math, random  # noqa: E402


def c3(enter=None):
    ctx = Station("ctx-c2", "C2 收尾（上下文）", 8800, 2100, 10260, 2950)
    ctx.add(ctx.path("ctx-ramp", [(hand_d([(9380, 2590), (9640, 2760)], 3), INK, 3, None, {"opacity": 0.32}),
                                  (hand_d([(9640, 2762), (10300, 2762)], 4), INK, 3, None, {"opacity": 0.32})]))
    ctx.add(ctx.img("ctx-step3", 8860, 2590))
    ctx.add(ctx.img("ctx-hook", 9150, 2360))
    hs = INFO["ctx-hook-strip"]
    ctx.add(ctx.group("ctx-hook-strip-g", 9180, 2290, hs["cw"], hs["ch"],
                      [ctx.img("ctx-hook-strip", 0, 0, local=True), tape(-26, -16, 80)], rotate=-3))
    # settings.json 卡：x 9440–9940（原 9660 会在 150.6–179.6 的闹钟 + 漏斗取景左边露出半截），两根支脚落在坡下平地
    ctx.add(ctx.path("ctx-settings-legs", [(hand_d([(9700, 2680), (9694, 2760)], 5, .6), INK, 7),
                                           (hand_d([(9880, 2680), (9886, 2760)], 6, .6), INK, 7),
                                           (hand_d([(9668, 2760), (9728, 2760)], 7, .4), INK, 5),
                                           (hand_d([(9852, 2760), (9916, 2760)], 8, .4), INK, 5)]))
    ctx.add(ctx.img("ctx-settings", 9440, 2190))

    c3 = Station("c3", "C3 机器：闹钟（事件）→ 漏斗（匹配）→ 终端（处理）", 10300, 1950, 12200, 2950)
    E = c3.add
    E(c3.path("ground", [(hand_d([(10300, 2762), (12130, 2757)], 9, .8, 40), INK, 3, None, {"opacity": 0.35})]))
    pipe_d = "M11080 2600 C11080 2735 11200 2738 11600 2738"
    E(c3.path("pipe", [(pipe_d, INK, 20, wipe(180.86, 0.5)), (pipe_d, "#EFE9D8", 11, wipe(180.86, 0.5))]))
    # 蓝图三层
    E(c3.img("clock-bp", 10350, 2110, opacity=bp_opacity(153.72, 0.7), show=win((148.84, 154.72))))
    E(c3.img("funnel-bp", 10890, 2140, opacity=bp_opacity(164.10, 0.7), show=win((148.84, 165.10))))
    E(c3.img("terminal-bp", 11600, 2300, rotate=0.8, opacity=bp_opacity(180.86, 0.5), show=win((148.84, 181.66))))
    # 拉绳
    ps = "M10575 2250 C10690 2268 10800 2268 10915 2250"
    E(c3.path("pull-string", [(ps, INK, 3, wipe(153.72, 0.7)),
                              (ps, CORAL, 4.5, wipe(162.34, 0.5), {"opacity": keys((163.6, 1), (163.9, 0))})]))
    # 闹钟组（整体晃动以底座为轴）
    ca = INFO["clock"]
    clock_rot = {"value": 0, "wave": {"fn": "sin", "freq": 40, "phase": 0, "from": T(159.04), "to": T(163.14),
                                      "amp": keys((159.04, 3), (159.84, 3), (159.85, 0), (162.33, 0), (162.34, 3), (163.14, 3))}}
    E(c3.group("clock-g", 10350, 2110, 240, 660, [
        c3.img("clock", 0, 0, local=True, wipe=wipe(153.72, 0.7)),
        c3.img("clock-hands", 40, 120, local=True, wipe=wipe(153.72, 0.7),
               rotate={"steps": [{"t": 0, "v": 0}, {"t": T(159.04), "v": 30}]}),
        c3.img("clock-label", 64, 236, local=True, wipe=wipe(156.50, 0.8)),
    ], rotate=clock_rot, style={"transformOrigin": "50% 97%"}))
    ring = [("M10330 2200 L10306 2184", 1), ("M10326 2226 L10298 2228", 2), ("M10610 2200 L10634 2184", 3), ("M10614 2226 L10642 2228", 4)]
    rd = keys((159.04, 0), (159.19, 1), (162.33, 1), (162.34, 0), (162.49, 1))
    E(c3.path("clock-ring", [(d, CORAL, 5, rd) for d, _ in ring],
              opacity=keys((159.04, 1), (159.19, 1), (159.69, 0), (162.33, 0), (162.34, 1), (162.49, 1), (162.99, 0))))
    E(code_tag(c3, "tag-post", 10392, 2655, 4, 157.00))
    # 漏斗、废票箱（背）
    E(c3.img("funnel", 10890, 2140, wipe=wipe(164.10, 0.7)))
    E(c3.img("bin-back", 11285, 2629, opacity=keys((164.5, 0), (164.8, 1))))
    # 五张工具票
    land = {"edit": (10915, 2205, -4, 167.60), "write": (10985, 2185, 5, 168.08), "read": (11060, 2200, -2, 168.92),
            "grep": (11120, 2188, 6, 169.90), "bash": (11180, 2206, -5, 170.50)}
    through = {"edit": 176.50, "write": 176.96}
    tobin = {"read": (177.65, 11300, 2598, -14), "grep": (177.77, 11296, 2570, 9), "bash": (177.89, 11302, 2542, -5)}
    for k, (x, y, rot, t) in land.items():
        a = INFO["t-" + k]
        inner = c3.img("t-" + k, 0, 0, local=True, translateY=spring(t, -180, 0), opacity=keys((t, 0), (t + 0.15, 1)))
        wave = {"fn": "sin", "freq": 22, "phase": k.__len__(), "amp": 2, "from": T(173.16), "to": T(173.60)}
        if k in through:
            t0 = through[k]
            tx = keys((t0, 0), (t0 + 0.3, 11050 - x), (t0 + 0.6, 11070 - x, "cubic"))
            ty = keys((t0, 0), (t0 + 0.3, 2400 - y), (t0 + 0.6, 2560 - y, "cubic"))
            rt = keys((173.6, rot), (t0, rot), (t0 + 0.6, 0, "cubic"))
            op = keys((t0 + 0.45, 1), (t0 + 0.6, 0))
            show = win((t, t0 + 0.6))
        else:
            t0, bx, by, br = tobin[k]
            tx = keys((t0, 0), (t0 + 0.4, 11262 - x), (t0 + 0.9, bx - x, "cubic"))
            ty = keys((t0, 0), (t0 + 0.4, 2300 - y), (t0 + 0.9, by - y, "cubic"))
            rt = keys((173.6, rot), (t0, rot), (t0 + 0.4, 62), (t0 + 0.9, br, "cubic"))
            op = keys((t0 + 0.9, 1), (t0 + 1.1, 0.8))
            show = win((t, None))
        rt["wave"] = wave
        E(c3.group("tk-" + k, x, y, a["cw"], a["ch"], [inner], translateX=tx, translateY=ty, rotate=rt, opacity=op, show=show))
    E(c3.img("bin-front", 11285, 2635, wipe=wipe(164.10, 0.7)))
    E(code_tag(c3, "tag-match", 11130, 2560, -3, 175.44))
    # auth.ts 小卡（漏斗右上）
    au = INFO["authts"]
    wv = lambda x, y, L: "M" + " L".join(f"{x + i * 6:.0f} {y + (2.5 if i % 2 else -2.5):.1f}" for i in range(int(L / 6) + 1))
    E(c3.group("authts-g", 11300, 2065, 180, 120, [
        c3.img("authts", 0, 0, local=True),
        local_path("authts-waves", 180, 120, [(wv(*w), CORAL, 3, wipe(152.74, 0.4)) for w in au["waves"]]),
        local_path("authts-ring", 180, 120, [(hand_d([(p[0], p[1]) for p in
                                                      [(10 + 76 + 84 * math.cos(a / 18 * math.pi), 78 + 26 * math.sin(a / 18 * math.pi)) for a in range(-9, 33)]],
                                                     12, .8, 8), CORAL, 4, wipe(191.26, 0.4))]),
    ], rotate=3, opacity=spring(152.38, 0, 1), scale=spring(152.38, 0.7, 1)))
    # 终端组 + 桌铃
    ta = INFO["terminal"]
    lamps = [c3.img("lamp-" + k.lower(), ta["lamps"][k][0], ta["lamps"][k][1], local=True,
                    opacity=spring(t, 0, 1), scale=spring(t, 0.4, 1)) for k, t in (("WHEN", 183.14), ("WHICH", 183.46))]
    tl = [("term-l1", 187.68, 0.9), ("term-l2", 189.62, 0.35), ("term-l3", 189.98, 0.35), ("term-l4", 191.78, 0.4)]
    lines = [c3.img(n, 44, 40 + 34 * i, local=True, wipe=wipe(t, d)) for i, (n, t, d) in enumerate(tl)]
    slide = dict(translateX=keys((180.86, 120), (181.36, 0, "cubic")), opacity=keys((180.86, 0), (181.36, 1, "cubic")))
    E(c3.group("terminal-g", 11600, 2300, 460, 460, [c3.img("terminal", 0, 0, local=True)] + lamps + lines, rotate=0.8, **slide))
    E(c3.img("bell", 11920, 2232, **slide,
             rotate={"value": 0, "wave": {"fn": "sin", "freq": 50, "phase": 0, "amp": 6, "from": T(184.46), "to": T(184.96)}},
             style={"transformOrigin": origin("bell", 60, 68)}))
    E(c3.path("bell-ring", [("M11905 2242 L11885 2226", CORAL, 4.5, wipe(184.46, 0.15)), ("M12055 2242 L12077 2226", CORAL, 4.5, wipe(184.46, 0.15)),
                            ("M11980 2214 L11980 2192", CORAL, 4.5, wipe(184.46, 0.15))], opacity=keys((184.61, 1), (185.11, 0))))
    E(c3.path("term-ul", [(hand_d([(11648, 2400), (11960, 2396)], 13, .8), CORAL, 4, wipe(190.70, 0.3)),
                          (hand_d([(11648, 2434), (11975, 2431)], 14, .8), CORAL, 4, wipe(191.26, 0.3))], z=6))
    E(code_tag(c3, "tag-lint", 11810, 2640, 2, 188.24))
    # 三张问号条：199.4 起揭下来，拍回各自的部件（闹钟架、漏斗身、出餐机外壳），高低不一，不排成一行
    STICK = {"sign-when": (10373, 2420, -5), "sign-which": (10985, 2300, 3), "sign-what": (11630, 2568, 2)}
    E(sign(c3, "sign-when", 10372, 2470, -3, 154.83, (199.40, *STICK["sign-when"]), 195.20))
    E(sign(c3, "sign-which", 10905, 2470, 2, 165.55, (199.55, *STICK["sign-which"]), 195.69))
    E(sign(c3, "sign-what", 11636, 2590, -1.5, 181.77, (199.70, *STICK["sign-what"]), 196.23))
    for txt, x, y, t in (("EVENT", 10382, 2546, 196.72), ("MATCHER", 10915, 2546, 197.16), ("HANDLER", 11650, 2690, 197.64)):
        E({"type": "text", "id": "sub-" + txt.lower(), "text": txt, "font": {"family": "marker", "size": 24, "color": "ink"},
           "x": x - c3.x0, "y": y - c3.y0, "z": 7, "wipe": wipe(t, 0.35), "style": {"whiteSpace": "nowrap"}})
    # 整台机器外的珊瑚虚线圈：一段段依次画出
    cx, cy, rx, ry = 11210, 2440, 880, 340
    n = 46
    segs = []
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n - 2.2, 2 * math.pi * (i + 0.58) / n - 2.2
        se = lambda a: (cx + rx * math.copysign(abs(math.cos(a)) ** 0.4, math.cos(a)) * (1 + 0.006 * math.sin(i)),
                        cy + ry * math.copysign(abs(math.sin(a)) ** 0.4, math.sin(a)))  # 圆角方形，贴着机器绕
        pts = [se(a0 + (a1 - a0) * j / 4) for j in range(5)]
        t = 198.27 + 0.8 * i / n
        segs.append(("M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts), CORAL, 3.5, keys((t, 0), (t + 0.8 / n + 0.01, 1))))
    E(c3.path("engine-ring", segs, opacity=keys((201.0, 1), (201.4, 0.4, "cubic"))))
    for i, nm in enumerate(("sign-when", "sign-which", "sign-what")):
        x, y0, _ = STICK[nm]
        yb = y0 + INFO[nm]["ch"] + 14
        t = 201.96 + 0.12 * i
        E(c3.path("card-blank-" + str(i + 1), [(hand_d([(x + 6, yb), (x + 146, yb - 1.5)], 20 + i, .7), INK, 3, wipe(t, 0.25))]))
    E(c3.img("sub-sticker", 11850, 2000, z=9, translateY=keys((203.97, -40), (204.37, 0, "cubic")),
             opacity=keys((203.97, 0), (204.37, 1, "cubic"), (209.28, 1), (209.68, 0, "cubic"))))

    apply_enter([ctx, c3], enter or {})
    cam = [(147.80, 9800, 2493, 1.2), (148.70, 9800, 2493, 1.2), (150.60, 10800, 2493, 1.2, "cubic"),
           (179.60, 10800, 2493, 1.2), (181.70, 11440, 2493, 1.2, "cubic"), (192.80, 11440, 2493, 1.2),
           (194.40, 11215, 2470, 1.08, "cubic")]
    path = [(147.80, 10250, 2760), (148.60, 10250, 2760), (150.00, 10728, 2760, "linear"), (179.40, 10728, 2760),
            (181.40, 11490, 2760, "linear"), (209.80, 11490, 2760)]
    acts = [(147.80, 148.60, "present", "left"), (148.60, 150.00, "walk", "right"), (150.00, 153.30, "present", "right"),
            (153.30, 155.90, "point", "left"), (155.90, 160.30, "talk", "left"), (160.30, 162.10, "shrug", "left"),
            (162.10, 163.80, "nod", "left"), (163.80, 166.90, "point", "right"), (166.90, 172.00, "talk", "right"),
            (172.00, 174.10, "oops", "right"), (174.10, 177.60, "point", "right"), (177.60, 179.40, "nod", "right"),
            (179.40, 181.40, "walk", "right"), (181.40, 184.30, "present", "right"), (184.30, 189.00, "talk", "right"),
            (189.00, 192.70, "point", "right"), (192.70, 198.20, "present", "left"), (198.20, 199.30, "cheer", "right"),
            (199.30, 203.90, "talk", "right"), (203.90, 206.30, "wave", "right"), (206.30, 209.80, "talk", "right")]
    sfx = [("sfx/kenney/card-place-3.wav", 154.49, -16), ("sfx/kenney/drop-3.wav", 176.50, -22),
           ("sfx/kenney/card-shove-1.wav", 180.78, -21), ("sfx/kenney/book-place-1.wav", 191.19, -16),
           ("sfx/kenney/card-place-2.wav", 201.01, -21)]
    return [ctx, c3], cam, path, acts, sfx
