"""第 06 步首次排：01-page-three 全片画布与路线（#11）。

    python3 scripts/build06.py            # 写 layout.json、route.json，打印自查结果
    python3 scripts/build06.py --check    # 只自查，不写文件

站点、停留点、占位块和动作都在这里；计算见 build06_engine.py。之后的修改直接改两份 JSON。
时间按 逐词时间表.tsv（插入留白后的整轨 narration/full-final-paced.wav）。
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build06_engine import EP, Scene, T, build, selfcheck  # noqa: E402

END_VOICE = 620.23  # 最后一个词 over. 的止点
DURATION = 630.0

OX, OY = -1450, -740  # 整体平移，让画布左上留边约 300

sc = Scene(DURATION)


def stop(name, station, x, y, s, side):
    sc.stop(name, station, x + OX, y + OY, s, side)


def Y(y):
    return y + OY


def X(x):
    return x + OX


def show(bid, at_stop, frac, label, note, t, action="point", pen=False, dur=1.3, lead=0.35, **kw):
    """内容因小炸的动作显现：先做动作，略晚一点内容出现。"""
    b = sc.block(bid, at_stop, frac, label, note, at=t, **kw)
    sc.do(at_stop, action, t, dur=dur, pen=pen, lead=lead)
    return b


def hide(bid, t):
    """被盖住或换下的块从 t 起拿掉（占位块半透明，压在下面会透出来）。"""
    for b in sc.blocks:
        if b["el"]["id"] == bid:
            b["until"] = t
            b["el"]["show"] = [{"from": b["el"]["show"][0]["from"], "to": round(t, 3)}]
            return
    raise KeyError(bid)


def write(bid, at_stop, frac, label, note, t, dur=1.6, **kw):
    """写出来：拿笔指着写，内容从左往右揭开。"""
    return show(bid, at_stop, frac, label, note, t, action="point", pen=True, dur=dur, wipe=True, **kw)


DIP = Y(3400)  # 中层（第三页、假设首页）走过已显现内容时，从内容下方绕的高度

# ======================================================================
# 站点与停留点
# ======================================================================
sc.station("page3", "第三页（季报）：A、B；C 末 P10；H 末 P30；L")
sc.station("gap", "C：我们习惯交给 AI 多大的事")
sc.station("crash", "D：交给它持续维护，需要什么")
sc.station("home", "假设首页：E、F、G、H；I 的 P31–P32 回到页面加载慢")
sc.station("goals", "I：人也有类似的情况")
sc.station("labels", "J：谁给难题贴上了标签")
sc.station("planet", "K：没有望远镜的人能问什么")

# 第三页：一条横排，内容都在停留点左边，小炸向右走时内容留在身后
stop("p3a", "page3", 3000, 3000, 0.8, "left")   # 第三页本身
stop("p3m", "page3", 3600, 3000, 0.8, "left")   # 页边：画面左缘是第三页右栏（P02 想一想；L 回到这里）
stop("p3b", "page3", 5600, 3000, 0.8, "left")   # 三项决定
stop("p3c", "page3", 6900, 3000, 0.8, "left")   # 逐日检查；P10、P30 回到这里
# C 在右上
stop("c1", "gap", 8200, 1900, 0.8, "left")
stop("c2", "gap", 9500, 1900, 0.75, "right")
# D 在右下
stop("d1", "crash", 7600, 4200, 0.9, "left")
stop("d2", "crash", 8700, 4200, 0.9, "left")
stop("d3", "crash", 9800, 4200, 0.9, "left")
# 假设首页：首页居中偏右，左边 H、F 两栏，右边 E 一栏
stop("hH", "home", 8700, 3000, 0.8, "right")    # H：行业索引、名词变动词、三种行业
stop("hCL", "home", 10000, 3000, 0.8, "right")  # F：Claude 的答复与三问、资料来源；I 回到这里看页面加载慢
stop("hA", "home", 11300, 3000, 0.8, "right")   # 假设首页本身
stop("hE", "home", 12600, 3000, 0.8, "right")   # E：头痛类比、专家四问、重写要求
# I、J、K 在下层，向左走回第三页
stop("i1", "goals", 12000, 4100, 0.75, "right")
stop("j1", "labels", 10700, 5200, 0.8, "right")
stop("j2", "labels", 9400, 5200, 0.8, "right")
stop("k1", "planet", 7300, 5200, 0.8, "right")
stop("k2", "planet", 6000, 5200, 0.8, "right")

sc.start = "p3a"

# ======================================================================
# A · 第三页（P01–P02）
# ======================================================================
show("P01-page", "p3a", (0.0, 0.0, 0.70, 0.78), "P01 第三页（季报）",
     "两栏 Last quarter / This quarter，订单柱形下降；虚构的季度会议", T("P01", "template"), action="present")
show("P01-number", "p3a", (0.40, 0.30, 0.68, 0.60), "P01 那个数字",
     "老板指着问 Why did this drop?", T("P01", "points"), color="coral", z=2)
sc.do("p3a", "point", T("P01", "why"), dur=1.6)
write("P01-why", "p3a", (0.73, 0.0, 1.0, 0.78), "P01 空栏",
      "两栏旁画出：连写原因的一栏都没有", T("P01", "column"))
# P02 倒回去想：走到页边空处，想一想
t_arr = T("P02", "rewind") + 2.2
sc.walk("p3a", "p3m", T("P02", "rewind") - 0.1, t_arr)
show("P02-rewind", "p3m", (0.42, 0.20, 1.0, 0.62), "P02 倒回去想",
     "为这场对话，你原本可以让 AI 准备什么？（页边空处，P03 前收起）", t_arr + 0.2, action="present", dur=1.0,
     until=T("P03", "felix"))
sc.act("think", t_arr + 0.85, T("P03", "felix") - 0.05, "left")

# ======================================================================
# B · 给会议准备三项决定（P03–P05）
# ======================================================================
t_back = T("P03", "felix")
sc.walk("p3m", "p3a", t_back, t_back + 2.9)
show("P03-footer", "p3a", (0.0, 0.82, 0.70, 1.0), "P03 页脚",
     "Quarterly review example · Felix Rieseberg（Felix 的假设季报）", t_back + 3.1, action="present")
show("P03-records", "p3a", (0.73, 0.82, 1.0, 1.0), "P03 背后的记录",
     "幻灯片背后的材料", T("P03", "material"), action="push")
write("P03-change", "p3a", (0.745, 0.03, 0.985, 0.25), "Change", "本季变了什么", T("P03", "changed"), z=2, dur=1.2)
write("P03-cause", "p3a", (0.745, 0.28, 0.985, 0.50), "Possible cause", "可能的原因", T("P03", "explain"), z=2, dur=1.2)
write("P03-action", "p3a", (0.745, 0.53, 0.985, 0.75), "Action", "可以做什么", T("P03", "do"), z=2, dur=1.4)
sc.do("p3a", "point", T("P03", "check"), dur=1.4)

t0 = T("P03", "numbers", end=True) + 0.15
sc.walk("p3a", "p3b", t0, t0 + 6.7)
for i, k in enumerate(["1", "2", "3"]):
    x0 = 0.34 * i
    show(f"P04-decision{k}", "p3b", (x0, 0.0, x0 + 0.32, 0.55), f"P04 决定 {k}",
         "最先要处理的决定（示意）", max(T("P04", "three") + 0.6 * i, t0 + 6.9 + 0.6 * i),
         action="present" if i == 0 else "point", dur=0.9 if i < 2 else 1.3)
for i, k in enumerate(["1", "2", "3"]):
    x0 = 0.34 * i
    show(f"P04-case{k}", "p3b", (x0, 0.60, x0 + 0.32, 1.0), "For | Against",
         "支持与反对这种做法的理由", T("P04", "for", 3) + 0.3 * i, dur=0.8 if i < 2 else 1.4)

t0 = T("P04", "disagree", end=True) - 0.6
sc.walk("p3b", "p3c", t0, t0 + 3.8)
show("P05-quarter", "p3c", (0.0, 0.0, 1.0, 0.28), "P05 季度日历",
     "为什么要等到季度会议？", T("P05", "quarterly"), action="present")
write("P05-daily", "p3c", (0.0, 0.31, 1.0, 0.54), "P05 逐日检查",
      "每天检查一次，只在重要变化时提醒", T("P05", "daily"))
show("P05-backtest", "p3c", (0.0, 0.57, 0.49, 0.75), "P05 历史回测",
     "Historical backtest（拟议）", T("P05", "past"), until=None)
show("P05-parallel", "p3c", (0.51, 0.57, 1.0, 0.75), "P05 并行一季",
     "Run side by side for one quarter · Proposed；提前天数、误报率留空", T("P05", "alongside"))

# ======================================================================
# C · 我们习惯交给 AI 多大的事（P06–P09），P10 回第三页
# ======================================================================
t0 = T("P06", "so")
# 往上走之前先横走一段，让 p3c 的内容从侧面出画，不从字幕带底下滑过
sc.walk("p3c", "c1", t0 + 0.1, t0 + 4.1, via=[(X(7550), Y(3000))])
show("P06-stop", "c1", (0.0, 0.0, 1.0, 0.28), "P06 停在“填模板”",
     "为什么这么容易停在这一步？", t0 + 4.3, action="present")
show("P06-soften", "c1", (0.0, 0.33, 0.48, 1.0), "P06 把措辞改柔和",
     "邮件语气太重，请每月付费的模型改柔和", T("P06", "soften"))
show("P06-breakthrough", "c1", (0.52, 0.33, 1.0, 1.0), "P06 医学或数学突破",
     "同样的模型、同样的账单，另一个人在探索突破", T("P06", "breakthrough"))

t0 = T("P06", "breakthrough", end=True) + 0.25
sc.walk("c1", "c2", t0, t0 + 4.0)
show("P07-idea", "c2", (0.0, 0.0, 0.49, 0.25), "P07 抱负与了解",
     "抱负决定你会尝试什么，了解决定你对模型要求多高", max(T("P07", "attempt"), t0 + 4.2), action="present")
show("P07-use", "c2", (0.51, 0.0, 1.0, 0.25), "P07 复杂任务 vs 搜索框",
     "有人交给 Claude 复杂的工作，很多人仍当搜索框或打字助手", T("P07", "complex"))
show("P07-post", "c2", (0.0, 0.28, 0.49, 0.53), "P07 X 帖子截图",
     "分享这篇文章的帖子", T("P07", "post"))
show("P07-views", "c2", (0.05, 0.40, 0.44, 0.52), "5.4M views", "截图时约 540 万次浏览", T("P07", "five"), color="coral", z=2)
show("P07-essay", "c2", (0.51, 0.28, 1.0, 0.53), "P07 文章卡",
     "How to be more ambitious: A tutorial for humans with models · Felix Rieseberg · felixrieseberg.com · 2026-10-13",
     T("P07", "views") + 0.6)
sc.push(T("P08", "calls") - 0.4, "c2", (0.0, 0.56, 1.0, 1.0), 0.9)
sc.act("point", T("P08", "calls") - 0.45, T("P08", "speed") - 0.4, "right")
labels = [("speed", "Speed", "减少耗时"), ("altitude", "Altitude", "提高交付目标"),
          ("depth", "Depth", "借专家做事方法"), ("range", "Range", "跨行业借法")]
for i, (w, en, zh) in enumerate(labels):
    x0 = [0.0, 0.255, 0.51, 0.765][i]
    show(f"P08-{w}", "c2", (x0, 0.56, x0 + 0.235, 0.74), en, zh, T("P08", w), dur=0.7 if i < 3 else 1.3)
show("P09-speed", "c2", (0.0, 0.77, 0.62, 1.0), "P09 2 hours → 5 minutes",
     "写一段代码：两小时到五分钟（Suppose… 假设）", T("P09", "two"))
show("P09-routine", "c2", (0.65, 0.77, 1.0, 1.0), "P09 自动化例行工作", "也能省时间", T("P09", "automating"))

# P10 回第三页的逐日检查旁：高度
t0 = T("P09", "automating") + 0.9
t_arr = t0 + 6.6
# 最后一段横着走进 p3c，第三页的内容从侧面入画，不从字幕带底下升上来
sc.walk("c2", "p3c", t0, t_arr, via=[(X(7650), Y(3000))])
show("P10-altitude", "p3c", (0.0, 0.78, 0.48, 1.0), "P10 ALTITUDE 高度",
     "回访：第三页（首见于 P01）；从“填好模板”到“为决定做准备”", t_arr + 0.2, action="present")
show("P10-need", "p3c", (0.52, 0.78, 1.0, 1.0), "P10 模型需要什么？",
     "接下这项更大的任务要什么", T("P10", "need"))

# ======================================================================
# D · 交给它持续维护，需要什么（P11–P13）
# ======================================================================
t0 = T("P10", "job", end=True) + 0.1
sc.walk("p3c", "d1", t0 + 0.7, t0 + 3.6)  # 横向只有 700，走太久动作库的步子收不住
for i, (w, zh) in enumerate([("edit", "改这一段"), ("write", "写这封信"), ("fix", "修这行代码")]):
    x0 = 0.34 * i
    show(f"P11-{w}", "d1", (x0, 0.0, x0 + 0.32, 0.45), f"P11 {zh}", "一步一步带着模型做", T("P11", w), dur=1.0)
show("P11-guess", "d1", (0.0, 0.52, 1.0, 1.0), "P11 每个要求里的猜测",
     "你已经替它猜好了怎么解决", T("P11", "guess"))

t0 = T("P11", "problem", end=True) + 0.1
sc.walk("d1", "d2", t0, t0 + 3.6)
show("P12-shift", "d2", (0.0, 0.0, 1.0, 0.25), "P12 一次修一个崩溃 → 让应用不再崩溃",
     "Felix’s account（Felix 自述）；目标是持续减少崩溃，原文没有给崩溃率", t0 + 3.8, action="present")
show("P12-reports", "d2", (0.0, 0.30, 0.32, 0.70), "P12 崩溃报告", "Crash reports", T("P12", "reports"))
show("P12-commit", "d2", (0.34, 0.30, 0.66, 0.70), "P12 版本 ↔ 提交", "每个 App 版本对上发布它的 Git commit", T("P12", "git"))
show("P12-os", "d2", (0.68, 0.30, 1.0, 0.70), "P12 三种系统", "Windows / macOS / Linux：复现崩溃、验证修复", T("P12", "windows"))
show("P12-links", "d2", (0.0, 0.75, 1.0, 1.0), "P12 依次连线", "报告 → 版本 → 提交 → 验证环境", T("P12", "linux") + 0.6)

t0 = T("P12", "fix", 2, end=True) + 0.35
sc.walk("d2", "d3", t0, t0 + 3.6)
show("P13-step", "d3", (0.0, 0.0, 0.62, 0.70), "P13 退一级台阶",
     "交不出结果时，退回到你还能检查它工作的上一层", T("P13", "step"))
show("P13-fable", "d3", (0.66, 0.0, 1.0, 0.45), "Fable 300",
     "“去给我赚一百万美元”（玩笑便签）", T("P13", "fable"), color="coral")
show("P13-next", "d3", (0.66, 0.52, 1.0, 1.0), "P13 另一种办法",
     "从一件普通的工作里得到更多", T("P13", "meanwhile"))
show("P13-ladder", "d3", (0.0, 0.75, 0.62, 1.0), "P13 一直问：然后呢？", "能检查到哪一层，就交到哪一层", T("P13", "work"))

# ======================================================================
# E · 标题更漂亮了，谁查过故障（P14–P17）
# ======================================================================
t0 = T("P13", "job", end=True) - 1.2
t_arr = t0 + 4.0
sc.walk("d3", "hA", t0, t_arr, via=[(X(10450), Y(4200))])
show("HOME", "hA", (0.0, 0.0, 0.78, 0.86), "假设首页",
     "Hypothetical home page；标题 Reconcile your accounts（E 到 H 一直在这里）", t_arr + 0.2, action="present")
show("P14-drop", "hA", (0.80, 0.0, 1.0, 0.36), "P14 转化率下降",
     "每百名访客的购买次数变少；页边 Why are sales down?", T("P14", "fewer"), until=None)
show("P14-role", "hA", (0.02, 0.62, 0.38, 0.84), "P14 角色提示",
     "Act as a marketing expert with ten years of experience", T("P14", "marketing"), z=2)
write("P14-headline", "hA", (0.05, 0.36, 0.73, 0.56), "P14 更漂亮的标题",
      "Reconcile your accounts → Effortless financial harmony（示意）", T("P14", "slicker"), z=2)
show("P14-tracking", "hA", (0.40, 0.62, 0.78, 0.84), "P14 追踪代码坏了？",
     "更漂亮的标题能告诉你吗？", T("P14", "tracking"), color="coral", z=2)

t0 = T("P14", "that", end=True) + 0.1
t_arr = t0 + 3.8
sc.walk("hA", "hE", t0, t_arr, dip=(DIP, 320, 420))
show("P15-pain", "hE", (0.0, 0.0, 0.32, 0.30), "P15 头痛 → 止痛药", "类比：先想到止痛", max(T("P15", "painkiller"), t_arr + 0.2), action="present")
show("P15-specialist", "hE", (0.34, 0.0, 0.66, 0.30), "P15 专科医生", "先看检查结果，弄清病因", T("P15", "specialist"))
show("P15-depth", "hE", (0.68, 0.0, 1.0, 0.30), "DEPTH 深度", "借专家的做事方法", T("P15", "depth"))
sc.push(T("P16", "suggests") - 0.3, "hE", (0.0, 0.34, 1.0, 1.0), 0.9)
sc.act("point", T("P16", "suggests") - 0.35, T("P16", "expert") - 0.4, "right")
qs = [("expert", "多做哪步", "Extra step"), ("original", "一手材料", "Original material"),
      ("methods", "方法工具", "Tools"), ("evidence", "外部证据", "Outside evidence")]
for i, (w, zh, en) in enumerate(qs):
    x0 = [0.0, 0.253, 0.507, 0.76][i]
    show(f"P16-{w}", "hE", (x0, 0.34, x0 + 0.24, 0.80), f"P16 {zh}",
         f"{en}（Felix’s depth questions）" if i == 0 else en, T("P16", w))
write("P17-rewrite", "hE", (0.0, 0.84, 0.49, 1.0), "P17 据此重写任务要求", "Rewrite the assignment", T("P17", "rewrite"))

# ======================================================================
# F · 顺着访客离开的地方找（P18–P22）
# ======================================================================
t0 = T("P17", "very") - 0.3
t_arr = t0 + 7.3
sc.walk("hE", "hCL", t0, t_arr, dip=(DIP, 320, 520))
show("P18-reply", "hCL", (0.0, 0.0, 1.0, 0.20), "P18 Claude 的答复（据转述）",
     "Claude’s reply, as reported；先找原因", max(T("P18", "reply"), t_arr + 0.2), action="present")
for i, (w, zh) in enumerate([("audience", "受众变了？"), ("slowed", "网站变慢了？"), ("tracking", "追踪代码还在统计？")]):
    x0 = 0.34 * i
    show(f"P19-{w}", "hCL", (x0, 0.23, x0 + 0.32, 0.55), f"P19 {zh}", "答复里的三问", T("P19", w), dur=1.0)
srcs = [("support", "客服对话", "Support conversations"), ("reviews", "评论", "Reviews"),
        ("recordings", "访问录像", "Session recordings"), ("heat", "热图", "Heat maps")]
t_ruler = T("P31", "ten") - 0.4  # P31 回到这里时，资料栏让给时间尺
for i, (w, zh, en) in enumerate(srcs):
    x0 = [0.0, 0.253, 0.507, 0.76][i]
    show(f"P20-{w}", "hCL", (x0, 0.60, x0 + 0.24, 0.80), f"P20 {zh}", en, T("P20", w), until=t_ruler, dur=0.9)
show("P21-quote", "hCL", (0.0, 0.84, 1.0, 1.0), "P21 客服卡",
     "I still reconcile everything by hand", T("P21", "support"), until=t_ruler)

t0 = T("P21", "hand", end=True) - 0.2
t_arr = t0 + 3.8
sc.walk("hCL", "hA", t0, t_arr, dip=(DIP, 300, 320))
show("P21-own", "hA", (0.05, 0.36, 0.73, 0.56), "P21 用他们自己的话",
     "客服卡移到标题位置（Illustration 措辞示意）", t_arr + 0.2, action="present", z=3, until=None)
hide("P14-headline", t_arr + 0.2)
lift1 = [("value", "Value proposition"), ("relevance", "Relevance"), ("clarity", "Clarity")]
lift2 = [("anxiety", "Anxiety"), ("distraction", "Distraction"), ("urgency", "Urgency")]
t_lift = T("P22", "appear")
t_5s = 326.779  # 首页完整可见五秒（旁白时间表）
for i, (k, en) in enumerate(lift1):
    x0 = [0.0, 0.265, 0.53][i]
    show(f"P22-{k}", "hA", (x0, 0.0, x0 + 0.25, 0.11), en, "LIFT", t_lift + 0.3 * i, z=4, until=t_5s - 0.3, dur=0.6 if i < 2 else 1.2)
for i, (k, en) in enumerate(lift2):
    x0 = [0.0, 0.265, 0.53][i]
    show(f"P22-{k}", "hA", (x0, 0.75, x0 + 0.25, 0.86), en, "LIFT", t_lift + 4.0 + 0.3 * i, z=4, until=t_5s - 0.3, dur=0.6 if i < 2 else 1.2)
sc.do("hA", "point", T("P22", "eye"), dur=1.4)
hide("P14-role", t_lift)
hide("P14-tracking", t_lift)

# ======================================================================
# G · 看懂和愿意买，各用什么检验（P23–P26）
# ======================================================================
show("P23-five", "hA", (0.02, 0.0, 0.50, 0.12), "P23 第一次来",
     "首页独留五秒：Reconcile your accounts automatically every day · For small-business owners", t_5s, action="present", z=5,
     until=t_5s + 5.0)
show("P23-timer", "hA", (0.80, 0.40, 1.0, 0.62), "P23 五秒", "Did they understand?", t_5s + 0.2, z=5, dur=0.9, lead=-0.1,
     until=T("P27", "attention"))
t_gone = t_5s + 5.0
show("P24-cover", "hA", (0.0, 0.0, 0.78, 0.86), "P24 页面收起", "盖住首页后才问", t_gone, action="push", z=6, until=T("P25", "sales"))
# 三问写在盖板上下，让开盖板中间“页面收起”几个字
for i, (w, zh) in enumerate([("do", "做什么？"), ("whos", "给谁？"), ("why", "为何选？")]):
    y0 = [0.02, 0.58, 0.72][i]
    show(f"P24-q{i + 1}", "hA", (0.08, y0, 0.70, y0 + 0.13), f"P24 {zh}", "", T("P24", w), z=7,
         until=T("P25", "sales"), dur=0.8)
show("P25-old", "hA", (0.0, 0.0, 0.38, 0.86), "P25 旧版 · 50%", "Proposed A/B test：一半访客看旧页面", T("P25", "half"), z=6,
     until=T("P27", "earlier"))
show("P25-new", "hA", (0.40, 0.0, 0.78, 0.86), "P25 新版 · 50% ✓", "Illustration only（原片动画示意）", T("P25", "half", 2), z=6,
     until=T("P27", "earlier"))
show("P25-none", "hA", (0.02, 0.62, 0.76, 0.84), "No results reported", "两版都没有报告实际销量", T("P25", "results"), z=7,
     until=T("P27", "earlier"), color="coral")

t0 = T("P25", "version", end=True) - 0.4
t_arr = t0 + 3.9
sc.walk("hA", "hE", t0, t_arr, dip=(DIP, 320, 420))
write("P26-checks", "hE", (0.51, 0.84, 1.0, 1.0), "P26 两项检查",
      "回访：重写要求（首见于 P17）；看懂了吗＋销量", max(T("P26", "assignment"), t_arr + 0.2))

# ======================================================================
# H · 同样五秒，橱窗设计师会看哪里（P27–P29）
# ======================================================================
t0 = T("P26", "stranger") - 0.6
t_arr = t0 + 4.0
sc.walk("hE", "hA", t0, t_arr, dip=(DIP, 320, 320))
sc.do("hA", "point", T("P27", "comprehension"), dur=1.4)
show("P27-stop", "hA", (0.80, 0.40, 1.0, 0.62), "P27 愿意停吗？", "计时器从 Did they understand? 翻成 Would they stop?",
     T("P27", "attention"), action="push", z=6)

t0 = T("P27", "attention", end=True) + 0.4
t_arr = t0 + 6.7
sc.walk("hA", "hH", t0, t_arr, dip=(DIP, 320, 520), pull=0.0)
show("P27-index", "hH", (0.0, 0.0, 0.32, 0.42), "P27 行业索引", "Web design：常见的页面布局、幻灯片", t_arr + 0.2, action="present")
show("P27-book", "hH", (0.34, 0.0, 0.66, 0.42), "The Art of Innovation", "Tom Kelley and Jonathan Littman", T("P27", "art"))
show("P27-verb", "hH", (0.68, 0.0, 1.0, 0.42), "P27 名词 → 动词", "做首页 → 想让这一页做到什么？", T("P27", "noun"))
show("P28-trailer", "hH", (0.0, 0.48, 0.32, 0.84), "P28 电影预告片", "让陌生人停下、好奇", T("P28", "trailer"))
show("P28-short", "hH", (0.34, 0.48, 0.66, 0.84), "P28 短视频", "", T("P28", "short-form"))
show("P28-window", "hH", (0.68, 0.48, 1.0, 0.84), "P28 百货橱窗", "抓住往别处去的路人", T("P28", "window"))
show("P29-first", "hH", (0.03, 0.64, 0.29, 0.82), "第一帧", "预告片先放什么", T("P29", "show"), z=2, color="coral")
show("P29-leave", "hH", (0.71, 0.64, 0.97, 0.82), "拿掉一件", "橱窗省略什么", T("P29", "leave"), action="push", z=2, color="coral")
show("P29-range", "hH", (0.0, 0.88, 1.0, 1.0), "RANGE 广度", "把这些问题带回首页", T("P29", "range"))

# P30 回第三页：季报的名词卡
t0 = T("P29", "range", end=True) + 0.15
t_arr = t0 + 4.6
sc.walk("hH", "p3c", t0, t_arr)
for bid in ("P05-backtest", "P05-parallel", "P10-altitude", "P10-need"):
    hide(bid, t_arr + 0.2)
show("P30-card", "p3c", (0.0, 0.57, 0.36, 1.0), "P30 名词卡",
     "回访：第三页（首见于 P01）；Quarterly report → 翻到空白面", t_arr + 0.3, action="present")
show("P30-blank", "p3c", (0.02, 0.62, 0.34, 0.97), "（空白面）", "拿掉 slides 和 report", max(T("P30", "report", 2) + 0.2, t_arr + 1.0), action="push", z=2)
for i, (w, zh) in enumerate([("half", "半小时"), ("understand", "理解是什么引起了变化"), ("decision", "在事实未定时做决定")]):
    show(f"P30-{w}", "p3c", (0.38, 0.57 + 0.145 * i, 1.0, 0.70 + 0.145 * i), f"P30 {zh}", "", T("P30", w), dur=1.0)

# ======================================================================
# I · 把五秒目标改成零点二秒（P31–P34）
# ======================================================================
t0 = T("P30", "borrow", end=True) + 0.15
t_arr = T("P31", "ten") - 0.3
sc.walk("p3c", "hCL", t0, t_arr, dip=(DIP, 520, 300), pull=0.0)
sc.do("hCL", "point", t_arr + 0.05, dur=0.6, lead=0.0)
for i, (w, k, zh, en) in enumerate([("ten", 1, "现状 10 秒", "Current: 10 s（假设）"), ("five", 1, "目标 5 秒", "Goal: 5 s"),
                                    ("two", 1, "挑战 200 毫秒", "Stretch: 200 ms = 0.2 秒")]):
    x0 = 0.34 * i
    show(f"P31-{w}", "hCL", (x0, 0.60, x0 + 0.32, 0.80), f"P31 {zh}",
         ("回访：答复里的“网站变慢了？”（首见于 P19）；" if i == 0 else "") + en, T("P31", w, k) + (0.35 if i == 0 else 0))
sc.push(T("P32", "if") - 0.3, "hCL", (0.0, 0.23, 1.0, 1.0), 1.0)
sc.act("point", T("P32", "if") - 0.35, T("P32", "change") - 0.4, "right")
show("P32-change", "hCL", (0.0, 0.84, 0.49, 1.0), "P32 要改变什么？", "听起来不可能时，问要做到得改变什么", T("P32", "change"))
show("P32-compare", "hCL", (0.51, 0.84, 1.0, 1.0), "P32 比较几种办法", "选一种试，再实测页面加载多快", T("P32", "compare"))

t0 = T("P32", "loads", end=True) - 1.0
t_arr = t0 + 5.2
sc.walk("hCL", "i1", t0, t_arr, via=[(X(10500), Y(3500))])
show("P33-research", "i1", (0.0, 0.0, 0.49, 0.30), "P33 35 年目标设定研究",
     "Edwin Locke & Gary Latham；研究对象是人", max(T("P33", "thirty-five"), t_arr + 0.2), action="present")
show("P33-people", "i1", (0.0, 0.34, 0.49, 0.64), "P33 具体而难的目标", "比“尽力而为”表现更好（People）", T("P33", "people"))
show("P33-efficacy", "i1", (0.51, 0.0, 1.0, 0.30), "P33 自我效能", "Self-efficacy: belief in your ability to do the task", T("P33", "difficult"))
show("P34-fast", "i1", (0.51, 0.34, 1.0, 0.64), "P34 Patrick Collison 的 Fast",
     "Ambitious goals, tight deadlines, human achievements", T("P34", "draws"))
show("P34-ask", "i1", (0.0, 0.68, 1.0, 1.0), "P34 还没开口，就认定办不到？", "有多少次？", T("P34", "often"))

# ======================================================================
# J · 谁给难题贴上了标签（P35–P37）
# ======================================================================
t0 = T("P34", "asked", end=True) + 0.1
t_arr = t0 + 3.8
sc.walk("i1", "j1", t0, t_arr)
show("P35-tag", "j1", (0.64, 0.0, 1.0, 0.30), "Berkeley · 1939", "统计课迟到的学生 George Dantzig", max(T("P35", "dantzig"), t_arr + 0.2),
     action="present")
show("P35-board", "j1", (0.0, 0.0, 0.60, 0.62), "P35 黑板上的两道题", "Homework?（作业？）", T("P35", "board"))
show("P35-notebook", "j1", (0.64, 0.34, 1.0, 0.62), "P35 抄进本子、解出来", "以为是家庭作业", T("P35", "solved"))
show("P35-unsolved", "j1", (0.02, 0.03, 0.58, 0.59), "Two unsolved statistics problems", "交卷后才知道：两道未解统计题",
     T("P35", "no"), action="push", z=2, color="coral")

t0 = T("P35", "before", end=True) + 0.1
t_arr = t0 + 3.8
sc.walk("j1", "j2", t0, t_arr)
show("P36-mile", "j2", (0.0, 0.0, 0.48, 0.58), "P36 一英里四分钟内", "One mile · May 1954 · Roger Bannister", T("P36", "bannister"))
show("P36-46", "j2", (0.04, 0.38, 0.44, 0.56), "46 days later", "另一名跑者也做到了", T("P36", "forty-six"), z=2, color="coral")
show("P36-marathon", "j2", (0.52, 0.0, 1.0, 0.58), "London Marathon 2026",
     "Sabastian Sawe 1:59:30 · Yomif Kejelcha 1:59:41", T("P36", "london"))
show("P36-second", "j2", (0.56, 0.38, 0.96, 0.56), "第二名也破两小时", "同一场比赛", T("P36", "broke"), z=2, color="coral")
show("P37-close", "j2", (0.0, 0.64, 1.0, 1.0), "P37 找已经试过类似事情的人", "他们实际做到了哪一步？", T("P37", "person"))

# ======================================================================
# K · 没有望远镜的人能问什么（P38–P39）
# ======================================================================
t0 = T("P37", "get", end=True) + 0.05
t_arr = t0 + 5.4
sc.walk("j2", "k1", t0, t_arr)
show("P38-page", "k1", (0.0, 0.0, 1.0, 0.40), "P38 Gizmodo 报道题页",
     "Did Claude Help an Amateur Astronomer Discover a New Planet? · Webb Wright · 2026-10-09", t_arr + 0.2, action="present")
show("P38-who", "k1", (0.0, 0.45, 0.48, 1.0), "P38 28 岁产品经理", "住在西班牙；没受过天文训练，没有望远镜", T("P38", "telescope"))
show("P38-stars", "k1", (0.52, 0.45, 1.0, 1.0), "P38 12 万多颗恒星",
     "公开观测数据（口播 more than 120,000；审稿屏显 126,000+，07 核定）", T("P38", "thousand"))

t0 = T("P38", "stars", end=True) + 0.1
t_arr = t0 + 3.8
sc.walk("k1", "k2", t0, t_arr)
show("P39-tools", "k2", (0.0, 0.0, 0.36, 0.30), "P39 工具", "Claude Code / Jev / Codex", max(T("P39", "code"), t_arr + 0.2), action="present")
show("P39-curve", "k2", (0.40, 0.0, 1.0, 0.62), "P39 光变曲线（示意）", "按固定间隔变暗的恒星，圈出周期性变暗", T("P39", "dimmed"))
show("P39-checks", "k2", (0.0, 0.34, 0.36, 0.62), "P39 自己选检验", "亲自核查候选对象", T("P39", "checked"))
show("P39-candidate", "k2", (0.0, 0.68, 1.0, 1.0), "Planet candidate · follow-up needed", "行星候选，仍需后续确认", T("P39", "planet"))
sc.do("k2", "point", T("P39", "question"), dur=1.2)

# ======================================================================
# L · 轮到你的第三页（P40–P42）
# ======================================================================
t0 = T("P39", "open", end=True) + 0.1
t_arr = t0 + 6.0
sc.walk("k2", "p3m", t0, t_arr, via=[(X(5200), Y(5200))], pull=0.45)
show("P40-email", "p3m", (0.42, 0.0, 1.0, 0.28), "P40 邮件",
     "回访：第三页页边（首见于 P02，左缘是 P01 空栏）；Could you update these numbers for tomorrow?", t_arr + 0.2, action="present", until=None)
write("P40-ours", "p3m", (0.42, 0.32, 1.0, 0.64), "P40 我们的问法",
      "Who’s going to use this page tomorrow, and what do they need to decide?", T("P40", "try"))
show("P41-altman", "p3m", (0.42, 0.68, 1.0, 1.0), "P41 Sam Altman",
     "How to Be Successful · §5 Make it easy to take risks；先问一个问题，花几分钟和几个 token", T("P41", "altman"))
t_final = T("P42", "check", end=True) + 0.3
for bid in ("P40-email", "P40-ours", "P41-altman"):
    hide(bid, t_final)
write("P42-final", "p3m", (0.42, 0.06, 1.0, 0.94), "Who will use this page, and what will they decide?",
      "片尾一行，独留 5 秒（谁会用这页、要做什么决定？）", t_final, dur=2.0)

# 收尾：拉远看全貌
t_pull = END_VOICE + 5.0
sc.act("wave", t_pull - 0.3, t_pull + 3.4, "left")


def finish():
    layout, route = build(sc)
    W, H = layout["canvas"]["width"], layout["canvas"]["height"]
    s = round(min(1280 / (W * 0.96), 720 / (H * 0.96)), 4)
    last = route["camera"]["keys"][-1]
    route["camera"]["keys"] += [
        {"t": t_pull, "x": last["x"], "y": last["y"], "scale": last["scale"]},
        {"t": t_pull + 3.5, "x": W / 2, "y": H / 2, "scale": s, "ease": "cubic"},
    ]
    return layout, route


if __name__ == "__main__":
    layout, route = finish()
    probs, notes = selfcheck(sc, layout, route)
    W, H = layout["canvas"]["width"], layout["canvas"]["height"]
    stops = sum(1 for _ in sc.stops)
    print(f"画布 {W}×{H}，站点 {len(layout['stations'])}，停留点 {stops}，走路 {len(sc.walks)} 段，占位块 {len(sc.blocks)}")
    for p in probs:
        print("  问题：", p)
    for n in notes:
        print("  挡住：", n)
    if "--check" not in sys.argv:
        for name, data in [("layout.json", layout), ("route.json", route)]:
            with open(os.path.join(EP, name), "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=1)
                f.write("\n")
        print("已写 layout.json、route.json")
