"""第 08 步（#12，开头部分 P01–P05）第 3 版：在全片数据上重排开头 0–71.95 秒，并把回访 L 改停到新的停留点。

    python3 scripts/build12_opening.py            # 写 layout.json、route.json，打印自查
    python3 scripts/build12_opening.py --check    # 只自查，不写文件

输入是 #11 交付时的全片数据（Git 提交 02c1aa3），输出写回期目录；P06 起（71.95 秒以后）原样保留，只有：
- 回访 L（580.2 秒起）改停到开头的停留点（同一位置、同一取景），L 的四个占位块挪到第三页旁边；
- P10、P30 回访 c15 的位置和取景不变（开头最后一站仍停 c15、取景相同），它们的六个占位块挪到小炸右侧空处。
之后的修改直接改两份 JSON，不必再跑本脚本（再跑会从 02c1aa3 重来）。

第 2 版按《成片检查记录.md》返工（第 1 版的数据在媒体目录 opening-v1/data）：
- 当贴片用的卡（问 AI 的输入框、会议邀请、三张决定卡、回测卡、并行卡、季度日历）都换成撕边带投影的贴片，
  贴胶带、带转角、互相压叠（素材 assets/opening-v2/，由 make12_assets.py --v2 生成）；
- 每样内容都由小炸送到：标题便签和卡片由他“贴”上去（贴的动作开始后 0.3 秒落下，落点在手边），
  推一下摊开卡片、推开幻灯片露出记录，日历上的旗、箭头、逐日的勾从他的教鞭尖或笔尖画出来；
- 镜头跟着小炸：关键帧写成相对小炸（前后 0.3 秒平均位置）的偏移，走路时和他同速，不抢跑；
- 不再有远处自己出现的标题、长时间不动的定镜头；第三页右上角加 PAGE 3 页签，−19% 挨着 3,910。

第 3 版按第二次复查返工（第 2 版的数据在媒体目录 opening-v2/data）：
- 镜头：小炸走和做动作时跟，一样内容落定、口播在讲它时停住（36.6 秒以后按“停住—快跟”的镜头表写，
  小炸先在停住的画面里走，镜头再跟上，不抢在他前面）；日历一段 ALERT 落下后停到 65.1 秒；
- 两张问题便签和会议邀请改成贴在身后左边，他接着往右走，不再挡住刚贴上的字；P05 便签贴在会议室门上；
- 三张决定卡改成 FOR 在上、AGAINST 在下（素材 assets/opening-v3/），叠着时两个表头都露全；正反理由由模型写（present，不拿笔）；
- 逐日的勾一天一天画出来，报警之后其余的天继续打勾；41–72 秒的白卡下面垫一层深投影；
- 第三页标题和行名在讲数字时整块在画内（7.25–11.5、14.1–15.0、29.4–36.6）；P03 写 WHY 栏时站近一点，笔尖进栏；
- 去掉印着 GATE / STUDIO 的车票小件。

画面（画布像素，地面线 y=2050，小炸画出来约 325 高、手在脚底上方约 158）：
- A 第三页（P01–P03）：撕下来的季度复盘第 3 页（4700–5852 × 1335–2007），P02 倒回去问 AI 的输入框，P03 推开露出的记录。
- C 三项决定（P04）：问题便签（THEN 章）、会议邀请、三张正反理由卡，会议室的门。
- D 再问一次（P05）：问题便签（NEXT 章）、季度日历（旗、为什么要等、逐日检查和报警），回测卡、并行卡和 PROPOSED 章。
"""

import json
import math
import random
import subprocess
import sys
from pathlib import Path

EP = Path(__file__).resolve().parents[1]
EP_REL = "channels/raychui/episodes/01-page-three"
BASE_REV = "02c1aa3"
OUT_T = 71.95  # 开头部分到此为止（之后是 P06 原样）
L_T = 580.2  # 回访 L 从这一刻起重排

G = 2050
A = "episodes/01-page-three/assets/opening/"
A2 = "episodes/01-page-three/assets/opening-v2/"
A3V = "episodes/01-page-three/assets/opening-v3/"
V = "reference/v11/assets/"
REG = (380, 1265)  # page3 站点区域左上角

INK, NAVY, CORAL, RED, MUTED, GREEN = "#1A1A1A", "#1B2A4A", "#D97757", "#E03A2F", "#6B645C", "#3E7C59"


def base(name):
    out = subprocess.check_output(["git", "show", f"{BASE_REV}:{EP_REL}/{name}"], cwd=EP)
    return json.loads(out)


def r3(v):
    return round(v, 3)


# ======================================================================
# 动画轨道小工具
# ======================================================================
def fade(t, d=0.35, to=1.0):
    return {"keys": [{"t": r3(t), "v": 0}, {"t": r3(t + d), "v": to, "ease": "cubic"}]}


def wipe(t, d=0.6):
    return {"keys": [{"t": r3(t), "v": 0}, {"t": r3(t + d), "v": 1}]}


def draw(t, d=0.5):
    return {"keys": [{"t": r3(t), "v": 0}, {"t": r3(t + d), "v": 1}]}


def spring(t, frm, to, damping=12, stiffness=220, mass=0.45):
    return {"spring": {"start": r3(t), "damping": damping, "stiffness": stiffness, "mass": mass}, "from": frm, "to": to}


def show(t):
    return [{"from": r3(t)}]


def pop(t, s0=0.7):
    """贴上去：不透明度和缩放用同一个弹簧（v11 胶带、便签的写法）。"""
    return {"opacity": spring(t, 0, 1), "scale": spring(t, s0, 1), "show": show(t)}


def slam(t, rot):
    """盖章：0.12 秒从大到小压下。"""
    return {
        "opacity": {"keys": [{"t": r3(t), "v": 0}, {"t": r3(t + 0.1), "v": 0.95, "ease": "cubic"}]},
        "scale": {"keys": [{"t": r3(t), "v": 1.45}, {"t": r3(t + 0.14), "v": 1, "ease": "cubic"}]},
        "rotate": rot,
        "show": show(t),
    }


def land(t, dy=-40, rot0=-10, rot1=-2):
    """便签落下：v11 更新便签的写法。"""
    return {
        "opacity": {"keys": [{"t": r3(t), "v": 0}, {"t": r3(t + 0.3), "v": 1, "ease": "cubic"}]},
        "translateY": {"keys": [{"t": r3(t), "v": dy}, {"t": r3(t + 0.3), "v": 0, "ease": "cubic"}]},
        "rotate": {"keys": [{"t": r3(t), "v": rot0}, {"t": r3(t + 0.3), "v": rot1, "ease": "cubic"}]},
        "scale": {"keys": [{"t": r3(t), "v": 1.12}, {"t": r3(t + 0.3), "v": 1, "ease": "cubic"}]},
        "show": show(t),
    }


# ======================================================================
# 元素小工具（坐标写画布坐标，进站点时减去区域左上角）
# ======================================================================
def st(e):
    """画布坐标 → page3 站点内坐标。"""
    e = dict(e)
    if isinstance(e.get("x"), (int, float)):
        e["x"] = r3(e["x"] - REG[0])
    if isinstance(e.get("y"), (int, float)):
        e["y"] = r3(e["y"] - REG[1])
    return e


def text(id_, s, x, y, family="marker", size=30, color=NAVY, **kw):
    font = {"family": family, "size": size, "color": color}
    font.update(kw.pop("font", {}))
    e = {"type": "text", "id": id_, "text": s, "font": font, "x": x, "y": y, "style": {"whiteSpace": "pre-line"}}
    e.update(kw)
    return e


def image(id_, src, x, y, width, **kw):
    e = {"type": "image", "id": id_, "src": src, "x": x, "y": y, "width": width}
    e.update(kw)
    return e


def path(id_, x, y, w, h, strokes, **kw):
    e = {"type": "path", "id": id_, "x": x, "y": y, "width": w, "height": h, "viewBox": f"0 0 {w} {h}", "paths": strokes}
    e.update(kw)
    return e


def stroke(d, color=INK, width=4, t=None, dur=0.5, opacity=None):
    s = {"d": d, "stroke": color, "strokeWidth": width, "linecap": "round", "linejoin": "round"}
    if t is not None:
        s["draw"] = draw(t, dur)
    if opacity is not None:
        s["opacity"] = opacity
    return s


def pts_d(pts):
    return "M " + " ".join(f"{x:.1f} {y:.1f}" for x, y in pts)


def wobbly_ellipse(cx, cy, rx, ry, seed, turns=1.08, n=48):
    rnd = random.Random(seed)
    pts = []
    for i in range(n + 1):
        a = -2.2 + 2 * math.pi * turns * i / n
        k = 1 + rnd.uniform(-0.04, 0.04)
        pts.append((cx + rx * k * math.cos(a), cy + ry * k * math.sin(a)))
    return pts_d(pts)


def wobbly_line(x0, y0, x1, y1, seed, n=10, amp=1.6):
    rnd = random.Random(seed)
    pts = [(x0 + (x1 - x0) * i / n + rnd.uniform(-amp, amp), y0 + (y1 - y0) * i / n + rnd.uniform(-amp, amp)) for i in range(n + 1)]
    return pts_d(pts)


def scribble(x0, y, length, seed, amp=4.5, step=9):
    """一行手写字的样子（看不清字的波浪线）。"""
    rnd = random.Random(seed)
    pts, x = [], x0
    while x < x0 + length:
        pts.append((x, y + rnd.uniform(-amp, amp)))
        x += step * rnd.uniform(0.7, 1.3)
    return pts_d(pts)


def arrow_head(x, y, ang, size=16):
    a1, a2 = ang + math.radians(150), ang - math.radians(150)
    return f"M {x + size * math.cos(a1):.1f} {y + size * math.sin(a1):.1f} L {x:.1f} {y:.1f} L {x + size * math.cos(a2):.1f} {y + size * math.sin(a2):.1f}"


