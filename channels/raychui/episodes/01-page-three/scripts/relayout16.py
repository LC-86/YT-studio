"""#13 全片 v4：把 build13_full 搭好的数据（v3 的 24500×3700 三行画布）搬到 16:9 画布上，四行蛇形。

    python3 scripts/relayout16.py --still <输出目录>     # 只出全景静帧用的数据（镜头停在全景、小炸站在片尾位置）
    python3 scripts/relayout16.py --full <输出目录>      # 全片数据（layout、route、words），之后用 npm run outro 接片尾结束语

画布 13600×7650（16:9），成片 1920×1080。四行，相邻行方向相反：
    第 1 行 →  第三页（开头 P01–P05 整段平移，取景不变；片尾 L 章回到这里）
    第 2 行 ←  C、D（站内横向镜像：停留点、物件组的次序左右翻过来，组内和物件本身不翻）
    第 3 行 →  首页一组（H、首页、速度线索，平移）、I（镜像）
    第 4 行 ←  J、K（平移）
K 讲完后小炸坐纸飞机飞回第 1 行第三页（全片唯一一次快速移动），其余换行都是行尾走斜坡到下一行行首。

镜头 scale 按画面高度乘 1.5（1080 高；画布 1 像素对画面 1 像素），同一取景覆盖的画布范围不变。

v4 针对可读性自查另做的几处小改（各自在常数旁写了原因）：FREE / NUDGE / SHIFT（个别卡的位置）、
ZIG_STEPS（小炸补一步）、CLOCKS（计时牌翻牌时刻）、REVEAL_AT（J 站装饰到站才显现）、LINGER（镜头在计时牌上多停）、
SOFTEN_WINDOWS（三段站内小摆放缓）、ACCENT（F 章 HS_R 那一站镜头缓推）。

v5（第二轮检查后）另加：PLACE / MOVE（镜像站里几件物件改位，让显现物在手边、读序和口播一致）、APPROACH_FROM_LEFT（I 站三张方案卡
改从左边铺开）、J_DECO（J 站装饰缩小挪进取景）、BEATS（几段站内走位改写，见 reach16.py 自查）、DOODLES（转场空纸上的小物件）、
站标题和大图标只在片尾拉远时淡入（TITLES_IN）、纸飞机改成放在 K 站旁边、问句说完才起飞（PLANE_*）、落地后展开成邮件卡（EMAIL_*）、
片尾取景（FINAL_FRAME）、全景多停（OUTRO_AT）、纸飞机和片尾的音效（plane_sfx / END_SFX）。

v6（主编对全片 v5 的意见第 1–4 条）：开场第三页拆层、由小炸逐项带出（opening_v6、BEATS 第一条、OPEN_SFX）；
片尾说完即拉远、全景成形即起跳（PULL、OUTRO_AT、TITLES_IN）；全景里没有橙色路线（不再生成 route-trail，第三页路线涂线拉远时淡出 TRAIL_OUT）。
"""

import bisect
import copy
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EP = HERE.parent
sys.path.insert(0, str(HERE))

import readcheck13 as rc  # noqa: E402  元素尺寸（部件、文字）沿用自查脚本的算法

W, H = 13600, 7650
FRAME = {"width": 1920, "height": 1080}
KS = FRAME["height"] / 720  # 镜头 scale 倍数
ROW = {1: 1800, 2: 3100, 3: 4850, 4: 6600}  # 各行地面 y。第 1、2 行间距受 T1（3.9 秒）的坡度限制，其余两档相同；整体下移 200 让上下留白相当
LANE_X = 420  # 画布左侧留给纸飞机的竖向通道（小炸脚底 x）
Y3 = {"page": 2050, "up": 1150, "low": 2900}  # v3 的三条地面

# ----------------------------------------------------------------------
# 各块的搬法：move = 平移 (dx, dy)；mirror = x' = A − x、y' = y + dy
# 时间窗：小炸和镜头在这段时间里按本块搬
# ----------------------------------------------------------------------
DX_P = 1900  # 第三页右沿镜头 11687 → 13587
A_CD = 24050  # C 的入口 12490 → 11560：第三页出口 13110 往左下 1550（坡度 0.84）
DX_H = -16904  # 首页入口 20940 → 4036：D 出口 1850 往右下 2186（T3 先平走一小段再下坡，见 CAM_HOLD）
A_I = 30116  # I：入口 22200 → 7916（首页出口 6516 往右 1400，同一行；和速度线索一站隔开 700，互不入镜）
DX_JK = -5924  # J 入口 15550 → 9626（I 出口 11916 往左下 2290，先平走再下坡，见 CAM_HOLD）

BLOCKS = {
    "P": {"kind": "move", "dx": DX_P, "dy": ROW[1] - Y3["page"], "stations": ["page3", "l"], "decor": ["trail", "margins"]},
    "CD": {"kind": "mirror", "A": A_CD, "dy": ROW[2] - Y3["up"], "stations": ["c", "d"]},
    "HOME": {"kind": "move", "dx": DX_H, "dy": ROW[3] - Y3["page"], "stations": ["home", "ef", "h"]},
    "I": {"kind": "mirror", "A": A_I, "dy": ROW[3] - Y3["low"], "stations": ["i"]},
    "JK": {"kind": "move", "dx": DX_JK, "dy": ROW[4] - Y3["low"], "stations": ["j", "k"]},
}

# 时间窗（秒）。站间走路段另算（TRANSITIONS）。
OUT_T = 71.95
END = 623.3
WINDOWS = [
    ("P", 0.0, OUT_T),
    ("CD", 75.85, 196.175),
    ("HOME", 202.45, 443.8),
    ("I", 447.45, 494.1),
    ("JK", 500.55, 583.4),
    ("P", 591.35, END),
]
# 站间：起止时刻、从哪块到哪块（起点按前一块搬、终点按后一块搬）
TRANSITIONS = [
    ("T1", 71.95, 75.85, "P", "CD"),
    ("T3", 196.175, 202.45, "CD", "HOME"),  # 提前 1.625 秒起步：D 章 present 做完、原来站着说话的那段改成边走边说
    ("T4", 443.8, 447.45, "HOME", "I"),  # 同一行往右 700
    ("T5", 494.1, 500.55, "I", "JK"),
    ("T7", 583.4, 591.35, "JK", "P"),  # 纸飞机
]


def fx(block, x):
    b = BLOCKS[block]
    return b["A"] - x if b["kind"] == "mirror" else x + b["dx"]


def fy(block, y):
    return y + BLOCKS[block]["dy"]


def block_at(t):
    for name, a, z in WINDOWS:
        if a - 1e-9 <= t <= z + 1e-9:
            return name
    return None


# ======================================================================
# 布局
# ======================================================================
def top_box(el, ox, oy):
    """顶层元素的画布外框（不含动画）。"""
    (w, h), _ = rc.expand(el)
    x = ox + (el.get("x", 0) if isinstance(el.get("x", 0), (int, float)) else 0)
    y = oy + (el.get("y", 0) if isinstance(el.get("y", 0), (int, float)) else 0)
    return [x, y, x + w, y + h]


def flip_path(el):
    """路径元素左右翻转几何（线条不是文字，可以翻）。d 里只有 M/L/C/Q 绝对坐标数对。"""
    vb = el.get("viewBox")
    vw = float(vb.split()[2]) if vb else el["width"]
    for p in el["paths"]:
        toks = p["d"].replace(",", " ").split()
        out, nums = [], []
        for tk in toks:
            if tk[0].isalpha():
                out.append(tk)
            else:
                nums.append(tk)
                out.append(None)
        k = 0
        for i, tk in enumerate(out):
            if tk is None:
                v = float(nums[k])
                out[i] = f"{vw - v:.1f}" if k % 2 == 0 else nums[k]
                k += 1
        p["d"] = " ".join(out)


def neg_track(tr):
    if isinstance(tr, (int, float)):
        return -tr
    if isinstance(tr, dict) and "keys" in tr:
        tr = copy.deepcopy(tr)
        for k in tr["keys"]:
            k["v"] = -k["v"]
        return tr
    return tr


FREE = {  # 叠放在别的卡上、但自己单独定位的卡（不跟着下面那张走）
    "P07-essay",
    "P14-prompt",  # 压在分析图上，SHIFT 要单挪它
}


def anchors(boxes, els, groups=()):
    """每个物件跟着谁走：返回 根下标列表。
    - groups 里列的一组：整组当一个单位（组内左到右次序不变）；
    - 贴在别的物件上的（外框 ≥70% 落在一个更大的物件里：圈、划线、高亮、叠放的卡）跟着那个物件；
    - 紧贴在卡上方或下方的字（上下间隙 ≤ 40、横向 ≥ 50% 在卡的范围内）是卡的标注，跟着卡。
    其余各自为单位。"""
    n = len(boxes)
    area = [(b[2] - b[0]) * (b[3] - b[1]) for _, b in boxes]
    ids = {boxes[i][0]: i for i in range(n)}
    parent = list(range(n))
    in_group = {}
    for gi, g in enumerate(groups):
        idx = [ids[e] for e in g if e in ids]
        for k in idx:
            in_group[k] = idx[0]
            parent[k] = idx[0]
    for i in range(n):
        if i in in_group or boxes[i][0] in FREE:
            continue
        bi = boxes[i][1]
        best = None
        for j in range(n):
            if j == i or area[j] <= area[i]:
                continue
            bj = boxes[j][1]
            ov = max(0, min(bi[2], bj[2]) - max(bi[0], bj[0])) * max(0, min(bi[3], bj[3]) - max(bi[1], bj[1]))
            if ov >= 0.7 * area[i]:
                if best is None or area[j] < area[best]:
                    best = j
        if best is None and els[i]["type"] == "text":
            for j in range(n):
                if j == i or els[j]["type"] == "text" or area[j] <= area[i]:
                    continue
                bj = boxes[j][1]
                gap = max(bj[1] - bi[3], bi[1] - bj[3])
                hx = max(0, min(bi[2], bj[2]) - max(bi[0], bj[0]))
                if gap <= 40 and hx >= 0.5 * (bi[2] - bi[0]):
                    if best is None or area[j] < area[best]:
                        best = j
        if best is not None:
            parent[i] = best

    def root(i):
        seen = set()
        while parent[i] != i and i not in seen:
            seen.add(i)
            i = parent[i]
        return i

    return [root(i) for i in range(n)]


NUDGE = {  # 镜像后个别单位的横向微调（画布像素）：小炸的轮廓左右不对称（头发偏一边），镜像后挡字的多少会变
    "P06-breakthrough": -35,  # 小炸站在它右边，挡 3%（v3 刚好不挡）
    "P07-essay": 0,  # 镜像后小炸朝右拍出这张卡，卡挪到他右手边（v3 里他站在卡前挡 15%）
}


def mirror_station(st, A, dy, groups=()):
    """站内横向镜像：每个单位（单个物件，或 groups 里的一组）的外框换到镜像位置，物件本身不翻（字、截图照常读）；
    贴在单位上的圈、划线、标注跟着单位平移。单独镜像的线条（箭头等）翻转几何；单独镜像的物件横向滑入（translateX）方向取反。"""
    r = st["region"]
    rx, ry = r["x"], r["y"]
    els = st["elements"]
    boxes = [(e.get("id", f"#{i}"), top_box(e, rx, ry)) for i, e in enumerate(els)]
    new_rx = A - (rx + r["width"])
    new_w = r["width"]
    if new_rx < 0:  # 站点区域比物件宽，镜像后伸出画布左沿：收到画布内（物件位置不变）
        new_w += new_rx
        new_rx = 0
    roots = anchors(boxes, els, groups)
    units = {}
    for i, rt in enumerate(roots):
        units.setdefault(rt, []).append(i)
    grouped = {i for g in groups for i in range(len(els)) if boxes[i][0] in g}
    out = [None] * len(els)
    for rt, members in units.items():
        core = [i for i in members if i in grouped] or [rt]  # 组：按整组外框镜像；单个物件：按它自己的外框
        gx0 = min(boxes[i][1][0] for i in core)
        gx1 = max(boxes[i][1][2] for i in core)
        shift = (A - gx1) - gx0 + NUDGE.get(boxes[rt][0], 0)
        alone = len(members) == 1 and rt not in grouped
        for i in members:
            e = copy.deepcopy(els[i])
            e["x"] = round(boxes[i][1][0] + shift - new_rx, 1)
            if alone and e["type"] == "path":
                flip_path(e)
            if alone and "translateX" in e:
                e["translateX"] = neg_track(e["translateX"])
            out[i] = e
    st = dict(st)
    st["region"] = {**r, "x": new_rx, "y": ry + dy, "width": new_w}
    st["elements"] = out
    return st


