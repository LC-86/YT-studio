"""第 7 期 v4 开场 O（0.00–28.30）+ O→C1 斜走：制作卡 card-full.md §3。"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from v4lib import *  # noqa: E402,F403
from v4lib import INFO  # noqa: E402


def o():
    st = Station("o", "O 开场：终端 + 便签 + 铁钩", 600, 3150, 2250, 3950)
    E = st.add
    E(ground(st, 640, 2160, 3900, 101))
    # 终端组（结尾 v4_end 往里加三行）
    kids = [st.img("o/terminal", 0, 0, local=True, eid="o-term-img"),
            # 首帧底线 V01 按最底层元素数件：6 行先用合成的一张，608.40 结尾要逐行淡掉时换回逐行（像素相同）
            st.img("o/term-lines", 0, 0, local=True, eid="o-lines", show=win((0, 608.40)))]
    for i in range(6):
        if i == 4:
            continue
        kids.append(st.img(f"o/term-l{i + 1}", 40, 60 + 46 * i, local=True, eid=f"o-l{i + 1}", show=win((608.40, None))))
    wx0, wx1 = INFO["o/term-l6"]["word"]
    kids.append(local_path("o-ring", 880, 450, [(ell(40 + (wx0 + wx1) / 2, 60 + 46 * 5 + 22, (wx1 - wx0) / 2 + 26, 30, 3), CORAL, 4, wipe(3.98, 0.5))]))
    E(st.group("o-term", 700, 3330, 880, 450, kids, rotate=-1.2))
    E(st.path("o-legs", [(hand_d([(860, 3780), (856, 3900)], 5, .6), INK, 7), (hand_d([(1420, 3780), (1424, 3900)], 6, .6), INK, 7),
                         (hand_d([(830, 3900), (886, 3900)], 7, .4), INK, 5), (hand_d([(1394, 3900), (1454, 3900)], 8, .4), INK, 5)]))
    # 便签：外层管结尾那一晃，内层管拍上、晃、卷角、滑落、褪色
    srt = keys((9.30, 5), (10.05, -16, "cubic"))
    wave(3, 3, 7.86, 0.8, track=srt)
    inner = st.group("o-sticky-in", 0, 0, 210, 200, [
        st.img("o/sticky", 0, 0, local=True, eid="o-sticky", src={"steps": [{"t": 0, "v": INFO["o/sticky"]["src"]},
                                                                               {"t": T(8.82), "v": INFO["o/sticky-curl"]["src"]}]}),
        local_path("o-sticky-ul", 210, 200, [(hand_d([(22, 45), (160, 57)], 9, .6), CORAL, 4, wipe(1.90, 0.35))]),
        local_path("o-check", 260, 200, [(check_d(222, 85, 1.1), CORAL, 4, wipe(5.68, 0.3))]),
    ], rotate=srt,
        translateY=keys((9.30, 0), (10.05, 420, "cubic"), (10.15, 414, "cubic"), (10.25, 420, "cubic")),
        scale=spring(0.45, 1.25, 1), opacity=keys((0.45, 0), (0.57, 1), (31.40, 1), (31.80, 0.55, "cubic")))
    inner["x"], inner["y"] = 0, 0
    E(st.group("o-sticky-g", 1430, 3255, 210, 200, [inner], rotate=wave(3, 3, 609.20, 0.6), style={"transformOrigin": "50% 0%"}))
    # 铁钩
    E(st.img("o/iron-hook", 1145, 2765, eid="o-hook",
             translateY=keys((10.02, -400), (12.70, -30, "cubic"), (12.88, 6, "cubic"), (13.05, 0, "cubic")),
             rotate=wave(2.5, 1.3, 13.05, 1.2), style={"transformOrigin": "50% 0%"}))
    # WHEN / DO 两半（c5 素材 ×0.8）
    E(imgs(st, "half-when", 1330, 3236, 0.8, "o-when", rotate=-3, z=3, scale=spring(15.68, 0.6, 1), opacity=fade_in(15.68, 0.15),
           translateY=keys((16.58, 0), (16.68, -10, "cubic"), (16.80, 0, "cubic")), show=win((15.68, 31.40))))
    E(imgs(st, "half-do", 1490, 3240, 0.8, "o-do", rotate=2, z=3, translateX=keys((16.28, 120), (16.58, 0, "cubic")), opacity=fade_in(16.28, 0.2),
           translateY=keys((16.58, 0), (16.68, -10, "cubic"), (16.80, 0, "cubic")), show=win((16.28, 31.40))))
    # 两张拍立得 + 牛皮签
    E(st.group("o-p1", 1730, 3200, 240, 280, [st.img("o/polaroid-gate", 0, 0, local=True, eid="o-p1-img"),
                                               local_path("o-p1-ring", 240, 280, [(ell(175, 173, 40, 36, 5), CORAL, 4, wipe(20.44, 0.3))])],
               rotate=spring(19.22, -10, -4), translateY=spring(19.22, -60, 0), opacity=fade_in(19.22, 0.15), show=win((19.22, 31.40)), z=2))
    # 法官槌敲一下：槌画在照片里，整张拍立得跟着一顿（内层下沉 + 微转）
    p2in = st.group("o-p2-in", 0, 0, 240, 280, [st.img("o/polaroid-gavel", 0, 0, local=True, eid="o-p2-img")],
                    rotate=keys((24.86, 0), (24.96, -3, "cubic"), (25.16, 0, "cubic")),
                    translateY=keys((24.86, 0), (24.96, 5, "cubic"), (25.16, 0, "cubic")))
    E(st.group("o-p2", 1880, 3300, 240, 280, [p2in], rotate=spring(22.96, 12, 5), translateY=spring(22.96, -60, 0),
               opacity=fade_in(22.96, 0.15), show=win((22.96, 31.40)), z=3))
    E(hang_img(st, "o/tag-judge", 1900, 3420, "o-tag", 27.14, -30, -6, z=4, show=win((27.14, 31.40))))

    cam = [(0.0, 1400, 3633, 1.2), (28.30, 1400, 3633, 1.2)] + follow(28.30, 31.60, (1400, 3633), (2700, 2633))
    path = [(0.0, 1930, 3900), (28.30, 1930, 3900), (31.40, 3010, 2900, "linear")]
    L, R = "left", "right"
    acts = [(0, 3.90, "present", L), (3.90, 5.50, "shrug", L), (5.50, 6.60, "talk", L), (6.60, 8.60, "point", L), (8.60, 9.30, "talk", L),
            (9.30, 10.80, "oops", L), (10.80, 13.00, "talk", L), (13.00, 14.20, "nod", L), (14.20, 16.80, "present", L),
            (16.80, 19.10, "talk", L), (19.10, 20.80, "point", L), (20.80, 22.90, "talk", L), (22.90, 24.60, "think", R),
            (24.60, 26.70, "talk", R), (26.70, 28.30, "shrug", R), (28.30, 31.40, "walk", R)]
    sfx = [("sfx/kenney/book-place-2.wav", 0.40, -14), ("sfx/kenney/soft-thud-1.wav", 13.05, -22), ("sfx/kenney/book-flip-1.wav", 28.40, -15)]
    return [st], cam, path, acts, sfx
