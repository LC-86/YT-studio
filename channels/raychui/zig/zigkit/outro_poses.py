"""The outro's acts (#13): Zig jumps out of the panorama to the front and talks to the viewer, with a gesture for each
call to action, then waves goodbye. The same Zig, drawn with the engine's own rig and pen.

Like zigkit/episode_poses.py these are pose functions in the engine's form (canvas/hero.py: u = seconds since the act
started -> (pose, face, view, extras)), registered in the engine's act table at import, so engine/ (and with it the
engine fingerprint and the library) is untouched. Facing left, draw.py mirrors them like every front-view act.

Some gestures need a few strokes the rig has no part for: a thumb, a pointing finger with a click, a speech bubble.
draw.py calls overlay() after the engine has drawn Zig; it draws them in the engine's coordinates with the engine's
pen (its doubled sketchy line and pen weight), on the gesturing hand. Every act not listed here draws nothing there.

Where a raised hand shows: his head is big (radius 44 engine units, ears out to about 57) and his arms short (47), so
a hand at head height is behind his head or ears. A hand raised to be seen goes out to the side just above his
shoulder: about 62 units out and 108 up from his feet (his shoulder is about 19 out, 92 up). Hand targets below are in
engine units from his feet: x toward the side he gestures with (his right unless mirrored), y up.
"""
import math

from canvas.hero import ACTS, BLEND, _f, _p
from canvas.kids import KID
from doodle.engine import INK, clamp, eio, lerp, spring
from doodle.shapes import ell

WHITE = (255, 255, 255)
RED = (222, 64, 58)

# Seconds after each act starts (CATALOG.md describes them for the people choosing them).
JUMP = dict(crouch=0.18, takeoff=0.24, land=0.78, settle=1.1)
TAPS = (0.35, 0.75)  # subscribe: the finger presses at these moments
BUBBLE = 0.2  # comment: the bubble pops up from here

REST = {"R": (27.0, 47.0), "L": (-27.0, 47.0)}  # about where BASE hangs the hands


# ---------- arms to hand targets (as zigkit/episode_poses.py; kept here so the outro does not depend on an episode) ----------
def _shoulders(pose):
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
    l1, l2 = KID["ua"], KID["fa"]
    ox, oy = sx * (hand[0] - shoulder[0]), shoulder[1] - hand[1]  # outward, down
    d = min(math.hypot(ox, oy), (l1 + l2) * .995)
    phi = math.atan2(ox, oy)
    a = math.acos(clamp((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d), -1, 1))
    ua = max(phi + a, phi - a, key=lambda t: math.sin(t) + math.cos(t))
    ex, ey = l1 * math.sin(ua), l1 * math.cos(ua)
    return ua, math.atan2(ox - ex, oy - ey)


def _arms(pose, hands):
    sh = _shoulders(pose)
    for s, sx in (("R", 1), ("L", -1)):
        if s in hands:
            pose["ua" + s], pose["fa" + s] = _reach(sh[s], hands[s], sx)
    return pose


def _mixp(a, b, k):
    return (lerp(a[0], b[0], k), lerp(a[1], b[1], k))


def _legs(c):
    """Knees bent by c (0 standing, 1 deep crouch)."""
    return dict(thL=.27 + .5 * c, shL=.27 - .45 * c, thR=.27 + .5 * c, shR=.27 - .45 * c)