def move_station(st, dx, dy):
    st = dict(st)
    st["region"] = {**st["region"], "x": st["region"]["x"] + dx, "y": st["region"]["y"] + dy}
    return st


SHIFT = {  # 不镜像的站里个别单位的微调（画布像素，横向；写成 (dx, dy) 时也挪上下）：贴在上面的圈、高亮、阴影跟着走（同 anchors 的判法）
    "K-gizmodo": -30,  # 小炸站在它右边（4446），头发挡 2%；他之后要走到起飞点，站位往右挪会超过走路速度上限
    "P14-prompt": 20,  # 214 秒前后卡左沿离画面左边只有 12 像素（门槛正好 12），按 1080 重出的卡图字迹边界细一点就算出画
    "L-email": -40,  # P40 邮件卡在他左边出现，v3 站位挡 4.4 秒；他的站位是回访第三页的停留点（取景要和第一次来时相同），只能挪卡
    "L-altman": (0, 16),  # 正文卡上沿压住题页底下的网址：按 1080 重出后两张图的边界细了，重叠从 2% 以内变成 4%
    # LIFT 七个标签：316 秒前后主标签左沿正好在画面边距门槛上（12 像素）
    **{f"P22-lift-{k}": 8 for k in ("title", "value-proposition", "relevance", "clarity", "anxiety", "distraction", "urgency")},
}


def shift_units(st):
    els = st["elements"]
    ids = [e.get("id", f"#{i}") for i, e in enumerate(els)]
    if not any(i in SHIFT for i in ids):
        return st
    rx, ry = st["region"]["x"], st["region"]["y"]
    boxes = [(ids[i], top_box(e, rx, ry)) for i, e in enumerate(els)]
    roots = anchors(boxes, els)

    def moved(e, s):
        dx, dy = s if isinstance(s, tuple) else (s, 0)
        e = dict(e, x=round(e.get("x", 0) + dx, 1))
        if dy:
            e["y"] = round(e.get("y", 0) + dy, 1)
        return e

    st = dict(st)
    st["elements"] = [moved(e, SHIFT[ids[roots[i]]]) if ids[roots[i]] in SHIFT else e for i, e in enumerate(els)]
    return st


def move_decor_el(e, dx, dy):
    e = dict(e)
    e["x"] = e.get("x", 0) + dx
    e["y"] = e.get("y", 0) + dy
    return e


MIRROR_GROUPS = {  # 镜像时要保持左到右次序的物件组（逐站核对）：整组换到镜像位置，组内不翻
    "c": [
        ["P08-folder-back", "P08-tab-speed", "P08-tab-altitude", "P08-tab-depth", "P08-tab-range", "P08-folder-front"],  # 四页签：速度、高度 / 深度、广度
        ["P09-ruler", "P09-flag-5m", "P09-flag-2h", "P09-routine"],  # 刻度尺：5 分钟 → 2 小时
        ["P10-template", "P10-tick", "P10-tpl-label", "P10-decisions", "P10-dec-label", "P10-alt-arrow", "P10-alt-word"],  # 模板 ↑ 决定，旁注 altitude
    ],
    "d": [
        ["P11-paragraph", "P11-letter", "P11-code"],  # 三张并列的卡：段落、信、代码（下面两张便签不属于哪一张卡，各自镜像）
        ["P12-goal", "P12-dialog", "P12-felix"],
        ["P12-version", "P12-reports"],
        ["P12-os-macos", "P12-os-linux", "P12-os-windows"],
        ["P13-moneybag", "P13-1m", "P13-fable"],  # 钱袋，右边 FABLE 300?
    ],
    "i": [
        ["I-ruler", "I-stretch-t", "I-stretch", "I-stretch-ring", "I-goal-ring"],  # 刻度尺：10 秒、5 秒 … 0.2 秒
        ["I-approach-1", "I-approach-2", "I-approach-3", "I-approach-ring"],  # 三种做法 1、2、3
    ],
}


CLOCKS = {  # v4 改的认帧动画时刻（id → clock 起止）
    # P27 计时牌：原来 “attention” 时才翻（374.48），375.5 镜头就跟小炸走了。改在两句之间翻
    # （“…tested comprehension.” 373.49 说完、“Now it’s about earning attention” 373.73 开口），正对上小炸的翻牌动作（372.62–373.62）
    "G-timer": (373.0, 373.466),
}

# v4 改成到站才显现的物件（id → 显现时刻）。v3 里它们一开始就在纸上；换成四行后，小炸从第 3 行走斜坡下到第 4 行时
# 镜头往下移，这些物件先从画面底部进来、穿过字幕胶带（成片检查规则 7：8:18–8:20 压住 24%）。改成他到 J 站、
# 黑板出现那一刻（500.78，他的动作引出）一起显现。
REVEAL_AT = {
    **{k: 500.78 for k in ("J-deco-pennant", "J-deco-pennant-1", "J-deco-pennant-2", "J-deco-clock", "J-deco-late",
                           "J-tray-back", "J-tray-front", "J-tray-label", "J-tray-text")},
}


def walk_els(els):
    for e in els:
        yield e
        yield from walk_els(e.get("children", []))


# ----------------------------------------------------------------------
# v5：镜像站里的改位。镜像只把物件组整组换到对面、组内次序不翻，小炸却翻了朝向，于是有几件显现在他身后或离手很远，
# 也有几组读序和口播反了（第二轮检查 A 的必须修 M1、建议 1 和 5；reach16.py 列出的各项）。
# ----------------------------------------------------------------------
# 写死画布位置（左上角，画布像素）的物件；宽改了的写在 PLACE_W。
# C 站开头（76–85 秒，镜头见 LINGER）：口播先讲模板、再讲月费、再讲邮件。v4 三张从左到右是邮件、收据、模板（读序反过来）。
# 改成模板缩小放在上面一排（他 75.9 秒朝左上指出），下面一排收据在他左边、邮件在他右边（77.7 秒朝左拍收据、80.4 秒朝右拍邮件）。
PLACE = {
    "P06-template": (11300, 2524),
    "P06-stop": (11150, 2565),  # 手写批注放在模板左边：他朝左上指模板时批注也在前面（放右边就在他身后）
    "P06-receipt": (11034, 2716),
    "P06-email": (11500, 2716),
    "P06-strike": (11550, 2881.7),
    "P06-soft": (11556, 2917.2),
}
PLACE_W = {"P06-template": 320}  # 400 → 320：上下两排要在取景里放得下
TEXT = {"P06-stop": "easy place\nto stop?"}  # 原来是被站点右沿挤成四行，改成两行放在模板左边
REGION_W = {"c": 6950}  # C 站区域往右放宽 450：邮件下面的手写字不被站点右沿折行
# 相对挪动（画布像素）：
MOVE = {
    "P12-os-windows": (-235, 0),  # 三平台卡：口播 Windows、macOS、Linux，Windows 先出现，换到左边（他朝右拍，在手边）
    "P12-os-macos": (235, 0),
    "P10-tick": (120, 0),  # 模板卡里的绿勾挪到卡右半，笔尖点得到（他站在卡右边朝左点）
    "I-approach-ring": (-500, 0),  # “try one of those approaches” 的圈改圈离他最近的第一张
}
APPROACH_FROM_LEFT = ("I-approach-1", "I-approach-2", "I-approach-3")  # 叠在第一张的位置出现，2、3 往右铺开（v4 叠在最远的第三张往左铺）

# J 站装饰（锦旗、钟、late!）：v4 在取景右边外面，整组缩到 0.6 挪进黑板右上的空纸，他到站拍出黑板时一起显现（REVEAL_AT）
J_DECO = ("J-deco-pennant", "J-deco-pennant-1", "J-deco-pennant-2", "J-deco-clock", "J-deco-late")
J_DECO_AT, J_DECO_SCALE = (9433, 5982), 0.6  # 组的左上角（缩放前），绕组中心缩放后约 9575–10001 × 6030–6174


def place_units(st):
    """PLACE / MOVE / APPROACH_FROM_LEFT（各站镜像或平移之后再做）。"""
    rx, ry = st["region"]["x"], st["region"]["y"]
    els = []
    for e in st["elements"]:
        i = e.get("id")
        if i in PLACE or i in MOVE or i in PLACE_W or i in TEXT or i in APPROACH_FROM_LEFT:
            e = copy.deepcopy(e)
            if i in PLACE:
                e["x"], e["y"] = round(PLACE[i][0] - rx, 1), round(PLACE[i][1] - ry, 1)
            if i in MOVE:
                e["x"], e["y"] = round(e["x"] + MOVE[i][0], 1), round(e["y"] + MOVE[i][1], 1)
            if i in PLACE_W:
                e["params"] = {**e["params"], "width": PLACE_W[i]}
            if i in TEXT:
                e["text"] = TEXT[i]
            if i in APPROACH_FROM_LEFT:
                k = APPROACH_FROM_LEFT.index(i)
                ref = next(x for x in st["elements"] if x.get("id") == "I-approach-1")["translateX"]  # v4：第一张从第三张的位置滑过来（+500）
                if k == 0:
                    e.pop("translateX", None)
                else:
                    tr = copy.deepcopy(ref)
                    for kk in tr["keys"]:
                        kk["v"] = round(-kk["v"] * k / 2, 1)
                    e["translateX"] = tr
        els.append(e)
    st = dict(st, elements=els)
    if st["id"] in REGION_W:
        st["region"] = {**st["region"], "width": REGION_W[st["id"]]}
    if st["id"] == "j":
        st = group_j_deco(st)
    return st


def group_j_deco(st):
    rx, ry = st["region"]["x"], st["region"]["y"]
    picked = [e for e in st["elements"] if e.get("id") in J_DECO]
    boxes = [top_box(e, rx, ry) for e in picked]
    x0, y0 = min(b[0] for b in boxes), min(b[1] for b in boxes)
    w, h = max(b[2] for b in boxes) - x0, max(b[3] for b in boxes) - y0
    kids = [dict(e, x=round(e["x"] + rx - x0, 1), y=round(e["y"] + ry - y0, 1)) for e in picked]
    grp = {"type": "group", "id": "J-deco", "x": round(J_DECO_AT[0] - rx, 1), "y": round(J_DECO_AT[1] - ry, 1),
           "width": round(w), "height": round(h), "scale": J_DECO_SCALE, "show": [{"from": REVEAL_AT["J-deco-pennant"]}], "children": kids}
    out, done = [], False
    for e in st["elements"]:
        if e.get("id") in J_DECO:
            if not done:
                out.append(grp)
                done = True
            continue
        out.append(e)
    return dict(st, elements=out)


# 邮件卡（L 章 590.85 秒）从落地的纸飞机那儿展开：起点缩到 EMAIL_FROM_SCALE、中心在飞机中心，0.4 秒长到原位原大；飞机同时淡出（plane_holds）
EMAIL_AT, EMAIL_GROW = 590.85, 0.4
EMAIL_FROM_SCALE = 0.4


def email_unfold(layout):
    """L-email 的入场动画改成从纸飞机展开（原来 591.58 秒原地弹出）。"""
    for st in layout["stations"]:
        rx, ry = st["region"]["x"], st["region"]["y"]
        for e in st["elements"]:
            if e.get("id") != "L-email":
                continue
            (w, h), _ = rc.expand(e)
            cx, cy = rx + e["x"] + w / 2, ry + e["y"] + h / 2
            px, py = plane_rest_center()
            t0, t1 = EMAIL_AT, round(EMAIL_AT + EMAIL_GROW, 3)

            def entry(name, keys):  # 换掉入场那几帧（592 秒前的关键帧），613 秒退场的保留
                old = [k for k in e.get(name, {}).get("keys", []) if k["t"] > 592.0]
                e[name] = {"keys": keys + old}

            e["show"] = [{"from": t0}]
            entry("opacity", [{"t": t0, "v": 0}, {"t": round(t0 + 0.15, 3), "v": 1}])
            entry("scale", [{"t": t0, "v": EMAIL_FROM_SCALE}, {"t": t1, "v": 1, "ease": "cubic"}])
            entry("translateX", [{"t": t0, "v": round(px - cx, 1)}, {"t": t1, "v": 0, "ease": "cubic"}])
            entry("translateY", [{"t": t0, "v": round(py - cy, 1)}, {"t": t1, "v": 0, "ease": "cubic"}])
            entry("rotate", [{"t": t0, "v": 4.5}, {"t": t1, "v": -1.5, "ease": "cubic"}])
            return
    raise KeyError("L-email")


