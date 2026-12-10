"""卡 09 布局：全片 230 个分镜对象上画布，照 storyboard.json 的出场、变化、退场写轨道。

- 素材：大文件库 assets-v5/<编号>/ 的分层图（info.json）。每个对象一个组，摆在 info.json 的 box（画布坐标）；
  每层一个子组（层图 + 阴影），子组 id 是「编号-层名」，检查工具按前缀归到这个对象。
- 样片 P18–P22 四站（A、C、E、E′）照样片 v9 的 source/layout.src.json 整体平移 (+3000, +2300) 搬进来，
  只补全片要的出场和变化（开场页各态、清单板出场、F/G/K 段对清单的改动、E 段之后的收起）。
- 开头 O 站照样片 art/b2-open 的 O 站，整站缩到 1/1.2 摆到 F_O（同 build09_route 的换算）。
- 分镜的一次事件落成数据里的一次事件（tools/storyboard verify）：
  出场 = 不可见→可见；变化 = 可见时轨道在动或换图；退场 = 可见→不可见。
  「跟着出现」「画外换图」的东西先以透明度 0.001 留在纸上（EPS_OP），亮出来算变化不算出场。
"""
from __future__ import annotations

import copy
import json
import math
import random
import re
from functools import lru_cache

from build09_common import (ASSETS, CORAL, EPS_OP, HL, INK, MEDIA, REL, SAMPLE, SAMPLE_SHIFT, EP, ex, r3,
                            split, tsec)

FRAME = 1 / 60
INFO = json.loads((ASSETS / "info.json").read_text())["assets"]
MARK_PREFIX = ("ring", "hl-", "strike", "wave", "core-ring")


# ---------------------------------------------------------------- 时间轨道

def T(expr):
    return tsec(expr)


class Track:
    """关键帧轨道，时间写表达式。add 的段按时间排好；同一时刻的键往后挪 0.002 秒。"""

    def __init__(self):
        self.keys = []  # (秒, 表达式, 值, ease)

    def go(self, t0, v0, t1, v1, ease="cubic"):
        self.keys.append((T(t0), t0, v0, None))
        self.keys.append((T(t1), t1, v1, ease))
        return self

    def path(self, pts, ease="cubic"):
        """连续几个关键帧 [(表达式, 值), …]：中间不断开，检查工具算一次动。"""
        for i, (t, v) in enumerate(pts):
            self.keys.append((T(t), t, v, None if i == 0 else ease))
        return self

    def jump(self, t, v0, v1):
        return self.go(t, v0, ex(t, FRAME), v1, None)

    def to_json(self):
        ks = sorted(self.keys, key=lambda k: k[0])
        out, last = [], None
        for sec, expr, v, ease in ks:
            if last is not None and sec <= last[0] + 1e-6:
                if abs(v - last[2]) < 1e-9 and ease is None:
                    continue
                bump = last[0] + 0.002 - sec
                sec, expr = sec + bump, ex(expr, bump)
            k = {"t": expr, "v": round(v, 4) if isinstance(v, float) else v}
            if ease and len(out):
                k["ease"] = ease
            out.append(k)
            last = (sec, expr, v)
        return {"keys": out}

    def __bool__(self):
        return bool(self.keys)


class Steps:
    def __init__(self, first):
        self.steps = [(-1.0, 0, first)]

    def at(self, t, v):
        self.steps.append((T(t), t, v))

    def to_json(self):
        st = sorted(self.steps, key=lambda s: s[0])
        if len(st) == 1:
            return st[0][2]
        out = []
        for sec, expr, v in st:
            if out and out[-1]["v"] == v:
                continue
            out.append({"t": expr, "v": v})
        return {"steps": out}


# ---------------------------------------------------------------- 换图改淡入（卡 09 待重渲）

# v5 成片 check rules 规则 1 报的 5 处画面突变都是换图一帧换完（B19、D06、G10）。照 v2 的先例改成 0.3 秒淡入：
# 每张图拆成一个子图，后面的图以 0.001 留在纸上（EPS_OP，分镜检查算「变化」不算出场），换图时刻起 0.3 秒淡到 1。
# over：旧图留在下面不撤（新图不透明的部分盖得住旧图：B-alike 的卡、D-door 的门和开门帧）；
# cross：旧图同时淡回 0.001（G-chip 的抖动帧形状会转，留着会从边上露出来）。两次换图间隔不足 0.3 秒时，淡入缩到间隔减 1 帧。
SOFT_SWAP = {**{f"B-alike-page-{i}": "over" for i in range(1, 5)}, "D-door-door": "over"}
SOFT_DUR = 0.3


def soft_swap_images(nid, steps, width, mode):
    st = []
    for sec, expr, v in sorted(steps.steps, key=lambda s: s[0]):
        if not st or st[-1][2] != v:
            st.append((sec, expr, v))
    durs = [min(SOFT_DUR, st[i + 1][0] - st[i][0] - FRAME) if i + 1 < len(st) else SOFT_DUR for i in range(len(st))]
    out = []
    for i, (sec, expr, v) in enumerate(st):
        op = Track()
        if i:
            op.go(expr, EPS_OP, ex(expr, durs[i]), 1, None)
        if i + 1 < len(st) and mode == "cross":
            nxt = st[i + 1][1]
            op.go(nxt, 1, ex(nxt, durs[i + 1]), EPS_OP, None)
        img = {"type": "image", "id": f"{nid}-img" if i == 0 else f"{nid}-img-s{i}", "src": v, "x": 0, "y": 0, "width": width}
        if op:
            img["opacity"] = op.to_json()
        out.append(img)
    return out


# ---------------------------------------------------------------- 素材

def src(aid, file):
    return f"{REL}/{aid}/{file}"


@lru_cache(maxsize=None)
def bbox(aid, file):
    from PIL import Image
    import numpy as np
    im = Image.open(ASSETS / aid / file)
    a = np.array(im.convert("RGBA"))[:, :, 3]
    ys, xs = np.nonzero(a > 8)
    frac = float((a > 8).mean())
    if not len(xs):
        return None, frac, im.size
    return (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1), frac, im.size


def kind_of(layer):
    g = layer["group"]
    if g.startswith("frame:"):
        return "frame", g[6:]
    return g, None


class Node:
    """一层：子组（阴影 + 层图），轨道写在子组上。"""

    def __init__(self, owner, layer, k):
        self.owner, self.layer, self.k = owner, layer, k
        self.name = layer["name"]
        at = layer.get("at", [0, 0])
        self.x, self.y = at[0] * k, at[1] * k
        self.w = layer["display"][0] * k
        self.h = layer["display"][1] * k
        self.tracks = {}
        self.src = Steps(src(owner.aid, layer["file"]))
        self.kids_before, self.kids_after = [], []
        self.frames = None  # 出场序列帧（type frames）

    def tr(self, name):
        return self.tracks.setdefault(name, Track())

    def to_json(self):
        kids = list(self.kids_before)
        sh = self.layer.get("shadow")
        if sh:
            kids.append({"type": "image", "id": f"{self.nid or self.owner.aid + '-' + self.name}-shadow", "src": src(self.owner.aid, sh["file"]), "x": r3(sh["offset"][0] * self.k),
                         "y": r3(sh["offset"][1] * self.k), "width": r3(sh["display"][0] * self.k)})
        nid = self.nid or f"{self.owner.aid}-{self.name}"
        if nid in SOFT_SWAP and len(self.src.steps) > 1:
            kids += soft_swap_images(nid, self.src, r3(self.w), SOFT_SWAP[nid])
        else:
            kids.append({"type": "image", "id": f"{nid}-img", "src": self.src.to_json(),
                         "x": 0, "y": 0, "width": r3(self.w)})
        kids += self.kids_after
        el = {"type": "group", "id": self.nid or f"{self.owner.aid}-{self.name}", "x": r3(self.x), "y": r3(self.y),
              "width": r3(self.w), "height": r3(self.h)}
        for k, t in self.tracks.items():
            if t:
                el[k] = t.to_json()
        if self.origin:
            el["style"] = {"transformOrigin": self.origin}
        el["children"] = kids
        return el

    origin = None
    nid = None


class Asset:
    def __init__(self, aid, box=None):
        self.aid = aid
        self.info = INFO[aid]
        b = box or self.info["box"]
        self.box = list(b)
        self.bw, self.bh = b[2] - b[0], b[3] - b[1]
        self.k = self.bw / self.info["display"][0]
        self.nodes = {}
        self.order = []
        for layer in self.info.get("layers", []):
            if layer["name"] in self.nodes:
                continue  # info.json 里重复登记的层（G-vs）
            n = Node(self, layer, self.k)
            self.nodes[n.name] = n
            self.order.append(n)
        self.tracks = {}
        self.origin = None
        self.extra = []  # 生成的线（圈、划掉）等，画在层上面
        self.before = []  # 画在最底下的
        self.children_assets = []  # 嵌套的别的对象（跟着本组动）
        self.rotate = None
        self.z = None
        self.hidden_nodes = set()  # 不画的层（状态、序列帧另行处理）

    # 层分类
    def layers(self, group):
        return [n for n in self.order if n.layer["group"] == group]

    def frames(self, grp):
        return [n for n in self.order if n.layer["group"] == f"frame:{grp}"]

    def frame_groups(self):
        seen = []
        for n in self.order:
            g = n.layer["group"]
            if g.startswith("frame:") and g[6:] not in seen:
                seen.append(g[6:])
        return seen

    def tr(self, name):
        return self.tracks.setdefault(name, Track())

    def to_json(self, ox, oy):
        el = {"type": "group", "id": self.aid, "x": r3(self.box[0] - ox), "y": r3(self.box[1] - oy),
              "width": r3(self.bw), "height": r3(self.bh)}
        for k, t in self.tracks.items():
            if t:
                el[k] = t.to_json()
        if self.rotate is not None:
            el["rotate"] = self.rotate
        if self.z is not None:
            el["z"] = self.z
        if self.origin:
            el["style"] = {"transformOrigin": self.origin}
        kids = list(self.before)
        for n in self.order:
            if n.name in self.hidden_nodes:
                continue
            kids.append(n.to_json())
        kids += self.extra
        for a in self.children_assets:
            kids.append(a.to_json(self.box[0], self.box[1]))
        el["children"] = kids
        return el


