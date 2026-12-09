#!/usr/bin/env python3
"""快轨计时：每条片子在期目录记一份 timing.json，report 算出 M1–M5。

只读写本地文件，不联网。用法和指标定义见同目录 README.md。
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

RECORD = "timing.json"
M1_MAX_MINUTES = 25
M3_MAX_HOURS = 60
M5_MAX_ROUNDS = 2
PHASE_NAMES = {1: "第一阶段", 2: "第二阶段"}
MARKS = {"script-final": "scriptFinalAt", "registered": "registeredAt", "notified": "notifiedAt", "public": "publicAt"}


class Fail(Exception):
    pass


# ---------- 时间 ----------

def parse_time(text: str) -> datetime:
    try:
        t = datetime.fromisoformat(text)
    except (TypeError, ValueError):
        raise Fail(f"时间格式不对：{text!r}（要写成 2026-12-14T09:00:00+08:00 这样，带时区）")
    if t.tzinfo is None:
        raise Fail(f"时间要带时区：{text!r}")
    return t


def stamp(at: str | None) -> str:
    if at:
        return parse_time(at).isoformat(timespec="seconds")
    return datetime.now().astimezone().isoformat(timespec="seconds")


# ---------- 读写记录 ----------

def load(ep: Path) -> dict:
    path = ep / RECORD
    if not path.is_file():
        raise Fail(f"{ep} 里没有 {RECORD}，先跑 init")
    return json.loads(path.read_text(encoding="utf-8"))


def save(ep: Path, record: dict) -> None:
    tmp = ep / (RECORD + ".tmp")
    tmp.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(ep / RECORD)


def cmd_init(a) -> None:
    ep = Path(a.episode)
    if not ep.is_dir():
        raise Fail(f"期目录不存在：{ep}")
    if (ep / RECORD).exists():
        raise Fail(f"{ep / RECORD} 已经有了，不重建")
    save(ep, {
        "formatVersion": 1, "episode": ep.resolve().name, "phase": a.phase, "week": a.week,
        "stages": [], "marks": {}, "reworks": [], "editorInterventions": [],
    })
    print(f"已建计时记录：{ep / RECORD}")


def cmd_cp1(a) -> None:
    for ep in map(Path, a.episodes):
        record = load(ep)
        if record.get("week") != a.week:
            raise Fail(f"{ep} 的周是 {record.get('week')}，不是 {a.week}")
    for ep in map(Path, a.episodes):
        record = load(ep)
        record["checkpoint1"] = {"minutes": a.minutes, "episodes": len(a.episodes)}
        save(ep, record)
    print(f"{a.week} 确认点 1 用时 {a.minutes:g} 分钟，摊到 {len(a.episodes)} 条")


def cmd_start(a) -> None:
    ep = Path(a.episode)
    record = load(ep)
    record.setdefault("stages", []).append({"step": a.step, "scene": a.scene, "startedAt": stamp(a.at)})
    save(ep, record)
    print(f"第 {a.step} 步开始（{a.scene}）")


def cmd_end(a) -> None:
    ep = Path(a.episode)
    record = load(ep)
    open_stages = [s for s in record.get("stages", []) if s["step"] == a.step and "endedAt" not in s]
    if not open_stages:
        raise Fail(f"第 {a.step} 步还没有开始（或已经结束），先跑 start")
    open_stages[-1]["endedAt"] = stamp(a.at)
    save(ep, record)
    print(f"第 {a.step} 步结束")


def cmd_rework(a) -> None:
    ep = Path(a.episode)
    record = load(ep)
    reworks = record.setdefault("reworks", [])
    reworks.append({"at": stamp(a.at), "gate": a.gate, "reason": a.reason})
    save(ep, record)
    same_gate = sum(1 for r in reworks if r["gate"] == a.gate)
    print(f"已记一次退回（{a.gate} 第 {same_gate} 轮；这条合计 {len(reworks)} 轮）")
    if same_gate > 2:
        print("同一道门槛已退回超过 2 轮：不再退，停下交 Bot。")


def cmd_editor(a) -> None:
    ep = Path(a.episode)
    record = load(ep)
    record.setdefault("editorInterventions", []).append({"at": stamp(a.at), "reason": a.reason, "minutes": a.minutes})
    save(ep, record)
    print(f"已记一次主编介入：{a.reason}（{a.minutes:g} 分钟）")


def commit_time(ep: Path, name: str) -> str:
    try:
        out = subprocess.run(["git", "-C", str(ep), "log", "-1", "--format=%cI", "--", name],
                             capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        out = ""
    if not out:
        raise Fail(f"读不到 {name} 的提交时间：先提交定稿，或用 --at 写明时间")
    return out


def cmd_mark(a) -> None:
    ep = Path(a.episode)
    record = load(ep)
    marks = record.setdefault("marks", {})
    key = MARKS[a.what]
    at = stamp(a.at) if a.at or a.what != "script-final" else stamp(commit_time(ep, a.file))
    if a.what == "notified":
        marks.setdefault(key, []).append(at)
    elif a.what in ("script-final", "registered") and key in marks and not a.replace:
        print(f"{a.what} 已经记过（{marks[key]}），保留第一次的时间；确实要改加 --replace")
        return
    else:
        marks[key] = at
    save(ep, record)
    print(f"已记 {a.what}：{at}")


# ---------- 汇总 ----------

def find_episodes(paths: list[str]) -> list[Path]:
    found: list[Path] = []
    for p in map(Path, paths):
        if (p / RECORD).is_file():
            found.append(p)
        elif p.is_dir():
            found.extend(sorted(d for d in p.iterdir() if (d / RECORD).is_file()))
        else:
            raise Fail(f"目录不存在：{p}")
    if not found:
        raise Fail("没有找到计时记录（timing.json）")
    return found


def read_reviews(ep: Path) -> list[dict]:
    reviews = []
    for f in sorted((ep / "reviews").glob("review-*.json")):
        r = json.loads(f.read_text(encoding="utf-8"))
        if "verdict" in r and "submittedAt" in r:
            reviews.append(r)
    return sorted(reviews, key=lambda r: parse_time(r["submittedAt"]))


def measure(ep: Path, record: dict, same_week: int) -> dict:
    marks = record.get("marks", {})
    reviews = read_reviews(ep)
    notified = sorted(parse_time(t) for t in marks.get("notifiedAt", []))

    # M1：确认点 2 每份验收记录的「提交 − 第一次打开」，加确认点 1 分摊
    cp2, estimated, missing = 0.0, False, False
    for r in reviews:
        submitted = parse_time(r["submittedAt"])
        if r.get("openedAt"):
            cp2 += (submitted - parse_time(r["openedAt"])).total_seconds() / 60
            continue
        earlier = [t for t in notified if t <= submitted]
        if earlier:
            cp2 += (submitted - earlier[-1]).total_seconds() / 60
            estimated = True
        else:
            missing = True
    cp1 = record.get("checkpoint1")
    share = cp1["minutes"] / (cp1.get("episodes") or same_week) if cp1 else None
    m1 = None if not reviews or missing or share is None else cp2 + share

    start, end = marks.get("scriptFinalAt"), marks.get("registeredAt")
    m3 = (parse_time(end) - parse_time(start)).total_seconds() / 3600 if start and end else None

    return {
        "name": record.get("episode") or ep.resolve().name,
        "week": record.get("week", "未填周"),
        "phase": record.get("phase", 2),
        "m1": m1, "cp2": cp2, "share": share, "m1_estimated": estimated,
        "m1_why": "缺确认点 1 用时" if share is None else "有验收记录读不到打开时间，也没有通知时间" if missing else "还没有验收记录",
        "interventions": record.get("editorInterventions", []),
        "m3": m3,
        "m4": reviews[0]["verdict"] == "approved" if reviews else None,
        "reworks": record.get("reworks", []),
    }


def verdict(ok: bool | None) -> str:
    return "待定" if ok is None else "合格" if ok else "不合格"


def passed(m: dict) -> dict:
    return {
        "m1": None if m["m1"] is None else m["m1"] <= M1_MAX_MINUTES,
        "m2": len(m["interventions"]) == 0,
        "m3": None if m["m3"] is None else m["m3"] <= M3_MAX_HOURS,
        "m5": len(m["reworks"]) <= M5_MAX_ROUNDS,
    }


def short(at: str) -> str:
    return parse_time(at).strftime("%m-%d %H:%M")


def print_episode(m: dict) -> None:
    ok = passed(m)
    print(f"{m['name']}  {m['week']}  {PHASE_NAMES.get(m['phase'], m['phase'])}")
    if m["m1"] is None:
        print(f"  M1 主编用时      待定（{m['m1_why']}）")
    else:
        note = "；没读到打开时间的按「通知到提交」算，是上限估计" if m["m1_estimated"] else ""
        print(f"  M1 主编用时      {m['m1']:.1f} 分钟  {verdict(ok['m1'])}（≤ {M1_MAX_MINUTES}）"
              f"  确认点 2 {m['cp2']:.1f} + 确认点 1 分摊 {m['share']:.1f}{note}")
    print(f"  M2 人工介入      {len(m['interventions'])} 次  {verdict(ok['m2'])}（0 次）")
    for i in m["interventions"]:
        print(f"       {short(i['at'])}  {i['reason']}（{i.get('minutes', 0):g} 分钟）")
    if m["m3"] is None:
        print("  M3 定稿到成片    待定（缺定稿时间或登记时间）")
    else:
        print(f"  M3 定稿到成片    {m['m3']:.1f} 小时  {verdict(ok['m3'])}（≤ {M3_MAX_HOURS}）")
    m4 = "待定（还没有验收记录）" if m["m4"] is None else "是" if m["m4"] else "否（第一份结论是需返修）"
    print(f"  M4 一次通过      {m4}")
    print(f"  M5 内部返工      {len(m['reworks'])} 轮  {verdict(ok['m5'])}（≤ {M5_MAX_ROUNDS}）")
    for r in m["reworks"]:
        print(f"       {short(r['at'])}  {r['gate']}：{r['reason']}")


def count(items: list[dict], key: str) -> str:
    done = [passed(m)[key] for m in items if passed(m)[key] is not None]
    return f"{sum(done)}/{len(done)}"


def first_pass(items: list[dict]) -> tuple[int, int]:
    judged = [m["m4"] for m in items if m["m4"] is not None]
    return sum(judged), len(judged)


def cmd_report(a) -> None:
    loaded = [(ep, load(ep)) for ep in find_episodes(a.paths)]
    per_week: dict[str, int] = {}
    for _, record in loaded:
        per_week[record.get("week", "未填周")] = per_week.get(record.get("week", "未填周"), 0) + 1
    items = [measure(ep, record, per_week[record.get("week", "未填周")]) for ep, record in loaded]

    print(f"快轨计时汇总（{len(items)} 条）")
    print()
    for m in items:
        print_episode(m)
        print()

    print("每周汇总")
    for week in sorted(per_week):
        group = [m for m in items if m["week"] == week]
        m1 = [m["m1"] for m in group if m["m1"] is not None]
        m3 = [m["m3"] for m in group if m["m3"] is not None]
        ok4, n4 = first_pass(group)
        parts = [
            f"{len(group)} 条",
            f"M1 合格 {count(group, 'm1')}" + (f"（平均 {sum(m1) / len(m1):.1f} 分钟）" if m1 else ""),
            f"M2 合计 {sum(len(m['interventions']) for m in group)} 次",
            f"M3 合格 {count(group, 'm3')}" + (f"（最长 {max(m3):.1f} 小时）" if m3 else ""),
            f"M4 一次通过 {ok4}/{n4}",
            f"M5 合格 {count(group, 'm5')}（最多 {max(len(m['reworks']) for m in group)} 轮）",
        ]
        print(f"{week}  " + "  ".join(parts))
    print()

    print("M4 一次通过率")
    for phase in sorted({m["phase"] for m in items}):
        ok4, n4 = first_pass([m for m in items if m["phase"] == phase])
        if phase == 1:
            line, result = "3 条里至少 2 条", "合格" if ok4 >= 2 else "不合格" if n4 - ok4 >= 2 else "待定"
        else:
            line, result = "不低于 80%", "待定" if n4 == 0 else "合格" if ok4 / n4 >= 0.8 else "不合格"
        rate = f"，{ok4 / n4:.0%}" if n4 else ""
        print(f"{PHASE_NAMES.get(phase, phase)}：一次通过 {ok4}/{n4} 条{rate}（合格线：{line}）→ {result}")


# ---------- 命令行 ----------

def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="快轨计时：记每一步的时间，算 M1–M5")
    sub = parser.add_subparsers(dest="command", required=True)

    def add(name: str, func, help_: str, episode: bool = True, at: bool = True):
        p = sub.add_parser(name, help=help_)
        p.set_defaults(func=func)
        if episode:
            p.add_argument("episode", help="期目录")
        if at:
            p.add_argument("--at", help="时间（带时区的 ISO 格式）；不写就是现在")
        return p

    p = add("init", cmd_init, "建计时记录", at=False)
    p.add_argument("--week", required=True, help="圈这个题的那一周，如 2026-W51")
    p.add_argument("--phase", type=int, choices=(1, 2), required=True, help="第几阶段")

    p = add("cp1", cmd_cp1, "记确认点 1 用时，摊到本周各条", episode=False, at=False)
    p.add_argument("--week", required=True)
    p.add_argument("--minutes", type=float, required=True, help="主编这次用了几分钟")
    p.add_argument("episodes", nargs="+", help="本周各条的期目录")

    p = add("start", cmd_start, "一步开始")
    p.add_argument("--step", required=True, help="步骤编号，如 04、05b")
    p.add_argument("--scene", required=True, help="执行场景，如 Y2")

    p = add("end", cmd_end, "一步结束")
    p.add_argument("--step", required=True)

    p = add("rework", cmd_rework, "记一次 Y6 退回")
    p.add_argument("--gate", required=True, choices=("稿件核对", "成片检查"))
    p.add_argument("--reason", required=True)

    p = add("editor", cmd_editor, "记一次两个确认点之外的主编介入")
    p.add_argument("--reason", required=True)
    p.add_argument("--minutes", type=float, required=True)

    p = add("mark", cmd_mark, "记关键时刻")
    p.add_argument("what", choices=sorted(MARKS))
    p.add_argument("--file", default="英文配音稿.txt", help="script-final 不写 --at 时，读这个文件最近一次提交的时间")
    p.add_argument("--replace", action="store_true", help="覆盖已记的定稿或登记时间")

    p = add("report", cmd_report, "打印每条的 M1–M5 和每周汇总", episode=False, at=False)
    p.add_argument("paths", nargs="+", help="期目录，或放着各期目录的 episodes 目录")

    args = parser.parse_args(argv)
    try:
        args.func(args)
    except Fail as e:
        print(f"错误：{e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
