"""A track (format: README.md) resolves to one draw.State per film frame plus Zig's root offset.

Walking moves the root by exactly what the planted foot pushes back, so the feet never slide. A walk with a distance
and a fixed end (a timed walk: the route sets the speed) gets a gait whose steps cover that distance in that time;
when no gait in range can, Zig slides the difference, as v11 did."""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from . import draw
from .actions import TAKEABLE

FACING = {"right": 1, "left": -1}
V11_SPRITE_SCALE = 500 / 874  # v11 drew the 874 px sprite 500 canvas px tall

# Timed walks: speed factor s relative to the library walk. Cadence and thigh swing share it (about sqrt each); each
# stays in its range, so s itself spans about 0.31-2.27 (roughly 60-420 canvas px/s at v11 size).
CADENCE_RANGE = (0.6, 1.6)  # x the library walk's 1.5 cycles/s (3 steps/s)
SWING_RANGE = (0.22, 0.62)  # thigh swing, radians (library walk 0.42)
SLIDE_TOLERANCE = 0.02  # a timed walk whose steps miss the distance by more than this fraction is reported as sliding


class TrackError(ValueError):
    pass


@dataclass
class Entry:
    action: str
    facing: str
    start: float
    end: float | None = None
    distance: float | None = None  # sprite px, walk only
    dy: float = 0.0  # sprite px, walk only
    first: int = 0  # first film frame
    last: int = 0  # one past the last film frame
    timed: bool = False  # walk with distance and a fixed end: the gait is fitted to the speed
    gait: str | None = None  # engine act of a fitted walk
    fit: dict | None = None  # timed walk: speed factor, rate, swing, unscaled travel (sprite px)

    @property
    def sign(self) -> int:
        return FACING[self.facing]

    @property
    def act(self) -> str:
        return self.gait or draw.engine_act(self.action, self.sign)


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
        if name not in TAKEABLE:
            raise TrackError(f"actions[{i}]: unknown action {name!r}; known: {', '.join(TAKEABLE)}")
        if a.get("facing", "right") not in FACING:
            raise TrackError(f"actions[{i}]: facing must be 'right' or 'left'")
        if name != "walk" and ("distance" in a or "dy" in a):
            raise TrackError(f"actions[{i}]: only walk takes distance / dy")
        if "distance" in a and float(a["distance"]) <= 0:
            raise TrackError(f"actions[{i}]: distance must be positive (facing sets the direction)")
        if "duration" in a and float(a["duration"]) <= 0:
            raise TrackError(f"actions[{i}]: duration must be positive")
        # A walk with distance has its own length (set by its steps) unless its end is fixed: by duration, by the next
        # action's 'at' or by the track 'end'. Then it is a timed walk.
        if i and "at" in a and "duration" in acts[i - 1]:
            raise TrackError(f"actions[{i}]: has 'at' but actions[{i - 1}] already sets its own length")
        if i and "at" not in a and not ("duration" in acts[i - 1] or "distance" in acts[i - 1]):
            raise TrackError(f"actions[{i}]: needs 'at', or actions[{i - 1}] needs duration / distance")
    end = doc.get("end")
    last = acts[-1]
    if end is not None and "duration" in last:
        raise TrackError("give the track 'end' or the last action's duration, not both")
    if end is None and not ("duration" in last or "distance" in last):
        raise TrackError("the track needs 'end', or the last action needs duration / distance")
    return fps, scale, acts, (None if end is None else _sec(end))


def _is_timed(acts: list[dict], i: int, end: float | None) -> bool:
    a = acts[i]
    if "distance" not in a:
        return False
    nxt = acts[i + 1] if i + 1 < len(acts) else None
    return "duration" in a or (nxt is not None and "at" in nxt) or (nxt is None and end is not None)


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
                  dy=float(a.get("dy", 0.0)) / scale, timed=_is_timed(acts, i, end))
        if "duration" in a:
            e.end = _sec(start + float(a["duration"]))
        entries.append(e)
        if i == 0:
            res.first = _frame_at(max(0.0, start), fps)
        if e.distance is not None and not e.timed:
            e.end = _walk_end(res, i)
    if entries[-1].end is None:
        entries[-1].end = end
    if entries[-1].end <= entries[-1].start:
        raise TrackError("the track ends before its last action starts")
    for e in entries:
        e.first, e.last = _frame_at(e.start, fps), _frame_at(e.end, fps)
    for i, e in enumerate(entries):
        if e.timed:
            _fit_gait(res, i, record_all)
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


