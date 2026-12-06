"""第 06 步布局与路线的生成工具（#11 返工：内容沿路铺开，小炸边走边讲，镜头一直跟着动）。

期目录的 layout.json、route.json 是正式数据；本文件和 build06.py 只是排路线时用的工具：
build06.py 写站点、条带、每一步走到哪、每块内容在哪个词显现，本文件把它们算成两份 JSON，并做一遍自查。
之后的修改（第 08 步换内容、整轨改动后重对）直接改 JSON，不必回到这里。

约定（画布像素，脚底为小炸位置）：
- 条带 Strip：一排内容沿一条地面线（floor）铺开。小炸朝前走一小步，内容在他刚走过的地方（身后）显现，
  他回身指着讲；所以已显现的内容总在身后，往前走不会挡住它。条带从左往右（dirn=+1，内容在小炸左边）
  或从右往左（dirn=-1，内容在小炸右边）。
- 栏 Col：条带上的一栏内容，宽 w；栏右（或左）边留 CLEAR 给小炸站。栏内按带高分上下格。
  带高：地面线以上 120–715（停住时屏幕纵向约 35–515，字幕带以上）。
- 站位取景：每个站位（小炸停住的位置）有固定取景 F：小炸脚底在屏幕 (u, FEET)，缩放 s。
  回访停回第一次站过的站位，到达那一刻镜头正好是 F（预演报告据此核对回访一致）。
- 镜头：到达站位时是 F；站着讲时缓推向当前讲的那块内容（平移和缩放都限速，检查工具看作静止），
  每句至少有一次取景变化；走路时跟着小炸，缓起缓停。只有真要读的时刻（五秒首页、片尾一行）完全不动。
- 走回头路时从内容下方绕（dip），头顶低于内容下沿，不从内容前面穿过。上下坡不陡于 35°。
"""

import csv
import json
import math
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
EP = os.path.dirname(HERE)

SCREEN_W, SCREEN_H = 1280, 720
FPS = 60
FEET = 610  # 站位取景里脚底的屏幕高度
ZIG_H = 500
ZS = ZIG_H / 874  # 动作库精灵 644×874，脚点 (322, 849)
BODY_HALF_W = 0.3 * 644 * ZS  # 判断挡住内容用的身形：精灵框中间六成宽
HAIR_HALF_W = 1.45 * BODY_HALF_W  # 连头发、手臂的半宽
SPRITE = (-322 * ZS, -849 * ZS, (644 - 322) * ZS, (874 - 849) * ZS)
CLEAR = 150  # 站位到栏边的距离
BAND_TOP, BAND_BOT = 715, 120  # 带：地面线以上 120–715
MAX_SLOPE = math.tan(math.radians(36))
TAPE = (130, 572, 1150, 716)  # 最宽的三行字幕胶带（屏幕像素）

# 站着时的镜头漂移上限（平均值；缓起缓停的峰值约 1.5 倍，仍低于检查工具的静止线 30 像素/秒、每秒 2%）
DRIFT_PAN = 13.0  # 屏幕像素/秒
DRIFT_ZOOM = 0.011  # 每秒
PUSH_MAX = 1.08  # 站着缓推最多到站位缩放的 1.08 倍


def r3(v):
    return round(v + 1e-9, 3)


def ease_cubic(f):
    return 4 * f ** 3 if f < 0.5 else 1 - (-2 * f + 2) ** 3 / 2


def smooth(f):
    return f * f * (3 - 2 * f)


# ---------- 逐词时间 ----------
_words = list(csv.DictReader(open(os.path.join(EP, "逐词时间表.tsv"), encoding="utf-8"), delimiter="\t"))
SENTENCES = [(s["start"], s["end"]) for s in json.load(open(os.path.join(EP, "words.json"), encoding="utf-8"))["sentences"]]
END_VOICE = max(float(w["end"]) for w in _words)


def _norm(w):
    return re.sub(r"[“”\"'‘’(),.;:?!]+", "", w).lower()


def T(par, word, k=1, end=False):
    """段 par 里第 k 个 word 的起点（end=True 取止点）。"""
    hits = [w for w in _words if w["paragraph"] == par and _norm(w["word"]) == _norm(word)]
    if len(hits) < k:
        raise KeyError(f"{par} 里找不到第 {k} 个 {word!r}")
    return float(hits[k - 1]["end" if end else "start"])


def par_span(par):
    ws = [w for w in _words if w["paragraph"] == par]
    return float(ws[0]["start"]), float(ws[-1]["end"])


def speech_gaps(min_gap=0.5):
    out, spoken = [], 0.0
    for w in _words:
        s = float(w["start"])
        if s - spoken >= min_gap:
            out.append((spoken, s))
        spoken = max(spoken, float(w["end"]))
    return out