# ----------------------------------------------------------------------
# v6（主编对全片 v5 第 1 条）：开场第一帧不再摆满整张季报。第三页拆成三层（make12_assets.py --v6），开场由小炸逐项带出，
# 每一项对着口播，都在他做动作时出现（规则 3）。0–1.5 秒他的动作改写见 BEATS 第一条；5.3–6.9 走路、之后各项（7.45 圈数字起）都不动。
#   0.00–0.80 slap（朝左）   0.25 空模板贴上纸（表头、空图表、表格行名）         “Say you ask…”
#   0.80–1.50 point（朝左）  1.15 HYPOTHETICAL QUARTERLY MEETING 写出来           “…AI to fill in…”
#   1.50–3.20 present（原样）1.85 上季的柱形和数字写进去                          “…last quarter’s template”
#   3.20–4.75 point（原样）  3.40 本季数字写进去、4.50 绿勾（原样）               “with this quarter’s numbers.”
#   5.30–6.90 walk（原样）   6.30 PAGE 3 页签弹出（他正走向这张纸）               “Your boss turns to page three”
# ----------------------------------------------------------------------
OPEN_DIR = "episodes/01-page-three/assets/opening-v6/"
OPEN_SHEET_AT = 0.25
OPEN_HYPO = (1.15, 1.65)
OPEN_LAST = (1.85, 2.65)
OPEN_TAB_AT = 6.3
OPEN_UNDER = ("P03-records-orders", "P03-records-tickets")
OPEN_UNDER_AT = 0.6  # 季报 0.25 贴上、0.55 落稳
OPEN_TAB = {"x": 940, "y": 42, "width": 142}  # 第三页上 (904, 6)–(1046, 50)，加 window 偏移 36（同 page3_sheet_v2 的页签）
OPEN_SFX = [  # 音效照开场原有同类的音量
    {"src": "reference/v11/assets/sfx/thump.wav", "at": round(OPEN_SHEET_AT + 0.02, 3), "volume": 0.46},  # 同 8.9 秒贴便签
    {"src": "reference/v11/assets/sfx/pop.wav", "at": OPEN_HYPO[0], "volume": 0.22},
    {"src": "reference/v11/assets/sfx/pop.wav", "at": OPEN_LAST[0], "volume": 0.22},
    {"src": "reference/v11/assets/sfx/pop-hi.wav", "at": OPEN_TAB_AT, "volume": 0.22},
]


def spring(t0, frm):
    return {"spring": {"start": t0, "damping": 12, "stiffness": 220, "mass": 0.45}, "from": frm, "to": 1}


def opening_v6(layout):
    st = next(s for s in layout["stations"] if s["id"] == "page3")
    g = next(e for e in st["elements"] if e.get("id") == "P01-page3")
    t0, t1 = OPEN_SHEET_AT, round(OPEN_SHEET_AT + 0.3, 3)
    g["show"] = [{"from": t0}]  # 贴上去：同 8.9 秒便签的样子（从上方落下、略大、转正）
    g["opacity"] = {"keys": [{"t": t0, "v": 0}, {"t": round(t0 + 0.15, 3), "v": 1, "ease": "cubic"}]}
    g["translateY"] = {"keys": [{"t": t0, "v": -40}, {"t": t1, "v": 0, "ease": "cubic"}]}
    g["scale"] = {"keys": [{"t": t0, "v": 1.06}, {"t": t1, "v": 1, "ease": "cubic"}]}
    for e in st["elements"]:  # 两张记录（25.75 秒滑出）原来藏在整张季报底下，季报不在时会露出来：等季报贴稳再放上纸（仍压在季报底下）
        if e.get("id") in OPEN_UNDER:
            e["show"] = [{"from": OPEN_UNDER_AT}]
    kids = []
    for c in g["children"]:
        if c["id"] == "P01-sheet-paper":
            c = {**c, "src": OPEN_DIR + "page3-sheet-base.png"}
            kids.append(c)
            kids.append({"type": "image", "id": "P01-last", "src": OPEN_DIR + "page3-last.png", "x": 36, "y": 36, "width": 1080,
                         "wipe": {"keys": [{"t": OPEN_LAST[0], "v": 0}, {"t": OPEN_LAST[1], "v": 1}]}, "show": [{"from": OPEN_LAST[0]}]})
            kids.append({"type": "image", "id": "P01-tab", "src": OPEN_DIR + "page3-tab.png", **OPEN_TAB,
                         "opacity": spring(OPEN_TAB_AT, 0), "scale": spring(OPEN_TAB_AT, 0.6), "show": [{"from": OPEN_TAB_AT}]})
            continue
        if c["id"] == "P01-hypothetical":
            c = {**c, "wipe": {"keys": [{"t": OPEN_HYPO[0], "v": 0}, {"t": OPEN_HYPO[1], "v": 1}]}, "show": [{"from": OPEN_HYPO[0]}]}
        kids.append(c)
    g["children"] = kids


def relayout(layout):
    layout = copy.deepcopy(layout)
    layout["canvas"] = {**layout["canvas"], "width": W, "height": H}
    owner = {s: k for k, b in BLOCKS.items() for s in b["stations"]}
    stations = []
    for st in layout["stations"]:
        b = BLOCKS[owner[st["id"]]]
        if b["kind"] == "mirror":
            st = mirror_station(st, b["A"], b["dy"], MIRROR_GROUPS.get(st["id"], ()))
        else:
            st = shift_units(move_station(st, b["dx"], b["dy"]))
        stations.append(place_units(st))
    for st in stations:
        for e in walk_els(st["elements"]):
            if e.get("id") in CLOCKS:
                e["clock"] = dict(zip(("start", "end"), CLOCKS[e["id"]]))
            if e.get("id") in REVEAL_AT and "show" not in e:
                e["show"] = [{"from": REVEAL_AT[e["id"]]}]
    layout["stations"] = stations
    opening_v6(layout)
    email_unfold(layout)
    decor = []
    for d in layout.get("decor", []):
        if d["id"] == "margins13":  # v3 下排空纸的页边小件，新画布另补
            continue
        b = BLOCKS["P"]
        els = [move_decor_el(e, b["dx"], b["dy"]) for e in d["elements"]]
        if d["id"] == "trail":  # v6：第三页下面那道淡珊瑚色的路线涂线，正文照旧，拉远时淡出，全景里看不到（主编 v5 第 4 条）
            els = [dict(e, opacity={"keys": [{"t": PULL[0], "v": 1}, {"t": TRAIL_OUT, "v": 0}]}) for e in els]
        decor.append({**d, "elements": els})
    layout["decor"] = decor
    return layout


# ======================================================================
# 路线（小炸、镜头）：块内按块搬，站间另排
# ======================================================================
def zig_pos(path, t):
    if t <= path[0]["t"]:
        return path[0]["x"], path[0]["y"]
    for a, c in zip(path, path[1:]):
        if a["t"] <= t <= c["t"]:
            u = (t - a["t"]) / max(1e-9, c["t"] - a["t"])
            return a["x"] + u * (c["x"] - a["x"]), a["y"] + u * (c["y"] - a["y"])
    return path[-1]["x"], path[-1]["y"]


def walk_pts(route, name):
    """站间走路的折线 [(t, x, y)…]：起点、（CAM_HOLD 的段）平走后的拐点、终点。"""
    _, t0, t1, _, _ = next(x for x in TRANSITIONS if x[0] == name)
    (x0, y0), (x1, y1) = endpoints(route)[name]
    if name not in CAM_HOLD:
        return [(t0, x0, y0), (t1, x1, y1)]
    sign = 1 if x1 > x0 else -1
    leg2 = abs(y1 - y0) / BENT_SLOPE
    tw = t1 - leg2 / BENT_SPEED
    return [(t0, x0, y0), (tw, x1 - sign * leg2, y0), (t1, x1, y1)]


def walk_xy(route, name, t):
    pts = walk_pts(route, name)
    for (ta, xa, ya), (tb, xb, yb) in zip(pts, pts[1:]):
        if ta - 1e-9 <= t <= tb + 1e-9:
            u = (t - ta) / (tb - ta)
            return xa + u * (xb - xa), ya + u * (yb - ya)
    return pts[-1][1], pts[-1][2]


def endpoints(route):
    """各站间走路段新的起点、终点（画布坐标）。"""
    P = route["zig"]["path"]
    out = {}
    for name, t0, t1, b0, b1 in TRANSITIONS:
        x0, y0 = zig_pos(P, t0)
        x1, y1 = zig_pos(P, t1)
        out[name] = ((fx(b0, x0), fy(b0, y0)), (fx(b1, x1), fy(b1, y1)))
    return out


# ======================================================================
# 全景用的轨迹涂线与章标题
# ======================================================================
def new_zig_xy(route, t):
    """新画布上小炸在 t 时的脚底位置：块内按块搬；站间直线（纸飞机另画）。"""
    P = route["zig"]["path"]
    blk = block_at(t)
    if blk:
        x, y = zig_pos(P, t)
        return fx(blk, x), fy(blk, y)
    for name, t0, t1, b0, b1 in TRANSITIONS:
        if t0 <= t <= t1:
            return walk_xy(route, name, t)
    return new_zig_xy(route, END)


def trail_points(route, t0, t1, step=0.25, below=28):
    pts = []
    t = t0
    while t <= t1 + 1e-9:
        x, y = new_zig_xy(route, t)
        if not pts or math.hypot(x - pts[-1][0], y + below - pts[-1][1]) > 40:
            pts.append((x, y + below))
        t += step
    return pts


def d_of(pts):
    return "M " + " ".join(f"{x:.0f} {y:.0f}" for x, y in pts)


# 纸飞机航线（小炸脚底点）：v5 起点是飞机在 K 站旁边平放的位置（星图左边，不压清单），起飞后往左再沿画布左侧空纸往上，
# 从第 1 行上方往右，在第三页左沿落到地面，滑到 L 章第一个停留点。全程不压在要读的东西上（placement_report 核对）。
PLANE = [(2440, 6600), (1700, 6500), (1000, 6150), (560, 5500), (430, 4700), (420, 2500), (560, 1800), (950, 1480),
         (5500, 1430), (6250, 1800), (8100, 1800)]


def polyline_len(pts):
    return sum(math.hypot(x1 - x0, y1 - y0) for (x0, y0), (x1, y1) in zip(pts, pts[1:]))


def resample(pts, step):
    """沿折线每 step 取一点（含两端）。"""
    out = [pts[0]]
    carry = 0.0
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        seg = math.hypot(x1 - x0, y1 - y0)
        d = step - carry
        while d <= seg:
            u = d / seg
            out.append((x0 + u * (x1 - x0), y0 + u * (y1 - y0)))
            d += step
        carry = seg - (d - step)
    if out[-1] != pts[-1]:
        out.append(pts[-1])
    return out


TRAIL_OUT = 621.6  # 第三页路线涂线拉远开始后 1 秒淡没（此时画面约放宽到 2.4 倍，标题才开始淡入）


def trail_decor(route, below=28):
    """v6 起不再放进数据（主编 v5 第 4 条：全景里不要橙色路线），留作 v4、v5 数据的出处。
    v11 式轨迹涂线：走路段一条连续线（两笔：深珊瑚 + 珊瑚），纸飞机那段画虚线。全景尺度下要看得见，线宽按全景算。"""
    to_plane = trail_points(route, 0, PLANE_WALK[0], below=below) + [(PLANE[0][0], PLANE[0][1] + below)]  # 走到平放的飞机那儿
    walk = d_of(to_plane) + " " + d_of(trail_points(route, T7[2], END, below=below))  # 纸飞机那段断开
    pts = [(x, y + below) for x, y in resample(PLANE, 60)]
    dash = " ".join(f"M {pts[i][0]:.0f} {pts[i][1]:.0f} L {pts[i + 1][0]:.0f} {pts[i + 1][1]:.0f}" for i in range(0, len(pts) - 1, 2))
    paths = [
        {"d": dash, "stroke": "#C46A52", "strokeWidth": 22, "linecap": "round", "opacity": 0.8},
        {"d": walk, "stroke": "#C46A52", "strokeWidth": 30, "linecap": "round", "linejoin": "round", "opacity": 0.85},
        {"d": walk, "stroke": "coral", "strokeWidth": 17, "linecap": "round", "linejoin": "round", "opacity": 0.9},
    ]
    return {"id": "route-trail", "elements": [{"type": "path", "id": "route-trail-full", "x": 0, "y": 0, "width": W, "height": H,
                                                "viewBox": f"0 0 {W} {H}", "paths": paths}]}


