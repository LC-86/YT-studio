"""第 16 期《自动阅卷机》场景：小样 P01–P04（40.5 秒）+ 两张预览站。

世界坐标：一张连续手帐桌面（站 desk）。左边书堆和送卷台，中间阅卷机（机身左缘 x=760、右缘 1296，竖槽 846–1154），
右边是品牌标签和摊开的大考卷；再往右是比对灯箱（P05 起）和剪报区。小炸地面 y=705，书堆上 y=520。
机器是一个整体组：P01 在小炸前面（他从机器背后绕过去），P02 起在小炸后面（他伸手装零件）。

全片（P05 以后）在 film.py 里：它把本文件当模块导入，接着这里的机器、桌面、走位往下做。

用法：python build_scene.py            写 data/sample/（小样；全片 data/words.json 不动）
      python build_scene.py --preview  写 $RAYCHUI_TMP/ep16-preview/（只用来抽两张预览静帧）
"""
from __future__ import annotations

import copy
import json
import math
import os
import shutil
import subprocess
import sys
from pathlib import Path

EP = Path(__file__).resolve().parents[1]
CH = EP.parents[1]
WT = CH.parents[1]
os.environ.setdefault("RAYCHUI_MEDIA_ROOT", str(WT / "samples/raychui/channel-media"))
sys.dont_write_bytecode = True
sys.path[:0] = [str(CH / "parts"), str(Path(__file__).resolve().parent)]
from paperkit.scene import ell, hand_d, zig  # noqa: E402
import assets as lib  # noqa: E402
import html_kit as hk  # noqa: E402

SLUG = "ep16-gpt-6-3-post-training"
MEDIA = Path(os.environ["RAYCHUI_MEDIA_ROOT"])
OUT = MEDIA / "episodes" / SLUG / "assets"
OUT.mkdir(parents=True, exist_ok=True)
PRE = f"episodes/{SLUG}/assets/"
RUN = Path("/Volumes/MySSD/80-Runtime/studio-b/runs") / SLUG
PREVIEW = "--preview" in sys.argv
DUR = 219.0 if PREVIEW else 40.5
OX, OY = 900, 900          # 世界原点在画布里的位置：四周留足桌面，任何取景都不露底
CW, CHH = 6400, 3600
REDPEN, WARM, MOSS = "#C93A2E", "#29241F", "#2F7D4F"
ELS: list[dict] = []
N = [0]


def K(*p, ease="linear"):
    """关键帧轨道；每项 (t, v[, ease])。"""
    return dict(keys=[dict(t=round(k[0], 4), v=round(k[1], 3), ease=(k[2] if len(k) > 2 else ease)) for k in p])


def dim(t=18.7, v=.42, t0=None):
    """讲到“OpenAI 没说过”以后，旧标题和代码页退下去，把主位让给否认条和作废章。"""
    return K((t, 1), (t + .5, v))


def steps(*p):
    return dict(steps=[dict(t=round(t, 3), v=v) for t, v in p])


def im(name, x, y, *, src=None, clock=None, to=None, frm=None, **kw):
    a = A[name]
    N[0] += 1
    e = dict(type="image", id=f"{name}-{N[0]:03d}", src=src or a["src"], x=x, y=y, width=a["w"], height=a["h"])
    if clock is not None:
        e.update(type="frames", fps=60, count=a["frames"], clock=dict(start=clock, end=round(clock + a["frames"] / 60 + .02, 3)))
    if frm is not None or to is not None:
        e["show"] = [{k: round(v, 3) for k, v in (("from", frm), ("to", to)) if v is not None}]
    e.update(kw)
    return e


def group(id_, x, y, w, h, children, clip=False, **kw):
    e = dict(type="group", id=id_, x=x, y=y, width=w, height=h, position="absolute", children=children)
    if clip:
        e["style"] = dict(overflow="hidden")
    e.update(kw)
    return e


def come(name, x, y, t, how="slide", d=.42, rot=0.0, **kw):
    """贴上桌面：slide 落纸、pop 弹、stamp 拍下、wipe 写出。"""
    e = im(name, x, y, frm=t)
    if how == "slide":
        e.update(translateY=K((t, -70), (t + d * .6, 7), (t + d, 0)), rotate=K((t, rot - 5), (t + d, rot)), opacity=K((t, 0), (t + .1, 1)))
    elif how == "stamp":
        e.update(scale=K((t, 1.45), (t + d * .45, .95), (t + d, 1)), opacity=K((t, 0.2), (t + .05, 1)), rotate=rot, style=dict(transformOrigin="50% 50%"))
    elif how == "wipe":
        e.update(wipe=K((t, 0.02), (t + d, 1)), rotate=rot)
    e.update(kw)
    return e


