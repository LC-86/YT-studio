"""#13 全片生成的公用部分：逐词时间、站点与内容登记、素材摆放、小炸路线、镜头分段、自查。

坐标都是画布像素；站点元素先按画布坐标登记，写出时再换成站点区域内的坐标。
"""

import csv
import json
import math
import os
import re
from pathlib import Path

import build12_opening as b

EP = Path(__file__).resolve().parents[1]
MEDIA = Path(os.environ.get("RAYCHUI_MEDIA_ROOT", "/Volumes/MySSD/10-Projects/apps/YT-studio/YT-studio/samples/raychui/channel-media"))
FULL = "episodes/01-page-three/assets/full/"  # 本期 #13 素材（相对素材根）
V = b.V
r3 = b.r3
INK, NAVY, CORAL, RED, MUTED, GREEN = b.INK, b.NAVY, b.CORAL, b.RED, b.MUTED, b.GREEN
L_, R_ = "left", "right"

SCREEN_W, SCREEN_H = 1280, 720
TAPE = (130, 572, 1150, 716)  # 最宽的三行字幕胶带（屏幕像素，同 build06_engine）
ZIG_TOP = 335  # 小炸头顶在脚底上方（显示高 500）
MAX_SLOPE = math.tan(math.radians(36))


# ======================================================================
# 逐词时间
# ======================================================================
def _norm(w):
    return re.sub(r"[^a-z0-9']", "", w.lower().replace("’", "'"))


class Words:
    def __init__(self):
        with open(EP / "逐词时间表.tsv", encoding="utf-8") as f:
            self.rows = [(int(r["index"]), r["paragraph"], r["word"], float(r["start"]), float(r["end"])) for r in csv.DictReader(f, delimiter="\t")]

    def at(self, para, word, nth=1, after=0.0):
        """段 para 里第 nth 个（start ≥ after 的）word 的 (起, 止)。word 可以是几个词，用空格隔开，取第一个词的起点、最后一个词的止点。"""
        toks = [_norm(w) for w in word.split()]
        rows = [r for r in self.rows if r[1] == para]
        hit = 0
        for i in range(len(rows) - len(toks) + 1):
            if all(_norm(rows[i + j][2]) == toks[j] for j in range(len(toks))) and rows[i][3] >= after:
                hit += 1
                if hit == nth:
                    return rows[i][3], rows[i + len(toks) - 1][4]
        raise KeyError(f"{para} 里找不到第 {nth} 个 “{word}”（after {after}）")

    def s(self, para, word, nth=1, after=0.0):
        return self.at(para, word, nth, after)[0]

    def e(self, para, word, nth=1, after=0.0):
        return self.at(para, word, nth, after)[1]


W = Words()


# ======================================================================
# 素材
# ======================================================================
_INFO = {}


def adir(area):
    """素材区的目录（相对素材根）：#13 的区在 assets/full/ 下，开头的几版在 assets/ 下。"""
    if area.startswith("opening"):
        return "episodes/01-page-three/assets/" + area + "/"
    return FULL + area + "/"


def info(area):
    """各区 info.json 的格式不一（按名字的字典、files 列表、items），统一成 {文件名（不带 .png）: 项}。"""
    if area not in _INFO:
        p = MEDIA / adir(area) / "info.json"
        raw = json.loads(p.read_text()) if p.exists() else {}
        idx = {}

        def take(k, v):
            if isinstance(v, dict) and ("file" in v or "size" in v):
                stem = Path(str(v.get("file", k))).stem
                idx.setdefault(stem, v)
                idx.setdefault(k, v)

        def walk(obj):
            if isinstance(obj, list):
                for v in obj:
                    take(None if not isinstance(v, dict) else v.get("file", ""), v)
            elif isinstance(obj, dict):
                for k, v in obj.items():
                    if k in ("files", "items"):
                        walk(v)
                    else:
                        take(k, v)

        walk(raw)
        _INFO[area] = idx
    return _INFO[area]


def asset(area, name):
    """素材的 info.json 项（找不到时报错）。"""
    inf = info(area)
    for k in (name, Path(name).stem):
        if k in inf:
            return inf[k]
    raise KeyError(f"{area}/info.json 里没有 {name}")


def img_size(rel):
    """PNG 的宽高（读文件头，不用图像库）。"""
    import struct  # noqa: PLC0415

    with open(MEDIA / rel, "rb") as f:
        head = f.read(24)
    return struct.unpack(">II", head[16:24])


