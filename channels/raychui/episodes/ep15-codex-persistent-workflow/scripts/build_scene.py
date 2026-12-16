"""第 15 期《Codex 持久模式 · 共享额度下的 5 站夜班地铁》整片场景生成（v3，阶段 2C）。

视觉装置：tool / workflow_map_terminal / subway_map —— 一条手绘地铁线（Security → Meter → Gate → Transfer → Freight）
稳在桌面上，旁边一台写实 macOS 黑框终端（Illustration）逐行敲出结果；每到一站，站牌从淡轮廓点亮、手绘打勾。
与第 14 期（principle / paper_machine / harness_workbench_collage，3×3 施工工地蛇形）零重样。

素材（storyboard.md §5.2）：界面、终端、数据卡、交通卡、便签、站牌、演示大字一律 HTML/CSS → 无头 Chrome 2x 透明 PNG（html_kit）；
网页证据只用 B5 真剪报（v3 clip_manifest，CL01–CL08）；圈、划、箭头、勾、铁轨是 paperkit 手绘路径；零虚线、零 PIL 画界面。
双层字体：界面 / 终端 / 剪报内部用原生字体（-apple-system、SF Mono / Menlo）；演示大标题与冲击数字 Permanent Marker + #FFD23F 抹痕；
批注、便签、来源标签 Kalam 700；字幕由底座 Caveat + cream-tape-fill 负责。

一次性产出（只写本工作树与运行目录，不碰 YT-studio 主仓）：
- 大文件库 $RAYCHUI_MEDIA_ROOT/episodes/<slug>/assets/*.png|wav（RAYCHUI_MEDIA_ROOT 指向本工作树 samples/raychui/channel-media）
- data/layout.json、data/route.json、data/words.json（经底座 npm run outro 接好本期 outro/outro-matched.wav）
- data/assets/（素材根：符号链接；outro/ 是真目录，里面的 outro-matched.wav 是本期对齐片尾）
- 运行态 v3/storyboard.json（revision 3）

地形：一张连续暖米白方格桌，一镜到底。第一排 OPEN（终端 → 共享交通卡 → OpenAI 数据卡，0–41 s）· MAP（5 站线路图）·
CARD（全家共用交通卡）· NIGHT（夜班列车）· CASE（think / build / verify 真实案例）；第二排倒着走五站 SEC · METER · GATE · TRANSFER · FREIGHT
直到 SKIP（何时别用）；第三排 SIDE（另一面）· DO（今天就做），最后拉全景交片尾。
"""
from __future__ import annotations

import hashlib
import html as _html
import json
import copy
import math
import os
import random
import re
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import ImageFont

EP = Path(__file__).resolve().parents[1]
CH = EP.parents[1]
WT = CH.parents[1]
os.environ.setdefault("RAYCHUI_MEDIA_ROOT", str(WT / "samples/raychui/channel-media"))
os.environ.setdefault("EP15_HTML_WORK", str(Path(os.environ.get("RAYCHUI_TMP", "/Volumes/MySSD/80-Runtime/tmp")) / "ep15-scene-html"))
sys.path.insert(0, str(CH / "parts"))
sys.path.insert(0, str(CH))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from paperkit.media import root  # noqa: E402
from paperkit.scene import ell, hand_d, zig  # noqa: E402
from brand.stickers import sticker  # noqa: E402
import html_kit as hk  # noqa: E402

SLUG = "ep15-codex-persistent-workflow"
REV = 3
MEDIA = root()
OUT = MEDIA / "episodes" / SLUG / "assets"
NARR = MEDIA / "episodes" / SLUG / "narration"
OUT.mkdir(parents=True, exist_ok=True)
A = f"episodes/{SLUG}/assets/"
RUN = Path("/Volumes/MySSD/80-Runtime/studio-b/runs") / SLUG
V = RUN / f"v{REV}"
DATA = EP / "data"
STAGE = CH / "stage"
TMP = Path(os.environ.get("RAYCHUI_TMP", "/Volumes/MySSD/80-Runtime/tmp")) / "ep15-scene"
MAIN_MEDIA = Path("/Volumes/MySSD/10-Projects/apps/YT-studio/YT-studio/samples/raychui/channel-media")
EP12_ASSETS = MEDIA / "episodes/12-grok-bot-advisors/assets"
OUTRO_AUDIO = "outro/outro-matched.wav"
MANIFEST = V / SLUG / "clip_manifest.json"

INKHEX = "#26231F"
WARM = "#29241F"        # 主轮廓暖黑
VERM = "#B6422D"        # 朱红：只标当拍重点证据
REDPEN = "#C93A2E"
MOSS = "#2F7D4F"        # 墨绿：通过
TEAL = "#1B6E68"
MUSTARD = "#C98F12"
NAVY = "#1F2A44"
BROWN = "#8A5A3B"
GREY = "#8a8073"


def load(p: Path):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def write(p: Path, obj):
    Path(p).write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


# ---------------------------------------------------------------- 1. 词时
raw = load(EP / "逐词时间表.json")
flat = [w for s in raw["sentences"] for line in s["lines"] for w in line]
paras = [p.strip() for p in re.split(r"\n\s*\n", (RUN / "voiceover.txt").read_text(encoding="utf-8")) if p.strip()]
P: dict[int, list[dict]] = {}
_i = 0
for _n, _par in enumerate(paras, 1):
    _k = len([w for w in _par.split() if re.search(r"[A-Za-z0-9]", w)])
    P[_n] = flat[_i:_i + _k]
    _i += _k
assert _i == len(flat), (_i, len(flat))
SPEECH_END = round(flat[-1]["end"], 3)


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9.@%'$_-]", "", s.lower()).strip(".'-").replace("'", "")


class At(float):
    label = ""


def W(n: int, word: str, k: int = 1, off: float = 0.0) -> At:
    hits = [w for w in P[n] if norm(w["text"]) == word.lower().replace("'", "")]
    assert len(hits) >= k, (n, word, k, [norm(w["text"]) for w in P[n]])
    a = At(round(hits[k - 1]["start"] + off, 3))
    a.label = f"P{n:02d}:{word}" + (f"#{k}" if k > 1 else "") + (f"{off:+.2f}" if off else "")
    return a


def T(t: float, label: str) -> At:
    a = At(round(t, 3))
    a.label = label
    return a


def plus(at: At, d: float) -> At:
    a = At(round(float(at) + d, 3))
    a.label = f"{at.label}{d:+.2f}"
    return a


def pend(n: int) -> float:
    return P[n][-1]["end"]


# ---------------------------------------------------------------- 2. 站位、元素与逐拍登记
SW_, SH_ = 1780, 980
ORG = dict(OPEN=(0, 0), MAP=(3100, 0), CARD=(4880, 0), NIGHT=(6660, 0), CASE=(8440, 0),
           SEC=(8900, 980), METER=(7120, 980), GATE=(5340, 980), TRANSFER=(3560, 980), FREIGHT=(1780, 980), SKIP=(0, 980),
           SIDE=(0, 1960), DO=(1780, 1960))
ROUTE_ORDER = list(ORG)
STATIONS = {k: dict(id=k.lower(), region=dict(x=x, y=y, width=3100 if k == "OPEN" else SW_, height=SH_), elements=[])
            for k, (x, y) in ORG.items()}
CX, CY, CS = 890, 440, 1.15
BEATS: list[dict] = []
ZEV: list[tuple[float, str]] = []
SFX: list[tuple[float, str, int]] = []
EID = [0]
SECTION: dict[int, str] = {}
ASSETS: dict[str, dict] = {}


def keys(*pairs):
    return dict(keys=[dict(t=round(t, 4), v=round(v, 4), ease="linear") for t, v in pairs])


def nid(prefix):
    EID[0] += 1
    return f"{prefix}-{EID[0]:03d}"


def beat(t: At, cls, para, target, before, after, dur=0.6, zact=None, sfx=None, prio=1):
    assert before != after, (target, before)
    BEATS.append(dict(id="", para=f"P{para:02d}", start_sec=round(float(t), 3), end_sec=round(float(t) + dur, 3),
                      trigger=t.label or f"P{para:02d}", target=target, before_state=before, after_state=after,
                      change_class_expected=cls, mute_reading=SECTION.get(para, "")))
    act = zact or {"A_state": "point", "B_spatial": "push", "C_pan": "walk", "D_swap": "present"}[cls]
    ZEV.append((float(t) - 0.12, act))
    if sfx:
        SFX.append((float(t), sfx, prio))


def pill(cx, cy, rx, ry, seed=1, n=5.0, a0=-100, a1=275, k=56):
    """贴合文字行的手绘圆角框（超椭圆），不切到行首行尾字母。"""
    r = random.Random(seed)
    pts = []
    for i in range(k + 1):
        th = math.radians(a0 + (a1 - a0) * i / k)
        c, s_ = math.cos(th), math.sin(th)
        j = 1 + r.uniform(-.012, .012)
        pts.append((cx + rx * j * math.copysign(abs(c) ** (2 / n), c), cy + ry * j * math.copysign(abs(s_) ** (2 / n), s_)))
    return "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts)


def put(st, a, x, y, t=None, how=None, d=0.5, rot=0.0, out=None, el_id=None, **kw):
    """a 的 (x, y) 是内容左上角（不含透明 pad）。"""
    pad = a["pad"]
    el = dict(type="image", id=el_id or nid(a["name"]), src=a["src"], x=round(x - pad, 1), y=round(y - pad, 1),
              width=round(a["w"], 1), height=round(a["h"], 1), rotate=rot)
    op = []
    if t is not None:
        t = float(t)
        el["show"] = [{"from": round(max(t - 0.02, 0.0), 3)}]
        if how == "wipe":
            el["wipe"] = keys((t, 0.0), (t + d * 0.45, 0.5), (t + d, 1.0))
        elif how == "slide":
            el["translateY"] = keys((t, -60.0), (t + d * 0.65, 5.0), (t + d, 0.0))
            op = [(t, 0.0), (t + d * 0.4, 1.0)]
        elif how == "slidex":
            el["translateX"] = keys((t, 90.0), (t + d * 0.7, -4.0), (t + d, 0.0))
            op = [(t, 0.0), (t + d * 0.4, 1.0)]
        elif how == "pop":
            el["scale"] = keys((t, 0.05), (t + d * 0.6, 1.1), (t + d, 1.0))
            el["style"] = {"transformOrigin": "50% 50%"}
            op = [(t, 0.0), (t + 0.08, 1.0)]
        elif how == "stamp":
            el["scale"] = keys((t, 1.6), (t + d * 0.7, 0.96), (t + d, 1.0))
            el["style"] = {"transformOrigin": "50% 50%"}
            op = [(t, 0.0), (t + 0.06, 1.0)]
        elif how == "fade":
            op = [(t, 0.0), (t + d, 1.0)]
    if out is not None:
        if not op:
            op = [(0.0, 1.0)]
        op += [(float(out), 1.0), (float(out) + 0.45, 0.0)]
    if op:
        el["opacity"] = keys(*op)
    el.update(kw)
    el["_box"] = (x, y, x + a["w"] - 2 * pad, y + a["h"] - 2 * pad)
    STATIONS[st]["elements"].append(el)
    return el


def pen(st, d, t, dur=0.55, color=REDPEN, sw=5.0, out=None):
    nums = list(map(float, re.findall(r"-?\d+(?:\.\d+)?", d)))
    xs, ys = nums[0::2], nums[1::2]
    x, y = round(min(xs) - 14, 1), round(min(ys) - 14, 1)
    w, h = round(max(xs) - x + 14, 1), round(max(ys) - y + 14, 1)
    t = float(t)
    p = dict(d=d, stroke=color, strokeWidth=sw, linecap="round", linejoin="round", draw=keys((t, 0.0), (t + dur, 1.0)))
    op = [(t, 0.0), (t + 0.04, 1.0)]
    if out is not None:
        op += [(float(out), 1.0), (float(out) + 0.45, 0.0)]
    p["opacity"] = keys(*op)
    el = dict(type="path", id=nid("pen"), x=x, y=y, width=w, height=h, viewBox=f"{x} {y} {w} {h}", paths=[p],
              show=[{"from": round(max(t - 0.02, 0.0), 3)}])
    STATIONS[st]["elements"].append(el)
    return el


