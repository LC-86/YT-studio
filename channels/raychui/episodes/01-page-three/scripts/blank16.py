"""空白等待自查（#13 v6 起）：主编的定义——同一时段既无口播、又无画面动作、又无镜头变化。逐帧（60 fps）判三样：
- 口播：本期和结束语的字幕句（words.json 的 sentences，句内短停顿算在说）；
- 画面动作：画布上的小炸在做 idle 以外的动作，或前景小炸（结束语）在场，或纸面元素有动画在变（关键帧之间值在变、spring 开始后 0.6 秒内、wipe/draw 在走）；
- 镜头变化：checkkit 的“镜头不静止”（rules.camera_still，同规则 2 的口径）。
三样都没有、连续 ≥ 最短秒数的段列出来。

    cd channels/raychui
    PYTHONPATH=checks uv run --project checks --locked --quiet python -B episodes/01-page-three/scripts/blank16.py <数据目录> [t0] [t1] [最短秒数]

只读数据。这条还不是频道规则（《规则修改建议》第 1 条），口径待主编定；画面动作只看小炸和纸面元素的动画，不看成片帧差。
"""
import json, sys
from pathlib import Path
from checkkit.episode import FPS, Episode
from checkkit.rules import camera_still

data = Path(sys.argv[1])
ep = Episode.load(data)
t0 = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0
t1 = float(sys.argv[3]) if len(sys.argv) > 3 else ep.duration
mins = float(sys.argv[4]) if len(sys.argv) > 4 else 0.3
n = ep.n_frames
speech = [False] * n
for s in ep.words["sentences"]:
    for i in range(max(0, int(s["start"] * FPS)), min(n, int(s["end"] * FPS) + 1)):
        speech[i] = True
act = [False] * n
for a in ep.route["zig"]["actions"]:
    if a["action"] != "idle":
        for i in range(max(0, int(a["start"] * FPS)), min(n, int(a["end"] * FPS) + 1)):
            act[i] = True
front = ep.route.get("front")
if front:
    for i in range(int(front["actions"][0]["start"] * FPS), n):
        act[i] = True
spans = []
def track_spans(tr):
    if isinstance(tr, dict) and "keys" in tr:
        ks = tr["keys"]
        for a, b in zip(ks, ks[1:]):
            if a["v"] != b["v"]:
                spans.append((a["t"], b["t"]))
    elif isinstance(tr, dict) and "spring" in tr:
        spans.append((tr["spring"]["start"], tr["spring"]["start"] + 0.6))
def walk(els):
    for e in els:
        for k in ("opacity", "scale", "translateX", "translateY", "rotate", "wipe"):
            track_spans(e.get(k))
        for p in e.get("paths", []) or []:
            track_spans(p.get("draw"))
        walk(e.get("children", []) or [])
        walk(e.get("elements", []) or [])
        if isinstance(e.get("params"), dict):
            walk(e["params"].get("children", []) or [])
for s in ep.layout["stations"]:
    walk(s["elements"])
for d in ep.layout["decor"]:
    walk(d["elements"])
for a, b in spans:
    for i in range(max(0, int(a * FPS)), min(n, int(b * FPS) + 1)):
        act[i] = True
still = camera_still(ep) + [True]
blank = [not speech[i] and not act[i] and still[i] for i in range(n)]
out, i = [], max(0, int(t0 * FPS))
end = min(n, int(t1 * FPS))
while i < end:
    if blank[i]:
        j = i
        while j < end and blank[j]:
            j += 1
        if (j - i) / FPS >= mins:
            out.append((i / FPS, j / FPS))
        i = j
    else:
        i += 1
print(f"空白等待（≥ {mins:g} 秒）{t0:g}–{t1:g} 秒：{len(out)} 段")
for a, b in out:
    print(f"  {a:.2f}–{b:.2f}（{b - a:.2f} 秒）")
