"""命令行：check rules 的退出码、报告文件；不合法的数据先由底座校验拦下；check fixture 写出违规样例。"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from checkkit import fixtures
from tests.support import HERE, V11_DATA, violation_dir

ROOT = HERE.parent


def check(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-B", "-m", "checkkit", *args], cwd=ROOT, capture_output=True, text=True)


class Rules(unittest.TestCase):
    def test_v11_passes_with_exit_code_0_and_writes_both_reports(self):
        out = Path(tempfile.mkdtemp(prefix="report-"))
        r = check("rules", "--data", str(V11_DATA), "--report", str(out))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("可判定的规则全部通过", r.stdout)
        self.assertIn("待人工查看", (out / "report.md").read_text())
        self.assertTrue(json.loads((out / "report.json").read_text())["passed"])

    def test_violation_exits_1_and_names_the_rule_and_time(self):
        r = check("rules", "--data", str(violation_dir("2-camera-moves-alone")))
        self.assertEqual(r.returncode, 1)
        self.assertIn("2. 镜头只因小炸而动：不通过", r.stdout)
        self.assertRegex(r.stdout, r"\*\*0:03\.\d\d–0:04\.\d\d\*\*")

    def test_illegal_data_is_stopped_by_the_stage_validator(self):
        d = violation_dir("2-camera-moves-alone")
        route = json.loads((d / "route.json").read_text())
        route["camera"]["keys"][3]["t"] = 1.0  # 时间倒序
        (d / "route.json").write_text(json.dumps(route))
        r = check("rules", "--data", str(d))
        self.assertEqual(r.returncode, 2)
        self.assertIn("route.json › camera.keys[3].t", r.stderr)


class Fixtures(unittest.TestCase):
    def test_lists_and_writes_violation_data(self):
        r = check("fixture", "--list")
        self.assertEqual(r.returncode, 0)
        for name in fixtures.names():
            self.assertIn(name, r.stdout)
        out = Path(tempfile.mkdtemp(prefix="fx-")) / "d"
        r = check("fixture", "4-zig-arrives-late", "--out", str(out))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(sorted(p.name for p in out.iterdir()), ["layout.json", "route.json", "words.json"])


if __name__ == "__main__":
    unittest.main()
