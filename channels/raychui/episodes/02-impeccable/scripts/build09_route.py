"""卡 09 路线：镜头、小炸（走路、纸飞机、表演）、音效，照《全片制作卡.md》第 4 节和 storyboard.json。

- 每次移动的取景、位移、用时、小炸起止点照制作卡 4.1 节；时间一律挂在引出它的小炸动作上（跟词走）。
- 纸飞机按动作库：plane_takeoff 开始后 0.9 秒离地，plane_land 开始时落地停住（parts/plane.md）。
- 分镜动作时间和 4.1 节的路线对不上时（协调者 12-09 定）：先把起飞或起步提前，让到达正好落在分镜写的落地或下一个动作上；
  前面那拍让不出时间时，才把落地或下一个动作推到到达时刻。改过的动作时间写回 storyboard.json（fixes）。
- E 段（P18–P22）照样片 v9 的 route.src.json 原样搬进来，坐标 +3000, +2300，事件名加前缀 E。
- 开头 0–3.45 秒照样片 art/b2-open 的路线，坐标按开头这页的缩放（1/1.2）换算到 F_O。
"""
from __future__ import annotations

import copy
import json
import math
import re

from build09_common import EP, SAMPLE, SAMPLE_SHIFT, card_section, ex, load_board, r3, smooth, split, tsec, words
import build09_frame as FR

FPS = 60
LIFT = 0.3  # 纸飞机在 plane_takeoff 起跳那一下（0.3 秒）离地；动作库建议 0.9，制作卡 4.1 节的航线从起飞那一刻就开始，取起跳时刻折中
LAND = 1.2
TAKEOFF = 1.2
PLANE_ITEM = {"anchor": "feet", "dx": -285.13, "dy": -173.0, "width": 538.22, "transformOrigin": "52.976% 83.026%"}
PLANE_SRC = "episodes/02-impeccable/assets/plane"
NOMINAL = dict(point=1.2, present=1.2, slap=0.9, nod=1.0, shrug=1.0, think=1.6, flip=1.2, push=1.0, surprise=1.0,
               cheer=1.2, wave=1.4, cover=1.2, panic=1.4, oops=1.2, plane_land=1.2, talk=0.0, walk=0.0)

# ---------------------------------------------------------------- 制作卡 4.1 节

NUM = r"(-?\d+(?:\.\d+)?)"
FRAME = re.compile(rf"(\S+) （{NUM}, {NUM}, ×{NUM}）")
ZIGXY = re.compile(rf"（{NUM}, {NUM}）→（{NUM}, {NUM}），{NUM}–{NUM}")


def card_moves():
    sec = card_section("### 4.1", "### 4.2")
    out = []
    for line in sec.splitlines():
        m = re.match(r"\| (\w+) \| `(\S+)` (\w+) \| (\S+?)：(.*?) \| ([\d.]+)–([\d.]+)（", line)
        if not m:
            continue
        bid, ref, act, kind, cam, t0, t1 = m.groups()
        fr = FRAME.findall(cam)
        cols = line.split("|")
        zig = cols[6].strip()
        frame = lambda f: dict(name=f[0], x=float(f[1]), y=float(f[2]), s=float(f[3]))  # noqa: E731
        mv = dict(beat=bid, ref=ref, act=act, kind=kind, t0=float(t0), t1=float(t1),
                  src=frame(fr[0]), dst=frame(fr[-1]), via=frame(fr[1]) if len(fr) == 3 else None, zig=None)
        if mv["via"]:
            # 「经」一个取景：中点正好是起点、终点连线的中点，缩放在中点掉到这一档（cam_samples_via）
            mx, my = (mv["src"]["x"] + mv["dst"]["x"]) / 2, (mv["src"]["y"] + mv["dst"]["y"]) / 2
            assert abs(mv["via"]["x"] - mx) < 1 and abs(mv["via"]["y"] - my) < 1, (bid, mv["via"], mx, my)
        zm = ZIGXY.search(zig)
        if zm:
            x0, y0, x1, y1, z0, z1 = map(float, zm.groups())
            mv["zig"] = dict(kind="plane" if zig.startswith("纸飞机") else "walk", p0=(x0, y0), p1=(x1, y1), z0=z0, z1=z1)
        elif "换位到" in zig:
            mm = re.search(rf"（{NUM}, {NUM}）", zig)
            mv["zig"] = dict(kind="swap", p1=(float(mm[1]), float(mm[2])))
        out.append(mv)
    return out