# ---------- 场景 ----------
class Scene:
    def __init__(self, duration):
        self.duration = duration
        self.titles = {}
        self.blocks = []
        self.items = []  # 小炸非走路动作
        self.path = []  # 小炸脚底关键帧
        self.walks = []
        self.frames = {}  # 站位 -> 取景 {u, s, feet}
        self.focus = []  # (t, rect) 站着讲时镜头缓推的目标
        self.holds = []  # (t0, t1) 镜头完全不动（真要读的时刻）
        self.pull = None  # (起, 止, 取景) 片尾拉远
        self.region_pad = 70
        self.pos = None
        self.floor = None  # 当前地面线（绕到内容下方时镜头少往下跟）

    def station(self, sid, title):
        self.titles[sid] = title

    # --- 小炸的路 ---
    def start(self, x, y, frame):
        self.pos = (x, y)
        self.floor = y
        self.path = [{"t": 0, "x": x, "y": y}]
        self.frames[(round(x, 1), round(y, 1))] = frame

    def frame_at(self, x, y):
        return self.frames[(round(x, 1), round(y, 1))]

    def walk(self, t0, t1, pts, frame=None, travel=None, floor=None, facing=None):
        """从当前位置沿折线 pts 走，t1 到达最后一点。各点时刻按横向距离分配（横向匀速）。
        frame：终点站位的取景（第一次到这里时必填，回访时可省略，省略就沿用第一次的）。
        travel：中途取景（上下坡时让离开或要去的那一站从侧面出画）{u, feet, at:(f0, f1)}。"""
        x0, y0 = self.pos
        pts = [(float(x), float(y)) for x, y in pts]
        allp = [(x0, y0)] + pts
        dx = [b[0] - a[0] for a, b in zip(allp, allp[1:])]
        sgn = 1 if sum(dx) > 0 else -1
        assert all(d * sgn > 0 for d in dx), f"走路折线横向要单调：{allp}"
        assert t1 > t0 + 0.3 and t0 >= self.path[-1]["t"] - 1e-6, f"走路时刻不对：{t0}–{t1}，上一关键帧 {self.path[-1]['t']}"
        total = abs(allp[-1][0] - allp[0][0])
        if t0 > self.path[-1]["t"] + 1e-6:
            self.path.append({"t": r3(t0), "x": x0, "y": y0})
        acc = 0.0
        for a, b in zip(allp, allp[1:]):
            acc += abs(b[0] - a[0])
            self.path.append({"t": r3(t0 + (t1 - t0) * acc / total), "x": round(b[0], 1), "y": round(b[1], 1)})
        dest = (round(pts[-1][0], 1), round(pts[-1][1], 1))
        if frame is not None:
            old = self.frames.get(dest)
            assert old is None or old == frame, f"站位 {dest} 的取景前后不一致：{old} / {frame}"
            self.frames[dest] = frame
        assert dest in self.frames, f"站位 {dest} 第一次到达时要给取景"
        self.walks.append({"t0": r3(t0), "t1": r3(t1), "pts": allp, "travel": travel,
                           "floor": floor if floor is not None else max(y0, pts[-1][1])})
        self.items.append({"action": "walk", "facing": facing or ("right" if sgn > 0 else "left"),
                           "start": r3(t0), "end": r3(t1), "pen": False})
        self.pos = dest
        self.floor = dest[1]

    def go(self, x, t1, frame=None, speed=300.0, t0=None, via=(), **kw):
        """沿当前地面线（或经过 via）走到 x，t1 到达。t0 省略时按横向速度 speed 倒推出发时刻。"""
        y = kw.pop("y", self.pos[1])
        pts = list(via) + [(x, y)]
        if t0 is None:
            t0 = t1 - abs(x - self.pos[0]) / speed
        self.walk(t0, t1, pts, frame=frame, **kw)

    def dip(self, x, t1, depth=420, speed=300.0, t0=None, frame=None, **kw):
        """沿地面线走到 x，中途降到内容下方（头顶低于内容下沿）再回来；坡不陡于 35°。"""
        x0, y0 = self.pos
        ramp = depth / math.tan(math.radians(35))
        sgn = 1 if x > x0 else -1
        assert abs(x - x0) > 2 * ramp + 40, f"绕下去的距离不够：{x0}→{x}（坡要 {2 * ramp:.0f}）"
        pts = [(x0 + sgn * ramp, y0 + depth), (x - sgn * ramp, y0 + depth), (x, y0)]
        if t0 is None:
            t0 = t1 - abs(x - x0) / speed
        self.walk(t0, t1, pts, frame=frame, floor=y0, **kw)

    # --- 内容 ---
    def block(self, bid, station, rect, label, note, at=None, until=None, color=None, z=None, wipe=False):
        x0, y0, x1, y1 = rect
        el = {"type": "placeholder", "id": bid, "label": label, "note": note,
              "x": round(x0), "y": round(y0), "width": round(x1 - x0), "height": round(y1 - y0)}
        if color:
            el["color"] = color
        if z is not None:
            el["z"] = z
        if at is not None:
            if wipe:
                el["wipe"] = {"keys": [{"t": r3(at), "v": 0}, {"t": r3(at + 0.7), "v": 1}]}
            else:
                el["opacity"] = {"keys": [{"t": r3(at), "v": 0}, {"t": r3(at + 0.4), "v": 1, "ease": "cubic"}]}
        b = {"station": station, "el": el, "abs": (round(x0), round(y0), round(x1), round(y1)),
             "at": at or 0.0, "until": until}
        self.blocks.append(b)
        return b

    def hide(self, bid, t):
        for b in self.blocks:
            if b["el"]["id"] == bid:
                b["until"] = t
                return
        raise KeyError(bid)

    def act(self, action, start, end, facing, pen=False):
        self.items.append({"action": action, "facing": facing, "start": r3(start), "end": r3(end), "pen": pen})

    def look(self, t, rect):
        """从 t 起，站着时镜头缓推向 rect。"""
        self.focus.append((t, rect))

    def hold(self, t0, t1):
        self.holds.append((t0, t1))


