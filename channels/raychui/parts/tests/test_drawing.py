import unittest

from paperkit.drawing import Pic, paper_card, shadow, traffic
from paperkit.scene import overflow, view, zig


class DrawingTest(unittest.TestCase):
    def test_window_colors(self):
        p = Pic(80, 40)
        paper_card(p, 80, 40)
        traffic(p, 15, 20, 4, 20)
        im = p.out()
        self.assertEqual([im.getpixel((x, 40)) for x in (30, 70, 110)],
                         [(255, 95, 86, 255), (255, 189, 46, 255), (39, 201, 63, 255)])
        self.assertEqual(shadow(p).size, (256, 176))

    def test_frame_and_actor(self):
        bounds = view((80, 50, 2), 160, 100)
        self.assertEqual(bounds, (40, 25, 120, 75))
        self.assertEqual(overflow((35, 25, 120, 75), bounds), 5)
        actor = zig([(0, 80, 70)], [(0, 2, "point", "right")])
        self.assertEqual(actor["actions"][0]["action"], "point")
