"""第 08 步镜头规划（build08.py 调用）：整片镜头按段表重排。

- 到站：镜头和小炸同时到站，取景照第 06 步的站点取景（回访一致只比到站那一刻的取景）。
- 站内：按本站内容的显现分成几拍，每拍挑一个“读得清”的取景，两拍之间：
    推近：新取景在当前画面里（≥ 90%）、放大 ≥ 3%，且这时小炸在指或展示（point / present）——快推（约 1.1 秒）；
    缓移：其余（横移、拉回）一律慢到检查工具当作静止的速度（画面平移 ≤ 34 像素/秒、缩放 ≤ 1.5%/秒，1080 高）。
  取景的约束：要读的卡整张在画里；有口播停顿的那几拍，小炸精灵外框至少 60% 在画里（规则 5 要 50%）；其余时候推近可以让他出画（每秒扣一点分）；这一拍里出现的字幕胶带底下不压任何纸面内容（规则 7）；
  不出站点区域（镜头落点仍是本站，规则 4）。每拍在几个候选取景里用动态规划挑：放大得多、停得久的分高，动得多扣一点。
- 离站：走路时镜头跟着走（离站后 0.2 秒起，到站时停稳）；坐纸飞机时镜头跟飞（中途拉远看清跨了几行，落地时停在新站取景）。
- 片尾：保留第 06 步的全景拉远（挥手时）。
段表的每个运动段都挂在动作、路径点或词上（表达式），整轨重录后跟着走。
"""
import json, math, re, subprocess
from pathlib import Path

FPS = 60
W, H = 1920, 1080
ZIG_H = 500
SPR_W, SPR_H, FEET_X, FEET_Y = 644, 874, 322, 849
ZS = ZIG_H / SPR_H
PAN_MAX = 40.0  # 画面像素/秒（检查工具静止阈值 45，留余量）
ZOOM_MAX = 0.018  # 每秒（阈值 0.02）
PUSH_ACTIONS = {"point", "present", "push"}
ZIG_VISIBLE = 0.6
PAUSE = 0.45  # 口播停顿（秒）：检查工具第 5 条按 0.5 秒算，留一点余量
ZIG_OUT_COST = 0.15  # 小炸不在画里（外框不到一半）每秒扣的分：推得够近才值得让他出画
TAPE_PAD = 16  # 胶带外框外扩（画面像素）：撕边、投影
MISS = 4.0  # 一拍的内容每有 100% 不在画里，每秒扣的分（和推近 e 倍每秒得 1 分相当）
DEBUG = False  # 打印每次到访的候选取景和动态规划（调试用）
STEP = 100  # 退一步：画布像素
STEP_TIME = 1.0  # 退一步、回来各用的秒数：起步转身约 0.2 秒、停步收脚约 0.22 秒不算走，实际约 170 像素/秒，在动作库 60–420 的中间（太短会滑步）
STEP_COST = 1.5  # 每退一步扣的分：少用，不让小炸来回晃
MIN_HOLD = 0.3  # 两次运动之间至少停这么久（底座警告停留段短于 0.2 秒：刚停就又动，像顿了一下）
HERE = Path(__file__).resolve().parent
EP = HERE.parent
STAGE = EP.parent.parent / "stage"


# ---------------------------------------------------------------- 基础

def view(f):
    cx, cy, s = f
    w, h = W / s, H / s
    return (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)


def inter(a, b):
    return max(0.0, min(a[2], b[2]) - max(a[0], b[0])) * max(0.0, min(a[3], b[3]) - max(a[1], b[1]))


def area(r):
    return max(0.0, r[2] - r[0]) * max(0.0, r[3] - r[1])


def union(rs):
    return (min(r[0] for r in rs), min(r[1] for r in rs), max(r[2] for r in rs), max(r[3] for r in rs))


def zig_box(fx, fy):
    return (fx - FEET_X * ZS, fy - FEET_Y * ZS, fx + (SPR_W - FEET_X) * ZS, fy + (SPR_H - FEET_Y) * ZS)


def png_size(path):
    with open(path, "rb") as f:
        head = f.read(24)
    return int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")


class Assets:
    def __init__(self, media):
        self.media = Path(media)
        self.cache = {}

    def aspect(self, src):
        if isinstance(src, dict):
            src = (src.get("steps") or src.get("keys"))[0]["v"]
        if src not in self.cache:
            p = self.media / src[len("@paper/"):] if src.startswith("@paper/") else self.media / src
            if src.startswith("@paper/"):
                p = self.media / "paper" / src[len("@paper/"):]
            w, h = png_size(p)
            self.cache[src] = h / w
        return self.cache[src]


