"""验证快检对给定改动的选组结果。"""
import subprocess
import unittest
from pathlib import Path

CI = Path(__file__).resolve().parents[1] / "ci.sh"


class QuickSelectionTest(unittest.TestCase):
    def select(self, *paths):
        result = subprocess.run(
            ["bash", CI, "select", *paths], check=True, capture_output=True, text=True,
        )
        return result.stdout.splitlines()

    def test_browser_lock_runs_consumers(self):
        selected = self.select('tools/browser/package-lock.json')
        for group in ('共享浏览器', 'Shorts封面', 'YouTube调研', '制作编排'):
            self.assertIn(group, selected)
        self.assertIn('共享浏览器', self.select('channels/raychui/matkit/shoot.cjs'))

    def test_voice_kit_runs_sound_checks(self):
        self.assertIn('检查工具', self.select('channels/raychui/voice/kit/master.py'))

    def test_tool_path(self):
        self.assertEqual(self.select("tools/youtube-upload/upload.py"), ["仓库规矩", "YouTube上传", "频道数据"])

    def test_multiple_paths_select_each_group_once(self):
        self.assertEqual(
            self.select("tools/storyboard/model.py", "tools/youtube-upload/test_manifest.py",
                        "tools/youtube-upload/upload.py"),
            ["仓库规矩", "YouTube上传", "频道数据", "分镜工具"],
        )

    def test_ci_configuration_selects_all_quick_groups(self):
        result = subprocess.run(["bash", CI, "list"], check=True, capture_output=True, text=True)
        quick, _ = result.stdout.split("\n\n", 1)
        all_quick = [line.strip().split("：", 1)[0] for line in quick.splitlines()[1:]]
        self.assertEqual(self.select("tools/ci.sh"), all_quick)
        self.assertEqual(self.select(".local-ci.json"), all_quick)

    def test_unmapped_path_and_empty_diff(self):
        self.assertEqual(self.select("docs/notes.md", "tools/youtube-upload-old/upload.py"), ["仓库规矩"])
        self.assertEqual(self.select(), ["仓库规矩"])

    def test_episode_text(self):
        self.assertEqual(self.select("channels/raychui/episodes/01/notes/a.md",
                                     "channels/raychui/episodes/01/script.txt"), ["仓库规矩"])

    def test_episode_paths_select_caption_and_attribution_checks(self):
        self.assertEqual(
            self.select("channels/raychui/episodes/08-test/data/words.json"),
            ["仓库规矩", "画布底座", "检查工具"],
        )