# ----------------------------------------------------------------------
# 站标题与大图标：按站标（全景里看得出的 7 处），每站一个标题、一个大图标，成组放在各行镜头都拍不到的空纸上，
# 紧挨该站的起点一侧（小炸进站的那头）。标题用频道手写标题字体（marker = Permanent Marker），字号一致；片名大一级。
# 文字全部取自审稿正文里已有的说法。
# ----------------------------------------------------------------------
INK = "#22324F"
LABEL = 200
EPISODE = 380
LABELS = [  # (id, 文字, x, y, 字号, 对齐)：对齐 right 时 x 是右沿
    ("label-episode", "Page three", 1300, 300, EPISODE, "left"),  # 片名；“Your boss turns to page three” / “Back to page three.”
    ("label-page3", "\u201cWhy did this drop?\u201d", 1340, 760, LABEL, "left"),  # 第三页（A、B、L）
    ("label-d", "Keep the apps\nfrom crashing", 5600, 1880, LABEL, "right"),  # D 从 C/D 交界（小炸 5663）往左讲
    ("label-c", "Speed,\naltitude,\ndepth,\nrange", 12300, 2600, LABEL, "left"),  # C 从第 2 行右端开始
    ("label-home", "The home page", 2950, 3500, LABEL, "left"),  # 首页一组（E–H），入口 4036
    ("label-i", "A much harder\ntarget", 8550, 3640, LABEL, "left"),  # I 从左端 7916 开始。v5 从第 3 行下面挪到上面（和首页标题同样放在本行上方），免得读成第 4 行 J 的标题
    ("label-j", "Out of your league?", 11150, 5850, LABEL, "left"),  # J 从右端 9626 开始
    ("label-k", "No telescope of his own", 4840, 7090, LABEL, "right"),  # K 从右端 4649 开始
]


def label_el(id_, text, x, y, size, align):
    el = {"type": "text", "id": id_, "text": text, "x": x, "y": y,
          "font": {"family": "marker", "size": size, "color": INK, "lineHeight": 1.0}, "style": {"whiteSpace": "pre-line"}}
    if align == "right":
        w, _ = rc.text_size(el)
        el["x"] = round(x - w)
    return el


def icons():
    import doodle16 as dd  # noqa: PLC0415
    return [
        dd.quarterly_report("icon-page3", 4500, 290),  # 季报第三页
        dd.stairs("icon-d", 3150, 1880, k=0.85),  # 一级一级往上
        dd.tab_folder("icon-c", 12780, 3470, k=0.9),  # 四个页签：速度、高度、深度、广度
        dd.browser("icon-home", 4700, 3450, w=820, h=480),  # 网站首页
        dd.stopwatch("icon-i", 10100, 3540, k=0.85),  # 秒表（v5 随标题挪到第 3 行上方）
        dd.blackboard_track("icon-j", 11150, 6170, k=1.35),  # 黑板 + 跑道
        dd.starfield("icon-k", 5050, 7090, w=2800, h=480),  # 星空 + 光变曲线
    ]


# v5：站标题、片名、大图标是全景的注解，片中不在纸上（v4 在换行斜坡和飞行时从画面里掠过），片尾拉远时淡入。
# v6：随片尾提前 2.6 秒（PULL），仍是拉远开始 1.0 秒后起、全景成形时淡入完（main 里核对和 PULL 对得上）
TITLES_IN = (621.6, 623.3)


def titles_decor(fade=True):
    els = [label_el(*row) for row in LABELS] + icons()
    if fade:
        for e in els:
            e["opacity"] = {"keys": [{"t": TITLES_IN[0], "v": 0}, {"t": TITLES_IN[1], "v": 1}]}
    return {"id": "station-labels", "elements": els}


# v5：转场里只有小炸和空纸的几段（第二轮检查 A 建议 3、B 新问题 6），放一件和下一章有关的小物件（不写字），从头就在纸上，
# 位置只在那段走路时进画（vis 自查）。全景里也看得到，当作沿途的小记号。
# 摆位还核对过：放上纸后在画内时，小炸身体（含头发）离它 30 画布像素以上；有字幕时不进胶带区；离全片其他内容（含片尾才出的标题、图标）70 以上。
# 网页小图在 D → 首页斜坡（200.3–201.8 秒）会从画面左下角、贴着字幕胶带左端滑过：这块空纸正是斜坡镜头斜着扫过的地方，
# 挪到哪里都躲不开（扫过 H 站和首页之间的空纸）。所以它等斜坡走完、镜头停在首页（取景 x ≥ 3314，拍不到它）、小炸在说话时才放上纸，
# 之后到 377 秒前镜头都拍不到它。页边装饰的显现只要求小炸在做动作（规则 3）。
DOODLE_H_FROM = 203.5


def doodles():
    import doodle16 as dd  # noqa: PLC0415
    return {"id": "transition-doodles", "elements": [
        dd.tab_folder("doodle-c", 11480, 2230, k=0.42),  # T1 第三页 → C（73.5–75.1 秒进画；C 站开头的取景上沿 2506 之上，不跟模板挤在一起；小炸 74.9 秒从它右下角走过，往左上让开）：四个页签，C 章讲速度、高度、深度、广度
        dd.quarterly_report("doodle-e", 3600, 3775, k=0.36, page_no=False),  # T3 D → 首页（200.0–202.1 秒进画；小炸 201 秒从它左边走过，不碰；在 THE HOME PAGE 标题框下方 75，全景里不顶着标题）：柱子掉下去，E 章问转化率为什么掉
        {**dd.browser("doodle-h", 2760, 4220, k=0.4), "show": [{"from": DOODLE_H_FROM}]},  # H 章开头（377.3–382.4 秒进画，走向 H 站；在小炸头顶之上，他走过和 413 秒回来时都不碰它）：网站首页，H 章讲做首页、做演示
        dd.chalkboard("doodle-j", 9720, 5350, k=0.45),  # T5 I → J 斜坡（约 498.1–499.5 秒，从画面左边进、上边出，不经过字幕带；在斜坡线左上方，不贴小炸头发）：J 章讲黑板上的两道题
    ]}


# ======================================================================
# 全景静帧
# ======================================================================
def full_view_key(t=0.0):
    return {"t": t, "x": W / 2, "y": H / 2, "scale": FRAME["height"] / H}


def still_route(route):
    """镜头停在全景、小炸站在片尾位置（第三页 L 章最后一个停留点）做 idle：只用来渲全景静帧。"""
    x, y = zig_pos(route["zig"]["path"], END)
    r = copy.deepcopy(route)
    r["frame"] = FRAME
    r["camera"] = {"keys": [full_view_key()]}
    r["zig"]["path"] = [{"t": 0, "x": fx("P", x), "y": fy("P", y)}]
    r["zig"]["actions"] = [{"action": "idle", "facing": "left", "start": 0, "end": route["duration"]}]
    r["zig"]["holds"] = []
    r["sfx"] = []
    r.pop("audio", None)
    return r


# ======================================================================
# 镜头覆盖图：各站停留期间镜头看到过的画布范围（站间走路和片尾全景不算），用来找放章标题、大物件和纸飞机航线的空纸
# ======================================================================
def new_camera(route, t):
    """块内时刻的新镜头 (x, y, scale@1080)。站间返回 None。"""
    import build12_opening as b  # noqa: PLC0415
    blk = block_at(t)
    if not blk:
        return None
    x, y, s = b.sample_cam(route["camera"]["keys"], t)
    return fx(blk, x), fy(blk, y), s * KS


def coverage_map(layout_new, route, out_png, cell=25, step=0.1):
    import numpy as np  # noqa: PLC0415
    from PIL import Image, ImageDraw  # noqa: PLC0415
    gw, gh = W // cell, H // cell
    cov = np.zeros((gh, gw), bool)
    t = 0.0
    while t <= END:
        c = new_camera(route, t)
        if c:
            x, y, s = c
            hw, hh = FRAME["width"] / 2 / s, FRAME["height"] / 2 / s
            x0, x1 = max(0, int((x - hw) / cell)), min(gw, int((x + hw) / cell) + 1)
            y0, y1 = max(0, int((y - hh) / cell)), min(gh, int((y + hh) / cell) + 1)
            cov[y0:y1, x0:x1] = True
        t += step
    img = Image.new("RGB", (gw, gh), (250, 246, 236))
    px = img.load()
    for j in range(gh):
        for i in range(gw):
            if cov[j, i]:
                px[i, j] = (215, 215, 225)
    d = ImageDraw.Draw(img)
    for st in layout_new["stations"]:
        rx, ry = st["region"]["x"], st["region"]["y"]
        for e in st["elements"]:
            bx = top_box(e, rx, ry)
            d.rectangle([bx[0] / cell, bx[1] / cell, bx[2] / cell, bx[3] / cell], outline=(40, 70, 160))
    for k, v in ROW.items():
        d.line([0, v / cell, gw, v / cell], fill=(200, 120, 90))
    img = img.resize((gw * 3, gh * 3), Image.NEAREST)
    img.save(out_png)
    return cov


# ======================================================================
# 摆放自查：标题、图标是否落在镜头拍不到的空纸上；航线和站间斜坡有没有压到内容；各行镜头有没有拍进别的行
# ======================================================================
def deco_boxes():
    out = []
    for e in titles_decor()["elements"]:
        if e["type"] == "text":
            w, h = rc.text_size(e)
        else:
            w, h = e["width"], e["height"]
        out.append((e["id"], [e["x"], e["y"], e["x"] + w, e["y"] + h]))
    return out


def seg_box_dist(p, q, b):
    """线段 pq 到矩形 b 的最近距离（采样）。"""
    n = max(2, int(math.hypot(q[0] - p[0], q[1] - p[1]) / 10))
    best = 1e9
    for i in range(n + 1):
        u = i / n
        x, y = p[0] + u * (q[0] - p[0]), p[1] + u * (q[1] - p[1])
        dx = max(b[0] - x, 0, x - b[2])
        dy = max(b[1] - y, 0, y - b[3])
        best = min(best, math.hypot(dx, dy))
    return best


def element_boxes(layout_new, at=None):
    """各站元素外框；at 给时刻时只算那时在画面上的（show 窗口）。"""
    out = []
    for st in layout_new["stations"]:
        rx, ry = st["region"]["x"], st["region"]["y"]
        for e in st["elements"]:
            if at is not None and e.get("show"):
                if not any(w.get("from", -1) <= at <= w.get("to", 1e9) for w in e["show"]):
                    continue
            out.append((st["id"], e["id"], top_box(e, rx, ry)))
    return out


def placement_report(layout_new, route, cov, cell=25):
    lines = []
    els = element_boxes(layout_new)
    deco = deco_boxes()
    walks = {k: v for k, v in endpoints(route).items() if k != "T7"}
    for did, b in deco:
        x0, y0 = max(0, int(b[0] / cell)), max(0, int(b[1] / cell))
        x1, y1 = min(cov.shape[1], int(b[2] / cell) + 1), min(cov.shape[0], int(b[3] / cell) + 1)
        seen = int(cov[y0:y1, x0:x1].sum())
        hit = [e for s, e, eb in els if eb[0] < b[2] + 40 and eb[2] > b[0] - 40 and eb[1] < b[3] + 40 and eb[3] > b[1] - 40]
        d_plane = min(seg_box_dist(p, q, b) for p, q in zip(PLANE, PLANE[1:]))
        d_walk = min((seg_box_dist(p, q, b), k) for k, (p, q) in walks.items())
        bad = seen or hit or b[0] < 0 or b[1] < 0 or b[2] > W or b[3] > H or d_plane < 80 or d_walk[0] < 80
        lines.append(f"{'✗' if bad else '✓'} {did:14s} {[round(v) for v in b]}  镜头拍到格数 {seen}  贴近元素 {hit[:3]}  "
                     f"离航线 {d_plane:.0f}  离斜坡 {d_walk[0]:.0f}({d_walk[1]})")
    for (a, ba), (c, bc) in [(x, y) for i, x in enumerate(deco) for y in deco[i + 1:]]:
        if ba[0] < bc[2] and ba[2] > bc[0] and ba[1] < bc[3] and ba[3] > bc[1]:
            lines.append(f"✗ 重叠：{a} 与 {c}")
    # 航线压到的元素（全景时刻在画面上的）
    hits = set()
    for x, y in resample(PLANE, 20):
        for s, e, eb in element_boxes(layout_new, at=END):
            if eb[0] - 20 <= x <= eb[2] + 20 and eb[1] - 20 <= y + 28 <= eb[3] + 20:
                hits.add(e)
    lines.append(f"{'✗' if hits else '✓'} 纸飞机航线压到的元素：{sorted(hits) or '无'}  航线长 {polyline_len(PLANE):.0f}")
    # 各块停留期间镜头拍进别的块的元素
    owner = {s: k for k, b in BLOCKS.items() for s in b["stations"]}
    worst = {}
    t = 0.0
    while t <= END:
        c = new_camera(route, t)
        if c:
            x, y, sc = c
            hw, hh = FRAME["width"] / 2 / sc, FRAME["height"] / 2 / sc
            blk = block_at(t)
            for s, e, eb in element_boxes(layout_new, at=t):
                if owner[s] == blk:
                    continue
                ox = min(eb[2], x + hw) - max(eb[0], x - hw)
                oy = min(eb[3], y + hh) - max(eb[1], y - hh)
                if ox > 0 and oy > 0:
                    key = (blk, s, e)
                    worst[key] = max(worst.get(key, (0, 0))[0], ox * oy), round(t, 1)
        t += 0.1
    if worst:
        for (blk, s, e), (area, tt) in sorted(worst.items(), key=lambda kv: -kv[1][0])[:12]:
            lines.append(f"✗ {blk} 停留时镜头拍进 {s}/{e}：最大 {area:.0f} 平方像素（{tt}s）")
    else:
        lines.append("✓ 各块停留期间镜头没拍进别的块")
    return lines