# ---------- acts ----------
def jump_in(u):
    """Jump toward the viewer: crouch (to .18 s), spring up with arms flung wide (off the ground .24-.78 s, legs
    tucked), land squashed with arms out for balance, stand ready by 1.1 s. Where he goes and how big he gets is the
    canvas's part (the stage's front layer moves and grows him along a hop); here he stays on his feet point."""
    c, to, ld, st = JUMP["crouch"], JUMP["takeoff"], JUMP["land"], JUMP["settle"]
    if u < c:
        crouch, air = eio(u / c), 0.0
    elif u < to:
        crouch, air = 1 - eio((u - c) / (to - c)), 0.0
    elif u < ld:
        crouch, air = 0.0, math.sin(math.pi * (u - to) / (ld - to))
    else:
        crouch, air = (1 - eio((u - ld) / (st - ld))) * .8, 0.0
    up = eio(clamp((u - c * .6) / (to - c * .6)))  # arms swing up as he springs
    down = eio(clamp((u - ld + .08) / (st - ld + .08)))  # and out to the sides as he lands
    tuck = air
    ua = lerp(lerp(.5, 1.95, up), 1.25, down)  # flung up and wide, out past his ears
    fa = lerp(lerp(.1, 2.3, up), 1.55, down)
    if u < c:  # arms back as he crouches
        ua, fa = lerp(.32, .5, crouch), lerp(.22, .1, crouch)
    legs = _legs(crouch)
    legs.update(thL=legs["thL"] + .55 * tuck, shL=legs["shL"] - .9 * tuck, thR=legs["thR"] + .55 * tuck,
                shR=legs["shR"] - .9 * tuck)
    pose = _p(uaL=ua, faL=fa, uaR=ua, faR=fa, hip=-14 * air, sq=1 - .1 * crouch + .06 * air, head=-.06 * air,
              lean=.05 * crouch, **legs)
    face = _f(eyes="happy", mouth="open") if to - .04 < u < ld + .15 else _f(mouth="smile")
    return pose, face, "front", []


# Thumbs up: his hand out at shoulder height on his gesturing side, thumb up; a little pump at .3 s.
THUMB_HAND = (62.0, 86.0)


def thumbs_up(u):
    k = spring(u, .3)
    pump = math.sin(math.pi * clamp((u - .3) / .25)) if u > .3 else 0.0
    hand = _mixp(REST["R"], (THUMB_HAND[0], THUMB_HAND[1] + 5 * pump), k)
    pose = _arms(_p(head=.1 * k, lean=-.03 * k), {"R": hand})
    return pose, _f(eyes="wink", mouth="talk"), "front", []


# Subscribe: he points down and out (where the button is, under the video) and presses twice.
POINT_HAND = (58.0, 42.0)


def subscribe(u):
    k = spring(u, .3)
    press = sum(math.sin(math.pi * clamp((u - t) / .16)) for t in TAPS)
    hand = _mixp(REST["R"], (POINT_HAND[0] + 2 * press, POINT_HAND[1] - 5 * press), k)
    pose = _arms(_p(head=.14 * k, lean=.05 * k), {"R": hand})
    return pose, _f(mouth="talk", brows="up"), "front", []


# Comment: a speech bubble with three dots pops up beside his head; his hand points up at it.
COMMENT_HAND = (62.0, 108.0)
BUBBLE_AT, BUBBLE_R = (73.0, 36.0), (24.0, 17.0)  # bubble centre from his head centre: out, up


def comment(u):
    k = spring(u, .3)
    hand = _mixp(REST["R"], COMMENT_HAND, k)
    pose = _arms(_p(head=-.08 * k, lean=-.03 * k), {"R": hand})
    return pose, _f(eyes="up" if u < .5 else "dot", mouth="talk"), "front", []


# Wave, hand in sight: his arm out to the side, forearm up, waving out and in beside (not behind) his head.
def wave_big(u):
    w = math.sin(u * 11) * clamp(u / .2)
    pose = _p(uaR=1.75, faR=2.08 + .32 * w, uaL=.3, faL=.22, head=-.1, lean=-.04)
    return pose, _f(eyes="happy" if u > .3 else "dot", mouth="open" if u > .3 else "smile"), "front", []