def curve_arrow(p0, p1, bend, seed):
    """二次曲线箭头，返回 (线, 箭头)。"""
    (x0, y0), (x1, y1) = p0, p1
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    nx, ny = -(y1 - y0), (x1 - x0)
    ln = math.hypot(nx, ny) or 1
    cx, cy = mx + nx / ln * bend, my + ny / ln * bend
    rnd = random.Random(seed)
    pts = []
    for i in range(25):
        u = i / 24
        x = (1 - u) ** 2 * x0 + 2 * (1 - u) * u * cx + u * u * x1 + rnd.uniform(-0.8, 0.8)
        y = (1 - u) ** 2 * y0 + 2 * (1 - u) * u * cy + u * u * y1 + rnd.uniform(-0.8, 0.8)
        pts.append((x, y))
    ang = math.atan2(y1 - cy, x1 - cx)
    return pts_d(pts), arrow_head(x1, y1, ang)




# ======================================================================
# 第 2 版：小炸手的位置（画布像素，以脚底为准；朝右为正）
# ======================================================================
HAND_DY = -158  # point / slap 时手在脚底上方
PEN_TIP = (205, -185)  # 拿笔 point：笔尖
POINTER_TIP = (318, -235)  # 拿教鞭 point（转 −22°）：鞭尖
UP_ANGLE = 55  # 举高的教鞭（pointer-up）转的角度
UP_TIP = (128 + 205 * math.cos(math.radians(UP_ANGLE)), HAND_DY - 205 * math.sin(math.radians(UP_ANGLE)))
SLAP_REACH = 110  # 贴卡片时卡面靠近小炸的那条边离脚底的横向距离


def tip(feet, facing, off):
    s = 1 if facing == "right" else -1
    return feet + s * off[0], G + off[1]


def slapped(t, rot1=0.0, rot0=None, dy=-30, s0=1.14):
    """小炸“贴”上去：t 是落到纸上的时刻（贴的动作开始后 0.3 秒），0.2 秒内压平。"""
    rot0 = rot1 + 6 if rot0 is None else rot0
    return {
        "opacity": {"keys": [{"t": r3(t - 0.08), "v": 0}, {"t": r3(t + 0.04), "v": 1, "ease": "cubic"}]},
        "translateY": {"keys": [{"t": r3(t - 0.08), "v": dy}, {"t": r3(t + 0.12), "v": 0, "ease": "cubic"}]},
        "scale": {"keys": [{"t": r3(t - 0.08), "v": s0}, {"t": r3(t + 0.16), "v": 1, "ease": "cubic"}]},
        "rotate": {"keys": [{"t": r3(t - 0.08), "v": rot0}, {"t": r3(t + 0.16), "v": rot1, "ease": "cubic"}]},
        "show": show(t - 0.08),
    }


CARD = {  # 卡面原尺寸宽、存图倍数（make12_assets.py --v2）
    "card-ask": (420, 1.0), "card-meeting": (300, 1.1), "card-decision-1": (250, 1.12), "card-decision-2": (250, 1.12),
    "card-decision-3": (250, 1.12), "card-backtest": (300, 1.25), "card-parallel": (280, 1.25), "calendar-q3": (640, 1.25),
    "calendar-q4": (640, 0.8), "past-q1": (340, 1.0), "past-q2": (340, 1.0),
}
EDGE = 36  # 撕边图里卡面的偏移


def card_w(name):
    w, k = CARD[name]
    return round(w * k) + 2 * EDGE


def cc(x, y, k=1.0):
    """卡面原尺寸坐标 → 贴片组里的坐标。"""
    return EDGE + x * k, EDGE + y * k


def kpath(id_, x, y, w, h, strokes, k, **kw):
    """按卡片倍数放大的笔迹：viewBox 用原尺寸。"""
    e = path(id_, x, y, w * k, h * k, strokes, **kw)
    e["viewBox"] = f"0 0 {w} {h}"
    return e


SHADOW_PAD = 30  # 深投影图四周的留白（make12_assets.py --v3）
SHADOW_OFF = (6, 10)  # 深投影相对卡片的偏移
V3_CARDS = {"card-decision-1", "card-decision-2", "card-decision-3"}  # 第 3 版重画的卡


def card(id_, name, vx, vy, children, tapes, extra, shadow=False):
    """撕边纸卡（部件库 patch）：vx vy 是卡面（不含撕边留白）左上角的画布坐标。
    shadow：卡下面再垫一层深投影（第 3 版，41–72 秒白卡叠白卡处），z 为 −1，画在卡图下面、跟着卡一起动。"""
    kids = list(children)
    if shadow:
        kids.insert(0, image(f"{id_}-shadow", A3V + name + "-shadow.png", SHADOW_OFF[0] - SHADOW_PAD, SHADOW_OFF[1] - SHADOW_PAD,
                             card_w(name) + 2 * SHADOW_PAD, z=-1))
    src = (A3V if name in V3_CARDS else A2) + name + ".png"
    e = {"type": "part", "part": "patch", "id": id_, "x": vx - EDGE, "y": vy - EDGE,
         "params": {"src": src, "width": card_w(name), "tapes": tapes, "children": kids}}
    e.update(extra)
    return e


def tape(color, x, y, width, rot, **kw):
    t = {"color": color, "x": x, "y": y, "width": width, "rotate": rot, "z": 4}
    t.update(kw)
    return t


# ======================================================================
# 停留点（小炸脚底 x，地面 y = 2050）
# ======================================================================
A0, A1, A2_, A3, A5 = 5960, 5725, 6200, 6050, 6100  # 第三页一带（A2_ 是倒回去问 AI 的地方）
A4 = 5850  # 第 3 版：P03 往 WHY 栏里写时站近一点，笔尖落在栏里
# 第 3 版：两张问题便签和会议邀请贴在身后（左边），他接着往右走，不再挡住刚贴上的字
C1 = 6860  # P04：问题便签贴在身后
STICKY4_W = 280
STICKY4 = (C1 - SLAP_REACH - STICKY4_W, 1700)  # 便签左上角：在问 AI 的输入框下面、回访 L 的 P40 占位块右边
C2 = C1 + 400  # 会议邀请贴在身后
INVITE = (C2 - SLAP_REACH - round(300 * CARD["card-meeting"][1]), 1715)  # 邀请卡面左上角
C3 = C2  # 转身把三张决定卡贴在右边
SPREAD = 200  # 三张卡推开后的间距
DEC_K = CARD["card-decision-1"][1]
DEC_W, DEC_H = round(250 * DEC_K), round(330 * DEC_K)
C4 = C3 + SLAP_REACH + 2 * SPREAD + DEC_W + 45  # 正反理由（第三张卡右边）
DOOR_X = C4 + 40  # 会议室门的左边
DOOR = C4 + 135  # 小炸走进门里
STICKY5_W = 250
D1 = DOOR + 360  # P05：走出门，把问题便签贴在身后的门上
STICKY5 = (D1 - SLAP_REACH - STICKY5_W, 1730)  # 便签左上角：门的右半边、门牌下面
D2 = D1 + 440  # 举高教鞭插旗
FLAG_X = tip(D2, "right", UP_TIP)[0]
CAL_K = CARD["calendar-q3"][1]
CAL_L = FLAG_X - (24 + 432 * 2.35 / 13) * CAL_K  # 日历卡面左边
CAL_T = round(tip(0, "right", UP_TIP)[1]) - 190 * CAL_K  # 日历卡面上边：格子底边正好在举高的鞭尖
D3 = CAL_L + 476 * CAL_K + 10 - UP_TIP[0]  # 鞭尖点到季会那一格的左沿
C15 = 11210
P_ = D3 + (C15 - D3) * 3.1 / 4.5  # 回测卡（左）和并行卡（右）之间
C15_FRAME = (10847.5, 1737.5, 0.8)
END_FRAME = (10934.228, 1737.591, 0.8504)  # P06 起第一帧镜头（71.95 秒，原样保留）


def cal_x(week):
    return CAL_L + (24 + 432 * week / 13) * CAL_K


GRID_T, GRID_B = CAL_T + 78 * CAL_K, CAL_T + 190 * CAL_K


# ======================================================================
# 第三页（A）：纸的位置和纸上内容的坐标
# ======================================================================
SHEET = (4700, 1335)  # 撕边图左上角（画布）
WIN = 36  # 撕边图里原图内容的偏移
SHIFT = -110  # P03 小炸把幻灯片推开的距离


def C(x, y):
    """第三页内容坐标（原图 1080×600 里的像素）→ 纸这个组里的坐标。"""
    return WIN + x, WIN + y


def canvas_of(x, y, shifted=False):
    """第三页内容坐标 → 画布坐标（不计转角）。"""
    return SHEET[0] + WIN + x + (SHIFT if shifted else 0), SHEET[1] + WIN + y


NUM = (657, 452)  # 本季一栏 “3,910”
COL = (850, 352, 1052, 566)  # 空栏（Why?）：让出 3,910 右边给 −19%


