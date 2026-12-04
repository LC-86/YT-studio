"""第 08 步（#13，全片）：在开头第 3 版（已验收）的数据上做完 P06–P42，写期目录的 layout.json、route.json。

    python3 scripts/build13_full.py            # 写 layout.json、route.json，打印自查
    python3 scripts/build13_full.py --check    # 只自查，不写文件

输入是 #12 交付并验收的数据（Git 提交 da421aa，开头 0–71.95 秒），开头部分用 build12_opening.py 原样重算
（重算结果与 da421aa 逐项相同，脚本里核对），只改 #13 C 项允许的三处：
- C①：开头的定格改成缓推/缓移（镜头表里停住的段都给一个 5–15 画面像素/秒的微动终点）；
- C②：63.3–67.5 小炸走到右沿、镜头再追 941 像素：ALERT 落下后停一拍（微动），64.2 起镜头跟着他走，把追的距离分掉；
- C③：停步后往回收半步，在动作库里修（见 zig/），数据不用改。
71.95 秒以后（P06–P42）全部重排，见各章的函数（b13_*.py）。

画布像素；家路（首页一排）地面 y=2050，上排（C、D）地面 y=YU，下排（I、J、K）地面 y=YL。
"""

import json
import math
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import build12_opening as b  # noqa: E402

EP = HERE.parent
EP_REL = b.EP_REL
BASE_REV = "da421aa"  # #12 第 3 版，主编验收的开头
OUT_T = b.OUT_T


def base(name):
    out = subprocess.check_output(["git", "show", f"{BASE_REV}:{EP_REL}/{name}"], cwd=EP)
    return json.loads(out)


# ======================================================================
# 开头：C①、C② 只改镜头表
# ======================================================================
P3_WRITE, P3_END, F_ASK4, F_INVITE, F_CARDS, F_WRITE = b.P3_WRITE, b.P3_END, b.F_ASK4, b.F_INVITE, b.F_CARDS, b.F_WRITE
F_DOOR, F_ASK5, F_FLAG, F_CAL, C15_FRAME, END_FRAME = b.F_DOOR, b.F_ASK5, b.F_FLAG, b.F_CAL, b.C15_FRAME, b.END_FRAME
drift = b.drift

# 第 3 版镜头表里停住的段：首尾取景相同（定格）的都加微动终点，速度 5–15 画面像素/秒（= 位移 × 缩放 ÷ 时长）。
# 第 3 版已有微动的段（38.5、41.6、51.2、56.5）不动。
SHOTS13 = [
    (28.6, 28.6, b.P3_RECORDS),
    (29.7, 33.85, P3_WRITE, drift(P3_WRITE, 30)),  # C①：4.15 秒，30 × 0.97 ÷ 4.15 ≈ 7 像素/秒，往小炸那边移
    (35.0, 36.6, P3_END, drift(P3_END, 12)),  # 1.6 秒，≈ 5.6 像素/秒
    (38.5, 40.1, F_ASK4, drift(F_ASK4, 28)),
    (41.6, 44.6, F_INVITE, drift(F_INVITE, 60)),
    (46.8, 47.5, F_CARDS, drift(F_CARDS, 8)),  # 0.7 秒，≈ 10 像素/秒
    (48.2, 49.9, F_WRITE, drift(F_WRITE, 15)),  # 1.7 秒，≈ 8.6 像素/秒
    (51.2, 52.8, F_DOOR, drift(F_DOOR, 28)),
    (54.25, 55.1, F_ASK5, drift(F_ASK5, 8)),  # 0.85 秒，≈ 8.5 像素/秒
    (56.5, 58.3, F_FLAG, drift(F_FLAG, 32)),
    # C①+C②：日历一段 59.85–64.2 一直缓移（4.35 秒 60 像素，≈ 12 像素/秒），ALERT（63.22）落下后再停一拍；
    # 64.2 起镜头跟着往回测卡走的小炸，不再等他走到右沿才一口气追
    (59.85, 64.2, F_CAL, drift(F_CAL, 60)),
    (67.6, 70.2, C15_FRAME, drift(C15_FRAME, 30)),  # C①：2.6 秒，≈ 9 像素/秒
    (OUT_T, OUT_T, END_FRAME),
]


