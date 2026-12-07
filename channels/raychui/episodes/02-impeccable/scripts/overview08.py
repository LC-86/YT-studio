"""第 08 步自检：按到站、显现、读图时刻从成片抽帧，排成标了时间的总览页。

    uv run --quiet --with pillow python -I scripts/overview08.py <成片.mp4> <输出目录> [--data data] [--cols 3] [--width 640]

时刻（都取编译后的本期数据）：
  到站：每次停留开始后 0.8 秒（镜头停稳）；
  显现：每个元素出现后 0.6 秒（拍上纸 0.3 秒落定，再留一点）；
  读图：两次显现之间超过 3 秒的，取中点（镜头推近或缓移后停住的样子）。
输出：<输出目录>/frames/*.jpg（每帧 1280 宽）、overview-01.jpg…（每页 cols × 4 张，每张下标 时间 · 类型 · 元素）、times.json。
"""
import argparse, json, subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ap = argparse.ArgumentParser()
ap.add_argument("film"); ap.add_argument("out")
ap.add_argument("--data", default=str(Path(__file__).resolve().parent.parent / "data"))
ap.add_argument("--cols", type=int, default=3); ap.add_argument("--rows", type=int, default=4)
ap.add_argument("--width", type=int, default=640)
args = ap.parse_args()
data = Path(args.data)
lay = json.loads((data / "layout.json").read_text())
route = json.loads((data / "route.json").read_text())
dur = route["duration"]

marks = []
path = route["zig"]["path"]
i = 0
while i < len(path):
    j = i
    while j + 1 < len(path) and (path[j + 1]["x"], path[j + 1]["y"]) == (path[i]["x"], path[i]["y"]):
        j += 1
    if j > i or j == len(path) - 1:
        st = next((s["id"] for s in lay["stations"] if s["region"]["x"] <= path[i]["x"] <= s["region"]["x"] + s["region"]["width"]
                   and s["region"]["y"] <= path[i]["y"] <= s["region"]["y"] + s["region"]["height"]), "?")
        if not marks or marks[-1][2] != f"到站 {st}" or path[i]["t"] - marks[-1][0] > 3:
            marks.append((path[i]["t"] + 0.8, "到站", f"到站 {st}"))
    i = j + 1
reveals = []
for s in lay["stations"]:
    for el in s["elements"]:
        if el.get("show") and el["show"][0].get("from", 0) > 0:
            reveals.append((el["show"][0]["from"], el["id"]))
reveals.sort()
for k, (t, eid) in enumerate(reveals):
    marks.append((t + 0.6, "显现", eid))
    nxt = reveals[k + 1][0] if k + 1 < len(reveals) else min(t + 8, dur)
    if nxt - t > 3:
        marks.append(((t + nxt) / 2, "读图", eid))
marks = sorted({(round(min(t, dur - 0.05), 2), kind, what) for t, kind, what in marks})

out = Path(args.out); fr = out / "frames"; fr.mkdir(parents=True, exist_ok=True)
for t, kind, what in marks:
    f = fr / f"{t:08.2f}.jpg"
    if not f.exists():
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", args.film, "-frames:v", "1", "-vf", "scale=1280:-2", "-q:v", "3", str(f)], check=True)
(out / "times.json").write_text(json.dumps(marks, ensure_ascii=False, indent=0) + "\n")

W = args.width; Hh = W * 9 // 16; LAB = 30
font = None
for cand in ["/System/Library/Fonts/PingFang.ttc", "/System/Library/Fonts/STHeiti Medium.ttc", "/Library/Fonts/Arial Unicode.ttf"]:
    try:
        font = ImageFont.truetype(cand, 20); break
    except OSError:
        pass
font = font or ImageFont.load_default()
per = args.cols * args.rows
for p in range(0, len(marks), per):
    page = Image.new("RGB", (args.cols * W, args.rows * (Hh + LAB)), "white")
    d = ImageDraw.Draw(page)
    for n, (t, kind, what) in enumerate(marks[p:p + per]):
        x, y = (n % args.cols) * W, (n // args.cols) * (Hh + LAB)
        im = Image.open(fr / f"{t:08.2f}.jpg").resize((W, Hh))
        page.paste(im, (x, y))
        m, s = divmod(t, 60)
        d.text((x + 6, y + Hh + 3), f"{int(m):02d}:{s:05.2f}  {kind}  {what}", fill=(20, 20, 20), font=font)
    page.save(out / f"overview-{p // per + 1:02d}.jpg", quality=82)
print(json.dumps(dict(frames=len(marks), pages=(len(marks) + per - 1) // per, out=str(out)), ensure_ascii=False))