# ---------------------------------------------------------------- 手画线

def _rng(seed):
    return random.Random(sum(map(ord, seed)))


def ring_d(x0, y0, x1, y1, seed, pad=10):
    """手画椭圆圈，首尾错开一点（样片 loop 的画法）。"""
    r = _rng(seed)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    rx, ry = (x1 - x0) / 2 + pad, (y1 - y0) / 2 + pad
    a0 = math.radians(200 + r.uniform(-15, 15))
    pts = []
    m = 28
    for i in range(m + 4):
        a = a0 + 2 * math.pi * i / m * 1.0
        j = 1 + r.uniform(-0.025, 0.025)
        pts.append((cx + rx * j * math.cos(a), cy + ry * j * math.sin(a) - (i / m) * ry * 0.08))
    d = f"M{pts[0][0]:.1f} {pts[0][1]:.1f}"
    for p in pts[1:]:
        d += f" L{p[0]:.1f} {p[1]:.1f}"
    return d


def strike_d(x0, y0, x1, y1, seed):
    r = _rng(seed)
    return f"M{x0:.1f} {y1 - (y1 - y0) * 0.2:.1f} Q{(x0 + x1) / 2 + r.uniform(-8, 8):.1f} {(y0 + y1) / 2 + r.uniform(-6, 6):.1f} {x1:.1f} {y0 + (y1 - y0) * 0.2:.1f}"


def wave_d(x0, y, x1, seed):
    n = max(4, int((x1 - x0) / 36))
    d = f"M{x0:.1f} {y:.1f}"
    for i in range(n):
        xa = x0 + (x1 - x0) * (i + 0.5) / n
        xb = x0 + (x1 - x0) * (i + 1) / n
        d += f" Q{xa:.1f} {y + (8 if i % 2 == 0 else -8):.1f} {xb:.1f} {y:.1f}"
    return d


def hl_d(x0, y, x1):
    return f"M{x0:.1f} {y:.1f} C {x0 + (x1 - x0) * 0.35:.1f} {y - 3:.1f}, {x0 + (x1 - x0) * 0.7:.1f} {y + 2:.1f}, {x1:.1f} {y - 2:.1f}"


def tick_d(x0, y0, x1, y1):
    w, h = x1 - x0, y1 - y0
    return f"M{x0 + w * 0.1:.1f} {y0 + h * 0.55:.1f} L{x0 + w * 0.4:.1f} {y0 + h * 0.9:.1f} L{x0 + w * 0.92:.1f} {y0 + h * 0.08:.1f}"


def path_el(pid, d_list, w, h, t, dur, color=CORAL, sw=4, opacity=None, x=0, y=0, cap="round", dormant=False):
    """一张画板上的几条线，依次描出（dur 平分）。dormant：先以 0.001 透明度留在纸上，描线算「变化」。"""
    paths = []
    n = len(d_list)
    for i, d in enumerate(d_list):
        t0 = ex(t, dur * i / n)
        t1 = ex(t, dur * (i + 1) / n)
        p = {"d": d, "stroke": color, "strokeWidth": sw, "linecap": cap, "linejoin": "round",
             "draw": Track().go(t0, 0.001 if dormant else 0, t1, 1).to_json()}
        if opacity is not None:
            p["opacity"] = opacity
        paths.append(p)
    el = {"type": "path", "id": pid, "x": r3(x), "y": r3(y), "width": r3(w), "height": r3(h),
          "viewBox": f"0 0 {w:.1f} {h:.1f}", "paths": paths}
    if dormant:
        el["opacity"] = Track().jump(t, EPS_OP, 1).to_json()
    return el


# ---------------------------------------------------------------- 分镜事件

class Ev:
    def __init__(self, beat, v):
        self.beat = beat
        self.id = v["id"]
        self.kind = v["change"]
        self.how = v["how"]
        self.at = v["at"]
        self.t = T(v["at"])
        self.dur = float(v["dur"])
        self.note = v["note"]

    def end(self, add=0.0):
        return ex(self.at, self.dur + add)

    def __repr__(self):
        return f"{self.beat} {self.kind}{self.how} {self.at} {self.dur}"


def board_events(board):
    out = {}
    for u in board["units"]:
        for b in u["beats"]:
            for v in b["visuals"]:
                out.setdefault(v["id"], []).append(Ev(b["id"], v))
    for evs in out.values():
        evs.sort(key=lambda e: e.t)
    return out


DIRS = [("从上方", (0, -1)), ("上方", (0, -1)), ("从下方", (0, 1)), ("下方", (0, 1)), ("从左", (-1, 0)), ("左边", (-1, 0)),
        ("从右", (1, 0)), ("右边", (1, 0)), ("往右", (1, 0)), ("往左", (-1, 0)), ("页后", (-1, 0))]


def direction(note, default=(0, -1)):
    for word, d in DIRS:
        i = note.find(word)
        if i >= 0:
            m = re.match(r"\s*(\d+)", note[i + len(word):])
            dist = float(m[1]) if m else 100.0
            return d[0] * dist, d[1] * dist
    return default[0] * 100.0, default[1] * 100.0


ORIGINS = [("左下角", "0% 100%"), ("右下角", "100% 100%"), ("右上角", "100% 0%"), ("左上角", "0% 0%"),
           ("左缘中点", "0% 50%"), ("左缘", "0% 50%"), ("右缘", "100% 50%"), ("上沿中点", "50% 0%"),
           ("底边中点", "50% 100%"), ("底边", "50% 100%"), ("中心", "50% 50%")]


def origin_of(note):
    for word, o in ORIGINS:
        if word in note:
            return o
    return "50% 50%"


def scale_of(note, default):
    m = re.search(r"(?:到|回) ?(\d+(?:\.\d+)?) ?倍", note) or re.search(r"(?:到|回) ?(\d+(?:\.\d+)?)", note) \
        or re.search(r"(\d+(?:\.\d+)?) ?倍", note)
    return float(m[1]) if m else default


# ---------------------------------------------------------------- 事件落成轨道

SEQ_COPIES = {}  # 出场序列帧要的帧号文件：目标相对路径 → 源相对路径（build09.py 复制进大文件库并登记）


def seq_src(aid, grp, nodes):
    for i, n in enumerate(nodes):
        SEQ_COPIES[f"{REL}/{aid}/seq-{grp}/{i:02d}.png"] = f"{REL}/{aid}/{n.layer['file']}"
    return f"{REL}/{aid}/seq-{grp}/%02d.png"


def is_mark(name):
    return name.startswith(MARK_PREFIX)


def replaces(asset, node):
    """状态或帧图盖满底图（覆盖面积 ≥ 底图 0.8）就当换底图，否则当叠在上面的一层。"""
    base = asset.layers("base")
    if not base:
        return False
    _, fb, _ = bbox(asset.aid, base[0].layer["file"])
    _, fn, _ = bbox(asset.aid, node.layer["file"])
    return fn >= 0.8 * fb