def opening():
    """开头 0–71.95：小炸、道具、音效与第 3 版相同，镜头换成 SHOTS13。"""
    op0 = b.opening_route()  # 第 3 版原样
    saved = b.SHOTS
    b.SHOTS = SHOTS13
    try:
        op = b.opening_route()
    finally:
        b.SHOTS = saved
    assert op.path == op0.path and op.acts == op0.acts and op.holds == op0.holds and op.sfx == op0.sfx
    return op0, op


def check_base_opening(route, op0):
    """核对：用 build12_opening 重算的开头与 da421aa 的数据逐项相同（说明只改了镜头表）。"""
    t = OUT_T + 1e-9
    same = ([k for k in route["camera"]["keys"] if k["t"] <= t] == op0.cam
            and [k for k in route["zig"]["path"] if k["t"] <= t] == op0.path
            and [a for a in route["zig"]["actions"] if a["end"] <= t] == op0.acts
            and [h for h in route["zig"]["holds"] if h["end"] <= t] == op0.holds)
    if not same:
        raise SystemExit("build12_opening 重算的开头与 da421aa 不同，先查清再改")


# ======================================================================
# 运动统计：完全静止、近乎静止、明显运动（同《成片检查记录》的口径）
# ======================================================================
def motion_stats(keys, t0, t1, fps=60):
    still, near, fast, n = 0, 0, 0, 0
    runs_still, runs_near = [], []
    cur_s = cur_n = None
    peak = 0.0
    prev = b.sample_cam(keys, t0)
    t = t0 + 1 / fps
    while t <= t1 + 1e-9:
        c = b.sample_cam(keys, t)
        v = math.hypot(c[0] - prev[0], c[1] - prev[1]) * (c[2] + prev[2]) / 2 * fps
        z = abs(math.log(c[2] / prev[2])) * fps
        peak = max(peak, v)
        n += 1
        is_still = v < 2 and z < 0.002
        is_near = v < 20 and z < 0.02
        still += is_still
        near += is_near
        fast += v > 150
        if is_still:
            cur_s = cur_s if cur_s is not None else t - 1 / fps
        elif cur_s is not None:
            runs_still.append((cur_s, t - 1 / fps))
            cur_s = None
        if is_near:
            cur_n = cur_n if cur_n is not None else t - 1 / fps
        elif cur_n is not None:
            runs_near.append((cur_n, t - 1 / fps))
            cur_n = None
        prev = c
        t += 1 / fps
    if cur_s is not None:
        runs_still.append((cur_s, t1))
    if cur_n is not None:
        runs_near.append((cur_n, t1))
    longest = lambda rs: max(rs, key=lambda r: r[1] - r[0]) if rs else (0, 0)  # noqa: E731
    return {"still": still / n, "near": near / n, "fast": fast / n, "peak": peak,
            "longest_still": longest(runs_still), "longest_near": longest(runs_near), "runs_still": runs_still}


def fmt_motion(name, m):
    ls, ln = m["longest_still"], m["longest_near"]
    return (f"{name}: <20 {m['near']:.0%}  >150 {m['fast']:.0%}  峰值 {m['peak']:.0f}  完全静止 {m['still']:.1%}"
            f"（最长 {ls[1] - ls[0]:.2f} 秒 @{ls[0]:.1f}）  近乎静止最长 {ln[1] - ln[0]:.2f} 秒 @{ln[0]:.1f}")


# ======================================================================
# 章节：按顺序搭上去
# ======================================================================
import b13_lib as L  # noqa: E402
import b13_c  # noqa: E402
import b13_d  # noqa: E402
import b13_e  # noqa: E402
import b13_f  # noqa: E402
import b13_g  # noqa: E402
import b13_h  # noqa: E402
import b13_i  # noqa: E402
import b13_j  # noqa: E402
import b13_k  # noqa: E402
import b13_l  # noqa: E402

CHAPTERS = [("C", b13_c, 151.308), ("D", b13_d, 203.605), ("E", b13_e, 267.0), ("F", b13_f, 326.9), ("G", b13_g, 370.75), ("H", b13_h, 436.4), ("I", b13_i, 496.6), ("J", b13_j, 550.9), ("K", b13_k, 587.5), ("L", b13_l, 623.3)]
CANVAS_W = 24500  # #13：上排 C、D 往右排，首页一带在家路右段
DURATION = 623.3                # v2：最后一个词 620.23 结束，片尾卡独留 5 秒后收（v1 630.0，9.7 秒静音）