# ======================================================================
# 整条路线：块内按块搬（镜头 scale × KS、镜像块小炸朝向翻转），站间斜坡重排，K→第三页纸飞机，片尾拉到全景
# ======================================================================
FPS_KEYS = 30  # 生成的镜头关键帧密度（每秒）
LAST_WORD = 620.58  # 本期最后一句字幕撤下（最后一个词 “over.” 620.23 说完）
HOLD_FROM = 620.0  # v3 在这之后已开始收尾拉远；新片在这里先停住
# v6（主编对全片 v5 第 2、3 条：不要“空白等待”，即同一时段既无口播、又无画面动作、又无镜头变化）：
# - 最后一个词 620.23 说完，620.3 小炸欢呼（下蹲起跳），620.6 镜头开始拉远（v5 是说完后干等 3 秒，623.2 才拉）；
#   拉远时长不变（2.7 秒），623.3 全景成形；
# - 全景成形那一刻小炸就起跳（OUTRO_AT = PULL[1]），跳到镜头前 1.1 秒，1.3 秒开口（v5 全景停 3 秒才跳，开口在 630.2）。
#   全景在结束语的 12 秒里一直在他身后。
# 最后的卡 618.1 出现，独留到拉远开始约 2.5 秒（v5 约 5.1 秒；审稿原要独留 5 秒），见《整片制作记录》v6“需主编确认”。
PULL = (620.6, 623.3)  # 拉到全景（小炸欢呼引出，检查规则 2 认 wave / cheer 为拉远的原因）
OUTRO_AT = PULL[1]  # 小炸起跳（npm run outro --at），结束语录音 OUTRO_AT + 1.3 开始
# 最后一句到拉远前的取景（617.6 秒起）：第三页整张（左沿的 Q3 BUSINESS REVIEW、上沿的 PAGE 3 页签）、末卡、小炸都在画内，
# 末卡底边 1806 在字幕胶带上沿 1813 之上。v4 沿用 v3 的取景，切掉了标题开头和页签上半
FINAL_FRAME = (7272, 1534, 1.14)
END_SFX = [  # 片尾：欢呼（起跳最高点）、拉远（音量与片中同类一致）。起跳、挥手等在结束语素材 outro.json 里
    {"src": "reference/v11/assets/sfx/pop-hi.wav", "at": round(PULL[0] - 0.3 + 0.45, 3), "volume": 0.3},
    {"src": "reference/v11/assets/sfx/whoosh.wav", "at": round(PULL[0] + 0.25, 3), "volume": 0.24},
]
# 小炸先起步、镜头停在站内最后的取景等到 hold 再跟：站末的卡要读够（T3：D 章 FABLE 300? 195.6 出现，要读到 198.1；
# T5：I 章够不着的小人 493.8 出现，要读到 496.3）。等的时候小炸先沿本行地面平走，再拐下坡（坡度 BENT_SLOPE、横向 BENT_SPEED），
# 这样他不会在镜头动之前就从画面底边走出去。zoom：等的那段镜头绕 anchor（画面坐标）慢慢拉远到原来的几倍（小炸走开，规则 2 允许）。
BENT_SLOPE, BENT_SPEED = 0.92, 415.0
CAM_HOLD = {"T3": {"hold": 198.1}, "T5": {"hold": 496.3, "zoom": 0.6, "anchor": (760, 256)}}
T7 = next(t for t in TRANSITIONS if t[0] == "T7")
# 纸飞机（动作库 plane_takeoff / plane_fly / plane_land，道具图见期目录 plane/README.md），v5：
# - 飞机从头就折好平放在 K 站星图左边（holds 的 onPage：拿起之前放在拿起那一刻的位置），他平时站在纸上；
# - 583.4 起边问 “what’s causing that star to dim?” 边走到飞机那儿（镜头跟着左移，光变曲线和问号还在画内），
#   问句说完（586.19）的下一拍 586.2 踩进飞机起跳；起飞 0.7 秒（约 586.72 离地）、飞、落地 0.6 秒（590.32 触地，
#   正好在 “Somebody emails you:” 和引语 “Could you…” 之间的停顿里）；
# - 飞行段受口播卡着：要等问句说完才起飞，落地要在 “Somebody emails you:” 说完（589.91）前后、邮件卡出现之前，
#   全程只有约 3.5 秒，所以比 v4（5.85 秒）快，镜头拉得更远（PLANE_SCALE），拉远、推回也更快（plane_cam）；
# - 落地后放下（PLANE_PUT），飞机在纸上 0.3 秒淡出（PLANE_FADE），同时邮件卡从飞机的位置展开（EMAIL_AT，layout 里的 email_unfold）。
PLANE_WALK = (583.4, 586.2)
PLANE_BEATS = {"takeoff": (586.2, 586.9), "fly": (586.72, 590.2), "land": (590.2, 590.8)}
PLANE_PUT, PLANE_FADE = 590.8, 0.3
PLANE_GONE = round(PLANE_PUT + PLANE_FADE, 3)
PLANE_PAN = (2953, 6303.4, 0.973)  # 走到飞机那儿时的取景：小炸和飞机（2187–2725）、光变曲线和问号（到 3719）都在画内
PLANE_TA, PLANE_TD = 0.6, 0.9  # 飞行段加速、减速时长
PLANE_ITEMS = {  # zig.height 500 时的挂法（plane/README.md）
    "plane-back": {"src": "episodes/01-page-three/assets/plane/back.png", "anchor": "feet", "behind": True,
                   "dx": -285.13, "dy": -173.0, "width": 538.22, "transformOrigin": "52.976% 83.026%"},
    "plane-front": {"src": "episodes/01-page-three/assets/plane/front.png", "anchor": "feet",
                    "dx": -285.13, "dy": -173.0, "width": 538.22, "transformOrigin": "52.976% 83.026%"},
}
PITCH_K, PITCH_MAX = 0.35, 14.0  # 俯仰 = 航线切线角 × 0.35，不超过 ±14°（他本人不跟着转）


def plane_rest_center():
    """落地放下时飞机（朝右、俯仰 0）在画布上的中心：脚底在航线终点，挂法见 PLANE_ITEMS（zig.height 500 时单位即画布像素）。"""
    it = PLANE_ITEMS["plane-front"]
    x, y = PLANE[-1]
    h = it["width"] * 542 / 1400  # 道具图 1400×542
    return x + it["dx"] + it["width"] / 2, y + it["dy"] + h / 2


def smoother(u):
    u = min(1.0, max(0.0, u))
    return u * u * u * (u * (6 * u - 15) + 10)


def cam_v3(route, t):
    import build12_opening as b  # noqa: PLC0415
    return b.sample_cam(route["camera"]["keys"], t)


def cam_block(route, blk, t):
    x, y, sc = cam_v3(route, t)
    return fx(blk, x), fy(blk, y), sc * KS


def frange(t0, t1, step):
    n = int(math.floor((t1 - t0) / step + 1e-9))
    return [t0 + i * step for i in range(1, n + 1) if t0 + i * step < t1 - 1e-6]


def ckey(t, x, y, sc):
    return {"t": round(t, 4), "x": round(x, 1), "y": round(y, 1), "scale": round(sc, 5), "ease": "linear"}


def in_transition(t):
    return any(t0 + 1e-6 < t < t1 - 1e-6 for _, t0, t1, _, _ in TRANSITIONS)


def plane_s(t):
    """纸飞机沿航线走过的长度（0..L）：起飞那拍不动，飞行段加速 PLANE_TA、匀速、减速 PLANE_TD（最后一段是贴地滑行）。"""
    L = polyline_len(PLANE)
    f0, f1 = PLANE_BEATS["fly"]
    if t <= f0:
        return 0.0
    if t >= f1:
        return L
    ta, td, T = PLANE_TA, PLANE_TD, f1 - f0
    v = L / (T - (ta + td) / 2)
    u = t - f0
    if u < ta:
        return 0.5 * v / ta * u * u
    if u < T - td:
        return 0.5 * v * ta + v * (u - ta)
    r = T - u
    return L - 0.5 * v / td * r * r


def point_at(pts, s_):
    acc = 0.0
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        seg = math.hypot(x1 - x0, y1 - y0)
        if acc + seg >= s_:
            u = (s_ - acc) / seg if seg else 0
            return x0 + u * (x1 - x0), y0 + u * (y1 - y0)
        acc += seg
    return pts[-1]


def plane_xy(t):
    return point_at(PLANE, plane_s(t))


def full_view_rect():
    return W / 2, H / 2, FRAME["height"] / H


def pull_cam(c0, c1, e):
    """从 c0 拉到 c1：画面框的大小按对数插值（缩放速度均匀），中心按框的增长比例走。"""
    (x0, y0, s0), (x1, y1, s1) = c0, c1
    sc = s0 * (s1 / s0) ** e
    g = (1 / sc - 1 / s0) / (1 / s1 - 1 / s0) if s1 != s0 else e
    return x0 + (x1 - x0) * g, y0 + (y1 - y0) * g, sc


def camera_keys(route):
    keys = []
    for k in route["camera"]["keys"]:
        t = k["t"]
        if t > HOLD_FROM + 1e-6 or in_transition(t):
            continue
        blk = block_at(t)
        if not blk:
            continue
        keys.append(ckey(t, fx(blk, k["x"]), fy(blk, k["y"]), k["scale"] * KS))
    for name, t0, t1, b0, b1 in TRANSITIONS:
        A, B = cam_block(route, b0, t0), cam_block(route, b1, t1)
        for t in frange(t0, t1, 1 / FPS_KEYS):
            if name == "T7":
                keys.append(ckey(t, *plane_cam(route, t, A, B)))
                continue
            keys.append(ckey(t, *walk_cam(route, name, t, A, B)))
    c0 = FINAL_FRAME  # 最后一句之后镜头停在第三页整张的取景上（LINGER 从 617.6 起并过来），等小炸欢呼再拉远
    keys.append(ckey(PULL[0], *c0))
    for t in frange(PULL[0], PULL[1], 1 / FPS_KEYS):
        keys.append(ckey(t, *pull_cam(c0, full_view_rect(), smoother((t - PULL[0]) / (PULL[1] - PULL[0])))))
    keys.append(ckey(PULL[1], *full_view_rect()))
    keys.sort(key=lambda k: k["t"])
    return soften_nudges(linger(accent(reroute(keys))))


# 镜头一段改走新的关键帧（v4 加）：(起, 止, [(t, x, y, scale)…], 原因)。两头接原镜头（位置、速度都连续），
# 中间经过给的关键帧，x、y、ln scale 按三次 Hermite（Catmull-Rom 切线）插值。
REROUTE = [
    (410.0, 412.9, [(411.75, 3500, 4880, 0.61)],
     "6:52 “back to the home page”（411.8–412.9）：v3 的镜头 412.6 才把首页带进画，说这句时只露一角。"
     "小炸起步后更快拉远，411.75 起首页整张和走过来的小炸都在画内，412.9 并回原镜头"),
]