def pen(d, t, dur, color=REDPEN, sw=6.0, out=None):
    import re
    n = list(map(float, re.findall(r"-?\d+(?:\.\d+)?", d)))
    x, y = min(n[0::2]) - 12, min(n[1::2]) - 12
    w, h = max(n[0::2]) - x + 12, max(n[1::2]) - y + 12
    N[0] += 1
    op = [(t, 0), (t + .03, 1)] + ([(out, 1), (out + .3, 0)] if out else [])
    return dict(type="path", id=f"pen-{N[0]:03d}", x=round(x, 1), y=round(y, 1), width=round(w, 1), height=round(h, 1), viewBox=f"{x:.1f} {y:.1f} {w:.1f} {h:.1f}",
                paths=[dict(d=d, stroke=color, strokeWidth=sw, linecap="round", linejoin="round", draw=K((t, 0), (t + dur, 1)), opacity=K(*op))], show=[{"from": round(t, 3)}])


def shake(*wins):
    """机身抖动：(起, 止, 幅度, 是否衰减)。"""
    import random
    r = random.Random(7)
    ks = [(0.0, 0.0)]
    for a, b, amp, decay in wins:
        n = max(2, int((b - a) / .034))
        if a > ks[-1][0]:
            ks.append((a, 0.0))
        for i in range(1, n):
            u = i / n
            ks.append((a + (b - a) * u, (1 if i % 2 else -1) * amp * r.uniform(.6, 1) * ((1 - u) if decay else 1)))
        ks.append((b, 0.0))
    return K(*ks)


def spin(wins, speed, period=None):
    """转动量：wins 里每段按 speed 走。period 给出时按周期回绕（滚筒贴图）。"""
    ks, v = [(0.0, 0.0)], 0.0
    for a, b, sgn in wins:
        if a > ks[-1][0]:
            ks.append((a, v))
        if not period:
            v += sgn * speed * (b - a)
            ks.append((b, v))
            continue
        t = a
        while t < b - 1e-6:
            dt = min(period / speed, b - t)
            lo, hi = (0, -speed * dt) if sgn > 0 else (-period, -period + speed * dt)
            ks += [(t + .0005, lo), (t + dt - .0005, hi)]
            v, t = hi, t + dt
    ks = [k for i, k in enumerate(ks) if i == 0 or k[0] > ks[i - 1][0]]
    return K(*ks)


# ================================================================ 时刻表（逐词时间）
T = dict(hit=3.42, whirr=3.98, pop=4.38, rub=5.46, fix=5.78, again=6.98, g1a=1.92, g1b=8.16, g2b=8.72, green=8.98, out=9.42,
         gpt=10.86, astra=11.95, flip=12.42, code=13.62, theory=15.08, both=15.80, loop=17.05, nosay=18.72, recipe=22.82,
         press=25.36, press2=32.5, press3=34.86, q1=35.06, q2=36.03, grab=36.4, slap=37.66, name=37.98, ours=39.5)

# ================================================================ 小炸：先定走位和动作，再量出每一帧的手，零件贴着手走
F, B_ = 705, 520
SEAT = 37.66               # 第三关木条推到底的时刻


def glide(t0, x0, t1, x1, y, n=10):
    """起步和收步都放缓的一段（不含起点）。"""
    return [(round(t0 + (t1 - t0) * i / n, 4), x0 + (x1 - x0) * (lambda u: u * u * (3 - 2 * u))(i / n), y, "linear") for i in range(1, n + 1)]


zpath = [(0, 510, B_), (.65, 660, B_, "linear"), (T["pop"] + .06, 660, B_), (T["pop"] + .34, 392, B_, "linear"), (6.86, 400, B_), (T["again"], 404, B_, "linear"), (7.6, 660, B_, "linear"),
         (9.72, 660, B_), (9.98, 772, B_, "linear"), (10.46, 1290, F, "linear"), (11.6, 1669, F, "linear"), (T["flip"], 1680, F, "linear"), *glide(T["flip"], 1680, T["flip"] + .72, 2030, F), (13.36, 2030, F), (14.5, 1574, F, "linear"),
         (20.6, 1574, F), (21.05, 1669, F, "linear"), (23.92, 1669, F), (24.98, 1394, F, "linear"), (36.4, 1394, F), *glide(36.4, 1394, 36.8, 1535, F), (37.14, 1535, F), *glide(37.14, 1535, SEAT, 1362, F), (DUR, 1362, F)]
