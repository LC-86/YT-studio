"""第 7 期 v4 第 6 章（381.90–489.20）：博客页 → 第二个请求 → 守卫和法官 → 判决墙。制作卡 card-full.md §9。"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from v4lib import *  # noqa: E402,F403
from v4lib import INFO  # noqa: E402


def c6():
    q = Station("c6-req", "C6-⑱ 博客页 → 第二个请求窗口 + 三问铭牌", 7390, 6150, 8990, 6910)
    E = q.add
    E(ground(q, 7390, 8990, 6900, 141))
    # 博客页：10 行打出、7 处句式下划线；398.30 缩到右上角
    bi = INFO["c6/blog-base"]
    kids = [q.img("c6/blog-base", 0, 0, local=True, eid="c6-blog-img")]
    for i in range(10):
        kids.append(q.img(f"c6/blog-line-{i + 1:02d}", 0, 0, local=True, eid=f"c6-blog-l{i + 1}", wipe=wipe(386.13 + 0.19 * i, 0.15)))
    ul = []
    for j, i in enumerate(bi["nots"]):
        x0, y, x1 = bi["lines"][i]
        ul.append((hand_d([(x0, y + 6), (x1, y + 5)], 20 + j, .5, 12), CORAL, 3, wipe(390.50 + 0.2 * j, 0.15)))
    kids.append(local_path("c6-blog-ul", 520, 540, ul))
    tw0 = 32 + 300
    kids.append(local_path("c6-fine", 520, 540, [(check_d(tw0 + 20, 110, 1.0), CORAL, 4, wipe(387.36, 0.3))]))
    E(q.group("c6-blog", 7640, 6215, 520, 540, kids, rotate=-1.5, translateY=spring(385.78, -50, 0), opacity=fade_in(385.78, 0.15),
              scale=keys((398.30, 1), (398.90, 0.36, "cubic")), translateX=keys((398.30, 0), (398.90, 920, "cubic")),
              style={"transformOrigin": "0% 0%"}, z=1))
    E(hang_img(q, "c6/tag-ai", 8180, 6690, "c6-tag-ai", 389.32, 30, 6) | {"opacity": keys((389.32, 0), (389.44, 1), (398.30, 1), (398.60, 0))})
    # 纸卷
    E(q.group("c6-scroll", 8400, 6250, 200, 500, [
        q.img("c6/scroll-paper", 10, 20, local=True, eid="c6-scroll-paper", translateY=keys((393.12, -480), (394.50, 0, "cubic"))),
        q.img("c6/scroll-roll", 0, 0, local=True, eid="c6-scroll-roll"),
        local_path("c6-scroll-x", 200, 500, [(cross_d(100, 240, 60), CORAL, 5, wipe(396.44, 0.3))])],
        style={"overflow": "hidden"}, opacity=keys((393.0, 0), (393.12, 1), (396.80, 1), (397.40, 0)),
        translateY=keys((396.80, 0), (397.40, 260, "cubic")), rotate=keys((396.80, 0), (397.40, 20, "cubic")), show=win((393.0, 397.45)), z=2))
    # 请求窗口
    rk = [q.img("c6/req-card", 0, 0, local=True, eid="c6-req-img")]
    lt = [(400.23, 0.5), (401.03, 1.0), (402.60, 0.8), (403.98, 2.6), (406.80, 2.2), (409.79, 1.75), (412.22, 1.06)]
    for i, (t, d) in enumerate(lt):
        rk.append(q.img(f"c6/req-l{i + 1}", 40, 60 + 44 * i, local=True, eid=f"c6-req-l{i + 1}", wipe=wipe(t, d)))
    rk.append(q.img("c6/hl-keep", 40, 60 + 44 * 6, local=True, eid="c6-hl-keep", wipe=wipe(412.90, 0.4)))
    E(q.group("c6-req", 7640, 6300, 940, 420, rk, rotate=0.8, translateY=spring(399.08, -40, 0), opacity=fade_in(399.08, 0.15), z=2))
    for nm, X, Y, t in (("half-when", 7420, 6402, 401.03), ("half-do", 7480, 6534, 403.98)):
        E(q.img(nm, X, Y, eid="c6-" + nm.split("-")[1], z=3, translateX=keys((t, -200), (t + 0.4, 0, "cubic")), opacity=fade_in(t, 0.3)))
    E(q.path("c6-br", [(hand_d([(7620, 6404), (7594, 6404), (7594, 6490), (7620, 6490)], 41, .6, 10), CORAL, 5, wipe(403.40, 0.4)),
                       (hand_d([(7620, 6496), (7594, 6496), (7594, 6666), (7620, 6666)], 42, .6, 10), CORAL, 5, wipe(413.82, 0.4))], z=4))
    E(hang_img(q, "c6/tag-project", 7600, 6712, "c6-project", 416.54, -30, 0, z=3))
    rv = [q.img("rivet", x - 8, y - 8, local=True, eid=f"c6-rivet-{i + 1}", scale=spring(418.10 + 0.1 * i, 0, 1))
          for i, (x, y) in enumerate(((18, 18), (262, 18), (18, 122)))]
    E(q.group("c6-plate", 8470, 6440, 280, 140, [q.img("c6/plate", 0, 0, local=True, eid="c6-plate-img")] + rv,
              scale=keys((417.98, 0.8), (418.30, 1, "cubic"), (421.74, 1), (421.90, 1.04, "cubic"), (422.10, 1, "cubic")),
              opacity=fade_in(417.98, 0.15), z=5))
    E(txt(q, "c6-v-when", "Stop", 8560, 6458, "hand", 26, wipe=wipe(418.50, 0.3), z=6))
    E(txt(q, "c6-v-what", "command", 8560, 6538, "hand", 26, wipe=wipe(423.48, 0.4), z=6))
    E(q.img("c6/stamp-exit", 8660, 6430, eid="c6-exit-stamp", z=6, scale=keys((418.50, 1.3), (418.65, 1, "cubic")), opacity=keys((418.50, 0), (418.65, 1))))
    E(imgs(q, "c4/flag-2", 8735, 6436, 0.5, "c6-here-flag", z=6, scale=spring(418.80, 0, 1), style={"transformOrigin": "8% 100%"}))
    E(txt(q, "c6-here", "you are here", 8778, 6446, "hand", 18, wipe=wipe(418.80, 0.4), z=6))
    E(q.img("c6/plug-cmd", 8670, 6520, eid="c6-plug", z=6, scale=keys((423.48, 1.3), (423.63, 1, "cubic")), opacity=keys((423.48, 0), (423.63, 1))))

    # ⑲ 守卫亭 vs 法官席
    c = Station("c6-court", "C6-⑲ 守卫亭 vs 法官席", 5750, 6150, 7350, 6910)
    E = c.add
    E(ground(c, 5750, 7350, 6900, 142))
    E(c.img("c6/booth", 6900, 6430, eid="c6-booth", wipe=wipe(427.48, 0.5)))
    ck = [c.img("c6/clipboard", 0, 0, local=True, eid="c6-clip-img")]
    for i, t in enumerate((433.18, 434.44, 434.78)):
        ck.append(c.img(f"c6/clip-l{i + 1}", 10, 58 + 34 * i, local=True, eid=f"c6-clip-l{i + 1}", wipe=wipe(t, 0.4), **({"opacity": 0.45} if i == 2 else {})))
    E(c.group("c6-clip", 6960, 6500, 160, 200, ck, translateY=keys((431.74, 30), (432.04, 0, "cubic")), opacity=fade_in(431.74, 0.3), z=2))
    jump2 = keys((443.60, 0), (443.72, -12, "cubic"), (443.90, 0, "cubic"))
    E(c.img("c6/bench", 5810, 6430, eid="c6-bench", wipe=wipe(436.68, 0.5)))
    E(c.img("c6/gavel", 6180, 6395, eid="c6-gavel", z=2, translateY=spring(438.18, -40, 0), opacity=fade_in(438.18, 0.15),
            rotate=keys((439.66, 0), (439.81, -30, "cubic"), (439.96, 0, "cubic")), style={"transformOrigin": origin("c6/gavel", 10, 80)}))
    for key, X, rot, t, eid in (("c6/tag-guard", 6930, 2.5, 440.66, "c6-st-guard"), ("c6/tag-judge", 5880, -2, 441.44, "c6-st-judge")):
        e = ctag(c, key, X, 6322, rot, t, eid)
        e["translateY"] = jump2
        E(e)
    E(c.path("c6-calls", [(arrow_d(6900, 6520, 6330, 6520, 18, 180), CORAL, 5, wipe(442.28, 0.5))], z=3))
    E(txt(c, "c6-calls-txt", "calls one in", 6470, 6345, "hand", 26, rotate=12, wipe=wipe(442.56, 0.5)))
    E(hang_img(c, "c6/tag-taste", 5900, 6780, "c6-taste", 445.11, -30, 0, z=3))
    E(hang_img(c, "c6/tag-rule", 6920, 6780, "c6-rule", 448.96, -30, 0, z=3))
    E(txt(c, "c6-to-script", "→ SCRIPT", 7080, 6795, "marker", 26, wipe=wipe(449.86, 0.4), z=3))
    E(txt(c, "c6-to-agent", "→ AGENT", 6060, 6795, "marker", 26, wipe=wipe(451.44, 0.4), z=3))

    # ⑳ 判决墙
    w = Station("c6-wall", "C6-⑳ 判决墙", 4180, 6150, 5780, 6910)
    E = w.add
    E(ground(w, 4180, 5780, 6900, 143))
    wapp = {"opacity": keys((453.50, 0), (453.90, 1, "cubic")), "translateY": keys((453.50, 30), (453.90, 0, "cubic"))}
    E(w.path("c6-wall-legs", [(hand_d([(4340, 6800), (4340, 6900)], 3, .5), INK, 8), (hand_d([(5220, 6800), (5220, 6900)], 4, .5), INK, 8)], **wapp))
    E(w.img("c6/wall", 4280, 6200, eid="c6-wall", **wapp))
    bb = INFO["c6/blog-big"]
    pk = [w.img("c6/blog-big", 0, 0, local=True, eid="c6-page-img"),
          w.img("c6/blog-big-rev", 0, 0, local=True, eid="c6-page-rev", wipe=wipe(466.88, 0.8))]
    nums, uls = [], []
    for j, i in enumerate(bb["nots"]):
        x0, y, x1 = bb["lines"][i]
        t = 460.62  # 卡 §16 退路（事件密度）：7 个编号连同下划线一次全出
        nums.append(txt(w, f"c6-num{j + 1}", str(j + 1), x1 + 6, y - 26, "marker", 22, local=True))
        uls.append((hand_d([(x0, y + 5), (x1, y + 4)], 30 + j, .5, 12), CORAL, 3, wipe(t, 0.15)))
    pk.append(local_path("c6-ul", 420, 520, uls, opacity=keys((466.88, 1), (467.40, 0))))
    pk.append(w.group("c6-nums", 0, 0, 420, 520, nums, opacity=keys((460.62, 0), (460.72, 1), (466.88, 1), (467.40, 0))))
    pk[-1]["x"], pk[-1]["y"] = 0, 0
    x0, y4, x1 = bb["lines"][3]
    pk.append(local_path("c6-pencil", 420, 520, [(hand_d([(x0, y4 - 6), (x1, y4 - 9)], 44, 1.6, 8), MUTED, 3, wipe(474.94, 0.4))]))
    for k, (X, Y) in enumerate(((60, -6), (350, -8))):
        pk.append(w.img("rivet", X, Y, local=True, eid=f"c6-pin-{k + 1}", scale=spring(455.15 + 0.08 * k, 0, 1.6)))
    E(w.group("c6-page", 4320, 6240, 420, 520, pk, rotate=-1, scale=spring(455.02, 1.1, 1), opacity=fade_in(455.02, 0.15), z=2))
    E(w.img("c4/magnifier", 4380, 6300, eid="c6-mag", z=4, translateY=keys((459.64, 0), (461.00, 380, "cubic"), (469.40, 0), (470.30, 380, "cubic")),
            translateX=keys((459.64, 0), (461.00, 60, "cubic"), (469.40, 0), (470.30, 60, "cubic")),
            opacity=keys((459.64, 0), (459.8, 1), (461.0, 1), (461.3, 0), (469.40, 0), (469.55, 1), (470.30, 1), (470.6, 0)),
            show=win((459.64, 461.35), (469.40, 470.65))))
    E(w.group("c6-round", 4800, 6240, 200, 90, [
        w.img("c6/round", 0, 0, local=True, eid="c6-round-img"), tapei(60, -16, 90, -3, "c6-round-tape"),
        txt(w, "c6-round-n0", "1 / 3", 118, 18, "marker", 28, local=True, show=win((0, 470.70))),
        txt(w, "c6-round-n1", [{"text": "1", "strike": 3}, " / 3"], 118, 18, "marker", 28, local=True, show=win((470.70, None))),
        txt(w, "c6-round-n2", "2", 104, -14, "marker", 28, local=True, wipe=wipe(470.70, 0.3))],
        rotate=3, scale=spring(458.08, 1.2, 1), opacity=fade_in(458.08, 0.12), z=3))
    E(txt(w, "c6-flagged", "flagged: \"It's not A, it's B\"\n× 7", 4790, 6380, "hand", 22, wipe=wipe(463.29, 1.2),
          style={"whiteSpace": "pre-line"}, z=3))
    E(w.img("c6/door-mini", 5110, 6250, eid="c6-door", opacity=fade_in(456.02, 0.3), z=2))
    E(w.path("c6-door-bar", [(hand_d([(5100, 6380), (5250, 6380)], 46, .4), CORAL, 6, wipe(457.24, 0.25))], z=3,
             rotate=keys((473.36, 0), (473.76, -80, "cubic")), style={"transformOrigin": "920px 230px"}))
    E(w.img("c6/stamp-fail", 4800, 6470, eid="c6-fail", z=4, scale=keys((465.42, 1.3), (465.57, 1, "cubic")),
            opacity=keys((465.42, 0), (465.57, 1), (466.88, 1), (467.20, 0.3))))
    E(w.img("c6/stamp-pass", 4800, 6580, eid="c6-pass", z=4, scale=keys((470.92, 1.3), (471.07, 1, "cubic")), opacity=keys((470.92, 0), (471.07, 1))))
    E(w.img("c6/seal", 4640, 6650, eid="c6-seal", z=5, scale=keys((471.98, 1.4), (472.20, 1, "cubic")), rotate=keys((471.98, -8), (472.20, 0, "cubic")),
            opacity=keys((471.98, 0), (472.10, 1))))
    E(txt(w, "c6-hash", "#b71e", 4760, 6690, "hand", 22, wipe=wipe(472.38, 0.3), z=5))
    E(txt(w, "c6-hash2", "#9c04", 4900, 6690, "hand", 22, wipe=wipe(475.26, 0.3), z=5))
    E(w.path("c6-neq", [("M4850 6700 L4880 6700 M4850 6712 L4880 6712 M4874 6692 L4858 6720", CORAL, 4, wipe(476.48, 0.3)),
                        (arrow_d(4530, 6330, 4520, 6290, 10, 30), CORAL, 4, wipe(478.04, 0.4))], z=5))
    pr = INFO["c6/polaroid-review"]
    E(w.group("c6-polaroid", 5030, 6470, 240, 200, [
        w.img("c6/polaroid-review", 0, 0, local=True, eid="c6-pol-img"),
        local_path("c6-pol-arrow", 240, 200, [(arrow_d(*pr["arrow"][0], *pr["arrow"][1], 12), CORAL, 4, wipe(482.10, 0.4))]),
        local_path("c6-pol-ul", 240, 200, [(hand_d([(pr["cap"][0], pr["cap"][1]), (pr["cap"][2], pr["cap"][1])], 47, .5), MUTED, 3, wipe(484.50, 0.4))]),
        w.img("rivet", 112, -6, local=True, eid="c6-pol-pin")],
        rotate=spring(480.24, -8, 2), opacity=fade_in(480.24, 0.12), scale=spring(480.24, 1.15, 1), z=3))
    E(w.img("c6/play", 5200, 6440, eid="c6-play", z=4, scale=spring(487.04, 1.4, 1), opacity=fade_in(487.04, 0.12)))

    cam = [(382.10, 9760, 6633, 1.2), (386.50, 8190, 6633, 1.2, "cubic"), (424.20, 8190, 6633, 1.2), (429.60, 6550, 6633, 1.2, "cubic"),
           (452.90, 6550, 6633, 1.2), (455.80, 4980, 6633, 1.2, "cubic"), (489.40, 4980, 6633, 1.2)]
    path = [(381.90, 10420, 6900), (386.30, 8800, 6900, "linear"), (424.00, 8800, 6900), (429.40, 6640, 6900, "linear"),
            (452.70, 6640, 6900), (455.60, 5500, 6900, "linear"), (489.20, 5500, 6900)]
    L, R = "left", "right"
    acts = [(381.90, 386.30, "walk", L), (386.30, 388.00, "present", L), (388.00, 389.90, "talk", L), (389.90, 392.40, "point", L),
            (392.40, 395.00, "panic", L), (395.00, 397.20, "shrug", L), (397.20, 399.80, "talk", L), (399.80, 403.90, "present", L),
            (403.90, 406.80, "point", L), (406.80, 412.10, "talk", L), (412.10, 414.20, "point", L), (414.20, 417.80, "talk", L),
            (417.80, 419.80, "point", L), (419.80, 421.60, "talk", L), (421.60, 422.40, "surprise", L), (422.40, 424.00, "point", L),
            (424.00, 429.40, "walk", L), (429.40, 431.60, "shrug", R), (431.60, 435.30, "point", R), (435.30, 437.60, "present", L),
            (437.60, 440.40, "talk", L), (440.40, 441.30, "point", R), (441.30, 442.20, "point", L), (442.20, 445.00, "talk", R),
            (445.00, 447.20, "point", L), (447.20, 449.70, "point", R), (449.70, 451.30, "talk", R), (451.30, 452.70, "nod", L),
            (452.70, 455.60, "walk", L), (455.60, 457.80, "present", L), (457.80, 459.40, "talk", L), (459.40, 462.40, "point", L),
            (462.40, 465.30, "talk", L), (465.30, 466.60, "oops", L), (466.60, 470.60, "talk", L), (470.60, 471.80, "cheer", L),
            (471.80, 474.40, "point", L), (474.40, 476.40, "talk", L), (476.40, 478.40, "surprise", L), (478.40, 479.80, "talk", L),
            (479.80, 482.80, "point", L), (482.80, 485.40, "talk", L), (485.40, 487.80, "point", L), (487.80, 489.20, "nod", L)]
    sfx = [("reference/v11/assets/sfx/whoosh.wav", 382.10, -15), ("sfx/kenney/book-place-1.wav", 399.08, -16),
           ("reference/v11/assets/sfx/click.wav", 418.50, -22), ("sfx/kenney/card-shove-1.wav", 423.48, -21),
           ("sfx/kenney/drop-3.wav", 441.44, -22), ("sfx/kenney/card-place-2.wav", 465.42, -16),
           ("sfx/kenney/soft-thud-1.wav", 471.98, -22), ("reference/v11/assets/sfx/pop.wav", 480.24, -22)]
    return [q, c, w], cam, path, acts, sfx
