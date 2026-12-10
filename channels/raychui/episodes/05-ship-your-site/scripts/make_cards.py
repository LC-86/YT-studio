"""第五期示意图卡：按审稿内容用 HTML 画成小卡，无头浏览器截图成 PNG，供快轨模板的 images 引用。

    RAYCHUI_MEDIA_ROOT=… python3 -I make_cards.py [--only name,name]

写到素材根 episodes/05-ship-your-site/cards/<名>.png。卡的尺寸：横卡 816×546（步骤卡 272×182 的 3 倍），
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
OUT = MEDIA / "episodes/05-ship-your-site/cards"
TMP = Path(os.environ.get("RAYCHUI_TMP", "/Volumes/MySSD/80-Runtime/tmp")) / "ep05-cards"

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
.ill{{position:absolute;right:10px;top:6px;font-family:Hand;font-size:15px;color:#7A7166}}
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


W, H = SIZES["wide"][0] * K, SIZES["wide"][1] * K  # 408 × 273
SW, SH = SIZES["score"][0] * K, SIZES["score"][1] * K  # 390 × 258
GREY = "#7A7166"


def wide(inner, cap="", ill=False):
    c = txt(W / 2, 252, cap, 25, INK, fam="Marker") if cap else ""
    return page("wide", full("wide", inner + c), ill)


def score(inner, cap="", ill=False):
    c = txt(SW / 2, 240, cap, 24, INK, fam="Marker") if cap else ""
    return page("score", full("score", inner + c), ill)


# ---------------- 第五期小图标 ----------------
def laptop(x, y, s=1.0, screen=""):
    return (f"<g transform='translate({x},{y}) scale({s})'><rect x='10' y='0' width='120' height='78' rx='6' fill='#fff'/>"
            f"<rect x='18' y='8' width='104' height='62' rx='3' fill='#EAF3F1' stroke-width='2'/>{screen}"
            f"<path d='M0 86 L140 86 L132 96 L8 96 Z' fill='{KRAFT}'/></g>")


def phone(x, y, s=1.0, screen=""):
    return (f"<g transform='translate({x},{y}) scale({s})'><rect x='0' y='0' width='64' height='118' rx='10' fill='#fff'/>"
            f"<rect x='6' y='14' width='52' height='88' rx='3' fill='#EAF3F1' stroke-width='2'/><path d='M26 8 L38 8' stroke-width='2.5'/>{screen}</g>")


def door(x, y, label="3000", lit=True, empty=False, inside=""):
    fill = "#FFF3C4" if lit else "#D9D3C7"
    s = f"<rect x='{x}' y='{y}' width='46' height='70' rx='4' fill='{fill}'/>"
    if empty:
        s += f"<rect x='{x+6}' y='{y+8}' width='34' height='56' fill='#3A3631' stroke='none'/>"
    s += inside
    s += txt(x + 23, y - 6, label, 14, INK, fam="Inter", weight="800")
    return s


def doors(x, y, lit_idx=2, empty=False, labels=("80", "443", "3000", "5000"), inside=""):
    out = ""
    for i, lab in enumerate(labels):
        out += door(x + i * 56, y, lab, lit=(i == lit_idx and not empty), empty=(i == lit_idx and empty), inside=inside if i == lit_idx else "")
    return out


def bubble(x, y, w, h, text, size=18, tail="left"):
    tx = x + 24 if tail == "left" else x + w - 34
    return (f"<path d='M{x+10} {y} L{x+w-10} {y} Q{x+w} {y} {x+w} {y+10} L{x+w} {y+h-10} Q{x+w} {y+h} {x+w-10} {y+h} "
            f"L{tx+16} {y+h} L{tx+4} {y+h+14} L{tx+4} {y+h} L{x+10} {y+h} Q{x} {y+h} {x} {y+h-10} L{x} {y+10} Q{x} {y} {x+10} {y} Z' fill='#fff' stroke-width='2.5'/>"
            + txt(x + w / 2, y + h / 2 + size / 3, text, size))


def term(x, y, w=150, h=96, lines=("$ npm run dev",), title="terminal", dim=False):
    s = f"<rect x='{x}' y='{y}' width='{w}' height='{h}' rx='8' fill='{'#5C5852' if dim else INK}'/>"
    s += f"<circle cx='{x+12}' cy='{y+11}' r='4' fill='#FF5F57' stroke='none'/><circle cx='{x+24}' cy='{y+11}' r='4' fill='#FEBC2E' stroke='none'/><circle cx='{x+36}' cy='{y+11}' r='4' fill='#28C840' stroke='none'/>"
    s += txt(x + w - 8, y + 15, title, 11, "#BDB5A8", "end", "Inter", "600")
    for i, l in enumerate(lines):
        s += txt(x + 10, y + 40 + i * 18, l, 13, "#9BE0C9", "start", "Inter", "600")
    return s


def browser_svg(x, y, w, h, url="localhost:3000", inner=""):
    s = f"<rect x='{x}' y='{y}' width='{w}' height='{h}' rx='7' fill='#FFFDF6'/><path d='M{x} {y+22} L{x+w} {y+22}' stroke-width='2'/>"
    s += f"<circle cx='{x+12}' cy='{y+11}' r='4' fill='#FF5F57' stroke='#D9443C' stroke-width='1'/><circle cx='{x+24}' cy='{y+11}' r='4' fill='#FEBC2E' stroke='#D99A1E' stroke-width='1'/><circle cx='{x+36}' cy='{y+11}' r='4' fill='#28C840' stroke='#1E9E32' stroke-width='1'/>"
    s += f"<rect x='{x+48}' y='{y+4}' width='{w-60}' height='14' rx='4' fill='#fff' stroke-width='1.5'/>" + txt(x + 56, y + 15, url, 11, GREY, "start", "Inter", "600")
    return s + inner


def app_screen(x, y, w, h):
    """记账 App 的示意页面"""
    s = txt(x + 10, y + 42, "Budget", 16, INK, "start", "Marker")
    for i, (lab, c) in enumerate([("Coffee  $4", TEAL), ("Rent  $900", CORAL), ("Books  $22", MUSTARD)]):
        s += f"<rect x='{x+10}' y='{y+52+i*22}' width='{w*0.55}' height='16' rx='3' fill='{c}' stroke-width='1.5'/>" + txt(x + 14, y + 64 + i * 22, lab, 11, "#fff", "start", "Inter", "800")
    s += f"<rect x='{x+w*0.62}' y='{y+52}' width='{w*0.32}' height='38' rx='6' fill='{INK}'/>" + txt(x + w * 0.78, y + 70, "Analyze", 11, "#fff", fam="Inter", weight="800") + txt(x + w * 0.78, y + 84, "(AI)", 11, "#fff", fam="Inter", weight="800")
    return s


def person(x, y, s=1.0, color=TEAL, label=""):
    lab = txt(x + 20 * s, y + 98 * s, label, 15, INK, fam="Marker") if label else ""
    return (f"<g transform='translate({x},{y}) scale({s})'><circle cx='20' cy='16' r='14' fill='#fff'/><path d='M0 74 C0 40 40 40 40 74 Z' fill='{color}'/></g>{lab}")


def house(x, y, s=1.0, closed=True):
    s_ = (f"<g transform='translate({x},{y}) scale({s})'><path d='M0 50 L60 0 L120 50 Z' fill='{CORAL}'/><rect x='12' y='50' width='96' height='76' fill='#fff'/>"
          f"<rect x='24' y='66' width='30' height='26' fill='{'#D9D3C7' if closed else '#FFF3C4'}' stroke-width='2.5'/><rect x='70' y='76' width='26' height='50' fill='{'#B9AE9C' if closed else '#FFF3C4'}' stroke-width='2.5'/></g>")
    return s_


def pot(x, y, s=1.0):
    return (f"<g transform='translate({x},{y}) scale({s})'><path d='M0 10 L60 10 L54 46 L6 46 Z' fill='#9AA3A8'/><path d='M-8 14 L0 14 M60 14 L68 14' stroke-width='4'/>"
            f"<path d='M18 0 C14 -10 24 -14 20 -24 M34 0 C30 -10 40 -14 36 -24' stroke='{GREY}' stroke-width='2.5'/></g>")


def storefront(x, y, w=160, sign="OPEN 24/7", lit=True):
    s = f"<rect x='{x}' y='{y+30}' width='{w}' height='110' fill='#fff'/>"
    s += "".join(f"<path d='M{x+i*w/6} {y+30} L{x+(i+1)*w/6} {y+30} L{x+(i+1)*w/6-6} {y+52} L{x+i*w/6+6} {y+52} Z' fill='{CORAL if i%2==0 else '#fff'}' stroke-width='2'/>" for i in range(6))
    s += f"<rect x='{x+12}' y='{y+62}' width='{w*0.45}' height='60' fill='{'#FFF3C4' if lit else '#D9D3C7'}' stroke-width='2.5'/>"
    s += f"<rect x='{x+w*0.62}' y='{y+62}' width='{w*0.28}' height='78' fill='{'#FFF3C4' if lit else '#B9AE9C'}' stroke-width='2.5'/>"
    s += f"<rect x='{x+w*0.18}' y='{y}' width='{w*0.64}' height='26' rx='4' fill='{INK}'/>" + txt(x + w / 2, y + 19, sign, 14, "#FFE45C", fam="Inter", weight="800")
    return s


def server(x, y, s=1.0, on=True):
    led = TEAL if on else "#B9AE9C"
    return (f"<g transform='translate({x},{y}) scale({s})'>" + "".join(
        f"<rect x='0' y='{i*30}' width='90' height='26' rx='4' fill='{'#fff' if on else '#D9D3C7'}'/><circle cx='14' cy='{i*30+13}' r='4' fill='{led}' stroke-width='1.5'/><path d='M30 {i*30+13} L76 {i*30+13}' stroke-width='2'/>" for i in range(3)) + "</g>")


def moon(x, y, r=16):
    return f"<path d='M{x} {y-r} A{r} {r} 0 1 0 {x} {y+r} A{r*0.75} {r*0.75} 0 1 1 {x} {y-r} Z' fill='{MUSTARD}' stroke-width='2'/>"


def globe(x, y, r=56, dots=()):
    s = f"<circle cx='{x}' cy='{y}' r='{r}' fill='#DCEFEA'/><ellipse cx='{x}' cy='{y}' rx='{r*0.45}' ry='{r}' stroke-width='2'/><path d='M{x-r} {y} L{x+r} {y} M{x-r*0.85} {y-r*0.5} L{x+r*0.85} {y-r*0.5} M{x-r*0.85} {y+r*0.5} L{x+r*0.85} {y+r*0.5}' stroke-width='2'/>"
    for dx, dy, c in dots:
        s += f"<circle cx='{x+dx}' cy='{y+dy}' r='6' fill='{c}' stroke-width='2'/>"
    return s


def box(x, y, w, h, label, color=KRAFT, size=15):
    return (f"<rect x='{x}' y='{y}' width='{w}' height='{h}' rx='4' fill='{color}'/><path d='M{x} {y+h*0.28} L{x+w} {y+h*0.28}' stroke-width='2'/>"
            + txt(x + w / 2, y + h * 0.7, label, size, INK, fam="Inter", weight="800"))


def sign(x, y, w, text):
    return (f"<path d='M{x+w*0.25} {y-26} L{x+w*0.25} {y} M{x+w*0.75} {y-26} L{x+w*0.75} {y}' stroke-width='3'/><rect x='{x}' y='{y}' width='{w}' height='44' rx='6' fill='{MUSTARD}'/>"
            + txt(x + w / 2, y + 29, text, 18, INK, fam="Inter", weight="800"))


def key(x, y, s=1.0, color=MUSTARD):
    return f"<g transform='translate({x},{y}) scale({s})'><circle cx='14' cy='14' r='12' fill='{color}'/><circle cx='14' cy='14' r='4' fill='#fff'/><path d='M26 14 L64 14 L64 24 M54 14 L54 22' stroke-width='4'/></g>"


def bolt(x, y, s=1.0):
    return f"<path transform='translate({x},{y}) scale({s})' d='M22 0 L0 34 L16 34 L8 62 L36 22 L20 22 L30 0 Z' fill='{MUSTARD}' stroke-width='2.5'/>"


def warn(x, y, s=1.0, mark="!"):
    return (f"<g transform='translate({x},{y}) scale({s})'><path d='M30 0 L60 52 L0 52 Z' fill='{MUSTARD}' stroke-width='3'/>"
            + txt(30, 46, mark, 30, INK, fam="Inter", weight="800") + "</g>")


def check_box(x, y, on=False, label=""):
    s = f"<rect x='{x}' y='{y}' width='22' height='22' rx='4' fill='#fff'/>"
    if on:
        s += check(x + 2, y + 10)
    return s + txt(x + 32, y + 17, label, 17, INK, "start")


def stopwatch(x, y, text):
    return (f"<circle cx='{x}' cy='{y}' r='38' fill='#fff' stroke-width='4'/><path d='M{x-8} {y-46} L{x+8} {y-46} M{x} {y-46} L{x} {y-38}' stroke-width='4'/>"
            f"<path d='M{x} {y} L{x} {y-24} M{x} {y} L{x+16} {y+8}' stroke='{CORAL}' stroke-width='4'/>" + txt(x, y + 62, text, 20, INK, fam="Marker"))


def coin_cal(x, y, months=3):
    s = ""
    for i in range(months):
        s += f"<rect x='{x+i*62}' y='{y}' width='52' height='56' rx='4' fill='#fff'/><path d='M{x+i*62} {y+14} L{x+i*62+52} {y+14}' stroke-width='2'/>"
        s += f"<circle cx='{x+i*62+26}' cy='{y+36}' r='11' fill='{MUSTARD}' stroke-width='2'/>" + txt(x + i * 62 + 26, y + 41, "$", 13, INK, fam="Inter", weight="800")
    return s


def plug(x, y):
    return (f"<rect x='{x}' y='{y}' width='54' height='40' rx='8' fill='{TEAL}'/><path d='M{x+54} {y+12} L{x+70} {y+12} M{x+54} {y+28} L{x+70} {y+28}' stroke-width='4'/>"
            f"<rect x='{x+84}' y='{y}' width='54' height='40' rx='8' fill='#fff'/><path d='M{x+84} {y+12} L{x+78} {y+12} M{x+84} {y+28} L{x+78} {y+28}' stroke-width='3'/>")


def counter(x, y, w=170):
    s = f"<rect x='{x}' y='{y+40}' width='{w}' height='60' rx='4' fill='#fff'/><path d='M{x} {y+40} L{x+w} {y+40}' stroke-width='3'/>"
    for i, c in enumerate([CORAL, TEAL, MUSTARD]):
        s += f"<rect x='{x+16+i*52}' y='{y}' width='36' height='40' rx='3' fill='{c}' stroke-width='2'/>"
    return s


def win(x, y, label, w=130):
    return term(x, y, w, 72, ("$ start",), label)


CARDS: dict[str, str] = {}
# 第 1 章
CARDS["sam"] = wide(person(120, 60, 1.4, TEAL) + bubble(200, 50, 170, 54, "made-up example", 17) + laptop(220, 120, 0.8, app_screen(234, 118, 104, 60).replace("", "")), "Sam (an example)")
CARDS["app"] = wide(browser_svg(84, 30, 240, 176, "localhost:3000", app_screen(84, 30, 240, 176)), "a budgeting app", ill=True)
CARDS["ai-btn"] = wide(f"<rect x='120' y='50' width='170' height='70' rx='12' fill='{INK}'/>" + txt(205, 94, "Analyze my spending", 15, "#fff", fam="Inter", weight="800")
                       + arrow(205, 128, 205, 160) + bubble(110, 162, 190, 40, "where did it go?", 16), "one AI button", ill=True)
CARDS["term-run"] = wide(term(40, 50, 170, 110, ("$ npm run dev", "ready on", "localhost:3000")) + arrow(218, 104, 246, 104) + browser_svg(250, 60, 130, 96, "localhost:3000"), "Claude Code runs it", ill=True)
CARDS["sent"] = wide(phone(90, 40, 1.4) + bubble(185, 60, 180, 46, "It's done, try it!", 17, "left") + f"<rect x='190' y='126' width='150' height='26' rx='6' fill='#FFF3C4' stroke-width='2'/>" + txt(265, 144, "localhost:3000", 13, INK, fam="Inter", weight="800"), "sent to a friend", ill=True)
CARDS["unreach"] = wide(phone(160, 22, 1.55, "<path d='M14 40 L24 50 M30 40 L20 50' stroke='#7A7166' stroke-width='3'/>")
                        + txt(209, 116, "This site", 12, INK, fam="Inter", weight="800") + txt(209, 132, "can't be", 12, INK, fam="Inter", weight="800") + txt(209, 148, "reached", 12, INK, fam="Inter", weight="800"), "can't be reached", ill=True)
CARDS["two-addr"] = wide(f"<rect x='40' y='70' width='150' height='54' rx='8' fill='#fff'/>" + txt(115, 104, "google.com", 20, INK, fam="Inter", weight="800")
                         + f"<rect x='218' y='70' width='160' height='54' rx='8' fill='#FFF3C4'/>" + txt(298, 104, "localhost:3000", 18, INK, fam="Inter", weight="800")
                         + txt(204, 108, "≠", 34, CORAL, fam="Inter", weight="800") + txt(115, 152, "the internet", 16, GREY) + txt(298, 152, "this device", 16, GREY), "two different things")
CARDS["ask-self"] = wide(laptop(40, 70, 1.0) + "<path d='M150 70 C200 10 260 40 220 90' stroke-dasharray='6 6' stroke-width='3'/>" + arrow(226, 82, 152, 118, CORAL)
                         + bubble(240, 30, 150, 46, "ask… myself", 17), "the browser asks itself", ill=True)
CARDS["door3000"] = wide(doors(80, 70, 2, False, inside=f"<rect x='{80+2*56+8}' y='86' width='30' height='20' rx='3' fill='{TEAL}' stroke-width='1.5'/>"), "door 3000: open", ill=True)
CARDS["term-close"] = wide(term(50, 60, 150, 96, ("$ npm run dev",), dim=True) + cross(125, 108, CORAL, 26) + doors(220, 80, 1, False, labels=("443", "3000", "5000")).replace("#FFF3C4", "#D9D3C7"), "close it: gone", ill=True)
# 记分板：同一条链接，两台设备
CARDS["sb-laptop"] = score(laptop(40, 50, 0.9).replace("#EAF3F1", "#3A3631") + bubble(175, 30, 150, 40, "ask myself", 16) + door(210, 100, "3000", True, inside=f"<rect x='218' y='116' width='30' height='20' rx='3' fill='{TEAL}' stroke-width='1.5'/>"), "Sam's laptop", ill=True)
CARDS["sb-phone"] = score(phone(70, 40, 1.15).replace("#EAF3F1", "#3A3631") + bubble(170, 30, 150, 40, "ask myself", 16) + door(220, 100, "3000", False, empty=True), "the friend's phone", ill=True)
# 第 2 章
CARDS["dev-friend"] = wide(box(50, 90, 90, 70, "project.zip", KRAFT, 12) + arrow(150, 124, 210, 124) + laptop(220, 70, 1.0, txt(290, 112, "it runs", 16, TEAL, fam="Marker")), "a developer runs it")
CARDS["install-list"] = wide(f"<rect x='100' y='30' width='210' height='170' rx='8' fill='#fff'/>" + check_box(120, 52, False, "install tools") + check_box(120, 92, False, "install packages") + check_box(120, 132, False, "get API keys") + key(270, 160, 0.7), "the engineer's way")
CARDS["api-key"] = wide(key(110, 90, 1.6) + txt(300, 100, "= a password", 22, INK, fam="Marker") + txt(300, 130, "for a service", 18, GREY), "API key")
CARDS["tap-link"] = wide(phone(160, 22, 1.55, f"<rect x='10' y='30' width='44' height='40' rx='3' fill='{TEAL}' stroke-width='1.5'/>") + check(300, 110), "tap, nothing to install", ill=True)
CARDS["sb-kitchen"] = score(house(60, 40, 1.15, True) + pot(220, 120, 1.1).replace("#9AA3A8", "#3A3631") + person(300, 110, 0.7, TEAL), "only you get a bite")
CARDS["sb-restaurant"] = score(storefront(110, 20, 170, "RESTAURANT") + person(40, 100, 0.8, CORAL) + person(310, 100, 0.8, MUSTARD), "anyone walks in")
CARDS["store247"] = wide(storefront(124, 20, 160, "OPEN 24/7"), "a storefront that never closes")
CARDS["server"] = wide(server(90, 60, 1.2) + txt(300, 100, "runs programs", 20, INK, fam="Marker") + txt(300, 128, "for other people", 18, GREY), "a server")
CARDS["awake"] = wide(laptop(40, 90, 0.8).replace("#EAF3F1", "#3A3631") + txt(96, 200, "closed", 16, GREY) + moon(220, 60) + globe(320, 110, 48, ((-20, -20, CORAL), (24, 18, TEAL))) + server(170, 110, 0.7), "it has to stay awake")
CARDS["move-kitchen"] = wide(box(40, 110, 90, 60, "code") + box(160, 110, 100, 60, "environment", KRAFT, 13) + box(290, 110, 80, 60, "keys", MUSTARD) + arrow(80, 90, 200, 50) + arrow(330, 90, 220, 50) + server(170, 10, 0.55), "move the kitchen in")
CARDS["hang-sign"] = wide(storefront(60, 60, 140, "OPEN 24/7") + sign(220, 80, 170, "www.____.com"), "hang a sign")
CARDS["deploy3"] = wide(f"<rect x='40' y='50' width='100' height='120' rx='8' fill='#fff'/><rect x='154' y='50' width='100' height='120' rx='8' fill='#fff'/><rect x='268' y='50' width='100' height='120' rx='8' fill='#fff'/>"
                        + storefront(55, 70, 70, "24/7").replace("font-size='14'", "font-size='10'") + box(174, 100, 60, 44, "code", KRAFT, 12) + sign(280, 104, 76, ".com").replace("font-size='18'", "font-size='14'"), "= deploying")
# 第 3 章
CARDS["home-pc"] = wide(house(60, 60, 1.1, False) + f"<rect x='220' y='130' width='80' height='40' rx='6' fill='#fff'/><circle cx='236' cy='150' r='4' fill='{TEAL}'/>" + txt(260, 120, "mini PC", 16, INK, fam="Inter", weight="800"), "way 1: a machine at home")
CARDS["power-cut"] = wide(bolt(90, 50, 1.6) + f"<rect x='200' y='110' width='90' height='44' rx='6' fill='#D9D3C7'/><circle cx='216' cy='132' r='5' fill='#B9AE9C'/>" + browser_svg(220, 30, 150, 64, "your site").replace("#FFFDF6", "#D9D3C7"), "site down", ill=True)
CARDS["exposed"] = wide(house(40, 60, 1.0, False) + "".join(arrow(380, 60 + i * 40, 190, 110 + i * 10, CORAL) for i in range(3)) + warn(250, 170, 0.7), "home network exposed")
CARDS["vps-slice"] = wide(server(50, 50, 1.1) + server(150, 50, 1.1) + f"<rect x='266' y='60' width='100' height='90' rx='6' fill='#FFF3C4' stroke-dasharray='6 5'/>" + txt(316, 112, "yours", 18, INK, fam="Marker"), "way 2: rent a slice")
CARDS["shell"] = wide(f"<rect x='60' y='40' width='150' height='140' fill='#C9C2B6'/><path d='M60 40 L135 10 L210 40' fill='#B9AE9C'/>" + term(230, 60, 150, 100, ("$ _",)), "a bare concrete shell", ill=True)
CARDS["commands"] = wide(term(60, 20, 290, 190, ("$ setup os", "$ open firewall", "$ install runtime", "$ keep app running", "$ ...")), "you type every command", ill=True)
CARDS["managed"] = wide(box(130, 60, 150, 110, "server · setup · URL", KRAFT, 13) + f"<path d='M130 90 L205 60 L280 90' stroke-width='3'/>" + txt(205, 210, "", 10), "way 3: a managed platform")
CARDS["gh-once"] = wide(f"<rect x='40' y='70' width='120' height='80' rx='8' fill='#fff'/>" + txt(100, 118, "GitHub", 20, INK, fam="Inter", weight="800") + arrow(168, 110, 240, 110, TEAL, 4)
                        + f"<rect x='248' y='70' width='120' height='80' rx='8' fill='{KRAFT}'/>" + txt(308, 118, "platform", 18, INK, fam="Inter", weight="800"), "connect once")
CARDS["auto-online"] = wide(f"<rect x='50' y='60' width='70' height='90' rx='6' fill='#fff'/>" + txt(85, 112, "v2", 22, INK, fam="Marker") + arrow(128, 104, 200, 104, TEAL, 4) + browser_svg(210, 50, 160, 110, "sams-app.example"), "every update goes online", ill=True)
# 第 4 章
CARDS["specs"] = wide("".join(f"<rect x='{90+i*12}' y='{150-i*28}' width='200' height='26' rx='4' fill='{['#fff', '#FFF3C4', '#fff', '#EAF3F1', '#fff'][i]}' stroke-width='2'/>" for i in range(5)) + txt(205, 30, "1-click deploy!", 18, CORAL, fam="Marker"), "specs pile up")
CARDS["tool"] = wide(f"<path d='M140 160 L260 60' stroke-width='10'/><circle cx='268' cy='52' r='20' fill='#9AA3A8'/>" + arrow(200, 190, 320, 190, TEAL) + txt(340, 196, "your app", 16, INK, "start"), "a platform is a tool")
CARDS["three-q"] = wide("".join(f"<rect x='{40+i*116}' y='60' width='100' height='120' rx='8' fill='#fff'/>" + txt(90 + i * 116, 136, "?", 54, CORAL, fam="Marker") + txt(90 + i * 116, 52, f"Q{i+1}", 18, INK, fam="Marker") for i in range(3)), "three questions")
CARDS["front"] = wide(f"<rect x='40' y='40' width='330' height='160' fill='#fff'/><path d='M230 40 L230 200' stroke-width='3' stroke-dasharray='8 6'/>"
                      + f"<rect x='60' y='70' width='60' height='22' rx='5' fill='{TEAL}'/><rect x='60' y='104' width='140' height='20' rx='4' fill='#fff' stroke-width='2'/><circle cx='170' cy='160' r='16' fill='{MUSTARD}'/>"
                      + txt(135, 190, "dining room", 15, INK, fam="Marker") + txt(300, 130, "kitchen", 15, GREY, fam="Marker"), "front end = dining room", ill=True)
CARDS["back"] = wide(f"<rect x='40' y='40' width='330' height='160' fill='#fff'/><path d='M180 40 L180 200' stroke-width='3' stroke-dasharray='8 6'/>" + pot(230, 100, 1.1)
                     + f"<rect x='300' y='60' width='56' height='26' rx='4' fill='{INK}'/>" + txt(328, 78, "STAFF", 11, "#fff", fam="Inter", weight="800") + txt(110, 130, "dining room", 15, GREY, fam="Marker"), "back end = kitchen", ill=True)
CARDS["orders"] = wide(f"<rect x='30' y='40' width='350' height='160' fill='#fff'/><path d='M190 40 L190 200' stroke-width='3'/>"
                       + f"<rect x='40' y='14' width='130' height='22' rx='4' fill='#FFF3C4' stroke-width='2'/>" + txt(105, 30, "public URL", 12, INK, fam="Inter", weight="800") + arrow(105, 40, 105, 70)
                       + "".join(f"<rect x='60' y='{80+i*36}' width='112' height='26' rx='3' fill='#fff' stroke-width='2'/>" + txt(116, 98 + i * 36, t, 12, INK, fam="Inter", weight="800") + arrow(176, 93 + i * 36, 220, 93 + i * 36, CORAL, 2.5)
                                 for i, t in enumerate(["spending math", "log-in request", "AI key"])) + pot(260, 110, 1.0), "orders go to the kitchen", ill=True)
# 第 5 章
CARDS["counter"] = wide(counter(120, 70, 170) + txt(205, 200, "no kitchen", 16, GREY), "a display counter")
CARDS["static4"] = wide("".join(f"<rect x='{36+i*86}' y='70' width='76' height='96' rx='6' fill='#fff'/>" + txt(74 + i * 86, 128, t, 13, INK, fam="Inter", weight="800") for i, t in enumerate(["portfolio", "blog", "event", "game"])), "static sites")
CARDS["no-math"] = wide(server(90, 60, 1.0, False) + "<path d='M220 110 L260 110' stroke-width='4'/>" + f"<path d='M270 90 L290 90 L290 130 L270 130' stroke-width='4'/>" + cross(150, 100, CORAL, 30), "no server doing math")
CARDS["cdn"] = wide(globe(205, 112, 80, ((-50, -30, CORAL), (40, -40, TEAL), (-20, 40, MUSTARD), (60, 30, CORAL), (0, -10, TEAL))), "copies worldwide")
CARDS["taiwan"] = wide(globe(205, 112, 80, ((52, -10, CORAL),)) + person(290, 60, 0.6, CORAL) + arrow(256, 104, 280, 90, CORAL, 3), "Taiwan: a nearby copy")
CARDS["us"] = wide(globe(205, 112, 80, ((-52, -24, TEAL),)) + person(80, 40, 0.6, TEAL) + arrow(126, 80, 150, 88, TEAL, 3), "the US: a nearby copy")
CARDS["ask-ai"] = wide(f"<rect x='40' y='30' width='330' height='170' rx='10' fill='#fff'/>" + bubble(70, 50, 280, 66, "", 14, "right")
                       + txt(210, 78, "Is my project a purely static site,", 13, INK) + txt(210, 98, "or does it include back-end processing?", 13, INK) + txt(70, 170, "AI assistant", 14, GREY, "start", "Inter", "600"), "ask your AI", ill=True)
CARDS["checklist"] = wide(f"<rect x='90' y='40' width='230' height='150' rx='8' fill='#fff'/>" + check_box(110, 60, False, "login?") + check_box(110, 100, False, "private data?") + check_box(110, 140, False, "secret keys?"), "all empty: static")
CARDS["needs-kitchen"] = wide(f"<rect x='40' y='40' width='200' height='150' rx='8' fill='#fff'/>" + check_box(60, 60, True, "login") + check_box(60, 100, True, "saves data") + check_box(60, 140, True, "calls AI") + pot(270, 110, 1.1), "needs a back end")
# 第 6 章
CARDS["diner"] = wide(f"<rect x='60' y='50' width='290' height='140' fill='#fff'/>" + counter(80, 100, 120).replace("y='140'", "y='140'") + pot(260, 120, 0.9), "one room, one project")
CARDS["nextjs"] = wide(f"<rect x='80' y='40' width='250' height='150' rx='8' fill='{KRAFT}'/>" + f"<rect x='100' y='70' width='100' height='90' rx='5' fill='#fff' stroke-width='2'/>" + txt(150, 120, "screens", 15, INK, fam="Inter", weight="800")
                       + f"<rect x='212' y='70' width='100' height='90' rx='5' fill='#fff' stroke-width='2'/>" + txt(262, 120, "database", 15, INK, fam="Inter", weight="800") + txt(205, 30, "Next.js", 20, INK, fam="Inter", weight="800"), "screens + logic together")
CARDS["easy-deploy"] = wide(f"<rect x='50' y='80' width='120' height='80' rx='6' fill='{KRAFT}'/>" + txt(110, 126, "project", 16, INK, fam="Inter", weight="800") + arrow(178, 120, 238, 120, TEAL, 4)
                            + f"<rect x='246' y='70' width='120' height='100' rx='8' fill='#fff'/>" + check(282, 112) + check(312, 112), "both halves at once")
CARDS["two-bldg"] = wide(house(40, 60, 1.0, False) + house(250, 60, 1.0, False) + txt(100, 210, "screens", 15, INK, fam="Marker") + txt(310, 210, "kitchen", 15, INK, fam="Marker"), "two separate projects")
CARDS["request"] = wide(house(30, 70, 0.9, False) + house(270, 70, 0.9, False) + "<path d='M140 150 L270 150' stroke-width='10' stroke='#9AA3A8'/>" + f"<rect x='176' y='118' width='62' height='24' rx='3' fill='#fff' stroke-width='2'/>" + txt(207, 135, "request", 11, INK, fam="Inter", weight="800"), "asks the kitchen for data")
CARDS["two-places"] = wide(house(50, 70, 0.8, False) + house(270, 70, 0.8, False) + arrow(100, 60, 100, 30) + arrow(320, 60, 320, 30) + txt(100, 22, "place A", 14, INK, fam="Inter", weight="800") + txt(320, 22, "place B", 14, INK, fam="Inter", weight="800") + "<path d='M150 150 L270 150' stroke-dasharray='8 6' stroke-width='3'/>", "deploy in two places")
CARDS["sb-one"] = score(win(110, 60, "app", 170) + check(190, 180), "one window", ill=True)
CARDS["sb-two"] = score(win(40, 50, "back end", 140) + win(210, 80, "front end", 140) + check(190, 190), "two windows, both open", ill=True)
# 第 7 章
CARDS["always-on"] = wide(server(150, 60, 1.2, True) + "".join(f"<path d='M{140+i*60} 40 L{150+i*60} 30' stroke='{MUSTARD}' stroke-width='3'/>" for i in range(3)), "never switches off")
CARDS["long-jobs"] = wide("".join(f"<rect x='{36+i*116}' y='60' width='104' height='110' rx='8' fill='#fff'/>" + txt(88 + i * 116, 120, t, 14, INK, fam="Inter", weight="800") + txt(88 + i * 116, 145, s, 12, GREY)
                                   for i, (t, s) in enumerate([("video", "10+ min"), ("scraper", "on a schedule"), ("live chat", "always on")])), "long-running jobs")
CARDS["midnight"] = wide(moon(110, 70, 26) + server(190, 60, 1.1, True) + coin_cal(120, 170, 3).replace("y='170'", "y='170'"), "power at midnight, fixed fee")
CARDS["sleep"] = wide(server(150, 60, 1.2, False) + txt(290, 60, "z z", 30, GREY, fam="Marker"), "off most of the time")
CARDS["wake-tap"] = wide(f"<circle cx='100' cy='120' r='36' fill='{CORAL}'/>" + txt(100, 127, "tap", 18, "#fff", fam="Marker") + arrow(146, 120, 196, 120) + server(220, 70, 1.0, True) + txt(265, 190, "milliseconds", 15, GREY), "wakes on a tap", ill=True)
CARDS["pay-use"] = wide(server(70, 70, 1.0, False) + txt(190, 70, "z z", 24, GREY, fam="Marker") + f"<rect x='230' y='70' width='140' height='90' rx='10' fill='#fff'/>" + txt(300, 102, "this month", 14, GREY) + txt(300, 145, "$0", 40, CORAL, fam="Marker"), "nobody using it: $0")
CARDS["sam-q1"] = wide(check_box(110, 70, True, "login") + check_box(110, 110, True, "calls AI") + pot(280, 90, 0.9), "back end: yes")
CARDS["sam-q2"] = wide(win(130, 60, "app", 150) + txt(205, 180, "just one window", 16, GREY), "full-stack (Next.js)", ill=True)
CARDS["sam-q3"] = wide(stopwatch(205, 100, "3–5 seconds"), "short button presses")
# 第 8 章
CARDS["box-static"] = wide(f"<rect x='40' y='30' width='330' height='180' rx='10' fill='#FFF3C4' stroke-dasharray='8 6'/>" + browser_svg(90, 50, 230, 140, "event-page.example", txt(205, 130, "read-only page", 16, INK, fam="Marker")), "static hosting", ill=True)
CARDS["email-form"] = wide(browser_svg(80, 30, 250, 170, "event-page.example", f"<rect x='110' y='90' width='190' height='26' rx='4' fill='#fff' stroke-width='2'/>" + txt(118, 108, "you@email", 12, GREY, "start", "Inter", "600")
                                                                                   + f"<rect x='150' y='130' width='110' height='30' rx='6' fill='{TEAL}'/>" + txt(205, 150, "Sign up", 14, "#fff", fam="Inter", weight="800")), "a built-in form", ill=True)
CARDS["box-serverless"] = wide(f"<rect x='40' y='30' width='330' height='180' rx='10' fill='#EAF3F1' stroke-dasharray='8 6'/>" + browser_svg(70, 50, 170, 130, "sams-app.example", app_screen(70, 50, 170, 130)) + server(270, 80, 0.8, False) + txt(306, 190, "wakes on tap", 13, GREY), "serverless hosting", ill=True)
CARDS["box-always"] = wide(f"<rect x='40' y='30' width='330' height='180' rx='10' fill='#FBE1DA' stroke-dasharray='8 6'/>" + server(90, 70, 1.0, True) + txt(270, 90, "scraper", 15, INK, fam="Inter", weight="800") + txt(270, 120, "live chat", 15, INK, fam="Inter", weight="800") + txt(270, 150, "back end", 15, INK, fam="Inter", weight="800"), "always-on hosting")
CARDS["signup"] = wide(browser_svg(90, 30, 230, 170, "platform.example", txt(205, 80, "Create account", 16, INK, fam="Inter", weight="800") + f"<rect x='130' y='96' width='150' height='22' rx='4' fill='#fff' stroke-width='2'/><rect x='130' y='126' width='150' height='22' rx='4' fill='#fff' stroke-width='2'/>"
                                                                            + f"<rect x='160' y='158' width='90' height='26' rx='6' fill='{INK}'/>" + txt(205, 176, "Sign up", 13, "#fff", fam="Inter", weight="800")), "you do this part", ill=True)
CARDS["skip-dash"] = wide("".join(f"<rect x='{70+(i%4)*70}' y='{50+(i//4)*40}' width='60' height='30' rx='4' fill='#fff' stroke-width='2'/>" for i in range(12)) + "<path d='M60 200 L360 40' stroke='" + CORAL + "' stroke-width='6'/>", "skip the dashboard")
CARDS["mcp"] = wide(f"<rect x='40' y='80' width='90' height='70' rx='10' fill='#fff'/>" + txt(85, 122, "AI", 22, INK, fam="Marker") + plug(140, 95) + f"<rect x='290' y='80' width='90' height='70' rx='10' fill='{KRAFT}'/>" + txt(335, 120, "platform", 14, INK, fam="Inter", weight="800") + txt(210, 70, "MCP", 18, TEAL, fam="Inter", weight="800"), "MCP: a connector")
CARDS["ai-deploy"] = wide(f"<rect x='70' y='70' width='90' height='70' rx='10' fill='#fff'/>" + txt(115, 112, "AI", 22, INK, fam="Marker") + arrow(166, 104, 220, 104) + f"<rect x='228' y='76' width='120' height='56' rx='10' fill='{TEAL}'/>" + txt(288, 111, "Deploy", 20, "#fff", fam="Inter", weight="800"), "AI deploys it for you", ill=True)
# 收尾
CARDS["rent-move-hang"] = CARDS["deploy3"].replace("= deploying", "rent · move · hang")
CARDS["link-opens"] = wide(phone(160, 22, 1.55, app_screen(170, 40, 70, 90).replace("", "")) + check(310, 110), "now the link opens", ill=True)
CARDS["decide"] = wide(person(80, 60, 1.2, TEAL) + "".join(f"<rect x='{140+i*24}' y='{60+i*6}' width='40' height='54' rx='4' fill='#fff' stroke-width='2'/>" for i in range(3)) + txt(230, 30, "", 10)
                       + f"<rect x='270' y='100' width='60' height='50' rx='10' fill='#fff'/>" + txt(300, 132, "AI", 18, INK, fam="Marker") + box(300, 160, 60, 40, "chores", KRAFT, 11), "you decide, AI does chores")
CARDS["online-safe"] = wide(warn(170, 50, 1.2) + txt(205, 170, "online ≠ safe", 22, CORAL, fam="Marker"), "a warning")
CARDS["simple-path"] = wide("<path d='M40 190 C120 150 160 190 240 150' stroke-width='4' stroke-dasharray='8 6'/>" + f"<rect x='270' y='60' width='100' height='140' rx='6' fill='{INK}'/>" + txt(320, 140, "security", 14, "#fff", fam="Inter", weight="800"), "a whole field of its own")
CARDS["which-box"] = wide("".join(f"<rect x='{40+i*116}' y='70' width='100' height='100' rx='8' fill='{c}' stroke-dasharray='6 5'/>" for i, c in enumerate(["#FFF3C4", "#EAF3F1", "#FBE1DA"])) + txt(205, 50, "?", 36, CORAL, fam="Marker"), "which box is yours?")


def shoot(name: str, html: str) -> None:
    kind = "score" if name.startswith("sb-") else "wide"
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
    ap.add_argument("--sheet", default="", help="另存一张总览图")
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