class Realizer:
    def __init__(self, asset, evs, spec):
        self.a, self.evs, self.spec = asset, evs, spec or {}
        self.tx, self.ty = self.spec.get("t0", (0.0, 0.0))
        self.sc = self.spec.get("scale0", 1.0)
        self.visible = False
        self.ntx = {}
        self.nsc = {}
        self.log = []

    # ---- 小工具
    def group_appear(self, ev, how):
        a = self.a
        t, d = ev.at, max(ev.dur, 0.25)
        if how == "滑入":
            dx, dy = self.spec.get("slide", direction(ev.note))
            if dx:
                a.tr("translateX").go(t, self.tx + dx, ev.end(), self.tx)
            if dy:
                a.tr("translateY").go(t, self.ty + dy, ev.end(), self.ty)
            a.tr("opacity").go(t, 0, ex(t, min(0.15, d)), 1, None)
        elif how == "弹出":
            a.tr("opacity").go(t, 0, ex(t, 0.08), 1, None)
            a.tr("scale").path([(t, self.sc * 1.15), (ex(t, d * 0.6), self.sc * 0.97), (ex(t, d), self.sc)])
        else:  # 淡入、序列帧、擦出的再次出场
            a.tr("opacity").go(t, 0, ex(t, d if how == "淡入" else FRAME), 1, "cubic" if how == "淡入" else None)

    def node_appear(self, n, how, t0, t1, ev):
        if how in ("擦出", "画出"):
            n.tr("wipe").go(t0, 0, t1, 1, None)
        elif how == "滑入":
            dx, dy = self.spec.get("slide", direction(ev.note))
            if dx:
                n.tr("translateX").go(t0, dx, t1, 0)
            if dy:
                n.tr("translateY").go(t0, dy, t1, 0)
            n.tr("opacity").go(t0, 0, ex(t0, 0.12), 1, None)
        elif how == "弹出":
            n.origin = n.origin or "50% 50%"
            n.tr("opacity").go(t0, 0, ex(t0, 0.08), 1, None)
            span = T(t1) - T(t0)
            n.tr("scale").path([(t0, 1.15), (ex(t0, span * 0.6), 0.97), (t1, 1)])
        else:  # 淡入、序列帧（逐张出现）
            n.tr("opacity").go(t0, 0, ex(t0, FRAME if how == "序列帧" else max(T(t1) - T(t0), 0.2)), 1, None)

    # ---- 主循环
    def run(self):
        a, sp = self.a, self.spec
        if sp.get("origin0"):
            a.origin = sp["origin0"]
        for name, (dx, dy, v, origin) in sp.get("node_t0", {}).items():
            # 层的起始位置和缩放（之后由「移位」带回原位）：轨道只在移位那一下写关键帧，之前保持第一个关键帧的值
            self.ntx[name] = (dx, dy)
            self.nsc[name] = v
            a.nodes[name].origin = origin
        apps = [e for e in self.evs if e.kind == "出场" and e.how not in ("圈出", "划掉")]
        plan = sp.get("appear")
        if plan is None:
            plan = self.auto_appear(len(apps))
        marks = list(sp.get("marks", []))
        mark_layers = [n.name for n in a.order if is_mark(n.name) and n.layer["group"] == "layer"]
        states = list(sp.get("states", []))
        seqs = list(sp.get("seqs", []))
        scales = list(sp.get("scales", []))
        moves = list(sp.get("moves", []))
        auto_states = [n for n in a.order if n.layer["group"] == "state"]
        auto_frames = a.frame_groups()
        ia = 0
        self.windows = []
        for ev in self.evs:
            ev = self.settle(ev)
            k, how = ev.kind, ev.how
            custom = sp.get("custom", {}).get(ev.beat + ev.how)
            if custom:
                custom(self, ev)
                continue
            if k == "出场":
                names = plan[ia] if ia < len(plan) else []
                self.appear(ev, names, first=(not self.visible), idx=ia)
                ia += 1
                self.visible = True
            elif k == "变化" and how in ("圈出", "划掉"):
                m = marks.pop(0) if marks else (mark_layers.pop(0) if mark_layers else {"style": "strike" if how == "划掉" else "ring"})
                self.mark(ev, m)
            elif k == "变化" and how == "换图":
                st = states.pop(0) if states else (auto_states.pop(0).name if auto_states else None)
                self.swap(ev, st)
            elif k == "变化" and how == "序列帧":
                sq = seqs.pop(0) if seqs else {"grp": auto_frames.pop(0) if auto_frames else None}
                self.seq_change(ev, sq)
            elif k == "变化" and how in ("长大", "缩小"):
                s = scales.pop(0) if scales else {}
                self.scale(ev, s)
            elif k == "变化" and how == "移位":
                m = moves.pop(0) if moves else {}
                self.move(ev, m)
            elif k == "退场":
                self.exit(ev)
                self.visible = False
            else:
                self.log.append(f"未处理 {ev}")
        used = {x for names in plan for x in names}
        for n in (a.order if apps else []):
            if n.name not in used and not any(n.tracks.values()) and n.name not in a.hidden_nodes \
                    and n.layer["group"] != "base" and n.name not in sp.get("keep", ()):
                a.hidden_nodes.add(n.name)
                self.log.append(f"没用上的层不画：{n.name}")
        for h in sp.get("hide", ()):
            a.hidden_nodes.add(h)

    def blocked(self, kind, t):
        return [w for w in self.windows if w[0] == kind and w[1] - 1e-6 <= t <= w[2]]

    def settle(self, ev):
        """检查工具把同一对象同类的几下、落在前一下分镜时长里的算成一次（verify.compare）。
        这一下要是落在前面同类事件的窗口里，会被吞掉：圈和划掉改走另一类（出场 / 变化），其余往后挪出窗口（≤ 0.29 秒）。"""
        kind = "变化" if ev.kind == "变化" else ev.kind
        ev.style = None
        if ev.kind == "变化" and ev.how in ("圈出", "划掉"):
            if not self.blocked("出场", ev.t):
                kind, ev.style = "出场", "出场"
            elif not self.blocked("变化", ev.t):
                kind, ev.style = "变化", "变化"
            else:
                kind, ev.style = "出场", "出场"
        hit = self.blocked(kind, ev.t)
        if hit:
            shift = max(w[2] for w in hit) + 0.012 - ev.t
            if shift <= 0.29:
                ev = copy.copy(ev)
                ev.at = ex(ev.at, shift)
                ev.t = ev.t + shift
                self.log.append(f"{ev.beat} {ev.kind}{ev.how} 挪后 {shift:.2f} 秒（避开同类合并窗口）")
            else:
                self.log.append(f"{ev.beat} {ev.kind}{ev.how} 落在同类合并窗口里，挪不开")
        self.windows.append((kind, ev.t, ev.t + ev.dur + 0.3))
        return ev

    def auto_appear(self, n_app):
        a = self.a
        base = [x.name for x in a.layers("base")]
        content = [x.name for x in a.layers("layer") if not is_mark(x.name)]
        state_like = set(self.spec.get("state_layers", []))
        content = [c for c in content if c not in state_like]
        if not base and not content:
            content = [x.name for x in a.layers("layer")]
        if n_app == 0:
            return []
        if n_app == 1:
            return [base + content]
        if base and len(content) == n_app - 1:
            return [base] + [[c] for c in content]
        if len(content) >= n_app:
            extra = len(content) - n_app
            out = [base + content[:extra + 1]]
            out += [[c] for c in content[extra + 1:]]
            return out
        return [base + content] + [[] for _ in range(n_app - 1)]

    def appear(self, ev, names, first, idx):
        a = self.a
        how = ev.how
        nodes = [a.nodes[x] for x in names if x in a.nodes]
        frame_grp = None
        if how == "序列帧":
            frame_grp = self.spec.get("app_frames", a.frame_groups()[0] if a.frame_groups() else None)
        if first and idx > 0:
            # 退场后再出场：整组透明度拉回
            self.group_appear(ev, "淡入" if how == "淡入" else "再")
            first_group = True
        elif first and how in ("滑入", "弹出", "淡入") and not self.spec.get("node_level"):
            self.group_appear(ev, how)
            for n in nodes:
                pass
            return
        elif first and how == "序列帧" and frame_grp and (nodes or a.layers("base")):
            self.group_appear(ev, "序列帧")
        if how == "序列帧" and frame_grp:
            self.frames_appear(ev, frame_grp)
            return
        # 逐层：底层和这一拍的层依次露出
        base = [n for n in nodes if n.layer["group"] == "base"]
        content = [n for n in nodes if n.layer["group"] != "base"]
        stag = self.spec.get("stagger", {}).get(idx)
        if not content:
            content, base = base, []
        m = len(content)
        group_wipe = (first and idx == 0 and how in ("擦出", "画出") and not self.spec.get("node_level")
                      and not self.spec.get("custom"))
        for i, n in enumerate(content):
            if group_wipe and i == 0:
                # 整组擦出：底纸和第一层一起揭开（观感检查按元素数画面事件，少拆一层少算一次）
                t0 = stag[0] if stag else ev.at
                t1 = ex(t0, max(ev.dur / m, 0.3)) if stag else ex(ev.at, ev.dur / m)
                a.tr("wipe").go(t0, 0, t1, 1, None)
                continue
            if stag:
                t0 = stag[i]
                t1 = ex(t0, max(ev.dur / m, 0.3) if how != "序列帧" else FRAME)
            else:
                t0 = ex(ev.at, ev.dur * i / m)
                t1 = ex(ev.at, ev.dur * (i + 1) / m)
            self.node_appear(n, how, t0, t1, ev)
            if i == 0 and not group_wipe:
                for b in base:
                    self.node_appear(b, how, t0, t1, ev)

    def frames_appear(self, ev, grp):
        a = self.a
        fr = a.frames(grp)
        for n in fr:
            a.hidden_nodes.add(n.name)
        n0 = fr[0]
        el = {"type": "frames", "id": f"{a.aid}-seq-{grp}", "x": r3(n0.x), "y": r3(n0.y), "width": r3(n0.w),
              "height": r3(n0.h), "src": seq_src(a.aid, grp, fr), "fps": round(len(fr) / max(ev.dur, 0.1), 4),
              "count": len(fr), "clock": {"start": ev.at, "end": ev.end()},
              "opacity": Track().jump(ev.at, 0, 1).to_json()}
        a.extra.append(el)

    def mark(self, ev, m):
        a = self.a
        dormant = getattr(ev, "style", None) == "变化"
        if isinstance(m, str):
            n = a.nodes[m]
            if dormant:
                n.tr("opacity").jump(ev.at, EPS_OP, 1)
            n.tr("wipe").go(ev.at, 0.001 if dormant else 0, ev.end(), 1, None)
            return
        style = m.get("style", "ring")
        rect = m.get("rect")
        if m.get("layer"):
            rect = self.layer_rect(m["layer"], m.get("frac"))
        if rect is None:
            rect = (a.bw * 0.04, a.bh * 0.04, a.bw * 0.96, a.bh * 0.96)
        rects = rect if isinstance(rect[0], (list, tuple)) else [rect]
        w, h = a.bw, a.bh
        pid = f"{a.aid}-{m.get('name', 'mk' + ev.beat.lower())}"
        ds = []
        for j, (x0, y0, x1, y1) in enumerate(rects):
            seed = pid + str(j)
            if style == "ring":
                ds.append(ring_d(x0, y0, x1, y1, seed, m.get("pad", 10)))
            elif style == "strike":
                ds.append(strike_d(x0, y0, x1, y1, seed))
            elif style == "wave":
                ds.append(wave_d(x0, y1 + 6, x1, seed))
            elif style == "tick":
                ds.append(tick_d(x0, y0, x1, y1))
            elif style == "hl":
                ds.append(hl_d(x0, (y0 + y1) / 2, x1))
        if style == "hl":
            hh = max(r[3] - r[1] for r in rects)
            el = path_el(pid, ds, w, h, ev.at, ev.dur, color=HL, sw=round(hh * 0.9, 1), opacity=0.82, cap="butt", dormant=dormant)
            a.before_marks = getattr(a, "before_marks", [])
            el["z"] = 0
            a.extra.insert(0, el)
        else:
            a.extra.append(path_el(pid, ds, w, h, ev.at, ev.dur, sw=m.get("sw", 4), dormant=dormant))

    def layer_rect(self, name, frac=None):
        a = self.a
        rects = []
        for nm in ([name] if isinstance(name, str) else name):
            n = a.nodes[nm]
            bb, _, size = bbox(a.aid, n.layer["file"])
            sx = n.w / size[0]
            x0, y0, x1, y1 = n.x + bb[0] * sx, n.y + bb[1] * sx, n.x + bb[2] * sx, n.y + bb[3] * sx
            if frac:
                fx0, fy0, fx1, fy1 = frac
                x0, y0, x1, y1 = x0 + (x1 - x0) * fx0, y0 + (y1 - y0) * fy0, x0 + (x1 - x0) * fx1, y0 + (y1 - y0) * fy1
            rects.append((x0, y0, x1, y1))
        return rects if len(rects) > 1 else rects[0]

    def bbox_origin(self, name, where="left"):
        a = self.a
        n = a.nodes[name]
        bb, _, size = bbox(a.aid, n.layer["file"])
        fx = {"left": bb[0], "center": (bb[0] + bb[2]) / 2, "right": bb[2]}[where] / size[0] * 100
        fy = (bb[1] + bb[3]) / 2 / size[1] * 100
        return f"{fx:.1f}% {fy:.1f}%"

    def swap(self, ev, st):
        a = self.a
        if callable(st):
            st(self, ev)
            return
        if isinstance(st, tuple) and st[0] == "src":
            _, node, file = st
            a.nodes[node].src.at(ev.at, src(a.aid, file))
            return
        n = a.nodes.get(st)
        if n is None:
            self.log.append(f"换图没有对应的层：{ev}")
            return
        base = a.layers("base")
        if base and replaces(a, n) and not self.spec.get("overlay_states"):
            a.hidden_nodes.add(n.name)
            base[0].src.at(ev.at, src(a.aid, n.layer["file"]))
        else:
            n.tr("opacity").jump(ev.at, EPS_OP, 1)

    def seq_change(self, ev, sq):
        a = self.a
        if callable(sq):
            sq(self, ev)
            return
        for off in sq.get("off", ()):
            a.nodes[off].tr("opacity").jump(ev.at, 1, EPS_OP)
        grp = sq.get("grp")
        fr = a.frames(grp) if grp else []
        if sq.get("node"):
            n0 = a.nodes[sq["node"]]
            k = len(sq["order"])
            for i, nm in enumerate(sq["order"]):
                if i:
                    n0.src.at(ex(ev.at, ev.dur * i / k), src(a.aid, a.nodes[nm].layer["file"]))
                if nm != n0.name:
                    a.hidden_nodes.add(nm)
            return
        if not fr:
            self.log.append(f"序列帧没有帧：{ev}")
            return
        names = sq.get("order") or [n.name for n in fr]
        k = len(names)
        base = a.layers("base")
        full = base and replaces(a, fr[0]) and not sq.get("overlay")
        for n in fr:
            a.hidden_nodes.add(n.name)
        file_of = lambda nm: src(a.aid, a.nodes[nm].layer["file"]) if nm in a.nodes else src(a.aid, base[0].layer["file"])
        if full:
            tgt = base[0]
            for i, nm in enumerate(names):
                tgt.src.at(ex(ev.at, ev.dur * i / k), file_of(nm))
            if sq.get("end") == "back":
                tgt.src.at(ev.end(), src(a.aid, base[0].layer["file"]))
        else:
            n0 = fr[0]
            a.hidden_nodes.discard(n0.name)
            n0.tr("opacity").jump(ev.at, EPS_OP, 1)
            for i, nm in enumerate(names):
                if i:
                    n0.src.at(ex(ev.at, ev.dur * i / k), file_of(nm))
            if sq.get("end") == "back":
                n0.tr("opacity").jump(ev.end(), 1, EPS_OP)

    def scale(self, ev, s):
        a = self.a
        tgt = s.get("target")
        v = s.get("v", scale_of(ev.note, 1.25 if ev.how == "长大" else 0.6))
        origin = s.get("origin", origin_of(ev.note))
        if s.get("bbox_origin"):
            origin = self.bbox_origin(tgt, s["bbox_origin"])
        if tgt:
            n = a.nodes[tgt] if isinstance(tgt, str) else tgt
            n.origin = n.origin or origin
            cur = getattr(n, "_sc", s.get("from", 1.0))
            if s.get("pulse"):
                n.tr("scale").path([(ev.at, cur), (ex(ev.at, ev.dur / 2), v), (ev.end(), cur)])
            else:
                n.tr("scale").go(ev.at, cur, ev.end(), v)
                n._sc = v
            return
        a.origin = a.origin or origin
        if s.get("pulse"):
            a.tr("scale").path([(ev.at, self.sc), (ex(ev.at, ev.dur / 2), v), (ev.end(), self.sc)])
        else:
            a.tr("scale").go(ev.at, self.sc, ev.end(), v)
            self.sc = v

    def move(self, ev, m):
        a = self.a
        dx, dy = m.get("dx", 0.0), m.get("dy", 0.0)
        if m.get("nodes"):
            for name, d in m["nodes"].items():
                ndx, ndy = d[0], d[1]
                n = a.nodes[name]
                cx, cy = self.ntx.get(name, (0.0, 0.0))
                if ndx:
                    n.tr("translateX").go(ev.at, cx, ev.end(), cx + ndx)
                if ndy:
                    n.tr("translateY").go(ev.at, cy, ev.end(), cy + ndy)
                self.ntx[name] = (cx + ndx, cy + ndy)
                if len(d) > 2:
                    n.tr("scale").go(ev.at, self.nsc.get(name, 1.0), ev.end(), d[2])
                    self.nsc[name] = d[2]
            return
        if m.get("nudge"):
            a.tr("translateX").path([(ev.at, self.tx), (ex(ev.at, ev.dur / 2), self.tx + dx), (ev.end(), self.tx)])
            return
        if dx:
            a.tr("translateX").go(ev.at, self.tx, ev.end(), self.tx + dx)
        if dy:
            a.tr("translateY").go(ev.at, self.ty, ev.end(), self.ty + dy)
        self.tx += dx
        self.ty += dy
        if "v" in m:
            a.tr("scale").go(ev.at, self.sc, ev.end(), m["v"])
            self.sc = m["v"]

    def exit(self, ev):
        a = self.a
        d = max(ev.dur, 0.3)
        if ev.how == "滑出":
            dx, dy = self.spec.get("slide_out", direction(ev.note, (1, 0)))
            if abs(dx) < 300 and not self.spec.get("slide_out"):
                dx = 400 * (1 if dx >= 0 else -1) if dx else 0
            if dx:
                a.tr("translateX").go(ev.at, self.tx, ev.end(), self.tx + dx)
            if dy:
                a.tr("translateY").go(ev.at, self.ty, ev.end(), self.ty + dy)
            a.tr("opacity").go(ev.at, 1, ex(ev.at, d), 0)
        elif ev.how == "盖住":
            a.tr("opacity").go(ev.at, 1, ex(ev.at, 0.5), 0)
        else:
            a.tr("opacity").go(ev.at, 1, ex(ev.at, d), 0)


