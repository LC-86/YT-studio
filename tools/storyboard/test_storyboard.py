"""通过命令行验收分镜工具，不依赖频道大文件库。"""
import json
import os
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
        diagnostics = result.stderr.splitlines(keepends=True)
        if 'YT_CHANNEL_CONFIG' not in os.environ:
            self.assertTrue(diagnostics.pop(0).startswith('弃用提示：'))
        return result.stdout + ''.join(diagnostics)

    def change(self, edit):
        board = json.loads(self.board.read_text())
        edit(board["units"][0]["beats"])
        self.board.write_text(json.dumps(board, ensure_ascii=False))

    def test_lint_passes_all_nine_criteria(self):
        lines = self.command("lint").splitlines()
        self.assertEqual(len(lines), 10)
        self.assertTrue(all(line.endswith("｜通过") for line in lines[:9]))
        self.assertEqual(lines[-1], "未覆盖的段落：无")

    def test_paragraph_without_beat_is_reported(self):
        self.change(lambda beats: beats[2].update(para="P02"))
        self.assertEqual(self.command("lint", code=1).splitlines()[-1], "未覆盖的段落：P03")
        page = self.directory / "分镜页.html"
        self.command("page", "--out", str(page))
        self.assertIn("未覆盖的段落：P03", page.read_text())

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

    def test_moved_by_continues_camera_from_earlier_beat(self):
        # 跨拍延续的一段镜头：后一拍引用前一拍引出镜头的动作
        def carry(beats):
            beats[2]["frame"].update(camera="跟走", movedBy="B02.z1")
        self.change(carry)
        row = next(line for line in self.command("lint").splitlines() if line.startswith("镜头"))
        self.assertTrue(row.endswith("｜通过"), row)
        page = self.directory / "分镜页.html"
        self.command("page", "--out", str(page))
        self.assertIn("接前一拍的同一段镜头", page.read_text())
        # 只能引用本拍之前、且那一拍的镜头正是由它引出
        self.change(lambda beats: beats[1]["frame"].update(movedBy="B03.z1"))
        self.assertIn("B02.frame.movedBy", self.command("lint", code=2))
        self.change(lambda beats: (beats[1]["frame"].update(movedBy="z1"), beats[2]["frame"].update(movedBy="B01.z2")))
        self.assertIn("B03.frame.movedBy", self.command("lint", code=2))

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
        self.assertIn("未覆盖的段落：无", html)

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

    def data_copy(self, edit):
        directory = self.directory / "data"
        shutil.copytree(SAMPLE / "matched", directory)
        layout_path = directory / "layout.json"
        layout = json.loads(layout_path.read_text())
        edit({el["id"]: el for el in layout["stations"][0]["elements"]}, layout["stations"][0]["elements"])
        layout_path.write_text(json.dumps(layout))
        return directory

    def add_visual(self, beat, base, **fields):
        self.change(lambda beats: beats[beat]["visuals"].append(dict(beats[beat]["visuals"][base], **fields)))

    def test_verify_part_ids_and_entrance_with_parent(self):
        # 部件 id「分镜 id-部件」归到分镜对象；随父元素一起出场、分镜只写了变化的子元素不算多出
        self.add_visual(0, 5, id="card-1-6-dot", change="变化", how="长大", at="P01:^+15", dur=0.6)

        def edit(by_id, _):
            by_id["card-1-2"]["id"] = "card-1-2-face"
            by_id["card-1-6"]["children"] = [{"id": "card-1-6-dot", "type": "group", "x": 0, "y": 0, "width": 20, "height": 20,
                                              "scale": {"keys": [{"t": 15, "v": 1}, {"t": 15.6, "v": 1.5}]}}]
        self.assertIn("均与分镜对得上", self.command("verify", "--data", str(self.data_copy(edit))))

    def test_verify_merges_steps_within_duration(self):
        # 同一对象同类的几下落在分镜写的时长里算一次；超出时长的照样报多出
        def steps(second):
            def edit(by_id, _):
                by_id["card-1-1"]["scale"] = {"keys": [{"t": 17, "v": 1}, {"t": 17.2, "v": 1.1}, {"t": second, "v": 1.1}, {"t": second + 0.1, "v": 1.2}]}
            return edit
        self.command("verify", "--data", str(self.data_copy(steps(17.5))))
        shutil.rmtree(self.directory / "data")
        out = self.command("verify", "--data", str(self.data_copy(steps(18.5))), code=1)
        self.assertIn("多出的画面事件：card-1-1（变化，18.500 秒）", out)

    def test_verify_circled_mark_drawn_as_new_line(self):
        # 变化·圈出：数据里是新画出的圈，它的出场算这次变化；方式不是圈出时仍按变化找
        def edit(_, elements):
            elements.append({"id": "card-1-4-ring", "type": "path", "x": 390, "y": 110, "width": 120, "height": 85, "show": [{"from": 10}],
                             "paths": [{"d": "M 0 0 L 110 0 L 110 75 L 0 75 Z", "stroke": "#d97757", "strokeWidth": 3,
                                        "draw": {"keys": [{"t": 10, "v": 0}, {"t": 10.5, "v": 1}]}}]})
        directory = self.data_copy(edit)
        self.add_visual(0, 3, change="变化", how="圈出", at="P01:^+10", dur=0.5)
        self.command("verify", "--data", str(directory))
        self.change(lambda beats: beats[0]["visuals"][-1].update(how="长大"))
        out = self.command("verify", "--data", str(directory), code=1)
        self.assertIn("缺少事件：B01 card-1-4（变化，", out)
        self.assertIn("多出的画面事件：card-1-4（出场，10.000 秒）", out)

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
