"""卡 09e：取景修正——字幕胶带下不压站点内容（硬规则 7），跟拍走路、纸飞机时小炸和飞机不碰画面边（K7）。

只改镜头（停住时的取景、移动时的路线）和纸飞机的航线形状，不改口播、字幕、动作时刻和站点内容；E 段（P18–P22）原样。

- 停住的取景：`HOLD` 按「哪一拍的移动落到这里」逐次改（同一个站点不同次停住，页面上的东西不一样，要的抬高也不一样）。
  只往上抬画面里的内容（镜头 y 加大），或换成 ×1.14（小炸 570 像素，分镜自查的下限）腾出高度；抬多少由 v6 成片
  逐帧量出的「胶带顶边以下还压着多少内容」定，余量 12 画面像素。
- 跟拍走路：镜头锁着小炸走（`follow_walk_samples`）。小炸在画面里的位置从起点那次停住平滑过渡到终点那次停住，
  镜头比第一步早 0.25 秒柔和起步（起步那一刻镜头只挪了约 15 画布像素）、比到站晚 0.25 秒停稳。原来用 smoothstep
  从起点取景直接插到终点取景，镜头起步慢、小炸先走出画面右边（v6 碰边 333 帧）。
- 纸飞机：镜头带着飞机走（`flight`）。镜头路线按次给 x、y 各自的起止（占航程的比例，smootherstep）、中途上下绕开
  一段（D，画布像素，sin² 鼓包）和中途缩放（m 倍），让字幕在时镜头底边那条带子从站点之间的空当里过；飞机的位置 =
  镜头位置 + 飞机在画面里的位置（从起飞那次停住平滑过渡到落地那次停住，再加一个小拱），所以飞机整架一直在画内。
"""
from __future__ import annotations

import math

FPS = 60


def r3(v):
    return round(float(v) + 0.0, 3)


def smooth(p):
    p = max(0.0, min(1.0, p))
    return p * p * (3 - 2 * p)


def _rc_smoothed_ramp(t, a, b, h):
    """线性斜坡 r(t)（a 之前 0、b 之后 1、中间线性）和升余弦核（半宽 h）卷积后在 t 的值。数值积分，够用。"""
    if h <= 0:
        return 0.0 if t <= a else 1.0 if t >= b else (t - a) / (b - a)
    n = 48
    acc = 0.0
    wsum = 0.0
    for i in range(n + 1):
        u = -h + 2 * h * i / n
        w = 1 + math.cos(math.pi * u / h)
        if i in (0, n):
            w *= 0.5
        x = t - u
        r = 0.0 if x <= a else 1.0 if x >= b else (x - a) / (b - a)
        acc += w * r
        wsum += w
    return acc / wsum


def follow_walk_samples(src, dst, z0, z1, walk_dur, pre=0.25, post=0.25):
    """跟走：镜头锁着小炸走。时间相对镜头这一段的起点（= 第一步前 pre 秒）。

    src、dst：(x, y, scale) 起点、终点取景；z0、z1：小炸走路起点、终点的 x（画布）；走路在 [pre, pre + walk_dur] 匀速。
    镜头 x = 平滑后的小炸 x − 偏移；偏移从 z0 − src.x 平滑过渡到 z1 − dst.x；y、缩放 smoothstep。"""
    h = min(pre, post) if post > 0 else min(pre, 0.1)
    dur = walk_dur + pre + post
    n = max(2, int(round(dur * FPS)))
    o0, o1 = z0 - src[0], z1 - dst[0]
    la, lb = math.log(src[2]), math.log(dst[2])
    out = []
    for i in range(n + 1):
        t = dur * i / n
        q = _rc_smoothed_ramp(t, pre, pre + walk_dur, h)
        zx = z0 + (z1 - z0) * q
        p = smooth((t - pre) / walk_dur) if walk_dur > 0 else 1.0
        ps = smooth(t / dur)
        x = zx - (o0 + (o1 - o0) * p)
        if i == 0:
            x = src[0]
        if i == n:
            x = dst[0]
        y = src[1] + (dst[1] - src[1]) * ps
        s = math.exp(la + (lb - la) * ps)
        row = [r3(t), round(x, 2), round(y, 2), round(s, 5)]
        if i:
            row.append("linear")
        out.append(row)
    return out