def el_rect(el, assets, ox=0.0, oy=0.0):
    """元素在画布上的外框（不计旋转）；算不出返回 None。"""
    x = el.get("x", 0)
    y = el.get("y", 0)
    if not isinstance(x, (int, float)) or not isinstance(y, (int, float)):
        return None
    x, y = ox + x, oy + y
    t = el["type"]
    if t == "part":
        p = el["params"]
        w = p.get("width")
        if el["part"] in ("patch", "sticky-note") and w:
            h = p.get("height") or w * assets.aspect(p["src"])
            return (x, y, x + w, y + h)
        return None
    if t == "image":
        w = el.get("width")
        if not isinstance(w, (int, float)):
            return None
        h = el.get("height") if isinstance(el.get("height"), (int, float)) else w * assets.aspect(el["src"])
        return (x, y, x + w, y + h)
    if t in ("path", "placeholder", "inkCard") and isinstance(el.get("width"), (int, float)) and isinstance(el.get("height"), (int, float)):
        return (x, y, x + el["width"], y + el["height"])
    if t == "group":
        rs = [r for ch in el.get("children", []) if (r := el_rect(ch, assets, x, y))]
        if isinstance(el.get("width"), (int, float)) and isinstance(el.get("height"), (int, float)):
            rs.append((x, y, x + el["width"], y + el["height"]))
        return union(rs) if rs else None
    return None


def windows(el, duration):
    sh = el.get("show")
    if not sh:
        return [(0.0, duration)]
    return [(w.get("from", 0.0), w.get("to", duration)) for w in sh]


class Scene:
    """编译后的本期数据：站点、元素外框与出现时段、小炸停留、动作、字幕胶带。"""

    def __init__(self, data_dir, media, work):
        self.layout = json.loads((data_dir / "layout.json").read_text())
        self.route = json.loads((data_dir / "route.json").read_text())
        self.words = json.loads((data_dir / "words.json").read_text())
        self.duration = self.route["duration"]
        assets = Assets(media)
        self.stations = {}
        self.items = []  # (station, id, rect, windows, reveal)
        for st in self.layout["stations"]:
            r = st["region"]
            self.stations[st["id"]] = (r["x"], r["y"], r["x"] + r["width"], r["y"] + r["height"])
            for el in st["elements"]:
                rect = el_rect(el, assets, r["x"], r["y"])
                if rect is None:
                    continue
                ws = windows(el, self.duration)
                self.items.append(dict(station=st["id"], id=el.get("id"), rect=rect, wins=ws, reveal=ws[0][0]))
        out = subprocess.run(["npx", "tsx", str(HERE / "tapes08.ts"), str(data_dir / "words.json"), str(data_dir / "route.json")],
                             cwd=STAGE, capture_output=True, text=True, check=True).stdout
        self.tapes = json.loads(out)
        self.acts = self.route["zig"]["actions"]
        ws = [w for s in self.words["sentences"] for line in s["lines"] for w in line]
        self.pauses = [(a["end"], b["start"]) for a, b in zip(ws, ws[1:]) if b["start"] - a["end"] >= PAUSE]

    def zig_need(self, t0, t1):
        """这段时间里有口播停顿（检查工具第 5 条：停顿时镜头静止，小炸要在画里）就要小炸在画里，否则不硬要"""
        return ZIG_VISIBLE if any(a < t1 and b > t0 for a, b in self.pauses) else 0.0

    def visible(self, station, t0, t1):
        reg = self.stations[station]
        return [it["rect"] for it in self.items
                if inter(it["rect"], reg) > 0 and any(a < t1 and b > t0 for a, b in it["wins"])]

    def tapes_in(self, t0, t1):
        return [tp for tp in self.tapes if tp["start"] < t1 and tp["end"] > t0]

    def push_action(self, t0, t1):
        return [a for a in self.acts if a["action"] in PUSH_ACTIONS and t0 <= a["start"] <= t1]

    def acts_over(self, t0, t1):
        return [a for a in self.acts if a["start"] < t1 and a["end"] > t0]


# ---------------------------------------------------------------- 取景约束

def zig_frac(f, feet):
    b = zig_box(*feet)
    return inter(view(f), b) / area(b)


def tape_clear(f, rects, tapes):
    v = view(f)
    s = f[2]
    for tp in tapes:
        box = (v[0] + (tp["x0"] - TAPE_PAD) / s, v[1] + (tp["y0"] - TAPE_PAD) / s, v[0] + (tp["x1"] + TAPE_PAD) / s, v[1] + (tp["y1"] + TAPE_PAD) / s)
        for r in rects:
            if inter(box, r) > 1.0:
                return False
    return True


