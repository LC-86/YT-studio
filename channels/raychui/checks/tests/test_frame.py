"""画面尺寸从本期数据读：默认 1280×720、k=1；写 1920×1080 时 k=1.5，数据层规则结果与 v11 一致。"""
import unittest

from checkkit import fixtures, run_checks
from checkkit.episode import Episode
from tests.support import V11_DATA, violation_dir
from tests.support_frame import v11_1080


def shape(report):
    return [(r.id, r.status, [(p.start, p.end) for p in r.problems]) for r in report.rules]


class FrameSize(unittest.TestCase):
    def test_default_is_1280x720(self):
        ep = Episode.load(V11_DATA)
        self.assertEqual((ep.frame_w, ep.frame_h, ep.k), (1280, 720, 1))

    def test_frame_in_route_is_read(self):
        ep = Episode.load(v11_1080())
        self.assertEqual((ep.frame_w, ep.frame_h, ep.k), (1920, 1080, 1.5))


class Invariance(unittest.TestCase):
    def test_1080_data_gives_the_same_data_rule_results_as_v11(self):
        base = run_checks(V11_DATA)
        big = run_checks(v11_1080())
        self.assertEqual(shape(big), shape(base))
        self.assertTrue(all(r.problems == [] for r in big.rules))

    def test_violations_are_reported_at_the_same_times_in_1080(self):
        """违规样例也一样：失败的规则和时间段不因画面尺寸变化。"""
        for name in fixtures.names():
            if fixtures.load(name).get("needs") == "video":
                continue
            with self.subTest(violation=name):
                src = violation_dir(name)
                self.assertEqual(shape(run_checks(v11_1080(src=src))), shape(run_checks(src)))


if __name__ == "__main__":
    unittest.main()
