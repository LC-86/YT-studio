"""第六期示意图卡：按审稿内容用 HTML 画成小卡，无头浏览器截图成 PNG，供快轨模板的 images 引用。

    RAYCHUI_MEDIA_ROOT=… python3 -I make_cards.py [--only name,name]

写到素材根 episodes/06-claude-writes-codex-reviews/cards/<名>.png。卡的尺寸：横卡 816×546（步骤卡 272×182 的 3 倍），
竖卡 567×882（扇形卡 189×294 的 3 倍），记分板卡 780×516（260×172 的 3 倍）。
都是按稿件生成的示意，不用原片画面；模拟原片结果的卡右下角写 Illustration。
"""
from __future__ import annotations

import argparse
import glob
import os
import subprocess
import sys
import tempfile
from pathlib import Path

MEDIA = Path(os.environ.get("RAYCHUI_MEDIA_ROOT", "/Volumes/MySSD/10-Projects/apps/YT-studio/YT-studio/samples/raychui/channel-media"))
FONTS = MEDIA / "reference/v11/assets/fonts"
OUT = MEDIA / "episodes/06-claude-writes-codex-reviews/cards"
TMP = Path(os.environ.get("RAYCHUI_TMP", "/Volumes/MySSD/80-Runtime/tmp")) / "ep06-cards"

INK, CORAL, TEAL, MUSTARD, PAPER, KRAFT = "#26231F", "#E0533D", "#2E8C80", "#E2A92B", "#FBF7EC", "#D3B68A"
SIZES = {"wide": (272, 182), "tall": (189, 294), "score": (260, 172)}
K = 1.5  # CSS 像素 = 模板像素 × K，截图再放大 2 倍


def chrome() -> str:
    base = os.environ.get("PLAYWRIGHT_BROWSERS_PATH", "/Volumes/MySSD/80-Runtime/dev-cache/playwright")
    hits = sorted(glob.glob(f"{base}/chromium_headless_shell-*/chrome-headless-shell-*/chrome-headless-shell"))
    if not hits:
        sys.exit("找不到 chrome-headless-shell")
    return hits[-1]


CSS = f"""
@font-face{{font-family:Marker;src:url('file://{FONTS}/PermanentMarker-Regular.ttf')}}
@font-face{{font-family:Hand;src:url('file://{FONTS}/Kalam-Bold.ttf')}}
@font-face{{font-family:Inter;src:url('file://{FONTS}/Inter-600.ttf');font-weight:600}}
@font-face{{font-family:Inter;src:url('file://{FONTS}/Inter-800.ttf');font-weight:800}}
*{{box-sizing:border-box;margin:0;padding:0}}
body{{width:var(--w);height:var(--h);background:{PAPER};color:{INK};font-family:Hand;overflow:hidden;position:relative}}
.t{{font-family:Marker;font-size:30px;line-height:1.05;position:absolute;left:18px;top:12px;right:18px}}
.c{{position:absolute;left:0;right:0;top:0;bottom:0;display:flex;align-items:center;justify-content:center}}
.ill{{position:absolute;right:16px;bottom:5px;font-family:Hand;font-size:13px;color:#7A7166}}
.box{{border:3px solid {INK};border-radius:10px;background:#fff}}
.mono{{font-family:Inter;font-weight:600}}
.hl{{background:linear-gradient(transparent 55%,#FFE45C 55%)}}
.browser{{position:absolute;left:14px;right:14px;top:14px;bottom:14px;border:2px solid {INK};border-radius:8px;background:#FFFDF6;overflow:hidden}}
.bar{{height:26px;background:#EDE6D6;display:flex;align-items:center;padding-left:10px;gap:7px}}
.bar i{{width:11px;height:11px;border-radius:50%;display:inline-block}}
.url{{margin-left:12px;font-family:Inter;font-size:11px;color:#7A7166;background:#fff;border-radius:4px;padding:2px 10px}}
"""


def page(kind: str, body: str, ill: bool = False) -> str:
    w, h = SIZES[kind]
    return (f"<!doctype html><html><head><meta charset=utf-8><style>{CSS}</style></head>"
            f"<body style='--w:{w*K}px;--h:{h*K}px'>{body}{'<div class=ill>Illustration</div>' if ill else ''}</body></html>")


def browser(url: str, inner: str) -> str:
    return (f"<div class=browser><div class=bar><i style='background:#FF5F57'></i><i style='background:#FEBC2E'></i>"
            f"<i style='background:#28C840'></i><span class=url>{url}</span></div>{inner}</div>")


# ---------------- 小图标（SVG） ----------------
import math

GREY, CLAUDE_C, CODEX_C, PALE = "#7A7166", CORAL, TEAL, "#EDE6D6"


def svg(w, h, inner, style=""):
    return f"<svg width='{w}' height='{h}' viewBox='0 0 {w} {h}' style='{style}' fill='none' stroke='{INK}' stroke-width='3' stroke-linecap='round' stroke-linejoin='round'>{inner}</svg>"


def txt(x, y, s, size=18, color=INK, anchor="middle", fam="Hand", weight="normal"):
    return f"<text x='{x}' y='{y}' text-anchor='{anchor}' font-family='{fam}' font-weight='{weight}' font-size='{size}' fill='{color}' stroke='none'>{s}</text>"


def mono(x, y, s, size=13, color=INK, anchor="start"):
    return txt(x, y, s, size, color, anchor, "Menlo, monospace", "600")


def arrow(x1, y1, x2, y2, color=INK, w=3, dash=""):
    a = math.atan2(y2 - y1, x2 - x1)
    hx1, hy1 = x2 - 12 * math.cos(a - 0.45), y2 - 12 * math.sin(a - 0.45)
    hx2, hy2 = x2 - 12 * math.cos(a + 0.45), y2 - 12 * math.sin(a + 0.45)
    d = f" stroke-dasharray='{dash}'" if dash else ""
    return (f"<path d='M{x1} {y1} L{x2} {y2}' stroke='{color}' stroke-width='{w}'{d}/>"
            f"<path d='M{hx1:.1f} {hy1:.1f} L{x2} {y2} L{hx2:.1f} {hy2:.1f}' stroke='{color}' stroke-width='{w}'/>")


def curve_arrow(x1, y1, x2, y2, bend=-40, color=INK, w=3):
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2 + bend
    a = math.atan2(y2 - my, x2 - mx)
    hx1, hy1 = x2 - 12 * math.cos(a - 0.45), y2 - 12 * math.sin(a - 0.45)
    hx2, hy2 = x2 - 12 * math.cos(a + 0.45), y2 - 12 * math.sin(a + 0.45)
    return (f"<path d='M{x1} {y1} Q{mx} {my} {x2} {y2}' stroke='{color}' stroke-width='{w}'/>"
            f"<path d='M{hx1:.1f} {hy1:.1f} L{x2} {y2} L{hx2:.1f} {hy2:.1f}' stroke='{color}' stroke-width='{w}'/>")


def check(x, y, color=TEAL, s=1.0):
    return f"<path d='M{x} {y} L{x+8*s} {y+9*s} L{x+22*s} {y-8*s}' stroke='{color}' stroke-width='5'/>"


def cross(x, y, color=CORAL, r=10):
    return f"<path d='M{x-r} {y-r} L{x+r} {y+r} M{x+r} {y-r} L{x-r} {y+r}' stroke='{color}' stroke-width='5'/>"


def tag(x, y, label, color=CORAL, size=14, cx=True):
    w = len(label) * size * 0.68 + 18
    x0 = x - w / 2 if cx else x
    return (f"<rect x='{x0:.1f}' y='{y}' width='{w:.1f}' height='{size+12}' rx='{(size+12)/2}' fill='{color}' stroke-width='2.5'/>"
            + txt(x0 + w / 2, y + size + 3, label, size, "#fff", fam="Inter", weight="800"))


