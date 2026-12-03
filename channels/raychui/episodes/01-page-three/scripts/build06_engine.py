"""第 06 步布局与路线的生成工具（#11 首次排）。

期目录的 layout.json、route.json 是正式数据；本文件和 build06.py 只是第一次排时用的工具：
build06.py 写站点、停留点、占位块和动作，本文件把它们算成两份 JSON，并做一遍自查。
之后的修改（第 08 步换内容、整轨改动后重对）直接改 JSON，不必回到这里。

约定（画布像素，脚底为小炸位置）：
- 停留点 stop：小炸停住的位置、该处读图取景的缩放 s 和小炸在画面里的一侧（right＝小炸在左、内容在右）。
  取景：小炸脚底落在屏幕 (330 或 950, 620)，内容区是屏幕 x 520–1245（或 35–760）、y 35–515（字幕带以上）。
- 占位块按所在停留点内容区的比例写（0–1，左上到右下），换算成画布坐标。
- 走路：脚底按时间匀速走折线；经过已显现的内容时，路线从内容下方绕（dip/via），不从内容前面穿过。
- 镜头：停留时停在停留点的取景；走路时晚 0.3 秒起步、与小炸同时到；长距离走时中途拉远。
  回访同一停留点，取景完全相同（预演报告据此判断回访一致）。
"""

import csv
import json
import math
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
EP = os.path.dirname(HERE)

SCREEN_W, SCREEN_H = 1280, 720
FEET_V = 620  # 停留取景里脚底的屏幕高度
ZIG_H = 500
ZS = ZIG_H / 874  # 动作库精灵 644×874，脚点 (322, 849)
BODY_HALF_W = 0.3 * 644 * ZS  # 判断挡住内容用的身形：精灵框中间六成宽
SPRITE = (-322 * ZS, -849 * ZS, (644 - 322) * ZS, (874 - 849) * ZS)


def r3(v):
    return round(v + 1e-9, 3)


# ---------- 逐词时间 ----------
_words = list(csv.DictReader(open(os.path.join(EP, "逐词时间表.tsv"), encoding="utf-8"), delimiter="\t"))


def _norm(w):
    return re.sub(r"[“”\"'‘’(),.;:?!]+", "", w).lower()


def T(par, word, k=1, end=False):
    """段 par 里第 k 个 word 的起点（end=True 取止点）。"""
    hits = [w for w in _words if w["paragraph"] == par and _norm(w["word"]) == _norm(word)]
    if len(hits) < k:
        raise KeyError(f"{par} 里找不到第 {k} 个 {word!r}")
    return float(hits[k - 1]["end" if end else "start"])


def par_span(par):
    ws = [w for w in _words if w["paragraph"] == par]
    return float(ws[0]["start"]), float(ws[-1]["end"])


def speech_gaps(min_gap=0.5):
    out, spoken = [], 0.0
    for w in _words:
        s = float(w["start"])
        if s - spoken >= min_gap:
            out.append((spoken, s))
        spoken = max(spoken, float(w["end"]))
    return out


