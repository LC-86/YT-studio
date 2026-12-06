"""A track (format: README.md) resolves to one draw.State per film frame plus Zig's root offset.

Walking moves the root by exactly what the planted foot pushes back, so the feet never slide. A walk with a distance
and a fixed end (a timed walk: the route sets the speed) gets a gait whose steps cover that distance in that time;
when no gait in range can, Zig slides the difference, as v11 did.

When a walk ends in another action, Zig settles: over the blend out of the walk's last pose the root moves so his feet
stay where the walk put them (the planted foot while he still stands side-on, the pair of feet once he turns to the
front), instead of the feet sliding or popping under a still root. He never moves back while settling: where keeping
the feet put would take him back (turning round to face the way he came, the blend walks him the other way), his
front foot stays and the trailing one comes up beside it. The walk covers the distance less that settling move, so he
still stands exactly at the distance once settled."""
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
SETTLE_ABSORB = 30.0  # sprite px: a timed walk's small miss is closed while he settles (at most ~2.4 canvas px a frame)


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
    resolution: float = 1.0  # sprites drawn this many times the library size (README: "resolution")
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


MAX_RESOLUTION = 4.0


def resolution(doc: dict) -> float:
    """How many times the library size to draw the sprites (1: the library itself)."""
    r = doc.get("resolution", 1)
    if isinstance(r, bool) or not isinstance(r, (int, float)) or not 1 <= r <= MAX_RESOLUTION:
        raise TrackError(f"resolution must be a number from 1 to {MAX_RESOLUTION:g} (got {r!r})")
    return float(r)


def parse(doc: dict) -> tuple[int, float, list[dict], float | None]:
    fps = int(doc.get("fps", 30))
    if fps != 30:
        raise TrackError("the library is drawn at 30 fps")
    resolution(doc)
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
    res = Resolved(fps, scale, 0, [], resolution=resolution(doc))
    entries = res.entries
    for i, a in enumerate(acts):
        if entries and entries[-1].distance is not None and not entries[-1].timed:
            entries[-1].end = _walk_end(res, i - 1, a)  # now that the action he settles into is known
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
        if e.distance is not None and not e.timed and i == len(acts) - 1:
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
    return draw.State(t, acts, _facing(entries, i, t), draw.WALK_VX if e.action == "walk" else 0)


def _settles(entries: list[Entry], i: int) -> bool:
    """Whether Zig settles after entry i: a walk with a distance that ends in an action other than a walk."""
    e = entries[i]
    return e.action == "walk" and e.distance is not None and i + 1 < len(entries) and entries[i + 1].action != "walk"


def _facing(entries: list[Entry], i: int, t: float) -> int:
    """Engine facing at t. Turning round as he settles after a walk, he keeps the walk's facing while the blend still
    draws him side-on (its first half, as canvas/hero.py pose_at switches view): drawn side-on facing back, the blend
    would walk his legs back the way he came, and his shoes (drawn ahead of his feet side-on) would jump forward under
    him as he turns to the front, so settling could keep them put only by stepping him back. Walks without a distance
    (v11) turn as before."""
    e = entries[i]
    if i and _settles(entries, i - 1) and e.facing != entries[i - 1].facing and (t - e.start) / draw.BLEND < .5:
        return entries[i - 1].sign
    return e.sign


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


def _settle(res: Resolved, i: int) -> range:
    """Film frames in which Zig settles after walk i: the next action's blend out of the walk's last pose (for a timed
    walk its first frame still shows that pose and is credited to the walk). Empty unless walk i has a distance and
    ends in an action other than a walk."""
    entries = res.entries
    if not _settles(entries, i):
        return range(0)
    nxt = entries[i + 1]
    start = nxt.first + (1 if entries[i].timed else 0)  # turning round too: he still faces the walk's way (_facing)
    stop = min(nxt.first + round(draw.BLEND * res.fps) + 1, nxt.last, entries[-1].last)
    return range(start, max(start, stop))


def _shoes(state, rec) -> list[float]:
    """x of the two shoes as drawn (sprite px), left to right on the page. The engine (canvas/kids.py) draws each shoe
    7 units ahead of the foot when side-on and 3.5 units outward when front-on; a turn moves the shoes, not only the
    feet."""
    if rec.view == "side":
        return sorted(f[0] + state.facing * 7 * draw.SC for f in rec.feet.values())
    return sorted([rec.feet["L"][0] - 3.5 * draw.SC, rec.feet["R"][0] + 3.5 * draw.SC])


