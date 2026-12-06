"""The channel character: a small rig (joint angles), a library of acts, and three candidate designs.

Rig: limb angles are absolute, 0 = hanging straight down, positive = outward (front view) or forward (side view).
A pose is a dict of those angles plus lean, head tilt, jump height and squash. Acts are functions of the seconds
since they started; hero() blends from one act into the next, adds breathing and blinking, and draws a design.

    acts = [(t0, 'wave'), (t1, 'walk'), (t2, 'think'), ...]       # times on the caller's clock
    info = hero(p, t, x, y, acts, design='A', facing=1, vx=0, seed=0)
    info['hands']['R'], info['head']                               # attach props (a card held up, a laptop)
"""
import math
from doodle.kit import INK, ORANGE, WHITE, YEL, GREY, RED, ell, eio, clamp, lerp, spring

PI = math.pi
BASE = dict(lean=0.0, head=0.0, uaL=.32, faL=.22, uaR=.32, faR=.22, thL=.27, shL=.27, thR=.27, shR=.27, hip=0.0, sq=1.0,
            nod=0.0)
FACE = dict(eyes='dot', mouth='line', brows=None)


def _p(**kw):
    d = dict(BASE); d.update(kw); return d


def _f(**kw):
    d = dict(FACE); d.update(kw); return d


# ---------------- acts: u = seconds since the act started -> (pose, face, view, extras) ----------------
def idle(u):
    b = math.sin(u * 2.4)
    return _p(uaL=.30 + .02 * b, uaR=.30 - .02 * b, sq=1 + .012 * b), _f(), 'front', []


def _cycle(u, rate, amp, bend, arm, lean, bob):
    ph = u * 2 * PI * rate; s = math.sin(ph); c = math.cos(ph)
    thR, thL = amp * s, -amp * s
    return dict(thR=thR, shR=thR - bend * max(0, c), thL=thL, shL=thL - bend * max(0, -c),
                uaR=-arm * s, faR=-arm * s + (.35 if bend < .8 else 1.5), uaL=arm * s, faL=arm * s + (.35 if bend < .8 else 1.5),
                lean=lean, hip=-bob * abs(s))


def walk(u):
    return _p(**_cycle(u, 1.5, .42, .55, .38, .05, 7)), _f(), 'side', []


def run(u):
    return _p(**_cycle(u, 2.4, .7, 1.1, .8, .22, 16)), _f(mouth='open'), 'side', ['speed']


def wave(u):
    w = math.sin(u * 13) * clamp(u / .2)
    return _p(uaR=2.45, faR=2.85 + .45 * w, head=.1, uaL=.25), _f(mouth='smile'), 'front', []


def point(u):
    k = spring(u, .35)
    return _p(uaR=lerp(.3, 1.52, k), faR=lerp(.2, 1.56, k), lean=.06 * k, head=.12 * k, uaL=.18), _f(mouth='smile'), 'front', []


def think(u):
    s = math.sin(u * 1.8)
    return (_p(uaR=.55, faR=2.7, uaL=.55, faL=1.75, head=-.16 + .03 * s, lean=-.03),
            _f(eyes='up', mouth='side'), 'front', ['?'] if u > .3 else [])


def surprise(u):
    j = math.sin(PI * clamp(u / .32)) if u < .32 else 0.0
    return (_p(uaL=1.9, faL=2.5, uaR=1.9, faR=2.5, hip=-28 * j, lean=-.08, sq=1 + .08 * j),
            _f(eyes='wide', mouth='o', brows='up'), 'front', ['!'] if u > .08 else [])


def oops(u):
    return (_p(uaR=.95, faR=2.95, head=.22, lean=.08, uaL=.15, faL=.1),
            _f(eyes='closed', mouth='wavy'), 'front', ['sweat'] if u > .25 else [])


def shrug(u):
    k = spring(u, .3)
    return (_p(uaL=lerp(.3, 1.05, k), faL=lerp(.2, 2.15, k), uaR=lerp(.3, 1.05, k), faR=lerp(.2, 2.15, k), head=.2 * k, hip=-4 * k),
            _f(mouth='side', brows='up'), 'front', [])


def carry(u):
    b = math.sin(u * 9)
    return _p(uaL=2.7, faL=3.0, uaR=2.7, faR=3.0, hip=-2 * abs(b)), _f(mouth='smile'), 'front', []


def walk_carry(u):
    pose, face, _, ex = walk(u); pose.update(uaL=1.1, faL=1.7, uaR=1.2, faR=1.75)   # holds it out in front
    return pose, _f(mouth='smile'), 'side', ex


