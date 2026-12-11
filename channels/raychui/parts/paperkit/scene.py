"""生成底座路线和路径数据。矩形均用左、上、右、下坐标。"""
import math
import random


def hand_d(pts, seed=1, amp=1.2, step=24):
    """手画的折线：密一点、带一点抖。"""
    r = random.Random(seed)
    out = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / step))
        for i in range(n):
            t = i / n
            out.append((x0 + (x1 - x0) * t + r.uniform(-amp, amp), y0 + (y1 - y0) * t + r.uniform(-amp, amp)))
    out.append(pts[-1])
    return "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in out)


def arrow_d(x0, y0, x1, y1, head=16, bend=0):
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    nx, ny = -(y1 - y0), x1 - x0
    L = math.hypot(nx, ny) or 1
    cx, cy = mx + nx / L * bend, my + ny / L * bend
    a = math.atan2(y1 - cy, x1 - cx)
    hx1, hy1 = x1 - head * math.cos(a - .45), y1 - head * math.sin(a - .45)
    hx2, hy2 = x1 - head * math.cos(a + .45), y1 - head * math.sin(a + .45)
    return f"M{x0:.1f} {y0:.1f} Q{cx:.1f} {cy:.1f} {x1:.1f} {y1:.1f} M{hx1:.1f} {hy1:.1f} L{x1:.1f} {y1:.1f} L{hx2:.1f} {hy2:.1f}"


def ell(cx, cy, rx, ry, seed=1, a0=-100, a1=275, n=40):
    r = random.Random(seed)
    pts = [(cx + rx * (1 + r.uniform(-.03, .03)) * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
            cy + ry * (1 + r.uniform(-.03, .03)) * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
    return "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts)


def tape(x, y, w=90, rot=-18):
    return {"type": "image", "src": "@paper/tape/cream.png", "x": x, "y": y, "width": w, "rotate": rot, "opacity": 0.92}


def zig(path, actions):
    p = []
    for k in path:
        e = {"t": round(k[0], 3), "x": k[1], "y": k[2]}
        if len(k) > 3:
            e["ease"] = k[3]
        p.append(e)
    return {"height": 500, "path": p,
            "actions": [{"action": a, "facing": f, "start": round(s, 3), "end": round(e, 3)} for s, e, a, f in actions],
            "source": {"kind": "library"}}


def view(f, width=1920, height=1080):
    cx, cy, s = f
    w, h = width / s, height / s
    return (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)


def overflow(box, view):
    """世界坐标下最远越界量，负值的绝对值是距最近画边的余量。"""
    return max(view[0] - box[0], view[1] - box[1], box[2] - view[2], box[3] - view[3])
