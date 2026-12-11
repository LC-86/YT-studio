import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

from checkkit import baseline_cover, film
from checkkit.episode import Episode
from checkkit.report import RuleResult
from checkkit.rules import caption_safe_area


def episode(y):
    station = {"id": "card", "region": {"x": 500, "y": 0, "width": 400, "height": 720},
               "elements": [{"type": "image", "x": 80, "y": y, "width": 120, "height": 60}]}
    route = {"duration": 1, "camera": {"keys": [{"t": 0, "x": 640, "y": 360, "scale": 1}]}}
    cue = {"start": 0, "end": 1, "lines": [[{"text": "caption"}]]}
    return Episode(Path("."), {"stations": [station]}, route, {"sentences": [cue]})


class CaptionGeometry(unittest.TestCase):
    def test_station_position_and_tape(self):
        self.assertEqual(caption_safe_area(episode(640)).status, "fail")
        self.assertEqual(caption_safe_area(episode(240)).status, "pass")

    def test_rotated_group_with_camera_movement(self):
        ep = episode(640)
        el = ep.layout["stations"][0]["elements"][0]
        el.update(type="group", rotate=-4, style={"transformOrigin": "0% 100%"})
        ep.route["camera"]["keys"] += [{"t": 0.8, "x": 1280, "y": 360, "scale": 1.2}]
        result = caption_safe_area(ep)
        self.assertEqual(result.status, "fail")
        self.assertLess(result.problems[0].end, .8)

    def test_missing_size_needs_review(self):
        ep = episode(640)
        del ep.layout["stations"][0]["elements"][0]["height"]
        self.assertEqual(caption_safe_area(ep).status, "manual")

    def test_inactive_image(self):
        ep = episode(640)
        ep.layout["stations"][0]["elements"][0]["show"] = [{"from": 1}]
        self.assertEqual(caption_safe_area(ep).status, "pass")

    def test_missing_geometry_and_comparison(self):
        caption = RuleResult("caption-safe-area", 7, "字幕")
        with patch.object(film, "check_one_take"):
            film.check_film(episode(0), Path("."), Path("."), [RuleResult("one-take", 1, ""), caption])
        self.assertEqual(caption.status, "skipped")

    def test_edge_crossing(self):
        empty = np.full((4, 4), 255)
        edge = empty.copy()
        edge[0, 1] = 30
        self.assertEqual(baseline_cover.edge_segments([edge, empty]), (2, [], [[0, 0]]))
        self.assertEqual(baseline_cover.edge_segments([edge]), (1, [[0, 0]], []))
        self.assertEqual(baseline_cover.edge_segments([empty] + [edge]*46)[1], [[1, 46]])

    def test_tape_propagates_mismatch(self):
        ep = episode(640)
        args = SimpleNamespace(cmd="tape", data=".", video="film", assets=None)
        mismatch = film.V.CaptionFrame(0, None, 0, 0, mismatch=True)
        with (patch.object(Episode, "load", return_value=ep),
              patch.object(film.V, "probe", return_value=film.V.VideoInfo(1280, 720, 60, 60, 1, True)),
              patch.object(film.V, "caption_free_variants", return_value=({}, {})),
              patch.object(film.V, "render_variant"), patch.object(film.V, "caption_coverage", return_value=[mismatch])):
            self.assertFalse(baseline_cover.check(args)["passed"])
