#!/usr/bin/env python3
"""第 08 步返修自检：只读本期数据（不渲染），按第 09 步《成片检查记录》v1 退回清单的口径复算各项，便于改完镜头和路线后先在数据上核对。

成片上的最终判定仍以检查工具（规则 1、7 要成片）和抽帧为准；本脚本是改数据时的快速估算，口径写在每一项旁边：
  - 字幕压内容（退回项 2，规则 7）：逐帧把字幕胶带外框（底座 tapeBox）换到画布上，和此刻在纸上的站点元素外框（含贴片胶带、投影外扩 PAD）求重合，
    占胶带面积 > 0.5%、连续 ≥ 6 帧记一段（同检查工具 film.cover_runs）。元素外框不计旋转、PNG 透明边也算，偏保守。
  - 起步急甩（退回项 3）：每次走路离站后 1.5 秒内，任意 7 帧窗口里镜头平移（画面像素，按窗口末帧缩放折算）和小炸脚底位移，同检查记录的复核脚本。
  - 读完卡再离开（退回项 4）、读图留白（退回项 5）：指定元素在指定时段里落在画面内的最小比例。
  - 退步拉远（退回项 6）：每次“退一步”（路径点 id 含 s1/s2…）从起步到回原地，小炸精灵外框在画内的最小比例。
  - 纸飞机上机（退回项 7）：每次 plane_takeoff 动作期间小炸精灵外框在画内的最小比例。

用法（期目录下）：
  uv run --quiet --with numpy python -I scripts/recheck08.py <数据目录> --zig <zig.json> [--json <输出>]
zig.json 由底座 `npm run validate -- --data <数据目录> --zig <zig.json>` 算出（小炸按动作库取用时逐帧脚底位置）。需要 RAYCHUI_MEDIA_ROOT。
"""
import argparse, json, math, os, sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import camera08 as C  # noqa: E402

FPS = 60
W, H = 1920, 1080
PAD = 14  # 元素外框外扩（画布像素）：贴片胶带探出边、投影
COVER_SHARE, COVER_MIN = 0.005, 6

# 退回项 4：卡、读到哪个时刻（words 末词 end）
READ_CARDS = [("P13", "C-norman", 164.74), ("P29", "C-3q", 369.47), ("P50", "I-craft", 650.56), ("P40", "I-agents", 519.48)]
# 退回项 5：读图留白（段、时段、要同框完整的元素）
PAUSES = [("P16", 205.33, 207.34, ["D-dot", "D-pill"]), ("P26", 340.20, 343.34, ["F-lumina", "F-after", "F-tags"]),
          ("P30", 386.60, 388.59, ["G-med", "G-chip"]), ("P38", 488.56, 492.60, ["I-qs"])]


def ease_cubic(p):
    return np.where(p < 0.5, 4 * p ** 3, 1 - (-2 * p + 2) ** 3 / 2)


def camera_frames(route, n):
    keys = route["camera"]["keys"]
    kt = np.array([k["t"] for k in keys])
    t = np.arange(n + 1) / FPS
    i = np.clip(np.searchsorted(kt, t, side="left"), 1, len(kt) - 1)
    a, b = i - 1, i
    p = np.clip((t - kt[a]) / np.maximum(kt[b] - kt[a], 1e-9), 0, 1)
    cub = np.array([keys[j].get("ease") == "cubic" for j in range(len(keys))])
    p = np.where(cub[b], ease_cubic(p), p)
    out = np.zeros((n + 1, 3))
    for c, f in enumerate(("x", "y", "scale")):
        kv = np.array([k[f] for k in keys])
        out[:, c] = kv[a] + (kv[b] - kv[a]) * p
    out[t <= kt[0]] = [keys[0]["x"], keys[0]["y"], keys[0]["scale"]]
    out[t >= kt[-1]] = [keys[-1]["x"], keys[-1]["y"], keys[-1]["scale"]]
    return out


