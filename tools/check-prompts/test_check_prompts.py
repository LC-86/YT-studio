"""提示词检查的对外表现：命令的退出码和输出。"""
import subprocess
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIX = HERE / "fixtures"
SCRIPT = HERE / "check_prompts.py"


def run(*args):
    p = subprocess.run([sys.executable, "-B", str(SCRIPT), *map(str, args)],
                       capture_output=True, text=True)
    return p.returncode, p.stdout


class CheckPrompts(unittest.TestCase):
    def test_flags_redo_and_capture_instructions_with_line_numbers(self):
        rc, out = run(FIX / "bad", "--allow", FIX / "empty-allow.json")
        self.assertEqual(rc, 1, out)
        self.assertIn("07-样例.md:5: 出现「待复做」", out)
        self.assertIn("07-样例.md:6: 出现「截图、录屏」", out)
        self.assertIn("07-样例.md:7: 出现「screenshot」", out)

    def test_negated_sentences_pass(self):
        rc, out = run(FIX / "ok", "--allow", FIX / "empty-allow.json")
        self.assertEqual(rc, 0, out)

    def test_allowlisted_line_passes(self):
        rc, out = run(FIX / "allowed", "--allow", FIX / "allowed" / "allow.json")
        self.assertEqual(rc, 0, out)

    def test_without_allowlist_the_same_line_fails(self):
        rc, out = run(FIX / "allowed", "--allow", "none")
        self.assertEqual(rc, 1, out)
        self.assertIn("11-样例.md:3", out)

    def test_scans_subdirectories(self):
        rc, out = run(FIX / "nested", "--allow", FIX / "empty-allow.json")
        self.assertEqual(rc, 1, out)
        self.assertIn("optional/样例.md:4: 出现「录屏」", out)

    def test_pruned(self):
        for folder in ("missing", "ok"):
            self.assertEqual(run(FIX / folder, "--allow", FIX / "allowed" / "allow.json")[0], 0)

    def test_stale_allow_entry_fails(self):
        import check_prompts
        problems = check_prompts.check(FIX / "ok", [{"file": "07-样例.md", "text": "stale"}])
        self.assertIn("白名单条目已不再命中", problems[0])



if __name__ == "__main__":
    unittest.main()
