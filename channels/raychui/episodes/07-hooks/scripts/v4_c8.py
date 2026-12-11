"""第 7 期 v4 第 8 章（545.90–604.90）：两个底座、两摞事件卡、插头插进单孔。制作卡 card-full.md §11。"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from v4lib import *  # noqa: E402,F403
from v4lib import INFO  # noqa: E402


def c8():
    s = Station("c8", "C8 两个底座 + 事件卡 + 插座", 1080, 6150, 2680, 6910)
    E = s.add
    E(ground(s, 1080, 2680, 6900, 161))
    for i, (nm, X, t) in enumerate((("pedestal-cc", 1200, 549.90), ("pedestal-codex", 1830, 550.10))):
        E(s.img(f"c8/{nm}", X, 6740, eid=f"c8-ped-{'cc' if i == 0 else 'cx'}", translateY=spring(t, 40, 0), opacity=fade_in(t, 0.15)))
    gone = 559.40
    for nm, X, t, dx in (("half-when", 1515, 550.54, -60), ("half-do", 1715, 551.58, 60)):
        E(s.img(nm, X, 6230, eid="c8-" + nm.split("-")[1], z=3, translateX=keys((t, dx), (t + 0.3, 0, "cubic")),
                opacity=keys((t, 0), (t + 0.2, 1), (gone - 0.4, 1), (gone, 0)), show=win((t, gone + 0.05))))
    E(s.path("c8-arrows", [(arrow_d(1685, 6300, 1370, 6730, 16, -20), CORAL, 4, wipe(551.94, 0.35)),
                           (arrow_d(1685, 6300, 2000, 6730, 16, 20), CORAL, 4, wipe(552.10, 0.35)),
                           ("M1650 6785 L1710 6785 M1650 6805 L1710 6805 M1700 6770 L1660 6820", CORAL, 5, wipe(553.68, 0.3))],
             opacity=keys((gone - 0.4, 1), (gone, 0)), show=win((551.94, gone + 0.05)), z=2))
    E(s.img("c8/json-card", 1260, 6580, eid="c8-json", z=3, translateX=keys((556.30, 0), (557.00, 420, "cubic"), (557.80, 40, "cubic")),
            rotate=keys((557.00, 0), (557.40, -10, "cubic"), (557.80, -4, "cubic")), opacity=keys((556.0, 0), (556.30, 1), (559.0, 1), (559.40, 0)),
            show=win((556.0, 559.45))))
    E(s.path("c8-bump", [("M1830 6600 L1850 6580 M1834 6625 L1860 6625 M1830 6650 L1850 6670", CORAL, 3, wipe(557.00, 0.12))],
             opacity=fade_out(557.6, 0.3), show=win((557.0, 557.95)), z=3))
    out = 578.80
    hide = {"opacity": keys((out, 1), (out + 0.45, 0)), "translateY": keys((out, 0), (out + 0.45, 20, "cubic"))}

    def fadeset(t, d=0.2):
        return keys((t, 0), (t + d, 1), (out, 1), (out + 0.45, 0))
    E(hang_img(s, "c8/tag-events", 1640, 6200, "c8-ev", 559.96, -30, 0, z=4) | {"opacity": fadeset(559.96, 0.12), "show": win((559.96, out + 0.5))})
    E(txt(s, "c8-asof", "as of Aug 2026", 1650, 6265, "hand", 22, MUTED, wipe=wipe(561.56, 0.5), opacity=keys((out, 1), (out + 0.45, 0))))
    for b, (Y, t) in enumerate(zip((6645, 6550, 6455, 6360), (563.29, 563.60, 563.92, 564.24))):
        E(s.img(f"c8/stack-cc-{b + 1}", 1230, Y, eid=f"c8-stack-cc-{b + 1}", translateY=keys((t, -80), (t + 0.3, 0, "cubic"), (out, 0), (out + 0.45, 20)),
                opacity=fadeset(t, 0.12), show=win((t, out + 0.5)), z=1))
    for b, (Y, t) in enumerate(zip((6675, 6610), (565.26, 565.78))):
        E(s.img(f"c8/stack-cx-{b + 1}", 1860, Y, eid=f"c8-stack-cx-{b + 1}", translateY=keys((t, -80), (t + 0.3, 0, "cubic"), (out, 0), (out + 0.45, 20)),
                opacity=fadeset(t, 0.12), show=win((t, out + 0.5)), z=1))
    E(txt(s, "c8-31", "31", 1240, 6295, "marker", 56, wipe=wipe(564.40, 0.3), **hide))
    E(txt(s, "c8-11", "11", 2150, 6560, "marker", 56, wipe=wipe(565.98, 0.3), **hide))
    for nm, X0, Y0, X1, Y1, t in (("card-pre-cc", 1230, 6455, 1530, 6420, 568.47), ("card-stop-cc", 1230, 6550, 1530, 6500, 569.50),
                                  ("card-pre-cx", 1860, 6610, 1850, 6420, 568.47), ("card-stop-cx", 1860, 6675, 1850, 6500, 569.50)):
        E(s.img(f"c8/{nm}", X1, Y1, eid=f"c8-{nm}", z=2, translateX=keys((t, X0 - X1), (t + 0.4, 0, "cubic"), (out, 0)),
              translateY=keys((t, Y0 - Y1), (t + 0.4, 0, "cubic"), (out, 0), (out + 0.45, 20)),
              rotate=keys((t + 0.3, 0), (t + 0.4, 4, "cubic"), (t + 0.55, 0, "cubic")), opacity=fadeset(t, 0.1), show=win((t, out + 0.5))))
    E(s.path("c8-eq", [("M1765 6440 L1835 6440 M1765 6454 L1835 6454", CORAL, 4, wipe(569.70, 0.2)),
                       ("M1765 6520 L1835 6520 M1765 6534 L1835 6534", CORAL, 4, wipe(569.85, 0.2))], z=3, **hide))
    E(txt(s, "c8-both", "both have these", 1640, 6372, "hand", 24, wipe=wipe(570.06, 0.5), z=3, **hide))
    for i, (Y, t) in enumerate(((6385, 571.24), (6465, 571.52))):
        E(imgs(s, f"c4/flag-{i + 1}", 2075, Y, 0.7, f"c8-flag-{i + 1}", z=4, scale=spring(t, 0, 1), style={"transformOrigin": "8% 100%"},
               opacity=keys((out, 1), (out + 0.45, 0)), show=win((t, out + 0.5))))
    E(s.path("c8-scribble", [(hand_d([(1862 + 14 * k, 6436 + (8 if k % 2 else -8)) for k in range(13)], 61, .8, 6), MUTED, 3, wipe(573.84, 0.4)),
                             (hand_d([(1862 + 14 * k, 6516 + (8 if k % 2 else -8)) for k in range(6)], 62, .8, 6), MUTED, 3, wipe(574.10, 0.3))], z=3, **hide))
    E(s.img("c8/bubble-moment", 2160, 6330, eid="c8-bubble", z=4, scale=spring(575.06, 0.6, 1), opacity=fadeset(575.06, 0.15), show=win((575.06, out + 0.5))))
    E(s.path("c8-cando", [(check_d(2245, 6460, 1.0), CORAL, 4, wipe(577.58, 0.3))], z=4, **hide))
    E(txt(s, "c8-cando-txt", "can do", 2140, 6470, "hand", 24, wipe=wipe(577.58, 0.4), z=4, **hide))
    # 第二轮：handlers
    E(hang_img(s, "c8/tag-handlers", 1640, 6200, "c8-hd", 579.66, -30, 0, z=4))
    E(imgs(s, "ctx-strip", 1160, 6672, 0.6, "c8-strip", translateX=keys((582.06, -60), (582.40, 0, "cubic")), opacity=fade_in(582.06, 0.3)))
    E(s.img("c8/socket", 1940, 6650, eid="c8-socket", scale=spring(584.52, 0.6, 1), opacity=fade_in(584.52, 0.12)))
    E(txt(s, "c8-deal", "dealbreaker?", 1650, 6420, "hand", 30, wipe=wipe(586.68, 0.6), opacity=keys((589.0, 1), (589.4, 0)), show=win((586.68, 589.45))))
    E(s.path("c8-deal-x", [(hand_d([(1645, 6448), (1840, 6444)], 63, .6), CORAL, 4, wipe(587.78, 0.3))], opacity=fade_out(589.0, 0.4), show=win((587.78, 589.45))))
    E(s.img("c8/plug-writing", 2160, 6560, eid="c8-plug", z=4, scale=spring(588.76, 0.7, 1), opacity=fade_in(588.76, 0.15),
            translateX=keys((591.14, 0), (591.80, -210, "cubic")), translateY=keys((591.14, 0), (591.80, 80, "cubic"))))
    E(s.path("c8-wire-1", [("M" + " L".join(f"{x:.0f} {y:.0f}" for x, y in bez_pts((2000, 6650), (2030, 6500), (2230, 6520), (2250, 6360))), INK, 4,
                            wipe(592.36, 0.3))], opacity=keys((595.32, 1), (595.47, 0.5), (595.62, 1)), z=2))
    E(s.path("c8-wire-2", [("M" + " L".join(f"{x:.0f} {y:.0f}" for x, y in bez_pts((1500, 6670), (1550, 6050), (2100, 6100), (2230, 6360))), INK, 4,
                            wipe(594.46, 0.6))], opacity=keys((595.32, 1), (595.47, 0.5), (595.62, 1)), z=2))
    E(s.img("c8/bulb-off", 2210, 6240, eid="c8-bulb", z=3, opacity=fade_in(592.70, 0.15),
            src={"steps": [{"t": 0, "v": INFO["c8/bulb-off"]["src"]}, {"t": T(592.80), "v": INFO["c8/bulb-on"]["src"]}]}))
    E(hang_img(s, "c8/tag-skill", 2100, 6480, "c8-skill", 593.62, -25, -4, z=4))
    E(s.img("c8/sticky-problem", 1620, 6300, eid="c8-sticky", rotate=-3, z=5, scale=spring(598.82, 1.25, 1), opacity=fade_in(598.82, 0.12)))
    E(s.path("c8-arrow2", [(arrow_d(1820, 6380, 1960, 6640, 16, 30), CORAL, 4, wipe(600.20, 0.4))], z=5))
    E(s.img("c8/config-stack", 1200, 6380, eid="c8-config", z=4, translateX=keys((603.12, -80), (603.50, 0, "cubic")), opacity=fade_in(603.12, 0.3)))
    E(s.path("c8-config-x", [(cross_d(1330, 6480, 60), CORAL, 5, wipe(604.66, 0.3))], z=5))

    cam = [(546.10, 3440, 6633, 1.2), (550.00, 1880, 6633, 1.2, "cubic"), (604.10, 1880, 6633, 1.2),
           (604.60, 1940, 6633, 1.2, "cubic"), (605.80, 1940, 6633, 1.2)]  # 起飞前右移 60，纸飞机尾巴整个入画
    path = [(545.90, 4050, 6900), (549.80, 2440, 6900, "linear"), (604.90, 2440, 6900)]
    L = "left"
    acts = [(545.90, 549.80, "walk", L), (549.80, 552.00, "present", L), (552.00, 553.60, "talk", L), (553.60, 555.60, "shrug", L),
            (555.60, 558.20, "point", L), (558.20, 559.80, "talk", L), (559.80, 563.20, "present", L), (563.20, 566.20, "point", L),
            (566.20, 567.50, "talk", L), (567.50, 570.00, "point", L), (570.00, 571.00, "talk", L), (571.00, 572.00, "cheer", L),
            (572.00, 574.40, "talk", L), (574.40, 577.40, "think", L), (577.40, 578.70, "nod", L), (578.70, 581.90, "talk", L),
            (581.90, 585.40, "point", L), (585.40, 586.50, "talk", L), (586.50, 587.60, "surprise", L), (587.60, 588.60, "nod", L),
            (588.60, 590.50, "present", L), (590.50, 591.90, "push", L), (591.90, 593.40, "cheer", L), (593.40, 598.60, "talk", L),
            (598.60, 600.40, "point", L), (600.40, 602.80, "talk", L), (602.80, 604.90, "shrug", L)]
    sfx = [("sfx/kenney/card-shove-1.wav", 546.00, -15), ("sfx/kenney/card-place-2.wav", 564.24, -21),
           ("sfx/kenney/ui-click-4.wav", 584.52, -22), ("sfx/kenney/card-place-3.wav", 592.70, -16)]
    return [s], cam, path, acts, sfx
