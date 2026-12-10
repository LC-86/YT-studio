"""观感实测和报告。只取正片内所选范围的帧和事件。"""
from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass, field
from pathlib import Path

import numpy as np

from . import criteria as c
from .episode import FPS, Episode
from .stage import StageError, validated_layout


@dataclass
class Moment:
    start: float
    end: float
    detail: str


@dataclass
class Metric:
    id: str
    label: str
    value: float | None
    unit: str
    minimum: float | None = None
    maximum: float | None = None
    moments: list[Moment] = field(default_factory=list)
    advisory: bool = field(init=False)
    passed: bool = field(init=False)

    def __post_init__(self):
        self.advisory = self.id.startswith("sfx-")
        self.passed = self.value is not None and (
            (self.minimum is None or self.value >= self.minimum)
            and (self.maximum is None or self.value <= self.maximum)
        )
        self.moments = [] if self.passed else self.moments[:5]


@dataclass
class LookReport:
    start: float
    end: float
    metrics: list[Metric]

    @property
    def passed(self) -> bool:
        return all(m.passed or m.advisory for m in self.metrics)

    def to_markdown(self) -> str:
        status = "通过" if self.passed else "不通过"
        lines = [f"# 观感检查 · {status}", "", f"范围 {self.start:.3f}–{self.end:.3f} 秒", ""]
        for m in self.metrics:
            value = "无样本" if m.value is None else f"{m.value:.3f}".rstrip("0").rstrip(".") + m.unit
            if m.minimum is None:
                limit = f"≤ {m.maximum:g}"
            elif m.maximum is None:
                limit = f"≥ {m.minimum:g}"
            else:
                limit = f"{m.minimum:g}–{m.maximum:g}"
            status = "通过" if m.passed else ("提醒" if m.advisory else "不通过")
            lines.append(f"- {m.label}：{value}（阈值 {limit}{m.unit}）· {status}")
            for moment in m.moments:
                lines.append(f"  - {moment.start:.3f}–{moment.end:.3f} 秒，{moment.detail}")
        return "\n".join(lines) + "\n"

    def to_json(self) -> str:
        return json.dumps({**asdict(self), "passed": self.passed}, ensure_ascii=False, indent=2) + "\n"


def spans(mask: np.ndarray) -> list[tuple[int, int]]:
    """连续真值段，返回起帧和不含尾帧的结束位置。"""
    edges = np.flatnonzero(np.diff(np.r_[False, mask, False]))
    return list(zip(edges[::2].tolist(), edges[1::2].tolist()))


def extreme_frames(values: np.ndarray, mask: np.ndarray, *, smallest=False) -> list[Moment]:
    indices = np.flatnonzero(mask)
    order = np.argsort(values[indices] if smallest else -values[indices], kind="stable")
    return [Moment(i / FPS, i / FPS, f"{values[i]:.2f} px") for i in indices[order[:5]]]


def hard_metrics(ep: Episode, window: np.ndarray, still: np.ndarray, scale: float) -> list[Metric]:
    xy = ep.camera[:, :2]
    zoom = ep.camera[:, 2]
    height = ep.route["zig"]["height"] * zoom
    hold = window & still
    moving = window & ~still
    small_height, small_share = c.LOOK_SMALL_HEIGHT
    tiny_height, tiny_share = c.LOOK_TINY_HEIGHT
    low, high = c.LOOK_HEIGHT_MEDIAN
    median = float(np.median(height[hold])) if hold.any() else None
    median_moments = extreme_frames(height, hold, smallest=median is None or median < low * scale)

    # 速度对齐到该次位移的到达帧，和观感基线一致。
    velocity = np.vstack((np.zeros(2), np.diff(xy, axis=0) * zoom[1:, None] * FPS))
    speed = np.linalg.norm(velocity, axis=1)
    angle = np.arctan2(velocity[:, 1], velocity[:, 0])
    offset = round(c.LOOK_TURN_SPAN * FPS)
    delta = angle[offset:] - angle[:-offset]
    degrees = np.abs(np.rad2deg(np.arctan2(np.sin(delta), np.cos(delta))))
    fast = speed > c.LOOK_TURN_SPEED * scale
    turns = window & np.r_[np.zeros(offset, dtype=bool),
                            (degrees > c.LOOK_TURN_ANGLE) & fast[offset:] & fast[:-offset]]
    turn_moments = []
    for first, end in spans(turns):
        severity = float(degrees[first - offset:end - offset].max())
        turn_moments.append((severity, Moment(first / FPS, (end - 1) / FPS, f"方向差 {severity:.1f}°")))
    turn_moments.sort(key=lambda item: item[0], reverse=True)

    half = round(c.LOOK_FIT_SPAN * FPS / 2)
    steps = np.arange(-half, half + 1)
    # 最小二乘二次拟合在窗口中心的截距是一组固定权重。
    weights = np.linalg.pinv(np.column_stack((np.ones_like(steps), steps, steps ** 2)))[0]
    fitted = np.column_stack([
        np.convolve(np.pad(axis, half, mode="edge"), weights[::-1], mode="valid") for axis in xy.T
    ])
    deviation = np.linalg.norm(xy - fitted, axis=1) * zoom
    deviations = deviation[moving]
    worst = extreme_frames(deviation, moving)
    return [
        Metric("zig-median", "小炸屏上高度中位", median, " px", low * scale, high * scale, median_moments),
        Metric("zig-small", f"小炸低于 {small_height * scale:g} px",
               float(np.mean(height[hold] < small_height * scale)) * 100 if hold.any() else None,
               "%", maximum=small_share * 100, moments=extreme_frames(height, hold, smallest=True)),
        Metric("zig-tiny", f"小炸低于 {tiny_height * scale:g} px",
               float(np.mean(height[hold] < tiny_height * scale)) * 100 if hold.any() else None,
               "%", maximum=tiny_share * 100, moments=extreme_frames(height, hold, smallest=True)),
        Metric("turns", "急拐弯", len(turn_moments), " 次", maximum=c.LOOK_MAX_TURNS,
               moments=[moment for _, moment in turn_moments]),
        *[
            Metric(f"deviation-p{p}", label, float(np.percentile(deviations, p)) if deviations.size else 0.0,
                   " px", maximum=limit * scale, moments=worst)
            for p, label, limit in (
                (95, "偏离平滑曲线 p95", c.LOOK_MAX_P95),
                (99, "偏离平滑曲线 p99", c.LOOK_MAX_P99),
                (100, "偏离平滑曲线最大值", c.LOOK_MAX_DEVIATION),
            )
        ],
    ]


