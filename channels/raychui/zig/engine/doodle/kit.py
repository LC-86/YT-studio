# Scene kit: doodle primitives + shot clock. Scenes do `from doodle.kit import *`.
import os, re, math
from .engine import *   # noqa: F401,F403
from .shapes import *   # noqa: F401,F403
from PIL import Image

ASSET_DIR = None        # set by doodle.board: the film's assets/ folder for official stills
REST = False            # set by doodle.board while it measures layout: motion helpers report where things come to rest
def norm(w): return re.sub(r"[^a-z0-9\-'@]", "", w.lower())

class Ctx:
    """Shot-local clock. c.t = seconds since the shot's first word onset (negative during the lead-in)."""
    def __init__(s, shot, t):
        s.id = shot['id']; s.t0 = shot['start']; s.t = t - shot['start']
        s.end = shot['end'] - shot['start']
        s.W = [(norm(w['w']), w['s'] - shot['start'], w['e'] - shot['start']) for w in shot['words']]
    def T(s, word, n=1, end=False):
        q = norm(word); c = 0
        for w, a, b in s.W:
            if w == q:
                c += 1
                if c == n: return b if end else a
        raise KeyError(f'{s.id}: {word!r}#{n}')
    def k(s, t0, dur=0.5): return prog(s.t, t0, dur)
    def sp(s, p, t0, ax, ay, dur=0.38):
        v = spring(s.t - t0, dur)
        if v <= 0.001: return False
        p.push(ax, ay, v); return True
    def on(s, t0): return s.t >= t0
    # ---- motion (v0.16): things arrive already drawn and the move itself carries the meaning ----
    def pop(s, p, t0, x, y, dur=.34, rot=0.0, dx=0.0, dy=0.0):
        """Pop in around (x, y) with a small overshoot. rot/dx/dy are where it starts from; they settle to zero.
        Returns False and pushes nothing before t0. When True: draw the thing, then p.pop()."""
        u = s.t - t0
        v = (1.0 if u > 0 else 0.0) if REST else spring(u, dur)
        if v <= .001: return False
        r = 0.0 if REST else 1 - eout(u / dur)
        p.push(x, y, v, dx * r, dy * r, rot * r); return True
    def hop(s, t0, h=26, dur=.34):
        """dy for a little jump starting at t0 (0 outside the jump)."""
        u = (s.t - t0) / dur
        return -h * math.sin(math.pi * u) if 0 < u < 1 and not REST else 0.0
    def shake(s, t0, amp=.014, dur=.4):
        """rot for a short shake starting at t0, e.g. when something lands on a card."""
        u = s.t - t0
        return amp * math.sin(u * 46) * (1 - u / dur) if 0 < u < dur and not REST else 0.0
    def wiggle(s, t0, amp=.07, dur=1.0, phase=0.0):
        """rot for a longer nervous wiggle starting at t0, e.g. sticky notes that keep bothering you."""
        u = s.t - t0
        return amp * math.sin(u * 34 + phase) * (1 - u / dur) if 0 < u < dur and not REST else 0.0
    def slide(s, t0, dist, dur=.4):
        """Offset still to travel for something sliding in from `dist` away, starting at t0."""
        return 0.0 if REST else dist * (1 - eout((s.t - t0) / dur))
    def count(s, t0, value, dur=.55):
        """A number rolling up to `value` from t0."""
        return value if REST else value * eout((s.t - t0) / dur)
    def boil(s, seed):
        """A seed that changes 6 times a second: pass it to stick()/head() so a character's line breathes."""
        return seed if REST else seed + int(s.t * 6) * 1000

# ---------- extra primitives (all positions in 1920x1080 board units) ----------
WHITE = (255, 255, 255); BROWN = (140, 90, 50); BLUE = (60, 110, 200); LIGHT = (232, 226, 212)
def card(p, x, y, w, h, k, title=None, fill=WHITE, seed=500, tc=ORANGE, ts=40, border=INK, r=14):
    if k <= 0: return
    p.poly(rr(x, y, w, h, r), fill, a=clamp(k * 1.5))
    p.path(rr(x, y, w, h, r), border, 5, k, seed)
    if title: p.text(title, x + w / 2, y + ts * .95, ts, tc, 'marker', k=clamp(k * 2 - .6))
def lines(p, x, y, w, n, k, gap=34, c=GREY, seed=520, wid=6):
    for i in range(n):
        p.path([(x, y + i * gap), (x + w * (.95 - .2 * (i % 3 == 2)), y + i * gap)], c, wid, sub(k, i, n), seed + i, pen=False)