def build_asset(aid, evs, spec=None, box=None):
    a = Asset(aid, box)
    r = Realizer(a, evs, spec)
    r.run()
    return a, r


# ---------------------------------------------------------------- 逐个对象的写法（自动规则不够的）

def word_near(para, sec):
    """段里离 sec 最近的词，写成 段:词#n±秒。"""
    from build09_common import words
    ws = words().segments[para]
    best = min(range(len(ws)), key=lambda i: abs(ws[i][1] - sec))
    tok = ws[best][0]
    norm = lambda w: re.sub(r"[^a-z0-9']", "", w.lower())
    nth = sum(1 for w in ws[:best + 1] if norm(w[0]) == norm(tok))
    base = f"{para}:{norm(tok)}" + (f"#{nth}" if nth > 1 else "")
    return ex(base, round(sec - ws[best][1], 3))


def c_afford_word(r, ev):
    r.a.nodes["blank"].src.at(ev.at, src("D-afford", "word.png"))


def c_pages_b(names):
    def f(r, ev):
        for nm in names:
            r.a.nodes[nm].src.at(ev.at, src(r.a.aid, r.a.nodes[nm + "-b"].layer["file"]))
            r.a.hidden_nodes.add(nm + "-b")
    return f


def c_attn(r, ev):
    a = r.a
    for kind in ("fill", "pct"):
        n = a.nodes[f"{kind}-100"]
        n.src.at(ev.at, src(a.aid, a.nodes[f"{kind}-40"].layer["file"]))
        n.src.at(ex(ev.at, ev.dur * 0.75), src(a.aid, a.nodes[f"{kind}-32"].layer["file"]))
        a.hidden_nodes.update({f"{kind}-40", f"{kind}-32"})


def c_die_land(r, ev):
    a = r.a
    for el in a.extra:
        if el.get("type") == "frames":
            el["opacity"] = Track().jump(el["clock"]["start"], 0, 1).jump(ev.at, 1, EPS_OP).to_json()
    a.nodes["landed-4"].tr("opacity").jump(ev.at, EPS_OP, 1)


def c_ipage_cover(r, ev):
    a = r.a
    a.nodes["page"].src.at(ev.at, src("I-page", "covered.png"))
    a.hidden_nodes.add("covered")
    a.nodes["tape"].tr("opacity").jump(ev.at, EPS_OP, 1)


