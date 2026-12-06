"""Acts made for episode 01-page-three (#13) and taken into the library at its archive step (#14), drawn with the engine's own rig and pen: the same Zig.

They are pose functions in the engine's form (canvas/hero.py, canvas/kids.py: u = seconds since the act started ->
(pose, face, view, extras)), using the same joint angles, faces and views as the engine's acts. They live here and
not in engine/, so the engine fingerprint, and with it the library, stays valid; zigkit/draw.py imports this module,
which registers them in the engine's act table (as draw.py derives its walk gaits without touching the engine).
Facing left, draw.py mirrors them like every front-view act.

Both work a sheet of paper with both hands in front of him, on the side he faces (right unless mirrored): the hands
travel between his waist and his chin, out past his shoulder, where his big head does not hide them. The hand points
below are the targets of the hands (engine units from his feet: x toward the side he faces, y up); the arm angles
that reach them are worked out per frame, so the hands run along a smooth path the canvas can hang a sheet on.
"""
import math

from canvas.hero import ACTS, _f, _p
from canvas.kids import IMPACT, KID
from doodle.engine import clamp, eio, lerp

# Hand targets (engine units from the feet; x toward the side he faces, y up). The leading hand (R facing right) is
# the outer one; the other crosses in front of his body. LOW: the sheet's bottom edge at his waist. HIGH: the sheet's
# edge at his chin, out past his shoulder (higher would go behind his head).
LOW = {"R": (50.0, 64.0), "L": (14.0, 64.0)}
HIGH = {"R": (56.0, 112.0), "L": (24.0, 102.0)}
REST = {"R": (27.0, 47.0), "L": (-27.0, 47.0)}  # about where BASE hangs the hands

# Seconds after the act starts (CATALOG.md「第一期收进来的动作」).
# flip: hands on the bottom edge; the sheet edge-on (its other side shows from then); all over; hands start down.
FLIP = dict(grab=0.2, over=0.4, done=0.6, lower=1.0)
# cover: hands on the top edge up high; the sheet pressed down over what it covers; hands let go.
COVER = dict(take=0.2, down=0.5, release=0.75)


def _shoulders(pose):
    """Shoulder points (engine units from the feet, y up) for a front-view pose, as canvas/kids.py kid() builds them."""
    D = KID
    reach = max(math.cos(pose["thL"]) * D["th"] + math.cos(pose["shL"]) * D["sh"],
                math.cos(pose["thR"]) * D["th"] + math.cos(pose["shR"]) * D["sh"])
    hip = (0.0, reach + 6 - pose["hip"])
    lean = pose["lean"]
    neck = (hip[0] + math.sin(lean) * D["torso"] * pose["sq"], hip[1] + math.cos(lean) * D["torso"] * pose["sq"])
    sh = (lerp(hip[0], neck[0], .8), lerp(hip[1], neck[1], .8))
    dx, dy = math.cos(lean), math.sin(lean)
    return {s: (sh[0] + sx * 19 * dx, sh[1] - sx * 19 * dy) for s, sx in (("R", 1), ("L", -1))}


def _reach(shoulder, hand, sx):
    """(upper arm, forearm) angles of the rig (0 = straight down, positive = outward) that put the hand at `hand`,
    elbow down and out. Points in engine units from the feet, y up; sx = +1 right arm, -1 left arm."""
    l1, l2 = KID["ua"], KID["fa"]
    ox, oy = sx * (hand[0] - shoulder[0]), shoulder[1] - hand[1]  # outward, down
    d = min(math.hypot(ox, oy), (l1 + l2) * .995)
    phi = math.atan2(ox, oy)
    a = math.acos(clamp((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d), -1, 1))
    # Of the two elbows, take the one more down and out (below a raised hand, outside a hand across the body).
    ua = max(phi + a, phi - a, key=lambda t: math.sin(t) + math.cos(t))
    ex, ey = l1 * math.sin(ua), l1 * math.cos(ua)
    return ua, math.atan2(ox - ex, oy - ey)


def _mix(a, b, k):
    return {s: (lerp(a[s][0], b[s][0], k), lerp(a[s][1], b[s][1], k)) for s in a}


def _arms(pose, hands):
    sh = _shoulders(pose)
    for s, sx in (("R", 1), ("L", -1)):
        pose["ua" + s], pose["fa" + s] = _reach(sh[s], hands[s], sx)
    return pose


def _crouch(c):
    return dict(thL=.27 + .3 * c, shL=.27 - .3 * c, thR=.27 + .3 * c, shR=.27 - .3 * c)


def flip(u):
    """Take the bottom edge of a sheet in front of him (both hands, on the side he faces) and flip it up and over:
    hands on it at .2 s, the sheet edge-on at .4 s (its other side shows from then), all over at .6 s; he holds it up,
    then lowers his hands from 1 s."""
    grab = eio(clamp(u / FLIP["grab"]))
    lift = eio(clamp((u - FLIP["grab"]) / (FLIP["done"] - FLIP["grab"])))
    back = eio(clamp((u - FLIP["lower"]) / .35))
    # Up the arc and a little out: the hands bow outward mid-lift, as the sheet turns over its top.
    bow = math.sin(math.pi * lift) * 6
    up = _mix(LOW, HIGH, lift)
    up = {s: (x + bow, y) for s, (x, y) in up.items()}
    hands = _mix(_mix(REST, LOW, grab), up, lift) if lift > 0 else _mix(REST, LOW, grab)
    hands = _mix(hands, REST, back)
    crouch = grab * (1 - lift) * .5
    pose = _p(lean=.07 * grab * (1 - lift) - .04 * lift * (1 - back), head=.1 * grab - .2 * lift * (1 - back),
              hip=-3 * math.sin(math.pi * lift), **_crouch(crouch))
    face = _f(eyes="up", mouth="open") if FLIP["grab"] < u < FLIP["done"] + .1 else _f(mouth="smile")
    return _arms(pose, hands), face, "front", []


def cover(u):
    """Pull a sheet down from up high with both hands (in front of him, on the side he faces) and press it over
    something: hands on its top edge at .2 s, pulled down and pressed at .5 s (a little push), let go from .75 s."""
    take = eio(clamp(u / COVER["take"]))
    down = eio(clamp((u - COVER["take"]) / (COVER["down"] - COVER["take"])))
    rel = eio(clamp((u - COVER["release"]) / .3))
    push = math.sin(math.pi * clamp((u - COVER["down"]) / .25)) if u > COVER["down"] else 0.0
    hands = _mix(_mix(REST, HIGH, take), LOW, down) if down > 0 else _mix(REST, HIGH, take)
    hands = {s: (x, y - 5 * push) for s, (x, y) in hands.items()}
    hands = _mix(hands, REST, rel)
    crouch = (down * .5 + .25 * push) * (1 - rel)
    pose = _p(lean=(-.04 * take * (1 - down) + .08 * down) * (1 - rel),
              head=(-.15 * take * (1 - down) + .12 * down) * (1 - rel), hip=-2 * take * (1 - down), **_crouch(crouch))
    face = _f(eyes="squeeze", mouth="grit") if .25 < u < COVER["release"] - .05 else _f(mouth="smile")
    return _arms(pose, hands), face, "front", []


ACTS.update(flip=flip, cover=cover)
IMPACT.update(flip=FLIP["over"], cover=COVER["down"])  # canvas/kids.py: when the act touches the scene