def stamp(p, c, t0, text, x, y, size=80, col=RED, w=None, h=None, rot=-.08, fill=WHITE):
    v = spring(c.t - t0, .28)
    if v <= 0.001: return
    sc = 1.35 - .35 * v
    w = w or len(text) * size * .62 + 70; h = h or size * 1.6
    p.push(x, y, sc, 0, 0, rot)
    p.poly(rr(x - w / 2, y - h / 2, w, h, 22), fill, a=.9)
    p.path(rr(x - w / 2, y - h / 2, w, h, 22), col, 9, 1, 777, pen=False)
    p.text(text, x, y, size, col, 'marker', pen=False)
    p.pop()
def dim(p, k, x=-60, y=-60, w=2040, h=1200, a=.6):
    if k > 0: p.poly([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], PAPER, a=a * k)
def label(p, txt, x, y, k, size=40, c=INK, kind='hand', anchor='mm'):
    p.text(txt, x, y, size, c, kind, k=k, anchor=anchor)
def checklist(p, c, x, y, items, times, gap=78, size=40, w=None):
    """items drawn as boxes+text; times[i] = when item i writes (box draws slightly before), tick lands after."""
    for i, (txt, tt) in enumerate(zip(items, times)):
        yy = y + i * gap
        p.path(rr(x, yy - 24, 48, 48, 8), INK, 5, c.k(tt - .25, .3), 600 + i)
        p.text(txt, x + 75, yy, size, INK, 'hand', k=c.k(tt - .1, .5), anchor='lm')
        check(p, x + 24, yy, 44, c.k(tt + .45, .25))
def clock(p, x, y, r, k, seed=640, hand_a=-1.2):
    p.path(ell(x, y, r, r), INK, 6, k, seed)
    if k > .6:
        p.path([(x, y), (x, y - r * .6)], INK, 6, 1, seed + 1, pen=False)
        p.path([(x, y), (x + r * .5 * math.cos(hand_a), y + r * .5 * math.sin(hand_a))], RED, 6, 1, seed + 2, pen=False)
def mag(p, x, y, r, k, seed=650):
    p.path(ell(x, y, r, r), INK, 7, sub(k, 0, 2), seed)
    p.path([(x + r * .7, y + r * .7), (x + r * 1.6, y + r * 1.6)], INK, 10, sub(k, 1, 2), seed + 1)
def door(p, x, y, w, h, k, open_k=0, seed=660, c=INK, a=1.0):
    p.path(rr(x, y, w, h, 8), c, 6, k, seed, a=a)
    if open_k > 0:
        p.poly([(x + 6, y + 6), (x + 6 + w * .55 * open_k, y + 30), (x + 6 + w * .55 * open_k, y + h - 30), (x + 6, y + h - 6)], YEL, a=.8 * a)
    p.path(ell(x + w * .8, y + h * .55, 7, 7, 10), c, 5, k, seed + 1, a=a, pen=False)
def mic(p, x, y, s, k, seed=670):
    p.path(rr(x - 18 * s, y - 50 * s, 36 * s, 70 * s, 18 * s), INK, 6, sub(k, 0, 3), seed)
    p.path(ell(x, y, 34 * s, 34 * s, 20, 0, 180), INK, 6, sub(k, 1, 3), seed + 1)
    p.path([(x, y + 34 * s), (x, y + 60 * s), (x - 22 * s, y + 60 * s), (x + 22 * s, y + 60 * s)], INK, 6, sub(k, 2, 3), seed + 2)
def sticky(p, x, y, txt, k, c=YEL, size=30, w=190, h=120, seed=680, a=1.0, tc=INK, rot=0.0):
    if k <= 0: return
    p.push(x + w / 2, y + h / 2, 1, 0, 0, rot)
    p.poly(rr(x, y, w, h, 6), c, a=a * clamp(k * 2))
    p.text(txt, x + w / 2, y + h / 2, size, tc, 'hand', k=clamp(k * 2 - .5), a=a, pen=False)
    p.pop()
def chat_window(p, x, y, w, h, k, seed=690, title=None, rows=3):
    window(p, x, y, w, h, k, seed)
    if title: p.text(title, x + w / 2 + 40, y + 25, 26, GREY, 'hand', k=clamp(k * 2 - 1), pen=False)
    for i in range(rows):
        side = i % 2; yy = y + 80 + i * 60
        if yy + 40 > y + h - 10: break
        xx = x + 30 + side * w * .35
        p.path(rr(xx, yy, w * .55, 40, 18), GREY, 4, sub(k, min(i, 3), 4), seed + 3 + i)