# ---------------------------------------------------------------- 分镜动作和修正

def board_actions(board):
    """全片分镜动作（按时间），E 段除外（E 段用样片路线）。"""
    acts = []
    for u in board["units"]:
        for b in u["beats"]:
            for z in b["zig"]:
                acts.append(dict(unit=u["id"], beat=b["id"], id=z["id"], action=z["action"], facing=z["facing"], at=z["at"],
                                 t=tsec(z["at"]), ev=f"{b['id']}{z['id']}"))
    acts.sort(key=lambda a: a["t"])
    return acts


def visual_times(board):
    out = []
    for u in board["units"]:
        for b in u["beats"]:
            for v in b["visuals"]:
                out.append(dict(beat=b["id"], id=v["id"], change=v["change"], t=tsec(v["at"])))
    return out


def plan_moves(board):
    """把 4.1 节的移动和分镜动作对上，按协调者的规则修正时间。返回 (moves, fixes)。fixes 只含真的改了的动作。"""
    acts = board_actions(board)
    by = {(a["beat"], a["id"]): a for a in acts}
    order = {a["ev"]: i for i, a in enumerate(acts)}
    vis = visual_times(board)
    beat_order = [b["id"] for u in board["units"] for b in u["beats"]]
    bidx = {b: i for i, b in enumerate(beat_order)}
    moves = card_moves()
    for mv in moves:
        if mv["beat"] == "A02":
            # 开头横移 1943 画布像素：制作卡写 2.90–3.45（0.55 秒），观感检查「偏离平滑曲线最大值」41 px（上限 20）。
            # 落点留到 3.70（A03 擦出 3.78 之前），起点不动：同一条 smoothstep 拉长到 0.80 秒。
            mv["t1"] = max(mv["t1"], 3.70)
    fixes = []
    prev_cam_end = 0.0

    def nxt(a, skip=("plane_fly",)):
        i = order[a["ev"]] + 1
        while i < len(acts) and acts[i]["action"] in skip:
            i += 1
        return acts[i] if i < len(acts) else None

    def prv(a):
        i = order[a["ev"]] - 1
        return acts[i] if i >= 0 else None

    def free(t_new, t_old, a, cam_start_new):
        """起飞/起步能不能从 t_old 提前到 t_new：前一个动作做完了、前一段镜头走完了、前面几拍这段时间里没有画面事件。"""
        p = prv(a)
        if p and p["t"] + NOMINAL.get(p["action"], 1.0) > t_new + 1e-6:
            return False, f"前一个动作 {p['beat']} {p['action']}（{p['t']:.2f}）还没做完"
        if cam_start_new < prev_cam_end - 1e-6:
            return False, f"前一段镜头 {prev_cam_end:.2f} 才停"
        mine = bidx[a["beat"]]
        busy = [v for v in vis if bidx[v["beat"]] < mine and v["change"] != "退场" and t_new - 1e-6 <= v["t"] <= t_old + 1e-6]
        if busy:
            v = busy[0]
            return False, f"前面 {v['beat']} 的 {v['id']}（{v['change']}，{v['t']:.2f}）这时还在演"
        return True, ""

    def fix(a, new_t, how, why=""):
        old = a["t"]
        base, off = split(a["at"])
        a["at_new"] = ex(a["at"], new_t - old)
        fixes.append(dict(beat=a["beat"], id=a["id"], action=a["action"], old=r3(old), new=r3(new_t), at_old=a["at"],
                          at_new=a["at_new"], how=how, why=why))
        a["at"] = a["at_new"]
        a["t"] = round(new_t, 6)

    for mv in moves:
        a = by[(mv["beat"], mv["ref"])]
        mv["act_ev"] = a["ev"]
        cam_off = mv["t0"] - a["t"]
        if mv["zig"] and mv["zig"]["kind"] == "walk":
            # 镜头跟走路的相对时刻照 4.1 节（镜头起点 − 走路起点）。不能用分镜里的动作时刻：改过的起步已经写回分镜，
            # 再拿 4.1 节的原始镜头起点去减，镜头会比走路晚一截（v5 G07 晚 0.85 秒，规则 5 报小炸出画）。
            cam_off = mv["t0"] - mv["zig"]["z0"]
        cam_dur = mv["t1"] - mv["t0"]
        z = mv["zig"]
        if z and z["kind"] == "plane":
            land = nxt(a)
            assert land["action"] == "plane_land", (mv["beat"], land)
            D = z["z1"] - z["z0"]
            zig_off = z["z0"] - a["t"]
            cam_rel = cam_off - zig_off  # 镜头相对离地的时刻
            T, L = a["t"], land["t"]
            arrive = T + LIFT + D
            if arrive > L + 0.3:
                T2 = L - LIFT - D
                ok, why = free(T2, T, a, T2 + LIFT + cam_rel)
                if ok:
                    fix(a, T2, "提前起飞")
                    for f in [x for x in acts if x["beat"] == mv["beat"] and x["action"] == "plane_fly"]:
                        if not (T2 + TAKEOFF - 0.05 <= f["t"] <= L - 0.3):
                            fix(f, T2 + TAKEOFF, "随起飞提前")
                    mv["sfx_shift"] = T2 - T
                    T = T2
                else:
                    fix(land, arrive, "推迟落地", why)
                    L = arrive
            D_used = L - T - LIFT
            mv["fly"] = dict(takeoff=a, land=land, depart=T + LIFT, arrive=L, dur=D_used)
            mv["cam"] = dict(start_ref=a["ev"], start_off=LIFT + cam_rel, dur=cam_dur + (D_used - D), t=T + LIFT + cam_rel)
        elif z and z["kind"] == "walk":
            D = z["z1"] - z["z0"]
            W = a["t"]
            n = nxt(a)
            arrive = W + D
            if n["t"] < arrive - 0.3:
                W2 = n["t"] - D
                ok, why = free(W2, W, a, W2 + cam_off)
                if ok:
                    fix(a, W2, "提前起步")
                    W = W2
                else:
                    fix(n, arrive, "推迟下一个动作", why)
            elif n["t"] < arrive:
                D = n["t"] - W  # 差不到 0.3 秒：走快一点正好到
            mv["walk"] = dict(act=a, depart=W, arrive=W + D, dur=D)
            mv["cam"] = dict(start_ref=a["ev"], start_off=cam_off, dur=cam_dur, t=W + cam_off)
        else:
            mv["cam"] = dict(start_ref=a["ev"], start_off=cam_off, dur=cam_dur, t=a["t"] + cam_off)
        prev_cam_end = mv["cam"]["t"] + mv["cam"]["dur"]
    # 顺延：推迟的落地、到站后的动作如果压住了后面的动作，后面的动作顺延到前一个动作做完一小段之后
    MIN = dict(plane_land=0.5, walk=None, plane_takeoff=None, plane_fly=None)
    arrive_at = {}
    for mv in moves:
        if mv.get("walk"):
            arrive_at[mv["walk"]["act"]["ev"]] = mv["walk"]["arrive"]
    for i in range(1, len(acts)):
        p, a = acts[i - 1], acts[i]
        if a["unit"] == "U-E" or p["unit"] == "U-E":
            continue
        if not any(f["beat"] == p["beat"] and f["id"] == p["id"] for f in fixes):
            continue  # 只顺延被改过的动作后面那一个；分镜原来就挨得近的不动
        if p["action"] == "walk":
            need = arrive_at.get(p["ev"], p["t"])
        elif p["action"] in ("plane_takeoff", "plane_fly"):
            need = p["t"] + 0.3
        else:
            need = p["t"] + MIN.get(p["action"], 0.3) if MIN.get(p["action"], 0.3) is not None else p["t"] + 0.3
        if a["t"] < need - 1e-6:
            delta = need - a["t"]
            fix(a, need, "顺延", f"前一个动作 {p['beat']} {p['action']} 推迟后到 {need:.2f} 才做完")
            for mv in moves:  # 这个动作引出的镜头和走路跟着挪（源数据里镜头起点挂在动作上，自动跟着走）
                if mv["act_ev"] == a["ev"]:
                    mv["cam"]["t"] += delta
                    if mv.get("walk"):
                        mv["walk"]["depart"] += delta
                        mv["walk"]["arrive"] += delta
                        arrive_at[a["ev"]] = mv["walk"]["arrive"]
                    if mv.get("fly"):
                        raise SystemExit(f"{a['beat']} 起飞要顺延，脚本还不会")
    return moves, fixes, acts


