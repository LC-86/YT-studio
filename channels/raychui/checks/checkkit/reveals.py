"""从画布布局里找出“内容显现”：元素从看不见变成看得见，或换了一张图。

看得见 = 在 show 时间窗内，且 opacity、wipe、scale 都大于 0（path 至少有一条线的 draw、opacity 大于 0），父元素也看得见。
第 0 帧就看得见的内容算“预先在纸上”，不是显现。父元素和子元素同时出现只记父元素一次。
"""
from __future__ import annotations

from dataclasses import dataclass

from .episode import FPS, Episode, eval_track

EPS = 1e-9  # 一开始变大就算开始显现（缓入时头几帧的值很小）


@dataclass
class Reveal:
    t: float
    frame: int
    where: str  # 字段位置，如 stations[1].elements[5]
    label: str  # 给人看的名字
    station: str | None  # 站点 id；页边装饰为 None
    kind: str  # 出现 / 换图


def _own_visible(el: dict, t: float) -> bool:
    show = el.get("show")
    if show and not any(w.get("from", 0) <= t < w.get("to", float("inf")) for w in show):
        return False
    for f in ("opacity", "wipe", "scale"):
        v = eval_track(el.get(f), t)
        if v is not None and v <= EPS:
            return False
    if el["type"] == "path":
        def path_on(p):
            for f in ("opacity", "draw"):
                v = eval_track(p.get(f), t)
                if v is not None and v <= EPS:
                    return False
            return True
        return any(path_on(p) for p in el["paths"])
    return True


def _track_times(tr) -> list[float]:
    """一条轨道可能改变取值正负的时刻。over 轨道在整个时间窗里逐帧取样。"""
    if tr is None or isinstance(tr, (int, float, str)):
        return []
    ts: list[float] = []
    if "keys" in tr:
        if "over" in tr:
            o = tr["over"]
            n = int((o["end"] - o["start"]) * FPS) + 1
            ts += [o["start"] + i / FPS for i in range(n + 1)]
        else:
            ts += [k["t"] for k in tr["keys"]]
    if "spring" in tr:
        ts.append(tr["spring"]["start"])
    if "steps" in tr:
        ts += [s["t"] for s in tr["steps"]]
    if "wave" in tr:
        ts += [tr["wave"]["from"], tr["wave"]["to"]]
    return ts


def _change_times(el: dict) -> list[float]:
    ts: list[float] = []
    for w in el.get("show") or []:
        ts += [w[k] for k in ("from", "to") if k in w]
    for f in ("opacity", "wipe", "scale"):
        ts += _track_times(el.get(f))
    if el["type"] == "path":
        for p in el["paths"]:
            ts += _track_times(p.get("opacity")) + _track_times(p.get("draw"))
    return ts


def _label(el: dict, where: str) -> str:
    return f"{where}（{el['id']}）" if el.get("id") else where


def find_reveals(ep: Episode) -> list[Reveal]:
    out: list[Reveal] = []
    last = ep.n_frames

    def walk(el: dict, where: str, chain: list[dict], station: str | None):
        def chain_on(t: float, upto: list[dict]) -> bool:
            return all(_own_visible(a, t) for a in upto)

        frames: set[int] = set()
        for t in _change_times(el):
            f = round(t * FPS)
            frames.update(k for k in (f - 1, f, f + 1) if 1 <= k <= last)
        for k in sorted(frames):
            t, tp = k / FPS, (k - 1) / FPS
            if _own_visible(el, t) and not _own_visible(el, tp) and chain_on(tp, chain) and chain_on(t, chain):
                out.append(Reveal(t, k, where, _label(el, where), station, "出现"))
        src = el.get("src")
        if el["type"] == "image" and isinstance(src, dict):
            for prev, step in zip(src["steps"], src["steps"][1:]):
                k = round(step["t"] * FPS)
                if step["v"] != prev["v"] and 1 <= k <= last and chain_on(k / FPS, chain + [el]):
                    out.append(Reveal(k / FPS, k, f"{where}.src", _label(el, where), station, "换图"))
        for i, ch in enumerate(el.get("children") or []):
            walk(ch, f"{where}.children[{i}]", chain + [el], station)

    for di, d in enumerate(ep.layout.get("decor", [])):
        for i, el in enumerate(d["elements"]):
            walk(el, f"decor[{di}].elements[{i}]", [], None)
    for si, s in enumerate(ep.layout["stations"]):
        for i, el in enumerate(s["elements"]):
            walk(el, f"stations[{si}].elements[{i}]", [], s["id"])
    return sorted(out, key=lambda r: (r.frame, r.where))
