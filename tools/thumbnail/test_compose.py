"""compose.py 命令行的对外表现：退出码、打印的检查项、写出的图。用频道模板，底图现画。"""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import compose  # noqa: E402

CHANNEL = HERE.parent.parent / "channels/raychui/thumbnail"
PAPER = "#FEF8EF"


class ComposeCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.logo = self.dir / "logo.png"
        Image.new("RGBA", (200, 200), "#D97757").save(self.logo)

    def base(self, *ink):
        """米白纸，ink 里的矩形涂黑（当作角色或道具）。"""
        image = Image.new("RGB", (1280, 720), PAPER)
        for rect in ink:
            ImageDraw.Draw(image).rectangle(rect, fill="#141414")
        path = self.dir / "base.png"
        image.save(path)
        return path

    def compose(self, *args, base=None):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = compose.main(["text", "--template", str(CHANNEL / "template.json"),
                                 "--base", str(base or self.base()), "--out-dir", str(self.dir / "out"),
                                 "--name", "a", *args])
        return code, out.getvalue()

    def report(self):
        return json.loads((self.dir / "out/a-check.json").read_text(encoding="utf-8"))


class K1Test(ComposeCase):
    def test_old_command_reproduces_the_approved_thumbnail_pixel_for_pixel(self):
        code, out = self.compose("--line1", "5 SECONDS?", "--line2", "TRY [0.2s]", base=CHANNEL / "zig-bold-base.png")
        self.assertEqual(code, 0, out)
        with Image.open(self.dir / "out/a.png") as made, Image.open(CHANNEL / "zig-bold-final.png") as approved:
            self.assertIsNone(ImageChops.difference(made.convert("RGB"), approved.convert("RGB")).getbbox())


class LayoutTest(ComposeCase):
    def test_every_layout_composes_on_blank_paper(self):
        for name in ("K1", "K2", "K5"):
            with self.subTest(name):
                code, out = self.compose("--layout", name, "--line1", "STILL ON", "--line2", "[MAX]?")
                self.assertEqual(code, 0, out)
        for name in ("K3", "K4", "K6"):
            with self.subTest(name):
                code, out = self.compose("--layout", name, "--line1", "DEFAULT IS [MEDIUM]")
                self.assertEqual(code, 0, out)

    def test_line_count_and_badge_must_match_the_layout(self):
        for args in (("--layout", "K4", "--line1", "A", "--line2", "[B]"), ("--layout", "K4", "--line1", "NO BOX"),
                     ("--layout", "K5", "--line1", "A [B]"), ("--layout", "K9", "--line1", "[A]")):
            with self.subTest(args):
                self.assertEqual(self.compose(*args)[0], 1)

    def test_box_may_sit_in_the_middle_of_a_one_line_headline(self):
        code, out = self.compose("--layout", "K3", "--line1", "GO [3x] FASTER")
        self.assertEqual(code, 0, out)
        box = self.report()["badge_box"]
        self.assertGreater(box[0], 150)
        self.assertLess(box[2], 900)

    def test_headline_shrinks_or_fails_rather_than_cover_ink_on_the_right(self):
        args = ("--layout", "K4", "--line1", "/GRILL-ME [+3 NEW]")
        self.assertEqual(self.compose(*args)[0], 0)
        code, out = self.compose(*args, base=self.base((700, 100, 760, 160)))
        self.assertEqual(code, 1, out)
        self.assertIn("会压墨", out)

    def test_ink_below_the_words_but_outside_the_box_height_is_allowed(self):
        # 红框比字高：字下方的装饰（框没伸到的地方）不该让整行放不下
        code, out = self.compose("--layout", "K4", "--line1", "/GRILL-ME [+3 NEW]",
                                 base=self.base((60, 185, 150, 230)))
        self.assertEqual(code, 0, out)


