"""节奏按展开后的画布布局和 route 的动作、音效记录实测。"""
from __future__ import annotations

from bisect import bisect_left
from collections import Counter, defaultdict
from dataclasses import dataclass

import numpy as np

from . import criteria as c
from .episode import FPS, Episode
from .look import Metric, Moment, spans

MOVEMENT = {"translateX", "translateY", "x", "y", "rotate"}
TRACKS = MOVEMENT | {"opacity", "scale", "wipe", "src"}
PROCESS = {"画出", "擦出", "位移", "长大或缩小", "序列帧"}


@dataclass
class Event:
    at: float
    mode: str
    label: str

    def moment(self) -> Moment:
        return Moment(self.at, self.at, f"{self.mode}，{self.label}")


def track_start(track: dict) -> float | None:
    if "over" in track:
        return track["over"]["start"]
    if "keys" in track:
        return track["keys"][0]["t"]
    if "spring" in track:
        return track["spring"]["start"]
    if "steps" in track and len(track["steps"]) > 1:
        return track["steps"][1]["t"]
    if "wave" in track:
        return track["wave"]["from"]
    return None


def appearance(fields: set[str]) -> str:
    for field, mode in (("draw", "画出"), ("wipe", "擦出"), ("src", "换图"), ("frames", "序列帧")):
        if field in fields:
            return mode
    if {"scale", "opacity"} <= fields:
        return "弹出"
    if fields & MOVEMENT:
        return "位移"
    if "scale" in fields:
        return "长大或缩小"
    if "opacity" in fields:
        return "淡入"
    return "直接出现"


def visual_events(layout: dict) -> list[Event]:
    events = []

    def walk(el: dict, location: str):
        tracks = {name: el[name] for name in TRACKS if isinstance(el.get(name), dict)}
        draw = [p["draw"] for p in el.get("paths", []) if isinstance(p.get("draw"), dict)]
        fields = set(tracks)
        if draw:
            fields.add("draw")
        if el["type"] == "frames":
            fields.add("frames")
        starts = [t for track in [*tracks.values(), *draw] if (t := track_start(track)) is not None]
        # 每个展开后的元素取第一次动画或显现，沿用两期基线的统计单位。
        at = min(starts) if starts else (el.get("show") or [{}])[0].get("from")
        if at is not None and at > 0:
            events.append(Event(at, appearance(fields), el.get("id") or location))
        for index, child in enumerate(el.get("children") or []):
            walk(child, f"{location}.children[{index}]")

    for group in ("stations", "decor"):
        for i, section in enumerate(layout.get(group, [])):
            for j, element in enumerate(section["elements"]):
                walk(element, f"{group}[{i}].elements[{j}]")
    return sorted(events, key=lambda event: event.at)


def gaps_between(times: list[float], start: float, end: float, label: str) -> list[Moment]:
    marks = [start, *times, end]
    return [Moment(a, b, f"{label} {b - a:.2f} 秒") for a, b in zip(marks, marks[1:])]


def longest(gaps: list[Moment]) -> list[Moment]:
    return sorted(gaps, key=lambda gap: gap.end - gap.start, reverse=True)


def crowded(times: list[float], label: str) -> list[Moment]:
    """按事件间隔从短到长定位最密集的时刻。"""
    pairs = [(b - a, Moment(a, b, f"{label}间隔 {b - a:.2f} 秒")) for a, b in zip(times, times[1:])]
    return [moment for _, moment in sorted(pairs, key=lambda pair: pair[0])[:5]]


def sound_metrics(ep: Episode, events: list[Event], start: float, end: float) -> list[Metric]:
    sounds = sorted((s for s in ep.route.get("sfx", []) if start <= s["at"] < end), key=lambda s: s["at"])
    times = [s["at"] for s in sounds]
    gaps = longest(gaps_between(times, start, end, "无音效"))
    neighbors = [(b["at"] - a["at"], Moment(a["at"], b["at"], f"{a['src']} → {b['src']}"))
                 for a, b in zip(sounds, sounds[1:])]
    neighbors.sort(key=lambda pair: pair[0])
    repeat = [Moment(a["at"], b["at"], a["src"]) for a, b in zip(sounds, sounds[1:]) if a["src"] == b["src"]]
    by_file = defaultdict(list)
    for sound in sounds:
        by_file[sound["src"]].append(sound["at"])
    peaks = []
    for src, marks in by_file.items():
        for i, at in enumerate(marks):
            j = bisect_left(marks, at + 60)
            peaks.append((j - i, Moment(at, marks[j - 1], f"{src} 共 {j - i} 次")))
    peaks.sort(key=lambda pair: pair[0], reverse=True)

    voiced = []
    for event in events:
        i = bisect_left(times, event.at - c.LOOK_SFX_EVENT_RADIUS)
        if i < len(times) and times[i] <= event.at + c.LOOK_SFX_EVENT_RADIUS:
            voiced.append(event.moment())
    rate = len(sounds) * 60 / (end - start)
    return [
        Metric("sfx-density", "音效密度", rate, " 个/分钟", *c.LOOK_SFX_PER_MINUTE,
               gaps if rate < c.LOOK_SFX_PER_MINUTE[0] else crowded(times, "音效")),
        Metric("sfx-spacing", "音效最短间隔", neighbors[0][0] if neighbors else end - start, " 秒",
               minimum=c.LOOK_MIN_SFX_GAP, moments=[m for gap, m in neighbors if gap < c.LOOK_MIN_SFX_GAP]),
        Metric("sfx-silence", "最长无音效", gaps[0].end - gaps[0].start, " 秒",
               maximum=c.LOOK_MAX_SFX_GAP, moments=gaps),
        Metric("sfx-consecutive", "同文件连用", len(repeat), " 次", maximum=0, moments=repeat),
        Metric("sfx-same-file", "同文件任意 60 秒内最多次数", peaks[0][0] if peaks else 0, " 次",
               maximum=c.LOOK_MAX_SAME_SFX_PER_MINUTE, moments=[m for _, m in peaks[:5]]),
        Metric("sfx-coverage", "有声的画面事件占比", len(voiced) * 100 / max(1, len(events)), "%",
               maximum=c.LOOK_MAX_SFX_EVENT_SHARE * 100, moments=voiced),
    ]


