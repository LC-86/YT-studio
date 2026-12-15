"""用进程树识别有队列托管、短渲染和队列外渲染。"""
import json
import os
import re
import shlex
import subprocess
from pathlib import Path

ENTRY = re.compile(r"(?:^|/)scripts/(?:render|previz)\.ts$")
SHORTS = re.compile(r"(?:^|/)scripts/short\.ts$")
REMOTION = re.compile(r"(?:^|/)remotion(?:\.js)?$")


def frame_count(value):
    if re.fullmatch(r"\d+", value):
        return 1
    match = re.fullmatch(r"(\d+)-(\d+)", value)
    if match:
        start, end = map(int, match.groups())
        if end >= start:
            return end - start + 1
    return None


def render_kind(args, threshold):
    pairs = list(zip(args, args[1:]))
    if not (
        any(ENTRY.search(arg) for arg in args)
        or any(SHORTS.search(arg) and following == "make" for arg, following in pairs)
        or any(REMOTION.search(arg) and following == "render" for arg, following in pairs)
    ):
        return None
    frames = next((following for arg, following in pairs if arg == "--frames"), None)
    frames = next((arg.split("=", 1)[1] for arg in args if arg.startswith("--frames=")), frames)
    count = frame_count(frames) if frames is not None else None
    return "短" if count is not None and count <= threshold else "整片"


def browser_main(args):
    if not args or any(arg.startswith("--type=") for arg in args):
        return False
    executable = args[0]
    name = Path(executable).name.lower()
    if "/node_modules/.remotion/" in executable and ("chrome" in name or "chromium" in name):
        return True
    if "/remotion-browser/" in executable and name in ("chrome-headless-shell", "chrome-headless-shell.exe"):
        return True
    configured = os.environ.get("REMOTION_BROWSER_EXECUTABLE", "").strip()
    return bool(configured) and os.path.realpath(executable) == os.path.realpath(configured)


def workspace(cwd, fallback=""):
    if cwd:
        parts = Path(cwd).parts
        if "worktrees" in parts and parts.index("worktrees") + 1 < len(parts):
            return parts[parts.index("worktrees") + 1]
        if "YT-studio" in parts:
            return "YT-studio"
    return fallback


def elapsed(value):
    days, separator, clock = value.partition("-")
    seconds = int(days) * 86400 if separator else 0
    for index, part in enumerate(reversed((clock if separator else days).split(":"))):
        seconds += int(part) * 60 ** index
    return seconds


def process_table(fixture):
    if fixture:
        return {row["pid"]: row for row in json.loads(Path(fixture).read_text())}
    output = subprocess.check_output(
        ["ps", "-axww", "-o", "pid=,ppid=,lstart=,etime=,args="], text=True, errors="replace",
    )
    rows = {}
    for line in output.splitlines():
        fields = line.split(None, 8)
        if len(fields) != 9:
            continue
        pid, parent = map(int, fields[:2])
        rows[pid] = {
            "pid": pid, "parent": parent, "start": " ".join(fields[2:7]),
            "age": elapsed(fields[7]), "command": fields[8],
        }
    return rows


def process_cwds(pids):
    if not pids:
        return {}
    result = subprocess.run(
        ["lsof", "-a", "-d", "cwd", "-p", ",".join(map(str, pids)), "-Fn"],
        capture_output=True, text=True, check=False,
    )
    paths = {}
    for line in result.stdout.splitlines():
        if line.startswith("p"):
            pid = int(line[1:])
        elif line.startswith("n"):
            paths[pid] = line[1:]
    return paths


def renders(rows, tickets, lights, preparing, current, threshold, fixture):
    managed = {ticket["requester"] for ticket in tickets}
    running = {current["requester"]} if current else set()
    kinds = {}
    browsers = set()
    tsx_wrappers = set()
    for pid, row in rows.items():
        try:
            args = shlex.split(row["command"])
        except ValueError:
            args = row["command"].split()
        # run 的命令行复述子命令。只有子命令实际启动后才应计入。
        queue_command = any(Path(arg).name == "render-queue" for arg in args[:3])
        if not queue_command:
            kinds[pid] = render_kind(args, threshold)
            if any(arg.endswith("/.bin/tsx") for arg in args[:2]):
                tsx_wrappers.add(pid)
            if row["age"] >= 180 and browser_main(args):
                browsers.add(pid)

    for row in rows.values():
        parent = row["parent"]
        if parent in tsx_wrappers and kinds.get(row["pid"]) == kinds.get(parent):
            kinds[parent] = None

    # 申请者的祖先只是启动它的外壳（npm exec、sh -c），命令行复述了渲染脚本，实际在等申请者。
    for pid in managed | preparing:
        seen = set()
        while pid in rows and pid not in seen:
            seen.add(pid)
            pid = rows[pid]["parent"]
            if pid not in managed | preparing:
                kinds[pid] = None

    inside, outside = [], []
    for pid, row in rows.items():
        is_render = kinds.get(pid) == "整片"
        if not is_render and pid not in browsers:
            continue
        chain = {pid}
        parent = row["parent"]
        while parent in rows and parent not in chain:
            chain.add(parent)
            parent = rows[parent]["parent"]
        ancestors = chain - {pid}
        if any(kinds.get(ancestor) == "整片" for ancestor in ancestors):
            continue  # 同一条命令可能经过 tsx 包装后出现在多个进程里。
        if pid in browsers and chain & (lights | {p for p in chain if kinds.get(p) == "短"}):
            continue
        if chain & lights:
            continue
        if chain & running:
            inside.append(row)
        elif not chain & (managed | preparing):
            outside.append(row)

    cwd_map = {} if fixture else process_cwds([row["pid"] for row in inside + outside])
    for row in inside + outside:
        row["cwd"] = row.get("cwd") or cwd_map.get(row["pid"])
        row["workspace"] = workspace(row["cwd"], "未知")
    return inside, outside
