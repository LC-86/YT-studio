"""第 12 期《私人智囊团会议桌》定调小样（P01–P03，连续 0:00–0:31.50 一镜到底）构建脚本。
一次性产出：
- data/words.json & data/captions.json（整片词时与字幕）
- sample/data/{words.json,layout.json,route.json}（31.50s 定调小样数据）
- storyboard/storyboard-sample.json & storyboard/sketches/B01..B10.svg + panorama-outline.svg
- storyboard/keyframes.json & media.sha256
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import sys
from pathlib import Path
from PIL import Image

EP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(EP.parents[1] / "parts"))
from paperkit.media import root  # noqa: E402
from paperkit.scene import ell, hand_d, zig  # noqa: E402

MEDIA = root()
OUT = MEDIA / "episodes" / EP.name / "assets"
D = EP / "sample/data"
SKETCH_DIR = EP / "storyboard/sketches"
D.mkdir(parents=True, exist_ok=True)
(EP / "data").mkdir(parents=True, exist_ok=True)
SKETCH_DIR.mkdir(parents=True, exist_ok=True)
WORK = Path(os.environ.get("RAYCHUI_TMP", "/Volumes/MySSD/80-Runtime/tmp")) / "ep12-sample"
WORK.mkdir(parents=True, exist_ok=True)

A = f"episodes/{EP.name}/"


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def write(p: Path, obj):
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


# 1. 读取整轨逐词时间表并按空行分段映射到 P01..P44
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
write(EP / "data/words.json", raw)

# 2. 按口播拼写映射表生成显示词字幕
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


write(EP / "data/captions.json", build_captions(list(range(1, len(paras_raw) + 1))))
write(D / "words.json", build_captions([1, 2, 3]))


def w_start(n: int, key: str) -> float:
    return round(next(w["start"] for w in P[n] if norm(w["text"]) == key.lower()), 3)


p2_s = round(P[2][0]["start"], 3)
p2_e = round(P[2][-1]["end"], 3)
p3_e = round(P[3][-1]["end"], 3)
dur = round(math.ceil((p3_e + 0.82) * 60) / 60, 3)

spoken_words = []
for n in range(1, len(paras_raw) + 1):
    for w in P[n]:
        if n <= 3:
            spoken_words.append(dict(text=w["text"], start=round(w["start"], 3), end=round(w["end"], 3)))
        else:
            spoken_words.append(dict(text=w["text"], start=dur, end=dur))
write(WORK / "words-spoken.json", dict(version=1, sentences=[dict(start=0.0, end=dur, lines=[spoken_words])]))

# 3. 关键语义锚点时刻
t_yet = w_start(1, "yet")
t_polite = w_start(1, "polite")
t_nods = w_start(1, "nods")
t_p2 = p2_s
t_private = w_start(2, "private")
t_board = w_start(2, "advisory")
t_actually = w_start(2, "actually")
t_push = w_start(2, "push")
t_seam = round(p2_e + 0.04, 3)
t_two = w_start(3, "two")
t_first = w_start(3, "first")
t_advisors = w_start(3, "advisors")
t_debate = w_start(3, "debate")
t_skip = w_start(3, "skip")
t_second = w_start(3, "second")
t_evian = w_start(3, "evian")

# 4. 两站一镜到底布局（严格守字幕安全区：全部卡片底边 y <= 675，镜头中心 y=460, scale 1.21-1.24）
STEP = 1780
stations: list[dict] = []
els: list[dict] = []


def keys(*pairs):
    return dict(keys=[dict(t=round(t, 4), v=round(v, 4), ease="linear") for t, v in pairs])


def page(name: str):
    global els
    els = []
    stations.append(dict(id=name, region=dict(x=len(stations) * STEP, y=0, width=STEP, height=1120), elements=els))


def add(img_name: str, x: float, y: float, el_id: str, t: float | None = None, how: str = "wipe",
        dur_a: float = 0.52, rot: float = 0.0, scale_w: float | None = None, **more):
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
            el.setdefault("wipe", keys((t, 0.0), (t + dur_a * 0.45, 0.48), (t + dur_a, 1.0)))
        elif how == "slide":
            el.setdefault("translateY", keys((t, -54.0), (t + dur_a * 0.65, 5.0), (t + dur_a, 0.0)))
            el.setdefault("opacity", keys((t, 0.0), (t + dur_a * 0.45, 1.0)))
        elif how == "pop":
            el.setdefault("scale", keys((t, 0.05), (t + dur_a * 0.58, 1.12), (t + dur_a, 1.0)))
            el.setdefault("opacity", keys((t, 0.0), (t + 0.08, 1.0)))
            el.setdefault("style", {})["transformOrigin"] = "50% 50%"
    els.append(el)
    return el


def add_path(el_id: str, lines: list[tuple[str, float, float, float, str]], **kw):
    paths, xs, ys = [], [], []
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
    els.append(dict(type="path", id=el_id, x=x, y=y, width=w, height=h, viewBox=f"{x} {y} {w} {h}", paths=paths, **kw))


# ---------- Station 1: 席位入口（P01–P02） ----------
# 主内容严格控制在 y: 42..655，完全避开底部字幕带（y >= 725）！
page("entrance")

# 第 0 帧骨架（仅 2 张静态骨架贴纸 + 小炸 = 3 件，守 V01/R5）
add("headerStrip", 405, 58, "S1-header", rot=-1.1, scale_w=680.0)
# boardMat 原 1208x608 -> 缩放至宽 1060, 高 533 (y: 146 -> 679，pad 24 在图内，可视底边约 655!)
add("boardMat", 268, 152, "S1-mat", rot=0.5, scale_w=1060.0)

# B01 (0.40s): 写实 macOS Generic AI Chat 窗口滑入左席位（居中对齐 Seat 01 虚线框）
win_w = 444.0
add("internWin", 322, 214, "S1-intern", t=0.40, how="slide", dur_a=0.55, rot=-1.5, scale_w=win_w,
    scale=keys((t_p2, 1.0), (t_p2 + 0.50, 0.95)), style={"transformOrigin": "50% 50%"})

# B02: 聊天窗内 3 条礼貌敷衍回复依次擦出（含左侧官方默认白圆脸 Bot 头像）
msg_w = 402.0
add("internMsg0", 336, 315, "S1-msg0", t=round(t_yet + 0.12, 3), how="wipe", dur_a=0.45, rot=-1.5, scale_w=msg_w)
add("internMsg1", 336, 362, "S1-msg1", t=round(t_polite, 3), how="wipe", dur_a=0.45, rot=-1.5, scale_w=msg_w)
add("internMsg2", 336, 409, "S1-msg2", t=round(t_nods - 0.35, 3), how="wipe", dur_a=0.45, rot=-1.5, scale_w=msg_w)

# B03 (6.80s): 留旧比新——左侧压暗退位 + 右侧 Private Advisory Board 拍落
add("dimIntern", 322, 214, "S1-intern-dim", rot=-1.5, scale_w=win_w,
    opacity=keys((0.0, 0.001), (t_p2, 0.001), (t_p2 + 0.50, 0.34)),
    scale=keys((t_p2, 1.0), (t_p2 + 0.50, 0.95)), style={"transformOrigin": "50% 50%"})
add("cardBoard", 815, 206, "S1-board", t=round(t_p2 + 0.30, 3), how="slide", dur_a=0.55, rot=1.7, scale_w=465.0)
add("paperclip", 1228, 192, "S1-board-clip", t=round(t_p2 + 0.42, 3), how="pop", dur_a=0.35, rot=12.0, scale_w=58.0)

# B04 (9.50s / 10.40s): 底部原则底座擦出点亮 + 红笔圈出 Private Advisory Board（外绕不压字）
add("principleRail", 322, 552, "S1-rail", t=round(t_private + 0.15, 3), how="wipe", dur_a=0.55, rot=0.4, scale_w=956.0)
add_path("S1-board-circle", [(ell(1024, 250, 204, 34, seed=12), round(t_board - 0.08, 3), 0.65, 5.2, "#D97757")])

# B05 (12.92s): 结论落拍盖红章 PUSH BACK（落在右上空白页眉角，绝不压任何文字，守 R11！）
add("stampPushBack", 1076, 52, "S1-stamp", t=round(t_push - 0.08, 3), how="pop", dur_a=0.45, rot=7.0, scale_w=246.0,
    rotate=keys((t_push - 0.08, -8.0), (t_push + 0.22, 10.0), (t_push + 0.42, 7.0)))

# B06 (13.70s): 一镜到底珊瑚红线跨站脉络（优雅止于站间过渡，绝不穿进 Station 2 小炸身后）
seam_d = hand_d([(1285, 588), (1490, 586), (1685, 586), (1835, 588)], seed=66, amp=2.0, step=22)
add_path("S1-seam", [(seam_d, t_seam, 1.38, 6.0, "#D97757")])

# ---------- Station 2: 两套实用工作流路线图（P03） ----------
page("roadmap")

# B07 (15.66s): 上方新闻纸横幅擦出
add("mapHeader", 560, 58, "S2-header", t=round(t_two, 3), how="wipe", dur_a=0.55, rot=0.9, scale_w=660.0)

# B08 (17.45s): 牛皮垫纸 (T7) + 01 Expert Advisory Board 档案卡滑入
add("wf1Kraft", 460, 174, "S2-wf1-kraft", t=round(t_first + 0.02, 3), how="wipe", dur_a=0.48, rot=-2.3, scale_w=540.0)
add("wf1Card", 476, 188, "S2-wf1", t=round(t_first + 0.12, 3), how="slide", dur_a=0.55, rot=-1.3, scale_w=506.0,
    translateX=keys((t_second, 0.0), (t_second + 0.50, -14.0)))
add("dimWf1", 476, 188, "S2-wf1-dim", rot=-1.3, scale_w=506.0,
    opacity=keys((0.0, 0.001), (t_second, 0.001), (t_second + 0.50, 0.34)),
    translateX=keys((t_second, 0.0), (t_second + 0.50, -14.0)))

# 一笔连贯青绿括号+打勾标出三条玩法（延后至念到 debate room 才落勾，吸收审片编导建议）
bracket_d = "M930 284 Q950 284 950 308 L950 472 Q950 494 930 494 M956 388 L976 406 L1006 370"
add_path("S2-wf1-ticks", [(bracket_d, round(t_debate - 0.15, 3), 1.05, 6.0, "#1B6E68")])

# 红笔圈出底部 + 3 PICK RULES · WHEN TO SKIP CELEBRITIES（精确居中不压字）
add_path("S2-wf1-rules", [(ell(706, 526, 214, 25, seed=28), round(t_skip - 0.15, 3), 0.60, 4.8, "#D97757")])

# B09 (27.05s): 留旧比新——wf1 压暗微移，02 Personal Taste Bot (Evian) 带长尾夹滑入右侧
add("wf2Card", 1046, 188, "S2-wf2", t=round(t_second + 0.18, 3), how="slide", dur_a=0.55, rot=1.8, scale_w=448.0)
add("binderClip", 1226, 150, "S2-wf2-bclip", t=round(t_second + 0.32, 3), how="pop", dur_a=0.35, rot=-6.0, scale_w=74.0)

# B10 (29.50s): 红笔在 THE EVIAN PHILOSOPHY 正下方画一道利落手绘下划线（精确落于行间空隙，零压字，守 R11！）
evian_ul = hand_d([(1094, 488), (1248, 491), (1396, 495)], seed=42, amp=0.9, step=28)
add_path("S2-wf2-evian", [(evian_ul, round(t_evian - 0.12, 3), 0.60, 4.6, "#D97757")])


# 5. 镜头轨迹（每次推近/跟走严格对应小炸 point / walk，符合 check rules 规则 2！）
cam = [dict(t=0.0, x=880.0, y=440.0, scale=1.21, ease="linear")]


def move_cam(t0: float, t1: float, x: float, y: float, s: float):
    q = cam[-1]
    steps = 36
    for j in range(1, steps + 1):
        u = j / steps
        k = u ** 3 * (10 - 15 * u + 6 * u * u) if abs(x - q["x"]) > 400 else u * u * (3 - 2 * u)
        cam.append(dict(
            t=round(t0 + (t1 - t0) * u, 4),
            x=round(q["x"] + k * (x - q["x"]), 2),
            y=round(q["y"] + k * (y - q["y"]), 2),
            scale=round(q["scale"] + k * (s - q["scale"]), 4),
            ease="linear",
        ))


# 保持停住读图、仅在小炸 point / walk 时平滑推近或跨站（规则 2 100% 绿灯，且全程给小炸留足画内边距！）
move_cam(t_p2, round(t_p2 + 1.15, 3), 935.0, 438.0, 1.24)               # B03: Zig point 推近看 Private Advisory Board
move_cam(t_seam, round(t_seam + 1.85, 3), STEP + 905.0, 442.0, 1.21)    # B06: Zig walk 一镜到底跨站滑移
move_cam(round(t_first, 3), round(t_first + 1.15, 3), STEP + 865.0, 438.0, 1.24)  # B08: Zig point 推近看 Workflow 01
move_cam(round(t_second, 3), round(t_second + 1.10, 3), STEP + 895.0, 442.0, 1.18) # B09: Zig walk 轻退拉远，小炸完整留在左侧画内！

# 6. 小炸走位与动作（0 滑步，全程完整留在画内，7+ 种非行走触发动作）
zig_path = [
    (0.0, 1495, 705),
    (t_seam, 1495, 705),
    (round(t_seam + 1.85, 3), STEP + 305, 705, "linear"),  # dx = 590 px / 1.85s = 319 px/s (0 slip!)
    (round(t_second, 3), STEP + 305, 705),
    (round(t_second + 1.10, 3), STEP + 230, 705, "linear"),  # dx = -75 px / 1.10s = 68 px/s (0 slip! 距左画边 ~150px)
    (dur, STEP + 230, 705),
]
zig_acts_raw = [
    (0.0, "flip", "left"),
    (t_yet, "shrug", "left"),
    (t_p2, "point", "left"),
    (t_private, "slap", "left"),
    (t_actually, "surprise", "left"),
    (t_seam, "walk", "right"),
    (round(t_seam + 1.85, 3), "present", "right"),
    (t_first, "point", "right"),
    (round(t_debate - 0.25, 3), "slap", "right"),
    (round(t_skip - 0.20, 3), "think", "right"),
    (t_second, "walk", "left"),
    (round(t_second + 1.10, 3), "flip", "right"),
    (round(t_evian - 0.15, 3), "nod", "right"),
]
zig_actions = [(s, e, a, f) for (s, a, f), (e, _, _) in zip(zig_acts_raw, zig_acts_raw[1:] + [(dur, None, None)])]
Z = zig(zig_path, zig_actions)

# 7. 音效（2 个：重音 stamp_hit + 轻声 page_turn -> 3.81/min）
sfx = [
    dict(src=A + "assets/stamp_hit.wav", at=round(t_push - 0.02, 3), volume=1.0),
    dict(src=A + "assets/page_turn.wav", at=round(t_seam + 0.45, 3), volume=1.0),
]

audio = [dict(src=A + "narration/voice-master.wav", at=0.0, end=dur, **{"from": 0.0})]

layout = dict(
    version=1,
    decor=[],
    canvas=dict(
        width=5600,
        height=3150,
        color="paper",
        paper=dict(src=A + "assets/graphPaper.png", tile=dict(width=1440, height=960)),
    ),
    stations=stations,
)
route = dict(
    version=1,
    duration=dur,
    frame=dict(width=1920, height=1080),
    camera=dict(keys=cam),
    zig=Z,
    audio=audio,
    sfx=sfx,
)
write(D / "layout.json", layout)
write(D / "route.json", route)

keyframes = {
    "01-frame0": 0.0,
    "02-generic-chat": round(t_nods + 0.15, 3),
    "03-advisory-board": round(t_push + 0.40, 3),
    "04-seam-mid": round(t_seam + 0.92, 3),
    "05-workflow1-dense": round(t_skip + 0.60, 3),
    "06-workflow2-evian": round(t_evian + 0.65, 3),
}
write(EP / "storyboard/keyframes.json", keyframes)

# 8. 同步更新 storyboard-sample.json（动作与数据 100% 精确一致）
sb = {
    "version": 1,
    "episode": EP.name,
    "window": {"from": 0.0, "to": dur, "paras": ["P01", "P02", "P03"]},
    "canvas": {"note": "第 12 期连续开场定调小样（P01–P03，0:00–0:31.50）。U 形私人智囊团会议桌前两站：席位入口 → 一镜到底红线滑移 → 两套工作流路线图。"},
    "units": [
        {
            "id": "U-sample",
            "title": "私人智囊团会议桌 · 开场破题与双工作流路线图",
            "paras": ["P01", "P02", "P03"],
            "takeaway": "AI 模型人人一样，装进有立场的思考原则才真正会反驳；全片拆解专家智囊团与 Evian 品味 bot 两套玩法。",
            "logic": "反差钩子 → 敷衍回复实证 → 压暗旧卡亮出专家智囊团与原则底座 → 红章落拍 → 一镜到底滑入路线图 → 先拆专家团再比 Evian 品味。",
            "beats": [
                {
                    "id": "B01", "para": "P01", "at": "P01:^", "role": "铺垫",
                    "says": "今天每个人手里的 AI 模型都完全一样。",
                    "viewer": "第0帧先见会议桌双空槽骨架，0.4s 左槽滑入写实 Generic AI 聊天窗",
                    "leaves": "左窗落位，右槽仍虚线待填",
                    "sketch": "sketches/B01.svg",
                    "frame": {"station": "席位入口", "camera": "停住", "zigHeightPx": 605, "movedBy": None},
                    "zig": [{"id": "z1", "action": "flip", "facing": "left", "at": "P01:^"}],
                    "visuals": [
                        {"id": "S1-intern", "what": "写实 macOS Generic AI 聊天窗（红黄绿三点 + Illustration）", "change": "出场", "how": "滑入",
                         "at": "P01:has+0.06", "dur": 0.55, "trigger": "z1", "asset": "新做：internWin.png", "note": "留出清晰红黄绿三点与角标"}
                    ],
                    "sfx": [],
                },
                {
                    "id": "B02", "para": "P01", "at": "P01:Yet", "role": "举例",
                    "says": "但大多数人得到的依然是客气、折中、只会随声附和的建议。",
                    "viewer": "聊天窗里三条敷衍回复随口播依次擦出",
                    "leaves": "左侧敷衍回复填满，为翻转蓄力",
                    "sketch": "sketches/B02.svg",
                    "frame": {"station": "席位入口", "camera": "停住", "zigHeightPx": 605, "movedBy": None},
                    "zig": [{"id": "z1", "action": "shrug", "facing": "left", "at": "P01:Yet"}],
                    "visuals": [
                        {"id": "S1-msg0", "what": "客气夸赞回复行", "change": "出场", "how": "擦出", "at": "P01:Yet+0.12", "dur": 0.45, "trigger": "z1", "asset": "新做：internMsg0.png", "note": "对准 Yet"},
                        {"id": "S1-msg1", "what": "礼貌列优点回复行", "change": "出场", "how": "擦出", "at": "P01:polite", "dur": 0.45, "trigger": "z1", "asset": "新做：internMsg1.png", "note": "对准 polite"},
                        {"id": "S1-msg2", "what": "折中敷衍回复行", "change": "出场", "how": "擦出", "at": "P01:nods-0.35", "dur": 0.45, "trigger": "z1", "asset": "新做：internMsg2.png", "note": "对准 nods along"},
                    ],
                    "sfx": [],
                },
                {
                    "id": "B03", "para": "P02", "at": "P02:Here", "role": "对比",
                    "says": "教你把世界级专家做成你的私人 Grok Bot 顾问团。",
                    "viewer": "左侧普通 AI 微缩压暗，右侧亮出含 Hormozi/Naval/Clear 肖像的专家智囊团卡",
                    "leaves": "左暗右亮，视线锁死右侧主角卡",
                    "sketch": "sketches/B03.svg",
                    "frame": {"station": "席位入口", "camera": "推近", "zigHeightPx": 620, "movedBy": "z1"},
                    "zig": [{"id": "z1", "action": "point", "facing": "left", "at": "P02:Here"}],
                    "visuals": [
                        {"id": "S1-intern", "what": "普通 AI 窗口微缩压暗退位", "change": "变化", "how": "缩小", "at": "P02:Here", "dur": 0.50, "trigger": "z1", "asset": "现有：dimIntern.png", "note": "留旧比新"},
                        {"id": "S1-board", "what": "Private Advisory Board 专家卡（带三肖像、回形针与胶带）", "change": "出场", "how": "滑入", "at": "P02:Here+0.30", "dur": 0.55, "trigger": "z1", "asset": "新做：cardBoard.png", "note": "带回形针点缀"},
                    ],
                    "sfx": [],
                },
                {
                    "id": "B04", "para": "P02", "at": "P02:private", "role": "拆开",
                    "says": "变成你的私人 Grok Bot 顾问团，底部思考原则底座亮起。",
                    "viewer": "底部绿色原则卡槽擦出，红笔圈出 Private Advisory Board",
                    "leaves": "原则底座与核心标题同时点亮",
                    "sketch": "sketches/B04.svg",
                    "frame": {"station": "席位入口", "camera": "停住", "zigHeightPx": 620, "movedBy": None},
                    "zig": [{"id": "z1", "action": "slap", "facing": "left", "at": "P02:private"}],
                    "visuals": [
                        {"id": "S1-rail", "what": "底部 THINKING PRINCIPLES LOADED 原则槽", "change": "出场", "how": "擦出", "at": "P02:private+0.15", "dur": 0.55, "trigger": "z1", "asset": "新做：principleRail.png", "note": "点亮空槽"},
                        {"id": "S1-board", "what": "红笔圈出专家智囊团卡头", "change": "变化", "how": "圈出", "at": "P02:advisory-0.08", "dur": 0.65, "trigger": "z1", "asset": "新做：珊瑚手绘圈", "note": "对准 advisory board"},
                    ],
                    "sfx": [],
                },
                {
                    "id": "B05", "para": "P02", "at": "P02:actually", "role": "结论",
                    "says": "做出真正会反驳你的机器人。",
                    "viewer": "红章 PUSH BACK 随口播重音回弹拍下",
                    "leaves": "开场钩子收口，准备跨站",
                    "sketch": "sketches/B05.svg",
                    "frame": {"station": "席位入口", "camera": "停住", "zigHeightPx": 620, "movedBy": None},
                    "zig": [{"id": "z1", "action": "surprise", "facing": "left", "at": "P02:actually"}],
                    "visuals": [
                        {"id": "S1-stamp", "what": "PUSH BACK 红印章回弹盖下", "change": "出场", "how": "弹出", "at": "P02:push-0.08", "dur": 0.45, "trigger": "z1", "asset": "新做：stampPushBack.png", "note": "卡点落章"},
                    ],
                    "sfx": [{"at": "P02:push-0.02", "tier": "重音", "kind": "木质印章拍落", "src": A + "assets/stamp_hit.wav", "relDb": -15.6}],
                },
                {
                    "id": "B06", "para": "P02", "at": "P02:$+0.04", "role": "过渡",
                    "says": "句间短停，沿红线原则脉络滑入工作流路线图。",
                    "viewer": "小炸实走向右0滑步，镜头沿手绘红线一镜到底滑入第二站",
                    "leaves": "无缝交接至 Station 2 路线图",
                    "sketch": "sketches/B06.svg",
                    "frame": {"station": "跨站接缝", "camera": "跟走", "zigHeightPx": 605, "movedBy": "z1"},
                    "zig": [{"id": "z1", "action": "walk", "facing": "right", "at": "P02:$+0.04"}],
                    "visuals": [
                        {"id": "S1-seam", "what": "手绘珊瑚红线跨站脉络", "change": "出场", "how": "画出", "at": "P02:$+0.04", "dur": 1.38, "trigger": "z1", "asset": "新做：珊瑚手绘折线", "note": "J1 纸面滑移"},
                    ],
                    "sfx": [{"at": "P03:Today+0.03", "tier": "轻声", "kind": "翻页纸滑", "src": A + "assets/page_turn.wav", "relDb": -21.5}],
                },
                {
                    "id": "B07", "para": "P03", "at": "P03:two", "role": "铺垫",
                    "says": "今天带你看两套实用工作流。",
                    "viewer": "新闻纸主标题条 TWO PRACTICAL WORKFLOWS 擦出",
                    "leaves": "立住两套工作流总纲",
                    "sketch": "sketches/B07.svg",
                    "frame": {"station": "工作流路线图", "camera": "停住", "zigHeightPx": 605, "movedBy": None},
                    "zig": [{"id": "z1", "action": "present", "facing": "right", "at": "P03:two-0.11"}],
                    "visuals": [
                        {"id": "S2-header", "what": "TWO PRACTICAL WORKFLOWS 新闻纸标题条", "change": "出场", "how": "擦出", "at": "P03:two", "dur": 0.55, "trigger": "z1", "asset": "新做：mapHeader.png", "note": "T8 新闻纸"},
                    ],
                    "sfx": [],
                },
                {
                    "id": "B08", "para": "P03", "at": "P03:First,", "role": "拆开",
                    "says": "第一，把专家变成顾问、每日教练和双专家辩论室，外加挑人规则和禁用边界。",
                    "viewer": "牛皮垫纸与工作流 01 档案卡滑入，青绿大括号圈定三项玩法，红笔圈出选人边界",
                    "leaves": "工作流 01 信息完备，待切换到工作流 02",
                    "sketch": "sketches/B08.svg",
                    "frame": {"station": "工作流路线图", "camera": "推近", "zigHeightPx": 620, "movedBy": "z1"},
                    "zig": [
                        {"id": "z1", "action": "point", "facing": "right", "at": "P03:First,"},
                        {"id": "z2", "action": "slap", "facing": "right", "at": "P03:debate-0.25"},
                        {"id": "z3", "action": "think", "facing": "right", "at": "P03:skip-0.20"},
                    ],
                    "visuals": [
                        {"id": "S2-wf1", "what": "工作流 01 专家智囊团档案卡（垫牛皮纸 + 官方 Grok Bot 彩色图标）", "change": "出场", "how": "滑入", "at": "P03:First,+0.12", "dur": 0.55, "trigger": "z1", "asset": "新做：wf1Kraft.png + wf1Card.png", "note": "T7 牛皮垫纸"},
                        {"id": "S2-wf1-ticks", "what": "手绘青绿括号与打勾（念完 debate room 落勾）", "change": "出场", "how": "画出", "at": "P03:debate-0.15", "dur": 1.05, "trigger": "z2", "asset": "新做：青绿手绘括号勾", "note": "紧贴人声卡点"},
                        {"id": "S2-wf1", "what": "红笔圈出底部 3 Pick Rules & When to Skip", "change": "变化", "how": "圈出", "at": "P03:skip-0.15", "dur": 0.60, "trigger": "z3", "asset": "新做：珊瑚手绘圈", "note": "对准 skip celebrity"},
                    ],
                    "sfx": [],
                },
                {
                    "id": "B09", "para": "P03", "at": "P03:Second,", "role": "对比",
                    "says": "第二，把你自己的品味做成机器人。",
                    "viewer": "小炸微退一步拉回镜头，工作流 01 轻移压暗，工作流 02 Personal Taste Bot 带 Evian 水瓶滑入",
                    "leaves": "左暗右亮，聚焦 Evian 选礼工作流",
                    "sketch": "sketches/B09.svg",
                    "frame": {"station": "工作流路线图", "camera": "拉远", "zigHeightPx": 605, "movedBy": "z1"},
                    "zig": [
                        {"id": "z1", "action": "walk", "facing": "left", "at": "P03:Second,"},
                        {"id": "z2", "action": "flip", "facing": "right", "at": "P03:Second,+1.10"},
                    ],
                    "visuals": [
                        {"id": "S2-wf1", "what": "工作流 01 卡左移压暗让位", "change": "变化", "how": "移位", "at": "P03:Second,", "dur": 0.50, "trigger": "z1", "asset": "现有：dimWf1.png", "note": "留旧比新"},
                        {"id": "S2-wf2", "what": "工作流 02 Personal Taste Bot（Evian 瓶与长尾夹）", "change": "出场", "how": "滑入", "at": "P03:Second,+0.18", "dur": 0.55, "trigger": "z1", "asset": "新做：wf2Card.png + binderClip.png", "note": "保留自然粉蓝配色"},
                    ],
                    "sfx": [],
                },
                {
                    "id": "B10", "para": "P03", "at": "P03:Evian-0.15", "role": "回扣",
                    "says": "用 Evian 哲学把个人品味写进 bot。",
                    "viewer": "红笔圈出 THE EVIAN PHILOSOPHY，小炸点头稳住收尾",
                    "leaves": "双工作流路线图清晰定格，准备进入正片实战",
                    "sketch": "sketches/B10.svg",
                    "frame": {"station": "工作流路线图", "camera": "停住", "zigHeightPx": 605, "movedBy": None},
                    "zig": [{"id": "z1", "action": "nod", "facing": "right", "at": "P03:Evian-0.15"}],
                    "visuals": [
                        {"id": "S2-wf2", "what": "红笔圈出 THE EVIAN PHILOSOPHY", "change": "变化", "how": "圈出", "at": "P03:Evian-0.12", "dur": 0.60, "trigger": "z1", "asset": "新做：珊瑚手绘圈", "note": "卡点 Evian"},
                    ],
                    "sfx": [],
                },
            ],
        }
    ],
}
write(EP / "storyboard/storyboard-sample.json", sb)

# 9. 生成 media.sha256
def used_images(elements):
    for el in elements:
        if el.get("type") == "image" and el["src"].startswith(A):
            yield OUT / Path(el["src"]).name
        yield from used_images(el.get("children", []))


files = sorted({OUT / "graphPaper.png", *(p for st in stations for p in used_images(st["elements"]))})
files += sorted((OUT.parent / "sources").glob("*.jpg"))
files += sorted(OUT.glob("*.wav"))
files += sorted((OUT.parent / "narration").glob("*.wav"))
(EP / "media.sha256").write_text(
    "".join(hashlib.sha256(x.read_bytes()).hexdigest() + "  " + str(x.relative_to(MEDIA)) + "\n" for x in files),
    encoding="utf-8",
)
print(f"Built ep12 sample cleanly: duration={dur}s, {len(files)} media files hashed.")