acts = [(0, .7, "push", "right"), (.7, 1.5, "point", "right"), (1.5, 2.3, "talk", "right"), (2.3, 3.3, "point", "right"), (3.3, T["pop"] + .04, "oops", "right"), (T["pop"] + .04, 5.08, "surprise", "right"),
        (5.08, 5.8, "slap", "right"), (5.8, 6.86, "point", "right"), (6.86, 7.66, "push", "right"), (7.66, 8.94, "point", "right"), (8.94, 9.72, "cheer", "right"), (9.72, 11.6, "walk", "right"),
        (11.6, T["flip"] - .12, "present", "right"), (T["flip"] - .12, 13.36, "push", "right"), (13.36, 14.5, "walk", "left"), (14.5, 15.75, "present", "left"), (15.75, 17.0, "point", "right"),
        (17.0, 18.72, "present", "left"), (18.72, 20.6, "shrug", "right"), (20.6, 21.05, "walk", "right"), (21.05, 21.95, "talk", "right"), (21.95, 22.75, "point", "left"), (22.75, 23.92, "point", "right"),
        (23.92, 24.98, "walk", "left"), (24.98, 26.3, "point", "left"), (26.3, 27.9, "present", "left"), (27.9, 29.3, "talk", "left"), (29.3, 30.2, "nod", "left"), (30.2, 31.6, "shrug", "left"),
        (31.6, 33.6, "point", "left"), (33.6, 34.5, "talk", "left"), (34.5, 36.3, "point", "left"), (36.3, 38.75, "push", "left"), (38.75, 39.4, "nod", "left"), (39.4, DUR, "point", "left")]
if PREVIEW:
    zpath = zpath[:-1] + [(44, 1362, F), (46, 2654, F, "linear"), (190, 2654, F), (193, 4700, F, "linear"), (DUR, 4700, F)]
    acts = acts[:-1] + [(39.4, 44, "point", "left"), (44, 46, "walk", "right"), (46, 190, "point", "right"), (190, 193, "walk", "right"), (193, DUR, "point", "left")]
assert all(abs(a[1] - b[0]) < 1e-6 for a, b in zip(acts, acts[1:])), "动作必须首尾相接"


def measure():
    """让动作库先取用一遍，拿到每 1/60 秒两只手的世界坐标。"""
    z = zig(zpath, acts)
    f = hk.WORK / "hands-route.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(dict(duration=DUR, zig=dict(z, holds=[]))))
    r = subprocess.run(["npx", "tsx", str(Path(__file__).with_name("hands.mts")), str(f)], cwd=CH / "stage", check=True, capture_output=True, text=True)
    return json.loads(r.stdout)["at"]


HANDS = measure()


def hand(t, side):
    h = HANDS[min(len(HANDS) - 1, max(0, round(t * 60)))]
    return (h[2], h[3]) if side == "L" else (h[4], h[5])


# 翻页：封面的活动边在画面上的 x 由角度决定；手推到哪，页就翻到哪，过半后松手自己落下
def page_edge(deg):
    th = math.radians(deg)
    return 2144 - 384 * math.cos(th) * 1500 / (1500 - 384 * math.sin(th))


flip, deg = [], 0.0
for i in range(66):
    t = T["flip"] + i / 60
    if t <= T["flip"] + .72:
        x = hand(t, "R")[0] - 4
        top = min(97, deg + 4.5) if i else 0      # 刚掀起时透视会让活动边先略往左，限速免得一下翘起
        while deg < top and (deg < 17 or page_edge(deg) < x):
            deg += .1
        d0, t0_ = deg, t
    else:
        u = min(1, (t - t0_) / .36)
        deg = d0 + (180 - d0) * (1 - (1 - u) ** 2)
    flip.append(deg)
HALF = d0
A = lib.build(OUT, PRE, flip)


# ================================================================ 考卷（同一张：歪 → 红叉 → 擦掉重画 → 摆正）
def sheet(id_, x, y, hit=None, rub=None, fix=None, **kw):
    ch = [im("sheet", 0, 0)]
    ch.append(im("mine", 25.5, 58.5, clock=fix if fix is not None else 9999.0) if fix != "done" else im("mine", 25.5, 58.5, src=A["mine"]["src"].replace("%03d", "039")))
    if hit is not None:
        kx = dict(frm=hit) if hit > 0 else {}
        if rub:
            ch.append(im("redx", 7, 40, opacity=K((rub, 1), (rub + .14, .55), (rub + .34, 0)), rotate=K((rub, 0), (rub + .34, 7)), **kx))
        else:
            ch.append(im("redx", 7, 40, **kx))
    return group(id_, x, y, 290, 254, ch, **kw)


# 机器的运转段：第 1 遍、退卷、第 2 遍、吐小票、推近时摇一下
RUNS = [(0.0, 3.0, 1), (4.0, 4.5, -1), (7.5, 9.6, 1), (T["press"] + .05, 26.3, -1), (T["press2"] + .05, 33.5, 1), (T["press3"] + .05, 36.9, 1)]


