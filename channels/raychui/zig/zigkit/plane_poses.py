"""The paper plane (made for 01-page-three #13, in the library since #14): Zig takes off in a paper plane, flies, lands. Drawn with the
engine's own rig and pen, the same Zig; registered in the engine's act table like zigkit/episode_poses.py, so engine/
and the library stay untouched.

The plane itself is not drawn here: it is a prop the canvas hangs on his feet point, in two layers (the far wing behind
him, the body and near wing in front: channels/raychui/parts/paperkit/plane.py), so it travels with him, turns with his
facing and can pitch along the flight. He stands in it: the front layer covers his legs up to the crease where the
wings meet the body, about 34 engine units up just in front of him (x 28); his hands grip that crease (GRIP).

All three are side-view acts (he faces the way he flies; facing left the engine draws him side-on facing left).
Points below are engine units from his feet: x toward the way he faces, y up.
"""
import math

from canvas.hero import ACTS, BLEND, _f, _p
from canvas.kids import KID
from doodle.engine import clamp, eio, lerp

# Hands on the crease in front of him (the far hand a little behind the near one), just above it so they show.
GRIP = {"R": (28.0, 38.0), "L": (18.0, 38.5)}
REST = {"R": (6.0, 47.0), "L": (-4.0, 47.0)}

# Seconds after each act starts.
TAKEOFF = dict(grip=0.3, hop=0.3, top=0.42, down=0.55, set=0.75, speed=0.9)  # ~1.2 s
LAND = dict(touch=0.2, up=0.6, still=1.0)  # ~1.2 s


def _shoulder(pose):
    """The shoulder (engine units from the feet, x forward, y up) of a side-view pose, as canvas/kids.py kid() puts it."""
    D = KID
    reach = max(math.cos(pose["thL"]) * D["th"] + math.cos(pose["shL"]) * D["sh"],
                math.cos(pose["thR"]) * D["th"] + math.cos(pose["shR"]) * D["sh"])
    hip_up = reach + 6 - pose["hip"]
    lean, sq = pose["lean"], pose["sq"]
    neck = (math.sin(lean) * D["torso"] * sq, hip_up + math.cos(lean) * D["torso"] * sq)
    return (.8 * neck[0], hip_up + .8 * (neck[1] - hip_up))


def _reach(shoulder, hand):
    """(upper arm, forearm) angles (0 = down, positive = forward) putting the hand at `hand`, elbow down and back."""
    l1, l2 = KID["ua"], KID["fa"]
    ox, oy = hand[0] - shoulder[0], shoulder[1] - hand[1]  # forward, down
    d = min(max(math.hypot(ox, oy), 1e-6), (l1 + l2) * .995)
    phi = math.atan2(ox, oy)
    a = math.acos(clamp((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d), -1, 1))
    ua = phi - a  # elbow behind the line from shoulder to hand: arms reaching down and forward
    ex, ey = l1 * math.sin(ua), l1 * math.cos(ua)
    return ua, math.atan2(ox - ex, oy - ey)


def _arms(pose, hands):
    sh = _shoulder(pose)
    for s in "LR":
        pose["ua" + s], pose["fa" + s] = _reach(sh, hands[s])
    return pose


def _mixh(a, b, k):
    return {s: (lerp(a[s][0], b[s][0], k), lerp(a[s][1], b[s][1], k)) for s in a}


# Crouched in the plane: front leg (R) forward, back leg (L) behind, knees bent, leaning into the flight.
CROUCH = dict(thR=.9, shR=-.5, thL=.2, shL=-1.0, lean=.38, head=-.12)
STAND = dict(thR=.27, shR=.27, thL=.27, shL=.27, lean=0.0, head=0.0)


def _legs(k, extra=None):
    d = {key: lerp(STAND[key], CROUCH[key], k) for key in STAND}
    if extra:
        d.update(extra)
    return d