FOLLOW_PRE = 0.25

# 停住的取景按次改：键是「落到这次停住的那次移动」的节拍号，值是新的 (x, y, 缩放)。没列的照制作卡 4.1 节。
# 由 v6 成片逐帧量出的胶带位置和站点内容（每 15 帧一张蒙版）搜出来：胶带下（含 8 像素余量）不压内容、小炸离边 30 像素、
# 飞机离边 12 像素、内容不新出画（顶边留 12 像素）；×1.14 是分镜自查的下限。A、I2、N06 按收拢后的内容算。
HOLD = {
    "A02": (4020, 3165.2, 1.14),  # v6 4020,3145 ×1.14
    "A12": (5216, 3145, 1.14),  # v6 5230,3145 ×1.2
    "B07": (2480, 2140, 1.2),  # 同 v6；1:20.2 的压字幕改由 B1-cyan 横向滑入解决（见 SLIDE_SIDEWAYS）
    "B11": (4100, 2143.3, 1.2),  # v6 4080,2140 ×1.2
    "B16": (5173.9, 3145, 1.14),  # v6 5230,3145 ×1.2
    "D04": (4101.1, 4690, 1.14),  # v6 4080,4690 ×1.2
    "D09": (2480, 4697, 1.14),  # v6 2480,4690 ×1.2
    "D13": (880, 4707.5, 1.14),  # v6 880,4690 ×1.2
    "D17": (4040, 3165.2, 1.14),  # v6 4020,3145 ×1.14；右移 20：落地后飞机在 Zig 脚下伸出右边（实测 −6 像素）
    "F02": (5680, 4725.1, 1.14),  # v6 5680,4690 ×1.2
    "F07": (7280, 4714.6, 1.14),  # v6 7280,4690 ×1.2
    "F10": (8893.7, 4690, 1.17),  # v6 8880,4690 ×1.17
    "G01": (5173.9, 3145, 1.14),  # v6 5230,3145 ×1.2
    "G04": (7760, 3140, 1.14),  # v6 7760,3140 ×1.2
    "G07": (9360, 3171.6, 1.14),  # v6 9360,3140 ×1.2
    "G13": (10944, 3168.1, 1.14),  # v6 10960,3140 ×1.2；x 左移 16：MediAI 卡右边的空纸 6:43–6:51 占 41%（留白检查上限 40%），内容右移 18 像素到 39%；再多 H02 起飞时飞机贴右框
    "H02": (7760, 3140, 1.14),  # v6 7760,3140 ×1.2
    "H05": (8920, 1120, 1.2),  # v6 8880,1040 ×1.2；x 右移 48 像素让落地的飞机不出右框，y 下移让内容上移填中间右上的空纸（不然空 43% 停 6.5 秒）
    "H08": (8880, 2164.6, 1.14),  # v6 8880,2140 ×1.2
    "I05": (7280, 2181.1, 1.14),  # v6 7280,2140 ×1.2
    "I12": (5686.7, 2140, 1.2),  # v6 5680,2140 ×1.2
    "J01": (8880, 2140, 1.14),  # v6 8880,2140 ×1.2
    "J03": (7280, 1040, 1.14),  # v6 7280,1040 ×1.2
    "J06": (5680, 1082.1, 1.14),  # v6 5680,1040 ×1.2
    "J12": (8920, 1120, 1.2),  # 同 H05（同一个落点 9430,1370）
    "J15": (10480, 1040, 1.14),  # v6 10480,1040 ×1.2
    "J18": (10480, 2171.6, 1.14),  # v6 10480,2140 ×1.2
    "K01": (8880, 2140, 1.14),  # v6 8880,2140 ×1.2
    "K03": (5173.9, 3145, 1.14),  # v6 5230,3145 ×1.2
    "K05": (4020, 3165.2, 1.14),  # v6 4020,3145 ×1.14
    "K09": (5230, 3176.6, 1.14),  # v6 5230,3145 ×1.2
    "L03": (2583.3, 3145, 1.2),  # v6 2570,3145 ×1.2
    "L09": (2650, 3145, 1.2),  # v6 2570,3145 ×1.2
    "M01": (5680, 2171.6, 1.14),  # v6 5680,2140 ×1.2
    "M06": (5166.8, 3152, 1.14),  # v6 5230,3145 ×1.2
    "M09": (4080, 5790, 1.14),  # v6 4080,5790 ×1.2
    "N01": (5173.9, 3145, 1.14),  # v6 5230,3145 ×1.2
    "N04": (7760, 3140, 1.14),  # v6 7760,3140 ×1.2
    "N05": (5680, 1082.1, 1.14),  # v6 5680,1040 ×1.2
    "N06": (5173.9, 3160, 1.14),  # v6 5230,3145 ×1.2
    "N10": (2501.1, 2157.5, 1.14),  # v6 2480,2140 ×1.2
    "N11": (4080, 3165.2, 1.14),  # v6 4020,3145 ×1.14；右移 60：Zig 落在 4650，飞机伸出右边（实测 −51 像素）
}