# ---------- 场景 ----------
class Scene:
    def __init__(self, duration):
        self.duration = duration
        self.titles = {}
        self.stops = {}
        self.blocks = []
        self.items = []
        self.walks = []
        self.pushes = []
        self.cam_tail = []
        self.start = None
        self.region_pad = 70

    def station(self, sid, title):
        self.titles[sid] = title

    def stop(self, name, station, x, y, s, side):
        u = {"right": 330, "left": 950}[side]
        self.stops[name] = {"name": name, "station": station, "x": x, "y": y, "s": s, "side": side, "u": u}

    def base(self, name):
        st = self.stops[name]
        s = st["s"]
        return {"x": r3(st["x"] + (640 - st["u"]) / s), "y": r3(st["y"] - (FEET_V - 360) / s), "scale": s}

    def area(self, name):
        st = self.stops[name]
        s, x, y = st["s"], st["x"], st["y"]
        if st["side"] == "right":
            x0, x1 = x + 190 / s, x + 915 / s
        else:
            x0, x1 = x - 915 / s, x - 190 / s
        return x0, y - 585 / s, x1, y - 105 / s

    def block(self, bid, stop, frac, label, note, at=None, until=None, color=None, z=None, wipe=False):
        ax0, ay0, ax1, ay1 = self.area(stop)
        w, h = ax1 - ax0, ay1 - ay0
        x0, y0 = ax0 + frac[0] * w, ay0 + frac[1] * h
        x1, y1 = ax0 + frac[2] * w, ay0 + frac[3] * h
        el = {"type": "placeholder", "id": bid, "label": label, "note": note,
              "x": round(x0), "y": round(y0), "width": round(x1 - x0), "height": round(y1 - y0)}
        if color:
            el["color"] = color
        if z is not None:
            el["z"] = z
        win = {}
        if at is not None:
            win["from"] = r3(at)
        if until is not None:
            win["to"] = r3(until)
        if win:
            el["show"] = [win]
        if at is not None:
            if wipe:
                el["wipe"] = {"keys": [{"t": r3(at), "v": 0}, {"t": r3(at + 0.7), "v": 1}]}
            else:
                el["opacity"] = {"keys": [{"t": r3(at), "v": 0}, {"t": r3(at + 0.4), "v": 1, "ease": "cubic"}]}
        b = {"station": self.stops[stop]["station"], "stop": stop, "el": el,
             "abs": (round(x0), round(y0), round(x1), round(y1)), "at": at or 0.0, "until": until}
        self.blocks.append(b)
        return b

    def act(self, action, start, end, facing, pen=False):
        self.items.append({"action": action, "facing": facing, "start": r3(start), "end": r3(end), "pen": pen})

    def face(self, stop):
        return "right" if self.stops[stop]["side"] == "right" else "left"

    def do(self, stop, action, t, dur=1.3, pen=False, lead=0.35):
        """在停留点做一个朝向内容的动作，动作略早于显现时刻开始。"""
        self.act(action, t - lead, t - lead + dur, self.face(stop), pen)

    def walk(self, a, b, t0, t1, via=None, dip=None, pull=None):
        A, B = self.stops[a], self.stops[b]
        facing = "right" if B["x"] > A["x"] else "left"
        self.walks.append({"a": a, "b": b, "t0": r3(t0), "t1": r3(t1), "via": via, "dip": dip, "pull": pull})
        self.items.append({"action": "walk", "facing": facing, "start": r3(t0), "end": r3(t1), "pen": False})

    def push(self, t, stop, frac, s, dur=0.9):
        ax0, ay0, ax1, ay1 = self.area(stop)
        w, h = ax1 - ax0, ay1 - ay0
        rect = (ax0 + frac[0] * w, ay0 + frac[1] * h, ax0 + frac[2] * w, ay0 + frac[3] * h)
        self.pushes.append({"t": r3(t), "stop": stop, "rect": rect, "s": s, "dur": dur})


# ---------- 几何 ----------
def visible(cam, fx, fy):
    w, h = SCREEN_W / cam["scale"], SCREEN_H / cam["scale"]
    vx0, vy0 = cam["x"] - w / 2, cam["y"] - h / 2
    bx0, by0, bx1, by1 = fx + SPRITE[0], fy + SPRITE[1], fx + SPRITE[2], fy + SPRITE[3]
    ox = max(0, min(bx1, vx0 + w) - max(bx0, vx0))
    oy = max(0, min(by1, vy0 + h) - max(by0, vy0))
    return ox * oy / ((bx1 - bx0) * (by1 - by0))


def body_overlap(fx, fy, rect):
    x0, y0, x1, y1 = rect
    ox = max(0, min(fx + BODY_HALF_W, x1) - max(fx - BODY_HALF_W, x0))
    oy = max(0, min(fy, y1) - max(fy - ZIG_H, y0))
    return ox * oy / (2 * BODY_HALF_W * ZIG_H)


def body_in(cam, fx, fy, margin=36):
    """小炸整个身子（含头发）在画面里，左右和头顶留 margin 屏幕像素，脚不低于平时的脚线（屏幕 620）。"""
    s = cam["scale"]
    w, h = SCREEN_W / s, SCREEN_H / s
    m = margin / s
    hx = 1.45 * BODY_HALF_W
    return (fx - hx >= cam["x"] - w / 2 + m and fx + hx <= cam["x"] + w / 2 - m
            and fy - ZIG_H >= cam["y"] - h / 2 + m and fy <= cam["y"] + h / 2 - (SCREEN_H - FEET_V) / s)