def _settle_step(prev, cur) -> float:
    """Root advance into a settling frame, so the shoes stay put on the page. Side-on with an unchanged facing: the
    planted foot, as in walking. Front-on in both frames: the shoe that moves less. When he turns (the view or the
    facing changes) both shoes move: matched left to right, they stay where they were on average."""
    (ps, pr), (cs, cr) = prev, cur
    if ps.facing == cs.facing and pr.view == "side" and cr.view == "side":
        return _step(prev, cur, True)
    d = [q - p for p, q in zip(_shoes(ps, pr), _shoes(cs, cr))]
    if ps.facing == cs.facing and pr.view == cr.view:
        return -min(d, key=abs)
    return -sum(d) / len(d)


def _settle_advance(prev, cur, sign: int) -> float:
    """Root advance into a settling frame after a walk along sign: as _settle_step (the shoes stay put on the page),
    but never back against the walk. Where keeping the shoes put would take him back (turned round, the blend still
    walks his legs, now the other way; or the new pose swings both legs forward), the front shoe stays and the trailing
    one comes up beside it; failing that, the shoes part or close about their middle. Either way one shoe or their
    middle stays put, so it never reads as a hop. Only if every one of those moves him back is the least of them
    taken."""
    step = _settle_step(prev, cur)
    if sign * step >= 0:
        return step
    a = [sign * (q - p) for p, q in zip(_shoes(*prev), _shoes(*cur))]  # each shoe's move along the walk, root still
    front = 1 if sign > 0 else 0  # the shoes are left to right on the page
    # Root advance along the walk keeping put: the front shoe, the middle of the two, the trailing shoe.
    keep = [-a[front], -sum(a) / 2, -a[1 - front]]
    return sign * next((k for k in keep if k >= 0), max(keep))


def _spread(res: Resolved, dx: list, settle: list, gain: float, sign: int) -> bool:
    """Add gain (sprite px along the walk, either way) to the root over these settling frames (indices into res.states),
    none moving back: a gain is spread evenly, a loss taken from the frames that move forward, in proportion. Frames
    in which he turns (to the front, or round) are left alone where possible: they keep the middle of his shoes put,
    and moving him there reads as a hop. False (dx untouched) when the frames do not move forward far enough to give
    the loss back."""
    frames = [k for k in settle if res.states[k - 1].facing == res.states[k].facing
              and res.records[k - 1].view == res.records[k].view] or settle
    if gain >= 0:
        for k in frames:
            dx[k] += sign * gain / len(frames)
        return True
    ahead = sum(max(0.0, sign * dx[k]) for k in frames)
    if ahead < -gain:
        return False
    for k in frames:
        if sign * dx[k] > 0:
            dx[k] *= 1 + gain / ahead
    return True


def _walk_end(res: Resolved, i: int, nxt: dict | None = None) -> float:
    """End time of walk i: the frame whose travel lands closest to its distance. When it ends in another action (nxt:
    that action as in the track), he moves on a little while settling into it; the walk then ends where his steps and
    his settling together land closest to the distance (so settling never has to take him back)."""
    entries, fps, e = res.entries, res.fps, res.entries[i]
    n = _frame_at(e.start, fps)
    prev = None
    if i and n - 1 >= res.first:
        s = _state(entries, i - 1, (n - 1) / fps)
        prev = (s, draw.record(s))
    travelled, best = 0.0, None
    walked = {}  # end frame -> (travel up to it, the walk's last frame as (State, Recorded))
    while n < (e.start + 600) * fps:
        s = _state(entries, i, n / fps)
        cur = (s, draw.record(s))
        travelled += abs(_step(prev, cur, True))
        walked[n + 1] = (travelled, cur)
        if best is None or abs(travelled - e.distance) < abs(best[1] - e.distance):
            best = (n + 1, travelled)
        if travelled >= e.distance:
            break
        prev, n = cur, n + 1
    else:
        raise TrackError(f"walk at {e.start}s cannot cover {e.distance * res.sprite_scale:.0f} px in 10 minutes")
    if nxt is None or nxt["action"] == "walk":
        return _sec(best[0] / fps)
    # Settling moves him on by up to about a stride: try ending the walk up to that much earlier. (A walk too short to
    # settle within ends as if he did not settle; _fill then does not settle him either.)
    choice = None
    for m in sorted(walked, reverse=True):
        got, last = walked[m]
        if got < e.distance - SETTLE_REACH:
            break
        settled = _settled_from(res, i, m, last, nxt)
        if settled <= 0.5 * e.distance:
            choice = min(choice or (math.inf, m), (abs(got + settled - e.distance), m))
    return _sec((choice[1] if choice else best[0]) / fps)


SETTLE_REACH = 160.0  # sprite px: farthest a settle moves him on (about a stride and a half at the fastest gait)