def machine(tag, full):
    """一台机器。full=True 是开场那份（在小炸前面）；False 是 P02 起那份（在小炸后面、会长出第三关）。"""

    g = [im("m_body", 0, 0)]
    for yy in (238, 610):
        g.append(group(f"roll{yy}", 110, yy, 300, 22, [im("roller", 0, -2, translateY=spin(RUNS, 190, 60))], clip=True))
        g.append(im("roller_shade", 108, yy - 2))
    inner = []
    if full:
        c1 = [(.0, -262), (.9, -262), (1.45, -30), (1.75, -12), (2.3, 60), (2.95, 222, "cubic"), (T["whirr"] + .06, 222), (T["whirr"] + .16, 234), (4.34, -262, "cubic"),
              (7.84, -262), (8.2, 0), (8.45, 40), (8.95, 250), (9.4, 470)]
        s1 = sheet("sheet-in-a", 9, K(*c1), hit=T["hit"] + .02)
        s1["show"] = [{"to": 6.0}]
        s2 = sheet("sheet-in-b", 9, K(*c1), fix="done")
        s2["show"] = [{"from": 6.0}]
        inner += [s1, s2]
    beams = [(58, "amber", 1.5, 1.9), (58, "green", 1.9, 2.25), (181, "amber", 2.35, 3.2), (181, "red", 3.2, 3.9), (58, "amber", 7.95, 8.14), (58, "green", 8.14, 8.5), (181, "amber", 8.45, 8.7), (181, "green", 8.7, 9.3)] if full else \
            [(58, "amber", T["q1"], 36.0), (181, "amber", T["q2"], 37.2), (323, "amber", 38.62, 40.5)]
    for y, c, a, b in beams:
        wob = [(a + i * .16, (0 if i % 2 else 26)) for i in range(int((b - a) / .16) + 1)]
        inner.append(im(f"beam_{c}", 6, y + 78, frm=a, to=b, translateY=K(*wob), opacity=K((a, 0.3), (a + .06, 1), (b - .06, 1), (b, .2))))
    g.append(group("channel", 106, 200, 308, 440, inner, clip=True))
    if full:    # 印章：从第二关背后压下来
        h = T["hit"]
        g.append(im("stamp", 132, K((h - .16, 262), (h, 380, "cubic"), (h + .14, 380), (h + .42, 262, "cubic"))))
    g.append(im("gate1", 37, 244))
    g.append(im("gate2", 37, 368))
    if not full:
        g.append(im("gate1_lit", 37, 244, frm=T["q1"], opacity=K((T["q1"], 0.2), (T["q1"] + .12, 1))))
        g.append(im("gate2_lit", 37, 368, frm=T["q2"], opacity=K((T["q2"], 0.2), (T["q2"] + .12, 1))))
        s = T["slap"]
        g3 = [im("gate3", 0, 0), im("gate3_hl", 38, 42, frm=38.95, wipe=K((38.95, 0.02), (39.25, 1))), im("gate3_text", 40, 22, frm=T["name"], wipe=K((T["name"], 0.02), (T["name"] + .36, 1))),
              come("tape_new", -34, 4, 38.34, "stamp", .2, rot=-52), come("tape_new", 372, -8, 38.5, "stamp", .2, rot=58)]
        g.append(group("gate3g", 37, 510, 500, 120, g3, show=[{"from": s}]))
    # 指示灯与机头大灯
    S = lambda n, *p: steps(*[(t, A[f"{n}_{c}"]["src"]) for t, c in p])
    p = T["press"]
    g.append(im("lamp_off", 345, 217, src=S("lamp", (0, "off"), (1.45, "amber"), (T["g1a"], "green"), (T["again"], "off"), (7.95, "amber"), (T["g1b"], "green"), (p, "off"), (T["q1"], "amber"), (T["q1"] + .42, "green"))))
    g.append(im("lamp_off", 345, 341, src=S("lamp", (0, "off"), (2.35, "amber"), (3.2, "red"), (T["again"], "off"), (8.45, "amber"), (T["g2b"], "green"), (p, "off"), (T["q2"], "amber"), (T["q2"] + .5, "green"))))
    if not full:
        g.append(im("lamp_off", 345, 483, frm=T["slap"], src=S("lamp", (0, "off"), (38.64, "amber"), (39.1, "green"))))
    g.append(im("dome_off", 105, -98, src=S("dome", (0, "off"), (.5, "amber"), (T["hit"], "red"), (T["again"], "amber"), (T["green"], "green"), (17.75, "amber"), (18.1, "green"), (p, "amber"), (26.3, "off"), (32.5, "amber"), (39.1, "green"))))
    g.append(im("m_hood", 10, 76))
    nd = [(0, 0)] + [(.3 + i * .2, (14 if i % 2 else -16)) for i in range(14)] + [(T["hit"], -4), (T["hit"] + .1, -74), (T["hit"] + .22, -58), (T["hit"] + .32, -66), (T["again"], -66), (T["again"] + .2, 0)]
    nd += [(7.6 + i * .18, (12 if i % 2 else -10)) for i in range(7)] + [(T["green"], 4), (T["green"] + .12, 74), (T["green"] + .26, 56), (T["green"] + .36, 64), (17.75, 64), (17.9, 30), (18.1, 64), (p, 64), (p + .15, 0)]
    nd += [(p + .3 + i * .18, (20 if i % 2 else -22)) for i in range(32)] + [(31.6, 0), (32.5, 0)] + [(32.6 + i * .2, (16 if i % 2 else -16)) for i in range(32)] + [(39.1, 0), (39.2, 72), (39.34, 58), (39.44, 64)]
    g.append(im("m_needle", 414, 119, rotate=K(*nd), style=dict(transformOrigin="50% 87%")))
    g.append(im("button_up", 486, 504, src=steps((0, A["button_up"]["src"]), *[(t + dt, A[n]["src"]) for t in (p, T["press2"], T["press3"]) for dt, n in ((0, "button_down"), (.28, "button_up"))])))
    g.append(im("crank", 446, 340, rotate=88, style=dict(transformOrigin="50% 50%")))
    if not full:
        g.append(come("ours", 116, 606, T["ours"], "stamp", .3, rot=0))
    for e in g:
        e["id"] = f"{e['id']}{tag}"
    sh = [(.5, 3.0, 1.1, False), (T["hit"], T["hit"] + .3, 7, True), (T["whirr"], 4.45, 4, False), (7.6, 9.4, 1.1, False), (p, p + .9, 2, False), (32.5, 33.5, 1.3, False), (T["slap"], T["slap"] + .22, 3, True)]
    return group(f"machine{tag}", OX + 740, OY + 10, 590, 720, g, translateX=shake(*sh), translateY=shake(*[(a + .012, b + .012, amp * .6, d) for a, b, amp, d in sh]))