def push(u):
    sh = math.sin(u * 30) * .02
    return (_p(lean=.38 + sh, uaL=1.45, faL=1.5, uaR=1.5, faR=1.55, thL=-.5, shL=-.5, thR=.38, shR=.02, head=.05),
            _f(eyes='squeeze', mouth='grit'), 'side', ['strain'])


def type_(u):
    a = math.sin(u * 22); b = math.sin(u * 22 + 2)
    return (_p(thL=1.5, shL=.05, thR=1.55, shR=.1, uaL=.85 + .04 * a, faL=1.55 + .08 * a, uaR=.9 + .04 * b, faR=1.6 + .08 * b,
               lean=.08, head=.06), _f(mouth='line'), 'side', ['stool'])


def thumbs(u):
    k = spring(u, .3)
    return _p(uaR=lerp(.3, .55, k), faR=lerp(.2, 2.55, k), uaL=.25), _f(eyes='wink', mouth='smile'), 'front', ['thumb', 'sparkle'] if u > .2 else ['thumb']


def sad(u):
    return (_p(lean=.12, head=.3, uaL=.08, faL=.05, uaR=.08, faR=.05, sq=.96),
            _f(eyes='dot', mouth='frown', brows='worried'), 'front', ['cloud'] if u > .3 else [])


def cheer(u):
    if u < .18: crouch, j = u / .18, 0.0
    elif u < .62: crouch, j = 1 - (u - .18) / .1, math.sin(PI * (u - .18) / .44)
    else: crouch, j = clamp(1 - (u - .62) / .2) * .6, 0.0
    crouch = clamp(crouch)
    up = clamp((u - .1) / .15)
    sq = 1 - .12 * crouch + .1 * j
    return (_p(thL=.27 + .5 * crouch, shL=.27 - .45 * crouch, thR=.27 + .5 * crouch, shR=.27 - .45 * crouch, hip=-70 * j,
               uaL=lerp(.3, 2.65, up), faL=lerp(.2, 2.85, up), uaR=lerp(.3, 2.65, up), faR=lerp(.2, 2.85, up), sq=sq),
            _f(eyes='happy', mouth='open'), 'front', ['sparkle'] if u > .3 else [])


def nod(u):
    return _p(nod=6 * abs(math.sin(u * 7)) * clamp(1.2 - u)), _f(mouth='smile'), 'front', []


ACTS = dict(idle=idle, walk=walk, run=run, wave=wave, point=point, think=think, surprise=surprise, oops=oops, shrug=shrug,
            carry=carry, walk_carry=walk_carry, push=push, type=type_, thumbs=thumbs, sad=sad, cheer=cheer, nod=nod)
BLEND = .22


def _mix(a, b, k):
    return {key: lerp(a[key], b[key], k) for key in a}


def pose_at(t, acts):
    """Blend into the current act from where the previous one was."""
    cur = None
    for i, (t0, name) in enumerate(acts):
        if t >= t0: cur = i
    if cur is None: return idle(t) + (0.0,)
    t0, name = acts[cur]; u = t - t0
    pose, face, view, ex = ACTS[name](u)
    if u < BLEND and cur > 0:
        pt0, pname = acts[cur - 1]
        prev = ACTS[pname](t - pt0)
        k = eio(u / BLEND)
        pose = _mix(prev[0], pose, k)
        if k < .5: face, view = prev[1], prev[2]
    return pose, face, view, ex, u


# ---------------- skeleton ----------------
DIMS = {'A': dict(torso=70, head=30, ua=30, fa=28, th=27, sh=27, shoulder=15),
        'B': dict(torso=0, head=0, ua=26, fa=22, th=22, sh=22, shoulder=0),
        'C': dict(torso=68, head=31, ua=30, fa=28, th=27, sh=27, shoulder=14)}


def _limb(x, y, a1, a2, l1, l2, sx):
    j = (x + sx * math.sin(a1) * l1, y + math.cos(a1) * l1)
    e = (j[0] + sx * math.sin(a2) * l2, j[1] + math.cos(a2) * l2)
    return [(x, y), j, e]


def _rot(pt, c, a):
    x, y = pt[0] - c[0], pt[1] - c[1]; ca, sa = math.cos(a), math.sin(a)
    return (c[0] + x * ca - y * sa, c[1] + x * sa + y * ca)


