"""给成片时：v11 原片全部通过；剪接过的成片、字幕压住内容的成片被报出，并指明时刻。

要渲染和解码视频，较慢（首次约 3 分钟，之后用缓存）。设 CHECKS_VIDEO=1 并设好 RAYCHUI_MEDIA_ROOT 才跑。
"""
import os
import unittest

from checkkit import fixtures, run_checks
from tests.support import V11_DATA, overlaps, rule, violation_dir

AUTOMATED = ["one-take", "camera-follows-zig", "reveal-has-trigger", "zig-arrives-first", "zig-in-frame-reading", "caption-safe-area"]


@unittest.skipUnless(os.environ.get("CHECKS_VIDEO") == "1" and os.environ.get("RAYCHUI_MEDIA_ROOT"), "设 CHECKS_VIDEO=1 和 RAYCHUI_MEDIA_ROOT 才跑")
class Films(unittest.TestCase):
    def test_v11_data_and_film_pass_every_rule(self):
        report = run_checks(V11_DATA, video=fixtures.v11_film(), assets=fixtures.v11_assets())
        for rid in AUTOMATED:
            with self.subTest(rule=rid):
                r = rule(report, rid)
                self.assertEqual(r.problems, [])
                self.assertEqual(r.status, "pass")
        self.assertTrue(any("成片" in n for n in rule(report, "caption-safe-area").notes))

    def test_each_film_violation_fails_only_its_rule_at_the_stated_time(self):
        for name in fixtures.names():
            fx = fixtures.load(name)
            if fx.get("needs") != "video":
                continue
            with self.subTest(violation=name):
                report = run_checks(violation_dir(name), video=fixtures.film(name), assets=fixtures.v11_assets())
                target = rule(report, fx["rule"])
                self.assertEqual(target.status, "fail")
                for window in fx["expect"]:
                    self.assertTrue(any(overlaps(p, window) for p in target.problems),
                                    f"{name}: 没有报在 {window}，报的是 {[(p.start, p.end) for p in target.problems]}")
                for r in report.rules:
                    if r.id != fx["rule"]:
                        self.assertEqual(r.problems, [], f"{name}: 不该连带 {r.id} 报问题：{r.problems}")


@unittest.skipUnless(os.environ.get("CHECKS_VIDEO") == "1" and os.environ.get("RAYCHUI_MEDIA_ROOT"), "设 CHECKS_VIDEO=1 和 RAYCHUI_MEDIA_ROOT 才跑")
class ReviewFilm(unittest.TestCase):
    def test_review_film_runs_at_original_speed_with_sound_and_a_camera_panel(self):
        import tempfile
        from pathlib import Path

        import numpy as np

        from checkkit.review import make_review
        from checkkit.video import probe, read_frames

        out = Path(tempfile.mkdtemp(prefix="review-")) / "v11-review.mp4"
        make_review(V11_DATA, fixtures.v11_film(), out)
        info = probe(out)
        self.assertEqual((info.width, info.height, info.fps), (1680, 720, 60))
        self.assertLessEqual(abs(info.frames - 2280), 1)
        self.assertTrue(info.has_audio)
        # 面板在镜头平移时变化：0 秒和 7 秒（镜头正从钩子站移向类比站）的面板画面不同
        panel = [f for i, f in enumerate(read_frames(out, "crop=400:720:1280:0", 400, 720, 3)) if i in (0, 420)]
        self.assertEqual(len(panel), 2)
        self.assertGreater(float(np.abs(panel[0].astype(int) - panel[1].astype(int)).mean()), 1.0)


if __name__ == "__main__":
    unittest.main()
