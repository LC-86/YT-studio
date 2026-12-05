"""#13 v5：显现时小炸朝向和手到内容的距离自查（数据层，可重复跑）。

    cd channels/raychui
    uv run --project checks --locked --quiet python -B episodes/01-page-three/scripts/reach16.py \
        --data <v5 数据目录> [--v3 <v3 数据目录，默认期目录>] [--stations c,d,i] [--out 报告.md]

对每一处内容显现（检查工具 checkkit 的同一套判法，第 0 帧已在纸上的不算），在显现那一刻算：
- 朝向：小炸当时动作的朝向，是否对着显现物（显现物中心在他脚底哪一侧；显现物横跨他脚底 ±80 画布像素时算“头上”，哪边都对）；
- 距离：手（拿着教鞭、笔时取鞭尖、笔尖）到显现物外框的距离（画布像素，在框内为 0）。外框取显现后 0.6 秒（入场动画走完）。
同一处显现在 v3（镜像前）也算一遍。列出：朝向反了的；距离比 v3 多 150 以上且超过 v3 的 1.5 倍的（“远”）。
同一站、同一刻（0.05 秒内）一起显现的几件算一组（如一张截图上同时画出的两道高亮、叠在一起出现的三张卡），“远”按组里最近的一件比。
另查读序（供参考，不计入退出码）：同一站里 3 秒内先后显现、上下对齐（竖向重叠 ≥ 50%）、左右分开的两件，v3 是先左后右、
现在变成先右后左的，列为“读序反”，由人判断口播是不是按这个次序讲、要不要改。
退出码：有“朝向反”或“远”时为 1。
"""

import argparse
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EP = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(EP.parents[1] / "checks"))

import build12_opening as b  # noqa: E402
import readcheck13 as rc  # noqa: E402
from checkkit.episode import Episode  # noqa: E402
from checkkit.reveals import find_reveals  # noqa: E402

OVERHEAD = 80  # 显现物横跨脚底 ±80 时算在头上
FAR_ADD, FAR_MUL = 150, 1.5
SETTLE = 0.6


def resolve(layout, where):
    """reveal.where（stations[1].elements[5].children[2]）→ 元素 dict。"""
    el = None
    cur = layout
    for part in where.replace(".src", "").split("."):
        name, idx = part[:-1].split("[")
        cur = cur[name][int(idx)]
        el = cur
    return el


class Data:
    def __init__(self, d: Path):
        self.d = d
        self.layout = json.loads((d / "layout.json").read_text())
        self.route = json.loads((d / "route.json").read_text())
        self.ep = Episode.load(d, layout=self.layout)
        rc.use_frame(self.route)
        self.nodes = rc.flatten(self.layout)
        self.by_el = {id(n.el): n for n in self.nodes}

    def box(self, el, t):
        n = self.by_el.get(id(el))
        if n is None:
            return None
        for tt in (t + SETTLE, t + 0.2, t + 0.02):
            p = rc.placed(n, tt)
            if p:
                return p[3]
        return None

    def zig(self, t):
        x, y = b.sample_path(self.route["zig"]["path"], t)
        act = next((a for a in self.route["zig"]["actions"] if a["start"] <= t < a["end"]), None)
        hold = next((h for h in self.route["zig"]["holds"] if h["start"] <= t < h["end"]), None)
        f = 1 if (act or {}).get("facing", "right") == "right" else -1
        tip = rc.TIPS.get(hold["item"]) if hold else None
        hx, hy = (x + f * tip[0], y + tip[1]) if tip else (x + f * rc.HAND[0], y + rc.HAND[1])
        return x, y, f, (act or {}).get("action", "-"), (hold or {}).get("item"), (hx, hy)


def measure(D: Data, rv):
    el = resolve(D.layout, rv.where)
    bx = D.box(el, rv.t)
    if bx is None:
        return None
    x, y, f, act, item, (hx, hy) = D.zig(rv.t)
    cx = (bx[0] + bx[2]) / 2
    if bx[0] - OVERHEAD <= x <= bx[2] + OVERHEAD and bx[0] <= x + f * 40 <= bx[2]:
        side_ok, side = True, "头上"
    else:
        side_ok = (cx - x) * f > 0
        side = "前" if side_ok else "身后"
    dx = max(bx[0] - hx, 0, hx - bx[2])
    dy = max(bx[1] - hy, 0, hy - bx[3])
    return {"t": round(rv.t, 2), "station": rv.station, "id": el.get("id") or rv.where, "where": rv.where, "kind": rv.kind,
            "action": act, "facing": "右" if f > 0 else "左", "item": item, "side": side, "side_ok": side_ok,
            "dist": round(math.hypot(dx, dy)), "box": [round(v) for v in bx]}