def page3_elements():
    kids = [image("P01-sheet-paper", A2 + "page3-sheet.png", 0, 0, 1152)]
    kids.append(image("P01-q3", A + "page3-q3.png", WIN, WIN, 1080, wipe=wipe(3.4, 1.0), show=show(3.4)))
    x, y = C(468, 70)
    kids.append(text("P01-hypothetical", "HYPOTHETICAL\nQUARTERLY MEETING", x, y, size=30, color=CORAL, rotate=-3,
                     font={"lineHeight": 0.95}))
    x, y = C(706, 380)
    kids.append(image("P01-filled", V + "props/check.png", x, y, 44, rotate=10, **pop(4.5)))
    w, h = 176, 92
    cx, cy = C(*NUM)
    kids.append(path("P01-circle", cx - w / 2, cy - h / 2, w, h,
                     [stroke(wobbly_ellipse(w / 2, h / 2, 76, 34, 5), CORAL, 5, t=7.45, dur=0.45)], show=show(7.45)))
    # −19% 紧挨着被圈的 3,910（只有订单降了），不贴表头
    x, y = C(752, 430)
    kids.append(text("P01-drop", "−19%", x, y, size=30, color=CORAL, rotate=-6, **pop(7.95)))
    x, y = C(785, 132)
    sticky = {"type": "part", "part": "sticky-note", "id": "P01-ask", "x": x, "y": y,
              "params": {"paper": "yellow", "width": 250, "title": "your boss asks:", "headline": "Why did\nthis drop?", "ink": "navy"}}
    sticky.update(land(8.9, dy=-36, rot0=-8, rot1=4))
    kids.append(sticky)
    for i, (x0, x1) in enumerate([(372, 490), (576, 700)]):
        a, b = C(x0, 418)
        kids.append(path(f"P01-both-{i}", a - 4, b - 8, x1 - x0 + 8, 16,
                         [stroke(wobbly_line(4, 8, x1 - x0 + 4, 8, 20 + i), CORAL, 4, t=11.1 + 0.3 * i, dur=0.35)],
                         show=show(11.1 + 0.3 * i)))
    x0, y0, x1, y1 = COL
    a, b = C(x0, y0)
    w, h = x1 - x0, y1 - y0
    # 第 3 版：框从笔尖那一侧（右边中段）起笔，绕一圈回到笔尖
    py = round(tip(A0, "left", PEN_TIP)[1] - (SHEET[1] + WIN + y0))
    box = [(w - 2, py), (w - 2, h - 3), (4, h - 2), (3, 3), (w - 3, 4), (w - 2, py)]
    kids.append(path("P01-why-col", a, b, w, h,
                     [stroke(pts_d(box), NAVY, 4, t=13.9, dur=0.7), stroke(wobbly_line(6, 52, w - 6, 52, 31), NAVY, 3, t=14.5, dur=0.3)],
                     show=show(13.9)))
    kids.append(text("P01-why", "Why?", a + 14, b + 6, size=34, color=CORAL, wipe=wipe(14.42, 0.42), show=show(14.42)))
    for i, (label, t) in enumerate([("Change", 30.0), ("Possible cause", 31.56), ("Action", 32.86)]):
        ry = b + 62 + i * 50
        kids.append(text(f"P03-{label.split()[-1].lower()}", label, a + 14, ry, size=24, color=NAVY, wipe=wipe(t, 0.5), show=show(t)))
        kids.append(path(f"P03-{label.split()[-1].lower()}-line", a + 14, ry + 30, w - 30, 14,
                         [stroke(scribble(2, 7, w - 40, 40 + i, amp=3.2, step=8), MUTED, 2.4, t=t + 0.45, dur=0.45)], show=show(t + 0.45)))
    # 能拿数字检验：从空栏左边（可能的原因）拉一条线到 3,910 下沿，打勾
    ox, oy = C(670, 470)
    ln, hd = curve_arrow((x0 - 6 - 670, y0 + 150 - 470), (700 - 670, 492 - 470), -22, 9)
    kids.append(path("P03-check-arrow", ox, oy, 140, 60, [stroke(ln, CORAL, 4, t=36.0, dur=0.35), stroke(hd, CORAL, 4, t=36.3, dur=0.12)],
                     show=show(36.0)))
    x, y = C(1000, 452)
    kids.append(image("P03-check-1", V + "props/check.png", x, y, 42, rotate=-8, **pop(36.15)))
    x, y = C(612, 506)
    kids.append(image("P03-check-2", V + "props/check.png", x, y, 38, rotate=12, **pop(36.45)))
    x, y = C(430, 578)
    kids.append({"type": "group", "id": "P03-felix", "x": x, "y": y, "width": 640, "height": 56, "rotate": -2.5,
                 "children": [image("P03-felix-tape", "@paper/tape/cream-long.png", 0, -10, 640, height=76, style={"objectFit": "fill"}),
                              text("P03-felix-text", "Quarterly review example · Felix Rieseberg", 34, 8, family="hand", size=24, color=NAVY)],
                 **pop(22.45, 0.85)})
    # “for that conversation”：小炸回身用教鞭指老板的便签，从鞭尖画一条箭头过去（放在纸这个组里，推开幻灯片时跟着纸走）
    tx, ty = tip(A2_, "left", POINTER_TIP)
    ox, oy = 5770 - SHEET[0], 1660 - SHEET[1]
    gx, gy = tx - SHEET[0], ty - SHEET[1]
    ln, hd = curve_arrow((gx - 6 - ox, gy - 8 - oy), (5790 - SHEET[0] - ox, 1700 - SHEET[1] - oy), -16, 17)
    kids.append(path("P02-link", ox, oy, 140, 170, [stroke(ln, CORAL, 4, t=18.95, dur=0.35), stroke(hd, CORAL, 4, t=19.27, dur=0.1)],
                     show=show(18.95)))
    kids.append(image("P01-clip", V + "props/paperclip.png", 120, -26, 34, rotate=12))
    kids.append(image("P01-tab-coral", V + "props/tab-coral.png", -20, 190, 36, rotate=-90))
    kids.append(image("P01-tab-yellow", V + "props/tab-yellow.png", -18, 290, 34, rotate=-86))
    # P03 小炸一推：幻灯片明显往左歪开
    return {
        "type": "group", "id": "P01-page3", "x": SHEET[0], "y": SHEET[1], "width": 1152, "height": 672,
        "rotate": {"keys": [{"t": 25.6, "v": -0.8}, {"t": 26.2, "v": -2.6, "ease": "cubic"}]},
        "translateX": {"keys": [{"t": 25.6, "v": 0}, {"t": 26.2, "v": SHIFT, "ease": "cubic"}]},
        "children": kids,
    }


def records_elements():
    """幻灯片背后的记录：藏在第三页右下、小炸推的那只手底下；一推，从他手边滑出来，升到他头顶右上方。"""
    out = []
    for i, (name, fx, fy, rot, sx, sy) in enumerate([("orders", 5880, 1385, -5, 5530, 1730), ("tickets", 5990, 1445, 4, 5520, 1760)]):
        t0 = 25.75 + 0.08 * i
        out.append(image(f"P03-records-{name}", A + f"records-{name}.png", fx, fy, 280,
                         translateX={"keys": [{"t": t0, "v": sx - fx}, {"t": t0 + 0.6, "v": 0, "ease": "cubic"}]},
                         translateY={"keys": [{"t": t0, "v": sy - fy}, {"t": t0 + 0.6, "v": 0, "ease": "cubic"}]},
                         rotate={"keys": [{"t": t0, "v": 0}, {"t": t0 + 0.6, "v": rot, "ease": "cubic"}]}))
    return out


def zone_a_extras():
    out = []
    out.append({"type": "part", "part": "stamp", "id": "A-lab", "x": 4545, "y": 1400, "width": 128, "rotate": -9,
                "opacity": 0.9, "params": {"src": V + "props/stamp-lab.png"}})
    out.append(image("A-coffee", V + "props/coffee-ring.png", 4505, 1835, 190, opacity=0.45, rotate=20))
    # 记录 → 空栏的箭头（P03 “use those records”）
    p0 = (5900, 1600)
    col_top = canvas_of(COL[2] - 30, COL[1] + 8, shifted=True)
    ox, oy = col_top[0] - 20, p0[1] - 30
    ln, hd = curve_arrow((p0[0] - ox, p0[1] - oy), (col_top[0] - ox, col_top[1] - oy), 40, 3)
    out.append(path("P03-records-arrow", ox, oy, 320, 200, [stroke(ln, CORAL, 5, t=28.7, dur=0.5), stroke(hd, CORAL, 5, t=29.2, dur=0.12)],
                    show=show(28.7)))
    # P02 倒回去：教鞭一点，鞭尖上方弹出要问 AI 的那个输入框（撕下来的一小块界面）
    blink = [{"t": 16.4, "v": 0}, {"t": 16.6, "v": 1}]
    tt = 17.1
    while tt < 23.0:
        blink += [{"t": r3(tt), "v": 1}, {"t": r3(tt + 0.04), "v": 0}, {"t": r3(tt + 0.45), "v": 0}, {"t": r3(tt + 0.49), "v": 1}]
        tt += 0.9
    ix, iy = cc(18, 16)
    kids = [
        # ◀◀ 倒带的图形 + “会前”：不抄字幕里的 Rewind
        path("P02-rewind-icon", ix, iy, 84, 46, [stroke("M 40 4 L 4 23 L 40 42 Z", NAVY, 5, t=15.9, dur=0.2),
                                                 stroke("M 80 4 L 44 23 L 80 42 Z", NAVY, 5, t=16.05, dur=0.2)], show=show(15.9)),
        text("P02-before", "before the meeting", *cc(116, 12), family="hand", size=30, color=CORAL, rotate=-2,
             wipe=wipe(16.1, 0.55), show=show(16.1)),
        # 输入框里一行字随着 “asked the AI to prepare” 打出来，光标跟着走，最后一个问号
        path("P02-ask-typed", *cc(34, 112), 260, 30, [stroke(scribble(2, 15, 244, 57, amp=5, step=10), NAVY, 3, t=17.45, dur=0.85)],
             show=show(17.45)),
        path("P02-ask-cursor", *cc(34, 110), 8, 46, [stroke("M 4 2 L 4 44", NAVY, 4)], opacity={"keys": blink},
             translateX={"keys": [{"t": 17.45, "v": 0}, {"t": 18.3, "v": 250}]}),
        text("P02-ask-q", "?", *cc(300, 94), size=50, color=CORAL, rotate=8, wipe=wipe(18.3, 0.3), show=show(18.3)),
    ]
    tapes = [tape("sage", -26, 10, 112, -26), tape("kraft", 380, 168, 104, 22)]
    out.append(card("P02-ask", "card-ask", 6262, 1500, kids, tapes,
                    {"rotate": -1.5, "opacity": spring(15.9, 0, 1), "scale": spring(15.9, 0.8, 1), "translateY": spring(15.9, 24, 0),
                     "show": show(15.9)}))
    out.append(image("P02-blot", V + "paper/ink-blot.png", 6770, 1556, 54, rotate=18, opacity=0.55))
    out.append(image("P02-star", V + "props/sticker-star-coral.png", 6716, 1486, 46, rotate=12))
    return out


