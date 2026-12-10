"""用票锁保护任务生命周期，用槽锁保证整片串行。"""
import argparse
from contextlib import contextmanager
import fcntl
import json
import os
from pathlib import Path
import re
import select
import shlex
import signal
import subprocess
import sys
import time

from processes import process_table, renders, workspace
from workroot import require_disk

DEFAULT_DIR = Path("/Volumes/MySSD/80-Runtime/render-queue")
POLL_SECONDS = 5
TERMINAL = {"完成", "失败", "中断", "已重提"}
SIGNALS = (signal.SIGINT, signal.SIGTERM, signal.SIGHUP)


def try_lock(handle):
    try:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return False
    return True


def write_json(path, data):
    # 调用者持有登记锁，替换后读者才能看到完整记录。
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(data, ensure_ascii=False) + "\n")
    temporary.replace(path)


class Queue:
    def __init__(self):
        self.root = require_disk(os.environ.get("RENDER_QUEUE_DIR") or DEFAULT_DIR).resolve()
        require_disk(self.root)
        if not self.root.parent.is_dir():
            raise ValueError(f"状态目录的上级不存在：{self.root.parent}")
        self.tickets = self.root / "tickets"
        self.lights = self.root / "light"
        self.preparing = self.root / "preparing"
        self.current = self.root / "current.json"
        self.journal = self.root / "journal.jsonl"
        for directory in (self.tickets, self.lights, self.preparing):
            directory.mkdir(parents=True, exist_ok=True)
        self.fixture = os.environ.get("RENDER_QUEUE_PS_FIXTURE")
        if self.fixture and self.root == DEFAULT_DIR.resolve():
            print("警告：真实状态目录忽略 RENDER_QUEUE_PS_FIXTURE", file=sys.stderr)
            self.fixture = None
        self.threshold = int(os.environ.get("RENDER_QUEUE_HEAVY_FRAMES", "1800"))
        self.concurrency = int(os.environ.get("RAYCHUI_RENDER_CONCURRENCY", "8"))
        if self.concurrency < 1 or self.threshold < 0:
            raise ValueError("并发数必须为正，帧数门槛必须为非负整数")

    @contextmanager
    def transaction(self):
        with (self.root / "registry.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            yield

    def events(self):
        if not self.journal.exists():
            return []
        return [json.loads(line) for line in self.journal.read_text().splitlines() if line]

    def record(self, event, **fields):
        with self.journal.open("a") as journal:
            journal.write(json.dumps({"event": event, "time": time.time(), **fields}, ensure_ascii=False) + "\n")

    def snapshot(self):
        live = []
        for path in self.tickets.glob("*.json"):
            with path.open() as ticket_lock:
                if try_lock(ticket_lock):
                    path.unlink()
                else:
                    live.append(json.load(ticket_lock))
        events = self.events()
        bumps = {event["id"]: index for index, event in enumerate(events, 1) if event["event"] == "提到队首"}
        live.sort(key=lambda ticket: (-bumps.get(ticket["id"], 0), ticket["registered"], ticket["id"]))
        live_ids = {ticket["id"] for ticket in live}
        current = json.loads(self.current.read_text()) if self.current.exists() else None
        if current and current["id"] not in live_ids:
            self.current.unlink()
            current = None

        closed = {event.get("id") for event in events if event["event"] in TERMINAL}
        for event in events:
            if event["event"] == "登记" and event["id"] not in live_ids | closed:
                self.record("中断", id=event["id"])
        return current, live

    @staticmethod
    def markers(directory, rows):
        """申请者进程还在的标记；进程没了的顺手删掉。"""
        found = []
        for path in directory.glob("*.json"):
            marker = json.loads(path.read_text())
            if marker["requester"] in rows:
                found.append(marker)
            else:
                path.unlink()
        return found

    def mark(self, directory, requester, **fields):
        with self.transaction():
            write_json(directory / f"{requester}.json", {"requester": requester, **fields})

    def scan(self, current, live):
        rows = process_table(self.fixture)
        lights = {marker["requester"] for marker in self.markers(self.lights, rows)}
        preparing = {marker["requester"] for marker in self.markers(self.preparing, rows)}
        inside, outside = renders(rows, live, lights, preparing, current, self.threshold, self.fixture)
        if outside:
            seen = {(event["pid"], event["start"]) for event in self.events() if event["event"] == "队列外渲染"}
            for row in outside:
                if (row["pid"], row["start"]) not in seen:
                    self.record("队列外渲染", **row)
        return inside, outside

    def status(self):
        with self.transaction():
            current, live = self.snapshot()
            _, outside = self.scan(current, live)
            events = self.events()
            queued = {ticket["requester"] for ticket in live}
            preparing = [marker for marker in self.markers(self.preparing, process_table(self.fixture))
                         if marker["requester"] not in queued]
        now = time.time()
        if current:
            age = now - current["started"]
            current.update(seconds=age, stalled=now - current["progress_at"] >= 600, timeout=age > 2700)
        registrations = {event["id"]: event for event in events if event["event"] == "登记"}
        recovered = {event.get("id") for event in events if event["event"] == "已重提"}
        interrupted = [
            {**registrations[event["id"]], **event, "status": "中断"}
            for event in events if event["event"] == "中断" and event["id"] not in recovered
        ]
        recent = [
            {**registrations[event["id"]], **event}
            for event in events if event["event"] == "完成"
        ][-5:][::-1]
        return {
            "current": current,
            "waiting": [
                {**ticket, "seconds": now - ticket["registered"]}
                for ticket in live if not current or ticket["id"] != current["id"]
            ],
            "preparing": preparing, "outside": outside, "interrupted": interrupted, "recent": recent,
        }

    def submit(self, command, cwd, label, out, hold=False, inherited=None, retry_id=None):
        requester = os.getppid() if hold else os.getpid()
        cwd = str(Path(cwd).resolve())
        out = str((Path(cwd) / out).resolve()) if out else None
        with self.transaction():
            current, live = self.snapshot()
            nested = inherited and current and inherited == current["id"]
            if not nested:
                for ticket in live:
                    if out and out == ticket["out"]:
                        print(f"输出已在排队：{ticket['id']}，工作区 {ticket['workspace']}", file=sys.stderr)
                        return 3
                registered = time.time()
                ticket_id = f"{int(registered * 1000)}-{os.getpid()}"
                episode = next(
                    (match[1] for arg in command if (match := re.search(r"(?:^|/)episodes/([^/]+)", arg))),
                    label or "未命名",
                )
                ticket = {
                    "id": ticket_id, "registered": registered, "requester": requester,
                    "command": command, "cwd": cwd, "out": out, "label": label,
                    "episode": episode, "workspace": workspace(cwd, label or "未知"),
                }
                path = self.tickets / f"{ticket_id}.json"
                ticket_lock = path.open("x+")
                fcntl.flock(ticket_lock, fcntl.LOCK_EX)
                json.dump(ticket, ticket_lock, ensure_ascii=False)
                ticket_lock.flush()
                self.record("登记", **ticket)
                if retry_id:
                    self.record("已重提", id=retry_id, replacement=ticket_id)
        if nested:
            if hold:
                print(f"GRANTED {inherited} {current['concurrency']}", flush=True)
                self.hold(inherited)  # 结果由外层的 run 记
                return 0
            return run_command(command, cwd, inherited)

        with ticket_lock, (self.root / "slot.lock").open("a") as slot:
            try:
                self.wait(ticket, slot, hold)
                if hold:
                    print(f"GRANTED {ticket_id} {self.concurrency}", flush=True)
                    code = self.hold(ticket_id)
                else:
                    code = run_command(command, cwd, ticket_id)
            except HoldClosed:
                return 0
            else:
                with self.transaction():
                    if code is None:
                        self.record("中断", id=ticket_id)
                    else:
                        self.record("完成" if code == 0 else "失败", id=ticket_id,
                                    seconds=time.time() - ticket["started"], code=code)
                    self.current.unlink()
                    path.unlink()
                return 0 if hold else code

    def wait(self, ticket, slot, hold):
        next_notice = 0
        while True:
            with self.transaction():
                current, live = self.snapshot()
                ahead = next(index for index, entry in enumerate(live) if entry["id"] == ticket["id"])
                # 在渲票不参加排序，bump 的第一张仍要等槽锁。
                if current:
                    waiting = [entry for entry in live if entry["id"] != current["id"]]
                    ahead = 1 + next(index for index, entry in enumerate(waiting) if entry["id"] == ticket["id"])
                if ahead == 0 and try_lock(slot):
                    _, outside = self.scan(current, live)
                    if not outside:
                        started = time.time()
                        ticket.update(started=started, progress=0, progress_at=started,
                                      concurrency=self.concurrency)
                        write_json(self.current, ticket)
                        self.record("开渲", id=ticket["id"])
                        return
                    fcntl.flock(slot, fcntl.LOCK_UN)
                now = time.monotonic()
                if now >= next_notice:
                    print(f"排队中，前面 {ahead} 条", file=sys.stderr, flush=True)
                    next_notice = now + 60
            if hold:
                self.wait_for_input_close()
            else:
                time.sleep(POLL_SECONDS)

    @staticmethod
    def wait_for_input_close():
        # GRANTED 前调用方不发送进度，但可能退出并关闭管道。
        deadline = time.monotonic() + POLL_SECONDS
        remaining = POLL_SECONDS
        while remaining > 0:
            readable, _, _ = select.select([sys.stdin], [], [], remaining)
            if not readable:
                return
            if not os.read(sys.stdin.fileno(), 4096):
                raise HoldClosed()
            remaining = deadline - time.monotonic()

    def hold(self, ticket_id):
        """读调用方的进度，直到它关掉管道；返回它回报的退出码，没回报（崩了、被杀）返回 None。"""
        code = None
        for line in sys.stdin:
            fields = line.split()
            if fields == ["done"]:
                code = 0
            elif len(fields) == 2 and fields[0] == "failed" and fields[1].isdigit():
                code = int(fields[1])
            if len(fields) != 2 or fields[0] != "progress":
                continue
            try:
                progress = float(fields[1].rstrip("%"))
            except ValueError:
                continue
            if not 0 <= progress <= 100:
                continue
            with self.transaction():
                current, _ = self.snapshot()
                if current and current["id"] == ticket_id and progress != current["progress"]:
                    current.update(progress=progress, progress_at=time.time())
                    write_json(self.current, current)
        return code

    def bump(self, ticket_id):
        with self.transaction():
            current, live = self.snapshot()
            if current and current["id"] == ticket_id:
                raise ValueError(f"{ticket_id} 已在渲染")
            if not any(ticket["id"] == ticket_id for ticket in live):
                raise ValueError(f"找不到等待票 {ticket_id}")
            # 不能替换票文件，否则原主人握着的是旧 inode 的锁。
            self.record("提到队首", id=ticket_id)
        print(f"已提到队首：{ticket_id}")
        return 0


class HoldClosed(Exception):
    pass


class QueueSignal(BaseException):
    def __init__(self, signum):
        self.signum = signum


def stop(signum, _frame):
    raise QueueSignal(signum)


def run_command(command, cwd, ticket_id):
    child = None

    def forward(signum, _frame):
        if child is None:
            raise QueueSignal(signum)
        if child.poll() is None:
            child.send_signal(signum)

    for signum in SIGNALS:
        signal.signal(signum, forward)
    try:
        try:
            child = subprocess.Popen(command, cwd=cwd, env={**os.environ, "RENDER_QUEUE_TICKET": ticket_id})
        except FileNotFoundError as error:
            print(f"命令无法启动：{error}", file=sys.stderr)
            return 127
        except OSError as error:
            print(f"命令无法启动：{error}", file=sys.stderr)
            return 126
        code = child.wait()
        return code if code >= 0 else 128 - code
    finally:
        for signum in SIGNALS:
            signal.signal(signum, stop)


def show_status(status):
    current = status["current"]
    print("整片渲染队列")
    if current:
        flags = (" ｜疑似卡死" if current["stalled"] else "") + (" ｜超时" if current["timeout"] else "")
        print(f"在渲：{current['episode']} ｜{current['workspace']} ｜{current['progress']:g}%"
              f" ｜已渲 {current['seconds']:.0f} 秒 ｜并发 {current['concurrency']}{flags}")
    else:
        print("在渲：无")
    print("排队：" if status["waiting"] else "排队：无")
    for position, ticket in enumerate(status["waiting"], 1):
        print(f"  {position}. {ticket['id']} ｜{ticket['episode']} ｜{ticket['workspace']}"
              f" ｜等了 {ticket['seconds']:.0f} 秒")
    for marker in status["preparing"]:
        print(f"准备中（还没排队）：{marker['label']} ｜{marker['workspace']}")
    print("队列外渲染：" if status["outside"] else "队列外渲染：无")
    for row in status["outside"]:
        print(f"  {row['pid']} ｜{row['workspace']}")
    print("中断：" if status["interrupted"] else "中断：无")
    for entry in status["interrupted"]:
        print(f"  {entry['id']} ｜{entry.get('episode', '')}")
    print("最近完成：" if status["recent"] else "最近完成：无")
    for entry in status["recent"]:
        print(f"  {entry['id']} ｜{entry.get('episode', '')} ｜{entry['seconds']:.1f} 秒")


def audit(queue):
    with queue.transaction():
        current, live = queue.snapshot()
        inside, outside = queue.scan(current, live)
    if current and not inside:
        inside = [{"pid": current["requester"], "workspace": current["workspace"]}]
    print(f"整片任务：队列内 {len(inside)}，队列外 {len(outside)}")
    for label, rows in (("队列内", inside), ("队列外", outside)):
        for row in rows:
            print(f"  {label} {row['pid']} ｜{row['workspace']}")
    root = Path(__file__).resolve().parents[2]
    if root.parent.name == "worktrees":
        project = root.parent.parent
    else:
        project = root.parent
    for path in sorted([project / "YT-studio", *(project / "worktrees").glob("*")]):
        if not path.is_dir():
            continue
        source = path / "channels/raychui/stage/scripts/lib/render-episode.ts"
        ready = source.is_file() and "render-queue" in source.read_text()
        print(f"  {path.name} ｜{'已带排队' if ready else '未带排队'}")
    return int(bool(outside))


def rerun(queue, args):
    with queue.transaction():
        queue.snapshot()
        events = queue.events()
    entries = [event for event in events if event["event"] == "登记"]
    if args.action == "rerun" and args.interrupted:
        interrupted = {event["id"] for event in events if event["event"] == "中断"}
        retried = {event["id"] for event in events if event["event"] == "已重提"}
        ids = [entry["id"] for entry in entries if entry["id"] in interrupted - retried]
        if not ids:
            print("没有待恢复的任务")
            return 0
        logs = queue.root / "logs"
        logs.mkdir(exist_ok=True)
        with (logs / f"rerun-{time.time_ns()}.log").open("x") as log:
            subprocess.Popen([sys.argv[0], "_resume", *ids], stdin=subprocess.DEVNULL,
                             stdout=log, stderr=log, start_new_session=True)
            print(f"后台恢复 {len(ids)} 条，日志 {log.name}")
        return 0
    ids = args.ids if args.action == "_resume" else [args.id]
    result = 0
    for ticket_id in ids:
        entry = next((entry for entry in entries if entry["id"] == ticket_id), None)
        if entry is None:
            raise ValueError(f"找不到登记记录 {ticket_id}")
        code = queue.submit(entry["command"], entry["cwd"], entry.get("label"), entry.get("out"),
                            retry_id=ticket_id)
        result = result or code
    return result


def main():
    parser = argparse.ArgumentParser(description="本机整片渲染排队")
    actions = parser.add_subparsers(dest="action", required=True)
    run = actions.add_parser("run", help="排队后执行命令")
    run.add_argument("--label")
    run.add_argument("--out")
    run.add_argument("command", nargs=argparse.REMAINDER)
    prepare = actions.add_parser("prepare", help="渲染进程一启动就登记「准备中」，不占位置")
    for flag in ("label", "cwd"):
        prepare.add_argument(f"--{flag}", required=True)
    stalled = actions.add_parser("stalled", help="开渲前的停帧探针没通过，记进日志")
    for flag in ("out", "verdict", "cwd"):
        stalled.add_argument(f"--{flag}", required=True)
    stalled.add_argument("--frames", type=int, required=True)
    hold = actions.add_parser("hold", help="申请并持有渲染位置")
    for flag in ("label", "out", "cwd", "cmd"):
        hold.add_argument(f"--{flag}", required=True)
    hold.add_argument("--frames", type=int, required=True)
    actions.add_parser("status", help="查看状态").add_argument("--json", action="store_true")
    actions.add_parser("audit", help="检查整片进程和工作区")
    actions.add_parser("bump", help="将等待票提到最前").add_argument("id")
    retry = actions.add_parser("rerun", help="重新提交任务")
    choice = retry.add_mutually_exclusive_group(required=True)
    choice.add_argument("id", nargs="?")
    choice.add_argument("--interrupted", action="store_true")
    actions.add_parser("_resume").add_argument("ids", nargs="+")
    args = parser.parse_args()
    for signum in SIGNALS:
        signal.signal(signum, stop)
    try:
        queue = Queue()
        if args.action == "run":
            if len(args.command) < 2 or args.command[0] != "--":
                parser.error("run 需要 -- 后接命令")
            return queue.submit(args.command[1:], os.getcwd(), args.label, args.out,
                                inherited=os.environ.get("RENDER_QUEUE_TICKET"))
        if args.action == "prepare":
            queue.mark(queue.preparing, os.getppid(), label=args.label, workspace=workspace(args.cwd, args.label))
            return 0
        if args.action == "stalled":
            with queue.transaction():
                queue.record("停帧", out=args.out, verdict=args.verdict, frames=args.frames,
                             workspace=workspace(args.cwd, "未知"))
            return 0
        if args.action == "hold":
            if args.frames < 0:
                parser.error("--frames 必须为非负整数")
            if args.frames <= queue.threshold:
                requester = os.getppid()
                queue.mark(queue.lights, requester, frames=args.frames, command=args.cmd,
                           workspace=workspace(args.cwd, args.label))
                print("LIGHT", flush=True)
                return 0
            command = shlex.split(args.cmd)
            if not command:
                parser.error("--cmd 需要原命令")
            return queue.submit(command, args.cwd, args.label, args.out, hold=True,
                                inherited=os.environ.get("RENDER_QUEUE_TICKET"))
        if args.action == "status":
            status = queue.status()
            if args.json:
                print(json.dumps(status, ensure_ascii=False))
            else:
                show_status(status)
            return 0
        if args.action == "audit":
            return audit(queue)
        if args.action == "bump":
            return queue.bump(args.id)
        return rerun(queue, args)
    except QueueSignal as error:
        return 128 + error.signum
