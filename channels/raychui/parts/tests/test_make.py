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
