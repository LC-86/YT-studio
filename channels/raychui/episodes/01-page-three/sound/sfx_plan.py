# v6 音效方案（#13，2026-12-06）：按事件类型分配音色，全片约 2.8 个/分钟，电平比人声低 12–18 dB。
# 说明和理由见《音效设计方案.md》。改方案只改这里，跑一遍重写 sfx_plan.json，并自查：
#   同一音效不连着用、每分钟个数、相邻两个的间隔、电平都在 −12 到 −18 dB。
# 用法：python3 channels/raychui/episodes/01-page-three/sound/sfx_plan.py
import json, os
from collections import Counter
from pathlib import Path

K, MADE, V11 = "sfx/kenney/", "sfx/made/", "reference/v11/assets/sfx/"
# 事件类型 → (变体轮换, 比人声低多少 dB)
KIND = {
    "片头":     ([K + "book-place-2.wav"], -14),
    "片头点缀": ([V11 + "pop-hi.wav"], -16),
    "回卷":     ([MADE + "whoosh-rev.wav"], -15),
    "章节转场": ([V11 + "whoosh.wav", K + "book-flip-1.wav", K + "card-shove-1.wav"], -15),
    "重点":     ([K + "card-place-3.wav", K + "book-place-1.wav", K + "card-place-4.wav", K + "card-place-2.wav"], -16),
    "落地":     ([K + "soft-thud-1.wav"], -16),
    "按钮":     ([K + "ui-click-3.wav", K + "ui-click-5.wav", K + "ui-click-4.wav"], -14),
    "按钮pop":  ([V11 + "pop.wav", K + "drop-3.wav", V11 + "pop-hi.wav"], -16),
    "订阅":     ([K + "ui-click-2.wav"], -13),
    "订阅pop":  ([V11 + "pop-hi.wav"], -15),
    "铃铛":     ([MADE + "bell-ding.wav"], -13),
    "贴纸":     ([V11 + "pop.wav"], -16),
    # v8 片尾空白候选用（主编对 v7 的意见）
    "拉远铺底": ([MADE + "zoom-air.wav"], -16),
    "起跳蓄力": ([K + "maximize-2.wav"], -15),
    "纸张层叠": ([K + "card-slide-2.wav", K + "card-slide-5.wav", K + "card-slide-8.wav", K + "card-fan-1.wav"], -15),
    "上扬":     ([MADE + "riser.wav"], -14),
}
# (时刻 v6 时间轴, 事件类型, 画面上发生什么)。时刻是音效文件开始播放的时刻。
# 2026-12-06 检查后调：card-place-3/-4、book-flip-1 的主击在文件里 0.33–0.52 秒处，凡是主击比画面事件晚 0.1 秒以上的，
# 把开始时刻提前（扣掉峰值偏移），让主击落在卡片落稳或镜头起步时：93.98、219.185、197.65、398.00、495.85、551.65、617.79、620.45
EVENTS = [
    (0.27, "片头", "空白季报模板贴上纸（第一帧之后第一件东西）"),
    (6.30, "片头点缀", "PAGE 3 页签弹出（“Your boss turns to page three”）"),
    (8.90, "重点", "老板的便签 “Why did this drop?” 落下"),
    (15.00, "回卷", "“Rewind.” 回到问题起点"),
    (39.00, "重点", "P04 便签 “THEN WHAT HAPPENS AFTER THAT?” 拍出"),
    (71.95, "章节转场", "第三页 → C 站（C 章：我们习惯交给 AI 多大的事）"),
    (93.98, "重点", "P07 Felix 的文章卡"),
    (167.98, "重点", "P12 崩溃报告卡"),
    (197.65, "章节转场", "D → 首页一组（E 章：标题更漂亮了，谁查过故障）"),
    (219.185, "重点", "P14 Tracking code 故障卡"),
    (325.72, "重点", "P23 完整首页亮出 5 秒"),
    (367.70, "章节转场", "首页 → H 站（H 章：橱窗设计师会看哪里）"),
    (398.00, "重点", "P28 预告片 / 短视频 / 橱窗三例"),
    (432.80, "章节转场", "首页 → I 站（I 章：五秒改成零点二秒）"),
    (447.80, "重点", "P31 时间尺拍出（10 秒 / 5 秒 / 0.2 秒）"),
    (495.85, "章节转场", "I → J 站（J 章：谁给难题贴上了标签）"),
    (500.90, "重点", "P35 Dantzig 的黑板"),
    (520.05, "重点", "P36 一英里和马拉松的先例"),
    (543.55, "章节转场", "J → K 站（K 章：没有望远镜的人能问什么）"),
    (551.65, "重点", "P38 Gizmodo 报道卡"),
    (586.72, "章节转场", "纸飞机起飞，飞回第三页（L 章）"),
    (590.32, "重点", "纸飞机落地，展开成邮件卡"),
    (602.92, "贴纸", "v7：Sam Altman 的 X 头像贴纸弹上博客题头卡（主编对 v6 的意见）"),
    (617.79, "重点", "P42 最后一张卡"),
    (620.45, "章节转场", "说完即拉远到全景"),
    # 621.3–624.08 的空白（最后一句 620.23 说完，镜头 620.6–623.27 拉远到全景，小炸 623.3 起跳、623.54 离开纸面）由 GAP 候选填
    (624.08, "落地", "小炸跳到镜头前落地"),
    (626.64, "按钮", "Like 被点"), (626.68, "按钮pop", "Like 变 Liked"),
    (627.22, "按钮", "Share 被点"), (627.26, "按钮pop", "Share 变 Shared"),
    (627.78, "按钮", "Save 被点"), (627.82, "按钮pop", "Save 变 Saved"),
    (628.42, "订阅", "Subscribe 被点"), (628.46, "订阅pop", "变成红色 Subscribed"), (628.52, "铃铛", "铃铛"),
]
# v8：片尾空白的三个候选（主编对 v7 的意见，621.62 秒）。选哪个由环境变量 SFX_GAP 定，默认用推荐的 A。
# 时刻已扣掉主击在文件里的偏移：card-slide 主击 0.04–0.26 秒、card-fan-1 0.47 秒、maximize-2 0.21 秒、riser 最响在文件末尾（0.92 秒）。
GAP = {
    "A": [(620.95, "拉远铺底", "v8 候选 A：镜头拉远时的纸面风声，621.6 拉得最快时最响，623.1 全景停稳时收掉"),
          (623.33, "起跳蓄力", "v8 候选 A：小炸起跳蓄力，主击落在 623.54 离开纸面")],
    "B": [(621.32, "纸张层叠", "v8 候选 B：拉远中纸张层叠 1"),
          (621.84, "纸张层叠", "v8 候选 B：拉远中纸张层叠 2"),
          (622.30, "纸张层叠", "v8 候选 B：拉远中纸张层叠 3"),
          (622.70, "纸张层叠", "v8 候选 B：全景停稳，一叠纸理齐（主击 623.17）")],
    "C": [(622.62, "上扬", "v8 候选 C：上扬音效引出小炸，最响处落在 623.54 离开纸面")],
}
GAP_PICK = os.environ.get("SFX_GAP", "A")
EVENTS = sorted(EVENTS + GAP[GAP_PICK], key=lambda e: e[0])
# 一次“事件”= 一个画面时刻；按钮、订阅的 click + pop (+ 铃铛) 算同一个事件
GROUP = {"按钮pop": "按钮", "订阅pop": "订阅", "铃铛": "订阅", "起跳蓄力": "拉远铺底"}  # 候选 A 的两下算片尾空白一个事件


