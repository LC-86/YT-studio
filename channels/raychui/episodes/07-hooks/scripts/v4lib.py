"""第 7 期 v4 公共函数：样段（build_v4_samples.py）和整片（build_v4_full.py）共用。

从 build_v4_samples.py 原样搬来；时间偏移改成 set_off(x) 设置，加了斜走跟拍 follow() 和入场轨道 apply_enter()。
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


def write(dirname, layout, route, wordsd, out=None):
    out = out or (EP / "sample-v4" / dirname)
    out.mkdir(parents=True, exist_ok=True)
    for n, d in (("layout.json", layout), ("route.json", route), ("words.json", wordsd)):
        (out / n).write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n")
    print("写出", out)


def set_off(x):
    global OFF
    OFF = x


def follow(t0, t1, K0, K1, s0=1.2, s1=1.2, r=0.6):
    """斜走镜头跟拍（样段 B 写法）：t0 起步，0.6 秒加速、匀速、0.6 秒减速，每 0.2 秒一个线性关键帧。
    返回 t0 之后的关键帧（含 t1 终点），起点关键帧由调用方写。"""
    vmax = 1 / (t1 - t0 - r)

    def prog(t):
        x = t - t0
        if x < r:
            return 0.5 * vmax * x * x / r
        if x > (t1 - t0) - r:
            y = (t1 - t0) - x
            return 1 - 0.5 * vmax * y * y / r
        return 0.5 * vmax * r + vmax * (x - r)
    out = []
    n = round((t1 - t0) / 0.2)
    for i in range(1, n):
        t = round(t0 + i * 0.2, 2)
        u = prog(t)
        s = s0 if s0 == s1 else round(s0 + (s1 - s0) * u, 4)
        out.append((t, round(K0[0] + (K1[0] - K0[0]) * u), round(K0[1] + (K1[1] - K0[1]) * u), s, "linear"))
    out.append((t1, K1[0], K1[1], s1, "linear"))
    return out


def apply_enter(stations, enter):
    """按元素 id 加入场轨道；值里的 "draw" 是按笔画的 draw 轨道列表（None 跳过）。"""
    if not enter:
        return

    def walk(els):
        for e in els:
            if e.get("id") in enter:
                for k, v in enter[e["id"]].items():
                    if k == "draw":
                        for p, dv in zip(e["paths"], v):
                            if dv is not None:
                                p["draw"] = dv
                    else:
                        e[k] = v
            walk(e.get("children", []))
    for s in stations:
        walk(s.d["elements"])


def sfx_list(items):
    return [{"src": s, "at": T(t), "volume": db(v)} for s, t, v in items]


# ======================================================================== 整片新章节用的小工具
NAVY = "#2F4B7C"
LIGHTTXT = "#EDE6D6"


def txt(st, eid, s, X, Y, fam="hand", size=26, color="ink", local=False, **kw):
    """文字元素（底座字体 hand = Kalam 700、marker = Permanent Marker），(X, Y) 是字框左上角。"""
    ox, oy = (0, 0) if local else (st.x0, st.y0)
    e = {"type": "text", "id": eid, "text": s, "font": {"family": fam, "size": size, "color": color},
         "x": r2(X - ox), "y": r2(Y - oy), "style": {"whiteSpace": "nowrap"}}
    e.update(kw)
    return e


def imgs(st, key, X, Y, sc, eid, local=False, **kw):
    """按比例 sc 缩放的图：(X, Y) 是缩放后本体的左上角。"""
    a = INFO[key]
    ox, oy = (0, 0) if local else (st.x0, st.y0)
    e = {"type": "image", "id": eid, "src": a["src"], "x": r2(X - a["wx"] * sc - ox), "y": r2(Y - a["wy"] * sc - oy), "width": r2(a["w"] * sc)}
    e.update(kw)
    return e


def wave(amp, hz, t0, dur, base=0, track=None):
    """在 t0 起 dur 秒里叠一个摆动；hz 是每秒来回次数（卡里的 freq），最后 0.2 秒收住。"""
    tr = track if track is not None else {"value": base}
    tr["wave"] = {"fn": "sin", "freq": round(hz * 2 * math.pi, 3), "phase": 0, "from": T(t0), "to": T(t0 + dur),
                  "amp": keys((t0, amp), (t0 + max(0.01, dur - 0.2), amp), (t0 + dur, 0))}
    return tr


def pop(t, s0=0.6, d=0.15):
    return {"scale": spring(t, s0, 1), "opacity": fade_in(t, d)}


def fade_out(t, d=0.3, v0=1):
    return keys((t, v0), (t + d, 0, "cubic"))


def hang_img(st, key, X, Y, eid, t, r0, r1=0, local=False, extra=None, **kw):
    """挂着的牛皮签：绕挂点从 r0 荡到 r1。"""
    a = INFO[key]
    rot = spring(t, r0, r1)
    if extra:
        rot = wave(*extra, track=rot)
    return st.img(key, X, Y, eid=eid, local=local, rotate=rot, opacity=fade_in(t, 0.12),
                  style={"transformOrigin": origin(key, a["hang"][0], a["hang"][1])}, **kw)


def ctag(st, key, X, Y, rot, t, eid):
    a = INFO[key]
    return st.img(key, X, Y - a["tag_top"], eid=eid, rotate=spring(t, -25, rot), opacity=fade_in(t, 0.2),
                  style={"transformOrigin": origin(key, a["hang"][0], a["hang"][1])})


def ground(st, x0, x1, y, seed):
    return st.path("ground", [(hand_d([(x0, y + 2), (x1, y - 2)], seed, .8, 40), INK, 3, None, {"opacity": 0.35})])


def ell(cx, cy, rx, ry, seed=1, a0=-100, a1=275, n=40):
    r = random.Random(seed)
    pts = [(cx + rx * (1 + r.uniform(-.03, .03)) * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
            cy + ry * (1 + r.uniform(-.03, .03)) * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
    return "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts)


def arrow_d(x0, y0, x1, y1, head=16, bend=0):
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    nx, ny = -(y1 - y0), x1 - x0
    L = math.hypot(nx, ny) or 1
    cx, cy = mx + nx / L * bend, my + ny / L * bend
    a = math.atan2(y1 - cy, x1 - cx)
    hx1, hy1 = x1 - head * math.cos(a - .45), y1 - head * math.sin(a - .45)
    hx2, hy2 = x1 - head * math.cos(a + .45), y1 - head * math.sin(a + .45)
    return f"M{x0:.1f} {y0:.1f} Q{cx:.1f} {cy:.1f} {x1:.1f} {y1:.1f} M{hx1:.1f} {hy1:.1f} L{x1:.1f} {y1:.1f} L{hx2:.1f} {hy2:.1f}"


def check_d(x, y, s=1.0):
    return f"M{x:.1f} {y:.1f} L{x + 10 * s:.1f} {y + 12 * s:.1f} L{x + 30 * s:.1f} {y - 16 * s:.1f}"


def cross_d(x, y, s=20):
    return f"M{x - s} {y - s} L{x + s} {y + s} M{x + s} {y - s} L{x - s} {y + s}"


def dashes(x0, y0, x1, y1, on=12, off=9):
    L = math.hypot(x1 - x0, y1 - y0)
    out, d = [], 0
    while d < L:
        e = min(L, d + on)
        out.append(f"M{x0 + (x1 - x0) * d / L:.1f} {y0 + (y1 - y0) * d / L:.1f} L{x0 + (x1 - x0) * e / L:.1f} {y0 + (y1 - y0) * e / L:.1f}")
        d = e + off
    return " ".join(out)


def tapei(x, y, w=90, rot=-18, eid=None):
    t = tape(x, y, w, rot)
    if eid:
        t["id"] = eid
    return t