# ======================================================================
# 站点与内容登记
# ======================================================================
class Blocks:
    """为自查登记的内容块：id、画布外框、显现时刻、消失时刻（None 为一直在）、所在站点（None 为页边装饰）。"""

    def __init__(self):
        self.items = []

    def add(self, id_, box, at, until=None, station=None, read=True):
        self.items.append({"id": id_, "box": tuple(box), "at": at, "until": until, "station": station, "read": read})


BLOCKS = Blocks()


class Station:
    def __init__(self, id_, x, y, w, h):
        self.id = id_
        self.region = {"x": x, "y": y, "width": w, "height": h}
        self.elements = []

    def add(self, e, box=None, at=None, until=None, read=True):
        """e 用画布坐标；box 给了就登记成内容块（at 为显现时刻）。"""
        self.elements.append(e)
        if box is not None:
            BLOCKS.add(e.get("id"), box, at if at is not None else 0.0, until, self.id, read)
        return e

    def out(self):
        X, Y = self.region["x"], self.region["y"]
        els = []
        for e in self.elements:
            e = dict(e)
            if isinstance(e.get("x"), (int, float)):
                e["x"] = r3(e["x"] - X)
            if isinstance(e.get("y"), (int, float)):
                e["y"] = r3(e["y"] - Y)
            els.append(e)
        return {"id": self.id, "region": self.region, "elements": els}


# ======================================================================
# 纸卡：部件库 patch + 撕边图 + 深投影
# ======================================================================
SHADOW_PAD, SHADOW_OFF = b.SHADOW_PAD, b.SHADOW_OFF


def sheet(id_, area, name, x, y, width=None, tapes=(), children=(), extra=None, shadow=None, src=None):
    """一张本期素材纸卡。x、y 是成图（含撕边留白）左上角的画布坐标；width 默认取 info 里建议的显示宽。
    返回 (元素, 卡面外框)。卡面外框按撕边工序的 window 换算（没有 window 时取整张图）。
    shadow：True 时卡下垫一层深投影（info 里要有 <名>-shadow，或同目录 <名>-shadow.png）。"""
    a = asset(area, name)
    size = a.get("size") or img_size(adir(area) + a.get("file", name + ".png"))
    width = width or a.get("display_width") or size[0]
    k = width / size[0]
    rel = src or adir(area) + Path(a.get("file", name + ".png")).name
    kids = list(children)
    if shadow:
        sh_rel = adir(area) + Path(rel).stem + "-shadow.png"
        if (MEDIA / sh_rel).exists():
            sw, _ = img_size(sh_rel)
            pad = (sw - size[0]) / 2
            kids.insert(0, b.image(f"{id_}-shadow", sh_rel, r3(SHADOW_OFF[0] - pad * k), r3(SHADOW_OFF[1] - pad * k), r3(sw * k), z=-1))
    e = {"type": "part", "part": "patch", "id": id_, "x": r3(x), "y": r3(y),
         "params": {"src": rel, "width": r3(width), "tapes": list(tapes), "children": kids}}
    if extra:
        e.update(extra)
    win = a.get("window") or {"x": 0, "y": 0, "width": size[0], "height": size[1]}
    box = (x + win["x"] * k, y + win["y"] * k, x + (win["x"] + win["width"]) * k, y + (win["y"] + win["height"]) * k)
    return e, box


def sheet_box(area, name, width=None):
    """不摆放，只算：(显示宽, 显示高, 卡面相对成图左上角的偏移 dx, dy, 卡面宽, 卡面高, 倍数 k)。"""
    a = asset(area, name)
    size = a.get("size") or img_size(adir(area) + a.get("file", name + ".png"))
    width = width or a.get("display_width") or size[0]
    k = width / size[0]
    win = a.get("window") or {"x": 0, "y": 0, "width": size[0], "height": size[1]}
    return width, size[1] * k, win["x"] * k, win["y"] * k, win["width"] * k, win["height"] * k, k


def spot(area, name, key, width=None):
    """info 里 spots 的某一项（主制作者要对准的点），换成相对成图左上角的显示坐标。
    子任务按显示宽换算过的就原样返回（spots_unit = "display"）。"""
    a = asset(area, name)
    sp = a.get("spots", {})[key]
    return sp


def tape(color, x, y, width, rot, **kw):
    return b.tape(color, x, y, width, rot, **kw)


