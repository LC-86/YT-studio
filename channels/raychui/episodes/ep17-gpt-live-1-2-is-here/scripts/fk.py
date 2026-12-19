"""第 17 期全片搭建工具（沿用第 16 期 film_kit 的写法）：口播词锚点、带轨道的元素、站点、小炸走位、镜头、红笔。

素材由 make_assets.py 先渲染好并写 index.json；这里只读索引，不再截图。
元素的动作全部写成“从几秒起、用多久、到哪里”，由 E 累积成关键帧；cubic 是底座自带的两头缓。
"""
from __future__ import annotations

import json
import math
import os
import re
import subprocess
import sys
from pathlib import Path

EP = Path(__file__).resolve().parents[1]
CH = EP.parents[1]
SLUG = EP.name
sys.dont_write_bytecode = True
os.environ.setdefault("RAYCHUI_MEDIA_ROOT", "/Volumes/MySSD/10-Projects/apps/YT-studio/YT-studio/samples/raychui/channel-media")
sys.path[:0] = [str(CH / "parts")]
from paperkit.scene import ell, hand_d, zig as zig_json  # noqa: E402

PRE = f"episodes/{SLUG}/assets/"
ROOT = EP / "data/assets"
STAGE = Path(os.environ.get("STAGE", "/Volumes/MySSD/10-Projects/apps/YT-studio/worktrees/pearlfish/channels/raychui/stage"))
TMP = Path(os.environ.get("RAYCHUI_TMP", "/Volumes/MySSD/80-Runtime/tmp")) / "ep17" / "film"
A = json.loads((ROOT / PRE / "index.json").read_text())

REDPEN, GREENPEN, WARM, BLUE = "#C93A2E", "#2f9a55", "#29241F", "#2C5D8F"
F = 705                                     # 地面（站内 y）：小炸鞋底
OX, OY = 900, 900                          # 世界原点在画布里的位置


def K(*p, ease="linear"):
    """关键帧轨道；每项 (t, v[, ease])。"""
    return dict(keys=[dict(t=round(k[0], 4), v=round(k[1], 3), ease=(k[2] if len(k) > 2 else ease)) for k in p])


def steps(*p):
    return dict(steps=[dict(t=round(t, 3), v=v) for t, v in p])


# ---------------------------------------------------------------- 口播锚点
def norm(s):
    return re.sub(r"^[^\w$]+|[^\w%)]+$", "", s.replace("’", "'")).lower()


CAP = json.loads((EP / "data/captions.json").read_text())


def _spans():
    words = [w for s in CAP["sentences"] for l in s["lines"] for w in l]
    paras = re.findall(r"## (P\d+)[^\n]*\n.*?```text\n(.*?)\n```", (EP / "script.en.md").read_text(), re.S)
    i, out = 0, {}
    for p, body in paras:
        n = len(body.split())
        out[p] = words[i:i + n]
        i += n
    assert i == len(words), (i, len(words))
    return out


SP = _spans()
WORDS_END = SP[max(SP)][-1]["end"]


def w(p, word, n=1, dt=-.1):
    """第 p 段里第 n 次念到 word 的时刻，默认提前 0.1 秒。p 可写 1 或 'P01'。"""
    p = p if isinstance(p, str) else f"P{p:02d}"
    hit = [x for x in SP[p] if norm(x["text"]) == norm(word)]
    assert len(hit) >= n, (p, word, n, [x["text"] for x in SP[p]])
    return round(hit[n - 1]["start"] + dt, 3)


def we(p, word, n=1):
    p = p if isinstance(p, str) else f"P{p:02d}"
    hit = [x for x in SP[p] if norm(x["text"]) == norm(word)]
    assert len(hit) >= n, (p, word, n)
    return round(hit[n - 1]["end"], 3)


def p0(p):
    return SP[p if isinstance(p, str) else f"P{p:02d}"][0]["start"]


def p1(p):
    return SP[p if isinstance(p, str) else f"P{p:02d}"][-1]["end"]


