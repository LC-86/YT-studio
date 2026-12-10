"""第 7 期 v4 两段样段的数据：sample-v4/a（第 3 章 + 片中订阅句）、sample-v4/b（第 5 章）。

    RAYCHUI_MEDIA_ROOT=… python3 -I scripts/build_v4_samples.py

照制作卡 /Volumes/MySSD/80-Runtime/plans/YT-studio/2026-12-10-ep07-design/card-sample.md 写：卡里的时间是「本期秒数」，
这里写进数据时减去样段偏移（A 147.80、B 280.30）。素材尺寸和本体在图里的位置读 make_v4_assets.py 写出的 v4/info.json。
"""

import json
import math
import os
import random
from pathlib import Path

MEDIA = Path(os.environ["RAYCHUI_MEDIA_ROOT"])
EP = Path(__file__).resolve().parents[1]
INFO = json.loads((MEDIA / "episodes/07-hooks/v4/info.json").read_text())
WORDS = json.loads((EP / "逐词时间表.json").read_text())["sentences"]
NARR = "episodes/07-hooks/narration/full.wav"
INK, CORAL, MUTED = "#26231F", "#D97757", "#6B645C"
SPR = {"damping": 12, "stiffness": 220, "mass": 0.45}
OFF = 0.0


def T(t):
    return round(t - OFF, 3)


def keys(*pts):
    """pts: (本期秒, 值) 或 (本期秒, 值, 'cubic')"""
    out = []
    for p in pts:
        k = {"t": T(p[0]), "v": p[1]}
        if len(p) > 2:
            k["ease"] = p[2]
        out.append(k)
    return {"keys": out}


def spring(t, a, b, **kw):
    return {"spring": {"start": T(t), **SPR, **kw}, "from": a, "to": b}


def fade_in(t, d=0.3):
    return keys((t, 0), (t + d, 1, "cubic"))


def wipe(t, d, ease=None):
    return keys((t, 0), (t + d, 1) + ((ease,) if ease else ()))


def win(*spans):
    return [{"from": T(a)} if b is None else {"from": T(a), "to": T(b)} for a, b in spans]


def r2(v):
    return round(v, 2)


class Station:
    def __init__(self, sid, title, x0, y0, x1, y1):
        self.d = {"id": sid, "title": title, "region": {"x": x0, "y": y0, "width": x1 - x0, "height": y1 - y0}, "elements": []}
        self.x0, self.y0, self.w, self.h = x0, y0, x1 - x0, y1 - y0

    def add(self, e):
        self.d["elements"].append(e)
        return e

    def img(self, name, X, Y, eid=None, local=False, **kw):
        """把素材本体的左上角放在 (X, Y)（画布坐标；local=True 时是父元素里的坐标）。"""
        a = INFO[name]
        ox, oy = (0, 0) if local else (self.x0, self.y0)
        e = {"type": "image", "id": eid or name, "src": a["src"], "x": r2(X - a["wx"] - ox), "y": r2(Y - a["wy"] - oy), "width": a["w"]}
        e.update(kw)
        return e

    def group(self, eid, X, Y, w, h, children, **kw):
        e = {"type": "group", "id": eid, "x": r2(X - self.x0), "y": r2(Y - self.y0), "width": w, "height": h, "children": children}
        e.update(kw)
        return e

    def path(self, eid, strokes, **kw):
        """strokes：[(d, stroke, width, draw 轨道或 None, 额外)]，d 用画布坐标。"""
        ps = []
        for s in strokes:
            d, col, w = s[0], s[1], s[2]
            p = {"d": d, "stroke": col, "strokeWidth": w, "linecap": "round", "linejoin": "round"}
            if len(s) > 3 and s[3] is not None:
                p["draw"] = s[3]
            if len(s) > 4:
                p.update(s[4])
            ps.append(p)
        e = {"type": "path", "id": eid, "x": 0, "y": 0, "width": self.w, "height": self.h,
             "viewBox": f"{self.x0} {self.y0} {self.w} {self.h}", "paths": ps}
        e.update(kw)
        return e