# ======================================================================
# 小炸路线
# ======================================================================
class Route(b.Plan):
    """在 build12_opening.Plan 上加：多段折线走路（上下坡）、站立检查用的记录。"""

    def walk_pts(self, pts, t0, t1, facing=None):
        """一口气走过几个点（匀速，按路程分时间）：pts = [(x, y), ...]，一个 walk 动作。"""
        last = self.path[-1]
        if last["t"] < t0 - 1e-9:
            self.path.append({"t": r3(t0), "x": last["x"], "y": last["y"]})
        p0 = (self.path[-1]["x"], self.path[-1]["y"])
        segs, prev = [], p0
        for p in pts:
            segs.append(math.hypot(p[0] - prev[0], p[1] - prev[1]))
            prev = p
        total = sum(segs)
        acc = 0.0
        for p, d in zip(pts, segs):
            acc += d
            self.path.append({"t": r3(t0 + (t1 - t0) * acc / total), "x": r3(p[0]), "y": r3(p[1]), "ease": "linear"})
        if facing is None:
            facing = R_ if pts[-1][0] > p0[0] else L_
        self.act("walk", facing, t0, t1)

    def pos(self, t):
        return b.sample_path(self.path, t)


# ======================================================================
# 镜头：停住（缓移）与跟走两种段
# ======================================================================
def smootherstep(u):
    u = min(1.0, max(0.0, u))
    return u * u * u * (u * (6 * u - 15) + 10)