def apply_fixes(board, fixes, sfx_shift):
    """改过的动作时间写回分镜（只改这些动作的 at，和随起飞挪动的起飞音效）。"""
    idx = {(f["beat"], f["id"]): f for f in fixes}
    for u in board["units"]:
        for b in u["beats"]:
            for z in b["zig"]:
                f = idx.get((b["id"], z["id"]))
                if f:
                    z["at"] = f["at_new"]
            if b["id"] in sfx_shift:
                for s in b["sfx"]:
                    s["at"] = ex(s["at"], sfx_shift[b["id"]])
    return board


# ---------------------------------------------------------------- 镜头

def cam_samples(a, b, dur):
    """直线、两头缓（smoothstep），缩放按对数插值；每帧一个采样。"""
    n = max(2, int(round(dur * FPS)))
    out = []
    la, lb = math.log(a[2]), math.log(b[2])
    for i in range(n + 1):
        p = smooth(i / n)
        s = math.exp(la + (lb - la) * p)
        row = [r3(dur * i / n), round(a[0] + (b[0] - a[0]) * p, 2), round(a[1] + (b[1] - a[1]) * p, 2), round(s, 5)]
        if i:
            row.append("linear")
        out.append(row)
    return out


def cam_samples_via(a, b, via_s, dur, dy=0.0):
    """「经」一个取景的过渡：位置照直线 smoothstep，缩放在 log 上叠一个中点最深的凹（16p²(1−p)²，两头斜率为 0），
    中点缩放正好是 via_s。整段一次连续运动：检查工具按缩放最深那一刻算拉远（硬规则 2，由走路或挥手引出）。
    dy：镜头 y 中途多走的 sin² 鼓包（画布像素，正数＝画面内容往上让；卡 09e，见 build09_frame.MOVE_LEAD）。"""
    n = max(2, int(round(dur * FPS)))
    la, lb = math.log(a[2]), math.log(b[2])
    dip = (la + lb) / 2 - math.log(via_s)
    out = []
    for i in range(n + 1):
        u = i / n
        p = smooth(u)
        s = math.exp(la + (lb - la) * p - dip * 16 * u * u * (1 - u) * (1 - u))
        y = a[1] + (b[1] - a[1]) * p + dy * math.sin(math.pi * u) ** 2
        row = [r3(dur * u), round(a[0] + (b[0] - a[0]) * p, 2), round(y, 2), round(s, 5)]
        if i:
            row.append("linear")
        out.append(row)
    return out