# ---------------------------------------------------------------- 元素
N = [0]


def _id(n):
    N[0] += 1
    return f"{n}~{N[0]}"


class E:
    BASE = dict(x=0.0, y=0.0, rotate=0.0, scale=1.0, opacity=1.0)

    def __init__(self, d, t=None, how=None, d_=.4, rot=0.0, op=1.0, sc=1.0):
        self.d = d
        self.now = dict(x=d.get("x", 0), y=d.get("y", 0), rotate=rot, scale=sc, opacity=op)
        self.tr = {k: [(0.0 if t is None else t, v, "linear")] for k, v in self.now.items()}
        self.kids = []
        self.t = t
        if t is not None:
            d["show"] = [{"from": round(t, 3)}]
            self._enter(t, how, d_, rot, op, sc)

    def _enter(self, t, how, d, rot, op, sc):
        g = self.d
        if how in ("slide", None):
            g["translateY"] = K((t, -70), (t + d * .6, 7), (t + d, 0))
            self.tr["rotate"] = [(t, rot - 5, "linear"), (t + d, rot, "linear")]
        elif how == "stamp":
            self.tr["scale"] = [(t, 1.45 * sc, "linear"), (t + d * .45, .95 * sc, "linear"), (t + d, sc, "linear")]
        elif how == "pop":
            self.tr["scale"] = [(t, .35 * sc, "linear"), (t + d * .6, 1.07 * sc, "linear"), (t + d, sc, "linear")]
        elif how == "wipe":
            g["wipe"] = K((t, .02), (t + d, 1))
        elif how in ("left", "right", "up", "down"):
            ax, v = dict(left=("translateX", -260), right=("translateX", 260), up=("translateY", 220), down=("translateY", -260))[how]
            g[ax] = K((t, v), (t + d, 0, "cubic"))
        if how not in ("wipe", "cut"):
            self.tr["opacity"] = [(t, 0 if how != "stamp" else .2, "linear"), (t + .1, op, "linear")]

    def key(self, f, t, v, ease="linear"):
        ks = self.tr[f]
        if t <= ks[-1][0]:
            t = ks[-1][0] + .001
        ks.append((t, v, ease))
        self.now[f] = v

    def to(self, t, d=.5, x=None, y=None, rot=None, sc=None, op=None, dx=None, dy=None, arc=0.0, ease="cubic"):
        """t 起用 d 秒走到新的位置 / 角度 / 大小 / 不透明度；arc 是途中抬起的高度。"""
        if dx is not None:
            x = self.now["x"] + dx
        if dy is not None:
            y = self.now["y"] + dy
        if arc and y is None:
            y = self.now["y"]
        for f, v in (("x", x), ("y", y), ("rotate", rot), ("scale", sc), ("opacity", op)):
            if v is None:
                continue
            a = self.now[f]
            if self.tr[f][-1][0] < t:
                self.tr[f].append((t, a, "linear"))
            if f in ("x", "y") and arc:
                for i in range(1, 11):
                    u = i / 10
                    k = u * u * (3 - 2 * u)
                    self.key(f, t + d * u, a + (v - a) * k - (4 * arc * u * (1 - u) if f == "y" else 0))
            else:
                self.key(f, t + d, v, ease)
        return self

    def follow(self, f, pts):
        if self.tr[f][-1][0] < pts[0][0]:
            self.tr[f].append((pts[0][0], self.now[f], "linear"))
        for t, v in pts:
            self.key(f, t, v)
        return self

    def wob(self, t0, t1, amp=3.0, per=.5, f="rotate"):
        """轻轻晃（纸被风吹 / 东西没拧紧）。"""
        base = self.now[f]
        n = max(2, int((t1 - t0) / per * 2))
        pts = [(t0 + (t1 - t0) * i / n, base + (amp if i % 2 else -amp) * (1 if i < n else 0)) for i in range(1, n + 1)]
        pts[-1] = (t1, base)
        return self.follow(f, pts)

    def dim(self, t, v=.35, d=.5):
        return self.to(t, d, op=v, ease="linear")

    def gone(self, t):
        self.d["show"] = [dict(self.d.get("show", [{}])[0], to=round(t, 3))]
        return self

    def away(self, t, dx=0, dy=-620, rot=None, d=.55):
        self.to(t, d, dx=dx, dy=dy, rot=self.now["rotate"] + (8 if rot is None else rot))
        self.to(t + d * .45, d * .5, op=0, ease="linear")
        return self.gone(t + d + .02)

    def fade(self, t, d=.35):
        self.to(t, d, op=0, ease="linear")
        return self.gone(t + d + .02)

    def done(self):
        g = self.d
        for f, ks in self.tr.items():
            vals = {round(v, 3) for _, v, _ in ks}
            if len(vals) == 1:
                v = ks[-1][1]
                if f in ("x", "y") or abs(v - self.BASE[f]) > 1e-6:
                    g[f] = round(v, 3)
            else:
                g[f] = K(*[(t, v, e) for t, v, e in ks])
        if self.kids:
            g["children"] = [k.done() for k in self.kids]
        return g


