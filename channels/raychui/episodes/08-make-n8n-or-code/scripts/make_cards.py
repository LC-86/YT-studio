"""第 08 期示意图卡：按审稿内容用 HTML 画成小卡，无头浏览器截图成 PNG，供快轨模板的 images 引用。

    RAYCHUI_MEDIA_ROOT=… python3 -I make_cards.py [--only name,name]

写到素材根 episodes/08-make-n8n-or-code/cards/<名>.png。卡的尺寸：横卡 816×546（步骤卡 272×182 的 3 倍），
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
OUT = MEDIA / "episodes/08-make-n8n-or-code/cards"
TMP = Path(os.environ.get("RAYCHUI_TMP", "/Volumes/MySSD/80-Runtime/tmp")) / "ep08-cards"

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
.ill{{position:absolute;right:14px;top:4px;font-family:Hand;font-size:15px;color:#7A7166}}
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
    return page("tall", t + svg(TW, TH, inner, "position:absolute;left:0;top:0"), ill)


def score(inner, ill=False):
    # 记分板卡要和示意网页小样一样醒目（make_props 要求亮度标准差 ≥ 55）：深色粗边框 + 深色底条
    frame = f"<div style='position:absolute;inset:0;border:8px solid {INK};border-radius:6px'></div>"
    strip = f"<div style='position:absolute;left:0;right:0;bottom:0;height:64px;background:{INK}'></div>"
    return page("score", full("score", inner) + frame, ill)


CARDS: dict[str, str] = {}
GREEN, RED, GREY = "#3E9A5A", "#D64533", "#7A7166"
TALL = ("pop", "q-", "git", "note")


# ---------------- 本期小部件 ----------------
def node(x, y, label, w=96, h=50, fill="#fff", status=None, size=15):
    s = f"<rect x='{x}' y='{y}' width='{w}' height='{h}' rx='9' fill='{fill}' stroke-width='3'/>" + txt(x + w / 2, y + h / 2 + 5, label, size, INK, fam="Inter", weight="800")
    if status == "ok":
        s += f"<circle cx='{x+w-4}' cy='{y+4}' r='12' fill='{GREEN}' stroke-width='2'/>" + f"<path d='M{x+w-10} {y+4} L{x+w-5} {y+9} L{x+w+3} {y-2}' stroke='#fff' stroke-width='3'/>"
    if status == "bad":
        s += f"<circle cx='{x+w-4}' cy='{y+4}' r='12' fill='{RED}' stroke-width='2'/>" + txt(x + w - 4, y + 10, "!", 18, "#fff", fam="Inter", weight="800")
    return s


def flow(x, y, labels, statuses=None, w=96, gap=34, h=50, size=15):
    s = ""
    for i, l in enumerate(labels):
        nx = x + i * (w + gap)
        s += node(nx, y, l, w, h, status=(statuses or [None] * len(labels))[i], size=size)
        if i:
            s += arrow(nx - gap + 2, y + h / 2, nx - 4, y + h / 2)
    return s


def codebox(x, y, w, lines, size=13, red=None, green=None, title=None):
    lh = size + 8
    h = len(lines) * lh + 18 + (22 if title else 0)
    s = f"<rect x='{x}' y='{y}' width='{w}' height='{h}' rx='8' fill='#FFFDF6' stroke-width='3'/>"
    oy = y + 12
    if title:
        s += f"<rect x='{x}' y='{y}' width='{w}' height='24' rx='8' fill='{INK}' stroke='none'/>" + txt(x + 10, y + 17, title, 13, "#fff", "start", "Inter", "600")
        oy += 22
    for i, l in enumerate(lines):
        ly = oy + i * lh
        if red == i + 1:
            s += f"<rect x='{x+4}' y='{ly-2}' width='{w-8}' height='{lh}' fill='#F9D3CC' stroke='none'/>"
        if green == i + 1:
            s += f"<rect x='{x+4}' y='{ly-2}' width='{w-8}' height='{lh}' fill='#CFEBD6' stroke='none'/>"
        s += txt(x + 8, ly + size - 1, f"{i+1}", size - 2, "#A89F92", "start", "Inter", "600")
        s += f"<text x='{x+30}' y='{ly+size-1}' font-family='Menlo,monospace' font-size='{size}' fill='{INK}' stroke='none' xml:space='preserve'>{l}</text>"
    return s


def term(x, y, w, lines, size=14):
    h = len(lines) * (size + 8) + 36
    s = f"<rect x='{x}' y='{y}' width='{w}' height='{h}' rx='8' fill='{INK}' stroke-width='3'/>"
    s += "".join(f"<circle cx='{x+14+i*16}' cy='{y+13}' r='5' fill='{c}' stroke='none'/>" for i, c in enumerate(["#FF5F57", "#FEBC2E", "#28C840"]))
    for i, (t, c) in enumerate(lines):
        s += f"<text x='{x+12}' y='{y+42+i*(size+8)}' font-family='Menlo,monospace' font-size='{size}' fill='{c}' stroke='none' xml:space='preserve'>{t}</text>"
    return s


def bubble(x, y, w, lines, me=True, size=16):
    h = len(lines) * (size + 7) + 18
    fill = "#FCEBC4" if me else "#fff"
    s = f"<rect x='{x}' y='{y}' width='{w}' height='{h}' rx='14' fill='{fill}' stroke-width='3'/>"
    tail = f"<path d='M{x+w-30} {y+h} L{x+w-14} {y+h+14} L{x+w-44} {y+h}' fill='{fill}' stroke-width='3'/>" if me else f"<path d='M{x+30} {y+h} L{x+14} {y+h+14} L{x+44} {y+h}' fill='{fill}' stroke-width='3'/>"
    s += tail + "".join(txt(x + 14, y + 26 + i * (size + 7), l, size, INK, "start", "Inter", "600") for i, l in enumerate(lines))
    return s


def popup(x, y, w, title, rows, size=13):
    h = 34 + len(rows) * (size + 10) + 8
    s = f"<rect x='{x}' y='{y}' width='{w}' height='{h}' rx='8' fill='#fff' stroke-width='3'/><rect x='{x}' y='{y}' width='{w}' height='26' rx='8' fill='#EDE6D6' stroke-width='3'/>"
    s += txt(x + 10, y + 18, title, 13, INK, "start", "Inter", "800") + txt(x + w - 14, y + 18, "×", 16, GREY, fam="Inter", weight="800")
    for i, r in enumerate(rows):
        s += txt(x + 10, y + 46 + i * (size + 10), r, size, INK, "start", "Inter", "600")
    return s


def person(x, y, s=1.0, color=INK):
    return (f"<g transform='translate({x},{y}) scale({s})' stroke='{color}'><circle cx='0' cy='0' r='14' fill='#fff'/>"
            f"<path d='M0 14 L0 56 M0 28 L-20 44 M0 28 L20 44 M0 56 L-14 86 M0 56 L14 86'/></g>")


def mail(x, y, s=1.0, color=INK):
    return f"<g transform='translate({x},{y}) scale({s})' stroke='{color}'><rect x='0' y='0' width='70' height='48' rx='5' fill='#fff'/><path d='M0 2 L35 28 L70 2'/></g>"


def clock(x, y, r=30, hh="M0 0 L0 -18 M0 0 L13 6"):
    return f"<g transform='translate({x},{y})'><circle cx='0' cy='0' r='{r}' fill='#fff'/><path d='{hh}'/></g>"


def laptop(x, y, s=1.0, screen=""):
    return (f"<g transform='translate({x},{y}) scale({s})'><rect x='10' y='0' width='120' height='78' rx='6' fill='#fff'/>{screen}"
            f"<path d='M0 86 L140 86 L130 96 L10 96 Z' fill='{KRAFT}'/></g>")


def cloud(x, y, s=1.0, fill="#fff"):
    return f"<g transform='translate({x},{y}) scale({s})'><path d='M20 60 C0 60 0 30 22 30 C24 8 58 4 66 24 C76 10 104 16 102 38 C122 40 120 60 100 60 Z' fill='{fill}'/></g>"


def bigx(x, y, r=14):
    return cross(x, y, RED, r)


def cap(t, size=30, color=INK, y=None):
    return txt(W / 2, y or 240, t, size, color, fam="Marker")


def sub(t, size=18, color=GREY, y=262):
    return txt(W / 2, y, t, size, color)


# ---------------- 第 1 章 ----------------
CARDS["c-api"] = wide(node(40, 80, "App A", 100, 56) + node(268, 80, "App B", 100, 56)
                      + "<path d='M146 108 L262 108' stroke-dasharray='8 8'/>" + "<rect x='186' y='88' width='36' height='42' rx='4' fill='" + KRAFT + "'/><circle cx='214' cy='110' r='3' fill='" + INK + "'/>"
                      + cap("APIs") + sub("the doors apps use to talk"))
CARDS["c-perm"] = wide("<g transform='translate(160,52)'><rect x='0' y='50' width='88' height='70' rx='8' fill='" + MUSTARD + "'/><path d='M16 50 L16 28 C16 -2 72 -2 72 28 L72 50'/><circle cx='44' cy='84' r='8' fill='" + INK + "'/></g>"
                       + cap("permissions") + sub("who may touch what"))
CARDS["c-fail"] = wide(node(40, 60, "date", 100, 40, size=14) + txt(150, 88, "→", 26) + txt(250, 88, "12/09 ? 09/12", 18, RED, fam="Inter", weight="800")
                       + node(40, 120, "API", 100, 40, size=14, status="bad") + "<path d='M150 140 L190 140 M206 140 L246 140' stroke-dasharray='5 6'/>" + bigx(198, 140, 9)
                       + cap("formats · failures", 26))
CARDS["n-form"] = wide(flow(24, 70, ["Form", "Sheet", "Notify"], [None, None, None], w=100, gap=40) + "<rect x='38' y='140' width='72' height='44' rx='4' fill='#fff' stroke-width='2'/>" + code_lines(46, 154, 2, 52)
                       + cap("form filled", 28) + sub("box = node", 18, CORAL), ill=True)
CARDS["n-sheet"] = wide(flow(24, 70, ["Form", "Sheet", "Notify"], ["ok", None, None], w=100, gap=40) + "".join(f"<rect x='{168+j*24}' y='{140+i*14}' width='24' height='14' fill='{'#D8EEEA' if i==2 else '#fff'}' stroke-width='1.5'/>" for i in range(3) for j in range(3))
                        + cap("row added", 28), ill=True)
CARDS["n-notify"] = wide(flow(24, 70, ["Form", "Sheet", "Notify"], ["ok", "ok", "ok"], w=100, gap=40) + "<rect x='160' y='140' width='120' height='30' rx='6' fill='#FCEBC4' stroke-width='2'/>" + txt(220, 161, "3 rows passed", 14, INK, fam="Inter", weight="800")
                         + cap("notification sent", 26), ill=True)
CARDS["x-field"] = wide(flow(30, 50, ["Form", "Sheet"], w=100, gap=40) + "<path d='M80 102 C80 150 120 160 160 160' stroke='" + RED + "' stroke-dasharray='6 6'/>" + node(164, 138, "Missing field?", 150, 42, fill="#FBE3D6", size=14)
                        + cap("skipped field", 28))
CARDS["x-date"] = wide(flow(30, 50, ["Form", "Sheet"], w=100, gap=40) + "<path d='M220 102 C220 150 250 160 270 160' stroke='" + RED + "' stroke-dasharray='6 6'/>" + node(250, 138, "Wrong format?", 140, 42, fill="#FBE3D6", size=14)
                       + "<path d='M80 102 C80 150 100 160 110 160' stroke='" + RED + "' stroke-opacity='0.5' stroke-dasharray='6 6'/>" + cap("wrong format", 28))
CARDS["x-api"] = wide(flow(30, 40, ["Form", "Sheet", "Notify"], [None, None, "bad"], w=96, gap=30) + node(250, 120, "API dropped?", 140, 40, fill="#FBE3D6", size=14) + node(250, 170, "retry ×3", 140, 34, size=13)
                      + "<path d='M318 92 L318 118' stroke='" + RED + "'/>" + cap("API dropped", 26, y=246))
for i in range(5):
    rows = [["Field A → data.name", "Field B → item.id"], ["date → format(MM/DD)", "if empty → skip"], ["retry: 3 times", "wait: 30 s"], ["to → {{2.email}}", "subject → {{1.title}}"], ["body → {{3.text}}", "filter: status = new"]][i]
    CARDS[f"pop{i+1}"] = tall("".join(popup(20 + k * 14, 60 + k * 22, 230, f"Node {i*3+k+4} settings", [] if k < 2 else rows, 14) for k in range(3))
                              + txt(TW / 2, 340, ["mapping", "condition", "retry rule", "email fields", "filter"][i], 30, fam="Marker")
                              + ("" if i else txt(TW / 2, 380, "no search box", 22, CORAL, fam="Marker")), ill=True, title=str(i + 1))
# 第 2 章
CARDS["o-code"] = wide(codebox(40, 40, 170, ["def run():", "  connect()", "  retry()"], 13) + "<rect x='250' y='50' width='110' height='120' rx='6' fill='" + INK + "'/>"
                       + "".join(f"<rect x='262' y='{64+i*34}' width='86' height='22' rx='3' fill='#555' stroke='none'/><circle cx='336' cy='{75+i*34}' r='4' fill='{GREEN}' stroke='none'/>" for i in range(3))
                       + cap("learn code + servers", 24))
CARDS["o-drag"] = wide(flow(40, 80, ["Form", "Sheet", "Mail"], w=88, gap=30, size=14) + "<path d='M300 160 L300 196 L310 188 L318 206 L324 203 L316 185 L328 185 Z' fill='#fff' stroke-width='2.5'/>"
                       + cap("drag boxes", 30))
CARDS["o-pick"] = wide(txt(110, 110, "code", 26, GREY, fam="Marker") + "<path d='M70 104 L150 104' stroke='" + GREY + "' stroke-width='3'/>" + txt(290, 110, "boxes", 30, INK, fam="Marker")
                       + "<ellipse cx='290' cy='100' rx='70' ry='34' stroke='" + CORAL + "' stroke-width='4' fill='none'/>" + person(200, 150, 0.7)
                       + cap("the obvious pick", 28))
CARDS["sb-old"] = score(f"<rect x='0' y='0' width='{SW}' height='{SH}' fill='#EDE6D6' stroke='none'/>" + codebox(40, 40, 300, ["sum = a + b", "print(sum)"], 18)
                        + txt(SW / 2, 200, "a few lines", 30, INK, fam="Marker"), ill=True)
CARDS["sb-agent"] = score(f"<rect x='0' y='0' width='{SW}' height='{SH}' fill='{INK}' stroke='none'/>"
                          + "".join(f"<rect x='{30+(i%3)*112}' y='{30+(i//3)*64}' width='100' height='52' rx='6' fill='{c}' stroke='#fff' stroke-width='2'/>" for i, c in enumerate(["#FCEBC4", "#D8EEEA", "#FCEBC4", "#D8EEEA", "#FCEBC4", "#D8EEEA"]))
                          + "".join(txt(80 + (i % 3) * 112, 62 + (i // 3) * 64, n, 14, INK, fam="Inter", weight="800") for i, n in enumerate(["app.py", "tests/", "config", "deploy", "README", "logs"]))
                          + txt(SW / 2, 200, "a whole project", 30, "#fff", fam="Marker"), ill=True)
CARDS["a-say"] = wide(term(20, 30, 368, [("$ Watch this YouTube channel.", "#FFFDF6"), ("  Email me a summary of each", "#FFFDF6"), ("  new video, every morning at 9.", "#FFFDF6")], 13)
                      + cap("one sentence", 28), ill=True)
CARDS["a-build"] = wide(term(20, 30, 368, [("● Write digest.py", "#FFFDF6"), ("● Write tests/test_digest.py", "#FFFDF6"), ("", "#fff")], 14) + cap("the agent builds it", 26), ill=True)
CARDS["a-test"] = wide(term(20, 30, 368, [("$ pytest", "#FFFDF6"), ("3 passed", "#7BD88F"), ("", "#fff")], 15) + check(320, 74, "#7BD88F") + cap("then tests it", 28), ill=True)
# 第 3 章
CARDS["b-boxes"] = wide(flow(20, 70, ["Start", "Read", "Send"], w=100, gap=34) + cap("boxes", 30))
CARDS["b-code"] = wide(codebox(60, 30, 290, ["on schedule(9am):", "  rows = read()", "  send(rows)"], 15) + cap("code", 30))
CARDS["b-any"] = wide(flow(20, 40, ["Start", "Read", "Send"], w=90, gap=26, h=40, size=13) + codebox(70, 100, 270, ["on schedule(9am): ..."], 13) + txt(370, 80, "=", 40, CORAL, fam="Marker")
                      + cap("same logic", 28))
QS = [("trigger", "When does it start?", "⏰"), ("data", "What data does it read?", "▦"), ("decisions", "What does it decide?", "◇"), ("action", "What does it do?", "➤"), ("error handling", "What if it fails?", "⚠")]
for i, (k, q, ic) in enumerate(QS):
    icon = f"<g stroke='{CORAL}' stroke-width='6'>{clock(TW / 2, 160, 46, 'M0 0 L0 -28 M0 0 L20 10')}</g>" if i == 0 else txt(TW / 2, 190, ic, 92, [CORAL, TEAL, MUSTARD, TEAL, RED][i], fam="Inter", weight="800")
    CARDS[f"q-{['trigger','data','decide','action','error'][i]}"] = tall(icon
                                                                         + txt(TW / 2, 290, k, 34 if len(k) < 10 else 28, INK, fam="Marker")
                                                                         + "".join(txt(TW / 2, 340 + j * 30, part, 21, GREY) for j, part in enumerate(q.split(" ", 2)[:1] + [q.split(" ", 1)[1]] if False else [q])),
                                                                         title=f"0{i+1}")
BP = ["Trigger", "Data", "Decide", "Action", "Errors"]
CARDS["sb-bp-boxes"] = score("".join(node(18 + i * 72, 70, b, 62, 64, fill=["#FBE3D6", "#D8EEEA", "#FCEBC4", "#D8EEEA", "#F9D3CC"][i], size=12) for i, b in enumerate(BP))
                             + "".join(arrow(80 + i * 72, 102, 90 + i * 72, 102) for i in range(4)) + txt(SW / 2, 200, "drawn as boxes", 30, INK, fam="Marker"), ill=True)
CARDS["sb-bp-code"] = score(f"<rect x='0' y='0' width='{SW}' height='{SH}' fill='#FFFDF6' stroke='none'/><rect x='18' y='16' width='354' height='150' rx='8' fill='{INK}'/>"
                            + "".join(f"<text x='30' y='{40+i*26}' font-family='Menlo,monospace' font-size='16' fill='{c}' stroke='none' xml:space='preserve'>{t}</text>" for i, (t, c) in enumerate([
                                ("# 1 trigger: every day 9:00", "#F4A38F"), ("# 2 data: new videos", "#8FD3C8"), ("# 3 decide: any new?", "#F3CF6B"), ("# 4 action: email summary", "#8FD3C8"), ("# 5 errors: tell me", "#F4A38F")]))
                            + txt(SW / 2, 206, "written as code", 30, INK, fam="Marker"), ill=True)
CARDS["w-human"] = wide(person(110, 70, 1.1) + flow(170, 90, ["A", "B", "C"], w=50, gap=20, h=40) + check(300, 160) + cap("for humans: easier", 26))
CARDS["w-agent"] = wide(agent(60, 80, 1.2) + "<rect x='170' y='56' width='190' height='120' rx='10' fill='#fff' stroke-dasharray='8 6'/>" + flow(186, 94, ["A", "B"], w=60, gap=36, h=40)
                        + bigx(330, 70, 12) + cap("for agents: a detour", 26))
CARDS["w-native"] = wide(agent(40, 80, 1.1) + txt(160, 100, "code", 28, TEAL, fam="Marker") + check(210, 92) + txt(160, 170, "boxes", 28, GREY, fam="Marker") + txt(236, 170, "?", 34, CORAL, fam="Marker")
                         + cap("code = native language", 24))
# 第 4 章
CARDS["d-check"] = wide("<rect x='40' y='50' width='120' height='84' rx='10' fill='" + RED + "'/><path d='M86 74 L116 92 L86 110 Z' fill='#fff' stroke='none'/>" + arrow(170, 92, 214, 92)
                        + "<rect x='226' y='44' width='120' height='96' rx='6' fill='#fff'/>" + code_lines(240, 66, 4, 90)
                        + txt(100, 40, "1", 22, CORAL, fam="Marker") + txt(286, 36, "2", 22, CORAL, fam="Marker")
                        + cap("① new video? ② transcript", 22) + sub("every morning"), ill=True)
CARDS["d-sum"] = wide("<rect x='40' y='40' width='120' height='130' rx='6' fill='#fff'/>" + code_lines(54, 64, 6, 90) + arrow(170, 105, 220, 105)
                      + "<rect x='228' y='60' width='140' height='90' rx='12' fill='#FCEBC4'/>" + txt(298, 98, "AI", 22, INK, fam="Inter", weight="800") + txt(298, 126, "summary", 18, INK, fam="Inter", weight="600")
                      + cap("③ AI summary", 26), ill=True)
CARDS["d-mail"] = wide(mail(150, 50, 1.6) + cap("④ email me", 30), ill=True)
CARDS["sb-export"] = score(f"<rect x='0' y='0' width='{SW}' height='{SH}' fill='#EDE6D6' stroke='none'/>"
                           + codebox(18, 16, 354, ['{"id": 9,', ' "module": "gmail:sendEmail",', ' "mapper": {', '  "to": "{{1.email}}",', '  "text": "{{7.summary}}"'], 13, title="blueprint-export.json")
                           + txt(SW / 2, 228, "only the platform reads this", 20, INK, fam="Marker"), ill=True)
CARDS["sb-line6"] = score(f"<rect x='0' y='0' width='{SW}' height='{SH}' fill='{INK}' stroke='none'/>"
                          + codebox(18, 16, 354, ["import feeds, ai, mail", "", "def run():", "  video = feeds.latest()", "  text = ai.summarize(video)", "  mail.send(TO, text)"], 13, red=6, title="digest.py")
                          + "<rect x='18' y='180' width='354' height='26' rx='6' fill='" + RED + "' stroke='#fff' stroke-width='2'/>"
                          + txt(SW / 2, 198, "KeyError: 'body' — digest.py line 6", 14, "#fff", fam="Inter", weight="800")
                          + "<rect x='18' y='212' width='354' height='26' rx='6' fill='" + TEAL + "' stroke='#fff' stroke-width='2'/>"
                          + txt(SW / 2, 230, "fixed → run tests again → tests passed", 14, "#fff", fam="Inter", weight="800"), ill=True)
CARDS["p-chat"] = wide("<rect x='20' y='30' width='240' height='150' rx='8' fill='#fff'/>" + flow(34, 90, ["A", "B", "C"], w=50, gap=22, h=40)
                       + "<rect x='272' y='30' width='120' height='150' rx='8' fill='#FCEBC4'/>" + txt(332, 54, "AI helper", 14, INK, fam="Inter", weight="800")
                       + bubble(282, 70, 100, ["build a", "flow"], True, 13) + cap("chat → flow", 28), ill=True)
CARDS["p-small"] = wide(flow(40, 80, ["A", "B", "C"], ["ok", "ok", "ok"], w=80, gap=40) + cap("3–5 steps", 30) + sub("quick prototype ✓"))
CARDS["p-big"] = wide("".join(f"<rect x='{20+(i%7)*54}' y='{30+(i//7)*42}' width='40' height='28' rx='5' fill='#fff' stroke-width='2'/>" for i in range(28))
                      + "".join(f"<path d='M{40+(i%6)*54} {58+(i//6)*42} L{74+((i+2)%6)*54} {72+((i+3)//6)*42}' stroke-width='1.5'/>" for i in range(18))
                      + cap("months later", 28, y=226) + sub("the flow keeps growing", 18, GREY, 254))
# 第 5 章
CARDS["m-model"] = wide(chip(110, 50, 1.5) + txt(290, 110, "NEW", 34, CORAL, fam="Marker") + cap("a new model ships", 26))
CARDS["m-nonode"] = wide("<rect x='70' y='40' width='120' height='130' rx='8' fill='#fff'/>" + "".join(node(82, 52 + i * 38, n, 96, 30, size=12) for i, n in enumerate(["Sheets", "Gmail", "Slack"]))
                         + "<rect x='230' y='70' width='120' height='60' rx='8' stroke-dasharray='7 7' stroke='" + RED + "'/>" + txt(290, 108, "new model?", 16, RED, fam="Inter", weight="800")
                         + cap("no official node yet", 24))
CARDS["m-http"] = wide(node(30, 50, "HTTP", 90, 50) + codebox(140, 30, 250, ["POST /v1/messages", "header: x-api-key", "body: {model: ...}"], 13) + cap("hand-written request", 24), ill=True)
CARDS["sb-wait"] = score(f"<rect x='0' y='0' width='{SW}' height='{SH}' fill='#EDE6D6' stroke='none'/>" + "".join(node(30 + i * 110, 60, n, 90, 50, size=13) for i, n in enumerate(["Form", "Sheet"]))
                         + "<rect x='250' y='60' width='110' height='50' rx='9' fill='#fff' stroke-dasharray='7 7' stroke='" + RED + "'/>" + txt(305, 92, "node?", 16, RED, fam="Inter", weight="800")
                         + clock(305, 160, 26) + txt(SW / 2, 228, "wait for a node", 26, INK, fam="Marker"), ill=True)
CARDS["sb-connect"] = score(f"<rect x='0' y='0' width='{SW}' height='{SH}' fill='{INK}' stroke='none'/>"
                            + "".join(f"<rect x='34' y='{24+i*52}' width='322' height='40' rx='8' fill='{c}' stroke='#fff' stroke-width='2'/>" + txt(52, 50 + i * 52, t, 17, INK, "start", "Inter", "800") for i, (t, c) in enumerate([
                                ("① connect directly", "#FCEBC4"), ("② package from GitHub", "#D8EEEA"), ("③ official API", "#FCEBC4")]))
                            + txt(SW / 2, 228, "connect it now", 28, "#fff", fam="Marker"), ill=True)
CARDS["g-tests"] = wide(term(30, 30, 348, [("$ pytest", "#FFFDF6"), ("1 failed, 2 passed", "#F4A38F"), ("$ pytest  # after the fix", "#FFFDF6"), ("3 tests passed", "#8FD3C8")], 15) + cap("run the tests", 28, y=238), ill=True)
CARDS["g-logs"] = wide(codebox(30, 30, 348, ["09:00 fetch ok", "09:01 summary ok", "09:01 send ERROR"], 14, red=3, title="run.log") + cap("read the logs", 28), ill=True)
CARDS["g-fix"] = wide("<path d='M205 50 A60 60 0 1 1 146 116' stroke-width='4'/><path d='M136 102 L146 118 L160 104' stroke-width='4'/>"
                      + txt(205, 95, "fix", 22, CORAL, fam="Marker") + txt(205, 125, "→ test", 22, TEAL, fam="Marker") + cap("fix · test again", 28, y=224), ill=False)
GIT = [("fix: pass body kwarg", "2 min ago", True), ("add summarize()", "1 day ago", False), ("init: youtube digest", "3 days ago", False), ("compare", "", False), ("undo", "", False)]
CARDS["git1"] = tall(codebox(12, 40, 260, ["- send(TO, text)", "+ send(TO,", "+   body=text)"], 13) + txt(TW / 2, 220, "fix: pass body", 22, INK, fam="Marker") + txt(TW / 2, 250, "2 min ago", 18, GREY)
                     + "<rect x='40' y='290' width='90' height='36' rx='6' fill='#FCEBC4'/>" + txt(85, 314, "Undo", 16, INK, fam="Inter", weight="800")
                     + "<rect x='150' y='290' width='100' height='36' rx='6' fill='#D8EEEA'/>" + txt(200, 314, "Compare", 16, INK, fam="Inter", weight="800"), ill=True, title="")
CARDS["git2"] = tall("<circle cx='60' cy='120' r='14' fill='" + TEAL + "'/><path d='M60 134 L60 300'/>" + txt(90, 126, "add summarize()", 18, INK, "start", "Inter", "800") + txt(90, 150, "1 day ago", 15, GREY, "start")
                     + "<circle cx='60' cy='220' r='14' fill='#fff'/>" + txt(90, 226, "init: digest", 18, INK, "start", "Inter", "800") + txt(90, 250, "3 days ago", 15, GREY, "start")
                     + txt(TW / 2, 360, "history", 30, fam="Marker"), ill=True)
CARDS["git3"] = tall(codebox(12, 60, 260, ["  text = ai.sum…", "- send(TO, text)", "+ send(TO, body=…)"], 12, red=2, green=3) + txt(TW / 2, 300, "which line", 30, fam="Marker") + txt(TW / 2, 334, "changed", 30, fam="Marker"), ill=True)
CARDS["git4"] = tall("<rect x='30' y='70' width='100' height='150' rx='6' fill='#fff'/><rect x='154' y='70' width='100' height='150' rx='6' fill='#fff'/>" + code_lines(42, 100, 5, 70) + code_lines(166, 100, 5, 70, TEAL)
                     + txt(TW / 2, 300, "compare", 32, fam="Marker"), ill=True)
CARDS["git5"] = tall("<path d='M190 160 A60 60 0 1 0 100 220' stroke-width='5'/><path d='M84 206 L100 222 L116 206' stroke-width='5'/>" + txt(TW / 2, 300, "undo in", 30, fam="Marker") + txt(TW / 2, 336, "one click", 30, CORAL, fam="Marker"), ill=True)
CARDS["h-ask"] = wide(bubble(40, 40, 320, ["Why didn't this morning's", "email go out?"], True, 17) + cap("just ask", 30), ill=True)
CARDS["h-read"] = wide("".join(f"<rect x='{40+i*120}' y='{60}' width='100' height='110' rx='6' fill='#fff'/>" + txt(90 + i * 120, 196, n, 17, INK, fam="Inter", weight="800") + code_lines(52 + i * 120, 84, 4, 70, [INK, RED, TEAL][i])
                              for i, n in enumerate(["code", "run logs", "tests"])) + cap("it reads all three", 26, y=246), ill=True)
CARDS["h-gmail"] = wide(bubble(20, 26, 370, ["Gmail authorization expired", "yesterday, so the send step", "was blocked. Re-authorize once."], False, 15)
                        + cap("Gmail expired", 28, y=228), ill=True)
# 第 6 章
CARDS["y-sched"] = wide(clock(140, 100, 46) + txt(260, 112, "9:00", 40, INK, fam="Marker") + cap("runs on schedule", 28))
CARDS["y-retry"] = wide("<path d='M200 60 A50 50 0 1 1 152 120' stroke-width='4'/><path d='M140 106 L152 122 L166 108' stroke-width='4'/>" + txt(200, 118, "×3", 26, CORAL, fam="Marker")
                        + cap("retries on crash", 28), ill=True)
CARDS["y-log"] = wide(codebox(60, 30, 290, ["09:00 run #212 ok", "09:00 run #213 ok", "09:00 run #214 ok"], 14) + cap("a record of every run", 24), ill=True)
CARDS["y-laptop"] = wide(laptop(60, 50, 1.1, txt(80, 50, "Zzz", 26, TEAL, fam="Marker")) + cloud(240, 60, 1.1, "#D8EEEA") + check(290, 150) + cap("laptop can sleep", 28))
CARDS["y-actions"] = wide("<rect x='40' y='40' width='330' height='130' rx='10' fill='#fff'/>" + txt(56, 72, "GitHub Actions", 20, INK, "start", "Inter", "800")
                          + clock(70, 104, 14) + txt(92, 110, "runs on schedule", 16, INK, "start", "Inter", "600") + mail(300, 92, 0.9, RED) + txt(56, 148, "run failed → email", 16, RED, "start", "Inter", "600")
                          + cap("schedule · alerts: yours now", 22), ill=True)
CARDS["y-host"] = wide(node(40, 60, "Netlify", 140, 60, "#D8EEEA", size=18) + node(220, 60, "Vercel", 140, 60, "#FCEBC4", size=18) + txt(W / 2, 170, "sign up → agent does most of the rest", 16, INK, fam="Inter", weight="600")
                       + cap("free to start", 26, y=238), ill=True)
# 第 7 章
def belt(x, y, w, items, broken=False):
    s = f"<rect x='{x}' y='{y}' width='{w}' height='22' rx='11' fill='#555'/>" + "".join(f"<circle cx='{x+16+i*(w-32)/5:.0f}' cy='{y+11}' r='7' fill='#999' stroke-width='2'/>" for i in range(6))
    for i, c in enumerate(items):
        s += f"<rect x='{x+20+i*(w-40)/len(items):.0f}' y='{y-40}' width='44' height='38' rx='5' fill='{c}' stroke-width='2.5'/>"
    if broken:
        s += f"<path d='M{x+w*0.55} {y-58} L{x+w*0.6} {y-36} L{x+w*0.52} {y-32} L{x+w*0.58} {y-10}' stroke='{RED}' stroke-width='5'/>"
    return s


CARDS["k-normal"] = wide(belt(40, 120, 330, ["#FCEBC4"] * 4) + check(330, 50) + cap("runs normally", 28))
CARDS["k-rare"] = wide("".join(f"<rect x='{40+i*24}' y='{60}' width='18' height='18' rx='3' fill='{GREEN if i != 9 else RED}' stroke-width='1.5'/>" for i in range(14)) + txt(W / 2, 130, "rarely fails", 22, GREY)
                       + cap("rarely fails", 28))
CARDS["k-team"] = wide(person(140, 60, 0.9) + person(205, 60, 0.9) + person(270, 60, 0.9) + check(310, 60) + cap("team knows it", 28))
CARDS["sb-belt-old"] = score(f"<rect x='0' y='0' width='{SW}' height='{SH}' fill='#EDE6D6' stroke='none'/>" + belt(30, 140, 330, ["#FCEBC4", "#D8EEEA", "#FCEBC4", "#D8EEEA"])
                             + check(320, 40) + txt(SW / 2, 228, "old line: runs fine", 26, INK, fam="Marker"), ill=True)
CARDS["sb-belt-new"] = score(f"<rect x='0' y='0' width='{SW}' height='{SH}' fill='{INK}' stroke='none'/>" + belt(30, 140, 330, ["#F9D3CC", "#FCEBC4", "#F9D3CC"], True)
                             + agent(300, 20, 0.9, "#FCEBC4") + txt(SW / 2, 228, "new line: to the agent", 26, "#fff", fam="Marker"), ill=True)
CARDS["r-js"] = wide(node(40, 50, "Node 7", 110, 110, "#FCEBC4") + codebox(170, 40, 210, ["if(x&&y.z){", " for(k in a)", "  b[k]=…}"], 13) + cap("custom JavaScript", 26))
CARDS["r-break"] = wide(flow(20, 60, ["A", "B", "C", "D"], [None, "bad", "bad", "bad"], w=70, gap=26) + txt(60, 160, "fix one", 20, TEAL, fam="Marker") + txt(270, 160, "three break", 20, RED, fam="Marker")
                        + cap("fix 1, break 3", 28))
CARDS["r-std"] = wide(codebox(40, 30, 200, ["def send():", "  ...", "def test():", "  ..."], 13) + check(270, 80) + txt(330, 92, "tests", 20, TEAL, fam="Marker")
                      + cap("standard code + tests", 24))
CARDS["v-export"] = wide(flow(20, 50, ["A", "B", "C"], w=60, gap=20, h=40) + arrow(240, 70, 280, 70) + "<rect x='290' y='30' width='90' height='110' rx='6' fill='#fff'/>" + txt(335, 90, "{ }", 26, INK, fam="Inter", weight="800")
                         + cap("export the blueprint", 26))
CARDS["v-paste"] = wide("<rect x='40' y='40' width='330' height='120' rx='12' fill='#fff'/>" + txt(60, 74, "> paste blueprint.json", 16, INK, "start", "Inter", "600") + txt(60, 106, "> turn it into a requirements doc", 16, INK, "start", "Inter", "600")
                        + cap("paste to the agent", 26), ill=True)
CARDS["v-doc"] = wide("<rect x='120' y='20' width='170' height='190' rx='6' fill='#fff'/>" + txt(205, 50, "Requirements", 18, INK, fam="Inter", weight="800") + code_lines(140, 76, 6, 130)
                      + cap("requirements doc", 26, y=244), ill=True)
# 第 8 章
CARDS["t-why"] = wide(txt(W / 2, 110, "why · when", 40, INK, fam="Marker") + clock(340, 70, 24) + cap("① why you need it", 26))
CARDS["t-hand"] = wide(person(90, 50, 0.9) + "<rect x='150' y='70' width='80' height='60' rx='6' fill='#fff'/>" + arrow(236, 100, 276, 100) + mail(286, 76, 0.9)
                       + cap("② how you do it today", 24))
CARDS["t-done"] = wide("<rect x='130' y='40' width='150' height='130' rx='8' fill='#fff'/>" + "".join(check(150, 76 + i * 36) + f"<path d='M180 {78+i*36} L260 {78+i*36}' stroke-width='3'/>" for i in range(3))
                       + cap("③ what counts as done", 24))
CARDS["t-walk"] = wide(bubble(30, 30, 350, ["If I need an API key or", "permissions, walk me", "through it step by step."], True, 16) + cap("walk me through it", 26, y=246), ill=True)
CARDS["t-key"] = wide("<circle cx='120' cy='100' r='34' fill='" + MUSTARD + "'/><circle cx='120' cy='100' r='10' fill='#fff'/><path d='M154 100 L300 100 M260 100 L260 126 M290 100 L290 120' stroke-width='6'/>"
                      + cap("API key = a password", 26) + sub("one app uses to access another"))
CARDS["t-code"] = wide("".join(f"<rect x='{30+i*124}' y='60' width='110' height='80' rx='8' fill='{c}'/>" + txt(85 + i * 124, 108, n, 16, INK, fam="Inter", weight="800") for i, (n, c) in enumerate([("write code", "#FCEBC4"), ("run tests", "#D8EEEA"), ("setup", "#FCEBC4")]))
                       + cap("code · tests · setup", 26))
NOTE = [[("Why", ["checking by hand", "takes time"]), ("When", ["every morning at 9"])],
        [("Now", ["find new videos,", "paste into AI,", "email myself"])],
        [("What I want", ["one email at 9,", "key points from", "each new video"])],
        [("Done means", ["no new videos → no email", "sending fails → tell me"])],
        [("Please", ["suggest how and", "where to deploy"]), ("I'm not technical", ["walk me through", "API keys step by step"])]]
for i, blocks in enumerate(NOTE):
    body, y = "<rect x='20' y='60' width='244' height='300' rx='6' fill='#FFFDF6'/>", 112 if len(blocks) == 1 else 100
    for h, lines in blocks:
        body += txt(TW / 2, y, h, 26 if len(h) < 12 else 22, CORAL, fam="Marker")
        y += 36
        for ln in lines:
            if i == 3:
                body += f"<path d='M30 {y-7} L254 {y-7}' stroke='#FFE45C' stroke-width='24' stroke-linecap='butt'/>"
            body += txt(TW / 2, y, ln, 17 if len(ln) > 18 else 19, INK, fam="Inter", weight="600")
            y += 30
        y += 14
    CARDS[f"note{i+1}"] = tall(body, ill=True, title=str(i + 1))
CARDS["j-what"] = wide("".join(f"<rect x='{80+i*90}' y='60' width='70' height='70' rx='8' fill='{'#FCEBC4' if i != 1 else '#fff'}'/>" for i in range(3)) + check(110, 150) + check(290, 150) + bigx(212, 160, 10)
                       + cap("decide what to automate", 22))
CARDS["j-safe"] = wide("<path d='M205 40 L280 70 L280 120 C280 160 240 185 205 196 C170 185 130 160 130 120 L130 70 Z' fill='#D8EEEA'/>" + agent(178, 90, 0.9) + cap("set the safety limits", 24))
CARDS["j-done"] = wide("<rect x='140' y='40' width='130' height='140' rx='8' fill='#fff'/>" + txt(205, 80, "DONE", 26, TEAL, fam="Marker") + "".join(check(160, 110 + i * 30) for i in range(2))
                       + cap("define what's done", 26))
CARDS["l-skip"] = wide(flow(40, 40, ["Form", "Sheet", "Notify"], w=90, gap=34) + txt(W / 2, 140, "drag-the-nodes tutorial", 20, GREY, fam="Inter", weight="800")
                       + "<path d='M70 134 L340 134' stroke='" + RED + "' stroke-width='4'/>" + cap("skip that stage", 26))
CARDS["l-cc"] = wide(agent(60, 50, 1.3) + "<rect x='170' y='60' width='200' height='90' rx='10' fill='" + INK + "'/>" + txt(270, 112, "Claude Code", 22, "#FFFDF6", fam="Inter", weight="800")
                     + cap("build with an agent", 24))
CARDS["l-codex"] = wide(agent(60, 50, 1.3, TEAL) + "<rect x='170' y='60' width='200' height='90' rx='10' fill='" + INK + "'/>" + txt(270, 112, "Codex", 24, "#FFFDF6", fam="Inter", weight="800")
                        + cap("or another agent", 24))
# 收尾
CARDS["e-skip"] = wide(txt(W / 2, 90, "Make · n8n tutorial", 22, GREY, fam="Inter", weight="800") + "<path d='M90 84 L320 84' stroke='" + RED + "' stroke-width='4'/>"
                       + "<path d='M90 120 L320 120' stroke='none'/>" + cap("just starting? skip", 26, y=180) + sub("learn an agent instead", 20, TEAL, 222))
CARDS["e-leave"] = wide(belt(40, 120, 330, ["#FCEBC4", "#D8EEEA", "#FCEBC4"]) + check(330, 50) + cap("runs fine? leave it", 26))
CARDS["e-agent"] = wide(agent(160, 50, 1.6) + cap("new? agent-first", 28))


def shoot(name: str, html: str) -> None:
    kind = "tall" if name.startswith(TALL) else "score" if name.startswith("sb-") else "wide"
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
