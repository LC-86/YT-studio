"""通过命令行验证规则和诊断位置。"""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "workdir"))
from workroot import work_root


class RepoRulesTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(dir=work_root(), prefix="repo-rules-")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.write("tools/ci.sh", "# quick check\n")

    def write(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def run_check(self, rc, *diagnostics):
        result = subprocess.run(
            [sys.executable, "-B", str(HERE / "check"), "--root", str(self.root)],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(result.returncode, rc, result.stdout + result.stderr)
        self.assertEqual(result.stderr, "")
        if rc == 0:
            self.assertEqual(result.stdout, "仓库规矩检查通过\n")
        else:
            self.assertEqual(len(result.stdout.splitlines()), len(diagnostics), result.stdout)
            for diagnostic in diagnostics:
                self.assertIn(diagnostic, result.stdout)

    def test_episode_branch_blocks_tool_edits(self):
        def git(*args):
            subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True)
        git("init", "-b", "author/episode-04")
        git("add", ".")
        git("-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-m", "fixture")
        self.write("tools/example.py", "# content branch")
        self.run_check(1, "tools/example.py:1: 内容分支禁改工具或底座")

    def mapping_fixture(self, prefixes):
        ci = (HERE.parent / "ci.sh").read_text(encoding="utf-8")
        start = ci.index('  "$register"')
        end = ci.index("\n}", start)
        self.write("tools/ci.sh", ci[:start] + '  "$register" 新检查 new_check "样例" ' + prefixes + ci[end:ci.index("ALL_REASON=")])

    def test_new_quick_group_requires_path_prefix(self):
        self.mapping_fixture("")
        self.run_check(1, "快检组 新检查 缺少路径前缀")

    def test_mapping_requires_existing_paths(self):
        self.mapping_fixture("tools/ tools/ci.sh")
        self.run_check(0)
        self.mapping_fixture("tools/ tools/dead/")
        self.run_check(1, "tools/dead/")

    def test_package_playwright_flag(self):
        self.write("package.json", '{\n  "scripts": {"e2e": "playwright test --headed"}\n}\n')
        self.run_check(1, "package.json:2: 浏览器检查用了 --headed")

    def test_python_fixture_marker_only_allows_its_flag_on_its_line(self):
        headed = "--headed"
        ui = "--ui"
        fixture = f"sample = 'playwright test {headed}'"
        marker = f"# repo-rules: fixture {headed} 临时仓库样例"
        self.write(
            "example.py",
            f"{fixture}  {marker}\n"
            f"{fixture}\n"
            f"sample = 'playwright test {headed} {ui}'  {marker}\n"
            f'sample = "playwright test {marker}"\n',
        )
        self.run_check(
            1,
            "example.py:2: 浏览器检查用了 --headed",
            "example.py:3: 浏览器检查用了 --ui",
            "example.py:4: 浏览器检查用了 --headed",
        )

    def test_page_pause(self):
        self.write("x.spec.ts", "// setup\nawait page.pause()\n")
        self.run_check(1, "x.spec.ts:2: 浏览器检查用了 page.pause(")

    def test_headless_false(self):
        self.write("config.ts", "export default {\n  use: { headless: false },\n}\n")
        self.run_check(1, "config.ts:2: 浏览器检查用了 headless: false")

    def test_executable_with_continued_playwright_command(self):
        run = self.write("run", "#!/bin/sh\nnpx playwright test " + "\\" + "\n  --ui --debug\n")
        run.chmod(0o755)
        self.run_check(1, "run:3: 浏览器检查用了 --ui", "run:3: 浏览器检查用了 --debug")

    def test_unregistered_tool_and_channel_test(self):
        self.write("tools/newtool/test_x.py", "")
        self.write("channels/raychui/new/tests/x.test.mjs", "")
        self.write("tools/ci.sh", "# tools/newtool\ncd tools/newtool-backup\n")
        self.run_check(
            1,
            "tools/newtool/test_x.py:1: tools/newtool 有测试但 tools/ci.sh 没有跑它",
            "channels/raychui/new/tests/x.test.mjs:1: channels/raychui/new 有测试但 tools/ci.sh 没有跑它",
        )

    def test_missing_exclude(self):
        self.write("tools/ci.sh", "# quick check\nvitest run --exclude test/gone.test.ts\n")
        self.run_check(1, "tools/ci.sh:2: 排除项指向不存在的文件 test/gone.test.ts")

    def test_markdown_is_ignored(self):
        self.write("instructions.md", "禁止 playwright test --headed\n").chmod(0o755)
        self.run_check(0)

    def test_comments_are_ignored(self):
        self.write("playwright.config.ts", "// 禁止 --headed\n/*\nawait page.pause()\n*/\n")
        self.write("script.sh", "# playwright test --ui\necho hi # playwright test --headed\n")
        self.run_check(0)

    def test_node_modules_is_ignored(self):
        self.write("tools/vendor/node_modules/package/example.spec.ts", "await page.pause()\n")
        self.run_check(0)

    def test_unrelated_cli_flags_are_allowed(self):
        self.write("tools/ci.sh", "npx playwright install chromium && npm run short -- --ui\n")
        self.run_check(0)

    def test_registered_directories_and_existing_excludes(self):
        self.write("tools/newtool/test_x.py", "")
        self.write("channels/raychui/stage/test/render.test.ts", "")
        self.write(
            "tools/ci.sh",
            'stage() {\n  cd "$RAY/stage"\n  vitest run --exclude "test/render.test.ts"\n}\n'
            'python3 -m unittest discover -s tools/newtool\n',
        )
        self.run_check(0)

class PolicyTest(unittest.TestCase):
    def test_policy(self):
        import runpy
        scan = runpy.run_path(str(HERE / "check"))["policy_findings"]
        for file, code in [
            ("tools/a.js", "chromium.launch({headless:true})"),
            ("tools/a.ts", "chromium.launch({args:['--use-mock-keychain']})"),
            ("run.sh", "npx remotion render X"),
            ("a.js", "os.tmpdir()"),
            ("a.py", "tempfile.gettempdir()"),
            ("x.sh", "echo /tmp/secret"),
            ("tools/a.mjs", "import x from '../../chan" "nels/foo'"),
            ("tools/a.py", "from chan" "nels.foo import x"),
            ("channels/raychui/checks/a.py", "import stage.src.x"),
        ]:
            with self.subTest(code=code):
                self.assertTrue(list(scan(Path(file), code)))
        self.assertFalse(list(scan(Path("a.js"), "chromium.launch({headless:true,args:['--use-mock-keychain']})")))
        self.assertFalse(list(scan(Path("tools/workdir/a.js"), "os.tmpdir()")))

    def test_thresholds(self):
        import ast
        def constants(path):
            tree = ast.parse(path.read_text())
            return {node.targets[0].id: ast.literal_eval(node.value) for node in tree.body
                    if isinstance(node, ast.Assign) and node.targets[0].id.startswith("LOOK_")}
        storyboard = constants(HERE.parent / "storyboard/criteria.py")
        checks = constants(HERE.parents[1] / "channels/raychui/checks/checkkit/criteria.py")
        self.assertGreaterEqual(len(storyboard), 13)
        self.assertEqual(storyboard, {key: checks[key] for key in storyboard})

    def test_stage_reads(self):
        import runpy
        scan = runpy.run_path(str(HERE / "check"))["policy_findings"]
        path = Path("channels/raychui/checks/a.py")
        for code in ['(STAGE / "src/caption-glyphs.json").read_text()',
                     'open("stage/src/caption-glyphs.json")']:
            self.assertFalse(list(scan(path, code)))
        for code in ['require("../stage/src/caption-glyphs.json")',
                     '(STAGE / "src/camera.ts").read_text()', 'from stage import src',
                     'open("stage/src/caption-glyphs.json.ts")', 'require("../stage/src/x")',
                     'Path("stage") / "src" / "code.ts"', 'os.path.join(STAGE, "src", "x.ts")']:
            self.assertTrue(list(scan(path, code)), code)