def el(name, x, y, t=None, how="slide", d=.4, rot=0.0, op=1.0, sc=1.0, clock=None, fps=30, src=None, **kw):
    a = A[name]
    s = src or (a["src"] if clock is not None else a["src"].replace("%03d", "000"))
    g = dict(type="image", id=_id(name), src=s, x=x, y=y, width=a["w"], height=a["h"])
    if clock is not None:
        g.update(type="frames", fps=fps, count=a["frames"], clock=dict(start=round(clock, 3), end=round(clock + a["frames"] / fps + .02, 3)))
    g.update(kw)
    return E(g, t, how, d, rot, op, sc)


def grp(name, x, y, w_, h, kids, t=None, how="slide", d=.4, rot=0.0, op=1.0, clip=False, sc=1.0, **kw):
    g = dict(type="group", id=_id(name), x=x, y=y, width=w_, height=h, position="absolute")
    if clip:
        g["style"] = dict(overflow="hidden")
    g.update(kw)
    e = E(g, t, how, d, rot, op, sc)
    e.kids = kids
    return e


def pen_el(d, t, dur=.3, color=REDPEN, sw=7.0):
    n = list(map(float, re.findall(r"-?\d+(?:\.\d+)?", d)))
    x, y = min(n[0::2]) - 12, min(n[1::2]) - 12
    w_, h = max(n[0::2]) - x + 12, max(n[1::2]) - y + 12
    g = dict(type="path", id=_id("pen"), x=round(x, 1), y=round(y, 1), width=round(w_, 1), height=round(h, 1), viewBox=f"{x:.1f} {y:.1f} {w_:.1f} {h:.1f}",
             paths=[dict(d=d, stroke=color, strokeWidth=sw, linecap="round", linejoin="round", draw=K((t, 0), (t + dur, 1)))], show=[{"from": round(t, 3)}])
    e = E(g, None)
    e.tr["opacity"] = [(t, 0, "linear"), (t + .03, 1, "linear")]
    e.now["opacity"] = 1
    return e


# ---------------------------------------------------------------- 站点
ST = {}
SFX = []


