"""A cast in the scribbly notebook style: big heads, loopy or spiky scribble hair, big round glasses, ears, toothy
grins, pointed shirt collars with hatching, doubled sketchy lines. Same rig and acts as hero.py, plus talk / laugh /
panic / present.

    kid(p, t, x, y, acts, design='K1', facing=1, vx=0, seed=0, scale=1.0) -> info (hands, head, r, facing)
"""
import math, random
from doodle.kit import INK, ORANGE, WHITE, RED, ell, clamp, lerp, spring
from .hero import ACTS, _p, _f, pose_at, _limb, _rot, _extras

PI = math.pi
HAIR = (66, 58, 54); CLAUDE = (217, 119, 87); CLAUDE_D = (176, 84, 58); TEAL_K = (88, 168, 166); ROBO = (222, 224, 230); ORANGE_D = (205, 92, 40)


# ---------- extra acts ----------
def laugh(u):
    s = math.sin(u * 18)
    return _p(lean=-.12, head=-.15 + .04 * s, uaL=.55, faL=1.95, uaR=.55, faR=1.95, hip=-3 * abs(s)), _f(eyes='happy', mouth='open'), 'front', []


def panic(u):
    a = math.sin(u * 16)
    return (_p(uaL=2.3 + .5 * a, faL=2.8 + .6 * a, uaR=2.3 - .5 * a, faR=2.8 - .6 * a, hip=-6 * abs(math.sin(u * 12))),
            _f(eyes='wide', mouth='wavy', brows='worried'), 'front', ['sweat'])


def talk(u):
    g = math.sin(u * 3)
    return _p(uaR=.75 + .25 * g, faR=1.75 + .3 * g, uaL=.3, head=.05 * g), _f(mouth='talk'), 'front', []


def present(u):
    k = spring(u, .35)
    return (_p(uaR=lerp(.3, 1.25, k), faR=lerp(.2, 1.95, k), uaL=lerp(.3, .8, k), faL=lerp(.2, 1.5, k), head=.12 * k, lean=-.04 * k),
            _f(mouth='smile'), 'front', [])


# ---------- acts that touch the scene (the scene draws the prop at info['hands'] and times its reaction to IMPACT) ----------
from doodle.kit import eio as _eio


def pull(u):
    """Grab a lever up at his right and yank it down hard (impact at .5 s), then hold it there."""
    up = _eio(clamp(u / .2)); dn = _eio(clamp((u - .2) / .3)); rel = _eio(clamp((u - .7) / .3))
    crouch = dn * (1 - .6 * rel)
    return (_p(uaR=lerp(.3, 2.3, up) - 1.75 * dn, faR=lerp(.2, 2.7, up) - 2.0 * dn, uaL=.3 + .5 * dn, faL=.2 + .9 * dn,
               thL=.27 + .3 * crouch, shL=.27 - .3 * crouch, thR=.27 + .3 * crouch, shR=.27 - .3 * crouch,
               lean=.12 * dn, head=.1 * dn, hip=-4 * up * (1 - dn)),
            _f(eyes='squeeze', mouth='grit') if .15 < u < .75 else _f(mouth='smile'), 'front', ['strain'] if .2 < u < .7 else [])


def slap(u):
    """Wind up overhead and slap what is in his right hand onto something at his right (impact at .3 s); hold, then relax."""
    wind = _eio(clamp(u / .18)); hit = _eio(clamp((u - .18) / .12)); rel = _eio(clamp((u - .85) / .3))
    ua = lerp(lerp(.3, 2.55, wind), 1.62, hit); fa = lerp(lerp(.2, 3.0, wind), 1.5, hit)
    ua = lerp(ua, .35, rel); fa = lerp(fa, .25, rel)
    lean = -.08 * wind * (1 - hit) + .2 * hit * (1 - rel)
    return (_p(uaR=ua, faR=fa, uaL=.3 + .5 * hit * (1 - rel), faL=.2 + .5 * hit * (1 - rel), lean=lean, head=.12 * hit,
               thR=.27 + .25 * hit * (1 - rel), shR=.27 + .1 * hit * (1 - rel)),
            _f(eyes='squeeze', mouth='grit') if u < .4 else _f(mouth='smile'), 'front', [])