class LogoTest(ComposeCase):
    def test_logos_go_on_white_tiles(self):
        code, out = self.compose("--layout", "K3", "--line1", "[MEDIUM]", "--logo", f"{self.logo}@left",
                                 "--logo", f"{self.logo}@700,400,100")
        self.assertEqual(code, 0, out)
        self.assertEqual([i["height"] for i in self.report()["logos"]], [90, 100])
        with Image.open(self.dir / "out/a.png") as made:
            self.assertEqual(made.getpixel((710, 450)), (255, 255, 255))

    def test_small_too_many_or_on_ink_fails(self):
        def args(*where):
            return ["--layout", "K4", "--line1", "[NEW]", *(a for w in where for a in ("--logo", f"{self.logo}@{w}"))]

        for expected, where, ink in (("不通过　标志高度", ["100,400,80"], []),
                                     ("不通过　标志个数", ["100,400", "300,400", "500,400"], []),
                                     ("不通过　标志 1 压墨", ["100,400"], [(150, 450, 170, 470)])):
            with self.subTest(expected):
                code, out = self.compose(*args(*where), base=self.base(*ink))
                self.assertEqual(code, 1, out)
                self.assertIn(expected, out)

    def test_k6_allows_five(self):
        slots = ("top-left", "top-right", "bottom-left", "bottom-right", "bottom")
        code, out = self.compose("--layout", "K6", "--line1", "[5] TOOLS",
                                 *(a for s in slots for a in ("--logo", f"{self.logo}@{s}")))
        self.assertEqual(code, 0, out)


class LabelTest(ComposeCase):
    def label(self, value, *ink, base=None):
        return self.compose("--layout", "K4", "--line1", "[NEW]", "--label", value, base=base or self.base(*ink))

    def test_k3_right_label_clears_the_duration_zone(self):
        code, out = self.compose("--layout", "K3", "--line1", "[NEW]",
                                 "--label", "CACHE BROKEN@right")
        self.assertEqual(code, 0, out)

    def test_label_in_a_slot_passes_and_shrinks_to_fit(self):
        code, out = self.label("/IMPLEMENT-SPEC@card1")
        self.assertEqual(code, 0, out)
        code, out = self.label("/IMPLEMENT-SPEC@40,500,200,60")
        self.assertEqual(code, 0, out)
        self.assertLess(self.report()["labels"][0]["cap_height_px"], 36)

    def test_label_below_the_minimum_height_is_refused(self):
        code, out = self.label("/IMPLEMENT-SPEC@40,500,100,60")
        self.assertEqual(code, 1, out)
        self.assertIn("低于下限", out)

    def test_label_on_ink_fails(self):
        code, out = self.label("LOW@100,400,120,50", (150, 400, 160, 460))
        self.assertEqual(code, 1, out)
        self.assertIn("不通过　标签 LOW 压墨", out)

    def test_label_on_a_flat_colour_block_passes_but_not_across_its_edge(self):
        image = Image.new("RGB", (1280, 720), PAPER)
        ImageDraw.Draw(image).ellipse((400, 300, 500, 400), fill="#FF0000")
        path = self.dir / "star.png"
        image.save(path)
        code, out = self.label("NEW@410,336,80,28:cap=24,color=#FFFFFF,on=fill", base=path)
        self.assertEqual(code, 0, out)
        code, out = self.label("NEW@470,336,80,28:cap=24,color=#FFFFFF,on=fill", base=path)
        self.assertEqual(code, 1, out)
        self.assertIn("不通过　标签 NEW 压墨", out)


class TextContrastTest(ComposeCase):
    def test_each_text_line_is_judged_on_its_own(self):
        image = Image.new("RGB", (1280, 720), PAPER)
        # 第 2 行框后那个问号的脚下换成偏暗、但还不算墨的灰
        ImageDraw.Draw(image).rectangle((200, 240, 560, 460), fill=(171, 171, 171))
        path = self.dir / "grey.png"
        image.save(path)
        template = json.loads((CHANNEL / "template.json").read_text(encoding="utf-8"))
        template["font"] = str(CHANNEL / "Anton-Regular.ttf")
        template["checks"]["min_text_contrast"] = 12
        strict = self.dir / "template.json"
        strict.write_text(json.dumps(template), encoding="utf-8")
        code, out = self.compose("--template", str(strict), "--layout", "K5", "--line1", "ON", "--line2", "[MAX]?",
                                 base=path)
        self.assertEqual(code, 1, out)
        self.assertIn("通过　大字对比度（第 1 行）", out)
        self.assertIn("不通过　大字对比度（第 2 行）", out)


if __name__ == "__main__":
    unittest.main()