def hero(p, t, x, y, acts, design='A', facing=1, vx=0.0, seed=0, col=INK, scale=1.0):
    pose, face, view, extras, u = pose_at(t, acts)
    D = STYLES[design]['dims'] if design in STYLES else DIMS[design]; bseed = seed + int(t * 6) * 1000; f = facing
    p.push(x, y, scale)
    sx = {'R': 1, 'L': -1} if view == 'front' else {'R': f, 'L': f}
    # ground the lowest foot
    reach = max(math.cos(pose['thL']) * D['th'] + math.cos(pose['shL']) * D['sh'], math.cos(pose['thR']) * D['th'] + math.cos(pose['shR']) * D['sh'])
    hip = (x, y - reach + pose['hip'])
    lean = pose['lean'] * (1 if view == 'front' else f)
    w = 6
    legs = {s: _limb(hip[0] + (0 if view == 'side' else sx[s] * 4), hip[1], pose['th' + s], pose['sh' + s], D['th'], D['sh'], sx[s]) for s in 'LR'}
    # blink every ~3 s
    eyes = face['eyes']
    if eyes in ('dot', 'up') and (t + seed * .37) % 3.1 < .12: eyes = 'closed'
    # shadow
    p.poly(ell(x, y + 2, 34, 7, 20), (0, 0, 0), a=.08)
    if 'stool' in extras:          # something to sit on
        sx0 = hip[0] - 22 * f; st = [(sx0 - 22, hip[1] + 4), (sx0 + 22, hip[1] + 4), (sx0 + 18, y), (sx0 - 18, y)]
        p.poly(st, (226, 214, 190), a=1, seed=bseed + 90); p.path(st, col, 5, 1, bseed + 91, closed=True)
    for s in 'LR': p.path(legs[s], col, w, 1, bseed + (3 if s == 'L' else 4))
    if design in STYLES:
        info = _hoodie(p, pose, face, eyes, view, f, hip, lean, sx, D, col, bseed, t, vx, w, STYLES[design])
    elif design == 'B':
        info = _bean(p, pose, face, eyes, view, f, hip, lean, sx, D, col, bseed, t, vx, w)
    else:
        info = _stickman(p, pose, face, eyes, view, f, hip, lean, sx, D, col, bseed, t, vx, w, design)
    _extras(p, extras, info, col, bseed, t, u)
    p.pop()
    return info


def _arms(p, sh, pose, sx, D, col, bseed, w, under=None):
    hands = {}
    for s in 'LR':
        pts = _limb(sh[0], sh[1], pose['ua' + s], pose['fa' + s], D['ua'], D['fa'], sx[s])
        if under: p.path(pts[:2], under, w + 7, 1, bseed + 40 + (s == 'R'), pen=False)
        p.path(pts, col, w, 1, bseed + (5 if s == 'L' else 6)); hands[s] = pts[2]
    return hands