def local_path(eid, w, h, strokes, **kw):
    ps = []
    for s in strokes:
        p = {"d": s[0], "stroke": s[1], "strokeWidth": s[2], "linecap": "round", "linejoin": "round"}
        if len(s) > 3 and s[3] is not None:
            p["draw"] = s[3]
        if len(s) > 4:
            p.update(s[4])
        ps.append(p)
    e = {"type": "path", "id": eid, "x": 0, "y": 0, "width": w, "height": h, "viewBox": f"0 0 {w} {h}", "paths": ps}
    e.update(kw)
    return e


def hand_d(pts, seed=1, amp=1.2, step=24):
    """手画的折线：密一点、带一点抖。"""
    r = random.Random(seed)
    out = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / step))
        for i in range(n):
            t = i / n
            out.append((x0 + (x1 - x0) * t + r.uniform(-amp, amp), y0 + (y1 - y0) * t + r.uniform(-amp, amp)))
    out.append(pts[-1])
    return "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in out)


def bez_pts(p0, p1, p2, p3, n=20):
    out = []
    for i in range(n + 1):
        t = i / n
        a, b, c, d = (1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t * t, t ** 3
        out.append((a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0], a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]))
    return out


def origin(name, cx, cy):
    """本体坐标 (cx, cy) 在整张图里的百分比，给 transformOrigin。"""
    a = INFO[name]
    return f"{r2((a['wx'] + cx) / a['w'] * 100)}% {r2((a['wy'] + cy) / a['h'] * 100)}%"


def tape(x, y, w=90, rot=-18):
    return {"type": "image", "src": "@paper/tape/cream.png", "x": x, "y": y, "width": w, "rotate": rot, "opacity": 0.92}


def sign(st, name, X, Y, rot, pop_t, fly=None, jump=None):
    """新闻纸问号条：内层管拍上和念到时一跳，外层管飞走（平移、转正、落定一弹）。"""
    a = INFO[name]
    inner_kw = {"opacity": spring(pop_t, 0, 1), "scale": spring(pop_t, 0.7, 1)}
    if jump:
        inner_kw["translateY"] = keys((jump, 0), (jump + 0.12, -16, "cubic"), (jump + 0.3, 0, "cubic"))
    inner = {"type": "group", "id": name + "-in", "x": 0, "y": 0, "width": a["cw"], "height": a["ch"],
             "children": [st.img(name, 0, 0, local=True), tape(-30, -18)], **inner_kw}
    kw = {"rotate": rot}
    if fly:  # 揭下来抬一下，再拍回自己那台部件上的新位置（不排成一行）
        t0, fx, fy, frot = fly
        kw["translateX"] = keys((t0, 0), (t0 + 0.7, fx - X, "cubic"))
        kw["translateY"] = keys((t0, 0), (t0 + 0.35, min(0, fy - Y) - 46, "cubic"), (t0 + 0.7, fy - Y, "cubic"))
        kw["rotate"] = keys((t0, rot), (t0 + 0.35, rot + (6 if frot > rot else -6), "cubic"), (t0 + 0.7, frot, "cubic"))
        kw["scale"] = {"spring": {"start": T(t0 + 0.7), **SPR}, "from": 1.08, "to": 1}
        kw["z"] = 8
    return st.group(name + "-g", X, Y, a["cw"], a["ch"], [inner], **kw)


def code_tag(st, name, X, Y, rot, t):
    a = INFO[name]
    return st.img(name, X, Y - a["tag_top"], rotate=spring(t, -25, rot), opacity=fade_in(t, 0.2),
                  style={"transformOrigin": origin(name, a["hang"][0], a["hang"][1])})


def bp_opacity(t_ink, d_ink):
    return keys((148.84, 0), (149.44, 0.35, "cubic"), (149.6, 0.5, "cubic"), (149.95, 0.35, "cubic"),
                (t_ink, 0.35), (t_ink + d_ink, 0, "cubic"))


def words(s0, s1):
    out = []
    for s in WORDS[s0 - 1: s1]:
        out.append({"start": T(s["start"]), "end": T(s["end"]),
                    "lines": [[{"text": w["text"], "start": T(w["start"]), "end": T(w["end"])} for w in line] for line in s["lines"]]})
    return {"version": 1, "sentences": out}


