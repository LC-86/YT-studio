"""parts make plane：纸飞机道具（01-page-three #13）。可重跑、两层对齐、方格纸面、挂法随小炸显示高变。"""
import filecmp
import json
import shutil
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from paperkit import plane

from .support import parts


class Plane(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="parts-plane-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def make(self, out, *args):
        r = parts("make", "plane", "--out", str(out), *args)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_rerun_gives_the_same_files(self):
        a = self.make(self.tmp / "a")
        b = self.make(self.tmp / "b")
        self.assertEqual(a["items"], b["items"])
        for name in ("front.png", "back.png"):
            self.assertTrue(filecmp.cmp(self.tmp / "a" / name, self.tmp / "b" / name, shallow=False), name)

    def test_two_layers_of_one_size_at_least_twice_700_wide(self):
        info = self.make(self.tmp / "p")
        front, back = (Image.open(self.tmp / "p" / n) for n in ("front.png", "back.png"))
        self.assertEqual(front.size, back.size)
        self.assertEqual(list(front.size), info["size"])
        self.assertGreaterEqual(front.width, 1400)  # 1080 高画面里最大显示约 700，不放大
        fa, ba = np.array(front)[..., 3] > 0, np.array(back)[..., 3] > 0
        # 远侧机翼在上、在后；机身和近侧机翼在下、在前；两层只在折痕一带（两层都描了这道线）相叠
        self.assertLess(np.nonzero(ba.any(axis=1))[0].min(), np.nonzero(fa.any(axis=1))[0].min())
        self.assertGreater(np.nonzero(fa.any(axis=1))[0].max(), np.nonzero(ba.any(axis=1))[0].max())
        self.assertLess((fa & ba).sum(), 0.15 * fa.sum())

    def test_grid_paper_with_ink_outline(self):
        front, back, _ = plane.paper_plane(1400)
        a = np.array(front).astype(int)
        inside = a[..., 3] == 255
        rgb = a[..., :3]
        grid = inside & (rgb[..., 2] - rgb[..., 0] > 15) & (rgb.max(axis=2) > 150)  # 淡蓝灰的格线
        paper = inside & (rgb.min(axis=2) > 225)
        self.assertGreater(grid.sum(), 0.03 * inside.sum())
        self.assertGreater(paper.sum(), 0.4 * inside.sum())
        self.assertGreater(plane.ink_ratio(front), 0.01)
        self.assertGreater(plane.ink_ratio(back), 0.005)

    def test_hung_on_his_feet_and_scaled_with_his_height(self):
        a = self.make(self.tmp / "a", "--zig-height", "500")["items"]
        b = self.make(self.tmp / "b", "--zig-height", "250")["items"]
        self.assertEqual(a["anchor"], "feet")
        for k in ("width", "dx", "dy"):
            self.assertAlmostEqual(b[k] * 2, a[k], delta=0.02)
        self.assertEqual(a["transformOrigin"], b["transformOrigin"])
        # 宽约为小炸身高的 1.5 倍（身高约 207 引擎单位；显示高 500 时 1 单位 = 2.8 × 500 / 874 画布像素）
        self.assertAlmostEqual(a["width"] / (207 * 2.8 * 500 / 874), 1.6, delta=0.15)


if __name__ == "__main__":
    unittest.main()