def push_frame(base, rect, s, fx, fy, blocks=()):
    """推近取景：框住 rect，小炸整个人留在画面里，画面上缘不切过半张卡片。"""
    w, h = SCREEN_W / s, SCREEN_H / s
    avail = h - 210 / s  # 字幕带以上可读的高度
    rh = rect[3] - rect[1]
    cx = (rect[0] + rect[2]) / 2
    cy = rect[3] + 210 / s - h / 2 - (avail - rh) / 2 if rh <= avail else rect[1] + h / 2 - 10 / s
    bw, bh = SCREEN_W / base["scale"], SCREEN_H / base["scale"]
    cx = min(max(cx, base["x"] - bw / 2 + w / 2), base["x"] + bw / 2 - w / 2)
    cy = min(max(cy, base["y"] - bh / 2 + h / 2), base["y"] + bh / 2 - h / 2)
    # 小炸整个人入画：纵向让脚不低于脚线、头顶留边；横向只挪到刚好装下身子
    cy = min(max(cy, fy + (SCREEN_H - FEET_V) / s - h / 2), fy - ZIG_H - 36 / s + h / 2)
    hx = 1.45 * BODY_HALF_W + 36 / s
    if fx - hx < cx - w / 2:
        cx = fx - hx + w / 2
    if fx + hx > cx + w / 2:
        cx = fx + hx - w / 2
    # 上缘切过某张卡片时：先试往下让开（卡片整张出画），不行再往上收进（卡片整张入画）
    for _ in range(4):
        top = cy - h / 2
        # 只管大半在画面里的卡片；横向本来就出画一半的不算
        cut = [b for b in blocks if b[1] < top - 4 and b[3] > top + 4
               and min(b[2], cx + w / 2) - max(b[0], cx - w / 2) >= 0.5 * (b[2] - b[0])]
        if not cut:
            break
        b = max(cut, key=lambda b: b[3])
        down = cy + (b[3] + 14 / s - top)
        up = cy - (top - (b[1] - 14 / s))
        ok = lambda c: (rect[3] <= c + h / 2 - 200 / s and body_in({"x": cx, "y": c, "scale": s}, fx, fy, margin=12)
                        and c - h / 2 >= base["y"] - bh / 2 and c + h / 2 <= base["y"] + bh / 2)
        if ok(down):
            cy = down
        elif ok(up):
            cy = up
        else:
            break
    # 推近只在原来的画面里收紧（检查工具第 2 条：不超出原画面才算推近，否则算平移）
    cx = min(max(cx, base["x"] - bw / 2 + w / 2), base["x"] + bw / 2 - w / 2)
    cy = min(max(cy, base["y"] - bh / 2 + h / 2), base["y"] + bh / 2 - h / 2)
    return {"x": r3(cx), "y": r3(cy), "scale": s}


def smooth(t):
    return t * t * (3 - 2 * t)


def walk_points(sc, w):
    """走路的折线：起点、via 点、终点。dip=y（或 (y, ramp)）时两端各走 ramp 后降到 y 再回升。"""
    A, B = sc.stops[w["a"]], sc.stops[w["b"]]
    pts = [(A["x"], A["y"])]
    if w["via"]:
        pts += [tuple(p) for p in w["via"]]
    elif w["dip"]:
        d = w["dip"] if isinstance(w["dip"], tuple) else (w["dip"],)
        y, ra, rb = (list(d) + [520, 520])[:3] if len(d) < 3 else d
        if len(d) == 2:
            ra = rb = d[1]
        sgn = 1 if B["x"] > A["x"] else -1
        pts += [(A["x"] + sgn * ra, y), (B["x"] - sgn * rb, y)]
    pts.append((B["x"], B["y"]))
    xs = [p[0] for p in pts]
    assert all((b - a) * (xs[-1] - xs[0]) > 0 for a, b in zip(xs, xs[1:])), f"走路折线横向要单调：{w['a']}→{w['b']} {pts}"
    return pts