class Data:
    def __init__(self, data_dir, zig_json):
        media = os.environ["RAYCHUI_MEDIA_ROOT"]
        self.scene = C.Scene(Path(data_dir).resolve(), media, None)
        self.route = self.scene.route
        self.n = int(round(self.route["duration"] * FPS))
        self.cam = camera_frames(self.route, self.n)
        if zig_json:
            z = json.loads(Path(zig_json).read_text())
        else:  # 近似：路径线性插值、走路晚 0.12 秒（改数据时快速估算用；交付前用底座算的 zig.json）
            path = self.route["zig"]["path"]
            pt = np.array([p["t"] for p in path]); px = np.array([p["x"] for p in path]); py = np.array([p["y"] for p in path])
            t = np.arange(self.n + 1) / FPS
            z = {"feet": np.stack([np.interp(t - 0.12, pt, px), np.interp(t - 0.12, pt, py)], 1).tolist(),
                 "sprite": {"width": 644, "height": 874, "feetX": 322, "feetY": 849}}
        self.feet = np.array(z["feet"], float)
        sp = z["sprite"]
        k = self.route["zig"]["height"] / sp["height"]
        self.zoff = (-sp["feetX"] * k, -sp["feetY"] * k, (sp["width"] - sp["feetX"]) * k, (sp["height"] - sp["feetY"]) * k)
        self.items = {it["id"]: it for it in self.scene.items if it["id"]}

    def view(self, i):
        x, y, s = self.cam[i]
        return (x - W / 2 / s, y - H / 2 / s, x + W / 2 / s, y + H / 2 / s)

    def zig_box(self, i):
        fx, fy = self.feet[i]
        o = self.zoff
        return (fx + o[0], fy + o[1], fx + o[2], fy + o[3])

    def zig_vis(self, i):
        b = self.zig_box(i)
        return C.inter(self.view(i), b) / C.area(b)

    def rect_vis(self, i, r):
        return C.inter(self.view(i), r) / C.area(r)

    def fr(self, t):
        return int(min(self.n, max(0, round(t * FPS))))


# ---------------------------------------------------------------- 退回项 2：字幕压内容

def caption_cover(d):
    tapes = d.scene.tapes
    items = [(tuple(it["rect"]), it["wins"], it["id"]) for it in d.scene.items]
    bad = []  # (frame, share, ids)
    for tp in tapes:
        i0, i1 = d.fr(tp["start"]), d.fr(tp["end"])
        bw, bh = tp["x1"] - tp["x0"], tp["y1"] - tp["y0"]
        nx, ny = max(4, int(bw / 6)), max(3, int(bh / 6))
        gx = tp["x0"] + (np.arange(nx) + 0.5) * bw / nx
        gy = tp["y0"] + (np.arange(ny) + 0.5) * bh / ny
        for i in range(i0, i1):
            t = i / FPS
            x, y, s = d.cam[i]
            v0x, v0y = x - W / 2 / s, y - H / 2 / s
            cx = v0x + gx / s
            cy = v0y + gy / s
            box = (cx[0], cy[0], cx[-1], cy[-1])
            mask = np.zeros((ny, nx), bool)
            ids = []
            for r, wins, eid in items:
                if not any(a <= t < b for a, b in wins):
                    continue
                rr = (r[0] - PAD, r[1] - PAD, r[2] + PAD, r[3] + PAD)
                if rr[2] < box[0] or rr[0] > box[2] or rr[3] < box[1] or rr[1] > box[3]:
                    continue
                mx = (cx >= rr[0]) & (cx <= rr[2])
                my = (cy >= rr[1]) & (cy <= rr[3])
                m = np.outer(my, mx)
                if m.any():
                    mask |= m
                    ids.append(eid)
            share = float(mask.mean())
            if share > COVER_SHARE:
                bad.append((i, share, ids))
    runs, cur = [], []
    for f in bad:
        if cur and f[0] == cur[-1][0] + 1:
            cur.append(f)
        else:
            if len(cur) >= COVER_MIN:
                runs.append(cur)
            cur = [f]
    if len(cur) >= COVER_MIN:
        runs.append(cur)
    out = []
    for r in runs:
        w = max(r, key=lambda f: f[1])
        out.append(dict(start=round(r[0][0] / FPS, 2), end=round(r[-1][0] / FPS, 2), worst=round(w[1], 3), at=round(w[0] / FPS, 2), ids=w[2]))
    return out


# ---------------------------------------------------------------- 退回项 3：起步急甩

def walk_starts(d):
    acts = d.route["zig"]["actions"]
    out = []
    prev = None
    for a in acts:
        if a["action"] == "walk" and (prev is None or prev["action"] != "walk"):
            out.append(a["start"])
        prev = a
    return out


