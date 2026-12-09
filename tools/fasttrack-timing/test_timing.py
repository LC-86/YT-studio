"""快轨计时命令的对外测试：只跑命令行，看打印出来的 M1–M5 和合格判断。"""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "workdir"))
from workroot import work_root  # noqa: E402

TIMING = HERE / "timing.py"


def run(*args, ok=True):
    p = subprocess.run([sys.executable, "-B", str(TIMING), *map(str, args)], capture_output=True, text=True)
    if ok and p.returncode != 0:
        raise AssertionError(f"命令失败（{p.returncode}）：{p.stderr}")
    return p


def review(ep: Path, name: str, verdict: str, submitted: str, opened: str | None):
    record = {"formatVersion": 1, "id": name, "sha256": name * 8, "verdict": verdict, "submittedAt": submitted, "annotations": []}
    if opened:
        record["openedAt"] = opened
    (ep / "reviews").mkdir(exist_ok=True)
    (ep / "reviews" / f"review-{name}.json").write_text(json.dumps(record), encoding="utf-8")


def block(out: str, episode: str) -> str:
    """输出里某一条片子的那一段。"""
    lines, keep = [], False
    for line in out.splitlines():
        if line and not line.startswith(" "):
            keep = line.startswith(episode + " ")
        if keep:
            lines.append(line)
    return "\n".join(lines)


class TimingCliTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="fasttrack-timing-", dir=work_root()))
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)

    def episode(self, name: str, timing: dict) -> Path:
        ep = self.root / name
        ep.mkdir()
        (ep / "timing.json").write_text(json.dumps({"formatVersion": 1, "episode": name, **timing}), encoding="utf-8")
        return ep

    def two_fake_records(self):
        """一条全部合格；一条 M3 超时、有 1 次主编介入。"""
        good = self.episode("03-good", {
            "phase": 1, "week": "2026-W51",
            "marks": {"scriptFinalAt": "2026-12-14T09:00:00+08:00", "registeredAt": "2026-12-16T11:00:00+08:00"},
            "reworks": [{"at": "2026-12-14T08:00:00+08:00", "gate": "稿件核对", "reason": "第 7 段数字不符"}],
            "editorInterventions": [],
            "checkpoint1": {"minutes": 20},
        })
        review(good, "aaa", "approved", "2026-12-16T12:10:00Z", "2026-12-16T12:00:00Z")
        slow = self.episode("04-slow", {
            "phase": 1, "week": "2026-W51",
            "marks": {"scriptFinalAt": "2026-12-15T09:00:00+08:00", "registeredAt": "2026-12-18T09:00:00+08:00"},
            "reworks": [],
            "editorInterventions": [{"at": "2026-12-16T10:00:00+08:00", "reason": "重新授权 YouTube", "minutes": 5}],
            "checkpoint1": {"minutes": 20},
        })
        review(slow, "bbb", "needs-revision", "2026-12-18T02:15:00Z", "2026-12-18T02:00:00Z")
        review(slow, "ccc", "approved", "2026-12-19T02:08:00Z", "2026-12-19T02:00:00Z")

    def test_report_prints_m1_to_m5_for_two_fake_records(self):
        self.two_fake_records()
        out = run("report", self.root).stdout

        good = block(out, "03-good")
        self.assertRegex(good, r"M1 主编用时\s+20\.0 分钟\s+合格")      # 确认点 2 用 10 分钟 + 确认点 1 分摊 20÷2
        self.assertRegex(good, r"M2 人工介入\s+0 次\s+合格")
        self.assertRegex(good, r"M3 定稿到成片\s+50\.0 小时\s+合格")
        self.assertRegex(good, r"M4 一次通过\s+是")
        self.assertRegex(good, r"M5 内部返工\s+1 轮\s+合格")
        self.assertNotIn("不合格", good)

        slow = block(out, "04-slow")
        self.assertRegex(slow, r"M1 主编用时\s+33\.0 分钟\s+不合格")    # 15 + 8 + 分摊 10
        self.assertRegex(slow, r"M2 人工介入\s+1 次\s+不合格")
        self.assertIn("重新授权 YouTube", slow)
        self.assertRegex(slow, r"M3 定稿到成片\s+72\.0 小时\s+不合格")
        self.assertRegex(slow, r"M4 一次通过\s+否")
        self.assertRegex(slow, r"M5 内部返工\s+0 轮\s+合格")

    def test_report_prints_weekly_summary_and_first_pass_rate(self):
        self.two_fake_records()
        out = run("report", self.root).stdout
        week = next(line for line in out.splitlines() if line.startswith("2026-W51"))
        self.assertIn("2 条", week)
        self.assertIn("M1 合格 1/2", week)
        self.assertIn("M2 合计 1 次", week)
        self.assertIn("M3 合格 1/2", week)
        self.assertIn("M4 一次通过 1/2", week)
        self.assertIn("M5 合格 2/2", week)
        self.assertRegex(out, r"第一阶段.*一次通过 1/2 条.*待定")       # 3 条里要 ≥ 2 条，才出了 2 条的结论

    def test_missing_open_time_falls_back_to_notify_time_and_says_so(self):
        ep = self.episode("05-old-desk", {
            "phase": 2, "week": "2026-W52",
            "marks": {"scriptFinalAt": "2026-12-21T09:00:00+08:00", "registeredAt": "2026-12-22T09:00:00+08:00",
                      "notifiedAt": ["2026-12-22T09:30:00+08:00"]},
            "checkpoint1": {"minutes": 30},
        })
        review(ep, "ddd", "approved", "2026-12-22T02:10:00Z", None)   # 北京时间 10:10，通知后 40 分钟
        out = block(run("report", ep).stdout, "05-old-desk")
        self.assertRegex(out, r"M1 主编用时\s+70\.0 分钟\s+不合格")
        self.assertIn("上限估计", out)

    def test_unfinished_episode_shows_waiting_not_pass(self):
        ep = self.root / "06-new"
        ep.mkdir()
        run("init", ep, "--week", "2026-W52", "--phase", "2")
        out = block(run("report", ep).stdout, "06-new")
        self.assertRegex(out, r"M3 定稿到成片\s+待定")
        self.assertRegex(out, r"M4 一次通过\s+待定")
        self.assertNotRegex(out, r"M[134].*\s合格")

    def test_commands_write_a_record_that_report_can_read(self):
        ep = self.root / "07-live"
        ep.mkdir()
        run("init", ep, "--week", "2026-W52", "--phase", "2")
        run("cp1", "--week", "2026-W52", "--minutes", "30", ep)
        run("start", ep, "--step", "04", "--scene", "Y2", "--at", "2026-12-21T09:00:00+08:00")
        run("rework", ep, "--gate", "稿件核对", "--reason", "漏了一个案例", "--at", "2026-12-21T11:00:00+08:00")
        run("end", ep, "--step", "04", "--at", "2026-12-21T12:00:00+08:00")
        run("mark", ep, "script-final", "--at", "2026-12-21T12:00:00+08:00")
        run("mark", ep, "registered", "--at", "2026-12-23T12:00:00+08:00")
        run("editor", ep, "--reason", "回答了一个问题", "--minutes", "3", "--at", "2026-12-22T10:00:00+08:00")
        review(ep, "eee", "approved", "2026-12-23T05:12:00Z", "2026-12-23T05:00:00Z")
        out = block(run("report", ep).stdout, "07-live")
        self.assertRegex(out, r"M1 主编用时\s+42\.0 分钟\s+不合格")     # 12 + 30÷1
        self.assertRegex(out, r"M2 人工介入\s+1 次\s+不合格")
        self.assertRegex(out, r"M3 定稿到成片\s+48\.0 小时\s+合格")
        self.assertRegex(out, r"M4 一次通过\s+是")
        self.assertRegex(out, r"M5 内部返工\s+1 轮\s+合格")
        stages = json.loads((ep / "timing.json").read_text(encoding="utf-8"))["stages"]
        self.assertEqual([(s["step"], s["scene"]) for s in stages], [("04", "Y2")])

    def test_end_without_start_is_refused(self):
        ep = self.root / "08-bad"
        ep.mkdir()
        run("init", ep, "--week", "2026-W52", "--phase", "2")
        p = run("end", ep, "--step", "05", ok=False)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("还没有开始", p.stderr)


if __name__ == "__main__":
    unittest.main()
