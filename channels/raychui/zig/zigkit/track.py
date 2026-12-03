"""A track is a list of actions on the film clock. It resolves to one State per film frame plus Zig's root offset.

    {"fps": 30, "spriteScale": 0.572, "end": 38.0,
     "actions": [{"at": 0.0, "action": "point", "facing": "right"},
                 {"at": 6.2, "action": "walk", "facing": "right", "distance": 960, "dy": 0},
                 {"action": "point"}, ...]}

Each action lasts until the next one starts. An action starts at its `at`, or, without `at`, when the previous one
ends, which the previous one then has to say with `duration` (seconds) or, for walk, `distance` (canvas px). Walking
moves Zig's root by exactly what his planted foot pushes back, so the feet never slide; `distance` picks the number of
walk frames that lands closest and settles the remainder (under one frame's step) while he stops.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from . import draw
from .actions import ACTIONS

FACING = {"right": 1, "left": -1}
V11_SPRITE_SCALE = 500 / 874  # v11 drew the 874 px sprite 500 canvas px tall


class TrackError(ValueError):
    pass


@dataclass
class Entry:
    action: str
    facing: str
    start: float
    end: float | None = None
    distance: float | None = None  # canvas px, walk only
    dy: float = 0.0  # canvas px, walk only
    first: int = 0  # first film frame
    last: int = 0  # one past the last film frame

    @property
    def sign(self) -> int:
        return FACING[self.facing]

    @property
    def act(self) -> str:
        return draw.engine_act(self.action, self.sign)


@dataclass
class Resolved:
    fps: int
    sprite_scale: float
    first: int
    entries: list[Entry]
    states: list[draw.State] = field(default_factory=list)
    owners: list[int] = field(default_factory=list)  # entry index per frame
    records: list[draw.Recorded] = field(default_factory=list)
    x: list[float] = field(default_factory=list)  # root offset, sprite px
    y: list[float] = field(default_factory=list)


def _sec(x: float) -> float:
    return round(float(x), 9)


def _frame_at(t: float, fps: int) -> int:
    """First film frame n with n / fps >= t."""
    n = math.ceil(t * fps - 1e-6)
    return n if n / fps >= t else n + 1


def parse(doc: dict) -> tuple[int, float, list[dict], float | None]:
    fps = int(doc.get("fps", 30))
    if fps != 30:
        raise TrackError("the library is drawn at 30 fps")
    scale = float(doc.get("spriteScale", V11_SPRITE_SCALE))
    acts = doc.get("actions") or []
    if not acts:
        raise TrackError("a track needs at least one action")
    for i, a in enumerate(acts):
        name = a.get("action")
        if name not in ACTIONS:
            raise TrackError(f"actions[{i}]: unknown action {name!r}; known: {', '.join(ACTIONS)}")
        if a.get("facing", "right") not in FACING:
            raise TrackError(f"actions[{i}]: facing must be 'right' or 'left'")
        if name != "walk" and ("distance" in a or "dy" in a):
            raise TrackError(f"actions[{i}]: only walk takes distance / dy")
        if "duration" in a and "distance" in a:
            raise TrackError(f"actions[{i}]: give duration or distance, not both")
        if "distance" in a and float(a["distance"]) <= 0:
            raise TrackError(f"actions[{i}]: distance must be positive (facing sets the direction)")
        if "duration" in a and float(a["duration"]) <= 0:
            raise TrackError(f"actions[{i}]: duration must be positive")
        if i and "at" in a and ("duration" in acts[i - 1] or "distance" in acts[i - 1]):
            raise TrackError(f"actions[{i}]: has 'at' but actions[{i - 1}] already sets its own length")
        if i and "at" not in a and not ("duration" in acts[i - 1] or "distance" in acts[i - 1]):
            raise TrackError(f"actions[{i}]: needs 'at', or actions[{i - 1}] needs duration / distance")
    end = doc.get("end")
    last = acts[-1]
    if end is not None and ("duration" in last or "distance" in last):
        raise TrackError("give the track 'end' or the last action's length, not both")
    if end is None and not ("duration" in last or "distance" in last):
        raise TrackError("the track needs 'end', or the last action needs duration / distance")
    return fps, scale, acts, (None if end is None else _sec(end))


def resolve(doc: dict, record_all) -> Resolved:
    """Lay the actions on the film clock and work out every frame's State, draw record and root offset.

    record_all(states) -> [draw.Recorded] does the per-frame engine pass (the caller may run it in parallel)."""
    fps, scale, acts, end = parse(doc)
    res = Resolved(fps, scale, 0, [])
    entries = res.entries
    for i, a in enumerate(acts):
        start = _sec(a["at"]) if "at" in a else (entries[-1].end if entries else 0.0)
        if entries and start <= entries[-1].start:
            raise TrackError(f"actions[{i}] starts at {start}s, not after actions[{i - 1}] ({entries[-1].start}s)")
        if entries and entries[-1].end is None:
            entries[-1].end = start
        e = Entry(a["action"], a.get("facing", "right"), start,
                  distance=float(a["distance"]) / scale if "distance" in a else None,
                  dy=float(a.get("dy", 0.0)) / scale)
        if "duration" in a:
            e.end = _sec(start + float(a["duration"]))
        entries.append(e)
        if i == 0:
            res.first = _frame_at(max(0.0, start), fps)
        if e.distance is not None:
            e.end = _walk_end(res, i)
    if entries[-1].end is None:
        entries[-1].end = end
    if entries[-1].end <= entries[-1].start:
        raise TrackError("the track ends before its last action starts")
    for e in entries:
        e.first, e.last = _frame_at(e.start, fps), _frame_at(e.end, fps)
    _fill(res, record_all)
    return res


def _owner(entries: list[Entry], n: int, fps: int) -> int:
    return max(k for k, e in enumerate(entries) if e.start <= n / fps)


def _state(entries: list[Entry], i: int, t: float) -> draw.State:
    e = entries[i]
    acts = ((entries[i - 1].start, entries[i - 1].act), (e.start, e.act)) if i else ((e.start, e.act),)
    return draw.State(t, acts, e.sign, draw.WALK_VX if e.action == "walk" else 0)


def _step(prev, cur, walking: bool) -> float:
    """Root advance (sprite px) into this frame: minus the planted foot's move, so that foot stays put on the page.

    prev / cur are (State, Recorded). Only while walking in side view with an unchanged facing. The planted foot is
    the one on the straighter leg: Zig's walk bobs, so the bent swing foot is sometimes the lower one."""
    if not walking or prev is None:
        return 0.0
    (ps, pr), (cs, cr) = prev, cur
    if ps.facing != cs.facing or pr.view != "side" or cr.view != "side":
        return 0.0
    planted = min("LR", key=lambda s: pr.knees[s] + cr.knees[s])
    return -(cr.feet[planted][0] - pr.feet[planted][0])


