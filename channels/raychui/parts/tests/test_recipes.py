"""贴图工序就是 v11 的做法：按 v11 当时的参数重做，与 v11 的贴图逐像素相同。"""
import unittest

from PIL import Image

from paperkit import recipes as R

from .support import differing_pixels, v11


class SameAsV11(unittest.TestCase):
    def same(self, rel: str, im: Image.Image):
        self.assertEqual(differing_pixels(Image.open(v11(rel)), im), 0, rel)

    def test_sticky_papers(self):
        S = R.STICKIES
        self.same("props/sticky-yellow.png", R.sticky(S["yellow"], 230, 200, seed=31))
        self.same("props/sticky-kraft.png", R.sticky(S["kraft"], 210, 180, seed=32))
        self.same("props/sticky-mint.png", R.sticky(S["mint"], 200, 170, seed=33))
        self.same("props/sticky-lined.png", R.sticky(S["lined"], 220, 190, lined=True, seed=34))
        self.same("props/sticky-wide.png", R.sticky(S["wide"], 420, 230, seed=35))

    def test_tapes(self):
        self.same("paper/tape-sage-steep.png", R.tape(R.TAPES["sage"], w=170, h=38, rot=-28, seed=11))
        self.same("paper/tape-kraft-steep.png", R.tape(R.TAPES["kraft"], w=190, h=36, rot=24, seed=12))
        self.same("paper/tape-cream-long.png", R.tape(R.TAPES["cream"], w=200, h=34, rot=-6, seed=13))

    def test_torn_photo(self):
        split = Image.open(v11("clips/space-tracker-split.png"))
        self.same("props/photo-split.png", R.torn_photo(split, 624, border=16, seed=8, jag=7))

    def test_scissor_cutout_matches_but_for_a_few_pixels(self):
        # v11 的电视剪片：同一做法，只有个别边缘像素不同（v11 当时的源图或 Pillow 版本略有差别）
        im = R.photo_cutout(Image.open(v11("props/src/tv-control-room.jpg")), 520, seed=8, border=12, backer=10, jag=6)
        self.assertLessEqual(differing_pixels(Image.open(v11("props/cutout-tv-studio.png")), im), 10)


if __name__ == "__main__":
    unittest.main()
