import unittest
from unittest.mock import Mock, patch
from pathlib import Path

import numpy as np

from checkkit.baseline import spans
from checkkit.empty import measure
from checkkit.film import check_film
from checkkit.report import RuleResult
from tests.test_cli import check


class BaselineTests(unittest.TestCase):
    def test_baseline_cli(self):
        data = Path(__file__).resolve().parents[2] / "stage/fixtures/v11"
        result = check("baseline", "dark-fill", "--data", str(data))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("V14", result.stdout)

    def test_detects_empty_paper(self):
        rgb = np.full((270, 480, 3), [248, 245, 234], dtype=np.uint8)
        self.assertEqual(measure(rgb)["share"], 1)
        self.assertEqual(spans(np.array([False, True, True, False])), [(1, 3)])

    def test_full_render_requires_opt_in(self):
        rules = [RuleResult("one-take", 1, ""), RuleResult("caption-safe-area", 7, "")]
        with patch("checkkit.film.check_one_take"), patch("checkkit.film.check_caption_cover") as compare:
            check_film(Mock(), Path("film"), Path("assets"), rules)
            compare.assert_not_called()
            check_film(Mock(), Path("film"), Path("assets"), rules, full_compare=True)
            compare.assert_called_once()