class Strip:
    """沿一条地面线铺开的一排内容。"""

    def __init__(self, sc, station, floor, x, dirn=1, s=0.8, u=None):
        self.sc, self.station, self.floor, self.dirn = sc, station, floor, dirn
        self.frame = {"u": u if u is not None else (930 if dirn > 0 else 350), "s": s, "feet": FEET}
        self.cursor = x

    def col(self, w):
        if self.dirn > 0:
            c = Col(self, self.cursor, self.cursor + w, self.cursor + w + CLEAR)
        else:
            c = Col(self, self.cursor - w, self.cursor, self.cursor - w - CLEAR)
        self.cursor = c.stand + self.dirn * CLEAR
        return c

    def skip(self, px):
        self.cursor += self.dirn * px


class Col:
    def __init__(self, strip, x0, x1, stand):
        self.strip, self.x0, self.x1, self.stand = strip, x0, x1, stand
        self.floor = strip.floor

    def rect(self, f0=0.0, f1=1.0, fx0=0.0, fx1=1.0):
        """栏内一格：纵向按带高的比例 f0–f1（0 是带顶），横向按栏宽的比例。"""
        top, bot = self.floor - BAND_TOP, self.floor - BAND_BOT
        h = bot - top
        w = self.x1 - self.x0
        return (self.x0 + fx0 * w, top + f0 * h, self.x0 + fx1 * w, top + f1 * h)

    SLOTS = {"full": (0.0, 1.0), "upper": (0.0, 0.47), "lower": (0.53, 1.0),
             "top3": (0.0, 0.31), "mid3": (0.345, 0.655), "bot3": (0.69, 1.0)}

    def slot(self, name, fx0=0.0, fx1=1.0):
        f0, f1 = self.SLOTS[name] if isinstance(name, str) else name
        return self.rect(f0, f1, fx0, fx1)


# ---------- 几何 ----------
def visible(cam, fx, fy):
    w, h = SCREEN_W / cam["scale"], SCREEN_H / cam["scale"]
    vx0, vy0 = cam["x"] - w / 2, cam["y"] - h / 2
    bx0, by0, bx1, by1 = fx + SPRITE[0], fy + SPRITE[1], fx + SPRITE[2], fy + SPRITE[3]
    ox = max(0, min(bx1, vx0 + w) - max(bx0, vx0))
    oy = max(0, min(by1, vy0 + h) - max(by0, vy0))
    return ox * oy / ((bx1 - bx0) * (by1 - by0))


def body_overlap(fx, fy, rect):
    x0, y0, x1, y1 = rect
    ox = max(0, min(fx + BODY_HALF_W, x1) - max(fx - BODY_HALF_W, x0))
    oy = max(0, min(fy, y1) - max(fy - ZIG_H, y0))
    return ox * oy / (2 * BODY_HALF_W * ZIG_H)


def canon(fr, x, y):
    s = fr["s"]
    return {"x": x + (640 - fr["u"]) / s, "y": y - (fr["feet"] - 360) / s, "scale": s}


def zig_in(cam, fx, fy, margin=24, feet_max=692):
    """小炸整个人在画面里：左右和头顶留 margin 屏幕像素，脚不低于屏幕 feet_max。"""
    s = cam["scale"]
    sx = lambda x: (x - cam["x"]) * s + 640
    sy = lambda y: (y - cam["y"]) * s + 360
    return (sx(fx - HAIR_HALF_W) >= margin and sx(fx + HAIR_HALF_W) <= SCREEN_W - margin
            and sy(fy - ZIG_H) >= margin and sy(fy) <= feet_max)


def drift_target(base, push, rect, fx, fy):
    """站着时缓推的目标取景：缩放到 base 的 push 倍，让 rect 整块在画面里、字幕带以上，小炸整个人在画内。"""
    floor = fy
    top_lim = min(floor - BAND_TOP - 22, rect[1] - 22) if rect else floor - BAND_TOP - 22
    s = base["scale"] * push
    if rect:
        # 推近的上限：带顶留在画面上缘以内，同时内容下沿在字幕带以上（两头都要顾到，推不了就不推）
        s = min(s, max(base["scale"], (SCREEN_H - 210) / (rect[3] - top_lim)))
    hw, hh = SCREEN_W / 2 / s, SCREEN_H / 2 / s
    m = 34 / s
    # 纵向：画面上缘不切过带里的卡片（停在带顶以上），脚不低于屏幕 690
    cy = top_lim + hh
    cy = max(cy, fy - (690 - 360) / s)
    if rect:
        cy = max(cy, rect[3] + 210 / s - hh)  # 内容下沿在字幕带以上
    # 横向：内容和小炸都在画内，取两者中点，夹到可行范围
    lo = [fx + HAIR_HALF_W + m - hw]
    hi = [fx - HAIR_HALF_W - m + hw]
    want = base["x"]
    if rect:
        lo.append(rect[2] + m - hw)
        hi.append(rect[0] - m + hw)
        want = 0.5 * base["x"] + 0.5 * ((rect[0] + rect[2]) / 2 * 0.55 + fx * 0.45)
    a, b = max(lo), min(hi)
    cx = min(max(want, a), b) if a <= b else (a + b) / 2
    return {"x": cx, "y": cy, "scale": s}