def person(x, y, s=1.0, color=INK, cap=None, arms="down"):
    """小人：头心在 (x, y)，身高约 80*s"""
    a = {"down": "M0 22 L-14 40 M0 22 L14 40", "up": "M0 22 L-16 6 M0 22 L16 6", "point": "M0 22 L-14 40 M0 22 L22 14",
         "carry": "M0 24 L18 22 M0 24 L18 30", "cheer": "M0 22 L-18 4 M0 22 L18 4"}[arms]
    c = (f"<rect x='-13' y='-20' width='26' height='8' rx='2' fill='{cap}' stroke-width='2.5'/><rect x='-9' y='-27' width='18' height='9' rx='3' fill='{cap}' stroke-width='2.5'/>" if cap else "")
    return (f"<g transform='translate({x},{y}) scale({s})' stroke='{color}'><circle cx='0' cy='0' r='12' fill='#fff'/>{c}"
            f"<path d='M0 12 L0 50 {a} M0 50 L-12 78 M0 50 L12 78'/></g>")


def chat(x, y, w, h, name, color, bubbles=(), dim=False):
    """聊天窗：顶栏写模型名；bubbles = [(side, text 或 宽度, 颜色)]"""
    op = " opacity='0.45'" if dim else ""
    s = (f"<g{op}><rect x='{x}' y='{y}' width='{w}' height='{h}' rx='9' fill='#fff'/>"
         f"<path d='M{x} {y+24} L{x} {y+9} Q{x} {y} {x+9} {y} L{x+w-9} {y} Q{x+w} {y} {x+w} {y+9} L{x+w} {y+24} Z' fill='{color}' stroke-width='3'/>"
         + txt(x + 12, y + 17, name, 13, "#fff", "start", "Inter", "800"))
    by = y + 34
    for side, t, col in bubbles:
        if isinstance(t, (int, float)):
            bw, label = t, ""
        else:
            bw, label = min(w - 20, len(t) * 7.2 + 18), t
        bx = x + w - 10 - bw if side == "r" else x + 10
        s += f"<rect x='{bx:.1f}' y='{by}' width='{bw:.1f}' height='20' rx='8' fill='{col}' stroke-width='2'/>"
        if label:
            s += txt(bx + 9, by + 14.5, label, 12.5, INK, "start", "Inter", "600")
        by += 26
    return s + "</g>"


def doc(x, y, w=110, h=140, title="plan.md", n=5, marker=False, color="#fff", lines_color=INK, stamp_=False):
    s = (f"<path d='M{x} {y} L{x+w-18} {y} L{x+w} {y+18} L{x+w} {y+h} L{x} {y+h} Z' fill='{color}'/>"
         f"<path d='M{x+w-18} {y} L{x+w-18} {y+18} L{x+w} {y+18}' stroke-width='2.5'/>")
    if title:
        s += mono(x + 10, y + 20, title, 12, GREY)
    for i in range(n):
        lw = (w - 24) * (0.55 + 0.4 * ((i * 37) % 10) / 10)
        s += f"<path d='M{x+12} {y+36+i*15} L{x+12+lw:.0f} {y+36+i*15}' stroke='{lines_color}' stroke-width='2.5'/>"
    if marker:
        s += f"<rect x='{x+6}' y='{y+h-24}' width='{w-12}' height='17' rx='3' fill='#D8EEEA' stroke='{TEAL}' stroke-width='2'/>" + mono(x + 11, y + h - 11, "&lt;!-- approved --&gt;", 10, TEAL)
    if stamp_:
        s += stamp(x + w - 22, y + h - 42, 26)
    return s


def stamp(x, y, r=30, label="APPROVED", color=CORAL, rot=-14):
    return (f"<g transform='translate({x},{y}) rotate({rot})' stroke='{color}'><circle r='{r}' fill='#fff' fill-opacity='0.85' stroke-width='3'/>"
            f"<circle r='{r-5}' stroke-width='1.5'/>" + txt(0, r * 0.14, label, r * 0.33, color, fam="Inter", weight="800") + "</g>")


def octagon(x, y, r=26, label="STOP", color=CORAL):
    pts = " ".join(f"{x + r*math.cos(math.pi/8 + i*math.pi/4):.1f},{y + r*math.sin(math.pi/8 + i*math.pi/4):.1f}" for i in range(8))
    return f"<polygon points='{pts}' fill='{color}' stroke-width='3'/>" + txt(x, y + r * 0.22, label, r * 0.55, "#fff", fam="Inter", weight="800")


def door(x, y, w=64, h=110, open_=False, color=KRAFT):
    s = f"<rect x='{x}' y='{y}' width='{w}' height='{h}' fill='#3A332C'/>"
    if open_:
        s += f"<path d='M{x} {y} L{x+w*0.45} {y+10} L{x+w*0.45} {y+h-6} L{x} {y+h} Z' fill='{color}'/>"
    else:
        s += f"<rect x='{x}' y='{y}' width='{w}' height='{h}' fill='{color}'/><circle cx='{x+w-12}' cy='{y+h/2}' r='4' fill='{INK}'/>"
    return s


def guard(x, y, s=1.0, arms="down"):
    """门卫：戴帽子的小人"""
    return person(x, y, s, INK, cap=MUSTARD, arms=arms)


def bug(x, y, s=1.0, color=CORAL):
    return (f"<g transform='translate({x},{y}) scale({s})' stroke='{INK}'><path d='M-14 -6 L-24 -14 M-14 4 L-26 4 M-14 14 L-24 22 M14 -6 L24 -14 M14 4 L26 4 M14 14 L24 22 M-5 -16 L-10 -26 M5 -16 L10 -26' stroke-width='2.5'/>"
            f"<ellipse cx='0' cy='4' rx='14' ry='18' fill='{color}' stroke-width='2.5'/><path d='M0 -12 L0 22' stroke-width='2'/></g>")


def bubble(x, y, w, h, label, size=18, tail="bl", fill="#fff", color=INK, fam="Hand"):
    tx = x + 24 if tail == "bl" else x + w - 24
    t = f"<path d='M{tx-8} {y+h-1} L{tx - (16 if tail == 'bl' else -16)} {y+h+16} L{tx+8} {y+h-1}' fill='{fill}' stroke-width='2.5'/>"
    return (f"<rect x='{x}' y='{y}' width='{w}' height='{h}' rx='12' fill='{fill}' stroke-width='2.5'/>" + t
            + f"<path d='M{tx-7} {y+h-2} L{tx+7} {y+h-2}' stroke='{fill}' stroke-width='4'/>" + txt(x + w / 2, y + h / 2 + size * 0.35, label, size, color, fam=fam))


def clock(x, y, r=22, hh=0, mm=8):
    return (f"<circle cx='{x}' cy='{y}' r='{r}' fill='#fff'/><path d='M{x} {y} L{x + r*0.5*math.sin(hh*math.pi/6):.1f} {y - r*0.5*math.cos(hh*math.pi/6):.1f}"
            f" M{x} {y} L{x + r*0.8*math.sin(mm*math.pi/6):.1f} {y - r*0.8*math.cos(mm*math.pi/6):.1f}' stroke-width='3'/>")


def magnifier(x, y, r=22, color=INK):
    return f"<circle cx='{x}' cy='{y}' r='{r}' fill='#fff' fill-opacity='0.6' stroke='{color}' stroke-width='4'/><path d='M{x+r*0.7:.1f} {y+r*0.7:.1f} L{x+r*1.6:.1f} {y+r*1.6:.1f}' stroke='{color}' stroke-width='7'/>"


def pen(x, y, color=CORAL, rot=35):
    return f"<g transform='translate({x},{y}) rotate({rot})'><rect x='-4' y='-30' width='8' height='34' rx='2' fill='{color}' stroke-width='2'/><path d='M-4 4 L0 12 L4 4' fill='{INK}' stroke-width='2'/></g>"


