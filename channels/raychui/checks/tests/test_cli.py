"""命令行：check rules 的退出码、报告文件；不合法的数据先由底座校验拦下；check fixture 写出违规样例。"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from checkkit import fixtures
from tests.support import HERE, V11_DATA, violation_dir
from workroot import work_root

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


class Names(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="check-names-", dir=work_root())
        self.addCleanup(temporary.cleanup)
        self.episode = Path(temporary.name)
        self.registry = {
            "names": ["Gary Chen", "GaryChen", "Gary", "Chen", "示例作者"],
            "channels": ["Gary's Design Channel"],
            "titles": ["A Source Title"],
            "links": ["QuQ2FOznK18"],
            "allow": ["Gary Latham"],
        }
        self.write_registry()

    def write_registry(self):
        self.write("source-creator.json", json.dumps(self.registry))

    def write(self, filename, content):
        path = self.episode / filename
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def run_names(self, code):
        result = check("names", "--episode", str(self.episode))
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return result

    def test_screen_text(self):
        self.write("data/layout.json", '{"cards":[{"text":"as Gary Chen showed"}]}')
        self.assertIn("data/layout.json:/cards/0/text: Gary Chen → as Gary Chen showed", self.run_names(1).stdout)

    def test_asset_path(self):
        self.write("素材写法片段.json", '{"a/b~c":"assets/garychen-card.png"}')
        self.assertIn("素材写法片段.json:/a~1b~0c: garychen", self.run_names(1).stdout)

    def test_video_id_in_publishing_description(self):
        self.write("publish/upload.json", '{"description":"(video=quq2foznk18&t=3)"}')
        self.assertIn("publish/upload.json:/description: quq2foznk18", self.run_names(1).stdout)

    def test_channel_name_in_subtitles(self):
        self.write("publish/en.srt", "1\n00:00:00,000 --> 00:00:02,000\nGary's Design Channel\n")
        self.assertIn("publish/en.srt:3: Gary's Design Channel", self.run_names(1).stdout)

    def test_gary_latham(self):
        self.write("source/script.txt", "Gary Latham's goal-setting research")
        words = {"sentences": [{"lines": [[{"text": "Gary"}], [{"text": "Latham"}]]}]}
        self.write("data/words.json", json.dumps(words))
        self.assertEqual(self.run_names(0).stdout, "")

    def test_robin_williams(self):
        self.write("英文配音稿.txt", "Robin Williams, The Non-Designer's Design Book")
        self.assertEqual(self.run_names(0).stdout, "")

    def test_sam_altman(self):
        self.write("storyboard/storyboard.json", '{"name":"Sam Altman"}')
        self.assertEqual(self.run_names(0).stdout, "")

    def test_dieter_rams(self):
        copy = 'Dieter Rams: "Less, but better."'
        self.write("shorts/example.cover.json", json.dumps({"copy": copy}))
        self.assertEqual(self.run_names(0).stdout, "")

    def test_missing_registration(self):
        (self.episode / "source-creator.json").unlink()
        self.assertIn("缺登记文件", self.run_names(2).stderr)

    def test_original_episode(self):
        self.registry = {key: [] for key in self.registry}
        self.registry["reason"] = "原创节目"
        self.write_registry()
        self.assertEqual(self.run_names(0).stdout, "")

    def test_invalid_registration(self):
        self.registry["names"] = []
        self.write_registry()
        self.assertIn("names 为空时必须填写 reason", self.run_names(2).stderr)

    def test_internal_and_unclassified_files(self):
        self.write("来源素材.md", "Gary Chen")
        self.write("reviews/record.json", '{"source":"Gary Chen"}')
        self.write("new-notes.md", "Gary Chen")
        self.assertEqual(self.run_names(0).stdout, "未归类：new-notes.md\n")

    def test_english_boundaries_and_chinese_substrings(self):
        self.write("source/script.txt", "Chengdu\n旁白提到示例作者本人")
        self.assertEqual(
            self.run_names(1).stdout,
            "source/script.txt:2: 示例作者 → 旁白提到示例作者本人\n",
        )

    def test_name_split_across_caption_words(self):
        words = {"sentences": [{"lines": [[{"text": "Gary"}, {"text": "Chen"}]]}]}
        self.write("data/words.json", json.dumps(words))
        self.assertIn("data/words.json:/sentences/0/lines/0/0/text: Gary Chen", self.run_names(1).stdout)


if __name__ == "__main__":
    unittest.main()