def step_toward(cur, tgt, dt):
    """从 cur 往 tgt 走一步，平移和缩放都限速。"""
    s_avg = (cur["scale"] + tgt["scale"]) / 2
    dx, dy = tgt["x"] - cur["x"], tgt["y"] - cur["y"]
    d = math.hypot(dx, dy) * s_avg
    k = 1.0 if d <= DRIFT_PAN * dt else DRIFT_PAN * dt / d
    lz = math.log(tgt["scale"] / cur["scale"])
    zmax = DRIFT_ZOOM * dt
    lz = max(-zmax, min(zmax, lz))
    return {"x": cur["x"] + dx * k, "y": cur["y"] + dy * k, "scale": cur["scale"] * math.exp(lz)}


def sample_path(path, t):
    if t <= path[0]["t"]:
        return path[0]["x"], path[0]["y"]
    for a, b in zip(path, path[1:]):
        if a["t"] <= t <= b["t"]:
            f = 0 if b["t"] == a["t"] else (t - a["t"]) / (b["t"] - a["t"])
            return a["x"] + (b["x"] - a["x"]) * f, a["y"] + (b["y"] - a["y"]) * f
    return path[-1]["x"], path[-1]["y"]


def sample_cam(cam, t):
    if t <= cam[0]["t"]:
        return {k: cam[0][k] for k in ["x", "y", "scale"]}
    for a, b in zip(cam, cam[1:]):
        if a["t"] <= t <= b["t"]:
            f = 0 if b["t"] == a["t"] else (t - a["t"]) / (b["t"] - a["t"])
            if b.get("ease") == "cubic":
                f = ease_cubic(f)
            return {k: a[k] + (b[k] - a[k]) * f for k in ["x", "y", "scale"]}
    return {k: cam[-1][k] for k in ["x", "y", "scale"]}


def stands_of(path, duration):
    """小炸脚底不动的时段 [(a, d, x, y)]（含开头和结尾）。"""
    pts = path + [{"t": duration, "x": path[-1]["x"], "y": path[-1]["y"]}]
    out = []
    for a, b in zip(pts, pts[1:]):
        if (a["x"], a["y"]) == (b["x"], b["y"]) and b["t"] > a["t"]:
            if out and abs(out[-1][1] - a["t"]) < 1e-9 and (out[-1][2], out[-1][3]) == (a["x"], a["y"]):
                out[-1] = (out[-1][0], b["t"], a["x"], a["y"])
            else:
                out.append((a["t"], b["t"], a["x"], a["y"]))
    if not out or out[0][0] > 0:
        out.insert(0, (0.0, 0.0, path[0]["x"], path[0]["y"]))
    return out


# ---------- 生成 ----------
def build_actions(sc):
    items = sorted(sc.items, key=lambda d: d["start"])
    for a, b in zip(items, items[1:]):
        if a["end"] > b["start"] + 1e-6:
            if a["action"] == "walk":
                assert b["action"] != "walk" and b["end"] - a["end"] >= 0.35, f"走路中途插了动作：{a} / {b}"
                b["start"] = a["end"]
                continue
            if b["action"] == "walk":
                a["end"] = b["start"]
                assert a["end"] - a["start"] >= 0.3, f"动作被走路截得太短：{a} / {b}"
                continue
            if b["start"] - a["start"] < 0.3:
                assert b["end"] - a["start"] >= 0.7, f"动作挤在一起：{a} / {b}"
                b["start"] = a["start"] + 0.3
            a["end"] = b["start"]
    acts, holds = [], []
    t, facing = 0.0, "right"
    for it in items:
        if it["start"] - t > 0.25:
            acts.append({"action": "talk", "facing": facing, "start": r3(t), "end": it["start"]})
        elif acts and it["start"] > t:
            acts[-1]["end"] = it["start"]
        st = 0.0 if not acts else it["start"]
        acts.append({"action": it["action"], "facing": it["facing"], "start": st, "end": it["end"]})
        if it["pen"]:
            holds.append({"item": "pen", "start": st, "end": it["end"]})
        t, facing = it["end"], it["facing"]
    if sc.duration - t > 0.05:
        acts.append({"action": "idle", "facing": facing, "start": r3(t), "end": r3(sc.duration)})
    for a, b in zip(acts, acts[1:]):
        b["start"] = a["end"]
    acts = [a for a in acts if a["end"] - a["start"] > 1e-6]
    return acts, holds


