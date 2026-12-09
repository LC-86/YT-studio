"""深色面积检查（手帐材质规范 T3）：成片每隔几秒取一帧，算灰度 < 70 的像素占整帧的比例，任何一帧超过上限就退出 1。

    uv run --quiet --with pillow --with numpy python -I scripts/check_dark.py <成片.mp4> [--every 2] [--limit 18] [--relax 56.5-67.25:24]

--relax 起-止:上限（样片秒，可写多次）：这一段改用另一个上限。样片 v7 起结尾一镜（整页入画）协调者放宽到 24%，其余仍 18%。

灰度 = 0.299R + 0.587G + 0.114B（PIL 的 L 模式），按整帧算，不裁字幕区。取帧用 ffmpeg 按帧号（每 every×60 帧一张），
临时文件放 RAYCHUI_TMP，跑完删掉。
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument("film")
ap.add_argument("--every", type=float, default=2.0, help="每隔几秒取一帧")
ap.add_argument("--limit", type=float, default=18.0, help="深色占比上限（%%）")
ap.add_argument("--fps", type=int, default=60)
ap.add_argument("--relax", action="append", default=[], help="起-止:上限，这一段（样片秒）改用另一个上限，可写多次")
args = ap.parse_args()
relax = []
for item in args.relax:
    span, cap = item.split(":")
    a, b = span.split("-")
    relax.append((float(a), float(b), float(cap)))


def limit_at(t: float) -> float:
    return next((cap for a, b, cap in relax if a <= t <= b), args.limit)


root = Path(os.environ.get("RAYCHUI_TMP", "/Volumes/MySSD/80-Runtime/tmp"))
if not root.is_dir():
    sys.exit(f"临时目录不存在（盘没挂载？）：{root}")
work = Path(tempfile.mkdtemp(prefix="dark-", dir=root))
step = round(args.every * args.fps)
try:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", args.film, "-vf", f"select='not(mod(n\\,{step}))'", "-fps_mode", "passthrough",
                    "-start_number", "0", str(work / "f%04d.png")], check=True)
    rows = []
    for p in sorted(work.glob("f*.png")):
        k = int(p.stem[1:])
        share = float((np.asarray(Image.open(p).convert("L")) < 70).mean() * 100)
        rows.append((k * step / args.fps, share))
finally:
    shutil.rmtree(work, ignore_errors=True)
over = [(t, s) for t, s in rows if s > limit_at(t)]
for t, s in rows:
    cap = limit_at(t)
    print(f"{t:7.2f} 秒  {s:5.1f}%{f'（上限 {cap:g}%）' if cap != args.limit else ''}{'  超' if s > cap else ''}")
t_max, s_max = max(rows, key=lambda r: r[1])
rest = [r for r in rows if limit_at(r[0]) == args.limit]
note = ""
if relax and rest:
    t_r, s_r = max(rest, key=lambda r: r[1])
    note = f"；放宽段以外最高 {s_r:.1f}%（{t_r:.2f} 秒）"
caps = "".join(f"，{a:g}–{b:g} 秒 {cap:g}%" for a, b, cap in relax)
print(f"共 {len(rows)} 帧，最高 {s_max:.1f}%（{t_max:.2f} 秒）{note}，上限 {args.limit:g}%{caps}：" + ("通过" if not over else f"不通过，{len(over)} 帧超"))
sys.exit(1 if over else 0)