class Station:
    def __init__(self, id_, x, y, w_, h=900):
        self.id, self.x, self.y, self.w, self.h, self.els = id_, x, y, w_, h, []
        ST[id_] = self

    def add(self, e):
        self.els.append(e)
        return e

    def put(self, *a, **k):
        return self.add(el(*a, **k))

    def group(self, *a, **k):
        return self.add(grp(*a, **k))

    def pen(self, pts, t, dur=.3, color=REDPEN, sw=7.0, seed=3, amp=1.1, step=18):
        return self.add(pen_el(pts if isinstance(pts, str) else hand_d(pts, seed=seed, amp=amp, step=step), t, dur, color, sw))

    def ring(self, cx, cy, rx, ry, t, color=REDPEN, sw=7, seed=5, dur=.45):
        return self.add(pen_el(ell(cx, cy, rx, ry, seed=seed), t, dur, color, sw))

    def under(self, x0, x1, y, t, color=REDPEN, sw=7, seed=9, dur=.35):
        return self.pen([(x0, y), ((x0 + x1) / 2, y + 4), (x1, y - 2)], t, dur, color, sw, seed=seed, amp=1.4, step=22)

    def tick(self, x, y, t, k=1.0, color=GREENPEN):
        return self.pen([(x, y + 22 * k), (x + 16 * k, y + 40 * k), (x + 50 * k, y)], t, .2, color, 9 * min(k, 1.6) ** .5, seed=6)

    def cross(self, x, y, t, s=46, color=REDPEN, sw=10):
        return self.add(pen_el(hand_d([(x, y), (x + s, y + s)], seed=3, amp=.8, step=12) + " " + hand_d([(x + s, y - 1), (x + 1, y + s)], seed=4, amp=.8, step=12), t, .28, color, sw))

    def strike(self, x0, y0, x1, y1, t, sw=9, color=REDPEN):
        return self.pen([(x0, y0), ((x0 + x1) / 2, (y0 + y1) / 2 + 5), (x1, y1)], t, .25, color, sw, seed=15, amp=1.5, step=26)

    def arrow(self, pts, t, dur=.4, color=WARM, sw=7, head=26, seed=12):
        (xa, ya), (xb, yb) = pts[-2], pts[-1]
        a = math.atan2(yb - ya, xb - xa)
        h = " ".join(f"M{xb - head * math.cos(a + s):.1f} {yb - head * math.sin(a + s):.1f} L{xb:.1f} {yb:.1f}" for s in (.5, -.5))
        line = self.pen(hand_d(pts, seed=seed, amp=1.2, step=24), t, dur, color, sw)
        line.mate = self.add(pen_el(h, t + dur * .9, .14, color, sw))
        return line

    def loop(self, name, x, y, t0, t1, fps=30, **kw):
        n, out, t = A[name]["frames"], [], t0
        while t < t1 - .01:
            e = self.put(name, x, y, t, "cut", clock=t, fps=fps, **kw)
            e.gone(min(t1, t + n / fps))
            out.append(e)
            t = round(t + n / fps, 4)
        return out


def dim(t, v, *es, d=.5):
    for e in es:
        e.dim(t, v, d)
        if hasattr(e, "mate"):
            e.mate.dim(t, v, d)


def away(t, *es, gap=.05, **kw):
    for i, e in enumerate(es):
        e.away(t + i * gap, **kw)
        if hasattr(e, "mate"):
            e.mate.away(t + i * gap, **kw)


def fade(t, *es, d=.35):
    for e in es:
        e.fade(t, d)
        if hasattr(e, "mate"):
            e.mate.fade(t, d)


def sfx(t, name, v=1.0, pr=5):
    SFX.append((round(t, 3), name, v, pr))


# ---------------------------------------------------------------- 小炸
WALK = [0.0, 0.0]
# 纸飞机两层（第 2 期 parts make plane --zig-height 500 出的原件）：挂在脚底，远翼在小炸身后
PLANE = {"anchor": "feet", "dx": -285.13, "dy": -173.0, "width": 538.22, "transformOrigin": "52.976% 83.026%"}
PLANE_ITEMS = {"plane-back": dict(src=PRE + "plane_back.png", behind=True, **PLANE), "plane-front": dict(src=PRE + "plane_front.png", **PLANE)}