def silence_spans(film: Path, start: float, end: float) -> list[tuple[float, float]]:
    """成片音轨里低于 LOOK_SILENCE_DB 的段（ffmpeg silencedetect），截到 start–end 里。"""
    import re
    import subprocess

    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(film), "-vn", "-af",
                        f"silencedetect=noise={c.LOOK_SILENCE_DB}dB:d=0.05", "-f", "null", "-"],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise StageError(f"读不了成片音轨 {film}：{r.stderr.strip()[-300:]}")
    marks = [(k, float(v)) for k, v in re.findall(r"silence_(start|end): (-?[\d.]+)", r.stderr)]
    out, s0 = [], None
    for kind, t in marks:
        if kind == "start":
            s0 = t
        elif s0 is not None:
            out.append((s0, t))
            s0 = None
    if s0 is not None:
        out.append((s0, float("inf")))
    return [(max(a, start), min(b, end)) for a, b in out if min(b, end) > max(a, start)]


def mid_silence_metric(ep: Episode, film: Path, start: float, end: float) -> Metric:
    """正片中段最长静音：口播第一个词之前（开场）和最后一个词之后（结尾）不算。"""
    words = [w for w in ep.word_list if w["end"] > start and w["start"] < end]
    lo = max(start, words[0]["start"]) if words else start
    hi = min(end, words[-1]["end"]) if words else start
    spans_ = sorted(silence_spans(film, lo, hi), key=lambda s: s[1] - s[0], reverse=True)
    longest = spans_[0][1] - spans_[0][0] if spans_ else 0.0
    moments = [Moment(a, b, f"静音 {b - a:.2f} 秒") for a, b in spans_ if b - a > c.LOOK_MAX_MID_SILENCE]
    return Metric("mid-silence", f"正片中段最长静音（低于 {c.LOOK_SILENCE_DB} dBFS，{lo:.2f}–{hi:.2f} 秒）",
                  longest, " 秒", maximum=c.LOOK_MAX_MID_SILENCE, moments=moments)


def run_look(data_dir: Path, start: float, stop: float | None, pacing: bool, film: Path | None = None) -> LookReport:
    if not math.isfinite(start) or start < 0 or (stop is not None and not math.isfinite(stop)):
        raise StageError("检查范围必须是有限的非负秒数")
    ep = Episode.load(data_dir, validated_layout(data_dir))
    front = (ep.route.get("front") or {}).get("actions", [])
    end = front[0]["start"] if front else ep.duration
    if stop is not None:
        end = min(end, stop)
    if start >= end:
        raise StageError("检查范围必须落在正片内且起点早于终点")
    if end - start < c.LOOK_MIN_SECONDS:
        raise StageError(f"检查范围太短，至少需要 {c.LOOK_MIN_SECONDS:g} 秒")
    window = (ep.times >= start) & (ep.times < end)
    pan, zoom = ep.camera_speed
    still = (np.r_[0, pan[:-1]] < c.STILL_PAN_SPEED * ep.k) & (
        np.abs(np.r_[0, zoom[:-1]]) < c.STILL_ZOOM_SPEED
    )
    metrics = hard_metrics(ep, window, still, ep.frame_h / 1080)
    if pacing:
        from .pacing import pacing_metrics

        metrics.extend(pacing_metrics(ep, start, end, window, still))
    if film is not None:
        metrics.append(mid_silence_metric(ep, film, start, end))
    return LookReport(start, end, metrics)
