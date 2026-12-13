"""按本期数据判定硬规则。规则原文见频道章程「硬规则」，阈值见 criteria.py。"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from .caption_geometry import inspect_geometry
from . import criteria as K
from .episode import FPS, Episode, rect_area, rect_overlap
from .reveals import find_reveals
from .report import RuleResult


def _names(actions: list[dict]) -> str:
    return "、".join(dict.fromkeys(a["action"] for a in actions)) or "没有动作"


def runs(frames: list[int]) -> list[list[int]]:
    """把帧号按连续段分组。"""
    out: list[list[int]] = []
    for i in frames:
        if out and out[-1][-1] == i - 1:
            out[-1].append(i)
        else:
            out.append([i])
    return out


# ---------- 1. 全片一个镜头，不切镜 ----------


def frame_overlaps(ep: Episode) -> list[float]:
    """第 i 帧与第 i+1 帧画面在画布上的重合比例（按较大的那个画面算）。"""
    v = ep.views
    return [rect_overlap(v[i], v[i + 1]) / max(rect_area(v[i]), rect_area(v[i + 1])) for i in range(ep.n_frames)]


def cut_frames(ep: Episode) -> list[int]:
    return [i for i, o in enumerate(frame_overlaps(ep)) if o < K.CUT_MIN_OVERLAP]


def one_take(ep: Episode) -> RuleResult:
    r = RuleResult("one-take", 1, "全片一个镜头，不切镜")
    ov = frame_overlaps(ep)
    for run in runs(cut_frames(ep)):
        lo = min(ov[i] for i in run)
        r.fail(run[0] / FPS, (run[-1] + 1) / FPS,
               f"route.json › camera.keys：镜头一帧之内跳走，相邻两帧画面只重合 {lo:.0%}（至少要 {K.CUT_MIN_OVERLAP:.0%}），等于切镜")
    r.notes.append(f"数据：相邻两帧画面最少重合 {min(ov):.0%}")
    return r


# ---------- 2. 镜头只因小炸而动 ----------


def _contain(inner, outer) -> float:
    return rect_overlap(inner, outer) / rect_area(inner)


def camera_still(ep: Episode) -> list[bool]:
    """逐帧（第 i 帧到第 i+1 帧）镜头是否静止。"""
    pan, zoom = ep.camera_speed
    return [bool(p < K.STILL_PAN_SPEED * ep.k and abs(z) < K.STILL_ZOOM_SPEED) for p, z in zip(pan, zoom)]


def camera_moves(ep: Episode) -> list[tuple[int, int]]:
    """镜头的一次次移动：连续不静止的帧，返回 (起始帧, 结束帧)，结束帧是镜头停下的那一帧。"""
    still = camera_still(ep)
    return [(run[0], run[-1] + 1) for run in runs([i for i in range(ep.n_frames) if not still[i]])]


@dataclass
class CameraMove:
    kind: str  # 平移 / 推近 / 拉远 / 微移
    pan: float  # 离起点最远时平移了多少画面像素
    zoom: float  # 缩放最多变到起点的几倍
    far: int  # 离起点最远的那一帧


def classify_camera_move(ep: Episode, i0: int, i1: int) -> CameraMove | None:
    """按离起点最远的那一刻衡量一次移动（去了又回来也算动过）；几乎没动返回 None。"""
    c = ep.camera[i0 : i1 + 1]
    pans = np.hypot(c[:, 0] - c[0, 0], c[:, 1] - c[0, 1]) * (c[:, 2] + c[0, 2]) / 2
    lzs = np.log(c[:, 2] / c[0, 2])
    k, kz = int(np.argmax(pans)), int(np.argmax(np.abs(lzs)))
    pan, lz = float(pans[k]), float(lzs[kz])
    if pan < K.STILL_PAN_PX * ep.k and abs(lz) < K.STILL_ZOOM:
        return None
    va, vz = ep.view_of(*c[0]), ep.view_of(*c[kz])
    zoom_like = abs(lz) >= K.STILL_ZOOM and (_contain(vz, va) if lz > 0 else _contain(va, vz)) >= K.ZOOM_CONTAIN
    if pan >= K.FOLLOW_PAN_PX * ep.k and not zoom_like:
        kind = "平移"
    elif lz >= K.STILL_ZOOM:
        kind = "推近"
    elif lz <= -K.STILL_ZOOM:
        kind = "拉远"
    else:
        kind = "微移"
    return CameraMove(kind, pan, math.exp(lz), i0 + k)


def camera_follows_zig(ep: Episode) -> RuleResult:
    r = RuleResult("camera-follows-zig", 2, "镜头只因小炸而动")
    cuts = set(cut_frames(ep))
    checked = 0
    for i0, i1 in camera_moves(ep):
        move = classify_camera_move(ep, i0, i1)
        if move is None or any(i in cuts for i in range(i0, i1)):
            continue  # 切镜由第 1 条报
        checked += 1
        t0, t1 = i0 / FPS, i1 / FPS
        acts = ep.actions_between(t0, t1)
        names = {x["action"] for x in acts}
        moved = ep.zig_path_length(t0, t1) >= K.ZIG_MOVED_PX or bool(names & K.WALK_ACTIONS)
        if move.kind == "平移":
            (ax, ay, _), (bx, by, _) = ep.camera[i0], ep.camera[move.far]
            f0, f1 = ep.zig_feet[i0], ep.zig_feet[move.far]
            cam_len = math.hypot(bx - ax, by - ay)
            along = ((f1[0] - f0[0]) * (bx - ax) + (f1[1] - f0[1]) * (by - ay)) / cam_len
            ok = along >= K.FOLLOW_SHARE * cam_len
            why = f"小炸沿镜头方向只走了 {max(along, 0):.0f} 画布像素（镜头移动 {cam_len:.0f}，至少要 {K.FOLLOW_SHARE * cam_len:.0f}）"
        elif move.kind == "推近":
            ok = moved or bool(names & K.PUSH_IN_ACTIONS)
            why = f"小炸没有走动，也没有指（动作：{_names(acts)}）"
        elif move.kind == "拉远":
            ok = moved or bool(names & K.PULL_OUT_ACTIONS)
            why = f"小炸没有退开或走动（动作：{_names(acts)}）"
        else:
            ok = moved or bool(names - K.IDLE_ACTIONS)
            why = f"小炸没有走动，也没有做动作（动作：{_names(acts)}）"
        if not ok:
            r.fail(t0, t1, f"route.json › camera.keys：镜头{move.kind}（{move.pan:.0f} 画面像素，缩放 ×{move.zoom:.2f}），{why}")
    r.notes.append(f"镜头共 {checked} 次移动（两次静止之间算一次），逐次判定")
    return r


# ---------- 3. 内容由小炸的动作触发显现 ----------


def _distance_to(rect, x: float, y: float) -> tuple[float, float, float]:
    """点到矩形的距离，以及矩形上最近点。"""
    nx, ny = min(max(x, rect[0]), rect[2]), min(max(y, rect[1]), rect[3])
    return math.hypot(nx - x, ny - y), nx, ny


def reveal_has_trigger(ep: Episode) -> RuleResult:
    r = RuleResult("reveal-has-trigger", 3, "内容由小炸的动作触发显现")
    regions = dict(ep.stations)
    reach = K.REVEAL_REACH_HEIGHTS * ep.route["zig"]["height"]
    reveals = find_reveals(ep)
    grouped: dict[tuple[int, str], list[str]] = {}
    for rv in reveals:
        act = ep.action_at(rv.t)
        if act is None or act["action"] in K.IDLE_ACTIONS:
            why = "这时小炸没有动作" if act is None else f"这时小炸在 {act['action']}，什么也不做"
        elif rv.station is None:
            continue  # 页边装饰不属于站点，只要求小炸在做动作
        else:
            x, y = ep.zig_feet[rv.frame]
            dist, nx, ny = _distance_to(regions[rv.station], x, y)
            if dist <= reach:
                continue
            j0, j1 = max(0, rv.frame - 1), min(ep.n_frames, rv.frame + 1)
            vx, vy = ep.zig_feet[j1] - ep.zig_feet[j0]
            if (vx * (nx - x) + vy * (ny - y)) > 0:
                continue  # 正朝这个站点走
            why = f"小炸离站点 {rv.station} {dist:.0f} 画布像素（最多 {reach:.0f}），也没有朝那边走（动作 {act['action']}）"
        grouped.setdefault((rv.frame, why), []).append(f"{rv.label}{'换图' if rv.kind == '换图' else ''}")
    for (frame, why), labels in grouped.items():
        more = f" 等 {len(labels)} 处" if len(labels) > 3 else ""
        r.fail(frame / FPS, frame / FPS, f"layout.json › {'、'.join(labels[:3])}{more} 显现，{why}")
    r.notes.append(f"共找到 {len(reveals)} 处显现（第 0 帧已在纸上的不算）")
    r.notes.append("“内容预先在纸上”（是揭开而不是凭空冒出）看不出，见待人工查看")
    return r


# ---------- 其余规则 ----------




def camera_focus(ep: Episode) -> list[str | None]:
    """逐帧镜头的落点站点：画面里占比最大且至少占一半的站点。"""
    out: list[str | None] = []
    for v in ep.views:
        area = rect_area(v)
        best, share = None, 0.0
        for sid, reg in ep.stations:
            s = rect_overlap(v, reg) / area
            if s > share:
                best, share = sid, s
        out.append(best if share >= K.FOCUS_SHARE else None)
    return out


def zig_arrives_first(ep: Episode) -> RuleResult:
    r = RuleResult("zig-arrives-first", 4, "小炸到达新区域不晚于镜头")
    focus, still = camera_focus(ep), camera_still(ep)
    current = focus[0]
    arrivals = 0
    for i in range(1, ep.n_frames + 1):
        f = focus[i]
        if f is None or f == current or not still[i]:
            continue
        current = f
        arrivals += 1
        tc = i / FPS
        j = next((j for j in range(i, ep.n_frames + 1) if f in ep.zig_stations(j)), None)
        if j is None:
            r.fail(tc, ep.duration, f"镜头 {tc:.2f} 秒停在站点 {f}，小炸到片尾都没有走进这个站点")
            continue
        lag = (j - i) / FPS
        if lag > K.ARRIVE_LAG:
            r.fail(tc, j / FPS, f"镜头 {tc:.2f} 秒停在站点 {f}，小炸 {j / FPS:.2f} 秒才走进，晚了 {lag:.2f} 秒（最多容许 {K.ARRIVE_LAG:g} 秒）")
        elif lag > 0:
            r.notes.append(f"镜头 {tc:.2f} 秒停在站点 {f}，小炸 {j / FPS:.2f} 秒走进，晚 {lag:.2f} 秒，在容许的 {K.ARRIVE_LAG:g} 秒内")
    r.notes.append(f"镜头共 {arrivals} 次停到新站点（开场所在站点不算）")
    return r


def narration_pauses(ep: Episode) -> list[tuple[float, float]]:
    """口播停下至少 READING_GAP 秒的时间段：开头之前、词与词之间、结尾之后。"""
    gaps, spoken = [], 0.0
    for w in ep.word_list:
        if w["start"] - spoken >= K.READING_GAP:
            gaps.append((spoken, w["start"]))
        spoken = max(spoken, w["end"])
    if ep.duration - spoken >= K.READING_GAP:
        gaps.append((spoken, ep.duration))
    return gaps


def zig_in_frame_reading(ep: Episode) -> RuleResult:
    r = RuleResult("zig-in-frame-reading", 5, "停住阅读时小炸在画内")
    still = camera_still(ep)
    reading = 0
    for a, b in narration_pauses(ep):
        frames = [i for i in range(ep.frame(a), ep.frame(b)) if still[i]]
        reading += len(frames)
        vis = {i: ep.zig_visible(i) for i in frames}
        for run in runs([i for i in frames if vis[i] < K.ZIG_IN_FRAME]):
            lo = min(vis[i] for i in run)
            r.fail(run[0] / FPS, run[-1] / FPS,
                   f"口播停顿（{a:.2f}–{b:.2f} 秒）且镜头静止，小炸不在画内：外框最少只有 {lo:.0%} 在画面里（至少要 {K.ZIG_IN_FRAME:.0%}）")
    r.notes.append(f"停住阅读（口播停 ≥{K.READING_GAP:g} 秒且镜头静止）共 {reading / FPS:.2f} 秒")
    return r


def paper_layers(ep: Episode) -> RuleResult:
    r = RuleResult("paper-layers", 6, "保持纸面层次", status="manual")
    r.notes.append("底纸、贴片、前景三层是否分明，撕边和投影是否在，数据里看不出，请在审看片里看。")
    return r


def caption_safe_area(ep: Episode) -> RuleResult:
    """数据部分：每句不超过三行。并按站点元素外框预检胶带遮挡。"""
    r = RuleResult("caption-safe-area", 7, "字幕安全区沿用 v11，不被遮挡")
    for i, s in enumerate(ep.words["sentences"]):
        if len(s["lines"]) > K.CAPTION_MAX_LINES:
            text = " ".join(w["text"] for w in s["lines"][0])
            r.fail(s["start"], s["end"], f"words.json › sentences[{i}]：字幕 {len(s['lines'])} 行（“{text} …”），超出 v11 按 {K.CAPTION_MAX_LINES} 行定的字幕安全区")
    inspect_geometry(ep, r)
    return r


def canvas_aspect_16_9(ep: Episode) -> RuleResult:
    result = RuleResult("canvas-aspect-16-9", 8, "画布比例 16:9")
    canvas = ep.layout["canvas"]
    w, h = canvas["width"], canvas["height"]
    if h <= 0 or abs(w / h - 16 / 9) >= .01:
        result.fail(0, ep.duration, f"画布 {w}×{h} 不符合 16:9")
    return result


def opening_frame_v01(ep: Episode) -> RuleResult:
    from .baseline import FIRST_FRAME_ITEMS_MAX, FIRST_FRAME_FOCUS_MIN, STRUCT_FOCUS_R, opening_metrics

    result = RuleResult("opening-frame-v01", 9, "V01 开场内容与主焦点")
    count, names, width, _, radius, _, _ = opening_metrics(ep, 0)
    if count > FIRST_FRAME_ITEMS_MAX:
        result.fail(0, 0, f"首帧 {count} 件超过 {FIRST_FRAME_ITEMS_MAX} 件：{names}")
    if width < FIRST_FRAME_FOCUS_MIN * ep.frame_w:
        result.fail(0, 0, f"首帧最大内容宽 {width:g}px，低于 {FIRST_FRAME_FOCUS_MIN:.1%}")
    if radius is not None and radius > STRUCT_FOCUS_R:
        result.fail(0, 0, f"首帧主焦点偏离中心 {radius:.2f}，超过 {STRUCT_FOCUS_R}")
    return result


DATA_RULES = [one_take, camera_follows_zig, reveal_has_trigger, zig_arrives_first, zig_in_frame_reading, paper_layers, caption_safe_area, canvas_aspect_16_9, opening_frame_v01]


def check_data(ep: Episode) -> list[RuleResult]:
    return [rule(ep) for rule in DATA_RULES]
