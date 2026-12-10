"""第三期示意图卡：按审稿内容用 HTML 画成小卡，无头浏览器截图成 PNG，供快轨模板的 images 引用。

    RAYCHUI_MEDIA_ROOT=… python3 -I make_cards.py [--only name,name]

写到素材根 episodes/03-state-over-action/cards/<名>.png。卡的尺寸：横卡 816×546（步骤卡 272×182 的 3 倍），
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
OUT = MEDIA / "episodes/03-state-over-action/cards"
TMP = Path(os.environ.get("RAYCHUI_TMP", "/Volumes/MySSD/80-Runtime/tmp")) / "ep03-cards"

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

# 第 1 章
CARDS["trophy-codex"] = wide(trophy(150, 70) + txt(W / 2, 200, "CODEX", 34, INK, fam="Marker") + txt(W / 2, 236, "general agents: won", 20, "#7A7166"))
CARDS["trophy-cc"] = wide(trophy(150, 70, CORAL) + txt(W / 2, 200, "CLAUDE CODE", 34, INK, fam="Marker") + txt(W / 2, 236, "general agents: won", 20, "#7A7166"))
CARDS["whiteflag"] = wide(robot(150, 90, 1.25) + "<path d='M232 60 L232 190' stroke-width='4'/><path d='M232 62 C260 52 280 76 312 62 L312 108 C280 122 260 98 232 108 Z' fill='#fff'/>"
                          + txt(W / 2, 255, "months of work… now what?", 21), ill=True)
CARDS["skill-bubble"] = wide("<path d='M40 40 L368 40 Q380 40 380 52 L380 150 Q380 162 368 162 L120 162 L84 200 L92 162 L52 162 Q40 162 40 150 L40 52 Q40 40 52 40 Z' fill='#fff'/>"
                             + txt(210, 95, "“Just give me", 34, fam="Marker") + txt(210, 140, "a skill.”", 34, fam="Marker") + txt(300, 240, "— a colleague", 20, "#7A7166"))
# 记分板（60 → 70 → 90）
CARDS["sb-design"] = score("<rect x='30' y='30' width='330' height='200' rx='10' fill='#fff'/>"
                           + "".join(f"<rect x='{60+i*100}' y='{60+(i%2)*70}' width='80' height='44' rx='6' fill='{c}' stroke-width='3'/>" for i, c in enumerate([TEAL, MUSTARD, CORAL]))
                           + arrow(140, 82, 160, 140) + arrow(240, 152, 260, 82) + txt(SW / 2, 240, "months of agent design", 22, INK), ill=True)
CARDS["sb-upgrade"] = score(f"<rect x='0' y='0' width='{SW}' height='{SH}' fill='#EDE6D6' stroke='none'/>" + chip(150, 50, 1.9)
                            + arrow(330, 190, 330, 60, CORAL, 6) + txt(SW / 2, 240, "one model upgrade", 24, INK), ill=True)
# harness
CARDS["h-perm"] = wide("<g transform='translate(170,60)'><rect x='0' y='50' width='70' height='60' rx='8' fill='" + MUSTARD + "'/><path d='M14 50 L14 30 C14 4 56 4 56 30 L56 50'/><circle cx='35' cy='78' r='7' fill='" + INK + "'/></g>"
                       + txt(W / 2, 220, "permissions", 30, fam="Marker"))
CARDS["h-sandbox"] = wide("<path d='M110 170 L150 90 L260 90 L300 170 Z' fill='" + KRAFT + "'/><path d='M160 140 C190 120 220 150 250 130' stroke-width='3'/>" + agent(178, 100, 0.8)
                          + txt(W / 2, 225, "sandbox", 30, fam="Marker"))
CARDS["h-state"] = wide("".join(f"<rect x='{120}' y='{60+i*36}' width='170' height='26' rx='5' fill='{TEAL if i%2 else '#fff'}' stroke-width='3'/>" for i in range(4))
                        + txt(W / 2, 228, "state management", 28, fam="Marker"))
# 第 2 章
CARDS["code"] = wide(f"<rect x='60' y='40' width='290' height='150' rx='10' fill='#FCEBC4'/>" + code_lines(84, 80, 5, 230) + txt(W / 2, 236, "CODE = the rules", 30, fam="Marker"))
CARDS["state"] = wide(f"<rect x='60' y='40' width='290' height='150' rx='10' fill='#D8EEEA'/>" + clip(84, 80, 70) + clip(160, 80, 60) + clip(226, 80, 100)
                      + clip(84, 120, 110, 22, MUSTARD) + txt(W / 2, 236, "STATE = the data the rules produce", 22, fam="Marker"))
CARDS["timeline"] = wide(timeline(50, 50, 310) + txt(90, 196, "clips", 22, CORAL) + txt(330, 196, "captions", 22, CORAL) + txt(W / 2, 222, "how they connect", 22, CORAL)
                         + txt(W / 2, 252, "= the editor's state", 22), ill=True)
CARDS["files"] = wide(folder(80, 60, 1.4) + agent(260, 90, 1.1) + txt(W / 2, 236, "coding agents live in files", 24, fam="Marker"))
CARDS["run"] = wide(folder(40, 80, 0.9) + arrow(140, 110, 200, 110) + "<circle cx='225' cy='110' r='22' fill='" + MUSTARD + "'/><path d='M218 98 L236 110 L218 122 Z' fill='" + INK + "'/>"
                    + arrow(250, 110, 290, 110) + clip(300, 90, 70, 18) + clip(300, 114, 50, 18) + txt(W / 2, 220, "edit → run → state", 28, fam="Marker"))
CARDS["nopath"] = wide(folder(20, 80, 0.7) + agent(30, 150, 0.7) + "<path d='M110 140 L270 140' stroke-dasharray='6 9' stroke-width='3'/>" + cross(190, 140)
                       + editor(220, 70, 170, 120) + txt(W / 2, 250, "no path in", 30, CORAL, fam="Marker"))
# 第 3 章
CARDS["bridge"] = wide("<path d='M10 190 L120 190 M290 190 L400 190' stroke-width='4'/><path d='M100 190 C160 110 250 110 310 190' stroke-width='4'/>"
                       + "".join(f"<rect x='{104+i*52}' y='{132 - (12 if i in (1,2) else 0)}' width='48' height='30' rx='4' fill='{KRAFT}' stroke-width='2.5'/>" + txt(128 + i * 52, 153 - (12 if i in (1, 2) else 0), n, 15, fam="Inter", weight="800") for i, n in enumerate(["MCP", "CLI", "SDK", "RPC"]))
                       + agent(22, 120, 0.9) + editor(316, 104, 80, 74) + txt(W / 2 - 30, 238, "read / write state", 26, fam="Marker"), ill=True)
CARDS["defs"] = wide("".join(txt(36, 64 + i * 50, f"<tspan font-family='Inter' font-weight='800'>{a}</tspan>  {b}", 21, INK, "start") for i, (a, b) in enumerate([
    ("MCP", "a standard plug for AI tools"), ("CLI", "commands typed in a terminal"), ("SDK", "a kit for building with the app"), ("RPC", "one program calling another")])))
CARDS["humans"] = wide("<rect x='120' y='60' width='170' height='140' fill='#fff'/>" + "".join(f"<rect x='{138+(i%3)*50}' y='{78+(i//3)*40}' width='34' height='26' fill='#D8EEEA' stroke-width='2'/>" for i in range(6))
                       + "<circle cx='330' cy='120' r='12'/><path d='M330 132 L330 170 M330 145 L314 158 M330 145 L346 158 M330 170 L318 196 M330 170 L342 196'/>"
                       + txt(W / 2, 240, "designed for humans", 28, fam="Marker"))
CARDS["drag"] = wide(timeline(40, 40, 330, False) + clip(250, 70, 90, 26, CORAL) + "<path d='M290 100 L290 150 L302 140 L312 160 L318 157 L308 137 L322 137 Z' fill='#fff' stroke-width='2.5'/>"
                     + txt(W / 2, 226, "① simulate a mouse drag", 26, fam="Marker"), ill=True)
CARDS["db"] = wide("<ellipse cx='150' cy='70' rx='60' ry='18' fill='#fff'/><path d='M90 70 L90 160 C90 184 210 184 210 160 L210 70'/><path d='M90 115 C90 139 210 139 210 115'/>"
                   + txt(300, 120, "x = 1440", 30, CORAL, fam="Inter", weight="800") + arrow(220, 110, 250, 110) + txt(W / 2, 226, "② edit the data", 28, fam="Marker"), ill=True)
CARDS["twopaths"] = wide(clip(170, 110, 70, 26, CORAL) + "<path d='M40 60 C100 60 140 90 168 116' stroke-width='3'/><path d='M40 180 C100 180 140 150 168 136' stroke-width='3'/>"
                         + txt(30, 52, "for people", 18, INK, "start") + txt(30, 205, "for agents", 18, INK, "start") + txt(320, 140, "?", 70, CORAL, fam="Marker")
                         + txt(W / 2, 255, "two codepaths, or one?", 24, fam="Marker"))
# 第 4 章：文章页（装浏览器框）
CARDS["every"] = wide(browser("every.to/guides/agent-native",
    "<div style='padding:14px 18px;color:#26231F'><div style='font:italic 30px Georgia,serif;letter-spacing:3px;text-align:center'>EVERY</div>"
    "<div style='font:26px Georgia,serif;margin-top:10px'>Agent-native Architectures</div>"
    "<div style='font:600 12px Inter;color:#7A7166;margin-top:4px'>A technical guide for building applications where agents are first-class citizens</div>"
    "<div style='display:flex;align-items:center;gap:8px;margin-top:12px;font:600 12px Inter'><svg width='30' height='30' viewBox='0 0 30 30' style='flex:none'><circle cx='15' cy='15' r='13' fill='#E9C9A4' stroke='#26231F' stroke-width='2'/><path d='M6 10 C9 3 21 3 24 10' fill='#5A4636' stroke='#26231F' stroke-width='1.5'/><circle cx='11' cy='15' r='1.6' fill='#26231F'/><circle cx='19' cy='15' r='1.6' fill='#26231F'/><path d='M10 20 C13 23 17 23 20 20' fill='none' stroke='#26231F' stroke-width='1.6'/></svg>"
    "Dan Shipper · Claude</div></div>"), ill=True)
CARDS["parity"] = wide("<div style='position:absolute;inset:14px;background:#FFFDF6;border:2.5px solid #26231F;border-radius:8px;padding:18px 20px;color:#26231F'>"
                       "<div style='font:24px Georgia,serif;color:#E0533D'>1 Parity</div><div style='font:600 17px/1.35 Inter;margin-top:10px'>"
                       "<span style='background:#FFE45C'>Whatever the user can do through the UI,</span> the agent should be able to achieve through tools.</div></div>")
CARDS["parity-test"] = wide("<div style='position:absolute;inset:14px;background:#FFFDF6;border:2.5px solid #26231F;border-radius:8px;padding:22px;color:#26231F'>"
                            "<div style='font:600 15px Inter;color:#7A7166'>This is the foundational principle.</div>"
                            "<div style='font:800 22px/1.35 Inter;margin-top:16px'>The test: <span style='font-weight:600'>Pick any UI action. Can the agent accomplish it?</span></div></div>")
CARDS["builder"] = wide(browser("builder.io/blog",
    "<div style='padding:16px 18px;color:#26231F'><div style='font:800 15px Inter'>▷ builder.io</div>"
    "<div style='font:800 25px/1.15 Inter;margin-top:14px'>Agent-Native: The Next Architecture for Software</div>"
    "<div style='font:600 12px Inter;color:#7A7166;margin-top:12px'>Vishwas Gopinath · May 8, 2026</div></div>"))
CARDS["defineaction"] = wide("<div style='position:absolute;inset:14px;background:#FFFDF6;border:2.5px solid #26231F;border-radius:8px;padding:16px 18px;font:600 15px/1.45 Menlo,monospace;color:#2E8C80'>"
                             "<span style='color:#E0533D'>export default</span> defineAction({<br>&nbsp;&nbsp;description: <span style='color:#B5651D'>\"Reply to an email thread\"</span>,<br>"
                             "&nbsp;&nbsp;schema: { emailId, body },<br>&nbsp;&nbsp;run: <span style='color:#E0533D'>async</span> () =&gt; db.replies.insert(…)<br>});</div>")
CARDS["six"] = wide("".join(f"<rect x='{30+(i%3)*120}' y='{40+(i//3)*78}' width='108' height='60' rx='8' fill='{KRAFT if i!=4 else '#fff'}' stroke-width='2.5'/>"
                            + txt(84 + (i % 3) * 120, 76 + (i // 3) * 78, n, 16, fam="Inter", weight="800") for i, n in enumerate(["UI", "agent tool", "HTTP", "CLI", "MCP", "A2A"]))
                    + txt(W / 2, 236, "one action, six surfaces", 26, fam="Marker"))


def into_move(src_icon, label, color=INK):
    return (src_icon + arrow(110, 120, 160, 120) + f"<rect x='160' y='100' width='70' height='40' rx='8' fill='#fff'/>" + txt(195, 127, label, 18, fam="Inter", weight="800")
            + arrow(232, 120, 270, 120) + f"<rect x='272' y='92' width='120' height='56' rx='8' fill='#FCEBC4' stroke-width='3'/>" + txt(332, 126, "moveClip()", 18, fam="Inter", weight="800"))


person = "<circle cx='60' cy='92' r='14'/><path d='M60 106 L60 150 M60 120 L40 136 M60 120 L80 136 M60 150 L46 180 M60 150 L74 180'/>"
CARDS["ui-move"] = wide(into_move(person, "UI") + txt(W / 2, 236, "a person drags a clip", 26, fam="Marker"))
CARDS["mcp-move"] = wide(into_move(agent(30, 94, 1.0), "MCP") + txt(W / 2, 236, "the agent moves a clip", 26, fam="Marker"))
CARDS["once"] = wide(txt(60, 60, "UI", 20, fam="Inter", weight="800") + txt(60, 122, "MCP", 20, fam="Inter", weight="800") + txt(60, 184, "CLI", 20, fam="Inter", weight="800")
                     + arrow(90, 54, 220, 110) + arrow(100, 116, 220, 118) + arrow(90, 178, 220, 126)
                     + "<rect x='226' y='90' width='150' height='58' rx='8' fill='#FCEBC4' stroke-width='3'/>" + txt(301, 125, "moveClip()", 20, fam="Inter", weight="800")
                     + txt(301, 80, "written once", 18, CORAL) + txt(W / 2, 228, "One Action, Multiple Surfaces", 24, fam="Marker"), ill=True)
# 第 5 章
CARDS["act-cut"] = wide("<circle cx='175' cy='130' r='18'/><circle cx='235' cy='130' r='18'/><path d='M188 118 L250 50 M222 118 L160 50'/>" + txt(W / 2, 220, "Cut", 34, fam="Marker"))
CARDS["act-move"] = wide(clip(130, 90, 70, 30) + arrow(210, 105, 280, 105) + clip(286, 90, 50, 30, "#fff") + txt(W / 2, 220, "Move", 34, fam="Marker"))
CARDS["act-rearr"] = wide(clip(110, 80, 50, 26, TEAL, "A") + clip(170, 80, 50, 26, TEAL, "B") + clip(230, 80, 50, 26, TEAL, "C") + "<path d='M135 115 C170 160 220 160 255 115' stroke-width='3'/>"
                          + txt(W / 2, 220, "Rearrange", 34, fam="Marker"))
CARDS["menu-missing"] = wide("<rect x='110' y='30' width='190' height='180' rx='10' fill='#fff'/>" + "".join(txt(130, 66 + i * 38, n, 22, INK, "start", "Inter", "800") for i, n in enumerate(["Cut", "Move", "Rearrange"]))
                             + "<rect x='122' y='160' width='166' height='34' rx='6' stroke-dasharray='6 6' stroke='" + CORAL + "'/>" + txt(205, 184, "Color grade?", 20, CORAL, fam="Marker")
                             + txt(W / 2, 250, "the one missing feature", 22))
gray = "<rect x='40' y='60' width='130' height='80' rx='6' fill='#9A9A9A'/><path d='M50 130 L90 95 L120 120 L140 100 L162 130 Z' fill='#777' stroke-width='2'/>"
colorful = "<rect x='230' y='60' width='130' height='80' rx='6' fill='#8FD0E8'/><circle cx='330' cy='84' r='12' fill='#F7C744' stroke-width='2'/><path d='M240 130 L280 95 L310 120 L330 100 L352 130 Z' fill='#3E9A5A' stroke-width='2'/>"
CARDS["sb-stuck"] = score("<rect x='30' y='26' width='150' height='120' rx='8' fill='#fff'/>" + "".join(txt(48, 56 + i * 30, n, 18, INK, "start", "Inter", "800") for i, n in enumerate(["Cut", "Move", "Rearrange"]))
                          + "<rect x='210' y='50' width='150' height='96' rx='6' fill='#8C8C8C'/>" + robot(240, 160, 0.55) + txt(320, 200, "?", 44, CORAL, fam="Marker") + txt(SW / 2, 240, "no color action → stuck", 20, INK), ill=True)
CARDS["sb-python"] = score(f"<rect x='0' y='0' width='{SW}' height='{SH}' fill='#EDE6D6' stroke='none'/><rect x='24' y='24' width='180' height='150' rx='6' fill='#FFFDF6'/>"
                           + txt(36, 48, "color_grade.py", 15, CORAL, "start", "Inter", "800") + code_lines(36, 70, 5, 140, TEAL)
                           + "<rect x='224' y='54' width='146' height='96' rx='6' fill='#8FD0E8'/><circle cx='340' cy='80' r='12' fill='#F7C744' stroke-width='2'/><path d='M232 140 L276 102 L306 126 L330 104 L364 140 Z' fill='#3E9A5A' stroke-width='2'/>"
                           + check(330, 180) + txt(SW / 2, 240, "wrote its own tool", 22, INK), ill=True)
CARDS["ceiling"] = wide("<rect x='60' y='60' width='290' height='26' fill='" + KRAFT + "'/>" + txt(205, 80, "action layer", 18, INK, fam="Inter", weight="800") + chip(180, 110, 1.0)
                        + arrow(204, 104, 204, 92, CORAL) + txt(W / 2, 230, "= the model's ceiling", 28, CORAL, fam="Marker"))
CARDS["q-next"] = wide(chip(130, 70, 1.4) + txt(260, 150, "?", 90, CORAL, fam="Marker") + txt(W / 2, 240, "next upgrade?", 30, fam="Marker"))
CARDS["q-gaps"] = wide("<path d='M60 110 L350 110' stroke='#7AA9C9' stroke-width='3'/><path d='M180 110 L205 70 L230 110' fill='#fff'/><path d='M150 110 L200 200 L270 110' stroke-dasharray='6 7' fill='#EAF3F8'/>"
                       + txt(W / 2, 250, "gaps you can't see", 28, fam="Marker"))
CARDS["q-taste"] = wide("<rect x='70' y='50' width='130' height='100' rx='6' fill='#C9C2B6'/><path d='M80 140 L120 100 L150 125 L170 108 L192 140 Z' fill='#A8A196' stroke-width='2'/>"
                        + txt(290, 120, "?", 80, CORAL, fam="Marker") + txt(W / 2, 220, "taste?", 34, fam="Marker") + txt(W / 2, 252, "a bit flat — but why?", 20, "#7A7166"), ill=True)
CARDS["treadmill"] = wide("<path d='M60 170 L350 150 L350 170 L60 190 Z' fill='#555'/>" + "".join(f"<rect x='{110+i*44}' y='{106-i*3}' width='36' height='46' rx='5' fill='#fff' stroke-width='2.5'/>" + txt(128 + i * 44, 136 - i * 3, "A", 18, INK, fam="Inter", weight="800") for i in range(4))
                          + chip(300, 50, 0.9) + txt(W / 2, 240, "chasing the model", 28, fam="Marker"))
# 第 6 章
CARDS["emergent"] = wide("<div style='position:absolute;inset:14px;background:#FFFDF6;border:2.5px solid #26231F;border-radius:8px;padding:20px;color:#26231F'>"
                         "<div style='font:24px Georgia,serif'><span style='color:#E0533D'>4</span> Emergent capability</div>"
                         "<div style='font:600 18px/1.35 Inter;margin-top:12px'>The agent can accomplish things you didn't explicitly design for.</div>"
                         "<div style='font:600 12px Inter;color:#7A7166;margin-top:12px'>Dan Shipper · Every</div></div>")
CARDS["flywheel"] = wide("<div style='position:absolute;inset:14px;background:#FFFDF6;border:2.5px solid #26231F;border-radius:8px;padding:14px 18px;color:#26231F;font:600 13.5px/1.5 Inter'>"
                         "<div style='font:18px Georgia,serif;margin-bottom:4px'>The flywheel</div>"
                         "1. Build with atomic tools and parity<br>2. Users ask for things you didn't anticipate<br>3. Agent composes tools (or fails, revealing a gap)<br>"
                         "4. You observe patterns<br>5. Add domain tools or prompts<br>6. Repeat</div>")
CARDS["write-tools"] = wide(txt(100, 80, "combine tools", 24, fam="Marker") + "".join(f"<rect x='{50+i*36}' y='100' width='28' height='28' rx='4' fill='{KRAFT}' stroke-width='2'/>" for i in range(3))
                            + arrow(170, 114, 230, 114, CORAL, 4) + txt(310, 80, "write tools", 24, CORAL, fam="Marker") + agent(250, 96, 0.7) + "<rect x='310' y='96' width='44' height='54' fill='#fff' stroke-width='2'/>"
                            + code_lines(318, 110, 3, 28) + txt(W / 2, 236, "one step further", 22, "#7A7166"))


def fbox(x, y, label, hand=False):
    return (f"<rect x='{x}' y='{y}' width='70' height='56' rx='8' fill='{'#fff' if hand else '#FCEBC4'}' stroke-width='3' {'stroke-dasharray=\"5 5\"' if hand else ''}/>"
            + txt(x + 35, y + 34, "f", 34, CORAL if hand else INK, fam="Marker") + txt(x + 35, y + 76, label, 15, INK if not hand else CORAL))


def abc(x, y, labels, w=36):
    return "".join(clip(x + i * (w + 4), y, w, 24, TEAL, l) for i, l in enumerate(labels))


CARDS["f-cut"] = wide(abc(16, 70, "ABC") + arrow(136, 82, 160, 82) + fbox(166, 54, "cut") + arrow(242, 82, 266, 82) + abc(272, 70, "AC")
                      + txt(W / 2, 222, "New State = f(Current State)", 23, fam="Inter", weight="800"), ill=True)
CARDS["f-rearr"] = wide(abc(16, 70, "ABC") + arrow(136, 82, 160, 82) + fbox(166, 54, "rearrange") + arrow(242, 82, 266, 82) + abc(272, 70, "CBA")
                        + txt(W / 2, 226, "written by developers", 24, fam="Marker"), ill=True)
CARDS["f-agent"] = wide(abc(10, 70, "ABC", 30) + arrow(112, 82, 136, 82) + fbox(142, 54, "agent-written", True) + arrow(218, 82, 240, 82)
                        + "".join(clip(244 + i * 32, 70, 28, 24, TEAL, l) for i, l in enumerate(["C1", "A1", "B", "C2", "A2"]))
                        + txt(W / 2, 236, "the agent writes f", 26, CORAL, fam="Marker"), ill=True)
CARDS["three-checks"] = wide("".join(check(90, 70 + i * 48) + txt(130, 80 + i * 48, n, 26, INK, "start", "Marker") for i, n in enumerate(["rules", "validation", "render"]))
                             + txt(W / 2, 240, "then why script every step?", 20, "#7A7166"))
CARDS["boundary"] = wide("<rect x='20' y='26' width='368' height='186' rx='10' stroke-dasharray='8 8'/>" + txt(40, 50, "safety boundary", 18, INK, "start", "Marker")
                         + "<rect x='160' y='52' width='90' height='32' rx='6' fill='#FCEBC4' stroke-width='2.5'/>" + txt(205, 74, "rules", 18, fam="Inter", weight="800")
                         + "<rect x='40' y='110' width='90' height='50' rx='6' fill='#D8EEEA'/>" + txt(85, 141, "state", 18, fam="Inter", weight="800")
                         + "<path d='M132 135 C180 95 220 175 268 135' stroke='" + CORAL + "' stroke-width='3'/>" + "<rect x='272' y='110' width='100' height='50' rx='6' fill='#D8EEEA'/>" + txt(322, 141, "new state", 17, fam="Inter", weight="800")
                         + agent(176, 152, 0.6) + txt(W / 2 - 30, 238, "the agent picks the path", 20), ill=True)
CARDS["bricks"] = wide("".join(f"<rect x='{24+(i%2)*184}' y='{40+(i//2)*62}' width='176' height='50' rx='6' fill='{KRAFT}' stroke-width='2.5'/>" + txt(112 + (i % 2) * 184, 72 + (i // 2) * 62, n, 18, fam="Inter", weight="800")
                               for i, n in enumerate(["permissions", "isolated transactions", "state validation", "undo"]))
                       + txt(W / 2, 236, "deterministic code", 28, fam="Marker"))
# 第 7 章
curve = "<path d='M0 0 C20 -26 40 26 60 0' stroke-width='3'/>"
CARDS["repeat"] = wide("".join(f"<g transform='translate({70+i*100},100)' stroke='{CORAL}'>{curve}</g>" for i in range(3)) + agent(170, 130, 0.8) + txt(330, 80, "×3", 34, CORAL, fam="Marker")
                       + txt(W / 2, 240, "the same function, again", 24, fam="Marker"))
CARDS["lockin"] = wide("<rect x='140' y='60' width='130' height='90' rx='10' fill='#FCEBC4' stroke-width='3'/>" + txt(205, 100, "Action", 26, fam="Marker") + "<g transform='translate(175,118)' stroke='" + CORAL + "'>" + curve + "</g>"
                       + txt(W / 2, 220, "lock it in", 30, fam="Marker"))
CARDS["faster"] = wide(txt(W / 2, 90, "fewer tokens", 34, fam="Marker") + txt(W / 2, 160, "faster", 40, CORAL, fam="Marker") + arrow(110, 190, 300, 190, CORAL, 4))
CARDS["future"] = wide("<rect x='150' y='30' width='230' height='190' rx='10' fill='#fff'/>" + txt(265, 54, "future software", 18, INK, fam="Marker")
                       + "<rect x='166' y='66' width='198' height='60' rx='6' fill='#FCEBC4'/>" + code_lines(178, 86, 3, 120) + txt(330, 112, "🔓", 20)
                       + "<rect x='166' y='136' width='198' height='70' rx='6' fill='#D8EEEA'/>" + clip(176, 152, 60) + clip(242, 152, 50) + clip(298, 152, 56)
                       + agent(30, 100, 1.2) + arrow(104, 116, 160, 96) + arrow(104, 130, 160, 170), ill=True)
loop = "<path d='M0 -50 A50 50 0 1 1 -48 12' stroke-width='4'/><path d='M-60 2 L-48 14 L-36 0' stroke-width='4'/>"
CARDS["loop1"] = wide(f"<g transform='translate(110,110)'>{loop}</g>" + chip(86, 86, 1.0) + txt(275, 92, "model upgrades", 22, INK, fam="Marker") + arrow(230, 112, 230, 136) + txt(275, 166, "software gets stronger", 20, TEAL, fam="Marker")
                      + txt(W / 2, 230, "Loop 1", 28, CORAL, fam="Marker"), ill=True)
CARDS["loop2"] = wide(f"<g transform='translate(110,110)'>{loop}</g>" + "<circle cx='110' cy='96' r='10'/><path d='M110 106 L110 128 M98 114 L122 114'/>" + txt(275, 92, "people use it", 22, INK, fam="Marker")
                      + arrow(230, 112, 230, 136) + txt(275, 166, "agent keeps what works", 20, TEAL, fam="Marker") + txt(W / 2, 230, "Loop 2", 28, CORAL, fam="Marker"), ill=True)
# 收尾
CARDS["race"] = wide("<path d='M20 180 L390 180' stroke-width='3'/>" + "".join(chip(60 + i * 90, 110 - (i % 2) * 10, 0.8) for i in range(4)) + arrow(30, 70, 370, 70, "#7A7166")
                     + txt(W / 2, 236, "let the model makers race", 24, fam="Marker"))
CARDS["catch"] = wide(chip(180, 40, 1.0) + arrow(205, 100, 205, 140, CORAL) + "<path d='M120 150 C140 200 270 200 290 150 Z' fill='" + KRAFT + "'/>" + txt(205, 182, "your app", 18, fam="Inter", weight="800")
                      + txt(W / 2, 240, "catch every upgrade", 26, fam="Marker"))
CARDS["debt"] = wide("<rect x='60' y='50' width='120' height='110' rx='6' fill='#fff'/>" + txt(120, 110, "today", 22, fam="Marker") + "<path d='M196 105 L224 105' stroke-width='4'/>" + cross(270, 105, CORAL, 22)
                     + txt(330, 112, "debt", 22, CORAL, fam="Marker") + txt(W / 2, 228, "not tomorrow's tech debt", 22, fam="Marker"))
# 收尾扇形回顾卡（竖卡）
CARDS["r-score"] = tall("<rect x='30' y='90' width='100' height='120' rx='6' fill='#fff'/><rect x='154' y='90' width='100' height='120' rx='6' fill='" + INK + "'/>" + txt(80, 160, "lost", 26, CORAL, fam="Marker") + txt(204, 160, "won", 26, "#fff", fam="Marker")
                        + txt(TW / 2, 300, "same model", 28, fam="Marker"), title="1")
CARDS["r-bridge"] = tall("<path d='M10 260 L70 260 M214 260 L274 260' stroke-width='4'/><path d='M60 260 C100 180 180 180 224 260' stroke-width='4'/>" + txt(TW / 2, 330, "a bridge in", 28, fam="Marker"), title="2")
CARDS["r-once"] = tall("<rect x='60' y='200' width='164' height='60' rx='8' fill='#FCEBC4' stroke-width='3'/>" + txt(TW / 2, 238, "moveClip()", 20, fam="Inter", weight="800")
                       + arrow(60, 110, 120, 196) + arrow(142, 110, 142, 196) + arrow(224, 110, 164, 196) + txt(TW / 2, 330, "many doors", 28, fam="Marker"), title="3")
CARDS["r-color"] = tall("<rect x='50' y='170' width='184' height='110' rx='6' fill='#9A9A9A'/>" + txt(TW / 2, 238, "Color grade?", 22, "#fff", fam="Marker") + txt(TW / 2, 340, "missing button", 26, CORAL, fam="Marker"), title="4")
CARDS["r-state"] = tall(txt(TW / 2, 220, "State", 46, TEAL, fam="Marker") + txt(TW / 2, 260, "over", 24, fam="Marker") + txt(TW / 2, 304, "Action", 40, fam="Marker"), title="5")

for _i in range(5):
    CARDS[f"r-rel{_i+1}"] = tall(chip(100, 120, 1.7) + txt(TW / 2, 290, f"release {_i+1}", 30, fam="Marker") + txt(TW / 2, 340, "+1 action", 28, CORAL, fam="Marker")
                                + "".join(f"<rect x='{60+j*34}' y='370' width='26' height='26' rx='4' fill='{KRAFT}' stroke-width='2'/>" for j in range(_i + 1)))
_ST = [("clips", clip(60, 220, 160, 34) + clip(60, 266, 110, 34) + clip(60, 312, 140, 34)),
       ("links", clip(50, 240, 80, 34) + clip(160, 300, 80, 34) + "<path d='M130 257 C150 257 140 317 160 317' stroke-width='4'/>"),
       ("captions", "<rect x='40' y='230' width='200' height='34' rx='6' fill='" + MUSTARD + "' stroke-width='3'/><rect x='40' y='280' width='150' height='34' rx='6' fill='" + MUSTARD + "' stroke-width='3'/>"),
       ("playhead", clip(40, 260, 200, 40) + "<path d='M150 200 L150 360' stroke='" + CORAL + "' stroke-width='6'/><path d='M138 200 L162 200 L150 216 Z' fill='" + CORAL + "' stroke='" + CORAL + "'/>"),
       ("dragged", clip(40, 280, 200, 34) + clip(150, 210, 80, 34, CORAL) + "<path d='M190 250 L190 300 L202 290 L212 310 L218 307 L208 287 L222 287 Z' fill='#fff' stroke-width='2.5'/>")]
for _i, (_n, _g) in enumerate(_ST):
    CARDS[f"r-st{_i+1}"] = tall(_g + txt(TW / 2, 400, _n, 30, fam="Marker"), title=str(_i + 1))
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