def give(u):
    """Side view: step in and push what he holds forward with both hands (it leaves his hands at .3 s)."""
    k = spring(u, .3)
    return (_p(uaL=1.35 * k + .3 * (1 - k), faL=1.5 * k + .3 * (1 - k), uaR=1.4 * k + .3 * (1 - k), faR=1.55 * k + .3 * (1 - k),
               lean=.14 * k, thR=.45 * k, shR=.15 * k, thL=-.25 * k, shL=-.35 * k),
            _f(mouth='smile'), 'side', [])


def knocked(u):
    """Something hits him from his right: he jolts back with his arms flung up, then plops down on the floor, dazed."""
    jolt = math.sin(PI * clamp(u / .3)) if u < .3 else 0.0
    fall = _eio(clamp((u - .12) / .3))
    arms = 1 - _eio(clamp((u - .3) / .3))
    wob = math.sin(u * 7) * clamp(1.6 - u) * .08
    return (_p(lean=-.32 * jolt + wob, head=-.2 * jolt + wob,
               uaL=lerp(.9, 2.2, arms), faL=lerp(.6, 2.6, arms), uaR=lerp(.9, 1.9, arms), faR=lerp(.6, 2.7, arms),
               thL=lerp(.27, 1.35, fall), shL=lerp(.27, 1.75, fall), thR=lerp(.27, 1.35, fall), shR=lerp(.27, 1.75, fall),
               hip=-18 * jolt),
            _f(eyes='wide', mouth='o', brows='up') if u < .5 else _f(eyes='closed' if u < 1.1 else 'dot', mouth='wavy', brows='worried'),
            'front', ['sweat'] if u > .5 else [])


ACTS.update(laugh=laugh, panic=panic, talk=talk, present=present, pull=pull, slap=slap, give=give, knocked=knocked)
IMPACT = {'pull': .5, 'slap': .3, 'give': .3, 'knocked': 0.0}     # seconds after the act starts when it touches the scene

KID = dict(torso=50, head=44, ua=25, fa=22, th=25, sh=23, shoulder=10)
KIDS = {
    'K1': dict(name='Lele', role='the developer', kind='kid', hair='loops', glasses=True, teeth='grid', shirt=ORANGE, hatch=ORANGE_D),
    'K2': dict(name='Zig', role='the teammate', kind='kid', hair='zigzag', glasses=True, teeth='buck', shirt=WHITE, hatch=(150, 145, 140)),
    'K3': dict(name='Pip', role='the reviewer', kind='kid', hair='pony', glasses=False, teeth='grid', shirt=TEAL_K, hatch=(50, 120, 120), freckles=True),
    'Z': dict(name='Zig', role='the developer', kind='kid', hair='scribble', glasses='big', teeth='buck2', shirt=CLAUDE, hatch=CLAUDE_D, nose=False, fine=True, ears='big'),
    'K4': dict(name='Bolt', role='the AI agent', kind='robot', hair=None, glasses=True, teeth='led', shirt=ROBO, hatch=(170, 172, 180)),
}


# RayChui v11 parity: v11 drew Zig's hair with hash('Z') & 0xffff == 22772 (Python salts str hashes per process,
# so the value was recovered by matching the hair strokes against the v11 frames).
HAIR_SEED = {'Z': 22772}


def sk(p, pts, c, w, seed, closed=False):
    """A sketchy doubled line: one firm stroke and one looser, thinner one."""
    p.path(pts, c, w, 1, seed, closed=closed, pen=False)
    if getattr(p, '_fine', False): p.path(pts, c, max(1.5, w * .3), 1, seed + 777, closed=closed, pen=False, amp=1.8)
    else: p.path(pts, c, max(2, w * .45), 1, seed + 777, closed=closed, pen=False, amp=2.8)


def _quad_hatch(p, q, c, n, seed, w=2):
    """Diagonal hatching inside a convex quad (TL, TR, BR, BL)."""
    L = lambda a, b, s: (lerp(a[0], b[0], s), lerp(a[1], b[1], s))
    for i in range(n):
        s0 = (i + .5) / n
        a = L(q[0], q[3], s0); b = L(q[1], q[2], min(1, s0 + .22))
        p.path([L(a, b, .06), L(a, b, .94)], c, w, 1, seed + i, pen=False, amp=1.8)


