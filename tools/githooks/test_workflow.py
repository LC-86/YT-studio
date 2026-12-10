import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
import sys


TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS / "workdir"))
from workroot import work_root


class GitWorkflowTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="githooks-", dir=work_root())
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.repo = root / "checkout"
        self.repo.mkdir()
        self.env = {
            **os.environ,
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": os.devnull,
            "RAYCHUI_TMP": str(root),
            "TMPDIR": str(root),
        }
        for key in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_CONFIG_COUNT"):
            self.env.pop(key, None)
        self.ok("git", "init", "--bare", str(root / "origin.git"))
        self.ok("git", "init", "-b", "main")
        self.ok("git", "config", "user.name", "Workflow test")
        self.ok("git", "config", "user.email", "test@example.invalid")
        self.ok("git", "remote", "add", "origin", str(root / "origin.git"))
        for relative in (
            "preflight", "handoff", "workdir/workroot.py", "githooks/install",
            "githooks/pre-commit",
        ):
            destination = self.repo / "tools" / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(TOOLS / relative, destination)
        self.ok("git", "add", "tools")
        self.ok("git", "commit", "-m", "Initial")
        self.ok("git", "push", "origin", "main")

    def command(self, *args):
        return subprocess.run(
            args, cwd=self.repo, env=self.env, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, text=True,
        )

    def ok(self, *args):
        result = self.command(*args)
        self.assertEqual(result.returncode, 0, result.stdout)
        return result.stdout

    def fails_with(self, code, message, *args):
        result = self.command(*args)
        self.assertEqual(result.returncode, code, result.stdout)
        self.assertIn(message, result.stdout)

    def test_preflight_clean_installs_hook(self):
        commit = self.ok("git", "rev-parse", "--short", "HEAD").strip()
        output = self.ok("tools/preflight")
        self.assertIn("已安装提交前钩子", output)
        self.assertTrue(output.rstrip().endswith(f"开工检查通过：main @ {commit}"), output)
        self.assertEqual(self.ok("git", "config", "core.hooksPath").strip(), "tools/githooks")
        self.assertIn("提交前钩子已安装", self.ok("tools/githooks/install"))

    def test_preflight_untracked(self):
        (self.repo / "zzz-tmp").touch()
        self.fails_with(1, "?? zzz-tmp", "tools/preflight")

    def test_handoff_pushed(self):
        commit = self.ok("git", "rev-parse", "HEAD").strip()
        self.assertIn(f"交付检查通过：origin/main 已收到 {commit}", self.ok("tools/handoff"))

    def test_handoff_unpushed_commit(self):
        self.ok("git", "commit", "--allow-empty", "-m", "Local commit")
        self.fails_with(1, "落后 1 个提交", "tools/handoff")

    def test_handoff_unpushed_branch(self):
        self.ok("git", "checkout", "-b", "local-only")
        self.fails_with(1, "远端没有这个分支", "tools/handoff")

    def test_handoff_dirty(self):
        (self.repo / "zzz-tmp").touch()
        self.fails_with(1, "有未提交改动", "tools/handoff")

    def install_rules_stub(self, code):
        self.ok("tools/githooks/install")
        (self.repo / "package.json").write_text(
            '{"scripts":{"test":"playwright test --headed"}}\n',  # repo-rules: fixture --headed 仅写入钩子测试的临时仓库
            encoding="utf-8",
        )
        rules = self.repo / "tools" / "repo-rules" / "check"
        rules.parent.mkdir()
        rules.write_text(
            f"#!/bin/bash\necho 'package.json: --headed'\nexit {code}\n",
            encoding="utf-8",
        )
        rules.chmod(0o755)
        self.ok("git", "add", "package.json", "tools/repo-rules/check")

    def test_hook_rejects_failed_rules(self):
        self.install_rules_stub(1)
        head = self.ok("git", "rev-parse", "HEAD")
        self.fails_with(1, "package.json: --headed", "git", "commit", "-m", "Rejected")
        self.assertEqual(self.ok("git", "rev-parse", "HEAD"), head)

    def test_hook_allows_successful_rules(self):
        self.install_rules_stub(0)
        self.assertIn("package.json: --headed", self.ok("git", "commit", "-m", "Allowed"))

    def test_hook_skips_missing_rules(self):
        self.ok("tools/githooks/install")
        output = self.ok("git", "commit", "--allow-empty", "-m", "No checker")
        self.assertIn("tools/repo-rules/check 未找到，跳过", output)
