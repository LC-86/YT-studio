"""在临时状态目录里通过命令行验收，所有子命令都是假任务。"""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import select
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
CLI = str(HERE / "render-queue")
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "workdir"))
from workroot import work_root
from processes import browser_main


class QueueTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="render-queue-test-", dir=work_root())
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name)
        self.root = self.path / "state"
        self.fixture = self.path / "ps.json"
        self.processes([])
        self.env = {
            **os.environ, "RENDER_QUEUE_DIR": str(self.root),
            "RENDER_QUEUE_PS_FIXTURE": str(self.fixture), "RENDER_QUEUE_HEAVY_FRAMES": "1800",
            "RAYCHUI_RENDER_CONCURRENCY": "8", "RENDER_QUEUE_NO_CAFFEINATE": "1",
        }
        self.env.pop("RENDER_QUEUE_TICKET", None)

    def test_渲染浏览器只认主进程(self):
        old = "/project/node_modules/.remotion/chrome-headless-shell/mac/chrome-headless-shell"
        fixed = "/Volumes/MySSD/80-Runtime/dev-cache/remotion-browser/chrome-headless-shell/v3/mac-arm64/chrome-headless-shell"
        with patch.dict(os.environ):
            os.environ.pop("REMOTION_BROWSER_EXECUTABLE", None)
            self.assertTrue(browser_main([old]))
            self.assertTrue(browser_main([fixed]))
            os.environ["REMOTION_BROWSER_EXECUTABLE"] = str(self.path / "other")
            self.assertTrue(browser_main([fixed]))
            self.assertFalse(browser_main([fixed, "--type=renderer"]))
            self.assertFalse(browser_main(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"]))
            self.assertFalse(browser_main(["/other/chrome-headless-shell", fixed]))
            self.assertFalse(browser_main(["/cache/remotion-browser/chrome_crashpad_handler"]))
            self.assertFalse(browser_main([]))

    def test_自定义浏览器路径和软链接(self):
        binary = self.path / "custom-browser"
        binary.touch()
        link = self.path / "alias"
        link.symlink_to(binary)
        with patch.dict(os.environ, REMOTION_BROWSER_EXECUTABLE=f"  {link}  "):
            self.assertTrue(browser_main([str(link)]))
            self.assertTrue(browser_main([str(binary)]))
            self.assertFalse(browser_main([str(binary), "--type=gpu-process"]))
            self.assertFalse(browser_main([str(binary) + "-copy"]))

    def test_caffeinate_command(self):
        from queue_tool import render_command
        command = ["render", "a b"]
        with patch("queue_tool.sys.platform", "darwin"), patch.object(Path, "is_file", return_value=True):
            with patch.dict(os.environ, RENDER_QUEUE_NO_CAFFEINATE="0"):
                self.assertEqual(render_command(command), ["/usr/bin/caffeinate", "-dimsu", *command])
            with patch.dict(os.environ, RENDER_QUEUE_NO_CAFFEINATE="1"):
                self.assertEqual(render_command(command), command)

    def processes(self, rows):
        staging = self.fixture.with_suffix(".tmp")
        staging.write_text(json.dumps(rows))
        staging.replace(self.fixture)

    def call(self, *args, check=True, env=None):
        return subprocess.run([CLI, *args], env=env or self.env, cwd=self.path,
                              capture_output=True, text=True, check=check, timeout=12)

    def spawn(self, *args):
        process = subprocess.Popen([CLI, *args], env=self.env, cwd=self.path, stdin=subprocess.PIPE,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        self.addCleanup(self.reap, process)
        return process

    @staticmethod
    def reap(process):
        if process.poll() is None:
            process.terminate()
        process.communicate(timeout=12)

    def status(self):
        return json.loads(self.call("status", "--json").stdout)

    def wait_for(self, condition, timeout=10):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            value = condition()
            if value:
                return value
            time.sleep(0.05)
        self.fail(f"{timeout} 秒内没有出现目标状态")

    def collect(self, process, timeout=10):
        stdout, stderr = process.communicate(timeout=timeout)
        self.assertEqual(process.returncode, 0, (stdout, stderr))
        return stdout, stderr

    def hold(self, frames, label="A"):
        return self.spawn("hold", "--label", label, "--out", label, "--frames", str(frames),
                          "--cwd", str(self.path), "--cmd", "date")

    def test_第二条被挡(self):
        a = self.spawn("run", "--label", "A", "--", "sleep", "3")
        self.wait_for(lambda: self.status()["current"])
        b = self.spawn("run", "--label", "B", "--", "touch", "标记")
        self.wait_for(lambda: self.status()["waiting"])
        self.assertFalse((self.path / "标记").exists())
        self.collect(a)
        _, waiting = self.collect(b)
        self.assertIn("排队中，前面 1 条", waiting)
        self.assertTrue((self.path / "标记").exists())
        print("第二条被挡：A 结束前无标记，结束后 B 写出标记。", flush=True)

    def order(self, bump):
        a = self.hold(1801)
        self.wait_for(lambda: self.status()["current"])
        b = self.spawn("run", "--label", "B", "--", "sh", "-c", "echo B >> order")
        self.wait_for(lambda: self.status()["waiting"])
        c = self.spawn("run", "--label", "C", "--", "sh", "-c", "echo C >> order")
        waiting = self.wait_for(self.two_waiting)
        if bump:
            self.call("bump", waiting[1]["id"])
        self.collect(a, timeout=2)
        self.collect(b, timeout=12)
        self.collect(c, timeout=12)
        return (self.path / "order").read_text().split()

    def two_waiting(self):
        waiting = self.status()["waiting"]
        return waiting if len(waiting) == 2 else None

    def test_先来先到(self):
        order = self.order(False)
        self.assertEqual(order, ["B", "C"])
        print(f"先来先到：{' → '.join(order)}。", flush=True)

    def test_提到最前(self):
        order = self.order(True)
        self.assertEqual(order, ["C", "B"])
        print(f"提到最前：{' → '.join(order)}。", flush=True)

    def test_崩了自动放锁(self):
        a = self.spawn("run", "--label", "A", "--", "sleep", "3")
        active = self.wait_for(lambda: self.status()["current"])
        b = self.spawn("run", "--", "date")
        self.wait_for(lambda: self.status()["waiting"])
        a.kill()  # 只杀测试自己启动的排队工具。
        a.communicate(timeout=10)
        self.assertEqual(a.returncode, -9)
        date, _ = self.collect(b)
        interrupted = self.status()["interrupted"]
        self.assertEqual([(row["id"], row["status"]) for row in interrupted], [(active["id"], "中断")])
        print(f"崩了自动放锁：A 状态中断，B 输出 {date.strip()}。", flush=True)

    def test_重复输出被拒(self):
        a = self.hold(1801)
        active = self.wait_for(lambda: self.status()["current"])
        duplicate = self.call("run", "--out", "./A", "--", "date", check=False)
        self.assertEqual(duplicate.returncode, 3)
        self.assertIn(active["id"], duplicate.stderr)
        self.collect(a)
        print(f"重复输出被拒：退出码 3，{duplicate.stderr.strip()}。", flush=True)

    def test_短的不排并握到对方结束(self):
        a = self.hold(1801)
        active = self.wait_for(lambda: self.status()["current"])
        light = self.call("hold", "--label", "短段", "--out", "短段", "--frames", "1800",
                          "--cwd", str(self.path), "--cmd", "date")
        self.assertEqual(light.stdout, "LIGHT\n")
        b = self.hold(1801, "B")
        self.wait_for(lambda: self.status()["waiting"])
        self.assertIsNone(b.poll())
        self.assertEqual(self.status()["current"]["id"], active["id"])
        granted, _ = self.collect(a, timeout=2)
        self.assertRegex(granted, r"^GRANTED \S+ 8\n$")
        self.wait_for(lambda: (self.status()["current"] or {}).get("label") == "B")
        b.stdin.write("progress 50\n")
        b.stdin.flush()
        self.wait_for(lambda: (self.status()["current"] or {}).get("progress") == 50)
        following, _ = self.collect(b, timeout=2)
        self.assertRegex(following, r"^GRANTED \S+ 8\n$")
        print(f"短的不排、握到对方结束：LIGHT；关 A 输入后 2 秒内退出，B {following.strip()}，进度 50%。", flush=True)

    def test_已在队里不重复排(self):
        result = self.call("run", "--", CLI, "run", "--", "date")
        self.assertTrue(result.stdout.strip())
        self.assertEqual(len(self.status()["recent"]), 1)
        print(f"已在队里不重复排：{result.stdout.strip()}。", flush=True)

    def test_外部渲染挡住放行(self):
        fake = subprocess.Popen(["sleep", "30"])
        self.addCleanup(self.reap, fake)
        self.processes([{
            "pid": fake.pid, "parent": os.getpid(), "start": "假进程", "age": 1,
            "command": "node scripts/render.ts --data x --out y", "cwd": str(self.path),
        }])
        a = self.spawn("run", "--", "touch", "已放行")
        self.wait_for(lambda: self.status()["waiting"])
        self.assertFalse((self.path / "已放行").exists())
        audit = self.call("audit", check=False)
        self.assertEqual(audit.returncode, 1)
        self.assertIn("队列外 1", audit.stdout)
        self.assertIn(str(fake.pid), audit.stdout)
        entries = [json.loads(line) for line in (self.root / "journal.jsonl").read_text().splitlines()]
        self.assertEqual([row["pid"] for row in entries if row["event"] == "队列外渲染"], [fake.pid])
        fake.terminate()
        fake.wait(timeout=2)
        self.processes([])
        self.collect(a)
        self.assertTrue((self.path / "已放行").exists())
        print(f"队列外渲染挡住放行：audit 退出码 1，{audit.stdout.splitlines()[0]}，流水只记一次，假进程退出后放行。", flush=True)

    def test_启动外壳不算队列外(self):
        # npx tsx 会留下命令行里带 scripts/render.ts 的 npm exec 外壳，它在等自己启动的申请者。
        # 假进程表：本测试进程是 hold 的申请者，它的父进程是外壳。
        self.processes([
            {"pid": os.getpid(), "parent": 999999, "start": "申请者", "age": 1, "command": "node x"},
            {"pid": 999999, "parent": 1, "start": "外壳", "age": 1, "cwd": str(self.path),
             "command": "npm exec tsx scripts/render.ts --data x --out y"},
        ])
        holder = self.hold(1801)
        ready, _, _ = select.select([holder.stdout], [], [], 9)
        self.assertTrue(ready, "9 秒内没有放行：外壳被当成了队列外渲染")
        self.assertRegex(holder.stdout.readline(), r"^GRANTED ")
        self.assertFalse(self.status()["outside"])
        self.collect(holder)
        print("启动外壳不算队列外：放行。", flush=True)

    def test_准备中不算队列外(self):
        # render.ts 取小炸可以跑十几分钟才调 hold；一启动先 prepare，期间不该挡住队首。
        self.processes([{"pid": os.getpid(), "parent": 1, "start": "准备中", "age": 1, "cwd": str(self.path),
                         "command": "node scripts/render.ts --data x --out y"}])
        self.call("prepare", "--cwd", str(self.path), "--label", "A", check=False)
        a = self.spawn("run", "--", "touch", "已放行")
        self.wait_for(lambda: (self.path / "已放行").exists(), timeout=8)
        self.collect(a)
        self.assertEqual([row["workspace"] for row in self.status()["preparing"]], ["A"])
        self.assertIn("队列外 0", self.call("audit").stdout)
        print("准备中的渲染进程不挡队首，audit 队列外 0。", flush=True)

    def outcome(self, report):
        holder = self.hold(1801, label=f"结果{len(report or '')}")
        self.assertRegex(holder.stdout.readline(), r"^GRANTED ")
        holder.communicate(report, timeout=10)
        entries = [json.loads(line) for line in (self.root / "journal.jsonl").read_text().splitlines()]
        return [(row["event"], row.get("code")) for row in entries if row["event"] in ("完成", "失败", "中断")][-1]

    def test_结果回报(self):
        self.assertEqual(self.outcome("done\n"), ("完成", 0))
        self.assertEqual(self.outcome("failed 1\n"), ("失败", 1))
        self.assertEqual(self.outcome(""), ("中断", None))
        self.assertEqual(len(self.status()["interrupted"]), 1)
        print("done 记完成、failed 1 记失败和退出码、没回报就断开记中断。", flush=True)

    def peer(self, label):
        """假的分段渲染：按 hold 协议应答的对端。"""
        return self.hold(1801, label)

    def line(self, holder, timeout=10):
        ready, _, _ = select.select([holder.stdout], [], [], timeout)
        self.assertTrue(ready, f"{timeout} 秒内工具没有发话")
        return holder.stdout.readline().strip()

    @staticmethod
    def say(holder, text):
        holder.stdin.write(text + "\n")
        holder.stdin.flush()

    def running(self, label):
        holder = self.peer(label)
        self.assertRegex(self.line(holder), r"^GRANTED ")
        self.say(holder, "pausable")
        self.say(holder, "segments 6 11")
        ticket = self.wait_for(lambda: (c := self.status()["current"]) and c.get("pausable") and c)
        return holder, ticket["id"]

    def queued(self, label, count):
        holder = self.peer(label)
        self.wait_for(lambda: len(self.status()["waiting"]) == count)
        return holder

    def label(self):
        current = self.status()["current"]
        return current and current["label"]

    def finish(self, holder):
        self.say(holder, "done")
        self.collect(holder)

    def test_暂停后放行下一条(self):
        a, a_id = self.running("A")
        b = self.queued("B", 1)
        self.call("pause")
        self.assertEqual(self.line(a), "PAUSE")
        self.say(a, "yielded")
        self.assertRegex(self.line(b), r"^GRANTED ")
        status = self.status()
        self.assertEqual([(row["id"], row["segments"]) for row in status["paused"]], [(a_id, [6, 11])])
        self.assertEqual(status["current"]["label"], "B")
        self.assertFalse(status["waiting"])
        self.assertIn("已完成 6/11 段", self.call("status").stdout)
        self.assertIn("队列外 0", self.call("audit").stdout)
        self.finish(b)
        self.call("resume", a_id)
        self.assertRegex(self.line(a), r"^GRANTED ")
        self.finish(a)
        print("暂停后放行下一条：A 让出，B 开始；A 记为已暂停 6/11 段。", flush=True)

    def test_resume回队首(self):
        a, a_id = self.running("A")
        b = self.queued("B", 1)
        self.call("pause", a_id)
        self.line(a)
        self.say(a, "yielded")
        self.assertRegex(self.line(b), r"^GRANTED ")
        c = self.queued("C", 1)
        self.call("resume", a_id)
        self.assertEqual([row["label"] for row in self.status()["waiting"]], ["A", "C"])
        self.finish(b)
        self.assertRegex(self.line(a), r"^GRANTED ")
        self.assertEqual(self.label(), "A")
        self.finish(a)
        self.assertRegex(self.line(c), r"^GRANTED ")
        self.finish(c)
        print("resume 回队首：B → A → C。", flush=True)

    def test_插队让一次路(self):
        a, a_id = self.running("A")
        b = self.queued("B", 1)
        c = self.queued("C", 2)
        b_id = self.status()["waiting"][0]["id"]
        self.call("bump", b_id, "--now")
        self.assertEqual(self.line(a), "PAUSE")
        self.say(a, "yielded")
        self.assertRegex(self.line(b), r"^GRANTED ")
        self.assertEqual([row["label"] for row in self.status()["waiting"]], ["A", "C"])
        self.assertFalse(self.status()["paused"])
        self.finish(b)
        self.assertRegex(self.line(a), r"^GRANTED ")
        self.finish(a)
        self.assertRegex(self.line(c), r"^GRANTED ")
        self.finish(c)
        print("bump --now 让一次路：B 先渲，A 自动接着渲，C 在后。", flush=True)

    def test_暂停中被杀算中断(self):
        a, a_id = self.running("A")
        self.call("pause")
        self.line(a)
        self.say(a, "yielded")
        self.wait_for(lambda: self.status().get("paused"))
        a.kill()  # 只杀测试自己启动的排队工具。
        a.communicate(timeout=10)
        status = self.status()
        self.assertEqual([row["id"] for row in status["interrupted"]], [a_id])
        self.assertFalse(status["paused"])
        b = self.peer("B")
        self.assertRegex(self.line(b), r"^GRANTED ")
        self.finish(b)
        print("暂停中被杀：记中断，不留暂停票，不挡后面的。", flush=True)

    def test_立刻暂停和暂停时关管道(self):
        a, a_id = self.running("A")
        self.call("pause")
        self.assertEqual(self.line(a), "PAUSE")
        self.call("pause", "--now")
        self.assertEqual(self.line(a), "PAUSE NOW")
        self.say(a, "yielded")
        self.wait_for(lambda: self.status()["paused"])
        a.stdin.close()  # 渲染进程自己退出
        a.wait(timeout=12)
        self.assertEqual([row["id"] for row in self.status()["interrupted"]], [a_id])
        print("pause --now 发 PAUSE NOW；暂停中渲染进程退出记中断。", flush=True)

    def test_不支持就明说(self):
        a = self.spawn("run", "--label", "A", "--", "sleep", "3")
        active = self.wait_for(lambda: self.status()["current"])
        b = self.spawn("run", "--label", "B", "--", "true")
        waiting = self.wait_for(lambda: self.status()["waiting"])
        for args in (("pause",), ("pause", active["id"]), ("bump", waiting[0]["id"], "--now")):
            refused = self.call(*args, check=False)
            self.assertNotEqual(refused.returncode, 0, args)
            self.assertIn("不能暂停", refused.stderr, args)
        self.assertFalse(self.status()["paused"])
        self.collect(a)
        self.collect(b)
        print("run 包着的任务：pause、bump --now 都拒绝并说明。", flush=True)

    def test_盘没挂载(self):
        result = self.call("status", check=False, env={
            **self.env, "RENDER_QUEUE_DIR": "/Volumes/render-queue-test-missing/runtime/queue",
        })
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("没有挂载", result.stderr)
        missing = self.call("status", check=False, env={
            **self.env, "RENDER_QUEUE_DIR": str(self.path / "missing" / "state"),
        })
        self.assertNotEqual(missing.returncode, 0)
        self.assertIn("上级不存在", missing.stderr)
        print(f"盘没挂载：退出码 {result.returncode}；不存在的上级目录也被拒绝。", flush=True)

    def test_重启恢复(self):
        self.root.mkdir()
        events = [
            {"event": "登记", "id": label, "command": ["sh", "-c", f"echo {label} >> order"],
             "cwd": str(self.path), "label": label}
            for label in ["A", "B"]
        ]
        (self.root / "journal.jsonl").write_text("".join(json.dumps(event) + "\n" for event in events))
        self.assertEqual([row["id"] for row in self.status()["interrupted"]], ["A", "B"])
        result = self.call("rerun", "--interrupted")
        self.assertIn("后台恢复 2 条", result.stdout)
        self.wait_for(lambda: len(self.status()["recent"]) == 2)
        self.assertEqual((self.path / "order").read_text().split(), ["A", "B"])
        self.assertFalse(self.status()["interrupted"])
        print("重启恢复：A、B 均列为中断，后台按 A → B 跑完。", flush=True)


if __name__ == "__main__":
    # 每条用例独占临时状态目录。独立等待窗口并行，快检仍能在两分钟内结束。
    cases = unittest.defaultTestLoader.loadTestsFromTestCase(QueueTests)
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(lambda case: unittest.TextTestRunner(verbosity=1).run(case), cases))
    sys.exit(not all(result.wasSuccessful() for result in results))