def build():
    turn = Counter()
    out = []
    for at, kind, what in EVENTS:
        files, db = KIND[kind]
        src = files[turn[kind] % len(files)]
        turn[kind] += 1
        out.append(dict(at=at, kind=kind, src=src, rel_db=db, what=what))
    return out


def check(plan, duration=636.935):
    events = [p for p in plan if p["kind"] not in GROUP]
    # 同一音效不连着用（按事件看，click + pop 这种同一时刻的组合不算）
    for a, b in zip(events, events[1:]):
        assert a["src"] != b["src"], f"{a['at']} 和 {b['at']} 连着用了同一个音效 {a['src']}"
    assert all(-18 <= p["rel_db"] <= -12 for p in plan)
    per_min = len(events) / (duration / 60)
    gaps = [b["at"] - a["at"] for a, b in zip(events, events[1:])]
    body = [e for e in events if 30 <= e["at"] < 620]
    return dict(events=len(events), sounds=len(plan), per_min=round(per_min, 2), body_per_min=round(len(body) / (590 / 60), 2),
                min_gap=round(min(gaps), 2), kinds=dict(Counter(p["kind"] for p in plan)),
                files=dict(Counter(p["src"].split("/")[-1] for p in plan)))


if __name__ == "__main__":
    plan = build()
    stats = check(plan)
    out = Path(os.environ.get("SFX_PLAN_OUT") or Path(__file__).with_name("sfx_plan.json"))
    out.write_text(json.dumps(dict(gap=GAP_PICK, stats=stats, sfx=plan), ensure_ascii=False, indent=1) + "\n")
    print(json.dumps(stats, ensure_ascii=False, indent=1))
