# 结束语按钮（主编选定 V1 有描边版，2026-12-05 定稿）：用小炸的同一套笔触代码（engine/doodle 与 canvas/kids.sk）画出。
# 用法：cd channels/raychui/zig && DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib uv run --project . --locked python -B ../episodes/01-page-three/outro/make_buttons.py engine <输出目录> <含 Kalam-Bold.ttf 的目录>
# 定稿是 v1-*（有黑色描边）与 burst；v1n-*（无描边）主编看过后否掉，v2/v3 是更早的候选，都保留以便重现候选页。
import sys, os, json, math
ENG = sys.argv[1]; OUT = sys.argv[2]
sys.path.insert(0, ENG)
from PIL import Image
from doodle import engine as E
from doodle.engine import Painter, INK, PAPER, RED
from doodle.shapes import rr, ell
from canvas.kids import sk, _quad_hatch, CLAUDE, CLAUDE_D
E.FONTS['kalam'] = (os.path.join(sys.argv[3], 'Kalam-Bold.ttf'), 0)
INKD = (34, 30, 27)
YT_RED = (255, 0, 0); YT_RED_D = (204, 0, 0)  # YouTube 订阅红

def sc(pts, x, y, s):  # icon local 0..60 -> world
    return [(x + px * s, y + py * s) for px, py in pts]
ICON = {
 'like': [[(4,28),(15,28),(15,57),(4,57)], [(15,30),(27,10),(29,3),(36,5),(37,17),(53,18),(58,24),(55,40),(52,55),(15,55)]],
 'share': [[(6,54),(9,38),(20,27),(35,24),(35,10),(58,31),(35,51),(35,38),(22,39),(12,45)]],
 'save': [[(13,4),(47,4),(47,58),(30,45),(13,58)]],
 'bell': [[(14,44),(16,22),(22,12),(30,9),(38,12),(44,22),(46,44),(52,48),(8,48)], [(26,50),(30,57),(34,50)]],
 'check': [[(6,32),(22,50),(56,8)]],
}
def icon(p, k, x, y, s, c=INK, fill=None, seed=0, w=4.5):
    for i, pts in enumerate(ICON[k]):
        q = sc(pts, x, y, s)
        closed = k not in ('check',) and not (k == 'bell' and i == 1)
        if fill and closed: p.poly(q, fill, seed=seed + i)
        sk(p, q, c, w, seed + 10 + i, closed=closed)

def hatch_rect(p, x, y, w, h, c, seed, n=None, gap=13):
    # 斜排线（同小炸衬衫）：45° 线段裁进矩形
    x0, y0, x1, y1 = x + 6, y + 6, x + w - 6, y + h - 6
    i = 0; d = -(y1 - y0)
    while d < (x1 - x0):
        a = (x0 + d, y1); b = (x0 + d + (y1 - y0), y0)
        if a[0] < x0: a = (x0, y1 - (x0 - a[0]))
        if b[0] > x1: b = (x1, y0 + (b[0] - x1))
        if b[0] - a[0] > 6: p.path([a, b], c, 2.2, 1, seed + i, pen=False, amp=1.6)
        d += gap; i += 1

def canvas():
    img = Image.new('RGBA', (1000, 440), (0, 0, 0, 0)); p = Painter(img, 5.0); p._fine = True; return img, p
def save(img, name):
    bb = img.getbbox(); img = img.crop((bb[0]-6, bb[1]-6, bb[2]+6, bb[3]+6)); img.save(f'{OUT}/{name}.png'); return img.size

LBL = {'like': ('Like', 'Liked'), 'share': ('Share', 'Shared'), 'save': ('Save', 'Saved')}
sizes = {}
# V1 墨线按钮：圆角框 + 小炸衬衫的橙色排线；字 Permanent Marker
for border, tag in ((1, 'v1'), (0, 'v1n')):
  for k in ['like', 'share', 'save']:
    for on in (0, 1):
        img, p = canvas(); x, y, w, h = 60, 60, 200, 74
        q = rr(x, y, w, h, 22)
        p.poly(q, CLAUDE if on else PAPER, seed=3)
        if on: hatch_rect(p, x, y, w, h, CLAUDE_D, 40)
        if border: sk(p, q, INK, 5, 7, closed=True)
        icon(p, k, x + 18, y + 16, .7, fill=PAPER if on else None, seed=20)
        p.text(LBL[k][on], x + 128, y + h/2 + 2, 34, INK, 'marker')
        sizes[f'{tag}-{k}-{on}'] = save(img, f'{tag}-{k}-{on}')
  for on in (0, 1):
    img, p = canvas(); x, y, w, h = 60, 60, 330, 96
    q = rr(x, y, w, h, 30)
    p.poly(q, YT_RED if on else CLAUDE, seed=5)
    hatch_rect(p, x, y, w, h, YT_RED_D if on else CLAUDE_D, 60, n=22)
    if border: sk(p, q, INK, 6, 9, closed=True)
    if on:
        p.text('Subscribed', x + 150, y + h/2 + 2, 42, PAPER, 'marker'); icon(p, 'bell', x + 262, y + 22, .85, c=PAPER, seed=70)
    else:
        p.text('Subscribe', x + w/2, y + h/2 + 2, 46, INK, 'marker')
    sizes[f'{tag}-sub-{on}'] = save(img, f'{tag}-sub-{on}')

