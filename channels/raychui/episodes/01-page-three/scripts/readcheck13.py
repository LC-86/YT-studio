"""#13 全片必读内容自查（v2 起）：每项必读内容能读多久、被什么挡住，小炸每次原地站多久。

    cd channels/raychui
    uv run --project checks --locked --quiet python -B episodes/01-page-three/scripts/readcheck13.py \
        [--data <放 layout.json、route.json、words.json 的目录>] [--out 报告.md] [--json 结果.json]

只读数据，不看成片。必读内容（审稿点名的数字、引语、署名、示意或假设标注、卡片标题、印章）登记在下面的 ITEMS 里。
每 0.1 秒取一帧，四个条件同时满足才算“可读”：
1. 显现完毕：自己和上层都在显示，不透明度 ≥ 0.95，擦出（wipe）≥ 0.98；认帧动画（frames：翻卡、翻牌等）要播到 clock 结束才算（v3 起）；
2. 整块在画内：离画边 8 像素以内不算；有字幕的时候，不进最宽三行字幕胶带（130–1150 × 572–716，偏严）；
3. 屏幕速度 < 60 像素/秒（看外框两个对角，取快的那个）；
（v4 起）画面尺寸从 route.json 的 frame 读，不写时 1280×720。上面的像素数都是 720 高的数，画面更高时按高度等比折算
（1080 高：离边 12、胶带 195–1725 × 858–1074、速度 90；第 8 项“最小镜头缩放”也乘 1.5，因为 1080 高的镜头 scale 本身大 1.5 倍）；
4. 没被挡：画在它上面的贴片、图、字（不算投影和细线批注）或小炸（头含头发、身体，加手里的笔、教鞭）盖住的面积 ≤ 2%。
“要求秒数”：审稿写了“留 N 秒”的按 N（硬要求）；其余必读内容默认 2.5 秒。
判过按“最长连续可读”（v3 起；被挡、出画、移动太快的帧都会打断），累计只作参考。
“独留”的项只在窗口里数：从它显现到下一件新内容出现（不算细线批注和它自己的部件）。
（v5 起）片尾拉到全景的那段不算：从镜头连续拉远、直到全景（画面高 ≥ 画布高）的这段运动开始那一刻起不再数（全景里字太小，
只当总览看）。没有拉到全景的数据照旧数到片尾。
"""

import argparse
import json
import math
import os
import struct
import sys
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build12_opening as b  # noqa: E402

EP = HERE.parent
MEDIA = Path(os.environ.get("RAYCHUI_MEDIA_ROOT", "/Volumes/MySSD/10-Projects/apps/YT-studio/YT-studio/samples/raychui/channel-media"))
LIB = "@paper/"
SCREEN_W, SCREEN_H = 1280, 720  # 当前画面尺寸；Checker 按 route.json 的 frame 改写（use_frame）
TAPE = (130, 572, 1150, 716)
EDGE = 8
SPEED_MAX = 60.0
FRAME_K = 1.0  # 画面高 / 720
_BASE = {"tape": (130, 572, 1150, 716), "edge": 8, "speed": 60.0}  # 720 高画面的数（v3 起）


def use_frame(route):
    """按 route.json 的 frame 设画面尺寸，像素阈值按高度等比折算；不写 frame 时为 1280×720，数值与 v3 相同。"""
    global SCREEN_W, SCREEN_H, TAPE, EDGE, SPEED_MAX, FRAME_K
    f = route.get("frame") or {"width": 1280, "height": 720}
    SCREEN_W, SCREEN_H = f["width"], f["height"]
    k = FRAME_K = SCREEN_H / 720
    x0, y0, x1, y1 = _BASE["tape"]
    half = (x1 - x0) / 2 * k
    TAPE = (SCREEN_W / 2 + (x0 + (x1 - x0) / 2 - 640) * k - half, y0 * k, SCREEN_W / 2 + (x0 + (x1 - x0) / 2 - 640) * k + half, y1 * k)
    EDGE = _BASE["edge"] * k
    SPEED_MAX = _BASE["speed"] * k
COVER_MAX = 0.02
DT = 0.1
DEFAULT_REQ = 2.5
# 小炸外框（相对脚底，画布像素；v3 起按实际轮廓）：把动作库取用的全片精灵（18,699 帧）按出现次数叠起来，
# 取一半以上的帧都有像素的地方，每 15 像素一行记左右边，朝右、朝左取并集。头发照朝右原样画（朝左不镜像），所以头部偏左，
# 最宽处 −114…+76（v2 用的固定 ±55 × 335 漏了头发两侧）。手里的笔、教鞭另按细条算。
ZIG_SHAPE = [(-77, -15, 38, 0), (-77, -30, 38, -15), (-78, -45, 38, -30), (-47, -60, 12, -45), (-43, -75, 7, -60), (-76, -90, 2, -75),
             (-76, -105, 19, -90), (-57, -120, 20, -105), (-59, -135, 21, -120), (-62, -150, 24, -135), (-68, -165, 88, -150),
             (-66, -180, 30, -165), (-76, -195, 61, -180), (-112, -210, 74, -195), (-114, -225, 75, -210), (-114, -240, 76, -225),
             (-114, -255, 73, -240), (-110, -270, 75, -255), (-108, -285, 72, -270), (-104, -300, 66, -285), (-105, -315, 47, -300),
             (-80, -330, 29, -315)]
HAND = (60, -170)
TIPS = {"pointer": b.POINTER_TIP, "pen": b.PEN_TIP, "pointer-up": b.UP_TIP}
PROP_W = 8