def plane_fly(u):
    """Crouched in the plane, gripping the crease, leaning into the flight; a slow sway and bob, speed lines."""
    w = math.sin(u * 2.2)
    legs = _legs(1.0)
    legs.update(lean=CROUCH["lean"] + .03 * w, head=CROUCH["head"] + .05 * math.sin(u * 2.2 + .5))
    pose = _arms(_p(hip=1.5 * math.sin(u * 2.2 + 1), **legs), GRIP)  # the hands stay within reach of the crease
    return pose, _f(eyes="happy", mouth="open"), "side", ["speed"]


def plane_takeoff(u):
    """Standing in the plane (it lies on the page around his feet): crouch and grip the crease (to .3 s), hop (up at
    .42 s, down at .55 s), land crouched gripping it (.75 s); speed lines from .9 s as it lifts off."""
    T = TAKEOFF
    grip = eio(clamp(u / T["grip"]))
    hop = math.sin(math.pi * clamp((u - T["hop"]) / (T["down"] - T["hop"]))) if T["hop"] < u < T["down"] else 0.0
    settle = eio(clamp((u - T["down"]) / (T["set"] - T["down"])))
    # crouch to grip, straighten for the hop (legs tuck at the top), crouch again landing
    k = grip * (1 - .7 * hop) if u < T["down"] else lerp(.7, 1.0, settle) + .15 * math.sin(math.pi * settle)
    legs = _legs(min(k, 1.15), dict(thR=lerp(STAND["thR"], CROUCH["thR"], k) + .4 * hop,
                                     shR=lerp(STAND["shR"], CROUCH["shR"], k) - .6 * hop,
                                     thL=lerp(STAND["thL"], CROUCH["thL"], k) + .3 * hop,
                                     shL=lerp(STAND["shL"], CROUCH["shL"], k) - .5 * hop))
    hands = _mixh(REST, GRIP, grip)
    pose = _arms(_p(hip=-20 * hop, sq=1 + .05 * hop, **legs), hands)
    face = _f(eyes="dot", mouth="smile", brows="up") if u < T["grip"] + .05 else _f(eyes="happy", mouth="open")
    return pose, face, "side", ["speed"] if u > T["speed"] else []


def plane_land(u):
    """The plane touches down: he dips with it (to .2 s), lets go and stands up (to .6 s), wobbles and steadies with
    his arms out (still by 1 s). The plane stays at his feet."""
    L = LAND
    dip = math.sin(math.pi * clamp(u / L["touch"]))
    up = eio(clamp((u - L["touch"]) / (L["up"] - L["touch"])))
    k = (1.0 + .2 * dip) * (1 - up)
    legs = _legs(min(k, 1.2))
    wob = math.sin(u * 11) * clamp((L["still"] - u) / (L["still"] - L["up"])) if u > L["up"] else 0.0
    legs["lean"] = legs["lean"] * (1 - up) + .07 * wob
    # hands leave the crease and swing out for balance, then hang
    out = {"R": (34.0, 66.0), "L": (-30.0, 62.0)}
    hands = _mixh(GRIP, out, up)
    hands = _mixh(hands, REST, eio(clamp((u - L["up"]) / (L["still"] - L["up"]))))
    pose = _arms(_p(hip=2 * dip, **legs), hands)
    face = _f(eyes="happy", mouth="open") if u < L["up"] else _f(mouth="smile")
    return pose, face, "side", ["speed"] if u < L["touch"] else []


PLANE_ACTS = frozenset(("plane_takeoff", "plane_fly", "plane_land"))


def draws_plane(acts, t):
    """True when the frame at film time t draws a paper-plane act, mirroring canvas.hero.pose_at: the current act, or
    the previous one while the current one is still blending out of it (u < BLEND). Such a frame has no ground shadow
    (the plane prop sits on his feet, and the soft grey ellipse showed through under its body)."""
    cur = None
    for i, (t0, _) in enumerate(acts):
        if t >= t0:
            cur = i
    if cur is None:
        return False
    if acts[cur][1] in PLANE_ACTS:
        return True
    return cur > 0 and t - acts[cur][0] < BLEND and acts[cur - 1][1] in PLANE_ACTS


ACTS.update(plane_takeoff=plane_takeoff, plane_fly=plane_fly, plane_land=plane_land)