def kid(p, t, x, y, acts, design='K1', facing=1, vx=0.0, seed=0, col=INK, scale=1.0):
    st = KIDS[design]; D = KID
    if st.get('fine', False):           # pen-weight lines: thinner overall, and thinner still when drawn large
        orig = p.path; kw_ = .7 * min(1.0, (1.6 / scale) ** .6)
        p.path = lambda pts, c=INK, w=5, *a, **kw: orig(pts, c, w * kw_, *a, **kw); p._fine = True
        st['fine'] = False
        try: return kid(p, t, x, y, acts, design, facing, vx, seed, col, scale)
        finally: del p.path; st['fine'] = True; p._fine = False
    pose, face, view, extras, u = pose_at(t, acts)
    bseed = seed; f = facing             # RayChui v11 parity: line wobble frozen (was seed + int(t * 6) * 1000)
    p.push(x, y, scale)
    sx = {'R': 1, 'L': -1} if view == 'front' else {'R': f, 'L': f}
    reach = max(math.cos(pose['thL']) * D['th'] + math.cos(pose['shL']) * D['sh'], math.cos(pose['thR']) * D['th'] + math.cos(pose['shR']) * D['sh'])
    hip = (x, y - reach - 6 + pose['hip'])
    lean = pose['lean'] * (1 if view == 'front' else f)
    eyes = face['eyes']
    if eyes in ('dot', 'up') and (t + seed * .37) % 3.1 < .12: eyes = 'closed'
    p.poly(ell(x, y + 2, 40, 8, 20), (0, 0, 0), a=.08)
    if 'stool' in extras:
        sx0 = hip[0] - 22 * f; q = [(sx0 - 24, hip[1] + 4), (sx0 + 24, hip[1] + 4), (sx0 + 20, y), (sx0 - 20, y)]
        p.poly(q, (226, 214, 190), a=1, seed=bseed + 90); sk(p, q, col, 5, bseed + 91, closed=True)
    # legs and shoes
    for s in 'LR':
        lg = _limb(hip[0] + (0 if view == 'side' else sx[s] * 7), hip[1], pose['th' + s], pose['sh' + s], D['th'], D['sh'], sx[s])
        sk(p, lg, col, 6, bseed + (3 if s == 'L' else 4))
        fx, fy = lg[2]; d = (f if view == 'side' else sx[s] * .5) * 7
        p.poly(ell(fx + d, fy - 3, 13, 7, 16), col, a=1)
    # body
    breathe = pose['sq']
    neck = (hip[0] + math.sin(lean) * D['torso'] * breathe, hip[1] - math.cos(lean) * D['torso'] * breathe)
    dx, dy = math.cos(lean), math.sin(lean)
    robot = st['kind'] == 'robot'
    sw, hw = (31, 29) if robot else (25, 22)
    body = [(neck[0] - sw * dx, neck[1] - sw * dy), (neck[0] + sw * dx, neck[1] + sw * dy), (hip[0] + hw * dx, hip[1] + hw * dy), (hip[0] - hw * dx, hip[1] - hw * dy)]
    p.poly(body, st['shirt'], a=1, seed=bseed + 20)
    _quad_hatch(p, body, st['hatch'], 9, bseed + 120)
    sk(p, body, col, 5, bseed + 21, closed=True)
    if robot:
        mid = (lerp(neck[0], hip[0], .45), lerp(neck[1], hip[1], .45))
        scr = [(mid[0] - 16, mid[1] - 11), (mid[0] + 16, mid[1] - 11), (mid[0] + 16, mid[1] + 11), (mid[0] - 16, mid[1] + 11)]
        p.poly(scr, (60, 62, 70), a=1); sk(p, scr, col, 3, bseed + 22, closed=True)
        if view == 'front': p.text('</>', mid[0], mid[1], 16, ORANGE, 'marker', pen=False)
    else:
        # pointed collar and buttons
        for sd in (-1, 1):
            if view == 'side' and sd == f: continue
            cq = [(neck[0] + sd * 2, neck[1] + 1), (neck[0] + sd * 20, neck[1] - 1), (neck[0] + sd * 14, neck[1] + 16)]
            p.poly(cq, WHITE, a=1); sk(p, cq, col, 4, bseed + 24 + sd, closed=True)
        if view == 'front':
            for k_ in (.42, .68):
                b = (lerp(neck[0], hip[0], k_), lerp(neck[1], hip[1], k_))
                p.poly(ell(b[0], b[1], 4, 4, 10), WHITE, a=1); p.path(ell(b[0], b[1], 4, 4), col, 3, 1, bseed + 26, pen=False)
    sh = (lerp(hip[0], neck[0], .8), lerp(hip[1], neck[1], .8))
    hands = {}
    for s in 'LR':
        o = sh if view == 'side' else (sh[0] + sx[s] * (sw - 6) * dx, sh[1] + sx[s] * (sw - 6) * dy)
        a = _limb(o[0], o[1], pose['ua' + s], pose['fa' + s], D['ua'], D['fa'], sx[s])
        p.path(a[:2], st['shirt'] if st['shirt'] != WHITE else (238, 236, 230), 15, 1, bseed + 40 + (s == 'R'), pen=False)
        sk(p, a, col, 6, bseed + (5 if s == 'L' else 6))
        hx, hy = a[2]; p.poly(ell(hx, hy, 7, 7, 12), WHITE, a=1); p.path(ell(hx, hy, 7, 7), col, 4, 1, bseed + 7 + (s == 'R'), pen=False)
        hands[s] = a[2]
    # head
    r = D['head']
    tilt = pose['head'] * (1 if view == 'front' else f) + lean * .6
    hc = (neck[0] + math.sin(tilt) * (r - 4), neck[1] - math.cos(tilt) * (r - 4) + pose['nod'])
    R = lambda q: [_rot(z, hc, tilt) for z in q]
    if robot: _robot_head(p, hc, r, tilt, R, view, f, col, bseed, t, vx, lean)
    else: _kid_head(p, hc, r, tilt, R, view, f, col, bseed, t, vx, lean, st, design)
    _kface(p, hc, r, tilt, face, eyes, view, f, col, bseed, st, t)
    info = dict(hands=hands, head=hc, r=r + 8, facing=f, view=view)
    _extras(p, extras, info, col, bseed, t, u)
    p.pop()
    return info


