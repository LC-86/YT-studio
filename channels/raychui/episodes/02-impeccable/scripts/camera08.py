"""第 08 步镜头规划（build08.py 调用）：整片镜头按段表重排。

- 到站：镜头和小炸同时到站，取景照第 06 步的站点取景（回访一致只比到站那一刻的取景）。
- 站内：按本站内容的显现分成几拍，每拍挑一个“读得清”的取景，两拍之间：
    推近：新取景在当前画面里（≥ 90%）、放大 ≥ 3%，且这时小炸在指或展示（point / present）——快推（约 1.1 秒），推近从动作里开始；
    拉远：只在小炸退一步时（v3 起不再有“缓移”：小炸不动时镜头不动，见 scripts/still08.py）；
    其余情况停在这一拍挑好的取景上（每拍先选能读完的取景停住）。
  取景的约束：要读的卡整张在画里；有口播停顿的那几拍，小炸精灵外框至少 60% 在画里（规则 5 要 50%）；其余时候推近可以让他出画（每秒扣一点分）；这一拍里出现的字幕胶带底下不压任何纸面内容（规则 7）；
  不出站点区域（镜头落点仍是本站，规则 4）。每拍在几个候选取景里用动态规划挑：放大得多、停得久的分高，动得多扣一点。
- 离站：走路时镜头跟着走（v3：从小炸实际挪脚那一帧起，按底座算的动作库脚底规划，缩放单调，到站时停稳）；坐纸飞机时镜头跟飞（中途拉远看清跨了几行，落地时停在新站取景）。
- 片尾：保留第 06 步的全景拉远（挥手时）。
段表的每个运动段都挂在动作、路径点或词上（表达式），整轨重录后跟着走。
"""
import json, math, re, subprocess

import numpy as np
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
MISS_FAR = 40.0  # 看得见的不到 90% 时改按这个扣（v2 返修：前一拍推得太近、后一拍的新卡回不来）
DEBUG = False  # 打印每次到访的候选取景和动态规划（调试用）
STEP = 100  # 退一步：画布像素
STEP_TIME = 1.0  # 退一步、回来各用的秒数：起步转身约 0.2 秒、停步收脚约 0.22 秒不算走，实际约 170 像素/秒，在动作库 60–420 的中间（太短会滑步）
STEP_COST = 1.5  # 每退一步扣的分：少用，不让小炸来回晃
MIN_HOLD = 0.3  # 两次运动之间至少停这么久（底座警告停留段短于 0.2 秒：刚停就又动，像顿了一下）
# ---- v2 返修（第 09 步 v1 退回清单）----
# 读图留白（退回项 5）：这几处口播停顿里，这些元素要整张在画里（段、停顿前最后一个词、元素）。停顿时刻从逐词时间表取。
READ_PAUSES = [("P16", "happens.", ["D-pill", "D-dot"]), ("P26", "lose?", ["F-lumina", "F-after", "F-tags"]),
               ("P30", "bags.", ["G-med", "G-chip"]), ("P38", "you?", ["I-qs"])]
# 读完卡再离开（退回项 4）：离站跟走时，这张卡一直留在画里，直到这一段念完（段末词的 end）。
READ_UNTIL = [("P13", "C-norman", "it."), ("P29", "C-3q", None), ("P40", "I-agents", None), ("P50", "I-craft", None)]  # 词：念到哪个词（None 为段末）
STEP_ZIG = 0.95  # 退一步（退回项 6）：起步前、退步、回来全程，小炸精灵外框至少这么多在画里
STEP_CAM_DELAY, STEP_CAM_DUR = 0.25, 1.5  # 退一步时镜头晚 0.25 秒起拉（先看见他转身退步），1.5 秒拉完（他回原地前停稳）
TAKEOFF_ZIG = 0.9  # 纸飞机上机（退回项 7）：起飞动作前 0.4 秒起，小炸外框至少这么多在画里
DEPART_COST = 1.2  # 离站那一拍的取景没带上小炸（外框不到 80%）扣的分：跟走起步时镜头不用猛甩去找他
FOLLOW_DT = 0.1  # 跟走 / 跟飞的采样间隔（秒）
WALK_LAG = 0.12  # 动作库走路比路径线性插值晚起步约 0.1 秒（脚底落后约 50 画布像素）
FOLLOW_START = 0.2  # 跟走：镜头在小炸实际迈步后再起动（退回项 3）
COVER_PAD = 14  # 元素外框外扩（画布像素）：贴片胶带探出的边、投影（同 scripts/recheck08.py）
# ---- v3 返修（第 09 步 v2 退回清单）----
# 退回 2：站内不再有“缓移”（小炸原地讲话时镜头慢慢拉远、横移）。站内镜头只有两种动法：小炸指 / 展示时推近（推近从动作里开始），
#   小炸退一步时拉远。每拍先选能读完的取景停住；读图留白（READ_PAUSES）的整段镜头不动。
# 退回 1：跟走用底座算的实际脚底（build08 先对第二遍编译的数据跑 validate --zig），镜头在小炸第一次挪脚时才起动；
#   缩放只从离站取景单调变到到站取景（不再先拉远又推回）；小炸从起动那一刻起就要在画里（不再有前 0.8 秒的空档）。
PUSH_IN_ACTION = 0.15  # 推近最晚在指 / 展示结束前 0.15 秒开始（镜头跟着动作推）
DEPART_ZIG, DEPART_COST = 0.8, 30.0  # 走路离站前最后一拍的取景要带上小炸（外框至少 80%），不然跟走起步就得甩镜头去找他
MUST_LEAD = 0.5  # 读图留白：要看的对象若在停顿前就已落稳，留白提前这么多秒算起（P26：删后图在问句尾音落稳，并列从那一刻算）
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
        self.flat_words = ws
        self.pauses = [(a["end"], b["start"]) for a, b in zip(ws, ws[1:]) if b["start"] - a["end"] >= PAUSE]
        self.canvas = (0.0, 0.0, float(self.layout["canvas"]["width"]), float(self.layout["canvas"]["height"]))
        self.rect_by_id = {it["id"]: it for it in self.items if it["id"]}
        self.zig_windows = []  # [(t0, t1, 比例)]：这些时段小炸外框至少这么多在画里（纸飞机上机前后，plan 按次设置）
        self.paras = None
        self.musts = []  # [(rect, t0, t1, ids, station)]：读图留白，set_reads 填

    def set_reads(self, script):
        """按配音稿分段，把 READ_PAUSES / READ_UNTIL 换成绝对时刻。"""
        paras = [p for p in re.split(r"\n\s*\n", script.strip()) if p.strip()]
        out, i = {}, 0
        for pi, p in enumerate(paras):
            n = sum(1 for tok in p.split() if re.search(r"[A-Za-z0-9]", tok))
            out[f"P{pi + 1:02d}"] = self.flat_words[i:i + n]
            i += n
        self.paras = out
        for seg, word, ids in READ_PAUSES:
            ws = out[seg]
            j = max(k for k, w in enumerate(ws) if w["text"] == word)
            nxt = self.flat_words[self.flat_words.index(ws[j]) + 1]
            rects = [self.rect_by_id[e]["rect"] for e in ids if e in self.rect_by_id]
            st = self.rect_by_id[ids[0]]["station"]
            # 留白从停顿开始算；要看的对象都已落稳（显现 + 0.3 秒拍上纸）在那之前，就从落稳算起（最多提前 MUST_LEAD 秒）
            settle = max(self.rect_by_id[e]["reveal"] for e in ids if e in self.rect_by_id) + 0.3
            start = max(settle, ws[j]["end"] - MUST_LEAD) if settle < ws[j]["end"] else ws[j]["end"]
            self.musts.append((union(rects), start, nxt["start"], ids, st))
        self.read_until = []
        for seg, eid, word in READ_UNTIL:
            if eid in self.rect_by_id:
                w = out[seg][-1] if word is None else [w for w in out[seg] if w["text"] == word][-1]
                self.read_until.append((self.rect_by_id[eid]["rect"], w["end"], eid, seg))

    def must_in(self, station, t0, t1):
        """[t0, t1] 里要整张在画里的读图对象（并成一个外框），没有返回 None。"""
        rs = [m[0] for m in self.musts if m[4] == station and m[1] < t1 and m[2] > t0]
        return union(rs) if rs else None

    def must_busy(self, station, t0, t1):
        """[t0, t1] 和这个站的读图留白重叠：留白里镜头不动（v3 退回 3、4）。"""
        return any(m[4] == station and m[1] < t1 and m[2] > t0 for m in self.musts)

    def zig_need(self, t0, t1):
        """这段时间里有口播停顿（检查工具第 5 条：停顿时镜头静止，小炸要在画里）就要小炸在画里，否则不硬要；
        纸飞机上机前后（zig_windows）要求更高。"""
        need = ZIG_VISIBLE if any(a < t1 and b > t0 for a, b in self.pauses) else 0.0
        for a, b, v in self.zig_windows:
            if a < t1 and b > t0:
                need = max(need, v)
        return need

    def visible_all(self, t):
        """t 时在纸上的全部站点元素外框（含别的站点：飞越、跟走路过的旧站点也算字幕压内容）。"""
        return [it["rect"] for it in self.items if any(a <= t < b for a, b in it["wins"])]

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
            if inter(box, (r[0] - COVER_PAD, r[1] - COVER_PAD, r[2] + COVER_PAD, r[3] + COVER_PAD)) > 1.0:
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


