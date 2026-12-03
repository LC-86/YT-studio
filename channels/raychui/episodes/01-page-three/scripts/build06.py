"""第 06 步：01-page-three 全片画布与路线（#11 返工：内容沿路铺开，小炸边走边讲，镜头一直跟着动）。

    python3 scripts/build06.py            # 写 layout.json、route.json，打印自查结果
    python3 scripts/build06.py --check    # 只自查，不写文件

站点、条带、每一步走到哪、每块内容在哪个词显现都在这里；计算见 build06_engine.py。之后的修改直接改两份 JSON。
时间按 逐词时间表.tsv（插入留白后的整轨 narration/full-final-paced.wav）。

总布局（画布像素，脚底高度 R0 < R1 < R2）：
- 中排 R1：第三页（A、B 左到右一栏一栏铺开）｜空当｜首页一带：H（右到左）、F（右到左）、首页、E（左到右）。
- 上排 R0（比 R1 高 850）：C，在空当和 H 的上方，右到左。第三页末栏旁上坡、C 走完从左端下坡回第三页末栏（P10）。
- 下排 R2（比 R1 低 1300）：D 在空当右下，左到右，走完上坡到首页右侧；目标、J、K 在第三页下方，右到左，K 走完上坡回第三页左端（L）。
- 回访：第三页在 P10、P30、L 停回第一次站过的位置；首页一带 E–H 是同一次到访，I 回到 F 的“网站变慢了？”旁边。
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build06_engine import (EP, FEET, Scene, Strip, T, build, motion_summary, selfcheck)  # noqa: E402

DURATION = 630.0
sc = Scene(DURATION)

R1 = 2050
R0 = R1 - 850
R2 = R1 + 1300
P0 = 1200  # 第三页第一栏左缘


def fr(u, s=0.8):
    return {"u": u, "s": s, "feet": FEET}


def go(x, t1, t0, frame=None, **kw):
    sc.go(x, t1, frame=frame, t0=t0, **kw)


def step(col, t0, t1, frame=None):
    """沿地面线走到这一栏的站位。"""
    go(col.stand, t1, t0, frame=frame or col.strip.frame)


def face_of(col):
    return "left" if col.strip.dirn > 0 else "right"


def show(bid, col, rect, label, note, at, act="point", dur=1.2, pen=False, face=None, lead=0.3, **kw):
    """小炸做动作，内容在他身边显现；镜头随后缓推向这块内容。"""
    b = sc.block(bid, col.strip.station, rect, label, note, at=at, wipe=pen, **kw)
    sc.act(act, at - lead, at - lead + dur, face or face_of(col), pen=pen)
    sc.look(at, rect)
    return b


def look(t, rect, act=None, face="left", dur=1.0):
    """讲到已有的内容：镜头缓推过去，小炸可以顺手指一下。"""
    sc.look(t, rect)
    if act:
        sc.act(act, t - 0.2, t - 0.2 + dur, face)


# ======================================================================
# 站点
# ======================================================================
sc.station("page3", "第三页（季报）：A、B；C 末 P10；H 末 P30；L")
sc.station("gap", "C：我们习惯交给 AI 多大的事")
sc.station("crash", "D：交给它持续维护，需要什么")
sc.station("home", "假设首页：E、F、G、H；I 的 P31–P32 回到“网站变慢了？”")
sc.station("goals", "I：人也有类似的情况")
sc.station("labels", "J：谁给难题贴上了标签")
sc.station("planet", "K：没有望远镜的人能问什么")

# ======================================================================
# A · 第三页（P01–P02）：小炸从左往右走，每讲一项走一小步，内容在身后显现
# ======================================================================
P = Strip(sc, "page3", R1, P0, dirn=1)
s0 = P0 - 150
sc.start(s0, R1, fr(640))
c1 = P.col(500)
c2 = P.col(320)
c3 = P.col(300)
c4 = P.col(420)
c5 = P.col(440)
c6 = P.col(300)
c7 = P.col(420)
c8 = P.col(280)
c9 = P.col(300)
c10 = P.col(320)
c11 = P.col(340)
c12 = P.col(280)
c13 = P.col(400)
c14 = P.col(440)
c15 = P.col(600)
S_p = c15.stand  # 第三页末栏站位：P10、P30 回到这里

step(c1, 0.55, 2.65)
PAGE = c1.slot("upper")  # 第三页是一张幻灯片：只占上半，L 时小炸从它下方走过
show("P01-page", c1, PAGE, "P01 第三页（季报）",
     "两栏 Last quarter / This quarter，订单柱形下降；虚构的季度会议", T("P01", "template") + 0.05, act="present")
look(T("P01", "boss"), PAGE)
show("P01-number", c1, c1.rect(0.12, 0.40, 0.52, 0.92), "P01 那个数字", "老板指着问",
     T("P01", "points"), color="coral", z=2)
step(c2, 7.55, 9.15)
show("P01-ask", c2, c2.slot("upper"), "Why did this drop?", "老板的问题", 9.3, act="present")
look(T("P01", "both"), PAGE, act="point")
step(c3, 12.0, 13.6)
show("P01-why", c3, c3.slot("upper"), "P01 空栏", "两栏旁画出：连写原因的一栏都没有", T("P01", "column"), pen=True, dur=1.4)
look(T("P02", "rewind"), PAGE, act="point")
step(c4, 16.5, 18.4)
show("P02-rewind", c4, c4.slot("upper"), "P02 倒回去想", "为这场对话，你原本可以让 AI 准备什么？", 18.6, act="present", dur=1.0)
sc.act("think", 19.6, 20.45, "left")

# ======================================================================
# B · 给会议准备三项决定（P03–P05）
# ======================================================================
step(c5, 20.5, 22.6)
show("P03-felix", c5, c5.slot("upper"), "P03 季报示例", "Quarterly review example · Felix Rieseberg（Felix 的假设季报）",
     22.7, act="present")
step(c6, 23.9, 25.55)
show("P03-records", c6, c6.slot("upper"), "P03 背后的记录", "幻灯片背后的材料", T("P03", "material") + 0.05, act="push")
step(c7, 27.2, 29.4)
show("P03-change", c7, c7.slot("top3"), "Change", "本季变了什么", T("P03", "changed"), pen=True, dur=1.1)
show("P03-cause", c7, c7.slot("mid3"), "Possible cause", "可能的原因", T("P03", "explain"), pen=True, dur=1.1)
show("P03-action", c7, c7.slot("bot3"), "Action", "可以做什么", T("P03", "do"), pen=True, dur=1.3)
step(c8, 34.0, 35.6)
show("P03-check", c8, c8.slot("upper"), "P03 对照数字", "团队有了能拿数字检验的解释", T("P03", "check"))
step(c9, 36.9, 38.6)
show("P04-next", c9, c9.slot("upper"), "P04 然后呢？", "What happens after that?", T("P04", "happens"), act="present")
step(c10, 40.3, 42.5)
for i, k in enumerate(["1", "2", "3"]):
    show(f"P04-decision{k}", c10, c10.slot(["top3", "mid3", "bot3"][i]), f"P04 决定 {k}", "最先要处理的决定（示意）",
         T("P04", "three") + 0.5 * i, act="present" if i == 0 else "point", dur=0.5 if i < 2 else 1.1)
step(c11, 45.3, 47.5)
for i, k in enumerate(["1", "2", "3"]):
    show(f"P04-case{k}", c11, c11.slot(["top3", "mid3", "bot3"][i]), "For | Against", "支持与反对这种做法的理由",
         T("P04", "case") + 0.5 * i, dur=0.5 if i < 2 else 1.1)
step(c12, 50.6, 52.3)
show("P04-disagree", c12, c12.slot("upper"), "P04 分歧在哪", "走进会议室前就知道大家可能在哪里意见不同", T("P04", "disagree"))
look(T("P05", "ask"), c12.slot("upper"))
step(c13, 55.6, 58.0)
show("P05-quarter", c13, c13.slot("upper"), "P05 季度日历", "为什么要等到季度会议？", T("P05", "wait"), act="present")
step(c14, 60.0, 62.1)
show("P05-daily", c14, c14.slot("upper"), "P05 逐日检查", "每天检查一次，只在重要变化时提醒", T("P05", "daily") + 0.2, pen=True, dur=1.4)
step(c15, 64.0, 66.4)
show("P05-backtest", c15, c15.slot("upper", 0.0, 0.48), "P05 历史回测", "Historical backtest（拟议）", T("P05", "past"))
show("P05-parallel", c15, c15.slot("upper", 0.52, 1.0), "P05 并行一季",
     "Run side by side for one quarter · Proposed；提前天数、误报率留空", T("P05", "alongside"))

# ======================================================================
# C · 我们习惯交给 AI 多大的事（P06–P09）：上排，右到左
# ======================================================================
S_c = S_p + 50  # C 走完时的站位，从这里往右下坡回第三页
C_W = [460, 460, 700]
x_L = S_c + 300 + sum(C_W) + 2 * 300 + 150 + 150  # 上坡落脚点（C 最右一栏的右边）
C = Strip(sc, "gap", R0, x_L - 150, dirn=-1)
C1, C2, C3 = (C.col(w) for w in C_W)
assert abs(C3.stand - 300 - S_c) < 1e-6
C1h, C2h, C3h = C1.stand - 300, C2.stand - 300, C3.stand - 300  # 半步：往前一步，回身指着上一栏的下一格
climb = 850 / 0.7
sc.walk(71.95, 79.05, [(x_L - climb, R1), (x_L, R0)], frame=fr(640),
        travel={"u": 380, "feet": 600, "s": 0.8, "at": (0.12, 0.85)})
step(C1, 79.05, 81.4)
show("P06-stop", C1, C1.slot("top3"), "P06 停在“填模板”", "为什么这么容易停在这一步？", 81.55, act="present")
show("P06-soften", C1, C1.slot("mid3"), "P06 把措辞改柔和", "邮件语气太重，请每月付费的模型改柔和", T("P06", "soften"))
go(C1h, 88.6, 87.6, frame=C.frame)
show("P06-breakthrough", C1, C1.slot("bot3"), "P06 医学或数学突破", "同样的模型、同样的账单，另一个人在探索突破",
     T("P06", "breakthrough"))
step(C2, 93.7, 95.0)
show("P07-idea", C2, C2.slot("top3"), "P07 抱负与了解", "抱负决定你会尝试什么，了解决定你对模型要求多高",
     T("P07", "attempt") - 0.2, act="present")
show("P07-essay", C2, C2.slot("mid3"), "P07 文章卡",
     "How to be more ambitious: A tutorial for humans with models · Felix Rieseberg · felixrieseberg.com · 2026-10-13",
     T("P07", "rieseberg"))
go(C2h, 103.3, 102.3, frame=C.frame)
show("P07-use", C2, C2.slot("bot3"), "P07 复杂任务 vs 搜索框",
     "有人交给 Claude 复杂的工作，很多人仍当搜索框或打字助手", T("P07", "complex"))
step(C3, 108.6, 110.4)
POST = C3.slot("upper", 0.0, 0.56)
show("P07-post", C3, POST, "P07 X 帖子截图", "分享这篇文章的帖子", T("P07", "post") + 0.2, act="present")
show("P07-views", C3, C3.rect(0.24, 0.44, 0.05, 0.51), "5.4M views", "截图时约 540 万次浏览", T("P07", "five"),
     color="coral", z=2)
show("P08-four", C3, C3.slot("upper", 0.6, 1.0), "P08 四种重想方式", "交出任务之前，甚至决定自己做之前", T("P08", "four"))
go(C3h, 120.9, 119.9, frame=fr(250))
labels = [("speed", "Speed", "减少耗时"), ("altitude", "Altitude", "提高交付目标"),
          ("depth", "Depth", "借专家做事方法"), ("range", "Range", "跨行业借法")]
for i, (w, en, zh) in enumerate(labels):
    fx0 = 0.36 + 0.162 * i
    show(f"P08-{w}", C3, C3.rect(0.53, 0.74, fx0, fx0 + 0.152), en, zh, T("P08", w), dur=0.6 if i < 3 else 1.2)
show("P09-speed", C3, C3.rect(0.77, 1.0, 0.36, 1.0), "P09 2 hours → 5 minutes",
     "Speed：写一段代码两小时到五分钟（Suppose… 假设）；自动化例行工作也省时间", T("P09", "speed") + 0.3, act="present")
# 下坡回第三页末栏：先往右下，再横着走进来（第三页的内容从侧面入画）
sc.walk(130.2, 135.3, [(S_c + climb, R1)], frame=fr(640), facing="right",
        travel={"u": 220, "feet": 560, "s": 0.8, "at": (0.04, 0.6)})
go(S_p, 138.7, 135.3)

# ======================================================================
# P10 · 回第三页末栏：高度
# ======================================================================
show("P10-altitude", c15, c15.slot("lower", 0.0, 0.48), "P10 ALTITUDE 高度",
     "回访：第三页（首见于 P01）；从“填好模板”到“为决定做准备”", T("P10", "altitude"), act="present")
look(T("P10", "you"), c15.slot("lower", 0.0, 0.48), act="point")
show("P10-need", c15, c15.slot("lower", 0.52, 1.0), "P10 模型需要什么？", "接下这项更大的任务要什么", T("P10", "need") - 0.4)

# ======================================================================
# D · 交给它持续维护，需要什么（P11–P13）：下排，左到右
# ======================================================================
D_W = [380, 520, 520, 460]
D1_stand = S_p + 1300 / 0.7
D = Strip(sc, "crash", R2, D1_stand - 150 - D_W[0], dirn=1)
D1, D2, D3, D4 = (D.col(w) for w in D_W)
sc.walk(148.6, 153.8, [(D1.stand, R2)], frame=D.frame, travel={"u": 380, "feet": 560, "s": 0.8, "at": (0.15, 0.8)})
for i, (w, zh) in enumerate([("edit", "改这一段"), ("write", "写这封信"), ("fix", "修这行代码")]):
    show(f"P11-{w}", D1, D1.slot(["top3", "mid3", "bot3"][i]), f"P11 {zh}", "一步一步带着模型做", T("P11", w),
         act="present" if i == 0 else "point", dur=1.0)
step(D2, 160.3, 162.5)
show("P11-guess", D2, D2.slot("upper"), "P11 每个要求里的猜测", "你已经替它猜好了怎么解决", T("P11", "guess") + 0.1)
show("P12-shift", D2, D2.slot("lower"), "P12 一次修一个崩溃 → 让应用不再崩溃",
     "Felix’s account（Felix 自述）；目标是持续减少崩溃，原文没有给崩溃率", T("P12", "crash") + 0.2, act="present")
look(T("P12", "eventually"), D2.slot("lower"), act="point")
step(D3, 170.5, 172.9)
show("P12-reports", D3, D3.slot("top3"), "P12 崩溃报告", "Crash reports", T("P12", "reports"))
show("P12-commit", D3, D3.slot("mid3"), "P12 版本 ↔ 提交", "每个 App 版本对上发布它的 Git commit", T("P12", "git"))
D3h = D3.stand + 300
go(D3h, 181.0, 180.0, frame=D.frame)
show("P12-os", D3, D3.slot("bot3"), "P12 三种系统", "Windows / macOS / Linux：复现崩溃、验证修复", T("P12", "windows") + 0.2)
look(T("P12", "reproduce"), D3.slot("full"), act="point")
go(D4.stand, 187.7, 186.3, frame=D.frame)
show("P13-ladder", D4, D4.slot("top3"), "P13 一直问：然后呢？", "能检查到哪一层，就交到哪一层", T("P13", "next") + 0.1, act="present")
show("P13-step", D4, D4.slot("mid3"), "P13 退一级台阶", "交不出结果时，退回到你还能检查它工作的上一层", T("P13", "step") + 0.2)
show("P13-fable", D4, D4.slot("bot3"), "Fable 300", "“去给我赚一百万美元”（玩笑便签）", T("P13", "fable"), color="coral")

# ======================================================================
# 首页一带（R1）：H（右到左）｜F（右到左）｜首页｜E（左到右）
# 小炸之后还要从下方走过的栏，内容只放上半（低头就能过）；首页整栏高，只在 E1 与 F1 两站之间从深处绕过一次。
# ======================================================================
H_W = [420, 440, 420, 400]
F_W = [380, 440]
HOME_W = 950
H4x0 = S_p + 1000
Hl = H4x0 + sum(H_W) + 3 * 300 + 1050 + sum(F_W)  # 首页左侧站位
Hl2 = Hl - 300  # 往后退一步，首页整页在画内
HM = Strip(sc, "home", R1, Hl + 150, dirn=1, s=0.75)
HOMEc = HM.col(HOME_W)
Hr = HOMEc.stand
Hr2 = Hr + 300
HOME = HOMEc.slot("full")
FR_HL, FR_HL2, FR_HR2 = fr(330, 0.8), fr(195, 0.75), fr(1085, 0.75)  # 走近首页镜头稍推近，退一步稍拉远
F = Strip(sc, "home", R1, Hl2 - 150, dirn=-1)
F1, F2 = F.col(F_W[0]), F.col(F_W[1])
FR_F2 = fr(640)  # F2 旁：左边是 H1，右边是 F2（I 回到这里）
H = Strip(sc, "home", R1, F2.stand - 150, dirn=-1)
H1, H2, H3, H4 = (H.col(w) for w in H_W)
assert abs(H4.x0 - H4x0) < 1e-6
FR_H1 = fr(640)
E = Strip(sc, "home", R1, Hr2 + 150, dirn=1)
E1, E2, E3, E4, E5 = (E.col(w) for w in [400, 400, 380, 380, 380])
ROW1, ROW2 = (0.0, 0.22), (0.25, 0.47)


def row(col, r, fx0=0.0, fx1=1.0):
    return col.rect(r[0], r[1], fx0, fx1)


def H_rect(f0, f1, fx0, fx1):
    return HOMEc.rect(f0, f1, fx0, fx1)


def duck(x, t0, t1, frame=None):
    """从上半栏内容下方低头走过（脚底下沉 90，坡 35°）。"""
    sc.dip(x, t1, t0=t0, depth=90, frame=frame)


# D 走完：往右走开，再上坡到首页右侧
assert Hr - 1300 / 0.7 - D4.stand >= 450
sc.walk(197.3, 203.6, [(Hr - 1300 / 0.7, R2), (Hr, R1)], frame=HM.frame,
        travel={"u": 380, "feet": 600, "s": 0.8, "at": (0.1, 0.85)})

# ======================================================================
# E · 标题更漂亮了，谁查过故障（P14–P17）
# ======================================================================
show("HOME", HOMEc, HOME, "假设首页",
     "Hypothetical home page；标题 Reconcile your accounts（E 到 H 一直在这里）", T("P14", "say") + 0.4, act="present")
show("P14-drop", HOMEc, H_rect(0.04, 0.30, 0.62, 0.97), "P14 转化率下降",
     "每百名访客的购买次数变少；页边 Why are sales down?", T("P14", "fewer"), z=2)
go(Hr2, 209.6, 208.6, frame=FR_HR2)
show("P14-role", HOMEc, H_rect(0.66, 0.94, 0.03, 0.47), "P14 角色提示",
     "Act as a marketing expert with ten years of experience", T("P14", "marketing"), z=2)
show("P14-headline", HOMEc, H_rect(0.13, 0.33, 0.05, 0.58), "P14 更漂亮的标题",
     "Reconcile your accounts → Effortless financial harmony（示意）", T("P14", "slicker"), z=2, pen=True, dur=1.3)
step(E1, 218.0, 220.0)
show("P14-tracking", E1, row(E1, ROW1), "P14 追踪代码坏了？", "更漂亮的标题能告诉你吗？", 220.3, act="present", color="coral")
step(E2, 222.1, 224.2)
show("P15-pain", E2, row(E2, ROW1), "P15 头痛 → 止痛药", "类比：先想到止痛", T("P15", "painkiller"), act="present")
show("P15-specialist", E2, row(E2, ROW2), "P15 专科医生", "先看检查结果，弄清病因", T("P15", "specialist") + 0.2)
look(T("P15", "that"), row(E2, ROW2), act="point")
step(E3, 233.6, 235.8)
show("P15-depth", E3, row(E3, ROW1), "DEPTH 深度", "借专家的做事方法", T("P15", "depth"), act="present")
show("P16-four", E3, row(E3, ROW2), "P16 给模型的四个问题", "Felix’s depth questions", T("P16", "four") + 0.3)
step(E4, 241.9, 243.8)
show("P16-expert", E4, row(E4, ROW1), "P16 多做哪步", "Extra step：专家会多做而我没要求的", 244.0)
show("P16-original", E4, row(E4, ROW2), "P16 一手材料", "Original material", T("P16", "original"))
step(E5, 247.4, 249.2)
show("P16-methods", E5, row(E5, ROW1), "P16 方法工具", "Methods and tools", T("P16", "methods") + 0.1)
show("P16-evidence", E5, row(E5, ROW2), "P16 外部证据", "Outside evidence：对话之外怎么判断做得好", T("P16", "evidence"))
duck(E1.stand, 252.0, 259.2)  # 回 E1 写重写要求
show("P17-rewrite", E1, row(E1, ROW2), "P17 据此重写任务要求", "Rewrite the assignment", T("P17", "rewrite") + 0.3, pen=True, dur=1.4)
look(T("P17", "watch"), row(E1, ROW2), act="point")

# ======================================================================
# F · 顺着访客离开的地方找（P18–P22）
# ======================================================================
sc.dip(F1.stand, 273.2, t0=264.8, frame=F.frame,
       travel={"u": 640, "feet": 470, "s": 0.7, "at": (0.04, 0.96)})  # 从首页下方深处绕到左侧
show("P18-reply", F1, F1.slot("upper"), "P18 Claude 的答复（据转述）", "Claude’s reply, as reported；先找原因", 273.4, act="present")
step(F2, 274.5, 276.6, frame=FR_F2)
for i, (w, zh) in enumerate([("audience", "受众变了？"), ("slowed", "网站变慢了？"), ("tracking", "追踪代码还在统计？")]):
    show(f"P19-{w}", F2, F2.rect(0.157 * i, 0.157 * i + 0.14), f"P19 {zh}", "答复里的三问", T("P19", w) + (0.0 if i else 0.1),
         act="present" if i == 0 else "point", dur=1.0)
look(T("P19", "copywriter"), F2.slot("upper"), act="point", face="right")
duck(Hl2, 284.8, 288.6, frame=FR_HL2)
show("P20-support", HOMEc, H_rect(0.38, 0.60, 0.03, 0.31), "P20 客服对话", "Support conversations", T("P20", "support") + 0.2,
     z=2, face="right")
show("P20-reviews", HOMEc, H_rect(0.38, 0.60, 0.34, 0.62), "P20 评论", "Reviews", T("P20", "reviews") + 0.1, z=2, face="right")
go(Hl, 295.6, 294.6, frame=FR_HL)
show("P20-recordings", HOMEc, H_rect(0.38, 0.60, 0.65, 0.97), "P20 访问录像", "Session recordings", T("P20", "recordings") + 0.3,
     z=2, face="right")
show("P20-heat", HOMEc, H_rect(0.66, 0.94, 0.50, 0.97), "P20 热图", "Heat maps：看访客在哪里离开", T("P20", "heat") + 0.2,
     z=2, face="right")
sc.hide("P14-role", T("P21", "support") + 0.15)
show("P21-quote", HOMEc, H_rect(0.66, 0.94, 0.03, 0.47), "P21 客服卡", "I still reconcile everything by hand",
     T("P21", "support") + 0.2, z=3, face="right")
go(Hl2, 304.4, 303.4)
sc.hide("P14-headline", T("P21", "words") + 0.15)
show("P21-own", HOMEc, H_rect(0.13, 0.33, 0.05, 0.58), "P21 用他们自己的话",
     "标题改用客户的原话（Illustration 措辞示意）", T("P21", "words") + 0.2, z=3, pen=True, dur=1.3, face="right")
look(T("P21", "would"), HOME)
go(Hl, 312.5, 311.5)
t_lift = T("P22", "appear")
t_5s = 326.779  # 首页完整可见五秒（旁白时间表）
lift1 = [("value", "Value proposition"), ("relevance", "Relevance"), ("clarity", "Clarity")]
lift2 = [("anxiety", "Anxiety"), ("distraction", "Distraction"), ("urgency", "Urgency")]
for bid in ("P14-drop", "P20-support", "P20-reviews", "P20-recordings", "P20-heat", "P21-quote"):
    sc.hide(bid, t_lift)
for i, (k, en) in enumerate(lift1):
    fx0 = [0.0, 0.265, 0.53][i]
    show(f"P22-{k}", HOMEc, H_rect(0.0, 0.10, fx0, fx0 + 0.25), en, "LIFT", t_lift + 0.3 * i, z=4,
         until=t_5s - 0.3, dur=0.6 if i < 2 else 1.0, face="right")
for i, (k, en) in enumerate(lift2):
    fx0 = [0.0, 0.265, 0.53][i]
    show(f"P22-{k}", HOMEc, H_rect(0.90, 1.0, fx0, fx0 + 0.25), en, "LIFT", t_lift + 1.6 + 0.3 * i, z=4,
         until=t_5s - 0.3, dur=0.6 if i < 2 else 1.0, face="right")
look(T("P22", "eye"), H_rect(0.90, 1.0, 0.265, 0.515), act="point", face="right")
go(Hl2, 322.5, 321.5)
look(T("P22", "you", 2), HOME)

# ======================================================================
# G · 看懂和愿意买，各用什么检验（P23–P26）
# ======================================================================
show("P23-five", HOMEc, H_rect(0.0, 0.12, 0.02, 0.50), "P23 第一次来",
     "首页独留五秒：Reconcile your accounts automatically every day · For small-business owners", t_5s, act="present",
     z=5, until=t_5s + 5.0, face="right")
show("P23-timer", HOMEc, H_rect(0.40, 0.62, 0.80, 1.0), "P23 五秒", "Did they understand?", t_5s + 0.3, z=5, dur=0.9,
     until=T("P27", "now") + 0.2, face="right")
sc.hold(t_5s + 0.05, t_5s + 5.0)
go(Hl, 333.0, 332.0)
show("P24-cover", HOMEc, H_rect(0.0, 1.0, 0.0, 0.78), "P24 页面收起", "盖住首页后才问", 333.2, act="push", z=6,
     until=T("P25", "sales"), face="right")
for i, (w, zh) in enumerate([("do", "做什么？"), ("whos", "给谁？"), ("why", "为何选？")]):
    f0 = [0.02, 0.58, 0.76][i]
    show(f"P24-q{i + 1}", HOMEc, H_rect(f0, f0 + 0.15, 0.08, 0.70), f"P24 {zh}", "", T("P24", w) + (0.15 if i == 0 else 0),
         z=7, until=T("P25", "sales"), dur=0.7, face="right")
look(T("P24", "try"), H_rect(0.0, 1.0, 0.0, 0.78), act="point", face="right")
look(T("P24", "and"), HOME)
go(Hl2, 343.5, 342.5)
show("P25-old", HOMEc, H_rect(0.0, 0.86, 0.0, 0.38), "P25 旧版 · 50%", "Proposed A/B test：一半访客看旧页面", T("P25", "half"),
     z=6, until=T("P27", "earlier"), face="right")
show("P25-new", HOMEc, H_rect(0.0, 0.86, 0.40, 0.78), "P25 新版 · 50% ✓", "Illustration only（原片动画示意）", T("P25", "half", 2),
     z=6, until=T("P27", "earlier"), face="right")
go(Hl, 353.5, 352.5)
look(T("P25", "claude’s"), H_rect(0.0, 0.86, 0.0, 0.78), act="point", face="right")
show("P25-none", HOMEc, H_rect(0.62, 0.84, 0.02, 0.76), "No results reported", "两版都没有报告实际销量", T("P25", "results") + 0.1,
     z=7, until=T("P27", "earlier"), color="coral", face="right")
go(Hl2, 361.0, 360.0)
show("P26-checks", HOMEc, H_rect(0.88, 1.0, 0.02, 0.76), "P26 两项检查写进任务要求",
     "看懂了吗（五秒测试）＋销量（A/B 测试）；接 P17 的重写要求", T("P26", "assignment") + 0.1, z=7, until=T("P27", "earlier"),
     pen=True, dur=1.4, face="right")
look(T("P26", "but"), HOME)

# ======================================================================
# H · 同样五秒，橱窗设计师会看哪里（P27–P29）
# ======================================================================
go(Hl, 368.6, 367.6)
look(T("P27", "comprehension"), H_rect(0.40, 0.62, 0.80, 1.0), act="point", face="right")
show("P27-stop", HOMEc, H_rect(0.40, 0.62, 0.80, 1.0), "P27 愿意停吗？", "计时器从 Did they understand? 翻成 Would they stop?",
     T("P27", "now") + 0.2, act="push", z=6, face="right")
duck(H1.stand, 375.0, 381.2, frame=FR_H1)
show("P27-index", H1, row(H1, ROW1), "P27 行业索引", "Web design：常见的页面布局、幻灯片", 381.4, act="present")
show("P27-book", H1, row(H1, ROW2, 0.0, 0.48), "The Art of Innovation", "Tom Kelley and Jonathan Littman", T("P27", "art"))
show("P27-verb", H1, row(H1, ROW2, 0.52, 1.0), "P27 名词 → 动词", "做首页 → 想让这一页做到什么？", T("P27", "noun") + 0.2)
look(T("P27", "what"), row(H1, ROW2, 0.52, 1.0), act="point", face="right")
step(H2, 390.25, 392.75)
show("P28-trailer", H2, row(H2, ROW1), "P28 电影预告片", "让陌生人停下、好奇", T("P28", "trailer") + 0.2, act="present")
show("P28-short", H2, row(H2, ROW2), "P28 短视频", "Short-form video creator", T("P28", "short-form"))
step(H3, 399.6, 401.6)
show("P28-window", H3, row(H3, ROW1), "P28 百货橱窗", "抓住往别处去的路人", T("P28", "window") + 0.1, act="present")
show("P29-first", H3, row(H3, ROW2, 0.0, 0.48), "第一帧", "预告片先放什么", T("P29", "show"), color="coral")
show("P29-leave", H3, row(H3, ROW2, 0.52, 1.0), "拿掉一件", "橱窗省略什么", T("P29", "leave"), act="push", color="coral")
step(H4, 410.4, 412.4)
show("P29-back", H4, row(H4, ROW1), "P29 带回首页", "把这些问题带回首页", 412.6, act="present")
show("P29-range", H4, row(H4, ROW2), "RANGE 广度", "跨行业借法", T("P29", "range"))

# ======================================================================
# P30 · 回第三页末栏：名词卡
# ======================================================================
S_q = S_p + 400  # 讲完往右退一步看全栏（不在任何站点区域内）
for bid in ("P10-altitude", "P10-need"):
    sc.hide(bid, 405.0)
go(S_p, 417.2, 415.0)  # 先走回末栏旁（小炸和镜头一起到第三页）
CARD = c15.slot("lower", 0.0, 0.40)
show("P30-card", c15, CARD, "P30 名词卡", "回访：第三页（首见于 P01）；Quarterly report → 翻到空白面", 417.35, act="present",
     lead=0.15)
show("P30-blank", c15, c15.rect(0.58, 0.97, 0.03, 0.37), "（空白面）", "拿掉 slides 和 report", T("P30", "report", 2) + 0.1,
     act="push", z=2)
look(T("P30", "what"), c15.slot("lower"))
P30_ROWS = [("half", "半小时"), ("understand", "理解是什么引起了变化"), ("decision", "在事实未定时做决定")]
for i, (w, zh) in enumerate(P30_ROWS):
    if i == 2:
        go(S_q, 427.9, 426.6, frame=fr(930))
    show(f"P30-{w}", c15, c15.rect(0.53 + 0.16 * i, 0.68 + 0.16 * i, 0.43, 1.0), f"P30 {zh}", "",
         T("P30", w) - (0.0 if i < 2 else 0.4), dur=1.0 if i < 2 else 0.65)
look(T("P30", "description"), c15.slot("lower"), act="point")

# ======================================================================
# I · 把五秒目标改成零点二秒（P31–P32 回到“网站变慢了？”），人也有类似的情况（P33–P34）
# ======================================================================
sc.dip(F2.stand, 443.4, t0=433.0, depth=90,  # 从 H 各栏下方低头走回 F2 旁
       travel={"u": 420, "feet": 610, "s": 0.8, "at": (0.06, 0.94)})
for i, (w, zh, en) in enumerate([("ten", "现状 10 秒", "Current: 10 s（假设）"), ("five", "目标 5 秒", "Goal: 5 s"),
                                 ("two", "挑战 200 毫秒", "Stretch: 200 ms = 0.2 秒")]):
    show(f"P31-{w}", F2, F2.slot("lower", 0.34 * i, 0.34 * i + 0.32), f"P31 {zh}",
         ("回访：答复里的“网站变慢了？”（首见于 P19）；" if i == 0 else "") + en, T("P31", w) + (0.2 if i == 0 else 0),
         act="present" if i == 0 else "point", dur=1.0, face="right")
duck(H1.stand, 453.3, 455.4)
show("P32-change", H1, H1.slot("lower", 0.0, 0.48), "P32 要改变什么？", "听起来不可能时，问要做到得改变什么", T("P32", "change") + 0.2,
     face="right")
look(T("P32", "plan"), H1.slot("lower", 0.0, 0.48), act="point", face="right")
show("P32-compare", H1, H1.slot("lower", 0.52, 1.0), "P32 比较几种办法", "选一种试，再实测页面加载多快", T("P32", "compare"),
     face="right")
# 从 H2–H4 下方低头走到 H 左端，接着往左下坡到下排
x_d = H4x0 - 110
G_land = x_d - (1300 - 90) / 0.7
sc.walk(465.3, 475.6, [(H1.stand - 90 / 0.7, R1 + 90), (x_d, R1 + 90), (G_land, R2)], frame=fr(350),
        facing="left", travel={"u": 900, "feet": 560, "s": 0.8, "at": (0.2, 0.85)})
G = Strip(sc, "goals", R2, G_land + 150 + 440, dirn=-1)
G1, G2 = G.col(440), G.col(400)
assert abs(G1.stand - G_land) < 1e-6
show("P33-research", G1, G1.slot("top3"), "P33 35 年目标设定研究", "Edwin Locke & Gary Latham；研究对象是人",
     T("P33", "thirty-five") + 0.2, act="present")
show("P33-people", G1, G1.slot("mid3"), "P33 具体而难的目标", "比“尽力而为”表现更好（People）", T("P33", "people") + 0.2)
show("P33-efficacy", G1, G1.slot("bot3"), "P33 自我效能", "Self-efficacy: belief in your ability to do the task", T("P33", "difficult") + 0.2)
step(G2, 484.0, 486.1)
show("P34-fast", G2, G2.slot("upper"), "P34 Patrick Collison 的 Fast", "Ambitious goals, tight deadlines, human achievements",
     T("P34", "idea"), act="present")
show("P34-ask", G2, G2.slot("lower"), "P34 还没开口，就认定办不到？", "有多少次？", T("P34", "often"))

# ======================================================================
# J · 谁给难题贴上了标签（P35–P37）
# ======================================================================
J = Strip(sc, "labels", R2, G.cursor - 150, dirn=-1)
J1, J2, J3, J4, J5 = (J.col(w) for w in [380, 480, 420, 420, 400])
step(J1, 494.8, 497.0)
show("P35-dantzig", J1, J1.slot("upper"), "P35 George Dantzig", "Rieseberg 讲的故事", T("P35", "dantzig") + 0.3, act="present")
show("P35-tag", J1, J1.slot("lower"), "Berkeley · 1939", "统计课迟到的学生", T("P35", "berkeley") + 0.2)
step(J2, 503.4, 505.6)
show("P35-board", J2, J2.slot("upper"), "P35 黑板上的两道题", "Homework?（作业？）", T("P35", "board") + 0.6, act="present")
show("P35-notebook", J2, J2.slot("lower"), "P35 抄进本子、解出来", "以为是家庭作业", T("P35", "solved") + 0.1)
show("P35-unsolved", J2, J2.rect(0.03, 0.44, 0.04, 0.96), "Two unsolved statistics problems", "交卷后才知道：两道未解统计题",
     T("P35", "no") + 0.1, act="push", z=2, color="coral")
step(J3, 514.6, 516.8)
show("P36-mile", J3, J3.slot("upper"), "P36 一英里四分钟内", "One mile · May 1954 · Roger Bannister", T("P36", "bannister") + 0.1,
     act="present")
show("P36-46", J3, J3.slot("lower"), "46 days later", "另一名跑者也做到了", T("P36", "forty-six") + 0.1, color="coral")
step(J4, 526.0, 528.0)
show("P36-marathon", J4, J4.slot("upper"), "London Marathon 2026", "Sabastian Sawe 1:59:30 · Yomif Kejelcha 1:59:41",
     T("P36", "london") + 0.5, act="present")
show("P36-second", J4, J4.slot("lower"), "第二名也破两小时", "同一场比赛", T("P36", "broke") + 0.1, color="coral")
step(J5, 536.5, 538.7)
show("P37-close", J5, J5.slot("upper"), "P37 找已经试过类似事情的人", "觉得想法远超自己时，先找人", T("P37", "person"), act="present")
show("P37-far", J5, J5.slot("lower"), "P37 他们实际做到了哪一步？", "How far did they actually get?", T("P37", "far"))

# ======================================================================
# K · 没有望远镜的人能问什么（P38–P39）
# ======================================================================
K = Strip(sc, "planet", R2, J.cursor - 150, dirn=-1)
K1, K2, K3, K4 = (K.col(w) for w in [460, 380, 440, 440])
step(K1, 547.5, 550.0)
show("P38-page", K1, K1.slot("upper"), "P38 Gizmodo 报道题页",
     "Did Claude Help an Amateur Astronomer Discover a New Planet? · Webb Wright · 2026-10-09", T("P38", "gizmodo") + 0.2,
     act="present")
show("P38-who", K1, K1.slot("lower"), "P38 28 岁产品经理", "住在西班牙", T("P38", "product") + 0.2)
step(K2, 556.4, 558.6)
show("P38-telescope", K2, K2.slot("upper"), "P38 没有望远镜", "没受过天文训练，也没有自己的望远镜", T("P38", "telescope"), act="present")
show("P38-stars", K2, K2.slot("lower"), "P38 12 万多颗恒星",
     "公开观测数据（口播 more than 120,000；审稿屏显 126,000+，07 核定）", T("P38", "thousand"))
step(K3, 566.0, 568.2)
show("P39-tools", K3, K3.slot("lower", 0.0, 0.48), "P39 工具", "Claude Code / Jev / Codex", T("P39", "code") + 0.3, act="present")
show("P39-curve", K3, K3.slot("upper"), "P39 光变曲线（示意）", "按固定间隔变暗的恒星，圈出周期性变暗", T("P39", "dimmed") + 0.1)
show("P39-checks", K3, K3.slot("lower", 0.52, 1.0), "P39 自己选检验", "亲自核查候选对象", T("P39", "checked"))
step(K4, 575.6, 577.8)
show("P39-candidate", K4, K4.slot("upper"), "Planet candidate · follow-up needed",
     "行星候选，仍需后续确认；还没解开的问题：是什么让那颗星变暗？", T("P39", "planet"), act="present")

# ======================================================================
# L · 轮到你的第三页（P40–P42）：上坡回第三页左端，再从各栏下方低头往右
# ======================================================================
L_pre = K4.stand - 150
L_land = L_pre - 1300 / 0.7
assert L_land <= s0, L_land
sc.walk(580.2, 580.9, [(L_pre, R2)], frame=fr(930))
t_land = round(587.0 - (s0 - L_land) / 330, 2) if s0 - L_land > 5 else 587.0
assert (L_pre - L_land) / (t_land - 580.9) <= 400, t_land
sc.walk(580.9, t_land, [(L_land, R1)], frame=fr(640), travel={"u": 900, "feet": 640, "s": 0.8, "at": (0.1, 0.9)})
if s0 - L_land > 5:
    go(s0, 587.0, t_land)
look(T("P40", "back") + 0.3, PAGE)
cL = Strip(sc, "page3", R1, s0 - 600, dirn=1).col(450)
show("P40-email", cL, cL.slot("upper"), "P40 邮件",
     "回访：第三页（首见于 P01）；Could you update these numbers for tomorrow?", T("P40", "emails") + 0.1, act="present")
look(T("P40", "what"), cL.slot("upper"), act="point")
duck(c2.stand, 594.0, 597.9)
show("P40-ours", c2, c2.slot("lower"), "P40 我们的问法",
     "Who’s going to use this page tomorrow, and what do they need to decide?", T("P40", "this") + 0.3, pen=True, dur=1.5)
duck(c3.stand, 600.6, 602.3)
show("P41-altman", c3, c3.slot("lower"), "P41 Sam Altman",
     "How to Be Successful · §5 Make it easy to take risks；先问一个问题，花几分钟和几个 token", 602.5, act="present")
look(T("P41", "try"), c3.slot("lower"), act="point")
duck(c4.stand, 609.5, 611.6)
show("P42-final", c4, c4.slot("lower"), "Who will use this page, and what will they decide?",
     "片尾一行（谁会用这页、要做什么决定？）", T("P42", "separate") + 0.3, pen=True, dur=2.0)
sc.hold(T("P42", "look"), T("P42", "look") + 5.0)
duck(c5.stand, 620.5, 622.7)
sc.act("wave", 625.0, 629.8, "right")


def build_with_pull():
    # 片尾拉远看全貌：先算画布，再加拉远
    layout, _ = build(sc)
    W, H = layout["canvas"]["width"], layout["canvas"]["height"]
    s = round(min(1280 / (W * 0.96), 720 / (H * 0.96)), 4)
    sc.pull = (625.2, 629.8, {"x": W / 2, "y": H / 2, "scale": s})
    return build(sc)


if __name__ == "__main__":
    layout, route = build_with_pull()
    probs, notes = selfcheck(sc, layout, route)
    W, H = layout["canvas"]["width"], layout["canvas"]["height"]
    from build06_engine import stands_of
    st = [s for s in stands_of(route["zig"]["path"], route["duration"]) if s[1] - s[0] >= 0.5]
    print(f"画布 {W}×{H}，站点 {len(layout['stations'])}，站位停留 {len(st)} 次，走路 {len(sc.walks)} 段，占位块 {len(sc.blocks)}")
    for t0, t1, label in [(0, None, "全片"), (0, 72.11, "前 72 秒")]:
        share, runs, lr, ls, _ = motion_summary(route, t0, t1)
        long = [r for r in runs if r[1] - r[0] > 6]
        print(f"  {label}：完全静止 {share[0]:.0%}，缓移 {share[1]:.0%}，明显运动 {share[2]:.0%}；"
              f"最长静止 {(lr[1] - lr[0]) if lr else 0:.1f} 秒" + (f"（{lr[0]:.1f}–{lr[1]:.1f}）" if lr else "")
              + f"；最长原地站 {ls[1] - ls[0]:.1f} 秒（{ls[0]:.1f}–{ls[1]:.1f}）；超过 6 秒的静止段 {len(long)}")
    for p in probs:
        print("  问题：", p)
    for n in notes:
        print("  提示：", n)
    if "--check" not in sys.argv:
        for name, data in [("layout.json", layout), ("route.json", route)]:
            with open(os.path.join(EP, name), "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=1)
                f.write("\n")
        print("已写 layout.json、route.json")
