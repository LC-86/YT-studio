"""第 7 期 v4 纸飞机回开场 + 结尾（604.60–642.85）：制作卡 card-full.md §12。
end(o_stations) 往开场终端组里加结尾三行、淡掉旧行；另返回纸飞机的 holds 和 source.items。"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from v4lib import *  # noqa: E402,F403
from v4lib import INFO  # noqa: E402

PLANE = {"anchor": "feet", "dx": -285.13, "dy": -173.0, "width": 538.22, "transformOrigin": "52.976% 83.026%"}  # parts make plane --zig-height 500


def find(els, eid):
    for e in els:
        if e.get("id") == eid:
            return e
        r = find(e.get("children", []), eid)
        if r:
            return r


def end(o_stations):
    ost = o_stations[0]
    term = find(ost.d["elements"], "o-term")
    for e in term["children"]:
        if e["id"] in ("o-l2", "o-l3", "o-l4", "o-l6", "o-ring"):
            e["opacity"] = fade_out(608.40, 0.3)
    for i, (t, d) in enumerate(((608.70, 0.4), (608.90, 0.35), (609.50, 0.4))):
        term["children"].append(ost.img(f"end/term-e{i + 1}", 40, 106 + 46 * i, local=True, eid=f"e-l{i + 1}", wipe=wipe(t, d)))
    w0, w1 = INFO["end/term-e1"]["word"]
    term["children"].append(local_path("e-ul", 880, 450, [(hand_d([(40 + w0, 106 + 38), (40 + w1, 106 + 37)], 71, .5, 12), CORAL, 4, wipe(611.88, 0.3))]))

    s = Station("end", "结尾：同一个终端 + 答案卡 + 食谱卡", 600, 3150, 2250, 3950)
    E = s.add
    E(s.img("end/glint", 1160, 3250, eid="e-glint", scale=keys((610.42, 0), (610.67, 1, "cubic"), (610.92, 0, "cubic")),
            rotate=keys((610.42, 0), (610.92, 45)), show=win((610.42, 610.95)), z=6))
    for i, (nm, X, Y, rot, t) in enumerate((("ans-when", 1640, 3225, -4, 613.36), ("ans-which", 1820, 3310, 3, 614.80), ("ans-what", 1700, 3400, -2, 616.04))):
        inner = s.img(f"end/{nm}", 0, 0, local=True, eid=f"e-{nm}-img", translateY=spring(t, -40, 0), rotate=spring(t, -12, rot), opacity=fade_in(t, 0.12))
        tx, ty = 720 + 6 * i - X, 3240 + 6 * i - Y
        E(s.group(f"e-{nm}", X, Y, 230, 90, [inner], z=4 + i, translateX=keys((616.52, 0), (616.97, tx, "cubic")),
                  translateY=keys((616.52, 0), (616.97, ty, "cubic")), scale=keys((616.52, 1), (616.97, 0.7, "cubic")), style={"transformOrigin": "0% 0%"}))
    rs = INFO["end/recipe-front"]
    front_show = win((0, 630.80))
    kids = [s.img("end/recipe-front", 0, 0, local=True, eid="e-recipe-img",
                  src={"steps": [{"t": 0, "v": rs["src"]}, {"t": T(630.80), "v": INFO["end/recipe-mid"]["src"]}, {"t": T(630.95), "v": INFO["end/recipe-back"]["src"]}]})]
    for i, (sx, t) in enumerate((("1  find a reminder you repeat", 617.66), ("2  say when + what", 621.38), ("3  check scope & stop", 624.68))):
        kids.append(txt(s, f"e-r{i + 1}", sx, 30, 52 + 56 * i, "hand", 28, local=True, wipe=wipe(t, 0.9), show=front_show))
    kids.append(imgs(s, "stamp-blocked", 325, 228, 0.45, "e-blocked", local=True, scale=keys((628.64, 1.3), (628.79, 1, "cubic")),
                     opacity=keys((628.64, 0), (628.79, 1)), show=front_show))
    for i, (sx, t) in enumerate((("run the tests", 633.66), ("keys before commit", 635.38), ("stop risky git", 636.98), ("AI-tone check", 638.64))):
        y = 85 + 55 * i
        kids.append(local_path(f"e-q{i + 1}-box", 470, 330, [(f"M40 {y} L62 {y} L62 {y + 22} L40 {y + 22} Z", INK, 3, wipe(t, 0.15))], show=win((630.95, None))))
        kids.append(txt(s, f"e-q{i + 1}", sx, 74, y - 12, "hand", 26, local=True, wipe=wipe(t + 0.1, 0.4), show=win((630.95, None))))
    inner = s.group("e-recipe-in", 0, 0, 470, 330, kids, scale=keys((630.80, 1), (630.88, 0.96, "cubic"), (631.0, 1, "cubic")))
    inner["x"], inner["y"] = 0, 0
    E(s.group("e-recipe", 1650, 3215, 470, 330, [inner], scale=spring(617.00, 0.9, 1), opacity=fade_in(617.00, 0.15), z=3))
    E(s.img("end/comment", 1980, 3480, eid="e-comment", z=8, **pop(639.90)))

    # 纸飞机：604.90 起飞，605.80 离地，沿贝塞尔飞回 (2000, 3900)，608.10 落地
    P = [(2440, 6900), (2300, 5800), (2050, 4500), (2000, 3900)]
    path = [(604.90, 2440, 6900), (605.80, 2440, 6900)]
    cam = []
    t = 605.80
    feet = {}

    def bez(u):
        a, b, c, d = (1 - u) ** 3, 3 * (1 - u) ** 2 * u, 3 * (1 - u) * u * u, u ** 3
        return (a * P[0][0] + b * P[1][0] + c * P[2][0] + d * P[3][0], a * P[0][1] + b * P[1][1] + c * P[2][1] + d * P[3][1])
    ts = [round(605.80 + 0.25 * i, 2) for i in range(1, 10)] + [608.10]
    for t in ts:
        x = min(1, (t - 605.80) / 2.30)
        u = x * x * (3 - 2 * x)
        fx, fy = bez(u)
        path.append((t, round(fx), round(fy), "linear"))
    path.append((609.30, 2000, 3900))

    def feet_at(t):
        if t <= 605.80:
            return P[0]
        if t >= 608.10:
            return P[3]
        x = (t - 605.80) / 2.30
        return bez(x * x * (3 - 2 * x))

    def zoom(t):
        if t <= 607.00:
            u = (t - 605.80) / 1.2
            return 1.2 + (0.9 - 1.2) * (1 - math.cos(math.pi * u)) / 2
        u = min(1, (t - 607.00) / 1.3)
        return 0.9 + (1.2 - 0.9) * (1 - math.cos(math.pi * u)) / 2
    cts = [round(605.80 + 0.1 * i, 2) for i in range(1, 26)]  # 卡写每 0.25 秒一个；0.25 秒在起飞那一下拐角过大（平滑度超线），加密到 0.1 秒
    for t in cts:
        fx, fy = feet_at(t)
        # 卡写偏移 −560→−600、落到 O-K0 (1400)；那样纸飞机尾巴（朝左时脚底右侧 +277）会被右边裁掉 40–80，
        # 改成 −500→−510，落地停 1490，等飞机淡完（611.00）再缓到 O-K0。
        ox = -500 + (-510 + 500) * min(1, (t - 605.80) / 2.5)
        cam.append((t, round(fx + ox), round(fy - 267), round(zoom(t), 4), "linear"))
    cam[-1] = (608.30, 1490, 3633, 1.2, "linear")
    cam += [(611.10, 1490, 3633, 1.2), (612.10, 1400, 3633, 1.2, "cubic"),
            (640.50, 1400, 3633, 1.2)]
    # 拉到全景：卡写 640.50→642.70 cubic 直接插镜头中心，中途取景左沿会越过小炸（最多约 1400），
    # 改成取景左沿、上沿匀着退到画布角、缩放按对数插（同样 cubic 节奏），首尾和卡一样，小炸一直在画里。
    L0, T0 = 1400 - 960 / 1.2, 3633 - 540 / 1.2
    for i in range(1, 132):  # 每帧一个关键帧：拉远很快，稀了会在关键帧处出拐角
        t = round(640.50 + i / 60, 4)
        u = (t - 640.50) / 2.2
        q = 4 * u ** 3 if u < 0.5 else 1 - (-2 * u + 2) ** 3 / 2
        sc = 1.2 * (0.1333 / 1.2) ** q
        cam.append((t, round(L0 * (1 - q) + 960 / sc), round(T0 * (1 - q) + 540 / sc), round(sc, 4), "linear"))
    cam[-1] = (642.70, 7200, 4050, 0.1333, "linear")
    path += [(640.45, 2000, 3900), (640.95, 2080, 3900, "linear")]
    rot = keys((605.80, 0), (606.40, -12, "cubic"), (607.40, -4, "cubic"), (607.90, 6, "cubic"), (608.10, 0, "cubic"))
    holds = [{"item": it, "start": T(604.90), "end": T(609.30), "onPage": True, "from": T(604.60), "fadeIn": 0.3, "until": T(610.40), "fade": 0.6,
              "rotate": rot} for it in ("plane-back", "plane-front")]
    items = {"plane-back": {"src": "episodes/07-hooks/v4/plane/back.png", **PLANE, "behind": True},
             "plane-front": {"src": "episodes/07-hooks/v4/plane/front.png", **PLANE}}
    L, R = "left", "right"
    acts = [(604.90, 606.10, "plane_takeoff", L), (606.10, 608.10, "plane_fly", L), (608.10, 609.30, "plane_land", L),
            (609.30, 610.30, "present", L), (610.30, 612.40, "point", L), (612.40, 616.40, "nod", L), (616.40, 620.80, "talk", L),
            (620.80, 624.40, "point", L), (624.40, 628.40, "talk", L), (628.40, 630.70, "nod", L), (630.70, 631.90, "flip", L),
            (631.90, 633.40, "talk", L), (633.40, 636.80, "point", L), (636.80, 639.30, "talk", L), (639.30, 640.45, "wave", L),
            (640.45, 640.95, "walk", R), (640.95, 642.85, "present", L)]
    sfx = [("reference/v11/assets/sfx/whoosh.wav", 606.10, -15), ("sfx/kenney/book-place-1.wav", 608.90, -16),
           ("sfx/kenney/ui-click-5.wav", 630.80, -22), ("sfx/made/zoom-air.wav", 640.50, -20)]
    return [s], cam, path, acts, sfx, holds, items
