"""第 7 期 v4 第 7 章（489.20–545.90）：门铃落叶 → 旋转门 → 检票口、侧门。制作卡 card-full.md §10。"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from v4lib import *  # noqa: E402,F403
from v4lib import INFO  # noqa: E402


def c7():
    s = Station("c7", "C7 门铃 + 旋转门", 2640, 6150, 4240, 6910)
    E = s.add
    E(ground(s, 2640, 4240, 6900, 151))
    app = fade_in(491.90, 0.4)
    E(s.img("c7/tree", 2720, 6260, eid="c7-tree", opacity=app))
    E(s.img("c7/c5-mini", 2790, 6640, eid="c7-c5mini", scale=spring(513.52, 1.3, 1), opacity=fade_in(513.52, 0.12), z=2))
    E(s.path("c7-c5tick", [(check_d(2930, 6640, 1.0), CORAL, 4, wipe(515.86, 0.3))], z=3))
    # 门 → 旋转门（520.70–521.10 交叉淡换）
    E(s.img("c7/door", 3260, 6300, eid="c7-door", opacity=keys((491.90, 0), (492.30, 1, "cubic"), (520.70, 1), (521.10, 0)), show=win((491.90, 521.15))))
    rv = keys((520.70, 0), (521.10, 1))
    E(s.img("c7/rev-back", 3260, 6300, eid="c7-rev-back", opacity=rv, show=win((520.70, None))))
    steps = [{"t": 0, "v": INFO["c7/rev-wing-0"]["src"]}]

    def spin(t0, n, dt):
        for i in range(n):
            steps.append({"t": T(round(t0 + dt * (i + 1), 3)), "v": INFO[f"c7/rev-wing-{(i + 1) % 4}"]["src"]})
    spin(522.70, 4, 0.1)
    spin(526.60, 4, 0.1)
    k = 529.90
    n = int((532.0 - 529.90) / 0.06)
    spin(k, n - (n % 4), 0.06)
    E(s.img("c7/rev-wing-0", 3260, 6300, eid="c7-rev-wing", opacity=rv, src={"steps": steps}, show=win((520.70, None))))
    # 小光标：走到门口，被转进去再送出来（两次），然后连转三圈
    cx = [(522.07, 0), (522.70, -150, "cubic"), (523.00, -230, "cubic"), (523.30, -150), (523.60, 0, "cubic"),
          (526.14, 0), (526.60, -150, "cubic"), (526.90, -230, "cubic"), (527.20, 0, "cubic")]
    loop = []
    for i in range(3):
        t0 = 529.90 + 0.7 * i
        loop += ([(t0, 0)] if i == 0 else []) + [(t0 + 0.2, -150, "cubic"), (t0 + 0.35, -230), (t0 + 0.5, -150), (t0 + 0.7, 0, "cubic")]
    cy = keys((522.07, 0), (522.70, 0), (523.00, -20, "cubic"), (523.30, 0, "cubic"), (526.60, 0), (526.90, -20, "cubic"), (527.20, 0, "cubic"))
    # 光标原地敲两下（524.42）放在外面一层组上：和走进走出分开，算一个独立的画面动作
    cur = s.img("c7/cursor", 0, 0, eid="c7-cursor", local=True, opacity=keys((521.80, 0), (522.07, 1)), show=win((521.80, None)),
                translateX=keys(*(cx + loop)), translateY=cy)
    E(s.group("c7-cursor-tap", 3650, 6830 - 70, INFO["c7/cursor"]["w"], INFO["c7/cursor"]["h"], [cur],
              translateY=wave(4, 3, 524.42, 0.58), z=2))
    E(s.img("c7/rev-front", 3260, 6300, eid="c7-rev-front", opacity=rv, show=win((520.70, None)), z=3))
    E(s.img("c7/bell", 3660, 6480, eid="c7-bell", opacity=app, z=2,
            rotate={"value": 0, "wave": {"fn": "sin", "freq": round(8 * 2 * math.pi, 3), "phase": 0, "from": T(500.34), "to": T(507.1),
                                         "amp": keys(*sum([[(t - 0.001, 0), (t, 6), (t + 0.25, 0)] for t in
                                                           (500.34, 500.96, 501.52, 502.50, 502.88, 503.42, 503.70, 505.68, 506.28, 506.84)], []))}}))
    E(s.img("c7/cal-1", 3680, 6290, eid="c7-cal", src={"steps": [{"t": 0, "v": INFO["c7/cal-1"]["src"]}, {"t": T(493.92), "v": INFO["c7/cal-2"]["src"]},
                                                              {"t": T(494.12), "v": INFO["c7/cal-3"]["src"]}]},
            opacity=keys((493.72, 0), (493.82, 1), (497.20, 1), (497.60, 0)), show=win((493.72, 497.65)), z=3))
    for i, (nm, Y, t) in enumerate((("tag-scope", 6320, 495.24), ("tag-stop", 6390, 495.42))):
        jt = 496.80 if i == 0 else 520.38
        e = hang_img(s, f"c7/{nm}", 3140, Y, f"c7-tag-{i + 1}", t, -30, 0, z=4)
        e["translateY"] = keys((jt, 0), (jt + 0.12, -10, "cubic"), (jt + 0.3, 0, "cubic"))
        E(e)
    E(s.path("c7-fan-wide", [(dashes(3680, 6530, 2700, 6260, 14, 10), CORAL, 4, wipe(498.92, 0.4)), (dashes(3680, 6530, 2700, 6900, 14, 10), CORAL, 4, wipe(498.92, 0.4))],
             opacity=fade_out(508.30, 0.3), z=1))
    E(txt(s, "c7-wide-txt", "wide scope", 3140, 6240, "hand", 26, rotate=-14, wipe=wipe(499.20, 0.4), opacity=fade_out(508.30, 0.3)))
    # 落叶：每片落地时响一次门铃（DING! 弹出）
    lands = (500.34, 500.96, 501.52, 502.50, 502.88, 503.42, 503.70, 505.68, 506.28, 506.84)
    dings = ((3720, 6330), (3800, 6400), (3600, 6360), (3860, 6320), (3680, 6430), (3770, 6300), (3900, 6420), (3640, 6300), (3820, 6460), (3740, 6380))
    r = random.Random(17)
    for i, tl in enumerate(lands):
        x0 = 2800 + 280 * r.random()
        y0 = 6400 + 160 * r.random()
        x1 = 2760 + 600 * r.random()
        t0 = tl - 0.9
        nm = "c7/leaf-" + "abc"[i % 3]
        E(s.img(nm, x0, y0, eid=f"c7-leaf-{i + 1}", show=win((t0, None)), opacity=keys((t0, 0), (t0 + 0.1, 1)),
                translateY=keys((t0, 0), (tl, 6880 - y0, "cubic")),
                translateX=keys((t0, 0), (t0 + 0.3, (x1 - x0) * 0.3 + 30), (t0 + 0.6, (x1 - x0) * 0.7 - 30), (tl, x1 - x0, "cubic")),
                rotate=keys((t0, 0), (t0 + 0.3, 35), (t0 + 0.6, -25), (tl, 10 + 30 * r.random()))))
        x, y = dings[i]
        rot = (-8, 6, 3, -4, 8, -6, 2, -3, 7, -5)[i]
        if i in (5, 7):
            continue  # 和下一个一起弹（卡 §16 退路：后 5 个两两合并）
        pop_kw = dict(scale=keys((tl, 0.6), (tl + 0.08, 1.1, "cubic"), (tl + 0.15, 1, "cubic")), opacity=keys((tl, 0), (tl + 0.05, 1), (508.30, 1), (508.60, 0)),
                      show=win((tl, 508.65)), z=5)
        if i in (6, 8):
            pair = [txt(s, f"c7-ding-{j + 1}", "DING!", dings[j][0], dings[j][1], "marker", 34 + (j * 7) % 11, rotate=(-8, 6, 3, -4, 8, -6, 2, -3, 7, -5)[j])
                    for j in (i - 1, i)]
            E(s.group(f"c7-ding-{i}-{i + 1}", s.x0, s.y0, s.w, s.h, pair, style={"transformOrigin": f"{(dings[i - 1][0] + x) / 2 - s.x0 + 60}px {(dings[i - 1][1] + y) / 2 - s.y0 + 20}px"}, **pop_kw))
            continue
        E(txt(s, f"c7-ding-{i + 1}", "DING!", x, y, "marker", 34 + (i * 7) % 11, rotate=rot, **pop_kw))
    # 小漏斗 + 窄扇面 + 两片被弹开的叶子
    E(s.img("c7/funnel-mini", 3560, 6470, eid="c7-funnel", z=3, translateX=spring(509.22, 80, 0), opacity=fade_in(509.22, 0.15)))
    E(s.path("c7-fan-narrow", [(dashes(3680, 6560, 3300, 6860, 14, 10), CORAL, 4, wipe(509.40, 0.4)), (dashes(3680, 6560, 3600, 6900, 14, 10), CORAL, 4, wipe(509.40, 0.4))], z=2))
    for i, (t0, xa, xb) in enumerate(((509.90, 3560, 3470), (510.50, 3590, 3420))):
        E(s.img("c7/leaf-b", xa, 6320, eid=f"c7-leaf-x{i + 1}", show=win((t0, None)), z=4,
                translateY=keys((t0, 0), (t0 + 0.5, 150, "cubic"), (t0 + 0.6, 140), (t0 + 1.1, 560, "cubic")),
                translateX=keys((t0, 0), (t0 + 0.5, 20), (t0 + 1.1, xb - xa - 80, "cubic")),
                rotate=keys((t0, 0), (t0 + 0.5, 20), (t0 + 1.1, -60)), opacity=keys((t0, 0), (t0 + 0.1, 1), (517.44, 1), (517.84, 0.4))))
    E(s.path("c7-loop", [("M3360 6230 C3330 6200 3290 6200 3290 6230 C3290 6260 3330 6260 3360 6230 C3390 6200 3430 6200 3430 6230 C3430 6260 3390 6260 3360 6230",
                          CORAL, 5, wipe(530.86, 0.5)), ("M3440 6300 L3470 6290 M3442 6320 L3476 6322", CORAL, 3, wipe(528.12, 0.15))],
             opacity=keys((530.86, 1), (533.00, 1), (533.30, 0)), show=win((528.12, 533.35)), z=4))
    E(s.img("c7/gate", 3720, 6690, eid="c7-gate", z=3, translateY=spring(533.70, 40, 0), opacity=fade_in(533.70, 0.15)))
    E(s.img("c7/page-sealed", 3420, 6760, eid="c7-page-ok", z=4, translateX=keys((535.42, 0), (538.06, 480)),
            opacity=keys((535.42, 0), (535.6, 1), (537.80, 1), (538.10, 0)), show=win((535.42, 538.15))))
    E(s.img("c7/counter", 3330, 6240, eid="c7-counter", z=3, opacity=fade_in(521.10, 0.3)))
    cb = INFO["c7/counter"]["boxes"]
    E(s.path("c7-x", [(cross_d(3330 + bx, 6240 + by, 12), INK, 4, wipe(t, 0.12)) for (bx, by), t in zip(cb, (539.20, 539.44, 539.78))], z=4))
    E(s.img("c7/side-closed", 3140, 6700, eid="c7-side", opacity=app, z=2,
            src={"steps": [{"t": 0, "v": INFO["c7/side-closed"]["src"]}, {"t": T(540.76), "v": INFO["c7/side-open"]["src"]}]}))
    E(s.img("c7/hand", 3140, 6740, eid="c7-hand", z=3, translateX=keys((542.14, -60), (542.50, 0, "cubic"), (543.00, 0), (543.40, -60, "cubic")),
            opacity=keys((542.14, 0), (542.3, 1), (543.2, 1), (543.40, 0)), show=win((542.14, 543.45))))
    E(s.img("c7/page-plain", 3420, 6760, eid="c7-page-hand", z=4, translateX=keys((542.14, 0), (542.80, -250, "cubic"), (543.00, -250), (543.40, -310, "cubic")),
            opacity=keys((542.0, 0), (542.14, 1), (543.2, 1), (543.40, 0)), show=win((542.0, 543.45))))
    E(s.path("c7-ticks", [(check_d(3700, 6440, 1.0), CORAL, 4, wipe(544.26, 0.3)), (check_d(3860, 6660, 1.0), CORAL, 4, wipe(545.54, 0.3))], z=5))

    cam = [(489.40, 4980, 6633, 1.2), (493.00, 3440, 6633, 1.2, "cubic"), (546.10, 3440, 6633, 1.2)]
    path = [(489.20, 5500, 6900), (492.80, 4050, 6900, "linear"), (545.90, 4050, 6900)]
    L = "left"
    acts = [(489.20, 492.80, "walk", L), (492.80, 495.00, "present", L), (495.00, 496.80, "point", L), (496.80, 498.80, "talk", L),
            (498.80, 501.00, "point", L), (501.00, 504.70, "talk", L), (504.70, 507.40, "cover", L), (507.40, 509.00, "talk", L),
            (509.00, 511.00, "point", L), (511.00, 513.30, "talk", L), (513.30, 516.40, "point", L), (516.40, 519.30, "talk", L),
            (519.30, 521.20, "point", L), (521.20, 523.40, "present", L), (523.40, 528.80, "talk", L), (528.80, 530.40, "think", L),
            (530.40, 532.40, "panic", L), (532.40, 533.50, "talk", L), (533.50, 535.20, "point", L), (535.20, 538.40, "nod", L),
            (538.40, 540.60, "point", L), (540.60, 543.20, "present", L), (543.20, 544.40, "nod", L), (544.40, 545.90, "talk", L)]
    sfx = [("sfx/kenney/book-flip-1.wav", 489.30, -15), ("reference/v11/assets/sfx/pop-hi.wav", 500.34, -22),
           ("sfx/kenney/card-shove-1.wav", 521.00, -21), ("sfx/kenney/card-place-4.wav", 533.70, -16)]
    return [s], cam, path, acts, sfx