def zig(path, actions):
    p = []
    for k in path:
        e = {"t": T(k[0]), "x": k[1], "y": k[2]}
        if len(k) > 3:
            e["ease"] = k[3]
        p.append(e)
    return {"height": 500, "path": p,
            "actions": [{"action": a, "facing": f, "start": T(s), "end": T(e)} for s, e, a, f in actions],
            "source": {"kind": "library"}}


def camera(ks):
    out = []
    for k in ks:
        e = {"t": T(k[0]), "x": k[1], "y": k[2], "scale": k[3]}
        if len(k) > 4:
            e["ease"] = k[4]
        out.append(e)
    return {"keys": out}


def db(x):
    return round(10 ** (x / 20), 3)


def canvas(stations):
    return {"version": 1,
            "canvas": {"width": 14400, "height": 8100, "color": "paper",
                       "paper": {"src": "reference/v11/assets/paper/lab-notes-canvas.png", "tile": {"width": 3192, "height": 1800}}},
            "stations": [s.d for s in stations]}


def write(dirname, layout, route, wordsd):
    out = EP / "sample-v4" / dirname
    out.mkdir(parents=True, exist_ok=True)
    for n, d in (("layout.json", layout), ("route.json", route), ("words.json", wordsd)):
        (out / n).write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n")
    print("写出", out)


# ======================================================================== 样段 A
def sample_a():
    global OFF
    OFF = 147.80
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

    route = {
        "version": 1, "duration": 62.0, "frame": {"width": 1920, "height": 1080},
        "camera": camera([(147.80, 9800, 2493, 1.2), (148.70, 9800, 2493, 1.2), (150.60, 10800, 2493, 1.2, "cubic"),
                          (179.60, 10800, 2493, 1.2), (181.70, 11440, 2493, 1.2, "cubic"), (192.80, 11440, 2493, 1.2),
                          (194.40, 11215, 2470, 1.08, "cubic")]),
        "zig": zig([(147.80, 10250, 2760), (148.60, 10250, 2760), (150.00, 10728, 2760, "linear"), (179.40, 10728, 2760),
                    (181.40, 11490, 2760, "linear"), (209.80, 11490, 2760)],
                   [(147.80, 148.60, "present", "left"), (148.60, 150.00, "walk", "right"), (150.00, 153.30, "present", "right"),
                    (153.30, 155.90, "point", "left"), (155.90, 160.30, "talk", "left"), (160.30, 162.10, "shrug", "left"),
                    (162.10, 163.80, "nod", "left"), (163.80, 166.90, "point", "right"), (166.90, 172.00, "talk", "right"),
                    (172.00, 174.10, "oops", "right"), (174.10, 177.60, "point", "right"), (177.60, 179.40, "nod", "right"),
                    (179.40, 181.40, "walk", "right"), (181.40, 184.30, "present", "right"), (184.30, 189.00, "talk", "right"),
                    (189.00, 192.70, "point", "right"), (192.70, 198.20, "present", "left"), (198.20, 199.30, "cheer", "right"),
                    (199.30, 203.90, "talk", "right"), (203.90, 206.30, "wave", "right"), (206.30, 209.80, "talk", "right")]),
        "audio": [{"src": NARR, "at": 0, "from": 147.80, "end": 62.0}],
        "sfx": [{"src": "sfx/kenney/card-place-3.wav", "at": T(154.49), "volume": db(-16)},
                {"src": "sfx/kenney/drop-3.wav", "at": T(176.50), "volume": db(-22)},
                {"src": "sfx/kenney/card-shove-1.wav", "at": T(180.78), "volume": db(-21)},
                {"src": "sfx/kenney/book-place-1.wav", "at": T(191.19), "volume": db(-16)},
                {"src": "sfx/kenney/card-place-2.wav", "at": T(201.01), "volume": db(-21)}],
    }
    write("a", canvas([ctx, c3]), route, words(49, 73))


