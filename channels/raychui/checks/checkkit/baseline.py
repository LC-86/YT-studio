"""频道画面基线。通过 check baseline --help 查看命令。"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

FPS = 60

# ---------- 阈值（来历见《画面底线清单》各条「阈值来历」） ----------
FIRST_FRAME_ITEMS_MAX = 4      # 第 0 帧取景里已经摆着的内容不超过 4 件（最底层元素）
FIRST_FRAME_FOCUS_MIN = 340 / 1920  # 整期开场第 0 帧至少 1 件内容宽 ≥ 画面宽 17.7%（1920 宽画面上 340 px；v11 的网页 450/1280 = 35%，第一期 v8 最大的咖啡渍 237/1920 = 12%）
# V01「有布局结构」（只管整期开场；按第 0 帧画面像素分块，画面统一缩到 1920×1080 再量）
STRUCT_W, STRUCT_H = 1920, 1080
STRUCT_Y1 = 864            # 864 px 以下是字幕带，不算
STRUCT_MERGE = 3           # 同一样东西内部的空隙：3 格（48 px）以内连成一块
STRUCT_BIG = 0.02          # 「大块」：外框面积 ≥ 画面 2%（约 200×200 px）；印章、咖啡渍这类点缀不算
STRUCT_GROUP_GAP = 120     # 两个大块外框相距 ≤ 120 px 算一组
STRUCT_GROUPS_MAX = 2      # 大块（含小炸）最多连成 2 组（例如「标题」一组 +「主图和小炸」一组）
STRUCT_FOCUS_R = 0.5       # 主焦点中心离画面中心 ≤ 0.5（横向按半宽、纵向按半高折算；四个三分点在 0.47）
DRY_WAIT_MAX = 1.5         # 干等最长 1.5 秒
VOID_HOLD = 6.0            # 中间竖着贯穿的大空带连着超过 6 秒判不通过（样片 v5 结尾 10.5 秒；第一期 v8 最长 5 秒）
CUT_JUMP_RATIO = 30.0      # 帧差是前后中位数的 30 倍以上判跳切（样片 v9 一帧出场的纸面最高 12.9 倍；v5 的跳切 122.8 倍）
SILENCE_DB = -45.0         # 低于 -45 dBFS 算没声音（50 毫秒一窗）
SILENCE_MAX = 1.5          # 冷场最长 1.5 秒
TAIL_SKIP = 2.0            # 冷场不查片尾最后 2 秒（结束语说完后的收尾）
PAPER = np.array([248, 245, 234], dtype=np.int16)  # 频道方格纸的纸色（同第二期 check_empty.py）
DARK, TINT, BRIGHT = 36, 34, 30                    # 比纸暗 36、偏色 34、亮 30 以上算「有东西」（同 check_empty.py）
CELL = 16


def fail(msg: str) -> None:
    print(msg, file=sys.stderr)
    sys.exit(2)


def spans(mask: np.ndarray) -> list[tuple[int, int]]:
    m = np.r_[False, mask, False].astype(np.int8)
    d = np.diff(m)
    return list(zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1)))


# ---------- V01 首帧 ----------

def frame0(path: Path) -> np.ndarray:
    if path.suffix.lower() in (".png", ".jpg", ".jpeg"):
        from PIL import Image
        return np.asarray(Image.open(path).convert("RGB"))
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-frames:v", "1", "-vf", "scale=1920:1080",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(1080, 1920, 3)


def occupied_cells(img: np.ndarray, y1: int = 800) -> tuple[float, np.ndarray]:
    a = img[:y1].astype(np.int16)
    dark = (PAPER.mean() - a.mean(axis=2)) > DARK
    bright = (a.mean(axis=2) - PAPER.mean()) > BRIGHT
    tint = np.abs((a - PAPER) - (a - PAPER).mean(axis=2, keepdims=True)).max(axis=2) > TINT
    thing = dark | bright | tint
    h, w = thing.shape
    cells = thing[: h // CELL * CELL, : w // CELL * CELL].reshape(h // CELL, CELL, w // CELL, CELL).any(axis=(1, 3))
    return float(cells.mean()), cells


def _blobs(img: np.ndarray) -> list[tuple[int, int, int, int]]:
    """第 0 帧按像素分块：和纸色不同的地方（深、亮、偏色、白纸片）按 16 px 格子连通，3 格以内的空隙并成一块。返回各块外框。"""
    a = img[:STRUCT_Y1].astype(np.int16)
    dark = (PAPER.mean() - a.mean(axis=2)) > DARK
    bright = (a.mean(axis=2) - PAPER.mean()) > BRIGHT
    tint = np.abs((a - PAPER) - (a - PAPER).mean(axis=2, keepdims=True)).max(axis=2) > TINT
    white = (a.min(axis=2) >= 247) & (a[..., 2] - PAPER[2] >= 12)  # 白底网页、卡片贴在米色纸上，靠这条才连成整块
    m = dark | bright | tint | white
    gh, gw = STRUCT_Y1 // CELL, STRUCT_W // CELL
    g = m[: gh * CELL, : gw * CELL].reshape(gh, CELL, gw, CELL).mean(axis=(1, 3)) > 0.02
    lab = -np.ones(g.shape, int)
    out = []
    for y0 in range(gh):
        for x0 in range(gw):
            if not g[y0, x0] or lab[y0, x0] >= 0:
                continue
            lab[y0, x0] = len(out)
            todo, xs, ys = [(y0, x0)], [], []
            while todo:
                cy, cx = todo.pop()
                ys.append(cy)
                xs.append(cx)
                for yy in range(max(0, cy - STRUCT_MERGE), min(gh, cy + STRUCT_MERGE + 1)):
                    for xx in range(max(0, cx - STRUCT_MERGE), min(gw, cx + STRUCT_MERGE + 1)):
                        if g[yy, xx] and lab[yy, xx] < 0:
                            lab[yy, xx] = len(out)
                            todo.append((yy, xx))
            out.append((min(xs) * CELL, min(ys) * CELL, (max(xs) + 1) * CELL, (max(ys) + 1) * CELL))
    return out


def _gap(a, b) -> float:
    dx = max(0, b[0] - a[2], a[0] - b[2])
    dy = max(0, b[1] - a[3], a[1] - b[3])
    return float(np.hypot(dx, dy))


def _area(r) -> float:
    return float((r[2] - r[0]) * (r[3] - r[1]))


def layout_structure(img: np.ndarray, zig: tuple | None) -> dict:
    """V01「有布局结构」的三项自动判断（画面 1920×1080，zig 是小炸外框在画面上的位置，没有就 None）。

    1. 主焦点在中间一圈：最大的一个内容大块（小炸不算），中心离画面中心 ≤ STRUCT_FOCUS_R。
    2. 成组、不散：大块（含小炸）外框相距 ≤ STRUCT_GROUP_GAP 的连成一组，最多 STRUCT_GROUPS_MAX 组。
    3. 四角没有孤立块：中心落在四角（横、竖都在外侧三分之一）的大块，离最近的别的大块要 ≤ STRUCT_GROUP_GAP。
    「重心」没单独查：散在三个角的画面平均起来也可能居中（v11 第 0 帧大块的面积加权重心离中心只有 0.38），查了也抓不住「散」。
    """
    W, H = STRUCT_W, STRUCT_H
    big = [b for b in _blobs(img) if _area(b) >= STRUCT_BIG * W * H]

    def is_zig(b):
        if zig is None:
            return False
        ox = max(0, min(b[2], zig[2]) - max(b[0], zig[0]))
        oy = max(0, min(b[3], zig[3]) - max(b[1], zig[1]))
        return ox * oy / _area(b) >= 0.7  # 这一块七成以上落在小炸外框里，就是小炸自己

    items = [{"box": [int(v) for v in b], "zig": is_zig(b), "cx": (b[0] + b[2]) / 2, "cy": (b[1] + b[3]) / 2} for b in big]
    content = [i for i in items if not i["zig"]]
    focus = max(content, key=lambda i: _area(i["box"])) if content else None
    focus_r = None if focus is None else focus_radius(focus["cx"], focus["cy"], W, H)
    parent = list(range(len(items)))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            if _gap(items[i]["box"], items[j]["box"]) <= STRUCT_GROUP_GAP:
                parent[root(i)] = root(j)
    groups = len({root(i) for i in range(len(items))})
    isolated = []
    for i, it in enumerate(items):
        corner = (it["cx"] < W / 3 or it["cx"] > 2 * W / 3) and (it["cy"] < H / 3 or it["cy"] > 2 * H / 3)
        near = min((_gap(it["box"], o["box"]) for j, o in enumerate(items) if j != i), default=float("inf"))
        if corner and near > STRUCT_GROUP_GAP:
            isolated.append({"box": it["box"], "zig": it["zig"], "nearest_px": None if near == float("inf") else round(near)})

    def where(box):
        cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
        return ("上" if cy < H / 3 else "下" if cy > 2 * H / 3 else "中") + ("左" if cx < W / 3 else "右" if cx > 2 * W / 3 else "中")

    focus_ok = focus_r is not None and focus_r <= STRUCT_FOCUS_R
    grouped_ok = groups <= STRUCT_GROUPS_MAX
    corner_ok = not isolated
    bits = []
    if focus is None:
        bits.append("没有一个内容大块，找不到主焦点")
    else:
        bits.append(f"主焦点（最大的内容块，在{where(focus['box'])}）中心离画面中心 {focus_r:.2f}（上限 {STRUCT_FOCUS_R}）"
                    + ("" if focus_ok else "，偏到边角"))
    bits.append(f"大块 {len(items)} 个、连成 {groups} 组（上限 {STRUCT_GROUPS_MAX} 组，相距 ≤ {STRUCT_GROUP_GAP} px 算一组）")
    if isolated:
        bits.append("孤立在角落的块 " + "、".join(
            f"{where(x['box'])}{'小炸' if x['zig'] else '一块内容'}（离最近的块 {x['nearest_px'] if x['nearest_px'] is not None else '—'} px）"
            for x in isolated))
    else:
        bits.append("四角没有孤立块")
    return {"passed": focus_ok and grouped_ok and corner_ok, "focus_ok": focus_ok, "grouped_ok": grouped_ok, "corner_ok": corner_ok,
            "focus_r": None if focus_r is None else round(focus_r, 3), "groups": groups, "isolated": isolated,
            "masses": [{"box": i["box"], "zig": i["zig"]} for i in items], "zig_box": None if zig is None else [round(v) for v in zig],
            "detail": "；".join(bits)}


def focus_radius(x, y, width, height):
    return float(np.hypot((x - width / 2) / (width / 2), (y - height / 2) / (height / 2)))


def opening_metrics(ep, t0, *, blocks=None):
    from checkkit.episode import eval_track
    from checkkit.reveals import _own_visible

    cam = ep.camera_at(t0)
    v0 = ep.view_of(*cam)
    zoom = cam[2]

    def num(v, default):
        if isinstance(v, (int, float)):
            return float(v)
        got = eval_track(v, t0) if isinstance(v, dict) else None
        return float(got) if got is not None else default

    def leaves(el) -> int:
        if not _own_visible(el, t0):
            return 0
        kids = el.get("children") or []
        if not kids:
            return 1
        return sum(leaves(k) for k in kids)

    def span(el) -> float:
        """元素在画布上的宽：写了 width 用 width；组按子元素左右两端算；都没有按 200。"""
        w = num(el.get("width"), None)
        if w is None:
            kids = el.get("children") or []
            if kids:
                ends = [(num(k.get("x"), 0.0), num(k.get("x"), 0.0) + span(k)) for k in kids]
                w = max(e for _, e in ends) - min(s for s, _ in ends)
            else:
                w = 200.0
        return w * num(el.get("scale"), 1.0)

    area, radius = 0, None
    count = 0
    names = []
    focus_px, focus_id = 0.0, None
    for st in ep.layout["stations"]:
        rx, ry = st["region"]["x"], st["region"]["y"]
        for el in st["elements"]:
            w = num(el.get("width"), 200.0)
            h = num(el.get("height"), w * 0.75)
            x0, y0 = rx + num(el.get("x"), 0.0), ry + num(el.get("y"), 0.0)
            if x0 > v0[2] or x0 + w < v0[0] or y0 > v0[3] or y0 + h < v0[1]:
                continue
            n = leaves(el)
            if n:
                count += n
                names.append(f"{el.get('id', '?')}×{n}")
                px = span(el) * zoom
                height = h * zoom * num(el.get("scale"), 1.0)
                left, top = (x0 - v0[0]) * zoom, (y0 - v0[1]) * zoom
                center = focus_radius(left + px / 2, top + height / 2, ep.frame_w, ep.frame_h)
                # Intrinsic group height is only known after rendering.
                if el.get("children") and el.get("height") is None:
                    center = None
                if blocks is not None and (el["type"] != "group" or el.get("children") or el.get("background")):
                    x, y = max(0, left), max(0, top)
                    visible_w, visible_h = min(ep.frame_w, left + px) - x, min(ep.frame_h, top + height) - y
                    if min(visible_w, visible_h) > 0:
                        blocks.append((visible_w * visible_h, [x, y, visible_w, visible_h], center, el.get("id", el["type"])))
                if px * height > area:
                    area = px * height
                    radius = center
                if px > focus_px:
                    focus_px, focus_id = px, el.get("id", "?")
    return count, names, focus_px, focus_id, radius, v0, zoom


def opening_hero(ep):
    """RL4：用首帧可见面积排名。叠在同一位置的底衬与内容卡算一块，不把底影当第二主角。"""
    from .episode import rect_overlap

    blocks = []
    opening_metrics(ep, 0, blocks=blocks)
    if not blocks:
        return "RL4_NO_HERO", None, "首帧没有可见内容"
    blocks.sort(key=lambda b: b[0], reverse=True)
    area, box, center, name = blocks[0]
    x, y, w, h = box
    for other, (a, b, width, height), _, second in blocks[1:]:
        if area >= 1.5 * other:
            break
        overlap = rect_overlap((x, y, x + w, y + h), (a, b, a + width, b + height))
        if overlap < .85 * other:
            return "RL4_TWIN_HERO", box, f"{name} / {second} 面积比 {area / other:.3f} < 1.5"
    if w < ep.frame_w * FIRST_FRAME_FOCUS_MIN or (center is not None and center > STRUCT_FOCUS_R):
        return "RL4_NO_HERO", box, f"{name} 宽 {w / ep.frame_w:.1%}，中心距 {center}"
    return None


def cmd_first_frame(a) -> dict:
    """三头都管：第 0 帧不堆（上限）；整期开场也不空（下限），还要有布局结构。

    上限：第 0 帧镜头取景里已经摆着多少件东西（按展开后的最底层元素数：一行字、一根柱、一张图各算 1 件）。
    页边装饰（layout.decor）不算；站点元素只要外框和第 0 帧取景有重叠就算进来，再数它下面第 0 帧看得见的最底层元素。
    超过 FIRST_FRAME_ITEMS_MAX 件就是「一上来堆满」。

    下限：这些看得见的内容里，最大的一件在画面上的宽度（画布宽 × 镜头缩放）要 ≥ 画面宽 × FIRST_FRAME_FOCUS_MIN，
    小炸不算。只有小炸和零星小件（印章、咖啡渍）就是「视觉上空着」。--segment（样片，从片中截一段，第 0 帧不是开场）不查下限。
    布局结构（只管整期开场，要 --video）：按第 0 帧画面像素分块，见 layout_structure()。
    给 --video 时另算像素版（第 0 帧有东西的格子占比）作参考，不判。
    """
    from checkkit.episode import Episode
    from checkkit.stage import validated_layout

    data = Path(a.data)
    ep = Episode.load(data, validated_layout(data))
    t0 = a.t
    count, names, focus_px, focus_id, _, v0, zoom = opening_metrics(ep, t0)
    not_crowded = count <= FIRST_FRAME_ITEMS_MAX
    fw = ep.frame_w
    focus_frac = focus_px / fw
    focus_1920 = focus_frac * 1920  # 折成 1920 宽画面上的像素，不同画面尺寸可比（v11 是 1280×720）
    min_1920 = FIRST_FRAME_FOCUS_MIN * 1920
    not_empty = True if a.segment else focus_frac >= FIRST_FRAME_FOCUS_MIN
    head = f"第 {t0:g} 秒的取景里摆着 {count} 件内容（上限 {FIRST_FRAME_ITEMS_MAX} 件，页边装饰不算）"
    if a.segment:
        tail = "；样片从片中截一段，第 0 帧不是开场，不查下限和布局结构"
    elif count == 0:
        tail = f"；画面上只有底纸、页边装饰和小炸，没有一件内容（下限：至少 1 件宽 ≥ 画面宽 {FIRST_FRAME_FOCUS_MIN:.0%}，1920 宽画面上 {min_1920:.0f} px），视觉上空着"
    else:
        size = f"{focus_px:.0f} px" if fw == 1920 else f"{focus_px:.0f} px（{fw} 宽画面，折成 1920 宽 {focus_1920:.0f} px）"
        tail = (f"；最大的一件 {focus_id} 在画面上宽 {size}（下限：画面宽 {FIRST_FRAME_FOCUS_MIN:.0%}，1920 宽画面上 {min_1920:.0f} px，小炸不算）"
                + ("" if not_empty else "，视觉上空着、没有焦点"))
    structure = None
    if not a.segment:
        if not a.video:
            raise FileNotFoundError("整期开场要给 --video（成片或第 0 帧截图），才能查布局结构")
        from PIL import Image

        img = np.asarray(Image.fromarray(frame0(Path(a.video))).resize((STRUCT_W, STRUCT_H)))
        f = STRUCT_W / fw
        zig = None
        i0 = ep.frame(t0)
        if ep.zig_visible(i0) > 0:
            bx = ep.zig_box(i0)
            zig = ((bx[0] - v0[0]) * zoom * f, (bx[1] - v0[1]) * zoom * f, (bx[2] - v0[0]) * zoom * f, (bx[3] - v0[1]) * zoom * f)
        structure = layout_structure(img, zig)
        tail += "；布局结构" + ("通过" if structure["passed"] else "不通过") + "：" + structure["detail"]
    structured = True if structure is None else structure["passed"]
    ok = not_crowded and not_empty and structured
    r = {"check": "V01 首帧不堆、不空、有结构", "value": count, "unit": "件", "max": FIRST_FRAME_ITEMS_MAX, "passed": ok,
         "focus_px": round(focus_px), "focus_px_1920": round(focus_1920), "focus_id": focus_id,
         "focus_min_frac": round(FIRST_FRAME_FOCUS_MIN, 4), "frame_w": fw,
         "segment": bool(a.segment), "not_crowded": not_crowded, "not_empty": not_empty, "structured": structured,
         "structure": structure, "on_frame0": names[:12],
         "detail": head + tail}
    if a.video:
        px, _ = occupied_cells(frame0(Path(a.video)))
        r["pixel_reference"] = round(px * 100, 1)
    return r


# ---------- V09 干等 ----------

def cmd_dry_wait(a) -> dict:
    from checkkit import criteria as c
    from checkkit.episode import Episode
    from checkkit.pacing import visual_events
    from checkkit.stage import validated_layout

    data = Path(a.data)
    ep = Episode.load(data, validated_layout(data))
    end = ep.front_start or ep.duration
    if a.to is not None:
        end = min(end, a.to)
    start = a.from_ or 0.0
    t = ep.times
    n = len(t)
    window = (t >= start) & (t < end)
    pan, zoom = ep.camera_speed
    still = (np.r_[0, pan[:-1]] < c.STILL_PAN_SPEED * ep.k) & (np.abs(np.r_[0, zoom[:-1]]) < c.STILL_ZOOM_SPEED)
    busy = ~still
    for ev in visual_events(ep.layout):
        f = int(ev.at * FPS)
        busy[f:f + round(c.LOOK_EVENT_BUSY * FPS)] = True
    for act in ep.route["zig"]["actions"]:
        if act["action"] in {"talk", "idle"}:
            continue
        stop = min(act["end"], act["start"] + c.LOOK_ACTION_BUSY)
        busy[int(act["start"] * FPS):int(stop * FPS)] = True
    speaking = np.zeros(n, bool)
    for w in ep.word_list:
        speaking[int(w["start"] * FPS):int(np.ceil(w["end"] * FPS))] = True
    dry = window & ~busy & ~speaking
    runs = sorted(((b - a_) / FPS, a_ / FPS, b / FPS) for a_, b in spans(dry))[::-1]
    longest = runs[0][0] if runs else 0.0
    ok = longest <= DRY_WAIT_MAX
    top = [{"from": round(s, 2), "to": round(e, 2), "seconds": round(d, 2)} for d, s, e in runs[:5]]
    return {"check": "V09 不干等", "value": round(longest, 2), "unit": "秒", "max": DRY_WAIT_MAX, "passed": ok,
            "range": [round(start, 2), round(end, 2)], "top": top,
            "detail": f"{start:.2f}–{end:.2f} 秒内，没口播、镜头不动、没画面事件、小炸没做动作同时成立的最长一段 {longest:.2f} 秒（上限 {DRY_WAIT_MAX} 秒）"}


# ---------- V20 冷场 ----------

def cmd_silence(a) -> dict:
    sr = 48000
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", a.input, "-map", "0:a:0", "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32)
    win = sr // 20  # 50 ms
    m = len(x) // win
    rms = np.sqrt((x[: m * win].reshape(m, win) ** 2).mean(axis=1) + 1e-12)
    db = 20 * np.log10(rms + 1e-12)
    times = np.arange(m) * 0.05
    start = a.from_ or 0.0
    end = a.to if a.to is not None else m * 0.05 - TAIL_SKIP  # 片尾最后 2 秒是收尾，不算
    sil = (db < SILENCE_DB) & (times >= start) & (times < end)
    runs = sorted(((b - a_) * 0.05, a_ * 0.05, b * 0.05) for a_, b in spans(sil))[::-1]
    longest = runs[0][0] if runs else 0.0
    ok = longest <= SILENCE_MAX
    top = [{"from": round(s, 2), "to": round(e, 2), "seconds": round(d, 2)} for d, s, e in runs[:5]]
    return {"check": "V17 不冷场", "value": round(longest, 2), "unit": "秒", "max": SILENCE_MAX, "passed": ok,
            "range": [round(start, 2), round(end, 2)], "top": top,
            "detail": f"{start:.2f}–{end:.2f} 秒内，整条音轨低于 {SILENCE_DB:g} dBFS 的最长一段 {longest:.2f} 秒（上限 {SILENCE_MAX} 秒）"}


# ---------- V11 一镜到底 ----------

def cmd_cuts(a) -> dict:
    from checkkit.video import find_cuts

    cuts = [(t, ratio, diff) for t, ratio, diff in find_cuts(Path(a.input))
            if (a.from_ is None or t >= a.from_) and (a.to is None or t < a.to)]
    items = [{"t": round(t_, 3), "frame": int(round(t_ * FPS)), "ratio": round(r, 1), "diff": round(d, 2),
              "verdict": "跳切" if r >= CUT_JUMP_RATIO else "待人工确认"} for t_, r, d in cuts]
    jumps = [i for i in items if i["verdict"] == "跳切"]
    return {"check": "V11 一镜到底", "value": len(jumps), "unit": "处", "max": 0, "passed": not jumps, "cuts": items,
            "detail": f"判为跳切 {len(jumps)} 处（帧差是前后 10 帧中位数的 {CUT_JUMP_RATIO:g} 倍以上，整帧都变）；"
                      f"另有 {len(items) - len(jumps)} 处突变在 6–{CUT_JUMP_RATIO:g} 倍之间，多是大块纸面一帧出场，看前后两帧确认"}


# ---------- V22 结束语 ----------

def cmd_outro(a) -> dict:
    route = json.loads((Path(a.data) / "route.json").read_text())
    front = route.get("front")
    problems = []
    if not front:
        problems.append("没有前景小炸（route.front）")
    else:
        if not (front.get("backdrop") or {}).get("blur"):
            problems.append("背景没有虚化（front.backdrop.blur）")
        ids = {b.get("id") for b in (front.get("buttons") or {}).get("items", [])}
        miss = [k for k in ("like", "share", "save", "sub") if k not in ids]
        if miss:
            problems.append("缺按钮：" + "、".join(miss))
    return {"check": "V03 片尾结束语用固定资产", "value": len(problems), "unit": "处", "max": 0, "passed": not problems,
            "problems": problems, "detail": "通过" if not problems else "；".join(problems)}


# ---------- V12 中间空带 ----------

def cmd_center_void(a) -> dict:
    """读第二期 check_empty.py 的逐帧结果（--report 写出的 JSON），按《画面底线清单》V12 的口径重判。

    check_empty 的原口径（K6：停住时中间竖条最大空块 > 40%、连着 > 2 秒）在主编通过的第一期 v8 上报 6 段，太严。
    V12：停住、最大空块 > 40%，并且空块竖着贯穿（高 ≥ 640，即字幕带以上的 80%；宽 ≥ 320，即中间竖条的一半），
    连着超过 VOID_HOLD 秒判不通过；2 秒到 VOID_HOLD 秒之间列为「提示」，要人工看那一帧。
    """
    from .empty import measure
    from .episode import Episode
    from .rules import camera_still
    from .video import read_frames

    segments = []
    if a.video:
        if not a.data or a.reports:
            fail("--video 须搭配 --data，或单独提供留白报告")
        ep = Episode.load(Path(a.data))
        still = camera_still(ep)
        every = 0.5
        frames = read_frames(Path(a.video), "fps=2,scale=480:270:flags=area", 480, 270, 3)
        rows = [{"t": i * every, "still": still[min(len(still) - 1, round(i * every * FPS))],
                 **measure(frame)} for i, frame in enumerate(frames)]
        if not rows:
            fail("成片没有可取样的画面")
        segments.append((rows, every))
    else:
        if not a.reports:
            fail("请给留白报告或 --video 和 --data")
        for path in a.reports:
            doc = json.loads(Path(path).read_text())
            segments.append((doc["frames"], doc.get("every", 0.5)) if isinstance(doc, dict) else (doc, 0.5))

    segs = []
    for rows, every in segments:
        mask = [r["still"] and r["share"] > 0.40 and r["rect"][3] >= 640 and r["rect"][2] >= 320 for r in rows]
        for first, stop in spans(np.array(mask, dtype=bool)):
            row = rows[first]
            end = rows[stop - 1]["t"] + every
            segs.append({"from": round(row["t"] + a.offset, 2), "to": round(end + a.offset, 2),
                         "seconds": round(end - row["t"], 2), "rect": row["rect"], "share": round(row["share"] * 100)})
    bad = [g for g in segs if g["seconds"] > VOID_HOLD]
    warn = [g for g in segs if 2.0 < g["seconds"] <= VOID_HOLD]
    return {"check": "V12 中间不留大空", "value": len(bad), "unit": "段", "max": 0, "passed": not bad,
            "top": bad[:5], "problems": [f"提示：{g['from']}–{g['to']} 秒中间竖着空 {g['seconds']} 秒，人工看一眼" for g in warn[:5]],
            "detail": f"停住时中间竖着贯穿的大空带超过 {VOID_HOLD:g} 秒的 {len(bad)} 段；2–{VOID_HOLD:g} 秒的提示 {len(warn)} 段"}


# ---------- V14 深色铺色块 ----------

def cmd_dark_fill(a) -> dict:
    """数据里用 background 铺满的深色块（亮度 < 80、面积 ≥ 2500 画布像素²）。命中时提示复看画面明暗。"""
    found = []
    for d in a.data:
        layout = json.loads((Path(d) / "layout.json").read_text())
        names = {"navy": (31, 42, 68), "black": (0, 0, 0)}

        def rgb(c):
            if not isinstance(c, str):
                return None
            c = c.strip().lower()
            if c in names:
                return names[c]
            if c.startswith("#") and len(c) in (4, 7):
                h = c[1:]
                if len(h) == 3:
                    h = "".join(ch * 2 for ch in h)
                return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
            return None

        def walk(e):
            if isinstance(e, dict):
                col = rgb(e.get("background"))
                w, h = e.get("width"), e.get("height")
                if col and isinstance(w, (int, float)) and isinstance(h, (int, float)) and w * h >= 2500:
                    lum = 0.299 * col[0] + 0.587 * col[1] + 0.114 * col[2]
                    if lum < 80:
                        found.append({"id": e.get("id", "?"), "background": e.get("background"), "size": [w, h]})
                for v in e.values():
                    walk(v)
            elif isinstance(e, list):
                for v in e:
                    walk(v)

        walk(layout)
    return {"check": "V14 深色铺色块", "value": len(found), "unit": "块", "max": 0, "passed": True, "warning": bool(found), "problems": found,
            "detail": f"深色铺色块 {len(found)} 块" + ("" if not found else "：" + "、".join(f"{x['id']}（{x['background']}）" for x in found[:6]))}


def main(argv=None) -> None:
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    from .baseline_cover import check as check_cover
    from .video import VideoError
    for name in ("edges", "tape"):
        s = sub.add_parser(name)
        s.add_argument("--video", required=True, help="与整期数据对齐的成片")
        s.add_argument("--data", required=True)
        s.add_argument("--assets", help="素材根，默认数据目录下的 assets")
        s.add_argument("--json")
    s = sub.add_parser("first-frame")
    s.add_argument("--data", required=True)
    s.add_argument("--t", type=float, default=0.0, help="首帧时刻（样片接在整期中间时写样片起点）")
    s.add_argument("--segment", action="store_true", help="样片（从片中截一段）：第 0 帧不是开场，只查上限，不查下限")
    s.add_argument("--video", help="成片 mp4 或第 0 帧截图；整期开场必给（查布局结构）")
    s.add_argument("--json")
    for name in ("silence", "cuts"):
        s = sub.add_parser(name)
        s.add_argument("input")
        s.add_argument("--from", dest="from_", type=float)
        s.add_argument("--to", type=float)
        s.add_argument("--json")
    s = sub.add_parser("center-void")
    s.add_argument("reports", nargs="*")
    s.add_argument("--video", help="直接取样整期成片，每半秒一帧")
    s.add_argument("--data", help="对应整期的数据目录")
    s.add_argument("--offset", type=float, default=0.0, help="报告里的秒数加多少才是片子时间（分段报告用）")
    s.add_argument("--json")
    s = sub.add_parser("dark-fill")
    s.add_argument("--data", required=True, action="append")
    s.add_argument("--json")
    for name in ("dry-wait", "outro"):
        s = sub.add_parser(name)
        s.add_argument("--data", required=True)
        s.add_argument("--from", dest="from_", type=float)
        s.add_argument("--to", type=float)
        s.add_argument("--json")
    a = p.parse_args(argv)
    fn = {"edges": check_cover, "tape": check_cover, "first-frame": cmd_first_frame, "dry-wait": cmd_dry_wait, "silence": cmd_silence, "cuts": cmd_cuts,
          "outro": cmd_outro, "dark-fill": cmd_dark_fill, "center-void": cmd_center_void}[a.cmd]
    try:
        r = fn(a)
    except (FileNotFoundError, subprocess.CalledProcessError, VideoError) as e:
        fail(f"输入有误：{e}")
    r["passed"] = bool(r["passed"])
    status = "通过" if r["passed"] else "不通过"
    if r.get("warning"):
        status = "提示（warning）"
    print(status + " · " + r["check"] + " · " + r["detail"])
    for k in ("top", "cuts", "problems"):
        for item in r.get(k, [])[:5]:
            print("  -", json.dumps(item, ensure_ascii=False) if not isinstance(item, str) else item)
    if a.json:
        Path(a.json).write_text(json.dumps(r, ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)) + "\n")
    sys.exit(0 if r["passed"] else 1)


if __name__ == "__main__":
    main()