def _kid_head(p, hc, r, tilt, R, view, f, col, bseed, t, vx, lean, st, design):
    hair = st['hair']
    if hair == 'pony':      # ponytail behind, swinging against the motion
        sw = .5 + .22 * math.sin(t * 5) - clamp(vx / 400, -1, 1) * .3 - lean
        base = _rot((hc[0] + r * .62, hc[1] - r * .62), hc, tilt)
        tip = (base[0] + math.sin(PI * .74 + sw * .6) * 50, base[1] - math.cos(PI * .74 + sw * .6) * 50)
        nx, ny = -(tip[1] - base[1]) / 50, (tip[0] - base[0]) / 50
        q = [(base[0] + nx * 12, base[1] + ny * 12), ((base[0] + tip[0]) / 2 + nx * 16, (base[1] + tip[1]) / 2 + ny * 16), tip,
             ((base[0] + tip[0]) / 2 - nx * 13, (base[1] + tip[1]) / 2 - ny * 13), (base[0] - nx * 10, base[1] - ny * 10)]
        p.poly(q, HAIR, a=1); sk(p, q, col, 4, bseed + 130, closed=True)
        p.poly(ell(base[0], base[1], 7, 7, 10), ORANGE, a=1)
    # ears (behind the head outline)
    if view == 'front':
        for sd in (-1, 1):
            big = st.get('ears') == 'big'
            e = _rot((hc[0] + sd * (r * .96 + (4 if big else 3)), hc[1] + (12 if big else 8)), hc, tilt)
            ex_, ey_ = (11, 14) if big else (10, 14)
            p.poly(ell(e[0], e[1], ex_, ey_, 16), WHITE, a=1); sk(p, ell(e[0], e[1], ex_, ey_), col, 5, bseed + 140 + sd)
    head = R(ell(hc[0], hc[1], r * .96, r * 1.04, 36))
    p.poly(head, WHITE, a=1, seed=bseed + 141); sk(p, head, col, 6, bseed + 142, closed=True)
    if view == 'side':
        e = _rot((hc[0] - f * r * .2, hc[1] + 8), hc, tilt); sk(p, ell(e[0], e[1], 8, 11), col, 4, bseed + 143)
    rng = random.Random(HAIR_SEED.get(design, hash(design) & 0xffff))   # RayChui v11 parity: str hash is per-process
    if hair == 'loops':
        cap = R([(hc[0] + (r + 8) * math.cos(a), hc[1] + (r + 8) * math.sin(a)) for a in [PI * (.92 + 1.16 * i / 24) for i in range(25)]]
                + [(hc[0] + r * .92, hc[1] - r * .1), (hc[0] + r * .5, hc[1] - r * .45), (hc[0] - r * .5, hc[1] - r * .45), (hc[0] - r * .92, hc[1] - r * .1)])
        p.poly(cap, WHITE, a=1)
        for row, (rad, a0, a1, n, lr) in enumerate(((r + 4, .9, 2.1, 15, 10), (r - 9, 1.12, 1.88, 9, 9))):
            pts = []
            for i in range(n * 14 + 1):
                s = i / (n * 14); a = PI * (a0 + (a1 - a0) * s); ph = 2 * PI * n * s + row
                pts.append((hc[0] + rad * math.cos(a) + lr * math.cos(ph), hc[1] + rad * math.sin(a) + lr * math.sin(ph) * .9))
            sk(p, R(pts), col, 4, bseed + 150 + row)
    elif hair == 'zigzag':
        cap = R([(hc[0] + (r + 4) * math.cos(a), hc[1] + (r + 4) * math.sin(a)) for a in [PI * (.95 + 1.1 * i / 20) for i in range(21)]]
                + [(hc[0] + r * .6, hc[1] - r * .4), (hc[0] - r * .6, hc[1] - r * .4)])
        p.poly(cap, WHITE, a=1)
        for k in range(1):
            pts = []
            for i in range(30):
                a = PI * (.88 + 1.24 * i / 29) + rng.uniform(-.05, .05)
                rad = r + (15 + rng.uniform(-5, 7) if i % 2 else -6 + rng.uniform(-4, 4))
                pts.append((hc[0] + rad * math.cos(a), hc[1] + rad * math.sin(a)))
            sk(p, R(pts), col, 4, bseed + 160 + k)
        sc = []
        for i in range(18):
            a = PI * rng.uniform(1.12, 1.88); rad = rng.uniform(r * .6, r * .95)
            sc.append((hc[0] + rad * math.cos(a), hc[1] + rad * math.sin(a)))
        p.path(R(sc), col, 3, 1, bseed + 165, pen=False, amp=2)
    elif hair == 'scribble':
        # The strokes are generated first and replayed after the white cap, so the cap can follow the ragged
        # zigzag edge: the white then never shows past the black hair line (a smooth arc used to stick out).
        _draw = p.path; _rec = []
        p.path = lambda *a, **kw: _rec.append((a, kw))
        # Messy but clean: thin single strokes that do not boil frame to frame. Loops of uneven size and tilt
        # wander across the top (one continuous scribble), a ragged zigzag edge, and two long stray strokes.
        hs = bseed % 1000
        def scribble(a_from, a_to, n, rad0, spread, lr0, lr1, w_, sd):
            pts = []
            for k in range(n):
                a = PI * (a_from + (a_to - a_from) * (k + rng.uniform(-.3, .3)) / max(1, n - 1))
                rad = rad0 + rng.uniform(-spread, spread * .6)
                cx_, cy_ = hc[0] + rad * math.cos(a), hc[1] + rad * math.sin(a)
                rx_ = rng.uniform(lr0, lr1); ry_ = rx_ * rng.uniform(.55, 1.0); rot = rng.uniform(0, PI)
                ph0 = rng.uniform(0, 2 * PI); turns = rng.uniform(1.0, 1.5)
                for j in range(int(16 * turns)):
                    ph = ph0 + 2 * PI * j / 16
                    ex, ey = rx_ * math.cos(ph), ry_ * math.sin(ph)
                    pts.append((cx_ + ex * math.cos(rot) - ey * math.sin(rot), cy_ + ex * math.sin(rot) + ey * math.cos(rot)))
            p.path(R(pts), col, w_, 1, hs + sd, pen=False, amp=.7)
        scribble(1.02, 1.98, 13, r + 1, 7, 6, 13, 2.8, 160)
        scribble(1.2, 1.8, 6, r - 9, 4, 5, 10, 2.3, 161)
        # ragged zigzag: uneven spikes, denser on the left, like a quick pen scratch
        zz = []; a = PI * .97
        while a < PI * 2.03:
            out = rng.uniform(9, 22) if len(zz) % 2 else rng.uniform(-2, 4)
            zz.append((hc[0] + (r + out) * math.cos(a), hc[1] + (r + out) * math.sin(a)))
            a += PI * rng.uniform(.03, .06)
        p.path(R(zz), col, 2.6, 1, hs + 168, pen=False, amp=.6)
        # two long stray strokes crossing the top, one poking well out
        for i, (aa, bb, ra, rb) in enumerate(((1.15, 1.62, r + 12, r - 4), (1.55, 1.83, r - 2, r + 30))):
            p.path(R([(hc[0] + ra * math.cos(PI * aa), hc[1] + ra * math.sin(PI * aa)), (hc[0] + rb * math.cos(PI * bb), hc[1] + rb * math.sin(PI * bb))]),
                   col, 2.0, 1, hs + 175 + i, pen=False, amp=.5)
        p.path = _draw
        inner = [(hc[0] + r * .95, hc[1] - r * .12), (hc[0] + r * .55, hc[1] - r * .42), (hc[0] - r * .55, hc[1] - r * .42), (hc[0] - r * .95, hc[1] - r * .12)]
        p.poly(R(zz) + R(inner), WHITE, a=1)
        for a_, kw_ in _rec: p.path(*a_, **kw_)
    elif hair == 'pony':
        cap = R([(hc[0] + (r + 4) * math.cos(a), hc[1] + (r + 4) * math.sin(a) * 1.04) for a in [PI * (.98 + 1.04 * i / 22) for i in range(23)]]
                + [(hc[0] + r * .85, hc[1] - r * .25), (hc[0] + r * .2, hc[1] - r * .55), (hc[0] - r * .3, hc[1] - r * .38), (hc[0] - r * .9, hc[1] - r * .2)])
        p.poly(cap, HAIR, a=1, seed=bseed + 170); sk(p, cap, col, 4, bseed + 171, closed=True)
        for i in range(5):
            a = PI * (1.2 + .12 * i)
            p.path(R([(hc[0] + r * .7 * math.cos(a), hc[1] + r * .8 * math.sin(a)), (hc[0] + r * .95 * math.cos(a + .1), hc[1] + r * .98 * math.sin(a + .1))]),
                   (130, 122, 116), 3, 1, bseed + 172 + i, pen=False)