class Camera:
    """镜头按时间排的一串段：
    hold(t0, t1, f0, f1=None)：停住，f0 → f1 匀速微动（不给 f1 时自动给一个 8 画面像素/秒的横移，避免定格）；
    两段 hold 之间自动补过渡：这段时间里小炸在走就跟着他（相对小炸平滑位置的偏移渐变），否则 smootherstep。
    via(t, f)：过渡途中的一个落点（例：走路途中拉远看路线）。"""

    def __init__(self, route, start_keys):
        self.route = route
        self.keys = list(start_keys)
        self.segs = []  # (kind, t0, t1, f0, f1)

    def hold(self, t0, t1, f0, f1=None, still=False):
        if f1 is None:
            f1 = f0 if still else None
        self.segs.append(["hold", t0, t1, tuple(f0), tuple(f1) if f1 else None])

    def beats(self, t0, t1, f, marks, move=1.1):
        """一站里随内容落下的小幅镜头移动：marks = [(t, dx, dy, dz)]，t 起 move 秒移到 基准取景 + (dx, dy 画面像素, 缩放 ×(1+dz))。
        相邻两次的位移差不到 160 画面像素、缩放差不到 2%（检查工具算“微移”，小炸在做动作就行）；推近更多要他在指。"""
        def at(dx, dy, dz):
            return (f[0] + dx / f[2], f[1] + dy / f[2], round(f[2] * (1 + dz), 4))

        def acts(a, b):
            return {x["action"] for x in self.route.acts if x["start"] < b and x["end"] > a}
        cur, ts = (0.0, 0.0, 0.0), t0
        for t, dx, dy, dz in marks:
            if t > ts + 1e-6:
                self.hold(ts, t, at(*cur))
            elif cur != (0.0, 0.0, 0.0) or t < ts - 1e-6:
                print(f"!! 镜头节拍 {t0}–{t1}：{t} 处上一次移动还没停（到 {ts:.2f}），两次连成一次")
            # 检查工具第 2 条：站着时缩放一次变不到 2%；推近更多要他在指，拉远要他在走或挥手
            names = acts(t, t + move)
            r = (1 + dz) / (1 + cur[2])
            if r < 0.982 and not names & {"walk", "wave", "cheer"}:
                dz = round((1 + cur[2]) * 0.982 - 1, 4)
            elif r > 1.018 and not names & {"walk", "point", "present", "push"}:
                dz = round((1 + cur[2]) * 1.018 - 1, 4)
            cur, ts = (dx, dy, dz), t + move
        if ts > t1 + 1e-6:
            print(f"!! 镜头节拍 {t0}–{t1}：最后一次移动到 {ts:.2f} 才停，晚于段末")
        self.hold(ts, t1, at(*cur))

    def via(self, t, f):
        self.segs.append(["via", t, t, tuple(f), tuple(f)])

    def curve(self, t0, t1, fn):
        """自定义一段镜头：fn(u) → (中心 x, 中心 y, 缩放)，u 从 0 到 1（片尾围着一点拉远看全貌用）。"""
        self.segs.append(["curve", t0, t1, tuple(fn(0.0)), tuple(fn(1.0)), fn])

    def walking(self, t0, t1):
        """t0–t1 里小炸走路的时长占比。"""
        tot = 0.0
        for a in self.route.acts:
            if a["action"] == "walk":
                tot += max(0.0, min(t1, a["end"]) - max(t0, a["start"]))
        return tot / max(1e-9, t1 - t0)

    def build(self, t_end):
        segs = sorted(self.segs, key=lambda s: s[1])
        # 自动微动：没给终点的停住段，往下一段的方向横移 8 画面像素/秒
        for i, s in enumerate(segs):
            if s[0] == "hold" and s[4] is None:
                f0 = s[3]
                nxt = next((q for q in segs[i + 1:]), None)
                dirn = 1 if nxt is None or nxt[3][0] >= f0[0] else -1
                dx = dirn * 8.0 * (s[2] - s[1]) / f0[2]
                s[4] = (f0[0] + dx, f0[1], f0[2])
        keys = self.keys
        k_last = keys[-1]
        prev = (k_last["t"], (k_last["x"], k_last["y"], k_last["scale"]))
        step = 1 / 30
        for s in segs:
            kind, t0, t1, f0, f1 = s[:5]
            # 过渡 prev → (t0, f0)
            ta, fa = prev
            if t0 > ta + 1e-6:
                self._transition(ta, fa, t0, f0, step)
            elif abs(t0 - ta) < 1e-6 and max(abs(fa[0] - f0[0]), abs(fa[1] - f0[1])) > 0.5:
                raise SystemExit(f"镜头 {t0} 处首尾相接但取景不同：{fa} → {f0}")
            if kind == "curve":
                n = max(1, int(round((t1 - t0) / step)))
                for i in range(1, n + 1):
                    self._add(t0 + (t1 - t0) * i / n, s[5](i / n))
                prev = (t1, f1)
            elif kind == "hold" and t1 > t0 + 1e-6:
                n = max(1, int(round((t1 - t0) / step)))
                for i in range(1, n + 1):
                    u = i / n
                    self._add(t0 + (t1 - t0) * u, tuple(f0[j] + (f1[j] - f0[j]) * u for j in range(2)) + (math.exp(math.log(f0[2]) + (math.log(f1[2]) - math.log(f0[2])) * u),))
                prev = (t1, f1)
            else:
                if not keys or abs(keys[-1]["t"] - t0) > 1e-6:
                    self._add(t0, f0)
                prev = (t0, f0)
        if prev[0] < t_end - 1e-6:
            self._add(t_end, prev[1])
        return keys

    def _add(self, t, f):
        self.keys.append({"t": r3(t), "x": r3(f[0]), "y": r3(f[1]), "scale": round(f[2], 4), "ease": "linear"})

    def _transition(self, ta, fa, tb, fb, step):
        if self.walking(ta, tb) >= 0.5:
            ks = b.cam_track(self.route.path, [(ta, "abs", fa[0], fa[1], fa[2]), (tb, "abs", fb[0], fb[1], fb[2])], ta, tb, step=step)
            for k in ks:
                if k["t"] > ta + 1e-6:
                    k["ease"] = "linear"
                    self.keys.append(k)
            return
        n = max(2, int(round((tb - ta) / step)))
        for i in range(1, n + 1):
            u = i / n
            e = smootherstep(u)
            sc = math.exp(math.log(fa[2]) + (math.log(fb[2]) - math.log(fa[2])) * e)
            self._add(ta + (tb - ta) * u, (fa[0] + (fb[0] - fa[0]) * e, fa[1] + (fb[1] - fa[1]) * e, sc))


def frame_for(feet, facing_box=None, s=0.8, feet_y=560, u=None):
    """取景：小炸脚底 feet=(x, y) 在屏幕高 feet_y、横向 u（默认居中偏一点）；返回 (中心 x, 中心 y, 缩放)。"""
    fx, fy = feet
    cy = fy - (feet_y - 360) / s
    cx = fx if u is None else fx - (u - 640) / s
    return (r3(cx), r3(cy), s)