def reroute(keys):
    ts = [k["t"] for k in keys]

    def at(t):
        i = max(0, min(len(keys) - 2, bisect.bisect_right(ts, t) - 1))
        a, b = keys[i], keys[i + 1]
        u = 0.0 if b["t"] == a["t"] else max(0.0, min(1.0, (t - a["t"]) / (b["t"] - a["t"])))
        return (t, a["x"] + (b["x"] - a["x"]) * u, a["y"] + (b["y"] - a["y"]) * u,
                math.log(a["scale"]) + (math.log(b["scale"]) - math.log(a["scale"])) * u)

    for t0, t1, mids, _ in REROUTE:
        pts = [at(t0)] + [(t, x, y, math.log(sc)) for t, x, y, sc in mids] + [at(t1)]
        h = 1 / FPS_KEYS
        v0 = [(q - p) / h for p, q in zip(at(t0 - h)[1:], at(t0)[1:])]
        v1 = [(q - p) / h for p, q in zip(at(t1)[1:], at(t1 + h)[1:])]
        vel = [v0] + [[(c[j] - a[j]) / (c[0] - a[0]) for j in (1, 2, 3)] for a, c in zip(pts, pts[2:])] + [v1]
        new = []
        for t in frange(t0, t1, 1 / FPS_KEYS):
            i = max(j for j in range(len(pts) - 1) if pts[j][0] <= t)
            (ta, *pa), (tb, *pb) = pts[i], pts[i + 1]
            d = tb - ta
            u = (t - ta) / d
            h00, h10, h01, h11 = 2 * u**3 - 3 * u**2 + 1, u**3 - 2 * u**2 + u, -2 * u**3 + 3 * u**2, u**3 - u**2
            x, y, ls = (h00 * pa[j] + h10 * d * vel[i][j] + h01 * pb[j] + h11 * d * vel[i + 1][j] for j in range(3))
            new.append(ckey(t, x, y, math.exp(ls)))
        keys = [k for k in keys if not (t0 - 1e-6 <= k["t"] <= t1 + 1e-6)] + new + [ckey(t1, *at(t1)[1:3], math.exp(at(t1)[3]))]
        keys.sort(key=lambda k: k["t"])
        ts = [k["t"] for k in keys]
    return keys


# 镜头叠一层缓慢的变化（v4 加）：关键帧 (t, 推近倍数, 上抬画布像素)，相邻两帧之间 smootherstep，首尾为原镜头。
# 推近时画面上 ACCENT_ANCHOR 那一点不动。
# F 章 HS_R 那一站 v3 镜头 12.6 秒几乎不动（309.5–322.1，只缓摆 14 像素），LIFT 卡还贴着画面上沿：
# LIFT 第一组出来时镜头略抬，让卡离开上沿，小炸挪步时放回；第二组、气泡、放大镜陆续出来时以左上为定点缓缓推近；走回首页时并回原镜头。
ACCENT_ANCHOR = (60, 60)
ACCENT = [  # 309.55 到站、316.3 挪回原位这两刻取景照 v3（首页回访要和第一次来时同一取景）
    (311.8, 1.0, 0),
    (313.6, 1.0, -32),
    (315.5, 1.0, -32),
    (316.3, 1.0, 0),
    (316.9, 1.0, 0),
    (319.0, 1.035, 0),
    (321.9, 1.06, 0),
    (323.6, 1.0, 0),
]


def accent(keys):
    ax, ay = ACCENT_ANCHOR[0] - FRAME["width"] / 2, ACCENT_ANCHOR[1] - FRAME["height"] / 2
    out = []
    for k in keys:
        t = k["t"]
        if ACCENT[0][0] < t < ACCENT[-1][0]:
            i = max(j for j in range(len(ACCENT) - 1) if ACCENT[j][0] <= t)
            (t0, z0, u0), (t1, z1, u1) = ACCENT[i], ACCENT[i + 1]
            e = smoother((t - t0) / (t1 - t0))
            z = math.exp(math.log(z0) + (math.log(z1) - math.log(z0)) * e)
            up = u0 + (u1 - u0) * e
            s0, s1 = k["scale"], k["scale"] * z
            k = ckey(t, k["x"] + ax * (1 / s0 - 1 / s1), k["y"] + ay * (1 / s0 - 1 / s1) + up, s1)
        out.append(k)
    return out


# 镜头在某个取景上多停一会（v4 加）：(渐入起, 停起, 停止, 渐出止, 取景)。取景写时刻（取那一刻原镜头的取景）或 (x, y, scale)。
# 渐入：从原镜头平滑并到那个取景；停住；渐出：从那个取景平滑并回原镜头（smootherstep 权重，起止速度连续）。渐出止 = 停止时不渐出。
LINGER = [
    (372.6, 372.6, 376.2, 378.6, 372.6),  # 停在 372.6 到站那一刻的取景（回访首页，和第一次来时相同；镜头不另推近，免得小炸只在翻牌时镜头自己动）；P27 计时牌 373.47 翻完后留 2.7 秒；小炸 375.5 起往左走，镜头 376.2 起追上
    # v5 C 站开头：上排模板、下排收据和邮件，取景略放宽、停住（v4 跟着 v3 小摆，模板右沿出画）。斜坡走下来时并过来，85.5 起往左走时并回
    (74.5, 75.85, 85.5, 87.85, (11500, 2912, 1.33)),
    # v5 I 站开头：他在 7916 原地讲完时间尺（v4 走到 9096 再回头指，尺子的 0.2 秒那头在他身后远处），镜头停在尺子和他都在画内的取景
    # （T4 走过来时并过来，到站那一刻到位），457.15 起他往右走时并回原镜头
    (446.0, 447.45, 457.15, 460.0, (8402, 4669, 1.533)),
    # v5 片尾：最后一句、末卡到拉远前，第三页整张的取景（FINAL_FRAME）。原镜头 616.6–617.6 跟着小炸挪到第三页左半，同一段并过来
    (616.62, 617.62, PULL[0], PULL[0], FINAL_FRAME),
]


def linger(keys):
    ts = [k["t"] for k in keys]

    def at(t):
        i = max(0, min(len(keys) - 2, bisect.bisect_right(ts, t) - 1))
        a, b = keys[i], keys[i + 1]
        u = 0.0 if b["t"] == a["t"] else max(0.0, min(1.0, (t - a["t"]) / (b["t"] - a["t"])))
        return tuple(a[k] + (b[k] - a[k]) * u for k in ("x", "y", "scale"))

    out = []
    for k in keys:
        t = k["t"]
        for a, h0, h1, d, src in LINGER:
            if a <= t <= d:
                C = src if isinstance(src, tuple) else at(src)
                w = smoother((t - a) / (h0 - a)) if t < h0 else (1.0 if t <= h1 else 1 - smoother((t - h1) / (d - h1)))
                b_ = (k["x"], k["y"], k["scale"])
                k = ckey(t, b_[0] + (C[0] - b_[0]) * w, b_[1] + (C[1] - b_[1]) * w,
                         math.exp(math.log(b_[2]) + (math.log(C[2]) - math.log(b_[2])) * w))
        out.append(k)
    return out


# 站内镜头的小幅挪动：v3 跟着小炸挪一步时镜头 0.5 秒左右小摆一下，放大到 1080 后峰值常过 90 画面像素/秒，
# 陆续出现的卡因此在“快”上一段段断开。只在下面几段里，把画面位移小于 NUDGE_MAX 的小摆拉长到峰值不超过 V_TARGET
# （往前摊进前面的静止处，到位时刻不变，smootherstep；紧挨着摊不开就并成一段）。全片都这么放会把别的卡提早挪出画（试过）。
SOFTEN_WINDOWS = [
    (105.8, 111.0),  # P07 Complex jobs 卡
    (203.5, 209.9),  # P14 转化率卡
    (231.0, 234.8),  # P15 止痛药卡（只放缓 232.6、234.3 两下，避开 224.2 到站那一刻：首页回访的取景要和那时相同）
]
V_FAST, V_REST, V_TARGET, NUDGE_MAX = 80.0, 12.0, 55.0, 160.0
ZOOM_PX = 1100.0  # scale 变化折成画面位移：|Δln scale| × 半对角线
SOFTENED = []


def soften_nudges(ks):
    n = len(ks)

    def disp(i, j):
        a, b = ks[i], ks[j]
        sc = (a["scale"] + b["scale"]) / 2
        return math.hypot(b["x"] - a["x"], b["y"] - a["y"]) * sc + abs(math.log(b["scale"] / a["scale"])) * ZOOM_PX

    def ok(i):
        t = ks[i]["t"]
        return any(a <= t <= b for a, b in SOFTEN_WINDOWS) and not in_transition(t) and block_at(t) is not None

    v = [0.0] * n
    for i in range(1, n):
        dt = ks[i]["t"] - ks[i - 1]["t"]
        v[i] = disp(i - 1, i) / dt if dt > 1e-9 else 0.0
    SOFTENED.clear()
    floor, floor_a = 0, None  # 上一处改过的末尾、开头：后面的不往回伸进去（摊不开时并成一段）
    i = 1
    while i < n:
        if not (v[i] > V_FAST and ok(i) and ok(i - 1)):
            i += 1
            continue
        a = i - 1
        while a > floor and v[a] > V_REST and ok(a - 1):
            a -= 1
        b = i
        while b + 1 < n and v[b + 1] > V_REST and ok(b + 1):
            b += 1
        d = disp(a, b)
        if d >= NUDGE_MAX:
            i = b + 1
            continue
        # 只往前摊（提早起步、慢慢挪），到位时刻照 v3：v3 的小摆多是赶在新卡出现时到位
        ta = ks[b]["t"] - 1.875 * d / V_TARGET
        while a > floor and ks[a - 1]["t"] >= ta and ok(a - 1) and v[a] <= V_FAST:
            a -= 1
        if a == floor and SOFTENED and ks[a]["t"] > ta and floor_a is not None and disp(floor_a, b) < 2 * NUDGE_MAX:
            a = floor_a  # 紧挨着上一处、摊不开：两处并成一段
            SOFTENED.pop()
        A, B = ks[a], ks[b]
        t0, t1 = A["t"], B["t"]
        for j in range(a + 1, b):
            e = smoother((ks[j]["t"] - t0) / (t1 - t0))
            ks[j] = ckey(ks[j]["t"], A["x"] + (B["x"] - A["x"]) * e, A["y"] + (B["y"] - A["y"]) * e,
                         math.exp(math.log(A["scale"]) + (math.log(B["scale"]) - math.log(A["scale"])) * e))
        SOFTENED.append((round(t0, 2), round(t1, 2), round(disp(a, b))))
        floor, floor_a = b, a
        i = b + 1
    return ks


def walk_cam(route, name, t, A, B):
    """站间斜坡的镜头跟着小炸走：镜头 = 小炸（起步、收步处略缓）+ 偏移（从前一站的取景偏移渐变到后一站的），scale 沿用 v3 的起落。"""
    _, t0, t1, _, _ = next(x for x in TRANSITIONS if x[0] == name)
    (x0, y0), (x1, y1) = endpoints(route)[name]
    hold = CAM_HOLD.get(name)
    if hold is not None:  # 镜头先停在 A（可绕 anchor 慢慢拉远），h 之后从那里平滑接到“跟着小炸”的镜头
        h = hold["hold"]

        def held(tt):
            z = hold.get("zoom", 1.0)
            r_ = 1 + (z - 1) * smoother((tt - t0) / (h - t0))
            sx, sy = hold.get("anchor", (FRAME["width"] / 2, FRAME["height"] / 2))
            ax, ay = A[0] + (sx - FRAME["width"] / 2) / A[2], A[1] + (sy - FRAME["height"] / 2) / A[2]
            return ax - (ax - A[0]) / r_, ay - (ay - A[1]) / r_, A[2] * r_

        if t <= h:
            return held(t)
        # 放开后：小炸在画面上的位置从放开那一刻渐变到 B 里的位置，scale 从放开时渐变到 v3 的起落（都按剩下的时间缓缓过去）；
        # 镜头 = 小炸 − 画面偏移 / scale；起步 0.4 秒内从静止加速
        Ah = held(h)
        zx, zy = walk_xy(route, name, t)
        hx, hy = walk_xy(route, name, h)
        e = smoother((t - h) / (t1 - h))
        sx0, sy0 = (hx - Ah[0]) * Ah[2], (hy - Ah[1]) * Ah[2]
        sx1, sy1 = (x1 - B[0]) * B[2], (y1 - B[1]) * B[2]
        sc = math.exp(math.log(Ah[2]) + (math.log(cam_v3(route, t)[2] * KS) - math.log(Ah[2])) * e)
        fxc = zx - (sx0 + (sx1 - sx0) * e) / sc
        fyc = zy - (sy0 + (sy1 - sy0) * e) / sc
        r = smoother((t - h) / 0.4)
        return Ah[0] + (fxc - Ah[0]) * r, Ah[1] + (fyc - Ah[1]) * r, sc
    return walk_cam_follow(route, name, t, A, B, t0, t1, x0, y0, x1, y1)