def ok_frame(f, region, feet, target, rects, tapes, margin=26, zig_min=None):
    v = view(f)
    if v[0] < region[0] - 0.5 or v[1] < region[1] - 0.5 or v[2] > region[2] + 0.5 or v[3] > region[3] + 0.5:
        return False
    if target is not None:
        m = margin / f[2] * 1.5
        if target[0] - m < v[0] or target[1] - m < v[1] or target[2] + m > v[2] or target[3] + m > v[3]:
            return False
    if zig_frac(f, feet) < (ZIG_VISIBLE if zig_min is None else zig_min):
        return False
    return tape_clear(f, rects, tapes)


def best_frame(region, feet, target, rects, tapes, s_lo, s_hi, s_step=0.02, zig_min=None):
    """在 [s_lo, s_hi] 里找最大的缩放，使取景满足全部约束；同一缩放下取离目标中心最近的。"""
    tc = ((target[0] + target[2]) / 2, (target[1] + target[3]) / 2)
    s = s_hi
    while s >= s_lo - 1e-9:
        w, h = W / s, H / s
        xs = (max(region[0] + w / 2, target[2] - w / 2 + 40 / s), min(region[2] - w / 2, target[0] + w / 2 - 40 / s))
        ys = (max(region[1] + h / 2, target[3] - h / 2 + 40 / s), min(region[3] - h / 2, target[1] + h / 2 - 40 / s))
        if xs[0] <= xs[1] and ys[0] <= ys[1]:
            cands = []
            nx = max(1, int((xs[1] - xs[0]) / 12))
            ny = max(1, int((ys[1] - ys[0]) / 12))
            for i in range(nx + 1):
                cx = xs[0] + (xs[1] - xs[0]) * i / nx
                for j in range(ny + 1):
                    cy = ys[0] + (ys[1] - ys[0]) * j / ny
                    cands.append(((cx - tc[0]) ** 2 + (cy - tc[1]) ** 2, cx, cy))
            cands.sort()
            for _, cx, cy in cands:
                f = (round(cx, 1), round(cy, 1), round(s, 4))
                if ok_frame(f, region, feet, target, rects, tapes, zig_min=zig_min):
                    return f
        s -= s_step
    return None


# ---------------------------------------------------------------- 运动

def lerp_f(a, b, u):
    s = math.exp(math.log(a[2]) + (math.log(b[2]) - math.log(a[2])) * u)
    return (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, s)


def drift_seconds(a, b):
    """缓移要多久：画面平移按两头较大的缩放算，梯形速度（头尾各 0.5 秒加减速）。"""
    pan = math.hypot(b[0] - a[0], b[1] - a[1]) * max(a[2], b[2])
    zoom = abs(math.log(b[2] / a[2]))
    d = max(pan / PAN_MAX, zoom / ZOOM_MAX)
    return 0.0 if d < 1e-6 else d + 0.5


def trapezoid(x, d, ramp=0.5):
    """匀速运动加 ramp 秒加减速，x 是秒，返回进度 0–1。"""
    if d <= 2 * ramp:
        u = x / d
        return u * u * (3 - 2 * u)
    v = 1 / (d - ramp)
    if x < ramp:
        return 0.5 * v * x * x / ramp
    if x > d - ramp:
        y = d - x
        return 1 - 0.5 * v * y * y / ramp
    return 0.5 * v * ramp + v * (x - ramp)


def cubic(u):
    return 4 * u ** 3 if u < 0.5 else 1 - (-2 * u + 2) ** 3 / 2


def samples_for(a, b, d, profile, step=0.1):
    n = max(2, int(math.ceil(d / step)))
    out = []
    for i in range(n + 1):
        x = d * i / n
        u = profile(x, d)
        cx, cy, s = lerp_f(a, b, u)
        out.append([round(x, 3), round(cx, 1), round(cy, 1), round(s, 5)])
    return out


def fast_profile(x, d):
    return cubic(x / d)


def contain(inner, outer):
    vi, vo = view(inner), view(outer)
    return inter(vi, vo) / area(vi)


def move_ok(scene, station, feet, a, b, t0, d, keep=None, keep_until=-1.0):
    """运动途中每 0.2 秒查一次：字幕不压内容、小炸在画里、keep（上一拍的卡）在 keep_until 之前一直在画里。"""
    region = scene.stations[station]
    n = max(1, int(d / 0.2))
    for i in range(n + 1):
        u = i / n
        f = lerp_f(a, b, u)
        t = t0 + d * u
        rects = scene.visible(station, t - 0.1, t + 0.1)
        tapes = scene.tapes_in(t - 0.1, t + 0.1)
        tgt = keep if (keep is not None and t < keep_until) else None
        zmin = 0.6 if any(pa < t + 0.2 and pb > t - 0.2 for pa, pb in scene.pauses) else 0.0
        if not ok_frame(f, region, feet, tgt, rects, tapes, margin=10, zig_min=zmin):
            return False
    return True


