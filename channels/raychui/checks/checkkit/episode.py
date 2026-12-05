"""读本期数据（layout.json、route.json、words.json），按画布底座的语义逐帧算出镜头、小炸和字幕。

语义以 channels/raychui/stage/docs/data-format.md 为准；这里不引用底座源码，只照说明重算。
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path

import numpy as np

FPS = 60
FRAME_W, FRAME_H = 1280, 720  # 不写 frame 时的默认画面；各处以 Episode.frame_w/frame_h 为准
BASE_H = 720  # 阈值和字幕量按这个高度定义，k = 画面高 / BASE_H
DATA_FILES = ("layout.json", "route.json", "words.json")


def ease_cubic(p: float) -> float:
    """Remotion 的 Easing.inOut(Easing.cubic)。"""
    return 4 * p**3 if p < 0.5 else 1 - (-2 * p + 2) ** 3 / 2


def sample_keys(keys: list[dict], t: float, field: str = "v") -> float:
    """关键帧插值：ease 管从上一个关键帧到这一个的那段；两端外取端点值。"""
    if t <= keys[0]["t"]:
        return keys[0][field]
    for a, b in zip(keys, keys[1:]):
        if t <= b["t"]:
            p = (t - a["t"]) / (b["t"] - a["t"])
            if b.get("ease") == "cubic":
                p = ease_cubic(p)
            return a[field] + (b[field] - a[field]) * p
    return keys[-1][field]


def step_value(steps: list[dict], t: float):
    v = steps[0]["v"]
    for s in steps:
        if t >= s["t"]:
            v = s["v"]
        else:
            break
    return v


def eval_track(tr, t: float) -> float | None:
    """动画轨道在 t 时的值。只用来判断显隐，弹簧取“起点前为 from、起点后为 to”（起点那一帧仍是 from）。"""
    if tr is None:
        return None
    if isinstance(tr, (int, float)):
        return float(tr)
    if "value" in tr:
        v = tr["value"]
    elif "keys" in tr:
        x = t
        if "over" in tr:
            o = tr["over"]
            p = min(1.0, max(0.0, (t - o["start"]) / (o["end"] - o["start"])))
            x = ease_cubic(p) if o.get("ease") == "cubic" else p
        v = sample_keys(tr["keys"], x)
    elif "spring" in tr:
        start = tr["spring"]["start"]
        v = tr["from"] if t <= start + 1e-9 else tr["to"]
    elif "steps" in tr:
        v = step_value(tr["steps"], t)
    else:
        v = 0.0
    w = tr.get("wave")
    if w and w["from"] <= t < w["to"]:
        amp = w["amp"] if isinstance(w["amp"], (int, float)) else sample_keys(w["amp"]["keys"], t)
        fn = math.sin if w["fn"] == "sin" else math.cos
        v += fn(t * w["freq"] + w.get("phase", 0)) * amp
    return v


Rect = tuple[float, float, float, float]  # x0, y0, x1, y1


def rect_area(r: Rect) -> float:
    return max(0.0, r[2] - r[0]) * max(0.0, r[3] - r[1])


def rect_overlap(a: Rect, b: Rect) -> float:
    return rect_area((max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])))


def region_rect(region: dict) -> Rect:
    return (region["x"], region["y"], region["x"] + region["width"], region["y"] + region["height"])


@dataclass
class Episode:
    """一期的三份数据，加上逐帧（60 fps）采样的镜头、小炸位置。"""

    data_dir: Path
    layout: dict
    route: dict
    words: dict

    @classmethod
    def load(cls, data_dir: Path, layout: dict | None = None) -> "Episode":
        """layout 给的是部件展开后的画布布局（见 stage.py）；不给就读原文件。"""
        data_dir = Path(data_dir)
        raw = {name: json.loads((data_dir / name).read_text()) for name in DATA_FILES}
        return cls(data_dir, layout if layout is not None else raw["layout.json"], raw["route.json"], raw["words.json"])

    # ---------- 画面尺寸 ----------

    @cached_property
    def frame_w(self) -> int:
        return int(self.route.get("frame", {}).get("width", FRAME_W))

    @cached_property
    def frame_h(self) -> int:
        return int(self.route.get("frame", {}).get("height", FRAME_H))

    @cached_property
    def k(self) -> float:
        """画面折算系数：画面高 / 720。单位是“画面像素”的阈值乘 k（面积乘 k²）。"""
        return self.frame_h / BASE_H

    # ---------- 时间轴 ----------

    @property
    def duration(self) -> float:
        return float(self.route["duration"])

    @cached_property
    def n_frames(self) -> int:
        return int(round(self.duration * FPS))

    @cached_property
    def times(self) -> np.ndarray:
        """每帧的时间，多算一帧（= duration）便于求速度。"""
        return np.arange(self.n_frames + 1) / FPS

    # ---------- 镜头 ----------

    @cached_property
    def camera(self) -> np.ndarray:
        """逐帧镜头 (x, y, scale)，形状 (n+1, 3)。"""
        keys = self.route["camera"]["keys"]
        return np.array([[sample_keys(keys, t, f) for f in ("x", "y", "scale")] for t in self.times])

    def camera_at(self, t: float) -> tuple[float, float, float]:
        keys = self.route["camera"]["keys"]
        return tuple(sample_keys(keys, t, f) for f in ("x", "y", "scale"))  # type: ignore[return-value]

    def view_of(self, x: float, y: float, s: float) -> Rect:
        """镜头看到的画布范围。"""
        hw, hh = self.frame_w / 2 / s, self.frame_h / 2 / s
        return (x - hw, y - hh, x + hw, y + hh)

    @cached_property
    def views(self) -> list[Rect]:
        return [self.view_of(*c) for c in self.camera]

    @cached_property
    def camera_speed(self) -> tuple[np.ndarray, np.ndarray]:
        """第 i 帧到第 i+1 帧的平移速度（画面像素/秒）和缩放速度（ln 比/秒，正为推近），长度 n+1（末帧补 0）。"""
        c = self.camera
        d = np.hypot(np.diff(c[:, 0]), np.diff(c[:, 1])) * c[1:, 2] * FPS
        z = np.diff(np.log(c[:, 2])) * FPS
        return np.append(d, 0.0), np.append(z, 0.0)

    # ---------- 小炸 ----------

    @cached_property
    def zig_library(self) -> dict | None:
        """小炸按动作库取用（zig.source.kind = "library"）时，底座给出的逐帧脚底位置和精灵（stage.zig_positions）；否则为 None。"""
        if self.route["zig"]["source"]["kind"] != "library":
            return None
        from .stage import zig_positions

        z = zig_positions(self.data_dir)
        if len(z["feet"]) != self.n_frames + 1:
            raise ValueError(f"底座给的小炸位置有 {len(z['feet'])} 帧，应为 {self.n_frames + 1} 帧")
        return z

    @cached_property
    def zig_feet(self) -> np.ndarray:
        """逐帧小炸脚底在画布上的位置，形状 (n+1, 2)。

        整段序列帧（sequence）：按 zig.path 插值。按动作库取用（library）：停留点和到达时刻同 zig.path，
        走路段内按动作库的步子沿 zig.path 前进（data-format.md「route.json」），位置由底座算出。
        """
        zig = self.route["zig"]
        kind = zig["source"]["kind"]
        if kind == "library":
            return np.array(self.zig_library["feet"], dtype=float)
        if kind != "sequence":
            raise ValueError(f"检查工具还不认识小炸来源 kind={kind!r}，只认 sequence、library")
        path = zig["path"]
        return np.array([[sample_keys(path, t, "x"), sample_keys(path, t, "y")] for t in self.times])

    @cached_property
    def zig_sprite(self) -> dict:
        """小炸精灵的尺寸和脚底点 {width, height, feetX, feetY}（精灵像素）。"""
        return self.zig_library["sprite"] if self.zig_library else self.route["zig"]["source"]["sprite"]

    @cached_property
    def zig_scale(self) -> float:
        return self.route["zig"]["height"] / self.zig_sprite["height"]

    def zig_box(self, i: int) -> Rect:
        """第 i 帧小炸精灵在画布上的外框。"""
        sp = self.zig_sprite
        k = self.zig_scale
        x, y = self.zig_feet[i]
        return (x - sp["feetX"] * k, y - sp["feetY"] * k, x + (sp["width"] - sp["feetX"]) * k, y + (sp["height"] - sp["feetY"]) * k)

    def zig_visible(self, i: int) -> float:
        """第 i 帧小炸外框落在画面里的比例（0–1）。"""
        box = self.zig_box(i)
        return rect_overlap(box, self.views[i]) / rect_area(box)

    def zig_path_length(self, t0: float, t1: float) -> float:
        i0, i1 = self.frame(t0), self.frame(t1)
        f = self.zig_feet[i0 : i1 + 1]
        return float(np.hypot(np.diff(f[:, 0]), np.diff(f[:, 1])).sum()) if len(f) > 1 else 0.0

    def actions_between(self, t0: float, t1: float) -> list[dict]:
        """与 [t0, t1) 有重叠的小炸动作。"""
        return [a for a in self.route["zig"]["actions"] if a["start"] < t1 and a["end"] > t0]

    def action_at(self, t: float) -> dict | None:
        return next((a for a in self.route["zig"]["actions"] if a["start"] <= t < a["end"]), None)

    # ---------- 站点 ----------

    @cached_property
    def stations(self) -> list[tuple[str, Rect]]:
        return [(s["id"], region_rect(s["region"])) for s in self.layout["stations"]]

    def zig_stations(self, i: int) -> list[str]:
        x, y = self.zig_feet[i]
        return [sid for sid, r in self.stations if r[0] <= x <= r[2] and r[1] <= y <= r[3]]

    # ---------- 逐词时间表 ----------

    @cached_property
    def word_list(self) -> list[dict]:
        return [w for s in self.words["sentences"] for line in s["lines"] for w in line]

    def frame(self, t: float) -> int:
        return int(min(self.n_frames, max(0, round(t * FPS))))
