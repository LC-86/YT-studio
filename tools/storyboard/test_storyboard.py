"""通过命令行验收分镜工具，不依赖频道大文件库。"""
import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
SAMPLE = HERE / "samples"
sys.path.insert(0, str(HERE.parent / "workdir"))
from workroot import work_root


class StoryboardCLI(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory(prefix="storyboard-test-", dir=work_root())
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name)
        self.board = self.directory / "storyboard.json"
        shutil.copyfile(SAMPLE / "storyboard.json", self.board)
        shutil.copyfile(SAMPLE / "sketch.svg", self.directory / "sketch.svg")

    def command(self, name, *args, code=0):
        options = ["--script", str(SAMPLE / "script.txt")]
        if name != "verify":
            options.extend(["--words", str(SAMPLE / "matched/words.json")])
        result = subprocess.run([str(HERE / "storyboard"), name, str(self.board), *options, *args],
                                check=False, capture_output=True, text=True)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return result.stdout + result.stderr

    def change(self, edit):
        board = json.loads(self.board.read_text())
        edit(board["units"][0]["beats"])
        self.board.write_text(json.dumps(board, ensure_ascii=False))

    def test_lint_passes_all_nine_criteria(self):
        lines = self.command("lint").splitlines()
        self.assertEqual(len(lines), 9)
        self.assertTrue(all(line.endswith("｜通过") for line in lines))

    def test_all_entrances_pop(self):
        def pop(beats):
            for beat in beats:
                for visual in beat["visuals"]:
                    if visual["change"] == "出场":
                        visual["how"] = "弹出"
        self.change(pop)
        lines = self.command("lint", code=1).splitlines()
        for label in ("出场方式", "过程型占比"):
            row = next(line for line in lines if line.startswith(label))
            self.assertIn("不通过", row)
            self.assertIn("B01", row)

    def test_invalid_field_diagnostic(self):
        self.change(lambda beats: beats[0].pop("role"))
        self.assertIn("B01.role", self.command("lint", code=2))

    def test_unknown_word_diagnostic(self):
        self.change(lambda beats: beats[0]["visuals"][0].update(at="P01:missing"))
        self.assertIn("B01.visuals[0].at", self.command("lint", code=2))

    def test_anchor_forms_resolve_from_script(self):
        def anchors(beats):
            visuals = beats[0]["visuals"]
            visuals[0]["at"] = "P01:WHAT~"
            visuals[1]["at"] = "P01:[3]-0.5"
            visuals[2]["at"] = "P01:MAIN+0"
            visuals[3]["at"] = "P01:idea~-0.5"
            visuals[4]["at"] = "P01:easy~"
            visuals[-1]["at"] = "P01:$+2"
            beats[1]["visuals"][0]["at"] = "P02:look#1-7"
        self.change(anchors)
        self.command("verify", "--data", str(SAMPLE / "matched"))

    def test_page_can_be_read_offline(self):
        page = self.directory / "分镜页.html"
        self.command("page", "--out", str(page))
        html = page.read_text()
        for word in ("节拍流程", "节奏时间带", "对照标准", "What makes the main idea easy to see?",
                     "data:image/svg+xml;base64,", "default-src 'none'"):
            self.assertIn(word, html)
        for word in ("movedBy", "zigHeightPx", "storyboard.json"):
            self.assertNotIn(word, html)
        self.assertEqual(html.count("<article "), 3)
        self.assertEqual(html.count("class='ok'>通过"), 9)

    def test_verify_matched_data(self):
        self.assertIn("均与分镜对得上", self.command("verify", "--data", str(SAMPLE / "matched")))

    def test_verify_mismatched_data(self):
        out = self.command("verify", "--data", str(SAMPLE / "mismatched"), code=1)
        for diagnostic in ("缺少元素：B01 card-1-1", "相差 0.800 秒", "多出的画面事件：unplanned"):
            self.assertIn(diagnostic, out)

    def test_verify_nested_element_and_fade_out(self):
        def add_fade(beats):
            visual = dict(beats[0]["visuals"][0], change="退场", how="淡出", at="P01:^+18")
            beats[0]["visuals"].append(visual)
        self.change(add_fade)
        directory = self.directory / "data"
        shutil.copytree(SAMPLE / "matched", directory)
        layout_path = directory / "layout.json"
        layout = json.loads(layout_path.read_text())
        elements = layout["stations"][0]["elements"]
        card = elements[0]
        card["opacity"] = {"keys": [{"t": 18, "v": 1}, {"t": 18.6, "v": 0}]}
        elements[0] = {"type": "part", "part": "patch", "params": {
            "children": [card], "tapes": [{"show": [{"from": 70}]}],
        }}
        layout_path.write_text(json.dumps(layout))
        self.command("verify", "--data", str(directory))

    def test_verify_action_and_sound_tolerances(self):
        directory = self.directory / "data"
        shutil.copytree(SAMPLE / "matched", directory)
        route_path = directory / "route.json"
        route = json.loads(route_path.read_text())
        route["zig"]["actions"][0]["start"] += 0.3
        route["sfx"][0]["at"] += 0.15
        route_path.write_text(json.dumps(route))
        self.command("verify", "--data", str(directory))
        route["zig"]["actions"][0]["start"] += 0.001
        route["sfx"][0]["at"] += 0.001
        route_path.write_text(json.dumps(route))
        out = self.command("verify", "--data", str(directory), code=1)
        self.assertIn("相差 0.301 秒", out)
        self.assertIn("相差 0.151 秒", out)


if __name__ == "__main__":
    unittest.main()