def hold(x, y, s):
    return {"kind": "hold", "drift": [[0, x, y, s], [1, x, y, s]]}


# ---------------------------------------------------------------- 开头（样片 art/b2-open）

O_SAMPLE_CAM = (3524.0, 840.0)  # 卡 07 V01 试渲：拼贴整组左移 20（样片单位 24）
F_O = (5963.0, 3145.0)
O_K = 1 / 1.2


def o_xy(x, y):
    return (round(F_O[0] + (x - O_SAMPLE_CAM[0]) * O_K, 1), round(F_O[1] + (y - O_SAMPLE_CAM[1]) * O_K, 1))


def o_time(expr):
    """样片开头的绝对秒 '=t' 换成跟 P01 第一个词走（P01:^ 是 0.04 秒）。"""
    base, off = split(expr)
    assert base.startswith("="), expr
    return ex("P01:^", float(base[1:]) + off - 0.04)


# ---------------------------------------------------------------- 主体

def build_route(board, moves, acts, sfx_volumes):
    """返回 route.src.json（不含结束语，结束语由调用方从旧源数据接上）。"""
    ev_t = {a["ev"]: a["t"] for a in acts}
    # ---------- 样片两段
    open_src = json.loads((SAMPLE / "art" / "b2-open" / "source" / "route.src.json").read_text())
    samp = json.loads((SAMPLE / "art" / "b2" / "source" / "route.src.json").read_text())
    sx, sy = SAMPLE_SHIFT

    path, actions, holds, segs, sfx = [], [], [], [], []
    # 开头：样片 k00..k03（3.0 秒前），起点挪到取景右缘外 125（制作卡 1.1 节）；k04 起换到开场页右边
    ok = {p["id"]: p for p in open_src["zig"]["path"]}
    x_start = round(F_O[0] + 1684.2 / 2 + 125)
    y_o = o_xy(0, ok["k00"]["y"])[1]
    x_stand = o_xy(ok["k02"]["x"], 0)[0]
    path.append({"id": "kO0", "t": "P01:^-0.04", "x": x_start, "y": y_o})
    path.append({"id": "kO1", "t": o_time(ok["k01"]["t"]), "x": x_start, "y": y_o})
    walk_dist = x_start - x_stand
    path.append({"id": "kO2", "t": o_time(ok["k02"]["t"]), "x": x_stand, "y": y_o, "ease": "linear"})
    actions.append({"id": "aO0", "action": "think", "facing": "left", "start": "P01:^-0.04"})
    a01 = next(a for a in acts if a["beat"] == "A01" and a["id"] == "z1")
    actions.append({"id": a01["ev"], "action": "walk", "facing": "left", "start": "@kO1"})
    actions.append({"id": "A01z2", "action": "think", "facing": "left", "start": "@kO2"})
    # A02：镜头 F_O → F_A1；两边小炸都在画外的那一帧换位
    mvA02 = next(m for m in moves if m["beat"] == "A02")
    swap_t = swap_time(mvA02, x_stand, mvA02["zig"]["p1"][0])
    t_point = ev_t[mvA02["act_ev"]]
    path.append({"id": "kO3", "t": ex(a_at(acts, mvA02["act_ev"]), swap_t - t_point - 1 / 60), "x": x_stand, "y": y_o})
    path.append({"id": "kO4", "t": ex(a_at(acts, mvA02["act_ev"]), swap_t - t_point), "x": mvA02["zig"]["p1"][0],
                 "y": mvA02["zig"]["p1"][1], "ease": "linear"})
    zx, zy = mvA02["zig"]["p1"]

    # 镜头从 F_O 开始
    segs.append(dict(hold(F_O[0], F_O[1], 1.14), id="cO"))
    cur = (F_O[0], F_O[1], 1.14)

    # ---------- 主体动作（E 段除外）
    e_units = {"U-E"}
    body = [a for a in acts if a["unit"] not in e_units and not (a["beat"] == "A01")]
    mv_by_act = {m["act_ev"]: m for m in moves}
    pk = 0
    e_start = tsec("P18:now")  # 样片 k01
    e_done = False
    last_walk = None  # 上一段走路的到站时刻（秒）
    raw_cur = cur
    for a in body:
        if not e_done and a["t"] > e_start:
            e_done = True
            pk = add_sample_e(samp, path, actions, segs, sfx, sx, sy)
            cur = raw_cur = None
            zx, zy = SAMPLE_E_END
        mv = mv_by_act.get(a["ev"])
        start = a["at"]
        z_before = (zx, zy)
        fly_cam = None
        if mv and mv.get("fly"):
            f = mv["fly"]
            takeoff, land = f["takeoff"], f["land"]
            face = "right" if mv["zig"]["p1"][0] >= mv["zig"]["p0"][0] else "left"
            p0, p1 = (zx, zy), mv["zig"]["p1"]
            # 卡 09e：镜头带着飞机走，飞机整架一直在画内（build09_frame.flight）
            f_src = cur if cur is not None else (mv["src"]["x"], mv["src"]["y"], mv["src"]["s"])
            f_dst = FR.hold_framing(mv["beat"], (mv["dst"]["x"], mv["dst"]["y"], mv["dst"]["s"]))
            fly_cam, samples = FR.flight(mv["beat"], f_src, f_dst, p0, p1, f["dur"])
            kid = f"k{a['beat']}"
            path.append({"id": f"{kid}a", "t": ex(f"@{a['ev']}", LIFT), "x": p0[0], "y": p0[1]})
            for j, (t, x, y, _) in enumerate(samples[:-1]):
                path.append({"id": f"{kid}p{j:02d}", "t": ex(f"@{a['ev']}", LIFT + t), "x": x, "y": y, "ease": "linear"})
            path.append({"id": f"{kid}b", "t": f"@{land['ev']}", "x": p1[0], "y": p1[1], "ease": "linear"})
            actions.append({"id": a["ev"], "action": "plane_takeoff", "facing": a["facing"], "start": start, "_t": a["t"], "_busy": land["t"]})
            rot = [{"t": ex(f"@{a['ev']}", LIFT), "v": 0}] + [{"t": ex(f"@{a['ev']}", LIFT + t), "v": ang} for (t, _, _, ang) in samples]
            for item in ("plane-back", "plane-front"):
                holds.append({"item": item, "start": f"@{a['ev']}", "end": ex(f"@{land['ev']}", LAND), "onPage": True,
                              "from": ex(f"@{a['ev']}", -0.7), "fadeIn": 0.45, "until": ex(f"@{land['ev']}", LAND + 1.0), "fade": 0.8,
                              "rotate": {"keys": rot}})
            zx, zy = p1
        elif mv and mv.get("walk"):
            w = mv["walk"]
            kid = f"k{a['beat']}"
            p1 = mv["zig"]["p1"]
            if not (last_walk and abs(last_walk - a["t"]) < 1e-3):
                # 紧接着上一段走路到站再走（L01 → L02 退一步）：到站那个关键帧就是这一段的起点，不另起一个同时刻的
                path.append({"id": f"{kid}a", "t": f"@{a['ev']}", "x": zx, "y": zy})
            path.append({"id": f"{kid}b", "t": ex(f"@{a['ev']}", w["dur"]), "x": p1[0], "y": p1[1], "ease": "linear"})
            last_walk = w["arrive"]
            actions.append({"id": a["ev"], "action": "walk", "facing": a["facing"], "start": start, "_t": a["t"], "_busy": a["t"] + w["dur"]})
            zx, zy = p1
        else:
            busy = a["t"] + NOMINAL.get(a["action"], 1.0)
            if a["action"] == "plane_fly":
                actions.append({"id": a["ev"], "action": "plane_fly", "facing": a["facing"], "start": start, "_t": a["t"], "_busy": a["t"]})
                continue
            actions.append({"id": a["ev"], "action": a["action"], "facing": a["facing"], "start": start, "_t": a["t"], "_busy": busy})
        if mv:
            c = mv["cam"]
            src = (mv["src"]["x"], mv["src"]["y"], mv["src"]["s"])
            dst = (mv["dst"]["x"], mv["dst"]["y"], mv["dst"]["s"])
            if raw_cur is not None and (abs(raw_cur[0] - src[0]) > 1 or abs(raw_cur[1] - src[1]) > 1 or abs(raw_cur[2] - src[2]) > 1e-3):
                raise SystemExit(f"{mv['beat']}：镜头起点 {src} 和上一段终点 {raw_cur} 不同")
            raw_cur = dst
            # 卡 09e：停住的取景按次改（字幕胶带下不压内容、飞机整架在画内），起点接上一次停住的实际取景
            if cur is not None:
                src = cur
            dst = FR.hold_framing(mv["beat"], dst)
            seg_start = ex(f"@{c['start_ref']}", c["start_off"])
            if fly_cam is not None:
                samples = fly_cam
                seg_start = ex(f"@{a['ev']}", LIFT)
            elif mv.get("walk") and mv["kind"] == "跟走" and abs(mv["zig"]["p1"][0] - z_before[0]) >= 400:
                w = mv["walk"]
                # 停稳那一下不能压到下一次镜头移动（L01 → L02 紧挨着）
                nxt_t = min((m2["cam"]["t"] for m2 in moves if m2["cam"]["t"] > w["depart"] + 1e-6), default=1e9)
                post = max(0.0, min(FR.FOLLOW_PRE, nxt_t - w["arrive"] - 0.02))
                samples = FR.follow_walk_samples(src, dst, z_before[0], mv["zig"]["p1"][0], w["dur"], post=post)
                seg_start = ex(f"@{a['ev']}", -FR.FOLLOW_PRE)
            elif mv.get("via"):
                lead, dy = FR.MOVE_LEAD.get(mv["beat"], (0.0, 0.0))
                samples = cam_samples_via(src, dst, mv["via"]["s"], c["dur"], dy)
                if lead:
                    seg_start = ex(seg_start, -lead)
            else:
                samples = cam_samples(src, dst, c["dur"])
            segs.append({"id": f"c{mv['beat']}", "kind": "move", "start": seg_start, "samples": samples})
            segs.append(hold(*dst))
            cur = dst
    actions = fill_actions(actions, holds)
    return dict(path=path, actions=actions, holds=holds, segments=segs, sfx=sfx)