def bulb(x, y, s=1.0):
    return (f"<g transform='translate({x},{y}) scale({s})'><circle cx='0' cy='0' r='16' fill='#FFE45C'/><path d='M-6 15 L-6 24 L6 24 L6 15'/>"
            f"<path d='M-24 -6 L-30 -8 M24 -6 L30 -8 M0 -22 L0 -30 M-16 -18 L-21 -23 M16 -18 L21 -23' stroke-width='2.5'/></g>")


def terminal(x, y, w, h, lines):
    s = f"<rect x='{x}' y='{y}' width='{w}' height='{h}' rx='8' fill='{INK}'/>"
    for i, (t, c) in enumerate(lines):
        s += mono(x + 12, y + 24 + i * 19, t, 12.5, c)
    return s


def folder(x, y, s=1.0, label=""):
    return (f"<g transform='translate({x},{y}) scale({s})'><path d='M0 10 L0 62 L84 62 L84 18 L40 18 L32 6 L4 6 Z' fill='{KRAFT}'/></g>"
            + (txt(x + 42 * s, y + 46 * s, label, 15 * s, INK, fam="Inter", weight="800") if label else ""))


def robot(x, y, s=1.0, color="#BFD3E6"):
    return (f"<g transform='translate({x},{y}) scale({s})'><rect x='-26' y='-20' width='52' height='40' rx='8' fill='{color}'/>"
            f"<circle cx='-10' cy='-2' r='5' fill='{INK}'/><circle cx='10' cy='-2' r='5' fill='{INK}'/><path d='M0 -20 L0 -30'/><circle cx='0' cy='-33' r='4' fill='{CORAL}'/>"
            f"<rect x='-20' y='24' width='40' height='34' rx='6' fill='{color}'/></g>")


def handshake(x, y, s=1.0):
    return (f"<g transform='translate({x},{y}) scale({s})'><path d='M-50 0 L-18 0 L0 12 L18 0 L50 0' stroke-width='5'/>"
            f"<path d='M-18 0 L-4 -10 L10 0' stroke-width='4'/><rect x='-62' y='-8' width='14' height='22' fill='{CORAL}' stroke-width='2.5'/><rect x='48' y='-8' width='14' height='22' fill='{TEAL}' stroke-width='2.5'/></g>")


# ---------------- 卡片外框 ----------------
def full(kind, inner):
    w, h = SIZES[kind]
    return svg(w * K, h * K, inner, "position:absolute;left:0;top:0")


W, H = SIZES["wide"][0] * K, SIZES["wide"][1] * K  # 408 × 273
TW, TH = SIZES["tall"][0] * K, SIZES["tall"][1] * K  # 283.5 × 441
SW, SH = SIZES["score"][0] * K, SIZES["score"][1] * K  # 390 × 258


def cap(s, y=250, size=22, color=INK):
    return txt(W / 2, y, s, size, color, fam="Marker")


def wide(inner, caption="", ill=False):
    return page("wide", full("wide", inner + (cap(caption, 236 if ill else 250) if caption else "")), ill)


def tall(inner, title=""):
    t = f"<div class=t style='font-size:27px'>{title}</div>" if title else ""
    return page("tall", t + full("tall", inner))


def score(inner, ill=False):
    if ill:  # 底下留出 Illustration 一行
        inner = f"<g transform='translate({SW*0.03:.1f},0) scale(0.94)'>{inner}</g>"
    frame = f"<div style='position:absolute;inset:0;border:8px solid {INK};border-radius:6px'></div>"
    return page("score", full("score", inner) + frame, ill)


CL = lambda x, y, w=150, h=120, b=(), dim=False: chat(x, y, w, h, "Claude", CLAUDE_C, b, dim)
CX = lambda x, y, w=150, h=120, b=(), dim=False: chat(x, y, w, h, "Codex", CODEX_C, b, dim)
Y, G, PK = "#FCEBC4", "#D8EEEA", "#F9D9D0"

CARDS: dict[str, str] = {}

# 第 1 章 为什么要第二个模型
CARDS["vibe"] = wide(person(60, 110) + bubble(84, 34, 150, 44, "“build me an app”", 17)
                     + arrow(200, 130, 250, 130) + "<rect x='262' y='56' width='86' height='150' rx='14' fill='#fff'/>"
                     + "".join(f"<rect x='274' y='{82+i*28}' width='62' height='18' rx='4' fill='{[G, Y, PK, G][i]}' stroke-width='2'/>" for i in range(4)),
                     "one sentence, one app", ill=True)
CARDS["missed"] = wide(doc(40, 40, 150, 160, "plan.md", 0)
                       + "".join(check(56, 86 + i * 28, TEAL, 0.8) + f"<path d='M84 {88+i*28} L170 {88+i*28}' stroke-width='2.5'/>" for i in range(3))
                       + f"<rect x='52' y='166' width='126' height='22' rx='4' stroke='{CORAL}' stroke-dasharray='6 5'/>" + txt(115, 182, "empty input?", 15, CORAL)
                       + txt(290, 130, "?", 90, CORAL, fam="Marker"), "the case nobody handled", ill=True)
CARDS["bugloop"] = wide(bug(110, 110, 1.3) + curve_arrow(150, 90, 260, 90, -50) + txt(205, 50, "fix", 18, TEAL, fam="Marker")
                        + bug(300, 110, 1.3) + curve_arrow(260, 150, 150, 150, 50, CORAL) + txt(205, 205, "new bug", 18, CORAL, fam="Marker"),
                        "fix one, another appears")
TYPO = "<tspan>Teh plan:</tspan>"
CARDS["typo-self"] = wide(person(70, 100) + doc(150, 40, 170, 170, "", 0)
                          + "".join(txt(164, 76 + i * 26, l, 17, INK, "start") for i, l in enumerate(["Teh plan: ship the", "checkout page and", "the cart on Monday."]))
                          + txt(355, 80, "x3", 30, GREY, fam="Marker") + txt(355, 130, "OK?", 22, GREY, fam="Marker"), "your own eyes slide past it")
CARDS["typo-other"] = wide(doc(40, 40, 170, 170, "", 0)
                           + "".join(txt(54, 76 + i * 26, l, 17, INK, "start") for i, l in enumerate(["Teh plan: ship the", "checkout page and", "the cart on Monday."]))
                           + f"<ellipse cx='72' cy='70' rx='24' ry='15' stroke='{CORAL}' stroke-width='3.5'/>" + person(310, 110, 1.0, INK, arms="point")
                           + txt(320, 52, "1 sec", 24, CORAL, fam="Marker"), "someone else spots it fast")
CARDS["samebrain"] = wide("<circle cx='204' cy='92' r='44' fill='#F3D7CF'/><path d='M180 82 C190 64 214 64 222 82 C232 96 212 112 198 104' stroke-width='3'/>"
                          + doc(40, 70, 90, 110, "plan", 4) + curve_arrow(160, 90, 132, 110, -10, INK) + txt(110, 60, "writes", 17, INK, fam="Marker")
                          + doc(280, 70, 90, 110, "plan", 4) + curve_arrow(250, 90, 278, 110, -10, INK) + txt(300, 60, "checks", 17, INK, fam="Marker")
                          + txt(204, 168, "same assumptions", 16, GREY), "same brain, same blind spots")
CARDS["stick-claude"] = wide(CL(110, 40, 190, 160, [("r", 110, Y), ("l", 140, "#FBE3DC"), ("r", 80, Y), ("l", 150, "#FBE3DC")]), "first: stick with Claude", ill=True)
CARDS["switch-codex"] = wide(CL(26, 60, 140, 130, [("l", 100, "#FBE3DC"), ("l", 70, "#FBE3DC")], dim=True) + txt(96, 220, "seemed worse", 16, GREY)
                             + arrow(176, 125, 230, 125, INK, 4) + CX(242, 60, 140, 130, [("l", 100, G), ("l", 80, G)]), "then: switch to Codex", ill=True)