def _walk_end(res: Resolved, i: int) -> float:
    """End time of walk i: the frame whose travel lands closest to its distance."""
    entries, fps, e = res.entries, res.fps, res.entries[i]
    n = _frame_at(e.start, fps)
    prev = None
    if i and n - 1 >= res.first:
        s = _state(entries, i - 1, (n - 1) / fps)
        prev = (s, draw.record(s))
    travelled, best = 0.0, None
    while n < (e.start + 600) * fps:
        s = _state(entries, i, n / fps)
        cur = (s, draw.record(s))
        travelled += abs(_step(prev, cur, True))
        if best is None or abs(travelled - e.distance) < abs(best[1] - e.distance):
            best = (n + 1, travelled)
        if travelled >= e.distance:
            return _sec(best[0] / fps)
        prev, n = cur, n + 1
    raise TrackError(f"walk at {e.start}s cannot cover {e.distance * res.sprite_scale:.0f} px in 10 minutes")


def _fill(res: Resolved, record_all) -> None:
    entries, fps = res.entries, res.fps
    for n in range(res.first, entries[-1].last):
        i = _owner(entries, n, fps)
        res.owners.append(i)
        res.states.append(_state(entries, i, n / fps))
    res.records = record_all(res.states)
    # Per-frame root deltas (sprite px), summed at the end.
    dx = [0.0] * len(res.states)
    dy = [0.0] * len(res.states)
    for k in range(1, len(res.states)):
        walking = entries[res.owners[k]].action == "walk"
        dx[k] = _step((res.states[k - 1], res.records[k - 1]), (res.states[k], res.records[k]), walking)
    blend = max(1, round(draw.BLEND * fps))
    for i, e in enumerate(entries):
        own = [k for k, o in enumerate(res.owners) if o == i]
        if e.action != "walk" or not own:
            continue
        travelled = sum(abs(dx[k]) for k in own)
        if e.dy:  # vertical travel follows the horizontal progress
            for k in own:
                dy[k] += e.dy * (abs(dx[k]) / travelled if travelled else (k == own[-1]))
        if e.distance is not None:  # settle the last part-step while he stops (or over his last steps if he never does)
            rest = (e.distance - travelled) * e.sign
            after = [k for k, o in enumerate(res.owners) if o == i + 1][:blend] or own[-blend:]
            for k in after:
                dx[k] += rest / len(after)
    x = y = 0.0
    for a, b in zip(dx, dy):
        x, y = x + a, y + b
        res.x.append(x)
        res.y.append(y)