def move_ok(scene, station, feet, a, b, t0, d, keep=None, keep_until=-1.0, zig_all=0.0, step_dx=0.0):
    """运动途中每 0.2 秒查一次：字幕不压内容、小炸在画里、keep（上一拍的卡）在 keep_until 之前一直在画里、
    读图留白的对象在留白里一直整张在画里。zig_all：全程小炸外框至少这么多在画里（退一步：step_dx 是退步的位移，两头都要在）。"""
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
        zmin = max(zmin, scene.zig_need(t - 0.05, t + 0.05) if scene.zig_windows else 0.0)
        if not ok_frame(f, region, feet, tgt, rects, tapes, margin=10, zig_min=zmin):
            return False
        must = scene.must_in(station, t - 0.05, t + 0.05)
        if must is not None and not ok_frame(f, region, feet, must, [], [], margin=10, zig_min=0.0):
            return False
        if zig_all and min(zig_frac(f, feet), zig_frac(f, (feet[0] + step_dx, feet[1]))) < zig_all:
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


def plan_visit(scene, v, t_end, start_frame, allow_step=True, depart_zig=False):
    """返回 [(kind, t_start, dur, from, to, action)] 和每拍取景。t_end：这次到访最后可用的时刻（离站运动开始）。
    depart_zig：离站走路，最后一拍的取景最好带上小炸（DEPART_COST）。"""
    region = scene.stations[v.station]
    s0 = start_frame[2]
    phases = phases_of(scene, v, t_end)
    if not phases:
        return [], []
    for k, p in enumerate(phases):  # 读图留白：这一拍里要整张看见的对象并进目标（取景一定装得下，见 READ_PAUSES）
        tn = phases[k + 1]["t"] if k + 1 < len(phases) else t_end
        p["must"] = scene.must_in(v.station, p["t"], tn)
        if p["must"] is not None:
            p["target"] = union([p["target"], p["must"]])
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
        miss = MISS if vis >= 0.9 else MISS_FAR  # 新显现的内容大半在画外：重罚（v2：B2 的问题卡原只露 39%）
        return dur * (vis * math.log(f[2] / s0) - miss * (1 - vis)) - out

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
        # 快推（检查工具判为推近：放大 ≥ 2%，且平移 < 240 画面像素或新画面 ≥ 85% 在旧画面里）；v3：推近在指 / 展示里开始，读图留白里不动
        if fb[2] >= fa[2] * 1.03 and (contain(fb, fa) >= 0.88 or pan < 200):
            for a in trig:
                t0 = max(a["start"] + 0.05, ta_free + MIN_HOLD)
                d = min(1.3, 0.8 + 2.0 * math.log(fb[2] / fa[2]))
                if (t0 + d <= min(tn - 0.2, t_end - 0.2) and t0 <= tp + 1.3 and t0 <= a["end"] - PUSH_IN_ACTION
                        and not scene.must_busy(v.station, t0, t0 + d) and move_ok(scene, v.station, v.feet, fa, fb, t0, d)):
                    opts.append((("push", t0, d, fa, fb, a), t0 + d))
                    break
        # v3 退回 2：去掉“缓移”（小炸不动时镜头慢慢横移、拉远）。拉远只能靠下面的退一步。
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
                sdx = -STEP if a["facing"] == "right" else STEP
                # 退回项 6：退步前后小炸都整个在画里（起拉前的取景、退到的位置、拉完的取景），观众先看见他退步、镜头再跟着拉远
                if (min(zig_frac(fa, v.feet), zig_frac(fa, (v.feet[0] + sdx, v.feet[1]))) >= STEP_ZIG
                        and not scene.must_busy(v.station, T + STEP_CAM_DELAY, T + STEP_CAM_DELAY + STEP_CAM_DUR)
                        and move_ok(scene, v.station, v.feet, fa, fb, T + STEP_CAM_DELAY, STEP_CAM_DUR, zig_all=STEP_ZIG, step_dx=sdx)
                        and ok_frame(fb, region, v.feet, None, scene.visible(v.station, T + d, tp + 0.6), scene.tapes_in(T + d, tp + 0.6),
                                     zig_min=scene.zig_need(T + d, tp + 0.6))):
                    opts.append((("pullout", T, d, fa, fb, a), T + STEP_CAM_DELAY + STEP_CAM_DUR))
                break
        return opts

    for k, p in enumerate(phases):
        tn = phases[k + 1]["t"] if k + 1 < len(phases) else t_end
        rects = scene.visible(v.station, p["t"], tn + 0.6)
        tapes = scene.tapes_in(p["t"], tn + 0.6)
        prevs = [(start_frame, dict(t_free=v.t0, score=0.0))] if k == 0 else list(dp[k - 1].items())
        targets = list(cands[k])
        for fa, _ in prevs:  # 不跟这一拍：停在原取景（字幕不能压到内容、小炸要在画里、读图留白的对象整张在画里）
            if fa not in targets and ok_frame(fa, region, v.feet, p["must"], rects, tapes, zig_min=scene.zig_need(p["t"], tn + 0.6)):
                targets.append(fa)
        for fb in targets:
            best = None
            for fa, st in prevs:
                for mv, t_arr in transitions(k, fa, st["t_free"], fb, phases[k - 1]["t"] if k else v.t0):
                    t_on = max(t_arr, p["t"])
                    cost = 0.0 if not mv else {"push": 0.05, "pullout": STEP_COST}[mv[0]]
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
    # 回溯（离站走路：最后一拍不带小炸的取景扣分，跟走起步不用猛甩去找他）
    k = len(phases) - 1

    def final_score(kv):
        pen = DEPART_COST if depart_zig and zig_frac(kv[0], v.feet) < DEPART_ZIG else 0.0
        return kv[1]["score"] - pen
    f = max(dp[k].items(), key=final_score)[0]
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