def gait(s: float) -> tuple[float, float]:
    """(rate, swing) of the walk s times as fast as the library walk, within the ranges (clamped outside them)."""
    rate0, amp0 = draw.WALK_GAIT
    c = min(max(math.sqrt(s), CADENCE_RANGE[0]), CADENCE_RANGE[1])
    sw = min(max(s / c * math.sin(amp0), math.sin(SWING_RANGE[0])), math.sin(SWING_RANGE[1]))
    c = min(max(s / (sw / math.sin(amp0)), CADENCE_RANGE[0]), CADENCE_RANGE[1])
    return rate0 * c, math.asin(sw)


SPEED_RANGE = tuple(c * math.sin(a) / math.sin(draw.WALK_GAIT[1]) for c, a in zip(CADENCE_RANGE, SWING_RANGE))


def _credited(res: Resolved, i: int) -> range:
    """Film frames whose root step counts toward timed walk i: its own frames, plus the next action's first frame,
    which still shows the walk's last pose (the blend into the next act starts from it), so he arrives at its end."""
    e = res.entries[i]
    stop = e.last + 1 if i + 1 < len(res.entries) else e.last
    after_timed = i > 0 and res.entries[i - 1].timed  # then his first frame still shows that walk: credited to it
    return range(e.first + after_timed, stop)


def _travel(res: Resolved, i: int, record_all) -> float:
    """Sprite px the planted foot carries timed walk i with its current gait."""
    entries, fps = res.entries, res.fps
    frames = list(_credited(res, i))
    if frames[0] - 1 >= res.first:
        frames.insert(0, frames[0] - 1)
    states = [_state(entries, _owner(entries, n, fps), n / fps) for n in frames]
    recs = record_all(states)
    pairs = list(zip(states, recs))
    return entries[i].sign * sum(_step(a, b, True) for a, b in zip([None] + pairs[:-1], pairs))


def _fit_gait(res: Resolved, i: int, record_all) -> None:
    """Choose the gait whose steps cover timed walk i's distance in its time (secant on the speed factor)."""
    e = res.entries[i]

    def at(s):
        e.gait = draw.gait_act(*gait(s))
        return _travel(res, i, record_all)

    lo, hi = SPEED_RANGE
    tries = {1.0: at(1.0)}
    s = min(max(e.distance / tries[1.0], lo), hi) if tries[1.0] else hi
    for _ in range(8):
        if s in tries:
            break
        tries[s] = at(s)
        got = tries[s]
        if abs(got - e.distance) <= 0.003 * e.distance:
            break
        if (s >= hi and got < e.distance) or (s <= lo and got > e.distance):
            break  # out of range: he will slide
        (s1, t1), (s2, t2) = sorted(tries.items(), key=lambda kv: abs(kv[1] - e.distance))[:2]
        s = s1 if t1 == t2 else s1 + (e.distance - t1) * (s2 - s1) / (t2 - t1)
        s = min(max(s, lo), hi)
    s = min(tries, key=lambda k: abs(tries[k] - e.distance))
    rate, amp = gait(s)
    e.gait = draw.gait_act(rate, amp)
    e.fit = dict(s=s, rate=rate, swing=amp, travel=tries[s])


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
    credited = {n - res.first for i, e in enumerate(entries) if e.timed for n in _credited(res, i)}
    for k in range(1, len(res.states)):
        walking = entries[res.owners[k]].action == "walk" or k in credited
        dx[k] = _step((res.states[k - 1], res.records[k - 1]), (res.states[k], res.records[k]), walking)
    blend = max(1, round(draw.BLEND * fps))
    for i, e in enumerate(entries):
        own = [k for k, o in enumerate(res.owners) if o == i]
        if e.timed:
            own = [n - res.first for n in _credited(res, i)]
        if e.action != "walk" or not own:
            continue
        if e.timed:  # cover exactly the distance by the end; any shortfall or excess is the slide
            net = e.sign * sum(dx[k] for k in own)
            if net > 0:
                for k in own:
                    dx[k] *= e.distance / net
                e.fit["scale"] = e.distance / net
            else:  # no forward steps at all: glide
                for k in own:
                    dx[k] = e.sign * e.distance / len(own)
                e.fit["scale"] = math.inf
        travelled = sum(abs(dx[k]) for k in own)
        if e.dy:  # vertical travel follows the horizontal progress
            for k in own:
                dy[k] += e.dy * (abs(dx[k]) / travelled if travelled else (k == own[-1]))
        if e.distance is not None and not e.timed:  # settle the last part-step while he stops (or over his last steps if he never does)
            rest = (e.distance - travelled) * e.sign
            after = [k for k, o in enumerate(res.owners) if o == i + 1][:blend] or own[-blend:]
            for k in after:
                dx[k] += rest / len(after)
    x = y = 0.0
    for a, b in zip(dx, dy):
        x, y = x + a, y + b
        res.x.append(x)
        res.y.append(y)