# V2 圆徽章：像小炸的大圆眼镜和衬衫纽扣，字写在下面（Kalam）
for k in ['like', 'share', 'save']:
    for on in (0, 1):
        img, p = canvas(); cx, cy, r = 160, 120, 48
        q = ell(cx, cy, r, r * .96, 40)
        p.poly(q, CLAUDE if on else PAPER, seed=4)
        if on: hatch_rect(p, cx - r*.7, cy - r*.7, r*1.4, r*1.4, CLAUDE_D, 41, n=7)
        sk(p, q, INK, 5, 8, closed=True)
        icon(p, k, cx - 21, cy - 22, .72, fill=PAPER if on else None, seed=21)
        p.text(LBL[k][on], cx, cy + r + 32, 32, INK, 'kalam')
        sizes[f'v2-{k}-{on}'] = save(img, f'v2-{k}-{on}')
for on in (0, 1):
    img, p = canvas(); x, y, w, h = 60, 70, 300, 104
    q = rr(x, y, w, h, 52)
    p.poly(q, INKD if on else CLAUDE, seed=6)
    if not on: hatch_rect(p, x + 20, y, w - 40, h, CLAUDE_D, 61, n=20)
    sk(p, q, INK, 6, 10, closed=True)
    if on:
        icon(p, 'check', x + 26, y + 30, .75, c=PAPER, seed=80, w=6); p.text('Subscribed', x + 172, y + h/2, 44, PAPER, 'kalam')
    else:
        p.text('Subscribe', x + w/2, y + h/2, 48, INK, 'kalam')
    sizes[f'v2-sub-{on}'] = save(img, f'v2-sub-{on}')

# V3 只有墨线：没点时只是线稿，点下用小炸头发那种乱线涂满；字 Permanent Marker 全大写
import random
def scribble_fill(p, x, y, w, h, c, seed, rows=7):
    r = random.Random(seed); pts = []
    for i in range(rows):
        yy = y + 8 + (h - 16) * i / (rows - 1)
        pts += [(x + 8 + r.uniform(-3, 3), yy + r.uniform(-3, 3)), (x + w - 8 + r.uniform(-3, 3), yy + (h-16)/(rows-1)/2 + r.uniform(-3, 3))]
    p.path(pts, c, 7, 1, seed, pen=False, amp=2.2)
for k in ['like', 'share', 'save']:
    for on in (0, 1):
        img, p = canvas(); x, y, w, h = 60, 60, 196, 70
        q = rr(x, y, w, h, 10)
        p.poly(q, PAPER, seed=2)
        if on: scribble_fill(p, x, y, w, h, CLAUDE, 90 + len(k))
        sk(p, q, INK, 5, 11, closed=True)
        icon(p, k, x + 16, y + 14, .68, fill=PAPER if on else None, seed=22)
        p.text(LBL[k][on].upper(), x + 124, y + h/2 + 2, 28, INK, 'marker')
        sizes[f'v3-{k}-{on}'] = save(img, f'v3-{k}-{on}')
for on in (0, 1):
    img, p = canvas(); x, y, w, h = 60, 60, 340, 92
    q = rr(x, y, w, h, 12)
    p.poly(q, PAPER, seed=2)
    scribble_fill(p, x, y, w, h, CLAUDE_D if on else CLAUDE, 120 + on, rows=9)
    sk(p, q, INK, 6, 12, closed=True)
    if on:
        p.text('SUBSCRIBED', x + 150, y + h/2 + 2, 40, PAPER, 'marker'); icon(p, 'check', x + 268, y + 22, .8, c=PAPER, seed=81, w=6)
    else:
        p.text('SUBSCRIBE', x + w/2, y + h/2 + 2, 44, INK, 'marker')
    sizes[f'v3-sub-{on}'] = save(img, f'v3-sub-{on}')

# 点下时的红色短线（小炸按订阅时指尖冒的那种）
img, p = canvas(); cx, cy = 200, 200
for i, a in enumerate([-150, -110, -70, -30, 10]):
    rad = math.radians(a); p.path([(cx + 60*math.cos(rad), cy + 60*math.sin(rad)), (cx + 92*math.cos(rad), cy + 92*math.sin(rad))], RED, 6, 1, 200 + i, pen=False)
sizes['burst'] = save(img, 'burst')
json.dump(sizes, open(f'{OUT}/sizes.json', 'w'), indent=0)
print(sizes)