# ======================================================================
# 必读内容登记：(段, 名称, 部件, 要求秒数, 来源, 窗口)
# 部件：元素 id，或 (id, (x0, y0, x1, y1))：只看元素外框里的一块（按外框宽高的比例）；几件一起列时要同时可读。
# 来源：“审稿”是审稿写明的留 N 秒；“独留”同审稿，另只在独留窗口里数；“必读”用默认秒数。
# 窗口：None 为全片；("独",) 为独留窗口；(t0, t1) 为给定时段（字符串时为逐词时间 段:词:起/止）。
# 可选第 7 项：不算遮挡的元素 id（写明理由）；第 8 项：字太小时要求的最小镜头缩放。
# ======================================================================
ITEMS = [
    # ---- 开头（0–72 秒，v3 已验收，只量不改）
    ("P01", "3,910 与 −19%（看数字）", [("P01-q3", (0.52, 0.66, 0.66, 0.76)), "P01-drop"], 1.0, "审稿", None),
    ("P01", "空的 Why? 栏", ["P01-why"], 1.0, "审稿", None),
    ("P03", "Felix 季度回顾署名条", ["P03-felix"], DEFAULT_REQ, "必读", None),
    ("P04", "三张决定卡 For / Against", ["P04-card0", "P04-card1", "P04-card2"], 3.0, "审稿", None),
    ("P05", "日历：Historical backtest / Run side by side / Proposed", ["P05-backtest", "P05-parallel", "P05-proposed"], 4.0, "审稿", None),
    # ---- C 章
    ("P06", "邮件卡 + 手写 Could we find a new date?", ["P06-email", "P06-soft"], DEFAULT_REQ, "必读", None),
    ("P06", "收据卡", ["P06-receipt"], DEFAULT_REQ, "必读", None),
    ("P06", "突破卡", ["P06-breakthrough"], DEFAULT_REQ, "必读", None),
    ("P07", "AMBITION / WHAT YOU KNOW 卡", ["P07-ambition"], DEFAULT_REQ, "必读", None),
    ("P07", "文章卡（标题、日期、站点）", ["P07-essay"], DEFAULT_REQ, "必读", None),
    ("P07", "Complex jobs 卡", ["P07-complex"], DEFAULT_REQ, "必读", None),
    ("P07", "搜索框 / 打字助手卡", ["P07-search", "P07-typing"], DEFAULT_REQ, "必读", None),
    ("P07", "X 帖整张（含首行、账号）", ["P07-xpost"], DEFAULT_REQ, "必读", None),
    ("P07", "X 帖 5.4m Views（原图字高 9 像素，镜头 ≥ 1.1 倍才算读得清）", [("P07-xpost", (0.29, 0.795, 0.42, 0.822))], 3.0, "审稿", None, (), 1.1),
    ("P08", "文件夹签 How to be more ambitious · Felix Rieseberg", [("P08-folder-front", (0.0, 0.55, 1.0, 1.0))], DEFAULT_REQ, "必读", None),
    ("P08", "四标签齐（标签头和说明）", [("P08-tab-speed", (0, 0, 1, 0.62)), ("P08-tab-altitude", (0, 0, 1, 0.62)),
                               ("P08-tab-depth", (0, 0, 1, 0.62)), ("P08-tab-range", (0, 0, 1, 0.62))], 3.0, "审稿", None),
    ("P09", "SUPPOSE 角标与 2 HOURS、~5 MINUTES 同时可读", ["P09-suppose", "P09-flag-2h", "P09-flag-5m"], DEFAULT_REQ, "必读", None),
    ("P09", "尺子刻度", ["P09-ruler"], DEFAULT_REQ, "必读", None),
    ("P09", "例行任务卡 Every Monday", ["P09-routine"], DEFAULT_REQ, "必读", None),
    ("P10", "填好的模板 + filled-in template", ["P10-template", "P10-tpl-label"], DEFAULT_REQ, "必读", None),
    ("P10", "三张决定卡 + preparing a decision + ALTITUDE", ["P10-decisions", "P10-dec-label", "P10-alt-word"], DEFAULT_REQ, "必读", None),
    ("P10", "便签：需要什么", ["P10-need"], DEFAULT_REQ, "必读", None),
    # ---- D 章
    ("P11", "ONE STEP AT A TIME 便签（v2 新增）", ["P11-onestep"], DEFAULT_REQ, "必读", None),
    ("P11", "改写三卡（Edit this paragraph / Dear… / total.py）", ["P11-paragraph", "P11-letter", "P11-code"], DEFAULT_REQ, "必读", None),
    ("P11", "EACH REQUEST = YOUR GUESS AT THE FIX", ["P11-guess"], DEFAULT_REQ, "必读", None),
    ("P12", "崩溃对话框", ["P12-dialog"], DEFAULT_REQ, "必读", None),
    ("P12", "GOAL 便签", ["P12-goal"], DEFAULT_REQ, "必读", None),
    ("P12", "署名 Felix's account", ["P12-felix"], DEFAULT_REQ, "必读", None),
    ("P12", "前提齐：报告 + 版本↔提交 + 三平台", ["P12-reports", "P12-version", "P12-os-windows", "P12-os-macos", "P12-os-linux"], 4.0, "审稿", None),
    ("P13", "阶梯卡", ["P13-stairs"], DEFAULT_REQ, "必读", None),
    ("P13", "台阶字 FIX ONE CRASH / KEEP APPS STABLE", ["P13-step1", "P13-step2"], DEFAULT_REQ, "必读", None),
    ("P13", "第三级 NEXT? + 红叉", ["P13-step3", "P13-cant"], DEFAULT_REQ, "必读", None),
    ("P13", "手写 YOU CAN CHECK HERE", ["P13-ok-word"], DEFAULT_REQ, "必读", None),
    ("P13", "钱袋 + make me $1M", ["P13-moneybag", "P13-1m"], DEFAULT_REQ, "必读", None),
    ("P13", "FABLE 300? (joke)", ["P13-fable"], DEFAULT_REQ, "必读", None),
    # ---- E 章
    ("P14", "假设首页 + Hypothetical home page 章", ["P14-home", "P14-hypo"], DEFAULT_REQ, "必读", None),
    ("P14", "Hypothetical home page 章（全片）", ["P14-hypo"], DEFAULT_REQ, "必读", None),
    ("P14", "转化率卡（Hypothetical）", ["P14-analytics"], DEFAULT_REQ, "必读", None),
    ("P14", "PROMPT 卡", ["P14-prompt"], DEFAULT_REQ, "必读", None),
    ("P14", "新标题 Effortless financial harmony + Why are sales down?", ["P14-hl-harmony", "P14-why"], 2.0, "独留", ("独",)),
    ("P14", "Tracking code 卡", ["P14-tracking"], DEFAULT_REQ, "必读", None),
    ("P15", "止痛药卡", ["P15-painkiller"], DEFAULT_REQ, "必读", None),
    ("P15", "TEST RESULTS (Illustration)", ["P15-lab"], DEFAULT_REQ, "必读", None),
    ("P16", "专家四问齐（Felix's depth questions）", ["P16-dq1", "P16-dq2", "P16-dq3", "P16-dq4", "P15-depth-tab"], 4.0, "审稿", None),
    ("P17", "THE ASSIGNMENT + Rewrite the assignment", ["P17-assignment", "P17-rewrite"], 2.0, "独留", ("独",)),
    # ---- F 章
    ("P18", "Claude's reply, as reported", ["P18-reply"], DEFAULT_REQ, "必读", None),
    ("P19", "周卡 v4→v5（Illustration）", ["P19-week"], DEFAULT_REQ, "必读", None),
    ("P20", "SUPPORT CHAT 卡", ["P20-chat"], DEFAULT_REQ, "必读", None),
    ("P20", "CUSTOMER REVIEWS 卡", ["P20-reviews"], DEFAULT_REQ, "必读", None),
    ("P20", "SESSION RECORDING + HEAT MAP", ["P20-rec-label", "P20-heat-label"], DEFAULT_REQ, "必读", None),
    ("P21", "客户原话气泡", ["P21-quote"], DEFAULT_REQ, "必读", None),
    ("P21", "引语标题 I still reconcile everything by hand（Illustration）", ["P21-hl-quote", "P21-illus"], DEFAULT_REQ, "必读", None),
    ("P22", "LIFT Model 主标签", ["P22-lift-title"], DEFAULT_REQ, "必读", None),
    ("P22", "LIFT 第一组 Value proposition / Relevance / Clarity", ["P22-lift-title", "P22-lift-value-proposition", "P22-lift-relevance", "P22-lift-clarity"], 4.0, "独留", ("独",)),
    ("P22", "LIFT 第二组 Anxiety / Distraction / Urgency", ["P22-lift-anxiety", "P22-lift-distraction", "P22-lift-urgency"], 4.0, "独留", ("独",)),
    # ---- G 章
    ("P23", "完整首页（Reconcile… / For small-business owners）", ["P14-home", "G-hl-5s"], 5.0, "独留", ("独",),
     ("P14-hl-reconcile", "P14-hl-harmony", "P21-hl-quote")),  # 旧标题图在新标题图正下面，被它整块盖住
    ("P23", "5-second test 秒表", ["G-stopwatch"], DEFAULT_REQ, "必读", None),
    ("P24", "三问 What does it do? / Who's it for? / Why choose it?", ["G-q1", "G-q2", "G-q3"], 3.0, "独留", ("独",)),
    ("P25", "Proposed A/B test 卡（标题、两边 50%、No results reported）", ["G-ab"], DEFAULT_REQ, "必读", None),
    ("P26", "任务单两行 + 5-SECOND TEST / + A/B TEST", ["P17-assignment", "G-assign-1", "G-assign-2"], DEFAULT_REQ, "必读", None),
    # ---- H 章
    ("P27", "Would they stop? 计时牌", ["G-timer"], DEFAULT_REQ, "必读", None),
    ("P27", "网页设计索引盒", ["H-web-index"], DEFAULT_REQ, "必读", None),
    ("P27", "书 The Art of Innovation", ["H-book"], DEFAULT_REQ, "必读", None),
    ("P27", "名词换动词 + get a stranger to stop / and get curious", ["H-noun-verb", "H-verb-1", "H-verb-2"], DEFAULT_REQ, "必读", None),
    ("P28", "三个场景：预告片、短视频、橱窗", ["H-trailer", "H-phone", "H-window"], 3.0, "独留", ("独",)),
    ("P30", "季报卡正面（Quarterly report）", ["H-qr-front"], DEFAULT_REQ, "必读", None),
    ("P30", "季报卡翻到空白面（问完留 4 秒）", ["H-qr-back"], 4.0, "独留", ("独",)),
    ("P30", "三行 half an hour / understand the cause / decide under uncertainty", ["H-qr-back", "H-qr-1", "H-qr-2", "H-qr-3"], DEFAULT_REQ, "必读", None),
    # ---- I 章
    ("P31", "回访 Has the site slowed down?", [("P18-reply", (0.0, 0.25, 1.0, 0.62))], 2.0, "必读", (436.4, 447.0)),
    ("P31", "时间尺 Current / Goal / Stretch", ["I-ruler", "I-stretch"], 2.0, "独留", ("独",)),
    ("P32", "三种做法卡", ["I-approach-1", "I-approach-2", "I-approach-3"], DEFAULT_REQ, "必读", None),
    ("P32", "加载表", ["I-load-meter"], DEFAULT_REQ, "必读", None),
    ("P33", "Felix 文章截图（Locke and Latham, 35 years）", ["I-essay"], DEFAULT_REQ, "必读", None),
    ("P33", "研究页 35 years of goal-setting research · people", ["I-journals"], 3.0, "审稿", None),
    ("P33", "便签 specific, difficult goal", ["I-goal-note"], DEFAULT_REQ, "必读", None),
    ("P33", "Self-efficacy 卡", ["I-self-efficacy"], 3.0, "审稿", None),
    ("P33", "Fast 截图 + Ambitious goals 标签", ["I-fast", "I-fast-tag"], 3.0, "审稿", None),
    ("P34", "够不着的小人", ["I-out-of-reach"], DEFAULT_REQ, "必读", None),
    # ---- J 章
    ("P35", "黑板 Homework?", ["J-bb-homework"], DEFAULT_REQ, "必读", None),
    ("P35", "黑板标题 Two unsolved statistics problems", ["J-bb-unsolved"], DEFAULT_REQ, "必读", None),
    ("P35", "本子", ["J-notebook-written"], DEFAULT_REQ, "必读", None),
    ("P36", "一英里卡 One mile / May 1954 / 46 days later", ["J-track"], 3.0, "审稿", None),
    ("P36", "马拉松卡 London Marathon 2026 两行成绩", ["J-marathon", "J-marathon-row2"], 5.0, "审稿", None),
    # ---- K 章
    ("P38", "Gizmodo 报道题页", ["K-gizmodo"], DEFAULT_REQ, "必读", None),
    ("P38", "产品经理卡 / 没有望远镜", ["K-pm", "K-no-telescope"], DEFAULT_REQ, "必读", None),
    ("P38", "星图 + 126,000+ stars", ["K-starfield", "K-126k"], 3.0, "审稿", None),
    ("P39", "工具签 Claude Code / Jev / Codex", ["K-tool-claude-code", "K-tool-jev", "K-tool-codex"], DEFAULT_REQ, "必读", None),
    ("P39", "光变曲线（Illustration）", ["K-lightcurve"], DEFAULT_REQ, "必读", None),
    ("P39", "清单 Choose the tests / Check the candidates", ["K-checklist"], DEFAULT_REQ, "必读", None),
    ("P39", "PLANET CANDIDATE / FOLLOW-UP NEEDED 印章", ["K-stamp"], 4.0, "独留", ("独",)),
    # ---- L 章
    # P40：审稿“问完给 4 秒再给回答”。整轨里问句和回答之间只有一拍（留白记录 #31 定的，整轨不动），
    # 这里量的是画面：回答（ASK FIRST 便签）出现之前，邮件能读多久
    ("P40", "邮件 Could you update these numbers for tomorrow?（回答出现前留 4 秒）", ["L-email"], 4.0, "独留", ("独",)),
    ("P40", "ASK FIRST 便签", ["L-ask"], DEFAULT_REQ, "必读", None),
    ("P41", "Sam Altman 博客题页", ["L-altman-title"], DEFAULT_REQ, "必读", None),
    ("P41", "Sam Altman 正文 Make it easy to take risks", ["L-altman"], DEFAULT_REQ, "必读", None),
    ("P41", "FIRST QUESTION 小票", ["L-receipt"], DEFAULT_REQ, "必读", None),
    ("P42", "THEN 清单", ["L-steps"], DEFAULT_REQ, "必读", None),
    ("P42", "最后的卡 Who will use this page, and what will they decide?", ["L-final"], 5.0, "独留", ("独",)),
]


