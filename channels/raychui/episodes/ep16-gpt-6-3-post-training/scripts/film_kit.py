"""全片（P05 起）的搭建工具：口播词锚点、带轨道的元素、站点、小炸走位、镜头、纸片素材。

元素的动作全部写成“从几秒起、用多久、到哪里”，由 E 累积成关键帧；cubic 是底座自带的两头缓。
"""
from __future__ import annotations

import json
import math
import re

import build_scene as bs
import machine_kit as mk
from build_scene import A, K, OX, OY, WARM, lib
from machine_kit import CREAM, GREEN, KRAFT, MINT, RED, board, bulb, ink, poly, rough, svg, tape
from paperkit.scene import ell, hand_d

REDPEN, GREENPEN = "#C93A2E", "#2f9a55"
F = 705                                     # 地面（站内）


# ---------------------------------------------------------------- 口播锚点
def norm(s):
    return re.sub(r"^[^\w$]+|[^\w%)]+$", "", s.replace("’", "'")).lower()


def _spans():
    words = [w for s in json.loads((bs.EP / "data/captions.json").read_text())["sentences"] for l in s["lines"] for w in l]
    paras = re.findall(r"## (P\d+)\n.*?```text\n(.*?)\n```", (bs.EP / "script.en.md").read_text(), re.S)
    i, out = 0, {}
    for p, body in paras:
        n = len(body.split())
        out[p] = words[i:i + n]
        i += n
    assert i == len(words)
    return out


SP = _spans()


def w(p, word, n=1, dt=-.12):
    """第 p 段里第 n 次念到 word 的时刻，默认提前 0.12 秒。"""
    hit = [x for x in SP[p] if norm(x["text"]) == norm(word)]
    assert len(hit) >= n, (p, word, n, [x["text"] for x in SP[p]])
    return round(hit[n - 1]["start"] + dt, 3)


def p0(p):
    return SP[p][0]["start"]


def p1(p):
    return SP[p][-1]["end"]


# ---------------------------------------------------------------- 元素
class E:
    BASE = dict(x=0.0, y=0.0, rotate=0.0, scale=1.0, opacity=1.0)

    def __init__(self, d, t=None, how=None, d_=.4, rot=0.0, op=1.0, sc=1.0):
        self.d = d
        self.now = dict(x=d.get("x", 0), y=d.get("y", 0), rotate=rot, scale=sc, opacity=op)
        self.tr = {k: [(0.0 if t is None else t, v, "linear")] for k, v in self.now.items()}
        self.kids = []
        self.hide = None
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
            if f == "y" and arc:
                for i in range(1, 11):
                    u = i / 10
                    k = u * u * (3 - 2 * u)
                    self.key(f, t + d * u, a + (v - a) * k - 4 * arc * u * (1 - u))
            elif f == "x" and arc:
                for i in range(1, 11):
                    u = i / 10
                    self.key(f, t + d * u, a + (v - a) * u * u * (3 - 2 * u))
            else:
                self.key(f, t + d, v, ease)
        return self

    def follow(self, f, pts):
        """直接给一串 (t, v)，用来贴着手走。"""
        if self.tr[f][-1][0] < pts[0][0]:
            self.tr[f].append((pts[0][0], self.now[f], "linear"))
        for t, v in pts:
            self.key(f, t, v)
        return self

    def dim(self, t, v=.35, d=.5):
        return self.to(t, d, op=v, ease="linear")

    def gone(self, t):
        self.d["show"] = [dict(self.d.get("show", [{}])[0], to=round(t, 3))]
        return self

    def away(self, t, dx=0, dy=-620, rot=None, d=.55):
        """拿走：推出画面，边走边淡，走完不再画。"""
        self.to(t, d, dx=dx, dy=dy, rot=self.now["rotate"] + (8 if rot is None else rot))
        self.to(t + d * .45, d * .5, op=0, ease="linear")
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


N = [0]


def _id(n):
    N[0] += 1
    return f"{n}~{N[0]}"


def el(name, x, y, t=None, how="slide", d=.4, rot=0.0, op=1.0, sc=1.0, clock=None, fps=60, **kw):
    a = A[name]
    g = dict(type="image", id=_id(name), src=a["src"] if clock is not None else a["src"].replace("%03d", "000"), x=x, y=y, width=a["w"], height=a["h"])
    if clock is not None:
        g.update(type="frames", fps=fps, count=a["frames"], clock=dict(start=round(clock, 3), end=round(clock + a["frames"] / fps + .02, 3)))
    g.update(kw)
    return E(g, t, how, d, rot, op, sc)


def grp(name, x, y, w_, h, kids, t=None, how="slide", d=.4, rot=0.0, op=1.0, clip=False, sc=1.0):
    g = dict(type="group", id=_id(name), x=x, y=y, width=w_, height=h, position="absolute")
    if clip:
        g["style"] = dict(overflow="hidden")
    e = E(g, t, how, d, rot, op, sc)
    e.kids = kids
    return e


