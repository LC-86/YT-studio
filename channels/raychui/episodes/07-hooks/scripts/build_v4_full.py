"""第 7 期 v4 整片数据（不含片尾）：data-v4-pre/。制作卡 /Volumes/MySSD/80-Runtime/plans/YT-studio/2026-12-10-ep07-design/card-full.md §1。

    RAYCHUI_MEDIA_ROOT=… python3 -I scripts/build_v4_full.py

各章在 v4_o / v4_c1 / v4_c2 / v4_c3（样段 A）/ v4_c4 / v4_c5（样段 B）/ v4_c6 / v4_c7 / v4_c8 / v4_end；
样段两章原样并入，只由 C2、C4 给它们的上下文站加入场轨道（enter）。拼完检查镜头、路线、动作首尾相接、无缝无叠。
之后 `npm run outro` 接片尾输出 data-v4/。
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import v4lib  # noqa: E402
from v4lib import EP, NARR, camera, canvas, sfx_list, words, write, zig  # noqa: E402
from v4_o import o  # noqa: E402
from v4_c1 import c1  # noqa: E402
from v4_c2 import c2  # noqa: E402
from v4_c3 import c3  # noqa: E402
from v4_c4 import c4  # noqa: E402
from v4_c5 import c5  # noqa: E402
from v4_c6 import c6  # noqa: E402
from v4_c7 import c7  # noqa: E402
from v4_c8 import c8  # noqa: E402
from v4_end import end  # noqa: E402

DUR = 642.85


SAMPLES = [(147.80, 209.80), (280.30, 381.90)]  # 样段原样，不动
PLANE_SEG = (604.90, 609.30)                   # 纸飞机段镜头在 v4_end 里单独排


def ease_cubic(p):
    return 4 * p ** 3 if p < 0.5 else 1 - (-2 * p + 2) ** 3 / 2


def trap(u, q):
    """梯形速度进度：前 q 加速、后 q 减速、中间匀速；u、返回值都在 0–1。"""
    v = 1 / (1 - q)
    if u < q:
        return 0.5 * v * u * u / q
    if u > 1 - q:
        return 1 - 0.5 * v * (1 - u) ** 2 / q
    return 0.5 * v * q + v * (u - q)


def prog(u, lam):
    """lam=0 是卡上的 cubic；0<lam≤1 换成梯形速度，lam 越大加速段越短（q = 0.5 − 0.45·lam）；
    1<lam≤2 是退路：cubic 和匀速按 (lam−1) 混合（起止有速度跳变，只在梯形挡不住出画时用）。"""
    if lam == 0:
        return ease_cubic(u)
    if lam <= 1:
        return trap(u, 0.5 - 0.45 * lam)
    w = lam - 1
    return (1 - w) * ease_cubic(u) + w * u


def zig_at(path, t):
    if t <= path[0][0]:
        return path[0][1:3]
    for a, b in zip(path, path[1:]):
        if t <= b[0]:
            u = (t - a[0]) / (b[0] - a[0])
            return a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u
    return path[-1][1:3]


def fit_walks(cam, path, lead=25, trail=100):
    """镜头 cubic 移动、小炸匀速走，中途会错开（小炸出画）。每段 cubic 移动找最小的 λ，
    把进度曲线换成梯形速度（λ 越大匀速段越长、首尾速度仍为 0），按 0.05 秒采成 linear 关键帧，直到小炸身体框
    （脚底 x±100、y −300…+10）一直在取景里。走路时实际脚底比直线插值最多落后约 72，
    所以身后一侧留 trail=100、前面一侧留 lead=25。不需要改的段保持卡上的 cubic 原样
    （样段里只有 B 328.80→333.40 这一段会被改）。"""

    def over(a, b, lam):
        """按留白算的最大越界量（≤0 表示留白也够）。"""
        worst = -1e9
        for k in range(1, int((b[0] - a[0]) * 60)):
            t = a[0] + k / 60
            u = k / 60 / (b[0] - a[0])
            p = prog(u, lam)
            x, y, sc = (a[j] + (b[j] - a[j]) * p for j in (1, 2, 3))
            zx, zy = zig_at(path, t)
            dx = zig_at(path, t + 0.05)[0] - zig_at(path, t - 0.05)[0]
            ml = trail if dx > 0.5 else lead          # 往右走时身后是左边
            mr = trail if dx < -0.5 else lead
            hw, hh = 960 / sc, 540 / sc
            worst = max(worst, (x - hw) - (zx - 100 - ml), (zx + 100 + mr) - (x + hw),
                        (y - hh) - (zy - 300 - lead), (zy + 10 + lead) - (y + hh))
        return worst

    def bad(a, b, lam):
        return over(a, b, lam) > 0

    out = [cam[0]]
    for a, b in zip(cam, cam[1:]):
        moving = b[1:4] != a[1:4] and len(b) > 4 and b[4] == "cubic"
        if not moving or (a[0] < PLANE_SEG[1] and b[0] > PLANE_SEG[0]) or not bad(a, b, 0):
            out.append(b)
            continue
        # 小炸常比镜头早 0.2 秒起步：前一段是停住时，允许镜头最多提前 0.3 秒起步
        can_shift = len(out) >= 2 and out[-2][1:4] == a[1:4]
        found = None
        for shift in ([0, 0.1, 0.2, 0.3] if can_shift else [0]):
            a2 = (round(a[0] - shift, 3),) + tuple(a[1:4])
            if can_shift and a2[0] <= out[-2][0]:
                break
            lam = next((l / 20 for l in range(0 if shift else 1, 41) if not bad(a2, b, l / 20)), None)
            if lam is not None:
                found = (shift, lam, a2)
                break
        if found is None:
            # 留白给不满时取越界最小的一组；只要不超过前侧留白（身体框本身仍在画里）就接受，交给入画检查复核
            cands = [(over((round(a[0] - sh, 3),) + tuple(a[1:4]), b, l / 20), sh, l / 20)
                     for sh in ([0, 0.1, 0.2, 0.3] if can_shift else [0]) for l in range(41)
                     if not can_shift or round(a[0] - sh, 3) > out[-2][0]]
            ov, sh, lam = min(cands)
            if ov > lead:
                sys.exit(f"镜头 {a[0]}–{b[0]}：提前起步、改成匀速也挡不住小炸出画（最少越界 {ov:.0f}）")
            found = (sh, lam, (round(a[0] - sh, 3),) + tuple(a[1:4]))
            print(f"  镜头 {a[0]}–{b[0]}：留白只剩 {lead - ov:.0f}")
        shift, lam, a = found
        out[-1] = a
        n = max(2, round((b[0] - a[0]) / 0.05))
        for i in range(1, n):
            u = i / n
            p = prog(u, lam)
            out.append((round(a[0] + (b[0] - a[0]) * u, 3), *(round(a[j] + (b[j] - a[j]) * p, 4 if j == 3 else 0) for j in (1, 2, 3)), "linear"))
        out.append(b[:4] + ("linear",))
        print(f"  镜头 {a[0]}–{b[0]}：提前 {shift} 秒、λ={lam}")
    return out

SAFE_TRACKS = {"opacity", "translateX", "translateY"}
ALL_TRACKS = ("opacity", "translateX", "translateY", "scale", "rotate", "wipe")


def group_same(st):
    """同一站里同一时刻、同样入场（只有淡入/位移，show、z 也相同）的几个顶层元素并成一组一起出：
    画面不变，事件密度少算几个（主编定的方案 A）。"""
    d = st.d
    seen = {}
    for e in d["elements"]:
        tr = {k: e[k] for k in ALL_TRACKS if isinstance(e.get(k), dict)}
        if not tr or not set(tr) <= SAFE_TRACKS:
            continue
        key = json.dumps([tr, e.get("show"), e.get("z")], sort_keys=True)
        seen.setdefault(key, []).append(e)
    for key, es in seen.items():
        if len(es) < 2:
            continue
        tr, show, z = json.loads(key)
        g = {"type": "group", "id": "+".join(e["id"] for e in es), "x": 0, "y": 0,
             "width": d["region"]["width"], "height": d["region"]["height"], "children": [], **tr}
        if show is not None:
            g["show"] = show
        if z is not None:
            g["z"] = z
        i = d["elements"].index(es[0])
        for e in es:
            for k in list(tr) + ["show", "z"]:
                e.pop(k, None)
            d["elements"].remove(e)
            g["children"].append(e)
        d["elements"].insert(i, g)
        print(f"  并组：{g['id']}")


def lift_sample_b(cam5):
    """只动整片：C4 尾的镜头上提了 LIFT_B（字幕挡插线板），样段 B 开头停在 (13600, 4733) 的镜头跟着提；
    283.40–288.60 斜走到 (11560, 6633) 的关键帧按各自的进度 (y − 4733) / 1900 把上提收回，到 288.60 回到样段原样。"""
    from v4_c4 import LIFT_B
    out = []
    for k in cam5:
        t, x, y = k[0], k[1], k[2]
        if t <= 283.40 + 1e-6:
            dy = LIFT_B
        elif t < 288.60 - 1e-6:
            dy = LIFT_B * (1 - (y - 4733) / (6633 - 4733))
        else:
            dy = 0
        out.append((t, x, round(y + dy, 2), *k[3:]))
    return out


def lead_y(cam, t0, t1, t_y):
    """一次镜头移动里让上下方向先到位：t0–t1 之间的关键帧 x、缩放不动，y 改成 t0–t_y 内 cubic 走完。
    用在 C4 尾 263.60–268.00：三行字幕 264.43 出来时速查台还在画面下沿，y 先提上去，字幕不压台子。"""
    k0 = next(k for k in cam if abs(k[0] - t0) < 1e-6)
    k1 = next(k for k in cam if abs(k[0] - t1) < 1e-6)
    out = []
    for k in cam:
        if t0 < k[0] < t1:
            u = min(1.0, (k[0] - t0) / (t_y - t0))
            k = (k[0], k[1], round(k0[2] + (k1[2] - k0[2]) * ease_cubic(u), 2), *k[3:])
        out.append(k)
    return out


def stitch(name, parts, tkey=0):
    out = []
    for p in parts:
        for k in p:
            if out and abs(k[tkey] - out[-1][tkey]) < 1e-6:
                if k[1:4] != out[-1][1:4]:
                    sys.exit(f"{name}：{k[tkey]} 秒处前后两段位置不同 {out[-1]} / {k}")
                continue
            if out and k[tkey] < out[-1][tkey]:
                sys.exit(f"{name}：时间倒序 {out[-1]} → {k}")
            out.append(k)
    return out


def main():
    v4lib.set_off(0)
    st_o, cam_o, path_o, act_o, sfx_o = o()
    st1, cam1, path1, act1, sfx1 = c1()
    st2, cam2, path2, act2, sfx2, enter_a = c2()
    st3, cam3, path3, act3, sfx3 = c3(enter_a)
    st4, cam4, path4, act4, sfx4, enter_b = c4()
    st5, cam5, path5, act5, sfx5 = c5(enter_b)
    st6, cam6, path6, act6, sfx6 = c6()
    st7, cam7, path7, act7, sfx7 = c7()
    st8, cam8, path8, act8, sfx8 = c8()
    ste, came, pathe, acte, sfxe, holds, items = end(st_o)

    cam5 = lift_sample_b(cam5)
    cam = stitch("镜头", [cam_o, cam1, cam2, cam3, cam4, cam5, cam6, cam7, cam8, came])
    path = stitch("路线", [path_o, path1, path2, path3, path4, path5, path6, path7, path8, pathe])
    cam = fit_walks(cam, path)
    cam = lead_y(cam, 263.60, 268.00, 265.20)
    acts = [a for g in (act_o, act1, act2, act3, act4, act5, act6, act7, act8, acte) for a in g]
    for a, b in zip(acts, acts[1:]):
        if abs(a[1] - b[0]) > 1e-6:
            sys.exit(f"动作没有首尾相接：{a} → {b}")
    if acts[0][0] != 0 or abs(acts[-1][1] - DUR) > 1e-6:
        sys.exit(f"动作没有铺满 0–{DUR}：{acts[0]} … {acts[-1]}")
    sfx = sorted(sfx_o + sfx1 + sfx2 + sfx3 + sfx4 + sfx5 + sfx6 + sfx7 + sfx8 + sfxe, key=lambda s: s[1])
    z = zig(path, acts)
    z["holds"] = holds
    z["source"]["items"] = items
    route = {"version": 1, "duration": DUR, "frame": {"width": 1920, "height": 1080}, "camera": camera(cam), "zig": z,
             "audio": [{"src": NARR, "at": 0, "from": 0, "end": 640.78}], "sfx": sfx_list(sfx)}
    stations = st_o + st1 + st2 + st3 + st4 + st5 + st6 + st7 + st8 + ste
    for st in st_o + st1 + st2 + st4 + st6 + st7 + st8 + ste:  # 样段两章（st3、st5）不动
        group_same(st)
    write("data-v4-pre", canvas(stations), route, words(1, 218), out=EP / "data-v4-pre")
    print(f"站点 {len(stations)}、镜头关键帧 {len(cam)}、路线关键帧 {len(path)}、动作 {len(acts)}、音效 {len(sfx)}")


main()