def _stickman(p, pose, face, eyes, view, f, hip, lean, sx, D, col, bseed, t, vx, w, design):
    breathe = pose['sq']
    neck = (hip[0] + math.sin(lean) * D['torso'] * breathe, hip[1] - math.cos(lean) * D['torso'] * breathe)
    sh = (lerp(hip[0], neck[0], (D['torso'] - D['shoulder']) / D['torso']), lerp(hip[1], neck[1], (D['torso'] - D['shoulder']) / D['torso']))
    tilt = pose['head'] * (1 if view == 'front' else f) + lean * .6
    hc = (neck[0] + math.sin(tilt) * D['head'], neck[1] - math.cos(tilt) * D['head'] + pose['nod'])
    r = D['head']
    back = -f if view == 'side' else (-1 if vx >= 0 else 1)
    if design == 'C':
        # hood behind the head, hoodie torso
        p.poly(ell(neck[0], neck[1] - 4, 30, 16, 24, 0, 180), ORANGE, a=1)
        sw, hw = 22, 18
        dx, dy = math.cos(lean), math.sin(lean)
        body = [(neck[0] - sw * dx, neck[1] - sw * dy), (neck[0] + sw * dx, neck[1] + sw * dy),
                (hip[0] + hw * dx, hip[1] + hw * dy), (hip[0] - hw * dx, hip[1] - hw * dy)]
        p.poly(body, ORANGE, a=1, seed=bseed + 20)
        p.path(body, col, 5, 1, bseed + 21, closed=True)
        pm = (lerp(neck[0], hip[0], .72), lerp(neck[1], hip[1], .72))
        p.path([(pm[0] - 12 * dx, pm[1] - 12 * dy), (pm[0] + 12 * dx, pm[1] + 12 * dy)], col, 4, 1, bseed + 22, pen=False)
        for o in (-6, 6): p.path([(neck[0] + o * dx, neck[1] + o * dy), (neck[0] + o * dx - 2, neck[1] + 22)], WHITE, 4, 1, bseed + 23 + o, pen=False)
        hands = _arms(p, sh, pose, sx, D, col, bseed, w, under=ORANGE)
    else:
        p.path([hip, neck], col, w, 1, bseed + 2)
        hands = _arms(p, sh, pose, sx, D, col, bseed, w)
        # scarf: a band at the neck and a tail that trails behind and flutters
        p.path([(neck[0] - 14, neck[1] + 2), (neck[0] + 14, neck[1] + 4)], ORANGE, 13, 1, bseed + 30, pen=False)
        fl = math.sin(t * 9) * .22 + clamp(abs(vx) / 400) * .7
        a1 = back * (.55 + fl); a2 = back * (.85 + fl + math.sin(t * 9 + 1) * .2)
        k1 = (neck[0] + math.sin(a1) * 26, neck[1] + 4 + math.cos(a1) * 26)
        k2 = (k1[0] + math.sin(a2) * 22, k1[1] + math.cos(a2) * 22)
        p.path([(neck[0] + back * 6, neck[1] + 4), k1, k2], ORANGE, 11, 1, bseed + 31, pen=False)
    p.poly(ell(hc[0], hc[1], r, r, 30), WHITE, a=1)
    p.path(ell(hc[0], hc[1], r, r), col, w, 1, bseed + 1)
    if design == 'C':
        hair = [_rot((hc[0] + dx_, hc[1] - r + dy_), hc, tilt) for dx_, dy_ in ((-28, 14), (-22, -2), (-14, 8), (-6, -6), (2, 6), (10, -5), (18, 6), (26, 0), (29, 14))]
        p.path(hair, col, 5, 1, bseed + 35, pen=False)
    else:
        tuft = [_rot(q, hc, tilt) for q in ((hc[0] - 2, hc[1] - r + 1), (hc[0] + 2, hc[1] - r - 16), (hc[0] + 12, hc[1] - r - 20))]
        tuft2 = [_rot(q, hc, tilt) for q in ((hc[0] - 6, hc[1] - r + 1), (hc[0] - 10, hc[1] - r - 13), (hc[0] - 2, hc[1] - r - 22))]
        p.path(tuft, col, 5, 1, bseed + 36, pen=False); p.path(tuft2, col, 5, 1, bseed + 37, pen=False)
    _face(p, hc, r, tilt, face, eyes, view, f, col, bseed, glasses=design == 'C')
    return dict(hands=hands, head=hc, top=(hc[0], hc[1] - r - 20), r=r, view=view, facing=f)


def _bean(p, pose, face, eyes, view, f, hip, lean, sx, D, col, bseed, t, vx, w):
    sq = pose['sq']; H_, R_ = 138 * sq, 42 / math.sqrt(sq)
    base = (hip[0], hip[1] + 4)
    pts = []
    for i in range(40):
        a = 2 * PI * i / 40
        yy = -H_ / 2 + math.cos(a) * H_ / 2
        wid = R_ * (1 - .12 * (-math.cos(a) * .5 + .5))      # a little narrower at the top: a bean, not an egg
        pts.append(_rot((base[0] + math.sin(a) * wid, base[1] + yy), base, lean))
    p.poly(pts, WHITE, a=1, seed=bseed + 50)
    p.path(pts, col, w, 1, bseed + 51, closed=True)
    top = _rot((base[0], base[1] - H_), base, lean)
    hc = _rot((base[0], base[1] - H_ + 44 + pose['nod']), base, lean)
    tilt = lean + pose['head'] * .5 * (1 if view == 'front' else f)
    sh = _rot((base[0], base[1] - H_ * .42), base, lean)
    shs = {'L': _rot((base[0] - R_ * .9, base[1] - H_ * .42), base, lean), 'R': _rot((base[0] + R_ * .9, base[1] - H_ * .42), base, lean)}
    hands = {}
    for s in 'LR':
        o = shs[s] if view == 'front' else sh
        q = _limb(o[0], o[1], pose['ua' + s], pose['fa' + s], D['ua'], D['fa'], sx[s])
        p.path(q, col, w, 1, bseed + (5 if s == 'L' else 6)); hands[s] = q[2]
    # sprout: sways against the motion
    sway = -lean * 1.4 - clamp(vx / 400, -1, 1) * .5 + math.sin(t * 3.1) * .15
    s1 = (top[0] + math.sin(sway) * 18, top[1] - math.cos(sway) * 18)
    p.path([top, s1], col, 5, 1, bseed + 52, pen=False)
    for side in (-1, 1):
        a = sway + side * .9
        leaf = [s1, (s1[0] + math.sin(a) * 14 + side * 2, s1[1] - math.cos(a) * 14 - 4), (s1[0] + math.sin(a) * 20, s1[1] - math.cos(a) * 20)]
        p.poly(leaf + [(s1[0] + math.sin(a) * 12 - side * 3, s1[1] - math.cos(a) * 12 + 3)], (120, 175, 95), a=1)
        p.path(leaf, col, 4, 1, bseed + 53 + side, pen=False)
    for side in (-1, 1):
        ck = _rot((hc[0] + side * 26 + (f * 6 if view == 'side' else 0), hc[1] + 14), hc, tilt)
        p.poly(ell(ck[0], ck[1], 8, 5, 14), ORANGE, a=.55)
    _face(p, hc, 36, tilt, face, eyes, view, f, col, bseed, big=True)
    return dict(hands=hands, head=hc, top=s1, r=40, view=view, facing=f)