def build(sc: Scene):
    items = sorted(sc.items, key=lambda d: d["start"])
    # 前一个动作还没做完、下一个就开始时，把前一个截短（走路不截，走路中途不许插动作）
    for a, b in zip(items, items[1:]):
        if a["end"] > b["start"] + 1e-6:
            if a["action"] == "walk":
                # 到站后再做：动作起点挪到到站时刻
                assert b["action"] != "walk" and b["end"] - a["end"] >= 0.4, f"走路中途插了动作：{a} / {b}"
                b["start"] = a["end"]
                continue
            if b["start"] - a["start"] < 0.3:
                assert b["end"] - a["start"] >= 0.7, f"动作挤在一起：{a} / {b}"
                b["start"] = a["start"] + 0.3
            a["end"] = b["start"]
    acts, holds = [], []
    t, facing = 0.0, "right"
    for it in items:
        if it["start"] - t > 0.25:
            acts.append({"action": "talk", "facing": facing, "start": r3(t), "end": it["start"]})
        elif acts and it["start"] > t:
            acts[-1]["end"] = it["start"]
        st = 0.0 if not acts else it["start"]
        acts.append({"action": it["action"], "facing": it["facing"], "start": st, "end": it["end"]})
        if it["pen"]:
            holds.append({"item": "pen", "start": st, "end": it["end"]})
        t, facing = it["end"], it["facing"]
    if sc.duration - t > 0.05:
        acts.append({"action": "idle", "facing": facing, "start": r3(t), "end": r3(sc.duration)})
    for a, b in zip(acts, acts[1:]):
        b["start"] = a["end"]
    acts = [a for a in acts if a["end"] - a["start"] > 1e-6]

    S = sc.stops
    path = [{"t": 0, "x": S[sc.start]["x"], "y": S[sc.start]["y"]}]
    for w in sorted(sc.walks, key=lambda d: d["t0"]):
        A = S[w["a"]]
        assert (path[-1]["x"], path[-1]["y"]) == (A["x"], A["y"]), f"走路起点不对：{w}"
        pts = walk_points(sc, w)
        total = abs(pts[-1][0] - pts[0][0])
        if w["t0"] > path[-1]["t"]:
            path.append({"t": w["t0"], "x": A["x"], "y": A["y"], "ease": "linear"})
        for p in pts[1:]:
            f = abs(p[0] - pts[0][0]) / total
            path.append({"t": r3(w["t0"] + f * (w["t1"] - w["t0"])), "x": round(p[0], 1), "y": round(p[1], 1), "ease": "linear"})
    if sc.duration > path[-1]["t"]:
        path.append({"t": r3(sc.duration), "x": path[-1]["x"], "y": path[-1]["y"], "ease": "linear"})

    events = [("walk", w["t0"], w) for w in sc.walks] + [("push", p["t"], p) for p in sc.pushes]
    events.sort(key=lambda e: e[1])
    cam = [{"t": 0, **sc.base(sc.start)}]
    cur = sc.start

    def add(k):
        k = {kk: (r3(v) if isinstance(v, float) else v) for kk, v in k.items()}
        assert k["t"] > cam[-1]["t"] + 1e-6, f"镜头关键帧倒序：{cam[-1]['t']} → {k['t']}"
        cam.append(k)

    for kind, t, e in events:
        last = {k: cam[-1][k] for k in ["x", "y", "scale"]}
        if kind == "push":
            st = S[e["stop"]]
            assert e["stop"] == cur, f"{t} 推近时小炸不在 {e['stop']}（在 {cur}）"
            te = e["t"] + e["dur"]
            near = [b["abs"] for b in sc.blocks if b["station"] == st["station"] and b["at"] <= te
                    and (b["until"] is None or b["until"] > te)]
            pf = push_frame(sc.base(cur), e["rect"], e["s"], st["x"], st["y"], near)
            if cam[-1]["t"] < e["t"] - 1e-6:
                add({"t": e["t"], **last})
            add({"t": e["t"] + e["dur"], **pf, "ease": "cubic"})
        else:
            A, B = S[e["a"]], S[e["b"]]
            assert e["a"] == cur, f"{t} 走路起点 {e['a']} 与当前停留点 {cur} 不符"
            # 镜头跟着小炸走：锚点沿走路折线缓起缓停（前半程略落后、后半程追上），
            # 锚点到镜头中心的偏移从起点取景平滑过渡到终点取景；长距离中途拉远
            tgt = sc.base(e["b"])
            pts = walk_points(sc, e)
            total = abs(pts[-1][0] - pts[0][0])

            def along(f):
                xq = pts[0][0] + (pts[-1][0] - pts[0][0]) * f
                for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
                    if min(xa, xb) - 1e-6 <= xq <= max(xa, xb) + 1e-6:
                        g = 0 if xb == xa else (xq - xa) / (xb - xa)
                        return xq, ya + (yb - ya) * g
                return pts[-1]

            off0 = (last["x"] - A["x"], last["y"] - A["y"])
            off1 = (tgt["x"] - B["x"], tgt["y"] - B["y"])
            c0, c1 = e["t0"] + 0.1, e["t1"]
            add({"t": c0, **last})
            dist = math.hypot(B["x"] - A["x"], B["y"] - A["y"])
            dip = e["pull"] if e["pull"] is not None else (0.0 if dist < 2000 else min(0.5, (dist - 1700) / 2600))
            n = max(2, int((c1 - c0) / 0.2))
            for i in range(1, n + 1):
                tau = i / n
                sm = smooth(tau)
                ax, _ = along(0.35 * tau + 0.65 * sm)
                tz = c0 + (c1 - c0) * tau - 0.15
                _, ay = along(min(1.0, max(0.0, (tz - e["t0"]) / (e["t1"] - e["t0"]))))
                ls = (1 - sm) * math.log(last["scale"]) + sm * math.log(tgt["scale"]) - dip * math.sin(math.pi * tau)
                # 小炸绕到内容下方时，镜头少往下跟 60 屏幕像素（脚落到屏幕约 680），免得下方站点进字幕带
                below = ay - max(A["y"], B["y"])
                if below > 0:
                    ay -= min(below, 60 / math.exp(ls))
                add({"t": c0 + (c1 - c0) * tau, "x": ax + off0[0] + (off1[0] - off0[0]) * sm,
                     "y": ay + off0[1] + (off1[1] - off0[1]) * sm, "scale": math.exp(ls), "ease": "linear"})
            cam[-1].update({"x": tgt["x"], "y": tgt["y"], "scale": tgt["scale"]})
            cur = e["b"]
    for k in sc.cam_tail:
        add(k)

    regions = {}
    for sid in sc.titles:
        xs, ys = [], []
        for st in S.values():
            if st["station"] == sid:
                xs += [st["x"] - 200, st["x"] + 200]
                ys += [st["y"] - 520, st["y"] + 30]
        for b in sc.blocks:
            if b["station"] == sid:
                xs += [b["abs"][0], b["abs"][2]]
                ys += [b["abs"][1], b["abs"][3]]
        p = sc.region_pad
        regions[sid] = (min(xs) - p, min(ys) - p, max(xs) + p, max(ys) + p)
    allx = [r[0] for r in regions.values()] + [r[2] for r in regions.values()]
    ally = [r[1] for r in regions.values()] + [r[3] for r in regions.values()]
    assert min(allx) >= 300 and min(ally) >= 300, f"画布左上要留边：{min(allx)}, {min(ally)}"
    cw = int(math.ceil((max(allx) + 300) / 100) * 100)
    ch = int(math.ceil((max(ally) + 300) / 100) * 100)

    layout = {
        "version": 1,
        "canvas": {"width": cw, "height": ch, "color": "paper",
                   "paper": {"src": "reference/v11/assets/paper/lab-notes-canvas.png"}},
        "decor": [],
        "stations": [],
    }
    for sid, title in sc.titles.items():
        x0, y0, x1, y1 = regions[sid]
        reg = {"x": round(x0), "y": round(y0), "width": round(x1 - x0), "height": round(y1 - y0)}
        els = []
        for b in sc.blocks:
            if b["station"] != sid:
                continue
            el = dict(b["el"])
            u = b["until"]
            if u is not None and u - 0.35 > (b["at"] or 0.0) + 0.5:
                # 收起时 0.35 秒淡出，不在一帧之内消失（检查工具第 1 条把大块内容的突然消失算成画面突变）
                f0 = u - 0.35
                keys = [k for k in el.get("opacity", {}).get("keys", []) if k["t"] < f0 - 1e-6]
                el["opacity"] = {"keys": keys + [{"t": r3(f0), "v": 1}, {"t": r3(u), "v": 0, "ease": "cubic"}]}
            el["x"] -= reg["x"]
            el["y"] -= reg["y"]
            els.append(el)
        layout["stations"].append({"id": sid, "title": title, "region": reg, "elements": els})
    route = {
        "version": 1,
        "duration": r3(sc.duration),
        "camera": {"keys": cam},
        "zig": {
            "height": ZIG_H,
            "path": path,
            "actions": acts,
            "holds": holds,
            "source": {"kind": "library", "items": {"pen": {"src": "reference/v11/assets/props/pen.png", "dx": -14, "dy": -18,
                                                             "width": 92, "rotate": -8, "transformOrigin": "14% 55%"}}},
        },
        "audio": [{"src": "episodes/01-page-three/narration/full-final-paced.wav"}],
    }
    return layout, route