# ======================================================================
# 动画轨道（同底座 anim.ts）
# ======================================================================
def ease(u, kind):
    if kind == "cubic":
        return 4 * u ** 3 if u < 0.5 else 1 - (-2 * u + 2) ** 3 / 2
    return u


def sample_keys(keys, x):
    if x <= keys[0]["t"]:
        return keys[0]["v"]
    if x >= keys[-1]["t"]:
        return keys[-1]["v"]
    for a, c in zip(keys, keys[1:]):
        if x <= c["t"]:
            u = (x - a["t"]) / max(1e-9, c["t"] - a["t"])
            return a["v"] + (c["v"] - a["v"]) * ease(u, c.get("ease", "linear"))
    return keys[-1]["v"]


def ev(tr, t, default):
    if tr is None:
        return default
    if isinstance(tr, (int, float)):
        return tr
    if "value" in tr:
        return tr["value"]
    if "keys" in tr:
        x = t
        if "over" in tr:
            o = tr["over"]
            u = min(1.0, max(0.0, (t - o["start"]) / max(1e-9, o["end"] - o["start"])))
            x = ease(u, o.get("ease", "linear"))
        return sample_keys(tr["keys"], x)
    if "spring" in tr:
        s = tr["spring"]
        if t <= s["start"]:
            return tr["from"]
        return tr["to"] + (tr["from"] - tr["to"]) * math.exp(-(t - s["start"]) * 9)
    if "steps" in tr:
        v = tr["steps"][0]["v"]
        for st in tr["steps"]:
            if t >= st["t"]:
                v = st["v"]
        return v
    return default