def frame_box(box, zig=None, pad=40, feet_y_max=565, s_min=0.5, s_max=1.05, top_pad=30):
    """取景：把 box（画布外框）整块放在字幕带以上、画面以内；zig=(x, y) 时小炸整个人也在画内且脚底不进字幕带。
    返回 (中心 x, 中心 y, 缩放)。"""
    x0, y0, x1, y1 = box
    if zig:
        zx, zy = zig
        x0, x1 = min(x0, zx - 110), max(x1, zx + 110)
        y0 = min(y0, zy - ZIG_TOP)
        y1 = max(y1, zy)
    w, h = x1 - x0 + 2 * pad, y1 - y0 + pad + top_pad
    usable_h = (TAPE[1] - 10) if not zig else feet_y_max
    s = min(SCREEN_W / w, usable_h / h, s_max)
    s = max(s, s_min)
    cx = (x0 + x1) / 2
    top = y0 - top_pad
    cy = top + 360 / s
    return (r3(cx), r3(cy), round(s, 4))


# ======================================================================
# 音效
# ======================================================================
def sfx(route, at, name, vol):
    route.sound(at, name, vol)


# ======================================================================
# 自查
# ======================================================================
def cam_at(keys, t):
    return b.sample_cam(keys, t)


def to_screen(c, x, y):
    cx, cy, s = c
    return (x - cx) * s + 640, (y - cy) * s + 360


def check_walks(route, t0, t1):
    probs = []
    path = route["zig"]["path"]
    for a in route["zig"]["actions"]:
        if a["action"] != "walk" or a["end"] <= t0 or a["start"] >= t1:
            continue
        pts = [p for p in path if a["start"] - 1e-6 <= p["t"] <= a["end"] + 1e-6]
        x0 = b.sample_path(path, a["start"])[0]
        x1 = b.sample_path(path, a["end"])[0]
        v = abs(x1 - x0) / (a["end"] - a["start"])
        if not (60 <= v <= 420):
            probs.append(f"走 {a['start']}–{a['end']} 横向 {v:.0f} 画布像素/秒，超出 60–420")
        if (x1 - x0) * (1 if a["facing"] == R_ else -1) < 0:
            probs.append(f"走 {a['start']}–{a['end']} 朝向 {a['facing']} 与移动方向相反")
        for p, q in zip(pts, pts[1:]):
            dx, dy = abs(q["x"] - p["x"]), abs(q["y"] - p["y"])
            if dy > 1 and (dx < 1 or dy / dx > MAX_SLOPE + 1e-6):
                probs.append(f"走 {a['start']}–{a['end']} 有一段坡太陡（{p['x']},{p['y']} → {q['x']},{q['y']}）")
    acts = route["zig"]["actions"]
    for p, q in zip(acts, acts[1:]):
        if abs(p["end"] - q["start"]) > 1e-6:
            probs.append(f"动作不首尾相接：{p} → {q}")
    return probs


def check_zig_in_frame(route, t0, t1, step=1 / 30):
    keys, path = route["camera"]["keys"], route["zig"]["path"]
    bad = []
    t = t0
    while t <= t1:
        c = cam_at(keys, t)
        zx, zy = b.sample_path(path, t)
        sx, feet = to_screen(c, zx, zy)
        head = to_screen(c, zx, zy - ZIG_TOP)[1]
        if sx < 70 or sx > 1210 or head < 0 or feet > 712:
            bad.append(f"{t:.2f}s x={sx:.0f} 头={head:.0f} 脚={feet:.0f}")
        t += step
    return [f"小炸出画 {len(bad)} 帧，例：" + "；".join(bad[:5])] if bad else []


