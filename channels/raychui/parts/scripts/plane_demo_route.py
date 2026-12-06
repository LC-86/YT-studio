"""纸飞机演示数据：站进纸飞机 → 起飞 → 沿弧线飞约 7,000 画布像素 → 落在另一行 → 走出来（1920×1080，14 秒）。
写路线时照这里的写法：贝塞尔弧线、smoothstep 取时间、按航线切线取俯仰角、镜头跟随。用法见 ../plane.md。

    python3 plane_demo_route.py <输出目录> [道具目录]   # 写 layout.json、route.json、words.json
    cd channels/raychui/stage && npm run previz -- --data <输出目录> --assets <素材根> --out <演示.mp4>

道具目录是 `parts make plane --out` 出图的目录相对素材根的路径（默认 plane）。素材根要能找到 paper/lab-notes-canvas.png
和道具目录（例如把大文件库 reference/v11/assets 下各项和出图目录链接进一个目录）。
"""
import json, math, os, sys
OUT = sys.argv[1]
PROP = (sys.argv[2] if len(sys.argv) > 2 else "plane").rstrip("/")
os.makedirs(OUT, exist_ok=True)
ITEM = {"anchor": "feet", "dx": -285.13, "dy": -173.0, "width": 538.22, "transformOrigin": "52.976% 83.026%"}
layout = {
  "version": 1,
  "canvas": {"width": 9000, "height": 3600, "color": "paper", "paper": {"src": "paper/lab-notes-canvas.png", "tile": {"width": 3192, "height": 1800}}},
  "stations": [
    {"id": "k", "title": "K 章末", "region": {"x": 300, "y": 2300, "width": 2400, "height": 1100}, "elements": [
      {"type": "placeholder", "label": "K", "note": "last chapter, bottom row", "x": 1200, "y": 120, "width": 900, "height": 420}]},
    {"id": "page3", "title": "第三页", "region": {"x": 6500, "y": 200, "width": 2300, "height": 1300}, "elements": [
      {"type": "placeholder", "label": "PAGE 3", "note": "top row, the third page", "x": 1450, "y": 80, "width": 800, "height": 500, "color": "coral"}]},
  ],
}
# 航线：二次贝塞尔，起飞 3.2 s，落地 9.0 s，时间按缓入缓出
P0, P1, P2 = (1300, 3000), (4300, 300), (7700, 1250)
T0, T1 = 3.2, 9.0
def bez(u):
    return tuple((1 - u) ** 2 * a + 2 * (1 - u) * u * b + u * u * c for a, b, c in zip(P0, P1, P2))
def dbez(u):
    return tuple(2 * (1 - u) * (b - a) + 2 * u * (c - b) for a, b, c in zip(P0, P1, P2))
def ease(x):  # 起落慢、中间快
    return x * x * (3 - 2 * x)
path = [{"t": 0, "x": 700, "y": 3000}, {"t": 0.3, "x": 700, "y": 3000}, {"t": 2.3, "x": 1300, "y": 3000, "ease": "linear"}, {"t": T0, "x": 1300, "y": 3000}]
rot = [{"t": T0, "v": 0}]
cam = [{"t": 0, "x": 1250, "y": 2750, "scale": 0.9}, {"t": T0, "x": 1300, "y": 2760, "scale": 0.95, "ease": "cubic"}]
n = 24
length = 0
prev = P0
for i in range(1, n + 1):
    x = i / n
    t = round(T0 + (T1 - T0) * x, 4)
    u = ease(x)
    px, py = bez(u)
    length += math.hypot(px - prev[0], py - prev[1]); prev = (px, py)
    path.append({"t": t, "x": round(px, 2), "y": round(py, 2), "ease": "linear"})
    dx, dy = dbez(u)
    a = max(-14, min(14, math.degrees(math.atan2(dy, dx)) * 0.35))
    rot.append({"t": t, "v": round(a * (1 if i < n else 0), 2)})
    zoom = 0.95 - 0.5 * math.sin(math.pi * x)
    cam.append({"t": t, "x": round(px + 60, 1), "y": round(py - 250, 1), "scale": round(zoom, 4)})
path += [{"t": 11.0, "x": 7700, "y": 1250}, {"t": 12.6, "x": 8200, "y": 1250, "ease": "linear"}, {"t": 14.0, "x": 8200, "y": 1250}]
cam += [{"t": 10.6, "x": 7760, "y": 1000, "scale": 0.95, "ease": "cubic"}, {"t": 12.8, "x": 8050, "y": 1000, "scale": 0.95, "ease": "cubic"}]
rot.append({"t": 9.2, "v": 0})
route = {
  "version": 1, "duration": 14, "frame": {"width": 1920, "height": 1080},
  "camera": {"keys": cam},
  "zig": {
    "height": 500,
    "path": path,
    "actions": [
      {"action": "idle", "facing": "right", "start": 0, "end": 0.3},
      {"action": "walk", "facing": "right", "start": 0.3, "end": 2.3},
      {"action": "plane_takeoff", "facing": "right", "start": 2.3, "end": 3.5},
      {"action": "plane_fly", "facing": "right", "start": 3.5, "end": 9.0},
      {"action": "plane_land", "facing": "right", "start": 9.0, "end": 10.2},
      {"action": "idle", "facing": "right", "start": 10.2, "end": 11.0},
      {"action": "walk", "facing": "right", "start": 11.0, "end": 12.6},
      {"action": "idle", "facing": "right", "start": 12.6, "end": 14.0},
    ],
    "holds": [
      {"item": "plane-back", "start": 2.3, "end": 10.2, "rotate": {"keys": rot}, "onPage": True},
      {"item": "plane-front", "start": 2.3, "end": 10.2, "rotate": {"keys": rot}, "onPage": True},
    ],
    "source": {"kind": "library", "items": {
      "plane-back": {"src": f"{PROP}/back.png", **ITEM, "behind": True},
      "plane-front": {"src": f"{PROP}/front.png", **ITEM},
    }},
  },
  "audio": [], "sfx": [],
}
json.dump(layout, open(f"{OUT}/layout.json", "w"), indent=1)
json.dump(route, open(f"{OUT}/route.json", "w"), indent=1)
json.dump({"version": 1, "sentences": []}, open(f"{OUT}/words.json", "w"))
print("flight length", round(length))