def _face(p, hc, r, tilt, face, eyes, view, f, col, bseed, big=False, glasses=False):
    off = f * 7 if view == 'side' else 0
    e = 13 if big else 11; ey = -6
    R = lambda dx, dy: _rot((hc[0] + off + dx, hc[1] + dy), hc, tilt)
    pw = 7 if big else 6
    for side in (-1, 1):
        cx, cy = R(side * e, ey)
        if glasses == 'square': p.path([(cx - 11, cy - 8), (cx + 11, cy - 8), (cx + 11, cy + 8), (cx - 11, cy + 8)], col, 4, 1, bseed + 60 + side, closed=True, pen=False)
        elif glasses == 'big': p.path(ell(cx, cy, 13, 12, 22), col, 4, 1, bseed + 60 + side, pen=False)
        elif glasses: p.path(ell(cx, cy, 10, 9, 20), col, 4, 1, bseed + 60 + side, pen=False)
        kind = eyes
        if kind == 'wink' and side == 1: kind = 'happy'
        elif kind == 'wink': kind = 'dot'
        if kind == 'dot': p.path([R(side * e, ey - 3), R(side * e, ey + 2)], col, pw, 1, bseed + 62 + side, pen=False)
        elif kind == 'up': p.path([R(side * e + 1, ey - 6), R(side * e + 1, ey - 2)], col, pw, 1, bseed + 62 + side, pen=False)
        elif kind == 'wide': p.path(ell(cx, cy, 5, 6, 12), col, 4, 1, bseed + 62 + side, pen=False)
        elif kind == 'closed': p.path([R(side * e - 5, ey), R(side * e + 5, ey)], col, 4, 1, bseed + 62 + side, pen=False)
        elif kind == 'happy': p.path([R(side * e - 6, ey + 2), R(side * e, ey - 4), R(side * e + 6, ey + 2)], col, 4, 1, bseed + 62 + side, pen=False)
        elif kind == 'squeeze': p.path([R(side * e - 5, ey - 4), R(side * e + 4 * side, ey), R(side * e - 5, ey + 4)] if side < 0 else
                                       [R(side * e + 5, ey - 4), R(side * e - 4, ey), R(side * e + 5, ey + 4)], col, 4, 1, bseed + 62 + side, pen=False)
    if glasses: p.path([R(-2, ey), R(2, ey)], col, 4, 1, bseed + 66, pen=False)
    br = face['brows']
    if br:
        for side in (-1, 1):
            if br == 'up': q = [R(side * e - 6, ey - 13), R(side * e + 6, ey - 15)]
            else: q = [R(side * e - 6 * side, ey - 15), R(side * e + 6 * side, ey - 11)]
            p.path(q, col, 4, 1, bseed + 67 + side, pen=False)
    m = face['mouth']; my = 12
    if m == 'line': p.path([R(-9, my), R(9, my)], col, 5, 1, bseed + 70, pen=False)
    elif m == 'smile': p.path([R(-11, my - 3), R(-4, my + 4), R(4, my + 4), R(11, my - 3)], col, 5, 1, bseed + 70, pen=False)
    elif m == 'open':
        q = [R(-11, my - 3), R(11, my - 3), R(6, my + 8), R(-6, my + 8)]; p.poly(q, (90, 50, 45), a=1); p.path(q, col, 4, 1, bseed + 70, closed=True, pen=False)
    elif m == 'o': c_ = R(0, my + 2); p.path(ell(c_[0], c_[1], 6, 7, 14), col, 4, 1, bseed + 70, pen=False)
    elif m == 'frown': p.path([R(-10, my + 5), R(-3, my), R(3, my), R(10, my + 5)], col, 5, 1, bseed + 70, pen=False)
    elif m == 'side': p.path([R(-4, my + 2), R(10, my - 2)], col, 5, 1, bseed + 70, pen=False)
    elif m == 'wavy': p.path([R(-11, my + 2), R(-5, my - 2), R(0, my + 2), R(5, my - 2), R(11, my + 2)], col, 4, 1, bseed + 70, pen=False)
    elif m == 'grit':
        q = [R(-10, my - 3), R(10, my - 3), R(10, my + 5), R(-10, my + 5)]; p.poly(q, WHITE, a=1); p.path(q, col, 4, 1, bseed + 70, closed=True, pen=False)
        p.path([R(-10, my + 1), R(10, my + 1)], col, 3, 1, bseed + 71, pen=False)


