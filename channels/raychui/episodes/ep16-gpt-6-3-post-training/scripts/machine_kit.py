"""本期主角的实物素材：厚纸板自动阅卷机、考卷、3D 小场景。全部是 HTML/CSS/SVG（经 html_kit 截成 2x 透明 PNG）。

画法：厚纸板 = 渐变 + 噪点 + 瓦楞断面；轮廓 = 暖黑 5–8px 粗细不匀的断笔（ink），不用直尺线、不用等宽矢量。
"""
from __future__ import annotations

import math
import random

import html_kit as hk

WARM = "#29241F"
RED = "#B6422D"
GREEN = "#2F7D4F"
KRAFT = ("#d6b384", "#bd925f")
CREAM = ("#fbf4e4", "#ece0c8")
MINT = ("#a9d3c4", "#82b7a5")
NOISE = ("<svg width='0' height='0' style='position:absolute'><filter id='nz' x='0' y='0' width='100%' height='100%'>"
         "<feTurbulence type='fractalNoise' baseFrequency='.7 .22' numOctaves='3' seed='4'/>"
         "<feColorMatrix values='0 0 0 0 .25  0 0 0 0 .16  0 0 0 0 .08  0 0 0 .55 -.2'/></filter></svg>")
TAPE = {k: f"file://{hk.PAPER}/tape/{f}.png" for k, f in dict(sage="sage", kraft="kraft", cream="cream-long", creams="cream", sagef="sage-flat").items()}


def ink(pts, seed=1, w=(5.0, 8.0), closed=True, color=WARM, gap=0.5, amp=1.6):
    """粗细不匀的断笔轮廓：每条边拆成两三笔，转角偶尔留缺口或出头。"""
    r = random.Random(seed)
    out = []
    edges = list(zip(pts, pts[1:] + pts[:1])) if closed else list(zip(pts, pts[1:]))
    for (x0, y0), (x1, y1) in edges:
        L = math.hypot(x1 - x0, y1 - y0)
        if L < 1:
            continue
        ux, uy = (x1 - x0) / L, (y1 - y0) / L
        cuts = [0.0] + ([r.uniform(.35, .65)] if L > 130 else []) + [1.0]
        for a, b in zip(cuts, cuts[1:]):
            s = a * L + (r.uniform(-4, 5) if a == 0 else r.uniform(1, 9) * gap)
            e = b * L + (r.uniform(-5, 4) if b == 1 else -r.uniform(0, 5) * gap)
            n = max(2, int((e - s) / 34))
            bow = r.uniform(-2.2, 2.2)
            p = []
            for i in range(n + 1):
                d = s + (e - s) * i / n
                o = bow * math.sin(math.pi * i / n) + r.uniform(-amp, amp) * .5
                p.append((x0 + ux * d - uy * o, y0 + uy * d + ux * o))
            d_ = f"M{p[0][0]:.1f} {p[0][1]:.1f}" + "".join(
                f" Q{p[i][0]:.1f} {p[i][1]:.1f} {(p[i][0] + p[i + 1][0]) / 2:.1f} {(p[i][1] + p[i + 1][1]) / 2:.1f}" for i in range(1, n)) + f" L{p[-1][0]:.1f} {p[-1][1]:.1f}"
            base = r.uniform(*w)
            out.append(f"<path d='{d_}' fill='none' stroke='{color}' stroke-width='{base:.1f}' stroke-linecap='round'/>")
            if r.random() < .55:   # 同一支笔压重的一小段
                k = r.randint(0, n - 1)
                out.append(f"<path d='M{p[k][0]:.1f} {p[k][1]:.1f} L{p[k + 1][0]:.1f} {p[k + 1][1]:.1f}' stroke='{color}' stroke-width='{min(base + 1.8, w[1] + .6):.1f}' stroke-linecap='round'/>")
    return "".join(out)


def svg(w, h, inner, x=0, y=0, extra=""):
    return f"<svg class='a' style='left:{x}px;top:{y}px;overflow:visible;{extra}' width='{w}' height='{h}' viewBox='0 0 {w} {h}'>{inner}</svg>"


