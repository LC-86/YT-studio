"""第七期 v4：小炸全程完整入画检查（卡 §14.1）。

用法：uv run --project channels/raychui/checks python channels/raychui/episodes/07-hooks/scripts/check_zig_inframe.py <data 目录> [--until 642.85]
身体框 = 脚底 x±100、y −300…+10；纸飞机段 604.90–609.30 用 x±290、y −320…+40。框必须整个在取景里。
"""
import argparse
import sys
from pathlib import Path

from checkkit.episode import Episode

ap = argparse.ArgumentParser()
ap.add_argument("data")
ap.add_argument("--until", type=float, default=642.85)
a = ap.parse_args()

ep = Episode.load(Path(a.data))
n = int(round(a.until * 60))
bad = []
for i in range(n + 1):
    t = i / 60
    x, y = ep.zig_feet[i]
    if 604.90 <= t <= 609.30:
        box = (x - 290, y - 320, x + 290, y + 40)
    else:
        box = (x - 100, y - 300, x + 100, y + 10)
    v = ep.views[i]
    over = max(v[0] - box[0], v[1] - box[1], box[2] - v[2], box[3] - v[3])
    if over > 0:
        bad.append((i, t, box, v, over))

print(f"查了 {n + 1} 帧（0–{a.until} 秒），出画 {len(bad)} 帧")
runs = []
for i, t, box, v, _ in bad:
    if runs and runs[-1][1] == i - 1:
        runs[-1][1] = i
    else:
        runs.append([i, i])
for r0, r1 in runs[:30]:
    seg = [b for b in bad if r0 <= b[0] <= r1]
    _, t, box, v, _ = seg[0]
    mx = max(b[4] for b in seg)
    print(f"  {r0/60:.2f}–{r1/60:.2f} 秒：最多出画 {mx:.1f}；首帧框 {tuple(round(c) for c in box)} 取景 {tuple(round(c) for c in v)}")
sys.exit(1 if bad else 0)