def pen(d, t, dur=.3, color=REDPEN, sw=7.0):
    g = bs.pen(d, t, dur, color=color, sw=sw)
    g["id"] = _id("pen")
    return E(g, None)


# ---------------------------------------------------------------- 站点
ST = {}
ITEMS = {}         # 手上拿的东西
FRONT = {}         # 压在小炸前面的元素
SFX = []
OVER = []          # 小炸从后面走过时，临时盖在他前面的一层：(站, 起, 止, [元素])；站为 None 时盖整台机器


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
        return self.add(pen(pts if isinstance(pts, str) else hand_d(pts, seed=seed, amp=amp, step=step), t, dur, color, sw))

    def ring(self, cx, cy, rx, ry, t, color=REDPEN, sw=7, seed=5):
        return self.add(pen(ell(cx, cy, rx, ry, seed=seed), t, .45, color, sw))

    def box(self, x0, y0, x1, y1, t, color=REDPEN, sw=7, seed=40, r=16):
        pts = [(x0 + r, y0), (x1 - r, y0 - 2), (x1, y0 + r), (x1, y1 - r), (x1 - r, y1), (x0 + r, y1 + 2), (x0, y1 - r), (x0, y0 + r), (x0 + r + 10, y0 - 2)]
        return self.add(pen(hand_d(pts, seed=seed, amp=1, step=40), t, .7, color, sw))

    def tick(self, x, y, t, k=1.0, color=GREENPEN):
        return self.pen([(x, y + 22 * k), (x + 16 * k, y + 40 * k), (x + 50 * k, y)], t, .2, color, 9 * min(k, 1.6) ** .5, seed=6)

    def cross(self, x, y, t, s=46, color=REDPEN, sw=10):
        return self.add(pen(hand_d([(x, y), (x + s, y + s)], seed=3, amp=.8, step=12) + " " + hand_d([(x + s, y - 1), (x + 1, y + s)], seed=4, amp=.8, step=12), t, .28, color, sw))

    def strike(self, x0, y0, x1, y1, t, sw=11, color=REDPEN):
        return self.pen([(x0, y0), ((x0 + x1) / 2, (y0 + y1) / 2 + 5), (x1, y1)], t, .25, color, sw, seed=15, amp=1.5, step=26)

    def arrow(self, pts, t, dur=.4, color=WARM, sw=8, head=30, seed=12):
        (xa, ya), (xb, yb) = pts[-2], pts[-1]
        a = math.atan2(yb - ya, xb - xa)
        h = " ".join(f"M{xb - head * math.cos(a + s):.1f} {yb - head * math.sin(a + s):.1f} L{xb:.1f} {yb:.1f}" for s in (.5, -.5))
        self.pen(hand_d(pts, seed=seed, amp=1.2, step=24), t, dur, color, sw)
        line = self.els[-1]
        tip = self.add(pen(h, t + dur * .9, .14, color, sw))
        line.mate = tip
        return line

    def loop(self, name, x, y, t0, t1, fps=30, **kw):
        """循环播放一段序列帧。"""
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


def hush(t, els, d=.25, back=662.0):
    """离场前让一组内容先退淡，小炸再走过去；全景里按原来的深浅再露面。"""
    for e in els:
        o = e.now["opacity"]
        if o > .01 and (e.t is None or e.t < t) and e.d.get("show", [{}])[0].get("to", 1e9) > t:
            e.to(t, d, op=.004, ease="linear")
            if back:
                e.to(back, .1, op=o)


def behind(a, b):
    """a 到 b 这一段，小炸从机器后面走过，不横穿关名。"""
    OVER.append((None, a, b, []))


def scoop(e, g, x0, edge, gap=0.0):
    """被手推着走的纸：手（edge 起，位移 g）碰到它的边才开始动，碰到后贴着手走。"""
    s = 1 if g[-1][1] > 0 else -1
    return e.follow("x", [(t, max(x0, edge + v + gap) if s > 0 else min(x0, edge + v + gap)) for t, v in g])


# ---------------------------------------------------------------- 小炸
class Zig:
    def __init__(self, path, acts):
        self.path, self.acts = list(path), [(a, n, f) for a, b, n, f in acts]
        self.hold = []

    @property
    def x(self):
        return self.path[-1][1]

    def _stay(self, t):
        if t > self.path[-1][0] + 1e-6:
            self.path.append((round(t, 3), self.path[-1][1], self.path[-1][2], "linear"))

    def walk(self, t0, t1, st, x, after=None, face=None):
        """走到 st 站的 x（站内坐标），走完换 after 动作。"""
        self._stay(t0)
        x0 = self.path[-1][1]
        X, Y = st.x + x, st.y + F
        self.path.append((round(t1, 3), X, Y, "linear"))
        d = "right" if X >= x0 else "left"
        self.acts.append((t0, "walk", d))
        WALK[:] = [t0, t1]
        self.acts.append((t1, after or "present", face or d))
        return X

    def glide(self, t0, t1, st, x, face, act="push"):
        """手扶着东西走：动作保持，起收步放缓。返回 [(t, 位移)] 给被推的东西用。"""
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

    def act(self, t, name, face):
        self.acts.append((t, name, face))

    def build(self, dur):
        seen = {}
        for t, n, f in self.acts:
            seen[round(t, 3)] = (n, f)
        ts = sorted(seen)
        acts = [(a, b, *seen[a]) for a, b in zip(ts, ts[1:] + [dur]) if b - a > .02]
        acts = [(a, (acts[i + 1][0] if i + 1 < len(acts) else dur), n, f) for i, (a, b, n, f) in enumerate(acts)]
        self._stay(dur)
        return self.path, acts