def jerks(d, win=7, horizon=1.5):
    out = []
    for t0 in walk_starts(d):
        i0, i1 = d.fr(t0 - 0.3), min(d.n - win, d.fr(t0 + horizon))
        best = None
        for i in range(i0, i1):
            j = i + win
            s = d.cam[j, 2]
            pan = float(np.hypot(*(d.cam[j, :2] - d.cam[i, :2])) * s)
            feet = float(np.hypot(*(d.feet[j] - d.feet[i])) * s)
            if best is None or pan > best[1]:
                best = (i, pan, feet)
        out.append(dict(walk=round(t0, 2), at=round(best[0] / FPS, 2), pan7=round(best[1]), feet7=round(best[2])))
    return out


# ---------------------------------------------------------------- 退回项 4、5

def min_vis(d, eid, t0, t1):
    r = d.items[eid]["rect"]
    vals = [d.rect_vis(i, r) for i in range(d.fr(t0), d.fr(t1) + 1)]
    k = int(np.argmin(vals))
    return round(float(vals[k]), 3), round((d.fr(t0) + k) / FPS, 2)


def read_cards(d):
    out = []
    for seg, eid, t_last in READ_CARDS:
        if eid not in d.items:
            out.append(dict(seg=seg, id=eid, missing=True)); continue
        it = d.items[eid]
        t0 = max(it["reveal"] + 0.4, t_last - 3.0)
        v, at = min_vis(d, eid, t0, t_last)
        out.append(dict(seg=seg, id=eid, until=t_last, min_vis=v, at=at))
    return out


def pauses(d):
    out = []
    for seg, t0, t1, ids in PAUSES:
        row = dict(seg=seg, t0=t0, t1=t1)
        for eid in ids:
            if eid not in d.items:
                row[eid] = "missing"; continue
            it = d.items[eid]
            shown = [any(a <= t < b for a, b in it["wins"]) for t in (t0, (t0 + t1) / 2, t1 - 0.02)]
            v, at = min_vis(d, eid, t0, t1)
            row[eid] = dict(min_vis=v, at=at, shown_at_start=shown[0], shown_all=all(shown))
        out.append(row)
    return out


# ---------------------------------------------------------------- 退回项 6、7

def steps(d):
    path = d.route["zig"]["path"]
    out = []
    # 编译产物没有 id：退一步是同一 x 上 “原地 → 退 100 → 原地”，各 1 秒
    for a, b, c in zip(path, path[1:], path[2:]):
        if a["y"] == b["y"] == c["y"] and a["x"] == c["x"] and abs(b["x"] - a["x"]) == C.STEP and abs((b["t"] - a["t"]) - C.STEP_TIME) < 1e-3:
            i0, i1 = d.fr(a["t"] - 0.2), d.fr(c["t"] + 0.2)
            vals = [d.zig_vis(i) for i in range(i0, i1 + 1)]
            k = int(np.argmin(vals))
            out.append(dict(t=round(a["t"], 2), min_vis=round(float(vals[k]), 3), at=round((i0 + k) / FPS, 2)))
    return out


def takeoffs(d):
    out = []
    for a in d.route["zig"]["actions"]:
        if a["action"] == "plane_takeoff":
            i0, i1 = d.fr(a["start"]), d.fr(a["end"])
            vals = [d.zig_vis(i) for i in range(i0, i1 + 1)]
            k = int(np.argmin(vals))
            out.append(dict(t0=round(a["start"], 2), t1=round(a["end"], 2), min_vis=round(float(vals[k]), 3), at=round((i0 + k) / FPS, 2)))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data")
    ap.add_argument("--zig", help="底座算的小炸逐帧位置；不给就按路径线性近似")
    ap.add_argument("--json")
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    d = Data(a.data, a.zig)
    only = set(filter(None, a.only.split(",")))
    res = {}
    for name, fn in [("cover", caption_cover), ("jerks", jerks), ("read", read_cards), ("pauses", pauses), ("steps", steps), ("takeoffs", takeoffs)]:
        if not only or name in only:
            res[name] = fn(d)
    res["frames"] = d.n
    if a.json:
        Path(a.json).write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
    for k, v in res.items():
        if isinstance(v, list):
            print(f"== {k}（{len(v)}）")
            for row in v:
                print("  ", json.dumps(row, ensure_ascii=False))
        else:
            print(f"== {k}: {v}")


if __name__ == "__main__":
    main()