# 提前起步的「经」移动：键是移动的节拍号，值是 (提前秒数, 镜头 y 中途的 sin² 鼓包画布像素)；时长、起止取景不变。
# L09：12:10.58 三行字幕和这次移动同时出现，起点那次停住（L08，×1.2）开场页 A 底下的红虚线和垫纸铅笔压在三行胶带里，
# A 整页在 ×1.14 下也放不进胶带上方；v7 试渲 12:10.60–12:11.10 压住 0.5 秒，镜头推回 L09 时铅笔又从胶带右端
# 经过（12:11.72–12:11.90）。提前 0.6 秒起步（口播 "…under any name." 最后一个词上），字幕出来时镜头已经拉开；
# 中途镜头往下让 180（画面内容上移，拉到最远 ×0.8 时约 144 画面像素），推回时铅笔从胶带上方过去。
# 不用「平移先走完」：拉到最远那一刻的取景就包不住起点取景的 85%，硬规则 2 会把这次移动改判成平移、要求小炸跟着走。
# 按 v7 对照片的内容蒙版模拟：胶带下最多 316 像素（0.13%，门槛 0.5%），起点取景被包住 88%（同原路线）。
MOVE_LEAD = {"L09": (0.6, 180.0)}


def hold_framing(beat, dst):
    return HOLD.get(beat, dst)


def ss5(p):
    """smootherstep：两头速度、加速度都为 0（短距离快移时观感检查的「偏离平滑曲线」不超）。"""
    p = max(0.0, min(1.0, p))
    return p * p * p * (p * (6 * p - 15) + 10)


# 纸飞机航段的镜头参数，键是起飞那一拍：(ax, bx, ay, by, D, m)。x 在航程比例 [ax, bx] 里走完，y 在 [ay, by]；
# D 是中途镜头 y 额外绕开多少画布像素（正数往下），m 是中途缩放倍数。没列的照直线 smootherstep。
# 按 v6 逐帧量出的字幕胶带位置和站点内容的占位（16 像素格、每秒一张）逐段搜出来：先保证观感检查（不急拐、偏离平滑曲线
# ≤ 18 像素、最快 4500 画面像素/秒，偏离 >7.5 像素的帧尽量少，全片 p95/p99 才压得住），再让胶带下压内容连续的帧最少。
# m < 1 是飞行途中略拉远（G01、H05、N05、N06），让跨行时内容从胶带下穿过得更快。跨行（上下）的航段在字幕一直在时，内容必然从
# 胶带下穿过，只能压短（见制作记录第 16 节）。
FLIGHT = {
    "B01": (0.0, 1.0, 0.5, 1.0, 300, 1.0),
    "B16": (0.0, 0.6, 0.15, 0.55, 0, 1.1),
    "D04": (0.1, 1.0, 0.0, 0.7, 0, 1.0),
    "D17": (0.2, 0.9, 0.25, 0.75, 0, 1.0),
    "G01": (0.2, 1.0, 0.55, 0.95, 600, 0.7),
    "H02": (0.2, 1.0, 0.15, 1.0, 600, 1.0),
    "H05": (0.2, 0.7, 0.3, 0.9, 600, 0.7),
    "J03": (0.0, 0.7, 0.1, 0.7, 300, 1.1),
    "J18": (0.1, 0.6, 0.45, 0.95, 0, 1.1),
    "K03": (0.0, 1.0, 0.0, 0.5, 0, 1.0),
    "M01": (0.0, 1.0, 0.15, 1.0, 300, 1.0),
    "M06": (0.1, 0.6, 0.15, 0.55, 0, 1.1),
    "M09": (0.1, 0.8, 0.2, 0.8, 0, 1.1),
    "N01": (0.0, 0.6, 0.15, 0.75, 0, 1.1),
    "N05": (0.2, 0.9, 0.4, 0.9, 300, 0.7),
    "N06": (0.2, 0.6, 0.2, 0.6, 0, 0.8),
    "N10": (0.0, 0.6, 0.0, 1.0, 0, 1.0),
    "N11": (0.0, 1.0, 0.05, 0.75, 300, 1.0),
}
PLAIN = (0.0, 1.0, 0.0, 1.0, 0.0, 1.0)
ANG_RAMP = 0.25  # 俯仰角两头的缓动段，占航程的比例
ANG_DX0 = 40.0  # 算俯仰角时 0.2 秒水平位移的下限（画布像素）
ANG_SMOOTH = 6  # 俯仰角平滑窗：前后各 6 个点（每点 2 帧，共约 ±0.2 秒）