def collect(D: Data, stations):
    out = []
    for rv in find_reveals(D.ep):
        if rv.station is None or (stations and rv.station not in stations):
            continue
        m = measure(D, rv)
        if m:
            out.append(m)
    # 同站同刻一起显现的算一组：组里最近的距离
    for r in out:
        grp = [o for o in out if o["station"] == r["station"] and abs(o["t"] - r["t"]) <= 0.05]
        r["group_dist"] = min(o["dist"] for o in grp)
        r["group"] = len(grp)
    return out


def order_flags(rows):
    """同站 3 秒内先后显现、上下对齐、左右分开的两件：先左后右为 +1，先右后左为 −1。"""
    out = {}
    rows = sorted(rows, key=lambda r: r["t"])
    for i, a in enumerate(rows):
        for c in rows[i + 1:]:
            if c["t"] - a["t"] > 3.0:
                break
            if c["station"] != a["station"] or c["id"] == a["id"]:
                continue
            A, C = a["box"], c["box"]
            ov = min(A[3], C[3]) - max(A[1], C[1])
            if ov < 0.5 * min(A[3] - A[1], C[3] - C[1]):
                continue
            if C[0] >= A[2] - 10:
                out[(a["id"], c["id"])] = (+1, a["t"], c["t"])
            elif A[0] >= C[2] - 10:
                out[(a["id"], c["id"])] = (-1, a["t"], c["t"])
    return out


def grp_note(o, r):
    """一组同时显现时注明组里最近的距离（“远”按它比）。"""
    if r["group"] < 2:
        return ""
    return f"（同时 {r['group']} 件，最近 {o['group_dist'] if o else '—'}→{r['group_dist']}）"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--v3", default=str(EP))
    ap.add_argument("--stations", default="c,d,i")
    ap.add_argument("--all", action="store_true", help="表里列出全部显现（默认只列有问题的）")
    ap.add_argument("--out")
    a = ap.parse_args()
    stations = set(a.stations.split(",")) if a.stations else set()
    V3, V5 = Data(Path(a.v3)), Data(Path(a.data))
    old = {(r["where"], r["kind"]): r for r in collect(V3, stations)}
    new = collect(V5, stations)
    lines = [f"# 显现时的朝向与距离（{a.data}，对照 {a.v3}；站 {a.stations or '全部'}）", "",
             f"判法：朝向反 = 显现物在小炸身后；远 = 手（或鞭尖、笔尖）到显现物比 v3 多 {FAR_ADD} 以上且超过 v3 的 {FAR_MUL} 倍（画布像素）。",
             "", "| 时刻 | 站 | 显现物 | 动作 | 朝向 | 方位 v3→现 | 距离 v3→现 | 判定 |", "|---|---|---|---|---|---|---|---|"]
    bad = 0
    shown = 0
    for r in new:
        o = old.get((r["where"], r["kind"]))
        flags = []
        if not r["side_ok"] and (o is None or o["side_ok"]):
            flags.append("朝向反")
        elif not r["side_ok"]:
            flags.append("身后（v3 同）")
        if o and r["group_dist"] > o["group_dist"] + FAR_ADD and r["group_dist"] > o["group_dist"] * FAR_MUL:
            flags.append("远")
        real = [f for f in flags if f in ("朝向反", "远")]
        bad += bool(real)
        if real or a.all or flags:
            shown += 1
            lines.append(f"| {r['t']:.2f} | {r['station']} | {r['id']}{'（换图）' if r['kind'] == '换图' else ''} | {r['action']}"
                         f"{'·' + r['item'] if r['item'] else ''} | {r['facing']} | {o['side'] if o else '—'}→{r['side']} | "
                         f"{o['dist'] if o else '—'}→{r['dist']}{grp_note(o, r)} | {'、'.join(flags) or '✓'} |")
    if not shown:
        lines.append("| — | — | 没有问题 | | | | | |")
    o_ord = order_flags(list(old.values()))
    n_ord = order_flags(new)
    rev = [(k, v) for k, v in n_ord.items() if v[0] < 0 and o_ord.get(k, (0,))[0] > 0]
    lines += ["", f"读序反（供参考，不计入问题数；v3 先左后右、现在先右后左）：{len(rev)} 对"]
    for (ka, kc), (_, ta, tc) in rev:
        lines.append(f"- {ta:.2f} {ka} → {tc:.2f} {kc}")
    lines += ["", f"共 {len(new)} 处显现（站 {a.stations or '全部'}），朝向反或远 {bad} 项。"]
    text = "\n".join(lines)
    print(text)
    if a.out:
        Path(a.out).write_text(text + "\n")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
