"""第三期示意图卡：按审稿内容用 HTML 画成小卡，无头浏览器截图成 PNG，供快轨模板的 images 引用。

    RAYCHUI_MEDIA_ROOT=… python3 -I make_cards.py [--only name,name]

写到素材根 episodes/07-hooks/cards/<名>.png。卡的尺寸：横卡 816×546（步骤卡 272×182 的 3 倍），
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
OUT = MEDIA / "episodes/07-hooks/cards"
TMP = Path(os.environ.get("RAYCHUI_TMP", "/Volumes/MySSD/80-Runtime/tmp")) / "ep07-cards"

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
.ill{{position:absolute;right:24px;bottom:18px;font-family:Hand;font-size:15px;color:#7A7166}}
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
            f"<body style='--w:{w*K}px;--h:{h*K}px'>{body}{(chr(60)+'div class=ill style="' + ('' if kind == 'score' else 'top:auto;bottom:24px;right:30px' if 'class=req' in body else 'top:6px;bottom:auto;right:14px') + '">Illustration</div>') if ill else ''}</body></html>")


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
ORANGE, GREEN = "#F08A24", TEAL


def sticky(x, y, w=150, h=120, lines=(), color="#FFE45C", rot=-3, size=19):
    t = "".join(txt(w / 2, 40 + i * (size + 8), l, size, INK, fam="Hand") for i, l in enumerate(lines))
    return (f"<g transform='translate({x},{y}) rotate({rot} {w/2} {h/2})'><rect x='0' y='0' width='{w}' height='{h}' fill='{color}' stroke-width='2.5'/>"
            f"<path d='M{w-26} {h} L{w} {h-26}' stroke-width='2'/>{t}</g>")


def door(x, y, s=1.0, opened=True, face=False):
    gap = 30 if opened else 0
    f = ("<circle cx='34' cy='60' r='4' fill='#26231F'/><circle cx='56' cy='60' r='4' fill='#26231F'/><ellipse cx='45' cy='80' rx='8' ry='10' fill='#fff'/>" if face else "")
    return (f"<g transform='translate({x},{y}) scale({s})'><rect x='-10' y='-26' width='200' height='16' rx='3' fill='{KRAFT}'/>"
            f"<rect x='{70-gap}' y='-6' width='18' height='8' rx='2' fill='{CORAL}'/>"
            f"<rect x='0' y='0' width='{90-gap}' height='150' fill='#D8EEEA'/><rect x='{90+gap}' y='0' width='{90-gap}' height='150' fill='#D8EEEA'/>"
            f"<g transform='translate({0 if not opened else -gap/2},0)'>{f}</g>"
            f"<path d='M-20 150 L200 150' stroke-width='4'/></g>")


def person(x, y, s=1.0):
    return (f"<g transform='translate({x},{y}) scale({s})'><circle cx='0' cy='0' r='10' fill='#fff'/><path d='M0 10 L0 40 M0 18 L-14 30 M0 18 L14 30 M0 40 L-10 62 M0 40 L10 62'/></g>")


def hook_icon(x, y, s=1.0, color=CORAL):
    return (f"<g transform='translate({x},{y}) scale({s})'><path d='M20 0 L20 46 C20 70 -14 70 -14 46 L-14 38' stroke='{color}' stroke-width='7'/>"
            f"<path d='M-22 46 L-14 34 L-6 46' stroke='{color}' stroke-width='5'/><circle cx='20' cy='-6' r='7' fill='#fff' stroke='{color}' stroke-width='4'/></g>")


def gear(x, y, r=26, color=TEAL):
    import math
    teeth = "".join(f"<rect x='{-6}' y='{-r-8}' width='12' height='12' fill='{color}' transform='rotate({a})' stroke-width='2'/>" for a in range(0, 360, 45))
    return f"<g transform='translate({x},{y})'>{teeth}<circle r='{r}' fill='{color}'/><circle r='{r*0.38}' fill='#fff'/></g>"


def terminal(x, y, w, h, lines, title="terminal"):
    s = f"<rect x='{x}' y='{y}' width='{w}' height='{h}' rx='8' fill='{INK}'/><circle cx='{x+14}' cy='{y+13}' r='4.5' fill='#FF5F57' stroke='none'/><circle cx='{x+28}' cy='{y+13}' r='4.5' fill='#FEBC2E' stroke='none'/><circle cx='{x+42}' cy='{y+13}' r='4.5' fill='#28C840' stroke='none'/>"
    for i, (t, c) in enumerate(lines):
        s += f"<text x='{x+14}' y='{y+46+i*24}' font-family='Menlo,monospace' font-size='15' fill='{c}' stroke='none'>{t}</text>"
    return s


def funnel(x, y, s=1.0, out=("Edit", "Write")):
    lab = "".join(f"<rect x='{-60+i*62}' y='118' width='56' height='24' rx='4' fill='{TEAL}' stroke-width='2'/>" + txt(-32 + i * 62, 135, o, 14, "#fff", fam="Inter", weight="800") for i, o in enumerate(out))
    return (f"<g transform='translate({x},{y}) scale({s})'><path d='M-90 0 L90 0 L18 70 L18 104 L-18 104 L-18 70 Z' fill='{KRAFT}'/>{lab}</g>")


def toolchip(x, y, t, color="#fff", tc=INK, w=62):
    return f"<rect x='{x}' y='{y}' width='{w}' height='24' rx='4' fill='{color}' stroke-width='2'/>" + txt(x + w / 2, y + 17, t, 14, tc, fam="Inter", weight="800")


def bubble(x, y, w, h, lines, size=20):
    t = "".join(txt(x + w / 2, y + 34 + i * (size + 6), l, size, fam="Hand") for i, l in enumerate(lines))
    return (f"<path d='M{x} {y+10} Q{x} {y} {x+10} {y} L{x+w-10} {y} Q{x+w} {y} {x+w} {y+10} L{x+w} {y+h-10} Q{x+w} {y+h} {x+w-10} {y+h} "
            f"L{x+60} {y+h} L{x+34} {y+h+26} L{x+38} {y+h} L{x+10} {y+h} Q{x} {y+h} {x} {y+h-10} Z' fill='#fff'/>{t}")


def json_card(x, y, w, h, rows, title=".claude/settings.json", hi=None):
    s = f"<rect x='{x}' y='{y}' width='{w}' height='{h}' rx='8' fill='#FFFDF6'/><rect x='{x}' y='{y}' width='{w}' height='24' rx='8' fill='#EDE6D6' stroke-width='2'/>"
    s += f"<text x='{x+12}' y='{y+17}' font-family='Menlo,monospace' font-size='13' fill='{GREY}' stroke='none'>{title}</text>"
    for i, r in enumerate(rows):
        yy = y + 48 + i * 24
        if hi is not None and i == hi:
            s += f"<rect x='{x+6}' y='{yy-17}' width='{w-12}' height='23' rx='4' fill='none' stroke='{CORAL}' stroke-width='3'/>"
        s += f"<text x='{x+14}' y='{yy}' font-family='Menlo,monospace' font-size='14' fill='{TEAL}' stroke='none'>{r}</text>"
    return s


def gate(x, y, s=1.0, down=True):
    arm = f"<path d='M14 30 L150 30' stroke='{CORAL}' stroke-width='9'/>" if down else f"<path d='M14 30 L70 -50' stroke='{TEAL}' stroke-width='9'/>"
    return f"<g transform='translate({x},{y}) scale({s})'><rect x='0' y='10' width='20' height='90' rx='4' fill='{KRAFT}'/>{arm}<circle cx='10' cy='30' r='8' fill='{INK}'/></g>"


def guard(x, y, s=1.0):
    return (f"<g transform='translate({x},{y}) scale({s})'><path d='M-18 -8 L18 -8 L14 -20 L-14 -20 Z' fill='{INK}'/><circle cx='0' cy='4' r='13' fill='#fff'/>"
            f"<rect x='-16' y='18' width='32' height='40' rx='6' fill='#BFD3E6'/><path d='M-8 58 L-8 80 M8 58 L8 80'/></g>")


def judge(x, y, s=1.0):
    return (f"<g transform='translate({x},{y}) scale({s})'><circle cx='0' cy='4' r='13' fill='#fff'/><circle cx='-5' cy='3' r='4'/><circle cx='6' cy='3' r='4'/>"
            f"<rect x='-16' y='18' width='32' height='40' rx='6' fill='{MUSTARD}'/><path d='M-8 58 L-8 80 M8 58 L8 80'/></g>")


def stamp(x, y, t="PASS", color=TEAL, r=-12):
    return (f"<g transform='translate({x},{y}) rotate({r})'><rect x='-56' y='-24' width='112' height='48' rx='6' fill='none' stroke='{color}' stroke-width='5'/>"
            + txt(0, 12, t, 30, color, fam="Marker") + "</g>")


def article(x, y, w=170, h=150, marks=True):
    s = f"<rect x='{x}' y='{y}' width='{w}' height='{h}' rx='6' fill='#fff'/>" + code_lines(x + 14, y + 26, 7, w - 34, "#B9B0A2")
    if marks:
        for i in (1, 3, 5):
            s += f"<rect x='{x+8}' y='{y+16+i*16}' width='{w-16}' height='16' rx='3' fill='none' stroke='{CORAL}' stroke-width='2.5'/>"
    return s


def timeline_strip(x, y, w, lit=None, labels=("SessionStart", "PreToolUse", "[tool runs]", "PostToolUse", "Stop")):
    s = f"<path d='M{x} {y} L{x+w} {y}' stroke-width='4'/>" + arrow(x + w - 20, y, x + w + 6, y)
    n = len(labels)
    for i, l in enumerate(labels):
        cx = x + 16 + i * (w - 32) / (n - 1)
        on = lit is None or i in (lit if isinstance(lit, (list, tuple)) else [lit])
        col = CORAL if (lit is not None and on) else (INK if i != 2 else GREY)
        s += f"<circle cx='{cx:.0f}' cy='{y}' r='{9 if on else 6}' fill='{col if on else '#fff'}' stroke='{col}' stroke-width='3'/>"
        s += txt(cx, y + (32 if i % 2 == 0 else -18), l, 12, col, fam="Inter", weight="800")
    return s


def req_card(title, lines, hl):
    rows = "".join(f"<div style='margin:3px 0'>{l}</div>" for l in lines)
    for h in hl:
        rows = rows.replace(h, f"<span class=hl>{h}</span>")
    return ("<div class=req style='position:absolute;inset:14px;background:#FFFDF6;border:2.5px solid #26231F;border-radius:8px;padding:12px 16px;color:#26231F;font:600 13.4px/1.32 Inter'>"
            f"<div style='font:20px Marker;margin-bottom:4px'>{title}</div>{rows}</div>")


def label(t, size=28):
    return txt(W / 2, 250, t, size, fam="Marker")


# ---------- 冷开场后、第 1 章：便签 vs 门 ----------
CARDS["note-claude"] = wide(f"<rect x='110' y='22' width='190' height='190' rx='6' fill='#fff'/>" + txt(205, 50, "CLAUDE.md", 20, INK, fam="Inter", weight="800")
                            + code_lines(130, 74, 2, 150, "#B9B0A2") + txt(130, 128, "• Run the tests after edits", 14, INK, "start", "Inter", "600")
                            + txt(130, 152, "• Stop before risky git", 14, INK, "start", "Inter", "600") + label("project facts + rules", 24))
CARDS["note-tries"] = wide(sticky(120, 40, 170, 140, ["Always run", "the tests"]) + txt(205, 250, "“tries its best”", 26, fam="Marker"))
CARDS["note-noguar"] = wide(sticky(70, 50, 130, 110, ["run tests"], size=18) + "<rect x='250' y='80' width='56' height='56' rx='6' fill='#fff' stroke-width='4'/>"
                            + txt(278, 170, "never ticked", 18, GREY) + label("no guarantee", 30))
CARDS["door-sensor"] = wide(door(115, 50, 0.95, opened=False) + person(70, 120, 1.0) + "<path d='M50 196 L110 196' stroke='" + MUSTARD + "' stroke-width='8'/>" + label("step on the sensor…", 26))
CARDS["door-open"] = wide(door(115, 50, 0.95, opened=True) + person(205, 120, 1.0) + txt(340, 70, "every", 24, CORAL, fam="Marker") + txt(340, 100, "time", 24, CORAL, fam="Marker") + label("…the door opens", 26))
CARDS["door-tired"] = wide(door(115, 40, 0.95, opened=True, face=True) + f"<rect x='290' y='60' width='116' height='44' rx='4' fill='#fff' stroke-width='2.5'/>" + txt(348, 88, "no negotiation", 13, INK, fam="Inter", weight="800") + label("tired? opens anyway", 26))
CARDS["half-moment"] = wide(f"<rect x='20' y='70' width='368' height='70' rx='6' fill='#fff'/>" + txt(34, 100, "whenever Claude finishes", 19, INK, "start") + txt(34, 126, "editing code, run the tests", 19, GREY, "start")
                            + f"<path d='M30 106 L250 106' stroke='{ORANGE}' stroke-width='8' opacity='.7'/>" + label("moment = event", 30))
CARDS["half-action"] = wide(f"<rect x='20' y='70' width='368' height='70' rx='6' fill='#fff'/>" + txt(34, 100, "whenever Claude finishes", 19, GREY, "start") + txt(34, 126, "editing code, run the tests", 19, INK, "start")
                            + f"<path d='M140 136 L290 136' stroke='{GREEN}' stroke-width='8' opacity='.7'/>" + label("action", 30))
CARDS["half-tied"] = wide(f"<rect x='30' y='80' width='140' height='50' rx='6' fill='#FCE3C7'/>" + txt(100, 112, "moment", 22, INK, fam="Marker")
                          + f"<rect x='238' y='80' width='140' height='50' rx='6' fill='#D8EEEA'/>" + txt(308, 112, "action", 22, INK, fam="Marker") + hook_icon(196, 64, 1.0) + label("a hook ties them", 28))
CARDS["sb-note"] = score(sticky(30, 34, 150, 120, ["Always run", "the tests"]) + robot(250, 60, 1.1) + txt(278, 40, "?", 34, CORAL, fam="Marker") + txt(SW / 2, 232, "the model decides", 24), ill=False)
CARDS["sb-door"] = score(door(40, 60, 0.75, opened=True) + gear(300, 110, 30) + txt(SW / 2, 232, "the software runs it", 24))
CARDS["terms-map"] = wide(f"<rect x='60' y='30' width='290' height='170' rx='8' fill='#fff'/>" + "".join(txt(90 + (i % 3) * 95, 70 + (i // 3) * 46, t, 16, GREY, "start", "Inter", "600") for i, t in enumerate(["Skill", "MCP", "Agent", "Plan", "Hook", "Context"]))
                          + "<ellipse cx='205' cy='111' rx='38' ry='20' stroke='" + CORAL + "' stroke-width='3'/>" + label("one line, last time", 26))

# ---------- 第 2 章：说一次 / 写下来 / 做成 hook ----------
CARDS["split-say"] = wide(bubble(110, 50, 190, 90, ["just say it"], 26) + label("one-off", 30))
CARDS["split-write"] = wide(sticky(130, 40, 150, 120, ["CLAUDE.md"], size=22) + label("project rule", 30))
CARDS["split-hook"] = wide(door(120, 50, 0.9, opened=True) + check(330, 90) + label("must happen", 30))
CARDS["json-lines"] = wide(json_card(70, 30, 270, 160, ['"hooks": {', '  "PostToolUse": [ … ]', '}', '']) + label("a few lines of JSON", 26), ill=True)
CARDS["json-path"] = wide(folder(40, 70, 1.0) + arrow(150, 110, 190, 110) + f"<rect x='196' y='92' width='190' height='38' rx='6' fill='#fff'/>"
                          + f"<text x='206' y='117' font-family='Menlo,monospace' font-size='14' fill='{TEAL}' stroke='none'>.claude/settings.json</text>" + label("inside your project", 26), ill=True)
CARDS["json-layers"] = wide("".join(f"<circle cx='{110+i*95}' cy='110' r='34' fill='{c}'/>" + txt(110 + i * 95, 122, str(i + 1), 34, "#fff", fam="Marker") for i, c in enumerate([CORAL, MUSTARD, TEAL])) + label("read 3 layers", 30))

# ---------- 第 3 章：三层 ----------
ROWS3 = ['"PostToolUse": [{', '  "matcher": "Edit|Write",', '  "command": "npm run lint"', '}]']
CARDS["l-event"] = wide(json_card(40, 22, 330, 150, ROWS3, hi=0) + label("① event: when?", 28), ill=True)
CARDS["l-matcher"] = wide("".join(toolchip(40 + i * 66, 22, t) for i, t in enumerate(["Read", "Grep", "Bash", "Edit", "Write"])) + funnel(205, 70, 0.9) + label("② matcher: which?", 28))
CARDS["l-handler"] = wide(json_card(30, 22, 250, 110, ['"command":', '  "npm run lint"'], title="handler", hi=1)
                          + "<circle cx='330' cy='96' r='30' fill='#fff' stroke-width='4'/><path d='M352 118 L380 146' stroke-width='7'/><path d='M312 96 C320 86 330 106 342 94' stroke='" + CORAL + "' stroke-width='3'/>"
                          + label("③ handler: what?", 28), ill=True)

# ---------- 第 4 章：时间线 ----------
CARDS["ev-many"] = wide("".join(f"<rect x='{30+(i%11)*33}' y='{40+(i//11)*40}' width='26' height='30' rx='4' fill='#fff' stroke-width='2'/>" for i in range(31)) + label("31 events (Aug 2026)", 26))
CARDS["ev-four"] = wide("".join(f"<rect x='{30+(i%11)*33}' y='{40+(i//11)*40}' width='26' height='30' rx='4' fill='{CORAL if i in (3, 9, 14, 25) else '#EDE6D6'}' stroke='{INK if i in (3, 9, 14, 25) else '#C9C2B6'}' stroke-width='2'/>" for i in range(31)) + label("you need 4", 30))
CARDS["ev-line"] = wide(timeline_strip(30, 120, 340) + label("one timeline", 30))
for i, (n, lab, sub) in enumerate([("r-session", "SessionStart", "session begins"), ("r-pre", "PreToolUse", "picked a tool, not used yet"),
                                   ("r-tool", "[ tool runs ]", "Edit · Bash · …"), ("r-post", "PostToolUse", "tool succeeded"), ("r-stop", "Stop", "turn ends")]):
    col = GREY if i == 2 else CORAL
    CARDS[n] = tall(f"<circle cx='{TW/2}' cy='150' r='42' fill='{col}'/>" + txt(TW / 2, 166, str(i + 1) if i != 2 else "·", 44, "#fff", fam="Marker")
                    + txt(TW / 2, 250, lab, 22, INK, fam="Inter", weight="800") + "".join(txt(TW / 2, 290 + j * 26, w, 19, GREY) for j, w in enumerate(sub.split(", ")))
                    + arrow(TW / 2 - 60, 380, TW / 2 + 60, 380, INK), title=f"{i+1}")
CARDS["lint-post"] = wide(timeline_strip(30, 110, 340, lit=3) + "<circle cx='292' cy='170' r='16' fill='#fff' stroke-width='3'/><path d='M303 181 L318 196' stroke-width='5'/>" + label("syntax check sits here", 26))
CARDS["ts-filter"] = wide(funnel(130, 30, 0.75) + "<rect x='250' y='120' width='120' height='40' rx='6' fill='#fff' stroke-width='3'/>" + txt(310, 146, "only .ts", 18, INK, fam="Inter", weight="800")
                          + toolchip(286, 60, ".md", "#EDE6D6", GREY, 50) + cross(352, 72, CORAL, 9) + label("a second gate", 28))
CARDS["h-types"] = wide("".join(toolchip(16 + i * 78, 70, t, TEAL if t == "command" else "#fff", "#fff" if t == "command" else INK, 72) for i, t in enumerate(["command", "http", "mcp_tool", "prompt", "agent"]))
                        + txt(W / 2, 140, "outside service · another AI", 17, GREY) + label("5 types (Aug 2026)", 26))

# ---------- 第 5 章：提交检查 ----------
CARDS["fill-blank"] = wide(txt(40, 110, "When", 30, INK, "start", "Marker") + f"<path d='M118 112 L210 112' stroke='{ORANGE}' stroke-width='5'/>" + txt(220, 110, ", do", 30, INK, "start", "Marker")
                           + f"<path d='M290 112 L380 112' stroke='{GREEN}' stroke-width='5'/>" + label("tell it two things", 28))
CARDS["req1"] = page("wide", req_card("The request", ["Add a hook to my global settings.", "Before git commit, check what's committed.",
                                                       "A .env file or an API key? Block it,", "say which file. If not, let it through.", "<b>Then test both cases.</b>"], [".env file", "API key"]), ill=True)
CARDS["test-both"] = wide(f"<rect x='40' y='60' width='150' height='70' rx='8' fill='#fff'/>" + txt(115, 92, "blocks", 22, INK, fam="Marker") + check(105, 112)
                          + f"<rect x='210' y='60' width='160' height='70' rx='8' fill='#fff'/>" + txt(290, 92, "lets through", 19, INK, fam="Marker") + check(280, 112) + label("prove it, both ways", 26))
CARDS["global"] = wide(json_card(40, 40, 330, 110, ['"PreToolUse": [{', '  "matcher": "Bash", …'], title="~/.claude/settings.json · global") + label("every project", 28), ill=True)
CARDS["pre-bash"] = wide(timeline_strip(30, 100, 340, lit=1) + toolchip(90, 170, "Bash", TEAL, "#fff") + label("before the tool runs", 26))
CARDS["guard-gate"] = wide(toolchip(20, 150, "ls", "#fff", INK, 44) + toolchip(70, 150, "npm test", "#fff", INK, 80) + gate(190, 100, 1.0) + toolchip(170, 70, "git commit", CORAL, "#fff", 96)
                           + txt(330, 70, "secret guard", 18, INK, fam="Inter", weight="800") + label("only git commit gets checked", 22))
CARDS["sb-blocked"] = score(terminal(18, 18, 354, 170, [("$ git commit -m \"add config\"", "#FFFDF6"), ("BLOCKED", "#FF6B5B"), (".env — environment file,", "#FFB4A8"), ("shouldn't be committed", "#FFB4A8")]) + gate(260, 170, 0.5), ill=True)
CARDS["sb-passed"] = score(terminal(18, 18, 354, 170, [("$ git commit -m \"load key", "#FFFDF6"), ("   from env\"", "#FFFDF6"), ("check passed ✓", "#7EE0C7"), ("committed", "#7EE0C7")]) + gate(260, 170, 0.5, down=False), ill=True)
CARDS["clear-rules"] = wide(toolchip(90, 80, ".env", "#fff", INK, 90) + toolchip(220, 80, "sk-ant-…", "#fff", INK, 110) + label("clear rules", 30))
CARDS["script-enough"] = wide(terminal(110, 40, 190, 120, [("if .env:", "#7EE0C7"), ("  block()", "#7EE0C7")], "script") + label("a script is enough", 28), ill=True)
CARDS["no-rule"] = wide(article(120, 30, 170, 150, False) + txt(330, 110, "?", 80, CORAL, fam="Marker") + label("no rule to write?", 28))

# ---------- 第 6 章：门卫不是评委 ----------
CARDS["article"] = wide(article(40, 30, 180, 170) + check(250, 70) + txt(290, 80, "facts: fine", 18, INK, "start") + txt(250, 130, "\"It's not A,", 17, CORAL, "start", "Inter", "800") + txt(250, 152, "it's B\" ×3…", 17, CORAL, "start", "Inter", "800") + label("reads like AI", 28), ill=True)
CARDS["req2"] = page("wide", req_card("The request", ["Add a hook. When you finish a blog post", "and are about to stop, start an agent.", "It uses a humanizer skill to check", "for AI-sounding writing, sends back", "<b>flagged paragraphs. Revise until it passes.</b>"], ["humanizer skill"]), ill=True)
CARDS["stop-cmd"] = wide(json_card(40, 30, 330, 110, ['"Stop": [{', '  "command": "…/humanizer-gate"'], title=".claude/settings.json · project", hi=1) + label("still a command", 28), ill=True)
CARDS["guard-list"] = wide(guard(110, 80, 1.3) + f"<rect x='190' y='50' width='180' height='120' rx='6' fill='#fff'/>" + txt(200, 78, "changed this session", 15, INK, "start", "Inter", "800")
                           + txt(200, 104, "not passed yet:", 15, INK, "start", "Inter", "800") + txt(210, 134, "• post.md", 16, CORAL, "start", "Inter", "600") + label("takes attendance", 28), ill=True)
CARDS["judge"] = wide(guard(120, 80, 1.2) + arrow(160, 120, 230, 120) + judge(280, 80, 1.3) + txt(280, 52, "agent", 18, INK, fam="Inter", weight="800") + label("calls a judge in", 28))
CARDS["rule-taste"] = wide("<path d='M205 30 L205 210' stroke-width='3' stroke-dasharray='8 6'/>" + txt(110, 90, "RULE", 30, TEAL, fam="Marker") + txt(110, 130, "which posts", 17, GREY) + txt(110, 152, "need checking", 17, GREY)
                           + txt(300, 90, "TASTE", 30, CORAL, fam="Marker") + txt(300, 130, "the agent", 17, GREY) + txt(300, 152, "decides", 17, GREY) + label("script | agent", 28))
CARDS["sb-round1"] = score(terminal(18, 18, 354, 150, [("Stop hook: round 1/3", "#FFFDF6"), ("\"It's not A, it's B\" ×7", "#FFB4A8")]) + stamp(270, 200, "FAIL", CORAL), ill=True)
CARDS["sb-round2"] = score(article(30, 24, 200, 190, False) + stamp(270, 150, "PASS", TEAL) + txt(300, 60, "round 2", 22, INK, fam="Marker"), ill=True)
CARDS["stop-review"] = wide(timeline_strip(30, 90, 340, lit=4) + robot(300, 130, 0.7) + label("Stop hook", 30))
CARDS["second-model"] = wide(robot(110, 70, 1.0) + arrow(180, 110, 230, 110) + robot(250, 70, 1.0) + label("a second model reviews", 26))
CARDS["another-video"] = wide(f"<rect x='110' y='40' width='190' height='120' rx='10' fill='{INK}'/><path d='M190 75 L230 100 L190 125 Z' fill='#fff'/>" + label("another video", 30))

# ---------- 第 7 章：两项检查 ----------
CARDS["scope-wide"] = wide(hook_icon(205, 80, 1.0) + "".join(toolchip(x, y, t, "#fff", INK, 56) for x, y, t in [(60, 40, "Grep"), (290, 40, "Read"), (40, 150, "ls"), (310, 150, "Write"), (170, 190, "Bash")])
                           + "<circle cx='205' cy='120' r='70' stroke='" + CORAL + "' stroke-width='3' stroke-dasharray='6 6'/>" + label("scope too wide?", 28))
CARDS["doorbell"] = wide("<rect x='150' y='50' width='80' height='110' rx='14' fill='#fff' stroke-width='4'/><circle cx='190' cy='105' r='20' fill='" + MUSTARD + "'/>"
                         + "<path d='M300 50 C320 70 300 90 320 110 C300 100 280 80 300 50 Z' fill='#9CC17A' stroke-width='2'/><path d='M244 80 L262 70 M244 104 L266 104 M244 128 L262 138' stroke-width='3'/>" + label("rings for every leaf", 26))
CARDS["narrow"] = wide(funnel(120, 40, 0.7, ("Bash",)) + arrow(190, 110, 230, 110) + gate(240, 70, 0.8) + txt(330, 70, "git commit?", 16, INK, fam="Inter", weight="800") + label("matcher, then script", 26))
CARDS["stop-loop"] = wide("<circle cx='205' cy='110' r='60' stroke-width='4'/>" + arrow(255, 76, 262, 92) + txt(205, 118, "Stop", 26, CORAL, fam="Marker") + txt(330, 60, "forever?", 22, CORAL, fam="Marker") + label("does it know when to quit?", 22))
CARDS["stamp"] = wide(article(60, 40, 160, 150, False) + stamp(270, 110, "PASS", TEAL) + label("unchanged? goes through", 24), ill=True)
CARDS["human"] = wide(terminal(30, 50, 230, 90, [("round 3/3 →", "#FFFDF6"), ("hand to a human", "#FFE45C")]) + person(330, 80, 1.3) + label("then a human decides", 26), ill=True)

# ---------- 第 8 章：Codex ----------
CARDS["same-think"] = wide(txt(40, 100, "When ___, do ___", 28, INK, "start", "Marker") + toolchip(270, 130, "Codex", INK, "#fff", 90) + label("same thinking", 30))
CARDS["no-copy"] = wide(json_card(30, 50, 150, 100, ['"hooks": …'], title="Claude Code") + arrow(190, 100, 230, 100) + json_card(240, 50, 140, 100, ['?'], title="Codex") + cross(210, 100, CORAL, 14) + label("don't copy it across", 26))
CARDS["both-events"] = wide(toolchip(80, 70, "PreToolUse", "#fff", INK, 120) + check(210, 82) + toolchip(80, 120, "Stop", "#fff", INK, 120) + check(210, 132) + txt(320, 110, "both", 26, TEAL, fam="Marker") + label("both hooks work there", 26))
CARDS["sb-cc5"] = score("".join(toolchip(20 + (i % 3) * 120, 40 + (i // 3) * 50, t, TEAL if t == "command" else "#fff", "#fff" if t == "command" else INK, 108) for i, t in enumerate(["command", "http", "mcp_tool", "prompt", "agent"])) + txt(SW / 2, 230, "Claude Code (Aug 2026)", 22))
CARDS["sb-cx1"] = score("".join(toolchip(20 + (i % 3) * 120, 40 + (i // 3) * 50, t, TEAL if t == "command" else "#EDE6D6", "#fff" if t == "command" else "#B9B0A2", 108) for i, t in enumerate(["command", "http", "mcp_tool", "prompt", "agent"])) + txt(SW / 2, 230, "Codex (Aug 2026)", 22))
CARDS["tell-codex"] = wide(bubble(90, 40, 230, 90, ["here's the problem"], 22) + label("tell Codex the problem", 26))
CARDS["rebuild"] = wide(toolchip(150, 80, "command", TEAL, "#fff", 110) + arrow(150, 130, 260, 130) + label("rebuild in its format", 26))
CARDS["no-paste"] = wide(json_card(110, 40, 190, 110, ['"hooks": { … }'], title="Claude Code config") + cross(205, 95, CORAL, 30) + label("don't paste it in", 28))

# ---------- 收尾 ----------
CARDS["recap-note"] = wide(sticky(130, 40, 150, 120, ["tests:", "skipped"]) + label("a note asks", 30))
CARDS["recap-door"] = wide(door(120, 50, 0.9, opened=True) + txt(340, 100, "tests: ran", 18, TEAL, fam="Inter", weight="800") + label("a hook makes it happen", 24))
CARDS["recap-3"] = wide("".join(f"<rect x='{30+i*125}' y='60' width='110' height='80' rx='8' fill='#fff'/>" + txt(85 + i * 125, 96, a, 22, INK, fam="Marker") + txt(85 + i * 125, 124, b, 14, GREY, fam="Inter", weight="800") for i, (a, b) in enumerate([("When", "EVENT"), ("Which", "MATCHER"), ("What", "HANDLER")])) + label("three questions", 28))
CARDS["r-note"] = tall(sticky(50, 120, 180, 150, ["CLAUDE.md:", "a note"]), title="1")
CARDS["r-door"] = tall(door(50, 140, 1.0, opened=True), title="2")
CARDS["r-three"] = tall("".join(f"<rect x='60' y='{110+i*80}' width='160' height='60' rx='8' fill='#fff'/>" + txt(140, 150 + i * 80, t, 24, INK, fam="Marker") for i, t in enumerate(["When", "Which", "What"])), title="3")
CARDS["r-gate"] = tall(gate(80, 180, 1.0) + toolchip(70, 140, "git commit", CORAL, "#fff", 110) + txt(TW / 2, 340, ".env blocked", 22, CORAL, fam="Marker"), title="4")
CARDS["r-guard"] = tall(guard(90, 170, 1.3) + judge(200, 170, 1.3) + txt(TW / 2, 340, "guard ≠ judge", 24, INK, fam="Marker"), title="5")
CARDS["q-tests"] = wide(sticky(130, 40, 150, 110, ["run the", "tests"]) + label("run tests", 30))
CARDS["q-keys"] = wide(gate(150, 60, 0.9) + toolchip(250, 90, ".env", CORAL, "#fff", 70) + label("catch keys", 30))
CARDS["q-git"] = wide(toolchip(60, 80, "git push -f", "#fff", INK, 120) + cross(196, 92, CORAL, 12) + article(230, 40, 140, 110) + label("risky git · AI tone", 26))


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