def land_with_flight(out, holds):
    """卡 09e：落地动作朝飞行方向（parts/plane.md：起飞、飞、落地三个都朝飞行方向，飞机跟着翻面）。

    分镜里 13 次落地写的是落地后要面对的方向（向右飞、朝左落），落地那一帧小炸连飞机整个左右镜像；v7 镜头已在落地
    前停稳，规则 1 判成画面突变（3:40.50、7:12.87、9:32.33、12:54.53）。现在落地照飞行方向，转身留给后面的动作；
    飞机放下前就有朝向不同的动作开始时（含 5:53.62 那次 push），飞机提前到那一刻放到纸上（停在飞行朝向），
    之后只有小炸自己转身。"""
    for i, a in enumerate(out):
        if a["action"] != "plane_land":
            continue
        fly = next(x for x in reversed(out[:i]) if x["action"] in ("plane_fly", "plane_takeoff"))
        a["facing"] = fly["facing"]
        end = ex(f"@{a['id']}", LAND)
        t_end = a["_t"] + LAND
        prev = a
        for nxt in out[i + 1:]:
            t_next = nxt["_t"] if "_t" in nxt else prev["_busy"]  # 补的 talk 从前一个动作做完那一刻开始
            if t_next >= t_end - 1e-6:
                break
            if nxt["facing"] != fly["facing"]:
                hit = [h for h in holds if h["item"] in ("plane-front", "plane-back") and h["end"] == end]
                assert len(hit) == 2, (a["id"], end, hit)
                for h in hit:
                    h["end"] = nxt["start"]
                break
            prev = nxt