def shown(el, t):
    sh = el.get("show")
    return not sh or any((w.get("from") is None or t >= w["from"]) and (w.get("to") is None or t < w["to"]) for w in sh)


# ======================================================================
# 尺寸
# ======================================================================
def asset_path(src):
    return MEDIA / "paper" / src[len(LIB):] if src.startswith(LIB) else MEDIA / src


@lru_cache(maxsize=None)
def png_size(src):
    p = asset_path(src)
    with open(p, "rb") as f:
        head = f.read(24)
    return struct.unpack(">II", head[16:24])


def frame0(src):
    return src.replace("%03d", "000")


_FONT_FILES = {"marker": "PermanentMarker-Regular.ttf", "hand": "Kalam-Bold.ttf", "caption": "Caveat-Bold.ttf"}


@lru_cache(maxsize=None)
def _font(family, size):
    try:
        from PIL import ImageFont  # noqa: PLC0415

        return ImageFont.truetype(str(MEDIA / "stage" / "fonts" / _FONT_FILES.get(family, "Kalam-Bold.ttf")), int(round(size)))
    except Exception:  # noqa: BLE001 —— 没有图像库时按字数估
        return None


def text_size(el):
    runs = el["text"] if isinstance(el["text"], list) else [el["text"]]
    s = "".join(r if isinstance(r, str) else r["text"] for r in runs)
    f = el["font"]
    size = f["size"]
    lines = s.split("\n")
    font = _font(f["family"], size)
    ls = f.get("letterSpacing", 0) * size
    if font is not None:
        w = max(font.getlength(line) + ls * len(line) for line in lines)
    else:
        w = max(len(line) for line in lines) * size * 0.55
    lh = f.get("lineHeight") or 1.25
    style = el.get("style") or {}
    if isinstance(style.get("width"), (int, float)):
        w = style["width"]
    return w, size * lh * len(lines)


# ======================================================================
# 字迹：卡面图上和纸色差得多的像素（字、线、色块）。“被挡”和“在画内”都只看字迹，盖住空白纸边不算
# ======================================================================
INK_CELL = 4


@lru_cache(maxsize=None)
def ink_mask(src):
    """返回 (累加表, 网格宽, 网格高)：每格 INK_CELL 原图像素里字迹的比例。读不了图时返回 None（整块都当字迹）。"""
    try:
        import numpy as np  # noqa: PLC0415
        from PIL import Image  # noqa: PLC0415
    except ImportError:
        return None
    a = np.asarray(Image.open(asset_path(src)).convert("RGBA")).astype(np.float32)
    lum = 0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]
    solid = a[..., 3] > 128
    if not solid.any():
        return None
    ink = solid & (np.abs(lum - np.median(lum[solid])) > 60)
    h, w = ink.shape
    gh, gw = h // INK_CELL, w // INK_CELL
    g = ink[: gh * INK_CELL, : gw * INK_CELL].reshape(gh, INK_CELL, gw, INK_CELL).mean(axis=(1, 3))
    sat = np.zeros((gh + 1, gw + 1))
    sat[1:, 1:] = g.cumsum(0).cumsum(1)
    return sat, gw, gh


