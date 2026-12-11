"""卡 08（全片素材补做）的出图框架：一个素材 = 一组对齐的分层 PNG，写进大文件库 assets-v5/<素材 id>/。

画法照样片 v9 的 B2「剪报拼贴」（sample-p18-p22/art/scripts/make_b2.py，规范 手帐材质规范.md 第 0 节 T1–T8）：
- 纸：新闻纸纸条（#EFE9D8 + 颗粒 + 泛黄，撕边）、牛皮纸（#D3B68A）；投影照规范 S2（jm.shadow_of）。
- 字：中黑 #26231F。纸条上的字用 Permanent Marker（同样片纸条），珊瑚批注用 Kalam 手写，终端和链接用等宽字。
- 网页印样：make_b2.print_b2，v8 起是彩色印样（保留网页配色，加纸色与颗粒；T4 灰白双色印已废除）；淡印版降饱和、提亮但不去色。
- 浏览器/编辑器/终端窗口左上角三点一律标准红黄绿 #FF5F56 / #FFBD2E / #27C93F。
- 荧光黄 #FFD23F 只划关键词，珊瑚 #D97757 做批注；方块和色块用小炸橘 #D97757（T8）。

每层都是素材框（显示尺寸 × 2 像素）大小的透明图，叠在同一个左上角就对齐；纸层另带 -shadow 投影图。
层的种类（info.json 里的 group）：
- base   底（纸、网页印样），合成时在最下面；
- layer  叠层（字、荧光笔、珊瑚笔画），合成时按顺序叠上；
- frame:<组>  序列帧，同组里每次只显示一张；合成预览取第一张；
- state  换图态（整张替换），不进合成预览，单独展示。

做法：一个素材写一份 HTML，元素用 data-l="层名" 标出属于哪层；出某一层时只让这层可见（visibility 不改排版，
所以各层位置严格一致）。荧光笔层用 data-h、圈层用 data-r 标在字里的 span 上。字放不下时页面里的 fit 脚本自动缩字号，不裁字。
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import math
import os
import random
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
EP = HERE.parent
SAMPLE_ART = EP / "sample-p18-p22" / "art" / "scripts"
sys.path.insert(0, str(HERE))

_spec = importlib.util.spec_from_file_location("make_b2", SAMPLE_ART / "make_b2.py")
mb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mb)  # 只取样片 B2 的印法、纸、投影；不跑它的 main()
ma, jm = mb.ma, mb.jm

from make07_lib import MEDIA, SCALE, html_doc, shoot, work_root  # noqa: E402

REL = "episodes/02-impeccable/assets-v5"
OUT = MEDIA / REL
WORK = work_root() / "yt-ep02-assets-v5"

INK = "#26231F"
CORAL = "#D97757"
HL = "#FFD23F"
FADED_HEX = "#968F85"
NEWS_BG = "#EFE9D8"

FIT_JS = """
<script>
function fitAll(){document.querySelectorAll('.fit').forEach(function(e){
  var s=parseFloat(getComputedStyle(e).fontSize),n=0;
  while((e.scrollWidth>e.clientWidth+0.5||e.scrollHeight>e.clientHeight+0.5)&&s>6&&n<200){s-=0.5;n++;e.style.fontSize=s+'px';}
});document.body.setAttribute('data-fit','1');}
document.fonts.ready.then(fitAll);
</script>
"""

V5_CSS = f"""
.L{{position:absolute;color:{INK}}}
.fit{{overflow:hidden}}
.mk{{font-family:Marker;line-height:1.12}}
.hd{{font-family:Kalam;font-weight:700;line-height:1.1}}
.mn{{font-family:Menlo,Monaco,monospace;line-height:1.3}}
.sn{{font-family:Inter;line-height:1.2}}
.co{{color:{CORAL}}}
.ill{{position:absolute;font:600 10px/1 Inter;color:#6E675C;letter-spacing:.02em;white-space:nowrap}}
[data-h],[data-r]{{border-radius:3px}}
"""

ASSETS: dict[str, "Asset"] = {}


def h(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


class Asset:
    """一个素材：id、显示尺寸 w×h（画布像素）、屏显英文、性质。"""

    def __init__(self, aid, w, h_, screen=(), nature="示意（Illustration）", box=None, note="", reg=True):
        self.id, self.w, self.h = aid, w, h_
        self.screen, self.nature, self.box, self.note = list(screen), nature, box, note
        self.css = ""
        self.body = ""          # data-l 元素的 HTML
        self.layers: list[dict] = []
        self.refs: list[dict] = []
        self.scale = SCALE   # 成图像素 / 显示像素；只有 pil 层可以改（特大的路线图）
        if reg:
            ASSETS[aid] = self

    def ref(self, layout: Path, el_ids, note="", shift=None):
        """引用样片 v9 布局里已做好的元素：把元素源数据写进 ref.json，元素用到的图拷进 files/"""
        self.refs.append({"layout": str(layout), "ids": list(el_ids), "note": note, "shift": shift})
        return self

    # ---- 层登记
    def paper(self, kind="news", seed=1, name="paper", x=0, y=0, w=None, h=None, group="base", shadow=True, jag=4):
        self.layers.append({"name": name, "kind": "paper", "paper": kind, "seed": seed, "rect": (x, y, w or self.w - x, h or self.h - y),
                            "group": group, "shadow": shadow, "jag": jag})
        return self

    def html(self, name, group="layer", role=""):
        """data-l=name 的元素组成一层（元素在 self.body 里）"""
        self.layers.append({"name": name, "kind": "html", "group": group, "role": role})
        return self

    def hl(self, name, group="layer"):
        self.layers.append({"name": name, "kind": "hl", "group": group, "role": "荧光笔"})
        return self

    def wavy(self, name, group="layer"):
        self.layers.append({"name": name, "kind": "wavy", "group": group, "role": "珊瑚波浪下划线"})
        return self

    def ring(self, name, group="layer"):
        self.layers.append({"name": name, "kind": "ring", "group": group, "role": "珊瑚圈"})
        return self

    def page(self, name, body, css="", ink="dark", seed=1, group="base", edge=True, shadow=True, crops=None, size=None, at=(0, 0)):
        """网页印样：HTML 内容（不含撕边的大小）→ print_b2 → 撕边（parts make edge torn，四周多 36）。
        crops：{层名: (x, y, w, h)} 从印样里按内容坐标裁出的对齐层（只这块不透明）。"""
        self.layers.append({"name": name, "kind": "page", "body": body, "css": css, "ink": ink, "seed": seed, "group": group,
                            "edge": edge, "shadow": shadow, "crops": crops or {}, "size": size, "at": at})
        return self

    def copy(self, name, src: Path, group="base", resize=True, conv=None, role=""):
        self.layers.append({"name": name, "kind": "copy", "src": str(src), "group": group, "resize": resize, "conv": conv, "role": role})
        return self

    def pil(self, name, fn, group="layer", role=""):
        self.layers.append({"name": name, "kind": "pil", "fn": fn, "group": group, "role": role})
        return self

    def add(self, html_: str):
        self.body += html_
        return self


# ---------------------------------------------------------------- HTML 小件


def T(l, x, y, w, h_, text, cls="mk", size=20, extra="", align="left", nowrap=False, color=None):
    """一块字：data-l=l，放在 (x, y, w, h)，竖直居中，放不下自动缩字号。text 可含 span（荧光笔、圈）"""
    ws = "white-space:nowrap;" if nowrap else ""
    col = f"color:{color};" if color else ""
    return (f"<div class='L fit {cls}' data-l='{l}' style='left:{x}px;top:{y}px;width:{w}px;height:{h_}px;font-size:{size}px;"
            f"text-align:{align};display:flex;flex-direction:column;justify-content:center;{ws}{col}{extra}'>"
            f"<div>{text}</div></div>")


def HW(text, hname=None, rname=None):
    """字里的一个词：hname 给荧光笔层，rname 给珊瑚圈层"""
    attrs = (f" data-h='{hname}'" if hname else "") + (f" data-r='{rname}'" if rname else "")
    return f"<span{attrs}>{h(text)}</span>"


def ILL(l, x, y, text="Illustration", color="#6E675C", size=10):
    return f"<div class='L ill' data-l='{l}' style='left:{x}px;top:{y}px;font-size:{size}px;color:{color}'>{h(text)}</div>"


def SVG(l, w, h_, inner, x=0, y=0):
    return (f"<svg class='L' data-l='{l}' style='left:{x}px;top:{y}px' width='{w}' height='{h_}' viewBox='0 0 {w} {h_}' "
            f"xmlns='http://www.w3.org/2000/svg'>{inner}</svg>")


def DIV(l, x, y, w, h_, inner="", style=""):
    return f"<div class='L' data-l='{l}' style='left:{x}px;top:{y}px;width:{w}px;height:{h_}px;{style}'>{inner}</div>"


# ---------------------------------------------------------------- 手画笔画（有一点抖的路径）


def _rng(seed):
    return random.Random(seed)


def wob(points, seed=1, amp=1.2, closed=False):
    """折线点 → 带轻微抖动的平滑路径（Catmull-Rom 转三次贝塞尔）"""
    r = _rng(seed)
    p = [(x + r.uniform(-amp, amp), y + r.uniform(-amp, amp)) for x, y in points]
    if closed:
        p = p + p[:3]
    if len(p) < 3:
        return "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in p)
    d = f"M{p[0][0]:.1f} {p[0][1]:.1f}"
    for i in range(len(p) - 1):
        p0 = p[i - 1] if i > 0 else p[i]
        p1, p2 = p[i], p[i + 1]
        p3 = p[i + 2] if i + 2 < len(p) else p2
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        d += f" C{c1[0]:.1f} {c1[1]:.1f},{c2[0]:.1f} {c2[1]:.1f},{p2[0]:.1f} {p2[1]:.1f}"
    return d


def loop_pts(cx, cy, rx, ry, seed=1, turns=1.12, n=28):
    """手画圈：比一圈多画一点，头尾错开（同素材交接 loop() 的意思）"""
    r = _rng(seed)
    a0 = r.uniform(-2.6, -2.0)
    pts = []
    for k in range(n + 1):
        a = a0 + 2 * math.pi * turns * k / n
        s = 1 + 0.06 * math.sin(3 * a + seed) + (0.05 * k / n)
        pts.append((cx + rx * s * math.cos(a), cy + ry * s * math.sin(a)))
    return pts


def path(d, color=CORAL, sw=4, dash=None, fill="none", opacity=1):
    da = f" stroke-dasharray='{dash}'" if dash else ""
    return (f"<path d='{d}' fill='{fill}' stroke='{color}' stroke-width='{sw}' stroke-linecap='round' stroke-linejoin='round'"
            f" opacity='{opacity}'{da}/>")


def loop(cx, cy, rx, ry, seed=1, color=CORAL, sw=4):
    return path(wob(loop_pts(cx, cy, rx, ry, seed), seed, 0.8), color, sw)


def check(x, y, s=1.0, seed=1, color=CORAL, sw=4):
    return path(wob([(x, y + 18 * s), (x + 13 * s, y + 32 * s), (x + 40 * s, y)], seed, 0.8), color, sw)


def arrow(pts, seed=1, color=CORAL, sw=4, head=14):
    d = wob(pts, seed, 1.0)
    (x1, y1), (x2, y2) = pts[-2], pts[-1]
    a = math.atan2(y2 - y1, x2 - x1)
    hx1, hy1 = x2 - head * math.cos(a - 0.45), y2 - head * math.sin(a - 0.45)
    hx2, hy2 = x2 - head * math.cos(a + 0.45), y2 - head * math.sin(a + 0.45)
    return path(d, color, sw) + path(f"M{hx1:.1f} {hy1:.1f} L{x2:.1f} {y2:.1f} L{hx2:.1f} {hy2:.1f}", color, sw)


def wave(x1, x2, y, seed=1, amp=4, color=CORAL, sw=3.5):
    n = max(4, int((x2 - x1) / 14))
    return path(wob([(x1 + (x2 - x1) * k / n, y + (amp if k % 2 else -amp)) for k in range(n + 1)], seed, 0.5), color, sw)


def hand(text, x, y, size=22, color=CORAL, anchor="start", rot=0):
    """珊瑚手写字（SVG text，Kalam）"""
    tr = f" transform='rotate({rot} {x} {y})'" if rot else ""
    return (f"<text x='{x}' y='{y}' font-family='Kalam' font-weight='700' font-size='{size}' fill='{color}' text-anchor='{anchor}'{tr}>"
            f"{h(text)}</text>")


# ---------------------------------------------------------------- 出图


def _doc(a: Asset, css_extra: str, clear=True, body=None) -> str:
    return html_doc(a.w, a.h, (body if body is not None else a.body) + FIT_JS, css=mb.KRAFT_CSS + jm.NEWS_CSS + V5_CSS + a.css + css_extra, clear=clear)


def _shoot(a: Asset, lname: str, html_: str, w=None, h_=None) -> Image.Image:
    raw = WORK / "raw" / a.id / f"{lname}.png"
    shoot(html_, w or a.w, h_ or a.h, raw, WORK / "html" / a.id)
    return Image.open(raw).convert("RGBA")


def _only(sel: str = "") -> str:
    base = "[data-l],[data-l] *{visibility:hidden!important}"
    return base + (f" {sel}{{visibility:visible!important}}" if sel else "")


def render_layer(a: Asset, L: dict, d: Path | None = None) -> dict:
    """出一层，返回登记信息（文件名、像素、显示尺寸、投影）"""
    d = d or OUT / a.id
    rec = {"name": L["name"], "group": L["group"]}
    if L.get("role"):
        rec["role"] = L["role"]
    W, H = round(a.w * a.scale), round(a.h * a.scale)
    k = L["kind"]
    if k == "paper":
        x, y, w, h_ = L["rect"]
        if L["paper"] == "kraft":
            body, css = f"<div class='kr'>{mb.KRAFT_GRAIN.format(seed=L['seed'])}</div>", ""
        else:
            body, css = mb.newsprint_body(w, h_, L["seed"]), ""
        raw = WORK / "raw" / a.id / f"{L['name']}-flat.png"
        shoot(html_doc(w, h_, body, css=mb.KRAFT_CSS + jm.NEWS_CSS + css, clear=False), w, h_, raw, WORK / "html" / a.id)
        t = jm.torn_news(raw, WORK / "raw" / a.id / f"{L['name']}-torn.png", L["seed"], jag=L["jag"])
        piece = Image.open(WORK / "raw" / a.id / t["file"]).convert("RGBA")
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        im.paste(piece, (round(x * SCALE), round(y * SCALE)))
        rec["role"] = rec.get("role") or {"news": "新闻纸", "kraft": "牛皮纸"}.get(L["paper"], L["paper"])
    elif k == "html":
        im = _shoot(a, L["name"], _doc(a, _only(f"[data-l='{L['name']}'], [data-l='{L['name']}'] *")))
    elif k == "hl":
        css = (_only() + f" [data-h='{L['name']}']{{visibility:visible!important;color:transparent!important;"
               f"background:linear-gradient(transparent 12%,rgba(255,210,63,.82) 12%,rgba(255,210,63,.82) 92%,transparent 92%)}}")
        im = _shoot(a, L["name"], _doc(a, css))
    elif k == "wavy":
        css = (_only() + f" [data-r='{L['name']}']{{visibility:visible!important;color:transparent!important;"
               f"text-decoration:underline wavy {CORAL};text-decoration-thickness:2.5px;text-underline-offset:5px}}")
        im = _shoot(a, L["name"], _doc(a, css))
    elif k == "ring":
        css = (_only() + f" [data-r='{L['name']}']{{visibility:visible!important;color:transparent!important;"
               f"outline:3.5px solid {CORAL};outline-offset:4px;border-radius:40%}}")
        im = _shoot(a, L["name"], _doc(a, css))
    elif k == "page":
        pad = 36 if L["edge"] else 0
        pw, ph = L["size"] or (a.w, a.h)
        W, H = round(pw * SCALE), round(ph * SCALE)
        cw, ch = pw - 2 * pad, ph - 2 * pad
        raw = WORK / "raw" / a.id / f"{L['name']}-flat.png"
        shoot(html_doc(cw, ch, L["body"], css=V5_CSS + L["css"]), cw, ch, raw, WORK / "html" / a.id)
        if L["edge"]:
            erec = ma.edge(raw, WORK / "raw" / a.id / f"{L['name']}-edge.png", "torn", L["seed"])
            src = Image.open(WORK / "raw" / a.id / f"{L['name']}-edge.png").convert("RGBA")
            win = erec["window"]
        else:
            src = Image.open(raw).convert("RGBA")
            win = {"x": 0, "y": 0}
        ink = {"dark": mb.INK, "faded": mb.FADED}[L["ink"]]
        im = mb.print_b2(src, L["seed"] + 7, ink=ink, grain=0.03 if L["ink"] == "faded" else 0.035)
        im = im.resize((W, H), Image.LANCZOS) if im.size != (W, H) else im
        rec["ink"] = L["ink"]
        rec["window"] = [win["x"] / SCALE, win["y"] / SCALE]
        rec["dark_share"] = dark_share(im)
        if L["size"]:
            rec["at"] = list(L["at"])
        for cname, (cx, cy, cw2, ch2) in L["crops"].items():
            box = (round((win["x"] / SCALE + cx) * SCALE), round((win["y"] / SCALE + cy) * SCALE),
                   round((win["x"] / SCALE + cx + cw2) * SCALE), round((win["y"] / SCALE + cy + ch2) * SCALE))
            c = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            c.paste(im.crop(box), box[:2])
            c.save(d / f"{cname}.png")
            rec.setdefault("crops", []).append({"name": cname, "file": f"{cname}.png", "box_display": [b / SCALE for b in box]})
    elif k == "copy":
        src = Image.open(L["src"]).convert("RGBA")
        if L["conv"]:
            src = L["conv"](src)
        if L["resize"] and src.size != (W, H):
            src = src.resize((W, H), Image.LANCZOS)
        im = src
        rec["from"] = str(Path(L["src"]).relative_to(MEDIA)) if str(L["src"]).startswith(str(MEDIA)) else L["src"]
    elif k == "pil":
        im = L["fn"](W, H)
    elif k == "sub":
        sub = L["sub"]
        sd = WORK / "sub" / a.id / sub.id
        shutil.rmtree(sd, ignore_errors=True)
        sd.mkdir(parents=True)
        srecs = [render_layer(sub, x, sd) for x in sub.layers]
        im = composite(sub, srecs, sd, shadows=False)
        rec["at"] = list(L["at"])
        L = {**L, "shadow": True}
        k = "paper"
    else:
        raise ValueError(k)
    im.save(d / f"{L['name']}.png")
    rec.update({"file": f"{L['name']}.png", "px": list(im.size), "display": [im.width / a.scale, im.height / a.scale]})
    if L.get("shadow") and k in ("paper", "page"):
        rec["shadow"] = jm.shadow_of(im, d / f"{L['name']}-shadow.png")
    return rec


def dark_share(im: Image.Image) -> float:
    """印样深色占比：整张图压在纸色上，灰度 < 70 的像素占整张图的比例（同制作卡 1.7 节的量法：样片 b2-page-crop 量得 53.4%）"""
    a = np.asarray(im.convert("RGBA")).astype(np.float32)
    al = a[..., 3:4] / 255
    rgb = a[..., :3] * al + np.array([245, 240, 228], np.float32) * (1 - al)
    g = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
    return round(float((g < 70).mean()), 4)


def composite(a: Asset, recs: list[dict], d: Path | None = None, shadows=True) -> Image.Image:
    """合成预览：base + layer + 每组序列帧的第一张（state 不进）"""
    d = d or OUT / a.id
    W, H = round(a.w * a.scale), round(a.h * a.scale)
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    seen = set()
    for r in recs:
        g = r["group"]
        if g == "state":
            continue
        if g.startswith("frame:"):
            if g in seen:
                continue
            seen.add(g)
        im = Image.open(d / r["file"]).convert("RGBA")
        ax, ay = r.get("at", (0, 0))
        if "shadow" in r and shadows:
            sh = Image.open(d / r["shadow"]["file"]).convert("RGBA")
            ox, oy = r["shadow"]["offset"]
            tmp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            tmp.paste(sh, (round((ax + ox) * SCALE), round((ay + oy) * SCALE)), sh)
            out = Image.alpha_composite(out, tmp)
        tmp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        tmp.paste(im, (round(ax * SCALE), round(ay * SCALE)), im)
        out = Image.alpha_composite(out, tmp)
    return out


def build(a: Asset) -> dict:
    d = OUT / a.id
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    recs = [render_layer(a, L) for L in a.layers]
    refs = [write_ref(a, r) for r in a.refs]
    out = {"id": a.id, "display": [a.w, a.h], "px": [round(a.w * a.scale), round(a.h * a.scale)], "box": a.box, "screen": a.screen,
            "nature": a.nature, "note": a.note, "layers": recs}
    if refs:
        out["refs"] = refs
        if not a.w:  # 纯引用：显示尺寸取引用元素的外框（样片 v9 平移进全片画布；开头拼贴按 1/1.2 缩放）
            bb = [r_["bbox"] for r_ in refs if r_.get("bbox")]
            sz = [r_["size"] for r_ in refs if r_.get("size")]
            if bb:
                x0, y0 = min(b[0] for b in bb), min(b[1] for b in bb)
                x1, y1 = max(b[2] for b in bb), max(b[3] for b in bb)
                out["display"] = [x1 - x0, y1 - y0]
                out["box"] = out["box"] or [x0, y0, x1, y1]
            elif sz:
                out["display"] = [max(z[0] for z in sz), max(z[1] for z in sz)]
            elif card_box(a.id):  # 引用元素量不出尺寸（文字等）：用制作卡给的位置外框
                b = card_box(a.id)
                out["display"] = [b[2] - b[0], b[3] - b[1]]
                out["box"] = out["box"] or b
            out["px"] = [2 * out["display"][0], 2 * out["display"][1]]
    return out


def _el_bbox(e, ox=0.0, oy=0.0):
    """样片布局元素的外框（图按宽和原图比例算高；组按子元素合并；文字没有尺寸，返回 None）"""
    x, y = ox + float(e.get("x", 0)), oy + float(e.get("y", 0))
    if e.get("type") == "group" and e.get("children"):
        bs = [b for b in (_el_bbox(c, x, y) for c in e["children"]) if b]
        if not bs:
            return None
        return (min(b[0] for b in bs), min(b[1] for b in bs), max(b[2] for b in bs), max(b[3] for b in bs))
    w, h = e.get("width"), e.get("height")
    if isinstance(w, (int, float)) and not isinstance(h, (int, float)) and isinstance(e.get("src"), str) and (MEDIA / e["src"]).is_file():
        iw, ih = Image.open(MEDIA / e["src"]).size
        h = w * ih / iw
    if isinstance(w, (int, float)) and isinstance(h, (int, float)):
        return (x, y, x + w, y + h)
    return None


_CARD_BOX: dict | None = None


def card_box(aid):
    """全片制作卡第 2 节表格里这一项的「位置（画布）」外框"""
    global _CARD_BOX
    if _CARD_BOX is None:
        _CARD_BOX = {}
        txt = (EP / "storyboard" / "全片制作卡.md").read_text()
        for line in txt[txt.index("## 2. 素材清单"):txt.index("## 3. 音效清单")].splitlines():
            m = re.match(r"\|\s*([A-Za-z][A-Za-z0-9-]*)\s*\|.*?（(\d+), (\d+)）–（(\d+), (\d+)）", line)
            if m and m.group(1) not in _CARD_BOX:
                _CARD_BOX[m.group(1)] = [int(v) for v in m.groups()[1:]]
    return _CARD_BOX.get(aid)


def _find(els, want, acc):
    for e in els:
        if e.get("id") in want:
            acc[e["id"]] = e
        if e.get("children"):
            _find(e["children"], want, acc)


def _srcs(e, acc):
    if isinstance(e, dict):
        for k, v in e.items():
            if k in ("src", "v") and isinstance(v, str) and v.endswith(".png"):
                acc.append(v)
            else:
                _srcs(v, acc)
    elif isinstance(e, list):
        for v in e:
            _srcs(v, acc)


def write_ref(a: Asset, r: dict) -> dict:
    d = OUT / a.id
    lay = json.loads(Path(r["layout"]).read_text())
    found: dict = {}
    for st in lay["stations"]:
        acc: dict = {}
        _find(st["elements"], set(r["ids"]), acc)
        for k, v in acc.items():
            found[k] = {"station": st.get("id"), "element": v}
    missing = [i for i in r["ids"] if i not in found]
    if missing:
        raise SystemExit(f"{a.id}: 样片布局里找不到 {missing}（{r['layout']}）")
    files = []
    srcs: list[str] = []
    _srcs([f["element"] for f in found.values()], srcs)
    (d / "files").mkdir(exist_ok=True)
    for s_ in sorted(set(srcs)):
        shutil.copyfile(MEDIA / s_, d / "files" / Path(s_).name)
        files.append({"from": s_, "file": f"files/{Path(s_).name}"})
    layout_rel = str(Path(r["layout"]).resolve().relative_to(EP.parents[2]))
    doc = {"source": layout_rel, "shift": r["shift"], "note": r["note"], "elements": found, "files": files}
    name = "ref.json" if len(a.refs) == 1 else f"ref-{r['ids'][0]}.json"
    (d / name).write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n")
    out = {"file": name, "source": layout_rel, "ids": r["ids"], "files": [f["file"] for f in files]}
    region = {st.get("id"): st.get("region") or {} for st in lay["stations"]}  # 站内坐标 + 站的区域左上角 = 样片画布坐标
    rects = [b for b in (_el_bbox(f["element"], region.get(f["station"], {}).get("x", 0), region.get(f["station"], {}).get("y", 0))
                         for f in found.values()) if b]
    if rects:
        x0, y0 = min(b[0] for b in rects), min(b[1] for b in rects)
        x1, y1 = max(b[2] for b in rects), max(b[3] for b in rects)
        if r["shift"]:  # 样片 v9：整体平移进全片画布
            sx, sy = r["shift"]
            out["bbox"] = [round(x0 + sx), round(y0 + sy), round(x1 + sx), round(y1 + sy)]
            out["size"] = [round(x1 - x0), round(y1 - y0)]
        else:  # 开头拼贴：按 1/1.2 等比缩放后放进整张画布（位置见制作卡 2.2 节）
            out["size"] = [round((x1 - x0) / 1.2), round((y1 - y0) / 1.2)]
    return out


def run(ids=None, workers=8):
    OUT.mkdir(parents=True, exist_ok=True)
    shutil.rmtree(WORK, ignore_errors=True)
    todo = [a for a in ASSETS.values() if not ids or a.id in ids]
    with ThreadPoolExecutor(workers) as ex:
        res = list(ex.map(build, todo))
    shutil.rmtree(WORK, ignore_errors=True)
    return res


def sha256(p: Path) -> str:
    hh = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            hh.update(c)
    return hh.hexdigest()


# ---------------------------------------------------------------- 常用素材型


def R(l, text, weight=1.0, cls="mk", size=20, align="left", color=None):
    """strip() 的一行"""
    return {"l": l, "text": text, "weight": weight, "cls": cls, "size": size, "align": align, "color": color}


def strip(aid, w, h_, rows, seed, paper="news", pad=(14, 10, 14, 10), gap=4, screen=None, nature="屏显字（新闻纸条）", box=None,
          ill=None, layers=True):
    """纸条/便签：一张纸 + 每行一层（自上而下按 weight 分高度）。ill：角上 Illustration 小字（文字或 None）"""
    a = Asset(aid, w, h_, screen=screen or [], nature=nature, box=box)
    a.paper(paper, seed=seed)
    l, t, r, b = pad
    tot = sum(x["weight"] for x in rows) or 1
    avail = h_ - t - b - gap * (len(rows) - 1)
    y = t
    for x in rows:
        hh = avail * x["weight"] / tot
        a.add(T(x["l"], l, round(y, 1), w - l - r, round(hh, 1), x["text"], cls=x["cls"], size=x["size"], align=x["align"], color=x["color"]))
        y += hh + gap
    if layers:
        seen = []
        for x in rows:
            if x["l"] not in seen:
                seen.append(x["l"])
                a.html(x["l"])
    if ill:
        a.add(ILL("ill", w - 8 - 7 * len(ill) * 0.62, h_ - 18, ill))
        a.html("ill")
    return a


def ink(aid, w, h_, parts, screen=None, nature="珊瑚色手画（路径）", box=None, group="layer"):
    """全是笔画的素材：parts = [(层名, svg 内容)]，每个一层"""
    a = Asset(aid, w, h_, screen=screen or [], nature=nature, box=box)
    for name, inner in parts:
        a.add(SVG(name, w, h_, inner))
        a.html(name, group=group if not name.startswith("f") or group != "layer" else group)
    return a