# ======================================================================
# C 三项决定（P04）
# ======================================================================
DEC_X, DEC_Y = C3 + SLAP_REACH, 1550  # 三张卡落下时的卡面左上角
DEC_ROT = [(-6, -3.5), (5, 1.5), (-3, 4.0)]  # 叠着时 / 推开后的转角


def decision_card(i):
    """第 3 版：FOR 在上、AGAINST 在下，都写在露出来的左边一条里（make12_assets.py --v3 的卡面）。
    “have the model lay out the case for and against”：小炸摊手（present），三张卡上的字由模型一起写出来，不在他笔下。"""
    k = DEC_K
    kids = []
    for j in range(3):
        tf = 48.21 + 0.1 * j + 0.05 * i
        ta = 48.99 + 0.1 * j + 0.05 * i
        kids.append(kpath(f"P04-card{i}-for{j}", *cc(16, 82 + 30 * j, k), 150, 16,
                          [stroke(scribble(2, 8, 138 - 22 * (j % 2), 80 + 10 * i + j, amp=3, step=8), INK, 2.8, t=tf, dur=0.3)], k, show=show(tf)))
        kids.append(kpath(f"P04-card{i}-ag{j}", *cc(16, 214 + 30 * j, k), 150, 16,
                          [stroke(scribble(2, 8, 130 - 24 * ((j + 1) % 2), 90 + 10 * i + j, amp=3, step=8), INK, 2.8, t=ta, dur=0.3)], k,
                          show=show(ta)))
    # 分歧：红闪电劈在 FOR 和 AGAINST 之间，从门口的鞭尖那张（第三张）往左一张张劈下去
    td = 51.95 + 0.28 * (2 - i)
    kids.append(kpath(f"P04-card{i}-clash", *cc(100, 132, k), 60, 90, [stroke("M 36 4 L 12 42 L 38 44 L 16 86", RED, 6, t=td, dur=0.25)], k,
                      show=show(td)))
    tapes = [tape(["sage", "kraft", "cream"][i], 92, -20, 110, [-8, 6, -4][i])]
    r0, r1 = DEC_ROT[i]
    t = 43.5
    anim = slapped(t, rot1=r0, rot0=r0 + 5)
    if i:
        anim["translateX"] = {"keys": [{"t": 44.15, "v": 0}, {"t": 44.65, "v": SPREAD * i, "ease": "cubic"}]}
    anim["rotate"]["keys"] += [{"t": 44.15, "v": r0}, {"t": 44.65, "v": r1, "ease": "cubic"}]
    return card(f"P04-card{i}", f"card-decision-{i + 1}", DEC_X, DEC_Y, kids, tapes, anim, shadow=True)


def zone_c():
    out = []
    # “What happens after that?”：小炸把问题便签拍在身旁，上面盖着 THEN 章
    # 第 3 版：贴在身后（左边），他接着往右走，不挡字
    sticky = {"type": "part", "part": "sticky-note", "id": "P04-ask", "x": STICKY4[0], "y": STICKY4[1],
              "params": {"paper": "yellow", "width": STICKY4_W, "headline": "What happens\nafter that?", "ink": "navy",
                         "children": [{"type": "part", "part": "stamp", "id": "P04-then", "x": 146, "y": -28, "width": 120, "rotate": 8,
                                       "params": {"src": V + "props/stamp-then.png"}}]}}
    sticky.update(slapped(39.0, rot1=-3))
    out.append(sticky)
    # “called a meeting to make decisions”：会议邀请拍上来；“make decisions” 时议程三行各冒出一个问号
    kids = []
    for j in range(3):
        tj = 42.03 + 0.14 * j
        kids.append(text(f"P04-invite-q{j}", "?", *cc(54, 134 + 28 * j, 1.1), size=26, color=CORAL, rotate=6, **pop(tj, 0.5)))
    out.append(card("P04-invite", "card-meeting", *INVITE, kids, [tape("cream", 116, -18, 116, -4)],
                    slapped(41.5, rot1=2.5), shadow=True))
    # 三张决定卡：一叠拍下来（43.5），再一推摊开；z 小的在下面，推得最远的在最上面
    for i in range(3):
        out.append(decision_card(i))
    # 会议室的门：一开始就画在纸上；“You can walk in” 时小炸走进去
    out.append(path("P04-door", DOOR_X, 1640, 190, 410,
                    [{"d": "M 8 408 L 10 8 L 180 6 L 182 408 Z", "stroke": INK, "strokeWidth": 5, "fill": "#D9B68C", "linejoin": "round"},
                     stroke("M 30 400 L 31 120 L 160 118 L 161 400", "#B8916A", 3),
                     {"d": "M 150 250 m -8 0 a 8 8 0 1 0 16 0 a 8 8 0 1 0 -16 0", "stroke": INK, "strokeWidth": 3, "fill": "#F2D27A"},
                     {"d": "M 26 22 L 164 20 L 166 92 L 24 94 Z", "stroke": NAVY, "strokeWidth": 3, "fill": NAVY, "linejoin": "round"}]))
    out.append(text("P04-door-label", "MEETING\nROOM", DOOR_X + 38, 1666, size=26, color="#FFFDF8", font={"lineHeight": 0.95}))
    return out


# ======================================================================
# D 再问一次（P05）
# ======================================================================
def zone_d():
    out = []
    sticky = {"type": "part", "part": "sticky-note", "id": "P05-ask", "x": STICKY5[0], "y": STICKY5[1],
              "params": {"paper": "mint", "width": STICKY5_W, "headline": "Ask it\nonce more.", "ink": "navy",
                         "children": [{"type": "part", "part": "stamp", "id": "P05-next", "x": 128, "y": -26, "width": 116, "rotate": -7,
                                       "params": {"src": V + "props/stamp-next.png"}}]}}
    sticky.update(slapped(54.3, rot1=2))
    out.append(sticky)
    # 季度日历一开始就钉在纸上（不是凭空出现），格子底边在小炸举高教鞭能点到的高度
    K = CAL_K
    out.append(card("P05-calendar", "calendar-q3", CAL_L, CAL_T, [],
                    [tape("sage", -24, 4, 110, -28), tape("kraft", card_w("calendar-q3") - 110, 236, 110, 24)], {"rotate": -0.6}, shadow=True))
    # 早期的问题（W3）：教鞭尖插一面旗
    fx = FLAG_X
    out.append(path("P05-flag", fx - 6, GRID_B - 92, 64, 94,
                    [stroke("M 6 92 L 6 6", INK, 4), {"d": "M 8 8 L 56 20 L 8 36 Z", "stroke": RED, "strokeWidth": 3, "fill": RED, "linejoin": "round"}],
                    **pop(56.36, 0.6)))
    out.append(text("P05-trouble", "trouble starts", fx - 8, GRID_T + 22, family="hand", size=24, color=RED, rotate=-2, **pop(56.6, 0.85)))
    # “move people or money”：旗旁边画一个小人和一个 $，各带一个往前挪的箭头（不抄字幕）
    px0, py0 = fx + 62, GRID_T + 56
    person = ["M 12 4 m -7 0 a 7 7 0 1 0 14 0 a 7 7 0 1 0 -14 0", "M 12 12 L 12 30 M 2 20 L 22 20 M 12 30 L 4 42 M 12 30 L 20 42"]
    out.append(path("P05-people", px0, py0, 28, 46, [stroke(d, NAVY, 3, t=57.54, dur=0.25) for d in person], show=show(57.54)))
    out.append(path("P05-people-arrow", px0 + 30, py0 + 12, 44, 20, [stroke("M 2 10 L 38 10", NAVY, 3, t=57.8, dur=0.15),
                                                                     stroke(arrow_head(38, 10, 0, 9), NAVY, 3, t=57.95, dur=0.08)], show=show(57.8)))
    out.append(text("P05-money", "$", px0 + 84, py0 - 4, size=38, color=GREEN, **pop(58.1, 0.6)))
    out.append(path("P05-money-arrow", px0 + 110, py0 + 12, 44, 20, [stroke("M 2 10 L 38 10", GREEN, 3, t=58.15, dur=0.12),
                                                                     stroke(arrow_head(38, 10, 0, 9), GREEN, 3, t=58.25, dur=0.06)], show=show(58.15)))
    # 为什么要等到季末开会？小炸沿着日历走过去，箭头跟着他从旗画到季会那一格
    mx0, mx1 = CAL_L + 476 * K, CAL_L + 616 * K
    ox, oy = fx - 20, CAL_T - 40
    ln, hd = curve_arrow((fx + 10 - ox, GRID_T - 4 - oy), (mx0 + 30 - ox, GRID_T - 4 - oy), -46, 12)
    out.append(path("P05-wait-arrow", ox, oy, mx0 - fx + 120, 200, [stroke(ln, CORAL, 4, t=59.0, dur=0.6), stroke(hd, CORAL, 4, t=59.58, dur=0.1)],
                    show=show(59.0)))
    out.append(text("P05-wait", "why wait?", (fx + mx0) / 2 - 50, CAL_T - 44, family="hand", size=30, color=CORAL, rotate=-2,
                    wipe=wipe(59.1, 0.45), show=show(59.1)))
    w, h = (mx1 - mx0) + 50, (GRID_B - GRID_T) + 44
    out.append(path("P05-meeting-ring", mx0 - 25, GRID_T - 22, w, h,
                    [stroke(wobbly_ellipse(w / 2, h / 2, w / 2 - 6, h / 2 - 6, 14), CORAL, 5, t=59.94, dur=0.45)], show=show(59.94)))
    # 逐日检查：小炸回身，鞭尖点在报警那一天。勾从第 1 天起一天一天往右画，画到第 11 天时报警（63.10），
    # 其余的天在他往右走时接着打勾——65 天只报一次（“alerts you only when something important changes”）
    ticks = []
    gx0, gx1 = cal_x(0), cal_x(13)
    for d in range(65):
        x = (gx1 - gx0) * (d + 0.5) / 65 + 6
        td = 62.12 + d * 0.085 if d <= 11 else 63.3 + (d - 12) * 0.026
        ticks.append(stroke(f"M {x - 3:.1f} 26 L {x:.1f} 34 L {x + 5:.1f} 16", NAVY, 2.6, t=r3(td), dur=0.07))
    out.append(path("P05-daily", gx0 - 6, GRID_B - 40, gx1 - gx0 + 12, 40, ticks, show=show(62.12)))
    out.append(text("P05-daily-label", "daily check", gx0 + 4, GRID_B + 16, family="hand", size=26, color=NAVY, wipe=wipe(62.4, 0.4),
                    show=show(62.4)))
    # 报警落在早期那一天（旗杆脚下），不等季会
    ax = gx0 + (gx1 - gx0) * (11 + 0.5) / 65
    out.append({"type": "group", "id": "P05-alert", "x": ax - 18, "y": GRID_B - 38, "width": 36, "height": 36,
                "children": [path("P05-alert-dot", 0, 0, 36, 36, [{"d": "M 18 2 a 16 16 0 1 0 0.1 0 Z", "stroke": RED, "strokeWidth": 3, "fill": RED}]),
                             text("P05-alert-mark", "!", 11, -2, size=28, color="#FFFDF8")],
                **pop(63.10, 0.5)})
    out.append(text("P05-alert-label", "alert!", ax - 90, GRID_B - 74, family="marker", size=24, color=RED, rotate=-4, **pop(63.22, 0.8)))
    return out