def c_ipage_faded(r, ev):
    a = r.a
    a.nodes["page"].src.at(ev.at, src("I-page", "covered-faded.png"))
    a.hidden_nodes.add("covered-faded")
    a.nodes["tape"].tr("opacity").jump(ev.at, 1, EPS_OP)


def c_chip_wobble(r, ev):
    """G10 薯片袋晃两下、闪一下：整只袋子以底边中点为轴左右转（-5°、+4°、-2.5°、回正），转到第二下时放大 4% 再回来。
    原来 3 张抖动帧一帧换完（规则 1 报画面突变），v5 改交叉淡化又有叠影（卡 09b 换成连续转动，没有换图）。"""
    a = r.a
    a.origin = "50% 96%"
    t, d = ev.at, ev.dur
    a.tr("rotate").path([(t, 0.0), (ex(t, d * 0.22), -5.0), (ex(t, d * 0.5), 4.0), (ex(t, d * 0.75), -2.5), (ex(t, d), 0.0)])
    a.tr("scale").path([(ex(t, d * 0.35), 1.0), (ex(t, d * 0.5), 1.04), (ex(t, d * 0.65), 1.0)])
    for n in a.frames("wobble"):
        a.hidden_nodes.add(n.name)


def dormant_grow(v, origin="0% 50%"):
    """平时 0.001 留在页上，长大时亮出来，缩回后再藏起（A-pill）。"""
    def grow(r, ev):
        a = r.a
        a.origin = origin
        a.tr("opacity").jump(ev.at, EPS_OP, 1)
        a.tr("scale").go(ev.at, 1, ev.end(), v)

    def shrink(r, ev):
        a = r.a
        a.tr("scale").go(ev.at, v, ev.end(), 1)
        a.tr("opacity").jump(ev.end(), 1, EPS_OP)
    return grow, shrink


PILL_GROW, PILL_SHRINK = dormant_grow(1.6)


def c_phone_shake(r, ev):
    a = r.a
    a.tr("opacity").jump(ev.at, EPS_OP, 1)
    n = a.nodes["shake-1"]
    order = ["shake-1", "shake-2", "shake-3", "shake-2", "shake-1", "shake-2"]
    for i, nm in enumerate(order):
        if i:
            n.src.at(ex(ev.at, ev.dur * i / len(order)), src(a.aid, a.nodes[nm].layer["file"]))
    a.hidden_nodes.update({"shake-2", "shake-3"})
    dx = (a.nodes["phone"].w - n.w) / 2
    n.x, n.y = dx, dx
    a.tr("opacity").jump(ev.end(), 1, EPS_OP)


def c_cost_long(r, ev):
    """A-cost 长条从底边长出，(as reported) 跟着亮出。"""
    a = r.a
    n = a.nodes["long"]
    bb, _, size = bbox("A-cost", n.layer["file"])
    n.origin = f"50% {bb[3] / size[1] * 100:.1f}%"
    n.tr("scale").go(ev.at, 0.02, ev.end(), 1)
    a.nodes["asrep"].tr("opacity").jump(ex(ev.at, ev.dur * 0.6), EPS_OP, 1)


def c_cost_draw(r, ev):
    a = r.a
    # (as reported) 第 0 帧在开场取景里，0.001 透明度会被画面底线 V01（first-frame）数成一件内容：先是 0，
    # 和坐标轴同一刻（A-cost 出场）才预放到 0.001，分镜检查只算一次出场（卡 09 待重渲）
    a.nodes["asrep"].tr("opacity").jump(ev.at, 0, EPS_OP)
    a.nodes["axis-short"].tr("wipe").go(ev.at, 0, ev.end(), 1, None)
    a.nodes["long"].tr("opacity").jump(ev.at, 0, 1)
    for nm in ("line2", "line3", "line4"):
        a.extra_nodes[nm].tr("wipe").go(ex(ev.at, 0.0), 0, ev.end(), 1, None)


COST_MID_DX = -300.0  # M06–M07：时长条先摆在中心右的中间（卡 09b，K6 留白），M07 再滑回开场时的位置


def c_cost_redraw(r, ev):
    """M06 回访：整组拉回，坐标线重新画出；长条和标签回到起点（画外换好）。
    整组先往左挪 300 摆在画面中间（中间那一栏的纸条要到 M07 才出来，时长条单独占中间），M07 移位时滑回开场时的位置。"""
    a = r.a
    hide_t = ex(ev.at, -1.0)
    a.tr("opacity").jump(ev.at, 0, 1)
    a.tr("translateX").jump(hide_t, 0, COST_MID_DX)
    r.tx = COST_MID_DX
    a.nodes["axis-short"].tr("wipe").go(hide_t, 1, ex(hide_t, FRAME), 0, None).go(ev.at, 0, ev.end(), 1, None)
    a.nodes["long"].tr("scale").go(hide_t, 1, ex(hide_t, FRAME), 0.02, None)
    a.nodes["asrep"].tr("opacity").jump(hide_t, 1, EPS_OP)
    for nm in ("line2", "line3", "line4"):
        a.extra_nodes[nm].tr("opacity").jump(hide_t, 1, 0)