# ======================================================================== 样段 B
def sample_b():
    global OFF
    OFF = 280.30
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

    B1 = (12192, 6900)  # 小炸站位 b1：在窗口右沿和画面右沿之间
    # 斜走时镜头跟拍：和小炸同时起步，0.6 秒加速、匀速、0.6 秒减速（每 0.2 秒一个线性关键帧），小炸始终在画面里
    K0, K1 = (13600, 4733), (11560, 6633)
    t0, t1, r = 283.40, 288.60, 0.6
    vmax = 1 / (t1 - t0 - r)

    def prog(t):
        x = t - t0
        if x < r:
            return 0.5 * vmax * x * x / r
        if x > (t1 - t0) - r:
            y = (t1 - t0) - x
            return 1 - 0.5 * vmax * y * y / r
        return 0.5 * vmax * r + vmax * (x - r)
    follow = []
    n = round((t1 - t0) / 0.2)
    for i in range(1, n):
        t = round(t0 + i * 0.2, 2)
        u = prog(t)
        follow.append((t, round(K0[0] + (K1[0] - K0[0]) * u), round(K0[1] + (K1[1] - K0[1]) * u), 1.2, "linear"))
    route = {
        "version": 1, "duration": 101.6, "frame": {"width": 1920, "height": 1080},
        "camera": camera([(280.30, 13600, 4733, 1.2), (283.40, 13600, 4733, 1.2)] + follow + [(288.60, 11560, 6633, 1.2, "linear"),
                          (328.80, 11560, 6633, 1.2), (333.40, 9760, 6633, 1.2, "cubic")]),
        "zig": zig([(280.30, 14000, 5000), (283.40, 14000, 5000), (288.30, B1[0], B1[1], "linear"), (328.60, B1[0], B1[1]),
                    (333.20, 10420, 6900, "linear"), (381.90, 10420, 6900)],
                   [(280.30, 283.40, "think", "left"), (283.40, 288.30, "walk", "left"), (288.30, 291.10, "present", "left"),
                    (291.10, 304.10, "talk", "left"), (304.10, 306.30, "point", "left"), (306.30, 311.20, "talk", "left"),
                    (311.20, 313.00, "nod", "left"), (313.00, 317.50, "present", "left"), (317.50, 323.80, "point", "left"),
                    (323.80, 328.60, "talk", "left"), (328.60, 333.20, "walk", "left"), (333.20, 336.10, "point", "left"),
                    (336.10, 344.30, "talk", "left"), (344.30, 346.90, "think", "left"), (346.90, 348.80, "nod", "left"),
                    (348.80, 356.50, "talk", "left"), (356.50, 358.00, "push", "left"), (358.00, 361.90, "talk", "left"),
                    (361.90, 363.40, "surprise", "left"), (363.40, 366.40, "point", "left"), (366.40, 369.50, "talk", "left"),
                    (369.50, 372.50, "present", "left"), (372.50, 376.60, "talk", "left"), (376.60, 378.80, "nod", "left"),
                    (378.80, 381.90, "think", "left")]),
        "audio": [{"src": NARR, "at": 0, "from": 280.30, "end": 101.6}],
        "sfx": [{"src": "sfx/kenney/card-shove-1.wav", "at": T(288.68), "volume": db(-21)},
                {"src": "sfx/kenney/card-place-4.wav", "at": T(292.24), "volume": db(-16)},
                {"src": "sfx/kenney/ui-click-3.wav", "at": T(313.72), "volume": db(-22)},
                {"src": "sfx/kenney/soft-thud-1.wav", "at": T(325.55), "volume": db(-22)},
                {"src": "sfx/kenney/card-place-2.wav", "at": T(341.21), "volume": db(-16)},
                {"src": "sfx/kenney/drop-3.wav", "at": T(347.56), "volume": db(-22)},
                {"src": "sfx/kenney/card-place-3.wav", "at": T(361.90), "volume": db(-15)},
                {"src": "sfx/kenney/ui-click-4.wav", "at": T(368.91), "volume": db(-22)}],
    }
    write("b", canvas([c4, rq, xr]), route, words(98, 130))


sample_a()
sample_b()
