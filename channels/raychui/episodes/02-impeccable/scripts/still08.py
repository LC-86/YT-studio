#!/usr/bin/env python3
"""第 08 步自检（v3 加）：小炸脚底不动时，镜头的位置和缩放也不动（频道章程硬规则 2「镜头只因小炸而动」的逐帧口径）。

只读本期数据，不渲染。和检查工具第 2 条的区别：检查工具把“两次静止之间”当一次移动整体判（走路带着的一段缓慢拉远会被
整次移动里的走路放过）；这里逐帧看，小炸脚底没动的帧里镜头一动就记下来，再按下面三种允许的情形放行。

口径（容差）：
  - 脚底不动：第 i 帧前后各 STILL_WIN 帧（共 0.2 秒）里实际脚底离第 i 帧的位置都不到 FEET_TOL 画布像素。
    实际脚底用底座 `npm run validate -- --zig` 算的逐帧位置（动作库 30 fps 取用，脚底每两帧变一次，所以要看一个窗口）。
  - 镜头在动：相邻两帧画面中心移动超过 MOVE_PAN 画面像素，或缩放（ln）变化超过 MOVE_ZOOM；连续在动的帧算一次移动。
  - 放行（只放行这三种，其余在脚底不动的帧里的镜头变化都算违规）：
      跟走收尾：这次移动开始时脚底在动（走路、退步、飞），并且这一帧离脚底最后一次在动不超过 SETTLE 秒；
      推近：这次移动开始时小炸正在做 point / present / push（检查工具 PUSH_IN_ACTIONS），且整次移动净推近；
      拉远：这次移动开始时小炸正在做 wave / cheer（PULL_OUT_ACTIONS），且整次移动净拉远。
  - 违规段：脚底不动、又不在放行里的帧，相隔不到 MERGE 帧的并成一段；一段里画面中心累计移动超过 PAN_TOL 画面像素，
    或缩放累计变化（ln 的总变化量）超过 ZOOM_TOL，记一条。
  - 片尾前景层（route.front 的动作时段）里纸面镜头不出画，不计。

用法（期目录下）：
  uv run --quiet --with numpy python -I scripts/still08.py <数据目录> --zig <zig.json> [--json <输出>]
退出码：有违规段为 1，否则 0。需要 RAYCHUI_MEDIA_ROOT（读站点元素外框时用，同 recheck08）。
"""
import argparse, json, math, sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from recheck08 import FPS, Data  # noqa: E402

STILL_WIN = 6  # 帧：脚底“不动”看前后各 6 帧
FEET_TOL = 0.5  # 画布像素
MOVE_PAN = 0.05  # 画面像素 / 帧：低于它当作没动（关键帧取整到 0.1 画布像素，停住时是 0）
MOVE_ZOOM = 1e-5  # ln 缩放 / 帧
SETTLE = 0.3  # 秒：跟走镜头在脚底停下后最多再走这么久
MERGE = 6  # 帧
PAN_TOL = 2.0  # 画面像素：一段里累计移动
ZOOM_TOL = 0.002  # ln 缩放：一段里累计变化（约 0.2%）
PUSH_IN = {"point", "present", "push"}
PULL_OUT = {"wave", "cheer"}


def runs(idx):
    out, cur = [], []
    for i in idx:
        if cur and i == cur[-1] + 1:
            cur.append(i)
        else:
            if cur:
                out.append(cur)
            cur = [i]
    if cur:
        out.append(cur)
    return out


