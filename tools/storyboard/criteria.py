"""分镜自查阈值与 channels/raychui/checks/checkkit/criteria.py 同步。"""
from bisect import bisect_left
from collections import Counter, defaultdict
from dataclasses import dataclass

from model import TIERS

PROCESS = {"画出", "擦出", "滑入", "移位", "长大", "序列帧"}
EPS = 1e-9
LOOK_HEIGHT_MEDIAN = (570, 660)
LOOK_EVENTS_PER_MINUTE = (20, 36)
LOOK_MIN_MODES = 4
LOOK_MAX_MODE_SHARE = 0.5
LOOK_MIN_PROCESS_SHARE = 0.5
LOOK_MIN_TRIGGER_KINDS = 4
LOOK_MAX_POINT_PRESENT_SHARE = 0.65
LOOK_SFX_PER_MINUTE = (3, 5)
LOOK_MIN_SFX_GAP = 1.0
LOOK_MAX_SFX_GAP = 25.0
LOOK_MAX_SAME_SFX_PER_MINUTE = 2
LOOK_SFX_EVENT_RADIUS = 0.3
LOOK_MAX_SFX_EVENT_SHARE = 0.35



@dataclass
class Result:
    title: str
    target: str
    units: list

    @property
    def passed(self):
        return all(not failures for _, _, failures in self.units)

    @property
    def measured(self):
        return "；".join(f"{uid}：{value}" for uid, value, _ in self.units)

    @property
    def failures(self):
        return "；".join(f"{uid}：{'、'.join(sorted(set(ids)))}"
                         for uid, _, ids in self.units if ids)

    def line(self):
        return (f"{self.title}｜{self.measured}｜阈值 {self.target}｜"
                + ("通过" if self.passed else f"不通过（{self.failures}）"))


def fraction(part, total):
    return part / total if total else 0


def entries(beats, key):
    return sorted(((entry, beat["id"]) for beat in beats for entry in beat[key]),
                  key=lambda pair: pair[0]["time"])


def least_variety(visuals, start, end):
    # 种类是整数，短单元整段检查；长单元检查每个完整的 60 秒窗。
    if end - start <= 60:
        return len({v["how"] for v, _ in visuals})
    last = end - 60
    windows = {start, last}
    windows.update(v["time"] + EPS for v, _ in visuals if start <= v["time"] < last - EPS)
    return min(len({v["how"] for v, _ in visuals if left <= v["time"] < left + 60})
               for left in windows)


def evaluate(board):
    results = [
        Result("推进逻辑", "开头、展开、收束各 ≥ 1 拍，逐拍说明看懂什么及如何收尾", []),
        Result("画面事件密度", "20–36 个/分钟", []),
        Result("出场方式", "≥ 4 种/分钟，单种 ≤ 50%", []),
        Result("过程型占比", "持续 ≥ 0.4 秒的过程 ≥ 50%", []),
        Result("已有画面变化", "每单元 ≥ 3 处", []),
        Result("小炸动作", "≥ 4 种，指与展示合计 ≤ 65%", []),
        Result("音效层次与节奏", "两层各有；合计 3–5 个/分钟；重音 ≤ 2.5 个/分钟；"
               "间隔 ≥ 1 秒；最长空档 ≤ 25 秒；同文件不连用且 ≤ 2 次/分钟；"
               "有声画面事件 ≤ 35%；重音 −16–−15 dB，轻声 −24–−20 dB", []),
        Result("停住时小炸高度", "570–660 像素", []),
        Result("镜头由小炸引出", "每次移动都写明引出的动作", []),
    ]
    for i, unit in enumerate(board["units"]):
        beats = unit["beats"]
        start = board["window"]["from"] if i == 0 else beats[0]["time"]
        end = beats[-1]["end"]
        minutes = (end - start) / 60
        ids = [b["id"] for b in beats]
        visuals = [(v, bid) for v, bid in entries(beats, "visuals") if v["change"] != "退场"]
        changes = sum(v["change"] == "变化" for v, _ in visuals)
        density = len(visuals) / minutes
        # 出场方式统计覆盖出场与变化，均属于标准 2 的画面事件。
        methods = Counter(v["how"] for v, _ in visuals)
        variety = least_variety(visuals, start, end)
        dominant = fraction(max(methods.values(), default=0), len(visuals))
        process = fraction(sum(v["how"] in PROCESS and v["dur"] >= 0.4 for v, _ in visuals),
                           len(visuals))
        counts = Counter(a["action"] for a, _ in entries(beats, "zig")
                         if a["action"] not in {"walk", "talk", "idle"} and not a["action"].startswith("plane_"))
        pointing = fraction(counts["point"] + counts["present"], counts.total())
        roles = Counter(beat["role"] for beat in beats)
        stages = [sum(roles[role] for role in group) for group in
                  [("提问", "铺垫"), ("拆开", "举例", "对比"), ("结论", "回扣")]]
        heights = [(b["frame"]["zigHeightPx"], b["id"]) for b in beats
                   if b["frame"]["camera"] == "停住"]
        moves = [b for b in beats if b["frame"]["camera"] != "停住"]
        unattributed = [b["id"] for b in moves if b["frame"]["movedBy"] is None]
        values = [
            (f"开头 {stages[0]} 拍，展开 {stages[1]} 拍，收束 {stages[2]} 拍", [] if all(stages) else ids),
            (f"{density:.2f} 个/分钟（共 {len(visuals)} 个）", [] if LOOK_EVENTS_PER_MINUTE[0] <= density <= LOOK_EVENTS_PER_MINUTE[1] else ids),
            (f"最少 {variety} 种/分钟，最多 {dominant:.1%}",
             [] if variety >= LOOK_MIN_MODES and dominant <= LOOK_MAX_MODE_SHARE else ids),
            (f"{process:.1%}", [] if process >= LOOK_MIN_PROCESS_SHARE else ids),
            (f"{changes} 处", [] if changes >= 3 else ids),
            (f"{len(counts)} 种，指与展示 {pointing:.1%}", [] if len(counts) >= LOOK_MIN_TRIGGER_KINDS and pointing <= LOOK_MAX_POINT_PRESENT_SHARE else ids),
            sound_result(entries(beats, "sfx"), visuals, start, end, ids),
            (("、".join(f"{bid} {height:g} 像素" for height, bid in heights) or "0 处停住"),
             [bid for height, bid in heights if not LOOK_HEIGHT_MEDIAN[0] <= height <= LOOK_HEIGHT_MEDIAN[1]]),
            (f"{len(moves)} 次移动，{len(unattributed)} 次缺引出动作", unattributed),
        ]
        for result, (value, failures) in zip(results, values):
            result.units.append((unit["id"], value, failures))
    return results


