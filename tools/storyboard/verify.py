"""从底座的布局与路线提取事件，再与分镜一一配对。"""
from collections import defaultdict
from dataclasses import dataclass
from math import cos, sin

from model import field, read_json

EPS = 1e-9
FRAME = 1 / 60
TRACKS = ("x", "y", "opacity", "wipe", "scale", "rotate", "translateX", "translateY", "background", "src")
VISIBILITY = ("opacity", "wipe", "scale", "draw")
# 「变化」里的这几种方式在数据里是新画一条线（圈、框、删除线），画出的「出场」也算这次变化。
MARKS = {"圈出", "划掉"}


@dataclass(frozen=True)
class Event:
    name: str
    kind: str
    time: float
    beat: str = ""
    dur: float = 0.0
    how: str = ""
    inherited: bool = False  # 随父元素一起出场，分镜没写就不报多出


def ease(progress, kind):
    if kind == "cubic":
        return 4 * progress**3 if progress < 0.5 else 1 - (-2 * progress + 2)**3 / 2
    return progress


def interpolate(keys, t):
    if t <= keys[0]["t"]:
        return keys[0]["v"]
    for a, b in zip(keys, keys[1:]):
        if t <= b["t"]:
            p = ease((t - a["t"]) / (b["t"] - a["t"]), b.get("ease"))
            return a["v"] + p * (b["v"] - a["v"])
    return keys[-1]["v"]


def value(track, t):
    if not isinstance(track, dict):
        return track
    if "keys" in track:
        over = track.get("over")
        if over:
            t_key = ease(max(0, min(1, (t - over["start"]) / (over["end"] - over["start"]))), over.get("ease"))
        else:
            t_key = t
        result = interpolate(track["keys"], t_key)
    elif "spring" in track:
        result = track["from"] if t <= track["spring"]["start"] else track["to"]
    elif "steps" in track:
        steps = track["steps"]
        result = next((step["v"] for step in reversed(steps) if step["t"] <= t), steps[0]["v"])
    else:
        result = track.get("value", 0)
    wave = track.get("wave")
    if wave and wave["from"] <= t < wave["to"]:
        fn = sin if wave["fn"] == "sin" else cos
        result += fn(t * wave["freq"] + wave.get("phase", 0)) * value(wave["amp"], t)
    return result


def positive(obj, fields, t):
    return all(value(obj.get(name, 1), t) > EPS for name in fields)


def visible(element, t):
    windows = element.get("show")
    if windows and not any(w.get("from", 0) <= t < w.get("to", float("inf")) for w in windows):
        return False
    if not positive(element, ("opacity", "wipe", "scale"), t):
        return False
    # 部件的 params.tapes 是胶带参数，展开前没有 type。
    return element.get("type") != "path" or any(positive(p, ("opacity", "draw"), t) for p in element["paths"])


def track_events(track):
    """返回轨道的运动起止区间和跳变时刻，忽略值相等的关键帧。"""
    spans, steps = [], []
    if not isinstance(track, dict):
        return spans, steps
    if "keys" in track:
        over = track.get("over")
        keys = track["keys"]
        for a, b in zip(keys, keys[1:]):
            if a["v"] != b["v"]:
                if over:
                    # over 可使用非线性进度，后面用二分找实际时间。
                    spans.append(tuple(over_time(over, k["t"]) for k in (a, b)))
                else:
                    spans.append((a["t"], b["t"]))
    if "spring" in track and track["from"] != track["to"]:
        steps.append(track["spring"]["start"])
    if "steps" in track:
        steps.extend(b["t"] for a, b in zip(track["steps"], track["steps"][1:]) if a["v"] != b["v"])
    if "wave" in track and track["wave"]["amp"] != 0:
        wave = track["wave"]
        spans.append((wave["from"], wave["to"]))
    return spans, steps


