"""发布自检的 Chromium 入口必须显式无头并隔离系统钥匙串。"""
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]


class PlaywrightOptionsTest(unittest.TestCase):
    def test_launch_options(self):
        for name in (
            "youtube-research/research.mjs",
            "youtube-research/preview-check.mjs",
            "shorts-cover/cover.mjs",
            "shorts-cover/lib/mock.mjs",
            "browser/smoke.ts",
            "studio-b/src/clipping/capture.cjs",
            "../channels/raychui/matkit/shoot.cjs",
        ):
            with self.subTest(name=name):
                source = (TOOLS / name).read_text(encoding="utf-8")
                options = source.split("chromium.launch(", 1)[1].split("});", 1)[0]
                self.assertRegex(options, r"headless:\s*true\b")
                if name.endswith("preview-check.mjs"):
                    self.assertIn("args: ['--allow-file-access-from-files', '--use-mock-keychain', "
                                  "'--disable-gpu', '--disable-gpu-vsync', "
                                  "'--disable-features=UseCVDisplayLink,UseDisplayLinkBeginFrameSource']", " ".join(options.split()))
                else:
                    self.assertRegex(options, r"""args:\s*\[\s*['"]--use-mock-keychain['"]""")
                self.assertEqual(options.count("--use-mock-keychain"), 1)
