import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from PIL import Image

from checkkit.baseline_cover import edge_segments
from checkkit.material import audit, traffic, LIGHTS
from checkkit.rules import canvas_aspect_16_9


class Material(unittest.TestCase):
    def test_color(self):
        stroke = {"stroke": "#FFD23F"}
        self.assertFalse(audit({"stations": [[stroke]*2, [stroke]*2]}, {}))
        self.assertIn("T5", audit({"stations": [[stroke]*3]}, {})[0])
        for color in ("coral", "#D97757", "#B23A2B"):
            item = dict(background=color, width=400)
            self.assertIn("T6", audit({"stations": [item]}, {})[0])
            item["id"] = "banner" if color == "#B23A2B" else "C-square-L"
            self.assertFalse(audit({"stations": [item]}, {}))

    def test_rotate(self):
        for kind, width, low, high in [("card", 300, .5, 2.5), ("note", 250, 1, 5), ("sticker", 80, 3, 20)]:
            for angle in (low, -high, 0, high+.1):
                item = dict(type=kind, width=width, rotate=angle)
                self.assertEqual(bool(audit({"stations": [item]}, {})), angle == 0 or angle > high)

    def test_decor(self):
        for y in (200, 870):
            self.assertEqual(bool(audit({"stations": [], "decor": [dict(y=y, height=20)]}, {})), y == 870)

    def test_lights(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "ui.png"
            for colors in (LIGHTS, LIGHTS[::-1], ((100, 100, 100),)*3):
                Image.fromarray(np.array([colors], dtype=np.uint8)).save(path)
                self.assertEqual(traffic(path), colors == LIGHTS)

    def test_canvas(self):
        for width in (1920, 1080):
            ep = SimpleNamespace(layout=dict(canvas=dict(width=width, height=1080)), duration=1)
            self.assertEqual(canvas_aspect_16_9(ep).status == "pass", width == 1920)

    def test_front(self):
        frames = np.zeros((3, 8, 8))
        self.assertEqual(edge_segments(frames, 1/60), (3, [[0, 0]], []))
        self.assertEqual(edge_segments(frames)[1], [[0, 2]])


class PreRender(unittest.TestCase):
    def test_opening(self):
        from checkkit.rules import opening_frame_v01
        card = dict(type="image", x=790, y=440, width=340, height=200)
        station = dict(region=dict(x=0, y=0), elements=[])
        ep = SimpleNamespace(frame_w=1920, frame_h=1080, layout=dict(stations=[station], decor=[card]*5),
                             camera_at=lambda t: (960, 540, 1), view_of=lambda *args: (0, 0, 1920, 1080))

        def problems(*items):
            station["elements"] = list(items)
            return opening_frame_v01(ep).problems

        self.assertFalse(problems(*([card]*4), dict(card, show=[{"from": 1}])))
        self.assertTrue(problems(*([card]*5)))
        self.assertTrue(problems(dict(card, x=20)))
        self.assertTrue(problems(dict(card, width=339)))
        self.assertTrue(problems())
        self.assertFalse(problems(dict(card, x=1270)))

    def test_sweep_contract(self):
        from checkkit.criteria import format_element_id, SWEEP_PAN_SPEED_720
        self.assertEqual(SWEEP_PAN_SPEED_720, 135.0)
        self.assertEqual(format_element_id("s", "tip"), "tip")

    def test_auto_images(self):
        from checkkit.material import inspect
        with tempfile.TemporaryDirectory() as root:
            data = Path(root) / "data"
            data.mkdir()
            (data / "layout.json").write_text('{"stations":[]}')
            assets = data.parent / "assets" / "nested"
            assets.mkdir(parents=True)
            image = Image.new("RGB", (3, 1))
            image.save(assets / "paper.png")
            self.assertFalse(inspect(data))
            image.save(assets / "Terminal.PNG")
            self.assertIn("M1/R15", inspect(data)[0])
            self.assertFalse(inspect(data, no_images=True))
            image.putdata(LIGHTS)
            image.save(assets / "Terminal.PNG")
            self.assertFalse(inspect(data))
            (data / "assets").mkdir()
            Image.new("RGB", (3, 1)).save(data / "assets/浏览器.png")
            self.assertTrue(inspect(data))
