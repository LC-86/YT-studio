"""两期基线、选段和报告接口的命令行回归。"""
import json
import tempfile
import unittest
from pathlib import Path

from checkkit.stage import STAGE
from tests.test_cli import check
from workroot import work_root

EPISODES = STAGE.parent / "episodes"
EP01_DATA = EPISODES / "01-page-three" / "data"
# 第二期 v4（卡 09 重做前，c61e44b）的数据冻结在这里当“观感不通过”的反例；期目录的 data/ 已按分镜重做、会通过。
EP02_DATA = Path(__file__).resolve().parent / "fixtures" / "ep02-v4"


@unittest.skipUnless((STAGE / "node_modules").is_dir(), "需要画布底座依赖")
class Look(unittest.TestCase):
    def look(self, data, code, *args):
        with tempfile.TemporaryDirectory(dir=work_root(), prefix="check-look-") as tmp:
            out = Path(tmp)
            result = check("look", "--data", str(data), "--report", tmp, *args)
            self.assertEqual(result.returncode, code, result.stdout + result.stderr)
            self.assertEqual((out / "look.md").read_text(), result.stdout)
            report = json.loads((out / "look.json").read_text())
        self.assertEqual(report["passed"], code == 0)
        return report, {m["id"]: m for m in report["metrics"]}

    def assert_measurements(self, metrics, expected):
        for name, (value, delta) in expected.items():
            with self.subTest(metric=name):
                self.assertAlmostEqual(metrics[name]["value"], value, delta=delta)

    def test_ep01_hard_standards_pass(self):
        report, metrics = self.look(EP01_DATA, 0)
        self.assertEqual(report["end"], 623.3)
        self.assertEqual(len(metrics), 7)
        self.assertTrue(all(m["passed"] for m in metrics.values()))
        self.assert_measurements(metrics, {
            "zig-median": (600, 2), "zig-small": (6.2, 0.5), "zig-tiny": (0.1, 0.5),
            "turns": (0, 0), "deviation-p95": (1.3, 0.3), "deviation-p99": (3.7, 0.3),
            "deviation-p100": (18.6, 0.3),
        })

    def test_ep02_fails_all_seven_hard_standards_with_moments(self):
        _, metrics = self.look(EP02_DATA, 1)
        self.assertEqual(len(metrics), 7)
        for metric in metrics.values():
            self.assertFalse(metric["passed"])
            self.assertEqual(len(metric["moments"]), 5)
        self.assert_measurements(metrics, {
            "zig-median": (485, 2), "zig-small": (61.9, 0.5), "zig-tiny": (39.8, 0.5),
            "turns": (69, 0), "deviation-p95": (10.0, 0.3), "deviation-p99": (31.7, 0.3),
            "deviation-p100": (105.9, 0.3),
        })

    def test_ep02_sample_window(self):
        report, metrics = self.look(EP02_DATA, 1, "--from", "231", "--to", "294.8")
        self.assertEqual((report["start"], report["end"]), (231, 294.8))
        self.assertEqual(metrics["turns"]["value"], 7)
        for key in ("turns", "deviation-p95", "deviation-p99", "deviation-p100"):
            self.assertFalse(metrics[key]["passed"])
            for moment in metrics[key]["moments"]:
                self.assertGreaterEqual(moment["start"], 231)
                self.assertLess(moment["end"], 294.8)

    def test_ep01_pacing_only_sound_warns(self):
        _, metrics = self.look(EP01_DATA, 0, "--pacing")
        failures = {name for name, metric in metrics.items() if not metric["passed"]}
        self.assertEqual(failures, {"sfx-density", "sfx-spacing", "sfx-silence"})
        self.assertTrue(all(metrics[name]["advisory"] for name in failures))
        expected = {
            "event-density": 30, "still-longest": 4.4, "still-share": 30, "mode-count": 7,
            "mode-share": 31, "process-share": 60, "trigger-count": 11, "trigger-repeat": 55,
            "sfx-density": 2.5,
        }
        self.assert_measurements(metrics, {name: (v, v * 0.15) for name, v in expected.items()})

    def test_ep02_fails_five_pacing_checks(self):
        _, metrics = self.look(EP02_DATA, 1, "--pacing")
        for key in ("event-density", "still-longest", "still-share", "mode-share",
                    "process-share", "trigger-repeat"):
            self.assertFalse(metrics[key]["passed"], key)
            self.assertTrue(metrics[key]["moments"], key)

    def test_mid_silence_from_film_audio(self):
        """给成片（--video）时量正片中段的静音：口播第一个词之前、最后一个词之后不算；-40 dBFS 以下连续超过 0.8 秒不通过。第一期前 40 秒小炸大小本就不过，整体退出码都是 1，只看这一项。"""
        import subprocess
        with tempfile.TemporaryDirectory(dir=work_root(), prefix="check-silence-") as tmp:
            def film(name, gap):
                out = Path(tmp) / f"{name}.wav"
                tone = "sine=frequency=440:sample_rate=48000"
                subprocess.run(["ffmpeg", "-loglevel", "error", "-y",
                                "-f", "lavfi", "-i", f"{tone}:duration=20",
                                "-f", "lavfi", "-i", f"anullsrc=r=48000:cl=mono:d={gap}",
                                "-f", "lavfi", "-i", f"{tone}:duration={20 - gap}",
                                "-filter_complex", "[0][1][2]concat=n=3:v=0:a=1,volume=-12dB", str(out)], check=True)
                return out
            _, bad = self.look(EP01_DATA, 1, "--from", "0", "--to", "40", "--video", str(film("bad", 1.0)))
            self.assertFalse(bad["mid-silence"]["passed"])
            self.assertAlmostEqual(bad["mid-silence"]["value"], 1.0, delta=0.05)
            self.assertAlmostEqual(bad["mid-silence"]["moments"][0]["start"], 20.0, delta=0.05)
            _, good = self.look(EP01_DATA, 1, "--from", "0", "--to", "40", "--video", str(film("good", 0.6)))
            self.assertTrue(good["mid-silence"]["passed"])

    def test_range_errors(self):
        for args, message in (
            (("--from", "100", "--to", "110"), "范围太短"),
            (("--from", "nan"), "有限"),
        ):
            with self.subTest(args=args):
                result = check("look", "--data", str(EP01_DATA), *args)
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                self.assertIn(message, result.stderr)