# ---------------------------------------------------------------- 镜头：x 是世界坐标；y 按行和缩放算，鞋底落在字幕上沿
WALK = [0.0, 0.0]


def cam(a, b, st, x, s, dy=0.0):
    """同一行里用两头很缓的曲线；换行时跟着小炸那段路走，不让他掉出画面。"""
    _, x0, y0, s0 = bs.cam[-1]
    x1, y1 = st.x + x, st.y + bs.cy(s) + dy
    if abs(y1 - y0) > 500:
        a, b = max(WALK[0] - .12, bs.cam[-1][0] + .01), WALK[1] + .14
        bs.cam.append((a, x0, y0, s0))
        for i in range(1, 31):
            u = i / 30
            k = u * u * (3 - 2 * u)
            bs.cam.append((a + (b - a) * u, x0 + (x1 - x0) * k, y0 + (y1 - y0) * k, s0 * (s / s0) ** k))
        return
    if a <= bs.cam[-1][0]:
        a = bs.cam[-1][0] + .01
    bs.move(a, b, st.x + x, s, st.y + bs.cy(s) + dy)


# ---------------------------------------------------------------- 纸片素材
def T(x, y, text, size, color=WARM, cls="marker", wid=None, align="left", extra=""):
    ww = f"width:{wid}px;text-align:{align};" if wid else ""
    return f"<div class='{cls} a' style='left:{x}px;top:{y}px;{ww}font-size:{size}px;color:{color};line-height:1.15;{extra}'>{text}</div>"


def HL(x, y, wid, h, color="#FFD23F"):
    return f"<div class='a' style='left:{x}px;top:{y}px;width:{wid}px;height:{h}px;background:{color};border-radius:14px 6px 18px 5px/9px 14px 6px 12px;transform:rotate(-1.2deg)'></div>"


def paper(x, y, wid, h, inner="", seed=1, tone="#fffdf6", rot=0.0, line=False):
    ln = svg(wid, h, ink([(0, 0), (wid, 0), (wid, h), (0, h)], seed=seed, w=(3.5, 5), amp=1)) if line else ""
    return (f"<div class='a' style='left:{x}px;top:{y}px;width:{wid}px;height:{h}px;transform:rotate({rot}deg)'><div class='a' style='inset:0;filter:drop-shadow(4px 7px 5px rgba(40,28,14,.3))'>"
            f"<div class='a' style='inset:0;background:{tone};clip-path:{poly(rough(wid, h, seed, 3))}'></div></div>{ln}{inner}</div>")


MW, KW = .70, .52         # 两种手写体的平均字宽


def word(name, text, size=54, color=WARM, hl=False, hlc="#FFD23F"):
    """直接写在纸上的大字。"""
    wid = len(text) * size * MW + 30
    lib.add(name, wid, size * 1.5, (HL(6, size * .55, len(text) * size * .62 + 14, size * .72, hlc) if hl else "") + T(12, 4, text, size, color))


def scrib(name, text, size=40, color="#3c352c"):
    wid = max(len(l) for l in text.split("<br>")) * size * KW + 30
    lib.add(name, wid, size * 1.35 * (text.count("<br>") + 1) + 10, T(6, 4, text, size, color, "kalam"))


def slip(name, text, size=40, wid=None, tone="#fffdf6", color=WARM, cls="kalam", seed=1, rot=0.0, tp="cream", pad=26, icon=False, h=None):
    """一张小纸条，带一块胶带。"""
    ls = text.split("<br>")
    k = MW if cls == "marker" else KW
    iw = size * 1.6 if icon else 0
    wid = wid or max(len(l) for l in ls) * size * k + pad * 2 + iw
    h = h or len(ls) * size * 1.15 + pad * 1.6
    lib.add(name, wid + 40, h + 44, paper(18, 24, wid, h, (lib.icon_html(size * 1.35, pad - 4, (h - size * 1.35) / 2) if icon else "") + T(pad + iw, pad * .72, text, size, color, cls), seed, tone, rot)
            + (tape(tp, wid / 2 - 30, 6, 100, -4 + seed % 7) if tp else ""))
    return wid + 40, h + 44


def wood(name, text, wid, h, size=46, tone=CREAM, seed=3, lamp=False, hl=False):
    """厚纸板牌子。"""
    lib.add(name, wid + 40, h + 40, board(16, 12, wid, h, tone, seed=seed, edge=8, noise=.4,
            inner=(HL(16, h * .42, len(text) * size * .62 + 14, size * .72) if hl else "") + T(22, (h - size * 1.2) / 2, text, size)))
