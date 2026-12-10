"""第 7 期 v4 第 1 章（28.30–108.40）：横线纸 → 自动门 → 两半句 → 谁来启动。制作卡 card-full.md §4。"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from v4lib import *  # noqa: E402,F403
from v4lib import INFO  # noqa: E402


def c1():
    # ② 横线纸
    a = Station("c1-note", "C1-② CLAUDE.md 横线纸", 2140, 2180, 3200, 2950)
    a.add(ground(a, 2140, 3200, 2900, 111))
    ry = INFO["c1/claude-md"]["rules_y"]
    kids = [a.img("c1/claude-md", 0, 0, local=True, eid="c1-paper-img"), tapei(-22, -14, 90, -20, "c1-tape-l"), tapei(570, -16, 90, 16, "c1-tape-r")]
    for i, (s, t) in enumerate((("- Use pnpm", 38.86), ("- API lives in /server", 39.28), ("- Prefer small PRs", 39.88))):
        kids.append(txt(a, f"c1-fact{i + 1}", s, 60, ry[1 + i] - 44, "hand", 30, local=True, wipe=wipe(t, 0.45)))
    for i, (s, t) in enumerate((("- Run the tests after every edit", 42.46), ("- Stop before any risky git command", 44.43))):
        kids.append(txt(a, f"c1-rule{i + 1}", s, 60, ry[5 + i] - 44, "marker", 28, NAVY, local=True, wipe=wipe(t, 0.8),
                        opacity=keys((47.36, 1), (47.96, 0.25, "cubic"))))
    kids.append(a.img("c1/paper-curl", 490, 410, local=True, eid="c1-curl", scale=keys((50.34, 0.6), (50.59, 1, "cubic")),
                      opacity=keys((50.34, 0), (50.59, 1)), style={"transformOrigin": "100% 100%"}))
    kids.append(local_path("c1-q", 640, 560, [("M582 52 C582 34 612 32 612 52 C612 66 596 68 596 84 M596 100 L597 104", MUTED, 3.5, wipe(53.84, 0.4))]))
    a.add(a.group("c1-paper", 2230, 2290, 640, 560, kids, rotate=1.5, translateY=spring(34.84, -40, 0), opacity=fade_in(34.84, 0.15)))
    a.add(hang_img(a, "c1/tag-every", 2790, 2268, "c1-tag-every", 36.30, 30, 8))

    # ③ 自动门
    b = Station("c1-door", "C1-③ 便利店自动门", 3240, 2180, 4840, 2950)
    E = b.add
    E(ground(b, 3240, 4840, 2900, 112))
    E(b.img("c1/sign-open", 3690, 2210, eid="c1-sign", scale=spring(58.52, 1.2, 1), opacity=fade_in(58.52, 0.12)))
    E(b.img("c1/door-frame", 3720, 2330, eid="c1-frame", wipe=wipe(57.20, 0.6)))

    def slide(sign):
        out = []
        for t0, t1 in ((61.38, 61.88), (67.06, 67.56)):
            out += [(t0, 0), (t1, sign * 230, "cubic")]
            if t0 == 61.38:
                out += [(64.60, sign * 230), (65.10, 0, "cubic")]
        return keys(*out)
    tally = [(f"M{40 + 14 * i} 100 L{42 + 14 * i} 160", INK, 4, wipe(62.14 + 0.12 * i, 0.12)) for i in range(4)] + \
        [("M34 150 L104 110", INK, 4, wipe(62.62, 0.12))]
    gl = b.group("c1-glass-l", 0, 0, 380, 500, [b.img("c1/glass-l", 0, 0, local=True, eid="c1-glass-l-img"),
                                                local_path("c1-tally", 380, 500, tally)], translateX=slide(-1))
    gr = b.group("c1-glass-r", 0, 0, 380, 500, [b.img("c1/glass-r", 0, 0, local=True, eid="c1-glass-r-img")], translateX=slide(1))
    gl["x"], gl["y"], gr["x"], gr["y"] = 0, 0, 380, 0
    E(b.group("c1-glass", 3740, 2380, 760, 500, [gl, gr], style={"overflow": "hidden"}, opacity=keys((57.68, 0), (57.98, 1))))
    E(b.img("c1/sensor", 4075, 2338, eid="c1-sensor", opacity=fade_in(58.90, 0.3)))
    E(ctag(b, "c1/tag-sensor", 4180, 2386, 4, 58.90, "c1-sensor-tag"))
    E(b.img("c1/mat", 3870, 2872, eid="c1-mat", wipe=wipe(58.90, 0.4)))
    arcs = [(f"M{4120 - r} 2385 A{r} {r} 0 0 0 {4120 + r} 2385", CORAL, 3, wipe(60.60 + 0.23 * i, 0.15)) for i, r in enumerate((30, 50, 70))]
    E(b.path("c1-arcs", arcs, opacity=fade_out(61.90, 0.3)))
    E(b.path("c1-arrows", [(arrow_d(4090, 2420, 3990, 2420, 14), CORAL, 4, wipe(61.50, 0.2)), (arrow_d(4150, 2420, 4250, 2420, 14), CORAL, 4, wipe(61.50, 0.2))],
             opacity=fade_out(62.60, 0.3)))
    E(b.img("c1/thought-empty", 4180, 2440, eid="c1-think", **pop(63.28), show=win((63.28, 64.70))) | {"opacity": keys((63.28, 0), (63.43, 1), (64.40, 1), (64.70, 0))})
    E(b.img("c1/bubble-shut", 3850, 2470, eid="c1-say", scale=spring(66.08, 0.6, 1), opacity=keys((66.08, 0), (66.23, 1), (69.00, 1), (69.30, 0)),
            show=win((66.08, 69.35))))
    E(b.path("c1-say-x", [(cross_d(3960, 2525, 34), CORAL, 5, wipe(68.00, 0.3))], opacity=fade_out(69.00, 0.3), show=win((68.0, 69.35))))
    E(hang_img(b, "c1/tag-hook", 4060, 2392, "c1-hooktag", 69.36, -35, 0, extra=(4, 1.5, 69.36, 1.2)))
    E(txt(b, "c1-inside", "inside Claude Code", 4040, 2505, "hand", 26, wipe=wipe(70.90, 0.5)))

    # ④ 两半句
    c = Station("c1-halves", "C1-④ 一句话剪成两半", 4800, 2150, 6150, 2950)
    E = c.add
    E(ground(c, 4800, 6150, 2900, 113))
    jump = keys((83.54, 1), (83.71, 1.05, "cubic"), (83.89, 1, "cubic"))
    for nm, X, Y, X1, Y1, r1, ls in (("strip-l", 5010, 2455, 4960, 2440, -2.5, (("Whenever Claude finishes", 73.16, 74.10), ("editing code,", 74.26, 74.80))),
                                     ("strip-r", 5530, 2455, 5580, 2460, 2.2, (("run the tests", 75.36, 75.80), ("automatically.", 75.70, 76.30)))):
        a_ = INFO["c1/" + nm]
        kids = [c.img("c1/" + nm, 0, 0, local=True, eid=f"c1-{nm}-img")]
        for i, (s, t0, t1) in enumerate(ls):
            kids.append(txt(c, f"c1-{nm}-t{i + 1}", s, 30, 22 + 52 * i, "hand", 34, local=True, wipe=wipe(t0, t1 - t0)))
        E(c.group(f"c1-{nm}", X, Y, a_["cw"], a_["ch"], kids, opacity=keys((72.46, 0), (72.76, 1)),
                  translateX=keys((77.60, 0), (78.10, X1 - X, "cubic")), translateY=keys((77.60, 0), (78.10, Y1 - Y, "cubic")),
                  rotate=keys((77.60, 0), (78.10, r1, "cubic")), scale=jump))
    E(c.path("c1-cut", [(dashes(5530, 2430, 5530, 2630), INK, 3, wipe(77.14, 0.36))], opacity=fade_out(78.0, 0.25), z=3))
    E(c.img("c1/scissors", 5500, 2410, eid="c1-scissors", translateY=keys((77.14, 0), (77.50, 200, "cubic")),
            opacity=keys((77.14, 0), (77.2, 1), (78.0, 1), (78.25, 0)), show=win((77.14, 78.3)), z=3))
    E(txt(c, "c1-lab-event", "EVENT · the moment", 5000, 2615, "marker", 28, wipe=wipe(79.96, 0.5)))
    E(txt(c, "c1-lab-action", "ACTION", 5650, 2635, "marker", 28, wipe=wipe(81.54, 0.35)))
    E(c.img("o/iron-hook", 5445, 1730, eid="c1-hook", translateY=keys((82.26, -400), (82.60, -20, "cubic"), (82.72, 0, "cubic"))))
    E(c.path("c1-ties", [(hand_d([(5530, 2325), (5300, 2440)], 14, .6), CORAL, 4, wipe(82.98, 0.25)),
                         (hand_d([(5530, 2325), (5780, 2460)], 15, .6), CORAL, 4, wipe(83.20, 0.25))]))

    # ⑤ 谁来启动
    d = Station("c1-start", "C1-⑤ 模型 vs 齿轮拉杆", 6150, 2150, 7750, 2950)
    E = d.add
    E(ground(d, 6150, 7750, 2900, 114))
    hy = INFO["c1/map-polaroid"]["hooks_y"]
    mk = [d.img("c1/map-polaroid", 0, 0, local=True, eid="c1-map-img", src={"steps": [{"t": 0, "v": INFO["c1/map-polaroid"]["src"]},
                                                                                       {"t": T(106.22), "v": INFO["c1/map-polaroid-torn"]["src"]}]}),
          d.img("c1/map-hl", 20, hy - 20, local=True, eid="c1-map-hl", wipe=wipe(103.72, 0.3), show=win((103.72, 106.22))),
          local_path("c1-map-br", 340, 290, [(f"M30 {hy - 24} L18 {hy - 24} L18 {hy + 24} L30 {hy + 24} M310 {hy - 24} L322 {hy - 24} L322 {hy + 24} L310 {hy + 24}",
                                              CORAL, 4, wipe(104.68, 0.3))], show=win((104.68, 106.22))),
          d.img("c1/map-row", 16, hy - 23, local=True, eid="c1-map-row", show=win((106.22, 107.45)),
                translateX=keys((106.22, 0), (107.40, 1700, "cubic")), translateY=keys((106.22, 0), (107.40, -80, "cubic")),
                rotate=keys((106.22, 0), (107.40, -8, "cubic")), scale=keys((106.22, 1), (107.40, 1.4, "cubic")))]
    E(d.group("c1-map", 6190, 2210, 340, 290, mk, rotate=spring(101.68, -10, -3), translateY=spring(101.68, -80, 0), opacity=fade_in(101.68, 0.15), z=3))
    E(d.img("c1/model", 6560, 2450, eid="c1-model", scale=spring(87.40, 0.7, 1), opacity=fade_in(87.40, 0.15), style={"transformOrigin": "50% 100%"}))
    E(ctag(d, "c1/tag-model", 6600, 2385, -3, 89.06, "c1-st-model"))
    E(d.img("c1/bubble-later", 6830, 2300, eid="c1-later", **pop(90.12)))
    E(d.img("c1/lever", 6900, 2470, eid="c1-lever", wipe=wipe(91.68, 0.5)))
    E(d.img("c1/lever-arm", 7010, 2460, eid="c1-lever-arm", opacity=fade_in(91.98, 0.2), rotate=wave(18, 1.5, 94.04, 4.0),
            style={"transformOrigin": origin("c1/lever-arm", 20, 196)}))
    E(d.path("c1-rod", [(hand_d([(7290, 2410), (7030, 2540)], 16, .6), INK, 6, wipe(91.90, 0.3))]))
    E(d.img("c1/gear-big", 7210, 2330, eid="c1-gear-big", wipe=wipe(91.68, 0.5), rotate=keys((92.02, 0), (108.40, 1480))))
    E(d.img("c1/gear-small", 7355, 2300, eid="c1-gear-small", wipe=wipe(91.68, 0.5), rotate=keys((92.02, 0), (108.40, -2370))))
    E(ctag(d, "c1/tag-software", 7210, 2240, 2, 96.50, "c1-st-soft"))
    E(d.path("c1-arrow", [(arrow_d(7230, 2470, 7120, 2560, 16), CORAL, 4, wipe(96.90, 0.35))], z=4))
    E(d.img("c1/ballot", 6740, 2760, eid="c1-ballot", translateY=spring(98.74, 40, 0), opacity=fade_in(98.74, 0.15)))
    E(d.img("c1/ballot-slip", 6770, 2775, eid="c1-ballot-slip", opacity=fade_in(99.04, 0.15)))
    E(tapei(6770 - 6150, 2786 - 2150, 110, -6, "c1-ballot-tape") | {"scale": keys((99.04, 0), (99.24, 1, "cubic")), "opacity": fade_in(99.04, 0.1)})
    E(d.img("c1/stamp-novote", 6730, 2800, eid="c1-novote", scale=keys((99.88, 1.3), (100.03, 1, "cubic")), opacity=keys((99.88, 0), (100.03, 1)), z=4))

    cam = [(56.20, 2700, 2633, 1.2), (60.10, 4040, 2633, 1.2, "cubic"), (72.10, 4040, 2633, 1.2), (77.20, 5600, 2633, 1.2, "cubic"),
           (85.10, 5600, 2633, 1.2), (86.80, 6950, 2633, 1.2, "cubic"), (108.60, 6950, 2633, 1.2)]
    path = [(56.00, 3010, 2900), (59.90, 4060, 2900, "linear"), (64.20, 4060, 2900), (65.00, 3800, 2900, "linear"), (66.50, 3800, 2900),
            (67.20, 4060, 2900, "linear"), (71.90, 4060, 2900), (77.00, 6150, 2900, "linear"), (84.90, 6150, 2900),
            (86.60, 6560, 2900, "linear"), (108.40, 6560, 2900)]  # 卡写走到 6450（走 300），章程第 2 条要 ≥ 镜头位移 1/4，改走 410
    L, R = "left", "right"
    acts = [(31.40, 33.70, "think", L), (33.70, 36.20, "present", L), (36.20, 42.30, "talk", L), (42.30, 46.40, "nod", L),
            (46.40, 48.00, "oops", L), (48.00, 53.50, "talk", L), (53.50, 55.60, "shrug", L), (55.60, 56.00, "talk", L),
            (56.00, 59.90, "walk", R), (59.90, 61.30, "nod", R), (61.30, 62.10, "surprise", R), (62.10, 64.20, "talk", R),
            (64.20, 65.00, "walk", L), (65.00, 66.50, "talk", R), (66.50, 67.20, "walk", R), (67.20, 68.80, "shrug", R),
            (68.80, 70.20, "point", R), (70.20, 71.90, "talk", R), (71.90, 77.00, "walk", R), (77.00, 79.70, "surprise", L),
            (79.70, 82.10, "talk", L), (82.10, 84.00, "point", L), (84.00, 84.90, "nod", L), (84.90, 86.60, "walk", R),
            (86.60, 89.00, "present", R), (89.00, 91.50, "talk", R), (91.50, 93.20, "point", R), (93.20, 98.60, "talk", R),
            (98.60, 99.60, "shrug", R), (99.60, 100.40, "slap", R), (100.40, 101.50, "talk", R), (101.50, 103.60, "point", L),
            (103.60, 105.80, "talk", L), (105.80, 107.60, "surprise", R), (107.60, 108.40, "talk", R)]
    sfx = [("sfx/kenney/card-place-2.wav", 34.84, -21), ("reference/v11/assets/sfx/pop.wav", 50.34, -22),
           ("sfx/kenney/card-shove-1.wav", 61.38, -21), ("sfx/kenney/book-place-1.wav", 69.36, -16), ("sfx/kenney/drop-3.wav", 82.72, -22),
           ("sfx/kenney/ui-click-3.wav", 99.88, -22)]
    return [a, b, c, d], cam, path, acts, sfx
