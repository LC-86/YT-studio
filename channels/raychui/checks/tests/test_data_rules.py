"""只给本期数据时：v11 全部通过，每份违规样例只让它针对的那条规则不通过，并指明时刻。"""
import unittest

from checkkit import fixtures, run_checks
from tests.support import V11_DATA, overlaps, rule, violation_dir

DATA_RULES = ["one-take", "camera-follows-zig", "reveal-has-trigger", "zig-arrives-first", "zig-in-frame-reading", "caption-safe-area"]


class V11Passes(unittest.TestCase):
    def test_every_data_rule_passes_on_v11(self):
        report = run_checks(V11_DATA)
        for rid in DATA_RULES:
            with self.subTest(rule=rid):
                r = rule(report, rid)
                self.assertEqual(r.problems, [], f"{rid} 不该报问题")
                self.assertNotEqual(r.status, "fail")

    def test_paper_layers_is_left_for_a_human(self):
        report = run_checks(V11_DATA)
        self.assertEqual(rule(report, "paper-layers").status, "manual")


class EachViolationIsCaught(unittest.TestCase):
    def test_each_violation_fails_only_its_rule_at_the_stated_time(self):
        for name in fixtures.names():
            fx = fixtures.load(name)
            if fx.get("needs") == "video":
                continue
            with self.subTest(violation=name):
                report = run_checks(violation_dir(name))
                target = rule(report, fx["rule"])
                self.assertEqual(target.status, "fail", f"{name}: {fx['rule']} 应不通过")
                for window in fx["expect"]:
                    self.assertTrue(
                        any(overlaps(p, window) for p in target.problems),
                        f"{name}: 没有报在 {window}，报的是 {[(p.start, p.end) for p in target.problems]}",
                    )
                for r in report.rules:
                    if r.id != fx["rule"]:
                        self.assertEqual(r.problems, [], f"{name}: 不该连带 {r.id} 报问题：{r.problems}")


if __name__ == "__main__":
    unittest.main()