def check_camera_moves(route, t0, t1, fps=60):
    """同检查工具第 2 条（镜头只因小炸而动）的口径，在构建时先查一遍（小炸位置按路线，不按动作库的步子）。"""
    keys, path, acts = route["camera"]["keys"], route["zig"]["path"], route["zig"]["actions"]
    n = int(round((t1 - t0) * fps))
    ts = [t0 + i / fps for i in range(n + 1)]
    cs = [cam_at(keys, t) for t in ts]
    still = []
    for a, c in zip(cs, cs[1:]):
        pan = math.hypot(c[0] - a[0], c[1] - a[1]) * c[2] * fps
        z = math.log(c[2] / a[2]) * fps
        still.append(pan < 30.0 and abs(z) < 0.02)
    probs, i = [], 0
    while i < len(still):
        if still[i]:
            i += 1
            continue
        j = i
        while j < len(still) and not still[j]:
            j += 1
        c0 = cs[i]
        seg = cs[i: j + 1]
        pans = [math.hypot(c[0] - c0[0], c[1] - c0[1]) * (c[2] + c0[2]) / 2 for c in seg]
        lzs = [math.log(c[2] / c0[2]) for c in seg]
        k = max(range(len(seg)), key=lambda q: pans[q])
        kz = max(range(len(seg)), key=lambda q: abs(lzs[q]))
        pan, lz = pans[k], lzs[kz]
        ta, tb = ts[i], ts[j]
        i = j
        if pan < 32.0 and abs(lz) < 0.02:
            continue

        def view(c):
            hw, hh = 640 / c[2], 360 / c[2]
            return (c[0] - hw, c[1] - hh, c[0] + hw, c[1] + hh)

        def contain(a, b):
            ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0])) * max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
            return ix / ((a[2] - a[0]) * (a[3] - a[1]))
        va, vz = view(c0), view(seg[kz])
        zoom_like = abs(lz) >= 0.02 and (contain(vz, va) if lz > 0 else contain(va, vz)) >= 0.85
        names = {a["action"] for a in acts if a["start"] < tb and a["end"] > ta}
        plen = 0.0
        prev = b.sample_path(path, ta)
        for q in range(1, 21):
            cur = b.sample_path(path, ta + (tb - ta) * q / 20)
            plen += math.hypot(cur[0] - prev[0], cur[1] - prev[1])
            prev = cur
        moved = plen >= 20 or "walk" in names
        if pan >= 160 and not zoom_like:
            ca, cb = cs[0 + int(round((ta - t0) * fps))], seg[k]
            fa, fb = b.sample_path(path, ta), b.sample_path(path, ta + k / fps)
            cl = math.hypot(cb[0] - ca[0], cb[1] - ca[1])
            along = ((fb[0] - fa[0]) * (cb[0] - ca[0]) + (fb[1] - fa[1]) * (cb[1] - ca[1])) / cl
            if along < 0.25 * cl:
                probs.append(f"镜头 {ta:.2f}–{tb:.2f} 平移 {pan:.0f} 画面像素，小炸沿镜头方向只走 {max(along, 0):.0f}（要 {0.25 * cl:.0f}）")
        elif lz >= 0.02:
            if not (moved or names & {"point", "present", "push"}):
                probs.append(f"镜头 {ta:.2f}–{tb:.2f} 推近 ×{math.exp(lz):.3f}，小炸没走也没指（{sorted(names)}）")
        elif lz <= -0.02:
            if not (moved or names & {"wave", "cheer"}):
                probs.append(f"镜头 {ta:.2f}–{tb:.2f} 拉远 ×{math.exp(lz):.3f}，小炸没走（{sorted(names)}）")
        elif not (moved or names - {"idle"}):
            probs.append(f"镜头 {ta:.2f}–{tb:.2f} 微移，小炸没有动作")
    return probs


def check_reveals(route, t0, t1, delay=0.9):
    """内容显现后 delay 秒：整块在画内、在字幕带以上（只查要读的块）。"""
    keys = route["camera"]["keys"]
    probs = []
    for blk in BLOCKS.items:
        if not (t0 <= blk["at"] < t1) or not blk["read"] or blk["station"] is None:
            continue
        t = blk["at"] + delay
        c = cam_at(keys, t)
        x0, y0, x1, y1 = blk["box"]
        sx0, sy0 = to_screen(c, x0, y0)
        sx1, sy1 = to_screen(c, x1, y1)
        vis = max(0, min(sx1, SCREEN_W) - max(sx0, 0)) * max(0, min(sy1, TAPE[1]) - max(sy0, 0))
        tot = max(1e-9, (sx1 - sx0) * (sy1 - sy0))
        if vis < 0.9 * tot:
            probs.append(f"{blk['id']} 显现（{blk['at']:.2f}）后 {delay} 秒只有 {vis / tot:.0%} 在画内、字幕带以上")
    return probs