BT_K = CARD["card-backtest"][1]
BT_W, BT_H = round(300 * BT_K), round(236 * BT_K)
PL_K = CARD["card-parallel"][1]
PL_W = round(280 * PL_K)
FINAL_T = 1640  # 末两张卡的上沿


def final_cards():
    out = []
    bx = P_ - SLAP_REACH - BT_W
    sx = C15 - SLAP_REACH - PL_W
    # “against past data”：往季的两页复盘缩略图、下一季的日历，一开始就钉在纸上
    out.append(card("D-past-q1", "past-q1", bx - 6, 1392, [], [tape("cream", 120, -18, 104, -4)], {"rotate": -5}, shadow=True))
    out.append(card("D-past-q2", "past-q2", bx + 44, 1438, [], [tape("sage", 236, -16, 100, 7)], {"rotate": 3.5}, shadow=True))
    out.append(card("D-cal-q4", "calendar-q4", sx - 50, 1436, [], [tape("kraft", -22, 6, 96, -24), tape("sage-flat", 440, 0, 96, 18)],
                    {"rotate": 1.2}, shadow=True))
    # “Try it against past data”：小炸回身把回测卡拍在身后（左边），压在往季复盘上
    kids = [text("P05-bt-note", "to be measured", *cc(18, 194, BT_K), family="hand", size=26, color=CORAL, rotate=-2),
            image("D-clip", V + "props/paperclip.png", *cc(16, -26, BT_K), 32, rotate=-14)]
    out.append(card("P05-backtest", "card-backtest", bx, FINAL_T, kids, [tape("sage", 150, -20, 120, -6)], slapped(66.7, rot1=-2.5), shadow=True))
    # “run it alongside the quarterly report”：走到 c15，把并行卡拍在回测卡旁边
    kids = [kpath("P05-sb-compare", *cc(206, 118, PL_K), 60, 110, [stroke("M 10 14 Q 48 56 10 98", CORAL, 4, t=70.7, dur=0.35),
                                                                stroke(arrow_head(10, 14, math.radians(-120), 11), CORAL, 4, t=71.0, dur=0.1),
                                                                stroke(arrow_head(10, 98, math.radians(120), 11), CORAL, 4, t=71.0, dur=0.1)],
                  PL_K, show=show(70.7))]
    out.append(card("P05-parallel", "card-parallel", sx, FINAL_T, kids, [tape("kraft", 120, -20, 120, 5)], slapped(68.9, rot1=2.0), shadow=True))
    out.append({"type": "part", "part": "stamp", "id": "P05-proposed", "x": sx + 150, "y": 1876, "width": 190,
                "params": {"src": A + "stamp-proposed.png"}, **slam(69.7, -6)})
    return out


# ======================================================================
# 路线：小炸的走位、动作、道具；镜头
# ======================================================================
class Plan:
    def __init__(self, x0):
        self.path = [{"t": 0, "x": x0, "y": G}]
        self.acts = []
        self.holds = []
        self.cam = []
        self.sfx = []

    @property
    def x(self):
        return self.path[-1]["x"]

    def walk(self, x, t0, t1, y=G):
        last = self.path[-1]
        if last["t"] < t0:
            self.path.append({"t": r3(t0), "x": last["x"], "y": last["y"]})
        self.path.append({"t": r3(t1), "x": r3(x), "y": y, "ease": "linear"})
        self.act("walk", "right" if x > last["x"] else "left", t0, t1)

    def stay(self, t):
        last = self.path[-1]
        if last["t"] < t:
            self.path.append({"t": r3(t), "x": last["x"], "y": last["y"]})

    def act(self, name, facing, t0, t1):
        self.acts.append({"action": name, "facing": facing, "start": r3(t0), "end": r3(t1)})

    def hold(self, item, t0, t1):
        self.holds.append({"item": item, "start": r3(t0), "end": r3(t1)})

    def key(self, t, x, y, s, ease=None):
        k = {"t": r3(t), "x": r3(x), "y": r3(y), "scale": round(s, 4)}
        if ease:
            k["ease"] = ease
        self.cam.append(k)
        return k

    def glide(self, t1, x, y, sc, step=0.1):
        """从上一个镜头关键帧平滑漂到 (x, y, sc)：密集的 linear 关键帧，按 smoothstep 走。"""
        k0 = self.cam[-1]
        t0 = k0["t"]
        n = max(2, int(round((t1 - t0) / step)))
        for i in range(1, n + 1):
            u = i / n
            e = u * u * (3 - 2 * u)
            self.key(t0 + (t1 - t0) * u, k0["x"] + (x - k0["x"]) * e, k0["y"] + (y - k0["y"]) * e,
                     k0["scale"] + (sc - k0["scale"]) * e, "linear")

    def sound(self, at, name, vol):
        self.sfx.append({"src": V + f"sfx/{name}.wav", "at": r3(at), "volume": vol})


def zig_smooth(path, t, w=0.3, n=7):
    return sum(sample_path(path, t - w + 2 * w * i / (n - 1))[0] for i in range(n)) / n


def cam_track(path, anchors, t0, t1, step=0.1):
    """镜头跟着小炸：anchors 是 (t, kind, x 或偏移, y, scale)。kind 为 "abs" 时 x 是画布坐标，"rel" 时是相对小炸（平滑后）的横向偏移。
    相邻两个锚点之间偏移、y、缩放按 smoothstep 过渡，x = 小炸平滑位置 + 偏移：走路时镜头和他一起走，不抢跑。"""
    pts = []
    for t, kind, v, y, s in anchors:
        zx = zig_smooth(path, t)
        pts.append((t, v - zx if kind == "abs" else v, y, s, kind == "abs", v))
    times = sorted(set([r3(t0 + i * step) for i in range(int(round((t1 - t0) / step)) + 1)] + [r3(p[0]) for p in pts]))
    keys = []
    for t in times:
        if t < pts[0][0] - 1e-9 or t > pts[-1][0] + 1e-9:
            continue
        for a, b in zip(pts, pts[1:]):
            if a[0] - 1e-9 <= t <= b[0] + 1e-9:
                break
        u = smoothstep((t - a[0]) / (b[0] - a[0]))
        off = a[1] + (b[1] - a[1]) * u
        y = a[2] + (b[2] - a[2]) * u
        s = math.exp(math.log(a[3]) + (math.log(b[3]) - math.log(a[3])) * u)
        x = zig_smooth(path, t) + off
        if abs(t - a[0]) < 1e-9 and a[4]:
            x = a[5]
        if abs(t - b[0]) < 1e-9 and b[4]:
            x = b[5]
        keys.append({"t": r3(t), "x": r3(x), "y": r3(y), "scale": round(s, 4), "ease": "linear"})
    keys[0].pop("ease", None)
    return keys


# 第 3 版的镜头（画布中心 x、y，缩放）：
P3_RECORDS = (5625, 1762, 0.91)  # P03 抬手指头顶右上的记录（28.6）
P3_WRITE = (5305, 1815, 0.97)  # P03 写 WHY 栏：标题、行名、空栏和小炸都在画内
P3_END = (5470, 1812, 0.75)  # P03 末尾 “check against the numbers”：整页连行名和小炸
F_ASK4 = (6400, 1812, 0.90)  # P04 问题便签（贴在他身后）
F_INVITE = (7000, 1812, 0.90)  # 便签、会议邀请、三张卡落下的地方
F_CARDS = (7850, 1805, 0.90)  # 三张卡摊开、门
F_WRITE = (7750, 1798, 0.97)  # 正反理由写出来：推近
F_DOOR = (7900, 1805, 0.90)  # 走进门、回头指出分歧
F_ASK5 = (8475, 1812, 0.90)  # P05 问题便签（贴在门上）
F_FLAG = (9050, 1812, 0.90)  # 旗、小人和 $
F_CAL = (9690, 1812, 0.90)  # 整张日历：季会圈、逐日的勾、报警
def drift(f, dx, dy=0.0):
    """取景平移一点：停住时的微动终点。"""
    return (f[0] + dx, f[1] + dy, f[2])