# ---------------------------------------------------------------- 一次到访

class Visit:
    def __init__(self, station, t0, t1, feet):
        self.station, self.t0, self.t1, self.feet = station, t0, t1, feet


def visits_of(scene):
    path = scene.route["zig"]["path"]
    out = []
    i = 0
    while i < len(path):
        j = i
        while j + 1 < len(path) and path[j + 1]["x"] == path[i]["x"] and path[j + 1]["y"] == path[i]["y"]:
            j += 1
        t0, t1 = path[i]["t"], path[j]["t"]
        if j == len(path) - 1:
            t1 = scene.duration
        elif j == i:
            i += 1
            continue  # 路过的点（走路、飞行途中）
        feet = (path[i]["x"], path[i]["y"])
        st = next((sid for sid, r in scene.stations.items() if r[0] <= feet[0] <= r[2] and r[1] <= feet[1] <= r[3]), None)
        if st and (t1 - t0) >= 0.5:
            out.append(Visit(st, t0, t1, feet))
        i = j + 1
    return out


def station_frame(region):
    s = W / (region[2] - region[0])
    return (round((region[0] + region[2]) / 2, 1), round((region[1] + region[3]) / 2, 1), round(s, 5))


def phases_of(scene, v, t_end):
    its = sorted([it for it in scene.items if it["station"] == v.station and v.t0 - 0.6 <= it["reveal"] < t_end - 0.3],
                 key=lambda it: it["reveal"])
    out = []
    for it in its:
        if out and it["reveal"] - out[-1]["t"] < 1.2:
            out[-1]["rects"].append(it["rect"]); out[-1]["ids"].append(it["id"])
        else:
            out.append(dict(t=max(it["reveal"], v.t0), rects=[it["rect"]], ids=[it["id"]]))
    for p in out:
        p["target"] = union(p["rects"])
    return out


