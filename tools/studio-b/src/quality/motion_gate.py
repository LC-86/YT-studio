"""B6：只按变化起点归窗，静态 pacing 不参与结论。"""
from datetime import datetime
import json
import math
from pathlib import Path

from .prechecks import result

AB = {"A_state", "B_spatial"}
CLASSES = AB | {"C_pan", "D_swap"}
MODES = {"native_full_av", "proxy_full_av", "windowed_native_av", "degraded_contact_sheet"}
CD = "E_REVIEW_CONSECUTIVE_CD"
MUTE = "E_REVIEW_MUTE_INCOMPREHENSIBLE"
INVALID = "E_SCHEMA_INVALID"
DURATION_TOLERANCE_SEC = 1e-3  # 主副审与实测片长最多相差 1 毫秒


def require(condition, field):
    if not condition:
        raise ValueError(field)


def number(n):
    return type(n) in (int, float) and math.isfinite(n)


def nonblank(s):
    return isinstance(s, str) and bool(s.strip())


def order(start, end, code, action):
    return dict(start_sec=start, end_sec=end, rule_code=code, action=action)


def measure(beats, duration, *, storyboard=False):
    """v1 无手法字段时按 change_class 合并，0.5 秒相对组首，避免链式吞拍。"""
    require(number(duration) and 0 < duration <= 900, "duration_sec")
    require(isinstance(beats, list) and beats, "beats")
    last, groups, exempt, orders = {}, [], [], []
    prev = 0
    for i, b in enumerate(beats):
        start, end = b["start_sec"], b["end_sec"]
        kind = b["change_class_expected" if storyboard else "change_class"]
        require(number(start) and number(end) and prev <= start < end <= duration
                and kind in CLASSES, f"beat {i} 时间或分类")
        prev = start
        if storyboard:
            for key in ("trigger", "target", "before_state", "after_state"):
                require(nonblank(b.get(key)), f"beat {i} 缺少 {key}")
            require(b["before_state"].strip() != b["after_state"].strip(), f"beat {i} 状态未变")
        else:
            require(type(b["grouped_elements"]) is int and b["grouped_elements"] >= 1
                    and type(b["mute_comprehensible"]) is bool and nonblank(b["note"]), f"beat {i}")
            if not b["mute_comprehensible"]:
                orders.append(order(start, end, MUTE, "补画静音可读的因果关系：" + b["note"]))
            if b["note"].startswith("EXEMPT:"):
                if exempt and exempt[-1][1] >= start:
                    exempt[-1][1] = max(end, exempt[-1][1])
                else:
                    exempt.append([start, end])
                continue
        key = (kind, b.get("technique", kind), b.get("beat_id"))
        if key in last and start <= last[key]["start_sec"] + 0.5:
            last[key]["grouped_elements"] += b.get("grouped_elements", 1)
        else:
            last[key] = dict(start_sec=start, change_class=kind,
                             grouped_elements=b.get("grouped_elements", 1))
            groups.append(last[key])

    ab = {int(g["start_sec"] // 10) for g in groups if g["change_class"] in AB}
    runs = []
    # 只有完整十秒计入连续窗。短暂豁免不能抹掉整个空窗。
    for i in range(int(duration // 10)):
        t = i * 10
        if i in ab or any(a <= t and t + 10 <= z for a, z in exempt):
            continue
        if runs and runs[-1][1] == t:
            runs[-1][1] += 10
        else:
            runs.append([t, t + 10])
    for a, z in runs:
        if z - a >= 20:
            orders.append(order(a, z, CD, "在每个十秒窗补入已有元素的状态变化或空间重组"))
    return dict(max_consecutive_cd_sec=max((z - a for a, z in runs), default=0),
                cd_runs=runs, change_count=len(groups), groups=groups, rework_orders=orders)


def compute_max_consecutive_cd_sec(beats, duration_sec):
    """按完整十秒窗复算审片记录，忽略不足十秒的尾窗。"""
    return measure(beats, duration_sec)["max_consecutive_cd_sec"]


def check_storyboard(beats, duration_sec, visual_device, previous_device=None):
    info = {"pacing": "advisory_only"}
    try:
        require(nonblank(visual_device["variant"]), "variant")
        if previous_device is not None:
            require(nonblank(previous_device["variant"]), "上一期 variant")
            for field in ("variant", "opening_layout", "terrain_note"):
                value = visual_device.get(field)
                if field == "terrain_note" and visual_device.get("category") != previous_device.get("category"):
                    continue
                require(not value or value.strip().casefold() != str(previous_device.get(field, "")).strip().casefold(),
                        f"重复上一期 {field}")
        score = measure(beats, duration_sec, storyboard=True)
    except (KeyError, ValueError, TypeError, AttributeError) as exc:
        return result(INVALID, reason=str(exc), **info)
    return result(CD if score["rework_orders"] else None, **info, **score)


def load_log(source, role):
    log = source if isinstance(source, dict) else json.loads(Path(source).read_text())
    require(log["schema"] == "studio_b.review_log.v1" and nonblank(log["episode_slug"])
            and log["stage"] in ("sample", "full") and log["reviewer_role"] == role
            and nonblank(log["reviewer_model"]) and log["review_mode"] in MODES, "审片身份或阶段")
    meta = log.get("media_meta")
    require(isinstance(meta, dict) and nonblank(meta.get("source_path"))
            and type(meta.get("duration_sec")) in (int, float)
            and 0 < meta["duration_sec"] <= 900, "media_meta")
    size = meta.get("size_bytes")
    require(type(size) is int and size > 0, "media_meta.size_bytes")
    stamp = log["reviewed_at"]
    require(stamp.endswith("+08:00") and datetime.fromisoformat(stamp).utcoffset().total_seconds() == 28800,
            "reviewed_at")
    require(log["verdict"] in ("pass", "reject") and number(log["max_consecutive_cd_sec"])
            and log["max_consecutive_cd_sec"] >= 0, "自报结论")
    return log


def score_reviews(primary, secondary, production_models, *, duration_sec=None, size_bytes=None):
    """接受两个 JSON 文件或字典。两份媒体信息必填，实测片长优先用于计窗。"""
    roles = ("primary", "secondary")
    try:
        logs = [load_log(source, role) for source, role in zip((primary, secondary), roles)]
        for field in ("episode_slug", "stage"):
            require(logs[0][field] == logs[1][field], field)
        makers = [production_models] if isinstance(production_models, str) else list(production_models)
        require(makers and all(map(nonblank, makers)), "production_models")
        identities = [s.strip().casefold().split("/")[-1] for s in
                      [log["reviewer_model"] for log in logs] + makers]
        require(all(identities), "模型名")
        if identities[0] in identities[1:] or identities[1] in identities[2:]:
            return result("E_REVIEW_SAME_MODEL", rework_orders=[], reason="更换独立异模型复审")
        meta = [log["media_meta"] for log in logs]
        require(meta[0]["source_path"] == meta[1]["source_path"], "原片不一致")
        require(meta[0]["size_bytes"] == meta[1]["size_bytes"], "原片大小不一致")
        if size_bytes is not None:
            require(type(size_bytes) is int and size_bytes > 0, "size_bytes")
            require(meta[0]["size_bytes"] == size_bytes, "与实测原片大小不一致")
        durations = [m["duration_sec"] for m in meta]
        if duration_sec is not None:
            require(number(duration_sec) and 0 < duration_sec <= 900, "duration_sec")
            durations.append(duration_sec)
        require(max(durations) - min(durations) <= DURATION_TOLERANCE_SEC + 1e-12, "片长不一致")
        duration = durations[0] if duration_sec is None else duration_sec
        scores, orders = {}, []
        wrong_duration = False
        for role, log in zip(roles, logs):
            score = scores[role] = measure(log["beats"], duration)
            expected = "reject" if score["rework_orders"] else "pass"
            mismatch = log["max_consecutive_cd_sec"] != score["max_consecutive_cd_sec"]
            wrong_duration |= mismatch
            if log["verdict"] != expected or mismatch:
                score["rework_orders"].append(order(0, duration, INVALID, "按逐拍记录更正自报结论或最长时长"))
            if log["verdict"] == "reject":
                submitted = log.get("rework_orders")
                if not isinstance(submitted, list) or not submitted or not all(
                    isinstance(o, dict) and number(o.get("start_sec")) and number(o.get("end_sec"))
                    and 0 <= o["start_sec"] < o["end_sec"] <= duration
                    and nonblank(o.get("rule_code")) and nonblank(o.get("action")) for o in submitted
                ):
                    score["rework_orders"].append(order(0, duration, INVALID, "补齐审片返修单"))
            orders.extend(dict(o, reviewer_role=role) for o in score["rework_orders"])
        code = next((o["rule_code"] for o in orders if o["rule_code"] != INVALID), INVALID if orders else None)
        return result(INVALID if wrong_duration else code, reviews=scores, rework_orders=orders, duration_sec=duration,
                      duration_inferred=False,
                      max_consecutive_cd_sec=max(s["max_consecutive_cd_sec"] for s in scores.values()))
    except (TypeError, ValueError, KeyError, AttributeError, OverflowError) as exc:
        return result(INVALID, reason=str(exc), rework_orders=[])


def plan_review(file_size_bytes, duration_sec, *, codec="h264", codex_available=True,
                proxy_size_bytes=None, transcode_failed=False):
    """仅规划。代理目标 80 MB，产出后再传回实际字节数复核硬限。"""
    require(type(file_size_bytes) is int and file_size_bytes > 0 and number(duration_sec)
            and duration_sec > 0, "媒体参数")
    require(proxy_size_bytes is None or type(proxy_size_bytes) is int and proxy_size_bytes > 0,
            "代理大小")
    plan = {}
    for role, limit, native in (("primary", 95, "native_full_av"), ("secondary", 250, "windowed_native_av")):
        if duration_sec > 900 or (role == "secondary" and not codex_available):
            mode = "degraded_contact_sheet"
        elif codec.lower() == "h264" and file_size_bytes <= limit * 1_000_000:
            mode = native
        elif transcode_failed or (proxy_size_bytes or 0) > 95_000_000:
            mode = "degraded_contact_sheet"
        else:
            mode = "proxy_full_av"
        plan[role] = dict(review_mode=mode, native_limit_mb=limit)
        if mode == "proxy_full_av":
            plan[role].update(codec="h264", resolution="1280x720", fps=15, crf=29,
                              audio="AAC 64k mono", target_mb=80, hard_limit_mb=95, keyframes="1080p")
        elif mode == "degraded_contact_sheet":
            plan[role].update(contact_sheet="4x4", interval_sec=5, keyframes="1080p",
                              transcript="transcript.txt", report="auto.md")
    return plan