def build_camera(sc, path):
    cam = []

    def add(t, c, ease="cubic"):
        k = {"t": r3(t), "x": r3(c["x"]), "y": r3(c["y"]), "scale": round(c["scale"], 4)}
        if cam:
            assert k["t"] > cam[-1]["t"] + 1e-6, f"镜头关键帧倒序：{cam[-1]['t']} → {k['t']}"
            if ease:
                k["ease"] = ease
        cam.append(k)

    stands = stands_of(path, sc.duration)
    walks = sorted(sc.walks, key=lambda w: w["t0"])
    focus = sorted(sc.focus, key=lambda f: f[0])
    holds = sorted(sc.holds)
    pull_t = sc.pull[0] if sc.pull else sc.duration
    for i, (a, d, x, y) in enumerate(stands):
        fr = sc.frame_at(x, y)
        F = canon(fr, x, y)
        if i == 0:
            add(0, F, ease=None)
        else:
            add(a, F)
        d_eff = min(d, pull_t)
        # 站着讲：每 ≤2.4 秒一个关键帧，缓推向当前讲的那块内容；真要读的时刻（hold）完全不动
        hs = [h for h in holds if a - 1e-6 <= h[0] < d_eff]
        evs = [r3(f[0] + 0.25) for f in focus if a - 0.01 <= f[0] < d_eff - 0.4]
        grid, tt = [], a + 2.4
        while tt < d_eff - 0.6:
            grid.append(r3(tt))
            tt += 2.4
        cand = sorted(set(q for q in evs + grid if a + 0.5 < q < d_eff - 0.35))
        cand = [q for q in cand if not any(h[0] - 0.5 < q < h[1] + 0.5 for h in hs)]
        merged = []
        for q in cand:
            if merged and q - merged[-1] < 0.9:
                continue
            merged.append(q)
        bounds = sorted({r3(h[0]) for h in hs} | {r3(min(h[1], d_eff)) for h in hs})
        pts = sorted(set(merged) | set(bounds))
        if d_eff - a > 0.6 and (not pts or pts[-1] < d_eff - 1e-6):
            pts.append(r3(d_eff))
        cur = dict(F)
        prev_t = a
        rect = None
        for q in pts:
            if any(abs(q - min(h[1], d_eff)) < 1e-6 for h in hs):
                add(q, cur)  # 读图结束：与读图开始那一帧完全相同
                prev_t = q
                continue
            hit = [f for f in focus if a - 0.01 <= f[0] <= q - 0.2]
            if hit:
                rect = hit[-1][1]
            push = min(PUSH_MAX, 1 + 0.012 * (q - a))
            tgt = drift_target(F, push, rect, x, y)
            c = step_toward(cur, tgt, q - prev_t)
            moved = math.hypot(c["x"] - cur["x"], c["y"] - cur["y"]) * c["scale"] + abs(math.log(c["scale"] / cur["scale"])) * 600
            if moved < 3.0 * (q - prev_t):
                # 已经到了目标：横向轻轻漂一点，镜头不停
                wiggle = 1 if (int(q * 10) // 7) % 2 == 0 else -1
                c = {"x": cur["x"] + wiggle * 5.0 * (q - prev_t) / cur["scale"], "y": cur["y"], "scale": cur["scale"]}
            if not zig_in(c, x, y) and zig_in(cur, x, y):
                c = step_toward(cur, F, q - prev_t)
            add(q, c, ease=None)  # 缓移匀速：不超过检查工具的“静止”速度，不被当成一次推镜
            cur, prev_t = c, q
        # 走到下一站位
        if i + 1 < len(stands):
            na, nd, nx, ny = stands[i + 1]
            w = next((w for w in walks if abs(w["t0"] - d) < 1e-3), None)
            assert w is not None, f"{d} 秒离开站位却找不到走路段"
            NF = canon(sc.frame_at(nx, ny), nx, ny)
            T0, T1 = d, na
            dur = T1 - T0
            if dur <= 2.4 and abs(ny - y) < 1 and not w["travel"] and abs(w["floor"] - y) < 1 and len(w["pts"]) == 2:
                continue  # 短步：到达时那一帧 cubic 就够
            o0 = (cur["x"] - x, cur["y"] - y)
            o1 = (NF["x"] - nx, NF["y"] - ny)
            s0, s1 = cur["scale"], NF["scale"]
            tr = w["travel"]
            n = max(2, int(dur / 0.25))
            for j in range(1, n):
                f = j / n
                g = smooth(f)
                ax, ay = sample_path(path, T0 + g * dur)
                if tr:
                    f0, f1 = tr.get("at", (0.3, 0.7))
                    s_t = tr.get("s", (s0 + s1) / 2)
                    ot = ((640 - tr["u"]) / s_t, (360 - tr["feet"]) / s_t)
                    if f < f0:
                        k = smooth(f / f0)
                        ox, oy = o0[0] + (ot[0] - o0[0]) * k, o0[1] + (ot[1] - o0[1]) * k
                        sc_ = s0 + (s_t - s0) * k
                    elif f <= f1:
                        ox, oy, sc_ = ot[0], ot[1], s_t
                    else:
                        k = smooth((f - f1) / (1 - f1))
                        ox, oy = ot[0] + (o1[0] - ot[0]) * k, ot[1] + (o1[1] - ot[1]) * k
                        sc_ = s_t + (s1 - s_t) * k
                else:
                    ox, oy = o0[0] + (o1[0] - o0[0]) * g, o0[1] + (o1[1] - o0[1]) * g
                    sc_ = s0 + (s1 - s0) * g
                cy = ay + oy
                below = ay - w["floor"]
                if below > 0:
                    cy -= min(below, 80 / sc_)
                add(T0 + f * dur, {"x": ax + ox, "y": cy, "scale": sc_}, ease="linear")
    if sc.pull:
        # 片尾拉远：按对数缩放，小炸在屏幕上的位置从当前位置平滑移到全景里他该在的位置，全程不出画
        t0, t1, tgt = sc.pull
        cur = cam[-1]
        zx, zy = sample_path(path, t0)
        sx0, sy0 = 640 + (zx - cur["x"]) * cur["scale"], 360 + (zy - cur["y"]) * cur["scale"]
        sx1, sy1 = 640 + (zx - tgt["x"]) * tgt["scale"], 360 + (zy - tgt["y"]) * tgt["scale"]
        l0, l1 = math.log(cur["scale"]), math.log(tgt["scale"])
        n = max(2, int((t1 - t0) / 0.2))
        for j in range(1, n + 1):
            g = smooth(j / n)
            s_ = math.exp(l0 + (l1 - l0) * g)
            sx, sy = sx0 + (sx1 - sx0) * g, sy0 + (sy1 - sy0) * g
            c = tgt if j == n else {"x": zx - (sx - 640) / s_, "y": zy - (sy - 360) / s_, "scale": s_}
            add(t0 + (t1 - t0) * j / n, c, ease="linear")
    return cam


def build(sc: Scene):
    acts, pen = build_actions(sc)
    path = sc.path
    if sc.duration > path[-1]["t"]:
        path = path + [{"t": r3(sc.duration), "x": path[-1]["x"], "y": path[-1]["y"]}]
    cam = build_camera(sc, path)

    regions = {}
    stands = stands_of(path, sc.duration)
    boxes = {}
    for sid in sc.titles:
        xs, ys = [], []
        for b in sc.blocks:
            if b["station"] == sid:
                xs += [b["abs"][0], b["abs"][2]]
                ys += [b["abs"][1], b["abs"][3]]
        assert xs, f"站点 {sid} 没有内容"
        p = sc.region_pad
        boxes[sid] = (min(xs) - p, min(ys) - p, max(xs) + p, max(ys) + p)

    def owner(x, y):
        # 站位归离它最近的那一站内容（同一排、横向 400 以内）；不随区域扩大而连锁吸进去
        best = None
        for sid, (cx0, cy0, cx1, cy1) in boxes.items():
            if not (cx0 - 400 <= x <= cx1 + 400 and cy0 <= y <= cy1 + BAND_BOT + 60):
                continue
            d = max(cx0 - x, 0, x - cx1)
            if best is None or d < best[0]:
                best = (d, sid)
        return best and best[1]

    for sid, (x0, y0, x1, y1) in boxes.items():
        for (a, d, x, y) in stands:
            if d - a < 0.5 or owner(x, y) != sid:
                continue
            x0, x1 = min(x0, x - 200), max(x1, x + 200)
            y1 = max(y1, y + 30)
        regions[sid] = (x0, y0, x1, y1)
    allx = [r[0] for r in regions.values()] + [r[2] for r in regions.values()]
    ally = [r[1] for r in regions.values()] + [r[3] for r in regions.values()]
    assert min(allx) >= 300 and min(ally) >= 300, f"画布左上要留边：{min(allx)}, {min(ally)}"
    cw = int(math.ceil((max(allx) + 300) / 100) * 100)
    ch = int(math.ceil((max(ally) + 300) / 100) * 100)

    layout = {
        "version": 1,
        "canvas": {"width": cw, "height": ch, "color": "paper",
                   "paper": {"src": "reference/v11/assets/paper/lab-notes-canvas.png"}},
        "decor": [],
        "stations": [],
    }
    for sid, title in sc.titles.items():
        x0, y0, x1, y1 = regions[sid]
        reg = {"x": round(x0), "y": round(y0), "width": round(x1 - x0), "height": round(y1 - y0)}
        els = []
        for b in sc.blocks:
            if b["station"] != sid:
                continue
            el = json.loads(json.dumps(b["el"]))
            u = b["until"]
            if u is not None:
                el["show"] = [{"from": r3(b["at"]), "to": r3(u)}] if b["at"] else [{"to": r3(u)}]
                if u - 0.35 > (b["at"] or 0.0) + 0.5:
                    # 收起时 0.35 秒淡出，不在一帧之内消失（检查工具第 1 条把大块内容的突然消失算成画面突变）
                    f0 = u - 0.35
                    keys = [k for k in el.get("opacity", {}).get("keys", []) if k["t"] < f0 - 1e-6]
                    el["opacity"] = {"keys": keys + [{"t": r3(f0), "v": 1}, {"t": r3(u), "v": 0, "ease": "cubic"}]}
            elif b["at"]:
                el["show"] = [{"from": r3(b["at"])}]
            el["x"] -= reg["x"]
            el["y"] -= reg["y"]
            els.append(el)
        layout["stations"].append({"id": sid, "title": title, "region": reg, "elements": els})
    route = {
        "version": 1,
        "duration": r3(sc.duration),
        "camera": {"keys": cam},
        "zig": {
            "height": ZIG_H,
            "path": path,
            "actions": acts,
            "holds": pen,
            "source": {"kind": "library", "items": {"pen": {"src": "reference/v11/assets/props/pen.png", "dx": -14, "dy": -18,
                                                             "width": 92, "rotate": -8, "transformOrigin": "14% 55%"}}},
        },
        "audio": [{"src": "episodes/01-page-three/narration/full-final-paced.wav"}],
    }
    return layout, route


# ---------- 运动指标（与预演报告“镜头与小炸的运动”一节同一算法） ----------
def motion(route, t0=0.0, t1=None):
    keys = route["camera"]["keys"]
    t1 = route["duration"] if t1 is None else t1
    n = int(round((t1 - t0) * FPS))
    cams = [sample_cam(keys, t0 + i / FPS) for i in range(n + 1)]
    cls = []
    for a, b in zip(cams, cams[1:]):
        mv = math.hypot(b["x"] - a["x"], b["y"] - a["y"]) * (a["scale"] + b["scale"]) / 2
        zm = abs(math.log(b["scale"] / a["scale"]))
        if mv < 1e-6 and zm < 1e-6:
            cls.append(0)
        elif mv * FPS < 30 and zm * FPS < 0.02:
            cls.append(1)
        else:
            cls.append(2)
    runs, cur = [], None
    for i, c in enumerate(cls):
        if c == 0 and cur is None:
            cur = i
        elif c != 0 and cur is not None:
            runs.append((t0 + cur / FPS, t0 + i / FPS))
            cur = None
    if cur is not None:
        runs.append((t0 + cur / FPS, t0 + len(cls) / FPS))
    st = [(max(a, t0), min(d, t1), x, y) for a, d, x, y in stands_of(route["zig"]["path"], route["duration"]) if d > t0 and a < t1 and d > a]
    share = [cls.count(k) / len(cls) for k in range(3)]
    return share, runs, st


def selfcheck(sc, layout, route):
    """自查：步速与坡度、走路挡住内容、停顿时小炸可见、显现时的动作和取景、字幕带、区域与内容重叠、站立时长、运动。"""
    probs, notes = [], []
    acts, path, cam = route["zig"]["actions"], route["zig"]["path"], route["camera"]["keys"]
    shown = lambda b, t: b["at"] <= t and (b["until"] is None or t < b["until"])
    for w in sorted(sc.walks, key=lambda d: d["t0"]):
        pts = w["pts"]
        hx = abs(pts[-1][0] - pts[0][0])
        v = hx / (w["t1"] - w["t0"])
        diag = any(abs(b[1] - a[1]) > 1 for a, b in zip(pts, pts[1:]))
        lo = 210 if diag else 205
        if not lo <= v <= 410:
            probs.append(f"走 {w['t0']:.2f}–{w['t1']:.2f} 横向 {v:.0f} px/s 超出 {lo}–410")
        for a, b in zip(pts, pts[1:]):
            if abs(b[0] - a[0]) > 1 and abs(b[1] - a[1]) / abs(b[0] - a[0]) > MAX_SLOPE + 1e-6:
                probs.append(f"走 {w['t0']:.2f}–{w['t1']:.2f} 有一段坡 {math.degrees(math.atan(abs(b[1] - a[1]) / abs(b[0] - a[0]))):.0f}° 太陡")
        worst, when = 0.0, None
        t = w["t0"]
        while t <= w["t1"]:
            x, y = sample_path(path, t)
            for b in sc.blocks:
                if shown(b, t):
                    o = body_overlap(x, y, b["abs"])
                    if o > worst:
                        worst, when = o, (t, b["el"]["id"])
            t += 0.05
        if worst > 0.01:
            probs.append(f"走 {w['t0']:.2f}–{w['t1']:.2f}：{when[0]:.2f} 秒身子挡住 {when[1]}（身形的 {worst:.0%}）")
    # 站着时不挡内容
    for a, d, x, y in stands_of(path, sc.duration):
        for b in sc.blocks:
            if b["at"] < d and (b["until"] is None or b["until"] > a) and body_overlap(x, y, b["abs"]) > 0.0:
                probs.append(f"{a:.2f}–{d:.2f} 站在 ({x:.0f}, {y:.0f}) 挡住 {b['el']['id']}")
        if d - a > 10.0 + 1e-6 and a < END_VOICE:
            probs.append(f"{a:.2f}–{d:.2f} 原地站 {d - a:.1f} 秒，超过 10 秒")
    for a, b in speech_gaps():
        for t in [a + 0.05, (a + b) / 2, b - 0.05]:
            x, y = sample_path(path, t)
            v = visible(sample_cam(cam, t), x, y)
            if v < 0.6:
                probs.append(f"停顿 {a:.2f}–{b:.2f}，{t:.2f} 秒小炸可见 {v:.0%}")
    for b in sc.blocks:
        at = b["at"]
        if not at:
            continue
        act = next((x for x in acts if x["start"] <= at < x["end"]), None)
        if act is None or act["action"] in ("idle", "talk", "think", "walk"):
            probs.append(f"{b['el']['id']} 在 {at:.2f} 显现时小炸在 {act['action'] if act else '无动作'}")
        c = sample_cam(cam, at + 0.9)
        w, h = SCREEN_W / c["scale"], SCREEN_H / c["scale"]
        x0, y0, x1, y1 = b["abs"]
        vis = max(0, min(x1, c["x"] + w / 2) - max(x0, c["x"] - w / 2)) * max(0, min(y1, c["y"] + h / 2 - 200 / c["scale"]) - max(y0, c["y"] - h / 2))
        if vis < 0.85 * (x1 - x0) * (y1 - y0):
            probs.append(f"{b['el']['id']} 在 {at:.2f} 显现后不完整在取景内（字幕带以上）：{vis / ((x1 - x0) * (y1 - y0)):.0%}")
    # 字幕胶带下不能有站点内容（检查工具第 7 条，v11 全片为 0）。按最宽的三行胶带算，偏严。
    tape_area = (TAPE[2] - TAPE[0]) * (TAPE[3] - TAPE[1])
    hits, t = [], 0.0
    while t <= END_VOICE:
        c = sample_cam(cam, t)
        s_ = c["scale"]
        area, who = 0.0, None
        for b in sc.blocks:
            if shown(b, t):
                x0, y0, x1, y1 = b["abs"]
                sx0, sx1 = (x0 - c["x"]) * s_ + 640, (x1 - c["x"]) * s_ + 640
                sy0, sy1 = (y0 - c["y"]) * s_ + 360, (y1 - c["y"]) * s_ + 360
                o = max(0, min(sx1, TAPE[2]) - max(sx0, TAPE[0])) * max(0, min(sy1, TAPE[3]) - max(sy0, TAPE[1]))
                if o > 0:
                    area += o
                    who = b["el"]["id"]
        if area > 0.005 * tape_area:
            hits.append((t, area / tape_area, who))
        t += 0.05
    runs = []
    for hh in hits:
        if runs and hh[0] - runs[-1][-1][0] <= 0.06:
            runs[-1].append(hh)
        else:
            runs.append([hh])
    for r in runs:
        if r[-1][0] - r[0][0] >= 0.1:
            worst = max(r, key=lambda q: q[1])
            probs.append(f"{r[0][0]:.2f}–{r[-1][0]:.2f} 字幕带下有站点内容：最多 {worst[1]:.1%}（{worst[2]}）")
    # 镜头关键帧里小炸整个人在画内（站着时）
    for a, d, x, y in stands_of(path, sc.duration):
        for k in cam:
            if a <= k["t"] <= min(d, END_VOICE) and not zig_in(k, x, y, margin=8, feet_max=712):
                probs.append(f"{k['t']:.2f} 镜头关键帧把站在 ({x:.0f}, {y:.0f}) 的小炸切出画面")
                break
    regs = {s["id"]: s["region"] for s in layout["stations"]}
    ids = list(regs)
    for i, a in enumerate(ids):
        for bb in ids[i + 1:]:
            ra, rb = regs[a], regs[bb]
            if ra["x"] < rb["x"] + rb["width"] and rb["x"] < ra["x"] + ra["width"] and ra["y"] < rb["y"] + rb["height"] and rb["y"] < ra["y"] + ra["height"]:
                probs.append(f"站点 {a} 与 {bb} 区域重叠")
    for i, a in enumerate(sc.blocks):
        for b in sc.blocks[i + 1:]:
            if a["el"].get("z") is not None or b["el"].get("z") is not None:
                continue
            ax0, ay0, ax1, ay1 = a["abs"]
            bx0, by0, bx1, by1 = b["abs"]
            if ax0 < bx1 - 2 and bx0 < ax1 - 2 and ay0 < by1 - 2 and by0 < ay1 - 2:
                ta = (a["at"], a["until"] or 1e9)
                tb = (b["at"], b["until"] or 1e9)
                if ta[0] < tb[1] and tb[0] < ta[1]:
                    probs.append(f"{a['el']['id']} 与 {b['el']['id']} 重叠")
    # 每句话里至少有一次走动或取景变化
    for s0, s1 in SENTENCES:
        moved = any(w["t0"] < s1 and w["t1"] > s0 for w in sc.walks)
        keyed = any(s0 - 0.05 <= k["t"] <= s1 + 0.05 for k in cam)
        if not (moved or keyed):
            notes.append(f"{s0:.2f}–{s1:.2f} 这句话里镜头和小炸都没有变化")
    return probs, notes


def motion_summary(route, t0=0.0, t1=None):
    share, runs, st = motion(route, t0, t1)
    lr = max(runs, key=lambda r: r[1] - r[0]) if runs else None
    ls = max(st, key=lambda r: r[1] - r[0])
    return share, runs, lr, ls, st
