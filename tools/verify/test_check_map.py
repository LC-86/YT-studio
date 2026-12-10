import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS / "workdir"))
from workroot import use_work_tmp


class CheckMapTest(unittest.TestCase):
    def setUp(self):
        self.root = use_work_tmp("verify-map-test-")
        self.addCleanup(shutil.rmtree, self.root)
        self.tools = self.root / "tools"
        verify = self.tools / "verify"
        verify.mkdir(parents=True)
        self.command = shutil.copy2(TOOLS / "verify/verify", verify)
        shutil.copytree(TOOLS / "workdir", self.tools / "workdir")
        self.map_file = verify / "features.json"
        self.features = [{"id": "verify", "where": "tools/verify", "verify": "tools/verify/verify list"}]

    def check(self):
        self.map_file.write_text(json.dumps({"features": self.features, "pending": ["tools/workdir"]}))
        return subprocess.run([self.command, "check-map"], cwd=self.root, capture_output=True, text=True)

    def test_missing_entry(self):
        self.features[0]["verify"] = "tools/verify/not-installed"
        result = self.check()
        self.assertEqual(result.returncode, 1)
        self.assertIn("verify：验证入口不存在或不可执行 tools/verify/not-installed", result.stderr)

    def test_uncovered_directory(self):
        (self.tools / "uncovered").mkdir()
        result = self.check()
        self.assertEqual(result.returncode, 1)
        self.assertIn("未覆盖目录：tools/uncovered", result.stderr)


if __name__ == "__main__":
    unittest.main()
