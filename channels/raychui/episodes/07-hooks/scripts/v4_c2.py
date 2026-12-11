"""第 7 期 v4 第 2 章（108.40–147.80）：三级台阶 → settings.json 卡，停在样段 A 第一帧。制作卡 card-full.md §5。
另返回给样段 A 上下文站 ctx-c2 的入场轨道（enter），由 build_v4_full.py 传给 v4_c3.c3()。"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from v4lib import *  # noqa: E402,F403
from v4lib import INFO  # noqa: E402

HAND = 147.80  # 交接给样段 A 的时刻


def rise(t):
    return {"translateY": spring(t, 40, 0), "opacity": fade_in(t, 0.2)}


def c2():
    s = Station("c2-steps", "C2 三级台阶", 7680, 2050, 8860, 2950)
    E = s.add
    E(ground(s, 7680, 7820, 2900, 121))
    E(s.img("c2/step1", 7820, 2790, eid="c2-step1", **rise(109.62)))
    E(s.img("c2/step2", 8340, 2690, eid="c2-step2", **rise(110.44)))
    E(s.path("c2-arrow", [(arrow_d(7880, 2440, 8300, 2290, 18, 10), CORAL, 4, wipe(113.42, 0.4))]))
    E(txt(s, "c2-arrow-txt", "how sure it must happen", 7900, 2330, "hand", 26, rotate=-20, wipe=wipe(113.78, 0.6)))
    E(s.img("c2/bubble-chat", 8040, 2640, eid="c2-chat", **pop(115.52)))
    E(txt(s, "c2-chat-txt", "say it in the chat", 8050, 2600, "hand", 24, wipe=wipe(116.54, 0.5)))
    E(s.group("c2-page", 8570, 2430, 260, 250, [s.img("c2/mini-page", 0, 0, local=True, eid="c2-page-img"),
                                                 s.img("c2/mini-lines", 0, 0, local=True, eid="c2-page-lines", wipe=wipe(120.42, 0.8))],
              translateY=spring(113.42, -120, 0), opacity=fade_in(113.42, 0.15)))
    E(txt(s, "c2-ref", "a reference", 8840, 2445, "hand", 24, rotate=-6, wipe=wipe(123.48, 0.5)))

    f = Station("c2-file", "C2 settings.json 卡（分层，交接前）", 9380, 2100, 10100, 2780)
    f.d["z"] = 1  # 整站压在样段 ctx 站上面：样段里腿/线画在卡/插线板下面，分层件也得这样，交接才对得上
    E = f.add
    E(f.img("c2/folder-tab", 9450, 2130, eid="c2-folder", translateY=keys((139.68, 60), (139.98, 0, "cubic"), (141.50, 0), (141.80, 60, "cubic")),
            show=win((139.60, 141.85))))
    show = win((0, HAND))
    E(f.img("c2/settings-base", 9440, 2190, eid="c2-set-base", show=show, scale=spring(134.06, 0.9, 1), opacity=fade_in(134.06, 0.2),
            style={"transformOrigin": "50% 100%"}))
    E(f.img("c2/settings-title", 9440, 2190, eid="c2-set-title", show=show, wipe=wipe(137.52, 0.4)))
    for i in range(1, 15):
        t = 134.80 + 0.2 * (i - 1) if i <= 3 else 142.26 + 0.075 * (i - 4)
        E(f.img(f"c2/settings-code-{i:02d}", 9440, 2190, eid=f"c2-set-code-{i:02d}", show=show, wipe=wipe(t, 0.3 if i <= 3 else 0.12)))
    for i, t in enumerate((146.18, 146.62, 146.82)):
        E(f.img(f"c2/settings-box-{i + 1}", 9440, 2190, eid=f"c2-set-box-{i + 1}", show=show, wipe=wipe(t, 0.25)))
    E(f.img("c2/keyboard-x", 9960, 2700, eid="c2-kbd", scale=spring(144.68, 0.6, 1), opacity=keys((144.68, 0), (144.83, 1), (145.90, 1), (146.30, 0)),
            show=win((144.68, 146.30))))
    E(f.path("c2-kbd-x", [(cross_d(10020, 2730, 26), CORAL, 5, wipe(145.10, 0.25))], opacity=fade_out(145.90, 0.4), show=win((145.10, 146.30))))

    legs = [keys((134.06 + 0.085 * i, 0), (134.06 + 0.085 * (i + 1), 1)) for i in range(4)]
    enter = {
        "ctx-step3": rise(111.08),
        "ctx-hook": {"scale": spring(126.36, 0.6, 1), "opacity": fade_in(126.36, 0.15), "rotate": wave(6, 3, 126.78, 0.8)},
        "ctx-hook-strip-g": {"scale": spring(129.92, 1.3, 1), "opacity": fade_in(129.92, 0.12)},
        "ctx-settings-legs": {"draw": legs},
        "ctx-settings": {"show": win((HAND, None))},
    }
    # 审片前自查（字幕挡道具）：卡里 C2-K 是 (8600, 2560, 1.05)，三行字幕（117.65–130.41）把台阶一几乎整块盖住。
    # 拉远到 0.93、中心下移到 2645：台阶都在字幕上面（遮挡 ≤ 15%），台阶三上小炸头顶离画面上沿约 33 px，小炸 465 px
    cam = [(108.60, 6950, 2633, 1.2), (112.50, 8600, 2645, 0.93, "cubic"), (130.60, 8600, 2645, 0.93), (133.60, 9800, 2493, 1.2, "cubic")]

    def seg(t0, t1, pts):
        xs = [abs(b[0] - a[0]) for a, b in zip(pts, pts[1:])]
        tot, acc, out = sum(xs), 0, []
        for (x, y), dx in zip(pts[1:], xs):
            acc += dx
            out.append((round(t0 + (t1 - t0) * acc / tot, 3), x, y, "linear"))
        return out
    path = [(108.40, 6560, 2900), (111.90, 7780, 2900, "linear"), (112.15, 7880, 2790, "linear"), (112.30, 7930, 2790, "linear"),
            (117.60, 7930, 2790)] + seg(117.60, 119.00, [(7930, 2790), (8280, 2790), (8380, 2690), (8450, 2690)]) + \
        [(124.40, 8450, 2690)] + seg(124.40, 125.80, [(8450, 2690), (8800, 2690), (8900, 2590), (8990, 2590)]) + \
        [(130.40, 8990, 2590)] + seg(130.40, 133.50, [(8990, 2590), (9380, 2590), (9640, 2760), (10250, 2760)])
    L, R = "left", "right"
    acts = [(108.40, 112.30, "walk", R), (112.30, 115.00, "think", R), (115.00, 117.60, "point", R), (117.60, 119.00, "walk", R),
            (119.00, 121.80, "nod", R), (121.80, 124.40, "talk", R), (124.40, 125.80, "walk", R), (125.80, 127.60, "point", R),
            (127.60, 129.70, "talk", R), (129.70, 130.40, "cheer", R), (130.40, 133.50, "walk", R), (133.50, 136.40, "present", L),
            (136.40, 139.10, "talk", L), (139.10, 141.60, "point", L), (141.60, 143.20, "talk", L), (143.20, 145.70, "shrug", L),
            (145.70, 147.80, "point", L)]
    sfx = [("reference/v11/assets/sfx/click.wav", 115.52, -22), ("sfx/kenney/card-place-2.wav", 129.92, -16), ("sfx/kenney/soft-thud-1.wav", 134.06, -22)]
    return [s, f], cam, path, acts, sfx, enter