def fill_talk(route, t0, t1):
    """动作排序、查重叠，空档补 talk（朝向跟上一个动作）。"""
    acts = sorted(route.acts, key=lambda a: (a["start"], a["end"]))
    out = []
    for a in acts:
        if out and a["start"] < out[-1]["end"] - 1e-6:
            raise SystemExit(f"动作重叠：{out[-1]} 与 {a}")
        if out and a["start"] > out[-1]["end"] + 1e-6 and a["start"] > t0 - 1e-6:
            out.append({"action": "talk", "facing": out[-1]["facing"], "start": out[-1]["end"], "end": a["start"]})
        out.append(a)
    route.acts = out


def build_route_layout(layout, route, op, upto=None):
    """开头（镜头换成 SHOTS13）+ 已做的章节。upto：只搭到第几章（含），其后小炸站着、镜头停住到片尾。"""
    R = L.Route(0)
    R.path = [p for p in route["zig"]["path"] if p["t"] <= OUT_T + 1e-9]
    R.acts = [a for a in route["zig"]["actions"] if a["end"] <= OUT_T + 1e-9]
    R.holds = [h for h in route["zig"]["holds"] if h["end"] <= OUT_T + 1e-9]
    R.sfx = [x for x in route["sfx"] if x["at"] <= OUT_T + 1e-9]
    cam = L.Camera(R, op.cam)
    stations = {
        "c": L.Station("c", 12250, 335, 6500, 845),
        "d": L.Station("d", 18750, 335, 4700, 845),
        "home": L.Station("home", 20250, 1250, 1950, 810),
        "ef": L.Station("ef", 21990, 1250, 2460, 810),
        "h": L.Station("h", 17500, 1250, 3000, 810),   # v2：往左放宽（H 章沿墙走，卡不再叠）
        "i": L.Station("i", 17500, 2150, 4900, 760),
        "j": L.Station("j", 12900, 2150, 4400, 760),   # v2：往右放宽到 17300（I→J 路上的 Berkeley · 1939 小签）
        "k": L.Station("k", 8550, 2080, 2350, 830),
        "l": L.Station("l", 5500, 1350, 4100, 700),
    }
    cx = L.Ctx(R, cam, stations)
    t_last = OUT_T
    for name, mod, t_end in CHAPTERS[: (upto or len(CHAPTERS))]:
        mod.build(cx, t_end)
        t_last = t_end
    fill_talk(R, OUT_T, t_last)
    if t_last < DURATION:
        last = R.acts[-1]
        if last["end"] < DURATION:
            R.act("idle", last["facing"], last["end"], DURATION)
        R.stay(DURATION)
    keys = cam.build(DURATION)
    route = dict(route)
    route["duration"] = DURATION
    route["camera"] = {**route["camera"], "keys": keys}
    route["zig"] = {**route["zig"], "path": R.path, "actions": R.acts, "holds": R.holds}
    # v3：P29 手里拿着季报卡走回首页（卡的正面朝外，握在上沿左角）
    items = dict(route["zig"]["source"]["items"])
    items["qr-card"] = {"src": L.FULL + "ghj/qr-front.png", "dx": -46, "dy": -34, "width": 200, "rotate": -6}
    items["notebook"] = {"src": L.FULL + "ghj/notebook.png", "dx": -90, "dy": -80, "width": 300, "rotate": -8}   # v3：P35 交卷
    items["notebook-written"] = {**items["notebook"], "src": L.FULL + "ghj/notebook-written.png"}   # 同尺寸叠图：手里的本子也有抄的题
    route["zig"]["source"] = {**route["zig"]["source"], "items": items}
    route["sfx"] = sorted(R.sfx, key=lambda x: x["at"])
    # 布局：第三页去掉 #11 的 P10、P30、P40–P42 占位（P10、P30 改到别处讲，P40–P42 由 L 章 l 站接手），#11 的其余站点换成本期站点
    layout = dict(layout)
    layout["canvas"] = {**layout["canvas"], "width": CANVAS_W}
    page3 = dict(layout["stations"][0])
    page3["elements"] = [e for e in page3["elements"] if not e.get("id", "").startswith(("P10-", "P30-", "P40-", "P41-", "P42-"))]
    layout["stations"] = [page3] + [s.out() for s in stations.values()]
    return layout, route, t_last


