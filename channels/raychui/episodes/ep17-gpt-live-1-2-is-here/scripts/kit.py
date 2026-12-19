"""第 17 期手绘绘图原语（沿用第 16 期 machine_kit 的画法）：厚纸板、断笔轮廓、剪边、胶带、图钉。全部是 HTML/CSS/SVG。

画法：厚纸板 = 渐变 + 噪点 + 瓦楞断面；轮廓 = 暖黑 5–8px 粗细不匀的断笔（ink），不用直尺线、不用等宽矢量。
"""
from __future__ import annotations

import math
import random

import os
from pathlib import Path
PAPER = Path(os.environ["RAYCHUI_MEDIA_ROOT"]) / "paper"

WARM = "#29241F"
RED = "#B6422D"
GREEN = "#2F7D4F"
KRAFT = ("#d6b384", "#bd925f")
CREAM = ("#fbf4e4", "#ece0c8")
MINT = ("#a9d3c4", "#82b7a5")
NOISE = ("<svg width='0' height='0' style='position:absolute'><filter id='nz' x='0' y='0' width='100%' height='100%'>"
         "<feTurbulence type='fractalNoise' baseFrequency='.7 .22' numOctaves='3' seed='4'/>"
         "<feColorMatrix values='0 0 0 0 .25  0 0 0 0 .16  0 0 0 0 .08  0 0 0 .55 -.2'/></filter></svg>")
TAPE = {k: f"file://{PAPER}/tape/{f}.png" for k, f in dict(sage="sage", kraft="kraft", cream="cream-long", creams="cream", sagef="sage-flat").items()}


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