def flight_cam(src, dst, u, prm):
    ax, bx, ay, by, d, m = prm
    px = ss5((u - ax) / (bx - ax))
    py = ss5((u - ay) / (by - ay))
    lo, hi = min(ax, ay), max(bx, by)
    w = max(0.0, min(1.0, (u - lo) / (hi - lo)))
    bump = math.sin(math.pi * w) ** 2
    ls = math.log(src[2]) + (math.log(dst[2]) - math.log(src[2])) * ss5(w) + math.log(m) * bump
    return (src[0] + (dst[0] - src[0]) * px, src[1] + (dst[1] - src[1]) * py + d * bump, math.exp(ls))


def flight(beat, src, dst, p0, p1, dur, hop=None):
    """返回 (镜头采样, 飞机路径)。时间相对离地时刻；镜头每帧一个采样，飞机每 2 帧一个点 (t, x, y, 俯仰角)。

    飞机在画面里的位置从 (p0 − src)·s 过渡到 (p1 − dst)·s（smootherstep），再往上拱 hop 画面像素（sin(π·ss5)）。"""
    prm = FLIGHT.get(beat, PLAIN)
    dist = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    if hop is None:
        hop = min(140.0, 0.05 * dist)  # 画面像素
    o0 = ((p0[0] - src[0]) * src[2], (p0[1] - src[1]) * src[2])
    o1 = ((p1[0] - dst[0]) * dst[2], (p1[1] - dst[1]) * dst[2])
    n = max(2, int(round(dur * FPS)))
    cams, pts = [], []
    for i in range(n + 1):
        u = i / n
        cx, cy, cs = flight_cam(src, dst, u, prm)
        if i == 0:
            cx, cy, cs = src
        if i == n:
            cx, cy, cs = dst
        row = [r3(dur * u), round(cx, 2), round(cy, 2), round(cs, 5)]
        if i:
            row.append("linear")
        cams.append(row)
        q = ss5(u)
        fx = o0[0] + (o1[0] - o0[0]) * q
        fy = o0[1] + (o1[1] - o0[1]) * q - hop * math.sin(math.pi * q)
        pts.append((dur * u, cx + fx / cs, cy + fy / cs))
    pts[0] = (0.0, p0[0], p0[1])
    pts[-1] = (dur, p1[0], p1[1])
    idx = list(range(2, n + 1, 2)) if n % 2 == 0 else list(range(2, n, 2)) + [n]
    raw = []
    for i in idx:
        j = max(0, i - 6)
        k = min(n, i + 6)
        dx, dy = pts[k][1] - pts[j][1], pts[k][2] - pts[j][2]
        # 水平位移取绝对值、且不小于 ANG_DX0：起飞和落地前后飞机在画布上近乎原地上下拱一下（镜头带着走），水平几乎不动，
        # 原来按方向算角度会在 ±90° 两头来回翻、夹成 ±12°，拱顶那两帧从 −12° 翻到 +12°（v6 / v7 试渲的 7:00、7:12、
        # 8:46、10:01、13:09、13:25、13:39、13:41）。现在慢慢上下漂只给小倾角，正常巡航（0.2 秒几百像素）不受影响。
        raw.append(max(-12.0, min(12.0, math.degrees(math.atan2(dy, max(abs(dx), ANG_DX0))) * 0.35)))
    out = []
    for m, i in enumerate(idx):
        t, x, y = pts[i]
        # 再做一次三角窗平滑（前后各 ANG_SMOOTH 个点），拱顶上下换向时角度不再两帧内拐弯
        acc = wsum = 0.0
        for d in range(-ANG_SMOOTH, ANG_SMOOTH + 1):
            w = ANG_SMOOTH + 1 - abs(d)
            acc += w * raw[min(len(raw) - 1, max(0, m + d))]
            wsum += w
        # 两头各 ANG_RAMP 的航程里俯仰角从 0 缓到位、再缓回 0：v7 试渲时落地那一帧角度从 ±12° 一下归零（人和飞机一起
        # 被转了一下），镜头这时已经停稳，规则 1 判成画面突变（3:40.50、7:12.87、9:32.33、12:54.53）
        u = t / dur
        ang = acc / wsum * ss5(min(1.0, u / ANG_RAMP)) * ss5(min(1.0, (1.0 - u) / ANG_RAMP)) if i < n else 0.0
        out.append((r3(t), round(x, 1), round(y, 1), round(ang, 2)))
    return cams, out