# 镜头表：(停住起, 停住止, 取景[, 微动终点])。停住时镜头完全不动或匀速微动（低于 20 画面像素/秒）；两段之间 smootherstep 平移，平移都压在小炸走路的时候
SHOTS = [
    (28.6, 28.6, P3_RECORDS),
    (29.7, 33.85, P3_WRITE),  # 30.0–33.76 三行写进 WHY 栏
    (35.0, 36.6, P3_END),  # 36.0–36.45 箭头拉回 3,910、打勾
    (38.5, 40.1, F_ASK4, drift(F_ASK4, 28)),  # 39.0 便签落下，“What happens after that?” 读到 40.0
    (41.6, 44.6, F_INVITE, drift(F_INVITE, 60)),  # 41.5 邀请落下、42.03 问号、43.5 三张卡落下
    (46.8, 47.5, F_CARDS),
    (48.2, 49.9, F_WRITE),  # 48.21–49.6 正反理由
    (51.2, 52.8, F_DOOR, drift(F_DOOR, 28)),  # 51.95–52.51 三道闪电
    (54.25, 55.1, F_ASK5),  # 54.3 便签落下，“Ask it once more.”
    (56.5, 58.3, F_FLAG, drift(F_FLAG, 32)),  # 56.36 旗、57.54 小人、58.1 $
    (59.85, 63.0, F_CAL, drift(F_CAL, 50)),  # 59.94 季会圈、62.12 起逐日的勾
    (63.0, 65.1, drift(F_CAL, 50)),  # 63.10 报警落下，完全停住到 “changes”（65.1）
    (67.6, 70.2, C15_FRAME),  # 66.7 回测卡、68.9 并行卡、69.7 章
    (OUT_T, OUT_T, END_FRAME),
]


def shot_keys(shots, step=1 / 30):
    """镜头表 → 关键帧。每段 (起, 止, 取景[, 止时取景])：只给一个取景时首尾两帧相同，完全不动；给了止时取景就在这段里匀速微动
    （低于 20 画面像素/秒，仍算停住）。段与段之间按 smootherstep 写成密集的 linear 关键帧（缩放按对数插）。"""
    keys = []

    def add(t, f):
        keys.append({"t": r3(t), "x": r3(f[0]), "y": r3(f[1]), "scale": round(f[2], 4), "ease": "linear"})

    def end_of(sh):
        return sh[3] if len(sh) > 3 else sh[2]

    add(shots[0][1], end_of(shots[0]))
    for a, b in zip(shots, shots[1:]):
        a1, fa = a[1], end_of(a)
        b0, b1, fb = b[0], b[1], b[2]
        n = max(2, int(round((b0 - a1) / step))) if b0 > a1 + 1e-9 else 0  # 首尾相接：不过渡，取景须相同
        if not n and fa != fb:
            raise SystemExit(f"镜头表 {a1} 处首尾相接但取景不同：{fa} → {fb}")
        for i in range(1, n + 1):
            u = i / n
            e = u * u * u * (u * (6 * u - 15) + 10)  # smootherstep：起落更缓，中段快过去
            sc = math.exp(math.log(fa[2]) + (math.log(fb[2]) - math.log(fa[2])) * e)
            add(a1 + (b0 - a1) * u, (fa[0] + (fb[0] - fa[0]) * e, fa[1] + (fb[1] - fa[1]) * e, sc))
        if b1 > b0 + 1e-9:
            add(b1, end_of(b))
    return keys


def opening_route():
    p = Plan(A0)
    L, R = "left", "right"
    # ---- P01 -------------------------------------------------------
    p.act("talk", L, 0, 1.5)
    p.act("present", L, 1.5, 3.2)
    p.act("point", L, 3.2, 4.75)
    p.act("talk", L, 4.75, 5.3)
    p.walk(A1, 5.3, 6.9)  # 走到页前，教鞭够得着那个数字
    p.act("point", L, 6.9, 8.6)
    p.hold("pointer", 6.9, 8.55)
    p.act("slap", L, 8.6, 9.4)  # 老板的便签拍上去（8.9）
    p.act("point", L, 9.4, 10.85)
    p.hold("pointer", 9.45, 10.85)
    p.walk(A0, 10.85, 11.95)
    p.act("present", L, 11.95, 13.4)
    p.act("point", L, 13.4, 14.95)  # 用笔画出空栏
    p.hold("pen", 13.45, 14.9)
    # ---- P02 -------------------------------------------------------
    p.walk(A2_, 14.95, 15.85)
    p.act("point", R, 15.85, 17.2)  # 举高教鞭一点，鞭尖上方弹出要问 AI 的输入框
    p.hold("pointer-up", 15.85, 17.15)
    p.act("think", R, 17.2, 18.75)
    p.act("point", L, 18.75, 20.45)  # 回身指老板的便签（that conversation）
    p.hold("pointer", 18.8, 20.4)
    # ---- P03 -------------------------------------------------------
    p.walk(A0, 20.45, 22.15)
    p.act("slap", L, 22.15, 22.95)  # Felix 的标签拍上去（22.45）
    p.act("present", L, 22.95, 24.3)
    p.act("talk", L, 24.3, 25.45)
    p.act("push", L, 25.45, 26.5)  # 推开幻灯片，记录从他手边滑出来
    p.walk(A3, 26.5, 27.3)  # 90 像素走 0.8 秒（112 像素/秒；动作库在这里最快约 123）
    p.act("present", R, 27.3, 28.6)  # 抬手指头顶右上的记录
    p.walk(A4, 28.6, 29.4)  # 第 3 版：站近空栏，笔尖落在栏里
    p.act("point", L, 29.4, 33.5)  # 把三项写进空栏
    p.hold("pen", 29.5, 33.45)
    p.act("talk", L, 33.5, 34.05)
    p.walk(A5, 34.05, 34.9)
    p.act("present", L, 34.9, 36.0)
    p.act("point", L, 36.0, 36.6)  # 鞭尖点在空栏上，箭头拉回 3,910
    p.hold("pointer", 36.0, 36.55)
    # ---- P04（第 3 版：贴在身后，读完再走；镜头见下面的镜头表） ----------
    p.walk(C1, 36.6, 38.7)
    p.act("slap", L, 38.7, 39.5)  # 问题便签贴在身后（39.0，“happens”）
    p.act("present", L, 39.5, 40.0)
    p.walk(C2, 40.0, 41.2)
    p.act("slap", L, 41.2, 42.0)  # 会议邀请贴在身后（41.5，“meeting”）
    p.act("present", L, 42.0, 43.2)  # 议程上冒出三个问号（“make decisions”）
    p.act("slap", R, 43.2, 44.0)  # 转身把三张决定卡一叠贴在右边（43.5，“three”）
    p.act("push", R, 44.0, 45.0)  # 一推摊开（44.15–44.65）
    p.walk(C4, 45.0, 47.4)  # “For each one”：沿着三张卡走到最右边
    p.act("present", L, 47.4, 49.9)  # 摊手：正反理由由模型写出来
    p.walk(DOOR, 49.9, 51.4)  # “You can walk in”
    p.act("point", L, 51.4, 52.7)  # 从门里回头指出分歧
    p.hold("pointer", 51.45, 52.65)
    # ---- P05 -------------------------------------------------------
    p.walk(D1, 52.7, 54.0)
    p.act("slap", L, 54.0, 54.8)  # 问题便签贴在身后的门上（54.3）
    p.walk(D2, 54.8, 56.0)
    p.act("point", R, 56.0, 58.3)  # 举高教鞭：插旗、画小人和 $
    p.hold("pointer-up", 56.05, 58.25)
    p.walk(D3, 58.3, 59.6)  # “why wait”：沿着日历走到季会那一格
    p.act("point", R, 59.6, 60.9)
    p.hold("pointer-up", 59.65, 60.85)
    p.act("talk", L, 60.9, 61.8)
    p.act("point", L, 61.8, 63.3)  # 回身点报警那一天，逐日的勾一天天画过来
    p.hold("pointer-up", 61.85, 63.25)
    p.walk(P_, 63.3, 66.4)  # 镜头停在日历上到 65.1，他先在画里往右走
    p.act("slap", L, 66.4, 67.0)  # 回测卡拍在身后（66.7）；拍完就走，否则下一段 530 像素来不及踩实
    p.walk(C15, 67.0, 68.6)
    p.act("slap", L, 68.6, 69.4)  # 并行卡（68.9）
    p.act("slap", L, 69.4, 70.2)  # PROPOSED 章（69.7）
    p.act("point", L, 70.2, OUT_T)  # 拿笔在并行卡上画比较的箭头
    p.hold("pen", 70.25, 71.9)
    p.stay(OUT_T)

    # ---- 镜头 -------------------------------------------------------
    ab = lambda t, x, y, s: (t, "abs", x, y, s)  # noqa: E731
    rl = lambda t, o, y, s: (t, "rel", o, y, s)  # noqa: E731
    anchors = [
        ab(0, 5290, 1800, 0.83), ab(1.6, 5370, 1798, 0.83), ab(3.0, 5420, 1790, 0.85),
        ab(4.7, 5420, 1768, 0.86),  # 推近，PAGE 3 页签在画内
        ab(5.3, 5432, 1765, 0.86), ab(6.9, 5450, 1774, 0.88),
        # 第 3 版：指数字时推近，但标题和行名（Orders / Revenue / New customers）留在画内
        ab(7.6, 5330, 1806, 0.96),
        ab(8.6, 5336, 1806, 0.96), ab(9.6, 5350, 1802, 0.96), ab(10.85, 5345, 1804, 0.95),
        ab(12.2, 5390, 1798, 0.82),  # 退开：拉远
        ab(13.4, 5420, 1796, 0.84), ab(14.95, 5490, 1805, 0.88),  # 画空栏：推近，行名仍在画内
        # P02
        rl(15.85, -230, 1796, 0.89), ab(16.4, 6010, 1790, 0.87), ab(17.6, 6050, 1788, 0.88), ab(18.75, 6020, 1790, 0.88), ab(20.4, 5930, 1792, 0.86),
        # P03
        ab(22.4, 5560, 1802, 0.84), ab(23.0, 5540, 1806, 0.84), ab(24.3, 5520, 1800, 0.87), ab(25.45, 5560, 1795, 0.87),
        ab(26.6, 5600, 1762, 0.90),  # 推：抬向滑出来的记录
        ab(27.3, 5610, 1760, 0.90), ab(28.6, *P3_RECORDS),
    ]
    # 28.6 以后按镜头表（第 3 版）：写 WHY 栏时稳住，标题和行名在画内
    p.cam = cam_track(p.path, anchors, 0, 28.6) + shot_keys(SHOTS)[1:]

    # ---- 音效（v11 的五种，跟手和镜头走） -------------------------
    for at, name, vol in [
        (3.45, "pop", 0.26), (4.5, "pop-hi", 0.3), (5.35, "whoosh", 0.22), (7.45, "pop", 0.3), (7.95, "pop-hi", 0.22), (8.9, "thump", 0.46),
        (11.1, "pop", 0.22), (13.9, "pop", 0.28), (14.45, "pop-hi", 0.3), (15.0, "whoosh", 0.3), (15.9, "pop", 0.3),
        (18.3, "pop-hi", 0.26), (18.95, "click", 0.3), (20.5, "whoosh", 0.3), (22.45, "thump", 0.42), (25.55, "whoosh", 0.34),
        (25.95, "pop", 0.3), (28.7, "pop", 0.24), (30.0, "pop", 0.26), (31.56, "pop-hi", 0.24), (32.86, "pop", 0.26), (36.15, "pop-hi", 0.34),
        (36.45, "pop", 0.24), (36.85, "whoosh", 0.3), (39.0, "thump", 0.46), (40.05, "whoosh", 0.2), (41.5, "thump", 0.42), (42.03, "pop-hi", 0.22),
        (43.5, "thump", 0.48), (44.15, "whoosh", 0.3), (48.21, "pop", 0.22), (48.99, "pop", 0.22), (49.95, "whoosh", 0.24),
        (51.95, "pop-hi", 0.26), (52.23, "pop-hi", 0.24), (52.51, "pop-hi", 0.24), (52.75, "whoosh", 0.3), (54.3, "thump", 0.46),
        (56.36, "pop-hi", 0.32), (57.54, "pop", 0.24), (58.1, "pop", 0.26), (58.35, "whoosh", 0.26), (59.0, "click", 0.28),
        (59.94, "pop", 0.26), (62.12, "click", 0.36), (63.1, "pop-hi", 0.38), (63.35, "whoosh", 0.3), (66.7, "thump", 0.44),
        (67.25, "whoosh", 0.28), (68.9, "thump", 0.44), (69.7, "thump", 0.5), (70.7, "pop", 0.22),
    ]:
        p.sound(at, name, vol)
    return p