MARGIN_KINDS = [("props/sticker-dot-coral.png", 24, 0), ("props/tab-yellow.png", 38, 0), ("props/sticker-star-navy.png", 38, 0),
                ("paper/tape-cream.png", 130, 0.9), ("props/sticker-dot-navy.png", 22, 0), ("props/tab-coral.png", 34, 0),
                ("props/sticker-star-yellow.png", 40, 0), ("paper/tape-sage-flat.png", 140, 0.9), ("props/coffee-ring.png", 140, 0.4),
                ("props/paperclip.png", 30, 0), ("props/sticker-dot-yellow.png", 24, 0), ("props/sticker-star-coral.png", 36, 0),
                ("props/tab-navy.png", 36, 0)]


def margins13(route, x0=7400, x1=18100, step=330):
    """下排（地面 y 2900）几段长走路经过的空纸：照开头 margin_bits 补素面页边小件（都没有字）。
    避开登记过的内容块（四周留 60 像素），也避开开头 0–72 秒任何一帧看得到的地方（开头画面不变）。"""
    ys = [2430, 2610, 2500, 2700, 2560]
    rots = [-8, 10, -14, 6, 12, -4]
    keys = [k for k in route["camera"]["keys"] if k["t"] < OUT_T]
    out, i, x = [], 0, x0
    while x <= x1:
        src, w, op = MARGIN_KINDS[i % len(MARGIN_KINDS)]
        y = ys[i % len(ys)]
        bx = (x - 60, y - 60, x + w + 60, y + w + 60)
        hit = any(q["box"][0] < bx[2] and q["box"][2] > bx[0] and q["box"][1] < bx[3] and q["box"][3] > bx[1] for q in L.BLOCKS.items)
        seen = any((x + w - k["x"]) * k["scale"] + 640 > 0 and (x - k["x"]) * k["scale"] + 640 < 1280
                   and (y + w - k["y"]) * k["scale"] + 360 > 0 and (y - k["y"]) * k["scale"] + 360 < 720 for k in keys)
        if not hit and not seen:
            e = b.image(f"m13-{len(out) + 1}", b.V + src, x, y, w, rotate=rots[i % len(rots)])
            if op:
                e["opacity"] = op
            out.append(e)
        i += 1
        x += step + (i * 37) % 90
    return out


def selfcheck13(layout, route, t0, t1):
    words = json.loads((EP / "words.json").read_text())
    probs = []
    probs += L.check_walks(route, t0, t1)
    probs += L.check_zig_in_frame(route, t0, t1)
    probs += L.check_reveals(route, t0, t1)
    probs += L.check_camera_moves(route, t0, t1)
    probs += L.check_caption_band(route, words, t0, t1)
    rv, stops = L.check_revisits(layout, route)
    probs += rv
    probs += L.stands(route, t0, t1)
    return probs


def main():
    check_only = "--check" in sys.argv
    upto = None
    for a in sys.argv[1:]:
        if a.startswith("--upto="):
            upto = int(a.split("=")[1])
    layout, route = base("layout.json"), base("route.json")
    op0, op = opening()
    check_base_opening(route, op0)
    cam_v3 = route["camera"]["keys"]
    layout, route, t_last = build_route_layout(layout, route, op, upto)
    m13 = margins13(route)
    layout["decor"] = list(layout.get("decor", [])) + [{"id": "margins13", "elements": m13}]
    print(f"下排空纸补页边小件 {len(m13)} 样（素面，没有字）")

    probs = b.selfcheck(route)
    for pr in probs:
        print("自查（开头）：", pr)
    for pr in selfcheck13(layout, route, OUT_T, t_last):
        print("自查：", pr)
    for name, keys, a, z in (("开头 v3", cam_v3, 0, OUT_T), ("开头 #13", route["camera"]["keys"], 0, OUT_T)):
        print(fmt_motion(name, motion_stats(keys, a, z)))
    t0 = OUT_T
    for name, _mod, t_end in CHAPTERS[: (upto or len(CHAPTERS))]:
        print(fmt_motion(f"{name} 章", motion_stats(route["camera"]["keys"], t0, t_end)))
        t0 = t_end
    print(f"已搭到 {t_last} 秒")
    if not check_only:
        (EP / "layout.json").write_text(json.dumps(layout, ensure_ascii=False, indent=1) + "\n")
        (EP / "route.json").write_text(json.dumps(route, ensure_ascii=False, indent=1) + "\n")
        print("已写 layout.json、route.json")


if __name__ == "__main__":
    main()