def check_caption_band(route, words, t0, t1, step=0.05):
    """字幕胶带下面不压站点内容（按最宽三行胶带，偏严；只在有字幕的时候查）。"""
    keys = route["camera"]["keys"]
    sents = [(s["start"], s["end"]) for s in words["sentences"]]
    tape_area = (TAPE[2] - TAPE[0]) * (TAPE[3] - TAPE[1])
    hits = []
    t = t0
    while t <= t1:
        if any(a <= t <= e for a, e in sents):
            c = cam_at(keys, t)
            area, who = 0.0, None
            for blk in BLOCKS.items:
                if blk["station"] is None or blk["at"] > t or (blk["until"] is not None and t >= blk["until"]):
                    continue
                x0, y0, x1, y1 = blk["box"]
                sx0, sy0 = to_screen(c, x0, y0)
                sx1, sy1 = to_screen(c, x1, y1)
                o = max(0, min(sx1, TAPE[2]) - max(sx0, TAPE[0])) * max(0, min(sy1, TAPE[3]) - max(sy0, TAPE[1]))
                if o > 0:
                    area += o
                    who = blk["id"]
            if area > 0.005 * tape_area:
                hits.append((t, area / tape_area, who))
        t += step
    runs = []
    for h in hits:
        if runs and h[0] - runs[-1][-1][0] <= step * 1.5:
            runs[-1].append(h)
        else:
            runs.append([h])
    out = []
    for r in runs:
        if r[-1][0] - r[0][0] >= 0.1:
            w = max(r, key=lambda q: q[1])
            out.append(f"{r[0][0]:.2f}–{r[-1][0]:.2f} 字幕带下压着站点内容，最多 {w[1]:.1%}（{w[2]}）")
    return out


def check_revisits(layout, route):
    """同预演报告的回访口径：同一站点后来的每个停留点，都要和第一次来时的某个停留点位置、取景相同。"""
    regs = [(s["id"], s["region"]) for s in layout["stations"]]

    def station_at(x, y):
        for sid, r in regs:
            if r["x"] <= x <= r["x"] + r["width"] and r["y"] <= y <= r["y"] + r["height"]:
                return sid
        return None

    path, keys = route["zig"]["path"], route["camera"]["keys"]
    pts = [{"t": 0, "x": path[0]["x"], "y": path[0]["y"]}] + path + [{"t": route["duration"], "x": path[-1]["x"], "y": path[-1]["y"]}]
    raw = []
    for a, c in zip(pts, pts[1:]):
        if a["x"] != c["x"] or a["y"] != c["y"] or c["t"] <= a["t"]:
            continue
        if raw and raw[-1]["end"] == a["t"] and raw[-1]["x"] == a["x"] and raw[-1]["y"] == a["y"]:
            raw[-1]["end"] = c["t"]
        else:
            raw.append({"start": a["t"], "end": c["t"], "x": a["x"], "y": a["y"]})
    stops = []
    for s in raw:
        if s["end"] - s["start"] < 0.5:
            continue
        k = next((k for k in keys if s["start"] <= k["t"] <= s["end"]), None)
        at = k["t"] if k else s["end"]
        stops.append({**s, "station": station_at(s["x"], s["y"]), "cam": cam_at(keys, at)})
    visits = []
    for s in stops:
        if not s["station"]:
            continue
        if visits and visits[-1][0] == s["station"]:
            visits[-1][1].append(s)
        else:
            visits.append((s["station"], [s]))
    probs = []
    for sid in dict.fromkeys(v[0] for v in visits):
        vs = [v[1] for v in visits if v[0] == sid]
        for v in vs[1:]:
            for s in v:
                if not any(math.hypot(f["x"] - s["x"], f["y"] - s["y"]) < 0.5 and math.hypot(f["cam"][0] - s["cam"][0], f["cam"][1] - s["cam"][1]) < 0.5
                           and abs(f["cam"][2] - s["cam"][2]) < 0.001 for f in vs[0]):
                    probs.append(f"回访 {sid} 不一致：{s['start']:.2f} 停在 ({s['x']}, {s['y']}) 镜头 {tuple(round(v, 3) for v in s['cam'])}")
    return probs, stops


def stands(route, t0, t1, longest=10.0):
    """原地站超过 longest 秒的段。"""
    path = route["zig"]["path"]
    out = []
    cur = None
    for a, c in zip(path, path[1:]):
        if a["x"] == c["x"] and a["y"] == c["y"]:
            cur = (cur[0] if cur else a["t"], c["t"])
        else:
            if cur and cur[1] - cur[0] > longest and cur[1] > t0 and cur[0] < t1:
                out.append(f"{cur[0]:.2f}–{cur[1]:.2f} 原地站 {cur[1] - cur[0]:.1f} 秒")
            cur = None
    if cur and cur[1] - cur[0] > longest and cur[1] > t0 and cur[0] < t1:
        out.append(f"{cur[0]:.2f}–{cur[1]:.2f} 原地站 {cur[1] - cur[0]:.1f} 秒")
    return out