# ======================================================================
# 页边小件：贴纸、胶带、页签、票根、咖啡渍（放在内容上方的空处，不进地面一带）
# ======================================================================
def margin_bits():
    P = V + "props/"
    return [
        image("m-tab-navy", P + "tab-navy.png", 6840, 1440, 36, rotate=-8),
        image("m-dot-yellow", P + "sticker-dot-yellow.png", 7010, 1620, 24, rotate=10),
        image("m-tape-a", V + "paper/tape-sage-flat.png", 7200, 1470, 150, rotate=-6, opacity=0.9),
        image("m-star-coral", P + "sticker-star-coral.png", 7560, 1440, 36, rotate=-10),
        image("m-tape-c", V + "paper/tape-cream.png", 7800, 1430, 130, rotate=4, opacity=0.9),
        image("m-star-navy", P + "sticker-star-navy.png", 8180, 1450, 40, rotate=-12),
        # 第 3 版：v11 的车票小件印着 GATE / STUDIO，和本期无关，换成没字的胶带
        image("m-tape-d", V + "paper/tape-cream.png", 8470, 1440, 120, rotate=-10, opacity=0.9),
        # 日历一带的小件跟着日历走（第 3 版日历左移 270）
        image("m-dot-coral2", P + "sticker-dot-coral.png", 8660, 1500, 24, rotate=-6),
        image("m-clip-d", P + "paperclip.png", CAL_L + 150, CAL_T - 30, 30, rotate=20),  # 夹在日历上沿
        image("m-cal-tab", P + "tab-coral.png", CAL_L - 62, 1610, 34, rotate=-90),
        image("m-cal-tab2", P + "tab-yellow.png", CAL_L + 702, 1462, 32, rotate=4),
        image("m-coffee-d", P + "coffee-ring.png", CAL_L + 642, 1350, 150, opacity=0.4, rotate=-30),
        image("m-dot-navy2", P + "sticker-dot-navy.png", 10650, 1405, 22, rotate=12),
    ]



def first_key_in(plan_cam, t0, t1):
    """停留里的第一个镜头关键帧；停留落在一段停住的镜头中间（第 3 版镜头表）时，取停留开始那一刻的镜头。"""
    for k in plan_cam:
        if t0 <= k["t"] <= t1:
            return k
    x, y, sc = sample_cam(plan_cam, t0)
    return {"t": t0, "x": x, "y": y, "scale": sc}


def stops_of(path):
    """停留点：(起, 止, x)。"""
    out = []
    for a, b in zip(path, path[1:]):
        if a["x"] == b["x"] and a["y"] == b["y"] and b["t"] - a["t"] >= 0.5:
            if out and out[-1][1] == a["t"] and out[-1][2] == a["x"]:
                out[-1] = (out[-1][0], b["t"], a["x"])
            else:
                out.append((a["t"], b["t"], a["x"]))
    return out