def plan_visit(scene, v, t_end, start_frame, allow_step=True):
    """返回 [(kind, t_start, dur, from, to, action)] 和每拍取景。t_end：这次到访最后可用的时刻（离站运动开始）。"""
    region = scene.stations[v.station]
    s0 = start_frame[2]
    phases = phases_of(scene, v, t_end)
    if not phases:
        return [], []
    # 每拍的候选取景（从后往前排：每拍除了自己的最大推近，还要有“装得下下一拍取景”的母取景，下一拍才能在指的时候快推进去）
    K = len(phases)
    cands = [None] * K
    for k in reversed(range(K)):
        p = phases[k]
        tn = phases[k + 1]["t"] if k + 1 < K else t_end
        rects = scene.visible(v.station, p["t"], tn + 0.6)
        tapes = scene.tapes_in(p["t"], tn + 0.6)
        s_cap = min(1.75, s0 * 2.4)
        zmin = scene.zig_need(p["t"], tn + 0.6)
        cs = []

        def add(f):
            if f and all(abs(f[0] - c[0]) > 8 or abs(f[1] - c[1]) > 8 or abs(f[2] - c[2]) > 0.01 for c in cs):
                cs.append(f)

        best = best_frame(region, v.feet, p["target"], rects, tapes, s0, s_cap, zig_min=zmin)
        add(best)
        if best:
            for frac in (0.66, 0.33):
                sc_ = math.exp(math.log(s0) + (math.log(best[2]) - math.log(s0)) * frac)
                add(best_frame(region, v.feet, p["target"], rects, tapes, s0, sc_, 0.01, zig_min=zmin))
        if zmin < ZIG_VISIBLE:  # 不硬要小炸时，也给一个带着小炸的取景
            add(best_frame(region, v.feet, p["target"], rects, tapes, s0, s_cap))
        if ok_frame(start_frame, region, v.feet, p["target"], rects, tapes, zig_min=zmin):
            add(start_frame)
        if k > 0:
            add(best_frame(region, v.feet, union([phases[k - 1]["target"], p["target"]]), rects, tapes, s0, s_cap, zig_min=zmin))
        if k + 1 < K:
            for c in cands[k + 1][:4]:
                if c[2] <= s0 * 1.03:
                    continue
                vw = view(c)
                add(best_frame(region, v.feet, union([p["target"], vw]), rects, tapes, s0, s_cap, zig_min=zmin))
        cands[k] = cs
    if DEBUG:
        for k, cs in enumerate(cands):
            print("cands", k, phases[k]["ids"], round(phases[k]["t"], 2), cs)
    # 动态规划：state = (拍, 取景) → (分, 可动时刻, 运动, 上一取景)。
    # 分 = Σ 每拍时长 × [看得见的比例 × ln(缩放 / 到站缩放) − MISS × 看不见的比例]：推得越近、停得越久越好；
    # 也可以不跟这一拍（停在原取景，新内容在画外或半在画外），按看不见的比例扣分——拉远只能慢慢缓移（检查工具：拉远要小炸走动或挥手、欢呼），
    # 前面推得太近，后面的大件就回不来，规划在两者间取舍。
    dp = [dict() for _ in phases]

    def value(f, target, t0, t1):
        dur = max(0.0, t1 - t0)
        vis = inter(view(f), target) / area(target)
        out = ZIG_OUT_COST * dur if zig_frac(f, v.feet) < 0.5 else 0.0
        if vis > 0.995:
            return dur * math.log(f[2] / s0) - out
        return dur * (vis * math.log(f[2] / s0) - MISS * (1 - vis)) - out

    def transitions(k, fa, ta_free, fb, prev_t):
        """从 fa（ta_free 起可动）到 fb，赶在第 k 拍。返回可选的 [(运动, 到达时刻)]。"""
        p = phases[k]
        tp = p["t"]
        tn = phases[k + 1]["t"] if k + 1 < len(phases) else t_end
        if fa == fb:
            return [(None, ta_free)]
        keep = phases[k - 1]["target"] if k > 0 else None
        keep_until = (prev_t + 2.5) if k > 0 else -1
        opts = []
        pan = math.hypot(fb[0] - fa[0], fb[1] - fa[1]) * (fa[2] + fb[2]) / 2
        trig = scene.push_action(tp - 0.7, tp + 1.2)  # 显现前后的指 / 展示（纸飞机落地后的指在显现后约 1 秒）
        # 快推（检查工具判为推近：放大 ≥ 2%，且平移 < 240 画面像素或新画面 ≥ 85% 在旧画面里）
        if fb[2] >= fa[2] * 1.03 and (contain(fb, fa) >= 0.88 or pan < 200):
            for a in trig:
                t0 = max(a["start"] + 0.05, ta_free + MIN_HOLD)
                d = min(1.3, 0.8 + 2.0 * math.log(fb[2] / fa[2]))
                if t0 + d <= min(tn - 0.2, t_end - 0.2) and t0 <= tp + 1.3 and move_ok(scene, v.station, v.feet, fa, fb, t0, d):
                    opts.append((("push", t0, d, fa, fb, a), t0 + d))
                    break
        # 缓移
        d = drift_seconds(fa, fb)
        if d > 0:
            t_arr = min(tp + 1.0, tn - 0.2, t_end - 0.2)
            t0 = max(ta_free + MIN_HOLD, t_arr - d)
            if t0 + d <= min(tn - 0.2, t_end - 0.2) and move_ok(scene, v.station, v.feet, fa, fb, t0, d, keep, keep_until):
                opts.append((("drift", t0, d, fa, fb, None), t0 + d))
        # 退一步拉远：讲话中途小炸转身退一小步再回来（STEP_TIME × 2），镜头同时拉远（检查工具：拉远要小炸走动）
        if allow_step and fb[2] <= fa[2] / 1.03 and (contain(fa, fb) >= 0.88 or pan < 200):
            due = (trig[0]["start"] if trig else tp) - 0.3
            for a in sorted(scene.acts, key=lambda x: -x["start"]):
                if a["action"] != "talk" or a["start"] >= due or a["end"] <= ta_free:
                    continue
                T = round(min(a["end"], due) - 2 * STEP_TIME - 0.4, 2)
                if T < max(a["start"] + 0.3, ta_free + MIN_HOLD):
                    continue
                d = 2 * STEP_TIME
                if (move_ok(scene, v.station, v.feet, fa, fb, T, d)
                        and ok_frame(fb, region, v.feet, None, scene.visible(v.station, T + d, tp + 0.6), scene.tapes_in(T + d, tp + 0.6),
                                     zig_min=scene.zig_need(T + d, tp + 0.6))):
                    opts.append((("pullout", T, d, fa, fb, a), T + d))
                break
        return opts

    for k, p in enumerate(phases):
        tn = phases[k + 1]["t"] if k + 1 < len(phases) else t_end
        rects = scene.visible(v.station, p["t"], tn + 0.6)
        tapes = scene.tapes_in(p["t"], tn + 0.6)
        prevs = [(start_frame, dict(t_free=v.t0, score=0.0))] if k == 0 else list(dp[k - 1].items())
        targets = list(cands[k])
        for fa, _ in prevs:  # 不跟这一拍：停在原取景（字幕不能压到内容、小炸要在画里）
            if fa not in targets and ok_frame(fa, region, v.feet, None, rects, tapes, zig_min=scene.zig_need(p["t"], tn + 0.6)):
                targets.append(fa)
        for fb in targets:
            best = None
            for fa, st in prevs:
                for mv, t_arr in transitions(k, fa, st["t_free"], fb, phases[k - 1]["t"] if k else v.t0):
                    t_on = max(t_arr, p["t"])
                    cost = 0.0 if not mv else {"push": 0.05, "drift": 0.05 + 0.02 * mv[2], "pullout": STEP_COST}[mv[0]]
                    sc = st["score"] + value(fa, p["target"], p["t"], t_on) + value(fb, p["target"], t_on, tn) - cost
                    if best is None or sc > best["score"]:
                        best = dict(score=sc, t_free=t_on, move=mv, prev=fa)
            if best:
                dp[k][fb] = best
            if DEBUG:
                print("  dp", k, fb, "->", None if not best else (round(best["score"], 2), best["move"] and best["move"][:3], best["prev"]))
        if not dp[k]:
            # 都不行（原取景也会让字幕压到新内容）：停在原取景，记进报告
            last = start_frame if k == 0 else max(dp[k - 1].items(), key=lambda kv: kv[1]["score"])[0]
            dp[k][last] = dict(score=(dp[k - 1][last]["score"] if k else 0), t_free=p["t"], move=None, prev=last, stuck=True)
    # 回溯
    k = len(phases) - 1
    f = max(dp[k].items(), key=lambda kv: kv[1]["score"])[0]
    chain = []
    while k >= 0:
        st = dp[k][f]
        chain.append((k, f, st))
        f = st["prev"]
        k -= 1
    chain.reverse()
    moves = [st["move"] for _, _, st in chain if st["move"]]
    frames = [dict(t=phases[k]["t"], ids=phases[k]["ids"], frame=f, stuck=st.get("stuck", False),
                   vis=round(inter(view(f), phases[k]["target"]) / area(phases[k]["target"]), 2)) for k, f, st in chain]
    return moves, frames