def rough(w, h, seed=1, amp=3.0, step=46):
    """剪刀剪过的不规则边（多边形点）。"""
    r = random.Random(seed)
    pts = []
    for (xa, ya), (xb, yb) in zip([(0, 0), (w, 0), (w, h), (0, h)], [(w, 0), (w, h), (0, h), (0, 0)]):
        n = max(2, int(math.hypot(xb - xa, yb - ya) / step))
        for i in range(n):
            u = i / n
            pts.append((min(w, max(0, xa + (xb - xa) * u + r.uniform(-amp, amp))), min(h, max(0, ya + (yb - ya) * u + r.uniform(-amp, amp)))))
    return pts


def poly(pts):
    return "polygon(" + ",".join(f"{x:.1f}px {y:.1f}px" for x, y in pts) + ")"


def board(x, y, w, h, tone=KRAFT, seed=1, edge=7, shadow="6px 10px 9px rgba(40,28,14,.34)", inner="", line=(5.0, 8.0), rot=0.0, noise=.85, corners=None):
    """一块厚纸板：下沿露出瓦楞断面，表面有噪点和受光，断笔描边。"""
    pts = rough(w, h, seed)
    flutes = (f"<div class='a' style='left:2px;top:{h - 5}px;width:{w - 4}px;height:{edge + 4}px;border-radius:0 0 5px 5px;"
              f"background:repeating-linear-gradient(100deg,#8a6238 0 3px,#d9b98c 3px 7px);border-bottom:2px solid #6d4a27'></div>") if edge else ""
    face = (f"<div class='a' style='left:0;top:0;width:{w}px;height:{h}px;clip-path:{poly(pts)};background:linear-gradient(160deg,{tone[0]},{tone[1]})'>"
            f"<div class='a' style='inset:0;filter:url(#nz);opacity:{noise}'></div>"
            f"<div class='a' style='inset:0;background:linear-gradient(180deg,rgba(255,255,255,.35),rgba(255,255,255,0) 14%,rgba(60,35,10,0) 70%,rgba(60,35,10,.16))'></div></div>")
    c = corners or [(0, 0), (w, 0), (w, h), (0, h)]
    return (f"<div class='a' style='left:{x}px;top:{y}px;width:{w}px;height:{h}px;transform:rotate({rot}deg)'>"
            f"<div class='a' style='left:0;top:0;width:{w}px;height:{h + edge}px;filter:drop-shadow({shadow})'>{flutes}{face}</div>"
            f"{svg(w, h, ink(c, seed=seed, w=line))}{inner}</div>")


def tape(kind, x, y, w, rot, op=.96):
    return f"<img class='a' src='{TAPE[kind]}' style='left:{x}px;top:{y}px;width:{w}px;transform:rotate({rot}deg);opacity:{op};filter:drop-shadow(1px 2px 2px rgba(40,28,14,.25))'>"


def screw(x, y, rot=20):
    """图钉脚：黄铜双脚钉。"""
    return (f"<div class='a' style='left:{x - 11}px;top:{y - 11}px;width:22px;height:22px;border-radius:50%;background:radial-gradient(circle at 35% 30%,#ffe9a8,#c9932f 55%,#7d5614);"
            f"border:2.5px solid {WARM};box-shadow:2px 3px 3px rgba(40,28,14,.4)'></div>")


def bulb(size, color, on, cls=""):
    """灯泡：玻璃高光 + 座圈；点亮时向外发光。"""
    c = dict(off=("#e9dfcc", "#a99c85", "#7d705b"), green=("#dcffd8", "#3fbf6a", "#1e7a42"), red=("#ffd9cf", "#e8432c", "#96200f"), amber=("#fff2c2", "#ffb52b", "#b87408"))[color]
    glow = f"0 0 {size * .5:.0f}px {size * .22:.0f}px {c[1]}99,0 0 {size * 1.1:.0f}px {size * .42:.0f}px {c[1]}44," if on else ""
    return (f"width:{size}px;height:{size}px;border-radius:50%;background:radial-gradient(circle at 34% 28%,#fff 0 7%,{c[0]} 14%,{c[1]} 56%,{c[2]});"
            f"border:5px solid {WARM};box-shadow:{glow}inset -4px -6px 8px rgba(0,0,0,.2)")


