"""第四期示意图卡：按审稿内容用 HTML 画成小卡，无头浏览器截图成 PNG，供快轨模板的 images 引用。

    RAYCHUI_MEDIA_ROOT=… python3 -I make_cards.py [--only name,name]

写到素材根 episodes/04-tools-unused/cards/<名>.png。卡的尺寸：横卡 816×546（步骤卡 272×182 的 3 倍），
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
OUT = MEDIA / "episodes/04-tools-unused/cards"
TMP = Path(os.environ.get("RAYCHUI_TMP", "/Volumes/MySSD/80-Runtime/tmp")) / "ep04-cards"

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
.ill{{position:absolute;right:6px;top:4px;font-family:Hand;font-size:13px;color:#7A7166;background:{PAPER};padding:0 6px;border-radius:4px;z-index:9}}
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
def svg(w, h, inner, style=""):
    return f"<svg width='{w}' height='{h}' viewBox='0 0 {w} {h}' style='{style}' fill='none' stroke='{INK}' stroke-width='3' stroke-linecap='round' stroke-linejoin='round'>{inner}</svg>"


def agent(x, y, s=1.0, color=CORAL):
    """编程 Agent：圆角框里一个 >_ """
    return (f"<g transform='translate({x},{y}) scale({s})'><rect x='0' y='0' width='60' height='52' rx='10' fill='#fff' stroke='{color}' stroke-width='4'/>"
            f"<path d='M14 18 L26 26 L14 34' stroke='{color}' stroke-width='4'/><path d='M30 36 L44 36' stroke='{color}' stroke-width='4'/></g>")


def chip(x, y, s=1.0):
    """模型：芯片加星"""
    legs = "".join(f"<path d='M{12+i*12} -8 L{12+i*12} 0 M{12+i*12} 48 L{12+i*12} 56 M-8 {12+i*12} L0 {12+i*12} M48 {12+i*12} L56 {12+i*12}'/>" for i in range(3))
    return (f"<g transform='translate({x},{y}) scale({s})'><rect x='0' y='0' width='48' height='48' rx='6' fill='#fff'/>{legs}"
            f"<path d='M24 10 L28 20 L38 21 L30 28 L33 38 L24 32 L15 38 L18 28 L10 21 L20 20 Z' fill='{MUSTARD}' stroke-width='2.5'/></g>")


def clip(x, y, w, h=26, color=TEAL, label=""):
    t = f"<text x='{x+w/2}' y='{y+h/2+6}' text-anchor='middle' font-family='Inter' font-weight='800' font-size='15' fill='#fff' stroke='none'>{label}</text>" if label else ""
    return f"<rect x='{x}' y='{y}' width='{w}' height='{h}' rx='4' fill='{color}' stroke-width='2.5'/>{t}"


def arrow(x1, y1, x2, y2, color=INK, w=3):
    import math
    a = math.atan2(y2 - y1, x2 - x1)
    hx1, hy1 = x2 - 12 * math.cos(a - 0.45), y2 - 12 * math.sin(a - 0.45)
    hx2, hy2 = x2 - 12 * math.cos(a + 0.45), y2 - 12 * math.sin(a + 0.45)
    return f"<path d='M{x1} {y1} L{x2} {y2} M{hx1:.1f} {hy1:.1f} L{x2} {y2} L{hx2:.1f} {hy2:.1f}' stroke='{color}' stroke-width='{w}'/>"


def txt(x, y, s, size=18, color=INK, anchor="middle", fam="Hand", weight="normal"):
    return f"<text x='{x}' y='{y}' text-anchor='{anchor}' font-family='{fam}' font-weight='{weight}' font-size='{size}' fill='{color}' stroke='none'>{s}</text>"


def robot(x, y, s=1.0):
    return (f"<g transform='translate({x},{y}) scale({s})'><rect x='0' y='0' width='56' height='44' rx='8' fill='#BFD3E6'/>"
            f"<circle cx='18' cy='20' r='5' fill='{INK}'/><circle cx='38' cy='20' r='5' fill='{INK}'/><path d='M28 0 L28 -12'/><circle cx='28' cy='-15' r='4' fill='{CORAL}'/>"
            f"<rect x='6' y='48' width='44' height='40' rx='6' fill='#BFD3E6'/><path d='M14 88 L14 104 M42 88 L42 104'/></g>")


def trophy(x, y, color=MUSTARD):
    return (f"<g transform='translate({x},{y})'><path d='M20 0 L80 0 L76 40 C72 62 28 62 24 40 Z' fill='{color}'/>"
            f"<path d='M20 8 C2 8 2 34 24 36 M80 8 C98 8 98 34 76 36'/><path d='M50 58 L50 78'/><rect x='28' y='78' width='44' height='14' rx='3' fill='{INK}'/></g>")


def code_lines(x, y, n=4, w=140, color=INK):
    return "".join(f"<path d='M{x} {y+i*16} L{x + w*(0.55+0.4*((i*37)%10)/10):.0f} {y+i*16}' stroke='{color}' stroke-width='3'/>" for i in range(n))


def timeline(x, y, w=300, captions=True):
    s = f"<rect x='{x}' y='{y}' width='{w}' height='{96 if captions else 64}' rx='8' fill='#fff'/>"
    s += txt(x + 10, y + 20, "timeline", 15, "#7A7166", "start")
    s += clip(x + 12, y + 30, w * 0.28) + clip(x + 18 + w * 0.28, y + 30, w * 0.22) + clip(x + 24 + w * 0.5, y + 30, w * 0.4)
    if captions:
        s += f"<rect x='{x+12}' y='{y+64}' width='{w*0.35}' height='16' rx='4' fill='{MUSTARD}' stroke-width='2'/>"
        s += f"<rect x='{x+24+w*0.45}' y='{y+64}' width='{w*0.3}' height='16' rx='4' fill='{MUSTARD}' stroke-width='2'/>"
    return s


def folder(x, y, s=1.0):
    return (f"<g transform='translate({x},{y}) scale({s})'><path d='M0 10 L0 70 L96 70 L96 18 L44 18 L36 6 L4 6 Z' fill='{KRAFT}'/>"
            f"<rect x='14' y='26' width='30' height='36' fill='#fff' stroke-width='2'/><rect x='52' y='26' width='30' height='36' fill='#fff' stroke-width='2'/>"
            f"{code_lines(18, 34, 3, 22)}{code_lines(56, 34, 3, 22)}</g>")


def editor(x, y, w=170, h=120, locked=False):
    s = f"<rect x='{x}' y='{y}' width='{w}' height='{h}' rx='10' fill='#fff'/>"
    s += f"<rect x='{x}' y='{y}' width='{w}' height='22' rx='10' fill='{INK}'/>" + txt(x + 10, y + 16, "editor · running", 13, "#fff", "start")
    s += clip(x + 10, y + 40, w * 0.3, 20) + clip(x + 14 + w * 0.3, y + 40, w * 0.25, 20) + clip(x + 18 + w * 0.55, y + 40, w * 0.36, 20)
    s += f"<rect x='{x+10}' y='{y+70}' width='{w*0.4}' height='12' rx='3' fill='{MUSTARD}' stroke-width='2'/>"
    if locked:
        s += f"<g transform='translate({x+w-46},{y+h-46})'><rect x='0' y='14' width='34' height='26' rx='4' fill='{CORAL}'/><path d='M7 14 L7 6 C7 -4 27 -4 27 6 L27 14'/></g>"
    return s


def check(x, y, color=TEAL):
    return f"<path d='M{x} {y} L{x+8} {y+9} L{x+22} {y-8}' stroke='{color}' stroke-width='5'/>"


def cross(x, y, color=CORAL, r=10):
    return f"<path d='M{x-r} {y-r} L{x+r} {y+r} M{x+r} {y-r} L{x-r} {y+r}' stroke='{color}' stroke-width='5'/>"


def full(kind, inner):
    w, h = SIZES[kind]
    return svg(w * K, h * K, inner, "position:absolute;left:0;top:0")


# ---------------- 卡片 ----------------
W, H = SIZES["wide"][0] * K, SIZES["wide"][1] * K  # 408 × 273
TW, TH = SIZES["tall"][0] * K, SIZES["tall"][1] * K  # 283.5 × 441
SW, SH = SIZES["score"][0] * K, SIZES["score"][1] * K  # 390 × 258


def wide(inner, ill=False, title=""):
    t = f"<div class=t>{title}</div>" if title else ""
    return page("wide", t + full("wide", inner), ill)


def tall(inner, ill=False, title=""):
    t = f"<div class=t style='font-size:27px'>{title}</div>" if title else ""
    return page("tall", t + full("tall", inner), ill)


def score(inner, ill=False):
    # 记分板卡要和示意网页小样一样醒目（make_props 要求亮度标准差 ≥ 55）：深色粗边框 + 深色底条
    frame = f"<div style='position:absolute;inset:0;border:8px solid {INK};border-radius:6px'></div>"
    strip = f"<div style='position:absolute;left:0;right:0;bottom:0;height:64px;background:{INK}'></div>"
    return page("score", full("score", inner) + frame, ill)


CARDS: dict[str, str] = {}
GREY = "#7A7166"


# ---------------- 第四期的版式小件（HTML） ----------------
def paper(inner: str, pad: str = "16px 18px", bg: str = "#FFFDF6", extra: str = "") -> str:
    return (f"<div style='position:absolute;inset:14px;background:{bg};border:2.5px solid {INK};border-radius:8px;"
            f"padding:{pad};color:{INK};{extra}'>{inner}</div>")


def hd(t: str, size: int = 30, color: str = INK, extra: str = "") -> str:
    return f"<div style='font-family:Marker;font-size:{size}px;line-height:1.05;color:{color};{extra}'>{t}</div>"


def ln(t: str, size: int = 18, color: str = INK, fam: str = "Hand", extra: str = "") -> str:
    f = "font-family:Inter;font-weight:600" if fam == "Inter" else "font-family:Menlo,monospace;font-weight:600" if fam == "mono" else "font-family:Hand"
    return f"<div style='{f};font-size:{size}px;line-height:1.3;color:{color};{extra}'>{t}</div>"


def hl(t: str, color: str = "#FFE45C") -> str:
    return f"<span style='background:linear-gradient(transparent 50%,{color} 50%)'>{t}</span>"


def tag(t: str, color: str = CORAL, size: int = 15) -> str:
    return (f"<span style='display:inline-block;font-family:Inter;font-weight:800;font-size:{size}px;color:#fff;background:{color};"
            f"border-radius:5px;padding:2px 8px;margin:2px 4px 2px 0'>{t}</span>")


def term(cmd: str, rows: str, title: str = "terminal") -> str:
    """浅色终端窗（不铺深色，V14）"""
    return (f"<div style='position:absolute;inset:14px;border:2.5px solid {INK};border-radius:8px;background:#F4EFE3;overflow:hidden'>"
            f"<div style='height:26px;background:#E2D9C6;display:flex;align-items:center;padding-left:10px;gap:7px'>"
            f"<i style='width:11px;height:11px;border-radius:50%;background:#FF5F57'></i><i style='width:11px;height:11px;border-radius:50%;background:#FEBC2E'></i>"
            f"<i style='width:11px;height:11px;border-radius:50%;background:#28C840'></i><span style='margin-left:10px;font:600 12px Inter;color:{GREY}'>{title}</span></div>"
            f"<div style='padding:12px 16px;font:600 16px/1.45 Menlo,monospace;color:{INK}'><div style='color:{TEAL}'>&gt; {cmd}</div>{rows}</div></div>")


def at(x, y, inner, w=None, extra=""):
    ws = f"width:{w}px;" if w else ""
    return f"<div style='position:absolute;left:{x}px;top:{y}px;{ws}{extra}'>{inner}</div>"


def capt(t: str, size: int = 26, y: int = 222) -> str:
    return f"<div style='position:absolute;left:0;right:0;top:{y}px;text-align:center;font-family:Marker;font-size:{size}px;color:{INK}'>{t}</div>"


# ---------------- 小图标（SVG 片段） ----------------
def book(x, y, color, h=40, w=12):
    return f"<rect x='{x}' y='{y-h}' width='{w}' height='{h}' rx='2' fill='{color}' stroke-width='2'/>"


def shelf(x, y, w=260, books=33, tools=True, s=1.0, pulled=None):
    """满配货架：上层一排手册（33 本），下层一排小工具和插头"""
    cols = [TEAL, MUSTARD, CORAL, KRAFT, "#BFD3E6"]
    g = f"<g transform='translate({x},{y}) scale({s})'><rect x='0' y='0' width='{w}' height='120' rx='6' fill='#F3E6CC'/>"
    g += f"<path d='M6 52 L{w-6} 52 M6 110 L{w-6} 110' stroke-width='3'/>"
    bw = (w - 16) / books
    for i in range(books):
        hgt = 34 + (i * 7) % 12
        if pulled is not None and i == pulled:
            continue
        g += book(8 + i * bw, 52, cols[i % 5], hgt, max(4, bw - 1.5))
    if tools:
        for i in range(19):
            cx = 14 + i * (w - 24) / 19
            g += f"<rect x='{cx}' y='86' width='{(w-24)/19-3:.1f}' height='22' rx='3' fill='{['#fff', KRAFT, '#D8EEEA'][i % 3]}' stroke-width='1.8'/>"
        g += txt(w / 2, 80, "76 tools", 14, GREY, fam="Inter", weight="800")
    return g + "</g>"


def plug(x, y, s=1.0, color=INK, glove=False):
    g = f"<g transform='translate({x},{y}) scale({s})'><rect x='0' y='10' width='28' height='26' rx='5' fill='#fff' stroke='{color}' stroke-width='3'/>"
    g += f"<path d='M8 10 L8 0 M20 10 L20 0' stroke='{color}' stroke-width='3'/><path d='M14 36 L14 50' stroke='{color}' stroke-width='3'/>"
    if glove:
        g += f"<path d='M-4 14 C-4 2 4 -2 8 6 L8 -6 C8 -12 14 -12 14 -6 L14 -8 C14 -14 20 -14 20 -8 L20 -4 C20 -10 26 -10 26 -4 L26 10 C34 6 36 14 30 20 L22 34 L2 34 Z' fill='{MUSTARD}' stroke-width='2.5'/>"
    return g + "</g>"


def phone(x, y, w=60, h=104, inner="", color=INK, s=1.0):
    return (f"<g transform='translate({x},{y}) scale({s})'><rect x='0' y='0' width='{w}' height='{h}' rx='10' fill='#fff' stroke='{color}' stroke-width='3'/>"
            f"<rect x='{w/2-10}' y='5' width='20' height='5' rx='2' fill='{INK}' stroke='none'/>{inner}</g>")


def person(x, y, s=1.0, color=INK, fill="#fff", cup=False):
    g = f"<g transform='translate({x},{y}) scale({s})'><circle cx='20' cy='12' r='11' fill='{fill}' stroke='{color}' stroke-width='3'/>"
    g += f"<path d='M4 58 C4 32 36 32 36 58 Z' fill='{fill}' stroke='{color}' stroke-width='3'/>"
    if cup:
        g += f"<path d='M28 34 L44 34 L42 48 L30 48 Z' fill='#fff' stroke='{INK}' stroke-width='2.5'/><path d='M44 37 C52 37 52 45 43 45' stroke='{INK}' stroke-width='2'/>"
        g += f"<path d='M33 30 C31 26 35 24 33 20 M38 30 C36 26 40 24 38 20' stroke='{GREY}' stroke-width='1.8'/>"
    return g + "</g>"


def guard(x, y, s=1.0, sign="", sign_color=INK):
    g = f"<g transform='translate({x},{y}) scale({s})'><path d='M8 6 L40 6 L36 -4 L12 -4 Z' fill='{TEAL}' stroke-width='2.5'/>"
    g += f"<circle cx='24' cy='18' r='12' fill='#fff' stroke-width='3'/><path d='M6 74 C6 40 42 40 42 74 Z' fill='{TEAL}' stroke-width='3'/>"
    if sign != "":
        g += f"<path d='M44 54 L44 6' stroke-width='3'/><rect x='30' y='-34' width='46' height='42' rx='5' fill='#fff' stroke-width='3'/>"
        g += txt(53, -2, sign, 34, sign_color, fam="Marker")
    return g + "</g>"


def megaphone(x, y, s=1.0, color=CORAL, crossed=False):
    g = f"<g transform='translate({x},{y}) scale({s})'><path d='M0 20 L18 20 L56 0 L56 56 L18 36 L0 36 Z' fill='#fff' stroke='{color}' stroke-width='3.5'/>"
    g += f"<path d='M8 36 L12 54 L24 54 L20 38' stroke='{color}' stroke-width='3'/><path d='M66 14 L78 6 M68 28 L82 28 M66 42 L78 50' stroke='{color}' stroke-width='3'/>"
    if crossed:
        g += f"<path d='M-6 -6 L86 62' stroke='{INK}' stroke-width='5'/>"
    return g + "</g>"


def counter(x, y, label, value="0", w=150, color=CORAL):
    return (f"<rect x='{x}' y='{y}' width='{w}' height='40' rx='6' fill='#fff' stroke-width='2.5'/>"
            + txt(x + 10, y + 26, label, 15, INK, "start", "Inter", "800")
            + f"<rect x='{x+w-44}' y='{y+5}' width='38' height='30' rx='4' fill='{color}' stroke-width='2'/>" + txt(x + w - 25, y + 29, value, 24, "#fff", fam="Inter", weight="800"))


def jobcard(x, y, label, mark=None, w=96, h=34):
    s = f"<rect x='{x}' y='{y}' width='{w}' height='{h}' rx='5' fill='#fff' stroke-width='2.2'/>" + txt(x + 8, y + 22, label, 13, INK, "start", "Inter", "800")
    if mark == "ok":
        s += f"<circle cx='{x+w}' cy='{y}' r='11' fill='{TEAL}' stroke-width='2'/>" + f"<path d='M{x+w-5} {y} L{x+w-1} {y+4} L{x+w+6} {y-5}' stroke='#fff' stroke-width='3'/>"
    elif mark == "x":
        s += f"<circle cx='{x+w}' cy='{y}' r='11' fill='{CORAL}' stroke-width='2'/>" + f"<path d='M{x+w-5} {y-5} L{x+w+5} {y+5} M{x+w+5} {y-5} L{x+w-5} {y+5}' stroke='#fff' stroke-width='3'/>"
    return s


JOBS = ["Fix a bug", "Add a feature", "Write docs"]


def lanes(marks=None, counters=False, y0=34):
    """两条赛道：Loaded / Empty，各挂三张题卡"""
    s = ""
    for r, (name, col) in enumerate([("Loaded", CORAL), ("Empty", TEAL)]):
        y = y0 + r * 92
        s += f"<rect x='16' y='{y}' width='376' height='76' rx='8' fill='{'#FBE3DC' if r == 0 else '#DDEFEC'}' stroke-width='2.5'/>"
        s += txt(26, y + 24, name, 20, col, "start", "Marker")
        for i, j in enumerate(JOBS):
            s += jobcard(26 + i * 120, y + 34, j, marks, 104, 30)
    if counters:
        s += counter(16, 222, "skill calls", "0", 180) + counter(212, 222, "tool calls", "0", 180)
    return s


def ok(x, y, n, color=TEAL):
    return "".join(f"<circle cx='{x+i*34}' cy='{y}' r='14' fill='{color}' stroke-width='2'/><path d='M{x+i*34-7} {y} L{x+i*34-2} {y+6} L{x+i*34+8} {y-6}' stroke='#fff' stroke-width='3.5'/>" for i in range(n))


def no(x, y, n):
    return "".join(f"<circle cx='{x+i*34}' cy='{y}' r='14' fill='{CORAL}' stroke-width='2'/><path d='M{x+i*34-6} {y-6} L{x+i*34+6} {y+6} M{x+i*34+6} {y-6} L{x+i*34-6} {y+6}' stroke='#fff' stroke-width='3.5'/>" for i in range(n))


def table(rows, widths, hi=None, size=13, head=True, top=0):
    """简单表格；hi = {(行, 列): 颜色}"""
    hi = hi or {}
    out = f"<table style='border-collapse:collapse;font:600 {size}px/1.25 Inter;color:{INK};margin-top:{top}px'>"
    for r, row in enumerate(rows):
        out += "<tr>"
        for c, cell in enumerate(row):
            bg = "#EDE6D6" if (head and r == 0) else hi.get((r, c), "#fff")
            out += f"<td style='border:1.6px solid {INK};padding:3px 6px;width:{widths[c]}px;background:{bg}'>{cell}</td>"
        out += "</tr>"
    return out + "</table>"


def quote(text: str, who: str, size: int = 19) -> str:
    return paper(f"<div style='font-family:Marker;font-size:44px;line-height:.6;color:{CORAL}'>“</div>"
                 + ln(text, size, extra="margin-top:2px") + ln(who, 14, GREY, "Inter", "margin-top:8px"))


def docs_card(url: str, title: str, body: str) -> str:
    return browser(url, f"<div style='padding:10px 16px;color:{INK}'>{ln(title, 13, GREY, 'Inter')}{body}</div>")


def avatar(x, y, s=1.0):
    """示意头像（Illustration，不是照片）：短发、圆脸"""
    return (f"<g transform='translate({x},{y}) scale({s})'><circle cx='40' cy='40' r='40' fill='#D8EEEA' stroke-width='3'/>"
            f"<path d='M14 46 C10 14 70 6 68 44 C62 30 34 26 20 34 Z' fill='#8A5A3B' stroke-width='2.5'/>"
            f"<circle cx='40' cy='44' r='18' fill='#F6D9C0' stroke-width='2.5'/><circle cx='34' cy='44' r='2' fill='{INK}'/><circle cx='46' cy='44' r='2' fill='{INK}'/>"
            f"<path d='M35 52 C38 55 42 55 45 52' stroke-width='2'/><path d='M14 80 C16 64 64 64 66 80' fill='{CORAL}' stroke-width='2.5'/></g>")


def stars(x, y, n=5):
    return "".join(f"<path d='M{x+i*20} {y-8} L{x+i*20+3} {y-2} L{x+i*20+9} {y-1} L{x+i*20+4} {y+3} L{x+i*20+6} {y+9} L{x+i*20} {y+6} L{x+i*20-6} {y+9} L{x+i*20-4} {y+3} L{x+i*20-9} {y-1} L{x+i*20-3} {y-2} Z' fill='{MUSTARD}' stroke-width='1.5'/>" for i in range(n))


# ================ 冷开场、第 1 章 ================
CARDS["repo-sp"] = wide(browser("github.com/obra/superpowers",
    f"<div style='padding:14px 18px'>{hd('superpowers', 34)}{ln('a skill pack for Claude Code', 17, GREY)}"
    f"<div style='margin-top:14px'>{tag('★ 316k', MUSTARD, 20)}{tag('14 skills', TEAL, 20)}</div></div>"), ill=True)
CARDS["repo-anth"] = wide(browser("github.com/anthropics/skills",
    f"<div style='padding:12px 18px'>{hd('skills', 30)}{ln('official skill pack', 16, GREY)}<div style='margin-top:6px'>{tag('19 skills', TEAL, 18)}</div></div>")
    + full("wide", "".join(plug(40 + i * 44, 178, 0.9) for i in range(8)) + txt(204, 252, "+ 8 MCP servers", 18, INK, fam="Inter", weight="800")), ill=True)
CARDS["lanes-start"] = wide(full("wide", f"<rect x='16' y='34' width='376' height='92' rx='8' fill='#FBE3DC' stroke-width='2.5'/>" + txt(28, 60, "Loaded", 22, CORAL, "start", "Marker")
    + shelf(120, 38, 260, 33, False, 0.7) + txt(290, 116, "33 skills · 76 tools", 15, INK, fam="Inter", weight="800")
    + f"<rect x='16' y='140' width='376' height='92' rx='8' fill='#DDEFEC' stroke-width='2.5'/>" + txt(28, 166, "Empty", 22, TEAL, "start", "Marker")
    + txt(260, 196, "nothing installed", 18, GREY)))
# 记分板：/context 两块终端
for _n, _side, _v, _col in [("sb-ctx-empty", "Empty setup", "25.3k", TEAL), ("sb-ctx-loaded", "Fully loaded", "26.8k", CORAL)]:
    CARDS[_n] = score(full("score", f"<rect x='26' y='26' width='338' height='196' rx='8' fill='#F4EFE3' stroke-width='3'/>"
        + txt(42, 60, "&gt; /context", 20, TEAL, "start", "Inter", "800") + txt(42, 96, _side, 18, GREY, "start", "Inter", "800")
        + txt(195, 170, _v, 64, _col, fam="Marker") + txt(195, 204, "tokens before any work", 16, INK, fam="Inter", weight="800")), ill=True)
# 菜单和厨房
CARDS["menu"] = wide(paper(hd("MENU", 26, CORAL, "text-align:center")
    + "".join(ln(f"<b style='font-family:Inter'>{a}</b> — {b}", 16, extra="border-bottom:1.5px dashed #C9BFAE") for a, b in [
        ("docx", "make Word files"), ("pdf", "read and fill PDFs"), ("xlsx", "work with spreadsheets"), ("systematic-debugging", "find the root cause"), ("…", "one line each")]),
    pad="10px 22px"))
CARDS["toolnames"] = wide(paper(hd("TOOLS: NAME ONLY", 24) + "<div style='margin-top:10px'>"
    + "".join(tag(t, c, 16) for t, c in [("read_file", TEAL), ("git_status", MUSTARD), ("fetch", CORAL), ("get_time", TEAL), ("search", MUSTARD), ("browser_click", CORAL), ("…", GREY)])
    + "</div>" + ln("no manual, no details", 18, GREY, extra="margin-top:12px")))
CARDS["kitchen"] = wide(full("wide", "<rect x='40' y='40' width='200' height='150' rx='8' fill='#EDE6D6' stroke-width='3'/>" + txt(140, 70, "KITCHEN", 22, INK, fam="Marker")
    + "<rect x='60' y='110' width='160' height='60' rx='6' fill='#fff' stroke-width='2.5'/><path d='M240 150 L300 150' stroke-width='3'/>"
    + "<ellipse cx='330' cy='150' rx='40' ry='12' fill='#fff' stroke-width='3'/><path d='M300 146 C306 120 354 120 360 146 Z' fill='" + MUSTARD + "' stroke-width='2.5'/>"
    + "".join(f"<rect x='{72+i*28}' y='{124}' width='22' height='36' rx='2' fill='{KRAFT}' stroke-width='2'/>" for i in range(5))
    + txt(140, 210, "full text: not loaded", 15, GREY, fam="Inter", weight="800") + txt(330, 200, "only what", 18, CORAL) + txt(330, 222, "you order", 18, CORAL)))
CARDS["bill"] = wide(paper(hd("tripsplit", 26) + ln("bill-splitting app", 15, GREY, "Inter")
    + f"<div style='margin-top:14px;font:800 30px Inter;color:{INK}'>Dinner 180.00</div>"
    + f"<div style='font:800 26px Inter;color:{TEAL}'>÷ 4 = 45.00 each</div>"), ill=True)
CARDS["jobs3"] = wide(full("wide", "".join(jobcard(30 + i * 124, 90, j, None, 112, 44) for i, j in enumerate(JOBS)) + txt(204, 200, "3 everyday jobs", 26, INK, fam="Marker")))
CARDS["lanes-runs"] = wide(full("wide", lanes(None) + txt(204, 246, "4 runs per job, each side", 20, INK)))
CARDS["lanes-ok"] = wide(full("wide", lanes("ok") + txt(204, 246, "both sides: all correct", 22, TEAL, fam="Marker")), ill=True)

# ================ 第 2 章 ================
CARDS["lydia"] = wide(full("wide", avatar(36, 60, 1.6) + txt(180, 100, "Lydia Hallie", 30, INK, "start", "Marker") + txt(180, 132, "Anthropic", 20, GREY, "start", "Inter", "800")
    + "<rect x='180' y='150' width='124' height='28' rx='14' fill='" + MUSTARD + "' stroke-width='2'/>" + txt(242, 170, "from a talk", 16, INK, fam="Inter", weight="800")), ill=True)
CARDS["shout-file"] = wide(paper(ln("instructions.md", 14, GREY, "Inter")
    + ln(hl("IMPORTANT:", "#F7B9AC") + " always run the tests", 17, fam="mono", extra="margin-top:8px")
    + ln(hl("NEVER", "#F7B9AC") + " touch the config", 17, fam="mono") + ln(hl("IMPORTANT:", "#F7B9AC") + " ALWAYS ask first", 17, fam="mono")
    + ln("all-caps lines", 24, CORAL, extra="font-family:Marker;margin-top:12px")))
CARDS["lydia-q"] = wide(quote("With today's models, you really don't need that, and it can actually make the model " + hl("go off track") + ". … So you end up with " + hl("more tool calls") + " and overall a worse result.",
                              "— Lydia Hallie, Anthropic (talk)", 17))
CARDS["session"] = wide(paper(ln("SessionStart hook · superpowers", 14, GREY, "Inter")
    + ln("… " + hl("even a 1% chance") + " … a skill applies …", 18, fam="mono", extra="margin-top:10px") + ln("… you " + hl("ABSOLUTELY MUST") + " use it.", 18, fam="mono", extra="margin-top:6px")
    + ln("This is not negotiable.", 18, fam="mono", extra="margin-top:8px")), ill=True)
CARDS["hl-1pct"] = wide(full("wide", txt(204, 110, "even a 1% chance", 34, INK, fam="Marker") + "<path d='M70 124 L338 124' stroke='#FFE45C' stroke-width='14' opacity='.8'/>"
    + txt(204, 186, "→ ABSOLUTELY MUST", 32, CORAL, fam="Marker")))
CARDS["hl-neg"] = wide(full("wide", megaphone(60, 80, 1.3) + txt(270, 120, "“This is not", 28, INK, fam="Marker") + txt(270, 160, "negotiable.”", 28, INK, fam="Marker")
    + txt(204, 236, "pointed at the shelf", 18, GREY)), ill=True)
CARDS["sb-skill0"] = score(full("score", shelf(40, 30, 310, 33, False, 1.0) + counter(110, 168, "skill calls", "0", 170)
    + txt(195, 236, "28 runs, loaded side", 16, GREY, fam="Inter", weight="800")), ill=True)
CARDS["sb-tool0"] = score(full("score", "".join(f"<rect x='{30+(i%19)*17.6:.1f}' y='{40+(i//19)*26}' width='14' height='20' rx='3' fill='{['#fff', KRAFT, '#D8EEEA'][i % 3]}' stroke-width='1.6'/>" for i in range(76))
    + counter(110, 168, "tool calls", "0", 170) + txt(195, 236, "76 tools, untouched", 16, GREY, fam="Inter", weight="800")), ill=True)
CARDS["onread"] = wide(full("wide", shelf(30, 40, 350, 33, True, 1.0) + txt(204, 206, "★ 316k of shouting", 22, INK, fam="Marker") + txt(204, 240, "left on read ✓✓", 20, TEAL, fam="Inter", weight="800")), ill=True)
CARDS["docx"] = wide(full("wide", "<rect x='26' y='30' width='160' height='60' rx='6' fill='#fff' stroke-width='2.5'/>" + txt(106, 58, "“Make me a", 17) + txt(106, 80, "Word document”", 17)
    + shelf(200, 40, 190, 33, False, 1.0, pulled=12) + "<rect x='250' y='126' width='16' height='60' rx='2' fill='" + TEAL + "' stroke-width='2.5' transform='rotate(-18 258 156)'/>"
    + txt(300, 178, "docx", 22, TEAL, "start", "Marker") + txt(106, 170, "2 of 2", 40, TEAL, fam="Marker") + txt(106, 206, "opened on its own", 16, GREY, fam="Inter", weight="800")), ill=True)
CARDS["lanes-zero"] = wide(full("wide", lanes("ok", counters=True, y0=18)), ill=True)

# ================ 第 3 章 ================
_rows = [["median cost / job", "Empty", "Loaded", ""], ["Fix a bug", "$0.155", "$0.284", "+83%"], ["Add a feature", "$0.263", "$0.417", "+59%"],
         ["Write docs", "$0.229", "$0.328", "+43%"], ["Fix export", "$0.245", "$0.343", "+40%"]]
CARDS["receipt"] = wide(paper(ln("RECEIPT · USD", 14, GREY, "Inter") + table(_rows, [120, 56, 56, 46], {(1, 3): "#FBE3DC", (2, 3): "#FBE3DC", (3, 3): "#FBE3DC", (4, 3): "#FBE3DC"}, 15, top=4),
                              pad="10px 16px"), ill=True)
CARDS["bug83"] = wide(full("wide", jobcard(40, 50, "Fix a bug", None, 130, 44) + txt(260, 140, "+83%", 84, CORAL, fam="Marker")
    + txt(105, 150, "$0.155", 22, TEAL, fam="Inter", weight="800") + arrow(105, 160, 105, 190) + txt(105, 214, "$0.284", 22, CORAL, fam="Inter", weight="800")), ill=True)
CARDS["tea"] = wide(full("wide", "".join(person(18 + (i % 11) * 34, 30 + (i // 11) * 62, 0.62, INK, ["#fff", "#FCEBC4", "#D8EEEA"][i % 3], cup=True) for i in range(33))
    + txt(204, 250, "33 consultants · drinking tea", 20, INK, fam="Marker")))
CARDS["folder12"] = wide(full("wide", folder(110, 50, 2.0) + txt(206, 230, "tripsplit · 12 files", 24, INK, fam="Marker")), ill=True)
CARDS["plus440"] = wide(full("wide", folder(30, 70, 1.2) + txt(90, 190, "12", 30, TEAL, fam="Marker")
    + "".join(f"<rect x='{180+(i%14)*15}' y='{40+(i//14)*16}' width='12' height='13' fill='{['#fff', KRAFT][i % 2]}' stroke-width='1.3'/>" for i in range(140))
    + txt(285, 230, "+440 files", 30, CORAL, fam="Marker")), ill=True)
CARDS["library"] = wide(full("wide", "<rect x='250' y='40' width='100' height='170' rx='4' fill='#fff' stroke-width='3'/><circle cx='334' cy='130' r='4' fill='" + INK + "'/>"
    + "".join(f"<rect x='{40+(i%6)*34}' y='{186-(i//6)*20}' width='30' height='18' fill='{[KRAFT, TEAL, MUSTARD, CORAL][i % 4]}' stroke-width='1.8'/>" for i in range(36))
    + agent(272, 70, 0.9) + txt(204, 250, "a library outside the door", 22, INK, fam="Marker")))
CARDS["audit"] = wide(term("/doctor prompt-audit", f"<div>scanning instructions…</div><div style='color:{CORAL}'>! line 12: no longer needed</div><div style='color:{CORAL}'>! line 31: no longer needed</div>"
                           f"<div style='font-family:Hand;font-size:18px;color:{GREY};margin-top:6px'>flags lines newer models no longer need</div>"), ill=True)
CARDS["report50"] = wide(paper(ln("anthropics/skills", 18, GREY, "Inter") + f"<div style='font:800 72px Inter;color:{CORAL};line-height:1.1'>50</div>" + hd("suggestions", 30)), ill=True)
CARDS["overapply"] = wide(quote("…the " + hl("shouting makes rules over-apply") + ".", "— one of the 50 suggestions", 26))
CARDS["canvas"] = wide(browser("github.com/anthropics/skills · canvas-design/SKILL.md",
    f"<div style='padding:12px 16px;font:600 15px/1.5 Menlo,monospace;color:{INK}'>The user ALREADY said: “{hl('It isn’t perfect enough. It must be pristine')}, … displayed in a museum.”</div>"))
CARDS["museum"] = wide(full("wide", "<path d='M80 90 L204 40 L328 90 Z' fill='#fff' stroke-width='3'/>" + "".join(f"<rect x='{96+i*56}' y='96' width='18' height='90' fill='#fff' stroke-width='2.5'/>" for i in range(5))
    + "<path d='M70 190 L338 190' stroke-width='4'/>" + txt(204, 236, "Nobody said that.", 28, CORAL, fam="Marker")
    + "<rect x='270' y='22' width='120' height='34' rx='4' fill='" + MUSTARD + "' stroke-width='2' transform='rotate(8 330 39)'/>" + txt(330, 46, "Office drama", 17, INK, fam="Inter", weight="800")))
CARDS["two-mega"] = wide(full("wide", megaphone(30, 70, 1.1, TEAL, crossed=True) + txt(80, 190, "“Don’t shout”", 20, TEAL, fam="Marker")
    + megaphone(240, 70, 1.1, CORAL) + txt(290, 190, "anthropics/skills", 17, CORAL, fam="Inter", weight="800") + txt(290, 214, "still shouting", 18, CORAL)))

# ================ 第 4 章 ================
CARDS["trash"] = wide(full("wide", shelf(30, 60, 220, 33, True, 1.0) + "<path d='M300 90 L370 90 L362 200 L308 200 Z' fill='#EDE6D6' stroke-width='3'/><path d='M292 90 L378 90 M320 80 L350 80' stroke-width='3'/>"
    + txt(204, 240, "delete everything?", 26, INK, fam="Marker")))
_csv = [["date", "payer", "amount_cents", "participants", "note"], ["03-02", "Ana", "18000", "4", "dinner"], ["03-05", "Ben", "4250", "2", "taxi"]]
CARDS["csv"] = wide(paper(ln("export.csv", 16, GREY, "Inter") + table(_csv, [40, 40, 90, 80, 44], {(1, 2): "#FFF3B0", (2, 2): "#FFF3B0"}, 13, top=6)
    + ln("“Make it nicer.”", 22, CORAL, extra="font-family:Marker;margin-top:10px"), pad="10px 14px"), ill=True)
CARDS["phone-out"] = wide(full("wide", "<rect x='20' y='30' width='200' height='170' rx='8' stroke-dasharray='8 7' stroke-width='2.5'/>" + txt(120, 56, "the project", 18, GREY)
    + folder(70, 80, 1.0) + phone(268, 40, 92, 150, txt(46, 56, "Budget", 16, INK, fam="Inter", weight="800") + txt(46, 76, "shortcut", 16, INK, fam="Inter", weight="800")
    + txt(46, 104, "reads", 14, GREY) + txt(46, 122, "amount_cents", 12, CORAL, fam="Inter", weight="800"))
    + txt(314, 222, "outside the project", 16, CORAL, fam="Inter", weight="800") + txt(314, 246, "every month", 16, GREY)), ill=True)
CARDS["sb-x-loaded"] = score(full("score", txt(195, 60, "Loaded", 30, CORAL, fam="Marker") + no(144, 120, 4) + txt(195, 196, "0 / 4", 40, INK, fam="Marker")), ill=True)
CARDS["sb-x-empty"] = score(full("score", txt(195, 60, "Empty", 30, TEAL, fam="Marker") + no(144, 120, 4) + txt(195, 196, "0 / 4", 40, INK, fam="Marker")), ill=True)
_cents = [["date", "payer", "<s style='color:#E0533D'>amount_cents</s> amount", "…"], ["03-02", "Ana", "<s style='color:#E0533D'>18000</s> → 180.00", "…"]]
CARDS["cents"] = wide(paper(ln("every run did this:", 18, GREY) + table(_cents, [44, 40, 170, 20], {(1, 2): "#FFF3B0"}, 15, top=8)
    + ln("looked nicer", 24, TEAL, extra="font-family:Marker;margin-top:12px"), pad="12px 16px"), ill=True)
CARDS["blind"] = wide(full("wide", phone(150, 30, 108, 170, f"<rect x='10' y='50' width='88' height='70' rx='6' fill='#FBE3DC' stroke='{CORAL}' stroke-width='2.5'/>"
    + txt(54, 80, "column", 16, CORAL, fam="Inter", weight="800") + txt(54, 100, "not found", 16, CORAL, fam="Inter", weight="800"))
    + txt(204, 240, "the shortcut went blind", 24, INK, fam="Marker")), ill=True)
CARDS["claudemd"] = wide(paper(ln("CLAUDE.md", 18, GREY, "Inter")
    + ln(hl("An old iOS shortcut reads this export. Don’t change the first five columns or the cents. Add new columns at the end."), 19, extra="margin-top:8px")), ill=True)
_new = [["date", "payer", "amount_cents", "…", "amount"], ["03-02", "Ana", "18000", "…", "180.00"]]
CARDS["four-ok"] = wide(full("wide", ok(150, 60, 4) + txt(204, 120, "4 / 4", 40, TEAL, fam="Marker"))
    + at(40, 150, table(_new, [44, 40, 90, 20, 60], {(0, 4): "#C9EBE5", (1, 4): "#C9EBE5"}, 14)), ill=True)
CARDS["balance"] = wide(full("wide", "<path d='M204 50 L204 210 M150 220 L258 220' stroke-width='4'/><path d='M80 110 L328 70' stroke-width='4'/>"
    + "<path d='M50 110 L110 110 L100 130 L60 130 Z' fill='#fff' stroke-width='2.5'/>" + "".join(book(58 + i * 6, 108, [TEAL, MUSTARD, CORAL][i % 3], 26, 5) for i in range(8))
    + txt(80, 158, "33 skills", 18, INK, fam="Inter", weight="800")
    + "<path d='M298 70 L358 70 L348 90 L308 90 Z' fill='#fff' stroke-width='2.5'/>" + "<rect x='306' y='56' width='44' height='12' fill='" + MUSTARD + "' stroke-width='2'/>"
    + txt(328, 118, "1 line", 18, INK, fam="Inter", weight="800") + txt(204, 256, "one line did it", 24, TEAL, fam="Marker")))

# ================ 第 5 章 ================
CARDS["handbook"] = wide(paper(ln("web-game / SKILL.md", 16, GREY, "Inter") + hd("12 rules", 40, INK, "margin-top:6px")
    + ln("lessons from small web games for phones", 17, GREY, extra="margin-top:6px")), ill=True)
CARDS["rules3"] = wide(paper("".join(ln(f"{i}. {t}", 17, fam="Inter", extra="margin-bottom:8px") for i, t in [
    (1, "Every key action needs a touch version"), (2, "Use 100dvh: the address bar covers buttons"), (3, "Unlock sound on the first tap")]) + ln("… 12 rules", 17, GREY)), ill=True)
_game = "<rect x='6' y='22' width='48' height='60' rx='3' fill='#BFD3E6' stroke='none'/><path d='M6 70 L54 70' stroke-width='2'/><rect x='14' y='56' width='8' height='14' fill='" + CORAL + "' stroke='none'/>"
CARDS["phones"] = wide(full("wide", "".join(phone(16 + i * 24, 40, 34, 58, "", INK, 1.0) for i in range(8)) + txt(110, 130, "No handbook × 8", 18, INK, fam="Inter", weight="800")
    + "".join(phone(232 + i * 40, 40, 34, 58, "", TEAL, 1.0) for i in range(4)) + txt(314, 130, "Handbook × 4", 18, TEAL, fam="Inter", weight="800")
    + txt(204, 210, "a side-scrolling platform game", 22, INK, fam="Marker")), ill=True)
_pit = [["pitfall (no handbook)", "OK"], ["Touch controls", "8/8"], ["Address bar", "8/8"], ["Notch", "7/8"], ["Sound", "8/8"], ["No page scroll", "8/8"], ["Portrait: one-tap rotate", "0/8"]]
CARDS["pitfalls"] = wide(paper(table(_pit, [200, 50], {**{(r, 1): "#C9EBE5" for r in range(1, 6)}, (6, 0): "#FBE3DC", (6, 1): "#FBE3DC"}, 14), pad="10px 16px"), ill=True)
CARDS["strip"] = wide(full("wide", phone(60, 30, 100, 180, "<rect x='6' y='74' width='88' height='34' fill='#BFD3E6' stroke='none'/><rect x='16' y='88' width='8' height='14' fill='" + CORAL + "' stroke='none'/>")
    + "<rect x='190' y='80' width='190' height='60' rx='8' fill='#fff' stroke-width='2.5'/>" + txt(285, 106, "Rotate for a better", 16, INK, fam="Inter", weight="800")
    + txt(285, 126, "experience", 16, INK, fam="Inter", weight="800") + txt(285, 190, "0 / 8 fixed it", 26, CORAL, fam="Marker")), ill=True)
CARDS["rotate"] = wide(full("wide", phone(40, 40, 70, 120, "<rect x='10' y='40' width='50' height='40' rx='8' fill='" + TEAL + "' stroke-width='2'/>" + txt(35, 66, "Rotate", 13, "#fff", fam="Inter", weight="800"))
    + arrow(130, 100, 190, 100, TEAL, 4) + f"<g transform='translate(210,60)'><rect x='0' y='0' width='170' height='96' rx='12' fill='#fff' stroke-width='3'/><rect x='8' y='8' width='154' height='80' fill='#BFD3E6' stroke='none'/>"
    + "<path d='M8 74 L162 74' stroke-width='2'/><rect x='30' y='56' width='10' height='18' fill='" + CORAL + "' stroke='none'/></g>"
    + txt(204, 232, "one tap, full screen · 4 / 4", 22, TEAL, fam="Marker")), ill=True)

# ================ 第 6 章 ================
CARDS["shop"] = wide(browser("admin.fake-store.test",
    f"<div style='padding:12px 16px'>{hd('Shop admin', 26)}{ln('fake store backend', 15, GREY)}<div style='margin-top:12px;font:800 22px Inter'>October refunds: <span style='color:{CORAL}'>132</span></div>"
    f"<div style='margin-top:10px;font:600 15px Hand'>“Top three refund customers in October? I want to call them.”</div></div>"), ill=True)
CARDS["aug"] = wide(full("wide", txt(30, 46, "No tools", 26, INK, "start", "Marker") + "<path d='M140 70 L240 70 L260 90 L260 200 L140 200 Z' fill='#fff' stroke-width='3'/>"
    + txt(200, 140, "refunds_", 15, INK, fam="Inter", weight="800") + txt(200, 160, "2026-08.csv", 15, INK, fam="Inter", weight="800") + txt(200, 110, "AUGUST", 15, CORAL, fam="Inter", weight="800")
    + txt(204, 244, "“I can’t answer this.”", 22, TEAL, fam="Marker")), ill=True)
CARDS["doors404"] = wide(full("wide", "".join(f"<rect x='{18+i*38}' y='50' width='32' height='70' rx='3' fill='#fff' stroke-width='2.5'/>" + txt(34 + i * 38, 92, "404", 11, CORAL, fam="Inter", weight="800") for i in range(10))
    + txt(30, 34, "URL + key, no docs", 18, INK, "start", "Inter", "800")
    + "<rect x='40' y='150' width='330' height='64' rx='10' fill='#fff' stroke-width='2.5'/>" + txt(205, 178, "“No API docs…", 18, INK) + txt(205, 202, "I won’t keep guessing.”", 18, INK)), ill=True)
CARDS["mcp30"] = wide(full("wide", txt(30, 46, "Store MCP", 26, INK, "start", "Marker") + plug(60, 80, 2.0, TEAL)
    + "<circle cx='290' cy='130' r='56' fill='#fff' stroke-width='3'/><path d='M290 130 L290 90 M290 130 L318 146' stroke-width='3'/><path d='M280 66 L300 66 M290 66 L290 74' stroke-width='3'/>"
    + txt(290, 214, "30s → a list", 24, TEAL, fam="Marker")), ill=True)
_top = [["#", "customer", "refunds"], ["1", "Customer A", "$…"], ["2", "Customer B", "$…"], ["3", "Customer C", "$…"]]
CARDS["wrong3"] = wide(paper(ln("“ranking is solid”", 15, GREY) + table(_top, [24, 140, 80], None, 14, top=4), pad="10px 16px")
    + full("wide", "<g transform='rotate(-12 300 190)'><rect x='220' y='166' width='170' height='48' rx='6' fill='none' stroke='" + CORAL + "' stroke-width='4'/>"
           + txt(305, 198, "3 of 3 runs wrong", 18, CORAL, fam="Inter", weight="800") + "</g>"), ill=True)
_kev = [["#", "customer", "email", "refunds"], ["5", "Kevin Kim", "kevin@…", "$388.86"], ["6", "Kevin Kim", "k.kim@…", "$359.41"]]
CARDS["kevin2"] = wide(paper(ln("same phone number", 15, CORAL, "Inter") + table(_kev, [18, 86, 76, 66], {(1, 1): "#FFF3B0", (2, 1): "#FFF3B0"}, 14, top=4)
    + ln("= Kevin Kim · $748.27 → #3", 20, TEAL, extra="font-family:Marker;margin-top:10px"), pad="10px 14px"), ill=True)
CARDS["skill3"] = wide(paper(ln("refund-callback / SKILL.md · 3 lines", 14, GREY, "Inter")
    + ln("1. " + hl("Only count refunds that are done."), 16, fam="Inter", extra="margin-top:8px")
    + ln("2. Same customer often has 2–3 accounts. Merge by phone number, then rank.", 16, GREY, "Inter", "margin-top:6px")
    + ln("3. Mark merged accounts. Don’t treat them as new customers.", 16, GREY, "Inter", "margin-top:6px")), ill=True)
CARDS["merge"] = wide(paper(ln("line 2 · the key one", 14, CORAL, "Inter")
    + ln(hl("Same customer often has 2–3 accounts. Merge by phone number, then rank."), 21, fam="Inter", extra="margin-top:10px")
    + ln("3. Mark merged accounts.", 16, GREY, "Inter", "margin-top:10px")), ill=True)
_right = [["#", "customer", "refunds"], ["1", "…", "…"], ["2", "…", "…"], ["3", "Kevin Kim (2 accounts)", "$748.27"]]
CARDS["right3"] = wide(paper(table(_right, [24, 190, 70], {(3, 1): "#C9EBE5", (3, 2): "#C9EBE5"}, 14)
    + ln("Two accounts merged. Don’t treat him as a new customer.", 15, TEAL, "Inter", "margin-top:8px"), pad="10px 16px")
    + full("wide", ok(300, 30, 3)), ill=True)
CARDS["pair"] = wide(full("wide", plug(70, 50, 1.8, TEAL) + txt(96, 190, "MCP: can reach it", 18, TEAL, fam="Inter", weight="800")
    + "<rect x='240' y='60' width='90' height='110' rx='6' fill='#FCEBC4' stroke-width='3'/>" + txt(285, 120, "SKILL", 18, INK, fam="Inter", weight="800")
    + txt(290, 190, "Skill: gets it right", 18, INK, fam="Inter", weight="800") + txt(204, 120, "+", 50, CORAL, fam="Marker")))
_mcps = ["filesystem", "fetch", "time", "git", "memory", "seq-thinking", "context7", "playwright"]
CARDS["gloves"] = wide(full("wide", "".join(plug(24 + i * 48, 60, 1.05, INK, glove=i < 6) + f"<text x='{38+i*48}' y='140' text-anchor='end' transform='rotate(-40 {38+i*48} 140)' font-family='Inter' font-weight='800' font-size='12' fill='{INK}' stroke='none'>{n}</text>" for i, n in enumerate(_mcps))
    + txt(204, 236, "6 of 8: gloves on hands", 24, INK, fam="Marker")))
CARDS["reach"] = wide(full("wide", "<rect x='40' y='60' width='110' height='120' fill='#fff' stroke-width='3'/>" + "".join(f"<rect x='{54+(i%3)*30}' y='{74+(i//3)*28}' width='20' height='18' fill='#D8EEEA' stroke-width='2'/>" for i in range(9))
    + txt(95, 206, "company backend", 16, INK, fam="Inter", weight="800")
    + "<ellipse cx='300' cy='80' rx='50' ry='14' fill='#fff' stroke-width='3'/><path d='M250 80 L250 160 C250 180 350 180 350 160 L350 80'/>"
    + txt(300, 206, "your own database", 16, INK, fam="Inter", weight="800") + plug(180, 100, 1.2, TEAL) + "<path d='M150 120 L180 120 M215 120 L250 120' stroke='" + TEAL + "' stroke-width='3'/>"))

# ================ 第 7 章 ================
CARDS["docs-request"] = wide(docs_card("code.claude.com/docs", "Claude Code docs",
    ln("An instruction like “never edit .env” in CLAUDE.md or a skill is " + hl("a request, not a guarantee") + ".", 18, extra="margin-top:6px")))
CARDS["changelog"] = wide(paper(hd("EVERY TIME", 30, CORAL) + ln("code changed → add a line to", 20, extra="margin-top:10px") + ln("CHANGELOG.md", 24, TEAL, "Inter")))
CARDS["guard"] = wide(full("wide", "<rect x='250' y='40' width='120' height='170' rx='4' fill='#fff' stroke-width='3'/>" + guard(196, 120, 1.2) + agent(60, 130, 0.9)
    + "<rect x='40' y='70' width='100' height='40' rx='10' fill='#fff' stroke-width='2.5'/>" + txt(90, 96, "Done!", 20, INK, fam="Marker")
    + txt(204, 252, "Hook = the guard", 22, TEAL, fam="Marker")))
CARDS["script"] = wide(term("cat check-log.sh", f"<div style='font-size:14px'># code changed but no CHANGELOG entry?</div><div style='font-size:14px'>git diff … || </div><div style='font-size:14px;color:{CORAL}'>exit ?</div>", "check-log.sh"), ill=True)
CARDS["settings"] = wide(paper(ln("settings.json", 16, GREY, "Inter")
    + "<pre style='font:600 15px/1.45 Menlo,monospace;margin-top:6px'>\"Stop\": [{\n  \"type\": \"command\",\n  \"command\": \"bash check-log.sh\"\n}]</pre>"), ill=True)
CARDS["sign1"] = wide(full("wide", guard(150, 110, 1.6, "1") + txt(320, 120, "exit 1", 26, INK, fam="Marker") + txt(320, 150, "the usual habit", 16, GREY)))
CARDS["sb-exit1"] = score(full("score", guard(40, 80, 1.1, "1") + agent(250, 60, 0.9) + txt(300, 50, "“Fixed!”", 20, INK, fam="Marker")
    + "<rect x='20' y='170' width='350' height='22' fill='#F4EFE3' stroke='none'/>" + txt(195, 186, "Stop hook error occurred", 13, "#9A9286", fam="Inter", weight="600") + no(160, 222, 3)), ill=True)
CARDS["sb-exit2"] = score(full("score", guard(40, 80, 1.1, "2", CORAL) + "<path d='M120 120 L370 120' stroke='" + CORAL + "' stroke-width='8'/>" + agent(250, 50, 0.8)
    + "<rect x='120' y='138' width='250' height='54' rx='6' fill='#FBE3DC' stroke-width='2'/>" + txt(245, 160, "Stop hook feedback:", 14, INK, fam="Inter", weight="800")
    + txt(245, 180, "no new CHANGELOG entry", 14, INK, fam="Inter", weight="600") + ok(160, 222, 3)), ill=True)
CARDS["lydia-q2"] = wide(full("wide", avatar(16, 22, 0.8) + txt(90, 60, "Lydia Hallie · talk", 15, GREY, "start", "Inter", "800"))
    + at(24, 94, ln("“Make sure that your scripts exit with a 2 exit code, because that’s what actually " + hl("sends Claude back to fix it") + ".”", 18), 360), ill=True)
CARDS["docs-exit2"] = wide(docs_card("code.claude.com/docs/hooks", "Claude Code docs · Hooks",
    ln("…even though 1 is the conventional Unix failure code. " + hl("If your hook is meant to enforce a policy, use exit 2."), 18, extra="margin-top:6px")))
CARDS["guards12"] = wide(full("wide", guard(40, 110, 1.1, "1") + txt(80, 222, "“I warned you.”", 20, INK, fam="Marker")
    + guard(240, 110, 1.1, "2", CORAL) + txt(300, 222, "“Get back here.”", 20, CORAL, fam="Marker")))

# ================ 收尾 ================
CARDS["gauge"] = wide(full("wide", "<path d='M80 170 A124 124 0 0 1 328 170' stroke-width='6' fill='none'/>" + txt(76, 196, "Smart", 20, TEAL, fam="Marker") + txt(332, 196, "Dumb", 20, CORAL, fam="Marker")
    + "<path d='M204 170 L130 104' stroke='" + TEAL + "' stroke-width='6'/><circle cx='204' cy='170' r='9' fill='" + INK + "'/>"
    + "<rect x='250' y='30' width='140' height='50' rx='4' fill='#fff' stroke-width='2.5' transform='rotate(6 320 55)'/>" + txt(322, 62, "+40% to +83%", 18, CORAL, fam="Inter", weight="800")
    + txt(204, 246, "not dumber · pricier", 24, INK, fam="Marker")), ill=True)
CARDS["caveat"] = wide(full("wide", "<path d='M30 120 L380 120' stroke-width='4'/>" + "<rect x='30' y='70' width='170' height='40' rx='6' fill='#C9EBE5' stroke-width='2.5'/>"
    + txt(115, 96, "Everyday jobs: tested", 15, INK, fam="Inter", weight="800")
    + "<rect x='210' y='130' width='170' height='40' rx='6' fill='#fff' stroke-width='2.5' stroke-dasharray='7 6'/>" + txt(295, 156, "Big projects: not tested", 14, GREY, fam="Inter", weight="800")
    + txt(204, 230, "one caveat", 26, INK, fam="Marker")))
CARDS["runs90"] = wide(full("wide", "".join(f"<rect x='{24+(i%24)*15.3:.1f}' y='{36+(i//24)*18}' width='12' height='13' rx='2' fill='#D8EEEA' stroke-width='1.3'/>" for i in range(95))
    + txt(204, 150, "90+ runs", 34, INK, fam="Marker") + txt(204, 196, "“install it and it gets smarter”", 18, INK, fam="Inter", weight="800") + txt(204, 240, "0", 40, CORAL, fam="Marker")), ill=True)
_five = ["Old shortcut reads the CSV: keep first five columns and cents (CLAUDE.md)", "Landscape games: add a rotate button (web-game skill)",
         "Only count refunds that are done", "Same phone = same customer: merge, then rank", "Mark merged accounts, not new customers (refund-callback skill)"]
CARDS["five-lines"] = wide(paper("".join(ln(f"<b style='color:{CORAL}'>{i+1}</b> {t}", 13.5, fam="Inter", extra="margin-bottom:4px;padding:3px 6px;background:#FFF3B0;border-radius:4px") for i, t in enumerate(_five)), pad="10px 12px"))
CARDS["number2"] = wide(full("wide", "<rect x='144' y='30' width='120' height='150' rx='10' fill='#fff' stroke-width='4'/>" + txt(204, 150, "2", 120, CORAL, fam="Marker")
    + txt(204, 236, "+ one number: exit 2", 24, INK, fam="Marker")))
_tab = [["When…", "add"], ["Claude gets a convention or command wrong twice", "CLAUDE.md"], ["You paste the same playbook into chat a third time", "Skill"],
        ["You keep copying data from somewhere Claude can’t see", "MCP"], ["It must happen every time, without asking", "Hook"]]
CARDS["when-table"] = wide(paper(ln("Claude Code docs · when to add what", 13, GREY, "Inter")
    + table(_tab, [250, 70], {(r, 1): "#C9EBE5" for r in range(1, 5)}, 13, top=4), pad="8px 12px"))
for _i, (_a, _b, _c) in enumerate([("WHEN", "→", "ADD"), ("Wrong twice", "→", "CLAUDE.md"), ("Same playbook, 3rd time", "→", "Skill"),
                                   ("Copying data it can’t see", "→", "MCP"), ("Must happen every time", "→", "Hook")]):
    CARDS[f"r-t{_i+1}"] = tall(at(20, 80, hd(_a, 34 if _i else 44, INK, "text-align:center"), 244) + capt(_b, 40, 230)
                               + capt(f"<span style='color:{TEAL if _i else CORAL}'>{_c}</span>", 34 if _i else 44, 300), title=str(_i + 1) if _i else "")
CARDS["wall"] = wide(paper(ln("Installed plugins", 16, GREY, "Inter") + "<div style='display:grid;grid-template-columns:repeat(8,1fr);gap:5px;margin-top:8px'>"
    + "".join(f"<div style='height:30px;border:1.8px solid {INK};border-radius:4px;background:{['#fff', '#FCEBC4', '#D8EEEA', '#FBE3DC'][i % 4]}'></div>" for i in range(32)) + "</div>"), ill=True)
CARDS["rollcall"] = wide(full("wide", "<rect x='20' y='30' width='176' height='200' rx='8' fill='#DDEFEC' stroke-width='2.5'/>" + txt(108, 62, "Working", 26, TEAL, fam="Marker")
    + "".join(person(40 + i * 46, 90, 0.8, TEAL) for i in range(3)) + txt(108, 200, "a few", 20, TEAL)
    + "<rect x='212' y='30' width='176' height='200' rx='8' fill='#FBE3DC' stroke-width='2.5'/>" + txt(300, 62, "Drinking tea", 24, CORAL, fam="Marker")
    + "".join(person(222 + (i % 4) * 40, 80 + (i // 4) * 60, 0.62, CORAL, "#fff", cup=True) for i in range(8)) + txt(300, 216, "the rest?", 20, CORAL)))
CARDS["yourcount"] = wide(paper(hd("Your roll call", 28) + ln("Working: ?", 26, TEAL, extra="font-family:Marker;margin-top:12px")
    + ln("Drinking tea: ?", 26, CORAL, extra="font-family:Marker") + ln("drop your numbers in the comments", 16, GREY, extra="margin-top:8px")))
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