def over_time(over, progress):
    lo, hi = 0.0, 1.0
    if over.get("ease") == "cubic" and 0 < progress < 1:
        for _ in range(30):
            mid = (lo + hi) / 2
            if ease(mid, "cubic") < progress:
                lo = mid
            else:
                hi = mid
        progress = (lo + hi) / 2
    return round(over["start"] + progress * (over["end"] - over["start"]), 6)


def merged_spans(spans):
    merged = []
    for start, end in sorted(spans):
        if merged and start <= merged[-1][1] + EPS:
            left, right = merged[-1]
            merged[-1] = (left, max(right, end))
        else:
            merged.append((start, end))
    return merged


def local_events(el):
    spans, steps, exits = [], set(), {}
    candidates = {w[k] for w in el.get("show", []) for k in ("from", "to") if k in w}
    tracks = [(key, el.get(key)) for key in TRACKS]
    tracks.append(("src", el.get("params", {}).get("src")))
    tracks.extend((key, path.get(key)) for path in el.get("paths", []) for key in ("draw", "opacity"))
    for key, track in tracks:
        motion, jumps = track_events(track)
        candidates.update(jumps)
        for start, end in motion:
            candidates.update((start, end))
            if key in VISIBILITY and visible(el, max(start, end - FRAME / 2)) and not visible(el, end + EPS):
                exits[end] = min(start, exits.get(end, start))
            spans.append((start, end))
        steps.update(jumps)
    clip = el.get("clock") if el.get("type") == "frames" else el.get("params", {}).get("clip")
    if clip and "start" in clip:
        steps.add(clip["start"])
    events = set()
    visibility_times = set()
    for t in candidates:
        before = visible(el, t - FRAME / 2)
        after = visible(el, t + FRAME / 2)
        if t >= 0 and not before and after:
            events.add(("出场", t))
            visibility_times.add(t)
        if before and not visible(el, t + EPS):
            at = exits.get(t, t)
            events.add(("退场", at))
            visibility_times.update((at, t))
    for t in steps | {a for a, _ in merged_spans(spans)}:
        if t not in visibility_times and visible(el, t) and visible(el, t - FRAME / 2):
            events.add(("变化", t))
    return sorted(events, key=lambda item: (item[1], item[0]))


def canonical(name, ids):
    """元素 id 是分镜 id，或以「分镜 id-」开头（分镜对象的部件），都归到这个分镜 id；取最长的那个。"""
    if name in ids:
        return name
    owners = [i for i in ids if name.startswith(f"{i}-")]
    return max(owners, key=len) if owners else name


def layout_events(layout, named):
    events = []
    element_ids = set()

    def walk(element, where, ancestors, inherited_times):
        name = canonical(element.get("id", where), named)
        element_ids.add(name)
        local = set()
        for kind, t in local_events(element):
            if kind == "出场" and t in inherited_times:
                local.add(t)
                if name in named:
                    events.append(Event(name, kind, t, inherited=True))
                continue
            if all(visible(parent, t + (0 if kind == "退场" else FRAME / 2)) for parent in ancestors):
                events.append(Event(name, kind, t))
                if kind == "出场":
                    local.add(t)
        # 父元素整体显现时，已有的子元素同时变为可见；分镜点名的单独计入，但分镜没写这次出场时不算多出。
        for t in inherited_times - local:
            if visible(element, t + FRAME / 2):
                if name in named:
                    events.append(Event(name, "出场", t, inherited=True))
                local.add(t)
        for key, container in (("", element), ("params.", element.get("params", {}))):
            for collection in ("children", "before", "tapes"):
                for i, child in enumerate(container.get(collection, [])):
                    walk(child, f"{where}.{key}{collection}[{i}]", [*ancestors, element], local)

    for collection in ("stations", "decor"):
        groups = field(layout, collection, "layout.json", list) if collection in layout or collection == "stations" else []
        for i, group in enumerate(groups):
            where = f"{collection}[{i}]"
            for j, el in enumerate(field(group, "elements", where, list)):
                walk(el, f"{where}.elements[{j}]", [], set())
    return events, element_ids