def smoothstep(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def sample_path(path, t):
    if t <= path[0]["t"]:
        return path[0]["x"], path[0]["y"]
    for a, b in zip(path, path[1:]):
        if a["t"] <= t <= b["t"]:
            u = (t - a["t"]) / (b["t"] - a["t"]) if b["t"] > a["t"] else 1
            return a["x"] + (b["x"] - a["x"]) * u, a["y"] + (b["y"] - a["y"]) * u
    return path[-1]["x"], path[-1]["y"]


def follow(path, t0, t1, cam0, cam1, step=0.25):
    """镜头跟着小炸走：两端正好是 cam0、cam1，中段按小炸实际走到哪里补偿。返回 (t0, t1] 内的匀速关键帧。"""
    z0, z1 = sample_path(path, t0), sample_path(path, t1)
    keys = []
    n = max(2, int(round((t1 - t0) / step)))
    for i in range(1, n + 1):
        t = t0 + (t1 - t0) * i / n
        u = smoothstep((t - t0) / (t1 - t0))
        # 小炸实际位置（取前后 0.4 秒平均，免得起步时镜头一下子跟上）
        zs = [sample_path(path, t + d) for d in (-0.4, -0.2, 0, 0.2, 0.4)]
        zx, zy = sum(z[0] for z in zs) / 5, sum(z[1] for z in zs) / 5
        w = math.sin(math.pi * (t - t0) / (t1 - t0))
        x = cam0[0] + (cam1[0] - cam0[0]) * u + (zx - (z0[0] + (z1[0] - z0[0]) * u)) * w * 0.85
        y = cam0[1] + (cam1[1] - cam0[1]) * u + (zy - (z0[1] + (z1[1] - z0[1]) * u)) * w * 0.85
        s = cam0[2] + (cam1[2] - cam0[2]) * u
        if i == n:
            x, y, s = cam1
        keys.append({"t": r3(t), "x": r3(x), "y": r3(y), "scale": round(s, 4), "ease": "linear"})
    return keys


def l_route(op, base_route):
    """回访 L：580.2 秒起从 K 站走回第三页，停在开头来过的停留点（同位置、同取景）。"""
    stops = stops_of(op.path)
    frame = {}
    for t0, t1, x in stops:
        k = first_key_in(op.cam, t0, t1)
        frame.setdefault(x, (k["x"], k["y"], k["scale"]))
    p = Plan(0)
    p.path = []
    cam0 = next(k for k in base_route["camera"]["keys"] if abs(k["t"] - L_T) < 1e-6)
    cam0 = (cam0["x"], cam0["y"], cam0["scale"])
    # 从 K 站 (2851.4, 3350) 向右走，上坡回到第三页前 A0
    p.path = [{"t": L_T, "x": 2851.4, "y": 3350}]
    walk_pts = [(584.2, 4371.4, 3350), (587.6, 5650.0, G), (588.4, A0, G)]
    for t, x, y in walk_pts:
        p.path.append({"t": t, "x": x, "y": y, "ease": "linear"})
    p.act("walk", "right", L_T, 588.4)
    cams = follow(p.path, L_T, 588.4, cam0, frame[A0], step=0.25)
    # 镜头在走路途中贴着小炸：纵向按脚底位置留在画面下部
    p.cam.extend(cams)
    p.act("talk", "left", 588.4, 589.312)
    p.act("present", "left", 589.312, 590.512)
    p.act("talk", "left", 590.512, 593.568)
    p.act("point", "left", 593.568, 594.0)
    p.key(591.8, frame[A0][0] + 20, frame[A0][1], frame[A0][2] + 0.02, None)
    # 讲话时镜头慢慢漂（不推拉，平移不到 160 画面像素），免得长时间完全静止
    p.glide(596.4, frame[A0][0] + 110, frame[A0][1] - 6, frame[A0][2] + 0.02)
    p.stay(596.4)
    p.act("talk", "left", 594.0, 596.4)
    p.walk(A1, 596.4, 597.9)
    p.key(597.9, *frame[A1], "cubic")
    p.act("point", "left", 597.9, 599.362)
    p.hold("pen", 597.9, 599.362)
    p.act("talk", "left", 599.362, 600.6)
    p.glide(600.6, frame[A1][0] + 60, frame[A1][1] - 4, frame[A1][2])
    p.walk(A2_, 600.6, 602.9)
    p.key(602.9, *frame[A2_], "cubic")
    p.act("present", "left", 602.9, 603.4)
    p.act("talk", "left", 603.4, 604.12)
    p.act("point", "left", 604.12, 605.12)
    p.act("talk", "left", 605.12, 609.1)
    # 往左漂，正对接下来要走的方向；回 A1 的路放宽到 2.5 秒（190 像素/秒）
    p.glide(609.1, frame[A2_][0] - 110, frame[A2_][1] + 4, frame[A2_][2])
    p.walk(A1, 609.1, 611.6)
    p.key(611.6, *frame[A1], "cubic")
    p.act("talk", "left", 611.6, 613.157)
    p.act("point", "left", 613.157, 615.157)
    p.hold("pen", 613.157, 615.157)
    p.act("talk", "left", 615.157, 620.5)
    p.glide(616.0, frame[A1][0] + 90, frame[A1][1] - 6, frame[A1][2])
    p.glide(620.5, frame[A1][0] + 170, frame[A1][1] - 2, frame[A1][2])
    p.walk(A3, 620.5, 622.7)
    p.key(622.7, *frame[A3], "cubic")
    p.act("talk", "left", 622.7, 625.0)
    p.act("wave", "right", 625.0, 629.8)
    p.act("idle", "right", 629.8, 630.0)
    p.stay(630.0)
    p.glide(625.2, frame[A3][0] + 50, frame[A3][1] - 4, frame[A3][2])
    # 收尾全景：挥手时一路拉远到整张画布（原 L 的终点取景）
    f0, f1 = (p.cam[-1]["x"], p.cam[-1]["y"], p.cam[-1]["scale"]), (11100.0, 1850.0, 0.0601)
    n = 22
    for i in range(1, n + 1):
        u = i / n
        e = u * u * (3 - 2 * u)
        ls = math.log(f0[2]) + (math.log(f1[2]) - math.log(f0[2])) * e
        p.cam.append({"t": r3(625.2 + (629.8 - 625.2) * u), "x": r3(f0[0] + (f1[0] - f0[0]) * e), "y": r3(f0[1] + (f1[1] - f0[1]) * e),
                      "scale": round(math.exp(ls), 4), "ease": "linear"})
    return p


# ======================================================================
# 自查：小炸在不在画面里、走路速度、动作首尾相接
# ======================================================================
def sample_cam(keys, t):
    if t <= keys[0]["t"]:
        k = keys[0]
        return k["x"], k["y"], k["scale"]
    for a, b in zip(keys, keys[1:]):
        if a["t"] <= t <= b["t"]:
            u = (t - a["t"]) / (b["t"] - a["t"])
            if b.get("ease") == "cubic":
                u = 4 * u ** 3 if u < 0.5 else 1 - (-2 * u + 2) ** 3 / 2
            return tuple(a[c] + (b[c] - a[c]) * u for c in ("x", "y", "scale"))
    k = keys[-1]
    return k["x"], k["y"], k["scale"]


def selfcheck(route, t_from=0.0, t_to=OUT_T):
    probs = []
    acts = route["zig"]["actions"]
    for a, b in zip(acts, acts[1:]):
        if abs(a["end"] - b["start"]) > 1e-6:
            probs.append(f"动作不首尾相接：{a} → {b}")
    for a in acts:
        if a["action"] == "walk":
            x0 = sample_path(route["zig"]["path"], a["start"])[0]
            x1 = sample_path(route["zig"]["path"], a["end"])[0]
            v = abs(x1 - x0) / (a["end"] - a["start"])
            if not (60 <= v <= 420):
                probs.append(f"走路 {a['start']}–{a['end']} 速度 {v:.0f} 画布像素/秒，超出 60–420")
    t = t_from
    worst = []
    while t <= t_to:
        cx, cy, s = sample_cam(route["camera"]["keys"], t)
        zx, zy = sample_path(route["zig"]["path"], t)
        sx = (zx - cx) * s + 640
        head = (zy - 335 - cy) * s + 360
        feet = (zy - cy) * s + 360
        if sx < 70 or sx > 1210 or head < 0 or feet > 700:
            worst.append(f"{t:.2f}s 小炸在画面 x={sx:.0f} 头={head:.0f} 脚={feet:.0f}")
        t += 1 / 30
    if worst:
        probs.append(f"小炸出画 {len(worst)} 帧，例：" + "；".join(worst[:6]))
    return probs


# ======================================================================
def main():
    check_only = "--check" in sys.argv
    layout, route = base("layout.json"), base("route.json")

    # ---------------- 布局 ----------------
    layout["canvas"]["paper"]["tile"] = {"width": 3192, "height": 1800}
    page3 = next(s for s in layout["stations"] if s["id"] == "page3")
    keep = [e for e in page3["elements"] if not e.get("id", "").startswith(("P01-", "P02-", "P03-", "P04-", "P05-"))]
    moves = {  # 回访的占位块挪到不压开头内容、又在回访取景里的地方（画布坐标）；#13 再换正式内容
        "P10-altitude": (11290, 1310), "P10-need": (11290, 1612),
        "P30-card": (11310, 1310), "P30-blank": (11328, 1340),
        "P30-half": (11290, 1612), "P30-understand": (11290, 1706), "P30-decision": (11290, 1800),
        "P40-email": (6040, 1690), "P40-ours": (5300, 1395), "P41-altman": (6985, 1430), "P42-final": (4740, 1395),
    }
    for e in keep:
        if e.get("id") in moves:
            x, y = moves[e["id"]]
            e["x"], e["y"] = r3(x - REG[0]), r3(y - REG[1])
    new = [st(e) for e in records_elements()]
    new.append(st(page3_elements()))
    new += [st(e) for e in zone_a_extras() + zone_c() + zone_d() + final_cards()]
    page3["elements"] = new + keep

    # 小炸走过的笔迹（页边装饰，跟着小炸往右画出来）
    op = opening_route()
    xs, t_list = [], []
    t, xmax = 0.0, A0
    while t <= OUT_T + 1e-9:
        xmax = max(xmax, sample_path(op.path, t)[0])
        t_list.append(t)
        xs.append(xmax)
        t += 0.5
    x_start, x_end = 4560, C15 + 60
    rnd = random.Random(77)
    trail = [(x, 2072 + 5 * math.sin(x / 140) + rnd.uniform(-1.5, 1.5)) for x in range(x_start, int(x_end), 48)]
    trail_d = "M " + " ".join(f"{x - x_start:.1f} {y - 2000:.1f}" for x, y in trail)
    tk = []  # 首帧已画到小炸脚下，之后跟着他往右
    for tt, xm in zip(t_list, xs):
        v = round(min(1.0, max(0.0, (xm + 40 - x_start) / (x_end - x_start))), 4)
        if not tk or v > tk[-1]["v"] + 1e-4:
            if tk and tk[-1]["t"] < tt - 0.5 - 1e-6:
                tk.append({"t": r3(tt - 0.5), "v": tk[-1]["v"]})  # 原地时不画
            tk.append({"t": r3(tt), "v": v})
    trail_el = {"type": "path", "id": "trail-scribble", "x": x_start, "y": 2000, "width": int(x_end - x_start), "height": 140,
                "viewBox": f"0 0 {int(x_end - x_start)} 140",
                "paths": [{"d": trail_d, "stroke": "#C46A52", "strokeWidth": 6, "linecap": "round", "linejoin": "round", "opacity": 0.22,
                           "draw": {"keys": tk}}]}
    margins = [
        image("m-dot-coral", V + "props/sticker-dot-coral.png", 4610, 1355, 26, rotate=12),
        image("m-tab-yellow", V + "props/tab-yellow.png", 6990, 1530, 40, rotate=-12),
        text("m-p3", "p.3", 4580, 1950, size=22, color=MUTED, rotate=8, opacity=0.75),
        image("m-dot-navy", V + "props/sticker-dot-navy.png", 8620, 1480, 24, rotate=-14),
        image("m-star-yellow", V + "props/sticker-star-yellow.png", CAL_L + 797, 1665, 40, rotate=16),
    ] + margin_bits() + [
    ]
    layout["decor"] = [{"id": "trail", "elements": [trail_el]}, {"id": "margins", "elements": margins}]

    # ---------------- 路线 ----------------
    lp = l_route(op, route)
    cam = route["camera"]["keys"]
    route["camera"]["keys"] = op.cam + [k for k in cam if OUT_T < k["t"] <= L_T] + lp.cam
    z = route["zig"]
    z["path"] = op.path + [k for k in z["path"] if OUT_T < k["t"] < L_T] + lp.path
    # 原路线 71.95 处的停点和 580.2 处的停点由新路线给出
    z["actions"] = op.acts + [a for a in z["actions"] if a["start"] >= OUT_T - 1e-6 and a["end"] <= L_T + 1e-6] + lp.acts
    z["holds"] = op.holds + [h for h in z["holds"] if h["start"] >= OUT_T and h["end"] <= L_T] + lp.holds
    z["source"]["items"]["pointer"] = {"src": A + "pointer.png", "dx": -21, "dy": -13, "width": 230, "rotate": -22,
                                       "transformOrigin": "9% 50%"}
    z["source"]["items"]["pointer-up"] = {"src": A + "pointer.png", "dx": -21, "dy": -13, "width": 230, "rotate": -UP_ANGLE,
                                          "transformOrigin": "9% 50%"}
    route["sfx"] = sorted(op.sfx, key=lambda s: s["at"])

    probs = selfcheck(route) + selfcheck(route, 580.2, 625.0)
    for pr in probs:
        print("自查：", pr)
    print(f"开头：镜头关键帧 {len(op.cam)}，小炸路线 {len(op.path)}，动作 {len(op.acts)}，道具 {len(op.holds)}，音效 {len(op.sfx)}")
    print(f"第三页站点元素 {len(page3['elements'])}（新 {len(new)}、保留占位块 {len(keep)}）")
    if not check_only:
        (EP / "layout.json").write_text(json.dumps(layout, ensure_ascii=False, indent=1) + "\n")
        (EP / "route.json").write_text(json.dumps(route, ensure_ascii=False, indent=1) + "\n")
        print("已写 layout.json、route.json")


if __name__ == "__main__":
    main()