def walk_cam_follow(route, name, t, A, B, t0, t1, x0, y0, x1, y1):
    u = (t - t0) / (t1 - t0)
    if name in CAM_HOLD:
        zx, zy = walk_xy(route, name, t)  # 有拐点：按实际折线跟（起步由 CAM_HOLD 缓冲）
    else:
        zu = 0.7 * u + 0.3 * smoother(u)  # 起步、收步处略缓
        zx, zy = x0 + (x1 - x0) * zu, y0 + (y1 - y0) * zu
    e = smoother(u)
    ox = (A[0] - x0) + ((B[0] - x1) - (A[0] - x0)) * e
    oy = (A[1] - y0) + ((B[1] - y1) - (A[1] - y0)) * e
    return zx + ox, zy + oy, cam_v3(route, t)[2] * KS


PLANE_SCALE = 0.27  # 飞行途中镜头拉到的 scale（1080 高）：画面约 7100×4000 画布像素（v5 飞得快，比 v4 的 0.34 拉远一点，画面上的移动慢些）


def blend_cam(P, Q, e):
    return P[0] + (Q[0] - P[0]) * e, P[1] + (Q[1] - P[1]) * e, math.exp(math.log(P[2]) + (math.log(Q[2]) - math.log(P[2])) * e)


def plane_cam(route, t, A, B):
    """纸飞机段镜头：先跟着小炸走到飞机那儿（A → PLANE_PAN）；飞行时跟纸飞机（前后 0.25 秒平均，转弯不甩），
    离地前 0.35 秒起 1.3 秒内拉远到 PLANE_SCALE，停下前 1.6 秒起推回 L 章的取景 B（停下那一刻到位：预演分析按小炸停下那一刻核对回访取景）。"""
    w0, w1 = PLANE_WALK
    if t <= w1:
        return blend_cam(A, PLANE_PAN, smoother((t - w0) / (w1 - w0)))
    pts = [plane_xy(t + d) for d in (-0.25, -0.125, 0, 0.125, 0.25)]
    follow = (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts) - 250, PLANE_SCALE)  # 小炸身体中心在脚底上方
    f0, f1 = PLANE_BEATS["fly"]
    w_in = smoother((t - (f0 - 0.35)) / 1.3)
    w_out = smoother((f1 - t) / 1.6)
    base = PLANE_PAN if t < (f0 + f1) / 2 else B
    return blend_cam(base, follow, min(w_in, w_out))


def zig_path(route):
    P = route["zig"]["path"]
    out = []
    for p in P:
        t = p["t"]
        if in_transition(t) or t > END + 1e-9:
            continue
        blk = block_at(t)
        q = {"t": t, "x": round(fx(blk, p["x"]), 1), "y": round(fy(blk, p["y"]), 1)}
        if "ease" in p:
            q["ease"] = p["ease"]
        out.append(q)
    ends = endpoints(route)
    for name, t0, t1, b0, b1 in TRANSITIONS:
        (x0, y0), (x1, y1) = ends[name]
        out = [q for q in out if abs(q["t"] - t0) > 1e-6 and abs(q["t"] - t1) > 1e-6]
        out.append({"t": t0, "x": round(x0, 1), "y": round(y0, 1)})
        for t, x, y in walk_pts(route, name)[1:-1]:
            out.append({"t": round(t, 4), "x": round(x, 1), "y": round(y, 1), "ease": "linear"})
        if name == "T7":
            f0, f1 = PLANE_BEATS["fly"]
            px, py = PLANE[0]
            out.append({"t": PLANE_WALK[1], "x": px, "y": py, "ease": "linear"})  # 走到平放的飞机那儿，踩进去
            out.append({"t": f0, "x": px, "y": py})  # 起飞那拍离地前原地
            for t in frange(f0, f1, 1 / FPS_KEYS):
                x, y = plane_xy(t)
                out.append({"t": round(t, 4), "x": round(x, 1), "y": round(y, 1), "ease": "linear"})
            out.append({"t": f1, "x": round(x1, 1), "y": round(y1, 1), "ease": "linear"})  # 落地动作开始时到落点停住
        out.append({"t": t1, "x": round(x1, 1), "y": round(y1, 1), "ease": "linear"})
    out.sort(key=lambda q: q["t"])
    for t0, t1, dx, until, _ in ZIG_STEPS:
        x0 = next(q["x"] for q in reversed(out) if q["t"] <= t0)
        y0 = next(q["y"] for q in reversed(out) if q["t"] <= t0)
        for q in out:
            if t1 < q["t"] <= until + 1e-6:
                q["x"] = round(q["x"] + dx, 1)
        out += [{"t": t0, "x": x0, "y": y0}, {"t": t1, "x": round(x0 + dx, 1), "y": y0, "ease": "linear"}]
        out.sort(key=lambda q: q["t"])
    return beat_path(out)


# 站内补一步（v4 加）：(起, 止, 横移画布像素, 停到哪个路线点为止, 原因)。起止之间换成 walk，之后站在新位置，
# 到 until 那个路线点（下一段走路的起点）为止都跟着挪；步长、时长照 v3 的“挪一步”（约 0.3 秒 60–70 像素）。
ZIG_STEPS = [
    (218.705, 219.005, 60, 221.52, "P14 Tracking code 卡在他左边出现，原来站位挡卡 7%：拍卡前往右挪一步"),
]


# 站内走位改写（v5）：(起, 止, 路线关键帧 [(t, x)…] 或 None（路线不动、只改动作）, 动作 [(起, 止, 动作, 朝向)…], 原因)。
# 起止之间的路线点和动作整段换掉；关键帧首尾必须和原路线同一位置（之后接原路线），动作要首尾相接铺满起止。
# 显现时刻、口播都不动；每段改完 reach16.py 量手（教鞭尖、笔尖）到显现物的距离和朝向。
BEATS = [
    (0.0, 1.5, None, [(0.0, 0.8, "slap", "left"), (0.8, 1.5, "point", "left")],
     "v6 开场：原来 0–1.5 秒站着讲（第一帧季报已摆满）；改成先朝左拍出空模板（0.25），再朝左指出 HYPOTHETICAL 标注（1.15），见 opening_v6"),
    (75.85, 85.5, None, [
        (75.85, 75.9, "talk", "left"), (75.9, 76.85, "point", "left"), (76.85, 76.9, "talk", "left"), (76.9, 77.45, "walk", "left"),
        (77.45, 77.74, "talk", "left"), (77.74, 78.54, "slap", "left"), (78.54, 80.38, "talk", "left"), (80.38, 81.18, "slap", "right"),
        (81.18, 81.43, "talk", "right"), (81.43, 82.98, "point", "right"), (82.98, 85.5, "talk", "right")],
     "C 站开头三张卡改位（PLACE）后：朝左上指模板、朝左拍收据、朝右拍邮件、朝右用笔划掉"),
    (133.12, 145.24, [(133.12, 6960), (135.0, 6174), (137.9, 6174), (140.95, 5560), (144.17, 5560), (145.2, 5890)], [
        (133.12, 135.0, "walk", "left"), (135.0, 135.8, "slap", "right"), (135.8, 135.85, "talk", "right"),
        (135.85, 136.9, "present", "right"), (136.9, 137.9, "talk", "right"), (137.9, 140.95, "walk", "left"),
        (140.95, 141.0, "talk", "left"), (141.0, 141.8, "slap", "left"), (141.8, 143.17, "talk", "left"),
        (143.17, 144.17, "point", "left"), (144.17, 145.2, "walk", "right"), (145.2, 145.24, "talk", "left")],
     "P09 尺子不能翻：走过尺子到 5 MINUTES 那头左边，朝右拍出小旗、例行任务卡（站在尺子外，不挡刻度）；"
     "P10 站到模板右边拍出模板、用笔点绿勾，再回原位指决定卡"),
    (153.65, 161.53, [(153.65, 5230), (155.5, 4600), (157.56, 4600), (158.31, 4780), (160.9, 4780), (161.45, 4650)], [
        (153.65, 155.5, "walk", "left"), (155.5, 155.6, "talk", "left"), (155.6, 156.2, "point", "left"),
        (156.2, 157.01, "talk", "right"), (157.01, 157.56, "point", "right"), (157.56, 158.31, "walk", "right"),
        (158.31, 159.51, "point", "right"), (159.51, 160.9, "talk", "right"), (160.9, 161.45, "walk", "left"),
        (161.45, 161.53, "talk", "left")],
     "P11 三张改写卡：走到段落卡和信之间，朝左指段落、朝右指信，往右一步朝右指代码（M1：v4 朝左指着段落卡，代码卡在身后弹出）；"
     "站位都在 ONE STEP AT A TIME 便签左边，不挡它"),
    (190.05, 193.71, [(190.05, 1850), (190.6, 1850), (191.85, 1650), (193.15, 1650), (193.71, 1850)], [
        (190.05, 190.6, "talk", "left"), (190.6, 191.85, "walk", "left"), (191.85, 191.94, "talk", "left"),
        (191.94, 193.15, "point", "left"), (193.15, 193.71, "walk", "right")],
     "P13 往台阶走近一步，用平举的教鞭点出绿勾和 YOU CAN CHECK HERE"),
    (447.5, 449.3, None, [(447.5, 448.35, "slap", "right"), (448.35, 449.3, "think", "right")],
     "I 站开头：拍出尺子后直接接思考，去掉中间 0.05 秒的 talk。镜头这时完全静止（LINGER），短于动作混合时长的 talk "
     "打断了 slap 的收势，手臂一帧跳位，分段查规则 1 报 448.37 画面突变"),
    (449.3, 466.0, [(449.3, 7916), (457.15, 7916), (460.3, 8760), (463.9, 8760), (466.0, 9416)], [
        (449.3, 452.75, "talk", "right"), (452.75, 453.95, "point", "right"), (453.95, 455.24, "talk", "right"),
        (455.24, 457.09, "shrug", "right"), (457.09, 457.15, "talk", "right"),
        (457.15, 460.3, "walk", "right"), (460.3, 460.78, "talk", "left"), (460.78, 461.88, "point", "left"),
        (461.88, 462.86, "talk", "left"), (462.86, 463.86, "point", "left"), (463.86, 463.9, "talk", "left"),
        (463.9, 466.0, "walk", "right")],
     "I 时间尺：留在尺子左端朝右指出 0.2 秒（v4 走到右端再回头指，目标在身后远处），之后走到尺子中段朝左圈 Goal、Stretch"),
    (591.35, 592.0, None, [(591.35, 592.0, "talk", "left")],
     "邮件卡改在 590.85 从飞机展开（他落地后那一拍拍出），原来 591.4 这一拍拍出邮件的动作不要了"),
]
HOLD_ITEM = {192.0: "pointer"}  # P13 指绿勾：v4 举高的教鞭（pointer-up）换成平举，尖落在绿勾旁


def beat_path(out):
    for t0, t1, keys, _, why in BEATS:
        if keys is None:
            continue
        def pos(t):  # noqa: E306
            x, y = zig_pos(out, t)
            return x, y
        (xa, y), (xb, _) = pos(t0), pos(t1)
        assert abs(keys[0][0] - t0) < 1e-6 and abs(keys[0][1] - xa) < 1, (why, xa)
        assert keys[-1][0] <= t1 + 1e-6 and abs(keys[-1][1] - xb) < 1, (why, xb)  # 最后一个关键帧之后站着不动，到 t1 接原路线
        out = [q for q in out if not (t0 - 1e-6 <= q["t"] <= t1 + 1e-6)]
        keys = keys + ([(t1, keys[-1][1])] if keys[-1][0] < t1 - 1e-6 else [])
        out += [{"t": t, "x": x, "y": y, **({"ease": "linear"} if i else {})} for i, (t, x) in enumerate(keys)]
        out.sort(key=lambda q: q["t"])
    return out


def beat_actions(acts):
    for t0, t1, _, new, why in BEATS:
        assert abs(new[0][0] - t0) < 1e-6 and abs(new[-1][1] - t1) < 1e-6, why
        assert all(abs(a[1] - b[0]) < 1e-6 for a, b in zip(new, new[1:])), why
        kept = []
        for a in acts:
            if a["end"] <= t0 + 1e-6 or a["start"] >= t1 - 1e-6:
                kept.append(a)
                continue
            if a["start"] < t0 - 1e-6:
                kept.append({**a, "end": t0})
            if a["end"] > t1 + 1e-6:
                kept.append({**a, "start": t1})
        kept += [{"action": n, "facing": f, "start": s, "end": e} for s, e, n, f in new]
        acts = sorted(kept, key=lambda a: a["start"])
    return acts