class Zig:
    def __init__(self, st, x, act="present", face="right"):
        self.path = [(0.0, st.x + x, st.y + F)]
        self.acts = [(0.0, act, face)]
        self.hold = []
        self.walks = []
        self.flights = []

    @property
    def x(self):
        return self.path[-1][1]

    def _stay(self, t):
        if t > self.path[-1][0] + 1e-6:
            self.path.append((round(t, 3), self.path[-1][1], self.path[-1][2], "linear"))

    def walk(self, t0, t1, st, x, after="present", face=None, jump=False):
        """走到 st 站的 x（站内坐标），走完换 after 动作。"""
        self._stay(t0)
        x0 = self.path[-1][1]
        X, Y = st.x + x, st.y + F
        if abs(Y - self.path[-1][2]) > 1:      # 换行：先走到行边，再落下去
            pass
        self.path.append((round(t1, 3), X, Y, "linear"))
        d = "right" if X >= x0 else "left"
        sp = abs(X - x0) / max(t1 - t0, .01)
        assert sp <= 300 or abs(Y - self.path[-2][2]) > 1, f"走太快会滑步：{sp:.0f} px/s @ {t0:.2f}"
        self.walks.append((t0, t1))
        self.acts.append((t0, "walk", d))
        WALK[:] = [t0, t1]
        self.acts.append((t1, after, face or d))
        return X

    def glide(self, t0, t1, st, x, face, act="push"):
        self._stay(t0)
        x0, y = self.path[-1][1], self.path[-1][2]
        X = st.x + x
        out = [(t0, 0.0)]
        for i in range(1, 13):
            u = i / 12
            k = u * u * (3 - 2 * u)
            t = round(t0 + (t1 - t0) * u, 4)
            self.path.append((t, x0 + (X - x0) * k, y, "linear"))
            out.append((t, (X - x0) * k))
        self.acts.append((t0, act, face))
        return out

    def fly(self, t0, st, x, land, after="present", face=None, lift=320, cam=None):
        """纸飞机（第 2 期同款）：t0 起飞（0.9 秒后离地），land 时刻落地（之后 1.2 秒收住），飞到 st 站的 x。
        cam=(s,) 或 (s, dx)：镜头沿飞行的地面线跟着走，落地时停在 st 站 x+dx、缩放 s。"""
        global ITEMS
        ITEMS = dict(globals().get("ITEMS", {}), **PLANE_ITEMS)
        self._stay(t0 + .9)
        x0, y0 = self.path[-1][1], self.path[-1][2]
        X, Y = st.x + x, st.y + F
        d = "right" if X >= x0 else "left"
        a, b = t0 + .9, land
        pts, rots = [], []
        for i in range(1, 25):
            u = i / 24
            k = u * u * (3 - 2 * u)
            pts.append((round(a + (b - a) * u, 4), x0 + (X - x0) * k, y0 + (Y - y0) * k - lift * 4 * u * (1 - u)))
        prev = (a, x0, y0)
        for t, px, py in pts:
            self.path.append((t, round(px, 1), round(py, 1), "linear"))
            ang = math.degrees(math.atan2(py - prev[2], abs(px - prev[1]) + 1e-6))
            rots.append(dict(t=t, v=round(max(-14, min(14, ang)) * (1 if d == "right" else -1), 2)))
            prev = (t, px, py)
        rots[-1]["v"] = 0
        rot = dict(keys=[dict(t=round(a, 3), v=0)] + rots)
        for it in ("plane-back", "plane-front"):
            self.hold.append(dict(item=it, start=round(t0, 3), end=round(land + 1.0, 3), onPage=True, **{"from": round(t0 - .6, 3)},
                                  fadeIn=.4, until=round(land + 1.8, 3), fade=.6, rotate=rot))
        self.flights.append((t0, land + 1.2))
        self.acts.append((round(t0, 3), "plane_takeoff", d))
        if land - (t0 + 1.2) > .3:
            self.acts.append((round(t0 + 1.2, 3), "plane_fly", d))
        self.acts.append((round(land, 3), "plane_land", d))
        self.acts.append((round(land + 1.2, 3), after, face or d))
        sfx(a, "whoosh", .14, 6)  # 往期 whoosh 0.10–0.18（原件 -16 LUFS）
        if cam:
            s1, dx = (cam + (0,))[:2]
            _, cx0, cy0, s0 = CAM[-1]
            ox0, oy0 = cx0 - x0, cy0 - y0
            ox1, oy1 = X + dx - X, st.y + cy(s1) - Y
            CAM.append((max(a - .2, CAM[-1][0] + .01), cx0, cy0, s0))
            for i in range(1, 25):
                u = i / 24
                k = u * u * (3 - 2 * u)
                gx, gy = x0 + (X - x0) * k, y0 + (Y - y0) * k
                CAM.append((a - .2 + (b + .3 - (a - .2)) * u, gx + ox0 + (ox1 - ox0) * k, gy + oy0 + (oy1 - oy0) * k, s0 * (s1 / s0) ** k))
        return X

    def act(self, t, name, face):
        self.acts.append((round(t, 3), name, face))

    def seq(self, *items):
        """连续几个动作：(t, 动作, 朝向)。"""
        for t, n, f in items:
            self.act(t, n, f)

    def build(self, dur):
        seen = {}
        for t, n, f in self.acts:
            if any(a + 1e-3 < t < b - 1e-3 for a, b in self.walks):
                continue                       # 走路途中的动作作废，免得把一段路打断
            if any(a + 1e-3 < t < b - 1e-3 for a, b in self.flights) and not n.startswith("plane_"):
                continue                       # 飞行途中只留飞机三段
            seen[round(t, 3)] = (n, f)
        ts = sorted(t for t in seen if t < dur - .05)
        acts = [(a, b, *seen[a]) for a, b in zip(ts, ts[1:] + [dur])]
        merged = []
        for a, b, n, f in acts:            # 太短的一段并到前一段
            if merged and b - a < .25:
                merged[-1] = (merged[-1][0], b, merged[-1][2], merged[-1][3])
            else:
                merged.append((a, b, n, f))
        self._stay(dur)
        return self.path, merged