def _extras(p, extras, info, col, bseed, t, u):
    hx, hy = info['head']; r = info['r']
    for ex in extras:
        if ex == '?':
            k = spring(u - .3, .3); x0, y0 = hx + r + 22, hy - r - 20 - 6 * math.sin(t * 3)
            p.push(x0, y0, k); p.text('?', x0, y0, 56, ORANGE, 'marker', pen=False); p.pop()
        elif ex == '!':
            k = spring(u - .08, .25); x0, y0 = hx + r + 18, hy - r - 18
            p.push(x0, y0, k); p.text('!', x0, y0, 60, RED, 'marker', pen=False); p.pop()
        elif ex == 'sweat':
            dy = clamp((u - .25) / 1.2) * 18; x0, y0 = hx + r * .9, hy - r * .4 + dy
            p.poly([(x0, y0 - 12), (x0 + 6, y0), (x0, y0 + 5), (x0 - 6, y0)], (150, 200, 235), a=.9)
            p.path([(x0, y0 - 12), (x0 + 6, y0), (x0, y0 + 5), (x0 - 6, y0), (x0, y0 - 12)], col, 3, 1, bseed + 80, pen=False)
        elif ex == 'sparkle':
            for i, (dx, dy) in enumerate(((-r - 30, -r - 10), (r + 34, -r + 4), (r + 10, -r - 40))):
                k = spring(u - .2 - i * .08, .3) * (.8 + .2 * math.sin(t * 8 + i))
                if k <= 0: continue
                x0, y0 = hx + dx, hy + dy; s = 12 * k
                p.path([(x0 - s, y0), (x0 + s, y0)], YEL, 5, 1, bseed + 81 + i, pen=False)
                p.path([(x0, y0 - s), (x0, y0 + s)], YEL, 5, 1, bseed + 84 + i, pen=False)
        elif ex == 'cloud':
            k = spring(u - .3, .4); x0, y0 = hx, hy - r - 55
            p.push(x0, y0, k)
            q = ell(x0, y0, 44, 18, 30); p.poly(q, (205, 205, 210), a=.9); p.path(q, col, 4, 1, bseed + 88, closed=True, pen=False)
            for i in range(3): yy = y0 + 26 + (t * 60 + i * 13) % 26; p.path([(x0 - 20 + i * 20, yy), (x0 - 23 + i * 20, yy + 9)], (110, 150, 200), 4, 1, bseed + 89 + i, pen=False)
            p.pop()
        elif ex == 'speed':
            b = -info['facing']
            for i in range(3): yy = hy + 10 + i * 34; x0 = hx + b * (r + 30); p.path([(x0, yy), (x0 + b * (40 + 10 * i), yy)], GREY, 4, 1, bseed + 92 + i, pen=False)
        elif ex == 'strain':
            for i in range(2):
                x0 = hx - info['facing'] * (r + 14); y0 = hy - 12 + i * 22
                p.path([(x0, y0), (x0 - info['facing'] * 14, y0 - 6)], col, 4, 1, bseed + 95 + i, pen=False)
        elif ex == 'thumb':
            hx2, hy2 = info['hands']['R']
            p.path(ell(hx2, hy2, 9, 8, 14), col, 5, 1, bseed + 97, pen=False)
            p.path([(hx2 - 2, hy2 - 6), (hx2 - 3, hy2 - 22)], col, 6, 1, bseed + 98, pen=False)


