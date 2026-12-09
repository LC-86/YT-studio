"""小炸碰边逐帧检查（样片 v8 起每版必跑）：小炸在画里的每一帧，轮廓都不许碰到画面四条边。

    cd channels/raychui/episodes/02-impeccable/sample-p18-p22
    RAYCHUI_MEDIA_ROOT=… uv run --quiet --project ../../../checks python -I scripts/check_edges.py <样片.mp4> --head art/b2-open/data:0-206

为什么要它：v7 功能区跟拍时右边框裁掉小炸 65 帧（38.93–40.02 秒），制作时只按几个时刻模拟了构图，没逐帧看，漏了。

- 看什么：按数据渲一份去掉站点内容和字幕的「纯人物片」（检查工具 caption_free_variants 的 bare，与 check_tape 同一做法），
  开头和主体按样片同样的帧段渲、首尾相接，先核对帧数与样片相同（帧号一一对应），再按原尺寸 1920×1080 逐帧读全，不抽样。
  每帧取灰度 <95 的像素当小炸轮廓（与独立检查同口径），看最左列、最右列、第一行、最后一行有没有轮廓像素。
- 唯一放行：出入画。从一侧走进来、或被纸面带出画时必然碰边。碰边的一段连续帧如果紧挨着「画里一个轮廓像素都没有」的帧，
  并且不超过 0.75 秒（45 帧），算出入画，放行并逐段列出。站着讲、走着、跟拍中碰边，一律不通过，退出 1。
  放行段超过 0.75 秒也不通过：那是半个人停在框边给人看，不是出入画。
- 还报：开头、主体各自每条边的最小余量和出现在第几帧（只算不在放行段里的帧）、画里没人的帧段，方便对照出入画顺序。

只读成片和数据，不改任何文件；临时渲染放 RAYCHUI_TMP，跑完删掉。需要系统 ffmpeg 和画布底座的 npm 依赖。
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SAMPLE = HERE.parent
CHECKS = SAMPLE.parent.parent.parent / "checks"
sys.path.insert(0, str(CHECKS))
sys.path.insert(0, str(HERE))

from checkkit import video as V  # noqa: E402
from check_tape import MAIN, join, render  # noqa: E402

W, H, FPS = 1920, 1080, 60
INK = 95            # 灰度低于它算小炸轮廓（独立检查同口径）
MAX_CROSS = 45      # 出入画碰边最多放行 45 帧（0.75 秒）


def runs(frames: list[int]) -> list[list[int]]:
    out: list[list[int]] = []
    for f in frames:
        if out and f == out[-1][-1] + 1:
            out[-1].append(f)
        else:
            out.append([f])
    return out


def span(r: list[int]) -> str:
    return f"第 {r[0]}–{r[-1]} 帧（{r[0] / FPS:.3f}–{r[-1] / FPS:.3f} 秒，{len(r)} 帧）"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("film", type=Path, help="样片 mp4（只用来核对帧数，轮廓从按数据渲的纯人物片里取）")
    ap.add_argument("--head", help="开头那份数据和帧段，如 art/b2-open/data:0-206")
    ap.add_argument("--main", help="主体那份数据和帧段，默认样片 data/ 的 13860-17687（231.0–294.8 秒）")
    a = ap.parse_args()

    def seg(spec: str) -> tuple[Path, int, int]:
        d, fr = spec.rsplit(":", 1)
        f0, f1 = (int(v) for v in fr.split("-"))
        return (SAMPLE / d).resolve(), f0, f1

    segs = ([seg(a.head)] if a.head else []) + [seg(a.main) if a.main else MAIN]
    assets = Path(os.environ["RAYCHUI_MEDIA_ROOT"])
    tmp_root = Path(os.environ.get("RAYCHUI_TMP", "/Volumes/MySSD/80-Runtime/tmp"))
    if not tmp_root.is_dir():
        sys.exit(f"临时目录不存在（盘没挂载？）：{tmp_root}")

    film_frames = V.probe(a.film.resolve()).frames
    work = Path(tempfile.mkdtemp(prefix="ep02-edges-", dir=tmp_root))
    touch: dict[int, str] = {}       # 帧号 -> 碰了哪几条边
    empty: list[int] = []
    margins: dict[int, tuple[int, int, int, int]] = {}
    n = 0
    try:
        bares = []
        for k, (data_dir, f0, f1) in enumerate(segs):
            _, bare_docs = V.caption_free_variants(data_dir)
            bares.append(render(bare_docs, work, f"bare{k}", assets, (f0, f1)))
        bare = join(bares, work / "bare.mp4")
        for n, g in enumerate(V.read_frames(bare, f"scale={W}:{H}", W, H, 1)):
            ink = g < INK
            cols, rows = ink.any(axis=0), ink.any(axis=1)
            if not cols.any():
                empty.append(n)
                continue
            xs, ys = np.flatnonzero(cols), np.flatnonzero(rows)
            m = (int(xs[0]), int(W - 1 - xs[-1]), int(ys[0]), int(H - 1 - ys[-1]))   # 左、右、上、下余量
            margins[n] = m
            sides = "".join(s for s, v in zip("左右上下", m) if v == 0)
            if sides:
                touch[n] = sides
        n += 1
    finally:
        shutil.rmtree(work, ignore_errors=True)

    if n != film_frames:
        print(f"不通过：纯人物片 {n} 帧，样片 {film_frames} 帧，帧号对不上（--head / --main 的帧段和样片不一致？）")
        return 1

    empty_set = set(empty)
    allowed, bad = [], []
    for r in runs(sorted(touch)):
        cross = (r[0] - 1 in empty_set or r[-1] + 1 in empty_set) and len(r) <= MAX_CROSS
        (allowed if cross else bad).append(r)
    allowed_set = {f for r in allowed for f in r}

    print(f"逐帧检查 {n} 帧（与样片帧数相同），有小炸轮廓 {len(margins)} 帧，画里没人 {len(empty)} 帧")
    for r in runs(empty):
        print(f"  画里没人：{span(r)}")
    for r in allowed:
        sides = "".join(sorted({s for f in r for s in touch[f]}, key="左右上下".index))
        print(f"  放行（出入画）：{span(r)}，碰{sides}边")
    rest = {f: m for f, m in margins.items() if f not in allowed_set}
    start = 0
    for (data_dir, f0, f1), name in zip(segs, (["开头", "主体"] if len(segs) == 2 else ["主体"])):
        part = {f: m for f, m in rest.items() if start <= f <= start + f1 - f0}
        if part:
            worst = [min(part, key=lambda f: part[f][i]) for i in range(4)]
            print(f"  {name}（第 {start}–{start + f1 - f0} 帧）放行段以外的最小余量（画面像素）："
                  + " / ".join(f"{s} {part[f][i]}（第 {f} 帧）" for i, (s, f) in enumerate(zip("左右上下", worst))))
        start += f1 - f0 + 1
    for r in bad:
        sides = "".join(sorted({s for f in r for s in touch[f]}, key="左右上下".index))
        why = "超过 0.75 秒" if (r[0] - 1 in empty_set or r[-1] + 1 in empty_set) else "不是出入画"
        print(f"碰边：{span(r)}，碰{sides}边（{why}）")
    print("通过：小炸在画里时没有碰边" if not bad else f"不通过：{sum(len(r) for r in bad)} 帧碰边")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
