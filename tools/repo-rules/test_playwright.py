"""发布自检的 Chromium 入口必须显式无头并隔离系统钥匙串。"""
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]


class PlaywrightOptionsTest(unittest.TestCase):
    def test_launch_options(self):
        for name in (
            "youtube-research/research.mjs",
            "shorts-cover/cover.mjs",
            "shorts-cover/lib/mock.mjs",
            "review-desk/verify-walkthrough.ts",
            "review-desk/playwright.config.ts",
        ):
            with self.subTest(name=name):
                source = (TOOLS / name).read_text(encoding="utf-8")
                marker = "use:" if name.endswith(".config.ts") else "chromium.launch("
                options = source.split(marker, 1)[1].split("});", 1)[0]
                self.assertRegex(options, r"headless:\s*true\b")
                self.assertRegex(options, r"""args:\s*\[\s*['"]--use-mock-keychain['"]""")
                self.assertEqual(options.count("--use-mock-keychain"), 1)