def apply_steps(acts):
    for t0, t1, dx, _, _ in ZIG_STEPS:
        kept = []
        for a in acts:
            if a["end"] <= t0 + 1e-6 or a["start"] >= t1 - 1e-6:
                kept.append(a)
                continue
            if a["start"] < t0 - 1e-6:
                kept.append({**a, "end": t0})
            if a["end"] > t1 + 1e-6:
                kept.append({**a, "start": t1})
        kept.append({"action": "walk", "facing": "right" if dx > 0 else "left", "start": t0, "end": t1})
        acts = sorted(kept, key=lambda a: a["start"])
    return acts


def zig_actions(route):
    acts = []
    for a in route["zig"]["actions"]:
        a = dict(a)
        if a["start"] >= 620.0 - 1e-6:
            continue
        mid = (a["start"] + a["end"]) / 2
        blk = block_at(mid)
        if blk and BLOCKS[blk]["kind"] == "mirror" and not in_transition(mid):
            a["facing"] = "left" if a["facing"] == "right" else "right"
        acts.append(a)
    ends = endpoints(route)
    for name, t0, t1, b0, b1 in TRANSITIONS:
        kept = []
        for a in acts:
            if a["end"] <= t0 + 1e-6 or a["start"] >= t1 - 1e-6:
                kept.append(a)
                continue
            if a["start"] < t0 - 1e-6:
                kept.append({**a, "end": t0})
            if a["end"] > t1 + 1e-6:
                kept.append({**a, "start": t1})
        (x0, _), (x1, _) = ends[name]
        if name == "T7":
            kept += plane_actions(x0, x1)
        else:
            kept.append({"action": "walk", "facing": "right" if x1 > x0 else "left", "start": t0, "end": t1})
        acts = sorted(kept, key=lambda a: a["start"])
    last = acts[-1]
    if last["end"] < 620.0:
        acts.append({"action": "idle", "facing": last["facing"], "start": last["end"], "end": 620.0})
    else:
        last["end"] = 620.0
    acts += [
        {"action": "idle", "facing": "left", "start": 620.0, "end": PULL[0] - 0.3},
        {"action": "cheer", "facing": "right", "start": PULL[0] - 0.3, "end": PULL[0] + 1.2},  # 下蹲起跳、双手高举：镜头随之拉远
        {"action": "idle", "facing": "right", "start": PULL[0] + 1.2, "end": OUTRO_AT},
    ]
    return beat_actions(apply_steps(acts))


def plane_turn_t():
    """飞行中由朝左换成朝右的时刻：航线第一次往右走的那一段开始时。"""
    acc = 0.0
    for (x0, y0), (x1, y1) in zip(PLANE, PLANE[1:]):
        if x1 > x0 + 1e-6:
            break
        acc += math.hypot(x1 - x0, y1 - y0)
    f0, f1 = PLANE_BEATS["fly"]
    lo, hi = f0, f1
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if plane_s(mid) < acc else (lo, mid)
    return round(hi, 3)


def plane_actions(x0, x1):
    """纸飞机段的动作：走到飞机那儿，朝左起飞、往左再沿左侧通道爬升，到顶往右时转身朝右，落地；
    放下飞机后转身朝左拍一下，邮件卡从飞机那儿展开（EMAIL_AT）。"""
    t0, t1 = PLANE_BEATS["takeoff"]
    l0, l1 = PLANE_BEATS["land"]
    turn = plane_turn_t()
    return [
        {"action": "walk", "facing": "left", "start": PLANE_WALK[0], "end": PLANE_WALK[1]},
        {"action": "plane_takeoff", "facing": "left", "start": t0, "end": t1},
        {"action": "plane_fly", "facing": "left", "start": t1, "end": turn},
        {"action": "plane_fly", "facing": "right", "start": turn, "end": l0},
        {"action": "plane_land", "facing": "right", "start": l0, "end": l1},
        {"action": "slap", "facing": "left", "start": l1, "end": round(l1 + 0.5, 3)},
        {"action": "talk", "facing": "left", "start": round(l1 + 0.5, 3), "end": T7[2]},
    ]


def plane_sfx():
    """纸飞机：离地 whoosh、到顶转向 whoosh（轻一点）、触地 thump；邮件卡展开 pop。音量照片中同类音效。"""
    f0, _ = PLANE_BEATS["fly"]
    l0, l1 = PLANE_BEATS["land"]
    touch = l0 + 0.2 * (l1 - l0)  # plane_land 的 touch = 0.2
    sfx = "reference/v11/assets/sfx/"
    return [
        {"src": sfx + "whoosh.wav", "at": round(f0, 3), "volume": 0.3},
        {"src": sfx + "whoosh.wav", "at": round(plane_turn_t(), 3), "volume": 0.22},
        {"src": sfx + "thump.wav", "at": round(touch, 3), "volume": 0.44},
        {"src": sfx + "pop.wav", "at": round(EMAIL_AT + 0.05, 3), "volume": 0.26},
    ]


def plane_pitch_keys():
    """俯仰关键帧（按朝右写，朝左时底座自动镜像；机头朝上为负）：航线切线角 × PITCH_K，前后 0.3 秒平均，起落为 0。"""
    f0, f1 = PLANE_BEATS["fly"]

    def raw(t):
        (xa, ya), (xb, yb) = plane_xy(t - 0.05), plane_xy(t + 0.05)
        dx, dy = xb - xa, yb - ya
        if math.hypot(dx, dy) < 1e-6:
            return 0.0
        return math.degrees(math.atan2(dy, abs(dx))) * PITCH_K

    keys = [{"t": PLANE_BEATS["takeoff"][0], "v": 0}, {"t": f0, "v": 0}]
    t = f0 + 0.25
    while t < f1 - 0.2:
        v = sum(raw(t + d) for d in (-0.3, -0.15, 0, 0.15, 0.3)) / 5
        keys.append({"t": round(t, 3), "v": round(max(-PITCH_MAX, min(PITCH_MAX, v)), 2)})
        t += 0.25
    keys.append({"t": f1, "v": 0})
    return keys


def plane_holds():
    rot = {"keys": plane_pitch_keys()}
    t0 = PLANE_BEATS["takeoff"][0]  # 拿起那一刻他正好走到飞机上：之前飞机平放在这个位置
    # 落地那拍结束（他还朝右）就放下、留在原地淡出（fade），同时邮件卡从这儿展开：
    # 一直拿着的话，他转身朝左拍邮件时，拿着的飞机会跟着翻面（成片检查规则 1 报画面突变）
    return [{"item": k, "start": t0, "end": PLANE_PUT, "onPage": True, "until": PLANE_GONE, "fade": PLANE_FADE, "rotate": rot}
            for k in ("plane-back", "plane-front")]


def transform_route(route):
    r = copy.deepcopy(route)
    r["frame"] = FRAME
    r["duration"] = OUTRO_AT
    r["camera"] = {"keys": camera_keys(route)}
    r["zig"]["path"] = zig_path(route)
    r["zig"]["actions"] = zig_actions(route)
    holds = [dict(h, item=HOLD_ITEM.get(round(h["start"], 2), h["item"])) for h in route["zig"]["holds"] if h["start"] < 620.0]
    r["zig"]["holds"] = sorted(holds + plane_holds(), key=lambda h: h["start"])
    r["zig"]["source"] = {**r["zig"]["source"], "items": {**r["zig"]["source"]["items"], **PLANE_ITEMS}}
    # 原有音效：纸飞机那段的去掉；591.7 那下 thump 是 v3 拍出邮件卡的声音，邮件卡改成从飞机展开（plane_sfx 里的 pop）
    old = [x for x in route.get("sfx", []) if not (T7[1] <= x["at"] <= T7[2]) and abs(x["at"] - 591.7) > 1e-6 and x["at"] < OUTRO_AT]
    r["sfx"] = sorted(old + OPEN_SFX + plane_sfx() + END_SFX, key=lambda x: x["at"])
    return r


# v7（主编对全片 v6 的意见，605.07 秒）：P41 加 Sam Altman 的 X 头像贴纸，贴在 L 站博客题头卡右侧空白处、略探出卡顶。
# 题头卡 602.47–602.92 由小炸指出擦出（point 602.17–603.17），贴纸在擦完那一刻弹上去（同一个指的动作带出），之后一直在。
# 素材由 make_v7_avatar.py 生成，头像来源见那里（X 公开图床，不登录）。
AVATAR_AT = 602.92


def add_v7_avatar(layout):
    st = next(s for s in layout["stations"] if s["id"] == "l")
    i = next(k for k, e in enumerate(st["elements"]) if e.get("id") == "L-altman-title")
    title = st["elements"][i]
    assert title["show"] == [{"from": 602.47}], title["show"]
    w = 176  # 显示宽（画布像素），图按 2 倍存（352×444）
    el = {"type": "image", "id": "L-altman-x-avatar", "src": "episodes/01-page-three/assets/full/sources/altman-x-avatar.png",
          "x": round(title["x"] + 560 - w - 28, 1), "y": round(title["y"] - 46, 1), "width": w, "rotate": 6,
          "show": [{"from": AVATAR_AT}],
          "scale": {"spring": {"start": AVATAR_AT, "damping": 12, "stiffness": 220, "mass": 0.45}, "from": 0.6, "to": 1},
          "opacity": {"keys": [{"t": AVATAR_AT, "v": 0}, {"t": AVATAR_AT + 0.08, "v": 1}]},
          "style": {"transformOrigin": "50% 50%"}}
    shadow = {"type": "image", "id": "L-altman-x-avatar-shadow", "src": "episodes/01-page-three/assets/full/sources/altman-x-avatar-shadow.png",
              "x": el["x"] - 7 + 3, "y": el["y"] - 7 + 5, "width": 190, "rotate": 6, "show": el["show"], "scale": el["scale"],
              "opacity": {"keys": [{"t": AVATAR_AT, "v": 0}, {"t": AVATAR_AT + 0.08, "v": 1}]}, "style": {"transformOrigin": "50% 50%"}}
    st["elements"][i + 1:i + 1] = [shadow, el]
    return layout


def main():
    assert abs(TITLES_IN[1] - PULL[1]) < 1e-6 and abs(TITLES_IN[0] - (PULL[0] + 1.0)) < 1e-6, "TITLES_IN 要跟着 PULL 改"
    assert PULL[0] < TRAIL_OUT <= PULL[1]
    args = sys.argv[1:]
    layout = json.loads((EP / "layout.json").read_text())
    route = json.loads((EP / "route.json").read_text())
    words = json.loads((EP / "words.json").read_text())
    new_layout = add_v7_avatar(relayout(layout))
    ends = endpoints(route)
    for k, ((x0, y0), (x1, y1)) in ends.items():
        print(f"{k}: ({x0:.0f},{y0:.0f}) → ({x1:.0f},{y1:.0f})  dx={x1 - x0:.0f} dy={y1 - y0:.0f}")
    if "--still" in args:
        out = Path(args[args.index("--still") + 1])
        out.mkdir(parents=True, exist_ok=True)
        new_layout["decor"] = new_layout["decor"] + [doodles(), titles_decor(fade=False)]  # v6：全景里没有轨迹涂线（主编 v5 第 4 条）
        (out / "layout.json").write_text(json.dumps(new_layout, ensure_ascii=False, indent=1) + "\n")
        (out / "route.json").write_text(json.dumps(still_route(route), ensure_ascii=False, indent=1) + "\n")
        (out / "words.json").write_text(json.dumps(words, ensure_ascii=False, indent=1) + "\n")
        print(f"已写 {out}")
    if "--full" in args:
        out = Path(args[args.index("--full") + 1])
        out.mkdir(parents=True, exist_ok=True)
        new_layout["decor"] = new_layout["decor"] + [doodles(), titles_decor()]  # v6：拉远时不再画轨迹涂线（主编 v5 第 4 条）
        (out / "layout.json").write_text(json.dumps(new_layout, ensure_ascii=False, indent=1) + "\n")
        (out / "route.json").write_text(json.dumps(transform_route(route), ensure_ascii=False, indent=1) + "\n")
        (out / "words.json").write_text(json.dumps(words, ensure_ascii=False, indent=1) + "\n")
        print(f"已写 {out}；站内小摆放缓 {len(SOFTENED)} 处：" + "、".join(f"{a}–{b}（{d}px）" for a, b, d in SOFTENED))


if __name__ == "__main__":
    main()