def check(d):
    n = d.n
    feet = d.feet[: n + 1]
    cam = d.cam
    # 脚底不动
    still = np.ones(n + 1, bool)
    for k in range(-STILL_WIN, STILL_WIN + 1):
        sh = np.clip(np.arange(n + 1) + k, 0, n)
        still &= np.hypot(*(feet[sh] - feet).T) < FEET_TOL
    # 镜头逐帧变化（第 i 帧到第 i+1 帧），画面像素按两帧平均缩放折算
    dpan = np.hypot(np.diff(cam[:, 0]), np.diff(cam[:, 1])) * (cam[1:, 2] + cam[:-1, 2]) / 2
    dz = np.diff(np.log(cam[:, 2]))
    moving = (dpan > MOVE_PAN) | (np.abs(dz) > MOVE_ZOOM)
    # 前景层时段
    front = np.zeros(n, bool)
    fa = (d.route.get("front") or {}).get("actions") or []
    if fa:
        front[d.fr(min(a["start"] for a in fa)): d.fr(max(a["end"] for a in fa)) + 1] = True
    acts = d.route["zig"]["actions"]

    # 每一帧的“最后一次脚底在动”的帧号
    last_move = np.full(n + 1, -10 ** 9)
    lm = -10 ** 9
    for i in range(n + 1):
        if not still[i]:
            lm = i
        last_move[i] = lm
    allowed = np.zeros(n, bool)
    why = {}
    stat = {"跟走收尾": 0, "推近": 0, "拉远": 0}
    for r in runs(np.nonzero(moving)[0].tolist()):
        i0, i1 = r[0], r[-1]
        t0, t1 = i0 / FPS, (i1 + 1) / FPS
        if (i0 - last_move[i0]) <= SETTLE * FPS:  # 这次移动开始时脚底在动（或刚停）
            seg = [i for i in r if (i - last_move[i]) <= SETTLE * FPS]
            allowed[seg] = True
            if any(still[i] for i in seg):
                stat["跟走收尾"] += 1
        # 推近 / 拉远：从动作开始那一帧（移动开始前就在做的，从移动开始）到这次移动结束，净缩放方向要对
        for a in acts:
            names = PUSH_IN if a["action"] in PUSH_IN else PULL_OUT if a["action"] in PULL_OUT else None
            if names is None or a["start"] - 1 / FPS > t1 or a["end"] < t0:
                continue
            k0 = max(i0, d.fr(a["start"]))
            net = math.log(cam[i1 + 1, 2] / cam[k0, 2])
            if (names is PUSH_IN and net > 0) or (names is PULL_OUT and net < 0):
                if not allowed[k0: i1 + 1].all():
                    stat["推近" if names is PUSH_IN else "拉远"] += 1
                allowed[k0: i1 + 1] = True
    bad = [i for i in range(n) if still[i] and still[i + 1] and moving[i] and not allowed[i] and not front[i]]
    groups = []
    for g in runs(bad):
        if groups and g[0] - groups[-1][-1] <= MERGE:
            groups[-1].extend(g)
        else:
            groups.append(list(g))
    out = []
    for g in groups:
        pan = float(dpan[g].sum())
        zt = float(np.abs(dz[g]).sum())
        if pan <= PAN_TOL and zt <= ZOOM_TOL:
            continue
        t0, t1 = g[0] / FPS, (g[-1] + 1) / FPS
        names = sorted({a["action"] for a in acts if a["start"] < t1 and a["end"] > t0})
        out.append(dict(start=round(t0, 2), end=round(t1, 2), pan=round(pan, 1),
                        zoom=round(math.exp(math.log(cam[g[-1] + 1, 2] / cam[g[0], 2])), 4), zoom_tv=round(zt, 4), actions=names))
    still_frames = int(still[:n].sum())
    return dict(frames=n, still_frames=still_frames, still_moving_frames=int((still[:n] & moving & ~front).sum()),
                allowed=stat, violations=out,
                tolerance=dict(feet_px=FEET_TOL, win_frames=STILL_WIN, pan_screen_px=PAN_TOL, zoom_ln=ZOOM_TOL, settle_s=SETTLE))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data")
    ap.add_argument("--zig", required=True, help="底座 npm run validate -- --zig 算的小炸逐帧脚底")
    ap.add_argument("--json")
    a = ap.parse_args()
    res = check(Data(a.data, a.zig))
    if a.json:
        Path(a.json).write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
    print(f"总帧数 {res['frames']}，脚底不动 {res['still_frames']} 帧，其中镜头在动 {res['still_moving_frames']} 帧")
    print("放行：" + "，".join(f"{k} {v} 次" for k, v in res["allowed"].items()))
    print(f"违规段（累计移动 > {PAN_TOL} 画面像素或缩放变化 > {ZOOM_TOL}）：{len(res['violations'])}")
    for v in res["violations"]:
        print("  ", json.dumps(v, ensure_ascii=False))
    sys.exit(1 if res["violations"] else 0)


if __name__ == "__main__":
    main()