# ================================================================ 桌面（站内坐标 = 世界坐标）
SX, SY = -10, -8           # 考卷贴图的透明边
LT = 253                   # 考卷在送卷台上的上缘
ELS.append(im("books", 322, 468))
ELS.append(im("trycard", 292, 14))
p1 = [(0, 602), (.65, 752, "linear"), (.85, 785, "linear")]
p_out = [(T["pop"], 785), (T["pop"] + .2, 470), (T["pop"] + .34, 506), (T["pop"] + .46, 496)]
p2 = [(T["again"], 496), (7.6, 752), (7.82, 785)]
tray = sheet("sheet-tray", K(*[(t, x + SX) for t, x, *_ in p1 + p_out + p2]), K((T["pop"], LT + SY), (T["pop"] + .12, LT + SY - 26), (T["pop"] + .3, LT + SY), (T["pop"] + .38, LT + SY - 7), (T["pop"] + .46, LT + SY)),
             hit=T["hit"] + .02, rub=T["rub"], fix=T["fix"] + .12, rotate=K((0, 0), (T["pop"], 0), (T["pop"] + .18, -9), (T["pop"] + .34, 3), (T["pop"] + .46, -2), (T["again"] - .05, -2), (T["again"] + .1, 0)))
tray["show"] = [{"to": 1.0}, {"from": T["pop"] - .02, "to": 7.9}]
ELS.append(tray)
bx, by = 496 + 13, LT + 48
roof = [(bx + 18, by + 56), (bx + 36, by + 34), (bx + 80, by + 20), (bx + 96, by + 50), (bx + 52, by + 64), (bx + 18, by + 56)]
ELS.append(pen(hand_d(roof, seed=5, amp=1.2, step=14), T["fix"] + .04, .36, sw=5, out=T["fix"] + .5))
ELS.append(pen(hand_d([(508, 58), (536, 88)], seed=3, amp=.8, step=9) + " " + hand_d([(536, 57), (509, 89)], seed=4, amp=.8, step=9), T["hit"] + .2, .25, color="#d3301c", sw=9))
ELS.append(come("try2", 314, 100, T["again"], "wipe", .35))
ELS.append(pen(hand_d([(506, 128), (519, 143), (548, 108)], seed=6, amp=.8, step=9), T["green"] + .32, .25, color="#2f9a55", sw=9))

# 出卷：从机身右侧飞出，落到右边桌面，翻开
t0, t1 = T["out"], T["out"] + 1.4
fx, fy, fs, fr = [], [], [], []
for i in range(25):
    u = i / 24
    k = 1 - (1 - u) ** 1.05
    cx = 1080 + (1952 - 1080) * k
    cy = 560 + (418 - 560) * u - 4 * 250 * u * (1 - u)
    t = t0 + (t1 - t0) * u
    fx.append((t, cx - 252)); fy.append((t, cy - 227.5)); fs.append((t, .703 + .297 * k)); fr.append((t, -30 * math.sin(math.pi * u) + (6 * math.sin(u * math.pi * 2) if u < 1 else 0)))
