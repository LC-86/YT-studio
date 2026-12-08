"""绿幕贴纸抠图：把生图员交回的 #00FF00 底贴纸抠成透明 PNG，并裁到贴纸边界。

用法（仓库根目录）：
  uv run --with pillow --with numpy channels/raychui/shorts-cover/20261207/render/cutout.py <输入.png> <输出.png>
"""
import sys

import numpy as np
from PIL import Image


def cutout(src: str, dst: str) -> None:
    im = np.asarray(Image.open(src).convert("RGB")).astype(np.float32)
    r, g, b = im[..., 0], im[..., 1], im[..., 2]
    green = g - np.maximum(r, b)  # 绿得多明显
    # 绿度 <= 25 全不透明，>= 90 全透明，中间线性过渡，留住白边的抗锯齿
    alpha = np.clip(1.0 - (green - 25.0) / 65.0, 0.0, 1.0)
    # 去绿溢色：绿通道压到不超过红蓝里大的那个
    g2 = np.minimum(g, np.maximum(r, b) + 4)
    out = np.dstack([r, g2, b, alpha * 255.0]).clip(0, 255).astype(np.uint8)
    a = out[..., 3]
    ys, xs = np.where(a > 8)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    Image.fromarray(out[y0:y1, x0:x1], "RGBA").save(dst, optimize=True)
    h, w = im.shape[:2]
    print(f"{dst}: 原图 {w}x{h}，贴纸 {x1 - x0}x{y1 - y0}（x {x0}-{x1}，y {y0}-{y1}），贴底 {'是' if y1 >= h - 1 else '否'}")


if __name__ == "__main__":
    cutout(sys.argv[1], sys.argv[2])