def core_folder(p, x, y, w, k, label_txt=None, fence=0.0, cards=(), card_k=(), seed=700, fill=YEL):
    """Through-line object: the portable core folder. fence/card_k are 0..1 progress values."""
    folder(p, x, y, w, k, fill, seed)
    h = w * .72
    for i, (lab, kk) in enumerate(zip(cards, card_k)):
        if kk <= 0: continue
        cw = w * .34; cx = x + w * .08 + i * (cw * .92); cy = y + h * .3 - 20 * (i % 2)
        p.poly(rr(cx, cy, cw, h * .55, 8), WHITE, a=clamp(kk * 2))
        p.path(rr(cx, cy, cw, h * .55, 8), INK, 4, kk, seed + 10 + i)
        p.text(lab, cx + cw / 2, cy + 28, max(16, w * .075), ORANGE, 'marker', k=clamp(kk * 2 - .6), pen=False)
        for j in range(2): p.path([(cx + 12, cy + 60 + j * 22), (cx + cw - 14, cy + 60 + j * 22)], GREY, 4, clamp(kk * 2 - 1), seed + 20 + i * 3 + j, pen=False)
    if label_txt: p.text(label_txt, x + w / 2, y + h + 34, max(24, w * .1), INK, 'marker', k=clamp(k * 2 - 1))
    if fence > 0:
        x0, x1, y0, y1 = x - 40, x + w + 40, y - 40, y + h + 30
        # perimeter only: rail + short pickets on each edge, never across the folder itself
        p.path([(x0, y1), (x1, y1), (x1, y0), (x0, y0), (x0, y1)], BROWN, 6, fence, seed + 40)
        n = int((x1 - x0) / 46); m = max(2, int((y1 - y0) / 46))
        for j in range(n + 1):
            xx = x0 + j * (x1 - x0) / n; kk = clamp(fence * 1.6 - j * .03)
            p.path([(xx, y1 + 14), (xx, y1 - 22)], BROWN, 5, kk, seed + 41 + j, pen=False)
            p.path([(xx, y0 + 14), (xx, y0 - 22)], BROWN, 5, kk, seed + 141 + j, pen=False)
        for j in range(1, m):
            yy = y0 + j * (y1 - y0) / m; kk = clamp(fence * 1.6 - j * .05)
            for xs in (x0, x1): p.path([(xs - 14, yy), (xs + 14, yy)], BROWN, 5, kk, seed + 241 + j + int(xs), pen=False)
def bracket_badge(p, x, y, txt, k, c=TEAL, size=30):
    if k <= 0: return
    w = len(txt) * size * .55 + 40
    p.poly(rr(x - w / 2, y - size * .8, w, size * 1.6, size * .8), c, a=.9 * clamp(k * 2))
    p.text(txt, x, y, size, WHITE, 'marker', k=clamp(k * 2 - .5), pen=False)
def toggle(p, x, y, on, k, seed=720):
    p.path(rr(x, y, 90, 46, 23), INK, 5, k, seed)
    if k > .5: p.poly(ell(x + (67 if on else 23), y + 23, 16, 16, 14), GREEN if on else GREY, a=clamp(k * 2 - 1))
def person_seat(p, x, y, k, seed=730):
    p.path(ell(x, y - 40, 18, 18), INK, 5, sub(k, 0, 2), seed)
    p.path(ell(x, y + 10, 30, 28, 20, 180, 180), INK, 5, sub(k, 1, 2), seed + 1)

# ---------- official chrome stills (static; doodle overlays animate around them) ----------
_IMG = {}
def img(name):
    if name not in _IMG: _IMG[name] = Image.open(os.path.join(ASSET_DIR, name)).convert('RGBA')
    return _IMG[name]
def chrome(p, name, x, y, w, k=1.0, crop=None, shadow=True, reveal='lr', border=True):
    """Paste an official still (or a crop of it) at board (x,y) with width w. k = mask-reveal progress."""
    if k <= 0: return
    im = img(name)
    if crop: im = im.crop(crop)
    h = w * im.height / im.width
    X0, Y0 = p.tp(x, y); X1, Y1 = p.tp(x + w, y + h)
    W_, H_ = int(X1 - X0), int(Y1 - Y0)
    if W_ < 4 or H_ < 4: return
    if shadow:
        p.poly([(x + 10, y + 14), (x + w + 10, y + 14), (x + w + 10, y + h + 14), (x + 10, y + h + 14)], (0, 0, 0), a=.10)
    key = (name, crop, W_, H_)
    if key not in _IMG: _IMG[key] = im.resize((W_, H_), Image.LANCZOS)
    rim = _IMG[key]
    kk = clamp(k)
    if kk < 1:
        cw = max(1, int(W_ * eout(kk))) if reveal == 'lr' else W_
        rim = rim.crop((0, 0, cw, H_))
    p.img.paste(rim, (int(X0), int(Y0)), rim)
    if border: p.path(rr(x, y, w, h, 6), INK, 4, 1, 799, pen=False)
