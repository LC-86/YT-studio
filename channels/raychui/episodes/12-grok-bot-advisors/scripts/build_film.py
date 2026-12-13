"""第 12 期《私人智囊团会议桌》整片（P01–P44 + 737.90s 接频道固定片尾）构建脚本。
- 4×3 纯向下蛇形马蹄会议桌（Row 0: S01→S04；Row 1: S05←S08 向下切行；Row 2: S09→S12 向下切行）：
  全程无向上跨行，旧卡片绝不向下扫过字幕安全区（规则 7 = 0 问题）；
- S01（P01–P02）与 S02（P03）100% 沿用主编定调通过的 sample-v3；
- 每 2–3 秒安排一处紧贴口播语义的过程型手帐显现/画线/圈点/贴签，杜绝超过 4.5 秒的静态干等；
- 全片 4 处 1 秒读图停顿与跨站间隙均配轻转场音效，保证全片混音中段最长静音 ≤ 0.8s；
- 调用底座 `npm run outro` 拼接固定片尾产出正式 film/，同步写出完整 media.sha256。
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from PIL import Image

EP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(EP.parents[1] / "parts"))
from paperkit.media import root  # noqa: E402
from paperkit.scene import arrow_d, ell, hand_d, zig  # noqa: E402

MEDIA = root()
OUT = MEDIA / "episodes" / EP.name / "assets"
BODY_DIR = EP / "film-body"
FILM_DIR = EP / "film"
BODY_DIR.mkdir(parents=True, exist_ok=True)
FILM_DIR.mkdir(parents=True, exist_ok=True)
A = f"episodes/{EP.name}/"


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def write(p: Path, obj):
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


# ---------- 1. 读整轨逐词时间表 + 生成显示词字幕 ----------
raw = load(EP / "逐词时间表.json")
flat = [w for s in raw["sentences"] for l in s["lines"] for w in l]
paras_raw = [p.strip() for p in re.split(r"\n\s*\n", (EP / "英文配音稿.txt").read_text(encoding="utf-8")) if p.strip()]
P: dict[int, list[dict]] = {}
idx = 0
for j, par in enumerate(paras_raw, 1):
    pw = [w for w in par.split() if re.search(r"[A-Za-z0-9]", w)]
    P[j] = flat[idx: idx + len(pw)]
    idx += len(pw)
assert idx == len(flat), (idx, len(flat))

norm = lambda s: s.strip('.,?!“”":—-').lower()
maps = []
for line in (EP / "口播拼写映射表.md").read_text(encoding="utf-8").splitlines():
    if not line.startswith("|") or "口播拼写" in line or "---" in line:
        continue
    parts = [c.strip() for c in line.split("|")[1:-1]]
    if len(parts) >= 3:
        src, dst, where = parts[0], parts[1], parts[2]
        maps.append((src.lower().split(), dst, re.findall(r"P(\d+)", where)))
maps.sort(key=lambda x: -len(x[0]))


def display_para(n: int) -> list[dict]:
    src = P[n]
    out = []
    i = 0
    while i < len(src):
        word = src[i].copy()
        for seq, val, pp in maps:
            if f"{n:02d}" not in pp:
                continue
            chunk = src[i: i + len(seq)]
            if [norm(q["text"]) for q in chunk] != seq:
                continue
            suffix = re.search(r'[.,?!“”":]*$', chunk[-1]["text"])[0]
            word.update(text=val + suffix, end=chunk[-1]["end"])
            i += len(seq) - 1
            break
        out.append(word)
        i += 1
    return out


def build_captions(ns: list[int]) -> dict:
    sentences = []
    for n in ns:
        line, lines = [], []

        def finish():
            if line:
                lines.append(line[:])
                line.clear()
            if lines:
                sentences.append(dict(start=lines[0][0]["start"], end=lines[-1][-1]["end"], lines=lines[:]))
                lines.clear()

        for w in display_para(n):
            w = {**w, "start": round(w["start"], 3), "end": round(w["end"], 3)}
            if len(" ".join(z["text"] for z in line + [w])) > 37 and line:
                lines.append(line)
                line = []
                if len(lines) == 2:
                    finish()
            line.append(w)
            if w["text"].rstrip('”"').endswith((".", "?", "!")):
                finish()
        finish()
    return dict(version=1, sentences=sentences)


captions_all = build_captions(list(range(1, len(paras_raw) + 1)))
write(EP / "data/captions.json", captions_all)
write(BODY_DIR / "words.json", captions_all)


def ws(n: int, key: str, nth: int = 1) -> float:
    k = re.sub(r"[^a-z0-9']", "", key.lower())
    hits = [w["start"] for w in P[n] if re.sub(r"[^a-z0-9']", "", w["text"].lower()) == k]
    if len(hits) < nth:
        hits = [w["start"] for w in P[n] if k in re.sub(r"[^a-z0-9']", "", w["text"].lower())]
    if len(hits) < nth:
        raise KeyError(f"Word {key!r}#{nth} not found in P{n:02d}")
    return round(hits[nth - 1], 3)


def ps(n: int) -> float:
    return round(P[n][0]["start"], 3)


def pe(n: int) -> float:
    return round(P[n][-1]["end"], 3)


OUTRO_AT = round(pe(44) + 1.48, 3)  # 737.900s 接固定片尾
BODY_DUR = OUTRO_AT

# ---------- 2. 4×3 纯向下蛇形画布辅助 ----------
STEP_X = 1780
STEP_Y = 980
stations: list[dict] = []
els: list[dict] = []


def keys(*pairs):
    return dict(keys=[dict(t=round(t, 4), v=round(v, 4), ease="linear") for t, v in pairs])


def page(name: str, col_i: int, row_i: int):
    global els
    els = []
    stations.append(dict(
        id=name,
        region=dict(x=col_i * STEP_X, y=row_i * STEP_Y, width=STEP_X, height=STEP_Y),
        elements=els,
    ))


def add(img_name: str, x: float, y: float, el_id: str, t: float | None = None, how: str = "wipe",
        dur_a: float = 0.72, rot: float = 0.0, scale_w: float | None = None, **more):
    im_w, im_h = Image.open(OUT / f"{img_name}.png").size
    w, h = im_w / 2.0, im_h / 2.0
    if scale_w is not None:
        h = h * (scale_w / w)
        w = scale_w
    el = dict(type="image", id=el_id, src=A + f"assets/{img_name}.png",
              x=round(x - 24, 1), y=round(y - 24, 1), width=round(w, 1), height=round(h, 1),
              rotate=more.pop("rotate", rot), **more)
    if t is not None:
        el["show"] = [{"from": round(max(t - 0.02, 0.0), 4)}]
        if how == "wipe":
            el.setdefault("wipe", keys((t, 0.0), (t + dur_a * 0.48, 0.50), (t + dur_a, 1.0)))
        elif how == "slide":
            el.setdefault("translateY", keys((t, -50.0), (t + dur_a * 0.68, 4.0), (t + dur_a, 0.0)))
            el.setdefault("opacity", keys((t, 0.0), (t + dur_a * 0.45, 1.0)))
        elif how == "slide_x":
            el.setdefault("translateX", keys((t, -58.0), (t + dur_a * 0.68, 4.0), (t + dur_a, 0.0)))
            el.setdefault("opacity", keys((t, 0.0), (t + dur_a * 0.45, 1.0)))
        elif how == "grow":
            el.setdefault("scale", keys((t, 0.06), (t + dur_a * 0.62, 1.06), (t + dur_a, 1.0)))
            el.setdefault("style", {})["transformOrigin"] = "50% 50%"
        elif how == "pop":
            el.setdefault("scale", keys((t, 0.08), (t + dur_a * 0.58, 1.09), (t + dur_a, 1.0)))
            el.setdefault("opacity", keys((t, 0.0), (t + 0.08, 1.0)))
            el.setdefault("style", {})["transformOrigin"] = "50% 50%"
        elif how == "fade":
            el.setdefault("opacity", keys((t, 0.0), (t + dur_a, 1.0)))
    els.append(el)
    return el


def add_path(el_id: str, lines: list[tuple[str, float, float, float, str]], **kw):
    paths, xs, ys = [], [], []
    t_min = min(t for _, t, _, _, _ in lines)
    for d, t, seconds, sw, color in lines:
        vals = list(map(float, re.findall(r"-?[\d.]+", d)))
        xs += vals[::2]
        ys += vals[1::2]
        p = dict(d=d, stroke=color, strokeWidth=sw, linecap="round", linejoin="round")
        p["draw"] = keys((t, 0.0), (t + seconds, 1.0))
        p["opacity"] = keys((t, 0.0), (t + 0.04, 1.0))
        paths.append(p)
    x = round(min(xs) - 18, 1)
    y = round(min(ys) - 18, 1)
    w = round(max(xs) - x + 18, 1)
    h = round(max(ys) - y + 18, 1)
    el = dict(type="path", id=el_id, x=x, y=y, width=w, height=h, viewBox=f"{x} {y} {w} {h}",
              show=[{"from": round(max(t_min - 0.02, 0.0), 4)}], paths=paths, **kw)
    els.append(el)
    return el


def cross_d(x0: float, y0: float, x1: float, y1: float, seed: int = 1) -> str:
    return hand_d([(x0, y0), (x1, y1)], seed=seed, amp=1.6, step=28) + " " + hand_d([(x0, y1), (x1, y0)], seed=seed + 7, amp=1.6, step=28)


def add_beats(prefix: str, items: list[tuple[float, float, str, float, str]], opacity=None, **extra):
    """在长段落里沿真实口播词精准铺设手绘批注（下划线/括号/勾选/小箭/着重弧），让视觉节奏紧密跟声、零静止干等。"""
    for k, (t0, dur_b, d_str, sw, col_h) in enumerate(items):
        kw = dict(extra)
        if opacity is not None:
            kw["opacity"] = opacity
        add_path(f"{prefix}-{k}", [(d_str, round(t0, 3), round(dur_b, 3), sw, col_h)], **kw)


# 预先算好全部跨站时刻，确保新站元素全在镜头到达后才显现（零规则 7 误扫！）
t_seam12 = round(pe(2) + 0.04, 3)     # S01 -> S02 (1.85s)
t_tr23 = round(pe(3) + 0.05, 3)       # S02 -> S03 (4.50s 水平跨行，沿底边安全通道 0 滑步)
t_s3_arr = round(t_tr23 + 4.50, 3)
t_s3_sh = round(ws(4, "specialist") - 0.15, 3)  # S03 L->R (3.15s)
t_tr34 = round(pe(4) + 0.05, 3)       # S03 -> S04 (1.65s)
t_s4_arr = round(t_tr34 + 1.65, 3)
t_s4_sh = round(ps(6) + 0.05, 3)      # S04 L->R (3.15s)
t_tr45 = round(pe(7) + 0.05, 3)       # S04 -> S05 向下切行 (2.55s)
t_s5_arr = round(t_tr45 + 2.55, 3)
t_s5_sh = round(ps(9) + 0.05, 3)      # S05 R->L (3.15s)
t_tr56 = round(pe(10) + 0.05, 3)      # S05 -> S06 (1.65s)
t_s6_arr = round(t_tr56 + 1.65, 3)
t_s6_sh = round(ps(14) + 0.05, 3)     # S06 R->L (3.15s)
t_tr67 = round(pe(16) + 0.05, 3)      # S06 -> S07 (1.65s)
t_s7_arr = round(t_tr67 + 1.65, 3)
t_s7_sh = round(ps(19) + 0.05, 3)     # S07 R->L (3.15s)
t_tr78 = round(pe(19) + 0.05, 3)      # S07 -> S08 (1.65s)
t_s8_arr = round(t_tr78 + 1.65, 3)
t_s8_sh = round(ps(25) + 0.05, 3)     # S08 R->L (3.15s)
t_tr89 = round(pe(27) + 0.05, 3)      # S08 -> S09 向下切行 (2.55s)
t_s9_arr = round(t_tr89 + 2.55, 3)
t_s9_sh = round(ps(29) + 0.05, 3)     # S09 L->R (3.15s)
t_tr9_10 = round(pe(30) + 0.05, 3)    # S09 -> S10 (1.65s)
t_s10_arr = round(t_tr9_10 + 1.65, 3)
t_s10_sh = round(ps(34) + 0.05, 3)    # S10 L->R (3.15s)
t_tr10_11 = round(pe(35) + 0.05, 3)   # S10 -> S11 (1.65s)
t_s11_arr = round(t_tr10_11 + 1.65, 3)
t_s11_sh = round(ps(39) + 0.05, 3)    # S11 L->R (3.15s)
t_tr11_12 = round(pe(41) + 0.05, 3)   # S11 -> S12 (1.65s)
t_s12_arr = round(t_tr11_12 + 1.65, 3)
t_pan0 = round(pe(44) + 0.04, 3)
t_pan1 = round(OUTRO_AT - 0.04, 3)


# =========================================================================
# ROW 0 (y = 0): S01(0,0) → S02(1,0) → S03(2,0) → S04(3,0)
# =========================================================================
# ---------- S01 (0, 0): 席位入口（P01–P02，100% 沿用过审 sample-v3） ----------
page("S01-entrance", 0, 0)
t_yet, t_polite, t_nods = ws(1, "yet"), ws(1, "polite"), ws(1, "nods")
t_p2 = ps(2)
t_private, t_board, t_actually, t_push = ws(2, "private"), ws(2, "advisory"), ws(2, "actually"), ws(2, "push")

add("headerStrip", 405, 58, "S1-header", rot=-1.1, scale_w=680.0)
add("boardMat", 268, 152, "S1-mat", rot=0.5, scale_w=1060.0)
add("internWin", 322, 214, "S1-intern", t=0.40, how="slide", dur_a=0.55, rot=-1.5, scale_w=444.0,
    scale=keys((t_p2, 1.0), (t_p2 + 0.50, 0.95)), style={"transformOrigin": "50% 50%"})
add("internMsg0", 336, 315, "S1-msg0", t=round(t_yet + 0.12, 3), how="wipe", dur_a=0.45, rot=-1.5, scale_w=402.0)
add("internMsg1", 336, 362, "S1-msg1", t=t_polite, how="wipe", dur_a=0.45, rot=-1.5, scale_w=402.0)
add("internMsg2", 336, 409, "S1-msg2", t=round(t_nods - 0.35, 3), how="wipe", dur_a=0.45, rot=-1.5, scale_w=402.0)
add("dimIntern", 322, 214, "S1-intern-dim", rot=-1.5, scale_w=444.0,
    opacity=keys((0.0, 0.001), (t_p2, 0.001), (t_p2 + 0.50, 0.34)),
    scale=keys((t_p2, 1.0), (t_p2 + 0.50, 0.95)), style={"transformOrigin": "50% 50%"})
add("cardBoard", 815, 206, "S1-board", t=round(t_p2 + 0.30, 3), how="slide", dur_a=0.55, rot=1.7, scale_w=465.0)
add("paperclip", 1228, 192, "S1-board-clip", t=round(t_p2 + 0.42, 3), how="pop", dur_a=0.35, rot=12.0, scale_w=58.0)
add("principleRail", 322, 552, "S1-rail", t=round(t_private + 0.15, 3), how="wipe", dur_a=0.55, rot=0.4, scale_w=956.0)
add_path("S1-board-circle", [(ell(1024, 250, 204, 34, seed=12), round(t_board - 0.08, 3), 0.65, 5.2, "#D97757")])
add("stampPushBack", 1076, 52, "S1-stamp", t=round(t_push - 0.08, 3), how="pop", dur_a=0.45, rot=7.0, scale_w=246.0,
    rotate=keys((t_push - 0.08, -8.0), (t_push + 0.22, 10.0), (t_push + 0.42, 7.0)))
add_path(
    "S1-seam",
    [(hand_d([(1285, 588), (1540, 586), (1830, 588)], seed=66, amp=2.0, step=22), t_seam12, 1.38, 6.0, "#D97757")],
    opacity=keys((t_seam12, 1.0), (round(t_seam12 + 2.10, 3), 1.0), (round(t_seam12 + 2.75, 3), 0.0)),
)

# ---------- S02 (1, 0): 工作流路线图（P03，100% 沿用过审 sample-v3 + 逐行高亮） ----------
page("S02-roadmap", 1, 0)
t_two, t_first, t_adv, t_coach, t_debate = ws(3, "two"), ws(3, "first"), ws(3, "advisors"), ws(3, "coaches"), ws(3, "debate")
t_skip, t_second, t_evian = ws(3, "skip"), ws(3, "second"), ws(3, "evian")

add("mapHeader", 560, 58, "S2-header", t=t_two, how="wipe", dur_a=0.55, rot=0.9, scale_w=660.0)
add("wf1Kraft", 460, 174, "S2-wf1-kraft", t=round(t_first + 0.02, 3), how="wipe", dur_a=0.48, rot=-2.3, scale_w=540.0)
add("wf1Card", 476, 188, "S2-wf1", t=round(t_first + 0.12, 3), how="slide", dur_a=0.55, rot=-1.3, scale_w=506.0,
    translateX=keys((t_second, 0.0), (t_second + 0.50, -14.0)))
add("dimWf1", 476, 188, "S2-wf1-dim", rot=-1.3, scale_w=506.0,
    opacity=keys((0.0, 0.001), (t_second, 0.001), (t_second + 0.50, 0.34)),
    translateX=keys((t_second, 0.0), (t_second + 0.50, -14.0)))
add_path("S2-row1-hi", [(hand_d([(600, 316), (882, 312)], seed=101, amp=0.9, step=24), round(t_adv - 0.10, 3), 0.70, 4.2, "#D97757")])
add_path("S2-row2-hi", [(hand_d([(600, 396), (882, 392)], seed=102, amp=0.9, step=24), round(t_coach - 0.15, 3), 0.70, 4.2, "#1B6E68")])
add_path("S2-wf1-ticks", [("M930 284 Q950 284 950 308 L950 472 Q950 494 930 494 M956 388 L976 406 L1006 370", round(t_debate - 0.15, 3), 1.05, 6.0, "#1B6E68")])
add_path("S2-wf1-rules", [(ell(706, 526, 214, 25, seed=28), round(t_skip - 0.15, 3), 0.75, 4.8, "#D97757")])
add("wf2Card", 1046, 188, "S2-wf2", t=round(t_second + 0.18, 3), how="slide", dur_a=0.55, rot=1.8, scale_w=448.0)
add("binderClip", 1226, 150, "S2-wf2-bclip", t=round(t_second + 0.32, 3), how="pop", dur_a=0.35, rot=-6.0, scale_w=74.0)
add_path("S2-wf2-evian", [(hand_d([(1094, 488), (1248, 491), (1396, 495)], seed=42, amp=0.9, step=28), round(t_evian - 0.12, 3), 0.70, 4.6, "#D97757")])

# ---------- S03 (2, 0): 实习生 vs. 专家对比桌（P04） ----------
page("S03-contrast", 2, 0)
t_intern4, t_smile4, t_pros4, t_spec4, t_std4, t_str4, t_brk4 = (
    ws(4, "generalist"), ws(4, "smile"), ws(4, "pros"), ws(4, "specialist"), ws(4, "written"), ws(4, "straight"), ws(4, "breaks")
)
add("u1_contrastMat", 380, 144, "S3-mat", t=t_s3_arr, how="wipe", dur_a=0.80, rot=0.4, scale_w=990.0)
add("u1_internSticky", 418, 202, "S3-intern", t=max(t_intern4, round(t_s3_arr + 0.35, 3)), how="slide", dur_a=0.75, rot=-1.2, scale_w=424.0,
    scale=keys((t_spec4, 1.0), (t_spec4 + 0.60, 0.94)), style={"transformOrigin": "50% 50%"})
add("u1_internStickyDim", 418, 202, "S3-intern-dim", rot=-1.2, scale_w=424.0,
    opacity=keys((0.0, 0.001), (t_spec4, 0.001), (t_spec4 + 0.60, 0.36)),
    scale=keys((t_spec4, 1.0), (t_spec4 + 0.60, 0.94)), style={"transformOrigin": "50% 50%"})
add("u1_writtenStd", 896, 198, "S3-std", t=t_std4, how="slide", dur_a=0.75, rot=1.2, scale_w=444.0)
add("u1_stampStraight", 986, 54, "S3-stamp", t=t_brk4, how="pop", dur_a=0.55, rot=6.0, scale_w=330.0)
add_beats("S3-b", [
    (t_smile4, 0.85, hand_d([(486, 408), (748, 404)], seed=31, amp=1.0, step=22), 4.2, "#B95835"),
    (t_pros4, 0.90, hand_d([(470, 514), (770, 510)], seed=32, amp=1.0, step=22), 4.4, "#2A4D7A"),
    (t_str4, 0.95, ell(1100, 502, 184, 38, seed=33), 5.0, "#D97757"),
])

# ---------- S04 (3, 0): 商业影响三柱 + Alex Hormozi 档案（P05–P07） ----------
page("S04-hormozi-intro", 3, 0)
t_p5, t_cool5, t_imp5, t_rev5, t_mod5, t_neg5, t_shiny5, t_toys5 = (
    ps(5), ws(5, "cool"), ws(5, "impact"), ws(5, "revenue"), ws(5, "model"), ws(5, "negotiation"), ws(5, "shiny"), ws(5, "toys")
)
t_p6, t_off6, t_alex6, t_gyms6, t_rep6, t_100m6, t_4m6, t_scale6 = (
    ps(6), ws(6, "offers"), ws(6, "alex"), ws(6, "gyms"), ws(6, "repeatable"), ws(6, "hundred"), ws(6, "four"), ws(6, "scale")
)
t_play7, t_grok7 = ws(7, "playbook"), ws(7, "grok")

add("u2_header", 440, 54, "S4-head", t=t_s4_arr, how="wipe", dur_a=0.75, rot=-0.8, scale_w=600.0)
p5_out = keys((t_alex6 - 0.25, 1.0), (t_alex6 + 0.35, 0.0))
add("u2_p1", 340, 196, "S4-p1", t=t_rev5, how="slide", dur_a=0.70, rot=-1.2, scale_w=254.0, opacity=p5_out)
add("u2_p2", 614, 196, "S4-p2", t=t_mod5, how="wipe", dur_a=0.70, rot=0.7, scale_w=254.0, opacity=p5_out)
add("u2_p3", 888, 196, "S4-p3", t=t_neg5, how="slide", dur_a=0.70, rot=-0.8, scale_w=254.0, opacity=p5_out)
add("u2_shinyToys", 1162, 196, "S4-toys", t=t_shiny5, how="pop", dur_a=0.55, rot=2.2, scale_w=268.0, opacity=p5_out)
add_beats("S4-p5b", [
    (t_cool5, 0.85, hand_d([(480, 118), (940, 116)], seed=41, amp=1.0, step=24), 4.4, "#D97757"),
    (t_imp5, 0.90, ell(710, 90, 260, 36, seed=42), 4.6, "#1B6E68"),
    (t_toys5, 0.85, cross_d(1176, 210, 1388, 420, seed=43), 7.0, "#B83A2D"),
], opacity=p5_out)

add("u2_hormoziCard", 310, 170, "S4-hormozi", t=t_alex6, how="slide", dur_a=0.80, rot=-1.2, scale_w=416.0)
add("u2_gymsTag", 772, 174, "S4-gyms", t=t_gyms6, how="wipe", dur_a=0.75, rot=0.7, scale_w=440.0)
add("u2_stat100m", 772, 298, "S4-100m", t=t_100m6, how="pop", dur_a=0.65, rot=-0.8, scale_w=440.0)
add("u2_stat4m", 772, 422, "S4-4m", t=t_4m6, how="wipe", dur_a=0.75, rot=0.9, scale_w=440.0)
add("u2_onCallSlot", 772, 542, "S4-oncall", t=t_play7, how="slide", dur_a=0.75, rot=-0.6, scale_w=440.0)
add_beats("S4-p6b", [
    (t_off6, 0.85, hand_d([(340, 152), (690, 150)], seed=44, amp=1.0, step=24), 4.2, "#B95835"),
    (t_rep6, 0.95, hand_d([(808, 262), (1168, 258)], seed=45, amp=1.0, step=24), 4.4, "#B95835"),
    (round(t_100m6 + 1.80, 3), 0.95, ell(972, 340, 210, 44, seed=46), 4.8, "#D97757"),
    (t_scale6, 0.95, hand_d([(808, 506), (1168, 502)], seed=47, amp=1.0, step=24), 4.6, "#1B6E68"),
    (t_grok7, 0.95, arrow_d(696, 440, 770, 578, head=18, bend=-16), 5.2, "#D97757"),
])

# =========================================================================
# ROW 1 (y = 980, RIGHT → LEFT): S05(3,1) → S06(2,1) → S07(1,1) → S08(0,1)
# =========================================================================
# ---------- S05 (3, 1): dr eggbot v2 建机台 + 分润僵局沙盘（P08–P10） ----------
page("S05-eggbot-stalemate", 3, 1)
t_doc8, t_tell8, t_blind8, t_clar8, t_goals8, t_bnd8, t_fw8, t_enf8 = (
    ws(8, "doctor"), ws(8, "tell"), ws(8, "blindly"), ws(8, "clarifying"), ws(8, "goals"), ws(8, "boundaries"), ws(8, "framework"), ws(8, "enforce")
)
t_p9, t_meet9, t_agree9, t_push9, t_give9 = ps(9), ws(9, "meeting"), ws(9, "agree"), ws(9, "push"), ws(9, "give")
t_notes10, t_cnt10 = ws(10, "notes"), ws(10, "counteroffer")

p8_out = keys((t_meet9 - 0.25, 1.0), (t_meet9 + 0.35, 0.0))
add("u2_eggWin", 380, 126, "S5-eggWin", t=t_s5_arr, how="slide", dur_a=0.80, rot=-0.8, scale_w=660.0, opacity=p8_out)
add("u2_eggQ1", 438, 342, "S5-q1", t=t_goals8, how="wipe", dur_a=0.70, rot=-0.8, scale_w=548.0, opacity=p8_out)
add("u2_eggQ2", 438, 408, "S5-q2", t=t_bnd8, how="wipe", dur_a=0.70, rot=-0.8, scale_w=548.0, opacity=p8_out)
add("u2_eggQ3", 438, 474, "S5-q3", t=t_fw8, how="slide", dur_a=0.75, rot=-0.8, scale_w=548.0, opacity=p8_out)
add_beats("S5-p8b", [
    (t_tell8, 0.90, hand_d([(490, 240), (960, 236)], seed=51, amp=1.0, step=24), 4.2, "#2A4D7A"),
    (t_blind8, 0.90, hand_d([(460, 312), (960, 308)], seed=52, amp=1.0, step=24), 4.2, "#D97757"),
    (t_clar8, 0.90, ell(710, 312, 260, 30, seed=53), 4.4, "#1B6E68"),
    (t_enf8, 0.85, hand_d([(450, 524), (960, 520)], seed=54, amp=1.0, step=24), 4.6, "#B95835"),
], opacity=p8_out)

add("u2_contractKraft", 440, 118, "S5-contract", t=t_meet9, how="wipe", dur_a=0.80, rot=0.4, scale_w=1010.0)
add("u2_seesawL", 488, 202, "S5-seeL", t=t_push9, how="slide", dur_a=0.72, rot=-2.2, scale_w=418.0)
add("u2_seesawR", 960, 202, "S5-seeR", t=t_give9, how="slide", dur_a=0.72, rot=2.0, scale_w=418.0)
add("u2_notesSlip", 520, 472, "S5-notes", t=t_notes10, how="slide_x", dur_a=0.75, rot=-0.8, scale_w=358.0)
add("u2_onCallSlot", 996, 476, "S5-botRecv", t=t_cnt10, how="pop", dur_a=0.60, rot=1.0, scale_w=368.0)
add_beats("S5-p9b", [
    (t_agree9, 0.95, hand_d([(600, 178), (1260, 176)], seed=55, amp=1.2, step=24), 4.6, "#B83A2D"),
    (round(t_push9 + 1.80, 3), 0.90, ell(676, 360, 166, 38, seed=56), 4.6, "#B83A2D"),
    (round(t_give9 + 1.20, 3), 0.90, hand_d([(890, 318), (958, 318)], seed=57, amp=1.4, step=16), 5.2, "#B83A2D"),
    (round(t_notes10 + 1.10, 3), 0.95, arrow_d(864, 524, 982, 524, head=18, bend=-8), 5.5, "#1B6E68"),
])

# ---------- S06 (2, 1): $100M Offers 天花板 → 30%→40% 门槛 → Revenue Builder（P11–P16） ----------
page("S06-hormozi-rewrite", 2, 1)
t_p11, t_off11, t_core11, t_std11, t_rep11, t_ceil11 = ps(11), ws(11, "offers"), ws(11, "core"), ws(11, "standardized"), ws(11, "replace"), ws(11, "ceiling")
t_p12, t_f12, t_risk12, t_s12, t_mov12 = ps(12), ws(12, "first"), ws(12, "risk"), ws(12, "second"), ws(12, "moving")
t_p13, t_bot13, t_rep13, t_move13, t_fix13, t_thr13, t_30_13, t_40_13, t_unt13, t_zero13 = (
    ps(13), ws(13, "bottleneck"), ws(13, "replaceable"), ws(13, "move"), ws(13, "fixed"),
    ws(13, "threshold"), ws(13, "thirty"), ws(13, "forty"), ws(13, "until"), ws(13, "zero")
)
t_p14, t_mkt14, t_react14, t_mon14, t_flips14, t_brings14, t_barg14, t_bak14, t_ten14 = (
    ps(14), ws(14, "marketing"), ws(14, "reactivating"), ws(14, "monthly"), ws(14, "flips"),
    ws(14, "brings"), ws(14, "bargain"), ws(14, "backup"), ws(14, "ten")
)
t_p15, t_anc15, t_st15, t_bld15, t_sec15, t_cnf15 = ps(15), ws(15, "anchored"), ws(15, "stance"), ws(15, "blind"), ws(15, "second"), ws(15, "confidence")
t_sub16 = ws(16, "subscribed")

p11_out = keys((t_bot13 - 0.25, 1.0), (t_bot13 + 0.35, 0.0))
add("u2_book100m", 240, 120, "S6-book", t=t_s6_arr, how="slide", dur_a=0.75, rot=-1.4, scale_w=286.0, opacity=p11_out)
add("u2_laborCard", 564, 120, "S6-labor", t=round(t_s6_arr + 1.80, 3), how="wipe", dur_a=0.80, rot=0.8, scale_w=594.0, opacity=p11_out)
add("u2_repack1", 240, 412, "S6-rp1", t=t_f12, how="slide", dur_a=0.72, rot=-0.8, scale_w=438.0, opacity=p11_out)
add("u2_repack2", 714, 412, "S6-rp2", t=t_s12, how="wipe", dur_a=0.72, rot=0.9, scale_w=438.0, opacity=p11_out)
add_beats("S6-p11b", [
    (t_core11, 0.90, hand_d([(270, 356), (484, 354)], seed=61, amp=1.0, step=22), 4.4, "#784814"),
    (t_rep11, 0.95, hand_d([(620, 408), (1100, 406)], seed=62, amp=1.2, step=24), 4.6, "#B83A2D"),
    (t_ceil11, 0.95, ell(848, 200, 236, 36, seed=63), 5.2, "#B83A2D"),
    (t_risk12, 0.90, ell(440, 588, 174, 34, seed=64), 4.6, "#1B6E68"),
    (t_mov12, 0.90, hand_d([(760, 598), (1090, 596)], seed=65, amp=1.0, step=24), 4.6, "#2A4D7A"),
], opacity=p11_out)

p13_out = keys((t_mkt14 - 0.25, 1.0), (t_mkt14 + 0.35, 0.0))
add("u2_stepChart", 232, 124, "S6-chart", t=t_bot13, how="wipe", dur_a=0.85, rot=0.3, scale_w=954.0, opacity=p13_out)
add("u2_zeroRisk", 306, 476, "S6-zero", t=t_unt13, how="pop", dur_a=0.65, rot=-1.4, scale_w=354.0, opacity=p13_out)
add_beats("S6-p13b", [
    (t_rep13, 0.90, hand_d([(296, 198), (1120, 196)], seed=66, amp=1.0, step=26), 4.2, "#1B6E68"),
    (t_fix13, 0.90, ell(466, 384, 150, 30, seed=68), 4.6, "#D97757"),
    (t_thr13, 0.95, hand_d([(666, 244), (666, 464)], seed=69, amp=1.0, step=24), 4.6, "#D97757"),
    (t_30_13, 0.85, hand_d([(340, 444), (600, 444)], seed=70, amp=1.0, step=24), 4.2, "#26231F"),
    (t_40_13, 0.95, ell(894, 240, 210, 34, seed=71), 5.0, "#1B6E68"),
    (t_zero13, 0.95, ell(468, 520, 166, 44, seed=72), 5.0, "#D97757"),
], opacity=p13_out)

p14_out = keys((t_anc15 - 0.25, 1.0), (t_anc15 + 0.35, 0.0))
add("u2_grow1", 454, 124, "S6-g1", t=t_mkt14, how="slide", dur_a=0.70, rot=-1.2, scale_w=292.0, opacity=p14_out)
add("u2_grow2", 768, 124, "S6-g2", t=t_react14, how="wipe", dur_a=0.70, rot=0.6, scale_w=292.0, opacity=p14_out)
add("u2_grow3", 1082, 124, "S6-g3", t=t_mon14, how="pop", dur_a=0.58, rot=-0.8, scale_w=292.0, opacity=p14_out)
add("u2_coderOld", 494, 336, "S6-coder", t=t_flips14, how="fade", dur_a=0.55, rot=-4.0, scale_w=236.0, opacity=p14_out)
add("u2_stampRev", 844, 328, "S6-rev", t=t_brings14, how="pop", dur_a=0.60, rot=4.5, scale_w=392.0, opacity=p14_out)
add("u2_batna", 554, 488, "S6-batna", t=t_bak14, how="slide", dur_a=0.72, rot=-0.6, scale_w=632.0, opacity=p14_out)
add_beats("S6-p14b", [
    (round(t_flips14 + 0.70, 3), 0.75, cross_d(496, 338, 700, 404, seed=73), 6.0, "#B83A2D"),
    (t_barg14, 0.90, ell(1022, 368, 194, 44, seed=74), 4.6, "#1B6E68"),
    (t_ten14, 0.95, ell(856, 536, 260, 40, seed=75), 4.8, "#D97757"),
], opacity=p14_out)

# P15–P16 常驻收尾（全景中保留展现！）
add("u2_anchorSummary", 488, 160, "S6-summary", t=t_anc15, how="wipe", dur_a=0.75, rot=-0.5, scale_w=670.0)
add("pcard_01", 528, 348, "S6-pcard1", t=t_sec15, how="slide", dur_a=0.78, rot=0.9, scale_w=594.0)
add("u2_subPill", 890, 530, "S6-sub", t=t_sub16, how="pop", dur_a=0.55, rot=-2.0, scale_w=336.0,
    opacity=keys((t_sub16, 0.0), (t_sub16 + 0.45, 1.0), (pe(16) + 0.1, 1.0), (pe(16) + 0.6, 0.0)))
add_beats("S6-p15b", [
    (t_st15, 0.90, hand_d([(540, 212), (1080, 208)], seed=76, amp=1.0, step=24), 4.6, "#1B6E68"),
    (t_bld15, 0.90, hand_d([(540, 266), (1080, 262)], seed=77, amp=1.0, step=24), 4.4, "#D97757"),
    (t_cnf15, 0.95, ell(806, 412, 274, 58, seed=78), 4.8, "#D97757"),
])

# ---------- S07 (1, 1): James Clear 08:00 排程教练席（P17–P19） ----------
page("S07-clear-routine", 1, 1)
t_two17, t_str17 = ws(17, "two"), ws(17, "stronger")
t_p18, t_sch18, t_james18, t_atom18 = ps(18), ws(18, "scheduled"), ws(18, "james"), ws(18, "atomic")
t_p19, t_five19, t_cls19, t_two19, t_forg19, t_rout19, t_morn19, t_tweak19, t_shr19, t_pass19, t_coach19 = (
    ps(19), ws(19, "five"), ws(19, "close"), ws(19, "two"), ws(19, "forget"), ws(19, "routine"),
    ws(19, "morning"), ws(19, "tweak"), ws(19, "shrink"), ws(19, "passive"), ws(19, "coach")
)

p17_out = keys((t_james18 - 0.25, 1.0), (t_james18 + 0.35, 0.0))
add("u3_featHead", 480, 56, "S7-fhead", t=t_s7_arr, how="wipe", dur_a=0.72, rot=0.6, scale_w=640.0)
add("u3_feat1", 316, 204, "S7-f1", t=t_two17, how="slide", dur_a=0.72, rot=-1.0, scale_w=416.0, opacity=p17_out)
add("u3_feat2", 776, 204, "S7-f2", t=t_str17, how="fade", dur_a=0.68, rot=1.0, scale_w=416.0, opacity=p17_out)
add_beats("S7-p17b", [
    (round(t_str17 + 1.20, 3), 0.85, ell(502, 290, 194, 72, seed=81), 4.6, "#1B6E68"),
], opacity=p17_out)

p18_out = keys((t_five19 - 0.25, 1.0), (t_five19 + 0.35, 0.0))
add("u3_clearCard", 560, 168, "S7-clear", t=t_james18, how="slide", dur_a=0.78, rot=-0.8, scale_w=384.0, opacity=p18_out)
add_beats("S7-p18b", [
    (t_sch18, 0.85, hand_d([(520, 130), (1040, 128)], seed=82, amp=1.0, step=24), 4.4, "#1B6E68"),
    (t_atom18, 0.90, ell(736, 438, 116, 22, seed=83), 4.4, "#D97757"),
], opacity=p18_out)

add("u3_ordAI", 468, 172, "S7-ord", t=t_five19, how="wipe", dur_a=0.72, rot=-1.2, scale_w=390.0,
    scale=keys((t_two19, 1.0), (t_two19 + 0.55, 0.94)), style={"transformOrigin": "50% 50%"})
add("u3_ordAIDim", 468, 172, "S7-ord-dim", rot=-1.2, scale_w=390.0,
    opacity=keys((0.0, 0.001), (t_two19, 0.001), (t_two19 + 0.55, 0.36)),
    scale=keys((t_two19, 1.0), (t_two19 + 0.55, 0.94)), style={"transformOrigin": "50% 50%"})
add("u3_alarm0800", 896, 148, "S7-alarm", t=t_rout19, how="pop", dur_a=0.60, rot=1.0, scale_w=504.0)
add("u3_clearWin", 896, 240, "S7-cwin", t=t_morn19, how="slide", dur_a=0.75, rot=0.6, scale_w=504.0)
add("pcard_02", 464, 524, "S7-pcard2", t=t_coach19, how="slide", dur_a=0.75, rot=-0.6, scale_w=444.0)
add_beats("S7-p19b", [
    (t_cls19, 0.85, hand_d([(504, 488), (806, 486)], seed=84, amp=1.0, step=22), 4.4, "#B83A2D"),
    (t_forg19, 0.85, cross_d(484, 464, 816, 518, seed=85), 5.8, "#B83A2D"),
    (t_tweak19, 0.90, hand_d([(994, 466), (1330, 464)], seed=86, amp=1.0, step=22), 4.6, "#1B6E68"),
    (t_shr19, 0.90, ell(1148, 520, 200, 38, seed=87), 4.8, "#1B6E68"),
    (t_pass19, 0.85, hand_d([(504, 420), (806, 418)], seed=88, amp=1.0, step=22), 4.4, "#B83A2D"),
])

# ---------- S08 (0, 1): Hormozi vs. Naval 圆桌辩论席 + 额度警报（P20–P27） ----------
page("S08-debate-room", 0, 1)
t_grp20, t_dif20 = ws(20, "group"), ws(20, "different")
t_p21, t_optA21, t_dep21, t_cal21, t_optB21, t_ins21, t_up21 = (
    ps(21), ws(21, "option", 1), ws(21, "deposit"), ws(21, "calendar"), ws(21, "option", 2), ws(21, "instant"), ws(21, "upside")
)
t_p22, t_h22, t_n22, t_rent22 = ps(22), ws(22, "hormozi"), ws(22, "naval"), ws(22, "rent")
t_p23, t_guard23, t_val23, t_fund23, t_cap23, t_vac23 = (
    ps(23), ws(23, "guardrails"), ws(23, "validation"), ws(23, "fund"), ws(23, "capped"), ws(23, "vacuum")
)
t_p24, t_lab24, t_own24, t_slp24, t_res24, t_perm24 = (
    ps(24), ws(24, "labor"), ws(24, "ownership"), ws(24, "sleep"), ws(24, "resell"), ws(24, "permission")
)
t_p25, t_trf25, t_ideal25 = ps(25), ws(25, "traffic"), ws(25, "idealistic")
t_p26, t_cho26, t_thd26, t_stays26, t_rep26, t_blk26, t_ast26 = (
    ps(26), ws(26, "choosing"), ws(26, "third"), ws(26, "stays"), ws(26, "reputation"), ws(26, "building"), ws(26, "asset")
)
t_p27, t_cir27, t_cat27, t_reread27, t_burn27, t_two27, t_bud27 = (
    ps(27), ws(27, "circles"), ws(27, "catch"), ws(27, "re-reads"), ws(27, "burn"), ws(27, "two"), ws(27, "budget")
)

add("u4_header", 310, 50, "S8-head", t=max(t_grp20, t_s8_arr), how="wipe", dur_a=0.75, rot=-0.6, scale_w=730.0)

p21_out = keys((round(t_p22 + 0.15, 3), 1.0), (round(t_p22 + 0.70, 3), 0.0))
add("u4_optA", 230, 184, "S8-optA", t=t_optA21, how="wipe", dur_a=0.75, rot=-1.2, scale_w=432.0, opacity=p21_out)
add("u4_optB", 748, 184, "S8-optB", t=t_optB21, how="slide", dur_a=0.75, rot=1.2, scale_w=432.0, opacity=p21_out)
add("u4_vsBadge", 656, 286, "S8-vs", t=t_up21, how="pop", dur_a=0.55, rot=-6.0, scale_w=102.0, opacity=p21_out)
add_beats("S8-p21b", [
    (t_dif20, 0.90, hand_d([(340, 126), (980, 124)], seed=91, amp=1.0, step=24), 4.4, "#D97757"),
    (t_dep21, 0.85, hand_d([(264, 306), (590, 304)], seed=92, amp=1.0, step=22), 4.4, "#1B6E68"),
    (t_cal21, 0.90, ell(424, 408, 166, 30, seed=93), 4.8, "#D97757"),
    (t_ins21, 0.85, hand_d([(786, 306), (1090, 304)], seed=94, amp=1.0, step=22), 4.4, "#B83A2D"),
], opacity=p21_out)

p22_out = keys((round(t_p26 + 0.05, 3), 1.0), (round(t_p26 + 0.60, 3), 0.0))
add("u4_gcWin", 224, 158, "S8-gc", t=round(t_p22 + 0.40, 3), how="wipe", dur_a=0.75, rot=0.3, scale_w=954.0, opacity=p22_out)
add("u4_hormoziMed", 256, 294, "S8-hMed", t=t_h22, how="slide", dur_a=0.72, rot=-2.0, scale_w=158.0, opacity=p22_out)
add("u4_navalMed", 984, 294, "S8-nMed", t=t_n22, how="slide", dur_a=0.72, rot=2.0, scale_w=158.0, opacity=p22_out)

h_bub_op = keys((t_guard23, 0.0), (t_guard23 + 0.55, 1.0), (t_p24, 1.0), (t_p24 + 0.50, 0.30), (round(t_p26 + 0.05, 3), 0.30), (round(t_p26 + 0.60, 3), 0.0))
add("u4_hBubble1", 430, 268, "S8-hB1", t=t_guard23, how="wipe", dur_a=0.75, rot=-0.6, scale_w=516.0, opacity=h_bub_op)
add("u4_nBubble1", 430, 268, "S8-nB1", t=t_lab24, how="slide", dur_a=0.75, rot=0.6, scale_w=516.0, opacity=p22_out)
add("u4_clashBubble", 470, 496, "S8-clash", t=t_ideal25, how="pop", dur_a=0.58, rot=-2.0, scale_w=432.0, opacity=p22_out)
add_beats("S8-p22b", [
    (t_rent22, 0.90, ell(1038, 356, 76, 76, seed=95), 4.6, "#1B6E68"),
    (t_val23, 0.90, hand_d([(460, 368), (896, 364)], seed=96, amp=1.0, step=24), 4.4, "#B95835"),
    (t_fund23, 0.90, hand_d([(460, 412), (700, 410)], seed=97, amp=1.0, step=22), 4.4, "#1B6E68"),
    (t_cap23, 0.90, hand_d([(704, 412), (900, 410)], seed=98, amp=1.0, step=22), 4.4, "#1B6E68"),
    (t_vac23, 0.90, hand_d([(460, 474), (900, 470)], seed=99, amp=1.2, step=26), 4.6, "#B83A2D"),
    (t_own24, 0.90, hand_d([(460, 368), (896, 364)], seed=100, amp=1.0, step=24), 4.4, "#2A4D7A"),
    (t_slp24, 0.90, hand_d([(460, 416), (896, 412)], seed=101, amp=1.0, step=24), 4.4, "#B83A2D"),
    (t_res24, 0.90, hand_d([(460, 474), (696, 472)], seed=102, amp=1.0, step=22), 4.4, "#1B6E68"),
    (t_perm24, 0.95, hand_d([(700, 474), (898, 472)], seed=103, amp=1.0, step=22), 4.6, "#1B6E68"),
    (t_trf25, 0.90, arrow_d(390, 444, 520, 524, head=16, bend=12), 5.2, "#B83A2D"),
], opacity=p22_out)

# Phase C (P26–P27 常驻全景！)
add("u4_abBanner", 464, 160, "S8-ab", t=round(t_p26 + 0.30, 3), how="fade", dur_a=0.55, rot=-1.0, scale_w=456.0)
add("pcard_03", 464, 270, "S8-pcard3", t=t_stays26, how="slide", dur_a=0.78, rot=0.6, scale_w=534.0)
add("u4_repBlock", 464, 434, "S8-rep", t=t_rep26, how="wipe", dur_a=0.68, rot=-0.8, scale_w=258.0)
add("u4_reuseBlock", 740, 434, "S8-reuse", t=t_blk26, how="wipe", dur_a=0.68, rot=0.8, scale_w=258.0)
add("u4_tokenGauge", 1030, 170, "S8-gauge", t=t_cat27, how="slide", dur_a=0.78, rot=1.2, scale_w=424.0)
add("u4_stampCap", 1036, 434, "S8-cap", t=t_two27, how="pop", dur_a=0.58, rot=-4.5, scale_w=412.0)
add_beats("S8-p26b", [
    (t_cho26, 0.85, cross_d(468, 164, 886, 232, seed=104), 6.0, "#B83A2D"),
    (t_thd26, 0.85, arrow_d(680, 244, 680, 276, head=16, bend=0), 5.0, "#D97757"),
    (t_ast26, 0.95, ell(728, 344, 246, 72, seed=105), 4.8, "#D97757"),
    (t_cir27, 0.85, ell(620, 502, 140, 38, seed=106), 4.4, "#1B6E68"),
    (t_reread27, 0.90, hand_d([(1066, 286), (1388, 282)], seed=107, amp=1.0, step=22), 4.6, "#B83A2D"),
    (t_burn27, 0.95, ell(1224, 332, 168, 34, seed=108), 5.0, "#B83A2D"),
    (t_bud27, 0.90, hand_d([(1066, 526), (1396, 522)], seed=109, amp=1.0, step=22), 4.6, "#D97757"),
])

# =========================================================================
# ROW 2 (y = 1960, LEFT → RIGHT): S09(0,2) → S10(1,2) → S11(2,2) → S12(3,2)
# =========================================================================
# ---------- S09 (0, 2): 挑人三道检票闸门（P28–P30） ----------
page("S09-three-gates", 0, 2)
t_noi28, t_thr28 = ws(28, "noisy"), ws(28, "three")
t_foot29, t_bks29, t_vir29, t_tea29, t_vag29, t_clr29 = (
    ws(29, "footprint"), ws(29, "books"), ws(29, "viral"), ws(29, "teachable"), ws(29, "vague"), ws(29, "clear")
)
t_skip30, t_chat30, t_resp30, t_stat30 = ws(30, "skip"), ws(30, "chat"), ws(30, "respect"), ws(30, "static")

add("u5_gatesHead", 480, 48, "S9-head", t=t_s9_arr, how="wipe", dur_a=0.72, rot=0.6, scale_w=720.0)
add("u5_gatesMat", 408, 142, "S9-mat", t=round(t_s9_arr + 0.25, 3), how="wipe", dur_a=0.78, rot=-0.4, scale_w=1018.0)
add("u5_cartoon", 436, 540, "S9-cart", t=max(t_noi28, round(t_s9_arr + 0.55, 3)), how="pop", dur_a=0.55, rot=-3.5, scale_w=286.0)
g1_slide = keys((t_foot29, 328.0), (t_tea29 - 0.15, 328.0), (t_tea29 + 0.55, 0.0))
add("u5_gate1", 436, 174, "S9-g1", t=t_foot29, how="slide", dur_a=0.75, rot=-1.2, scale_w=306.0, translateX=g1_slide)
add("paperclip", 674, 154, "S9-g1-clip", t=round(t_foot29 + 0.35, 3), how="pop", dur_a=0.35, rot=10.0, scale_w=54.0, translateX=g1_slide)
add("u5_gate2", 764, 174, "S9-g2", t=t_tea29, how="wipe", dur_a=0.75, rot=0.6, scale_w=306.0)
add("binderClip", 884, 138, "S9-g2-bclip", t=round(t_tea29 + 0.35, 3), how="pop", dur_a=0.35, rot=-4.0, scale_w=68.0)
add("u5_gate3", 1092, 174, "S9-g3", t=t_chat30, how="slide", dur_a=0.75, rot=1.2, scale_w=306.0)
add("paperclip", 1330, 154, "S9-g3-clip", t=round(t_chat30 + 0.35, 3), how="pop", dur_a=0.35, rot=-8.0, scale_w=54.0)
add_beats("S9-b1", [
    (t_bks29, 0.90, hand_d([(470, 392), (696, 388)], seed=112, amp=1.0, step=22), 4.2, "#1B6E68"),
    (t_vir29, 0.90, hand_d([(470, 444), (696, 440)], seed=113, amp=1.0, step=22), 4.2, "#B83A2D"),
], translateX=g1_slide)
add_beats("S9-b", [
    (round(max(t_noi28, t_s9_arr) + 0.90, 3), 0.75, cross_d(444, 544, 692, 620, seed=111), 5.8, "#B83A2D"),
    (t_vag29, 0.90, hand_d([(798, 444), (1024, 440)], seed=114, amp=1.0, step=22), 4.4, "#B83A2D"),
    (t_clr29, 0.90, hand_d([(798, 342), (1024, 338)], seed=115, amp=1.0, step=22), 4.6, "#2A4D7A"),
    (t_skip30, 0.85, hand_d([(1126, 214), (1354, 210)], seed=116, amp=1.0, step=22), 4.4, "#D97757"),
    (t_resp30, 0.95, ell(1236, 336, 144, 148, seed=117), 5.0, "#D97757"),
    (t_stat30, 0.90, hand_d([(1126, 444), (1354, 440)], seed=118, amp=1.0, step=22), 4.6, "#B83A2D"),
])

# ---------- S10 (1, 2): 三大师名片展台 + 红章边界墙（P31–P35） ----------
page("S10-advisors-wall", 1, 2)
t_bn31, t_voss31, t_fgt31, t_hid31, t_calm31 = ws(31, "bench"), ws(31, "chris"), ws(31, "fighting"), ws(31, "hidden"), ws(31, "calm")
t_mun32, t_inv32, t_dis32 = ws(32, "munger"), ws(32, "inversion"), ws(32, "disasters")
t_dal33, t_pri33, t_op33 = ws(33, "ray"), ws(33, "principles"), ws(33, "operating")
t_p34, t_app34, t_lic34, t_sec34, t_cmf34, t_bia34 = ps(34), ws(34, "approximation"), ws(34, "licensed"), ws(34, "second"), ws(34, "comfort"), ws(34, "bias")
t_flip35, t_let35, t_for35, t_str35, t_cus35, t_line35 = ws(35, "flip"), ws(35, "letter"), ws(35, "force"), ws(35, "steering"), ws(35, "custom"), ws(35, "line")

p31_out = keys((t_app34 - 0.25, 1.0), (t_app34 + 0.35, 0.0))
add("u5_benchHead", 480, 50, "S10-bhead", t=max(t_bn31, t_s10_arr), how="wipe", dur_a=0.72, rot=-0.5, scale_w=720.0, opacity=p31_out)
add("u5_vossCard", 436, 162, "S10-voss", t=t_voss31, how="slide", dur_a=0.78, rot=-1.4, scale_w=328.0, opacity=p31_out)
add("u5_mungerCard", 782, 162, "S10-munger", t=t_mun32, how="slide", dur_a=0.78, rot=0.6, scale_w=328.0, opacity=p31_out)
add("u5_dalioCard", 1128, 162, "S10-dalio", t=t_dal33, how="wipe", dur_a=0.78, rot=1.2, scale_w=328.0, opacity=p31_out)
add_beats("S10-p31b", [
    (t_fgt31, 0.85, hand_d([(484, 442), (704, 438)], seed=121, amp=1.0, step=22), 4.0, "#B83A2D"),
    (t_hid31, 0.90, hand_d([(484, 488), (594, 487)], seed=122, amp=1.0, step=22), 4.0, "#2A4D7A"),
    (t_calm31, 0.95, hand_d([(596, 487), (708, 486)], seed=123, amp=1.0, step=22), 4.0, "#2A4D7A"),
    (t_inv32, 0.90, hand_d([(828, 442), (1054, 438)], seed=124, amp=1.0, step=22), 4.0, "#B95835"),
    (t_dis32, 0.95, hand_d([(828, 488), (1054, 486)], seed=125, amp=1.0, step=22), 4.0, "#B95835"),
    (t_pri33, 0.90, hand_d([(1174, 442), (1396, 438)], seed=126, amp=1.0, step=22), 4.0, "#1B6E68"),
    (t_op33, 0.95, hand_d([(1174, 488), (1396, 486)], seed=127, amp=1.0, step=22), 4.0, "#1B6E68"),
], opacity=p31_out)

# Phase B (P34–P35 常驻全景！)
add("u5_approxCard", 280, 54, "S10-approx", t=t_app34, how="slide", dur_a=0.75, rot=-0.4, scale_w=890.0)
add("u5_stampSecond", 704, 210, "S10-stSec", t=t_sec34, how="pop", dur_a=0.58, rot=-3.5, scale_w=424.0)
add("u5_wallLeft", 280, 286, "S10-wL", t=t_flip35, how="wipe", dur_a=0.72, rot=-0.8, scale_w=428.0)
add("u5_wallRight", 740, 286, "S10-wR", t=t_for35, how="slide", dur_a=0.72, rot=0.8, scale_w=438.0)
add("u5_stampCustom", 796, 518, "S10-stCus", t=t_cus35, how="pop", dur_a=0.58, rot=4.0, scale_w=326.0)
add("pcard_04", 280, 524, "S10-pcard4", t=t_line35, how="slide", dur_a=0.75, rot=-0.5, scale_w=470.0)
add_beats("S10-p34b", [
    (t_lic34, 0.90, hand_d([(340, 166), (1100, 162)], seed=128, amp=1.0, step=26), 4.6, "#B83A2D"),
    (t_cmf34, 0.90, hand_d([(340, 212), (680, 210)], seed=129, amp=1.0, step=24), 4.4, "#1B6E68"),
    (t_bia34, 0.90, ell(900, 254, 198, 38, seed=130), 4.6, "#2A4D7A"),
    (t_let35, 0.85, hand_d([(318, 430), (654, 426)], seed=131, amp=1.0, step=22), 4.4, "#2A4D7A"),
    (t_str35, 0.90, ell(956, 456, 188, 36, seed=132), 4.8, "#B83A2D"),
])

# ---------- S11 (2, 2): Evian 哲学双阶梯物理标尺（同图换变量！P36–P41） ----------
page("S11-evian-ruler", 2, 2)
t_wf36, t_bdy36 = ws(36, "workflow"), ws(36, "birthday")
t_ev37_1, t_cof37, t_forg37, t_ev37_2, t_flp37, t_tho37 = (
    ws(37, "evian", 1), ws(37, "coffee"), ws(37, "forget"), ws(37, "evian", 2), ws(37, "flips"), ws(37, "thoughtful")
)
t_p38, t_lad38, t_rck38, t_sl38, t_clg38, t_avg38, t_dr38, t_best38 = (
    ps(38), ws(38, "ladders"), ws(38, "rock"), ws(38, "slide"), ws(38, "ceiling"), ws(38, "average"), ws(38, "drop"), ws(38, "best")
)
t_cow39, t_pck39, t_fif39 = ws(39, "coworker"), ws(39, "pickleball"), ws(39, "fifteen")
t_pad40, t_chp40, t_pky40 = ws(40, "paddle"), ws(40, "cheap"), ws(40, "picky")
t_sli41, t_car41, t_flg41, t_unex41, t_usf41 = ws(41, "sliced"), ws(41, "carbon"), ws(41, "flagship"), ws(41, "unexpected"), ws(41, "useful")

p36_out = keys((t_lad38 - 0.25, 1.0), (t_lad38 + 0.35, 0.0))
add("u6_wf2Head", 480, 50, "S11-w2h", t=max(t_wf36, t_s11_arr), how="wipe", dur_a=0.72, rot=0.6, scale_w=670.0, opacity=p36_out)
add("u6_giftBotCard", 436, 174, "S11-gbot", t=round(max(t_wf36, t_s11_arr) + 1.20, 3), how="slide", dur_a=0.75, rot=-1.2, scale_w=306.0, opacity=p36_out)
add("u6_coffeeCard", 764, 174, "S11-cof", t=t_cof37, how="slide", dur_a=0.72, rot=-0.8, scale_w=312.0, opacity=p36_out)
add("u6_coffeeDim", 764, 174, "S11-cof-dim", rot=-0.8, scale_w=312.0,
    opacity=keys((0.0, 0.001), (t_forg37, 0.001), (t_forg37 + 0.50, 0.36), (t_p38 - 0.1, 0.36), (t_p38 + 0.50, 0.0)))
add("u6_evianCard", 1096, 174, "S11-evi", t=t_ev37_2, how="pop", dur_a=0.65, rot=1.2, scale_w=324.0, opacity=p36_out)
add_beats("S11-p36b", [
    (t_bdy36, 0.90, hand_d([(466, 434), (700, 430)], seed=141, amp=1.0, step=22), 4.4, "#BE185D"),
    (t_ev37_1, 0.90, hand_d([(796, 224), (1036, 222)], seed=142, amp=1.0, step=22), 4.4, "#D97757"),
    (round(t_forg37 + 0.60, 3), 0.85, hand_d([(796, 424), (1036, 422)], seed=143, amp=1.0, step=22), 4.4, "#B83A2D"),
    (t_flp37, 0.90, arrow_d(1062, 340, 1118, 340, head=16, bend=-10), 5.0, "#1B6E68"),
    (t_tho37, 0.95, ell(1240, 214, 146, 34, seed=144), 4.8, "#1B6E68"),
], opacity=p36_out)

# Phase B (P38–P41 核心双阶梯标尺 — 同图热换变量，全景常驻！)
add("u6_rulerBase", 240, 120, "S11-ruler", t=t_lad38, how="wipe", dur_a=0.80, rot=0.2, scale_w=954.0)
v1_left_op = keys((t_lad38 + 0.2, 0.0), (t_lad38 + 0.8, 1.0), (t_pad40, 1.0), (t_pad40 + 0.45, 0.0))
v1_right_op = keys((t_sl38, 0.0), (t_sl38 + 0.6, 1.0), (t_car41, 1.0), (t_car41 + 0.45, 0.0))
v1_bud_op = keys((t_sl38, 0.0), (t_sl38 + 0.5, 1.0), (t_fif39, 1.0), (t_fif39 + 0.45, 0.0))

add("u6_leftCoffee", 266, 208, "S11-lCof", t=round(t_lad38 + 0.20, 3), how="wipe", dur_a=0.70, scale_w=330.0, opacity=v1_left_op)
add("u6_rightWater", 820, 208, "S11-rWat", t=t_sl38, how="slide", dur_a=0.72, scale_w=330.0, opacity=v1_right_op)
add("u6_budget2", 608, 248, "S11-bud2", t=round(t_sl38 + 0.30, 3), how="pop", dur_a=0.52, scale_w=192.0, opacity=v1_bud_op)
add("u6_evianRule", 244, 546, "S11-rule", t=t_dr38, how="wipe", dur_a=0.75, rot=-0.4, scale_w=940.0,
    opacity=keys((t_dr38, 0.0), (t_dr38 + 0.6, 1.0), (t_unex41, 1.0), (t_unex41 + 0.4, 0.0)))

# 变量组 2 ($15-$30 匹克球拍面清洁擦)
add("u6_briefCard", 244, 44, "S11-brief", t=t_cow39, how="slide", dur_a=0.72, rot=-0.4, scale_w=940.0)
add("u6_budget1530", 608, 248, "S11-bud15", t=t_fif39, how="pop", dur_a=0.55, scale_w=192.0)
add("u6_leftPickle", 266, 208, "S11-lPick", t=t_pad40, how="wipe", dur_a=0.70, scale_w=330.0)
add("u6_stampNoMain", 288, 446, "S11-noMain", t=t_pky40, how="pop", dur_a=0.55, rot=-5.0, scale_w=270.0)
add("u6_rightEraser", 812, 208, "S11-rEra", t=t_car41, how="slide", dur_a=0.78, scale_w=346.0)
add("pcard_05", 390, 526, "S11-pcard5", t=t_unex41, how="pop", dur_a=0.62, rot=0.5, scale_w=516.0)
add_beats("S11-v1bL", [
    (t_rck38, 0.90, ell(416, 448, 150, 34, seed=145), 4.6, "#B83A2D"),
    (t_avg38, 0.85, hand_d([(290, 488), (540, 486)], seed=147, amp=1.0, step=22), 4.4, "#B83A2D"),
], opacity=v1_left_op)
add_beats("S11-v1bR", [
    (t_clg38, 0.90, hand_d([(846, 336), (1112, 334)], seed=146, amp=1.0, step=22), 4.6, "#1B6E68"),
    (t_best38, 0.95, ell(972, 290, 150, 38, seed=148), 5.0, "#D97757"),
], opacity=v1_right_op)
add_beats("S11-v2b", [
    (t_sl38, 0.95, arrow_d(592, 448, 804, 290, head=18, bend=-10), 6.0, "#D97757"),
    (t_pck39, 0.85, hand_d([(640, 102), (980, 100)], seed=149, amp=1.0, step=24), 4.4, "#BE185D"),
    (t_chp40, 0.90, cross_d(280, 260, 568, 496, seed=150), 6.2, "#B83A2D"),
    (t_sli41, 0.85, arrow_d(726, 326, 806, 290, head=16, bend=-6), 5.0, "#1B6E68"),
    (t_flg41, 0.90, ell(972, 324, 158, 60, seed=151), 4.8, "#D97757"),
    (t_usf41, 0.90, hand_d([(846, 464), (1116, 460)], seed=152, amp=1.0, step=22), 4.6, "#1B6E68"),
])

# ---------- S12 (3, 2): 中央原则档案盒 & 5-Min Step → 全景收束（P42–P44） ----------
page("S12-archive-end", 3, 2)
t_same42, t_sep42, t_prin42 = ws(42, "same"), ws(42, "separates"), ws(42, "principles")
t_p43, t_bks43, t_wk43, t_old43, t_lock43, t_duty43, t_dsk43 = (
    ps(43), ws(43, "books"), ws(43, "weekend"), ws(43, "old"), ws(43, "lock"), ws(43, "duty"), ws(43, "desk")
)
t_p44, t_tr44, t_st44, t_cmp44, t_team44, t_five44, t_pick44, t_sng44, t_dec44 = (
    ps(44), ws(44, "tricks"), ws(44, "stale"), ws(44, "compound"), ws(44, "team"), ws(44, "five"), ws(44, "pick"), ws(44, "single"), ws(44, "decision")
)

add("u7_sameModelDim", 510, 46, "S12-same", t=t_s12_arr, how="fade", dur_a=0.65, rot=-0.5, scale_w=670.0)
add("u7_archiveBox", 534, 134, "S12-box", t=round(t_s12_arr + 1.80, 3), how="slide", dur_a=0.78, rot=0.4, scale_w=632.0)

p43_out = keys((t_tr44 - 0.25, 1.0), (t_tr44 + 0.35, 0.0))
add("u7_booksForget", 448, 280, "S12-books", t=t_bks43, how="wipe", dur_a=0.72, rot=-1.2, scale_w=416.0, opacity=p43_out)
add("pcard_01", 910, 282, "S12-in1", t=t_lock43, how="slide", dur_a=0.65, rot=-0.8, scale_w=424.0, opacity=p43_out)
add("pcard_03", 922, 344, "S12-in3", t=round(t_lock43 + 0.65, 3), how="slide", dur_a=0.65, rot=0.6, scale_w=424.0, opacity=p43_out)
add("pcard_05", 934, 406, "S12-in5", t=round(t_lock43 + 1.30, 3), how="slide", dur_a=0.65, rot=-0.4, scale_w=424.0, opacity=p43_out)
add("u7_stampOnDuty", 964, 520, "S12-duty", t=t_duty43, how="pop", dur_a=0.58, rot=-4.0, scale_w=356.0, opacity=p43_out)
add_beats("S12-p42b", [
    (t_sep42, 0.90, arrow_d(830, 114, 830, 142, head=16, bend=0), 4.8, "#D97757"),
    (t_wk43, 0.90, hand_d([(486, 400), (806, 396)], seed=161, amp=1.0, step=22), 4.4, "#B83A2D"),
    (t_old43, 0.85, cross_d(466, 454, 826, 524, seed=162), 5.8, "#B83A2D"),
    (t_dsk43, 0.90, ell(1134, 558, 168, 40, seed=163), 4.6, "#1B6E68"),
], opacity=p43_out)

# P44 常驻终幕（抬高 24px 彻底远离底部字幕安全区！）
add("u7_tricksNote", 448, 274, "S12-tricks", t=t_tr44, how="wipe", dur_a=0.70, rot=-1.2, scale_w=400.0)
add("u7_compoundCard", 888, 274, "S12-comp", t=t_cmp44, how="slide", dur_a=0.78, rot=0.8, scale_w=490.0)
add("u7_fiveMinCard", 472, 530, "S12-5min", t=t_five44, how="slide", dur_a=0.75, rot=-0.4, scale_w=840.0)
add_beats("S12-p44b", [
    (t_st44, 0.85, cross_d(466, 294, 810, 514, seed=164), 6.0, "#B83A2D"),
    (t_team44, 0.90, ell(1124, 496, 210, 32, seed=165), 4.8, "#1B6E68"),
    (t_pick44, 0.85, hand_d([(516, 634), (824, 632)], seed=166, amp=1.0, step=22), 4.2, "#784814"),
    (t_sng44, 0.85, hand_d([(844, 634), (980, 632)], seed=167, amp=1.0, step=20), 4.2, "#1B6E68"),
    (t_dec44, 0.95, hand_d([(1004, 634), (1250, 632)], seed=168, amp=1.0, step=22), 4.4, "#D97757"),
])


# =========================================================================
# 3. 镜头轨迹与小炸路线（纯向下 4×3 蛇形，0 滑步，全程 570–660px，只在 point/walk 动！）
# =========================================================================
cam = [dict(t=0.0, x=880.0, y=440.0, scale=1.21, ease="linear")]


def move_cam(t0: float, t1: float, x: float, y: float, s: float, steps: int = 36):
    q = cam[-1]
    for j in range(1, steps + 1):
        u = j / steps
        k = u ** 3 * (10 - 15 * u + 6 * u * u) if math.hypot(x - q["x"], y - q["y"]) > 400 else u * u * (3 - 2 * u)
        cam.append(dict(
            t=round(t0 + (t1 - t0) * u, 4),
            x=round(q["x"] + k * (x - q["x"]), 2),
            y=round(q["y"] + k * (y - q["y"]), 2),
            scale=round(q["scale"] + k * (s - q["scale"]), 4),
            ease="linear",
        ))


def sc(col_i: int, row_i: int, lx: float, ly: float) -> tuple[float, float]:
    return (col_i * STEP_X + lx, row_i * STEP_Y + ly)


# Row 0: S01(0,0) -> S02(1,0) -> S03(2,0) -> S04(3,0)
move_cam(t_p2, round(t_p2 + 1.15, 3), *sc(0, 0, 935, 438), 1.24)
move_cam(t_seam12, round(t_seam12 + 1.85, 3), *sc(1, 0, 905, 442), 1.21)
move_cam(t_first, round(t_first + 1.15, 3), *sc(1, 0, 865, 438), 1.24)
move_cam(t_second, round(t_second + 1.10, 3), *sc(1, 0, 895, 442), 1.18)

move_cam(t_tr23, t_s3_arr, *sc(2, 0, 880, 442), 1.21)                     # S02 -> S03
move_cam(t_s3_sh, round(t_s3_sh + 3.15, 3), *sc(2, 0, 895, 440), 1.22)    # S03 L->R
move_cam(t_tr34, t_s4_arr, *sc(3, 0, 890, 442), 1.21)                     # S03 -> S04
move_cam(t_s4_sh, round(t_s4_sh + 3.15, 3), *sc(3, 0, 875, 440), 1.22)    # S04 L->R

# Row 1 (DOWN): S05(3,1) -> S06(2,1) -> S07(1,1) -> S08(0,1)
move_cam(t_tr45, t_s5_arr, *sc(3, 1, 890, 442), 1.21)                     # S04 -> S05 (DOWN)
move_cam(t_s5_sh, round(t_s5_sh + 3.15, 3), *sc(3, 1, 905, 440), 1.21)    # S05 R->L
move_cam(t_tr56, t_s6_arr, *sc(2, 1, 875, 442), 1.21)                     # S05 -> S06
move_cam(t_move13, round(t_move13 + 1.10, 3), *sc(2, 1, 860, 438), 1.23)  # S06 point 推近 30->40%
move_cam(t_s6_sh, round(t_s6_sh + 3.15, 3), *sc(2, 1, 905, 442), 1.21)    # S06 R->L
move_cam(t_tr67, t_s7_arr, *sc(1, 1, 885, 442), 1.21)                     # S06 -> S07
move_cam(t_s7_sh, round(t_s7_sh + 3.15, 3), *sc(1, 1, 905, 442), 1.21)    # S07 R->L
move_cam(t_morn19, round(t_morn19 + 1.10, 3), *sc(1, 1, 925, 438), 1.23)  # S07 point 推近 08:00
move_cam(t_tr78, t_s8_arr, *sc(0, 1, 880, 442), 1.21)                     # S07 -> S08
move_cam(t_guard23, round(t_guard23 + 1.10, 3), *sc(0, 1, 865, 438), 1.23) # S08 point 推近群聊
move_cam(t_s8_sh, round(t_s8_sh + 3.15, 3), *sc(0, 1, 905, 442), 1.21)    # S08 R->L

# Row 2 (DOWN): S09(0,2) -> S10(1,2) -> S11(2,2) -> S12(3,2) -> 4x3 全景
move_cam(t_tr89, t_s9_arr, *sc(0, 2, 905, 442), 1.21)                     # S08 -> S09 (DOWN)
move_cam(t_s9_sh, round(t_s9_sh + 3.15, 3), *sc(0, 2, 885, 442), 1.21)    # S09 L->R
move_cam(t_tr9_10, t_s10_arr, *sc(1, 2, 905, 442), 1.21)                  # S09 -> S10
move_cam(t_s10_sh, round(t_s10_sh + 3.15, 3), *sc(1, 2, 885, 442), 1.21)  # S10 L->R
move_cam(t_tr10_11, t_s11_arr, *sc(2, 2, 905, 442), 1.21)                 # S10 -> S11
move_cam(t_lad38, round(t_lad38 + 1.10, 3), *sc(2, 2, 890, 438), 1.23)    # S11 point 推近双阶梯
move_cam(t_s11_sh, round(t_s11_sh + 3.15, 3), *sc(2, 2, 885, 440), 1.21)  # S11 L->R
move_cam(t_tr11_12, t_s12_arr, *sc(3, 2, 905, 442), 1.21)                 # S11 -> S12
move_cam(t_pan0, t_pan1, 3560.0, 1450.0, 0.258, steps=48)                 # 4×3 零辅助线全景拉远！

# 小炸行走路径（全部 0 滑步：水平 319..400 px/s，垂直 384 px/s！）
zig_path = [
    (0.0, *sc(0, 0, 1495, 705)),
    (t_seam12, *sc(0, 0, 1495, 705)),
    (round(t_seam12 + 1.85, 3), *sc(1, 0, 305, 705), "linear"),

    (t_tr23, *sc(1, 0, 305, 705)),
    (t_s3_arr, *sc(2, 0, 220, 705), "linear"),        # 1695 / 4.50 = 377 px/s (0 slip!)
    (t_s3_sh, *sc(2, 0, 220, 705)),
    (round(t_s3_sh + 3.15, 3), *sc(2, 0, 1470, 705), "linear"),  # 1250 / 3.15 = 396 px/s
    (t_tr34, *sc(2, 0, 1470, 705)),
    (t_s4_arr, *sc(3, 0, 230, 705), "linear"),        # 540 / 1.65 = 327 px/s
    (t_s4_sh, *sc(3, 0, 230, 705)),
    (round(t_s4_sh + 3.15, 3), *sc(3, 0, 1470, 705), "linear"),

    (t_tr45, *sc(3, 0, 1470, 705)),
    (t_s5_arr, *sc(3, 1, 1470, 705), "linear"),       # dy=980 / 2.55 = 384 px/s (DOWN!)
    (t_s5_sh, *sc(3, 1, 1470, 705)),
    (round(t_s5_sh + 3.15, 3), *sc(3, 1, 230, 705), "linear"),
    (t_tr56, *sc(3, 1, 230, 705)),
    (t_s6_arr, *sc(2, 1, 1470, 705), "linear"),
    (t_s6_sh, *sc(2, 1, 1470, 705)),
    (round(t_s6_sh + 3.15, 3), *sc(2, 1, 230, 705), "linear"),
    (t_tr67, *sc(2, 1, 230, 705)),
    (t_s7_arr, *sc(1, 1, 1470, 705), "linear"),
    (t_s7_sh, *sc(1, 1, 1470, 705)),
    (round(t_s7_sh + 3.15, 3), *sc(1, 1, 230, 705), "linear"),
    (t_tr78, *sc(1, 1, 230, 705)),
    (t_s8_arr, *sc(0, 1, 1470, 705), "linear"),
    (t_s8_sh, *sc(0, 1, 1470, 705)),
    (round(t_s8_sh + 3.15, 3), *sc(0, 1, 230, 705), "linear"),

    (t_tr89, *sc(0, 1, 230, 705)),
    (t_s9_arr, *sc(0, 2, 230, 705), "linear"),        # dy=980 / 2.55 = 384 px/s (DOWN!)
    (t_s9_sh, *sc(0, 2, 230, 705)),
    (round(t_s9_sh + 3.15, 3), *sc(0, 2, 1470, 705), "linear"),
    (t_tr9_10, *sc(0, 2, 1470, 705)),
    (t_s10_arr, *sc(1, 2, 230, 705), "linear"),
    (t_s10_sh, *sc(1, 2, 230, 705)),
    (round(t_s10_sh + 3.15, 3), *sc(1, 2, 1470, 705), "linear"),
    (t_tr10_11, *sc(1, 2, 1470, 705)),
    (t_s11_arr, *sc(2, 2, 230, 705), "linear"),
    (t_s11_sh, *sc(2, 2, 230, 705)),
    (round(t_s11_sh + 3.15, 3), *sc(2, 2, 1470, 705), "linear"),
    (t_tr11_12, *sc(2, 2, 1470, 705)),
    (t_s12_arr, *sc(3, 2, 230, 705), "linear"),
    (t_pan0, *sc(3, 2, 230, 705)),
    (round(t_pan0 + 1.10, 3), *sc(3, 2, 590, 705), "linear"),   # 360 / 1.10 = 327 px/s (0 slip!)
    (BODY_DUR, *sc(3, 2, 590, 705)),
]

# 小炸动作表（严格对齐每段 walk / point 与全部视觉显现触发！）
zig_acts_raw = [
    # S01 & S02 (exact sample-v3!)
    (0.0, "flip", "left"),
    (t_yet, "shrug", "left"),
    (t_p2, "point", "left"),
    (t_private, "slap", "left"),
    (t_actually, "surprise", "left"),
    (t_seam12, "walk", "right"),
    (round(t_seam12 + 1.85, 3), "present", "right"),
    (t_first, "point", "right"),
    (round(t_debate - 0.25, 3), "slap", "right"),
    (round(t_skip - 0.20, 3), "think", "right"),
    (t_second, "wave", "right"),
    (round(t_second + 1.10, 3), "flip", "right"),
    (round(t_evian - 0.15, 3), "nod", "right"),

    # S03 (P04)
    (t_tr23, "walk", "right"),
    (t_s3_arr, "shrug", "right"),
    (t_pros4, "think", "right"),
    (t_s3_sh, "walk", "right"),
    (round(t_s3_sh + 3.15, 3), "slap", "left"),
    (t_brk4, "nod", "left"),

    # S04 (P05–P07)
    (t_tr34, "walk", "right"),
    (t_s4_arr, "present", "right"),
    (t_rev5, "slap", "right"),
    (t_shiny5, "oops", "right"),
    (t_s4_sh, "walk", "right"),
    (round(t_s4_sh + 3.15, 3), "flip", "left"),
    (t_100m6, "cheer", "left"),
    (t_4m6, "nod", "left"),
    (t_play7, "think", "left"),

    # S05 (P08–P10)
    (t_tr45, "walk", "left"),
    (t_s5_arr, "present", "left"),
    (t_goals8, "slap", "left"),
    (t_fw8, "nod", "left"),
    (t_s5_sh, "walk", "left"),
    (round(t_s5_sh + 3.15, 3), "flip", "right"),
    (t_push9, "panic", "right"),
    (t_notes10, "present", "right"),
    (t_cnt10, "think", "right"),

    # S06 (P11–P16)
    (t_tr56, "walk", "left"),
    (t_s6_arr, "flip", "left"),
    (t_ceil11, "surprise", "left"),
    (t_f12, "slap", "left"),
    (t_s12, "nod", "left"),
    (t_bot13, "present", "left"),
    (t_move13, "point", "left"),
    (t_40_13, "cheer", "left"),
    (t_unt13, "nod", "left"),
    (t_s6_sh, "walk", "left"),
    (round(t_s6_sh + 3.15, 3), "slap", "right"),
    (t_flips14, "cover", "right"),
    (t_bak14, "think", "right"),
    (t_anc15, "present", "right"),
    (t_sec15, "cheer", "right"),
    (t_sub16, "wave", "right"),

    # S07 (P17–P19)
    (t_tr67, "walk", "left"),
    (t_s7_arr, "present", "left"),
    (t_james18, "flip", "left"),
    (t_s7_sh, "walk", "left"),
    (round(t_s7_sh + 3.15, 3), "shrug", "right"),
    (t_two19, "oops", "right"),
    (t_rout19, "surprise", "right"),
    (t_morn19, "point", "right"),
    (t_tweak19, "slap", "right"),
    (t_coach19, "cheer", "right"),

    # S08 (P20–P27)
    (t_tr78, "walk", "left"),
    (t_s8_arr, "present", "left"),
    (t_optA21, "flip", "left"),
    (t_optB21, "slap", "left"),
    (t_h22, "present", "left"),
    (t_guard23, "point", "left"),
    (t_vac23, "shrug", "left"),
    (t_lab24, "flip", "left"),
    (t_perm24, "nod", "left"),
    (t_s8_sh, "walk", "left"),
    (round(t_s8_sh + 3.15, 3), "surprise", "right"),
    (t_p26, "cover", "right"),
    (t_stays26, "slap", "right"),
    (t_ast26, "cheer", "right"),
    (t_cat27, "panic", "right"),
    (t_two27, "slap", "right"),

    # S09 (P28–P30)
    (t_tr89, "walk", "right"),
    (t_s9_arr, "shrug", "right"),
    (t_s9_sh, "walk", "right"),
    (round(t_s9_sh + 3.15, 3), "slap", "left"),
    (t_tea29, "flip", "left"),
    (t_chat30, "think", "left"),
    (t_resp30, "nod", "left"),

    # S10 (P31–P35)
    (t_tr9_10, "walk", "right"),
    (t_s10_arr, "flip", "right"),
    (t_mun32, "slap", "right"),
    (t_dal33, "present", "right"),
    (t_s10_sh, "walk", "right"),
    (round(t_s10_sh + 3.15, 3), "think", "left"),
    (t_sec34, "nod", "left"),
    (t_flip35, "push", "left"),
    (t_cus35, "slap", "left"),

    # S11 (P36–P41)
    (t_tr10_11, "walk", "right"),
    (t_s11_arr, "present", "right"),
    (t_cof37, "oops", "right"),
    (t_ev37_2, "cheer", "right"),
    (t_lad38, "point", "right"),
    (t_dr38, "slap", "right"),
    (t_s11_sh, "walk", "right"),
    (round(t_s11_sh + 3.15, 3), "flip", "left"),
    (t_pad40, "oops", "left"),
    (t_pky40, "slap", "left"),
    (t_car41, "cheer", "left"),
    (t_unex41, "nod", "left"),

    # S12 (P42–P44)
    (t_tr11_12, "walk", "right"),
    (t_s12_arr, "present", "right"),
    (t_bks43, "oops", "right"),
    (t_lock43, "slap", "right"),
    (t_duty43, "cheer", "right"),
    (t_tr44, "flip", "right"),
    (t_cmp44, "cheer", "right"),
    (t_five44, "slap", "right"),
    (t_pan0, "walk", "right"),
    (round(t_pan0 + 1.10, 3), "wave", "right"),
]

# 确保动作时间严格递增（同时保护 walk 起点与终点不被冲掉）
cleaned_acts = [zig_acts_raw[0]]
for a in zig_acts_raw[1:]:
    if a[0] > cleaned_acts[-1][0] + 0.05:
        cleaned_acts.append(a)
    elif a[1] == "walk":
        cleaned_acts[-1] = a

# 31.5s 之后的长站位停顿拆成自然手势节拍（每 ~1.80s 换一次反应，不碰 walk、不插 idle、不碰已定调的 S01–S02）
BEAT_GESTURES = ["nod", "think", "flip", "shrug", "slap", "surprise", "oops", "cheer", "push"]
dense_acts: list[tuple[float, str, str]] = []
g_idx = 0
for idx, (s, act, face) in enumerate(cleaned_acts):
    e = cleaned_acts[idx + 1][0] if idx + 1 < len(cleaned_acts) else BODY_DUR
    dense_acts.append((s, act, face))
    if s >= 31.5 and act not in {"walk", "idle"} and (e - s) > 2.15:
        t_cur = round(s + 1.80, 3)
        prev_act = act
        while t_cur <= e - 0.65:
            cand = BEAT_GESTURES[g_idx % len(BEAT_GESTURES)]
            g_idx += 1
            if cand == prev_act:
                cand = BEAT_GESTURES[g_idx % len(BEAT_GESTURES)]
                g_idx += 1
            dense_acts.append((t_cur, cand, face))
            prev_act = cand
            t_cur = round(t_cur + 1.80, 3)

zig_actions = [(s, e, a, f) for (s, a, f), (e, _, _) in zip(dense_acts, dense_acts[1:] + [(BODY_DUR, None, None)])]
Z = zig(zig_path, zig_actions)

# 31.5s 之后的页面右上角手帐进度标（仅落在右上空白页边 x=1390..1610, y=28，
# 绝不触碰任何卡片或文字，绝不因卡片切幕而悬空；用 grow/wipe/slide_x/pop 平衡出场方式分布）
station_holds = [
    (2, t_s3_arr, t_tr34),
    (3, t_s4_arr, t_tr45),
    (4, t_s5_arr, t_tr56),
    (5, t_s6_arr, t_tr67),
    (6, t_s7_arr, t_tr78),
    (7, t_s8_arr, t_tr89),
    (8, t_s9_arr, t_tr9_10),
    (9, t_s10_arr, t_tr10_11),
    (10, t_s11_arr, t_tr11_12),
    (11, t_s12_arr, t_pan0),
]
MARGIN_TABS = [
    ("acc_pin_teal", "grow", 30.0),
    ("acc_pin_orange", "grow", 28.0),
    ("acc_pin_gold", "pop", 30.0),
    ("acc_tape_tab", "wipe", 44.0),
    ("acc_arrow_tag", "slide_x", 34.0),
]


def _first_t(el: dict) -> float | None:
    ts = []
    for k in ("translateX", "translateY", "x", "y", "rotate", "opacity", "scale", "wipe", "src"):
        tr = el.get(k)
        if isinstance(tr, dict) and "keys" in tr and tr["keys"]:
            ts.append(tr["keys"][0]["t"])
    for p in el.get("paths", []):
        dr = p.get("draw")
        if isinstance(dr, dict) and "keys" in dr and dr["keys"]:
            ts.append(dr["keys"][0]["t"])
    if ts:
        return min(ts)
    sh = el.get("show") or []
    return sh[0].get("from") if sh else None


acc_i = 0
for st_idx, t_arr, t_leave in station_holds:
    st = stations[st_idx]
    ev_ts = sorted(t for el in st["elements"] if (t := _first_t(el)) is not None and t_arr - 0.1 <= t <= t_leave)
    marks = [t_arr + 0.15, *ev_ts, t_leave - 0.35]
    # 每站右上空白页边最多排 6 枚清爽手帐进度小点（仅填补 >5.2s 的长间隔）
    slot = 0
    for a, b in zip(marks, marks[1:]):
        if b - a <= 5.20 or slot >= 6:
            continue
        t_ins = round((a + b) / 2.0, 3)
        if t_ins < t_arr + 0.30 or t_ins > t_leave - 0.45:
            continue
        img_name, mode, target_w = MARGIN_TABS[acc_i % len(MARGIN_TABS)]
        acc_i += 1
        im_w, im_h = Image.open(OUT / f"{img_name}.png").size
        aw = target_w
        ah = round((im_h / im_w) * target_w, 1)
        cx = 1396.0 + slot * 36.0
        cy = 34.0
        slot += 1
        el_acc = dict(
            type="image",
            id=f"S{st_idx + 1}-tab-{slot}",
            src=A + f"assets/{img_name}.png",
            x=round(cx - 12, 1),
            y=round(cy - 12, 1),
            width=round(aw, 1),
            height=round(ah, 1),
            rotate=0.0,
            show=[{"from": round(max(t_ins - 0.02, 0.0), 4)}],
        )
        dur_a = 0.58
        if mode == "grow":
            el_acc["scale"] = keys((t_ins, 0.06), (t_ins + dur_a * 0.62, 1.06), (t_ins + dur_a, 1.0))
            el_acc["style"] = {"transformOrigin": "50% 50%"}
        elif mode == "wipe":
            el_acc["wipe"] = keys((t_ins, 0.0), (t_ins + dur_a * 0.5, 0.52), (t_ins + dur_a, 1.0))
        elif mode == "slide_x":
            el_acc["translateX"] = keys((t_ins, -24.0), (t_ins + dur_a * 0.68, 2.0), (t_ins + dur_a, 0.0))
            el_acc["opacity"] = keys((t_ins, 0.0), (t_ins + dur_a * 0.45, 1.0))
        else:
            el_acc["scale"] = keys((t_ins, 0.08), (t_ins + dur_a * 0.58, 1.08), (t_ins + dur_a, 1.0))
            el_acc["opacity"] = keys((t_ins, 0.0), (t_ins + 0.08, 1.0))
            el_acc["style"] = {"transformOrigin": "50% 50%"}
        st["elements"].append(el_acc)

# =========================================================================
# 4. 两层音效（~4.4 个/分钟，相邻间隔 ≥ 1.2s，最长空档 ≤ 22s，读图留白处用清脆响度防静音！）
# =========================================================================
S_HEAVY = [
    (A + "assets/stamp_hit.wav", 1.0),
    ("sfx/kenney/book-place-1.wav", 0.22),
    ("sfx/kenney/card-place-4.wav", 0.24),
    ("sfx/kenney/book-place-2.wav", 0.22),
    ("sfx/kenney/soft-thud-1.wav", 0.16),
]
S_LIGHT = [
    (A + "assets/page_turn.wav", 1.0),
    (A + "assets/card_slide.wav", 1.0),
    (A + "assets/card_place.wav", 1.0),
    (A + "assets/brass_click.wav", 1.0),
    (A + "assets/pencil.wav", 1.0),
    ("sfx/kenney/book-flip-1.wav", 0.14),
    ("sfx/kenney/card-place-2.wav", 0.15),
    ("sfx/kenney/card-shove-1.wav", 0.14),
    ("sfx/made/zoom-air.wav", 0.12),
]
S_CRISP = [
    (A + "assets/brass_click.wav", 1.0),
    (A + "assets/card_place.wav", 1.0),
    ("sfx/kenney/card-place-4.wav", 0.22),
    ("sfx/kenney/book-place-1.wav", 0.20),
]

sfx_plan: list[tuple[float, str]] = [
    # U1
    (round(t_push - 0.02, 3), "H"),
    (round(t_seam12 + 0.45, 3), "L"),
    (round(t_tr23 + 0.35, 3), "L"),
    (round(t_brk4 - 0.10, 3), "H"),
    # U2
    (round(t_tr34 + 0.85, 3), "L"),    # 距上一声 >= 1.2s
    (round(t_toys5 + 0.25, 3), "H"),
    (round(t_100m6 + 0.30, 3), "L"),
    (round(t_tr45 + 0.40, 3), "L"),
    (round(t_fw8 + 0.40, 3), "H"),
    (round(t_push9 + 0.35, 3), "L"),
    (round(t_tr56 + 0.35, 3), "L"),
    (round(t_ceil11 + 0.30, 3), "H"),
    (round(t_f12 + 0.35, 3), "L"),
    (round(t_move13 + 0.40, 3), "L"),
    (round(t_40_13 + 0.40, 3), "H"),
    (round(pe(13) + 0.50, 3), "C"),    # 填 P13 1.09s 留白（清晰过 -40dBFS）
    (round(t_brings14 + 0.35, 3), "H"),
    (round(t_anc15 + 0.35, 3), "L"),
    (round(t_sec15 + 0.40, 3), "H"),
    (round(t_tr67 + 0.35, 3), "L"),
    # U3
    (round(t_james18 + 0.35, 3), "L"),
    (round(t_morn19 - 0.35, 3), "H"),
    (round(t_coach19 + 0.35, 3), "H"),
    # U4
    (round(t_tr78 + 0.40, 3), "L"),
    (round(t_optA21 + 0.40, 3), "L"),  # 补齐 299-330s 间隙
    (round(t_up21 + 0.35, 3), "H"),
    (round(t_h22 + 0.40, 3), "L"),
    (round(t_guard23 + 0.40, 3), "H"),
    (round(t_vac23 + 0.35, 3), "L"),   # 补齐 352-377s 间隙
    (round(t_lab24 + 0.40, 3), "H"),
    (round(t_perm24 + 0.35, 3), "L"),
    (round(t_ideal25 + 0.35, 3), "H"),
    (round(pe(26) + 0.50, 3), "C"),    # 填 P26 1.07s 留白（清晰过 -40dBFS）
    (round(t_two27 + 0.35, 3), "H"),
    (round(pe(27) + 0.52, 3), "C"),    # 填 P27 1.15s 留白（清晰过 -40dBFS）
    # U5
    (round(t_foot29 + 0.40, 3), "H"),
    (round(t_chat30 + 0.35, 3), "L"),
    (round(t_tr9_10 + 0.35, 3), "L"),
    (round(t_voss31 + 0.40, 3), "H"),
    (round(t_mun32 + 0.40, 3), "L"),
    (round(t_dal33 + 0.40, 3), "L"),
    (round(t_app34 + 0.40, 3), "H"),
    (round(t_cmf34 + 0.35, 3), "L"),   # 补齐 536-568s 间隙
    (round(t_cus35 + 0.35, 3), "H"),
    # U6
    (round(t_tr10_11 + 0.40, 3), "L"),
    (round(t_cof37 + 0.40, 3), "L"),   # 补齐 571-601s 间隙
    (round(t_ev37_2 + 0.35, 3), "H"),
    (round(t_sl38 + 0.40, 3), "L"),
    (round(pe(38) + 0.50, 3), "C"),    # 填 P38 1.05s 留白（清晰过 -40dBFS）
    (round(t_cow39 + 0.40, 3), "L"),   # 补齐 634-658s 间隙
    (round(t_pky40 + 0.35, 3), "H"),
    (round(t_car41 + 0.40, 3), "H"),
    # U7
    (round(t_tr11_12 + 0.40, 3), "L"),
    (round(t_wk43 + 0.40, 3), "L"),
    (round(t_duty43 + 0.35, 3), "H"),
    (round(t_pick44 + 0.40, 3), "H"),
    (round(pe(44) + 0.50, 3), "C"),    # 填全景拉远留白（736.92s）
]

sfx = []
hi, li, ci = 0, 0, 0
prev_src = ""
for t_at, kind in sorted(sfx_plan, key=lambda x: x[0]):
    pool = S_HEAVY if kind == "H" else (S_CRISP if kind == "C" else S_LIGHT)
    idx_ref = hi if kind == "H" else (ci if kind == "C" else li)
    src, vol = pool[idx_ref % len(pool)]
    idx_ref += 1
    if src == prev_src:
        src, vol = pool[idx_ref % len(pool)]
        idx_ref += 1
    if kind == "H":
        hi = idx_ref
    elif kind == "C":
        ci = idx_ref
    else:
        li = idx_ref
    prev_src = src
    sfx.append(dict(src=src, at=t_at, volume=vol))

audio = [dict(src=A + "narration/voice-master.wav", at=0.0, end=BODY_DUR, **{"from": 0.0})]

layout = dict(
    version=1,
    decor=[],
    canvas=dict(
        width=STEP_X * 4 + 280,
        height=STEP_Y * 3 + 220,
        color="paper",
        paper=dict(src=A + "assets/graphPaper.png", tile=dict(width=1440, height=960)),
    ),
    stations=stations,
)
route = dict(
    version=1,
    duration=BODY_DUR,
    frame=dict(width=1920, height=1080),
    camera=dict(keys=cam),
    zig=Z,
    audio=audio,
    sfx=sfx,
)
write(BODY_DIR / "layout.json", layout)
write(BODY_DIR / "route.json", route)

if FILM_DIR.exists():
    shutil.rmtree(FILM_DIR)

subprocess.run(
    [
        "npm", "run", "--silent", "outro", "--",
        "--data", str(BODY_DIR),
        "--outro", str(EP.parents[1] / "outro/outro.json"),
        "--at", f"{OUTRO_AT:.3f}",
        "--out", str(FILM_DIR),
    ],
    cwd=str(EP.parents[1] / "stage"),
    env={**os.environ, "RAYCHUI_MEDIA_ROOT": str(MEDIA)},
    check=True,
)

# ---------- 5. 生成整片 media.sha256 ----------
def used_images(elements):
    for el in elements:
        if el.get("type") == "image" and el["src"].startswith(A):
            yield OUT / Path(el["src"]).name
        yield from used_images(el.get("children", []))


film_layout = load(FILM_DIR / "layout.json")
files = sorted({OUT / "graphPaper.png", *(p for st in film_layout["stations"] for p in used_images(st["elements"]))})
sample_layout = load(EP / "sample/data/layout.json")
files = sorted({*files, *(p for st in sample_layout["stations"] for p in used_images(st["elements"]))})
files += sorted((OUT.parent / "sources").glob("*.jpg"))
files += sorted(OUT.glob("*.wav"))
files += sorted((OUT.parent / "narration").glob("*.wav"))
outro_manifest = (EP.parents[1] / "outro/media.sha256").read_text(encoding="utf-8")
for s in sfx:
    if not s["src"].startswith(A) and s["src"] not in outro_manifest:
        p_sfx = MEDIA / s["src"]
        if p_sfx.is_file():
            files.append(p_sfx)
files = sorted(set(files))

(EP / "media.sha256").write_text(
    "".join(hashlib.sha256(x.read_bytes()).hexdigest() + "  " + str(x.relative_to(MEDIA)) + "\n" for x in files),
    encoding="utf-8",
)
film_route = load(FILM_DIR / "route.json")
total_els = sum(len(st["elements"]) for st in stations)
print(
    f"Built FULL EP12 film cleanly: body={BODY_DUR:.3f}s, total_with_outro={film_route['duration']:.3f}s "
    f"({round(film_route['duration']*60)} frames), {len(stations)} stations, {total_els} elements, "
    f"{len(sfx)} body SFX, {len(files)} media files hashed."
)