def pacing_metrics(ep: Episode, start: float, end: float, window: np.ndarray, still: np.ndarray) -> list[Metric]:
    events = [event for event in visual_events(ep.layout) if start <= event.at < end]
    modes = Counter(event.mode for event in events)
    mode, mode_count = modes.most_common(1)[0] if modes else ("", 0)
    process_count = sum(modes[m] for m in PROCESS)
    event_count = max(1, len(events))
    event_times = [event.at for event in events]
    rate = len(events) * 60 / (end - start)
    density_moments = (longest(gaps_between(event_times, start, end, "无画面事件"))
                       if rate < c.LOOK_EVENTS_PER_MINUTE[0] else crowded(event_times, "画面事件"))
    mode_moments = [event.moment() for event in events if event.mode == mode]

    busy = ~still
    for event in events:
        frame = int(event.at * FPS)
        busy[frame:frame + round(c.LOOK_EVENT_BUSY * FPS)] = True
    actions = [a for a in ep.route["zig"]["actions"]
               if start <= a["start"] < end and a["action"] not in {"talk", "idle"}]
    for action in actions:
        stop = min(action["end"], action["start"] + c.LOOK_ACTION_BUSY)
        busy[int(action["start"] * FPS):int(stop * FPS)] = True
    still_spans = spans(window & ~busy)
    still_gaps = longest([
        Moment(a / FPS, min(end, b / FPS), f"静止 {(b - a) / FPS:.2f} 秒")
        for a, b in still_spans
    ])
    still_seconds = max(((b - a) / FPS for a, b in still_spans), default=0)
    triggers = [a for a in actions if a["action"] != "walk" and not a["action"].startswith("plane_")]
    trigger_types = Counter(a["action"] for a in triggers)
    repeated = [Moment(a["start"], a["end"], a["action"]) for a in triggers
                if a["action"] in {"point", "present"}]
    repeated.sort(key=lambda m: m.end - m.start, reverse=True)

    return [
        Metric("event-density", "画面事件密度", rate, " 个/分钟", *c.LOOK_EVENTS_PER_MINUTE, density_moments),
        Metric("still-longest", "最长静止", still_seconds, " 秒", maximum=c.LOOK_MAX_STILL_SECONDS,
               moments=still_gaps),
        Metric("still-share", "静止占比", float(np.mean(~busy[window])) * 100, "%",
               maximum=c.LOOK_MAX_STILL_SHARE * 100, moments=still_gaps),
        Metric("mode-count", "出场方式种类", len(modes), " 种", minimum=c.LOOK_MIN_MODES,
               moments=mode_moments),
        Metric("mode-share", f"最多的一种方式占比（{mode or '无事件'}）", mode_count * 100 / event_count, "%",
               maximum=c.LOOK_MAX_MODE_SHARE * 100, moments=mode_moments),
        Metric("process-share", "过程型占比", process_count * 100 / event_count, "%",
               minimum=c.LOOK_MIN_PROCESS_SHARE * 100,
               moments=[event.moment() for event in events if event.mode not in PROCESS]),
        Metric("trigger-count", "小炸触发动作种类", len(trigger_types), " 种", minimum=c.LOOK_MIN_TRIGGER_KINDS,
               moments=repeated),
        Metric("trigger-repeat", "point + present 占比", len(repeated) * 100 / max(1, len(triggers)), "%",
               maximum=c.LOOK_MAX_POINT_PRESENT_SHARE * 100, moments=repeated),
        *sound_metrics(ep, events, start, end),
    ]