def measure(path, acts, dur):
    """让动作库先取用一遍，拿到每 1/60 秒两只手的世界坐标。"""
    z = zig_json(path, acts)
    TMP.mkdir(parents=True, exist_ok=True)
    f = TMP / "hands-route.json"
    f.write_text(json.dumps(dict(duration=dur, zig=dict(z, holds=[]))))
    r = subprocess.run(["npx", "tsx", str(Path(__file__).with_name("hands.mts")), str(f)], cwd=STAGE, check=True, capture_output=True, text=True,
                       env=dict(os.environ, STAGE=str(STAGE)))
    return json.loads(r.stdout)


# ---------------------------------------------------------------- 镜头：x 是世界坐标；y 按缩放算，鞋底落在字幕上沿
CAM = []


def cy(s):
    return 697 - 321 / s


def cut(t, st, x, s, dy=0.0):
    CAM.append((t, st.x + x, st.y + cy(s) + dy, s))


def move(a, b, st, x, s, dy=0.0, n=30):
    """两头很缓地移到新取景。换行（y 差很大）时沿着小炸那段路走。"""
    _, x0, y0, s0 = CAM[-1]
    X, Y = st.x + x, st.y + cy(s) + dy
    if a <= CAM[-1][0]:
        a = CAM[-1][0] + .01
    if b <= a:
        b = a + .5
    CAM.append((a, x0, y0, s0))
    for i in range(1, n + 1):
        u = i / n
        k = u * u * u * (u * (6 * u - 15) + 10)
        s1 = s0 * (s / s0) ** k
        CAM.append((a + (b - a) * u, x0 + (X - x0) * k, y0 + (Y - y0) * k, s1))


def drift(a, b, dx=0.0, ds=0.0, n=12):
    """到位后不停死：很慢地推近或横移（ds 为缩放变化量）。"""
    _, x0, y0, s0 = CAM[-1]
    s = s0 + ds
    if a <= CAM[-1][0]:
        a = CAM[-1][0] + .01
    CAM.append((a, x0, y0, s0))
    dyc = y0 - cy(s0)
    for i in range(1, n + 1):
        u = i / n
        k = u * u * (3 - 2 * u)
        s1 = s0 + (s - s0) * k
        CAM.append((a + (b - a) * u, x0 + dx * k, cy(s1) + dyc, s1))