def _settled_from(res: Resolved, i: int, m: int, last, nxt: dict) -> float:
    """Sprite px (along the walk) walk i moves on while settling into nxt if the walk ends at frame m; last is the
    walk's last frame (State, Recorded)."""
    e = res.entries[i]
    t = _sec(m / res.fps)
    walk = Entry(e.action, e.facing, e.start, t, e.distance, e.dy, _frame_at(e.start, res.fps), m)
    then = Entry(nxt["action"], nxt.get("facing", "right"), t, _sec(t + float(nxt.get("duration", 1.0))))
    then.first, then.last = m, _frame_at(then.end, res.fps)
    trial = Resolved(res.fps, res.sprite_scale, res.first, res.entries[:i] + [walk, then])
    frames = list(_settle(trial, i))
    if not frames:
        return 0.0
    states = [_state(trial.entries, i + 1, n / res.fps) for n in frames]
    pairs = [last] + [(s, draw.record(s)) for s in states]
    return e.sign * sum(_settle_advance(a, b, e.sign) for a, b in zip(pairs, pairs[1:]))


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
    """Sprite px the planted foot carries timed walk i with its current gait, settling included."""
    entries, fps = res.entries, res.fps
    settle = set(_settle(res, i))
    frames = sorted(set(_credited(res, i)) | settle)
    if frames[0] - 1 >= res.first:
        frames.insert(0, frames[0] - 1)
    states = [_state(entries, _owner(entries, n, fps), n / fps) for n in frames]
    recs = record_all(states)
    pairs = list(zip(states, recs))
    sign = entries[i].sign
    steps = [0.0] + [_settle_advance(a, b, sign) if n in settle else _step(a, b, True)
                     for a, b, n in zip(pairs, pairs[1:], frames[1:])]
    return entries[i].sign * sum(steps)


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
    if abs(tries[s] - e.distance) > 0.003 * e.distance:
        # Settling makes the travel jump a little with the gait (how far the last step has to close depends on where
        # in his stride he stops), so the secant can miss: try the gaits around the best one.
        for j in range(-8, 9):
            t = min(max(s * (1 + 0.01 * j), lo), hi)
            if t not in tries:
                tries[t] = at(t)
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
    settling = {n - res.first: entries[i].sign for i in range(len(entries)) for n in _settle(res, i)}
    for k in range(1, len(res.states)):
        prev, cur = (res.states[k - 1], res.records[k - 1]), (res.states[k], res.records[k])
        if k in settling:
            dx[k] = _settle_advance(prev, cur, settling[k])
        else:
            dx[k] = _step(prev, cur, entries[res.owners[k]].action == "walk" or k in credited)
    blend = max(1, round(draw.BLEND * fps))
    for i, e in enumerate(entries):
        own = [k for k, o in enumerate(res.owners) if o == i]
        if e.timed:
            own = [n - res.first for n in _credited(res, i)]
        if e.action != "walk" or not own:
            continue
        settle = [n - res.first for n in _settle(res, i)]
        own = [k for k in own if k not in settle] or own
        settled = e.sign * sum(dx[k] for k in settle)  # along his facing
        if e.distance is not None and abs(settled) > 0.5 * e.distance:  # a walk too short to settle within: as before
            for k in settle:
                dx[k] = 0.0
            settled = 0.0
        if e.timed:  # cover exactly the distance (less the settling) by the end; any shortfall or excess is the slide
            net = e.sign * sum(dx[k] for k in own)
            target = e.distance - settled
            gap = target - net
            if settle and net > 0 and abs(gap) <= SETTLE_ABSORB and _spread(res, dx, settle, gap, e.sign):
                # How far the last step has to close jumps a little with the gait, so the best gait can still miss by
                # a few px: close that while he settles rather than sliding every step (never moving him back).
                e.fit["scale"] = 1.0
            elif net > 0:
                for k in own:
                    dx[k] *= target / net
                e.fit["scale"] = target / net
            else:  # no forward steps at all: glide
                for k in own:
                    dx[k] = e.sign * target / len(own)
                e.fit["scale"] = math.inf
        travelled = sum(abs(dx[k]) for k in own)
        if e.dy:  # vertical travel follows the horizontal progress
            for k in own:
                dy[k] += e.dy * (abs(dx[k]) / travelled if travelled else (k == own[-1]))
        if e.distance is not None and not e.timed:  # settle the last part-step while he stops (or over his last steps if he never does)
            rest = (e.distance - travelled - settled) * e.sign
            if settled and _spread(res, dx, settle, rest * e.sign, e.sign):
                continue
            after = [k for k, o in enumerate(res.owners) if o == i + 1][:blend] or own[-blend:]
            for k in after:
                dx[k] += rest / len(after)
    x = y = 0.0
    for a, b in zip(dx, dy):
        x, y = x + a, y + b
        res.x.append(x)
        res.y.append(y)