def sample_path(path, t):
    for a, b in zip(path, path[1:]):
        if a["t"] <= t <= b["t"]:
            f = 0 if b["t"] == a["t"] else (t - a["t"]) / (b["t"] - a["t"])
            return a["x"] + (b["x"] - a["x"]) * f, a["y"] + (b["y"] - a["y"]) * f
    return path[-1]["x"], path[-1]["y"]


def sample_cam(cam, t):
    for a, b in zip(cam, cam[1:]):
        if a["t"] <= t <= b["t"]:
            f = 0 if b["t"] == a["t"] else (t - a["t"]) / (b["t"] - a["t"])
            if b.get("ease") == "cubic":
                f = 4 * f ** 3 if f < 0.5 else 1 - (-2 * f + 2) ** 3 / 2
            return {k: a[k] + (b[k] - a[k]) * f for k in ["x", "y", "scale"]}
    return {k: cam[-1][k] for k in ["x", "y", "scale"]}


def selfcheck(sc, layout, route):
    """自查：步速、停顿时小炸可见、显现时的动作和取景、走路是否挡住已显现的内容、区域与内容不重叠。"""
    probs, notes = [], []
    acts, path, cam = route["zig"]["actions"], route["zig"]["path"], route["camera"]["keys"]
    for w in sorted(sc.walks, key=lambda d: d["t0"]):
        A, B = sc.stops[w["a"]], sc.stops[w["b"]]
        v = abs(B["x"] - A["x"]) / (w["t1"] - w["t0"])
        # 动作库在约 200–420 之间都踩得实；斜着走时下限更高（p3c→d1 要 202 以上），这里取 205 留余量
        if not 205 <= v <= 410:
            probs.append(f"走 {w['a']}→{w['b']} {w['t0']:.1f}–{w['t1']:.1f} 横向 {v:.0f} px/s 超出 205–410")
        worst, when = 0.0, None
        t = w["t0"]
        while t <= w["t1"]:
            x, y = sample_path(path, t)
            for b in sc.blocks:
                if b["at"] <= t and (b["until"] is None or t < b["until"]):
                    o = body_overlap(x, y, b["abs"])
                    if o > worst:
                        worst, when = o, (t, b["el"]["id"])
            t += 0.1
        if worst > 0.12:
            notes.append(f"走 {w['a']}→{w['b']} {w['t0']:.1f}–{w['t1']:.1f}：{when[0]:.1f} 秒挡住 {when[1]}（身形的 {worst:.0%}）")
    for a, b in speech_gaps():
        for t in [a + 0.05, (a + b) / 2, b - 0.05]:
            x, y = sample_path(path, t)
            v = visible(sample_cam(cam, t), x, y)
            if v < 0.6:
                probs.append(f"停顿 {a:.2f}–{b:.2f}，{t:.2f} 秒小炸可见 {v:.0%}")
    for b in sc.blocks:
        at = b["at"]
        if not at:
            continue
        act = next((x for x in acts if x["start"] <= at < x["end"]), None)
        if act is None or act["action"] in ("idle", "talk", "think", "walk"):
            probs.append(f"{b['el']['id']} 在 {at:.2f} 显现时小炸在 {act['action'] if act else '无动作'}")
        c = sample_cam(cam, at + 0.9)
        w, h = SCREEN_W / c["scale"], SCREEN_H / c["scale"]
        x0, y0, x1, y1 = b["abs"]
        vis = max(0, min(x1, c["x"] + w / 2) - max(x0, c["x"] - w / 2)) * max(0, min(y1, c["y"] + h / 2 - 200 / c["scale"]) - max(y0, c["y"] - h / 2))
        if vis < 0.85 * (x1 - x0) * (y1 - y0):
            probs.append(f"{b['el']['id']} 在 {at:.2f} 显现后不完整在取景内（字幕带以上）：{vis / ((x1 - x0) * (y1 - y0)):.0%}")
        fx, fy = sample_path(path, at)
        if body_overlap(fx, fy, b["abs"]) > 0.05:
            probs.append(f"{b['el']['id']} 显现时被小炸挡住")
    # 字幕胶带下不能有站点内容（检查工具第 7 条，v11 全片为 0）。按最宽的三行胶带算，偏严。
    tape = (130, 572, 1150, 716)
    tape_area = (tape[2] - tape[0]) * (tape[3] - tape[1])
    end_voice = max(float(w["end"]) for w in _words)
    hits, t = [], 0.0
    while t <= end_voice:
        c = sample_cam(cam, t)
        sc_ = c["scale"]
        area, who = 0.0, None
        for b in sc.blocks:
            if b["at"] <= t and (b["until"] is None or t < b["until"]):
                x0, y0, x1, y1 = b["abs"]
                sx0, sx1 = (x0 - c["x"]) * sc_ + 640, (x1 - c["x"]) * sc_ + 640
                sy0, sy1 = (y0 - c["y"]) * sc_ + 360, (y1 - c["y"]) * sc_ + 360
                o = max(0, min(sx1, tape[2]) - max(sx0, tape[0])) * max(0, min(sy1, tape[3]) - max(sy0, tape[1]))
                if o > 0:
                    area += o
                    who = b["el"]["id"]
        if area > 0.005 * tape_area:
            hits.append((t, area / tape_area, who))
        t += 0.05
    runs = []
    for h in hits:
        if runs and h[0] - runs[-1][-1][0] <= 0.06:
            runs[-1].append(h)
        else:
            runs.append([h])
    for r in runs:
        if r[-1][0] - r[0][0] >= 0.1:
            worst = max(r, key=lambda h: h[1])
            probs.append(f"{r[0][0]:.2f}–{r[-1][0]:.2f} 字幕带下有站点内容：最多 {worst[1]:.1%}（{worst[2]}）")
    regs = {s["id"]: s["region"] for s in layout["stations"]}
    ids = list(regs)
    for i, a in enumerate(ids):
        for bb in ids[i + 1:]:
            ra, rb = regs[a], regs[bb]
            if ra["x"] < rb["x"] + rb["width"] and rb["x"] < ra["x"] + ra["width"] and ra["y"] < rb["y"] + rb["height"] and rb["y"] < ra["y"] + ra["height"]:
                probs.append(f"站点 {a} 与 {bb} 区域重叠")
    for i, a in enumerate(sc.blocks):
        for b in sc.blocks[i + 1:]:
            if a["el"].get("z") is not None or b["el"].get("z") is not None:
                continue
            ax0, ay0, ax1, ay1 = a["abs"]
            bx0, by0, bx1, by1 = b["abs"]
            if ax0 < bx1 - 2 and bx0 < ax1 - 2 and ay0 < by1 - 2 and by0 < ay1 - 2:
                ta = (a["at"], a["until"] or 1e9)
                tb = (b["at"], b["until"] or 1e9)
                if ta[0] < tb[1] and tb[0] < ta[1]:
                    probs.append(f"{a['el']['id']} 与 {b['el']['id']} 重叠")
    return probs, notes