CARDS["both"] = wide(CL(30, 50, 150, 140, [("l", 100, "#FBE3DC"), ("l", 120, "#FBE3DC")]) + txt(204, 135, "+", 50, INK, fam="Marker")
                     + CX(228, 50, 150, 140, [("l", 100, G), ("l", 80, G)]), "why pick one? use both", ill=True)
# 成绩单（记分板卡）


def report(name, color, rows, note):
    s = f"<rect x='0' y='0' width='{SW}' height='{SH}' fill='{PALE}' stroke='none'/><rect x='40' y='26' width='310' height='196' rx='8' fill='#FFFDF6'/>"
    s += f"<rect x='40' y='26' width='310' height='38' rx='8' fill='{color}'/>" + txt(195, 52, f"{name} - report card", 19, "#fff", fam="Inter", weight="800")
    for i, (k, v, c) in enumerate(rows):
        s += txt(62, 98 + i * 36, k, 21, INK, "start") + txt(320, 98 + i * 36, v, 26, c, "end", "Marker")
    return s + txt(SW / 2, 246, note, 17, INK)


CARDS["sb-claude"] = score(report("Claude", CLAUDE_C, [("ideas, spark", "A", TEAL), ("gets what you mean", "A", TEAL), ("details", "C", CORAL)], "fun to work with, misses details"))
CARDS["sb-codex"] = score(report("Codex", CODEX_C, [("spark", "C", CORAL), ("details", "A", TEAL), ("complex logic", "A", TEAL)], "boring, but steady"))
CARDS["seat-codex"] = wide("<path d='M150 110 L150 200 M250 110 L250 200 M140 150 L260 150' stroke-width='5'/><rect x='140' y='60' width='120' height='60' rx='10' fill='" + KRAFT + "'/>"
                           + tag(200, 76, "REVIEWER", INK, 14) + tag(200, 160, "Codex", CODEX_C, 15), "the boring one reviews")
CARDS["flip-roles"] = wide(tag(110, 70, "REVIEWER: Codex", CODEX_C, 14) + tag(300, 160, "REVIEWER: Claude", CLAUDE_C, 14)
                           + curve_arrow(170, 100, 260, 150, -30) + curve_arrow(240, 170, 140, 110, 40, GREY)
                           + txt(80, 190, "Codex: cheaper", 17, GREY, "start"), "you can swap the roles")
CARDS["differently"] = wide(CL(20, 40, 150, 120, [("l", 100, "#FBE3DC")]) + magnifier(150, 150, 26, CORAL)
                            + CX(238, 40, 150, 120, [("l", 100, G)]) + magnifier(368, 150, 26, TEAL) + txt(204, 112, "≠", 40, INK, fam="Marker"),
                            "not again: differently")
# 第 2 章 人肉搬运
CARDS["carry1"] = wide(CL(12, 40, 128, 140, [("l", 90, "#FBE3DC"), ("l", 100, "#FBE3DC"), ("l", 70, "#FBE3DC")]) + CX(268, 40, 128, 140, [])
                       + person(204, 120, 0.95, arms="carry") + doc(212, 84, 38, 48, "", 3) + arrow(150, 212, 258, 212, CORAL, 4), "copy the plan into Codex", ill=True)
CARDS["carry2"] = wide(CL(12, 40, 128, 140, [("l", 90, "#FBE3DC")]) + CX(268, 40, 128, 140, [("l", 100, G), ("l", 80, G), ("l", 100, G)])
                       + f"<g transform='translate(408,0) scale(-1,1)'>{person(204, 120, 0.95, arms='carry')}</g>" + doc(158, 84, 38, 48, "", 3, color=G)
                       + arrow(258, 212, 150, 212, TEAL, 4), "carry the feedback back", ill=True)
CARDS["carry3"] = wide(CL(12, 40, 120, 140, []) + CX(276, 40, 120, 140, [])
                       + "".join(arrow(140, 70 + i * 30, 268, 70 + i * 30, CORAL, 3) if i % 2 == 0 else arrow(268, 70 + i * 30, 140, 70 + i * 30, TEAL, 3) for i in range(4))
                       + person(204, 168, 0.6) + txt(240, 168, "phew", 15, GREY), "round after round, by hand", ill=True)
CARDS["noab"] = wide("<rect x='40' y='40' width='140' height='150' rx='8' fill='#fff' stroke-dasharray='7 6'/><rect x='228' y='40' width='140' height='150' rx='8' fill='#fff' stroke-dasharray='7 6'/>"
                     + txt(110, 70, "with review", 17) + txt(298, 70, "without", 17) + txt(110, 145, "?", 50, GREY, fam="Marker") + txt(298, 145, "?", 50, GREY, fam="Marker"),
                     "no proper side-by-side test")
CARDS["organized"] = wide("".join(f"<rect x='{60+(i%3)*104}' y='{50+(i//3)*76}' width='88' height='60' rx='6' fill='{[Y, G, PK][i%3]}'/>" + f"<path d='M{72+(i%3)*104} {72+(i//3)*76} L{132+(i%3)*104} {72+(i//3)*76} M{72+(i%3)*104} {88+(i//3)*76} L{116+(i%3)*104} {88+(i//3)*76}' stroke-width='2.5'/>" for i in range(6)),
                          "better-organized code")
CARDS["fewerbugs"] = wide(txt(110, 60, "before", 18, GREY, fam="Marker") + "".join(bug(48 + i * 44, 110, 0.65) for i in range(4))
                          + txt(300, 60, "after", 18, GREY, fam="Marker") + bug(300, 110, 0.65) + arrow(200, 110, 250, 110)
                          + txt(W / 2, 192, "(how it felt)", 17, GREY), "fixing bugs far less often")
CARDS["onetask"] = wide(person(120, 100) + doc(180, 60, 90, 120, "plan", 5) + txt(320, 120, "ok", 30, TEAL, fam="Marker"), "one task: slow, but fine")
CARDS["worktrees"] = wide(folder(160, 30, 1.0, "app") + "<path d='M202 95 L202 120 M90 120 L314 120 M90 120 L90 140 M202 120 L202 140 M314 120 L314 140' stroke-width='3'/>"
                          + folder(50, 140, 0.95, "A") + folder(162, 140, 0.95, "B") + folder(274, 140, 0.95, "C"), "same project, separate folders")
CARDS["pileup"] = wide("".join(doc(30 + i * 34, 50 + i * 12, 80, 104, f"plan {i+1}", 4) for i in range(4))
                       + person(300, 96, 1.0, arms="up") + clock(360, 60, 24, 4, 9) + txt(300, 210, "one person", 17, GREY), "everything waits on you")
CARDS["sb-skip"] = score(f"<rect x='0' y='0' width='{SW}' height='{SH}' fill='{PALE}' stroke='none'/>" + doc(60, 40, 120, 150, "small plan", 4)
                         + bubble(200, 50, 160, 50, "“probably fine”", 18) + clock(280, 160, 30, 0, 1) + txt(SW / 2, 240, "skip it: saves 5 minutes", 19))