# ---------------------------------------------------------------- 3D 小场景（真投影：绕竖轴转 + 俯视，逐面受光）
def _rot(p, roll, pivot):
    x, y, z = p[0] - pivot[0], p[1] - pivot[1], p[2] - pivot[2]
    a = math.radians(roll)
    return (x * math.cos(a) - y * math.sin(a) + pivot[0], x * math.sin(a) + y * math.cos(a) + pivot[1], z + pivot[2])


def scene3d(w, h, u=1.0, scale=None, line=2.2, ghost=None, bg=True, yaw=38, sky=("#cfe6ee", "#f4efe0"), tree_dx=0.0):
    """u=0：房子歪、没屋顶、树飘着；u=1：摆正、屋顶落下、树落地。ghost 给颜色时只画轮廓（叠图比对用）。"""
    k = scale or w / 5.6
    ya, pi = math.radians(yaw), math.radians(27)
    cx, cy = w / 2, h * .62

    def pr(p):
        x, y, z = p
        X = x * math.cos(ya) + z * math.sin(ya)
        Z = -x * math.sin(ya) + z * math.cos(ya)
        return cx + X * k, cy - (y * math.cos(pi) - Z * math.sin(pi)) * k, Z * math.cos(pi) + y * math.sin(pi)

    def seg(a, b):
        t = max(0.0, min(1.0, (u - a) / (b - a)))
        return t * t * (3 - 2 * t)

    faces = []

    def solid(verts, fs, colors, roll=0.0, pivot=(0, 0, 0), up=0.0, dx=0.0):
        vs = [_rot(v, roll, pivot) for v in verts]
        vs = [(x + dx, y + up, z) for x, y, z in vs]
        got = []
        C = [sum(v[i] for v in vs) / len(vs) for i in range(3)]
        for f, col in zip(fs, colors):
            V = [vs[i] for i in f]
            P = [pr(v) for v in V]
            if len(fs) > 1:     # 背面剔除：法线朝外，再看它是否朝向镜头
                p, q = [V[1][i] - V[0][i] for i in range(3)], [V[2][i] - V[0][i] for i in range(3)]
                n = [p[1] * q[2] - p[2] * q[1], p[2] * q[0] - p[0] * q[2], p[0] * q[1] - p[1] * q[0]]
                m = [sum(v[i] for v in V) / len(V) - C[i] for i in range(3)]
                if sum(x * y for x, y in zip(n, m)) < 0:
                    n = [-x for x in n]
                if (-n[0] * math.sin(ya) + n[2] * math.cos(ya)) * math.cos(pi) + n[1] * math.sin(pi) <= 1e-9:
                    continue
            got.append((sum(p[2] for p in P) / len(P), P, col))
        got.sort(key=lambda g: g[0])
        faces.extend(got)

    def box(x0, x1, y0, y1, z0, z1, top, front, side, **kw):
        v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        f = [(3, 7, 6, 2), (4, 5, 6, 7), (1, 2, 6, 5), (0, 3, 2, 1), (0, 4, 7, 3)]
        solid(v, f, [top, front, side, front, side], **kw)

    roll, hx = (1 - seg(.15, .6)) * 17, (1 - seg(.15, .6)) * .25
    tr, tup, tdx = (1 - seg(.45, .85)) * -52, (1 - seg(.45, .85)) * .75, (1 - seg(.45, .85)) * .2 + tree_dx
    rk, rup = seg(.5, .8), (1 - seg(.55, 1.0)) * 1.1
    box(-2.1, 2.1, -.45, 0, -1.6, 1.6, "#8fbf6b", "#a97a4a", "#8a5f36")
    piv = (-1.5, 0, 0)
    trunk = dict(roll=tr, pivot=(1.35, 0, -.7), up=tup, dx=tdx)
    box(1.22, 1.48, 0, .6, -.83, -.57, "#9b6b3f", "#8a5c34", "#6f4826", **trunk)
    for y0, y1, r in ((.5, 1.5, .62), (1.1, 2.05, .46)):
        c = (1.35, -.7)
        v = [(c[0] - r, y0, c[1] - r), (c[0] + r, y0, c[1] - r), (c[0] + r, y0, c[1] + r), (c[0] - r, y0, c[1] + r), (c[0], y1, c[1])]
        solid(v, [(3, 2, 4), (2, 1, 4), (1, 0, 4), (0, 3, 4)], ["#4f9a5f", "#3b7d4c", "#4f9a5f", "#3b7d4c"], **trunk)
    n_tree = len(faces)
    H = dict(roll=roll, pivot=piv, dx=-hx)
    box(-1.45, .55, 0, 1.15, -.75, .95, "#e9d7b4", "#fbeecf", "#dcc59b", **H)
    z = .96
    solid([(-.72, 0, z), (-.22, 0, z), (-.22, .72, z), (-.72, .72, z)], [(0, 1, 2, 3)], ["#7a4a2c"], **H)
    solid([(.05, .42, z), (.4, .42, z), (.4, .78, z), (.05, .78, z)], [(0, 1, 2, 3)], ["#6fb3d1"], **H)
    solid([(-1.25, .42, z), (-.92, .42, z), (-.92, .78, z), (-1.25, .78, z)], [(0, 1, 2, 3)], ["#6fb3d1"], **H)
    if rk > 0.01:
        a, b, c0, c1, y, t = -1.65, .75, -.95, 1.15, 1.15, 1.15 + .95 * rk
        v = [(a, y, c0), (b, y, c0), (b, y, c1), (a, y, c1), (a, t, .1), (b, t, .1)]
        solid(v, [(3, 2, 5, 4), (1, 0, 4, 5), (2, 1, 5), (0, 3, 4)], ["#d0512f", "#b5401f", "#e7c998", "#e7c998"], roll=roll, pivot=piv, up=rup * (1 if rk < 1 or rup > 0 else 0), dx=-hx)
    out, hide = [], []
    for i, (_, P, col) in enumerate(faces):
        pts = " ".join(f"{x:.1f},{y:.1f}" for x, y, _ in P)
        if ghost and i >= n_tree:
            hide.append(f"<polygon points='{pts}' fill='#000' stroke='#000' stroke-width='{line * 3}'/>")
        if ghost:
            out.append(f"<polygon points='{pts}' fill='none' stroke='{ghost}' stroke-width='{line}' stroke-linejoin='round'/>")
        else:
            out.append(f"<polygon points='{pts}' fill='{col}' stroke='{WARM}' stroke-width='{line}' stroke-linejoin='round'/>")
    if ghost:
        out = [f"<mask id='hd'><rect width='{w}' height='{h}' fill='#fff'/>{''.join(hide)}</mask><g mask='url(#hd)'>"] + out[:n_tree] + ["</g>"] + out[n_tree:]
    sky_ = (f"<defs><linearGradient id='sk' x1='0' y1='0' x2='0' y2='1'><stop offset='0' stop-color='{sky[0]}'/><stop offset='1' stop-color='{sky[1]}'/></linearGradient></defs>"
            f"<rect width='{w}' height='{h}' fill='url(#sk)'/><ellipse cx='{cx:.0f}' cy='{h * .86:.0f}' rx='{w * .4:.0f}' ry='{h * .07:.0f}' fill='rgba(60,50,30,.18)'/>") if bg and not ghost else ""
    return f"<svg xmlns='http://www.w3.org/2000/svg' width='{w}' height='{h}' viewBox='0 0 {w} {h}' style='display:block'>{sky_}{''.join(out)}</svg>"