# On-screen buttons (#13, the chief editor's 2026-12-05 notes): the outro now shows Like/Share/Save/Subscribe buttons
# beside him, so he points AT them, sideways, instead of a thumbs up (a raised fist with one digit read as a rude
# gesture) or pointing down under the video. Both keep the finger level and outward toward the buttons.
# point_buttons: hand out just below his ears, finger level and a little up at the Like/Share/Save row; a poke per word.
# Taps are seconds after the act starts, set for the outro recording (act at 1.79 s; like 2.04, share 2.62, save 3.18).
ROW_HAND, ROW_DIR, ROW_TAPS = (62.0, 104.0), (.96, -.28), (.25, .83, 1.39)
# press_subscribe: hand out at mid-chest, finger level at the Subscribe button below the row; presses twice
# (act at 3.52 s; subscribe 3.82).
SUB_HAND, SUB_DIR, SUB_TAPS = (56.0, 66.0), (.99, .12), (.3, .7)


def _poke(u, taps):
    return sum(math.sin(math.pi * clamp((u - t) / .16)) for t in taps)


def point_buttons(u):
    k = spring(u, .3)
    press = _poke(u, ROW_TAPS)
    hand = _mixp(REST["R"], (ROW_HAND[0] + 4 * press, ROW_HAND[1]), k)
    pose = _arms(_p(head=.08 * k, lean=-.03 * k), {"R": hand})
    return pose, _f(mouth="talk", brows="up"), "front", []


def press_subscribe(u):
    k = spring(u, .3)
    press = _poke(u, SUB_TAPS)
    hand = _mixp(REST["R"], (SUB_HAND[0] + 4 * press, SUB_HAND[1]), k)
    pose = _arms(_p(head=.12 * k, lean=.04 * k), {"R": hand})
    return pose, _f(mouth="talk", brows="up"), "front", []


ACTS.update(jump_in=jump_in, thumbs_up=thumbs_up, subscribe=subscribe, comment=comment, wave_big=wave_big,
            point_buttons=point_buttons, press_subscribe=press_subscribe)


# ---------- strokes on top ----------
_KW = .7 * min(1.0, (1.6 / 2.8) ** .6)  # canvas/kids.py pen weight for Zig ('fine') at the library scale


def _sk(p, pts, w, seed, closed=False):
    """canvas/kids.py sk() with Zig's pen: a firm stroke and a thinner, looser one."""
    p.path(pts, INK, w * _KW, 1, seed, closed=closed, pen=False)
    p.path(pts, INK, max(1.5, w * .3) * _KW, 1, seed + 777, closed=closed, pen=False, amp=1.8)


def _capsule(cx, cy, dx, dy, length, width):
    """A rounded finger shape from (cx, cy) along unit (dx, dy)."""
    nx, ny = -dy, dx
    r = width / 2
    ex, ey = cx + dx * length, cy + dy * length
    pts = [(cx + nx * r, cy + ny * r)]
    for i in range(9):  # the far end, round
        a = math.pi * i / 8
        pts.append((ex + (nx * math.cos(a) + dx * math.sin(a)) * r, ey + (ny * math.cos(a) + dy * math.sin(a)) * r))
    pts.append((cx - nx * r, cy - ny * r))
    return pts


def _finger(p, x, y, dx, dy, length, width, seed):
    q = _capsule(x, y, dx, dy, length, width)
    p.poly(q, WHITE, a=1, seed=seed)
    _sk(p, q, 4, seed + 1, closed=True)


def _gesture(name):
    """(act, mirrored) for an engine act name such as 'thumbs_up' or 'thumbs_up:left'."""
    base, _, side = name.partition(":")
    return base, side == "left"


def overlay(p, s, info, cx, gy, sc):
    """Draw the current outro act's extra strokes (none for any other act). During the blend into the next act the
    previous one's strokes stay for the first half, as canvas/hero.py keeps the previous face."""
    t0, name = s.acts[-1]
    u = s.t - t0
    if u < BLEND and len(s.acts) > 1 and eio(u / BLEND) < .5:
        t0, name = s.acts[-2]
        u = s.t - t0
        fading = True
    else:
        fading = False
    act, mirrored = _gesture(name)
    if act not in DRAW:
        return
    hand = "L" if mirrored else "R"
    sx = -1 if mirrored else 1
    hx, hy = info["hands"][hand]
    p.push(cx, gy, sc)
    try:
        DRAW[act](p, u, hx, hy, sx, info, fading)
    finally:
        p.pop()