# ---------------- C variants: the hoodie coder in several styles ----------------
HAIR_C = (62, 54, 50); GREY_H = (118, 118, 126); DARK_H = (72, 68, 66); TEAL_H = (70, 150, 150)
_STD = dict(torso=68, head=31, ua=30, fa=28, th=27, sh=27, shoulder=14)
_CHIBI = dict(torso=52, head=42, ua=25, fa=23, th=23, sh=23, shoulder=12)
STYLES = {
    'C1': dict(name='original', dims=_STD, hoodie=ORANGE, hair='spiky', glasses='round', hat=None, logo=None, strings=WHITE),
    'C2': dict(name='big head', dims=_CHIBI, hoodie=ORANGE, hair='side', glasses='big', hat=None, logo=None, strings=WHITE),
    'C3': dict(name='headphones', dims=_STD, hoodie=ORANGE, hair='side', glasses='square', hat='headphones', logo=None, strings=WHITE),
    'C4': dict(name='beanie', dims=_STD, hoodie=GREY_H, hair=None, glasses=None, hat='beanie', logo=None, strings=ORANGE, lining=ORANGE),
    'C5': dict(name='hood up', dims=_STD, hoodie=ORANGE, hair=None, glasses='round', hat='hood', logo=None, strings=WHITE),
    'C6': dict(name='backward cap', dims=_STD, hoodie=WHITE, hair='tufts', glasses=None, hat='cap', logo='</>', strings=ORANGE),
    'C7': dict(name='bun', dims=_STD, hoodie=ORANGE, hair='bun', glasses='round', hat=None, logo='</>', strings=WHITE),
    'C8': dict(name='curly, dark hoodie', dims=_STD, hoodie=DARK_H, hair='curly', glasses='square', hat=None, logo='</>', strings=ORANGE),
}