def walk_base(fa, fb, d, start=FOLLOW_START):
    """跟走的底子：小炸实际迈步后（start）起，起止取景之间按 smoothstep 过渡。v3 的运动段从实际挪脚那一刻开始，start = 0。"""
    def f(x):
        u = min(1.0, max(0.0, (x - start) / max(1e-6, d - start)))
        return lerp_f(fa, fb, u * u * (3 - 2 * u))
    return f


class Feet:
    """底座 `validate --zig` 算的小炸逐帧脚底（动作库实际步子），按时间线性插值。"""

    def __init__(self, path):
        z = json.loads(Path(path).read_text())
        self.a = np.array(z["feet"], float)
        self.fps = z.get("fps", FPS)

    def __call__(self, t):
        x = t * self.fps
        i = int(min(len(self.a) - 2, max(0, math.floor(x))))
        u = min(1.0, max(0.0, x - i))
        p = self.a[i] * (1 - u) + self.a[i + 1] * u
        return (float(p[0]), float(p[1]))

    def first_move(self, t0, t1, tol=0.5):
        """[t0, t1] 里脚底第一次离开 t0 位置超过 tol 画布像素的时刻（找不到返回 t0）。"""
        i0, i1 = int(round(t0 * self.fps)), int(round(t1 * self.fps))
        dist = np.hypot(*(self.a[i0:i1 + 1] - self.a[i0]).T)
        k = np.flatnonzero(dist > tol)
        return (i0 + int(k[0])) / self.fps if len(k) else t0


def flight_base(scene, fa, fb, t0, d):
    """跟飞的底子：画面中心在起止取景和飞机之间按进度过渡，中途拉远到 ~0.62 倍（同 v1）。"""
    s_far = min(fa[2], fb[2]) * 0.62

    def f(x):
        u = x / d
        e = u * u * (3 - 2 * u)
        base = lerp_f(fa, fb, e)
        px, py = feet_at(scene, t0 + x)
        w = math.sin(math.pi * u) ** 0.8  # 中段跟飞机
        cx = base[0] * (1 - w) + px * w
        cy = base[1] * (1 - w) + (py - 220) * w
        s = math.exp(math.log(base[2]) * (1 - w) + math.log(s_far) * w) if 0 < u < 1 else base[2]
        return (cx, cy, s)
    return f


# 跟走 / 跟飞的取景（退回项 2、3、4）：先定一条平滑的“标称”路线（跟走：离站取景 → 以小炸为中心的取景 → 到站取景；跟飞：v1 的跟飞底子），
# 再在它周围每 0.1 秒摆一张候选格子（横 ±1、竖 ±0.8 个画面，缩放 −0.9～+0.6（ln）），动态规划挑一条：每步只能走到相邻的格子（不甩），
# 起点必须是离站取景、终点必须是到站取景。代价：字幕胶带压纸面内容（只在有字幕时算；镜头可以把穿过卡片区的那段放进口播停顿）、
# 小炸不在画里、要留的卡不在画里、偏离标称、动得多；选完再平滑一遍。
GX = [i * 0.1 for i in range(-10, 11)]  # 横向偏移（画面宽的几分之几）
GY = [i * 0.1 for i in range(-8, 9)]  # 竖向偏移（画面高的几分之几）
GZ = [i * 0.15 for i in range(-6, 5)]  # ln 缩放偏移（拉远多给一点：到站取景推得近时，穿过卡片区要能退远）
RAMP_IN, RAMP_OUT = 1.2, 1.0  # 跟走：起步后多久换到以小炸为中心的取景、到站前多久开始收回到站取景
CELL = 8  # 字幕压内容用的纸面栅格（画布像素；v3 从 16 细化到 8，少一些保守误判）
W_ZIG, W_KEEP, W_MUST, W_TAPE, W_DEV, W_ZOOM, W_STEP = 60.0, 50.0, 80.0, 1e4, 1.0, 1.5, 0.03  # 字幕压内容近乎硬约束（有干净的路就一定走）
TAPE_FREE = 0.001  # 跟走里胶带下内容比例低于这个不算压（检查工具 0.5%，留余量）
FOLLOW_SHARE_MIN, W_FAR = 0.35, 1e4  # 检查工具第 2 条要 1/4，留余量；比终点还远的取景要满足它（近乎硬约束）
ZIG_HARD = 0.6  # 跟走跟飞起步后小炸在画里的硬下限
ZIG_FALLBACK = (ZIG_HARD, 0.3, 0.0)  # 找不到字幕不压卡的路时逐次放宽（见 follow_dp）
KEEP_PAD = 0.3  # 留卡的代价多算 0.3 秒：选完要平滑，平滑会让离开提前一点