bump = [(t1 + .12, 418 - 227.5 - 12), (t1 + .24, 418 - 227.5)]
sheet_big = im("opensheet", K(*fx), K(*fy, *bump), clock=T["flip"], frm=t0, opacity=dim(), scale=K(*fs), rotate=K(*fr), style=dict(transformOrigin="252px 227.5px"))
ELS.append(sheet_big)
ELS.append(come("tag", 1341, 26, T["gpt"], "slide", .4, opacity=K((T["gpt"], 0), (T["gpt"] + .1, 1), (18.7, 1), (19.2, .42))))
ELS.append(come("tag_astra", 1341 + 138, 26 + 104, T["astra"], "wipe", .35, opacity=dim()))
ELS.append(come("t3d", 1768, 184, 13.2, "wipe", .25, opacity=dim()))
ELS.append(come("tcode", 2152, 184, 13.9, "wipe", .28, opacity=dim()))
for i in range(3):
    ELS.append(come(f"code{i}", 2144 + 16 + 40, 255 + 16 + 54 + i * 70, T["code"] + i * .3, "wipe", .28, opacity=dim()))
ELS.append(come("theory", 1373, 252, T["theory"], "stamp", .26, rot=-3, opacity=K((T["theory"], .2), (T["theory"] + .05, 1), (24.0, 1), (24.9, .45))))
ELS.append(come("t3d_q", 1872, 200, T["both"], "wipe", .4, opacity=dim()))
ELS.append(come("tcode_q", 2326, 200, T["both"] + .35, "wipe", .4, opacity=dim()))
# 回指线走在鞋底和字幕之间，不穿腿
ELS.append(pen(hand_d([(2336, 588), (2330, 640), (2300, 690), (2240, 708), (2050, 711), (1800, 708), (1560, 711), (1420, 706), (1352, 690)], seed=12, amp=1.2, step=26), T["loop"], .65, color=WARM, sw=8))
ELS.append(pen("M1388.0 676.0 L1350.0 689.0 L1380.0 713.0", T["loop"] + .6, .2, color=WARM, sw=8))
ELS.append(pen(hand_d([(1952, 588), (1944, 650), (1900, 706)], seed=13, amp=1.2, step=14), T["loop"] + .2, .25, color=WARM, sw=8))
ELS.append(pen(hand_d([(2104, 214), (2116, 228), (2138, 198)], seed=8, amp=.8, step=9), 18.12, .2, color="#2f9a55", sw=8))
ELS.append(pen(hand_d([(2494, 214), (2506, 228), (2530, 198)], seed=9, amp=.8, step=9), 18.3, .2, color="#2f9a55", sw=8))
ELS.append(come("nosay", 1786, 12, T["nosay"], "slide", .4, rot=-.6))
ELS.append(pen(hand_d([(2078, 111), (2130, 116), (2188, 110)], seed=10, amp=1, step=14), 19.74, .3, sw=9))
ELS.append(pen(ell(1560, 310, 178, 54, seed=14), 22.05, .5, sw=7))
ELS[-1]["opacity"] = K((24.0, 1), (24.9, .45))
ELS.append(come("recipe", 2118, 300, T["recipe"], "stamp", .26, rot=-5))
ELS[-1]["rotate"] = K((T["recipe"], -5), (23.62, -5), (23.8, 5), (23.9, 2))
ELS.append(pen(hand_d([(2130, 462), (2330, 420), (2546, 366)], seed=15, amp=1.6, step=26), 23.3, .3, sw=13))

# 小票：从进卷口吐出来
p = T["press"]
tk = [im("ticket", 0, 0)]
for i, t in enumerate((26.95, 28.3, 30.3)):
    tk.append(come(f"tk{i}", 30, 144 + i * 54, t, "wipe", .4))
ELS.append(group("ticket-out", K((p + .2, 790), (p + .62, 324), (p + .76, 338), (p + .86, 333)), 172, 416, 336, tk, rotate=K((p + .2, 0), (p + .62, -4), (p + .86, -1.5)), show=[{"from": p + .2}]))

# 第三关：小炸握着木条右端，从机器背后抽出来（端头朝外），在机器右下方抡平，再水平推进空档。右端每一帧都取手心坐标。
g, SW0, SW1 = T["grab"], 36.72, 37.14
END = 777 + lib.PX + lib.PL          # 装好后木条右端的世界 x
gap = hand(SEAT, "L")[0] - END       # 手心相对右端的固定偏移
fy = hand(SEAT, "L")[1] - 573        # 手心相对木条中线
ts = [g + i / 60 for i in range(round((SEAT - g) * 60) + 1)]
tip = [(t, hand(t, "L")[0] - gap, hand(t, "L")[1] - fy) for t in ts]
plank = im("gate3_swing", K(*[(t, x - 660) for t, x, _ in tip]), K(*[(t, y - 85) for t, _, y in tip]), clock=SW0)
behind = dict(plank, id="plank-behind", show=[{"from": g, "to": SW0}])
fly = dict(plank, id="plank-front", x=K(*[(t, OX + x - 660) for t, x, _ in tip]), y=K(*[(t, OY + y - 85) for t, _, y in tip]), show=[{"from": SW0, "to": SEAT}])
ELS.insert(0, behind)

# ================================================================ 镜头
cam = []


def cy(s):
    return 697 - 321 / s          # 鞋底始终落在两行字幕胶带上沿