# ---------------------------------------------------------------- 开场页 A 整体收小

# 开场页 A 的纸面（牛皮纸垫、网页、铅笔、星）铺到画面 800–867 像素，三行字幕胶带顶边约 790，F_A1 已是 ×1.14 的下限、
# 上面又只剩 60 像素，单靠抬镜头不够。纸面整体以网页顶边中点为锚缩到 0.92，镜头再抬 23 画面像素（HOLD 里 F_A1 那几次）。
# E 段（P18–P22）要和样片 v9 一样，所以 D20 那个 FAILS 章拍下的一瞬（P17:fails）纸面弹回原大，E 段后 A 在画外时
# （P28:three，G01 刚起飞、镜头还在第 4 行）再收回去。新加的轨道从元素原有的第一次动画开始，观感检查不多算画面事件；
# 分镜 D20、G01 各登记了这两下（verify 对得上）。
A_FIT_K = 0.92
A_FIT_ANCHOR = (844.0, 96.5)  # 站点坐标：网页（A-generic）顶边中点
A_FIT_IDS = ("A-backing", "A-generic", "A-generic-c1", "A-backing-pencil-shadow", "A-backing-pencil", "A-backing-star")
A_FIT_BACK = ("P17:fails", 0.25)  # 弹回原大
A_FIT_AGAIN = "P28:three"  # 再收回去（画外：G01 刚起飞，镜头还在第 4 行）
A_REVEAL_DY = -110  # 网页登场改成从上往下落（原来从下往上滑，滑过字幕胶带）


def _png_size(path):
    with open(path, "rb") as f:
        head = f.read(24)
    return int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")


def _switch(v_fit, v_orig):
    from build09_common import ex
    t_back, d = A_FIT_BACK
    return [{"t": t_back, "v": v_fit}, {"t": ex(t_back, d), "v": v_orig, "ease": "cubic"},
            {"t": A_FIT_AGAIN, "v": v_orig}, {"t": ex(A_FIT_AGAIN, 0.02), "v": v_fit}]