# ---------------------------------------------------------------- 段表

class Anchor:
    """把绝对秒写成跟词走的表达式：最近的、不晚于它的词（段号:[序号]+秒）。"""

    def __init__(self, script, words):
        paras = [p for p in re.split(r"\n\s*\n", script.strip()) if p.strip()]
        counts = []
        for p in paras:
            n = 0
            for tok in p.split():
                if re.search(r"[A-Za-z0-9]", tok):
                    n += 1
            counts.append(n)
        flat = [w for s in words["sentences"] for line in s["lines"] for w in line]
        self.index = []
        i = 0
        for pi, n in enumerate(counts):
            name = f"P{pi + 1:02d}" if pi + 1 < 100 else f"P{pi + 1:03d}"
            for j in range(n):
                self.index.append((flat[i]["start"], name, j + 1))
                i += 1

    def expr(self, t):
        best = None
        for (ws, name, j) in self.index:
            if ws <= t + 1e-9:
                best = (ws, name, j)
            else:
                break
        if best is None:
            return f"={t:.3f}"
        ws, name, j = best
        return f"{name}:[{j}]+{round(t - ws, 3):g}"


def hold(f):
    return {"kind": "hold", "drift": [[0, f[0], f[1], f[2], "linear"], [1, f[0], f[1], f[2]]]}


def feet_at(scene, t):
    path = scene.route["zig"]["path"]
    for a, b in zip(path, path[1:]):
        if a["t"] <= t <= b["t"]:
            u = 0 if b["t"] == a["t"] else (t - a["t"]) / (b["t"] - a["t"])
            return (a["x"] + (b["x"] - a["x"]) * u, a["y"] + (b["y"] - a["y"]) * u)
    return (path[-1]["x"], path[-1]["y"])