def _robot_head(p, hc, r, tilt, R, view, f, col, bseed, t, vx, lean):
    w, h = r * .98, r * .9
    sw = math.sin(t * 6) * .15 - clamp(vx / 400, -1, 1) * .35 - lean * 1.2
    top = _rot((hc[0], hc[1] - h), hc, tilt); tip = (top[0] + math.sin(sw) * 30, top[1] - math.cos(sw) * 30)
    sk(p, [top, tip], col, 4, bseed + 180)
    p.poly(ell(tip[0], tip[1], 8, 8, 12), ORANGE, a=1); p.path(ell(tip[0], tip[1], 8, 8), col, 3, 1, bseed + 181, pen=False)
    for sd in (-1, 1):
        e = _rot((hc[0] + sd * (w + 6), hc[1] + 4), hc, tilt)
        p.poly(ell(e[0], e[1], 8, 12, 12), (190, 192, 200), a=1); sk(p, ell(e[0], e[1], 8, 12), col, 4, bseed + 182 + sd)
    box = R([(hc[0] - w + 14, hc[1] - h), (hc[0] + w - 14, hc[1] - h), (hc[0] + w, hc[1] - h + 14), (hc[0] + w, hc[1] + h - 14),
             (hc[0] + w - 14, hc[1] + h), (hc[0] - w + 14, hc[1] + h), (hc[0] - w, hc[1] + h - 14), (hc[0] - w, hc[1] - h + 14)])
    p.poly(box, ROBO, a=1, seed=bseed + 184); sk(p, box, col, 6, bseed + 185, closed=True)
    for i in range(3):
        p.path(R([(hc[0] - w + 8 + i * 9, hc[1] - h + 6), (hc[0] - w + 4 + i * 9, hc[1] - h + 20)]), (170, 172, 180), 3, 1, bseed + 186 + i, pen=False)