# ======================================================================
# 一章的工作台：小炸动作 + 由他送到的内容
# ======================================================================
HAND_DY, PEN_TIP, POINTER_TIP, UP_TIP, SLAP_REACH = b.HAND_DY, b.PEN_TIP, b.POINTER_TIP, b.UP_TIP, b.SLAP_REACH
fade, wipe, draw, spring, show, pop, slam, land = b.fade, b.wipe, b.draw, b.spring, b.show, b.pop, b.slam, b.land
text, image, path, stroke = b.text, b.image, b.path, b.stroke


def slapped(t, rot1=0.0, rot0=None, dy=-30, s0=1.14):
    """P06 起的“贴”：同开头的 b.slapped（落下、压平、转正），但不透明度在 0.2 秒里匀速变满。
    开头那版 0.12 秒、缓动，大卡（整页剪报、黑板）会在一帧里变化太多，检查工具第 1 条判成画面突变。"""
    a = b.slapped(t, rot1, rot0, dy, s0)
    a["opacity"] = {"keys": [{"t": r3(t - 0.12), "v": 0}, {"t": r3(t + 0.08), "v": 1}]}
    for k in ("translateY", "scale", "rotate"):
        a[k]["keys"][0]["t"] = r3(t - 0.12)
    a["show"] = show(t - 0.12)
    return a
wobbly_ellipse, wobbly_line, curve_arrow, arrow_head, scribble, pts_d = b.wobbly_ellipse, b.wobbly_line, b.curve_arrow, b.arrow_head, b.scribble, b.pts_d


def tip(feet, facing, off):
    """道具尖（笔、教鞭）的画布坐标。feet=(x, y)。"""
    x, y = feet
    return (x + off[0] * (1 if facing == R_ else -1), y + off[1])


def hide(t, d=0.25):
    """从 t 起淡出（只用在镜头已经离开、看不见的地方，或被别的纸盖住时）。"""
    return {"keys": [{"t": r3(t), "v": 1}, {"t": r3(t + d), "v": 0}]}


class Ctx:
    """一章的工作台。route：小炸路线（Route）；cam：Camera；st：{站点 id: Station}。"""

    def __init__(self, route, cam, stations):
        self.r = route
        self.cam = cam
        self.st = stations

    # ---- 动作 ----
    def feet(self, t=None):
        if t is None:
            p = self.r.path[-1]
            return (p["x"], p["y"])
        return self.r.pos(t)

    def act(self, name, facing, t0, t1):
        self.r.act(name, facing, t0, t1)

    def walk(self, x, t0, t1, y=None, facing=None):
        y = self.r.path[-1]["y"] if y is None else y
        self.r.walk_pts([(x, y)], t0, t1, facing)

    def walk_pts(self, pts, t0, t1, facing=None):
        self.r.walk_pts(pts, t0, t1, facing)

    def slap(self, t0, facing, d=0.8, sound=0.44):
        """贴：动作 t0–t0+d，返回落到纸上的时刻（开始后 0.3 秒）。"""
        self.r.act("slap", facing, t0, t0 + d)
        self.r.sound(t0 + 0.3, "thump", sound)
        return r3(t0 + 0.3)

    def point(self, t0, t1, facing, item=None):
        self.r.act("point", facing, t0, t1)
        if item:
            self.r.hold(item, t0 + 0.05, t1 - 0.05)

    def stay(self, t):
        self.r.stay(t)

    def sound(self, at, name, vol):
        self.r.sound(at, name, vol)

    # ---- 内容 ----
    def put(self, sid, e, box=None, at=None, until=None, read=True):
        return self.st[sid].add(e, box, at, until, read)

    def slap_sheet(self, sid, id_, area, name, t_land, facing, feet=None, top=None, width=None, rot=0.0, tapes=(), children=(),
                   shadow=True, gap=0, extra=None, read=True, until=None):
        """小炸贴上一张纸卡：卡面靠他那一边离脚底 SLAP_REACH（+gap），卡面上沿 top（默认让卡面下沿在手的高度往下 40）。
        返回 (元素, 卡面外框)。"""
        fx, fy = feet or self.feet(t_land)
        w, h, dx, dy, cw, ch, k = sheet_box(area, name, width)
        if top is None:
            top = fy + HAND_DY + 40 - ch
        if facing == R_:
            cx0 = fx + SLAP_REACH + gap
        else:
            cx0 = fx - SLAP_REACH - gap - cw
        e, box = sheet(id_, area, name, cx0 - dx, top - dy, width, tapes, children, None, shadow)
        anim = slapped(t_land, rot1=rot)
        if extra:
            anim.update(extra)
        e.update(anim)
        self.put(sid, e, box, t_land, until, read)
        return e, box