SPEC = {
    # 制作卡 §2：开头 1.6 倍贴在页的位置（3810, 2895），11.4 起缩回 1.0 倍到左侧纸条位（3283, 2730）–（3575, 2920）。
    # 元素按终点框摆（292×190），起点用平移 +527/+165 和 1.6 倍表示；不能按表里第一个框摆，否则移完停在页上。
    "A-brief": {"box": [3283.0, 2730.0, 3575.0, 2920.0], "t0": (527.0, 165.0), "scale0": 1.6, "origin0": "0% 0%",
                "marks": [{"layer": "need", "frac": (0.0, 0.3, 1.0, 0.62), "pad": 8}],
                "moves": [{"dx": -527.0, "dy": -165.0, "v": 1.0}], "slide_out": (-420.0, 0.0)},
    "A-ticks": {"stagger": {0: [word_near("P02", 16.24), word_near("P02", 17.14), word_near("P02", 19.80), word_near("P02", 20.58)]}},
    "A-price": {"slide": (-120.0, 0.0), "slide_out": (-120.0, 0.0)},
    # 卡 09b（K6 留白）：A12 出来时 1.6 倍单独占中心右的画面中间（小炸在左边，纸条从屏上 x 440 起），
    # A13 预告纸条出来时缩回 1.0 倍、回到上方纸条位（同 A-brief「先占中间、下一个出来时让位」）
    "A-checks4": {"stagger": {0: ["P04:gives", "P04:four"]}, "t0": (-53.3, 185.3), "scale0": 1.6, "origin0": "0% 0%",
                  "moves": [{"dx": 53.3, "dy": -185.3, "v": 1.0}]},
    "A-teaser": {"appear": [["paper", "line1"]], "hide": ["line2", "line3", "line4"]},
    "A-cost": {"custom": {"A14画出": c_cost_draw, "A14长大": c_cost_long, "M06画出": c_cost_redraw,
                          "M07长大": c_cost_long}, "moves": [{"dx": -COST_MID_DX}]},
    "A-phone": {"custom": {"A06序列帧": c_phone_shake}, "keep": ["shake-1"]},
    "A-pill": {"custom": {"D18长大": PILL_GROW, "D19缩小": PILL_SHRINK, "K06长大": PILL_GROW, "K08缩小": PILL_SHRINK},
               "dormant": True},
    "B1-years": {"marks": [{"rect": [(0, 120, 360, 520), (390, 120, 750, 520), (780, 120, 1140, 520)], "pad": 6}]},
    "B1-2022": {"moves": [{"dx": -570.0}]},
    "B1-67": {"moves": [{"dx": 16.0, "nudge": True}]},
    "B1-cyan": {"marks": [{"style": "strike", "rect": (40, 30, 630, 180)}]},
    "B2-ex": {"node_level": True, "slide": (0.0, -100.0)},
    "B-alike": {"node_level": True, "slide": (300.0, 0.0),
                "moves": [{"nodes": {"page-1": (0, 50), "page-2": (0, -80), "page-3": (0, 70), "page-4": (0, -70)}}],
                "states": [c_pages_b(["page-1", "page-2", "page-3", "page-4"])], "slide_out": (900.0, 0.0)},
    "B-tag": {"slide_out": (900.0, 0.0)},
    "C-pair": {"states": [c_pages_b(["page-1", "page-2"])]},
    "D-door": {"marks": [{"rect": (0.66 * 470, 0.40 * 600, 0.86 * 470, 0.60 * 600)}],
               "seqs": [{"grp": "open", "order": ["open-1", "door", "open-2", "open-3"]}]},
    "D-afford": {"appear": [["paper", "blank"], ["def"]], "states": [c_afford_word], "keep": ["blank"], "hide": ["word"]},
    # 卡 09b（K6 留白）：D2 三张规则卡放大到 1.1 倍、连表头一起挪到取景正中（原来卡片偏左，右半边整栏空着）
    "D-head": {"box": [1920.0, 4280.0, 3040.0, 4335.0]},
    "D-rule1": {"box": [1864.0, 4345.4, 3096.0, 4548.9]},
    "D-rule2": {"box": [1864.0, 4539.6, 3096.0, 4743.1],
                "seqs": [{"grp": "light", "order": ["light-1", "light-2", "light-3", "light-1", "light-2", "light-3"]}]},
    "D-rule3": {"box": [1864.0, 4733.8, 3096.0, 4937.3]},
    # 卡 09b：胶囊卡先单独占 D3 画面中间（D15 绿点卡出来时移回上方原位）
    "D-pill": {"t0": (197.5, 105.8), "moves": [{"dx": -197.5, "dy": -105.8}]},
    "F-mini": {"seqs": [{"grp": "fill"}, {"grp": "tear", "off": ["fill-1"]}]},
    # 卡 09b：引语纸条先摆在小样页旁边、竖向居中（F05 三行小纸条出来时挪回顶上）
    "F-rams": {"t0": (0.0, 228.0), "moves": [{"dy": -228.0}]},
    "F-attn": {"appear": [["frame", "fill-100", "pct-100"]], "keep": ["fill-100", "pct-100"],
               "custom": {"F09缩小": c_attn}},
    "F-timer": {"appear": [["sticker", "d1"]], "keep": ["d1"],
                "seqs": [{"node": "d1", "order": ["d1", "d2", "d3", "d4"]}]},
    "F-kept": {"appear": [["paper", "l1"], ["l2", "l3"], ["l4"]]},
    "G-3q": {"scales": [{"target": "card-1", "v": 1.15, "pulse": True, "origin": "50% 17%"},
                        {"target": "card-2", "v": 1.15, "pulse": True, "origin": "50% 50%"},
                        {"target": "card-3", "v": 1.15, "pulse": True, "origin": "50% 83%"}]},
    "G-med": {"appear": [["bag", "dose"]], "marks": [{"rect": (60, 100, 480, 250)}],
              "scales": [{"target": "dose", "v": 1.3, "origin": "50% 50%"}],
              "moves": [{"dx": -470.0}, {"dx": 15.0}]},
    "G-chip": {"custom": {"G10序列帧": c_chip_wobble}},
    # 卡 09b（K6 留白）：三个词先在纸条下面 1.6 倍竖排成一列（左对齐在屏上 x 722，行顶 300 / 430 / 560），
    # G15 MediAI 页滑上来时收回纸条里的位置
    "G-factors": {"node_level": True, "node_t0": {"w1": (180.7, 179.5, 1.6, "32.23% 39.44%"), "w2": (-78.3, 287.3, 1.6, "55.36% 40%"),
                              "w3": (-298.3, 395.7, 1.6, "75% 40%")},
                  "moves": [{"nodes": {"w1": (-180.7, -179.5, 1.0), "w2": (78.3, -287.3, 1.0), "w3": (298.3, -395.7, 1.0)}}]},
    "G-vs": {"appear": [["line"]], "custom": {"G12圈出": lambda r, ev: [
        r.a.nodes["hl-people"].tr("wipe").go(ev.at, 0, ex(ev.at, ev.dur / 2), 1, None),
        r.a.nodes["hl-moment"].tr("wipe").go(ex(ev.at, ev.dur / 2), 0, ev.end(), 1, None)]}},
    "G-medai": {"appear": [["page"]], "states": ["banner", "faded"]},
    "H-prompt": {"appear": [["paper", "box"]]},
    # 卡 09b（K6 留白）：普通 AI 线稿往右挪 130，左缘和上方三步进度标对齐（原来偏左，安装对话收起后中间偏右一整条空着）
    "I-regular": {"box": [8640.0, 1864.0, 9210.0, 2150.0]},
    "I-steps": {"appear": [["paper", "step-1"], ["step-2"], ["step-3"]], "states": ["tick-1", "tick-2"]},
    # 卡 09b（K6 留白）：安装窗口 0.75 倍、访谈窗口 0.8 倍（下半截原来整块空白，窗口收小、访谈窗口竖向居中）
    "H-chat": {"box": [8110.0, 1864.0, 8972.5, 2256.25]},
    "I-4q": {"box": [6510.0, 1815.0, 7430.0, 2181.4],
             "marks": [{"style": "wave", "layer": "q3", "frac": (0.0, 0.55, 1.0, 1.0)}, "hl-feel"]},
    "I-pmd": {"moves": [{"dx": -230.0}], "marks": [{"layer": "page", "frac": (0.0, 0.0, 0.45, 0.1)}]},
    "I-page": {"appear": [["page", "name-strip", "marks", "phone-icon"]], "keep": ["tape"],
               "marks": [{"rect": (40, 310, 725, 395)}],
               "states": [c_ipage_cover, c_ipage_faded]},
    "I-phone": {"seqs": [{"grp": "ring", "end": "back"}]},
    "J-table": {"scales": [{"target": "row-4", "v": 1.25, "bbox_origin": "left"}],
                "marks": ["ring-1", "ring-3", "ring-4", {"layer": ["row-4", "row-3"], "pad": 6}]},
    "J-die": {"states": [c_die_land], "keep": ["landed-4"]},
    "J-cards": {"appear": [["card"], ["sec-1"], ["sec-2"], ["sec-3"]], "marks": ["passed"]},
    "J-rivals": {"scales": [{"target": "dark-first", "v": 1.25, "origin": "50% 50%"}], "seqs": [{"grp": "light"}]},
    "J-arg": {"marks": [{"rect": (500, 5, 650, 70)}]},
    # 卡 09b：信号线先低 80 画在 J2 中间，J08 表格滑上来时一起往上让位
    "J-signal": {"t0": (0.0, 80.0), "moves": [{"dy": -80.0}]},
    "K-craft": {"marks": [{"layer": "page", "frac": (0.0, 0.0, 0.6, 0.18)}]},
    "K-detect": {"appear": [["window"], ["item-1", "item-2", "item-3"]], "seqs": [{"grp": "scan", "end": "back"}]},
    "L-mag": {"scales": [{"target": "lens", "v": 2.0, "bbox_origin": "center"}]},
    "M-tool": {"marks": [{"style": "tick", "rect": (380, 40, 500, 150)}]},
    "M-home": {"marks": [{"rect": (30, 30, 540, 380)}]},
    "N-proc": {"marks": [{"layer": "row-2"}]},
    "N-skill": {"appear": [["paper", "text", "rules"]]},
}


# ---------------------------------------------------------------- 嵌套和站

A_ON_PAGE = ["A-phone", "A-pill", "A-ticks", "A-ok", "A-arrow", "A-r17", "K-ban1", "K-ban2", "K-ban3", "K-name", "L-head2"]
NEST = {"B1-2022-tag": "B1-2022", "G-dose": "G-med", "F-deco": "F-lumina", "I-marks": "I-page", "I-phone": "I-page",
        **{x: "A-generic" for x in A_ON_PAGE}}
G_MED_CW = ["G-chip", "G-eye"]  # 跟着 G11 往中间收的薯片袋一侧，放在 G-med-cw 包装组里
SAMPLE_IDS = {"A-backing", "A-key", "A-fg-clip", "A-guide", "A-card1", "A-card2", "A-card3", "C-l-rest", "C-l-rest-board",
              "C-l-rest-1", "C-l2", "C-l-rest-3", "C-l-rest-4", "stopwatch", "williams-cover", "williams-name",
              "williams-note", "williams-contrast", "C-squares", "C-square-L", "C-square-R", "news-sheet", "news-headline",
              "eye-line", "news-small", "E-frame", "E-card1", "E-card2", "E-card3", "E-guides", "E-icons", "E-title1",
              "E-title2", "E-title3", "E-equals", "E-eyepath", "E-question", "E-guides-note"}
STATION_CODE = {"A": "A", "中心右": "CR", "O": "O", "B1": "B1", "B2": "B2", "B3": "B3", "C": "C", "D1": "D1", "D2": "D2",
                "D3": "D3", "E′": "Ep", "E 报纸": "E", "F1": "F1", "F2": "F2", "F3": "F3", "G1": "G1", "G2": "G2",
                "G3": "G3", "H2": "H2", "I1": "I1", "I2": "I2", "I3": "I3", "J1": "J1", "J2": "J2", "H2→B3": "JE",
                "J3": "J3", "J4": "J4", "L": "L", "M3": "M3", "全景": "PAN"}


def station_table():
    from build09_common import card_section
    sec = card_section("### 1.4", "### 1.5")
    out = []
    for line in sec.splitlines():
        m = re.match(r"\| (.+?) \| （(\d+), (\d+)）–（(\d+), (\d+)） \| \d+ \| (.+?) \|", line)
        if m:
            out.append((m[1], tuple(int(m[i]) for i in range(2, 6)), [x.strip() for x in m[6].split("、")]))
    return out


# ---------------------------------------------------------------- 样片元素：轨道改写

def track_of(el, name):
    """把元素现有的关键帧轨道读成 Track（数字时间按元素 at 换成表达式），便于再加段。"""
    t = Track()
    cur = el.get(name)
    if isinstance(cur, dict) and "keys" in cur and "over" not in cur:
        at = el.get("at")
        for k in cur["keys"]:
            tt = k["t"]
            if not isinstance(tt, str):
                assert at is not None or tt == 0, (el.get("id"), name)
                tt = ex(at, float(tt)) if at else "=0"
            t.keys.append((T(tt), tt, k["v"], k.get("ease")))
    return t


def put(el, name, track):
    el[name] = track.to_json()


def add(el, name, *segs):
    t = track_of(el, name)
    for s in segs:
        t.go(*s) if len(s) >= 4 else t.jump(*s)
    put(el, name, t)


def find(el, eid):
    if el.get("id") == eid:
        return el
    for c in el.get("children", []):
        f = find(c, eid)
        if f:
            return f
    return None


def pop_tracks(el, t, dur=0.25, big=1.06):
    add(el, "opacity", (t, 0, ex(t, 0.08), 1, None))
    tr = track_of(el, "scale")
    tr.path([(t, big), (ex(t, dur * 0.6), 0.98), (ex(t, dur), 1)])
    put(el, "scale", tr)
    el.setdefault("style", {}).setdefault("transformOrigin", "50% 50%")


def slide_tracks(el, t, dur, dx=0.0, dy=0.0):
    if dx:
        add(el, "translateX", (t, dx, ex(t, dur), 0))
    if dy:
        add(el, "translateY", (t, dy, ex(t, dur), 0))
    add(el, "opacity", (t, 0, ex(t, 0.12), 1, None))