def _kface(p, hc, r, tilt, face, eyes, view, f, col, bseed, st, t):
    off = f * 9 if view == 'side' else 0
    P_ = lambda dx, dy: _rot((hc[0] + off + dx, hc[1] + dy), hc, tilt)
    E = 17; ey = -4; robot = st['kind'] == 'robot'
    for sd in (-1, 1):
        cx, cy = P_(sd * E, ey)
        if st['glasses'] == 'big':
            rr_ = 15 if sd < 0 else 16.5
            p.poly(ell(cx, cy, rr_, rr_ * .96, 22), WHITE, a=1)
            sk(p, ell(cx, cy, rr_, rr_ * .96), col, 5, bseed + 200 + sd)
            if view == 'front': sk(p, [P_(sd * (E + rr_), ey - 2), P_(sd * (r * .96 + 2), ey + 2)], col, 4, bseed + 202 + sd)
        elif st['glasses']:
            rr_ = 13 if not robot else 12
            p.poly(ell(cx, cy, rr_, rr_, 20), WHITE, a=1)
            sk(p, ell(cx, cy, rr_, rr_), col, 5 if not robot else 6, bseed + 200 + sd)
        else:
            p.poly(ell(cx, cy, 8, 10, 16), WHITE, a=1); p.path(ell(cx, cy, 8, 10), col, 4, 1, bseed + 200 + sd, pen=False)
        kind = eyes
        if kind == 'wink': kind = 'happy' if sd == 1 else 'dot'
        if kind in ('dot', 'up', 'wide'):
            py = cy - (5 if kind == 'up' else 0); pr = 3 if kind == 'wide' else 4.5
            p.poly(ell(cx + (2 if view == 'side' else 0) * f, py, pr, pr, 10), col, a=1)
        elif kind == 'closed': p.path([(cx - 7, cy), (cx + 7, cy)], col, 4, 1, bseed + 204 + sd, pen=False)
        elif kind == 'happy': p.path([(cx - 7, cy + 3), (cx, cy - 4), (cx + 7, cy + 3)], col, 4, 1, bseed + 204 + sd, pen=False)
        elif kind == 'squeeze':
            p.path([(cx - sd * 7, cy - 5), (cx + sd * 5, cy), (cx - sd * 7, cy + 5)], col, 4, 1, bseed + 204 + sd, pen=False)
    if st['glasses'] and not robot: sk(p, [P_(-E + (15 if st['glasses'] == 'big' else 13), ey - 1), P_(E - (16 if st['glasses'] == 'big' else 13), ey - 1)], col, 4, bseed + 206)
    br = face['brows']
    if br:
        for sd in (-1, 1):
            q = [P_(sd * E - 8, ey - 20), P_(sd * E + 8, ey - 22)] if br == 'up' else [P_(sd * E - 8 * sd, ey - 22), P_(sd * E + 8 * sd, ey - 16)]
            p.path(q, col, 5, 1, bseed + 207 + sd, pen=False)
    if not robot and st.get('nose', True):
        n = P_(0, 13); p.path(ell(n[0], n[1] - 3, 6, 5, 10, 10, 160), col, 4, 1, bseed + 210, pen=False)
    if st.get('freckles'):
        for sd in (-1, 1):
            for j in range(3):
                q = P_(sd * (22 + j * 4), 12 + (j % 2) * 4); p.poly(ell(q[0], q[1], 1.6, 1.6, 6), col, a=1)
    m = face['mouth']
    if m == 'talk': m = 'open' if math.sin(t * 15) > 0 else 'smile'
    my = 24
    if m in ('smile', 'open'):
        ry = 13 if m == 'smile' else 20
        if robot:
            q = [P_(-20, my - 4), P_(20, my - 4), P_(16, my + ry - 6), P_(-16, my + ry - 6)]
            p.poly(q, (60, 62, 70), a=1); sk(p, q, col, 4, bseed + 220, closed=True)
            for i in range(-2, 3):
                a_, b_ = P_(i * 7, my - 1), P_(i * 6, my + ry - 9); p.path([a_, b_], ORANGE, 3, 1, bseed + 221 + i, pen=False)
            return
        c0 = P_(0, my - 4)
        q = [P_(23 * math.cos(PI * i / 16), my - 4 + ry * math.sin(PI * i / 16)) for i in range(17)]
        if st['teeth'] == 'buck2':
            rx_ = 28; ry2 = ry + 9
            q = [P_(rx_ * math.cos(PI * i / 18) + 2, my - 8 + ry2 * math.sin(PI * i / 18) - (4 if i > 9 else 0)) for i in range(19)]
            p.poly(q, WHITE, a=1)
            for i in range(14):                # hatching in the dark corners of the mouth
                x0 = -25 + i * 3.6
                if -13 < x0 < 12: continue
                p.path([P_(x0, my - 6), P_(x0 + 4, my + ry2 * .8 - 10 - abs(x0) * .25)], col, 2, 1, bseed + 226 + i, pen=False)
            for tx in (-13, 0):
                tq = [P_(tx, my - 8), P_(tx + 13, my - 8), P_(tx + 13, my + 12), P_(tx, my + 12)]
                p.poly(tq, WHITE, a=1); sk(p, tq, col, 4, bseed + 230 + tx, closed=True)
            sk(p, q + q[:1], col, 5, bseed + 237)
            return
        if st['teeth'] == 'buck':
            p.poly(q, (70, 58, 56), a=1)
            for tx in (-9, 0):
                tq = [P_(tx, my - 4), P_(tx + 9, my - 4), P_(tx + 9, my + 8), P_(tx, my + 8)]
                p.poly(tq, WHITE, a=1); sk(p, tq, col, 3, bseed + 230 + tx, closed=True)
        else:
            p.poly(q, WHITE, a=1)
            for tx in (-12, 0, 12):
                h_ = ry * math.sqrt(max(0, 1 - (tx / 23) ** 2))
                p.path([P_(tx, my - 4), P_(tx, my - 4 + h_)], col, 3, 1, bseed + 232 + tx, pen=False)
            p.path([P_(-21, my + ry * .38), P_(21, my + ry * .38)], col, 3, 1, bseed + 236, pen=False)
            if m == 'open': p.poly([P_(-12, my + ry * .62), P_(12, my + ry * .62), P_(6, my + ry - 5), P_(-6, my + ry - 5)], (200, 90, 85), a=1)
        sk(p, q + q[:1], col, 4, bseed + 237)
    elif m == 'line':
        p.path([P_(-12, my - 2), P_(-4, my + 3), P_(4, my + 3), P_(12, my - 2)], col, 5, 1, bseed + 240, pen=False)
    elif m == 'o':
        c_ = P_(0, my + 3); p.poly(ell(c_[0], c_[1], 8, 10, 14), (90, 50, 45), a=1); p.path(ell(c_[0], c_[1], 8, 10), col, 4, 1, bseed + 241, pen=False)
    elif m == 'frown': p.path([P_(-14, my + 6), P_(-5, my), P_(5, my), P_(14, my + 6)], col, 5, 1, bseed + 242, pen=False)
    elif m == 'side': p.path([P_(-6, my + 3), P_(14, my - 3)], col, 5, 1, bseed + 243, pen=False)
    elif m == 'wavy': p.path([P_(-15, my + 3), P_(-8, my - 3), P_(0, my + 3), P_(8, my - 3), P_(15, my + 3)], col, 4, 1, bseed + 244, pen=False)
    elif m == 'grit':
        q = [P_(-16, my - 4), P_(16, my - 4), P_(16, my + 8), P_(-16, my + 8)]; p.poly(q, WHITE, a=1); sk(p, q, col, 4, bseed + 245, closed=True)
        for tx in (-8, 0, 8): p.path([P_(tx, my - 4), P_(tx, my + 8)], col, 3, 1, bseed + 246 + tx, pen=False)
        p.path([P_(-16, my + 2), P_(16, my + 2)], col, 3, 1, bseed + 250, pen=False)