CARDS["sb-cleanup"] = score(f"<rect x='0' y='0' width='{SW}' height='{SH}' fill='{PK}' stroke='none'/>" + "".join(bug(70 + (i % 3) * 60, 70 + (i // 3) * 70, 0.8) for i in range(6))
                            + clock(300, 110, 40, 2, 0) + txt(SW / 2, 240, "clean up later: 1-2 hours", 19))
# 第 3 章 出版社（三角色）
CARDS["role-author"] = wide(person(120, 80, 1.1, arms="point") + "<rect x='160' y='150' width='200' height='16' fill='" + KRAFT + "'/>" + doc(190, 60, 120, 88, "manuscript", 3) + pen(300, 130),
                            "the author writes")
CARDS["role-gate"] = wide(door(240, 60, 80, 150) + guard(170, 110, 1.15, "point") + "<path d='M40 210 L380 210' stroke-width='3'/>", "a gatekeeper at the door")
CARDS["nostamp"] = wide(door(280, 60, 80, 150) + guard(240, 110, 1.0, "up") + doc(60, 80, 100, 120, "manuscript", 4) + arrow(170, 140, 220, 140, INK, 3, "6 6")
                        + cross(200, 140, CORAL, 16) + txt(110, 60, "no stamp?", 18, CORAL, fam="Marker"), "no stamp, it stays inside")
CARDS["raise"] = wide(doc(60, 40, 140, 170, "manuscript", 7) + "".join(f"<circle cx='{220}' cy='{86+i*34}' r='12' fill='{CORAL}' stroke-width='2'/>" + txt(220, 92 + i * 34, str(i + 1), 15, "#fff", fam="Inter", weight="800") for i in range(3))
                      + person(320, 100, 1.0, arms="point") + pen(270, 90), "the reviewer raises problems")
CARDS["argue"] = wide(person(70, 120) + person(340, 120) + bubble(100, 40, 110, 40, "fixed", 18) + bubble(100, 100, 130, 40, "here's why", 17)
                      + bubble(230, 70, 100, 40, "ok", 18, "br"), "fix it, or argue back")
CARDS["stamp"] = wide(doc(140, 40, 130, 170, "manuscript", 7) + stamp(250, 160, 38) + person(70, 110, 1.0, arms="cheer") + person(340, 110, 1.0, arms="cheer"),
                      "both agree, then the stamp")
CARDS["real-claude"] = wide(person(140, 90, 1.1, arms="point") + doc(200, 60, 100, 120, "plan.md", 5) + tag(150, 196, "Claude", CLAUDE_C, 18), "author = Claude")
CARDS["real-codex"] = wide(person(300, 90, 1.1, arms="point") + doc(110, 60, 110, 140, "plan.md", 6) + pen(240, 100)
                           + "".join(f"<circle cx='{120+i*0}' cy='{100+i*30}' r='3' fill='{CORAL}' stroke='{CORAL}'/>" for i in range(3)) + tag(300, 196, "Codex", CODEX_C, 18), "reviewer = Codex")
CARDS["real-hook"] = wide(door(260, 50, 80, 150) + guard(190, 100, 1.1, "point") + octagon(90, 100, 34) + tag(190, 196, "Stop Hook", MUSTARD, 17), "gatekeeper = Stop Hook")
# 第 4 章 门卫
CARDS["trystop"] = wide(CL(40, 30, 220, 170, [("l", "Plan written. Done!", "#FBE3DC"), ("l", 120, "#FBE3DC")])
                        + "<rect x='280' y='120' width='100' height='44' rx='10' fill='#fff'/>" + txt(330, 148, "end turn", 17, INK, fam="Inter", weight="800")
                        + arrow(250, 150, 274, 146, CORAL, 4), "Claude tries to end its turn", ill=True)
CARDS["letend"] = wide(CL(30, 40, 160, 130, [("l", 100, "#FBE3DC")]) + arrow(200, 105, 260, 105) + person(320, 90, 1.1) + txt(320, 200, "you", 22, INK, fam="Marker"),
                       "1: let the turn end", ill=True)
CARDS["keepgoing"] = wide(octagon(60, 100, 34, "HOOK") + arrow(100, 100, 140, 100, CORAL, 4)
                          + "<rect x='150' y='60' width='220' height='80' rx='8' fill='#FFE45C' stroke-width='2.5'/>" + txt(260, 94, "Don't stop yet.", 20, INK, fam="Marker") + txt(260, 124, "Run the review.", 20, INK, fam="Marker")
                          + arrow(260, 150, 260, 190) + tag(260, 196, "Claude keeps working", CLAUDE_C, 13), "2: block it, send a message", ill=True)
CARDS["chk-plan"] = wide(doc(140, 30, 130, 170, "impl-plan.md", 7) + txt(80, 110, "1", 60, MUSTARD, fam="Marker") + txt(330, 110, "?", 60, INK, fam="Marker"),
                         "a plan written this turn?")
CARDS["chk-marker"] = wide(doc(70, 20, 170, 190, "plan.md", 8, marker=True) + magnifier(250, 180, 40, CORAL) + txt(340, 80, "2", 60, MUSTARD, fam="Marker"),
                           "the marker at the very end?")
CARDS["chk-review"] = wide(doc(30, 40, 110, 150, "plan.md", 7) + f"<rect x='36' y='166' width='98' height='17' rx='3' stroke='{CORAL}' stroke-dasharray='5 4'/>" + cross(85, 175, CORAL, 7)
                           + arrow(150, 115, 200, 115) + "<rect x='210' y='70' width='170' height='90' rx='8' fill='#FFE45C' stroke-width='2.5'/>"
                           + txt(295, 106, "run the Codex", 19, INK, fam="Marker") + txt(295, 136, "review skill", 19, INK, fam="Marker") + txt(370, 60, "3", 40, MUSTARD, fam="Marker"),
                           "no marker: go get reviewed")
CARDS["hook-only"] = wide(octagon(130, 110, 50) + "<g transform='translate(260,110)'>" + pen(0, 0, GREY, 30) + "</g>" + cross(262, 100, CORAL, 26),
                          "it blocks. it doesn't review.")
CARDS["link"] = wide(octagon(60, 110, 32, "HOOK") + "<rect x='300' y='70' width='90' height='80' rx='8' fill='#fff'/>" + txt(345, 108, "skill", 22, INK, fam="Marker") + txt(345, 134, "(review)", 15, GREY)
                     + "<path d='M96 110 L140 110 M268 110 L298 110' stroke-width='3' stroke-dasharray='6 5'/>"
                     + f"<rect x='144' y='96' width='122' height='28' rx='4' fill='#D8EEEA' stroke='{TEAL}' stroke-width='2.5'/>" + mono(152, 115, "&lt;!-- approved --&gt;", 11, TEAL)
                     + txt(205, 170, "the only link", 18, TEAL, fam="Marker"), "hook trusts only the marker")
CARDS["split"] = wide("<rect x='40' y='50' width='140' height='110' rx='10' fill='#fff'/><rect x='228' y='50' width='140' height='110' rx='10' fill='#fff'/>"
                      + octagon(110, 92, 24, "HOOK") + txt(110, 146, "blocking", 18) + txt(298, 98, "skill", 24, INK, fam="Marker") + txt(298, 146, "review method", 17)
                      + txt(110, 196, "fix here", 17, CORAL, fam="Marker") + txt(298, 196, "or here", 17, CORAL, fam="Marker"),
                      "fix each part on its own")
# 第 5 章 审稿循环
CARDS["cli-send"] = wide(terminal(30, 50, 230, 110, [("$ send plan.md", "#FFE45C"), ("  to: Codex", "#BFE3DC"), ("  mode: read-only", "#BFE3DC"), ("waiting...", "#9A9A9A")])
                         + arrow(268, 105, 300, 105) + CX(306, 60, 90, 90, []), "sent from the command line", ill=True)
CARDS["readonly"] = wide(doc(140, 30, 130, 170, "plan.md", 7) + "<g transform='translate(80,90)'><path d='M-30 0 Q0 -26 30 0 Q0 26 -30 0 Z' fill='#fff'/><circle r='9' fill='" + TEAL + "'/></g>"
                         + "<g transform='translate(330,100)'><rect x='-20' y='0' width='40' height='32' rx='5' fill='" + CORAL + "'/><path d='M-12 0 L-12 -10 C-12 -26 12 -26 12 -10 L12 0'/></g>"
                         + txt(80, 140, "read", 18, TEAL, fam="Marker") + txt(330, 160, "no edits", 18, CORAL, fam="Marker"), "Codex can read, not change")
CARDS["prompt"] = wide("<rect x='30' y='40' width='348' height='140' rx='10' fill='#FFFDF6'/>" + mono(48, 70, "PROMPT", 12, GREY)
                       + txt(48, 108, "“You are peer-reviewing", 23, INK, "start", "Marker") + txt(48, 144, "a spec or plan document.”", 23, INK, "start", "Marker"),
                       "how the prompt opens")
CARDS["l-stop"] = wide(CL(30, 40, 200, 150, [("l", "Plan done.", "#FBE3DC"), ("l", 140, "#FBE3DC")]) + doc(260, 50, 100, 130, "plan.md", 6) + txt(310, 210, "stop?", 20, CORAL, fam="Marker"),
                       "plan finished, tries to stop", ill=True)
CARDS["l-block"] = wide(doc(40, 30, 120, 170, "plan.md", 7) + f"<rect x='46' y='176' width='108' height='17' rx='3' stroke='{CORAL}' stroke-dasharray='5 4'/>"
                        + magnifier(170, 170, 26, INK) + octagon(300, 110, 50), "no marker: blocked")
CARDS["l-call"] = wide(CL(20, 50, 150, 130, [("l", "Review this?", "#FBE3DC")]) + arrow(180, 115, 230, 115, INK, 4) + doc(186, 70, 34, 40, "", 2)
                       + CX(238, 50, 150, 130, [("l", 110, G)]), "Claude calls in Codex", ill=True)
CARDS["l-fix"] = wide(CL(14, 36, 186, 176, [("r", "Fixed #1 and #2", "#FBE3DC"), ("r", "Keeping #3: why...", "#FBE3DC")])
                      + CX(208, 36, 186, 176, [("l", "#1 #2 #3", G), ("l", "Fine on #3.", G)]), "fix it, or explain why not", ill=True)
CARDS["l-approve"] = wide(CX(60, 30, 290, 180, [("l", "Re-checked every fix.", G), ("l", "Plan approved.", G)]) + stamp(300, 160, 40), "until Codex approves", ill=True)
CARDS["l-marker"] = wide(doc(40, 20, 150, 190, "plan.md", 7, marker=True) + pen(200, 190, TEAL, 40) + door(290, 60, 70, 140, True) + arrow(220, 130, 280, 130, TEAL, 4),
                         "add the marker, then stop")
CARDS["sb-rounds"] = score(f"<rect x='0' y='0' width='{SW}' height='{SH}' fill='{PALE}' stroke='none'/>"
                           + "".join(bubble(30 + i * 118, 50 + (i % 2) * 30, 100, 44, f"round {i+1}", 17) for i in range(3)) + cross(195, 170, CORAL, 30)
                           + txt(SW / 2, 240, "we talked for 3 rounds", 19), ill=True)
CARDS["sb-agree"] = score(f"<rect x='0' y='0' width='{SW}' height='{SH}' fill='{G}' stroke='none'/>" + tag(110, 50, "Claude", CLAUDE_C, 18) + tag(280, 50, "Codex", CODEX_C, 18)
                          + check(90, 110, TEAL, 1.5) + check(260, 110, TEAL, 1.5) + handshake(195, 160, 1.1) + txt(SW / 2, 240, "both actually agree", 19), ill=True)
CARDS["convinced"] = wide(CX(60, 40, 290, 160, [("l", "#3: convinced.", G), ("l", "Your reason holds.", G), ("l", "Resolved.", G)]), "convinced, and says so", ill=True)
CARDS["holds"] = wide(CX(60, 40, 290, 160, [("l", "#3: still disagree.", "#FBE3DC"), ("l", "I need: a lock on stock", "#FBE3DC"), ("l", "before this can pass.", "#FBE3DC")]),
                      "holds its ground, says why", ill=True)
CARDS["exit"] = wide("<path d='M20 210 L388 210' stroke-width='3'/>" + door(40, 80, 64, 130) + door(170, 80, 64, 130) + door(300, 60, 74, 150, True, G)
                     + cross(72, 140, CORAL, 22) + cross(202, 140, CORAL, 22) + txt(72, 70, "3 rounds", 15, GREY) + txt(202, 70, "nodding", 15, GREY)
                     + tag(337, 30, "AGREEMENT", TEAL, 14), "the only way out")
# 第 6 章 第二轮是验收
CARDS["alwaysfind"] = wide(doc(70, 30, 140, 180, "good plan", 8) + check(170, 60, TEAL) + magnifier(280, 100, 40, CORAL) + txt(300, 200, "found 2!", 20, CORAL, fam="Marker"),
                           "a good plan still gets 'problems'", ill=True)
CARDS["nocontext"] = wide(doc(60, 30, 150, 180, "plan.md", 0) + txt(76, 80, "cache off:", 18, INK, "start") + txt(76, 106, "on purpose", 18, TEAL, "start", "Marker")
                          + bug(290, 90, 1.2) + "<path d='M260 60 L340 130' stroke='" + CORAL + "' stroke-width='5'/>" + txt(300, 180, "\"bug!\"", 22, CORAL, fam="Marker"),
                          "flags a deliberate choice", ill=True)
CARDS["overeng"] = wide("<rect x='186' y='170' width='36' height='30' fill='" + Y + "'/>"
                        + "".join(f"<rect x='{140-i*8}' y='{150-i*26}' width='{128+i*16}' height='20' fill='#fff' stroke-width='2.5'/>" for i in range(5))
                        + "<path d='M40 205 L370 205' stroke-width='3'/>" + txt(320, 200, "tiny feature", 15, GREY), "pushed into over-engineering")
CARDS["please"] = wide(robot(110, 110, 1.4) + bubble(180, 50, 190, 50, "Happy to help!", 19) + "<rect x='190' y='140' width='60' height='50' fill='" + PK + "'/><path d='M220 140 L220 190 M190 160 L250 160'/>",
                       "models want to please")
CARDS["askfind"] = wide(person(60, 100) + bubble(90, 40, 140, 44, "review this?", 17) + robot(300, 120, 1.2) + arrow(150, 150, 250, 150), "asked for a review...")
CARDS["flaws"] = wide(robot(80, 110, 1.2) + "".join(bubble(160 + (i % 2) * 110, 30 + i * 44, 100, 34, f"flaw #{i+1}", 15) for i in range(4)), "...it makes sure to find some")
CARDS["sb-newchat"] = score(f"<rect x='0' y='0' width='{SW}' height='{SH}' fill='{PK}' stroke='none'/>"
                            + "".join(CX(20 + i * 122, 30 + i * 14, 110, 120, [("l", 80, G), ("l", 60, G), ("l", 90, G)]) for i in range(3))
                            + txt(SW / 2, 228, "new chat every round: new nitpicks", 17), ill=True)
CARDS["sb-samechat"] = score(f"<rect x='0' y='0' width='{SW}' height='{SH}' fill='{G}' stroke='none'/>"
                             + CX(60, 20, 270, 190, [("l", "R1: #1 #2 #3", G), ("r", "fixed", "#FBE3DC"), ("l", "R2: fixed right", G), ("l", "Agreed.", G)])
                             + txt(SW / 2, 238, "one chat: follows up, then ends", 17), ill=True)
CARDS["r1"] = wide(CX(40, 30, 330, 180, [("l", "Round 1: main problems", G), ("l", "#1 stock check missing", G), ("l", "#2 wrong field names", G), ("l", "#3 no error state", G)]),
                   "round 1: all at once", ill=True)
CARDS["r2"] = wide(CX(40, 30, 330, 180, [("l", "Round 2: re-check", G), ("l", "#1 fixed, and fixed right", G), ("l", "#2 fixed, and fixed right", G), ("l", "#3 fixed, and fixed right", G)]),
                   "round 2: checks the fixes", ill=True)
CARDS["agree"] = wide(tag(110, 60, "Claude", CLAUDE_C, 18) + tag(300, 60, "Codex", CODEX_C, 18) + handshake(205, 140, 1.4), "then, agreement")
CARDS["slip"] = wide("".join(f"<path d='M{40+i*40} 60 L{40+i*40} 180' stroke-width='2'/>" for i in range(9)) + "".join(f"<path d='M40 {60+i*30} L360 {60+i*30}' stroke-width='2'/>" for i in range(5))
                     + "<rect x='202' y='92' width='36' height='56' fill='" + PALE + "' stroke='none'/>" + bug(220, 200, 0.9) + arrow(220, 100, 220, 170, CORAL, 3, "5 5"),
                     "a round-1 miss can slip through")
CARDS["eighty"] = wide("<circle cx='150' cy='120' r='70' stroke='#E5DCC8' stroke-width='22'/>"
                       + f"<path d='M150 50 A70 70 0 1 1 83.4 98.4' stroke='{TEAL}' stroke-width='22' stroke-linecap='butt'/>" + txt(150, 134, "~80%", 36, INK, fam="Marker")
                       + txt(320, 110, "handled", 22, TEAL, fam="Marker") + txt(320, 140, "(their estimate)", 15, GREY), "most problems, caught")
CARDS["catchonce"] = wide("<circle cx='200' cy='115' r='80' fill='#fff'/><circle cx='200' cy='115' r='52' fill='" + PK + "'/><circle cx='200' cy='115' r='22' fill='" + CORAL + "'/>"
                          + arrow(340, 40, 212, 108, INK, 4) + txt(330, 200, "x1", 28, CORAL, fam="Marker"), "catch what matters, once")
CARDS["max3"] = wide("".join(f"<rect x='{60+i*100}' y='70' width='84' height='84' rx='10' fill='{Y}'/>" + txt(102 + i * 100, 130, str(i + 1), 46, INK, fam="Marker") for i in range(3))
                     + tag(204, 176, "MAX", CORAL, 18), "version 1: 3 rounds, max")
CARDS["fakepass"] = wide(doc(50, 40, 120, 160, "plan.md", 7) + bug(100, 150, 0.6) + bug(140, 110, 0.5) + stamp(150, 70, 30, "OK!", MUSTARD)
                         + person(300, 100, 1.1, arms="cheer") + txt(300, 210, "round 3: done!", 18, CORAL, fam="Marker"), "waved through to finish", ill=True)
CARDS["only-agree"] = wide("<path d='M60 210 L350 210' stroke-width='3'/>" + door(160, 60, 90, 150, True, G) + tag(205, 22, "AGREEMENT", TEAL, 17) + arrow(70, 140, 150, 140, TEAL, 5),
                           "one standard left")
# 第 7 章 能抓到什么
CHK = "checkout-plan.md"
CARDS["checkout-plan"] = wide(doc(70, 20, 270, 200, CHK, 0)
                              + "".join(txt(88, 64 + i * 30, l, 17, INK, "start") for i, l in enumerate(["- cart and payment", "- order confirmation", "- must never oversell", "- emails and receipts"]))
                              + check(300, 70, TEAL), "looks polished", ill=True)
CARDS["oversell"] = wide(doc(70, 20, 270, 200, CHK, 0) + "<rect x='84' y='108' width='200' height='26' fill='#FFE45C' stroke='none'/>"
                         + "".join(txt(88, 64 + i * 30, l, 17, INK, "start") for i, l in enumerate(["- cart and payment", "- order confirmation", "- must never oversell", "- emails and receipts"])),
                         "1 item can't go to 2 buyers", ill=True)
CARDS["twobuyers"] = wide("<rect x='170' y='60' width='70' height='60' fill='" + KRAFT + "'/>" + txt(205, 150, "1 left", 20, CORAL, fam="Marker")
                          + person(60, 100) + person(350, 100) + tag(100, 60, "Buy", CORAL, 14) + tag(310, 60, "Buy", CORAL, 14) + txt(205, 196, "same instant", 18, GREY), "two buyers, one item", ill=True)
CARDS["rushed"] = wide(doc(40, 30, 150, 180, "plan-b.md", 7) + bubble(210, 50, 180, 70, "", 16) + txt(300, 80, "\"I rushed this.", 17) + txt(300, 104, "Went from memory.\"", 17)
                       + tag(300, 150, "Claude", CLAUDE_C, 16), "a plan from memory", ill=True)
CARDS["tenerrors"] = wide(CX(40, 16, 330, 190, []) + "".join(f"<circle cx='{80+(i%5)*62}' cy='{90+(i//5)*70}' r='22' fill='{PK}' stroke='{CORAL}'/>" + txt(80 + (i % 5) * 62, 98 + (i // 5) * 70, str(i + 1), 20, CORAL, fam="Marker") for i in range(10)),
                          "round 1: ten errors", ill=True)
CARDS["fields"] = wide("<rect x='20' y='30' width='180' height='150' rx='8' fill='#FFFDF6'/><rect x='208' y='30' width='180' height='150' rx='8' fill='#FFFDF6'/>"
                       + mono(32, 52, "the plan", 12, GREY) + mono(220, 52, "the real code", 12, GREY)
                       + mono(32, 84, "start_seconds?", 13.5, CORAL) + mono(32, 108, "end_seconds?", 13.5, CORAL) + mono(32, 140, "(optional)", 12, GREY)
                       + mono(220, 84, "start_sec = 0", 13.5, TEAL) + mono(220, 108, "end_sec = 0", 13.5, TEAL) + mono(220, 140, "(default 0)", 12, GREY)
                       + txt(W / 2, 210, "Segment", 20, INK, fam="Inter", weight="800"), "", ill=True)
# 第 8 章 Harness
CARDS["harness"] = wide("<rect x='110' y='30' width='190' height='170' rx='16' stroke-dasharray='8 6'/>" + robot(205, 110, 1.1)
                        + tag(110, 40, "limits", INK, 14) + tag(300, 100, "process", MUSTARD, 14) + tag(110, 170, "tools", TEAL, 14), "the world around your AI")
CARDS["office"] = wide("<rect x='40' y='130' width='140' height='50' rx='12' fill='" + PK + "'/><rect x='40' y='110' width='28' height='70' rx='8' fill='" + PK + "'/><rect x='152' y='110' width='28' height='70' rx='8' fill='" + PK + "'/>"
                       + "<rect x='240' y='70' width='120' height='110' fill='#fff'/><path d='M240 110 L360 110 M240 145 L360 145'/>"
                       + "".join(f"<circle cx='{260+i*28}' cy='92' r='8' fill='{[CORAL, MUSTARD, TEAL, CORAL][i]}' stroke-width='2'/>" for i in range(4))
                       + "<path d='M20 180 L388 180' stroke-width='3'/>" + txt(110, 100, "break room", 15, GREY) + txt(300, 60, "snacks", 15, GREY), "a comfy office, so people work better")
CARDS["agentoffice"] = wide("<rect x='40' y='40' width='328' height='150' rx='12' fill='#fff' stroke-dasharray='8 6'/>" + robot(204, 110, 1.0)
                            + octagon(90, 100, 22, "HOOK") + "<rect x='290' y='70' width='50' height='64' fill='" + Y + "'/>" + txt(315, 108, "skill", 14, INK, fam="Marker")
                            + f"<rect x='150' y='160' width='110' height='18' rx='3' fill='#D8EEEA' stroke='{TEAL}' stroke-width='2'/>" + mono(156, 174, "&lt;!-- marker --&gt;", 10, TEAL),
                            "the same, built for an agent")
CARDS["p-hook"] = wide(octagon(130, 110, 54) + guard(290, 100, 1.2, "point"), "the hook: enforcement")
CARDS["p-skill"] = wide("<path d='M100 50 L200 66 L300 50 L300 190 L200 206 L100 190 Z' fill='#fff'/><path d='M200 66 L200 206'/>"
                        + "".join(f"<path d='M{118} {90+i*24} L{184} {94+i*24} M{216} {94+i*24} L{282} {90+i*24}' stroke-width='2.5'/>" for i in range(4)), "the skill: the method")
CARDS["p-marker"] = wide(handshake(204, 90, 1.6) + f"<rect x='120' y='150' width='170' height='30' rx='4' fill='#D8EEEA' stroke='{TEAL}' stroke-width='2.5'/>" + mono(132, 171, "&lt;!-- approved --&gt;", 14, TEAL),
                         "the marker: the handshake")
CARDS["annoying"] = wide("<rect x='60' y='70' width='120' height='70' rx='10' fill='#fff'/>" + txt(120, 112, "copy", 24, INK, fam="Marker") + arrow(186, 105, 220, 105)
                         + "<rect x='228' y='70' width='120' height='70' rx='10' fill='#fff'/>" + txt(288, 112, "paste", 24, INK, fam="Marker")
                         + f"<path d='M40 105 L370 105' stroke='{CORAL}' stroke-width='6'/>", "remove one annoying step")
CARDS["nocopy"] = wide(CL(14, 40, 130, 140, []) + CX(264, 40, 130, 140, []) + person(204, 110, 0.9, arms="carry") + cross(204, 120, CORAL, 34)
                       + arrow(150, 200, 258, 200, TEAL, 4) + arrow(258, 216, 150, 216, TEAL, 4), "no more copying feedback", ill=True)
CARDS["whypass"] = wide("<rect x='40' y='60' width='200' height='120' rx='10' fill='#fff'/>" + "".join(f"<rect x='{56+i*60}' y='90' width='48' height='60' rx='6' fill='{[Y, G, PK][i]}' stroke-width='2.5'/>" for i in range(3))
                        + "<path d='M60 180 L80 180 M118 180 L140 180' stroke-width='3'/>" + bug(98, 200, 0.6) + magnifier(300, 100, 40, CORAL)
                        + txt(320, 200, "why?", 24, CORAL, fam="Marker"), "why did my system let it through?")
CARDS["noreviewer"] = wide(person(110, 90, 1.1) + "<rect x='60' y='170' width='290' height='14' fill='" + KRAFT + "'/>"
                           + "<path d='M270 110 L270 170 M330 110 L330 170 M262 140 L338 140' stroke-width='4' stroke='" + GREY + "'/><rect x='262' y='80' width='76' height='36' rx='8' stroke='" + GREY + "' stroke-dasharray='6 5'/>",
                           "no coworker, no gatekeeper")
CARDS["systemcw"] = wide(octagon(110, 100, 44) + guard(220, 90, 1.1, "point") + clock(330, 80, 32, 12, 0) + txt(330, 150, "24/7", 24, TEAL, fam="Marker"),
                         "never tired, never slacks off")
CARDS["team"] = wide(person(204, 90, 1.1, arms="cheer") + octagon(80, 70, 26, "HOOK") + tag(80, 150, "review", CODEX_C, 14)
                     + "<rect x='300' y='50' width='60' height='60' fill='" + Y + "'/>" + txt(330, 86, "skill", 15, INK, fam="Marker") + tag(330, 150, "marker", TEAL, 14),
                     "one person, a team's checks")
# 收尾
CARDS["e-hook"] = wide(doc(50, 30, 130, 180, "plan.md", 7, marker=True) + magnifier(170, 180, 26, INK) + octagon(300, 110, 46, "HOOK") + txt(300, 200, "marker?", 20, INK, fam="Marker"),
                       "check 1: hook looks for the marker")
CARDS["e-convo"] = wide(CX(70, 20, 270, 200, [("l", "R1: main problems", G), ("r", "fixed", "#FBE3DC"), ("l", "R2: fixed right", G), ("r", "thanks", "#FBE3DC"), ("l", "Agreed.", G)]),
                        "check 2: one conversation", ill=True)
CARDS["e-exit"] = wide("<path d='M60 210 L350 210' stroke-width='3'/>" + door(160, 60, 90, 150, True, G) + tag(205, 22, "AGREEMENT", TEAL, 17) + txt(320, 150, "only", 22, CORAL, fam="Marker") + txt(320, 176, "way out", 22, CORAL, fam="Marker"),
                       "check 3: agreement is the exit")
# 收尾扇形回顾卡（竖卡）
CARDS["r-typo"] = tall(doc(50, 110, 180, 200, "", 0) + txt(70, 160, "Teh plan", 26, INK, "start") + f"<ellipse cx='98' cy='152' rx='34' ry='20' stroke='{CORAL}' stroke-width='4'/>"
                       + txt(TW / 2, 380, "fresh eyes", 30, fam="Marker"), "1")
CARDS["r-bridge"] = tall(CL(20, 100, 110, 110) + CX(154, 100, 110, 110) + person(142, 290, 1.0, arms="carry") + cross(142, 300, CORAL, 30)
                         + txt(TW / 2, 410, "no human bridge", 28, fam="Marker"), "2")
CARDS["r-roles"] = tall(tag(TW / 2, 110, "author: Claude", CLAUDE_C, 18) + tag(TW / 2, 170, "reviewer: Codex", CODEX_C, 18) + tag(TW / 2, 230, "gate: Stop Hook", MUSTARD, 18)
                        + octagon(TW / 2, 320, 40) + txt(TW / 2, 410, "three roles", 30, fam="Marker"), "3")
CARDS["r-loop"] = tall("<circle cx='142' cy='220' r='80' stroke-width='5'/>" + arrow(214, 190, 222, 212, INK, 5) + tag(142, 132, "Claude", CLAUDE_C, 16) + tag(142, 292, "Codex", CODEX_C, 16)
                       + txt(142, 228, "one chat", 22, TEAL, fam="Marker") + txt(TW / 2, 400, "review loop", 30, fam="Marker"), "4")
CARDS["r-agree"] = tall(door(92, 140, 100, 190, True, G) + tag(TW / 2, 100, "AGREEMENT", TEAL, 18) + txt(TW / 2, 400, "the only exit", 30, fam="Marker"), "5")
# 示意钩子网页（模板 5 的 mockup 由 make_props 画，这里不画）


def shoot(name: str, html: str) -> None:
    kind = "tall" if name.startswith("r-") else "score" if name.startswith("sb-") else "wide"
    w, h = SIZES[kind]
    TMP.mkdir(parents=True, exist_ok=True)
    src = Path(tempfile.mkdtemp(dir=TMP)) / "card.html"
    src.write_text(html, encoding="utf-8")
    out = OUT / f"{name}.png"
    cmd = [chrome(), "--headless", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files", "--force-device-scale-factor=2",
           f"--window-size={int(w*K)},{int(h*K)}", "--virtual-time-budget=1500", f"--screenshot={out}", f"file://{src}"]
    subprocess.run(cmd, check=True, capture_output=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    if not Path("/Volumes/MySSD").is_dir():
        sys.exit("MySSD 未挂载")
    OUT.mkdir(parents=True, exist_ok=True)
    names = [n for n in CARDS if not a.only or n in a.only.split(",")]
    for n in names:
        shoot(n, CARDS[n])
    print(f"做好 {len(names)} 张，放在 {OUT}")


if __name__ == "__main__":
    main()