def fit_station_a(layout, media):
    st = next(s for s in layout["stations"] if s["id"] == "A")
    k, (px, py) = A_FIT_K, A_FIT_ANCHOR
    done = []
    for el in st["elements"]:
        if el.get("id") not in A_FIT_IDS:
            continue
        w = el["width"]
        h = el.get("height")
        if h is None:
            iw, ih = _png_size(media / el["src"])
            h = w * ih / iw
        cx, cy = el["x"] + w / 2, el["y"] + h / 2
        dx, dy = round((px + (cx - px) * k) - cx, 2), round((py + (cy - py) * k) - cy, 2)
        first = min((tr["keys"][0]["t"] for tr in (el.get(n) for n in ("opacity", "scale", "translateY")) if isinstance(tr, dict)),
                    key=lambda e: _tsec(e))
        if isinstance(el.get("scale"), dict):
            el["scale"]["keys"] = [dict(kk, v=round(kk["v"] * k, 5)) for kk in el["scale"]["keys"]] + _switch(k, 1)
        else:
            el["scale"] = {"keys": [{"t": first, "v": k}] + _switch(k, 1)}
        el["translateX"] = {"keys": [{"t": first, "v": dx}] + _switch(dx, 0)}
        if isinstance(el.get("translateY"), dict):
            k0, k1 = el["translateY"]["keys"]
            el["translateY"] = {"keys": [dict(k0, v=dy + A_REVEAL_DY), dict(k1, v=dy)] + _switch(dy, 0)}
        else:
            el["translateY"] = {"keys": [{"t": first, "v": dy}] + _switch(dy, 0)}
        done.append(el["id"])
    assert sorted(done) == sorted(A_FIT_IDS), done
    return done


def _tsec(expr):
    from build09_common import tsec
    return tsec(expr)


# ---------------------------------------------------------------- 站点内容收拢（只在 E 段以外出现的站点）

# 这几个站点的内容从画面顶上一直铺到 840 像素，三行字幕胶带顶边约 790，抬镜头会顶出画面上边。整组内容以顶边中点为锚
# 收小（静态，不加动画），镜头再按 HOLD 抬到顶边留约 20 像素。只收 E 段里看不到的站点和元素（I2 整站；中心右 N 段
# 那一列在 823 秒以后才出现）。从下往上滑进来的元素改成横着滑进来，不再滑过字幕胶带。
COMPACT = {
    "I2": dict(k=0.93, anchor=(575.0, 0.0), ids=None),
    "CR": dict(k=0.94, anchor=(775.0, 10.0),
               ids=("N-title", "N-trio", "N-proc", "N-walls", "N-wall1", "N-wall2", "N-steal", "N-skill")),
}
# translateY 的滑动改成 translateX（画布像素）：从下往上滑入时会先从字幕胶带下经过，横着滑进来就不经过。
# B1-cyan：v6 在 1:20.23–1:20.43 从胶带下滑上来；B07 停住若为此把镜头抬高，卡片出场前画面中间会空 48%（留白检查不过）。
# F-phones 5:22.4、G-medai 6:42.6、H-prompt 7:01.0、J-dec 10:01.2、K-detect 11:21.8：v6 / 预览实测从胶带下滑上来；
# 方向按它在画面里的位置选，横移后整张仍在画内（K-detect 画面 x 994–1826、J-dec 25–1421 从右，F-phones 116–823、G-medai 116–960 从左）。
SLIDE_SIDEWAYS = {"N-skill": 100, "I-4q-notes": -260, "B1-cyan": -100,
                  "F-phones": -80, "G-medai": -80, "H-prompt": 60, "J-dec": 100, "K-detect": 60}


def compact_stations(layout):
    done = []
    for s in layout["stations"]:
        c = COMPACT.get(s["id"])
        if not c:
            continue
        ax, ay = c["anchor"]
        for el in s["elements"]:
            if c["ids"] is not None and el.get("id") not in c["ids"]:
                continue
            assert not isinstance(el.get("scale"), dict) and "rotate" not in el, el.get("id")
            el["scale"] = c["k"]
            el["style"] = dict(el.get("style") or {}, transformOrigin=f"{ax - el.get('x', 0):g}px {ay - el.get('y', 0):g}px")
            done.append(el.get("id"))
    for s in layout["stations"]:
        for el in s["elements"]:
            side = SLIDE_SIDEWAYS.get(el.get("id"))
            if side is None:
                continue
            ty = el.pop("translateY")["keys"]
            moving = [kk for kk in ty if kk["v"]]
            assert moving, el["id"]
            keys = [dict(kk, v=side if kk["v"] else 0) for kk in ty]
            if isinstance(el.get("translateX"), dict):
                keys = sorted(el["translateX"]["keys"] + keys, key=lambda kk: _tsec(kk["t"]))
            el["translateX"] = {"keys": keys}
            done.append(el["id"])
    return done