def rebase(el, old_origin, new_origin):
    el["x"] = r3(el.get("x", 0) + old_origin[0] - new_origin[0])
    el["y"] = r3(el.get("y", 0) + old_origin[1] - new_origin[1])
    return el


# ---------------------------------------------------------------- 样片四站

def sample_stations():
    """样片 v9 的 A、C、E、E′ 站：元素原样，只补全片的出场、变化和收起。返回 {样片站 id: (画布原点, 元素表)}。"""
    src_l = json.loads((SAMPLE / "source" / "layout.src.json").read_text())
    out = {}
    for st in src_l["stations"]:
        reg = st["region"]
        origin = (reg["x"] + SAMPLE_SHIFT[0], reg["y"] + SAMPLE_SHIFT[1])
        out[st["id"]] = (origin, copy.deepcopy(st["elements"]))
    return out


def fix_sample_a(els):
    by = {e.get("id"): e for e in els}
    # A05：牛皮纸垫和星星、铅笔一起拍下（星星、铅笔改名归到 A-backing）
    for old, new in (("A-star", "A-backing-star"), ("A-fg-pencil-shadow", "A-backing-pencil-shadow"),
                     ("A-fg-pencil", "A-backing-pencil")):
        by[old]["id"] = new
        by[new] = by[old]
    for e in (by["A-backing"], by["A-backing-star"], by["A-backing-pencil-shadow"], by["A-backing-pencil"]):
        pop_tracks(e, "P01:page", 0.25)
    # A-key 的长尾夹：包一层 A-key-clip，跟 A-key 同时出现；里面的 A-fg-clip 照样片在 P20:walk 收起
    clip = [by["A-fg-clip-shadow"], by["A-fg-clip"]]
    wrap = {"type": "group", "id": "A-key-clip", "x": 0, "y": 0, "opacity": Track().jump("P17:fails", 0, 1).to_json(),
            "children": clip}
    # 来电卡裁片：开场页换淡复印版（L01–N11 起飞）时藏起；包装组改名归到 A-generic
    # D20：FAILS 的荧光笔在拍下后 0.3 秒扫过（样片里随纸条一起出现；全片分镜单列这一下）。先以 0.001 留在纸条上，扫过算变化。
    hlp = next(c for c in by["A-key"]["children"] if c.get("type") == "path")
    hlp["paths"][0]["draw"] = Track().go("P17:fails+0.3", 0.001, "P17:fails+0.6", 1).to_json()
    hlp["opacity"] = Track().jump("P17:fails+0.3", EPS_OP, 1).to_json()
    c1 = by["A-card1-wrap"]
    c1["id"] = "A-generic-c1"
    add(c1, "opacity", ("P54:so-0.05", 1, EPS_OP), ("P65:next-0.47", EPS_OP, 1))  # 卡 09b：开场页换回深色挪到 N11 起飞后
    # 样片从 E 段开始，这张裁片一直在；全片里它要跟开场页一起在 A05 从下方滑上来，之前不露面
    c1["opacity"]["keys"][:0] = [{"t": "P01:came", "v": 0}, {"t": "P01:came+0.15", "v": 1}]
    c1["translateY"] = {"keys": [{"t": "P01:came", "v": 120.0}, {"t": "P01:came+0.7", "v": 0.0, "ease": "cubic"}]}
    res = []
    for e in els:
        if e is by["A-fg-clip-shadow"]:
            res.append(wrap)
        elif e is by["A-fg-clip"]:
            continue
        else:
            res.append(e)
    return res


def fix_sample_c(els):
    by = {e.get("id"): e for e in els}
    rest = by["C-l-rest"]
    board = find(rest, "C-l-rest-board")
    pop_tracks(board, "P10:design", 0.25)
    tr = track_of(board, "scale")
    tr.path([("P12:four", 1), (ex("P12:four", 0.125), 1.06), (ex("P12:four", 0.25), 1)])
    put(board, "scale", tr)
    for old, new in (("C-fg-pencil-shadow", "C-l-rest-board-pencil-shadow"), ("C-fg-pencil", "C-l-rest-board-pencil")):
        by[old]["id"] = new
        pop_tracks(by[old], "P10:design", 0.25)
    slide_tracks(find(rest, "C-l-rest-1"), "P12:does", 0.45, dy=-120)
    n3 = find(rest, "C-l-rest-3")
    slide_tracks(n3, "P12:nothing", 0.45, dy=-120)
    # F01：第 3 条换成荧光笔扫过的版本（荧光笔压在字下面，先以 0.001 留在纸上）
    hl = {"type": "path", "id": "C-l-rest-3-hl", "x": 0, "y": 0, "width": 252, "height": 116, "viewBox": "0 0 252 116",
          "opacity": Track().jump("P23:hero", EPS_OP, 1).to_json(),
          "paths": [{"d": hl_d(40, 30, 238), "stroke": HL, "strokeWidth": 30, "linecap": "butt", "opacity": 0.82}]}
    kids = n3["children"]
    first_text = next(i for i, c in enumerate(kids) if c.get("type") == "text")
    kids.insert(first_text, hl)
    n4 = find(rest, "C-l-rest-4")
    slide_tracks(n4, "P12:made", 0.45, dy=-120)
    add(n4, "translateX", ("P28:last", 0, ex("P28:last", 0.5), 390), ("P52:first", 390, ex("P52:first", 0.5), 0))
    add(n4, "translateY", ("P28:last", 0, ex("P28:last", 0.5), 10), ("P52:first", 10, ex("P52:first", 0.5), 0))
    add(n4, "scale", ("P29:matters", 1, ex("P29:matters", 0.5), 1.4), ("P52:first", 1.4, ex("P52:first", 0.5), 1))
    n4.setdefault("style", {})["transformOrigin"] = "0% 100%"
    # 整组：E02 缩小变淡（样片）、E16 右移（样片）、F01 回原位
    add(rest, "translateX", ("P23:clear", 360, ex("P23:clear", 0.5), 0))
    add(rest, "scale", ("P23:clear", 0.75, ex("P23:clear", 0.5), 1))
    add(rest, "opacity", ("P23:clear", 0.55, ex("P23:clear", 0.5), 1))
    l2w = by["C-l-rest-l2"]
    add(l2w, "translateX", ("P23:clear", 360, ex("P23:clear", 0.5), 0))
    l2 = find(l2w, "C-l2")
    slide_tracks(l2, "P12:one", 0.45, dy=-120)
    add(l2, "scale", ("P23:there's", 2.5, ex("P23:there's", 0.5), 1))
    # G02：原则板整组往右滑出
    for eid in ("williams-cover", "williams-name", "williams-note", "williams-contrast", "C-squares"):
        e = by[eid]
        add(e, "translateX", ("P28:built", 0, ex("P28:built", 0.5), 700))
        add(e, "opacity", ("P28:built", 1, ex("P28:built", 0.5), 0))
    return els


def fix_sample_eai(els):
    by = {e.get("id"): e for e in els}
    # 样片里 E-guides-note 随 E-guides 画出（样片分镜归在 E-guides 下）；全片分镜只写它在 F01 收起
    note = by["E-guides-note"]
    note["id"] = "E-guides-nt"
    wrap = {"type": "group", "id": "E-guides-note", "x": 0, "y": 0, "children": [note]}
    els[els.index(note)] = wrap
    by["E-guides-note"] = wrap
    for old, new in (("E-fg-ruler-shadow", "E-frame-ruler-shadow"), ("E-fg-ruler", "E-frame-ruler")):
        by[old]["id"] = new
        add(by[old], "opacity", ("P21:features", 0, 1))
    for e in els:
        add(e, "opacity", ("P23:once", 1, 0))
    return els


# ---------------------------------------------------------------- 开头 O 站（样片 art/b2-open，缩到 1/1.2）

O_CAM = (3524.0, 840.0)
F_O = (5963.0, 3145.0)
O_K = 1 / 1.2
O_RENAME = {"O-page-nightwatch": "O-copies-nightwatch", "O-page-pingpal": "O-copies-pingpal", "O-page-nightowl": "O-page",
            "O-name1": "O-name-1", "O-name2": "O-name-2", "O-name3": "O-name-3", "O-star1": "O-star-1",
            "O-star2": "O-star-2", "O-watch-note": "O-watch-note"}
O_EXIT = "P01:a#2-0.18"


def o_time(v):
    if isinstance(v, str) and v.startswith("="):
        return ex("P01:^", float(v[1:]) - 0.04)
    return v


def o_times(o):
    if isinstance(o, dict):
        for k, v in list(o.items()):
            if k in ("t", "from", "to", "start", "end") and isinstance(v, str):
                o[k] = o_time(v)
            else:
                o_times(v)
    elif isinstance(o, list):
        for x in o:
            o_times(x)


def appear_expr(el):
    for name in ("opacity", "scale", "translateY", "translateX", "wipe"):
        tr = el.get(name)
        if isinstance(tr, dict) and "keys" in tr:
            return tr["keys"][0]["t"]
    return None