def fill_actions(actions, holds):
    """动作之间的空当用 talk 补满（朝向跟下一个动作）；起飞到落地之间够长时补 plane_fly。"""
    out = []
    for i, a in enumerate(actions):
        out.append(a)
        b = actions[i + 1] if i + 1 < len(actions) else None
        if b is None or "_t" not in a or "_t" not in b:
            continue
        if a["action"] == "plane_takeoff" and b["action"] != "plane_fly" and b["_t"] - a["_t"] > TAKEOFF + 0.4:
            out.append({"id": a["id"] + "f", "action": "plane_fly", "facing": a["facing"], "start": f"@{a['id']}+{TAKEOFF:g}"})
            continue
        if a["action"] in ("plane_takeoff", "plane_fly"):
            continue
        gap = b["_t"] - a["_busy"]
        if gap > 0.25:
            out.append({"id": a["id"] + "t", "action": "talk", "facing": b["facing"], "start": ex(f"@{a['id']}", a["_busy"] - a["_t"])})
    land_with_flight(out, holds)
    for a in out:
        a.pop("_t", None)
        a.pop("_busy", None)
    return out


def a_at(acts, ev):
    return next(a["at"] for a in acts if a["ev"] == ev)


SAMPLE_E_END = (1432 + SAMPLE_SHIFT[0], 1133 + SAMPLE_SHIFT[1])


