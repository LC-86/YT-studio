"""画面中间留白检查（样片 v6 起，主编 v5 意见第 3 条）：每 0.5 秒取一帧，量画面中间三分之一里最大的一块空纸；镜头停住时空得太大、又空了太久，就报出来。

    cd channels/raychui/episodes/02-impeccable/sample-p18-p22
    uv run --quiet --project ../../../checks python -I scripts/check_empty.py <样片.mp4> --head art/b2-open/data:0-206 [--report 检查截帧/v6/留白.json]

- 量哪里：画面 1920×1080 的中间三分之一竖条（x 640–1280），从上沿到 y 800。y 800 以下是字幕胶带的位置
  （三行胶带上沿约 800，频道硬规则 7 的字幕安全区），有没有字幕都不算进来，免得没字幕时把留给字幕的纸算成空白。
- 什么算空纸：按 1/4 分辨率（480×270）逐像素和纸色比。纸是频道统一的米白方格纸，方格线和纸张阴影比纸暗 30 以内；
  比纸暗 36 以上、偏色 34 以上、或比纸亮 30 以上的像素算「有东西」（墨线、纸片、网页、小炸、字）。按 16×16 画面像素一格，
  格里没有一个「有东西」的像素，这一格才算空。没印字的白纸（还没落卡的网页印纸）也算空，眼睛看上去一样是空的。
- 量多大：在空格里找面积最大的一块矩形（横平竖直），算它占中间这块（640×800）的比例（下称「空占比」）。
- 怎么算不合格：空占比超过 --max（默认 0.40）、镜头停住、并且这样的帧连着超过 --hold（默认 2.0）秒。
  镜头动没动从数据里读（检查工具 checkkit 的 camera_still，口径同硬规则 2）：样片 = --head 那份数据的若干帧 + --main 那份数据的若干帧
  （默认样片 data/ 的 231.0–294.8 秒）。数据目录可写绝对路径，例如核对旧版时用从 git 取出的旧数据。
  镜头移动中的帧、内容出场前一两秒的空纸，只列出来不判不合格：主编要的是停住看的那一镜别空着（理由和阈值来历见《制作记录.md》v6「留白检查」）。

只读成片和数据，不改任何文件（--report 写一份逐帧结果）。需要系统 ffmpeg。
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SAMPLE = HERE.parent
CHECKS = SAMPLE.parent.parent.parent / "checks"
FPS = 60

W, H = 1920, 1080
Q = 4                                # 量的时候缩到 1/4
BAND = (640, 1280, 0, 800)           # 中间三分之一：x0, x1, y0, y1（画面像素）
CELL = 16                            # 一格 16×16 画面像素
PAPER = np.array([248, 245, 234], dtype=np.int16)   # 纸色（方格纸空白处，成片里量的）
DARK, TINT = 36, 34                  # 比纸暗多少、偏色多少算「有东西」


def frames(film: Path, every: float):
    """按 every 秒一帧，从 0 秒起，产出 (秒, 1/4 分辨率 RGB 帧)"""
    w, h = W // Q, H // Q
    cmd = ["ffmpeg", "-v", "error", "-i", str(film), "-vf", f"fps=1/{every}:round=near,scale={w}:{h}:flags=area",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    i, size = 0, w * h * 3
    while True:
        buf = p.stdout.read(size)
        if len(buf) < size:
            break
        yield round(i * every, 3), np.frombuffer(buf, np.uint8).reshape(h, w, 3)
        i += 1
    p.wait()
    if p.returncode:
        raise SystemExit(f"ffmpeg 读不了 {film}")


def ink_mask(rgb: np.ndarray) -> np.ndarray:
    d = rgb.astype(np.int16) - PAPER
    dark = -d.mean(axis=2)                       # 比纸暗多少
    tint = np.abs(d - d.mean(axis=2, keepdims=True)).max(axis=2) * 2   # 偏离纸的色相多少
    return (dark > DARK) | (tint > TINT) | (d.min(axis=2) > 30)


def largest_empty(empty: np.ndarray) -> tuple[int, int, int, int]:
    """二值格子里面积最大的全空矩形：返回（列, 行, 宽, 高），单位是格"""
    rows, cols = empty.shape
    heights = np.zeros(cols, dtype=int)
    best = (0, 0, 0, 0)
    for r in range(rows):
        heights = np.where(empty[r], heights + 1, 0)
        stack: list[int] = []
        for c in range(cols + 1):
            h = heights[c] if c < cols else 0
            while stack and heights[stack[-1]] >= h:
                top = stack.pop()
                left = stack[-1] + 1 if stack else 0
                area = heights[top] * (c - left)
                if area > best[2] * best[3]:
                    best = (int(left), int(r - heights[top] + 1), int(c - left), int(heights[top]))
            stack.append(c)
    return best


def measure(rgb: np.ndarray) -> dict:
    x0, x1, y0, y1 = (v // Q for v in BAND)
    ink = ink_mask(rgb[y0:y1, x0:x1])
    k = CELL // Q
    gh, gw = ink.shape[0] // k, ink.shape[1] // k
    cells = ink[:gh * k, :gw * k].reshape(gh, k, gw, k).any(axis=(1, 3))
    c, r, cw, ch = largest_empty(~cells)
    area = cw * ch / (gw * gh)
    return {"share": round(area, 3), "rect": [BAND[0] + c * CELL, BAND[2] + r * CELL, cw * CELL, ch * CELL]}


def still_frames(segs: list[tuple[str, int, int]]) -> list[bool]:
    """样片逐帧镜头是否静止：各段数据按帧号取 checkkit 的 camera_still，首尾相接"""
    sys.path.insert(0, str(CHECKS))
    from checkkit.episode import Episode
    from checkkit.rules import camera_still
    out: list[bool] = []
    for d, f0, f1 in segs:
        st = camera_still(Episode.load((SAMPLE / d).resolve()))
        out += [st[min(i, len(st) - 1)] for i in range(f0, f1 + 1)]
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("film", type=Path)
    ap.add_argument("--head", help="样片前接的开头：数据目录:起帧-止帧（相对样片目录），如 art/b2-open/data:0-206")
    ap.add_argument("--main", default="data:13860-17687", help="主体：数据目录:起帧-止帧（默认样片 data/ 的 231.0–294.8 秒）")
    ap.add_argument("--max", type=float, default=0.40, help="空占比上限（默认 0.40）")
    ap.add_argument("--hold", type=float, default=2.0, help="停住的镜头里空占比超限连着超过多少秒算不合格（默认 2.0）")
    ap.add_argument("--every", type=float, default=0.5)
    ap.add_argument("--report", type=Path, help="逐帧结果写成 JSON")
    a = ap.parse_args()
    segs = []
    if a.head:
        d, fr = a.head.rsplit(":", 1)
        segs.append((d, *(int(v) for v in fr.split("-"))))
    d, fr = a.main.rsplit(":", 1)
    segs.append((d, *(int(v) for v in fr.split("-"))))
    still = still_frames(segs)
    rows = []
    for t, rgb in frames(a.film, a.every):
        i = min(round(t * FPS), len(still) - 1)
        rows.append({"t": t, "still": still[i], **measure(rgb)})
    over = [r for r in rows if r["share"] > a.max]
    # 镜头停住、空占比超限的帧连成段；段长 = 帧数 × 取帧间隔
    runs, cur = [], []
    for r in rows:
        if r["share"] > a.max and r["still"]:
            cur.append(r)
        elif cur:
            runs.append(cur)
            cur = []
    if cur:
        runs.append(cur)
    bad = [run for run in runs if len(run) * a.every > a.hold + 1e-9]
    print(f"留白检查：{a.film.name}，每 {a.every:g} 秒一帧共 {len(rows)} 帧；量中间三分之一 x {BAND[0]}–{BAND[1]}、y {BAND[2]}–{BAND[3]}；"
          f"镜头停住时空占比超过 {a.max:.0%}、连着超过 {a.hold:g} 秒算不合格")
    for r in over:
        x, y, w, h = r["rect"]
        flag = "✗" if any(r in run for run in bad) else "·"
        why = "" if flag == "✗" else ("（镜头在动，不判）" if not r["still"] else "（停住但不到时长，不判）")
        print(f"  {flag} {r['t']:6.2f} 秒  空纸块 {w}×{h}（x {x}、y {y}）占 {r['share']:.0%}{why}")
    held = [r for r in rows if r["still"]]
    worst = max(held or rows, key=lambda r: r["share"])
    x, y, w, h = worst["rect"]
    print(f"镜头停住的帧里最空的：{worst['t']:.2f} 秒，空纸块 {w}×{h}（x {x}、y {y}）占 {worst['share']:.0%}")
    if a.report:
        a.report.parent.mkdir(parents=True, exist_ok=True)
        a.report.write_text(json.dumps({"film": a.film.name, "every": a.every, "band": BAND, "max": a.max, "hold": a.hold, "frames": rows},
                                       ensure_ascii=False, indent=1) + "\n")
    if bad:
        print("不通过：" + "；".join(f"{run[0]['t']:.2f}–{run[-1]['t']:.2f} 秒（{len(run) * a.every:g} 秒）" for run in bad))
    else:
        print("通过")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