def follow_walk(scene, fa, fb, t0, d):
    """镜头跟走：起止取景之间按 smoothstep 过渡，途中小炸要出画时把画面中心往他那边挪（外框留在画里），从他迈第一步就跟。"""
    n = max(4, int(math.ceil(d / 0.1)))
    out = []
    for i in range(n + 1):
        x = d * i / n
        u = x / d
        cx, cy, s = lerp_f(fa, fb, u * u * (3 - 2 * u))
        b = zig_box(*feet_at(scene, t0 + x))
        w, h = W / s, H / s
        m = 40 / s
        if b[0] < cx - w / 2 + m: cx = b[0] + w / 2 - m
        if b[2] > cx + w / 2 - m: cx = b[2] - w / 2 + m
        if b[1] < cy - h / 2 + m: cy = b[1] + h / 2 - m
        if b[3] > cy + h / 2 - m: cy = b[3] - h / 2 + m
        out.append([round(x, 3), round(cx, 1), round(cy, 1), round(s, 5)])
    out[0] = [0.0, fa[0], fa[1], fa[2]]
    out[-1] = [round(d, 3), fb[0], fb[1], fb[2]]
    return out


def follow_flight(scene, fa, fb, t0, d, region_dst):
    """镜头跟飞：画面中心在起止取景和飞机之间按进度过渡，中途拉远到 ~0.5 倍。"""
    path = scene.route["zig"]["path"]

    def feet_at(t):
        for a, b in zip(path, path[1:]):
            if a["t"] <= t <= b["t"]:
                u = 0 if b["t"] == a["t"] else (t - a["t"]) / (b["t"] - a["t"])
                return (a["x"] + (b["x"] - a["x"]) * u, a["y"] + (b["y"] - a["y"]) * u)
        return (path[-1]["x"], path[-1]["y"])

    n = max(10, int(math.ceil(d / 0.1)))
    out = []
    s_far = min(fa[2], fb[2]) * 0.62
    for i in range(n + 1):
        x = d * i / n
        u = x / d
        e = u * u * (3 - 2 * u)
        base = lerp_f(fa, fb, e)
        px, py = feet_at(t0 + x)
        w = math.sin(math.pi * u) ** 0.8  # 中段跟飞机
        cx = base[0] * (1 - w) + px * w
        cy = base[1] * (1 - w) + (py - 220) * w
        s = math.exp(math.log(base[2]) * (1 - w) + math.log(s_far) * w) if 0 < u < 1 else base[2]
        out.append([round(x, 3), round(cx, 1), round(cy, 1), round(s, 5)])
    out[-1] = [round(d, 3), fb[0], fb[1], fb[2]]
    return out