def cut(t, x, s, y=None):
    cam.append((t, x, y if y is not None else cy(s), s))


def move(a, b, x, s, y=None, n=30):
    _, x0, y0, s0 = cam[-1]
    y = y if y is not None else cy(s)
    if a > cam[-1][0]:
        cam.append((a, x0, y0, s0))
    for i in range(1, n + 1):
        u = i / n
        k = u * u * u * (u * (6 * u - 15) + 10)
        s1 = s0 * (s / s0) ** k
        cam.append((a + (b - a) * u, x0 + (x - x0) * k, cy(s1) if abs(y - cy(s)) < 1e-6 and abs(y0 - cy(s0)) < 1e-6 else y0 + (y - y0) * k, s1))


cut(0, 824, 1.2)
move(2.3, 3.25, 905, 1.26)
move(T["pop"] + .05, 5.1, 838, 1.2)
move(9.74, 11.5, 1915, 1.2, 463)
move(23.94, 25.5, 975, 1.14, 432)
move(31.65, 32.9, 930, 1.22, 447)

ITEMS = dict(pen=dict(src=A["redpen"]["src"], hand="R", dx=-26, dy=-17, width=122, rotate=-6, transformOrigin="20% 50%"),
             eraser=dict(src=A["eraser"]["src"], hand="R", dx=-8, dy=-24, width=68, rotate=-8, transformOrigin="20% 50%"))
wig = lambda a, b, amp, dt=.09: K(*[(a + i * dt, (amp if i % 2 else -amp)) for i in range(int((b - a) / dt) + 1)])
HOLDS = [dict(item="eraser", start=5.3, end=5.8, rotate=wig(5.4, 5.8, 16, .07)), dict(item="pen", start=5.8, end=6.84, rotate=wig(5.85, 6.5, 9))]

decor = [dict(id="machine_front", z=40, elements=[dict(machine("-f", True), show=[{"to": 10.95}])]),
         dict(id="machine_back", z=5, elements=[dict(machine("-b", False), show=[{"from": 10.95}])]),
         dict(id="gate3_fly", z=20, elements=[fly])]

# ================================================================ 预览站（P05–P06 比对、P16 剪报）
if PREVIEW:
    man = {c["clip_id"]: c for c in json.loads((RUN / f"v3/{SLUG}/clip_manifest.json").read_text())["clips"]}
    # 走到这一站时，小炸已把品牌签、否认条、作废章收走；代码只亮要改的那一行
    gone = ("tag", "tag_astra", "theory", "nosay", "recipe", "t3d", "tcode")
    ELS[:] = [e for e in ELS if e["id"].rsplit("-", 1)[0] not in gone and not (e["type"] == "path" and (e["x"] < 1500 or e["x"] > 2000) and e["y"] < 380)]
    for e in ELS:
        n = e["id"].rsplit("-", 1)[0]
        if n in ("opensheet", "code1"):
            e["opacity"] = 1
        elif n in ("code0", "code2"):
            e["opacity"] = .3
    ELS += [come("t3d", 1768, 184, 45, "wipe", .25), come("tcode", 2152, 184, 45, "wipe", .25)]
    ELS += [im("lab_target", 1774, 520, rotate=2), im("bench", 2707, 122), im("bench_t", 2760, 82), im("scorebar", 2793, 586), im("lab_score", 2797, 636)]
    ELS.append(pen(ell(2335, 424, 168, 40, seed=31), 50, .3, sw=7))
    ELS.append(pen(hand_d([(2752, 118), (2700, 84), (2640, 74), (2586, 92), (2552, 140), (2546, 240), (2548, 350), (2540, 400), (2518, 422)], seed=32, amp=1.4, step=24), 50, .3, sw=8))
    ELS.append(pen("M2543.0 402.0 L2516.0 424.0 L2546.0 442.0", 50, .3, sw=8))
    ELS.append(im("lab_edit", 2500, 10, rotate=-3))
    ELS.append(pen(ell(3000, 300, 140, 66, seed=33), 50, .3, sw=7))
    c = man["CL01"]
    qx, qy, qw, qh = lib.quote("CL01", c["png_path"], c["width"])
    X, Y = 3560, 18
    ELS.append(im("q_cl01", X, Y))
    x0, y0, x1, y1, r = X + qx - 14, Y + qy - 8, X + qx + qw + 10, Y + qy + qh + 4, 16
    ELS.append(pen(hand_d([(x0 + r, y0), (x1 - r, y0 - 2), (x1, y0 + r), (x1, y1 - r), (x1 - r, y1), (x0 + r, y1 + 2), (x0, y1 - r), (x0, y0 + r), (x0 + r + 10, y0 - 2)], seed=40, amp=1, step=40), 200, .3, sw=7))
    if "--clips" in sys.argv:         # 五张剪报卡一起出图，只看可读性
        for cid in ("CL02", "CL03", "CL04", "CL05"):
            lib.quote(cid, man[cid]["png_path"], man[cid]["width"])
    for i in range(3):
        ELS.append(im(f"mini{i}", 3640 + i * 290, 380))
    for i in range(2):
        a = 3640 + i * 290 + 236
        ELS.append(pen(hand_d([(a, 488), (a + 22, 478), (a + 52, 486)], seed=50 + i, amp=1, step=12) + f" M{a + 38:.1f} 472.0 L{a + 54:.1f} 487.0 L{a + 36:.1f} 500.0", 200, .3, color=WARM, sw=7))
    cam = [(0, 1066, cy(1.26), 1.26), (44, 1066, cy(1.26), 1.26)]
    move(44, 46, 2540, 1.14, 432)
    move(190, 193, 4170, 1.24)