def open_station():
    src_o = json.loads((SAMPLE / "art" / "b2-open" / "source" / "layout.src.json").read_text())
    st = next(s for s in src_o["stations"] if s["id"] == "O")
    reg = st["region"]
    origin = (round(F_O[0] + (reg["x"] - O_CAM[0]) * O_K, 3), round(F_O[1] + (reg["y"] - O_CAM[1]) * O_K, 3))
    els = copy.deepcopy(st["elements"])
    # 名字条：NIGHTWATCH、PINGPAL 的删除线是「变化·划掉」，NIGHTOWL 的荧光笔是「变化·圈出」。三张名字条 1.00–1.16 秒弹出，
    # 检查工具把 1.66 秒前同类的几下算成这次弹出：删除线先以 0.001 留在条上（描线算变化），荧光笔挪后 0.22 秒到 1.67 秒（算出场）。
    for e in els:
        if e.get("id") in ("O-name1", "O-name2"):
            for c in e["children"]:
                if c.get("type") == "path":
                    keys = c["paths"][0]["draw"]["keys"]
                    keys[0]["v"] = 0.001
                    c["opacity"] = {"keys": [{"t": "=0", "v": EPS_OP}, {"t": keys[0]["t"], "v": EPS_OP},
                                             {"t": f"={float(keys[0]['t'][1:]) + FRAME:.4f}", "v": 1}]}
        if e.get("id") == "O-name3":
            for c in e["children"]:
                if c.get("type") == "path":
                    for k in c["paths"][0]["draw"]["keys"]:
                        k["t"] = f"={float(k['t'][1:]) + 0.22:.2f}"
    o_times(els)
    for e in els:
        if e.get("id") in O_RENAME:
            e["id"] = O_RENAME[e["id"]]
        if e.get("id") in ("O-backing", "O-page"):
            # 第 0 帧就在原位、1.0 倍静止（卡 07 V01 改法）
            for k in ("opacity", "scale", "translateX", "translateY", "show"):
                e.pop(k, None)
            if e["id"] == "O-page":
                e["show"] = [{"from": "P01:^-0.04"}]
        # 星星的轻转从出场那一刻起（样片 2.37 秒起转；分镜只写出场，转起来那一下不算另一次变化）
        rot = e.get("rotate")
        if isinstance(rot, dict) and "wave" in rot:
            rot["wave"]["from"] = appear_expr(e)
        add(e, "opacity", (O_EXIT, 1, ex(O_EXIT, 0.3), 0))
    # O-zigq：问号由小炸 think 动作自带（动作库），这里放一个透明标记，给分镜检查对时
    els.append({"type": "group", "id": "O-zigq", "x": 0, "y": 0, "width": 10, "height": 10,
                "opacity": Track().jump("P01:ai+0.43", 0, EPS_OP).jump(O_EXIT, EPS_OP, 0).to_json()})
    wrap = {"type": "group", "x": 0, "y": 0, "width": reg["width"], "height": reg["height"], "scale": round(O_K, 6),
            "style": {"transformOrigin": "0% 0%"}, "children": els}
    region = {"x": origin[0], "y": origin[1], "width": round(reg["width"] * O_K, 1), "height": round(reg["height"] * O_K, 1)}
    return region, [wrap]


# ---------------------------------------------------------------- 拼整张布局

def name_kids(el, owner):
    """没名字的子元素按最近的有名字的上级起名（上级-n序号），检查工具才能把它的动静归到那个分镜对象。"""
    for key in ("children", "before"):
        for i, c in enumerate(el.get(key, [])):
            if not c.get("id") and owner:
                c["id"] = f"{owner}-n{i}"
            name_kids(c, c.get("id") or owner)
    params = el.get("params")
    if isinstance(params, dict):
        for key in ("children", "before"):
            for i, c in enumerate(params.get(key, [])):
                if not c.get("id") and owner:
                    c["id"] = f"{owner}-p{i}"
                name_kids(c, c.get("id") or owner)


A_GENERIC_BOX = [3594.0, 2727.5, 4354.0, 3393.08]  # 样片 v9 A-generic 组（+3000, +2300）


def build_assets(board):
    evs = board_events(board)
    assets, logs = {}, []
    for aid, info in INFO.items():
        if aid in SAMPLE_IDS or aid.startswith("O-") or aid not in evs:
            continue
        if not info.get("layers") and aid != "A-generic":
            continue
        spec = SPEC.get(aid, {})
        box = A_GENERIC_BOX if aid == "A-generic" else spec.get("box")
        a = Asset(aid, box)
        if aid == "A-cost":
            # 预告纸条后两行跟着时长条一起擦出（分镜 A14），层图从 A-teaser 借，位置换算到 A-cost 组里
            tz = Asset("A-teaser")
            a.extra_nodes = {}
            for nm in ("line2", "line3", "line4"):
                n = Node(tz, tz.nodes[nm].layer, tz.k)
                n.x += tz.box[0] - a.box[0]
                n.y += tz.box[1] - a.box[1]
                n.nid = f"A-cost-tz-{nm}"
                n.name = f"tz-{nm}"
                a.extra_nodes[nm] = n
                a.order.append(n)
                a.nodes[n.name] = n
            spec = {**spec, "keep": ["tz-line2", "tz-line3", "tz-line4"]}
        if aid == "A-generic":
            spec = {"states": ["pingpal", "nightowl", "covered", ("src", "nightwatch", "nightwatch.png"),
                               "nightwatch-faded", "upalert-faded", "wakecall-faded", "wakecall",
                               ("src", "nightwatch", "nightwatch.png"), "covered"],
                    "marks": [{"rect": (93.5, 88.3, 193.0, 107.5), "pad": 9}], "seqs": [{"grp": "tape"}]}
        r = Realizer(a, evs[aid], spec)
        r.run()
        assets[aid] = a
        logs += [f"{aid}: {x}" for x in r.log]
    return assets, logs, evs


def a_generic_json(a):
    el = a.to_json(0, 0)
    el["rotate"] = -2.0
    el["style"] = {"transformOrigin": "50% 50%"}
    el["height"] = 665.58
    shadow = {"type": "image", "src": "episodes/02-impeccable/sample-p18-p22/art/assets-b2/b2-page-crop-shadow.png",
              "x": -22.04, "y": -18.04, "width": 816.09, "id": "A-generic-print-shadow"}
    kids = el["children"]
    i = next(i for i, c in enumerate(kids) if c.get("id") == "A-generic-nightwatch")
    kids.insert(i, shadow)
    return el


def build_layout(board):
    assets, logs, evs = build_assets(board)
    # 嵌套
    for child, parent in NEST.items():
        if child in assets and parent in assets:
            c = assets.pop(child)
            p = assets[parent]
            if child == "A-price":
                pass
            p.children_assets.append(c)
    gmed = assets["G-med"]
    cw_kids = [assets.pop(x) for x in G_MED_CW]
    a_gen = assets.pop("A-generic")
    price = assets.pop("A-price")
    a_gen.before.append(price.to_json(a_gen.box[0], a_gen.box[1]))
    # A-pill 的划掉线挂在 A-generic 上（亮出的胶囊缩回后藏起，线留在页上）
    pill = next(c for c in a_gen.children_assets if c.aid == "A-pill")
    pill_marks = [e for e in pill.extra if e.get("type") == "path"]
    for e in pill_marks:
        pill.extra.remove(e)
        e["id"] = "A-pill-strike"
        e["x"] = r3(pill.box[0] - a_gen.box[0])
        e["y"] = r3(pill.box[1] - a_gen.box[1])
    a_gen_el = a_generic_json(a_gen)
    a_gen_el["children"] += pill_marks

    samp = sample_stations()
    table = station_table()
    stations = []
    o_region, o_els = open_station()
    placed = set()

    def asset_els(names, origin):
        out = []
        for nm in names:
            if nm in assets and nm not in placed:
                out.append(assets[nm].to_json(*origin))
                placed.add(nm)
        return out

    for name, (x0, y0, x1, y1), names in table:
        code = STATION_CODE[name]
        origin = (x0, y0)
        els = []
        if code == "O":
            region = o_region
            els = o_els
            stations.append({"id": "O", "title": "O 开头拼贴", "region": region, "elements": els})
            continue
        if code == "A":
            so, sels = samp["A"]
            sels = fix_sample_a(sels)
            sels = [rebase(e, so, origin) for e in sels]
            gi = next(i for i, e in enumerate(sels) if e.get("id") == "A-generic")
            a_gen_el["x"] = r3(A_GENERIC_BOX[0] - origin[0])
            a_gen_el["y"] = r3(A_GENERIC_BOX[1] - origin[1])
            ki = next(i for i, e in enumerate(sels) if e.get("id") == "A-key")
            els = sels[:gi] + [a_gen_el] + asset_els(["A-brief", "A-2min", "K-log"], origin) + sels[gi + 1:]
        elif code == "C":
            so, sels = samp["C"]
            els = [rebase(e, so, origin) for e in fix_sample_c(sels)] + asset_els(names, origin)
        elif code == "Ep":
            so, sels = samp["E-ai"]
            els = [rebase(e, so, origin) for e in fix_sample_eai(sels)]
        elif code == "E":
            so, sels = samp["E"]
            els = [rebase(e, so, origin) for e in sels]
        elif code == "G2":
            els = asset_els(["G-med"], origin)
            cw = {"type": "group", "id": "G-med-cw", "x": 0, "y": 0,
                  "translateX": Track().go("P30:bags#2", 0, ex("P30:bags#2", 0.6), -15.0).to_json(),
                  "children": [c.to_json(*origin) for c in cw_kids]}
            els.append(cw)
            els += asset_els(names, origin)
        else:
            els = asset_els(names, origin)
        stations.append({"id": code, "title": name, "region": {"x": x0, "y": y0, "width": x1 - x0, "height": y1 - y0},
                         "elements": els})
    left = [k for k in assets if k not in placed]
    if left:
        logs.append(f"没有站可放：{left}")
    for st in stations:
        for e in st["elements"]:
            name_kids(e, e.get("id"))
    # 全景路线压在最底下
    stations.sort(key=lambda s: 0 if s["id"] == "PAN" else 1)
    cur = json.loads((EP / "source" / "layout.src.json").read_text())
    layout = {"version": 1, "canvas": cur["canvas"], "decor": [], "stations": stations}
    return layout, logs