def sound_result(sounds, visuals, start, end, ids):
    minutes = (end - start) / 60
    by_file = defaultdict(list)
    for sound, bid in sounds:
        by_file[sound["src"]].append((sound["time"], bid))
    tiers = Counter(s["tier"] for s, _ in sounds)
    rate, heavy = len(sounds) / minutes, tiers["重音"] / minutes
    times = [s["time"] for s, _ in sounds]
    pairs = list(zip(sounds, sounds[1:]))
    gaps = [b - a for a, b in zip(times, times[1:])]
    longest = max([times[0] - start, end - times[-1], *gaps]) if times else end - start
    repeated = 0
    voiced = fraction(sum(any(abs(v["time"] - t) <= LOOK_SFX_EVENT_RADIUS + EPS for t in times)
                          for v, _ in visuals), len(visuals))
    failures = []
    if not (len(tiers) == 2 and LOOK_SFX_PER_MINUTE[0] <= rate <= LOOK_SFX_PER_MINUTE[1] and heavy <= 2.5 and longest <= LOOK_MAX_SFX_GAP + EPS
            and voiced <= LOOK_MAX_SFX_EVENT_SHARE):
        failures.extend(ids)
    for (a, aid), (b, bid) in pairs:
        if b["time"] - a["time"] < LOOK_MIN_SFX_GAP - EPS or a["src"] == b["src"]:
            failures.extend([aid, bid])
    for sound, bid in sounds:
        low, high = TIERS[sound["tier"]]
        if not low <= sound["relDb"] <= high:
            failures.append(bid)
    for marks in by_file.values():
        file_times = [t for t, _ in marks]
        for i, at in enumerate(file_times):
            stop = bisect_left(file_times, at + 60)
            repeated = max(repeated, stop - i)
            if stop - i > LOOK_MAX_SAME_SFX_PER_MINUTE:
                failures.extend(bid for _, bid in marks[i:stop])
    levels = "、".join(f"{s['tier']} {s['relDb']:g} dB" for s, _ in sounds) or "无"
    minimum = f"{min(gaps):.2f} 秒" if gaps else "无相邻音效"
    consecutive = sum(a["src"] == b["src"] for (a, _), (b, _) in pairs)
    return (f"{len(tiers)} 层，{rate:.2f} 个/分钟，重音 {heavy:.2f} 个/分钟，"
            f"最短间隔 {minimum}，最长空档 {longest:.2f} 秒，同文件最多 {repeated} 次/分钟、"
            f"连用 {consecutive} 次，有声画面事件 {voiced:.1%}，电平 {levels}", failures)