def add_sample_e(samp, path, actions, segs, sfx, sx, sy):
    """样片 v9 的 E 段路线：a01..a48、k01..k10、c01..c09、s01..s05，坐标平移、事件名加前缀 E。"""
    def ren(expr):
        if isinstance(expr, str) and expr.startswith("@"):
            return "@E" + expr[1:]
        return expr
    for p in samp["zig"]["path"]:
        if p["id"] == "k00":
            continue
        q = dict(p, id="E" + p["id"], t=ren(p["t"]), x=round(p["x"] + sx, 4), y=round(p["y"] + sy, 4))
        path.append(q)
    for a in samp["zig"]["actions"]:
        if a["id"] == "a00":
            continue
        q = {k: v for k, v in a.items() if k != "end"}
        q["id"] = "E" + a["id"]
        q["start"] = ren(a["start"])
        actions.append(q)
    for s in samp["camera"]["segments"]:
        q = copy.deepcopy(s)
        if "id" in q:
            q["id"] = "E" + q["id"]
        if "start" in q:
            q["start"] = ren(q["start"])
        key = "samples" if q["kind"] == "move" else "drift"
        for row in q[key]:
            row[1] = round(row[1] + sx, 4)  # 不留浮点尾数：平移自测按采样值逐个比对
            row[2] = round(row[2] + sy, 4)
        if q["kind"] == "hold" and q.get("id") == "Ec00":
            continue  # D20 拉远的落点就是样片 c00 的 F0，接在那段运动后面的停留段已经有了
        segs.append(q)
    for s in samp["sfx"]:
        sfx.append(dict(s, id="E" + s["id"], at=ren(s["at"])))
    return 0


