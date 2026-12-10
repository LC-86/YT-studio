"""第 08 期片尾（结构 7、镜头 8）：快轨生成器不排片尾，这里在它的数据上补一段。

    python3 -I post_route.py            # data/ → data-pre/（再用 npm run outro 接结束语 → data-final/）

最后一个词说完 0.3 秒小炸 wave，0.5 秒起镜头 2.4 秒拉到整张画布全景（smoothstep，缩放按对数插值，以小炸为锚：小炸在屏上的位置直线挪动），
全景成形后 0.4 秒就是结束语开始（小炸起跳）。拉远段配 made/zoom-air，拉远中段（起点后 1.2 秒）加一层轻掠纸声（T6 写死的做法；两者隔开 ≥1 秒，过 check look 的音效最短间隔）。
打印结束语的 at，交给 npm run outro。
"""
from __future__ import annotations

import json
import math
import shutil
from pathlib import Path

EP = Path(__file__).resolve().parent.parent
SRC, OUT = EP / "data", EP / "data-pre"
WAVE_AFTER, PULL_AFTER, PULL, HOLD, FPS = 0.3, 0.5, 2.4, 0.4, 60


def main() -> None:
    route = json.loads((SRC / "route.json").read_text())
    layout = json.loads((SRC / "layout.json").read_text())
    words = json.loads((SRC / "words.json").read_text())
    end = max(w["end"] for s in words["sentences"] for l in s["lines"] for w in l)
    W, H = layout["canvas"]["width"], layout["canvas"]["height"]
    pano = {"x": W / 2, "y": H / 2, "scale": min(1920 / W, 1080 / H)}
    t_wave, t0 = round(end + WAVE_AFTER, 3), round(end + PULL_AFTER, 3)
    t1 = round(t0 + PULL, 3)
    at = round(t1 + HOLD, 3)

    keys = [k for k in route["camera"]["keys"] if k["t"] < t0]
    last = dict(keys[-1])
    if last["t"] < t0:
        keys.append({"t": t0, "x": last["x"], "y": last["y"], "scale": last["scale"], "ease": "linear"})
    a = keys[-1]
    # 以小炸为锚拉远：小炸在屏上的位置从起点直线挪到全景里的位置，镜头中心由此反推。
    # 直接插值镜头中心时，缩放还没跟上、中心已经上移，小炸会被挤出下边（v1 649.5–650.6 秒碰边）。
    zk = [k for k in route["zig"]["path"] if k["t"] <= t0][-1]
    zx, zy = zk["x"], zk["y"]
    scr = lambda cx, cy, sc: ((zx - cx) * sc + 960, (zy - cy) * sc + 540)
    s0, s1 = scr(a["x"], a["y"], a["scale"]), scr(pano["x"], pano["y"], pano["scale"])
    n = round(PULL * FPS)
    for f in range(1, n + 1):
        p = f / n
        p = p * p * (3 - 2 * p)
        sc = math.exp(math.log(a["scale"]) + (math.log(pano["scale"]) - math.log(a["scale"])) * p)
        sx, sy = s0[0] + (s1[0] - s0[0]) * p, s0[1] + (s1[1] - s0[1]) * p
        keys.append({"t": round(t0 + f / FPS, 4), "x": round(zx - (sx - 960) / sc, 2), "y": round(zy - (sy - 540) / sc, 2),
                     "scale": round(sc, 5), "ease": "linear"})
    route["camera"]["keys"] = keys

    acts = [x for x in route["zig"]["actions"] if x["start"] < t_wave]
    acts[-1]["end"] = t_wave
    facing = acts[-1]["facing"]
    acts.append({"action": "wave", "facing": facing, "start": t_wave, "end": at})
    route["zig"]["actions"] = acts
    route["zig"]["path"] = [k for k in route["zig"]["path"] if k["t"] <= t0] or route["zig"]["path"][:1]

    route["sfx"] = [s for s in route["sfx"] if s["at"] < t0] + [
        {"src": "sfx/made/zoom-air.wav", "at": t0, "volume": round(10 ** (-26.2 / 20), 4)},
        # 轻掠纸声放到拉远中段：和 zoom-air 隔 1.2 秒，满足 check look 音效最短间隔 ≥ 1 秒
        {"src": "sfx/kenney/card-shove-1.wav", "at": round(t0 + 1.2, 3), "volume": round(10 ** (-17.7 / 20), 4)},
    ]
    route["duration"] = at
    for seg in route.get("audio", []):
        if seg.get("end", 0) > at:
            seg["end"] = at
    OUT.mkdir(exist_ok=True)
    for name in ("layout.json", "words.json"):
        shutil.copy(SRC / name, OUT / name)
    (OUT / "route.json").write_text(json.dumps(route, ensure_ascii=False, indent=1) + "\n")
    print(json.dumps({"lastWordEnd": end, "wave": t_wave, "pull": [t0, t1], "panoramaScale": round(pano["scale"], 5), "outroAt": at}))


if __name__ == "__main__":
    main()