fresh = hk.flush()
Z = zig(zpath, [(a, b, n, f) for a, b, n, f in acts])
Z["path"] = [dict(k, x=k["x"] + OX, y=k["y"] + OY) for k in Z["path"]]
Z["source"]["items"] = ITEMS
Z["holds"] = HOLDS
camera = [dict(t=round(t, 4), x=round(x + OX, 2), y=round(y + OY, 2), scale=round(s, 5), ease="linear") for t, x, y, s in cam]
camera = [k for i, k in enumerate(camera) if i == 0 or k["t"] > camera[i - 1]["t"]]
for n, s in dict(stamp_hit="episodes/12-grok-bot-advisors/assets/stamp_hit.wav", card_slide="episodes/12-grok-bot-advisors/assets/card_slide.wav", page_turn="episodes/12-grok-bot-advisors/assets/page_turn.wav",
                 card_place="episodes/12-grok-bot-advisors/assets/card_place.wav", bell="sfx/made/bell-ding.wav", graphPaper="episodes/12-grok-bot-advisors/assets/graphPaper.png").items():
    dst = OUT / f"{n}{Path(s).suffix}"
    if not dst.exists():
        shutil.copyfile(MEDIA / s, dst)
sfx = [(T["hit"], "stamp_hit", 1), (T["pop"], "card_slide", 1), (T["green"], "bell", .5), (T["flip"], "page_turn", 1), (T["slap"], "card_place", 1)]
layout = dict(version=1, canvas=dict(width=CW, height=CHH, color="paper", paper=dict(src=PRE + "graphPaper.png", tile=dict(width=1440, height=960))), decor=decor,
              stations=[dict(id="desk", region=dict(x=OX, y=OY, width=5000, height=900), elements=ELS)])
route = dict(version=1, duration=DUR, frame=dict(width=1920, height=1080), camera=dict(keys=camera), zig=Z,
             audio=[dict(src=f"episodes/{SLUG}/narration/voice-master.wav", at=0.0, end=DUR, **{"from": 0.0})], sfx=[dict(src=f"{PRE}{n}.wav", at=t, volume=v) for t, n, v in sfx])
sfx_out = route["sfx"]
words = json.loads((EP / "data/captions.json").read_text())
# 只改断行：不留孤字，一句一屏不拆语义；词和时间原样
BREAKS = {"The student fixes": (5, 2, 3, 4), "Why is GPT-6.3": (7, 3), "Picture our auto-grading": (4, 3, 8, 4)}


def split_captions(sents, until=1e9):
    """改断行后按两行一屏切开。"""
    for s in sents:
        ws = [w for l in s["lines"] for w in l]
        for head, cuts in BREAKS.items():
            if " ".join(w["text"] for w in ws).startswith(head):
                assert sum(cuts) == len(ws), (head, len(ws))
                s["lines"] = [ws[sum(cuts[:i]):sum(cuts[:i + 1])] for i in range(len(cuts))]
    return [dict(start=l[0][0]["start"], end=l[-1][-1]["end"], lines=l) for s in sents for l in [s["lines"][j:j + 2] for j in range(0, len(s["lines"]), 2)] if l[-1][-1]["end"] <= until]


words["sentences"] = split_captions(words["sentences"], DUR)

D = Path(os.environ.get("RAYCHUI_TMP", "/Volumes/MySSD/80-Runtime/tmp")) / "ep16-preview" if PREVIEW else EP / "data/sample"
if __name__ != "__main__":      # film.py 导入时只取对象，不写小样数据
    D = hk.WORK / "sample-unused"
D.mkdir(parents=True, exist_ok=True)
for n, o in (("layout", layout), ("route", route), ("words", words)):
    (D / f"{n}.json").write_text(json.dumps(o, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
root = EP / "data/assets"
(root / "episodes").mkdir(parents=True, exist_ok=True)
link = root / "episodes" / SLUG
if not link.is_symlink():
    link.symlink_to(MEDIA / "episodes" / SLUG)
print(json.dumps(dict(out=str(D), duration=DUR, html=len(hk.JOBS), fresh=fresh, elements=len(ELS), dash=json.dumps(layout).count('"dash"'))))