@lru_cache(maxsize=None)
def alpha_grid(src):
    """图的不透明网格（每格 INK_CELL 原图像素里不透明像素的比例）；读不了图时返回 None（整块算不透明）。"""
    try:
        import numpy as np  # noqa: PLC0415
        from PIL import Image  # noqa: PLC0415
    except ImportError:
        return None
    a = np.asarray(Image.open(asset_path(src)).convert("RGBA"))[..., 3] > 128
    h, w = a.shape
    gh, gw = max(1, h // INK_CELL), max(1, w // INK_CELL)
    return a[: gh * INK_CELL, : gw * INK_CELL].reshape(gh, INK_CELL, gw, INK_CELL).mean(axis=(1, 3))


@lru_cache(maxsize=None)
def ink_grid(src):
    m = ink_mask(src)
    if m is None:
        return None
    sat = m[0]
    return sat[1:, 1:] - sat[:-1, 1:] - sat[1:, :-1] + sat[:-1, :-1]


class Ink:
    """一个成员的字迹：full 是它整张图的画布外框，rect 是要看的那块（画布坐标）。"""

    def __init__(self, src):
        self.m = ink_mask(src) if src else None
        self.g = ink_grid(src) if src else None

    def covered(self, full, r, ofull, osrc):
        """画布矩形 r 里、被外框 ofull 的图 osrc（不透明部分）盖住的字迹量。"""
        import numpy as np  # noqa: PLC0415

        r = (max(r[0], full[0], ofull[0]), max(r[1], full[1], ofull[1]), min(r[2], full[2], ofull[2]), min(r[3], full[3], ofull[3]))
        if r[2] <= r[0] or r[3] <= r[1]:
            return 0.0
        ag = alpha_grid(osrc) if osrc else None
        if self.g is None or ag is None:
            if ag is None:
                return self.amount(full, r)
            # 目标没有字迹图（整块算字迹）：按遮挡图的不透明比例折算
            gh, gw = ag.shape
            ow, oh = ofull[2] - ofull[0], ofull[3] - ofull[1]
            j0, j1 = int((r[0] - ofull[0]) / ow * gw), max(int((r[0] - ofull[0]) / ow * gw) + 1, int(math.ceil((r[2] - ofull[0]) / ow * gw)))
            i0, i1 = int((r[1] - ofull[1]) / oh * gh), max(int((r[1] - ofull[1]) / oh * gh) + 1, int(math.ceil((r[3] - ofull[1]) / oh * gh)))
            sub = ag[max(0, i0):min(gh, i1), max(0, j0):min(gw, j1)]
            return (r[2] - r[0]) * (r[3] - r[1]) * (float(sub.mean()) if sub.size else 0.0)
        g = self.g
        gh, gw = g.shape
        fw, fh = full[2] - full[0], full[3] - full[1]
        x0 = max(0, int((r[0] - full[0]) / fw * gw))
        x1 = min(gw, int(math.ceil((r[2] - full[0]) / fw * gw)))
        y0 = max(0, int((r[1] - full[1]) / fh * gh))
        y1 = min(gh, int(math.ceil((r[3] - full[1]) / fh * gh)))
        if x1 <= x0 or y1 <= y0:
            return 0.0
        cx = full[0] + (np.arange(x0, x1) + 0.5) / gw * fw
        cy = full[1] + (np.arange(y0, y1) + 0.5) / gh * fh
        ah, aw = ag.shape
        ow, oh = ofull[2] - ofull[0], ofull[3] - ofull[1]
        jx = np.clip(((cx - ofull[0]) / ow * aw).astype(int), 0, aw - 1)
        iy = np.clip(((cy - ofull[1]) / oh * ah).astype(int), 0, ah - 1)
        inside_x = (cx >= ofull[0]) & (cx < ofull[2])
        inside_y = (cy >= ofull[1]) & (cy < ofull[3])
        a = ag[np.ix_(iy, jx)] * np.outer(inside_y, inside_x)
        return float((g[y0:y1, x0:x1] * a).sum())

    def amount(self, full, r):
        """画布矩形 r 里的字迹量（按网格格数计；没有字迹图时按面积）。"""
        r = (max(r[0], full[0]), max(r[1], full[1]), min(r[2], full[2]), min(r[3], full[3]))
        if r[2] <= r[0] or r[3] <= r[1]:
            return 0.0
        if self.m is None:
            return (r[2] - r[0]) * (r[3] - r[1])
        sat, gw, gh = self.m
        fw, fh = full[2] - full[0], full[3] - full[1]
        x0 = int(round((r[0] - full[0]) / fw * gw))
        x1 = int(round((r[2] - full[0]) / fw * gw))
        y0 = int(round((r[1] - full[1]) / fh * gh))
        y1 = int(round((r[3] - full[1]) / fh * gh))
        x0, x1, y0, y1 = max(0, x0), min(gw, x1), max(0, y0), min(gh, y1)
        if x1 <= x0 or y1 <= y0:
            return 0.0
        return float(sat[y1, x1] - sat[y0, x1] - sat[y1, x0] + sat[y0, x0])

    def bbox(self, full, r):
        """r 里字迹的外框（画布坐标）；没有字迹图时就是 r。"""
        if self.m is None:
            return r
        lo, hi = r, None
        # 二分不值当：按 16 份扫边
        def has(a):
            return self.amount(full, a) > 0.5
        x0, y0, x1, y1 = r
        n = 32
        xs = [x0 + (x1 - x0) * i / n for i in range(n + 1)]
        ys = [y0 + (y1 - y0) * i / n for i in range(n + 1)]
        L_ = next((xs[i] for i in range(n) if has((xs[i], y0, xs[i + 1], y1))), x0)
        R_ = next((xs[i + 1] for i in reversed(range(n)) if has((xs[i], y0, xs[i + 1], y1))), x1)
        T_ = next((ys[i] for i in range(n) if has((x0, ys[i], x1, ys[i + 1]))), y0)
        B_ = next((ys[i + 1] for i in reversed(range(n)) if has((x0, ys[i], x1, ys[i + 1]))), y1)
        return (L_, T_, R_, B_)


def ink_src(n):
    """n 的字迹图：补丁、印章取卡面图，图取自己，序列帧取最后一帧；字、便签、组没有（整块都算字迹）。"""
    el = n.el
    flow = next((c for c in n.chain[-1:] if c.el.get("_flow")), None)
    if el.get("type") == "image":
        src = el["src"]
        return src if isinstance(src, str) else src["steps"][-1]["v"]
    if el.get("type") == "frames":
        return el["src"].replace("%03d", f"{el['count'] - 1:03d}")
    if el.get("type") == "part" and el["part"] in ("patch", "stamp"):
        src = el["params"]["src"]
        return src if isinstance(src, str) else src["steps"][-1]["v"]
    return None if flow is None else None


# ======================================================================
# 元素树压平：每个叶子带画的先后（同底座：层叠上下文里先比 z，再比文档顺序）和一串祖先
# ======================================================================
class Node:
    __slots__ = ("el", "parent", "ox", "oy", "w", "h", "key", "kind", "id", "top", "chain")

    def __init__(self, el, parent, ox, oy, w, h, key, kind):
        self.el, self.parent, self.ox, self.oy, self.w, self.h, self.key, self.kind = el, parent, ox, oy, w, h, key, kind
        self.id = el.get("id")
        self.top = parent.top if parent else self
        self.chain = (parent.chain if parent else []) + [self]


def expand(el):
    """部件展开成底座元素（同 parts/src）：返回 (自己的尺寸, [(子元素, 偏移 x, 偏移 y, 种类)])。"""
    if el.get("type") == "part":
        p = el["params"]
        if el["part"] == "patch":
            src = p["src"] if isinstance(p["src"], str) else p["src"]["steps"][0]["v"]
            iw, ih = png_size(src)
            w = p["width"]
            h = ih * w / iw
            kids = [(c, 0, 0, None) for c in p.get("before", [])]
            kids.append(({"type": "image", "src": src, "width": w, "_flow": True}, 0, 0, "image"))
            kids += [({"type": "image", "src": tp.get("src") or f"{LIB}tape/{tp['color']}.png", **{k: v for k, v in tp.items() if k not in ("color", "src")}}, 0, 0, "tape")
                     for tp in p.get("tapes", [])]
            kids += [(c, 0, 0, None) for c in p.get("children", [])]
            return (w, h), kids
        if el["part"] == "sticky-note":
            src = p.get("src") or f"{LIB}sticky/{p['paper']}.png"
            iw, ih = png_size(src)
            w = p["width"]
            h = ih * w / iw
            kids = [({"type": "image", "src": src, "width": w, "_flow": True}, 0, 0, "image")]
            kids += [({"type": "image", "src": tp.get("src") or f"{LIB}tape/{tp['color']}.png", **{k: v for k, v in tp.items() if k not in ("color", "src")}}, 0, 0, "tape")
                     for tp in p.get("tapes", [])]
            kids += [(c, 0, 0, None) for c in p.get("children", [])]
            return (w, h), kids
        if el["part"] == "stamp":
            iw, ih = png_size(p["src"])
            w = el.get("width", iw)
            return (w, ih * w / iw), [({"type": "image", "src": p["src"], "width": w, "_flow": True}, 0, 0, "image")]
        raise SystemExit(f"不认识的部件 {el['part']}")
    t = el["type"]
    if t == "image":
        src = el["src"] if isinstance(el["src"], str) else el["src"]["steps"][0]["v"]
        iw, ih = png_size(src)
        w = el["width"]
        return (w, el.get("height") or ih * w / iw), []
    if t == "frames":
        iw, ih = png_size(frame0(el["src"]))
        w = el["width"]
        return (w, ih * w / iw), []
    if t == "text":
        return text_size(el), []
    if t == "path":
        return (el["width"], el["height"]), []
    if t == "group":
        kids = [(c, 0, 0, None) for c in el.get("children", [])]
        return (el.get("width", 0), el.get("height", 0)), kids
    return (el.get("width", 0), el.get("height", 0)), []


def flatten(layout):
    nodes = []

    def visit(el, parent, base_x, base_y, key, kind=None):
        (w, h), kids = expand(el)
        flow = el.get("_flow")
        ox = 0 if flow else (el.get("x", 0) if isinstance(el.get("x", 0), (int, float)) else 0)
        oy = 0 if flow else (el.get("y", 0) if isinstance(el.get("y", 0), (int, float)) else 0)
        k = kind or el.get("type")
        if k == "image" and "shadow" in str(el.get("src", "")) or str(el.get("id", "")).endswith("-shadow"):
            k = "shadow"
        n = Node(el, parent, base_x + ox, base_y + oy, w, h, key, k)
        nodes.append(n)
        for i, (c, _, _, ck) in enumerate(kids):
            visit(c, n, 0, 0, key + ((c.get("z") or 0, i),), ck)
        return n

    order = 0
    for d in layout.get("decor", []):
        for i, el in enumerate(d["elements"]):
            visit(el, None, 0, 0, ((el.get("z") or 0, 0, order, i),))
        order += 1
    for si, s in enumerate(layout["stations"]):
        X, Y = s["region"]["x"], s["region"]["y"]
        for i, el in enumerate(s["elements"]):
            visit(el, None, X, Y, ((el.get("z") or 0, 1, si, i),))
    return nodes


ZIG_KEY = ((0, 2, 0, 0),)


def chain_window(n):
    """n 和祖先的显示窗口交起来的大致范围 (起, 止)：只看各层第一个窗口的起点和最后一个窗口的终点。"""
    a, c = 0.0, math.inf
    for m in n.chain:
        sh = m.el.get("show")
        if sh:
            a = max(a, min((w.get("from") or 0.0) for w in sh))
            ends = [w.get("to") for w in sh]
            c = min(c, math.inf if any(e is None for e in ends) else max(ends))
    return a, c


def animated(n):
    """n 或祖先有会动的平移、缩放、擦出。"""
    return any(isinstance(m.el.get(k), dict) for m in n.chain for k in ("translateX", "translateY", "scale", "wipe"))


_PLACED = {}


def placed(n, t):
    """t 时 n 的画布外框（已按祖先的擦出裁过）、累计不透明度、露出的比例；不显示时返回 None。"""
    key = (id(n), round(t * 100))
    if key in _PLACED:
        return _PLACED[key]
    out = _placed(n, t)
    _PLACED[key] = out
    return out


def _placed(n, t):
    op = 1.0
    s, tx, ty = 1.0, 0.0, 0.0  # 从顶层往下：画布 = s × 本层本地 + (tx, ty)
    clip = None
    for m in n.chain:
        el = m.el
        if not shown(el, t):
            return None
        op *= ev(el.get("opacity"), t, 1.0)
        if op <= 0.01:
            return None
        sc = ev(el.get("scale"), t, 1.0)
        dx = ev(el.get("translateX"), t, 0.0)
        dy = ev(el.get("translateY"), t, 0.0)
        cx, cy = m.w / 2, m.h / 2
        # 本层本地点 p → 上层：o + c + sc (p − c) + d（CSS 缩放以自身中心为原点）
        tx, ty = tx + s * (m.ox + cx - sc * cx + dx), ty + s * (m.oy + cy - sc * cy + dy)
        s *= sc
        if el.get("wipe") is not None:  # clip-path：自己和子件都裁到自己的外框，右边按擦出比例收
            wp = max(0.0, min(1.0, ev(el["wipe"], t, 1.0)))
            cb = (tx, ty, tx + s * m.w * wp, ty + s * m.h)
            clip = cb if clip is None else (max(clip[0], cb[0]), max(clip[1], cb[1]), min(clip[2], cb[2]), min(clip[3], cb[3]))
    full = (tx, ty, tx + s * n.w, ty + s * n.h)
    # 认帧动画（翻卡等）播完 clock 才算显现完毕：之前画的是前面的帧（v2 漏了，P16、P27 从 clock 开始前就算）
    done = 1.0
    for m in n.chain:
        ck = m.el.get("clock") if m.el.get("type") == "frames" else None
        if ck and t < ck["end"] - 1e-6:
            done = 0.0
    if clip is None:
        return full, op, done, full
    box = (max(full[0], clip[0]), max(full[1], clip[1]), min(full[2], clip[2]), min(full[3], clip[3]))
    if box[2] <= box[0] or box[3] <= box[1]:
        return None
    fa = max(1e-9, (full[2] - full[0]) * (full[3] - full[1]))
    return box, op, min(done, (box[2] - box[0]) * (box[3] - box[1]) / fa), full


# ======================================================================
# 小炸
# ======================================================================
def zig_boxes(route, t):
    """小炸身体和手里道具（细条）在画布上的外框。"""
    path = route["zig"]["path"]
    x, y = b.sample_path(path, t)
    out = [(x + b_[0], y + b_[1], x + b_[2], y + b_[3]) for b_ in ZIG_SHAPE]
    act = next((a for a in route["zig"]["actions"] if a["start"] <= t < a["end"]), None)
    hold = next((h for h in route["zig"]["holds"] if h["start"] <= t < h["end"]), None)
    if act and hold and hold["item"] in TIPS:
        f = 1 if act["facing"] == "right" else -1
        tip = TIPS[hold["item"]]
        x0, y0 = x + f * HAND[0], y + HAND[1]
        x1, y1 = x + f * tip[0], y + tip[1]
        n = max(2, int(math.hypot(x1 - x0, y1 - y0) / PROP_W))
        for i in range(n + 1):
            px, py = x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n
            out.append((px - PROP_W / 2, py - PROP_W / 2, px + PROP_W / 2, py + PROP_W / 2))
    return out


def stands(route, stop=None):
    """小炸每次原地站（脚底不动）的起止。stop（v5 加）：片尾拉向全景开始的时刻，之后不算（全景里小炸只是总览上的一个小人，
    接着是结束语）。"""
    path = route["zig"]["path"]
    out, cur = [], None
    for a, c in zip(path, path[1:]):
        if a["x"] == c["x"] and a["y"] == c["y"]:
            cur = (cur[0] if cur else a["t"], c["t"])
        else:
            if cur:
                out.append(cur)
            cur = None
    if cur:
        out.append(cur)
    end = route["duration"]
    if out and abs(out[-1][1] - path[-1]["t"]) < 1e-6 and path[-1]["t"] < end:
        out[-1] = (out[-1][0], end)
    # v4 加：坐纸飞机的起飞、落地两拍脚底不动，但人和飞机都在动，不算原地站（扣掉这几段）
    fly = [(a["start"], a["end"]) for a in route["zig"]["actions"] if a["action"].startswith("plane_")]
    for f0, f1 in fly:
        cut = []
        for s0, s1 in out:
            if s1 <= f0 or s0 >= f1:
                cut.append((s0, s1))
                continue
            if s0 < f0:
                cut.append((s0, f0))
            if s1 > f1:
                cut.append((f1, s1))
        out = cut
    if stop is not None:
        out = [(s0, min(s1, stop)) for s0, s1 in out if s0 < stop]
    return out


# ======================================================================
# 量
# ======================================================================
def overlap(a, c):
    return max(0.0, min(a[2], c[2]) - max(a[0], c[0])) * max(0.0, min(a[3], c[3]) - max(a[1], c[1]))


def sub_box(box, frac):
    if frac is None:
        return box
    x0, y0, x1, y1 = box
    return (x0 + (x1 - x0) * frac[0], y0 + (y1 - y0) * frac[1], x0 + (x1 - x0) * frac[2], y0 + (y1 - y0) * frac[3])


def to_screen(c, box):
    cx, cy, s = c
    hw, hh = SCREEN_W / 2, SCREEN_H / 2
    return ((box[0] - cx) * s + hw, (box[1] - cy) * s + hh, (box[2] - cx) * s + hw, (box[3] - cy) * s + hh)


def words_time(words, spec):
    para, word, side = spec.split(":")
    sys.path.insert(0, str(HERE))
    import b13_lib as L  # noqa: PLC0415

    return L.W.s(para, word) if side == "起" else L.W.e(para, word)


class Checker:
    def __init__(self, layout, route, words):
        use_frame(route)
        self.layout, self.route, self.words = layout, route, words
        self.nodes = flatten(layout)
        self.by_id = {}
        for n in self.nodes:
            if n.id and n.id not in self.by_id:
                self.by_id[n.id] = n
        self.sents = [(s["start"], s["end"]) for s in words["sentences"]]
        self.keys = route["camera"]["keys"]
        self.dur = route["duration"]
        self.stop = pull_start(route, layout)  # 片尾拉远开始：之后不数
        self.occluders = [n for n in self.nodes if n.kind in ("image", "tape", "frames", "text") and n.kind != "shadow"]
        self._env = {}
        self._cam = {}

    def first_shown(self, n):
        t = round(chain_window(n)[0], 1)
        while t <= self.dur:
            p = placed(n, t)
            if p and p[1] >= 0.95 and p[2] >= 0.98:
                return t
            t = round(t + DT, 3)
        return None

    def envelope(self, n):
        """n 在全片可能占到的画布范围（每 0.5 秒取一次的并集），用来先筛可能挡住它的元素。"""
        if n not in self._env:
            box = None
            a, c = chain_window(n)
            t, c = a + 0.01, min(c, self.dur)
            step = 0.5 if animated(n) else max(0.5, c - a)
            while t <= c:
                p = placed(n, t)
                if p:
                    bx = p[0]
                    box = bx if box is None else (min(box[0], bx[0]), min(box[1], bx[1]), max(box[2], bx[2]), max(box[3], bx[3]))
                t += step
            self._env[n] = box
        return self._env[n]

    def osrc(self, o):
        """遮挡物的图（算不透明部分用）；字没有图。"""
        el = o.el
        if el.get("type") == "image":
            src = el["src"]
            return src if isinstance(src, str) else src["steps"][-1]["v"]
        if el.get("type") == "frames":
            return el["src"].replace("%03d", f"{el['count'] - 1:03d}")
        return None

    def cam(self, t):
        k = round(t * 100)
        if k not in self._cam:
            self._cam[k] = b.sample_cam(self.keys, t)
        return self._cam[k]

    def caption_on(self, t):
        return any(a <= t <= e for a, e in self.sents)

    def next_new_content(self, members, t_from):
        """t_from 之后第一件新内容出现的时刻（不算细线批注、不算这几件自己的部件）。"""
        own = set()
        for m in members:
            for n in self.nodes:
                if m in n.chain:
                    own.add(n)
        best = min(self.dur, self.stop)
        for n in self.nodes:
            if n.parent is not None or n.kind == "path" or n in own:
                continue
            sh = n.el.get("show")
            if sh and sh[0].get("from") is not None and t_from + 0.05 < sh[0]["from"] < best:
                best = sh[0]["from"]
        return best

    def measure(self, item, trace=None):
        """trace：给一个列表时，逐帧记下 (t, 原因)（调试用；原因为空表示可读）。"""
        para, name, parts, req, src, win = item[:6]
        ignore = set(item[6]) if len(item) > 6 else set()
        min_scale = (item[7] if len(item) > 7 else 0.0) * FRAME_K
        members = []
        for p in parts:
            pid, frac = (p, None) if isinstance(p, str) else p
            if pid not in self.by_id:
                return {"para": para, "name": name, "req": req, "src": src, "error": f"找不到 {pid}"}
            members.append((self.by_id[pid], frac))
        nodes_only = [m for m, _ in members]
        # 画的先后：补丁、便签、印章按它的卡面图算（自己的胶带、子件画在卡面图上面）
        leaf = {m: next((n for n in self.nodes if n.parent is m and n.el.get("_flow")), m) for m in nodes_only}
        inks = {m: Ink(ink_src(m)) for m in nodes_only}
        firsts = [self.first_shown(m) for m in nodes_only]
        if any(f is None for f in firsts):
            return {"para": para, "name": name, "req": req, "src": src, "error": "从未完整显现（被裁或没擦完）"}
        t_all = max(firsts)
        t0, t1 = t_all, self.dur
        if win == ("独",):
            t1 = self.next_new_content(nodes_only, t_all - 0.05)
        elif win:
            a, c = win
            t0 = max(t_all, words_time(self.words, a) if isinstance(a, str) else a)
            t1 = words_time(self.words, c) if isinstance(c, str) else c
        t1 = min(t1, self.stop)
        # 候选遮挡：画在上面、范围有交叠；整块看时不算自己的胶带和子件，也不算同列的另几件
        cands = {}
        for m, frac in members:
            env = self.envelope(m)
            lst = []
            for o in self.occluders:
                if o.key <= leaf[m].key or o is leaf[m] or (o.id in ignore) or (o.top.id in ignore):
                    continue
                if frac is None and m in o.chain:
                    continue
                if any(mm in o.chain for mm in nodes_only if mm is not m):
                    continue
                e2 = self.envelope(o)
                if e2 and env and overlap(env, e2) > 0:
                    lst.append(o)
            cands[m] = lst
        zig_over = {m: ZIG_KEY > leaf[m].key for m in nodes_only}
        ok_t, inframe_t, run, best_run = 0.0, 0.0, 0.0, 0.0
        blockers = {}
        t = t0
        while t < t1 - 1e-9:
            c, c1, c2 = self.cam(t), self.cam(t - DT / 2), self.cam(t + DT / 2)
            good, all_in = c[2] >= min_scale, True
            why = [] if good else ["镜头太远"]
            for m, frac in members:
                pl = placed(m, t)
                if not pl or pl[1] < 0.95 or pl[2] < 0.98:
                    good = all_in = False
                    why.append("未显现")
                    continue
                full = pl[3]
                r = sub_box(full, frac)
                ink = inks[m]
                total = ink.amount(full, r)
                if total <= 0:
                    total = 1e-9
                bb = ink.bbox(full, r)
                sb = to_screen(c, bb)
                bottom = TAPE[1] if self.caption_on(t) and sb[2] > TAPE[0] and sb[0] < TAPE[2] else SCREEN_H - EDGE
                if sb[0] < EDGE or sb[1] < EDGE or sb[2] > SCREEN_W - EDGE or sb[3] > bottom:
                    good = all_in = False
                    why.append(f"出画{tuple(round(v) for v in sb)}")
                    continue
                s1, s2 = to_screen(c1, bb), to_screen(c2, bb)
                v = max(math.hypot(s2[0] - s1[0], s2[1] - s1[1]), math.hypot(s2[2] - s1[2], s2[3] - s1[3])) / DT
                if v >= SPEED_MAX:
                    good = False
                    why.append(f"快{v:.0f}")
                cov, who = 0.0, None
                for o in cands[m]:
                    q = placed(o, t)
                    if not q or q[1] < 0.3:
                        continue
                    qb = q[0]
                    if overlap(r, qb) <= 0:
                        continue
                    if frac is None and o.kind == "text" and overlap(r, qb) > 0.7 * (qb[2] - qb[0]) * (qb[3] - qb[1]):
                        continue  # 写在这张卡上的批注（整张看时算卡的一部分）
                    osrc = self.osrc(o)
                    a = ink.covered(full, r, q[3], osrc) if osrc else ink.amount(full, (max(r[0], qb[0]), max(r[1], qb[1]), min(r[2], qb[2]), min(r[3], qb[3])))
                    if osrc and q[0] != q[3]:  # 遮挡物自己被裁过：只算露出来的那块
                        a = min(a, ink.amount(full, (max(r[0], qb[0]), max(r[1], qb[1]), min(r[2], qb[2]), min(r[3], qb[3]))))
                    if a > 0:
                        cov += a
                        if who is None or a > who[1]:
                            who = (o.id or (o.parent.id if o.parent else "?"), a)
                if zig_over[m]:
                    za = 0.0
                    for zb in zig_boxes(self.route, t):
                        if overlap(r, zb) > 0:
                            za += ink.amount(full, (max(r[0], zb[0]), max(r[1], zb[1]), min(r[2], zb[2]), min(r[3], zb[3])))
                    if za > 0:
                        cov += za
                        if who is None or za > who[1]:
                            who = ("小炸", za)
                if cov / total > COVER_MAX:
                    good = False
                    why.append(f"挡{who[0]}{cov / total:.0%}")
                    blockers[who[0]] = blockers.get(who[0], 0.0) + DT
            if trace is not None:
                trace.append((round(t, 2), "；".join(why)))
            if all_in:
                inframe_t += DT
            if good:
                ok_t += DT
                run += DT
                best_run = max(best_run, run)
            else:
                run = 0.0
            t = round(t + DT, 4)
        top_block = sorted(blockers.items(), key=lambda kv: -kv[1])[:2]
        return {"para": para, "name": name, "req": req, "src": src, "t0": round(t0, 2), "t1": round(t1, 2),
                "ok": round(ok_t, 1), "run": round(best_run, 1), "inframe": round(inframe_t, 1),
                "blocked": [(k, round(v, 1)) for k, v in top_block], "pass": best_run + 1e-6 >= req}


def pull_start(route, layout):
    """片尾拉到全景那段镜头运动开始的时刻：第一个全景关键帧（画面高 ≥ 画布高的 99%）往前，镜头一直在动的那段的起点。
    没有拉到全景时返回片长。"""
    keys = route["camera"]["keys"]
    full_s = SCREEN_H / layout["canvas"]["height"] * 1.01
    i = next((j for j, k in enumerate(keys) if k["scale"] <= full_s), None)
    if i is None:
        return route["duration"]

    def moving(a, c):
        return abs(a["scale"] - c["scale"]) > 1e-6 or abs(a["x"] - c["x"]) > 0.05 or abs(a["y"] - c["y"]) > 0.05

    while i > 0 and moving(keys[i - 1], keys[i]):
        i -= 1
    return keys[i]["t"]


def report(results, st, dur, longest=10.0, stop=None):
    lines = ["# 必读内容自查（readcheck13）", "",
             f"条件：显现完毕（认帧动画播完）、整块在画内（不进字幕胶带）、屏幕速度 < {SPEED_MAX:.0f} 像素/秒、被挡 ≤ {COVER_MAX:.0%}（小炸按实际轮廓，含头发）；每 {DT} 秒取一帧。按最长连续可读判过。"
             + (f"片尾 {stop:g} 秒起镜头拉向全景，之后不数。" if stop is not None and stop < dur else ""),
             "", "| 段 | 必读内容 | 要求 | 来源 | 数的时段 | 可读累计 | 最长连续 | 在画内 | 主要遮挡（秒） | 结论 |", "|---|---|---|---|---|---|---|---|---|---|"]
    bad = 0
    for r in results:
        if "error" in r:
            lines.append(f"| {r['para']} | {r['name']} | {r['req']} | {r['src']} | — | — | — | — | {r['error']} | **不过** |")
            bad += 1
            continue
        blk = "；".join(f"{k} {v}" for k, v in r["blocked"]) or "—"
        ok = "过" if r["pass"] else "**不过**"
        bad += not r["pass"]
        lines.append(f"| {r['para']} | {r['name']} | {r['req']:g} 秒 | {r['src']} | {r['t0']:.1f}–{r['t1']:.1f} | {r['ok']:.1f} | {r['run']:.1f} | {r['inframe']:.1f} | {blk} | {ok} |")
    lines += ["", f"## 小炸原地站（超过 {longest:g} 秒不过；列出 ≥ 6 秒的）", "", "| 起 | 止 | 秒数 | 结论 |", "|---|---|---|---|"]
    zbad = 0
    for a, c in st:
        if c - a >= 6.0:
            ok = c - a <= longest + 1e-6
            zbad += not ok
            lines.append(f"| {a:.2f} | {c:.2f} | {c - a:.1f} | {'过' if ok else '**不过**'} |")
    lines += ["", f"必读内容 {len(results)} 项，不过 {bad} 项；原地站超过 {longest:g} 秒 {zbad} 次。片长 {dur} 秒。"]
    return "\n".join(lines), bad + zbad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(EP))
    ap.add_argument("--out")
    ap.add_argument("--json")
    ap.add_argument("--only", help="只量名称里含这个字的项（调试用）")
    a = ap.parse_args()
    d = Path(a.data)
    layout = json.loads((d / "layout.json").read_text())
    route = json.loads((d / "route.json").read_text())
    words = json.loads((d / "words.json").read_text())
    ck = Checker(layout, route, words)
    items = [i for i in ITEMS if not a.only or a.only in i[1] or a.only == i[0]]
    results = [ck.measure(i) for i in items]
    text, bad = report(results, stands(route, ck.stop), route["duration"], stop=ck.stop)
    print(text)
    if a.out:
        Path(a.out).write_text(text + "\n")
    if a.json:
        Path(a.json).write_text(json.dumps(results, ensure_ascii=False, indent=1) + "\n")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
