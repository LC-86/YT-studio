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
def main():
    check_only = "--check" in sys.argv
    layout, route = base("layout.json"), base("route.json")
    op0, op = opening()
    check_base_opening(route, op0)

    cam = route["camera"]["keys"]
    route["camera"]["keys"] = op.cam + [k for k in cam if k["t"] > OUT_T + 1e-9]

    probs = b.selfcheck(route)
    for pr in probs:
        print("自查：", pr)
    for name, keys in (("开头 v3", cam), ("开头 #13", route["camera"]["keys"])):
        print(fmt_motion(name, motion_stats(keys, 0, OUT_T)))
    m = motion_stats(route["camera"]["keys"], 0, OUT_T)
    long_still = [(round(a, 2), round(c, 2)) for a, c in m["runs_still"] if c - a >= 0.5]
    print("开头完全静止 ≥0.5 秒的段：", long_still or "无")
    if not check_only:
        (EP / "layout.json").write_text(json.dumps(layout, ensure_ascii=False, indent=1) + "\n")
        (EP / "route.json").write_text(json.dumps(route, ensure_ascii=False, indent=1) + "\n")
        print("已写 layout.json、route.json")


if __name__ == "__main__":
    main()