def rail(st, pts, t=None, dur=1.0, seed=1, out=None, ties=True, color=WARM, sw=8.0):
    """粗暖黑手绘地铁轨：主线 + 一排短枕木（同一支笔），t=None 表示第 0 帧就在纸上。"""
    d = hand_d(pts, seed=seed, amp=1.3, step=22)
    if ties:
        segs = []
        L = 0.0
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
            seg = math.hypot(xb - xa, yb - ya)
            n = int(seg // 34)
            for k in range(1, n):
                u = k / n
                px, py = xa + (xb - xa) * u, ya + (yb - ya) * u
                nx, ny = -(yb - ya) / seg, (xb - xa) / seg
                r = random.Random(seed * 97 + int(L) + k)
                j = r.uniform(-1.2, 1.2)
                segs.append(f"M{px - nx * 11 + j:.1f} {py - ny * 11:.1f} L{px + nx * 11:.1f} {py + ny * 11 + j:.1f}")
            L += seg
        d = d + " " + " ".join(segs)
    if t is None:
        nums = list(map(float, re.findall(r"-?\d+(?:\.\d+)?", d)))
        xs, ys = nums[0::2], nums[1::2]
        x, y = round(min(xs) - 14, 1), round(min(ys) - 14, 1)
        w, h = round(max(xs) - x + 14, 1), round(max(ys) - y + 14, 1)
        el = dict(type="path", id=nid("rail"), x=x, y=y, width=w, height=h, viewBox=f"{x} {y} {w} {h}",
                  paths=[dict(d=d, stroke=color, strokeWidth=sw, linecap="round", linejoin="round")])
        STATIONS[st]["elements"].append(el)
        return el
    return pen(st, d, t, dur, color=color, sw=sw, out=out)


def tick(x, y, s=1.0, seed=1):
    """手绘勾：带抖动的两笔折线（不用字形）。"""
    return hand_d([(x, y), (x + 9 * s, y + 11 * s), (x + 27 * s, y - 13 * s)], seed=seed, amp=0.9 * s, step=6)


def xmark(x, y, s=14, seed=1):
    return (hand_d([(x - s, y - s), (x + s, y + s)], seed=seed, amp=0.8, step=8) + " "
            + hand_d([(x + s, y - s), (x - s, y + s)], seed=seed + 1, amp=0.8, step=8))


def strike(x0, x1, y, seed=1):
    return hand_d([(x0, y), ((x0 + x1) / 2, y + 2), (x1, y - 1)], seed=seed, amp=1.0, step=18)


def arrow_pts(pts, head=15, seed=1, amp=0.9):
    (xa, ya), (xb, yb) = pts[-2], pts[-1]
    a = math.atan2(yb - ya, xb - xa)
    h1 = (xb - head * math.cos(a - .45), yb - head * math.sin(a - .45))
    h2 = (xb - head * math.cos(a + .45), yb - head * math.sin(a + .45))
    return hand_d(pts, seed=seed, amp=amp, step=16) + f" M{h1[0]:.1f} {h1[1]:.1f} L{xb:.1f} {yb:.1f} L{h2[0]:.1f} {h2[1]:.1f}"


def box(el):
    return el["_box"]


def ring(st, el, t, para, target, after_state, color=REDPEN, pad=(12, 8), sw=4.0, dur=0.6, seed=None, zact="point", out=None, before="plain"):
    x0, y0, x1, y1 = box(el)
    pen(st, pill((x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2 + pad[0], (y1 - y0) / 2 + pad[1], seed=seed or EID[0]), t, dur, color=color, sw=sw, out=out)
    beat(t, "A_state", para, target, before, after_state, zact=zact, sfx="pencil")


def underline(st, el, t, para, target, after_state, color=REDPEN, frac=(0.0, 1.0), dy=4, sw=5.0, zact="point", out=None):
    x0, y0, x1, y1 = box(el)
    a, b = x0 + (x1 - x0) * frac[0], x0 + (x1 - x0) * frac[1]
    pen(st, strike(a, b, y1 + dy, seed=EID[0]), t, 0.4, color=color, sw=sw, out=out)
    beat(t, "A_state", para, target, "plain", after_state, zact=zact)


def check(st, el, t, para, target, after_state, dx=10, dy=None, color=MOSS, s=1.0, out=None, zact="nod"):
    x0, y0, x1, y1 = box(el)
    pen(st, tick(x1 + dx, (y0 + y1) / 2 if dy is None else y0 + dy, s, seed=EID[0]), t, 0.35, color=color, sw=5.5, out=out)
    beat(t, "A_state", para, target, "unchecked", after_state, zact=zact)


def cross_out(st, el, t, para, target, after_state, out=None, frac=(0.0, 1.0), zact="point"):
    x0, y0, x1, y1 = box(el)
    a, b = x0 + (x1 - x0) * frac[0], x0 + (x1 - x0) * frac[1]
    pen(st, strike(a - 4, b + 4, (y0 + y1) / 2 + 2, seed=EID[0]), t, 0.4, color=REDPEN, sw=5.0, out=out)
    beat(t, "A_state", para, target, "standing", after_state, zact=zact, sfx="pencil")


# ---------------------------------------------------------------- 3. HTML/CSS 组件（html_kit 2x 透明 PNG）
FONTFILE = {"marker": hk.FONTS / "PermanentMarker-Regular.ttf", "kalam": hk.FONTS / "Kalam-Bold.ttf", "anton": hk.FONTS / "Anton-Regular.ttf",
            "ui": "/System/Library/Fonts/Helvetica.ttc", "mono": "/System/Library/Fonts/Menlo.ttc"}
_FW: dict = {}


def fw(cls, size, text):
    """量字宽（只量不画）。ui 用 Helvetica、mono 用 Menlo 近似 -apple-system / SF Mono。"""
    if cls not in _FW:
        _FW[cls] = ImageFont.truetype(str(FONTFILE[cls]), 100)
    return _FW[cls].getlength(text) * size / 100


def _plain(s):
    return _html.unescape(re.sub(r"<[^>]+>", "", s))


def hasset(name, w, h, body, css="", pad=0.0, **meta):
    a = hk.job(name, w, h, body, OUT, css=css, pad=pad)
    a = dict(name=name, src=A + f"{name}.png", **a, **meta)
    ASSETS[name] = a
    return a


P_CSS = """
.sh{position:absolute;filter:drop-shadow(5px 8px 7px rgba(40,30,20,.27))}
.pp{position:absolute;left:0;top:0;right:0;bottom:0}
.torn{clip-path:polygon(0 1.2%,9% 0,24% .9%,43% 0,61% .8%,79% 0,100% 1%,99.3% 26%,100% 52%,99.4% 78%,100% 99%,76% 100%,55% 99.2%,33% 100%,12% 99.3%,0 100%,.6% 72%,0 47%,.5% 22%)}
.kr{position:absolute;left:0;top:0;right:0;bottom:0;background:linear-gradient(165deg,#d2b07f,#bf9763)}
.cap{position:absolute;font:700 11.5px -apple-system,sans-serif;letter-spacing:.14em;color:#8a8073;white-space:nowrap}
.ill{position:absolute;font:600 9.5px -apple-system,sans-serif;letter-spacing:.12em;color:#a59c8e;white-space:nowrap}
.illchip{position:absolute;padding:2px 7px;border-radius:5px;font:700 9.5px -apple-system,sans-serif;letter-spacing:.12em;white-space:nowrap}
"""
TAPES = {"sage": hk.paper("tape/sage.png"), "kraft": hk.paper("tape/kraft.png"), "cream": hk.paper("tape/cream-long.png"),
         "sagef": hk.paper("tape/sage-flat.png"), "creams": hk.paper("tape/cream.png")}


def tapes_html(P, tapes):
    return "".join(f"<img src='{TAPES[k]}' style='position:absolute;left:{P + x}px;top:{P + y}px;width:{tw_}px;transform:rotate({r}deg);opacity:.95'>"
                   for k, x, y, tw_, r in tapes)


def hpaper(name, w, h, inner="", bg="#fffdf8", kraft=False, tapes=(), torn=True, css="", ill=False, radius=3):
    """白纸撕边卡（可选牛皮纸垫层、官方胶带、ILLUSTRATION 角标）。put(x, y) 即纸面左上。"""
    P = 40   # 透明边容得下上移的胶带（3A：胶带不压小标题）
    under = (f"<div class='sh' style='left:{P - 12}px;top:{P + 10}px;width:{w + 14}px;height:{h}px;transform:rotate(-1.3deg)'>"
             f"<div class='kr torn'></div></div>") if kraft else ""
    paper = (f"<div class='sh' style='left:{P}px;top:{P}px;width:{w}px;height:{h}px'>"
             f"<div class='pp{' torn' if torn else ''}' style='background:{bg};border-radius:{radius}px'></div></div>")
    lab = "<div class='ill' style='right:12px;bottom:7px'>ILLUSTRATION</div>" if ill else ""
    body = f"<div style='position:absolute;left:{P}px;top:{P}px;width:{w}px;height:{h}px'>{inner}{lab}</div>"
    return hasset(name, w + 2 * P, h + 2 * P, under + paper + body + tapes_html(P, tapes), P_CSS + css, pad=P)


STICKY = {"yellow": ("sticky/yellow.png", 258, 228), "mint": ("sticky/mint.png", 228, 198), "kraft": ("sticky/kraft.png", 238, 208),
          "lined": ("sticky/lined.png", 248, 218), "wide": ("sticky/wide.png", 448, 258)}


def hsticky(name, inner, kind="yellow", w=None, tape="creams"):
    """官方便签纸（paper/sticky/*）+ Kalam 700 手写。"""
    src, sw_, sh_ = STICKY[kind]
    w = w or sw_
    h = sh_ * w / sw_
    P = 16
    tp = (f"<img src='{TAPES[tape]}' style='position:absolute;left:{P + w / 2 - 48:.0f}px;top:{P - 14}px;width:96px;transform:rotate(-4deg);opacity:.95'>"
          if tape else "")
    return hasset(name, w + 2 * P, h + 2 * P, f"<img src='{hk.paper(src)}' style='position:absolute;left:{P}px;top:{P}px;width:{w:.0f}px;height:{h:.0f}px'>"
                  f"<div class='kalam' style='position:absolute;left:{P}px;top:{P}px;width:{w:.0f}px;height:{h:.0f}px'>{inner}</div>{tp}", pad=P, sw=w, sh=h)


def ht(name, text, cls="kalam", size=24, color=INKHEX, extra="", lh=1.25, pad=6):
    """演示层 / 界面层文字（可多行，按真字体量宽）。"""
    lines = text.replace("<br>", "\n").split("\n")   # 3A：调用处多写 <br>，原先只算一行高，第二行被裁掉一半
    w = max(fw(cls, size, _plain(s)) for s in lines) * 1.05 + 2 * pad + 8
    h = size * lh * len(lines) + 2 * pad
    return hasset(name, w + 2 * pad, h + 2 * pad,
                  f"<div class='{cls}' style='position:absolute;left:{2 * pad}px;top:{2 * pad}px;font-size:{size}px;line-height:{lh};"
                  f"color:{color};white-space:nowrap;{extra}'>{'<br>'.join(lines)}</div>", pad=pad)


def swipe(name, w, h, rot=-1.5):
    """荧光黄 #FFD23F 抹痕（不规则圆角 + 轻微倾斜），放在字的下层。"""
    css = (f".s{{position:absolute;left:4px;top:{h * 0.18:.0f}px;width:{w - 8:.0f}px;height:{h * 0.64:.0f}px;background:{hk.HIGHLIGHT};"
           f"opacity:.92;border-radius:14px 6px 18px 5px / 9px 14px 6px 12px;transform:rotate({rot}deg) skewX(-6deg)}}")
    return hasset(name, w, h, "<div class='s'></div>", css)


def headline(st, name, text, t, x, y, size=46, hl=None, color="#1d1b19", out=None, how="wipe"):
    """演示大字（Permanent Marker），hl 部分垫 #FFD23F 抹痕。返回文字元素。"""
    a = ht(name, text, "marker", size, color, pad=6, lh=1.15)
    if hl:
        pre = _plain(text[:text.index(hl)])
        sx = x + 6 + fw("marker", size, pre) * 1.05 - 10
        sw_ = swipe(name + "_sw", fw("marker", size, _plain(hl)) * 1.05 + 26, round(size * 0.95), rot=-1.2)
        put(st, sw_, sx, y + 6 + size * 0.18, t=plus(t, 0.3), how="wipe", d=0.4, out=out)
    return put(st, a, x, y, t=t, how=how, d=0.5, out=out)


def kal(st, name, text, t, x, y, size=26, color=INKHEX, how="wipe", d=0.6, rot=0.0, out=None):
    return put(st, ht(name, text, "kalam", size, color), x, y, t=t, how=how, d=d, rot=rot, out=out)


def hsrc(name, text, label="SOURCE"):
    """来源标签：Kalam 700 手写在牛皮小签上。"""
    w = fw("kalam", 17, _plain(text)) * 1.06 + fw("kalam", 13, label) * 1.15 + 46
    return hasset(name, w, 40, "<div class='kalam' style='position:absolute;left:3px;top:4px;height:30px;display:flex;align-items:center;gap:8px;padding:0 12px;"
                  "border-radius:5px;background:#e9d9bd;box-shadow:0 1px 0 rgba(0,0,0,.08),2px 3px 6px rgba(40,30,20,.18);white-space:nowrap;transform:rotate(-1deg)'>"
                  f"<span style='font-size:13px;letter-spacing:.1em;color:#9b7f5c'>{label}</span>"
                  f"<span style='font-size:17px;color:#4f473c'>{text}</span></div>")


def hstamp(name, text, color="#C0392B", size=26, rot=-6):
    w = fw("anton", size, text) * 1.04 + len(text) * size * 0.08 + 48
    h = size * 1.45 + 22
    return hasset(name, w + 24, h + 24, f"<div class='anton' style='position:absolute;left:12px;top:12px;padding:5px 16px;border:4px solid {color};border-radius:8px;"
                                         f"color:{color};font-size:{size}px;letter-spacing:.08em;white-space:nowrap;opacity:.9;transform:rotate({rot}deg);"
                                         f"background:rgba(255,253,248,.55)'>{text}</div>", pad=12)


def hchip(name, text, fg="#2b2f38", bg="#fff", border="#e3ded4", size=14.0, cls="mono", extra=""):
    w = fw("mono" if cls == "mono" else "ui", size, _plain(text)) * 1.05 + 30
    return hasset(name, w + 8, size + 24, f"<div class='{cls}' style='position:absolute;left:4px;top:4px;height:{size + 14:.0f}px;padding:0 11px;display:flex;"
                                         f"align-items:center;border-radius:7px;background:{bg};border:1px solid {border};color:{fg};font-size:{size}px;"
                                         f"white-space:nowrap;box-shadow:2px 3px 7px rgba(40,30,20,.18);{extra}'>{text}</div>", pad=4)


def gpt_icon(name, s=46):
    """经典 ChatGPT 白底圆角徽章：深墨六瓣花结（六段 U 形环绕成六边形）+ 柔和纸面阴影，HTML/SVG 2x。"""
    pet = "".join(f"<path d='M -2.6 -2.6 L -2.6 -10 A 5 5 0 0 1 7.4 -10 L 7.4 -4.6' transform='rotate({k * 60})'/>" for k in range(6))
    return hasset(name, s + 12, s + 12,
                  f"<div style='position:absolute;left:6px;top:6px;width:{s}px;height:{s}px;border-radius:{s * 0.26:.0f}px;background:#fff;"
                  "border:1px solid #e6e1d8;box-shadow:2px 4px 8px rgba(40,30,20,.22)'>"
                  f"<svg viewBox='-18 -18 36 36' style='position:absolute;left:{s * 0.16:.1f}px;top:{s * 0.16:.1f}px;width:{s * 0.68:.1f}px;height:{s * 0.68:.1f}px'>"
                  f"<g fill='none' stroke='#141414' stroke-width='2.5' stroke-linejoin='round' stroke-linecap='round'>{pet}</g></svg></div>", pad=6)


def hline(name, text, color="#d6dbe7", size=15.0):
    """终端 / 代码里的一行（等宽原生字体，透明底，wipe 出来像逐字打出）。"""
    w = fw("mono", size, _plain(text)) * 1.03 + 14
    return hasset(name, w, size * 1.6, f"<div class='mono' style='position:absolute;left:4px;top:{size * 0.3:.1f}px;font-size:{size}px;color:{color};white-space:pre'>{text}</div>")


TM_CSS = """
.tw{position:absolute;border-radius:11px;overflow:hidden;background:#0f1320;box-shadow:inset 0 0 0 1px rgba(255,255,255,.07)}
.tb{position:absolute;left:0;top:0;right:0;height:32px;background:#232838;border-bottom:1px solid rgba(255,255,255,.06)}
.tt{position:absolute;left:0;right:0;top:8px;text-align:center;color:#a3abbf;font:500 12.5px -apple-system,sans-serif;white-space:nowrap}
.tdot{position:absolute;top:11px;width:11px;height:11px;border-radius:50%}
"""
_tdots = "".join(f"<div class='tdot' style='left:{13 + i * 18}px;background:{c}'></div>" for i, c in enumerate(["#ff5f57", "#febc2e", "#28c840"]))


def hterm(name, w, h, title, kraft=True, tapes=(("sage", -30, -38, 118, -14), ("kraft", None, "B", 112, -9))):
    """暗色 macOS 终端窗（Illustration 角标在标题栏右侧），垫牛皮纸、跨边官方胶带、右下接触影。正文逐行由 hline 叠加。"""
    P = 46   # 胶带上移到三色圆点之外（Leo 3A），透明边加大到正好不裁胶带
    tp = tuple((k, (w - 86 if x is None else x), (h - 16 if y == "B" else y), tw_, r) for k, x, y, tw_, r in tapes)
    under = (f"<div class='sh' style='left:{P - 16}px;top:{P + 12}px;width:{w + 26}px;height:{h + 4}px;transform:rotate(-1.4deg)'>"
             f"<div class='kr torn'></div></div>") if kraft else ""
    body = (f"{under}<div class='sh' style='left:{P}px;top:{P}px;width:{w}px;height:{h}px'><div class='tw' style='left:0;top:0;width:{w}px;height:{h}px'>"
            f"<div class='tb'>{_tdots}<div class='tt'>{title}</div>"
            f"<div class='illchip' style='right:10px;top:8px;background:#353b4f;color:#c8cfdf'>ILLUSTRATION</div></div></div></div>"
            + tapes_html(P, tp))
    return hasset(name, w + 2 * P, h + 2 * P, body, P_CSS + TM_CSS, pad=P, tw=w, th=h)


class Term:
    """一台终端：put 好的窗口 + 逐行擦出的输出（每行一拍 A_state）。"""

    def __init__(self, st, name, x, y, w, h, title, t=None, how="slide", para=None, target=None, size=15.0, lh=25.0, out=None, tapes=None):
        self.st, self.name, self.x, self.y, self.size, self.lh, self.out = st, name, x, y, size, lh, out
        self.a = hterm(name, w, h, title, **({"tapes": tapes} if tapes else {}))
        self.el = put(st, self.a, x, y, t=t, how=how if t is not None else None, d=0.5, out=out)
        self.n = 0
        if t is not None and para:
            beat(t, "D_swap", para, target or f"{name} terminal", "bare paper", f"a dark macOS terminal ({title}, Illustration) is taped down", zact="present", sfx="card_place")

    def line(self, t, text, para, after_state, color="#d6dbe7", beat_=True, indent=0, d=None):
        a = hline(f"{self.name}_l{self.n}", text, color, self.size)
        el = put(self.st, a, self.x + 16 + indent, self.y + 42 + self.n * self.lh, t=t, how="wipe", d=d or min(0.9, 0.25 + 0.012 * len(_plain(text))), out=self.out)
        el["_box"] = (self.x + 20 + indent, self.y + 42 + self.n * self.lh, self.x + 20 + indent + fw("mono", self.size, _plain(text)) * 1.03,
                      self.y + 42 + self.n * self.lh + self.size * 1.6)
        self.n += 1
        if beat_:
            beat(t, "A_state", para, f"{self.name} terminal", f"{self.n - 1} lines", after_state, zact="point")
        return el


def sign(n, name, color):
    """站牌：第 0 帧淡轮廓在纸上；到站时点亮（A_state）。返回 (dim_el, lit_asset)。"""
    w = fw("marker", 34, name) + 150
    body = lambda lit: (f"<div style='position:absolute;left:8px;top:8px;width:{w - 16:.0f}px;height:64px;border-radius:12px;"
                        f"background:{'#26231F' if lit else 'transparent'};border:3px solid {'#26231F' if lit else '#cfc5b3'};"
                        f"box-shadow:{'4px 6px 10px rgba(40,30,20,.3)' if lit else 'none'}'>"
                        f"<div style='position:absolute;left:12px;top:9px;width:42px;height:42px;border-radius:50%;background:{color if lit else 'transparent'};"
                        f"border:5px solid {color if lit else '#cfc5b3'}'></div>"
                        f"<div class='kalam' style='position:absolute;left:24px;top:13px;font-size:24px;color:{'#fff' if lit else '#cfc5b3'}'>{n}</div>"
                        f"<div class='marker' style='position:absolute;left:70px;top:9px;font-size:34px;line-height:1.2;color:{'#f5efe2' if lit else '#cfc5b3'}'>{name}</div></div>")
    dim = hasset(f"sign_{name.lower()}_dim", w, 80, body(False), pad=8)
    lit = hasset(f"sign_{name.lower()}_lit", w, 80, body(True), pad=8)
    return dim, lit


def mtape(st, src, x, y, w, rot, t=None, out=None):
    """官方纸胶带贴图（paper/tape/*），跨边压住纸片。"""
    el = dict(type="image", id=nid("tape"), src=src, x=round(x, 1), y=round(y, 1), width=w, rotate=rot, opacity=0.95)
    if t is not None:
        el["show"] = [{"from": round(float(t), 3)}]
        ks = [(float(t), 0.0), (float(t) + 0.12, 0.95)]
        if out is not None:
            ks += [(float(out), 0.95), (float(out) + 0.45, 0.0)]
        el["opacity"] = keys(*ks)
    STATIONS[st]["elements"].append(el)
    return el


CLIPS = {c["clip_id"]: c for c in load(MANIFEST)["clips"]}


def clip_html(name, cid, width):
    c = CLIPS[cid]
    f = width / c["width"]
    h = c["height"] * f
    pad = 16
    a = hasset(name, width + 2 * pad, h + 2 * pad,
               f"<img src='file://{c['png_path']}' style='position:absolute;left:{pad}px;top:{pad}px;width:{width}px;height:{h:.1f}px;border-radius:7px;"
               "box-shadow:4px 7px 12px rgba(40,30,20,.28),0 0 0 1px rgba(0,0,0,.08)'>", pad=pad)
    a["boxes"] = [dict(x=b["x"] * f, y=b["y"] * f, w=b["w"] * f, h=b["h"] * f) for b in c["highlight_boxes"] if b["h"] > 0]
    a["ch"] = h
    return a


# 上带剪报（小炸站位在下方车道）放大 1.22 倍填实右侧空白；下带与高代码剪报受小炸车道（ZC 1170）限制维持原宽
CLIP_K = dict(CL01=1.22, CL02=1.22, CL03=1.22, CL06=1.22)


def tclip(st, cid, x, y, width, t, para, target, ring_t, ring_label, out=None, ring_pad=(7.0, 3.0)):
    """真剪报（B5 浏览器框整张）贴上：官方奶油胶带压顶边，只圈正在念的那句。宽度统一放大 CLIP_K 倍填实画面。"""
    width = round(width * CLIP_K.get(cid, 1.0))
    a = clip_html(f"clip_{cid.lower()}_{st.lower()}", cid, width)
    el = put(st, a, x, y, t=t, how="slide", d=0.5, out=out)
    mtape(st, "@paper/tape/cream-long.png", x + width * 0.5 - 55, y - 22, 110, -3, t=plus(t, 0.35), out=out)
    beat(t, "D_swap", para, target, "no clipping in this spot", f"real browser-framed clipping ({cid}) is taped down", zact="present", sfx="card_place")
    lines = {}
    for b in a["boxes"]:
        lines.setdefault(round(b["y"] / 6), []).append(b)
    paths = []
    for k, (_, bs) in enumerate(sorted(lines.items())):
        x_lo = min(b["x"] for b in bs); x_hi = max(b["x"] + b["w"] for b in bs)
        y_lo = min(b["y"] for b in bs); y_hi = max(b["y"] + b["h"] for b in bs)
        paths.append(pill(x + (x_lo + x_hi) / 2, y + (y_lo + y_hi) / 2 + 1, (x_hi - x_lo) / 2 + ring_pad[0], (y_hi - y_lo) / 2 + ring_pad[1], seed=len(cid) + k))
    pen(st, " ".join(paths), ring_t, 0.8, color="#D0352B", sw=3.6, out=out)
    beat(ring_t, "A_state", para, f"the spoken line in clipping {cid}", "plain", ring_label, zact="point", sfx="pencil")
    return el, a


# ---------------------------------------------------------------- 4. 静音可读（每段一句）与换站时刻
for _ps, _s in [
    ((1,), "A dark Codex terminal (Illustration) keeps printing 'still running' turns; a hand-drawn rail links it to one SHARED POOL card for Plus / Pro / Business, Codex and ChatGPT pipes both drain the same allowance meter, a night-run moon stamp lands and the meter falls into red."),
    ((2,), "Next to it, an OpenAI evaluation card: up to 24h per problem, the bar grows from 67.3% at max effort to 78.5% in persistent mode and is ringed UP FROM 67.3%; EXTRA TIME: REAL is ticked while the shared card's meter drops again and the rail runs on."),
    ((3,), "A 5-stop subway map (Security, Meter, Gate, Transfer, Freight) lights stop by stop while an Illustration terminal prints each stop; a Settings card flips persistent mode on, and a note says the stops are checkpoints, not an automatic budget stop."),
    ((4, 5), "A family's prepaid transit card is tapped for commute, weekend and ride home; a driverless night train loops until morning, the card hits EMPTY and the ride to the meeting is blocked at the turnstile; a wish list asks for a meter, a brake and a card of its own."),
    ((6, 7), "The family card becomes the real shared allowance (help center): Plus, Pro and Business share it across ChatGPT and Codex, counted in tokens; heavy features drain it; turnstile cards show the 5-hour and weekly windows, and Instant text chats are ticked as not counting."),
    ((8,), "The night train card: persistent mode gets more time than max effort and learns attempt by attempt in a loop."),
    ((9, 10), "A catch: working through obstacles also means more likely to continue past warnings; the full-risk sum (pushes through, runs for hours, paid from your card) is ringed: engineer this trip."),
    ((11, 12, 13), "A real GitHub case: think, build, verify lights up as three legs; the real quote is circled and the build leg is shown eating the verify leg; the SDK README prompts (diagnose, then implement) are typed into the terminal."),
    ((14, 15), "Stop 1 Security lights: the real README line about requiring a Git repository is circled, the terminal sets workingDirectory and leaves skipGitRepoCheck off, and a clean git baseline is ticked."),
    ((16, 17), "Permissions are narrowed: config becomes repeated --config flags, default_permissions = audit, then a raw TOML override sets :root to read and the .env path to deny, and wins; 'polite request in the prompt' is struck out."),
    ((18, 19, 20), "The Illustration terminal starts in the project folder and a read of .env comes back denied; Security gets a hand-drawn tick and a fence is drawn around the yard; a small subscribe sticky is tapped."),
    ((21, 22), "Stop 2 Meter lights: the real README line about JSONL events is circled; run() that buffers is struck and runStreamed() with live events is ticked."),
    ((23, 24, 25), "The real code clipping is ringed at item.completed, turn.completed and event.usage; the terminal prints a usage line per turn while a fare meter climbs; a Settings > Usage card (Illustration) is checked, and 'percent left = fixed messages' is struck out."),
    ((26, 27, 28), "Stop 3 Gate lights: the real README line about JSON output to a schema is circled; a schema card shows status ok or action_required; ok rolls the train through the gate, action_required sends it to a red siding, and 'valid status = proof' is struck."),
    ((29, 30, 31), "Stop 4 Transfer lights: think, build, verify is split at a platform; the real README recovery line is circled; the thread ID is saved and resumeThread() brings the thread back to run 'implement the fix'."),
    ((32, 33, 34), "At the platform the plan and the usage log are ticked before the expensive build leg; 'reserves allowance for verify' is struck; the build train pulls out with the same thread ID while the diagnose train waits."),
    ((35, 36), "Stop 5 Freight lights: inherited environment is struck and the env option is ticked; CODEX_API_KEY becomes a separate freight card with a question mark over who pays."),
    ((37, 38), "An API price card shows $8 in, $0.40 cached, $40 out per million tokens and $40 is ringed; a real GitHub quote about separate budgets is circled and labelled a suggestion, not an endorsement."),
    ((39, 40), "The freight train gets its own track and an API key badge (not a billing guarantee); five verbs are ticked: fence, meter, gate, split, know who pays."),
    ((41, 42, 43, 44, 45), "Reality check: four skip cards are crossed in turn (no automatic check, small clear task, vague request, surprise API bill)."),
    ((46, 47, 48), "The other side: 3x Astra usage is ringed as Astra-only, Instant keeps working after the limit; the real quote welcoming a shared allowance is circled; a fork splits short occasional use from long agent sessions."),
    ((49, 50, 51), "Do this today: a three-line checklist is ticked (Settings > Usage, runStreamed with event.usage, then gate and transfer); two questions before pressing Enter; the full subway line lights up and ends on 'decide where it stops'."),
]:
    for _p in _ps:
        SECTION[_p] = _s
assert sorted(SECTION) == list(range(1, 52))

_VIS = [("CARD", 4), ("NIGHT", 8), ("CASE", 11), ("SEC", 14), ("METER", 21), ("GATE", 26), ("TRANSFER", 29), ("FREIGHT", 35),
        ("SKIP", 41), ("SIDE", 46), ("DO", 49)]
SPEED = 392.0
OPEN_CAM2 = (2210.0, 440.0, 1.10)
MAP_T0 = 40.45   # 末帧前不蹭 UP FROM（Leo 3A：起步延后 0.5 s）


def cam_of(st):
    x, y = ORG[st]
    return x + CX, y + CY


walks = []
_d = math.hypot(cam_of("MAP")[0] - OPEN_CAM2[0], cam_of("MAP")[1] - OPEN_CAM2[1])
walks.append((MAP_T0, round(MAP_T0 + _d / SPEED, 3), "OPEN", "MAP"))
_prev = "MAP"
for _s, _n in _VIS:
    _t0 = round(pend(_n - 1) + 0.08, 3)
    _d = math.hypot(cam_of(_s)[0] - cam_of(_prev)[0], cam_of(_s)[1] - cam_of(_prev)[1])
    walks.append((_t0, round(_t0 + max(2.2, _d / SPEED), 3), _prev, _s))
    _prev = _s
ARRIVE = {"OPEN": 0.0}
for _t0, _t1, _a, _b in walks:
    ARRIVE[_b] = _t1


def after(at, st, gap=0.2):
    """站内拍点不早于小炸到站。"""
    arr = ARRIVE[st]
    if float(at) >= arr + gap:
        return at
    a = At(round(arr + gap, 3))
    a.label = at.label + "@arrive"
    return a


# ================================================================ 5. 站 OPEN：终端 → 共享交通卡 → OpenAI 数据卡（P01–P02，小样 0–41 秒）
OP = "OPEN"
# ---- 词锚
t_codex, t_hours, t_and, t_plus_, t_pro, t_biz = W(1, "codex"), W(1, "hours"), W(1, "and"), W(1, "plus"), W(1, "pro"), W(1, "business")
t_codex2, t_chatgpt, t_shared, t_limits = W(1, "codex", 2), W(1, "chatgpt"), W(1, "shared"), W(1, "limits")
t_put, t_overnight, t_drain, t_tomorrow = W(1, "put"), W(1, "overnight"), W(1, "drain"), W(1, "tomorrows")
t_heres, t_in, t_gpt, t_persist = W(2, "heres"), W(2, "in"), W(2, "gpt-6.3"), W(2, "persistent")
t_24, t_on, t_math, t_785 = W(2, "twenty-four"), W(2, "on"), W(2, "math"), W(2, "78.5%")
t_up, t_673, t_max, t_that = W(2, "up", 2), W(2, "67.3%"), W(2, "max"), W(2, "that")
t_extra, t_real, t_along, t_eat, t_allow2 = W(2, "extra"), W(2, "real"), W(2, "long"), W(2, "eat"), W(2, "allowance")

# ---- Panel 01：暗色终端（第 0 帧唯一强主角）
TX, TY, TW, TH = 200, 160, 860, 380
term1 = Term(OP, "op_term", TX, TY, TW, TH, "codex &middot; GPT-6.3 Astra &middot; Persistent Mode &middot; running", size=20.4, lh=36)
G1, DIM, WHITE, AMBER, RED_T = "#4ade80", "#8b93a7", "#e6e9f2", "#fbbf24", "#f87171"
term1.line(T(0.12, "P01:codex+0.08"), "<span style='color:#4ade80'>$</span> codex", 1, "the terminal prints the codex prompt", WHITE)
term1.line(W(1, "persistent", off=-0.1), "  persistent mode &middot; on", 1, "persistent mode: on is printed", DIM)
term1.line(W(1, "request", off=-0.2), "<span style='color:#7dd3fc'>&gt;</span> diagnose the test failure and propose a fix", 1, "the task line is typed in", WHITE)
term1.line(plus(t_hours, -0.2), "  turn 1 &middot; reading the failing test &hellip;", 1, "turn 1 starts", DIM)
term1.line(W(1, "day", off=-0.2), "  turn 2 &middot; running the test suite &hellip;", 1, "turn 2 starts", DIM)
term1.line(plus(t_codex2, -0.1), f"  turn 3 &middot; <span style='color:{AMBER}'>still running</span> &middot; 01:52:10", 1, "turn 3 still running at 01:52", DIM)
term1.line(plus(t_put, 0.0), f"  turn 4 &middot; <span style='color:{AMBER}'>still running</span> &middot; 04:37:55", 1, "turn 4 still running at 04:37", DIM)
term1.line(plus(t_overnight, 0.0), f"  turn 5 &middot; <span style='color:{AMBER}'>still running</span> &middot; 07:12:41", 1, "turn 5 still running at 07:12", DIM)
term1.line(plus(t_tomorrow, -0.3), f"  turn 6 &middot; <span style='color:{AMBER}'>still running</span> &middot; 09:58:03", 1, "turn 6 still running at 09:58", DIM)

# ---- 共享储值交通卡（杂志风，第 0 帧在纸上）
SCX, SCY, SCW, SCH = 1385, 330, 330, 290
SC_BOT = SCY + SCH
MX, MY, MW, MH = 18, 176, 294, 34
_segs = lambda col, edge: "".join(
    f"<div style='position:absolute;left:{i * (MW / 10):.1f}px;top:0;width:{MW / 10 - 4:.1f}px;height:{MH}px;border-radius:4px;background:{col};"
    f"box-shadow:inset 0 -3px 0 rgba(0,0,0,.12),inset 0 2px 0 rgba(255,255,255,.22);border:1px solid {edge}'></div>" for i in range(10))
SC_CSS = f"""
.band{{position:absolute;left:0;top:0;right:0;height:9px;background:linear-gradient(90deg,{TEAL},{MUSTARD});border-radius:3px 3px 0 0}}
.plans{{position:absolute;left:18px;top:24px;font:800 12.5px -apple-system,sans-serif;letter-spacing:.16em;color:#5b5346;white-space:nowrap}}
.who{{position:absolute;left:18px;top:46px;font:650 18px -apple-system,sans-serif;color:#1f1d1a;white-space:nowrap}}
.pool{{position:absolute;left:16px;top:72px;font-size:40px;line-height:1.2;color:#1d1b19;white-space:nowrap}}
.alw{{position:absolute;left:18px;top:152px;font:700 11px -apple-system,sans-serif;letter-spacing:.16em;color:#8a8073}}
.mtr{{position:absolute;left:{MX}px;top:{MY}px;width:{MW}px;height:{MH}px}}
.foot{{position:absolute;left:18px;top:226px;font:500 12.5px -apple-system,sans-serif;color:#77716a;white-space:nowrap}}
"""
POOL_TXT = "SHARED POOL"
CARD_A = hpaper("op_card", SCW, SCH,
                "<div class='band'></div><div class='plans'>PLUS / PRO / BUSINESS</div><div class='who'>ChatGPT + Codex</div>"
                f"<div class='pool marker'>{POOL_TXT}</div><div class='alw'>ALLOWANCE</div><div class='mtr'>{_segs('#3f8f63', '#2F7D4F')}</div>"
                "<div class='foot'>one card &middot; every trip</div>",
                torn=False, css=SC_CSS, ill=True, tapes=(("cream", 110, -18, 112, -4),), radius=10)
card_el = put(OP, CARD_A, SCX, SCY)
_m_red = hasset("op_meter_red", MW, MH, f"<div class='mtr' style='position:absolute;left:0;top:0;width:{MW}px;height:{MH}px'>{_segs('#C93A2E', '#9e2a20')}</div>")
_m_spent = hasset("op_meter_spent", MW, MH, f"<div style='position:absolute;left:0;top:0;width:{MW}px;height:{MH}px'>{_segs('#ebe3d3', '#d6cbb7')}</div>")
red_el = put(OP, _m_red, SCX + MX, SCY + MY, t=None)
red_el["show"] = [{"from": 13.0}]
spent_el = put(OP, _m_spent, SCX + MX, SCY + MY, rot=180)
spent_el["show"] = [{"from": 5.0}]
DRAIN = [(0.0, 0.0), (6.6, 0.0), (7.6, 0.22), (float(t_chatgpt) + 0.1, 0.22), (float(t_chatgpt) + 0.8, 0.40),
         (float(t_put) + 0.1, 0.40), (float(t_put) + 0.9, 0.76), (float(t_drain), 0.76), (float(t_drain) + 0.8, 0.90),
         (float(t_eat) - 0.1, 0.90), (float(t_eat) + 0.7, 0.97)]
spent_el["wipe"] = keys(*DRAIN)
red_el["wipe"] = keys((0.0, 0.0), (float(t_put) + 0.6, 0.0), (float(t_put) + 1.0, 0.24))

# ---- 铁轨 A（第 0 帧）：终端右下 → 脚下轨道 → 共享卡底边
RAIL_Y = 680
rail(OP, [(1046, 536), (1090, 620), (1150, RAIL_Y), (1300, RAIL_Y + 2), (1360, 655), (1400, 622)], seed=11)

# ---- 5.84 s 两根彩色管线（Codex 青 + ChatGPT 芥黄）接上同一张卡，余额肉眼可见往下扣
# 管线标识：手写 Kalam「Codex」（与上方「ChatGPT」对称），不用蓝底 >_ 贴纸（Leo 3A）
kal(OP, "op_codex_lbl", "Codex", plus(t_and, 0.0), 1130, 316, size=34, color=TEAL, how="pop", d=0.35, rot=-2)
pen(OP, hand_d([(1066, 392), (1160, 404), (1270, 440), (1386, 470)], seed=21, amp=1.0, step=18), plus(t_and, 0.1), 0.7, color=TEAL, sw=9)
beat(plus(t_and, 0.1), "B_spatial", 1, "terminal and SHARED POOL card", "only the rail links them", "a thick teal Codex pipe is drawn from the terminal into the shared card", zact="point", sfx="card_slide", prio=2)
GPT_L = kal(OP, "op_chatgpt", "ChatGPT", plus(t_and, 0.25), 1440, 150, size=34, color="#7a5a12", how="pop", d=0.35)
put(OP, gpt_icon("op_gpt_icon", 46), 1384, 150, t=plus(t_and, 0.2), how="pop", d=0.35)
pen(OP, hand_d([(1500, 214), (1520, 262), (1560, 330)], seed=22, amp=1.0, step=14), plus(t_and, 0.4), 0.55, color=MUSTARD, sw=9)
beat(plus(t_and, 0.4), "B_spatial", 1, "SHARED POOL card", "one pipe in", "a mustard ChatGPT pipe drops into the same card from above", zact="point")
beat(T(6.6, "P01:and+0.76"), "A_state", 1, "ALLOWANCE meter on the shared card", "10 of 10 segments full", "two segments go pale as both pipes draw from it", zact="point")
_pl_w = fw("ui", 12.5, "PLUS / PRO / BUSINESS") * 1.0 + 0.16 * 12.5 * 21
plans_pen = pen(OP, pill(SCX + 18 + _pl_w / 2 + 6, SCY + 32, _pl_w / 2 + 24, 14, seed=31), plus(t_plus_, -0.05), 0.9, color=REDPEN, sw=3.6)
beat(plus(t_plus_, -0.05), "A_state", 1, "PLUS / PRO / BUSINESS line on the card", "plain", "a red pen ring runs round the three plan names as they are read", zact="point", sfx="pencil")
beat(plus(t_chatgpt, 0.1), "A_state", 1, "ALLOWANCE meter", "8 segments left", "ChatGPT use takes two more segments; 6 left", zact="point")
POOL_HL = hasset("op_pool_hl", fw("marker", 40, POOL_TXT) * 1.04 + 26, 56,
                 f"<div style='position:absolute;left:2px;top:12px;width:{fw('marker', 40, POOL_TXT) * 1.04 + 20:.0f}px;height:34px;background:{hk.HIGHLIGHT};opacity:.92;"
                 "border-radius:14px 6px 18px 5px / 9px 14px 6px 12px;transform:rotate(-1.2deg) skewX(-6deg)'></div>"
                 f"<div class='marker' style='position:absolute;left:0;top:0;font-size:40px;line-height:1.2;color:#1d1b19;white-space:nowrap'>{POOL_TXT}</div>")
pool_el = put(OP, POOL_HL, SCX + 16, SCY + 72, t=plus(t_shared, -0.1), how="wipe", d=0.55)
beat(plus(t_shared, -0.1), "A_state", 1, "SHARED POOL title", "plain marker title", "a yellow highlighter swipe runs under SHARED POOL", zact="point", sfx="pencil")
MOON = hasset("op_moon", 190, 112,
              "<div style='position:absolute;left:8px;top:8px;width:174px;height:96px;border:4px solid #1F2A44;border-radius:14px;transform:rotate(-7deg);"
              "background:rgba(255,253,248,.55);opacity:.92'>"
              "<div style='position:absolute;left:14px;top:18px;width:54px;height:54px;border-radius:50%;box-shadow:inset -14px 9px 0 0 #1F2A44'></div>"
              "<div class='anton' style='position:absolute;left:76px;top:12px;font-size:25px;line-height:1.05;color:#1F2A44;letter-spacing:.06em'>NIGHT<br>RUN</div></div>", pad=8)
moon_el = put(OP, MOON, SCX + 176, SCY - 104, t=plus(t_put, 0.0), how="stamp", d=0.35)
beat(plus(t_put, 0.0), "A_state", 1, "SHARED POOL card corner", "unstamped", "a navy NIGHT RUN moon stamp slams onto the card corner", zact="point", sfx="stamp_hit", prio=3)
beat(plus(t_put, 0.6), "A_state", 1, "ALLOWANCE meter", "6 segments left, all green", "the meter drops to the last segments and they turn red", zact="surprise")
mring_pen = pen(OP, pill(SCX + MX + MW * 0.12, SCY + MY + MH / 2, MW * 0.12 + 14, MH / 2 + 10, seed=41), plus(t_drain, 0.1), 0.6, color=REDPEN, sw=4.5)
beat(plus(t_drain, 0.1), "A_state", 1, "red tail of the meter", "red segments", "ringed in red pen as the run drains it", zact="surprise", sfx="pencil")
TOM = kal(OP, "op_tomorrow", "saved for tomorrow's thinking &mdash; gone?", W(1, "allowance"), 600, 596, size=25, color=VERM, rot=-1.5)
beat(W(1, "allowance"), "D_swap", 1, "below the terminal", "bare paper", "red Kalam note: saved for tomorrow's thinking - gone?", zact="surprise")

# ---- Panel 02：OpenAI 数据卡（第 0 帧已在桌上，镜头沿铁轨右移入画）
rail(OP, [(1712, 600), (1760, 650), (1830, RAIL_Y), (2300, RAIL_Y - 2), (2700, RAIL_Y + 1), (3010, RAIL_Y)], t=T(17.45, "P01:tomorrows-0.67"), dur=1.6, seed=12)
beat(T(17.45, "P01:tomorrows-0.67"), "B_spatial", 1, "rail from the shared card", "rail ends at the card", "the rail is drawn on to the right along the desk", zact="walk")
DCX, DCY, DCW, DCH = 2230, 150, 740, 500
BAR_X, BAR_Y, BAR_W, BAR_H = 36, 350, 530, 34
DC_CSS = f"""
.cap2{{position:absolute;left:36px;top:30px;font:800 12.5px -apple-system,sans-serif;letter-spacing:.16em;color:#8a8073;white-space:nowrap}}
.ttl2{{position:absolute;left:36px;top:52px;font:700 30px -apple-system,sans-serif;color:#1f1d1a;white-space:nowrap}}
.sub2{{position:absolute;left:36px;top:94px;font:400 16.5px -apple-system,sans-serif;color:#6b665e;white-space:nowrap}}
.up{{position:absolute;left:36px;top:160px;font:500 22px -apple-system,sans-serif;color:#3a3631;white-space:nowrap}}
.pp2{{position:absolute;left:290px;top:160px;font:500 22px -apple-system,sans-serif;color:#3a3631;white-space:nowrap}}
.trk{{position:absolute;left:{BAR_X}px;top:{BAR_Y}px;width:{BAR_W}px;height:{BAR_H}px;border-radius:6px;background:#ece6da;box-shadow:inset 0 1px 2px rgba(0,0,0,.08)}}
.tk{{position:absolute;top:{BAR_Y + BAR_H + 6}px;font:500 11.5px -apple-system,sans-serif;color:#a59c8e}}
.rl{{position:absolute;left:36px;right:36px;top:128px;height:2px;background:#26231F}}
"""
_ticks = "".join(f"<div class='tk' style='left:{BAR_X + BAR_W * k / 100 - (4 if k == 0 else 12):.0f}px'>{k}%</div>" for k in (0, 25, 50, 75, 100))
DATA_A = hpaper("op_data", DCW, DCH,
                "<div class='cap2'>OPENAI &middot; OWN EVALUATION</div><div class='ttl2'>Difficult math research problems</div>"
                "<div class='sub2'>GPT-6.3 Astra &middot; score on the problem set</div><div class='rl'></div>"
                "<div class='up'>Up to</div><div class='pp2'>per problem</div>"
                f"<div class='trk'></div>{_ticks}",
                css=DC_CSS, tapes=(("sage", -36, -34, 130, -13), ("kraft", DCW - 96, -12, 124, 10)))
data_el = put(OP, DATA_A, DCX, DCY)
put(OP, hsrc("op_src1", "openai.com &middot; GPT-6.3 Astra", "S01"), DCX + 410, DCY + 86)
pen(OP, strike(DCX + 36, DCX + 36 + fw("ui", 12.5, "OPENAI · OWN EVALUATION") + 0.16 * 12.5 * 23, DCY + 50, seed=51), after(t_in, OP, 0.0), 0.5, color=REDPEN, sw=4)
beat(t_in, "A_state", 2, "OPENAI · OWN EVALUATION header", "plain", "underlined in red as 'OpenAI's own evaluation' is said", zact="point", sfx="pencil")
FILL = hasset("op_fill", BAR_W * 0.785, BAR_H, f"<div style='position:absolute;left:0;top:0;width:{BAR_W * 0.785:.0f}px;height:{BAR_H}px;border-radius:6px;"
              f"background:linear-gradient(180deg,#2c3b5e,{NAVY});box-shadow:inset 0 -3px 0 rgba(0,0,0,.18)'></div>")
fill_el = put(OP, FILL, DCX + BAR_X, DCY + BAR_Y)
fill_el["show"] = [{"from": float(t_gpt) - 0.05}]
_g0, _g1 = float(t_785) - 0.35, float(t_785) + 0.75
fill_el["wipe"] = keys((float(t_gpt), 0.0), (float(t_gpt) + 0.8, 0.857), (_g0, 0.857), (_g1, 1.0))
beat(t_gpt, "A_state", 2, "empty score track", "empty track", "a navy bar fills to 67.3%", zact="point")
L673 = ht("op_673", "67.3%", "marker", 34, NAVY)
put(OP, L673, DCX + BAR_X + BAR_W * 0.673 - fw("marker", 34, "67.3%") - 30, DCY + BAR_Y + BAR_H + 24, t=plus(t_gpt, 0.75), how="wipe", d=0.4)
LME = ht("op_me", "max effort", "kalam", 22, "#4A453F")
put(OP, LME, DCX + BAR_X + BAR_W * 0.673 - fw("kalam", 22, "max effort") - 24, DCY + BAR_Y + BAR_H + 70, t=plus(t_gpt, 0.8), how="wipe", d=0.4)
pen(OP, hand_d([(DCX + BAR_X + BAR_W * 0.673, DCY + BAR_Y - 6), (DCX + BAR_X + BAR_W * 0.673, DCY + BAR_Y + BAR_H + 22)], seed=52, amp=0.6, step=8),
    plus(t_gpt, 0.5), 0.3, color=WARM, sw=3.5)
PMC = hchip("op_pm_chip", "persistent mode", fg="#1d4d3a", bg="#e3f5ea", border="#b9e2c8", size=15, cls="ui", extra="font-weight:600")
put(OP, PMC, DCX + 430, DCY + 160, t=plus(t_persist, -0.1), how="pop", d=0.35)
beat(plus(t_persist, -0.1), "D_swap", 2, "score card", "no mode tag", "a green 'persistent mode' tag is clipped onto the card", zact="point")
SW24 = swipe("op_24_sw", fw("marker", 70, "24h") * 1.05 + 30, 70, rot=-2)
put(OP, SW24, DCX + 108, DCY + 150, t=plus(t_24, -0.05), how="wipe", d=0.35)
H24 = ht("op_24h", "24h", "marker", 70, "#1d1b19")
put(OP, H24, DCX + 112, DCY + 128, t=plus(t_24, -0.3), how="stamp", d=0.35)
beat(plus(t_24, -0.3), "D_swap", 2, "gap between 'Up to' and 'per problem'", "blank gap", "a big 24h impact mark lands with a yellow swipe", zact="point", sfx="stamp_hit", prio=3)
beat(T(_g0, "P02:78.5%-0.35"), "A_state", 2, "navy score bar", "bar at 67.3%", "the bar grows smoothly to 78.5%", zact="point")
L785 = ht("op_785", "78.5%", "marker", 48, "#1d1b19")
_lx, _ly = DCX + BAR_X + BAR_W * 0.785 - fw("marker", 48, "78.5%") - 20, DCY + BAR_Y - 74
SW785 = swipe("op_785_sw", fw("marker", 48, "78.5%") * 1.05 + 24, 50, rot=-1.5)
put(OP, SW785, _lx + 6, _ly + 12, t=plus(t_785, 0.45), how="wipe", d=0.35)
e785 = put(OP, L785, _lx, _ly, t=plus(t_785, 0.3), how="wipe", d=0.4)
beat(plus(t_785, 0.3), "D_swap", 2, "above the end of the grown bar", "blank", "78.5% is written in marker with a yellow swipe", zact="point", sfx="pencil")
ring(OP, e785, plus(t_up, 0.0), 2, "78.5%", "a red pen ring is drawn round 78.5%", pad=(14, 2), sw=4.5)
put(OP, ht("op_upfrom", "UP FROM 67.3%", "kalam", 28, VERM), DCX + 40, DCY + 236, t=plus(t_up, 0.35), how="wipe", d=0.6, rot=-2)
beat(plus(t_up, 0.35), "A_state", 2, "ringed 78.5%", "ring only", "red Kalam note beside it: UP FROM 67.3%", zact="point")
pen(OP, arrow_pts([(DCX + 262, DCY + 258), (DCX + 300, DCY + 274), (_lx - 14, DCY + BAR_Y - 44)], head=11, seed=53), plus(t_up, 0.9), 0.35, color=VERM, sw=3.5)
ring(OP, dict(_box=(DCX + BAR_X + BAR_W * 0.673 - fw("marker", 34, "67.3%") - 24, DCY + BAR_Y + BAR_H + 30,
                DCX + BAR_X + BAR_W * 0.673 - 18, DCY + BAR_Y + BAR_H + 70)), plus(t_673, -0.2), 2, "67.3% label", "a thinner ring marks 67.3% at max effort as the old score",
     color=NAVY, pad=(10, 4), sw=3.2)
EXT = hsticky("op_extra", "<div style='position:absolute;left:18px;top:26px;font-size:30px;line-height:1.1;color:#26231F'>EXTRA TIME:</div>"
              "<div class='marker' style='position:absolute;left:20px;top:72px;font-size:58px;line-height:1.1;color:#1d1b19'>REAL</div>", kind="yellow", w=230)
EXY = DCY + DCH - 150
EXX = DCX + DCW - 160
ext_el = put(OP, EXT, EXX, EXY, t=plus(t_extra, -0.25), how="slide", d=0.45, rot=2.5)
beat(plus(t_extra, -0.25), "D_swap", 2, "corner of the data card", "bare corner", "a yellow sticky is taped over the corner: EXTRA TIME: REAL", zact="walk", sfx="card_place", prio=2)
pen(OP, tick(EXX + 184, EXY + 104, 1.6, seed=61), plus(t_real, 0.0), 0.4, color=MOSS, sw=7)
beat(plus(t_real, 0.0), "A_state", 2, "EXTRA TIME: REAL sticky", "unchecked", "a green hand-drawn tick is drawn next to REAL", zact="nod")
beat(plus(t_eat, -0.1), "A_state", 2, "shared card meter (left)", "4 red-zone segments", "it drops again to a single red sliver", zact="oops")
pen(OP, pill(SCX + MX + MW * 0.05, SCY + MY + MH / 2, 34, MH / 2 + 12, seed=62), plus(t_eat, 0.3), 0.5, color=REDPEN, sw=5)
beat(plus(t_eat, 0.3), "A_state", 2, "red sliver on the shared meter", "plain", "ringed again in thick red", zact="oops", sfx="pencil")
rail(OP, [(3010, RAIL_Y), (3060, RAIL_Y - 1), (3100, RAIL_Y)], t=T(40.05, "P02:allowance-0.02"), dur=0.5, seed=13, ties=False)
beat(T(40.05, "P02:allowance-0.02"), "B_spatial", 2, "rail at the right edge of the data card", "rail stops at the card", "the rail is extended right towards the 5-stop line", zact="walk")


# ================================================================ 6. 站 MAP：5 站地铁线路图 + 原生黑框终端（P03，41–68 秒）
MP = "MAP"
STOPS = [("SECURITY", MOSS, 330), ("METER", MUSTARD, 590), ("GATE", NAVY, 1010), ("TRANSFER", TEAL, 1370), ("FREIGHT", BROWN, 1610)]
LINE_Y = 200


def node(name, color, lit):
    lab = (f"<div class='marker' style='position:absolute;left:0;right:0;top:62px;text-align:center;font-size:25px;color:#1d1b19'>{name}</div>" if lit else
           f"<div class='kalam' style='position:absolute;left:0;right:0;top:64px;text-align:center;font-size:23px;color:#c2b8a6'>{name.title()}</div>")
    circ = (f"<div style='position:absolute;left:{80 - 25}px;top:6px;width:50px;height:50px;border-radius:50%;background:{color if lit else '#f5efe2'};"
            f"border:6px solid {'#29241F' if lit else '#cfc5b3'};box-shadow:{'3px 5px 8px rgba(40,30,20,.3)' if lit else 'none'}'></div>")
    return hasset(f"node_{name.lower()}_{'lit' if lit else 'dim'}", 160, 104, circ + lab, pad=0)


rail(MP, [(0, RAIL_Y), (60, RAIL_Y - 1), (120, RAIL_Y + 1), (150, RAIL_Y - 4)], t=T(40.6, "P02:allowance+0.53"), dur=0.4, seed=14, ties=False)
t_m0 = after(W(3, "subway"), MP, 0.15)
headline(MP, "mp_title", "5-STOP SUBWAY", t_m0, 90, 52, size=50, hl="SUBWAY")
beat(t_m0, "D_swap", 3, "top-left of the map station", "bare paper", "title 5-STOP SUBWAY lands with a yellow swipe", zact="point", sfx="page_turn", prio=2)
NODES_DIM = {}
for nm, col, x in STOPS:
    NODES_DIM[nm] = put(MP, node(nm, col, False), x - 80, LINE_Y - 31)
rail(MP, [(120, LINE_Y), (330, LINE_Y + 2), (590, LINE_Y - 1), (800, LINE_Y + 3), (1010, LINE_Y), (1370, LINE_Y + 2), (1640, LINE_Y - 1), (1700, LINE_Y)],
     t=plus(t_m0, 0.4), dur=1.3, seed=15)
beat(plus(t_m0, 0.4), "B_spatial", 3, "five faint stop outlines", "unconnected outlines", "one thick warm-black line is drawn through all five stops", zact="point")
t_term = W(3, "terminal")
mterm = Term(MP, "mp_term", 90, 376, 620, 284, "node route.mjs &middot; overnight run", t=plus(t_term, -0.2), para=3,
             target="lower-left of the map", size=15, lh=25)
mterm.line(plus(t_term, 0.6), "<span style='color:#4ade80'>$</span> node route.mjs", 3, "the route script is started")
mterm.line(W(3, "every"), "<span style='color:#7dd3fc'>&gt;</span> route: 5 stops", 3, "route: 5 stops is printed", "#e6e9f2")
for k, (nm, col, x) in enumerate(STOPS):
    tk = W(3, nm.lower())
    put(MP, node(nm, col, True), x - 80, LINE_Y - 31, t=plus(tk, -0.1), how="pop", d=0.3)
    beat(plus(tk, -0.1), "A_state", 3, f"{nm.title()} stop on the map", "faint outline", f"{nm.title()} lights in its line colour", zact="point")
    mterm.line(plus(tk, -0.05), f"  stop {k + 1}  {nm.title():<9}<span style='color:#4ade80'>ready</span>", 3, f"stop {k + 1} {nm.title()} ready", beat_=False, d=0.35)
SET_CSS = """
.sb{position:absolute;left:0;top:0;bottom:0;width:112px;background:#f0ece4;border-right:1px solid #e2dccf;border-radius:10px 0 0 10px}
.si{position:absolute;left:14px;font:500 13px -apple-system,sans-serif;color:#6b665e}
.sh2{position:absolute;left:132px;top:18px;font:700 17px -apple-system,sans-serif;color:#1f1d1a}
.row{position:absolute;left:132px;right:16px;top:60px;height:58px;border-radius:9px;background:#fff;border:1px solid #e6e0d5}
.rl2{position:absolute;left:14px;top:10px;font:600 14px -apple-system,sans-serif;color:#1f1d1a}
.rs{position:absolute;left:14px;top:31px;font:400 12px -apple-system,sans-serif;color:#8a8073}
.tg{position:absolute;right:14px;top:16px;width:46px;height:26px;border-radius:13px;background:#d9d3c7}
.tg:after{content:'';position:absolute;left:3px;top:3px;width:20px;height:20px;border-radius:50%;background:#fff;box-shadow:0 1px 2px rgba(0,0,0,.25)}
"""
SET_A = hpaper("mp_settings", 390, 150,
               "<div class='sb'><div class='si' style='top:18px'>General</div><div class='si' style='top:44px;color:#1f1d1a;font-weight:700'>Codex</div>"
               "<div class='si' style='top:70px'>Usage</div></div><div class='sh2'>Settings &middot; Codex</div>"
               "<div class='row'><div class='rl2'>Persistent mode</div><div class='rs'>longer work on one request</div><div class='tg'></div></div>",
               torn=False, css=SET_CSS, ill=True, radius=10, tapes=(("sagef", 150, -16, 100, -3),))
t_sw = W(3, "switch")
set_el = put(MP, SET_A, 1290, 420, t=plus(t_sw, -0.2), how="slide", d=0.45)
beat(plus(t_sw, -0.2), "D_swap", 3, "lower-right of the map", "bare paper", "a Settings > Codex card (Illustration) with a Persistent mode toggle, off", zact="point", sfx="card_place")
TG_ON = hasset("mp_toggle_on", 54, 34, "<div style='position:absolute;left:4px;top:4px;width:46px;height:26px;border-radius:13px;background:#34c759'>"
               "<div style='position:absolute;left:23px;top:3px;width:20px;height:20px;border-radius:50%;background:#fff;box-shadow:0 1px 2px rgba(0,0,0,.25)'></div></div>", pad=4)
put(MP, TG_ON, 1290 + 390 - 16 - 46, 420 + 60 + 16, t=W(3, "on"), how="fade", d=0.15)
beat(W(3, "on"), "A_state", 3, "Persistent mode toggle", "off (grey)", "switched on (green) as Zig taps it", zact="push", sfx="pencil")
mterm.line(W(3, "settings", off=-0.1), "<span style='color:#7dd3fc'>&gt;</span> persistent mode: on (Settings)", 3, "persistent mode: on (Settings) is printed", "#e6e9f2")
put(MP, ht("mp_ckpt", "= checkpoints we designed around it", "kalam", 27, VERM), 650, 70, t=W(3, "checkpoints", off=-0.1), how="wipe", d=0.7)
beat(W(3, "checkpoints", off=-0.1), "D_swap", 3, "space right of the title", "blank", "red Kalam note: = checkpoints we designed around it", zact="point")
put(MP, hsrc("mp_src_sdk", "Codex TypeScript SDK &middot; options", "S03"), 1300, 600, t=W(3, "official", off=-0.1), how="pop", d=0.3)
beat(W(3, "official", off=-0.1), "D_swap", 3, "below the Settings card", "bare paper", "a kraft source tag: S03 Codex TypeScript SDK options", zact="point")
NOTB = hsticky("mp_nobudget", "<div style='position:absolute;left:18px;top:30px;font-size:27px;line-height:1.18;color:#26231F'>won't stop a run<br>at a budget<br>"
               "<span style='color:#B6422D'>for you</span></div>", kind="yellow", w=232)
nb_el = put(MP, NOTB, 770, 440, t=W(3, "wont", off=-0.2), how="slide", d=0.45, rot=-2)
beat(W(3, "wont", off=-0.2), "D_swap", 3, "gap between terminal and Settings", "bare paper", "yellow sticky: won't stop a run at a budget for you", zact="point", sfx="card_place")
mterm.line(W(3, "budget"), "<span style='color:#fbbf24'>&gt;</span> budget stop: none &mdash; you look at each stop", 3, "budget stop: none is printed in amber", "#e6e9f2")
_pl = W(3, "places")
pen(MP, ell(STOPS[0][2], LINE_Y + 28, 74, 60, seed=70) + " " + ell(STOPS[0][2], LINE_Y + 28, 80, 66, seed=71), _pl, 0.8, color=REDPEN, sw=5.0)
beat(_pl, "A_state", 3, "stop 1 Security on the lit line", "lit like the others", "a thick red look-here circle lands on Security only: the first place to look", zact="point", sfx="pencil")


# ================================================================ 7. 通用站内组件
ZPLAN: dict[str, dict] = {}
ZL, ZR, ZC = 830, 990, 1170          # 小炸三条站内走位道（站内 x，脚底 y=705；镜头中心 890、缩放 1.15）：屏宽 46% / 56% / 67%


def stop_head(st, n, name, color, t, para, title, hl=None):
    dim, lit = sign(n, name, color)
    de = put(st, dim, 90, 40)
    de["show"] = [{"from": round(ARRIVE[st] - 0.7, 3)}]          # 下排站顶沿在斜向换排时会掠过字幕带：到站前 0.7 s 才显出淡轮廓
    de["opacity"] = keys((ARRIVE[st] - 0.7, 0.0), (ARRIVE[st] - 0.3, 1.0))
    put(st, lit, 90, 40, t=t, how="pop", d=0.35)
    beat(t, "A_state", para, f"stop {n} sign {name}", "faint outline sign", f"the {name} stop sign lights in its line colour", zact="point", sfx="card_place", prio=2)
    return headline(st, f"{st.lower()}_title", title, plus(t, 0.5), 90 + dim["w"] - 4, 46, size=40, hl=hl)


def hcard(name, w, rows, cap=None, ill=False, kraft=False, tapes=(("cream", 40, -18, 104, -5),), bg="#fffdf8", src=None, pad_b=20):
    y = 22
    parts = []
    if cap:
        parts.append(f"<div class='cap' style='left:24px;top:20px'>{cap}</div>")
        y = 50
    boxes = []
    for html_, cls, size, color in rows:
        style = {"ui": "font-family:-apple-system,sans-serif;font-weight:600", "mono": "", "kalam": "", "marker": ""}[cls]
        parts.append(f"<div class='{cls if cls != 'ui' else ''}{' mono' if cls == 'mono' else ''}' style='position:absolute;left:24px;top:{y:.0f}px;font-size:{size}px;"
                     f"line-height:1.25;color:{color};white-space:pre;{style}'>{html_}</div>")
        boxes.append((24, y, 24 + fw(cls, size, _plain(html_)) * (1.11 if cls == "ui" else 1.04), y + size * 1.25))   # ui 字实测比估宽 5–6%，圈/勾不再切末字
        y += size * 1.25 + 12
    h = y + pad_b + (14 if ill else 0)
    if cap:   # 3A 静帧验收：胶带压住 PREPAID / OPENAI 等小标题——横向落在标题范围内的胶带一律上移出标题行
        cap_w = 24 + fw("ui", 11.5, _plain(cap)) * 1.25 + 30
        tapes = tuple((k, x, (-30 if (x < cap_w and y > -30) else y), tw_, r) for k, x, y, tw_, r in tapes)
    a = hpaper(name, w, h, "".join(parts), kraft=kraft, tapes=tapes, ill=ill, bg=bg)
    a["rows"] = boxes
    a["ch"] = h
    return a


def row(el, a, i):
    x, y = el["_box"][:2]
    b = a["rows"][i]
    return dict(_box=(x + b[0], y + b[1], x + b[2], y + b[3]))


def ktag(name, text, size=24, bg="#e9d9bd", color="#4f473c"):
    w = fw("kalam", size, _plain(text)) * 1.06 + 34
    return hasset(name, w + 12, size * 1.5 + 18, f"<div class='kalam' style='position:absolute;left:6px;top:6px;padding:4px 14px;border-radius:6px;background:{bg};"
                                                 f"color:{color};font-size:{size}px;white-space:nowrap;box-shadow:2px 3px 6px rgba(40,30,20,.2);transform:rotate(-1deg)'>{text}</div>", pad=6)


def train(name, label, color=NAVY, w=250):
    """小号纸片列车（HTML/CSS）：车身、车窗、车轮 + 车身原生字标签。"""
    win = "".join(f"<div style='position:absolute;left:{40 + i * 34}px;top:14px;width:24px;height:18px;border-radius:4px;background:#f6e7b4;opacity:.9'></div>"
                  for i in range(int((w - 70) // 34)))
    wh = "".join(f"<div style='position:absolute;left:{24 + i * (w - 60) / 3:.0f}px;top:58px;width:18px;height:18px;border-radius:50%;background:#29241F;border:3px solid #8a8073'></div>"
                 for i in range(4))
    return hasset(name, w + 20, 96, f"<div style='position:absolute;left:8px;top:8px;width:{w}px;height:58px;border-radius:12px 26px 8px 8px;background:{color};"
                                    f"box-shadow:4px 7px 10px rgba(40,30,20,.28)'>{win}<div style='position:absolute;left:12px;top:35px;font:700 12px -apple-system,sans-serif;"
                                    f"letter-spacing:.12em;color:#f5efe2;white-space:nowrap'>{label}</div></div>{wh}", pad=8)


def meter_card(name, w, label, col="#3f8f63", edge="#2F7D4F"):
    segs = "".join(f"<div style='position:absolute;left:{i * (w / 10):.1f}px;top:0;width:{w / 10 - 4:.1f}px;height:30px;border-radius:4px;background:{col};"
                   f"border:1px solid {edge}'></div>" for i in range(10))
    return hasset(name, w, 30, segs), label


# ================================================================ 8. 站 CARD：全家共用一张储值交通卡（P04–P07）
CA = "CARD"
t_c0 = after(W(4, "everyone"), CA)
headline(CA, "ca_title", "ONE FAMILY CARD", t_c0, 90, 46, size=44, hl="CARD")
beat(t_c0, "D_swap", 4, "top-left of the card station", "bare paper", "title ONE FAMILY CARD", zact="point", sfx="page_turn")
FAM = hcard("ca_family", 560, [("Family transit card", "ui", 30, "#1f1d1a"), ("prepaid &middot; one balance for everyone", "ui", 16, "#77716a")],
            cap="PREPAID", ill=True, tapes=(("sage", -28, -14, 120, -12), ("kraft", 470, -12, 110, 9)), pad_b=74)
fam_el = put(CA, FAM, 110, 160, t=t_c0, how="slide", d=0.5, out=W(6, "that", off=-0.1))
_fm_full, _ = meter_card("ca_meter", 480, "")
_fm_spent, _ = meter_card("ca_meter_spent", 480, "", col="#ebe3d3", edge="#d6cbb7")
put(CA, _fm_full, 134, 160 + FAM["ch"] - 64, t=plus(t_c0, 0.3), how="wipe", d=0.5, out=W(6, "that", off=-0.1))
fsp = put(CA, _fm_spent, 134, 160 + FAM["ch"] - 64, rot=180, out=W(6, "that", off=-0.1))
_taps = [W(4, "commute"), W(4, "weekend"), W(4, "home")]
_night, _loop, _morn = W(4, "driverless"), W(4, "loop"), W(4, "morning")
_empty = W(5, "empty")
fsp["show"] = [{"from": float(_taps[0]) - 0.1}]
fsp["wipe"] = keys((float(_taps[0]), 0.0), (float(_taps[0]) + 0.4, 0.1), (float(_taps[1]), 0.1), (float(_taps[1]) + 0.4, 0.2), (float(_taps[2]), 0.2),
                   (float(_taps[2]) + 0.4, 0.3), (float(_loop), 0.3), (float(_morn) + 0.6, 0.8), (float(_empty) - 0.1, 0.8), (float(_empty) + 0.4, 1.0))
for k, (tk, lab) in enumerate(zip(_taps, ["the commute", "the weekend trip", "the ride home"])):
    e = put(CA, ktag(f"ca_tap{k}", lab, 25), 1080, 150 + k * 74, t=plus(tk, -0.15), how="pop", d=0.3, out=W(5, "meter", off=-0.3))
    pen(CA, arrow_pts([(1070, 172 + k * 74), (900, 250 + k * 20), (700, 300)], head=13, seed=80 + k), plus(tk, 0.05), 0.4, color=WARM, sw=3.5, out=W(5, "meter", off=-0.3))
    beat(plus(tk, -0.15), "A_state", 4, "family card balance", f"{10 - k} segments", f"'{lab}' taps the card and one segment goes pale", zact="point")
NT = train("ca_night", "NIGHT TRAIN &middot; DRIVERLESS", NAVY, 300)
nt_el = put(CA, NT, 1100, 400, t=plus(_night, -0.1), how="slidex", d=0.5, out=W(5, "meter", off=-0.3))
beat(plus(_night, -0.1), "D_swap", 4, "right side below the taps", "bare paper", "a navy driverless night train rolls in", zact="point", sfx="card_slide")
pen(CA, ell(1260, 450, 210, 74, seed=88, a0=-160, a1=560, n=90), plus(_loop, -0.05), 1.2, color=NAVY, sw=4.5, out=W(5, "meter", off=-0.3))
beat(plus(_loop, -0.05), "B_spatial", 4, "night train", "parked", "a looping track is drawn round and round it until morning; the balance drains fast", zact="panic")
EMP = hstamp("ca_empty", "EMPTY", "#C0392B", 34, -8)
put(CA, EMP, 380, 250, t=plus(_empty, -0.1), how="stamp", d=0.35, out=W(6, "that", off=-0.1))
beat(plus(_empty, -0.1), "A_state", 4, "family card", "a sliver left", "EMPTY is stamped across it", zact="oops", sfx="stamp_hit", prio=3)
MEET = ktag("ca_meet", "the ride to the meeting", 26, bg="#f4e6c8")
meet_el = put(CA, MEET, 1110, 590, t=W(5, "meeting", off=-0.2), how="pop", d=0.3, out=W(5, "meter", off=-0.3))
beat(W(5, "meeting", off=-0.2), "D_swap", 5, "bottom right", "bare paper", "tag: the ride to the meeting", zact="point")
pen(CA, xmark(1110 + MEET["w"] - 6, 590 + 18, 18, seed=90), W(5, "turnstile"), 0.4, color=REDPEN, sw=6, out=W(5, "meter", off=-0.3))
beat(W(5, "turnstile"), "A_state", 5, "the ride to the meeting", "waiting", "a red hand-drawn cross: blocked at the turnstile", zact="oops", sfx="pencil")
WISH = hsticky("ca_wish", "<div style='position:absolute;left:22px;top:28px;font-size:28px;line-height:1.5;color:#26231F'>a meter<br>a brake<br>a card of its own</div>",
               kind="lined", w=270)
wish_el = put(CA, WISH, 1140, 170, t=W(5, "meter", off=-0.2), how="slide", d=0.45, rot=1.5, out=W(6, "that", off=-0.1))
beat(W(5, "meter", off=-0.2), "D_swap", 5, "right side (taps cleared)", "night-train scene", "a lined sticky wish list: a meter, a brake, a card of its own", zact="think", sfx="card_place")
for k, wd in enumerate(["meter", "brake", "own"]):
    pen(CA, tick(1140 + 22 + fw("kalam", 28, ["a meter", "a brake", "a card of its own"][k]) + 30, 170 + 50 + k * 42, 1.0, seed=91 + k), W(5, wd), 0.3,
        color=MOSS, sw=5, out=W(6, "that", off=-0.1))
    beat(W(5, wd), "A_state", 5, f"wish-list line {k + 1}", "unchecked", "a green hand tick", zact="nod")
t_hc = W(6, "help")
HC = hcard("ca_help", 600, [("Plus &middot; Pro &middot; Business", "ui", 26, "#1f1d1a"), ("share one usage allowance", "ui", 22, "#1f1d1a"),
                             ("across ChatGPT and Codex", "ui", 22, "#1f1d1a"), ("usage is counted in tokens", "ui", 22, "#1f1d1a")],
           cap="OPENAI HELP CENTER &middot; PARAPHRASED", tapes=(("sage", -26, -14, 120, -10),))
hc_el = put(CA, HC, 110, 150, t=plus(t_hc, -0.3), how="slide", d=0.5)
beat(plus(t_hc, -0.3), "D_swap", 6, "left side where the family card was", "empty family card", "a help-center card (paraphrased) replaces it: one allowance across ChatGPT and Codex", zact="present", sfx="card_place")
put(CA, hsrc("ca_src", "help.openai.com &middot; shared usage limits", "S02"), 130, 150 + HC["ch"] + 18, t=plus(t_hc, 0.3), how="pop", d=0.3)
underline(CA, row(hc_el, HC, 1), W(6, "share"), 6, "'share one usage allowance'", "underlined in red", frac=(0.0, 1.0))
ring(CA, row(hc_el, HC, 3), W(6, "tokens", off=-0.2), 6, "'counted in tokens' line", "ringed in red pen", pad=(10, 4))
_dr = W(6, "draw")
for k, (lab, tk) in enumerate([("higher reasoning", W(6, "higher")), ("advanced models", W(6, "advanced")), ("Voice", W(6, "voice")), ("image generation", W(6, "image"))]):
    put(CA, ktag(f"ca_drain{k}", lab, 24, bg="#f1e3c6"), 1110, 160 + k * 70, t=plus(tk, -0.15), how="pop", d=0.3, out=W(7, "there", off=-0.1))
pen(CA, " ".join(arrow_pts([(1100, 182 + k * 70), (900, 240 + k * 30), (745, 290 + k * 20)], head=12, seed=95 + k) for k in range(4)), plus(_dr, -0.1), 0.8,
    color=MUSTARD, sw=4, out=W(7, "there", off=-0.1))
beat(plus(_dr, -0.1), "B_spatial", 6, "four feature tags and the help-center card", "unconnected", "four mustard arrows run from the tags into the shared allowance", zact="point")
t_ts = W(7, "turnstiles")
T1 = hcard("ca_t1", 560, [("Plus &middot; Business Standard", "ui", 22, "#1f1d1a"), ("need usage left in BOTH", "ui", 18, "#4f473c"),
                           ("5-hour window  +  weekly window", "mono", 17, "#1f1d1a")], cap="TURNSTILE A")
t1_el = put(CA, T1, 1100, 140, t=plus(t_ts, -0.1), how="slide", d=0.45)
beat(plus(t_ts, -0.1), "D_swap", 7, "right side (feature tags cleared)", "feature tags", "TURNSTILE A card: Plus and Business Standard need both the 5-hour and weekly window", zact="point", sfx="card_place")
ring(CA, row(t1_el, T1, 2), W(7, "five-hour"), 7, "5-hour + weekly line", "ringed", pad=(10, 4))
RF = put(CA, ht("ca_refill", "5-hour reset refills weekly", "kalam", 25, INKHEX), 1110, 330, t=W(7, "reset", off=-0.2), how="wipe", d=0.5)
cross_out(CA, RF, W(7, "refill"), 7, "'5-hour reset refills weekly'", "struck out: it doesn't")
T2 = hcard("ca_t2", 560, [("Pro &middot; Business Premium", "ui", 22, "#1f1d1a"), ("weekly limit only", "mono", 17, "#1f1d1a")], cap="TURNSTILE B")
put(CA, T2, 1100, 400, t=W(7, "pro", off=-0.15), how="slide", d=0.45)
beat(W(7, "pro", off=-0.15), "D_swap", 7, "below turnstile A", "bare paper", "TURNSTILE B card: Pro and Business Premium, weekly limit only", zact="point")
INS = put(CA, ktag("ca_instant", "Instant text chats: don't count*", 24, bg="#e3f0e6", color="#1f5a3a"), 150, 520, t=W(7, "instant", off=-0.1), how="pop", d=0.3)
beat(W(7, "instant", off=-0.1), "D_swap", 7, "below the help-center card", "bare paper", "a green tag: Instant text chats don't count", zact="point")
check(CA, INS, W(7, "unlimited"), 7, "Instant text chats tag", "a green hand tick")
kal(CA, "ca_abuse", "*subject to abuse safeguards", W(7, "abuse", off=-0.1), 160, 590, size=20, color="#6b665e")
beat(W(7, "abuse", off=-0.1), "A_state", 7, "Instant tag", "no footnote", "a small footnote: subject to abuse safeguards", zact="nod")
ZPLAN[CA] = dict(entry=(ZR, 705, "right"), moves=[(float(t_hc) - 1.0, ZL, 705, "left"), (float(_dr) - 2.0, ZR, 705, "right"),
                                                   (float(W(7, "instant")) - 0.9, ZL, 705, "left"), (float(W(7, "abuse")) + 1.2, ZR, 705, "right")])

# ================================================================ 9. 站 NIGHT：夜班列车与一个陷阱（P08–P10）
NI = "NIGHT"
t_n0 = after(W(8, "persistent"), NI)
headline(NI, "ni_title", "THE NIGHT TRAIN", t_n0, 90, 46, size=44, hl="NIGHT")
beat(t_n0, "D_swap", 8, "top-left of the night station", "bare paper", "title THE NIGHT TRAIN", zact="point", sfx="page_turn")
NT2 = train("ni_train", "GPT-6.3 ASTRA &middot; PERSISTENT", NAVY, 380)
put(NI, NT2, 120, 160, t=plus(t_n0, 0.3), how="slidex", d=0.6)
rail(NI, [(100, 262), (300, 264), (520, 261), (720, 263)], t=plus(t_n0, 0.2), dur=0.6, seed=31)
beat(plus(t_n0, 0.3), "D_swap", 8, "left track", "empty track", "the navy Astra night train rolls onto the track", zact="point", sfx="card_slide")
TB = hcard("ni_time", 600, [("time on a single request", "ui", 20, "#4f473c")], cap="OPENAI &middot; PARAPHRASED", pad_b=96)
tb_el = put(NI, TB, 110, 320, t=W(8, "time", off=-0.2), how="slide", d=0.45)
beat(W(8, "time", off=-0.2), "D_swap", 8, "below the train", "bare paper", "a paraphrased OpenAI card: time on a single request", zact="point")
_bx, _by = 134, 320 + TB["ch"] - 84
BMAX = hasset("ni_bmax", 300, 30, "<div style='position:absolute;left:0;top:4px;width:300px;height:22px;border-radius:5px;background:#b8ad9a'></div>")
BPER = hasset("ni_bper", 540, 30, f"<div style='position:absolute;left:0;top:4px;width:540px;height:22px;border-radius:5px;background:{NAVY}'></div>")
put(NI, BMAX, _bx, _by, t=W(8, "typically"), how="wipe", d=0.5)
put(NI, ht("ni_lmax", "max effort", "kalam", 20, "#6b665e"), _bx + 310, _by - 2, t=W(8, "typically", off=0.4), how="wipe", d=0.4)
beat(W(8, "typically"), "A_state", 8, "time card", "no bars", "a short grey bar: what max effort typically spends", zact="point")
put(NI, BPER, _bx, _by + 38, t=W(8, "even", off=0.2), how="wipe", d=0.8)
beat(W(8, "even", off=0.2), "A_state", 8, "time card", "one short bar", "a long navy bar for persistent mode runs past it", zact="point")
LP = [("attempt 1", W(8, "questioning")), ("learns", W(8, "learns")), ("attempt 2", W(8, "improve")), ("attempt 3", W(8, "next"))]
for k, (lab, tk) in enumerate(LP):
    put(NI, ktag(f"ni_loop{k}", lab, 24, bg="#dfe6f3", color=NAVY), 1120 + (k % 2) * 260, 180 + (k // 2) * 150, t=plus(tk, -0.1), how="pop", d=0.3, out=W(9, "theres", off=-0.1))
pen(NI, arrow_pts([(1290, 205), (1340, 200), (1370, 205)], head=12, seed=101) + " " + arrow_pts([(1480, 240), (1450, 300), (1330, 340), (1260, 335)], head=12, seed=102)
    + " " + arrow_pts([(1290, 355), (1340, 352), (1370, 356)], head=12, seed=103), W(8, "improve", off=0.2), 0.8, color=NAVY, sw=4, out=W(9, "theres", off=-0.1))
beat(W(8, "improve", off=0.2), "B_spatial", 8, "attempt tags", "separate tags", "arrows link attempt to lesson to the next attempt in a loop", zact="point")
t_catch = W(9, "catch")
put(NI, ht("ni_catch", "There's a catch.", "marker", 38, VERM), 1100, 150, t=plus(t_catch, -0.2), how="wipe", d=0.5)
beat(plus(t_catch, -0.2), "D_swap", 9, "right side (loop cleared)", "attempt loop", "red marker: There's a catch.", zact="surprise")
CT = hcard("ni_catch_card", 560, [("better at working through obstacles", "ui", 19, "#1f1d1a"), ("more likely to continue past warnings", "ui", 19, "#1f1d1a"),
                                   ("or act beyond what the user asked", "ui", 19, "#1f1d1a"), ("mostly lower-severity behaviors", "ui", 16, "#77716a")],
           cap="OPENAI &middot; PARAPHRASED")
ct_el = put(NI, CT, 1100, 230, t=W(9, "trained", off=-0.2), how="slide", d=0.45)
beat(W(9, "trained", off=-0.2), "D_swap", 9, "under 'There's a catch.'", "bare paper", "paraphrased OpenAI card on obstacles and warnings", zact="point", sfx="card_place")
pen(NI, tick(1100 + CT["rows"][0][2] + 10, 230 + CT["rows"][0][1] + 12, 1.0, seed=104), W(9, "obstacles"), 0.35, color=MOSS, sw=5)
beat(W(9, "obstacles"), "A_state", 9, "'better at working through obstacles'", "unchecked", "a green tick", zact="nod")
underline(NI, row(ct_el, CT, 1), W(9, "warnings"), 9, "'continue past warnings'", "underlined in thick red", sw=6)
underline(NI, row(ct_el, CT, 2), W(9, "beyond"), 9, "'act beyond what the user asked'", "underlined in red")
ring(NI, row(ct_el, CT, 3), W(9, "lower-severity"), 9, "'mostly lower-severity behaviors'", "ringed in grey-blue pen", color=NAVY, pad=(10, 4), sw=3.2)
t_risk = W(10, "risk")
SUM = hsticky("ni_sum", "<div style='position:absolute;left:20px;top:26px;font-size:24px;line-height:1.45;color:#26231F'>pushes through obstacles<br>+ runs for hours<br>"
              "+ paid from your day's card</div>", kind="wide", w=420)
sum_el = put(NI, SUM, 150, 400, t=plus(t_risk, -0.2), how="slide", d=0.45, rot=-1.5)
beat(plus(t_risk, -0.2), "D_swap", 10, "lower-left (time card covered)", "time card", "a wide sticky adds up the full risk", zact="point", sfx="card_place")
ring(NI, sum_el, W(10, "depends"), 10, "full-risk sticky", "ringed in red as one risk", pad=(10, 6), sw=4.5)
EN = headline(NI, "ni_eng", "ENGINEER THE TRIP", W(10, "engineer", off=-0.25), 1100, 560, size=36, hl="ENGINEER")
beat(W(10, "engineer", off=-0.25), "D_swap", 10, "bottom right", "bare paper", "marker: ENGINEER THE TRIP", zact="cheer")
ZPLAN[NI] = dict(entry=(ZL, 705, "left"), moves=[(float(W(8, "questioning")) - 0.9, ZR, 705, "right"), (float(t_risk) - 1.0, ZL, 705, "left"),
                                                 (float(W(10, "engineer")) - 0.9, ZR, 705, "right")])


# ================================================================ 10. 站 CASE：真实案例 think / build / verify（P11–P13）
CS_ = "CASE"
t_k0 = after(W(11, "github"), CS_)
headline(CS_, "cs_title", "THE RUN WE'LL FOLLOW", t_k0, 90, 46, size=40, hl="FOLLOW")
beat(t_k0, "D_swap", 11, "top-left of the case station", "bare paper", "title THE RUN WE'LL FOLLOW", zact="point", sfx="page_turn")
put(CS_, hsrc("cs_src", "github.com/openai/codex &middot; issue by a Plus subscriber", "S05"), 96, 118, t=plus(t_k0, 0.4), how="pop", d=0.3)
LEGS = [("THINK", W(11, "plan"), 170), ("BUILD", W(11, "sustained"), 470), ("VERIFY", W(11, "return"), 1290)]
rail(CS_, [(120, 300), (360, 302), (640, 299), (820, 304), (1060, 301), (1400, 300), (1680, 302)], t=W(11, "workflow"), dur=1.0, seed=41)
beat(W(11, "workflow"), "B_spatial", 11, "three faint leg markers", "unconnected", "a thick rail is drawn through think, build and verify", zact="point")
LEG_EL = {}
for nm, tk, x in LEGS:
    put(CS_, node(nm, {"THINK": NAVY, "BUILD": MUSTARD, "VERIFY": MOSS}[nm], False), x - 80, 269)
    LEG_EL[nm] = put(CS_, node(nm, {"THINK": NAVY, "BUILD": MUSTARD, "VERIFY": MOSS}[nm], True), x - 80, 269, t=plus(tk, -0.1), how="pop", d=0.3)
    beat(plus(tk, -0.1), "A_state", 11, f"{nm.title()} leg marker", "faint outline", f"{nm.title()} lights up", zact="point")
put(CS_, ht("cs_think_n", "advanced reasoning", "kalam", 21, NAVY), 100, 380, t=W(11, "reasoning"), how="wipe", d=0.5)
put(CS_, ht("cs_build_n", "long implementation + tests", "kalam", 21, "#7a5a12"), 360, 380, t=W(11, "implementation"), how="wipe", d=0.5)
put(CS_, ht("cs_ver_n", "assess, decide next", "kalam", 21, MOSS), 1205, 196, t=W(11, "assess"), how="wipe", d=0.5)
beat(W(11, "assess"), "A_state", 11, "Verify leg", "label only", "note above it: assess, decide next", zact="point")
cl5, cl5a = tclip(CS_, "CL05", 90, 470, 950, W(12, "warning", off=-0.2), 12, "lower band of the case station", W(12, "implementation", off=-0.1),
                  "the quoted warning is circled: the final stage may become unavailable", out=W(13, "our", off=-0.1))
pen(CS_, hand_d([(560, 300), (800, 300), (1100, 300), (1250, 300)], seed=42, amp=1.4, step=18), W(12, "eat"), 0.7, color=REDPEN, sw=14)
beat(W(12, "eat"), "B_spatial", 12, "build leg and verify leg", "separate legs", "a thick red build line grows across and swallows the way to verify", zact="oops")
pen(CS_, xmark(1290, 300, 22, seed=43), W(12, "verify"), 0.4, color=REDPEN, sw=6)
beat(W(12, "verify"), "A_state", 12, "Verify leg marker", "lit", "crossed out in red: unavailable", zact="oops", sfx="pencil")
cterm = Term(CS_, "cs_term", 90, 424, 800, 230, "codex &middot; SDK README sample", t=W(13, "readme", off=-0.3), para=13, target="lower band (clipping cleared)", size=16, lh=27,
             tapes=(("sage", 556, -38, 118, -2), ("kraft", None, "B", 112, -9)))   # 左上方有 advanced reasoning 手写注，胶带改贴右上空处
cterm.line(W(13, "sample"), "<span style='color:#7dd3fc'>&gt;</span> Diagnose the test failure and propose a fix", 13, "prompt 1 is typed: diagnose and propose a fix", "#e6e9f2")
cterm.line(W(13, "implement", off=-0.1), "<span style='color:#7dd3fc'>&gt;</span> Implement the fix", 13, "prompt 2 on the same thread: implement the fix", "#e6e9f2")
cterm.line(W(13, "failing"), "  same thread &middot; failing test &middot; think, build, verify", 13, "a summary line ties it to think, build, verify", "#8b93a7")
pen(CS_, arrow_pts([(1000, 560), (1250, 520), (1500, 470), (1640, 430)], head=16, seed=44), W(13, "subway"), 0.8, color=WARM, sw=5)
beat(W(13, "subway"), "B_spatial", 13, "terminal and the rail", "apart", "an arrow carries the trip off toward the subway line", zact="walk")
ZPLAN[CS_] = dict(entry=(ZL, 705, "left"), moves=[(float(W(11, "return")) - 1.0, ZC, 705, "left"), (float(W(12, "eat")) + 2.0, ZC + 10, 705, "right"),
                                                  (float(W(13, "readme")) - 0.9, ZR + 40, 705, "left")])

# ================================================================ 11. 站 SEC：第 1 站 Security（P14–P20）
SE = "SEC"
t_s0 = after(W(14, "security"), SE)
stop_head(SE, 1, "SECURITY", MOSS, t_s0, 14, "FENCE THE YARD", hl="FENCE")
cl1, cl1a = tclip(SE, "CL01", 90, 170, 950, W(14, "readme", off=-0.2), 14, "upper band of the security station", W(14, "requires", off=-0.4),
                  "the README line is circled: Codex requires the working directory to be a Git repository", out=W(16, "next", off=-0.1))
SEC_CODE = hcard("se_code", 600, [("const thread = codex.startThread({", "mono", 16, "#1f1d1a"), ("  workingDirectory: \"~/project\",", "mono", 16, "#1f1d1a"),
                                   ("  // skipGitRepoCheck: left off", "mono", 16, "#7a7268"), ("});", "mono", 16, "#1f1d1a")], cap="TYPESCRIPT &middot; ILLUSTRATION",
                 tapes=(("sagef", 230, -16, 110, -3),))
sc_el = put(SE, SEC_CODE, 90, 400, t=W(14, "point", off=-0.2), how="slide", d=0.45, out=W(16, "next", off=-0.1))
beat(W(14, "point", off=-0.2), "D_swap", 14, "below the clipping", "bare paper", "a code card: startThread with workingDirectory", zact="point_buttons", sfx="card_place")
underline(SE, row(sc_el, SEC_CODE, 1), W(14, "workingdirectory"), 14, "workingDirectory line", "underlined in green", color=MOSS, out=W(16, "next", off=-0.1), zact="point_buttons")
ring(SE, row(sc_el, SEC_CODE, 2), W(14, "skipgitrepocheck"), 14, "skipGitRepoCheck comment", "ringed: left off", pad=(8, 3), out=W(16, "next", off=-0.1), zact="point_buttons")
GB = put(SE, ktag("se_clean", "git status: clean baseline", 24, bg="#e3f0e6", color="#1f5a3a"), 1290, 380, t=W(15, "clean", off=-0.2), how="pop", d=0.3, out=W(16, "next", off=-0.1))
beat(W(15, "clean", off=-0.2), "D_swap", 15, "right side", "bare paper", "a green tag: git status clean baseline", zact="point")
check(SE, GB, W(15, "review"), 15, "clean baseline tag", "a green tick: tracked changes can be reviewed afterwards", out=W(16, "next", off=-0.1))
t_perm = W(16, "narrow")
_clr = W(18, "illustration", off=-0.4)
FL = hcard("se_flow", 620, [("config: { ... }", "mono", 17, "#1f1d1a"), ("-> dotted paths", "mono", 17, "#4f473c"), ("-> --config key=value  (repeated)", "mono", 17, "#1f1d1a"),
                             ("default_permissions = \"audit\"", "mono", 17, MOSS)], cap="SDK CONFIG &middot; README EXAMPLE")
fl_el = put(SE, FL, 90, 170, t=plus(t_perm, -0.2), how="slide", d=0.45)
beat(plus(t_perm, -0.2), "D_swap", 16, "upper left (clipping cleared)", "README clipping", "a config card: config to dotted paths to repeated --config flags", zact="point", sfx="card_place")
underline(SE, row(fl_el, FL, 2), W(16, "repeated"), 16, "--config line", "underlined", color=WARM)
ring(SE, row(fl_el, FL, 3), W(16, "audit"), 16, "default_permissions = audit", "ringed in green", color=MOSS, pad=(10, 4))
TO = hcard("se_toml", 470, [("[configOverrides]", "mono", 17, "#7a7268"), (":root = \"read\"", "mono", 18, "#1f1d1a"), ("\"~/project/.env\" = \"deny\"", "mono", 18, VERM)],
           cap="RAW TOML OVERRIDE", tapes=(("kraft", 300, -14, 100, 8),))
to_el = put(SE, TO, 1210, 160, t=W(16, "raw", off=-0.2), how="slide", d=0.45, out=_clr)
beat(W(16, "raw", off=-0.2), "D_swap", 16, "upper right", "bare paper", "a raw TOML override card", zact="point")
underline(SE, row(to_el, TO, 1), W(16, "read"), 16, ":root = read", "underlined", color=WARM, out=_clr)
ring(SE, row(to_el, TO, 2), W(16, "deny"), 16, ".env = deny", "ringed in red", pad=(10, 4), out=_clr)
pen(SE, arrow_pts([(1200, 330), (1000, 360), (760, 330)], head=15, seed=45), W(17, "precedence", off=-0.2), 0.6, color=REDPEN, sw=4.5, out=_clr)
put(SE, ht("se_wins", "applied after, wins", "kalam", 24, VERM), 800, 262, t=W(17, "precedence"), how="wipe", d=0.5, out=_clr)
beat(W(17, "precedence", off=-0.2), "B_spatial", 17, "TOML override and config card", "side by side", "a red arrow presses the override onto the config: applied after, wins", zact="push")
PR = put(SE, ht("se_polite", "a polite request in the prompt", "kalam", 26, INKHEX), 1220, 420, t=W(17, "boundary", off=-0.3), how="wipe", d=0.5, out=_clr)
cross_out(SE, PR, W(17, "polite"), 17, "'a polite request in the prompt'", "struck out in red", out=_clr)
put(SE, ht("se_bound", "a boundary in the config", "marker", 28, MOSS), 1220, 480, t=W(17, "polite", off=0.4), how="wipe", d=0.5, out=_clr)
beat(W(17, "polite", off=0.4), "D_swap", 17, "below the struck line", "struck line", "marker: a boundary in the config", zact="nod")
sterm = Term(SE, "se_term", 1120, 300, 560, 230, "codex &middot; ~/project", t=W(18, "illustration", off=-0.2), para=18, target="right side (notes cleared)", size=15, lh=25,
             out=W(20, "thats", off=-0.1))
sterm.line(W(18, "starts"), "<span style='color:#4ade80'>$</span> start thread in ~/project", 18, "thread starts in the project folder")
sterm.line(W(18, "read"), "<span style='color:#7dd3fc'>&gt;</span> read .env", 18, "a read of .env is requested", "#e6e9f2")
sterm.line(W(18, "denied", off=-0.1), "<span style='color:#f87171'>  denied by config</span>", 18, "it comes back denied in red", "#f87171")
pen(SE, tick(90 + 300 + 12, 26, 1.5, seed=46), W(18, "check"), 0.4, color=MOSS, sw=7)   # manual-fix-1：右移并抬到标题字顶之上，不擦 FENCE 的 F
beat(W(18, "check"), "A_state", 18, "SECURITY stop sign", "lit", "a big green hand tick on the sign", zact="cheer", sfx="pencil")
pen(SE, hand_d([(80, 150), (1060, 148), (1080, 690), (70, 690), (80, 150)], seed=47, amp=2.0, step=26), W(19, "fenced"), 1.2, color=MOSS, sw=5)
beat(W(19, "fenced"), "B_spatial", 19, "the config cards", "loose on the desk", "a green fence line is drawn round them: a fenced yard", zact="point")
SUB = hsticky("se_sub", "<div class='marker' style='position:absolute;left:24px;top:52px;font-size:34px;color:#C0392B'>SUBSCRIBE</div>", kind="mint", w=228)
sub_el = put(SE, SUB, 1300, 550 - 60, t=W(20, "like", off=-0.2), how="slide", d=0.4, rot=-3)
beat(W(20, "like", off=-0.2), "D_swap", 20, "lower right", "bare paper", "a small mint SUBSCRIBE sticky", zact="point")
ring(SE, sub_el, W(20, "subscribe"), 20, "SUBSCRIBE sticky", "ringed as Zig taps it", pad=(6, 6), zact="press_subscribe")
ZPLAN[SE] = dict(entry=(ZL + 20, 705, "left"), moves=[(float(W(15, "clean")) - 0.9, ZC + 20, 705, "right"), (float(t_perm) - 1.0, ZR + 60, 705, "left"),
                                                 (float(W(18, "illustration")) - 1.0, ZR - 40, 705, "right"), (float(W(19, "fenced")) - 0.6, ZL, 705, "left"),
                                                 (float(W(20, "like")) - 0.9, ZC, 705, "right")])

# ================================================================ 12. 站 METER：第 2 站 Meter（P21–P25）
ME = "METER"
t_e0 = after(W(21, "meter"), ME)
stop_head(ME, 2, "METER", MUSTARD, t_e0, 21, "READ THE FARE", hl="FARE")
cl2, _ = tclip(ME, "CL02", 90, 170, 950, W(21, "readme", off=-0.2), 21, "upper band of the meter station", W(21, "spawns", off=-0.2),
               "the README line is circled: spawns the CLI and exchanges JSONL events", out=W(23, "watch", off=-0.2))
put(ME, ht("me_meter", "those events = your meter", "kalam", 27, VERM), 1268, 150, t=W(21, "those", off=-0.1), how="wipe", d=0.6)
# 3A 静帧验收：箭头原先比红字早 13 s 出现、且尾巴横穿 github.com——改为红字写完再画，从卡右外侧绕进圈住的那句
pen(ME, arrow_pts([(1300, 215), (1288, 262), (1185, 262)], head=13, seed=48), plus(W(21, "those", off=-0.1), 0.7), 0.4, color=VERM, sw=4,
    out=W(23, "watch", off=-0.2))
beat(W(21, "those", off=-0.1), "B_spatial", 21, "JSONL clipping", "plain", "a red note and arrow tie the events to: your meter", zact="point")
RUNB = put(ME, hchip("me_run", "run()  &middot; buffers until the turn ends", size=16), 110, 330, t=W(22, "plain", off=-0.1), how="pop", d=0.3, out=W(23, "watch", off=-0.2))
beat(W(22, "plain", off=-0.1), "D_swap", 22, "below the clipping", "bare paper", "chip: run() buffers until the turn ends", zact="point")
cross_out(ME, RUNB, W(22, "night"), 22, "run() chip", "struck out for a night train", out=W(23, "watch", off=-0.2))
RS = put(ME, hchip("me_rs", "runStreamed()  &middot; async generator of events", fg="#1d4d3a", bg="#e3f5ea", border="#b9e2c8", size=16), 110, 400,
         t=W(22, "runstreamed", off=-0.1), how="pop", d=0.3, out=W(23, "watch", off=-0.2))
beat(W(22, "runstreamed", off=-0.1), "D_swap", 22, "under the struck chip", "bare paper", "chip: runStreamed() async generator of events", zact="point")
check(ME, RS, W(22, "generator"), 22, "runStreamed() chip", "a green tick", out=W(23, "watch", off=-0.2))
for k, (lab, wd) in enumerate([("tool call", "tool"), ("streaming response", "streaming"), ("file change", "file")]):
    put(ME, hchip(f"me_ev{k}", lab, fg="#2b2f38", size=15), 1220, 300 + k * 60, t=W(22, wd, off=-0.1), how="slidex", d=0.4, out=W(23, "watch", off=-0.2))
    beat(W(22, wd, off=-0.1), "A_state", 22, "live event stream on the right", f"{k} events", f"event '{lab}' streams in as it happens", zact="point")
cl7, cl7a = tclip(ME, "CL07", 90, 160, 950, W(23, "watch", off=-0.1), 23, "the meter station (clipping band cleared)", W(23, "item.completed", off=-0.1),
                  "the code clipping is ringed at item.completed, turn.completed and event.usage", out=W(24, "illustration", off=-0.3))
put(ME, ht("me_tok", "allowance counted in tokens<br>-> log usage per turn", "kalam", 25, VERM), 1200, 260, t=W(23, "tokens", off=-0.1), how="wipe", d=0.7,
    out=W(24, "illustration", off=-0.3))
beat(W(23, "tokens", off=-0.1), "D_swap", 23, "right of the code clipping", "bare paper", "red note: counted in tokens, log usage per turn", zact="point")
mterm2 = Term(ME, "me_term", 90, 170, 640, 250, "node route.mjs &middot; meter", t=W(24, "illustration", off=-0.2), para=24, target="left side (clipping cleared)",
              size=15, lh=25, out=W(25, "heres", off=-0.1))
FARE_T = hasset("me_fare_track", 420, 40, "<div style='position:absolute;left:0;top:6px;width:420px;height:28px;border-radius:14px;background:#ece6da;border:2px solid #29241F'></div>")
FARE_F = hasset("me_fare_fill", 420, 40, f"<div style='position:absolute;left:0;top:6px;width:420px;height:28px;border-radius:14px;background:linear-gradient(90deg,{MUSTARD},#C93A2E)'></div>")
put(ME, ht("me_fare_l", "FARE METER", "marker", 26, "#1d1b19"), 1200, 170, t=W(24, "meter", off=-0.3), how="wipe", d=0.4, out=W(25, "heres", off=-0.1))
put(ME, FARE_T, 1200, 220, t=W(24, "meter", off=-0.2), how="wipe", d=0.4, out=W(25, "heres", off=-0.1))
ff = put(ME, FARE_F, 1200, 220, out=W(25, "heres", off=-0.1))
_tus = [W(24, "turn"), W(24, "usage"), W(24, "filling")]
ff["show"] = [{"from": float(_tus[0])}]
ff["wipe"] = keys((float(_tus[0]), 0.0), (float(_tus[0]) + 0.5, 0.25), (float(_tus[1]), 0.25), (float(_tus[1]) + 0.5, 0.5), (float(_tus[2]), 0.5), (float(_tus[2]) + 0.6, 0.8),
                  (float(W(24, "climbing")), 0.8), (float(W(24, "climbing")) + 0.6, 0.97))
for k, (tk, ln) in enumerate(zip(_tus, ["turn 1  usage: input 41k  output 3k", "turn 2  usage: input 58k  output 6k", "turn 3  usage: input 77k  output 9k"])):
    mterm2.line(tk, f"<span style='color:#fbbf24'>&gt;</span> {ln}", 24, f"usage line {k + 1} is printed after the turn", "#e6e9f2")
    beat(plus(tk, 0.1), "A_state", 24, "FARE METER", f"{['empty', 'a quarter', 'half'][k]}", f"the meter fills to {['a quarter', 'half', 'most of the way'][k]}", zact="point")
mterm2.line(W(24, "fails"), "<span style='color:#f87171'>  test still failing</span>", 24, "test still failing is printed in red", "#f87171")
STP = hstamp("me_stop", "NO NEW TURN", "#C0392B", 28, -6)
put(ME, STP, 1220, 300, t=W(24, "dont", off=-0.1), how="stamp", d=0.35, out=W(25, "heres", off=-0.1))
beat(W(24, "dont", off=-0.1), "A_state", 24, "climbing fare meter", "climbing", "stamped NO NEW TURN", zact="slap", sfx="stamp_hit", prio=3)
US = hcard("me_usage", 560, [("Settings  &rsaquo;  Usage", "ui", 22, "#1f1d1a"), ("remaining allowance       62% left", "ui", 18, "#1f1d1a"), ("resets in", "ui", 18, "#77716a")],
           cap="CHATGPT &middot; ILLUSTRATION", ill=True, tapes=(("sage", -20, -14, 110, -10),))
us_el = put(ME, US, 110, 180, t=W(25, "settings", off=-0.3), how="slide", d=0.45)
beat(W(25, "settings", off=-0.3), "D_swap", 25, "left side (terminal cleared)", "meter terminal", "a Settings > Usage card (Illustration): percent left and reset time", zact="point", sfx="card_place")
ring(ME, row(us_el, US, 1), W(25, "remaining"), 25, "remaining allowance row", "ringed", pad=(8, 4))
underline(ME, row(us_el, US, 2), W(25, "reset"), 25, "reset time row", "underlined", color=WARM)
NM = put(ME, ht("me_nmsg", "62% left = a fixed number of messages", "kalam", 25, INKHEX), 1150, 200, t=W(25, "percentage", off=-0.2), how="wipe", d=0.6)
cross_out(ME, NM, W(25, "translate"), 25, "'percent left = fixed number of messages'", "struck out in red")
LG = put(ME, ktag("me_log", "log each completed turn", 25, bg="#f4e6c8"), 1160, 300, t=W(25, "log"), how="pop", d=0.3)
beat(W(25, "log"), "D_swap", 25, "right side", "bare paper", "tag: log each completed turn", zact="point")
check(ME, LG, W(25, "check"), 25, "log tag", "a green tick")
ZPLAN[ME] = dict(entry=(ZC, 705, "left"), moves=[(float(W(21, "those")) - 0.9, ZC + 20, 705, "right"), (float(W(22, "plain")) - 0.9, ZR, 705, "left"),
                                                 (float(W(22, "tool")) - 0.9, ZR + 60, 705, "right"), (float(W(23, "watch")) - 0.9, ZC, 705, "left"),
                                                 (float(W(24, "meter")) - 0.9, ZR + 40, 705, "right"), (float(W(25, "settings")) - 0.9, ZR - 30, 705, "left"),
                                                 (float(W(25, "percentage")) - 0.9, ZR - 60, 705, "right")])


# ================================================================ 13. 站 GATE：第 3 站 Gate（P26–P28）
GA = "GATE"
t_g0 = after(W(26, "gate"), GA)
stop_head(GA, 3, "GATE", NAVY, t_g0, 26, "CHECK THE TRACK", hl="TRACK")
put(GA, ht("ga_log", "log = what finished turns spent<br>not: is the train on the right track?", "kalam", 25, INKHEX), 1150, 100, t=W(26, "log"), how="wipe", d=0.8,
    out=W(27, "readmes", off=-0.2))
beat(W(26, "log"), "D_swap", 26, "upper right", "bare paper", "note: the log says what turns spent, not whether the train is on track", zact="think")
cl3, _ = tclip(GA, "CL03", 90, 180, 950, W(26, "readme", off=-0.2), 26, "upper band of the gate station", W(26, "json", off=-0.3),
               "the README line is circled: a JSON response that conforms to a specified schema", out=W(27, "readmes", off=-0.2))
put(GA, ktag("ga_each", "schema per turn &middot; plain JSON object", 24), 110, 340, t=W(26, "each", off=-0.1), how="pop", d=0.3, out=W(27, "readmes", off=-0.2))
beat(W(26, "each", off=-0.1), "D_swap", 26, "below the clipping", "bare paper", "tag: schema per turn, a plain JSON object", zact="point")
SCH = hcard("ga_schema", 560, [("{", "mono", 17, "#1f1d1a"), ("  summary: string,", "mono", 17, "#1f1d1a"), ("  status: \"ok\" | \"action_required\",", "mono", 17, "#1f1d1a"),
                                ("  additionalProperties: false", "mono", 17, "#1f1d1a"), ("}", "mono", 17, "#1f1d1a")], cap="OUTPUTSCHEMA &middot; README EXAMPLE (SHORTENED)",
            tapes=(("sagef", 200, -16, 110, -3),))
sch_el = put(GA, SCH, 90, 170, t=W(27, "readmes", off=-0.1), how="slide", d=0.45)
beat(W(27, "readmes", off=-0.1), "D_swap", 27, "left side (clipping cleared)", "README clipping", "a schema card: summary string, status ok or action_required, no extra properties", zact="point", sfx="card_place")
underline(GA, row(sch_el, SCH, 1), W(27, "summary"), 27, "summary: string", "underlined", color=WARM)
ring(GA, row(sch_el, SCH, 2), W(27, "status"), 27, "status line", "ringed in red: only ok or action_required", pad=(8, 4))
underline(GA, row(sch_el, SCH, 3), W(27, "extra"), 27, "additionalProperties: false", "underlined twice: extras not allowed", color=NAVY)
OS = put(GA, hchip("ga_os", "run(prompt, { outputSchema })", size=16), 110, 470, t=W(27, "outputschema", off=-0.1), how="pop", d=0.3)
beat(W(27, "outputschema", off=-0.1), "D_swap", 27, "below the schema card", "bare paper", "chip: run(prompt, { outputSchema })", zact="point")
_gt = W(28, "illustration", off=-0.2)
PAR = put(GA, ht("ga_para", "a paragraph to interpret", "kalam", 25, INKHEX), 1180, 380, t=W(27, "paragraph", off=-0.4), how="wipe", d=0.5, out=_gt)
put(GA, ht("ga_stat", "a status it can read", "marker", 27, MOSS), 1180, 320, t=W(27, "status", 2, off=-0.2), how="wipe", d=0.5, out=_gt)
beat(W(27, "status", 2, off=-0.2), "D_swap", 27, "right side", "bare paper", "marker: a status it can read", zact="point")
cross_out(GA, PAR, W(27, "interpret"), 27, "'a paragraph to interpret'", "struck out", out=_gt)
# P28 闸门演示（Illustration）：ok 过闸，action_required 拐进红色侧线
rail(GA, [(1100, 470), (1300, 471), (1500, 469), (1690, 470)], t=_gt, dur=0.6, seed=51)
rail(GA, [(1300, 471), (1420, 560), (1560, 620), (1690, 630)], t=plus(_gt, 0.4), dur=0.6, seed=52, color=REDPEN, sw=7)
beat(_gt, "B_spatial", 28, "right side of the gate station", "notes", "a main track with a gate and a red siding branching off is drawn", zact="point")
GATE_BAR = hasset("ga_gatebar", 30, 150, f"<div style='position:absolute;left:8px;top:0;width:14px;height:150px;border-radius:5px;background:repeating-linear-gradient(180deg,{NAVY} 0 18px,#f5efe2 18px 30px);"
                  "box-shadow:2px 3px 5px rgba(40,30,20,.3)'></div>")
put(GA, GATE_BAR, 1440, 320, t=plus(_gt, 0.5), how="pop", d=0.3)
OKT = train("ga_ok", "STATUS: OK", MOSS, 190)
okel = put(GA, OKT, 1110, 400, t=W(28, "ok", off=-0.2), how="slidex", d=0.4)
okel["translateX"] = keys((float(W(28, "ok")) - 0.2, 90.0), (float(W(28, "ok")) + 0.1, 0.0), (float(W(28, "rolls")), 0.0), (float(W(28, "rolls")) + 1.0, 400.0))
beat(W(28, "rolls"), "B_spatial", 28, "STATUS: OK train", "before the gate", "it rolls through the gate along the main track", zact="point", sfx="card_slide")
ART = train("ga_ar", "ACTION_REQUIRED", "#9e2a20", 230)
arel = put(GA, ART, 1110, 520, t=W(28, "action_required", off=-0.2), how="slidex", d=0.4)
arel["translateX"] = keys((float(W(28, "action_required")) - 0.2, 90.0), (float(W(28, "action_required")) + 0.1, 0.0), (float(W(28, "red")), 0.0), (float(W(28, "red")) + 0.9, 290.0))
arel["translateY"] = keys((float(W(28, "red")), 0.0), (float(W(28, "red")) + 0.9, 60.0))
beat(W(28, "red"), "B_spatial", 28, "ACTION_REQUIRED train", "at the gate", "it is switched onto the red siding and stops", zact="point")
PRF = put(GA, ht("ga_proof", "valid status = the plan is right", "kalam", 25, INKHEX), 110, 560, t=W(28, "valid", off=-0.2), how="wipe", d=0.6)
cross_out(GA, PRF, W(28, "proof"), 28, "'valid status = the plan is right'", "struck out")
put(GA, ktag("ga_tests", "still: real tests or your own review", 24, bg="#e3f0e6", color="#1f5a3a"), 110, 620, t=W(28, "tests", off=-0.2), how="pop", d=0.3)
beat(W(28, "tests", off=-0.2), "D_swap", 28, "under the struck line", "bare paper", "green tag: still real tests or your own review", zact="nod")
ZPLAN[GA] = dict(entry=(ZR + 40, 705, "right"), moves=[(float(W(26, "readme")) - 0.9, ZC, 705, "left"), (float(W(27, "paragraph")) - 1.0, ZR + 40, 705, "right"),
                                                       (float(W(28, "valid")) - 0.9, ZL + 40, 705, "left")])

# ================================================================ 14. 站 TRANSFER：第 4 站 Transfer（P29–P34）
TR = "TRANSFER"
t_t0 = after(W(29, "transfer"), TR)
stop_head(TR, 4, "TRANSFER", TEAL, t_t0, 29, "SPLIT THE TRIP", hl="SPLIT")
for nm, x in (("THINK", 1120), ("BUILD", 1360), ("VERIFY", 1600)):
    put(TR, node(nm, {"THINK": NAVY, "BUILD": MUSTARD, "VERIFY": MOSS}[nm], True), x - 80, 160, t=W(29, "remember", off=0.1 + 0.2 * (x - 1120) / 240), how="pop", d=0.3,
        out=W(30, "readme", off=-0.3))
beat(W(29, "remember", off=0.1), "D_swap", 29, "upper right", "bare paper", "the three legs think, build, verify return as lit markers", zact="point")
pen(TR, hand_d([(1120, 191), (1360, 192), (1600, 190)], seed=61, amp=1.2, step=20), W(29, "endless"), 0.6, color=REDPEN, sw=6, out=W(30, "readme", off=-0.3))
beat(W(29, "endless"), "B_spatial", 29, "three legs", "separate", "a red line runs them together as one endless trip", zact="oops")
pen(TR, hand_d([(1240, 140), (1238, 260)], seed=62, amp=0.8, step=12) + " " + hand_d([(1480, 140), (1482, 260)], seed=63, amp=0.8, step=12), W(29, "split"), 0.5,
    color=TEAL, sw=7, out=W(30, "readme", off=-0.3))
beat(W(29, "split"), "B_spatial", 29, "the endless red line", "one piece", "two teal platform cuts split it at a transfer station", zact="push", sfx="pencil")
put(TR, hchip("tr_sess", "~/.codex/sessions", size=17), 1160, 320, t=W(30, "persisted", off=-0.1), how="pop", d=0.3, out=W(31, "illustration", off=-0.3))
beat(W(30, "persisted", off=-0.1), "D_swap", 30, "right side", "bare paper", "chip: ~/.codex/sessions", zact="point")
cl4, _ = tclip(TR, "CL04", 90, 470, 950, W(30, "spells", off=-0.2), 30, "lower band of the transfer station", W(30, "lose", off=-0.3),
               "the README recovery line is circled: reconstruct it with resumeThread() and keep going", out=W(31, "illustration", off=-0.3))
tterm = Term(TR, "tr_term", 90, 170, 700, 270, "node route.mjs &middot; transfer", t=W(31, "illustration", off=-0.2), para=31, target="left side", size=15, lh=26)
tterm.line(W(31, "pauses"), "<span style='color:#4ade80'>gate ok</span>  &middot; pause after diagnose", 31, "the script pauses after the gate")
tterm.line(W(31, "save"), "<span style='color:#7dd3fc'>&gt;</span> saved thread id  0199a2&hellip;", 31, "the thread ID is saved", "#e6e9f2")
tterm.line(W(31, "codex_thread_id"), "  CODEX_THREAD_ID=0199a2&hellip;", 31, "it is read from CODEX_THREAD_ID", "#fbbf24")
tterm.line(W(31, "codex.resumethread", off=-0.1), "<span style='color:#7dd3fc'>&gt;</span> codex.resumeThread(id)", 31, "resumeThread brings the thread back", "#e6e9f2")
tterm.line(W(31, "implement", off=-0.1), "<span style='color:#7dd3fc'>&gt;</span> run(\"Implement the fix\")", 31, "run: Implement the fix", "#e6e9f2")
_pl2 = W(32, "platform")
PLAT = hcard("tr_plat", 520, [("the plan", "ui", 22, "#1f1d1a"), ("the usage log", "ui", 22, "#1f1d1a"), ("worth the fare?", "ui", 22, "#1f1d1a")], cap="AT THE PLATFORM",
             tapes=(("kraft", 300, -14, 100, 8),))
pl_el = put(TR, PLAT, 1160, 300, t=plus(_pl2, -0.2), how="slide", d=0.45)
beat(plus(_pl2, -0.2), "D_swap", 32, "right side", "sessions chip", "a platform card: the plan, the usage log, worth the fare?", zact="point", sfx="card_place")
check(TR, row(pl_el, PLAT, 0), W(32, "plan"), 32, "'the plan'", "ticked")
check(TR, row(pl_el, PLAT, 1), W(32, "log"), 32, "'the usage log'", "ticked")
ring(TR, row(pl_el, PLAT, 2), W(32, "worth"), 32, "'worth the fare?'", "ringed: the build waits for your decision", pad=(8, 4))
RES = put(TR, ht("tr_reserve", "reserves allowance for verify", "kalam", 25, INKHEX), 1160, 520, t=W(33, "reserve", off=-0.3), how="wipe", d=0.5)
cross_out(TR, RES, W(33, "verify"), 33, "'reserves allowance for verify'", "struck out: it doesn't")
put(TR, ht("tr_stop", "a place to stop", "marker", 28, TEAL), 1160, 580, t=W(33, "place", off=-0.2), how="wipe", d=0.5)
beat(W(33, "place", off=-0.2), "D_swap", 33, "below the struck line", "bare paper", "marker: a place to stop", zact="nod")
_pf = W(34, "platform")
DT = train("tr_diag", "DIAGNOSE &middot; WAITS", NAVY, 230)
BT = train("tr_build", "BUILD &middot; SAME THREAD ID", MUSTARD, 270)
put(TR, DT, 140, 470, t=plus(_pf, -0.3), how="slidex", d=0.4)
bt = put(TR, BT, 140, 570, t=plus(_pf, -0.1), how="slidex", d=0.4)
bt["translateX"] = keys((float(_pf) - 0.1, 90.0), (float(_pf) + 0.3, 0.0), (float(W(34, "pulls")), 0.0), (float(W(34, "pulls")) + 1.2, 560.0))
beat(plus(_pf, -0.3), "D_swap", 34, "lower band (clipping cleared)", "README clipping", "two trains at the platform: diagnose waits, build is lined up", zact="point")
beat(W(34, "pulls"), "B_spatial", 34, "BUILD train", "at the platform", "it pulls out to the right with the same thread ID while diagnose stays", zact="point", sfx="card_slide")
# manual-fix-1：第二步（让给终端）改到 CL04 淡出完再走（原 469.4–470.0 从剪报后穿过，剪报前景复制盖过脸）
ZPLAN[TR] = dict(entry=(ZR, 705, "right"), moves=[(float(W(30, "spells")) - 0.9, ZC, 705, "left"), (float(W(31, "illustration")) + 0.25, ZR - 60, 705, "left"),
                                                  (float(_pl2) - 0.9, ZR - 20, 705, "right"), (float(_pf) - 0.9, ZR + 30, 705, "left")])

# ================================================================ 15. 站 FREIGHT：第 5 站 Freight（P35–P40）
FR = "FREIGHT"
t_f0 = after(W(35, "freight"), FR)
stop_head(FR, 5, "FREIGHT", BROWN, t_f0, 35, "WHO PAYS?", hl="PAYS?")
INH = put(FR, ht("fr_inh", "inherits the Node.js process env", "kalam", 26, INKHEX), 110, 170, t=W(35, "inherits", off=-0.3), how="wipe", d=0.6, out=W(37, "what", off=-0.2))
beat(W(35, "inherits", off=-0.3), "D_swap", 35, "upper left", "bare paper", "note: by default the CLI inherits the Node.js process env", zact="point")
ENV = hcard("fr_env", 560, [("new Codex({", "mono", 17, "#1f1d1a"), ("  env: { PATH, HOME }", "mono", 17, MOSS), ("})", "mono", 17, "#1f1d1a")], cap="TYPESCRIPT &middot; ILLUSTRATION")
env_el = put(FR, ENV, 110, 240, t=W(35, "pass", off=-0.2), how="slide", d=0.45, out=W(37, "what", off=-0.2))
beat(W(35, "pass", off=-0.2), "D_swap", 35, "under the note", "bare paper", "a code card: new Codex({ env })", zact="point", sfx="card_place")
cross_out(FR, INH, W(35, "fully"), 35, "'inherits the process env'", "struck out: you control what the CLI receives", out=W(37, "what", off=-0.2))
check(FR, row(env_el, ENV, 1), W(35, "receives"), 35, "env line", "a green tick", out=W(37, "what", off=-0.2))
FC = hcard("fr_card", 470, [("CODEX_API_KEY", "mono", 22, "#1f1d1a"), ("injected by the SDK on top of env", "ui", 16, "#77716a")], cap="FREIGHT CARD &middot; ILLUSTRATION", ill=True,
           bg="#f3ead8", tapes=(("kraft", 180, -16, 110, -4),))
fc_el = put(FR, FC, 1180, 170, t=W(36, "injects", off=-0.2), how="slide", d=0.45, out=W(37, "what", off=-0.2))
beat(W(36, "injects", off=-0.2), "D_swap", 36, "upper right", "bare paper", "a separate freight card: CODEX_API_KEY", zact="point")
QP = put(FR, ht("fr_q", "which account pays?  ?", "marker", 30, VERM), 1180, 360, t=W(36, "pays", off=-0.3), how="wipe", d=0.5, out=W(37, "what", off=-0.2))
ring(FR, QP, W(36, "touched", off=-0.2), 36, "'which account pays?'", "ringed: the README doesn't say", pad=(10, 6), out=W(37, "what", off=-0.2))
PRICE = hcard("fr_price", 600, [("GPT-6.3 Astra &middot; API", "ui", 24, "#1f1d1a"), ("input            $8.00  / 1M tokens", "mono", 18, "#1f1d1a"),
                                 ("cached input     $0.40  / 1M tokens", "mono", 18, "#1f1d1a"), ("output          $40.00  / 1M tokens", "mono", 18, "#1f1d1a")],
              cap="OPENAI API PRICING &middot; PARAPHRASED", tapes=(("sage", -20, -14, 110, -10),))
pr_el = put(FR, PRICE, 90, 170, t=W(37, "api", off=-0.2), how="slide", d=0.45, out=W(38, "github", off=-0.2))
beat(W(37, "api", off=-0.2), "D_swap", 37, "left side (env cards cleared)", "env cards", "an API price card for GPT-6.3 Astra", zact="point", sfx="card_place")
underline(FR, row(pr_el, PRICE, 1), W(37, "$8"), 37, "input price row", "underlined", color=WARM, out=W(38, "github", off=-0.2))
underline(FR, row(pr_el, PRICE, 2), W(37, "$0.40"), 37, "cached input row", "underlined", color=WARM, out=W(38, "github", off=-0.2))
ring(FR, row(pr_el, PRICE, 3), W(37, "$40"), 37, "output price row", "ringed in red", pad=(8, 4), out=W(38, "github", off=-0.2))
put(FR, ht("fr_40", "1M output = $40", "marker", 34, VERM), 1180, 200, t=W(37, "alone", off=-0.3), how="wipe", d=0.5, out=W(38, "github", off=-0.2))
beat(W(37, "alone", off=-0.3), "D_swap", 37, "right side", "bare paper", "marker: 1M output = $40, before any input", zact="point")
cl6, _ = tclip(FR, "CL06", 90, 200, 950, W(38, "github", off=-0.1), 38, "upper band of the freight station", W(38, "compute-intensive", off=-0.2),
               "the subscriber's line is circled: compute-intensive work can reasonably have separate budgets", out=W(39, "illustration", off=-0.3))
SG = put(FR, ht("fr_sugg", "a suggestion about Plus", "kalam", 27, INKHEX), 110, 380, t=W(38, "suggestion", off=-0.2), how="wipe", d=0.5, out=W(39, "illustration", off=-0.3))
beat(W(38, "suggestion", off=-0.2), "D_swap", 38, "below the clipping", "bare paper", "note: a suggestion about Plus", zact="point")
EN2 = put(FR, ht("fr_end", "an endorsement of API keys", "kalam", 27, INKHEX), 110, 440, t=W(38, "endorsement", off=-0.3), how="wipe", d=0.5, out=W(39, "illustration", off=-0.3))
cross_out(FR, EN2, W(38, "keys"), 38, "'an endorsement of API keys'", "struck out", out=W(39, "illustration", off=-0.3))
_fi = W(39, "illustration")
rail(FR, [(100, 560), (400, 561), (700, 559), (1000, 560)], t=plus(_fi, 0.2), dur=0.7, seed=71)
FTN = train("fr_train", "FREIGHT", BROWN, 260)
ft = put(FR, FTN, 110, 480, t=W(39, "freight", off=-0.1), how="slidex", d=0.4)
ft["translateX"] = keys((float(W(39, "freight")) - 0.1, 90.0), (float(W(39, "freight")) + 0.3, 0.0), (float(W(39, "track")), 0.0), (float(W(39, "track")) + 1.0, 420.0))
beat(W(39, "track"), "B_spatial", 39, "freight train", "on the left", "it runs along its own new track", zact="point", sfx="card_slide")
put(FR, hchip("fr_key", "API KEY", fg="#5b3a1f", bg="#f3ead8", border="#c9ab86", size=16, cls="ui", extra="font-weight:700;letter-spacing:.12em"), 820, 440,
    t=W(39, "badge", off=-0.2), how="stamp", d=0.3)
beat(W(39, "badge", off=-0.2), "A_state", 39, "freight train", "no badge", "an API KEY badge is clipped on", zact="point")
put(FR, ht("fr_ng", "the idea, not a billing guarantee", "kalam", 24, "#6b665e"), 110, 610, t=W(39, "guarantee", off=-0.4), how="wipe", d=0.6)
beat(W(39, "guarantee", off=-0.4), "D_swap", 39, "under the freight track", "bare paper", "note: the idea, not a billing guarantee", zact="nod")
VERBS = hcard("fr_verbs", 470, [("fence it", "kalam", 28, INKHEX), ("meter it", "kalam", 28, INKHEX), ("gate it", "kalam", 28, INKHEX), ("split it", "kalam", 28, INKHEX),
                                 ("know who pays for freight", "kalam", 28, INKHEX)], bg="#fdf6dc", tapes=(("cream", 160, -18, 110, -3),))
vb_el = put(FR, VERBS, 1200, 170, t=W(40, "fence", off=-0.3), how="slide", d=0.4)
beat(W(40, "fence", off=-0.3), "D_swap", 40, "right side", "bare paper", "a five-line checklist card", zact="point", sfx="card_place")
for k, wd in enumerate(["fence", "meter", "gate", "split", "pays"]):
    check(FR, row(vb_el, VERBS, k), W(40, wd), 40, f"checklist line {k + 1}", "a green hand tick")
ZPLAN[FR] = dict(entry=(ZR, 705, "right"), moves=[(float(W(37, "api")) - 0.9, ZR - 50, 705, "left"), (float(W(37, "alone")) - 0.9, ZR - 30, 705, "right"),
                                                  (float(W(38, "github")) - 0.9, ZC, 705, "left"), (float(W(40, "fence")) - 0.9, ZC - 90, 705, "right")])

# ================================================================ 16. 站 SKIP：何时别用（P41–P45）
SK = "SKIP"
t_k1 = after(W(41, "reality"), SK)
headline(SK, "sk_title", "QUICK REALITY CHECK", t_k1, 90, 46, size=44, hl="REALITY")
beat(t_k1, "D_swap", 41, "top-left of the skip station", "bare paper", "title QUICK REALITY CHECK", zact="think", sfx="page_turn")
put(SK, ht("sk_sub", "when I'd skip persistent mode", "kalam", 27, VERM), 640, 64, t=W(41, "skip"), how="wipe", d=0.6)
beat(W(41, "skip"), "D_swap", 41, "next to the title", "bare paper", "red note: when I'd skip persistent mode", zact="point")
SKC = [("no automatic check", "a test that tells good from bad", 42, "check", 90, 170),
       ("small, clear task", "medium effort: best score, lowest cost", 43, "small", 90, 430),
       ("vague request", "write down where it stops first", 44, "vague", 1150, 170),
       ("surprise API bill", "not a fix for an empty card", 45, "freight", 1150, 430)]
for k, (head, sub, para, wd, x, y) in enumerate(SKC):
    c = hcard(f"sk_c{k}", 540, [(head, "marker", 30, "#1d1b19"), (sub, "ui", 18, "#4f473c")], cap=f"SKIP IT #{k + 1}",
              tapes=((["sage", "kraft", "sagef", "cream"][k], 200, -16, 104, -4),))
    el = put(SK, c, x, y, t=W(para, wd, off=-0.3), how="slide", d=0.45)
    beat(W(para, wd, off=-0.3), "D_swap", para, f"skip card slot {k + 1}", "bare paper", f"skip card: {head}", zact="point", sfx="card_place")
    xb = row(el, c, 0)["_box"]
    pen(SK, xmark(xb[2] + 34, (xb[1] + xb[3]) / 2, 18, seed=120 + k), W(para, wd, off=0.9), 0.4, color=REDPEN, sw=6)
    beat(W(para, wd, off=0.9), "A_state", para, f"skip card {k + 1}", "no mark", "a red hand-drawn cross: skip it here", zact="nod")
put(SK, ht("sk_risk", "overnight + nobody watching = risk", "kalam", 24, VERM), 110, 330, t=W(42, "initiative", off=-0.3), how="wipe", d=0.6)
beat(W(42, "initiative", off=-0.3), "D_swap", 42, "under skip card 1", "bare paper", "red note: overnight with nobody watching, that initiative is a risk", zact="oops")
put(SK, ht("sk_quick", "a quick fix needs no night train", "kalam", 24, INKHEX), 110, 590, t=W(43, "quick", off=-0.2), how="wipe", d=0.6)
beat(W(43, "quick", off=-0.2), "D_swap", 43, "under skip card 2", "bare paper", "note: a quick fix needs no night train", zact="nod")
put(SK, ht("sk_more", "advanced models + complex tasks = more allowance", "kalam", 22, INKHEX), 1160, 330, t=W(44, "advanced", off=-0.2), how="wipe", d=0.7)
beat(W(44, "advanced", off=-0.2), "D_swap", 44, "under skip card 3", "bare paper", "note: advanced models and complex tasks use more allowance", zact="point")
put(SK, ht("sk_pred", "predictable > unpredictable credits", "kalam", 22, INKHEX), 1160, 590, t=W(45, "predictable", off=-0.2), how="wipe", d=0.6)
beat(W(45, "predictable", off=-0.2), "D_swap", 45, "under skip card 4", "bare paper", "note: predictable costs over unpredictable credit purchases", zact="point")
ZPLAN[SK] = dict(entry=(ZL, 705, "left"), moves=[(float(W(43, "small")) - 0.9, ZL + 20, 705, "left"), (float(W(44, "vague")) - 0.9, ZR, 705, "right"),
                                                 (float(W(45, "freight")) - 0.9, ZR + 20, 705, "right")])

# ================================================================ 17. 站 SIDE：另一面（P46–P48）
SI = "SIDE"
t_i0 = after(W(46, "other"), SI)
headline(SI, "si_title", "THE OTHER SIDE", t_i0, 90, 46, size=44, hl="OTHER")
beat(t_i0, "D_swap", 46, "top-left of the side station", "bare paper", "title THE OTHER SIDE", zact="point", sfx="page_turn")
OS3 = hcard("si_3x", 600, [("most people: no more waiting for resets", "ui", 19, "#1f1d1a"), ("GPT-6.3 Astra usage  x3  vs GPT-6.2 Astra", "ui", 21, "#1f1d1a"),
                            ("Plus &middot; Pro &middot; Business", "ui", 17, "#77716a"), ("keep chatting on Instant after the limit", "ui", 19, "#1f1d1a")],
            cap="OPENAI &middot; PARAPHRASED", tapes=(("sage", -24, -14, 112, -10),))
o3 = put(SI, OS3, 90, 170, t=W(46, "expects", off=-0.3), how="slide", d=0.45)
beat(W(46, "expects", off=-0.3), "D_swap", 46, "left side", "bare paper", "a paraphrased OpenAI card: most people won't wait more, Astra usage x3", zact="point", sfx="card_place")
ring(SI, row(o3, OS3, 1), W(46, "three"), 46, "Astra usage x3 line", "ringed in red", pad=(8, 4))
put(SI, ht("si_only", "Astra usage only, not the whole allowance", "kalam", 24, VERM), 110, 170 + OS3["ch"] + 20, t=W(46, "whole", off=-0.4), how="wipe", d=0.7)
beat(W(46, "whole", off=-0.4), "D_swap", 46, "under the card", "bare paper", "red note: Astra usage only, not the whole allowance", zact="point")
check(SI, row(o3, OS3, 3), W(46, "chatting"), 46, "Instant after the limit line", "a green tick")
cl8, _ = tclip(SI, "CL08", 90, 470, 950, W(47, "alarm", off=-0.2), 47, "lower band of the side station", W(47, "instant", off=-0.3),
               "the subscriber's line is circled: would welcome a shared allowance if it preserves capacity", out=W(48, "honest", off=-0.2))
put(SI, ht("si_narrow", "Instant chat is useful,<br>not a substitute for advanced reasoning", "kalam", 23, INKHEX), 1150, 200, t=W(47, "narrower", off=-0.2), how="wipe", d=0.8,
    out=W(48, "honest", off=-0.2))
beat(W(47, "narrower", off=-0.2), "D_swap", 47, "right side", "bare paper", "note: Instant is useful, not a substitute for advanced reasoning", zact="think")
_fk = W(48, "split")
# 3A 静帧验收：岔道原伸到 x1000 戳进小炸（站位 960±85）——收短到 770，小炸站在岔口与两张标签之间
rail(SI, [(160, 600), (330, 601), (480, 600)], t=plus(_fk, -0.1), dur=0.4, seed=81)
rail(SI, [(480, 600), (630, 522), (770, 490)], t=plus(_fk, 0.2), dur=0.4, seed=82)
rail(SI, [(480, 600), (630, 650), (770, 662)], t=plus(_fk, 0.3), dur=0.4, seed=83, color=MUSTARD)
beat(plus(_fk, -0.1), "B_spatial", 48, "lower band (clipping cleared)", "single track", "a fork splits the track in two", zact="point")
S1 = put(SI, ktag("si_short", "short + occasional: card is fine", 24, bg="#e3f0e6", color="#1f5a3a"), 1030, 450, t=W(48, "short", off=-0.2), how="pop", d=0.3)
check(SI, S1, W(48, "fine"), 48, "short + occasional branch", "a green tick")
S2 = put(SI, ktag("si_long", "long agent sessions: the route matters", 24, bg="#f4e6c8"), 1030, 630, t=W(48, "long", off=-0.2), how="pop", d=0.3)
beat(W(48, "short", off=-0.2), "D_swap", 48, "upper branch end", "bare paper", "tag: short and occasional, the card is fine", zact="point")
ring(SI, S2, W(48, "route"), 48, "long agent sessions branch", "ringed: that's when the route matters", pad=(8, 6))
ZPLAN[SI] = dict(entry=(ZR, 705, "left"), moves=[(float(W(47, "alarm")) - 0.9, ZC, 705, "left"), (float(_fk) - 0.9, ZR - 30, 705, "left")])

# ================================================================ 18. 站 DO：今天就做 + 全线点亮（P49–P51）
DO_ = "DO"
t_d0 = after(W(49, "remember"), DO_)
headline(DO_, "do_title", "DO THIS TODAY", t_d0, 90, 46, size=44, hl="TODAY")
beat(t_d0, "D_swap", 49, "top-left of the do station", "bare paper", "title DO THIS TODAY", zact="point", sfx="page_turn")
TODO = hcard("do_list", 620, [("1  Settings > Usage: what's left + reset", "kalam", 24, INKHEX), ("2  README diagnose prompt + runStreamed()", "kalam", 24, INKHEX),
                               ("3  log event.usage when the turn completes", "kalam", 24, INKHEX), ("next: gate + transfer (our route design)", "kalam", 22, "#6b665e")],
             bg="#fdf6dc", tapes=(("cream", 230, -18, 110, -3),))
td = put(DO_, TODO, 90, 160, t=W(49, "open", off=-0.3), how="slide", d=0.45, out=W(50, "before", off=-0.2))
beat(W(49, "open", off=-0.3), "D_swap", 49, "left side", "bare paper", "a three-step checklist card", zact="point", sfx="card_place")
for k, wd in enumerate(["reset", "runstreamed", "completes"]):
    check(DO_, row(td, TODO, k), W(49, wd), 49, f"checklist step {k + 1}", "a green hand tick", out=W(50, "before", off=-0.2))
underline(DO_, row(td, TODO, 3), W(49, "borrow"), 49, "next: gate + transfer", "underlined: borrowed README examples, our own route", color=NAVY, out=W(50, "before", off=-0.2))
QS = hcard("do_qs", 600, [("Is there a check that tells", "kalam", 25, INKHEX), ("a good attempt from a bad one?", "kalam", 25, INKHEX),
                           ("If the card empties tonight,", "kalam", 25, INKHEX), ("can you still verify tomorrow?", "kalam", 25, INKHEX)], cap="BEFORE YOU PRESS ENTER",
           tapes=(("kraft", 230, -16, 110, 6),))
qs = put(DO_, QS, 1080, 160, t=W(50, "ask", off=-0.3), how="slide", d=0.45, out=W(51, "back", off=-0.2))
beat(W(50, "ask", off=-0.3), "D_swap", 50, "right side", "bare paper", "a card with two questions before pressing Enter", zact="think", sfx="card_place")
ring(DO_, row(qs, QS, 1), W(50, "bad"), 50, "question 1", "ringed", pad=(8, 4), out=W(51, "back", off=-0.2))
ring(DO_, row(qs, QS, 3), W(50, "tomorrow"), 50, "question 2", "ringed", pad=(8, 4), out=W(51, "back", off=-0.2))
NO = put(DO_, hstamp("do_no", "NO? NOT YET", "#C0392B", 28, -5), 1100, 470, t=W(50, "no", off=-0.1), how="stamp", d=0.35, out=W(51, "back", off=-0.2))
beat(W(50, "no", off=-0.1), "A_state", 50, "question card", "unanswered", "stamped NO? NOT YET", zact="slap", sfx="stamp_hit", prio=3)
put(DO_, ht("do_add", "add the gate &middot; split the trip &middot; decide where you'll check", "kalam", 23, MOSS), 110, 470, t=W(50, "add", off=-0.2), how="wipe", d=0.9,
    out=W(51, "back", off=-0.2))
beat(W(50, "add", off=-0.2), "D_swap", 50, "lower left", "bare paper", "green note: add the gate, split the trip, decide where you'll check", zact="nod")
_bk = W(51, "back")
rail(DO_, [(120, 300), (330, 302), (590, 299), (800, 304), (1010, 300), (1370, 302), (1640, 299), (1700, 300)], t=plus(_bk, 0.1), dur=1.0, seed=91)
beat(plus(_bk, 0.1), "B_spatial", 51, "the do station (cards cleared)", "cards", "the whole subway line is drawn again across the page", zact="point")
for nm, col, x in STOPS:
    put(DO_, node(nm, col, False), x - 80, 269, t=plus(_bk, 0.6), how="fade", d=0.3)
_lit = [W(51, "fenced"), W(51, "meter"), W(51, "gate"), W(51, "transfer"), W(51, "freight")]
for (nm, col, x), tk in zip(STOPS, _lit):
    put(DO_, node(nm, col, True), x - 80, 269, t=plus(tk, -0.1), how="pop", d=0.3)
    beat(plus(tk, -0.1), "A_state", 51, f"{nm.title()} on the final line", "faint outline", f"{nm.title()} lights as it is named", zact="point")
NT3 = train("do_train", "NIGHT TRAIN", NAVY, 260)
dt = put(DO_, NT3, 120, 170, t=W(51, "night", off=-0.1), how="slidex", d=0.4)
dt["translateX"] = keys((float(W(51, "night")) - 0.1, 90.0), (float(W(51, "night")) + 0.3, 0.0), (float(W(51, "leaves")), 0.0), (float(W(51, "freight")) + 1.2, 1300.0))
beat(W(51, "leaves"), "B_spatial", 51, "night train above the line", "at the depot", "it rolls along the line past all five stops", zact="point", sfx="card_slide")
put(DO_, ht("do_read", "read back the logged turns &middot; check Settings > Usage", "kalam", 23, INKHEX), 110, 400, t=W(51, "read", off=-0.2), how="wipe", d=0.8)
beat(W(51, "read", off=-0.2), "D_swap", 51, "under the line", "bare paper", "note: read back the logged turns, check Settings > Usage", zact="point")
FIN = headline(DO_, "do_fin", "DECIDE WHERE IT STOPS", W(51, "decide", 1, off=-0.2) if len([w for w in P[51] if norm(w["text"]) == "decide"]) == 1 else W(51, "decide", 2, off=-0.2),
               110, 500, size=46, hl="STOPS")
beat(W(51, "stops", off=-0.3), "D_swap", 51, "lower left", "bare paper", "marker: DECIDE WHERE IT STOPS", zact="cheer")
ring(DO_, FIN, W(51, "verify", 2), 51, "DECIDE WHERE IT STOPS", "ringed in red as the last words land", pad=(16, 8), sw=5)
ZPLAN[DO_] = dict(entry=(ZR, 705, "right"), moves=[(float(W(50, "ask")) - 0.9, ZR - 120, 705, "right"), (float(W(50, "add")) - 0.9, ZL, 705, "left"),
                                                   (float(_bk) + 0.3, ZR - 40, 705, "left"), (float(W(51, "read")) - 0.9, ZL, 705, "left")])


# ---------------------------------------------------------------- 18b. 补拍：口播里点到的地方再落一笔（保证每 10 秒窗都有 A/B）
def find(st, prefix):
    return next(e for e in STATIONS[st]["elements"] if e["id"].startswith(prefix + "-"))


_tok = find(ME, "me_tok")
pen(ME, arrow_pts([(1196, 300), (1080, 330), (1046, 340)], head=13, seed=131), plus(W(23, "tokens", off=-0.1), 0.75), 0.45, color=TEAL, sw=4, out=W(24, "illustration", off=-0.3))
beat(plus(W(23, "tokens", off=-0.1), 0.75), "B_spatial", 23, "code clipping and the red tokens note", "apart", "a teal arrow ties turn.completed in the code to the note", zact="point")
ring(ME, _tok, W(23, "log"), 23, "'log usage per turn' note", "ringed in red", pad=(8, 6), out=W(24, "illustration", off=-0.3))
_stp = find(TR, "tr_stop")
check(TR, _stp, W(33, "stop"), 33, "'a place to stop'", "a green hand tick")
_dt = find(TR, "tr_diag")
ring(TR, _dt, W(34, "waits"), 34, "DIAGNOSE train", "ringed in navy: it waits at the platform", color=NAVY, pad=(10, 8), sw=3.6)
_fc = find(FR, "fr_card")
ring(FR, row(_fc, FC, 0), W(36, "codex_api_key"), 36, "CODEX_API_KEY row", "ringed in red", pad=(8, 4), out=W(37, "what", off=-0.2))
_env = find(FR, "fr_env")
pen(FR, arrow_pts([(680, 300), (900, 260), (1170, 230)], head=15, seed=132), W(36, "separate"), 0.5, color=BROWN, sw=4.5, out=W(37, "what", off=-0.2))
beat(W(36, "separate"), "B_spatial", 36, "env code card and freight card", "apart", "a brown arrow moves the key out to its own freight card", zact="point")
underline(FR, find(FR, "fr_40"), W(37, "before"), 37, "'1M output = $40'", "underlined twice in red: before any input", out=W(38, "github", off=-0.2))
_c1, _c2, _c4 = find(SK, "sk_c0"), find(SK, "sk_c1"), find(SK, "sk_c3")
_C1, _C2, _C4 = ASSETS["sk_c0"], ASSETS["sk_c1"], ASSETS["sk_c3"]
ring(SK, row(_c1, _C1, 1), W(42, "bad"), 42, "'a test that tells good from bad'", "ringed: no such test here", pad=(8, 4))
_wr = kal(SK, "sk_wont", "test won't run -> Astra digs in on its own", W(42, "wont", off=-0.2), 640, 210, size=22, color=INKHEX)
beat(W(42, "wont", off=-0.2), "D_swap", 42, "right of skip card 1", "bare paper", "note: test won't run, Astra digs in on its own", zact="think")
underline(SK, _wr, W(42, "investigate"), 42, "'Astra digs in'", "underlined in grey-blue", color=NAVY, frac=(0.36, 0.62))
underline(SK, _wr, W(42, "own"), 42, "'on its own'", "underlined in red", frac=(0.62, 1.0))
underline(SK, row(_c2, _C2, 1), W(43, "highest"), 43, "'best score'", "underlined in green", color=MOSS, frac=(0.0, 0.62))
underline(SK, row(_c2, _C2, 1), W(43, "lowest"), 43, "'lowest cost'", "underlined in green", color=MOSS, frac=(0.62, 1.0), dy=10)
ring(SK, row(_c4, _C4, 1), W(45, "token"), 45, "'not a fix for an empty card'", "ringed: paid per token", pad=(8, 4))
underline(SK, find(SK, "sk_pred"), W(45, "add-on"), 45, "'predictable > unpredictable credits'", "underlined: a fixed add-on preferred", color=WARM)
ring(SK, row(_c4, _C4, 0), W(45, "surprise"), 45, "'surprise API bill'", "ringed in thick red", pad=(10, 6), sw=5)
_o3 = find(SI, "si_3x")
underline(SI, row(_o3, OS3, 0), W(46, "reset"), 46, "'no more waiting for resets'", "underlined in green", color=MOSS)
_nw = find(SI, "si_narrow")
_rc = kal(SI, "si_costs", "long-running agents have real costs", W(47, "recognized", off=-0.2), 1150, 120, size=23, color=INKHEX, out=W(48, "honest", off=-0.2))
beat(W(47, "recognized", off=-0.2), "D_swap", 47, "above the right note", "bare paper", "note: long-running agents have real costs", zact="nod")
underline(SI, _rc, W(47, "costs"), 47, "'real costs'", "underlined in red", frac=(0.62, 1.0), out=W(48, "honest", off=-0.2))
underline(DO_, row(td, TODO, 0), W(49, "usage"), 49, "step 1 Settings > Usage", "underlined in red as it is said", out=W(50, "before", off=-0.2))


# ---------------------------------------------------------------- 19. 小炸走位与镜头
SAMPLE_SECONDS = 41.0
# manual-fix-1：拉远提前 0.5 s 起步、2.0 s 收为 1.4 s（片尾接入时刻不变），片尾虚化前留约 1.4 s 清晰全景
PANO_T0, PANO_T1 = round(SPEECH_END - 0.2, 3), round(SPEECH_END + 1.2, 3)
OUTRO_AT = round(SPEECH_END + 2.5, 3)
BODY_DUR = OUTRO_AT
cam = []


def ckey(t, x, y, s):
    cam.append(dict(t=round(t, 4), x=round(x, 2), y=round(y, 2), scale=round(s, 4), ease="linear"))


def move_cam(t0, t1, x, y, s, steps=36):
    q = cam[-1]
    if round(t0, 4) > q["t"]:
        ckey(t0, q["x"], q["y"], q["scale"])
    for j in range(1, steps + 1):
        u = j / steps
        k = u * u * (3 - 2 * u)
        ckey(t0 + (t1 - t0) * u, q["x"] + k * (x - q["x"]), q["y"] + k * (y - q["y"]), q["scale"] + k * (s - q["scale"]))


# OPEN（0–41 s）：近景终端 + 共享卡 → 推近卡（月牙章）→ 拉回 → 沿铁轨横移到数据卡 → 推近横条 → 拉回 → 沿轨走向 MAP
# 小炸：先面向左贴终端（手尖碰终端右缘），5.2 s 迈到卡旁面向右（手尖碰卡左缘），16.3 s 惊讶退半步，18.3 s 沿轨右走带镜，
# 28.3 s 贴近数据条指读，35.95 s 提前 1.1 s 迈步让出右侧（EXTRA TIME 便签 37.0 s 落纸），面向共享卡看它再掉红，39.95 s 走向 5 站线路。
Z_T, Z_C, Z_B, Z_G, Z_D, Z_S = 1170, 1275, 1200, 2140, 2150, 1885
_w1 = (5.2, 5.7)
_sur = (float(t_drain) - 0.05, float(t_drain) + 0.6)
_back = (_sur[1], _sur[1] + 0.6)
_go = (17.55, 20.0)
_near = (float(t_on) - 0.65, float(t_on) - 0.1)
_aside = (35.95, 36.85)
_oops = (float(t_along) + 0.1, float(t_allow2) - 0.15)
ckey(0.0, 960, 440, 1.21)
move_cam(float(t_put) - 0.35, float(t_put) + 0.65, 1060, 452, 1.25)
move_cam(_back[0], _go[0], 960, 440, 1.21)
move_cam(_go[0] + 0.1, _go[1], *OPEN_CAM2)
move_cam(_near[0], _near[1] + 0.4, 2340, 450, 1.18)
move_cam(_aside[0], _aside[1] + 0.2, *OPEN_CAM2)
zpath = [(0.0, Z_T, 705), (_w1[0], Z_T, 705), (_w1[1], Z_C, 705, "linear"), (_back[0], Z_C, 705), (_back[1], Z_B, 705, "linear"),
         (_go[0], Z_B, 705), (_go[1], Z_G, 705, "linear"), (_near[0], Z_G, 705), (_near[1], Z_D, 705, "linear"),
         (_aside[0], Z_D, 705), (_aside[1], Z_S, 705, "linear")]
zacts = [(_w1[0], _w1[1], "walk", "right", "right"), (_sur[0], _sur[1], "surprise", "right", "right"), (_back[0], _back[1], "walk", "left", "right"),
         (_go[0], _go[1], "walk", "right", "right"), (_near[0], _near[1], "walk", "right", "right"), (_aside[0], _aside[1], "walk", "left", "left"),
         (_oops[0], _oops[1], "oops", "left", "left"),
         (0.0, _w1[0], "point", "left", "left"), (_w1[1], float(t_chatgpt) - 0.2, "point", "right", "right"),
         (float(t_chatgpt) - 0.2, float(t_shared) - 0.3, "talk", "right", "right"), (float(t_shared) - 0.3, _sur[0], "point", "right", "right"),
         (_go[1], float(t_gpt) - 0.2, "talk", "right", "right"), (float(t_gpt) - 0.2, _near[0], "point_buttons", "right", "right"),
         (_near[1], float(t_785) - 0.4, "point_buttons", "right", "right"), (float(t_785) - 0.4, float(t_785) + 1.4, "nod", "right", "right"),
         (float(t_785) + 1.4, _aside[0], "point_buttons", "right", "right"), (_aside[1], _oops[0], "point", "left", "left")]
OPEN_FACE = [(0.0, "left"), (_w1[0], "right"), (_back[0], "left"), (_back[1], "right"), (_aside[0], "left")]
ZPLAN["MAP"] = dict(entry=(ZL, 705, "left"), moves=[(float(t_sw) - 1.0, ZC, 705, "right"), (float(W(3, "wont")) - 1.0, ZC + 30, 705, "left")])
ZEXTRA = [(float(W(9, "catch")) - 0.1, float(W(9, "catch")) + 0.9, "surprise", "right"),
          (float(W(19, "fenced")) + 1.3, float(W(19, "fenced")) + 2.4, "cheer", "left"),
          (float(W(28, "red")) + 0.2, float(W(28, "red")) + 1.2, "oops", "right"),
          (float(W(41, "skip")) - 0.1, float(W(41, "skip")) + 1.2, "shrug", "left"),
          (float(W(51, "verify", 2)) + 0.3, float(W(51, "verify", 2)) + 1.6, "cheer", "left"),
          # 3A：超过 8 s 没有新拍点的段落，小炸补一个小动作，不让画面死停
          (252.0, 253.3, "think", "left"), (507.4, 508.8, "talk", "right"), (661.2, 662.6, "talk", "right"),
          (777.0, 778.3, "nod", "right"), (822.4, 823.8, "talk", "left"), (342.4, 343.7, "point", "left")]
ZWALK = 390.0
FACE = []


def zhold(t):
    if round(t, 3) > zpath[-1][0]:
        zpath.append((round(t, 3), zpath[-1][1], zpath[-1][2]))


for t0, t1, a, b in walks:
    bx2, by2 = ORG[b]
    move_cam(t0, t1, bx2 + CX, by2 + CY, CS)
    ex, ey, ef = ZPLAN[b]["entry"]
    px = zpath[-1][1]
    zhold(t0)
    zpath.append((round(t1, 3), bx2 + ex, by2 + ey, "linear"))
    zacts.append((t0, t1, "walk", "right" if bx2 + ex >= px else "left", ef))
    FACE.append((t1, ef))
    for ts, x, y, f in ZPLAN[b]["moves"]:
        (px, py), (nx, ny) = zpath[-1][1:3], (bx2 + x, by2 + y)
        te = ts + max(0.5, math.hypot(nx - px, ny - py) / ZWALK)
        assert ts > zpath[-1][0], (b, ts, zpath[-1][0])
        zhold(ts)
        zpath.append((round(te, 3), nx, ny, "linear"))
        zacts.append((ts, te, "walk", "right" if nx >= px else "left", f))
        FACE.append((te, f))
for t0, t1, a, f in ZEXTRA:
    zacts.append((t0, t1, a, f, f))
assert all(p[0] < q[0] for p, q in zip(zpath, zpath[1:])), "小炸路径时刻必须递增"


def face_at(t):
    f = "left"
    for tf, ff in OPEN_FACE + FACE:
        if tf <= t + 1e-6:
            f = ff
    return f


# 纸面外扩：整张桌子四周多铺 MARGIN 像素纸纹，任何推拉都不露画布外的底色
MARGIN = 160
# 纵向：画布按 16:9 取高（6300），三行站点只有 2940 高——整桌纵向居中，收尾全景和片尾虚化背景不再头重脚轻（3A 静帧验收）
_CH_ALL = math.ceil((10680 + 200 + 2 * MARGIN) * 9 / 16)
MARGIN_Y = (_CH_ALL - 2940) // 2
for _st in STATIONS.values():
    _st["region"]["x"] += MARGIN
    _st["region"]["y"] += MARGIN_Y
for _k in cam:
    _k["x"] = round(_k["x"] + MARGIN, 2)
    _k["y"] = round(_k["y"] + MARGIN_Y, 2)
zpath = [(p[0], p[1] + MARGIN, p[2] + MARGIN_Y, *p[3:]) for p in zpath]
# 小炸沿轨从卡后面走过（Leo 3A）：卡与卡面批注复制到高于小炸（z30）的前景层，只在穿行窗口显示；
# 卡下沿到脚底之间再垫一块与桌面纸纹逐像素对齐的纸片，过卡时不露「只剩两只脚」。
def zig_x(t):
    for p0, p1 in zip(zpath, zpath[1:]):
        if p0[0] <= t <= p1[0]:
            u = (t - p0[0]) / max(1e-9, p1[0] - p0[0]) if len(p1) > 3 else 0.0
            return p0[1] + u * (p1[1] - p0[1])
    return zpath[-1][1]


def zig_window(x0, x1, t0, t1, half=105.0, lead=0.15):
    """小炸身体（脚位 ±half）与世界 x 区间 [x0, x1] 有交集的时段，前后各留 lead 秒。"""
    ts = [round(t0 + k * 0.01, 2) for k in range(int((t1 - t0) / 0.01) + 1)]
    hit = [t for t in ts if zig_x(t) + half > x0 and zig_x(t) - half < x1]
    return (round(hit[0] - lead, 2), round(hit[-1] + lead, 2))


_PAPER_IMG = None


def paper_patch(name, wx, wy, w, h):
    """从桌面纸纹 graphPaper（1440x960 平铺）按世界坐标裁一块，贴上去与桌面严丝合缝。"""
    global _PAPER_IMG
    from PIL import Image
    if _PAPER_IMG is None:
        _PAPER_IMG = Image.open(OUT / "graphPaper.png" if (OUT / "graphPaper.png").exists() else EP12_ASSETS / "graphPaper.png").convert("RGB")
    tw, th = _PAPER_IMG.size
    out = Image.new("RGB", (int(w), int(h)))
    for yy in range(int(h)):
        sy = int(wy + yy) % th
        row = _PAPER_IMG.crop((0, sy, tw, sy + 1))
        x = 0
        while x < w:
            sx = int(wx + x) % tw
            seg = min(int(w) - x, tw - sx)
            out.paste(row.crop((sx, 0, sx + seg, 1)), (x, yy))
            x += seg
    out.save(OUT / f"{name}.png")
    return dict(type="image", id=f"{name}-mask", src=A + f"{name}.png", x=round(wx, 1), y=round(wy, 1), width=int(w), height=int(h), rotate=0.0)


def front_copies(els, win):
    res = []
    for _e in els:
        _c = copy.deepcopy(_e)
        _c.pop("_box", None)
        wins = []
        for w in _c.get("show", [{}]):
            f, to = max(w.get("from", 0.0), win[0]), min(w.get("to", 1e9), win[1])
            if f < to:
                wins.append({"from": f, "to": to})
        if not wins:
            continue
        _c["id"] = _c["id"] + "-front"
        _c["x"] = round(_c["x"] + MARGIN, 1)
        _c["y"] = round(_c["y"] + MARGIN_Y, 1)
        _c["show"] = wins
        res.append(_c)
    return res


_M, _MY = MARGIN, MARGIN_Y
# 共享卡：17–20 s 过卡
FRONT_WIN = zig_window(SCX + _M - 10, SCX + SCW + _M + 10, _back[1] + 0.01, 21.0)
_m1 = paper_patch("op_card_floor", SCX + 17 + _M, SC_BOT - 8 + _MY, SCW - 20, 722 - (SC_BOT - 8))
_m1["show"] = [{"from": FRONT_WIN[0], "to": FRONT_WIN[1]}]
_front = [_m1] + front_copies((card_el, red_el, spent_el, pool_el, plans_pen, moon_el, mring_pen), FRONT_WIN)
# 评测卡：40.5 s 后离场沿轨走向 5 站线路，从评测卡后面过
DATA_WIN = zig_window(DCX + _M - 10, DCX + DCW + _M + 70, float(MAP_T0), float(MAP_T0) + 8.0)
_m2 = paper_patch("op_data_floor", DCX + 8 + _M, DCY + DCH - 8 + _MY, DCW + 32, 722 - (DCY + DCH - 8))
_m2["show"] = [{"from": DATA_WIN[0], "to": DATA_WIN[1]}]
_dbox = (DCX - 10, DCY - 60, DCX + DCW + 80, DCY + DCH + 90)
_dels = [e for e in STATIONS[OP]["elements"]
         if e["x"] < _dbox[2] and e["x"] + e.get("width", 0) > _dbox[0] and e["y"] < _dbox[3] and e["y"] + e.get("height", 0) > _dbox[1]]
_front += [_m2] + front_copies(_dels, DATA_WIN)
print(f"前景层：共享卡 {FRONT_WIN}，评测卡 {DATA_WIN}，复制 {len(_front)} 个元素", file=sys.stderr)


# 其余各站：小炸换站行走时从卡片/文字前经过的片刻，把被经过的元素（连同叠在它上面的批注）临时提到小炸前面，0 挡字
def zig_xy(t):
    for p0, p1 in zip(zpath, zpath[1:]):
        if p0[0] <= t <= p1[0]:
            u = (t - p0[0]) / max(1e-9, p1[0] - p0[0]) if len(p1) > 3 else 0.0
            return p0[1] + u * (p1[1] - p0[1]), p0[2] + u * (p1[2] - p0[2])
    return zpath[-1][1], zpath[-1][2]


_WALKS = sorted((w0, w1) for w0, w1, a_, *_ in zacts if a_ == "walk")
_ZS = []
for w0, w1 in _WALKS:
    k = 0
    while w0 + k * 0.04 <= w1:
        tt = round(w0 + k * 0.04, 3)
        _ZS.append((tt, *zig_xy(tt)))
        k += 1


def _vis_iv(e):
    f = min((w.get("from", 0.0) for w in e.get("show", [{}])), default=0.0)
    to = 1e9
    op = e.get("opacity")
    if isinstance(op, dict) and op["keys"][-1]["v"] == 0:
        to = op["keys"][-1]["t"]
    return f, to


_walk_front = []
_exit_fades, _exit_log = {}, []
EXIT_FADE = {GA, TR, SI}          # 只改复审点名的三次离站（444.5 / 524 / 751 s），其余已验收的穿行保持原样
for _sk, _st in STATIONS.items():
    if _sk == OP:
        continue
    rx, ry = _st["region"]["x"], _st["region"]["y"]
    els_ = _st["elements"]
    for i_, e in enumerate(els_):
        if e["type"] != "image" or "tape" in e["id"]:
            continue
        x0, y0 = rx + e["x"] + 10, ry + e["y"] + 10
        x1, y1 = x0 + e["width"] - 20, y0 + e["height"] - 20
        f, to = _vis_iv(e)
        hits = [tt for tt, zx_, zy_ in _ZS if f <= tt <= to and min(zx_ + 85, x1) - max(zx_ - 85, x0) > 20 and min(zy_, y1) - max(zy_ - 330, y0) > 20]
        if _sk in EXIT_FADE:     # 离站淡出用宽判定：细长的代码条（如 run(prompt…)）只擦过脸也算
            hits = sorted(set(hits) | {tt for tt, zx_, zy_ in _ZS if f <= tt <= to and min(zx_ + 95, x1 + 10) - max(zx_ - 95, x0 - 10) > 0
                                       and min(zy_, y1 + 10) - max(zy_ - 345, y0 - 10) > 0 and any(a0 - 0.2 <= tt <= a1 for a0, a1, sa, _ in walks if sa == _sk)})
        if not hits:
            continue
        wins, g0, g1 = [], hits[0], hits[0]
        for tt in hits[1:]:
            if tt - g1 > 0.2:
                wins.append((g0, g1)); g0 = tt
            g1 = tt
        wins.append((g0, g1))
        lx0, ly0, lx1, ly1 = e["x"], e["y"], e["x"] + e["width"], e["y"] + e["height"]
        group = [e] + [o for o in els_[i_ + 1:] if o["x"] < lx1 and o["x"] + o.get("width", 0) > lx0 and o["y"] < ly1 and o["y"] + o.get("height", 0) > ly0]
        # manual-fix-1：离站行走不再把旧站卡片复制到小炸前面（卡切头顶、脸挡字、红线绿条穿身）——
        # 小炸走到之前旧站被经过的卡片连同批注先淡出，镜头到新站后（旧站已出画）再恢复，收尾全景仍是整桌
        keep = []
        for w0, w1 in wins:
            dep = [(a0, a1) for a0, a1, sa, sb in walks if sa == _sk and sa in EXIT_FADE and a0 - 0.2 <= w0 <= a1]
            if not dep:
                keep.append((w0, w1))
                continue
            a0, a1 = dep[0]
            f0 = max(a0 - 0.6, w0 - 0.6)
            for o in group:
                _exit_fades.setdefault(id(o), (o, []))[1].append((round(f0, 3), round(f0 + 0.4, 3), round(a1 + 0.3, 3), round(a1 + 0.6, 3)))
        wins = keep
        for w0, w1 in wins:
            for o in group:
                c_ = copy.deepcopy(o)
                c_.pop("_box", None)
                c_["x"], c_["y"] = round(rx + o["x"], 1), round(ry + o["y"], 1)
                ws = []
                for w in c_.get("show", [{}]):
                    ff, tt2 = max(w.get("from", 0.0), w0 - 0.15), min(w.get("to", 1e9), w1 + 0.15)
                    if ff < tt2:
                        ws.append({"from": round(ff, 3), "to": round(tt2, 3)})
                if not ws:
                    continue
                c_["show"] = ws
                c_["id"] = f"{o['id']}-wf{len(_walk_front)}"
                _walk_front.append(c_)
print(f"换站行走前景复制 {len(_walk_front)} 个元素", file=sys.stderr)


def _op_at(o, t):
    op = o.get("opacity")
    if not isinstance(op, dict):
        return 1.0
    ks = op["keys"]
    if t <= ks[0]["t"]:
        return ks[0]["v"]
    for k0, k1 in zip(ks, ks[1:]):
        if k0["t"] <= t <= k1["t"]:
            return k0["v"] + (t - k0["t"]) / max(1e-9, k1["t"] - k0["t"]) * (k1["v"] - k0["v"])
    return ks[-1]["v"]


# 淡出后原件保持隐藏；收尾全景起拉（小炸行走中）时由一份放在小炸下层（z1）的复制件恢复，全景仍是整桌。
# 不在中途「无人触发地」淡回（规则 3：内容由小炸动作触发显现）
_restore = []
for o, fades in _exit_fades.values():
    f0, f1, _b0, _b1 = min(fades)
    v = _op_at(o, f0)
    if v <= 0.0:
        continue
    c_ = copy.deepcopy(o)
    c_.pop("_box", None)
    old = o["opacity"]["keys"] if isinstance(o.get("opacity"), dict) else [dict(t=0.0, v=1.0, ease="linear")]
    o["opacity"] = dict(keys=[k for k in old if k["t"] < f0] + [dict(t=f0, v=round(v, 4), ease="linear"), dict(t=f1, v=0.0, ease="linear")])
    _exit_log.append((o["id"], f0))
    rx, ry = next((st_["region"]["x"], st_["region"]["y"]) for st_ in STATIONS.values() if any(e_ is o for e_ in st_["elements"]))
    c_["x"], c_["y"] = round(rx + o["x"], 1), round(ry + o["y"], 1)
    c_["show"] = [{"from": round(PANO_T0 + 0.05, 3)}]
    c_["id"] = f"{o['id']}-pano"
    _restore.append(c_)
print(f"离站淡出 {len(_exit_log)} 个元素（全景恢复 {len(_restore)} 个）：" + "，".join(f"{i}@{a:.2f}" for i, a in _exit_log), file=sys.stderr)
DECOR = [dict(id="pano_restore", z=1, elements=_restore), dict(id="open_card_front", z=40, elements=_front), dict(id="walk_front", z=40, elements=_walk_front)]
CW = 10680 + 200 + 2 * MARGIN
CHh = math.ceil(CW * 9 / 16)
PX_ = (CW / 2, CHh / 2, round(1920 / CW * 1.002, 5))   # 略大于整桌，全景也不露画布外底色
move_cam(PANO_T0, PANO_T1, *PX_)
ckey(BODY_DUR, *PX_)
_zx, _zy = zpath[-1][1], zpath[-1][2]
zpath.append((PANO_T0, _zx, _zy))
zpath.append((round(PANO_T0 + 1.0, 3), _zx + 330, _zy, "linear"))
zpath.append((BODY_DUR, _zx + 330, _zy))
zacts.append((PANO_T0, PANO_T0 + 1.0, "walk", "right", "left"))
ev = sorted((t, a) for t, a in ZEV if t >= 0)
segs = []
last = -9.0
for t, a in ev:
    if any(w0 - 0.3 <= t <= w1 + 0.2 for w0, w1, *_ in zacts):
        continue
    if t - last < 0.8:
        continue
    segs.append((max(0.0, t), a, face_at(t)))
    last = t
for w0, w1, a, f, f_after in zacts:
    segs.append((w0, a, f))
    segs.append((w1, "present", f_after))
segs.sort()
if segs[0][0] > 0:
    segs.insert(0, (0.0, "point", "left"))
dedup = []
for s in segs:
    if dedup and abs(s[0] - dedup[-1][0]) < 1e-6:
        dedup[-1] = s if s[1] in ("walk", "surprise", "oops") or dedup[-1][1] == "present" else dedup[-1]
        continue
    dedup.append(s)
dedup = [d_ for d_, n_ in zip(dedup, dedup[1:] + [(BODY_DUR, None, None)]) if n_[0] - d_[0] > 0.05]
zig_actions = [(s, e, a, f) for (s, a, f), (e, _, _) in zip(dedup, dedup[1:] + [(BODY_DUR, None, None)])]
Z = zig(zpath, zig_actions)

# ---------------------------------------------------------------- 20. 音效与音频
for nm in ("stamp_hit", "page_turn", "card_slide", "pencil", "card_place"):
    if not (OUT / f"{nm}.wav").exists():
        shutil.copyfile(EP12_ASSETS / f"{nm}.wav", OUT / f"{nm}.wav")
for t0, t1, a, b in walks:
    SFX.append((t0 + 0.3, "page_turn", 2))
sfx = []
for t, nm, pr in sorted(SFX, key=lambda x: (-x[2], x[0])):
    minute = int(t // 60)
    in_min = [s for s in sfx if int(s["at"] // 60) == minute]
    if len(in_min) >= 5 or any(abs(s["at"] - t) < 2.0 for s in sfx):
        continue
    sfx.append(dict(src=A + f"{nm}.wav", at=round(t, 3), volume=1.0))
sfx.sort(key=lambda s: s["at"])
# manual-fix-1：runs/voiceover.wav 随 Attempt #1 锁定；断词修复后的母带由 录音/finalize.py（FINALIZE_KEEP_RUN=1）
# 直接写在 NARR，整片以它为准，不再用锁定副本回盖。NARR 里没有母带时才从 runs 取。
voice_src = RUN / "voiceover.wav"
voice_dst = NARR / "voice-master.wav"
if not voice_dst.exists():
    shutil.copyfile(voice_src, voice_dst)
audio = [dict(src=f"episodes/{SLUG}/narration/voice-master.wav", at=0.0, end=BODY_DUR, **{"from": 0.0})]

# ---------------------------------------------------------------- 21. 纸面与数据
if not (OUT / "graphPaper.png").exists():
    shutil.copyfile(EP12_ASSETS / "graphPaper.png", OUT / "graphPaper.png")
_fresh = hk.flush()
print(f"HTML 素材 {len(hk.JOBS)} 张（本次重渲 {_fresh} 张）", file=sys.stderr)
for st in STATIONS.values():
    for e in st["elements"]:
        e.pop("_box", None)
layout = dict(version=1, decor=DECOR,
              canvas=dict(width=CW, height=CHh, color="paper", paper=dict(src=A + "graphPaper.png", tile=dict(width=1440, height=960))),
              stations=[STATIONS[k] for k in ROUTE_ORDER])
route = dict(version=1, duration=BODY_DUR, frame=dict(width=1920, height=1080), camera=dict(keys=cam), zig=Z, audio=audio, sfx=sfx)
captions = load(DATA / "captions.json")
_cues = []
for _c in captions["sentences"]:
    for _j in range(0, len(_c["lines"]), 2):
        _ls = _c["lines"][_j:_j + 2]
        _cues.append(dict(start=_ls[0][0]["start"], end=_ls[-1][-1]["end"], lines=_ls))
captions = dict(captions, sentences=_cues)
if TMP.exists():
    shutil.rmtree(TMP)
(TMP / "body").mkdir(parents=True)
write(TMP / "body/layout.json", layout)
write(TMP / "body/route.json", route)
write(TMP / "body/words.json", captions)
subprocess.run(["npm", "run", "--silent", "outro", "--", "--data", str(TMP / "body"), "--outro", str(CH / "outro/outro.json"),
                "--at", f"{OUTRO_AT:.3f}", "--out", str(TMP / "film"), "--audio-src", OUTRO_AUDIO],
               cwd=str(STAGE), env={**os.environ, "RAYCHUI_MEDIA_ROOT": str(MEDIA)}, check=True)
for nm in ("layout.json", "route.json", "words.json"):
    shutil.copyfile(TMP / "film" / nm, DATA / nm)
shutil.rmtree(TMP)
film_route = load(DATA / "route.json")
assert film_route["audio"][-1]["src"] == OUTRO_AUDIO, film_route["audio"][-1]
DUR = film_route["duration"]

# 素材根 data/assets：episodes/<slug> 等指向大文件库；outro/ 是真目录（本期对齐片尾 outro-matched.wav），其余片尾件逐个链接
assets_root = DATA / "assets"
(assets_root / "episodes").mkdir(parents=True, exist_ok=True)


def _srcs(o):
    if isinstance(o, dict):
        for k, v in o.items():
            if k in ("src", "off", "on") and isinstance(v, str):
                yield v
            else:
                yield from _srcs(v)
    elif isinstance(o, list):
        for v in o:
            yield from _srcs(v)


tops = sorted({s.split("/")[0] for s in list(_srcs(film_route)) + list(_srcs(load(DATA / "layout.json"))) if not s.startswith("@")} - {"episodes", "outro"})
links = [(assets_root / "episodes" / SLUG, MEDIA / "episodes" / SLUG)] + [(assets_root / t, MEDIA / t) for t in tops]
links += [(assets_root / "outro" / p.name, MAIN_MEDIA / "outro" / p.name) for p in (MAIN_MEDIA / "outro").iterdir() if p.name != "outro-matched.wav"]
assert (assets_root / OUTRO_AUDIO).is_file() and not (assets_root / OUTRO_AUDIO).is_symlink()
for link, target in links:
    if link.is_symlink() or link.exists():
        if link.is_symlink() and Path(os.readlink(link)) == target:
            continue
        assert link.is_symlink(), f"拒绝覆盖真文件 {link}"
        link.unlink()
    link.symlink_to(target)

fr = film_route.get("front", {})
for item in fr.get("buttons", {}).get("items", []):
    if "at" in item:
        BEATS.append(dict(id="", para="OUTRO", start_sec=round(item["at"], 3), end_sec=round(min(item["at"] + 0.5, DUR), 3),
                          trigger=f"outro:{item['id']}", target=f"{item['id']} button in the channel outro", before_state="button off",
                          after_state="button switches on with a burst", change_class_expected="A_state",
                          mute_reading="EXEMPT: fixed channel outro; Zig jumps to the foreground and presses like / share / subscribe."))

# ---------------------------------------------------------------- 22. 分镜 storyboard.json
for t0, t1, a, b in walks:
    BEATS.append(dict(id="", para="WALK", start_sec=round(t0, 3), end_sec=round(t1, 3), trigger=f"walk:{a}->{b}",
                      target=f"camera follows Zig along the rail from {a} to {b}", before_state=f"view on {a}", after_state=f"view on {b}",
                      change_class_expected="C_pan", mute_reading="Zig walks the rail and the camera follows to the next stop."))
BEATS.append(dict(id="", para="WALK", start_sec=_go[0], end_sec=_go[1], trigger="P01:tomorrows-0.57", target="camera follows Zig along the rail inside OPEN",
                  before_state="view on terminal and shared card", after_state="view on the OpenAI data card next to the shared card",
                  change_class_expected="C_pan", mute_reading=SECTION[2]))
BEATS.append(dict(id="", para="PANO", start_sec=PANO_T0, end_sec=PANO_T1, trigger="P51:$+0.30", target="whole desk",
                  before_state="view on the DO station", after_state="camera pulls out to the whole desk and every stop",
                  change_class_expected="C_pan", mute_reading="Pull-out to the full desk before the fixed outro."))
BEATS.sort(key=lambda b: (b["start_sec"], b["para"]))
for i, b in enumerate(BEATS, 1):
    b["id"] = f"B{i:03d}"
    b["end_sec"] = round(min(b["end_sec"], DUR), 3)
board = dict(
    schema="studio_b.storyboard.v1", episode_slug=SLUG, revision=REV, ticket=201,
    visual_device=dict(category="tool", device="workflow_map_terminal", variant="subway_map",
                       opening_layout="modern terminal x magazine data card x journal collage on one rail: a dark macOS Codex terminal (HTML/CSS, Illustration, persistent mode running) on kraft with official tape is linked by a thick hand-drawn rail to a SHARED POOL transit card (Plus / Pro / Business, ChatGPT + Codex); Codex and ChatGPT pipes drain one allowance meter, a NIGHT RUN moon stamp drops it into red; Zig walks the rail to an OpenAI evaluation card where 24h lands and the bar grows from 67.3% to 78.5%, EXTRA TIME: REAL is ticked and the rail runs on to the 5-stop line",
                       art_rules="terminals, settings panels, data and transit cards, stickies, stop signs and display type are HTML/CSS rendered at 2x by headless Chrome (no PIL-drawn UI or colour blocks); web evidence only as the 8 B5 clippings CL01-CL08; white torn paper, kraft underlays, official paper/tape and lower-right contact shadows; two font layers: native -apple-system / SF Mono inside terminals, UI cards and clippings, Permanent Marker + #FFD23F swipe for display titles and impact numbers, Kalam 700 for notes, stickies and source tags, Caveat captions from the stage; rings, strikes, ticks, crosses, arrows and the subway rail are paperkit hand-drawn paths; zero dashed placeholders",
                       terrain_note="One warm-paper desk walked as a subway: top row runs terminal -> shared card -> OpenAI card -> 5-stop map -> family card -> night train -> GitHub case; the second row walks back right-to-left through the five stops (Security, Meter, Gate, Transfer, Freight) and a skip-it station; the bottom row holds the other side and a do-today station where the whole line lights. Differs from ep14's 3x3 construction-site snake with a paper machine: here the device is a stable subway map plus a native Illustration terminal, and every station is a stop that lights and gets ticked."),
    duration_sec=DUR, sample_seconds=SAMPLE_SECONDS, production_models=["claude-opus-5-5"],
    data_dir=str(DATA), beats=BEATS)
write(Path(os.environ.get("EP15_STORYBOARD_OUT", str(V / "storyboard.json"))), board)
print(json.dumps(dict(body=BODY_DUR, duration=DUR, beats=len(BEATS), stations=len(layout["stations"]),
                      elements=sum(len(s["elements"]) for s in layout["stations"]), sfx=len(sfx), walks=len(walks),
                      zig_actions=len(zig_actions), assets=len(ASSETS), html=len(hk.JOBS), outro_audio=film_route["audio"][-1]["src"]), ensure_ascii=False))