def swap_time(mv, x_from, x_to):
    """A02：镜头 F_O → F_A1 平移时，开头站位的小炸出右缘、开场页站位的小炸进左缘之间的那一帧（制作卡 1.1 节 J3）。"""
    body = 150  # 小炸身体左右半宽（画布像素，500 高）
    t0, dur = mv["t0"], mv["t1"] - mv["t0"]
    la, lb = math.log(mv["src"]["s"]), math.log(mv["dst"]["s"])

    def half_at(i):  # 取景半宽跟缩放走（起点、终点缩放不同时也对）
        return 1920 / 2 / math.exp(la + (lb - la) * smooth(i / (dur * FPS)))
    best = None
    for i in range(int(dur * FPS) + 1):
        t = t0 + i / FPS
        half = half_at(i)
        cx = mv["src"]["x"] + (mv["dst"]["x"] - mv["src"]["x"]) * smooth(i / (dur * FPS))
        gone = x_from - body > cx + half  # 开头那个整个人在右缘外
        hidden = x_to + body < cx - half  # 开场页那个整个人还在左缘外
        if gone and hidden:
            best = t
            break
    if best is None:
        # 没有两边都在画外的帧：取两边露出最少的一帧
        def cost(i):
            cx = mv["src"]["x"] + (mv["dst"]["x"] - mv["src"]["x"]) * smooth(i / (dur * FPS))
            return max(0, cx + half_at(i) - (x_from - body)) + max(0, (x_to + body) - (cx - half_at(i)))
        i = min(range(int(dur * FPS) + 1), key=cost)
        best = t0 + i / FPS
    return round(math.ceil(best * FPS - 1e-6) / FPS, 4)