def compare(expected, actual, tolerance, *, extras=False, known_ids=None, window=None):
    problems = []
    reference = defaultdict(list)
    for event in sorted(actual, key=lambda e: e.time):
        reference[event.name, event.kind].append(event)
    unmatched = []

    def pools(event):
        kinds = [event.kind, "出场"] if event.kind == "变化" and event.how in MARKS else [event.kind]
        return [reference[event.name, kind] for kind in kinds]

    for event in sorted(expected, key=lambda e: (e.time, e.name)):
        # 优先取最早的可用候选，给后面的事件留出匹配机会。
        hit = next(((pool, i) for pool in pools(event) for i, a in enumerate(pool)
                    if abs(a.time - event.time) <= tolerance + EPS), None)
        if hit is None:
            unmatched.append(event)
            continue
        pool, i = hit
        match = pool.pop(i)
        # 同一分镜对象同类的几下（几层一起缩、指针一秒跳一格）落在分镜写的时长里，算这一次。
        end = event.time + event.dur + tolerance + EPS
        pool[:] = [a for a in pool if not (a.kind == match.kind and match.time - EPS <= a.time <= end)]
    for event in unmatched:
        candidates = reference[event.name, event.kind]
        who = " ".join(s for s in (event.beat, event.name) if s)
        label = f"{who}（{event.kind}，{event.time:.3f} 秒）"
        if candidates:
            match = min(candidates, key=lambda a: abs(a.time - event.time))
            candidates.remove(match)
            problems.append(f"时间不符：{label}，数据 {match.time:.3f} 秒，相差 {abs(match.time - event.time):.3f} 秒")
        elif known_ids is not None and event.name not in known_ids:
            problems.append(f"缺少元素：{label}")
        else:
            problems.append(f"缺少事件：{label}")
    if extras:
        start, end = window
        for event in sorted((a for group in reference.values() for a in group), key=lambda a: (a.time, a.name)):
            if start <= event.time <= end and not event.inherited:
                problems.append(f"多出的画面事件：{event.name}（{event.kind}，{event.time:.3f} 秒）")
    return problems


def verify(board, directory):
    layout = read_json(directory / "layout.json")
    route = read_json(directory / "route.json")
    expected_visuals, expected_actions, expected_sounds = [], [], []
    for unit in board["units"]:
        for beat in unit["beats"]:
            bid = beat["id"]
            expected_visuals.extend(Event(v["id"], v["change"], v["time"], bid, v.get("dur", 0), v.get("how", ""))
                                    for v in beat["visuals"])
            expected_actions.extend(Event(a["action"], "小炸动作", a["time"], bid) for a in beat["zig"])
            expected_sounds.extend(Event(s["kind"], "音效", s["time"], bid) for s in beat["sfx"])
    visuals, element_ids = layout_events(layout, {v.name for v in expected_visuals})
    action_data = field(field(route, "zig", "route.json", dict), "actions", "route.json.zig", list)
    actions = [Event(field(a, "action", "路线动作"), "小炸动作", field(a, "start", "路线动作", float))
               for a in action_data]
    # 只对时间，制作时可以给「新做」音效定下实际文件名。
    sounds = [Event("", "音效", field(s, "at", "路线音效", float)) for s in route.get("sfx", [])]
    # 标记名称仅用于报告。比较时所有音效共享一个候选队列。
    expected_sounds = [Event("", s.kind, s.time, f"{s.beat} {s.name}") for s in expected_sounds]
    return [
        *compare(expected_visuals, visuals, 0.3, extras=True, known_ids=element_ids,
                 window=(board["window"]["from"], board["window"]["to"])),
        *compare(expected_actions, actions, 0.3),
        *compare(expected_sounds, sounds, 0.15),
    ]