def plan(route, layout, data_dir, work):
    import os
    media = os.environ["RAYCHUI_MEDIA_ROOT"]
    scene = Scene(Path(data_dir), media, work)
    anchor = Anchor((EP / "source" / "script.txt").read_text(), scene.words)
    src_path = route["zig"]["path"]
    ids_by_t = {}
    for sp, cp in zip(src_path, scene.route["zig"]["path"]):
        ids_by_t.setdefault(round(cp["t"], 4), sp.get("id"))
    acts_src = route["zig"]["actions"]
    act_id = {}
    for sa, ca in zip(acts_src, scene.acts):
        if sa.get("id"):
            act_id[round(ca["start"], 4)] = sa["id"]
    plane_t = [(a["start"], a["end"]) for a in scene.acts if a["action"] == "plane_fly"]

    visits = visits_of(scene)
    segs = []
    report = []
    cur = station_frame(scene.stations[visits[0].station])
    segs.append(hold(cur))

    def add_move(start_expr, samples):
        segs.append({"kind": "move", "start": start_expr, "samples": samples})
        segs.append(hold(tuple(samples[-1][1:4])))

    src_ct = [(sp, cp["t"]) for sp, cp in zip(src_path, scene.route["zig"]["path"])]
    steps = []

    def add_step(v, T, talk):
        """在 v 这次停留里插一步“退一步再回来”：路径三点（原地 → 退 STEP → 原地），两个走路、一个接着讲话。返回第一点的 id。"""
        after = None
        for sp, ct in src_ct:
            if ct <= T + 1e-6 and (sp["x"], sp["y"]) == tuple(v.feet):
                after = sp
        face = talk["facing"]
        back = "left" if face == "right" else "right"
        dx = -STEP if face == "right" else STEP
        n = sum(1 for st in steps if st["after"] == after["id"]) + 1
        pid = f"{after['id']}s{n}"
        steps.append(dict(after=after["id"], pid=pid, T=T, x=v.feet[0], y=v.feet[1], dx=dx, face=face, back=back,
                          talk=act_id[round(talk["start"], 4)]))
        return pid

    wave = next(a for a in scene.acts if a["action"] == "wave")
    seen = set()
    for vi, v in enumerate(visits):
        last = vi == len(visits) - 1
        F0 = station_frame(scene.stations[v.station])
        if vi == 0:
            cur = F0
        if last:
            t_end = wave["start"] + 0.3
        else:
            nv = visits[vi + 1]
            flying = any(v.t1 - 1.0 <= a <= nv.t0 for a, _ in plane_t)
            t_end = v.t1 - 0.3 if flying else v.t1
        # 退一步只在头一次到站时用：预演报告要求回访的每个停留点（含退一步回来后的那段）都和头一次的某个停留点同位置同取景
        moves, frames = plan_visit(scene, v, t_end, cur, allow_step=v.station not in seen)
        seen.add(v.station)
        for kind, t0, d, fa, fb, a in moves:
            if kind == "push":
                aid = act_id.get(round(a["start"], 4))
                expr = f"@{aid}+{round(t0 - a['start'], 3):g}" if aid else anchor.expr(t0)
                add_move(expr, samples_for(fa, fb, d, fast_profile, step=0.05))
            elif kind == "pullout":
                pid = add_step(v, t0, a)
                add_move(f"@{pid}", samples_for(fa, fb, d, fast_profile, step=0.05))
            else:
                add_move(anchor.expr(t0), samples_for(fa, fb, d, trapezoid, step=0.25))
            cur = fb
        report.append(dict(station=v.station, t0=round(v.t0, 2), t1=round(v.t1, 2), s0=F0[2],
                           frames=[dict(t=round(fr["t"], 2), ids=fr["ids"], scale=fr["frame"][2], gain=round(fr["frame"][2] / F0[2], 2), vis=fr["vis"], stuck=fr["stuck"]) for fr in frames],
                           moves=[(m[0], round(m[1], 2), round(m[2], 2)) for m in moves]))
        if last:
            pano = (5336.0, 3001.5, round(W / 10672, 8))
            wid = act_id.get(round(wave["start"], 4))
            add_move(f"@{wid}+0.3", samples_for(cur, pano, 2.4, fast_profile, step=0.05))
            break
        # 离站
        nv = visits[vi + 1]
        F1 = station_frame(scene.stations[nv.station])
        dep_key = ids_by_t.get(round(v.t1, 4))
        fly = next(((a, b) for a, b in plane_t if v.t1 - 1.0 <= a <= nv.t0), None)
        if fly:
            t0 = v.t1 - 0.3
            d = nv.t0 - t0
            add_move(f"@{dep_key}-0.3", follow_flight(scene, cur, F1, t0, d, scene.stations[nv.station]))
        else:
            d = nv.t0 - v.t1
            add_move(f"@{dep_key}", follow_walk(scene, cur, F1, v.t1, d))
        cur = F1
    # 合并相邻停留段（运动段之间只留一个停留段）
    merged = []
    for s in segs:
        if merged and s["kind"] == "hold" and merged[-1]["kind"] == "hold":
            merged[-1] = s
        else:
            merged.append(s)
    for i, s in enumerate(merged):
        s["id"] = f"c{i:03d}"
    route["camera"] = {"segments": merged}
    # 退一步：写进路径和动作（按 id 插，前后引用照旧）
    path_src, acts_src = route["zig"]["path"], route["zig"]["actions"]
    for st in sorted(steps, key=lambda x: -x["T"]):
        i = next(j for j, x in enumerate(path_src) if x["id"] == st["after"])
        pid = st["pid"]
        path_src[i + 1:i + 1] = [
            {"id": pid, "t": anchor.expr(st["T"]), "x": st["x"], "y": st["y"]},
            {"id": f"{pid}b", "t": f"@{pid}+{STEP_TIME:g}", "x": st["x"] + st["dx"], "y": st["y"], "ease": "linear"},
            {"id": f"{pid}c", "t": f"@{pid}+{2 * STEP_TIME:g}", "x": st["x"], "y": st["y"], "ease": "linear"},
        ]
        j = next(j for j, x in enumerate(acts_src) if x.get("id") == st["talk"])
        acts_src[j + 1:j + 1] = [
            {"id": f"{pid}w", "action": "walk", "facing": st["back"], "start": f"@{pid}"},
            {"id": f"{pid}v", "action": "walk", "facing": st["face"], "start": f"@{pid}b"},
            {"id": f"{pid}t", "action": "talk", "facing": st["face"], "start": f"@{pid}c"},
        ]
    (Path(work) / "camera08-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n")
    gains = [fr["gain"] for r in report for fr in r["frames"]]
    stuck = sum(fr["stuck"] for r in report for fr in r["frames"])
    return dict(visits=len(report), phases=len(gains), segments=len(merged), steps=len(steps), gain_median=sorted(gains)[len(gains) // 2] if gains else None,
                gain_min=min(gains) if gains else None, stuck=stuck)