def cover(p, x, y, w, h, a=1.0, c=PAPER):
    p.poly([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], c, a=a)

# ---------- motion kit (v0.16) ----------
def words(p, c, items, x, y, size, kind='marker', gap=None, anchor='l'):
    """One line that appears word by word, each chunk landing on its spoken word.
    items = [(text, time, color), ...] or (text, time, color, highlighter_color) to swipe a highlighter behind a chunk;
    x is the left edge (anchor 'l') or the centre of the line ('m')."""
    f = font(kind, size); gap = size * .30 if gap is None else gap
    widths = [f.getlength(item[0]) for item in items]
    if anchor == 'm': x -= (sum(widths) + gap * (len(items) - 1)) / 2
    for item, w in zip(items, widths):
        txt, t0, col = item[0], item[1], item[2]
        if len(item) > 3: highlight(p, x - 8, y - size * .5, w + 16, size, c.k(t0 + .12, .25), item[3])   # highlighter swipe behind this chunk
        if c.pop(p, t0, x + w / 2, y, .22):
            p.text(txt, x, y, size, col, kind, anchor='lm', pen=False); p.pop()
        x += w + gap
def fillbar(p, c, x, y, w, frac, t_frame, t_fill, col=ORANGE, h=26, seed=300):
    """A bar that fills to `frac` (0..1) from t_fill: how much of something there is."""
    k = frac if REST_ON() else eout((c.t - t_fill) / .6) * frac
    if c.t >= t_fill and k > 0: p.poly([(x + 3, y + 3), (x + 3 + (w - 6) * k, y + 3), (x + 3 + (w - 6) * k, y + h - 3), (x + 3, y + h - 3)], col, a=.9, seed=seed)
    p.path(rr(x, y, w, h, h / 2 - 1), INK, 5, c.k(t_frame, .22), seed + 1, pen=False)
def counter(p, c, t0, value, x, y, size=150, col=ORANGE, suffix='', decimals=0, dur=.55, kind='marker'):
    """A big number that rolls up to `value` from t0, e.g. counter(p, c, t, 5.5, 540, 690, suffix='M', decimals=1)."""
    if c.t >= t0: p.text(f'{c.count(t0, value, dur):.{decimals}f}{suffix}', x, y, size, col, kind, pen=False)
def head(p, x, y, k=1.0, col=INK, seed=0, w=5):
    """A small head-and-shoulders person, for crowds. (x, y) is the neck."""
    p.path(ell(x, y - 30, 17, 17, 22), col, w, sub(k, 0, 2), seed, pen=False)
    p.path(ell(x, y + 22, 30, 30, 20, 180, 180), col, w, sub(k, 1, 2), seed + 1, pen=False)
def people(p, c, x, y, cols, rows, step, t0, col=GREY, group=0, t_split=None, shift=(-120, 60), t_color=None, col2=ORANGE, t_hop=None, seed=510):
    """A crowd in a grid that can walk apart into two groups: the first `group` columns shift by shift[0]
    and the rest by shift[1] from t_split; the small group turns col2 from t_color and jumps from t_hop."""
    km = 0.0 if t_split is None else (1.0 if REST_ON() and c.t >= t_split else eio((c.t - t_split) / .55))
    ko = 0.0 if t_color is None else c.k(t_color, .25)
    for r in range(rows):
        for q in range(cols):
            k = c.k(t0 + (q + r) * .025, .18)
            if k <= 0: continue
            small = q < group
            px = x + q * step + (shift[0] if small else shift[1]) * km
            cc = tuple(int(lerp(u, v, ko)) for u, v in zip(col, col2)) if small else col
            dy = c.hop(t_hop + (q + r) * .05, 30) if small and t_hop is not None else 0.0
            head(p, px, y + r * step + dy, k, cc, c.boil(seed + r * 10 + q) if small and ko >= 1 else seed + r * 10 + q, 6)
def REST_ON(): return REST