def _draw_thumb(p, u, hx, hy, sx, info, fading):
    if u < .12:
        return
    # thumb up from the top of his fist, leaning a little outward
    a = -.12 * sx
    _finger(p, hx + sx * 2, hy - 4, math.sin(a), -math.cos(a), 15, 9, 3101)


def _draw_point(p, u, hx, hy, sx, info, fading):
    if u < .12:
        return
    # the finger points on along his forearm: down and out
    dx, dy = sx * .55, .835
    _finger(p, hx + dx * 4, hy + dy * 4, dx, dy, 12, 6, 3111)
    if fading:
        return
    tip = (hx + dx * 19, hy + dy * 19)
    for i, t in enumerate(TAPS):
        k = clamp((u - t - .06) / .14)
        if 0 < k < 1:  # a click: three short ticks around the fingertip
            r0, r1 = 5 + 6 * k, 11 + 8 * k
            for j, ang in enumerate((-.9, 0.0, .9)):
                ax, ay = math.sin(ang) * sx, math.cos(ang)
                p.path([(tip[0] + ax * r0, tip[1] + ay * r0), (tip[0] + ax * r1, tip[1] + ay * r1)], RED, 4 * _KW * 1.4,
                       1, 3120 + 3 * i + j, pen=False)


def _draw_bubble(p, u, hx, hy, sx, info, fading):
    k = spring(u - BUBBLE, .3)
    if k <= .02:
        return
    gx, gy = info["head"]  # head centre, engine coords (y down); it is about 142 units above his feet standing
    bx, by = gx + sx * BUBBLE_AT[0], gy - BUBBLE_AT[1]
    p.push(bx, by, k)
    try:
        rx, ry = BUBBLE_R
        q = ell(bx, by, rx, ry, 40)
        # tail toward his mouth side, from the bubble's lower inner edge
        tail = [(bx - sx * rx * .55, by + ry * .7), (bx - sx * rx * 1.05, by + ry * 1.55), (bx - sx * rx * .15, by + ry * .95)]
        p.poly(q, WHITE, a=1, seed=3131)
        p.poly(tail, WHITE, a=1, seed=3132)
        _sk(p, q, 5, 3133, closed=False)
        p.path(tail, INK, 4 * _KW, 1, 3134, pen=False)
        for i in (-1, 0, 1):
            d = clamp((u - BUBBLE - .2 - .1 * (i + 1)) / .1) if not fading else 1.0
            if d > 0:
                p.poly(ell(bx + i * 8, by, 2.6 * d, 2.6 * d, 10), INK, a=1)
    finally:
        p.pop()


def _side_point(direction, taps):
    """A finger level and outward from his fist along (direction) (engine y down), with a red click at each tap."""
    def draw(p, u, hx, hy, sx, info, fading):
        if u < .12:
            return
        dx, dy = sx * direction[0], direction[1]
        _finger(p, hx + dx * 4, hy + dy * 4, dx, dy, 13, 6, 3141)
        if fading:
            return
        tip = (hx + dx * 20, hy + dy * 20)
        for i, t in enumerate(taps):
            k = clamp((u - t - .06) / .14)
            if 0 < k < 1:
                r0, r1 = 5 + 6 * k, 11 + 8 * k
                for j, ang in enumerate((-.9, 0.0, .9)):
                    ax, ay = dx * math.cos(ang) - dy * math.sin(ang), dx * math.sin(ang) + dy * math.cos(ang)
                    p.path([(tip[0] + ax * r0, tip[1] + ay * r0), (tip[0] + ax * r1, tip[1] + ay * r1)], RED,
                           4 * _KW * 1.4, 1, 3150 + 3 * i + j, pen=False)
    return draw


DRAW = dict(thumbs_up=_draw_thumb, subscribe=_draw_point, comment=_draw_bubble,
            point_buttons=_side_point(ROW_DIR, ROW_TAPS), press_subscribe=_side_point(SUB_DIR, SUB_TAPS))
