"""#13 v4 位图清晰度审计：成片里每张位图最多被放大多少倍（换 1080 后镜头 scale 是 720 时的 1.5 倍）。

    uv run --project ../../checks --locked --quiet python -B scripts/clarity16.py --data <数据目录> [--out x.md] [--json x.json]

放大倍数 = 屏幕上的宽 ÷ 原图像素宽（屏幕上的宽 = 画布显示宽 × 镜头 scale，含元素自己的缩放动画）。
> 1 就是原图被拉大、会发虚；只数显现（不透明度 > 0.5）且至少一部分在画内的帧，每 0.1 秒取一帧。
卡片（patch）、便签、印章、胶带按部件库的展开方式拆成各自的位图分别量（同 readcheck13 的 flatten）。
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import readcheck13 as rc  # noqa: E402

DT = 0.1
OPAQUE = 0.5


def src_of(n):
    el = n.el
    if el.get("type") == "frames":
        return rc.frame0(el["src"])
    s = el.get("src")
    if s is None:
        return None
    return s if isinstance(s, str) else s["steps"][0]["v"]


def audit(data: Path):
    L, R, W = (json.loads((data / f).read_text()) for f in ("layout.json", "route.json", "words.json"))
    ck = rc.Checker(L, R, W)
    sw, sh = rc.SCREEN_W, rc.SCREEN_H
    bitmaps = []
    for n in ck.nodes:
        s = src_of(n)
        if s is None or n.el.get("type") not in ("image", "frames"):
            continue
        iw, _ = rc.png_size(s)
        bitmaps.append((n, s, iw, ck.envelope(n)))
    best = {}
    t = 0.0
    while t <= ck.dur + 1e-9:
        cx, cy, sc = ck.cam(t)
        vx0, vy0, vx1, vy1 = cx - sw / 2 / sc, cy - sh / 2 / sc, cx + sw / 2 / sc, cy + sh / 2 / sc
        for i, (n, s, iw, env) in enumerate(bitmaps):
            if env is None or env[2] < vx0 or env[0] > vx1 or env[3] < vy0 or env[1] > vy1:
                continue
            p = rc.placed(n, t)
            if not p or p[1] < OPAQUE:
                continue
            box = p[3]
            if box[2] < vx0 or box[0] > vx1 or box[3] < vy0 or box[1] > vy1:
                continue
            r = (box[2] - box[0]) * sc / iw
            if r > best.get(i, (0, 0))[0]:
                best[i] = (r, round(t, 1), sc)
        t = round(t + DT, 3)
    rows = []
    for i, (r, at, sc) in best.items():
        n, s, iw, _ = bitmaps[i]
        top = n.top.id or "?"
        rows.append({"id": n.id or f"{top}（{n.kind}）", "top": top, "kind": n.kind, "src": s, "px": iw,
                     "shown_w": round(n.w, 1), "ratio": round(r, 3), "at": at, "scale": round(sc, 3)})
    rows.sort(key=lambda x: -x["ratio"])
    return rows


def by_src(rows):
    """同一张图取最大的放大倍数。"""
    out = {}
    for x in rows:
        if x["src"] not in out or x["ratio"] > out[x["src"]]["ratio"]:
            out[x["src"]] = x
    return sorted(out.values(), key=lambda x: -x["ratio"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True, type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--json", type=Path)
    a = ap.parse_args()
    rows = audit(a.data)
    srcs = by_src(rows)
    blur = [x for x in srcs if x["ratio"] > 1.0]
    lines = ["# 位图清晰度审计（clarity16）", "",
             f"数据：`{a.data}`；放大倍数 = 屏幕宽 ÷ 原图像素宽，> 1 会发虚。每张图取全片最大的一次。", "",
             f"共 {len(srcs)} 张图，放大 > 1 的 {len(blur)} 张（> 1.2 的 {sum(x['ratio'] > 1.2 for x in srcs)} 张）。", "",
             "| 图 | 原图宽 | 最大放大 | 在哪一刻（镜头 scale） | 用在 |", "|---|---|---|---|---|"]
    for x in srcs:
        lines.append(f"| `{x['src']}` | {x['px']} | {x['ratio']:.2f} | {x['at']}（{x['scale']}） | {x['id']} |")
    text = "\n".join(lines) + "\n"
    if a.out:
        a.out.write_text(text)
    if a.json:
        a.json.write_text(json.dumps(srcs, ensure_ascii=False, indent=1) + "\n")
    print(f"共 {len(srcs)} 张图，放大 > 1 的 {len(blur)} 张")


if __name__ == "__main__":
    main()