class ContentGrid:
    """纸面内容的栅格和积分图（外框外扩 COVER_PAD），按“此刻在纸上的元素”缓存；字幕胶带外框里内容的比例一次查表。"""

    def __init__(self, scene):
        self.scene = scene
        self.cache = {}
        self.nx = int(math.ceil(scene.canvas[2] / CELL)) + 1
        self.ny = int(math.ceil(scene.canvas[3] / CELL)) + 1

    def sat(self, t):
        ids = tuple(i for i, it in enumerate(self.scene.items) if any(a <= t < b for a, b in it["wins"]))
        if ids not in self.cache:
            g = np.zeros((self.ny, self.nx), np.float32)
            for i in ids:
                r = self.scene.items[i]["rect"]
                x0, y0 = max(0, int((r[0] - COVER_PAD) // CELL)), max(0, int((r[1] - COVER_PAD) // CELL))
                x1, y1 = min(self.nx, int(math.ceil((r[2] + COVER_PAD) / CELL))), min(self.ny, int(math.ceil((r[3] + COVER_PAD) / CELL)))
                g[y0:y1, x0:x1] = 1
            st = np.zeros((self.ny + 1, self.nx + 1), np.float64)
            st[1:, 1:] = g.cumsum(0).cumsum(1)
            if len(self.cache) > 64:
                self.cache.clear()
            self.cache[ids] = st
        return self.cache[ids]

    def shares(self, fr, t, win=1e-6):
        """fr：(..., 3) 取景；返回胶带外框（几块取最大）里纸面内容的比例。win：算上 t±win 内出现过的胶带（取样点之间镜头是插值的）。"""
        tapes = self.scene.tapes_in(t - win, t + win)
        out = np.zeros(fr.shape[:-1])
        if not tapes:
            return out
        st = self.sat(t)
        cx, cy, s = fr[..., 0], fr[..., 1], fr[..., 2]
        v0x, v0y = cx - W / 2 / s, cy - H / 2 / s
        for tp in tapes:
            x0 = np.clip(((v0x + tp["x0"] / s) / CELL).astype(int), 0, self.nx)
            x1 = np.clip(((v0x + tp["x1"] / s) / CELL).astype(int) + 1, 0, self.nx)
            y0 = np.clip(((v0y + tp["y0"] / s) / CELL).astype(int), 0, self.ny)
            y1 = np.clip(((v0y + tp["y1"] / s) / CELL).astype(int) + 1, 0, self.ny)
            tot = st[y1, x1] - st[y0, x1] - st[y1, x0] + st[y0, x0]
            ar = np.maximum(1, (x1 - x0) * (y1 - y0))
            out = np.maximum(out, tot / ar)
        return out


def tape_shares(fr, tapes, rects):
    """fr：(S, 3) 候选取景；返回每个候选此刻字幕胶带底下压着纸面内容的比例（胶带外框里格点的占比，取几块胶带里最大的）。"""
    S = len(fr)
    out = np.zeros(S)
    if not tapes or not rects:
        return out
    cx, cy, s = fr[:, 0], fr[:, 1], fr[:, 2]
    v0x, v0y = cx - W / 2 / s, cy - H / 2 / s
    R = np.array([(r[0] - COVER_PAD, r[1] - COVER_PAD, r[2] + COVER_PAD, r[3] + COVER_PAD) for r in rects])
    for tp in tapes:
        bw, bh = tp["x1"] - tp["x0"], tp["y1"] - tp["y0"]
        nx, ny = max(4, int(bw / 12)), max(3, int(bh / 12))
        gx = tp["x0"] + (np.arange(nx) + 0.5) * bw / nx
        gy = tp["y0"] + (np.arange(ny) + 0.5) * bh / ny
        X = v0x[:, None] + gx[None, :] / s[:, None]  # (S, nx)
        Y = v0y[:, None] + gy[None, :] / s[:, None]  # (S, ny)
        bx0, bx1, by0, by1 = X.min(), X.max(), Y.min(), Y.max()
        RR = R[(R[:, 2] >= bx0) & (R[:, 0] <= bx1) & (R[:, 3] >= by0) & (R[:, 1] <= by1)]
        if not len(RR):
            continue
        mask = np.zeros((S, ny, nx), bool)
        for r in RR:
            mx = (X >= r[0]) & (X <= r[2])
            my = (Y >= r[1]) & (Y <= r[3])
            if mx.any() and my.any():
                mask |= my[:, :, None] & mx[:, None, :]
        out = np.maximum(out, mask.mean(axis=(1, 2)))
    return out


def vis_frac(fr, r):
    """(S, 3) 候选取景里矩形 r 落在画面内的比例。"""
    cx, cy, s = fr[..., 0], fr[..., 1], fr[..., 2]
    x0, y0, x1, y1 = cx - W / 2 / s, cy - H / 2 / s, cx + W / 2 / s, cy + H / 2 / s
    iw = np.clip(np.minimum(x1, r[2]) - np.maximum(x0, r[0]), 0, None)
    ih = np.clip(np.minimum(y1, r[3]) - np.maximum(y0, r[1]), 0, None)
    return iw * ih / area(r)


def walk_nominal(scene, fa, fb, t0, d, feet_fn, start=FOLLOW_START):
    """跟走的标称路线：离站取景到到站取景的 smoothstep（小炸迈步后才起动），小炸要出画时把画面往他那边挪的修正量
    （同 v1 的跟走，但修正量先平滑、再从 0 渐入，起步不甩）。"""
    base = walk_base(fa, fb, d, start)
    n = max(4, int(math.ceil(d / FOLLOW_DT)))
    xs = [d * i / n for i in range(n + 1)]
    corr = []
    for x in xs:
        cx, cy, s = base(x)
        b = zig_box(*feet_fn(t0 + x))
        w, h, m = W / s, H / s, 60 / s
        dx = dy = 0.0
        if b[0] < cx - w / 2 + m: dx = b[0] - (cx - w / 2 + m)
        if b[2] > cx + w / 2 - m: dx = b[2] - (cx + w / 2 - m)
        if b[1] < cy - h / 2 + m: dy = b[1] - (cy - h / 2 + m)
        if b[3] > cy + h / 2 - m: dy = b[3] - (cy + h / 2 - m)
        corr.append((dx, dy))
    corr = np.array(corr)
    sig = max(1, int(round(0.4 / (d / n))))
    ker = np.exp(-0.5 * (np.arange(-3 * sig, 3 * sig + 1) / sig) ** 2)
    ker /= ker.sum()
    pad = np.vstack([corr[:1].repeat(3 * sig, 0), corr, corr[-1:].repeat(3 * sig, 0)])
    sm = np.stack([np.convolve(pad[:, j], ker, mode="valid") for j in range(2)], axis=1)
    # 平滑会把修正量摊薄，按原峰值放大回去（不超过原值的 1.3 倍），再乘渐入渐出
    for j in range(2):
        pk, ps = np.abs(corr[:, j]).max(), np.abs(sm[:, j]).max()
        if ps > 1e-6:
            sm[:, j] *= min(1.3, pk / ps)
    for i, x in enumerate(xs):
        a_ = min(1.0, max(0.0, (x - start) / RAMP_IN))
        c_ = min(1.0, max(0.0, (d - x) / RAMP_OUT))
        sm[i] *= (a_ * a_ * (3 - 2 * a_)) * (c_ * c_ * (3 - 2 * c_))

    def f(x):
        i = min(n, max(0, int(round(x / (d / n)))))
        cx, cy, s = base(x)
        return (cx + sm[i, 0], cy + sm[i, 1], s)
    return f


def follow_dp(scene, nominal, t0, d, feet_fn, keeps=(), musts=(), zig_ramp=0.0, label="", grid=None):
    """见 _follow_dp。小炸在画里的硬下限先用 ZIG_HARD；找不到字幕不压卡的路（这次跟走穿过卡片区、画布边又挡着拉远）时，
    这一次放宽到 0.3、再到 0（镜头先到、小炸走进画），报告里记 zig_hard。"""
    for zh in ZIG_FALLBACK:
        samples, rep = _follow_dp(scene, nominal, t0, d, feet_fn, keeps, musts, zig_ramp, label, grid, zh)
        if rep["tape_max"] <= TAPE_FREE:
            break
    rep["zig_hard"] = zh
    return samples, rep


def _follow_dp(scene, nominal, t0, d, feet_fn, keeps=(), musts=(), zig_ramp=0.0, label="", grid=None, zig_hard=None):
    """在标称路线 nominal(x) 周围挑跟走 / 跟飞的取景（见上）。nominal(0)、nominal(d) 是离站、到站取景。
    keeps / musts：[(rect, 留到的绝对时刻)]（musts 是读图留白，权重高）。zig_ramp：头几秒对小炸在画里的要求从 0 渐增。返回 (samples, 报告)。"""
    grid = grid or ContentGrid(scene)
    n = max(4, int(math.ceil(d / FOLLOW_DT)))
    xs = [d * i / n for i in range(n + 1)]
    dt = d / n
    OX, OY, OZ = np.meshgrid(np.array(GX), np.array(GY), np.array(GZ), indexing="ij")  # (13, 13, 7)
    shape = OX.shape
    cv = scene.canvas
    costs, frames = [], []
    # 检查工具第 2 条：一次移动按离起点最远的那一帧算，镜头平移时小炸要沿镜头方向走够 1/4。终点（到站取景）一般最远、也走够了；
    # 途中为躲字幕绕得比终点还远时，那一帧就成了“最远”，此时小炸还没走多少。这种取景只在小炸沿该方向已走够时才允许。
    F0, F1 = nominal(0.0), nominal(d)
    pan_end = math.hypot(F1[0] - F0[0], F1[1] - F0[1]) * (F1[2] + F0[2]) / 2
    z0 = np.array(feet_fn(t0))
    for i, x in enumerate(xs):
        t = t0 + x
        bx, by, bs = nominal(x)
        fr = np.stack([bx + OX * W / bs, by + OY * H / bs, bs * np.exp(OZ)], axis=-1)
        frames.append(fr)
        c = np.zeros(shape)
        hw, hh = W / 2 / fr[..., 2], H / 2 / fr[..., 2]
        c[(fr[..., 0] - hw < cv[0] - 0.5) | (fr[..., 1] - hh < cv[1] - 0.5) | (fr[..., 0] + hw > cv[2] + 0.5) | (fr[..., 1] + hh > cv[3] + 0.5)] = 1e9
        wz = 1.0 if zig_ramp <= 0 else min(1.0, x / zig_ramp)
        zv = vis_frac(fr, zig_box(*feet_fn(t)))
        c += dt * W_ZIG * wz * np.clip(0.95 - zv, 0, None) / 0.95
        if wz >= 1.0:
            c[zv < zig_hard] += 1e4  # 起步之后小炸必须整个在画里
        for r, until in keeps:
            if t <= until + KEEP_PAD:
                c += dt * W_KEEP * (1 - vis_frac(fr, r))
        for r, until in musts:
            if t <= until + KEEP_PAD:
                c += dt * W_MUST * (1 - vis_frac(fr, r))
        dx_, dy_ = fr[..., 0] - F0[0], fr[..., 1] - F0[1]
        pan = np.hypot(dx_, dy_) * (fr[..., 2] + F0[2]) / 2
        zd = np.array(feet_fn(t)) - z0
        along = (zd[0] * dx_ + zd[1] * dy_) / np.maximum(1.0, dx_ ** 2 + dy_ ** 2)
        c[(pan > pan_end) & (along < FOLLOW_SHARE_MIN)] += dt * W_FAR
        sh = grid.shares(fr, t, dt)
        c += dt * W_TAPE * np.where(sh > TAPE_FREE, 0.5 + 5 * sh, 0.0)
        c += dt * (W_DEV * (OX ** 2 + OY ** 2) * 10 + W_ZOOM * OZ ** 2 * 10)
        costs.append(c)
    ci = (GX.index(0.0), GY.index(0.0), GZ.index(0.0))
    acc = np.full(shape, np.inf)
    acc[ci] = 0.0
    shifts = [(a, b, c_) for a in (-1, 0, 1) for b in (-1, 0, 1) for c_ in (-1, 0, 1)]
    back = []
    for i in range(1, n + 1):
        best = np.full(shape, np.inf)
        arg = np.zeros(shape, np.int8)
        pad = np.pad(acc, 1, constant_values=np.inf)
        for k, (a, b, c_) in enumerate(shifts):
            # 从 (ix - a, iy - b, iz - c) 走到 (ix, iy, iz)
            src = pad[1 - a:1 - a + shape[0], 1 - b:1 - b + shape[1], 1 - c_:1 - c_ + shape[2]] + W_STEP * (abs(a) + abs(b) + abs(c_))
            m = src < best
            best[m] = src[m]
            arg[m] = k
        acc = best + costs[i]
        back.append(arg)
    if not np.isfinite(acc[ci]):
        raise SystemExit(f"跟走规划无解：{label} {t0:.2f}+{d:.2f}")
    cur = ci
    path = [cur]
    for arg in reversed(back):
        a, b, c_ = shifts[int(arg[cur])]
        cur = (cur[0] - a, cur[1] - b, cur[2] - c_)
        path.append(cur)
    path.reverse()
    raw = np.array([[GX[p[0]], GY[p[1]], GZ[p[2]]] for p in path])
    off = smooth_off(raw)

    def frame_at(i, o):
        bx, by, bs = nominal(xs[i])
        return np.array([bx + o[0] * W / bs, by + o[1] * H / bs, bs * math.exp(o[2])])

    # 平滑会把贴着卡片边走的取景推回卡片上：那几步改回规划原值（原值每 0.1 秒只挪一格，不甩），再平滑一遍
    for _ in range(4):
        bad = [i for i in range(1, n) if grid.shares(frame_at(i, off[i])[None], t0 + xs[i], dt)[0] > TAPE_FREE
               and grid.shares(frame_at(i, raw[i])[None], t0 + xs[i], dt)[0] <= TAPE_FREE]
        if not bad:
            break
        for i in bad:
            off[max(1, i - 1):min(n, i + 2)] = raw[max(1, i - 1):min(n, i + 2)]
    samples = []
    worst = dict(zig=1.0, tape=0.0, tape_at=None, v=0.0)
    for i, x in enumerate(xs):
        bx, by, bs = nominal(x)
        f = (bx + off[i, 0] * W / bs, by + off[i, 1] * H / bs, bs * math.exp(off[i, 2]))
        samples.append([round(x, 3), round(f[0], 1), round(f[1], 1), round(f[2], 5)])
        t = t0 + x
        fa_ = np.array([f])
        if x >= zig_ramp:
            worst["zig"] = min(worst["zig"], float(vis_frac(fa_, zig_box(*feet_fn(t)))[0]))
        sh = float(grid.shares(fa_, t)[0])
        if sh > worst["tape"]:
            worst["tape"], worst["tape_at"] = sh, round(t, 2)
    f0, f1 = nominal(0.0), nominal(d)
    samples[0] = [0.0, round(f0[0], 1), round(f0[1], 1), round(f0[2], 5)]
    samples[-1] = [round(d, 3), round(f1[0], 1), round(f1[1], 1), round(f1[2], 5)]
    for a_, b_ in zip(samples, samples[1:]):
        worst["v"] = max(worst["v"], math.hypot(b_[1] - a_[1], b_[2] - a_[2]) * max(a_[3], b_[3]) / (b_[0] - a_[0]))
    keep_min = [round(min(float(vis_frac(np.array([s_[1:4]]), r)[0]) for s_ in samples if t0 + s_[0] <= until), 3) for r, until in list(keeps) + list(musts)]
    rep = dict(label=label, t0=round(t0, 2), d=round(d, 2), zig_min=round(worst["zig"], 3), tape_max=round(worst["tape"], 3), tape_at=worst["tape_at"],
               v_max=round(worst["v"]), keep_min=keep_min)
    return samples, rep


def smooth_off(raw):
    """偏移序列两遍 [1,4,6,4,1]/16 平滑，两头钉在 0（离站、到站取景）。"""
    off = raw.copy()
    ker = np.array([1, 4, 6, 4, 1], float) / 16
    for _ in range(2):
        pad = np.vstack([off[:1].repeat(2, 0), off, off[-1:].repeat(2, 0)])
        sm = np.stack([np.convolve(pad[:, j], ker, mode="valid") for j in range(off.shape[1])], axis=1)
        sm[0], sm[-1] = 0, 0
        off = sm
    return off


GU = [i / 20 for i in range(21)]  # 跟走（v3）：缩放进度，0 = 离站取景的缩放，1 = 到站取景的缩放；只增不减
W_U = 3.0  # 缩放进度偏离标称（smoothstep）的代价
ZIG_RAMP = 0.5  # 起动时小炸若不到硬下限，这么多秒内从起动时的比例升到硬下限
# 跟走缩放曲线的“凹陷”（ln 缩放）：0 就是两头之间单调。单调的路上找不到字幕不压内容的取景时（途中胶带要换到卡片另一侧），
# 从 0 起逐级试，取找得到干净取景的最小凹陷（缩放先略降、后回到到站取景，整段一次，不在一秒内来回）。
# v3 仍用到凹陷的：6:58 G→C 0.3、8:12 I→C 0.2（实际来回 0.006）、10:49 I→D 0.2、11:17 C→I 0.5。
# A 站卡片区被斜穿的两次（A→B1、B1→A）单靠镜头无解（胶带只能在两句之间的空隙里换边），改了小炸走法（build08 PATH_INSERTS），现在单调。
DIPS = (0.0, 0.1, 0.2, 0.3, 0.4, 0.5)


def walk_plan(scene, fa, fb, t0, d, feet_fn, keeps=(), musts=(), label="", grid=None):
    """按 DIPS 从小到大试 walk_dp，取第一个字幕不压内容、小炸不低于硬下限的；都不行取代价最小的。报告里记 dip。"""
    best, tries = None, []
    for dip in DIPS:
        samples, rep, cost = walk_dp(scene, fa, fb, t0, d, feet_fn, keeps, musts, label, grid, dip)
        rep["dip"] = dip
        tries.append(dict(dip=dip, tape_run_at=rep["tape_run_at"], zig_min=rep["zig_min"], keep_min=rep["keep_min"]))
        if follow_clean(rep):
            rep["tries"] = tries
            return samples, rep
        if best is None or cost < best[2]:
            best = (samples, rep, cost)
    best[1]["tries"] = tries
    return best[0], best[1]


W_FAST = 0.6  # 跟走缩放进度一步走两级的额外代价：能慢就慢


def walk_dp(scene, fa, fb, t0, d, feet_fn, keeps=(), musts=(), label="", grid=None, dip=0.0):
    """跟走（v3 退回 1）：运动段从小炸实际挪脚的时刻 t0 开始，到到站时刻结束。
    缩放沿固定曲线 ln s = (1−u)·ln s离站 + u·ln s到站 − dip·4u(1−u) 走，格子的第三维是进度 u，只增不减
    （dip = 0 时缩放在两头之间单调，不会先拉远再推回；dip > 0 时整段只降一次、回一次）；
    画面中心在标称路线（walk_nominal）周围的格子里挑，每 0.1 秒最多挪一格。
    小炸外框从起动那一刻起至少 ZIG_HARD 在画里（起动时不到的，ZIG_RAMP 秒内升上去），用实际脚底算；字幕胶带压纸面内容近乎硬约束。
    返回 (samples, 报告)；报告按 60 fps 逐帧用实际脚底复算小炸可见比例。"""
    grid = grid or ContentGrid(scene)
    n = max(12, int(math.ceil(d / FOLLOW_DT)))
    xs = [d * i / n for i in range(n + 1)]
    dt = d / n
    lsa, lsb = math.log(fa[2]), math.log(fb[2])
    nominal = walk_nominal(scene, fa, fb, t0, d, feet_fn, start=0.0)
    OX, OY, OU = np.meshgrid(np.array(GX), np.array(GY), np.array(GU), indexing="ij")
    shape = OX.shape
    S = np.exp(lsa + (lsb - lsa) * OU - dip * 4 * OU * (1 - OU))
    cv = scene.canvas
    F0, F1 = fa, fb
    pan_end = math.hypot(F1[0] - F0[0], F1[1] - F0[1]) * (F1[2] + F0[2]) / 2
    z0 = np.array(feet_fn(t0))
    zstart = float(vis_frac(np.array([fa]), zig_box(*feet_fn(t0)))[0])
    costs = []
    for i, x in enumerate(xs):
        t = t0 + x
        bx, by, _ = nominal(x)
        fr = np.stack([bx + OX * W / S, by + OY * H / S, S], axis=-1)
        c = np.zeros(shape)
        hw, hh = W / 2 / S, H / 2 / S
        c[(fr[..., 0] - hw < cv[0] - 0.5) | (fr[..., 1] - hh < cv[1] - 0.5) | (fr[..., 0] + hw > cv[2] + 0.5) | (fr[..., 1] + hh > cv[3] + 0.5)] = 1e9
        zv = vis_frac(fr, zig_box(*feet_fn(t)))
        c += dt * W_ZIG * np.clip(0.95 - zv, 0, None) / 0.95
        floor = ZIG_HARD if zstart >= ZIG_HARD else zstart + (ZIG_HARD - zstart) * min(1.0, x / ZIG_RAMP)
        c[zv < floor - 0.01] += 1e4
        for r, until in keeps:
            if t <= until + KEEP_PAD:
                c += dt * W_KEEP * (1 - vis_frac(fr, r))
        for r, until in musts:
            if t <= until + KEEP_PAD:
                c += dt * W_MUST * (1 - vis_frac(fr, r))
        dx_, dy_ = fr[..., 0] - F0[0], fr[..., 1] - F0[1]
        pan = np.hypot(dx_, dy_) * (fr[..., 2] + F0[2]) / 2
        zd = np.array(feet_fn(t)) - z0
        along = (zd[0] * dx_ + zd[1] * dy_) / np.maximum(1.0, dx_ ** 2 + dy_ ** 2)
        c[(pan > pan_end) & (along < FOLLOW_SHARE_MIN)] += dt * W_FAR
        sh = grid.shares(fr, t, dt)
        c += dt * W_TAPE * np.where(sh > TAPE_FREE, 0.5 + 5 * sh, 0.0)
        e = x / d
        e = e * e * (3 - 2 * e)
        c += dt * (W_DEV * (OX ** 2 + OY ** 2) * 10 + W_U * (OU - e) ** 2 * 10 * ((lsb - lsa) ** 2 + dip ** 2) * 25)
        costs.append(c)
    ci = (GX.index(0.0), GY.index(0.0), 0)
    ce = (GX.index(0.0), GY.index(0.0), len(GU) - 1)
    acc = np.full(shape, np.inf)
    acc[ci] = 0.0
    shifts = [(a, b, c_) for a in (-1, 0, 1) for b in (-1, 0, 1) for c_ in (0, 1, 2)]
    back = []
    for i in range(1, n + 1):
        best = np.full(shape, np.inf)
        arg = np.zeros(shape, np.int8)
        pad = np.pad(acc, 2, constant_values=np.inf)
        for k, (a, b, c_) in enumerate(shifts):
            src = (pad[2 - a:2 - a + shape[0], 2 - b:2 - b + shape[1], 2 - c_:2 - c_ + shape[2]]
                   + W_STEP * (abs(a) + abs(b) + abs(c_)) + W_FAST * max(0, c_ - 1))
            m = src < best
            best[m] = src[m]
            arg[m] = k
        acc = best + costs[i]
        back.append(arg)
    if not np.isfinite(acc[ce]):
        raise SystemExit(f"跟走规划无解：{label} {t0:.2f}+{d:.2f}")
    cur = ce
    path = [cur]
    for arg in reversed(back):
        a, b, c_ = shifts[int(arg[cur])]
        cur = (cur[0] - a, cur[1] - b, cur[2] - c_)
        path.append(cur)
    path.reverse()
    raw = np.array([[GX[p[0]], GY[p[1]], GU[p[2]]] for p in path])

    def smooth(o):
        out = o.copy()
        out[:, :2] = smooth_off(o[:, :2].copy())
        u = smooth_off(o[:, 2:3] - np.linspace(0, 1, len(o))[:, None])[:, 0] + np.linspace(0, 1, len(o))
        out[:, 2] = np.clip(np.maximum.accumulate(u), 0.0, 1.0)
        out[0, 2], out[-1, 2] = 0.0, 1.0
        return out

    off = smooth(raw)

    def frame_at(i, o):
        bx, by, _ = nominal(xs[i])
        s = math.exp(lsa + (lsb - lsa) * o[2] - dip * 4 * o[2] * (1 - o[2]))
        return np.array([bx + o[0] * W / s, by + o[1] * H / s, s])

    # 平滑会把贴着卡片边走的取景推回卡片上、或让小炸出画：那几步改回规划原值（原值每 0.1 秒只挪一格，不甩）
    for _ in range(4):
        bad = []
        for i in range(1, n):
            fs, fr_ = frame_at(i, off[i]), frame_at(i, raw[i])
            zf = zig_box(*feet_fn(t0 + xs[i]))
            if ((grid.shares(fs[None], t0 + xs[i], dt)[0] > TAPE_FREE and grid.shares(fr_[None], t0 + xs[i], dt)[0] <= TAPE_FREE)
                    or (vis_frac(fs[None], zf)[0] < ZIG_HARD - 0.01 <= vis_frac(fr_[None], zf)[0])):
                bad.append(i)
        if not bad:
            break
        for i in bad:
            off[max(1, i - 1):min(n, i + 2)] = raw[max(1, i - 1):min(n, i + 2)]
        off[:, 2] = np.clip(np.maximum.accumulate(off[:, 2]), 0.0, 1.0)
    samples = []
    for i, x in enumerate(xs):
        f = frame_at(i, off[i]) if 0 < i < n else (fa if i == 0 else fb)
        samples.append([round(x, 3), round(float(f[0]), 1), round(float(f[1]), 1), round(float(f[2]), 5)])
    return samples, follow_report(scene, samples, t0, d, feet_fn, grid, keeps, musts, label), float(acc[ce])


TAPE_RUN_SHARE, TAPE_RUN_FRAMES = 0.003, 4  # 跟走验收：胶带下内容超 0.3% 连续 4 帧算压（scripts/recheck08.py 和检查工具是超 0.5% 连续 6 帧，留一档余量）


def point_share(scene, f, t):
    """同 scripts/recheck08.py 的字幕压内容口径：胶带外框里每 6 画面像素取一点换到画布上，落在此刻在纸上的元素外框（外扩 COVER_PAD）里的比例；
    几块胶带取最大。v2 成片规则 7 通过时，这个口径在数据上是 0 段。"""
    tapes = scene.tapes_in(t - 1e-6, t + 1e-6)
    if not tapes:
        return 0.0
    cx, cy, s = f
    v0x, v0y = cx - W / 2 / s, cy - H / 2 / s
    rects = scene.visible_all(t)
    out = 0.0
    for tp in tapes:
        bw, bh = tp["x1"] - tp["x0"], tp["y1"] - tp["y0"]
        nx, ny = max(4, int(bw / 6)), max(3, int(bh / 6))
        X = v0x + (tp["x0"] + (np.arange(nx) + 0.5) * bw / nx) / s
        Y = v0y + (tp["y0"] + (np.arange(ny) + 0.5) * bh / ny) / s
        mask = np.zeros((ny, nx), bool)
        for r in rects:
            if r[2] + COVER_PAD < X[0] or r[0] - COVER_PAD > X[-1] or r[3] + COVER_PAD < Y[0] or r[1] - COVER_PAD > Y[-1]:
                continue
            mask |= np.outer((Y >= r[1] - COVER_PAD) & (Y <= r[3] + COVER_PAD), (X >= r[0] - COVER_PAD) & (X <= r[2] + COVER_PAD))
        out = max(out, float(mask.mean()))
    return out


def follow_clean(rep):
    """跟走验收：字幕不压内容、小炸不低于硬下限、要留的卡留住。"""
    return rep["tape_runs"] == 0 and rep["zig_min"] >= ZIG_HARD - 0.02 and all(k >= 0.99 for k in rep["keep_min"])


def follow_report(scene, samples, t0, d, feet_fn, grid, keeps=(), musts=(), label=""):
    """按 60 fps 逐帧（关键帧之间线性插值，同底座）复算：小炸可见比例（实际脚底）、胶带压内容、缩放来回（总变化减净变化）、最大画面速度。"""
    st = np.array(samples, float)
    fr0, fr1 = int(math.ceil(t0 * FPS - 1e-9)), int(math.floor((t0 + d) * FPS + 1e-9))
    ts = np.arange(fr0, fr1 + 1) / FPS
    x = np.clip(ts - t0, 0, d)
    cam = np.stack([np.interp(x, st[:, 0], st[:, j]) for j in (1, 2, 3)], axis=1)
    zig = np.array([float(vis_frac(cam[k:k + 1], zig_box(*feet_fn(t)))[0]) for k, t in enumerate(ts)])
    tape = np.array([point_share(scene, cam[k], t) for k, t in enumerate(ts)])
    ls = np.log(st[:, 3])
    rev = (np.abs(np.diff(ls)).sum() - abs(ls[-1] - ls[0])) / 2
    v = np.hypot(np.diff(cam[:, 0]), np.diff(cam[:, 1])) * cam[1:, 2] * FPS
    keep_min = [round(min(float(vis_frac(cam[k:k + 1], r)[0]) for k, t in enumerate(ts) if t <= until) if any(ts <= until) else 1.0, 3)
                for r, until in list(keeps) + list(musts)]
    k = int(np.argmin(zig))
    over = np.flatnonzero(tape > TAPE_RUN_SHARE)
    runs = [r for r in np.split(over, np.where(np.diff(over) != 1)[0] + 1) if len(r) >= TAPE_RUN_FRAMES] if len(over) else []
    return dict(label=label, t0=round(t0, 3), d=round(d, 3), zig_min=round(float(zig.min()), 3), zig_min_at=round(float(ts[k]), 2),
                zig_out_frames=int((zig < 1e-6).sum()), tape_max=round(float(tape.max()), 4), tape_runs=len(runs),
                tape_run_at=[round(float(ts[r[0]]), 2) for r in runs], zoom_reversal=round(float(rev), 4),
                v_max=round(float(v.max()) if len(v) else 0.0), keep_min=keep_min)


def walk_feet(scene, t0, d):
    """跟走时小炸脚底：路径线性插值，晚 WALK_LAG 秒（动作库起步慢一点）。"""
    def f(t):
        return feet_at(scene, min(t0 + d, max(t0, t - WALK_LAG)))
    return f


def plan(route, layout, data_dir, work, zig_json=None):
    """zig_json：底座 `validate --zig` 对 data_dir 算出的逐帧脚底（v3：跟走、跟飞按它规划）；不给就退回路径线性插值（v2 的做法）。"""
    import os
    media = os.environ["RAYCHUI_MEDIA_ROOT"]
    scene = Scene(Path(data_dir), media, work)
    feet = Feet(zig_json) if zig_json else None
    script = (EP / "source" / "script.txt").read_text()
    scene.set_reads(script)
    anchor = Anchor(script, scene.words)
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
    takeoffs = [a for a in scene.acts if a["action"] == "plane_takeoff"]
    follows = []
    grid = ContentGrid(scene)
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
        # 纸飞机上机（退回项 7）：起飞动作前 0.4 秒起到镜头跟飞，小炸要在画里
        tk = next((a for a in takeoffs if v.t1 - 1.5 <= a["start"] <= v.t1), None) if not last else None
        scene.zig_windows = [(tk["start"] - 0.4, t_end, TAKEOFF_ZIG)] if tk else []
        # 退一步只在头一次到站时用：预演报告要求回访的每个停留点（含退一步回来后的那段）都和头一次的某个停留点同位置同取景
        moves, frames = plan_visit(scene, v, t_end, cur, allow_step=v.station not in seen, depart_zig=not last and not tk)
        scene.zig_windows = []
        seen.add(v.station)
        for kind, t0, d, fa, fb, a in moves:
            if kind == "push":
                aid = act_id.get(round(a["start"], 4))
                expr = f"@{aid}+{round(t0 - a['start'], 3):g}" if aid else anchor.expr(t0)
                add_move(expr, samples_for(fa, fb, d, fast_profile, step=0.05))
            elif kind == "pullout":
                pid = add_step(v, t0, a)
                add_move(f"@{pid}+{STEP_CAM_DELAY:g}", samples_for(fa, fb, STEP_CAM_DUR, fast_profile, step=0.05))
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
            if feet is not None:  # v3：跟飞从飞机离地（脚底第一次挪动）那一帧起，不在起跳蹲身时先动
                t0 = feet.first_move(v.t1 - 0.5, nv.t0) - 1 / FPS
                ff = feet
            else:
                t0, ff = v.t1 - 0.3, (lambda t: feet_at(scene, t))
            d = nv.t0 - t0
            samples, frep = follow_dp(scene, flight_base(scene, cur, F1, t0, d), t0, d, ff,
                                      label=f"fly {v.station}->{nv.station}", grid=grid)
            if feet is not None:
                frep.update(follow_report(scene, samples, t0, d, ff, grid, label=frep["label"]), zig_hard=frep["zig_hard"])
            add_move(f"@{dep_key}{t0 - v.t1:+.3f}", samples)
        else:
            keeps, musts = [], []
            # 读完卡再离开（退回项 4）：离站时还在念的卡留在画里，念完再让它出画
            for r, until, eid, seg in scene.read_until:
                if scene.rect_by_id[eid]["station"] == v.station and v.t1 < until <= nv.t0 - 0.8:
                    keeps.append((r, until))
            # 读图留白（退回项 5）跨过离站时刻的，留到留白结束（P38 访谈四问）
            hold_to = v.t1
            for r, a, b, ids, st in scene.musts:
                if st == v.station and a < v.t1 + 0.5 and b > v.t1:
                    musts.append((r, min(b, nv.t0 - 0.8)))
                    hold_to = max(hold_to, b)  # v3 退回 4：留白里镜头不动，留白结束才起动
            if feet is not None:
                # v3 退回 1：镜头在小炸第一次挪脚时才起动（动作库起步先转身约 0.2 秒），用实际脚底规划
                t0 = max(feet.first_move(v.t1, nv.t0) - 1 / FPS, hold_to)
                d = nv.t0 - t0
                samples, frep = walk_plan(scene, cur, F1, t0, d, feet, keeps, musts, label=f"walk {v.station}->{nv.station}", grid=grid)
                add_move(f"@{dep_key}+{t0 - v.t1:.3f}", samples)
            else:
                d = nv.t0 - v.t1
                wf = walk_feet(scene, v.t1, d)
                samples, frep = follow_dp(scene, walk_nominal(scene, cur, F1, v.t1, d, wf), v.t1, d, wf, keeps, musts, zig_ramp=0.8,
                                          label=f"walk {v.station}->{nv.station}", grid=grid)
                add_move(f"@{dep_key}", samples)
        follows.append(frep)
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
    (Path(work) / "camera08-report.json").write_text(json.dumps(dict(visits=report, follows=follows), ensure_ascii=False, indent=1) + "\n")
    gains = [fr["gain"] for r in report for fr in r["frames"]]
    stuck = sum(fr["stuck"] for r in report for fr in r["frames"])
    bad_f = [f for f in follows if (not follow_clean(f) if "tape_runs" in f else (f["tape_max"] > 0.004 or f["zig_min"] < 0.5))
             or f.get("dip", 0) > 0]
    return dict(visits=len(report), phases=len(gains), segments=len(merged), steps=len(steps), follows=len(follows), follows_flagged=bad_f,
                gain_median=sorted(gains)[len(gains) // 2] if gains else None,
                gain_min=min(gains) if gains else None, stuck=stuck)
