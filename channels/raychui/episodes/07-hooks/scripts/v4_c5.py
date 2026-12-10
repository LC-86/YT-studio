"""第 7 期 v4 第 5 章（样段 B，280.30–381.90）：站点、镜头、路线、动作、音效。从 build_v4_samples.py 原样搬来。"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from v4lib import *  # noqa: E402,F403
from v4lib import INFO, T, math, random  # noqa: E402


def c5(enter=None):
    c4 = Station("ctx-c4", "C4 尾（上下文）：五孔插线板", 12850, 4300, 14350, 5100)
    E = c4.add
    E(c4.path("ground", [(hand_d([(12850, 5002), (14350, 4998)], 31, .8, 40), INK, 3, None, {"opacity": 0.35})]))
    plugs = INFO["ctx-strip"]["plugs"]
    cl = [(13400, 4552), (13480, 4558), (13560, 4556), (13640, 4548)]
    cables = []
    for i in range(1, 5):
        x0, y0 = 13150 + plugs[i], 4883
        x1, y1 = cl[i - 1]
        cables.append(("M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in bez_pts((x0, y0), (x0, y0 - 140), (x1, y1 + 150), (x1, y1))), INK, 3.5))
    x0 = 13150 + plugs[0]
    cables.append(("M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in bez_pts((x0, 4883), (x0, 4820), (13180, 4840), (13118, 4850))), INK, 3.5))
    E(c4.path("ctx-cables", cables))
    E(c4.path("ctx-table", [(hand_d([(12920, 4904), (13100, 4904)], 32, .5), INK, 6), (hand_d([(12940, 4904), (12936, 5000)], 33, .5), INK, 6),
                            (hand_d([(13080, 4904), (13084, 5000)], 34, .5), INK, 6)]))
    E(c4.img("ctx-cloud", 13350, 4420))
    E(c4.img("ctx-laptop", 12900, 4760))
    E(c4.img("ctx-strip", 13150, 4885))
    wa = INFO["ctx-workhorse"]
    E(c4.img("ctx-workhorse", 13160, 4820 - wa["tag_top"], rotate=-6, style={"transformOrigin": origin("ctx-workhorse", *wa["hang"])}))
    E(c4.img("json-scrap", 12950, 4450, rotate=-4, opacity=spring(283.82, 0, 1), scale=spring(283.82, 0.7, 1)))
    E(c4.path("json-x", [(hand_d([(12962, 4468), (13198, 4590)], 35, 1.5), CORAL, 6, wipe(284.12, 0.15)),
                         (hand_d([(13196, 4458), (12966, 4596)], 36, 1.5), CORAL, 6, wipe(284.30, 0.15))]))

    rq = Station("c5-req", "C5 请求窗口（区域含小炸站位 b1）", 10780, 6230, 12400, 6910)
    E = rq.add
    DY = 50  # 整组下移 50：窗口不再贴着画面顶，空白匀到上下
    # 请求窗口
    lines_t = [(294.42, 295.75), (296.53, 297.95), (298.59, 299.40), (300.09, 302.70), (302.72, 305.80), (306.33, 307.30), (307.88, 308.70)]
    kids = [rq.img("req-card", 0, 0, local=True)]
    for i, (a, b) in enumerate(lines_t):
        kids.append(rq.img(f"req-l{i + 1}", 26, 55 + 41.85 * i, local=True, wipe=wipe(a, b - a)))
    for key, t in (("hl-git", 319.62), ("hl-block", 321.10)):
        h = INFO[key]
        kids.append(rq.img(key, 26 + h["x"] - 4, 55 + 41.85 * (h["line"] - 1), local=True, wipe=wipe(t, 0.5)))
    E(rq.group("req-g", 11060, 6250 + DY, 1000, 420, kids, rotate=-0.8, opacity=keys((292.58, 0), (292.83, 1, "cubic")),
               scale=spring(292.58, 0.92, 1)))
    E(rq.path("brackets", [(hand_d([(11040, 6352 + DY), (11014, 6352 + DY), (11014, 6392 + DY), (11040, 6392 + DY)], 41, .6, 10), CORAL, 5, wipe(297.95, 0.4)),
                           (hand_d([(11040, 6398 + DY), (11014, 6398 + DY), (11014, 6562 + DY), (11040, 6562 + DY)], 42, .6, 10), CORAL, 5, wipe(307.30, 0.4))], z=4))
    E(rq.path("ul-l7", [(hand_d([(11150, 6606 + DY), (11400, 6603 + DY)], 43, .7), CORAL, 4, wipe(312.14, 0.4))], z=4))
    # 两张半截纸条
    for nm, X, Y, rot, sx, sy, dx0, t in (("half-when", 11120, 6330 + DY, -3, 10840, 6362 + DY, -300, 288.80), ("half-do", 11560, 6350 + DY, 2, 10900, 6500 + DY, 300, 289.36)):
        a = INFO[nm]
        E(rq.group(nm + "-g", X, Y, a["cw"], a["ch"], [rq.img(nm, 0, 0, local=True), tape(-24 if nm == "half-when" else a["cw"] - 70, -16, 80)],
                   rotate=rot, z=5,
                   translateX=keys((t, dx0), (t + 0.5, 0, "cubic"), (292.58, 0), (293.30, sx - X, "cubic")),
                   translateY=keys((292.58, 0), (293.30, sy - Y, "cubic")),
                   opacity=keys((t, 0), (t + 0.5, 1, "cubic")),
                   scale=keys((292.58, 1), (293.30, 0.65, "cubic"), (318.06, 0.65), (318.20, 0.75, "cubic"), (318.50, 0.65, "cubic")),
                   style={"transformOrigin": "0% 0%"}))
    E(rq.img("door-stamp", 11760, 6260 + DY, z=5, opacity=keys((290.04, 0), (290.24, 1), (292.58, 1), (292.98, 0, "cubic")),
             scale=keys((290.04, 1.3), (290.24, 1, "cubic")), show=win((290.04, 293.0))))
    # 两格勾选
    # 空白卡片在窗口落下后就贴在纸上（填满窗口下方），两行字仍按原时刻写出
    E(rq.group("checklist-g", 11160, 6745, 470, 112, [rq.img("checklist", 0, 0, local=True),
                                                       rq.img("check-1", 18, 30, local=True, wipe=wipe(313.74, 0.5)),
                                                       rq.img("check-2", 18, 64, local=True, wipe=wipe(314.78, 0.5))],
               rotate=1.2, opacity=keys((293.0, 0), (293.4, 1, "cubic"))))
    # GLOBAL 伞牌
    folders = [rq.img(f"folder-{i + 1}", x, 122, local=True, scale=spring(t, 0, 1))
               for i, (x, t) in enumerate(((42, 327.38), (92, 327.74), (142, 328.08)))]
    ua = INFO["umbrella"]
    E(rq.group("umbrella-g", 10800, 6670, 250, 180, [rq.img("umbrella", 0, 0, local=True)] + folders,
               rotate=spring(325.56, -20, -4), opacity=keys((325.56, 0), (325.76, 1)), style={"transformOrigin": "91% 11%"}))

    xr = Station("c5-xray", "C5 安检口", 8960, 6190, 10560, 6910)
    E = xr.add
    E(xr.path("ground", [(hand_d([(8960, 6902), (10560, 6898)], 51, .8, 40), INK, 3, None, {"opacity": 0.35})]))
    E(xr.path("plate-post", [(hand_d([(10270, 6400), (10270, 6730)], 52, .6), INK, 9)]))
    # 命令票（压在传送带后面）
    stops = {"ls": (10370, 3, 342.48), "npmtest": (10260, -2, 342.74), "gitstatus": (10150, 2, 343.06), "gitcommit": (10040, -3, 343.56)}
    for k, (sx, rot, t) in stops.items():
        kw = {"rotate": rot, "opacity": keys((t, 0), (t + 0.12, 1))}
        if k != "gitcommit":
            td = {"ls": 347.56, "npmtest": 347.68, "gitstatus": 347.80}[k]
            kw["translateX"] = keys((t, 10560 - sx), (t + 0.5, 0, "cubic"))
            kw["translateY"] = keys((td, 0), (td + 0.5, 260, "cubic"))
            kw["opacity"] = keys((t, 0), (t + 0.12, 1), (td + 0.1, 1), (td + 0.5, 0))
            kw["show"] = win((t, td + 0.5))
        else:
            kw["translateX"] = keys((t, 10560 - sx), (t + 0.5, 0, "cubic"), (348.90, 0), (350.20, 9700 - sx, "cubic"))
            kw["show"] = win((t, 350.2))
        E(xr.img("cmd-" + k, sx, 6688, **kw))
    E(xr.img("bag-1", 10330, 6610, opacity=keys((356.90, 0), (357.05, 1), (367.08, 1), (367.48, 0, "cubic")),
             scale=spring(356.90, 0.8, 1),
             translateX=keys((357.22, 0), (357.40, -12, "cubic"), (358.40, -12), (360.00, 9700 - 10330, "cubic"), (361.00, 9700 - 10330),
                             (362.24, 9390 - 10330, "cubic"), (362.30, 9390 - 10330), (362.38, 9400 - 10330, "cubic"), (362.45, 9390 - 10330, "cubic")),
             show=win((356.90, 367.5))))
    E(xr.img("bag-2", 9700, 6610, translateX=keys((368.92, 0), (369.90, 8800 - 9700, "cubic")), show=win((367.60, 370.4))))
    E(xr.img("conveyor", 9100, 6730))
    E(xr.img("tunnel", 9600, 6520))
    # 监视器
    files = []
    for i, (nm, x) in enumerate((("auth", 42), ("env", 118), ("readme", 194))):
        t = 360.00 + 0.15 * i
        kw = {"wipe": wipe(t, 0.3)}
        if nm == "env":
            kw["opacity"] = keys((367.08, 1), (367.48, 0, "cubic"))
        files.append(xr.img(f"mon-file-{nm}", x, 50, local=True, **kw))
    files.append(xr.img("mon-env-bad", 112, 44, local=True, opacity=keys((360.60, 0), (360.80, 1), (367.08, 1), (367.48, 0, "cubic"))))
    ml = [xr.img(f"mon-list-{i}", 290, 26 + 29 * i, local=True, wipe=wipe(t, 0.4))
          for i, t in enumerate((350.32, 351.14, 352.26, 353.00, 354.98))]
    status = [xr.img("mon-ask", 28, 258, local=True, wipe=wipe(345.85, 0.6), opacity=keys((348.85, 1), (349.15, 0)), show=win((345.85, 349.2))),
              xr.img("mon-scan", 28, 258, local=True, show=win((358.40, 363.46))),
              xr.img("mon-blocked", 28, 258, local=True, wipe=wipe(363.46, 0.4), show=win((363.46, 368.00))),
              xr.img("mon-clean", 28, 258, local=True, wipe=wipe(368.00, 0.4), show=win((368.00, None)))]
    E(xr.group("monitor-g", 9500, 6200, 540, 330, [xr.img("monitor", 0, 0, local=True)] + files + ml + status, rotate=-1, z=2))
    E(xr.img("ruler", 9820, 6400, z=3, translateX=keys((375.52, 80), (375.92, 0, "cubic")), opacity=keys((375.52, 0), (375.92, 1, "cubic"))))
    # 铭牌
    rv = [xr.img("rivet", x - 8, y - 8, local=True, eid=f"rivet-{i + 1}", scale=spring(341.40 + 0.06 * i, 0, 1))
          for i, (x, y) in enumerate(((20, 20), (400, 20), (20, 170), (400, 170)))]
    pv = [xr.img("plate-v1", 122, 22, local=True, wipe=wipe(331.35, 0.6)),
          xr.img("plate-v2", 122, 59, local=True, wipe=wipe(333.98, 0.4)),
          xr.img("plate-v3a", 122, 97, local=True, wipe=wipe(338.30, 0.4)),
          xr.img("plate-v3", 58, 130, local=True, wipe=wipe(340.02, 1.38))]
    E(xr.group("plate-g", 10060, 6210, 420, 190, [xr.img("plate", 0, 0, local=True)] + pv + rv, rotate=1.2))
    E(code_tag(xr, "tag-script", 10380, 6330, 6, 371.28) | {"z": 3})
    # 闸杆
    E(xr.img("barrier-arm", 9017, 6548, z=4,
             rotate=keys((362.24, -72), (362.49, 0, "cubic"), (368.92, 0), (369.22, -72, "cubic"), (370.30, -72), (370.70, 0, "cubic"))
             | {"wave": {"fn": "sin", "freq": 30, "phase": 0, "amp": 2, "from": T(362.49), "to": T(362.79)}},
             style={"transformOrigin": origin("barrier-arm", 0, 20)}))
    E(xr.img("barrier-post", 9000, 6540, z=4))
    E(xr.img("stamp-blocked", 9060, 6300, z=6, opacity=keys((364.52, 0), (364.70, 1), (368.00, 1), (368.40, 0, "cubic")),
             scale=keys((364.52, 1.3), (364.70, 1, "cubic")), show=win((364.52, 368.45))))
    # 问号雾
    r = random.Random(61)
    pts = []
    for i in range(70):
        a = i * 0.55
        rr = 1 + 0.25 * math.sin(i * 1.7)
        pts.append((9230 + 150 * rr * math.cos(a) + r.uniform(-14, 14), 6325 + 80 * rr * math.sin(a) + r.uniform(-10, 10)))
    fog = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
    qd = "M9205 6300 C9205 6270 9255 6268 9255 6296 C9255 6316 9230 6318 9230 6340 M9230 6362 L9231 6366"
    E(xr.path("fog", [(fog, MUTED, 2.5, wipe(379.94, 0.7)), (qd, INK, 4, keys((380.55, 0), (380.84, 1)))], z=6))

    apply_enter([c4, rq, xr], enter or {})
    B1 = (12192, 6900)  # 小炸站位 b1：在窗口右沿和画面右沿之间
    # 斜走时镜头跟拍：和小炸同时起步，0.6 秒加速、匀速、0.6 秒减速（每 0.2 秒一个线性关键帧），小炸始终在画面里
    cam = [(280.30, 13600, 4733, 1.2), (283.40, 13600, 4733, 1.2)] + follow(283.40, 288.60, (13600, 4733), (11560, 6633)) + \
          [(328.80, 11560, 6633, 1.2), (333.40, 9760, 6633, 1.2, "cubic")]
    path = [(280.30, 14000, 5000), (283.40, 14000, 5000), (288.30, B1[0], B1[1], "linear"), (328.60, B1[0], B1[1]),
            (333.20, 10420, 6900, "linear"), (381.90, 10420, 6900)]
    acts = [(280.30, 283.40, "think", "left"), (283.40, 288.30, "walk", "left"), (288.30, 291.10, "present", "left"),
            (291.10, 304.10, "talk", "left"), (304.10, 306.30, "point", "left"), (306.30, 311.20, "talk", "left"),
            (311.20, 313.00, "nod", "left"), (313.00, 317.50, "present", "left"), (317.50, 323.80, "point", "left"),
            (323.80, 328.60, "talk", "left"), (328.60, 333.20, "walk", "left"), (333.20, 336.10, "point", "left"),
            (336.10, 344.30, "talk", "left"), (344.30, 346.90, "think", "left"), (346.90, 348.80, "nod", "left"),
            (348.80, 356.50, "talk", "left"), (356.50, 358.00, "push", "left"), (358.00, 361.90, "talk", "left"),
            (361.90, 363.40, "surprise", "left"), (363.40, 366.40, "point", "left"), (366.40, 369.50, "talk", "left"),
            (369.50, 372.50, "present", "left"), (372.50, 376.60, "talk", "left"), (376.60, 378.80, "nod", "left"),
            (378.80, 381.90, "think", "left")]
    sfx = [("sfx/kenney/card-shove-1.wav", 288.68, -21), ("sfx/kenney/card-place-4.wav", 292.24, -16),
           ("sfx/kenney/ui-click-3.wav", 313.72, -22), ("sfx/kenney/soft-thud-1.wav", 325.55, -22),
           ("sfx/kenney/card-place-2.wav", 341.21, -16), ("sfx/kenney/drop-3.wav", 347.56, -22),
           ("sfx/kenney/card-place-3.wav", 361.90, -15), ("sfx/kenney/ui-click-4.wav", 368.91, -22)]
    return [c4, rq, xr], cam, path, acts, sfx
