"""测量单帧中间空纸块，输入为 480×270 的 RGB 数组。"""
import numpy as np

W, H = 1920, 1080
Q = 4                                # 量的时候缩到 1/4
BAND = (640, 1280, 0, 800)           # 中间三分之一：x0, x1, y0, y1（画面像素）
CELL = 16                            # 一格 16×16 画面像素
PAPER = np.array([248, 245, 234], dtype=np.int16)   # 纸色（方格纸空白处，成片里量的）
DARK, TINT = 36, 34                  # 比纸暗多少、偏色多少算「有东西」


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