def _arc(c, r, a0, a1, n=24, rx=None, ry=None):
    rx = rx or r; ry = ry or r
    return [(c[0] + rx * math.cos(a0 + (a1 - a0) * i / n), c[1] + ry * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def _hoodie(p, pose, face, eyes, view, f, hip, lean, sx, D, col, bseed, t, vx, w, st):
    breathe = pose['sq']
    neck = (hip[0] + math.sin(lean) * D['torso'] * breathe, hip[1] - math.cos(lean) * D['torso'] * breathe)
    sh = (lerp(hip[0], neck[0], (D['torso'] - D['shoulder']) / D['torso']), lerp(hip[1], neck[1], (D['torso'] - D['shoulder']) / D['torso']))
    tilt = pose['head'] * (1 if view == 'front' else f) + lean * .6
    r = D['head']
    hc = (neck[0] + math.sin(tilt) * r, neck[1] - math.cos(tilt) * r + pose['nod'])
    hood_col = st.get('lining', st['hoodie'])
    R = lambda pts: [_rot(q, hc, tilt) for q in pts]
    # hood: up around the head, or down behind the neck
    if st['hat'] == 'hood':
        hood = R(_arc(hc, r + 13, math.pi * .62, math.pi * 2.38, 30))
        p.poly(hood, st['hoodie'], a=1, seed=bseed + 19); p.path(hood, col, 5, 1, bseed + 18, closed=True)
    else:
        p.poly(ell(neck[0], neck[1] - 4, 30, 16, 24, 0, 180), hood_col, a=1)
    sw, hw = (22, 18) if D is _STD else (24, 21)
    dx, dy = math.cos(lean), math.sin(lean)
    body = [(neck[0] - sw * dx, neck[1] - sw * dy), (neck[0] + sw * dx, neck[1] + sw * dy),
            (hip[0] + hw * dx, hip[1] + hw * dy), (hip[0] - hw * dx, hip[1] - hw * dy)]
    p.poly(body, st['hoodie'], a=1, seed=bseed + 20)
    p.path(body, col, 5, 1, bseed + 21, closed=True)
    pm = (lerp(neck[0], hip[0], .74), lerp(neck[1], hip[1], .74))
    p.path([(pm[0] - 12 * dx, pm[1] - 12 * dy), (pm[0] + 12 * dx, pm[1] + 12 * dy)], col, 4, 1, bseed + 22, pen=False)
    if st['logo'] and view == 'front':
        lc = ORANGE if st['hoodie'] in (WHITE, DARK_H, GREY_H) else WHITE
        mid = (lerp(neck[0], hip[0], .42), lerp(neck[1], hip[1], .42))
        p.text(st['logo'], mid[0], mid[1], 22, lc, 'marker', pen=False)
    elif st['hat'] != 'hood':
        for o in (-6, 6): p.path([(neck[0] + o * dx, neck[1] + o * dy), (neck[0] + o * dx - 2, neck[1] + 22)], st['strings'], 4, 1, bseed + 23 + o, pen=False)
    hands = _arms(p, sh, pose, sx, D, col, bseed, w, under=st['hoodie'] if st['hoodie'] != WHITE else None)
    # head
    hair = st['hair']
    if hair == 'bun':
        b = _rot((hc[0] - 4, hc[1] - r - 10), hc, tilt)
        p.poly(ell(b[0], b[1], 14, 12, 18), HAIR_C, a=1); p.path(ell(b[0], b[1], 14, 12), col, 4, 1, bseed + 33, pen=False)
    p.poly(ell(hc[0], hc[1], r, r, 30), WHITE, a=1)
    p.path(ell(hc[0], hc[1], r, r), col, w, 1, bseed + 1)
    if hair in ('side', 'bun'):
        cap = R(_arc(hc, r + 2, math.pi * 1.1, math.pi * 1.9, 20)) + R([(hc[0] + r * .8, hc[1] - r * .55), (hc[0] + r * .1, hc[1] - r * .74), (hc[0] - r * .5, hc[1] - r * .58), (hc[0] - r * .95, hc[1] - r * .52)])
        p.poly(cap, HAIR_C, a=1, seed=bseed + 34)
    elif hair == 'spiky':
        pts = [(-28, 14), (-22, -2), (-14, 8), (-6, -6), (2, 6), (10, -5), (18, 6), (26, 0), (29, 14)]
        p.path(R([(hc[0] + a * r / 31, hc[1] - r + b * r / 31) for a, b in pts]), col, 5, 1, bseed + 35, pen=False)
    elif hair == 'curly':
        for i in range(7):
            a = math.pi * (1.2 + .6 * i / 6); c_ = _rot((hc[0] + math.cos(a) * (r + 3), hc[1] + math.sin(a) * (r + 3)), hc, tilt)
            p.poly(ell(c_[0], c_[1], 8, 8, 14), HAIR_C, a=1)
            p.path(ell(c_[0], c_[1], 8, 8), col, 3, 1, bseed + 100 + i, pen=False)
    elif hair == 'tufts':
        for sd in (-1, 1): p.path(R([(hc[0] + sd * (r - 3), hc[1] - 6), (hc[0] + sd * (r + 5), hc[1] + 2), (hc[0] + sd * (r - 1), hc[1] + 6)]), col, 4, 1, bseed + 36 + sd, pen=False)
    hat = st['hat']
    if hat == 'headphones':
        band = R(_arc(hc, r + 7, math.pi * 1.05, math.pi * 1.95, 20))
        p.path(band, col, 8, 1, bseed + 110, pen=False)
        for sd in (-1, 1):
            if view == 'side' and sd == -f: continue
            q = _rot((hc[0] + sd * (r + 3) if view == 'front' else hc[0] - f * 4, hc[1] + 2), hc, tilt)
            p.poly(ell(q[0], q[1], 9, 15, 18), ORANGE, a=1); p.path(ell(q[0], q[1], 9, 15), col, 5, 1, bseed + 111 + sd, pen=False)
    elif hat == 'beanie':
        dome = R(_arc((hc[0], hc[1] - r * .5), r + 3, math.pi, math.pi * 2, 20, ry=r * .78))
        p.poly(dome, ORANGE, a=1, seed=bseed + 112); p.path(dome + dome[:1], col, 5, 1, bseed + 113, pen=False)
        fold = R([(hc[0] - r - 2, hc[1] - r * .42), (hc[0] + r + 2, hc[1] - r * .42), (hc[0] + r + 3, hc[1] - r * .78), (hc[0] - r - 3, hc[1] - r * .78)])
        p.poly(fold, (232, 120, 70), a=1); p.path(fold, col, 4, 1, bseed + 114, closed=True, pen=False)
        pom = _rot((hc[0], hc[1] - r * 1.28 - 9), hc, tilt + math.sin(t * 4) * .08)
        p.poly(ell(pom[0], pom[1], 10, 10, 14), WHITE, a=1); p.path(ell(pom[0], pom[1], 10, 10), col, 4, 1, bseed + 115, pen=False)
    elif hat == 'cap':
        dome = R(_arc((hc[0], hc[1] - r * .45), r + 2, math.pi * 1.0, math.pi * 2.0, 20, ry=r * .72))
        p.poly(dome, ORANGE, a=1, seed=bseed + 116); p.path(dome + dome[:1], col, 5, 1, bseed + 117, pen=False)
        bk = -f if view == 'side' else 1
        by = hc[1] - r * .45; brim = R([(hc[0] + bk * (r - 2), by), (hc[0] + bk * (r + 22), by + 4), (hc[0] + bk * (r + 20), by - 4), (hc[0] + bk * (r - 4), by - 8)])
        p.poly(brim, ORANGE, a=1); p.path(brim, col, 4, 1, bseed + 118, closed=True, pen=False)
    _face(p, hc, r, tilt, face, eyes, view, f, col, bseed, big=D is _CHIBI, glasses=st['glasses'])
    top_y = r + (24 if hat in ('beanie', 'hood') else 20)
    return dict(hands=hands, head=hc, top=(hc[0], hc[1] - top_y), r=r + (12 if hat == 'hood' else 0), view=view, facing=f)
