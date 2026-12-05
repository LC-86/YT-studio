"""parts make：换文字、颜色、图片就出新贴图，不改代码。"""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from .support import differing_pixels, parts, v11


class Make(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="parts-test-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def make(self, *args):
        r = parts("make", *args)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_stamp_text_changes_the_stamp(self):
        a = self.make("stamp", "--text", "DRAFT", "--ink", "red", "--out", str(self.tmp / "a.png"))
        b = self.make("stamp", "--text", "SHIPPED", "--ink", "red", "--out", str(self.tmp / "b.png"))
        self.assertGreater(b["size"][0], a["size"][0])
        c = self.make("stamp", "--shape", "oval", "--text", "12 DEC", "--text", "2026", "--ink", "#1B2A4A",
                      "--out", str(self.tmp / "c.png"))
        self.assertGreater(c["size"][1], a["size"][1])

    def test_rect_stamp_takes_one_line(self):
        r = parts("make", "stamp", "--text", "A", "--text", "B", "--out", str(self.tmp / "x.png"))
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("oval", r.stderr)

    def test_edge_styles(self):
        src = v11("clips/pcb-demo.png")
        t = self.make("edge", "--style", "torn", "--in", str(src), "--width", "300", "--out", str(self.tmp / "t.png"))
        s = self.make("edge", "--style", "scissor", "--in", str(src), "--width", "300", "--out", str(self.tmp / "s.png"))
        for info in (t, s):
            w = info["window"]
            self.assertEqual(w["width"], 300)
            self.assertLess(w["x"] + w["width"], info["size"][0])
            self.assertLess(w["y"] + w["height"], info["size"][1])
        # 窗口里就是原图内容（撕边和投影只在外圈）
        im = Image.open(self.tmp / "s.png").convert("RGBA")
        w = s["window"]
        inner = im.crop((w["x"] + 2, w["y"] + 2, w["x"] + w["width"] - 2, w["y"] + w["height"] - 2))
        self.assertEqual(inner.getextrema()[3], (255, 255))

    def test_diecut_needs_a_cut_out(self):
        r = parts("make", "edge", "--style", "diecut", "--in", str(v11("props/src/ink-camera.jpg")), "--out", str(self.tmp / "d.png"))
        self.assertNotEqual(r.returncode, 0)
        d = self.make("edge", "--style", "diecut", "--in", str(v11("clips/app-icon.png")), "--height", "200",
                      "--out", str(self.tmp / "d.png"))
        self.assertGreater(d["size"][1], 200)

    def test_edge_scale_1_is_byte_identical_to_no_scale(self):
        src = v11("clips/pcb-demo.png")
        for style, extra in (("torn", ["--width", "300"]), ("scissor", ["--width", "300"]), ("diecut", ["--height", "200"])):
            if style == "diecut":
                src = v11("clips/app-icon.png")
            self.make("edge", "--style", style, "--in", str(src), *extra, "--seed", "7", "--out", str(self.tmp / f"{style}-a.png"))
            self.make("edge", "--style", style, "--in", str(src), *extra, "--seed", "7", "--scale", "1", "--out", str(self.tmp / f"{style}-b.png"))
            self.assertEqual((self.tmp / f"{style}-a.png").read_bytes(), (self.tmp / f"{style}-b.png").read_bytes(), style)

    def test_edge_scale_2_matches_scale_1_when_shrunk(self):
        import numpy as np

        for style, name, extra in (("torn", "clips/pcb-demo.png", ["--width", "300"]), ("scissor", "clips/pcb-demo.png", ["--width", "300"]),
                                   ("diecut", "clips/app-icon.png", ["--height", "200"])):
            small = Image.open(v11(name)).convert("RGBA")
            if style == "diecut":
                ratio = 200 / small.height
                small = small.resize((round(small.width * ratio), 200), Image.Resampling.LANCZOS)
            else:
                small = small.resize((300, round(300 * small.height / small.width)), Image.Resampling.LANCZOS)
            big = small.resize((small.width * 2, small.height * 2), Image.Resampling.LANCZOS)
            small.save(self.tmp / "small.png")
            big.save(self.tmp / "big.png")
            one = self.make("edge", "--style", style, "--in", str(self.tmp / "small.png"), *extra, "--seed", "7", "--out", str(self.tmp / "one.png"))
            # 大图按 2 倍放进去；--width/--height 仍写原尺寸的数
            two = self.make("edge", "--style", style, "--in", str(self.tmp / "big.png"), *extra, "--seed", "7", "--scale", "2", "--out", str(self.tmp / "two.png"))
            self.assertAlmostEqual(two["size"][0] / one["size"][0], 2, delta=0.02, msg=style)
            self.assertAlmostEqual(two["size"][1] / one["size"][1], 2, delta=0.02, msg=style)
            a = Image.open(self.tmp / "one.png").convert("RGBA")
            b = Image.open(self.tmp / "two.png").convert("RGBA").resize(a.size, Image.Resampling.LANCZOS)
            diff = np.abs(np.asarray(a).astype(int) - np.asarray(b).astype(int)).mean()
            self.assertLess(diff, 5.0, f"{style} mean abs diff {diff:.2f}")  # 撕口、投影边缘的抗锯齿差别占大头
            # 撕口形状不变：不透明区域的轮廓几乎重合
            ma, mb = np.asarray(a)[..., 3] > 127, np.asarray(b)[..., 3] > 127
            self.assertLess((ma != mb).mean(), 0.01, style)

    def test_sticky_and_tape_colors(self):
        a = self.make("sticky", "--color", "mint", "--out", str(self.tmp / "a.png"))
        b = self.make("sticky", "--color", "#F6C1C1", "--out", str(self.tmp / "b.png"))
        self.assertEqual(a["size"], b["size"])
        self.assertGreater(differing_pixels(Image.open(a["out"]), Image.open(b["out"])), 1000)
        self.make("tape", "--color", "#9CC3D5", "--length", "120", "--angle", "12", "--out", str(self.tmp / "t.png"))

    def test_clip_frames(self):
        out = self.tmp / "clip"
        c = self.make("clip", "--in", str(v11("clips/src-v5/earth-orbit-loop.mp4")), "--size", "160x90", "--seconds", "0.5",
                      "--out", str(out))
        self.assertEqual(c["count"], 30)
        self.assertEqual(len(list(out.glob("f-*.png"))), 30)
        with Image.open(out / "f-029.png") as im:
            self.assertEqual(im.size, (160, 90))


if __name__ == "__main__":
    unittest.main()
