"""前景小炸（片尾结束语，route.front）：规则 1 扣掉他占的画面再比帧差，规则 7 在他出场后只豁免压站点内容一项。没有前景小炸时一切照旧。"""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

import numpy as np

from checkkit import film, video as V
from checkkit.episode import FPS
from checkkit.episode import Episode
from tests.support import V11_DATA
from tests.support_frame import v11_1080


def with_front(keys: list[dict], start: float = 30.0) -> Path:
    d = v11_1080()
    route = json.loads((d / "route.json").read_text())
    route["front"] = {"frame": {"width": 1920, "height": 1080}, "keys": keys,
                      "actions": [{"action": "jump_in", "facing": "left", "start": start, "end": start + 1}]}
    (d / "route.json").write_text(json.dumps(route, ensure_ascii=False))
    return d


class FrontData(unittest.TestCase):
    def test_no_front_means_nothing_changes(self):
        ep = Episode.load(V11_DATA)
        self.assertIsNone(ep.front_start)
        self.assertIsNone(ep.front_box)

    def test_box_covers_the_sprite_of_every_key_with_margin(self):
        ep = Episode.load(with_front([{"t": 30, "x": 1390, "y": 930, "height": 1010}]))
        self.assertEqual(ep.front_start, 30.0)
        w = 1010 * 644 / 874
        x0, x1 = 1390 - w / 2, 1390 + w / 2
        y1 = 930 + 0.03 * 1010
        mx = 0.05 * (x1 - x0)
        box = ep.front_box
        self.assertAlmostEqual(box[0], x0 - mx, places=3)
        self.assertAlmostEqual(box[2], x1 + mx, places=3)
        self.assertEqual(box[1], 0.0)  # 头顶超出画面，裁到 0
        self.assertGreater(box[3], y1)

    def test_hop_raises_the_box(self):
        low = Episode.load(with_front([{"t": 30, "x": 960, "y": 1000, "height": 300}])).front_box
        high = Episode.load(with_front([{"t": 30, "x": 960, "y": 1000, "height": 300, "hop": 200}])).front_box
        self.assertLess(high[1], low[1] - 150)


def tiny_video(frames: list[np.ndarray]) -> Path:
    out = Path(tempfile.mkdtemp(prefix="front-cut-")) / "v.mp4"
    h, w = frames[0].shape
    p = subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "gray", "-s", f"{w}x{h}", "-r", "60",
                        "-i", "-", "-pix_fmt", "yuv420p", "-c:v", "libx264", "-qp", "0", str(out)],
                       input=b"".join(f.tobytes() for f in frames), capture_output=True)
    if p.returncode != 0:
        raise RuntimeError(p.stderr.decode())
    return out


class FrontCuts(unittest.TestCase):
    def test_a_sudden_change_inside_the_masked_box_is_not_a_cut_but_outside_still_is(self):
        frames = []
        for i in range(80):
            f = np.full((180, 320), 120, np.uint8)
            if i >= 40:
                f[20:160, 180:300] = 250  # 右半边一块突然变白（像前景小炸一下换姿势）
            if i >= 60:
                f[100:170, 10:120] = 10  # 左下一块突然变黑（扣不到的地方）
            frames.append(f)
        video = tiny_video(frames)
        plain = [round(t * 60) for t, _, _ in V.find_cuts(video)]
        self.assertEqual(plain, [40, 60])
        local = V.find_cuts(video, window=(50, 75))
        self.assertEqual([round(t * 60) for t, _, _ in local], [60])
        keep = (0, V.keep_mask((160, 0, 320, 180), 320, 180))
        masked = [round(t * 60) for t, _, _ in V.find_cuts(video, keep)]
        self.assertEqual(masked, [60])

    def test_keep_mask_is_false_inside_the_box(self):
        keep = V.keep_mask((960, 0, 1920, 540), 1920, 1080)
        self.assertEqual(keep.shape, (V.CUT_H, V.CUT_W))
        self.assertFalse(keep[0, V.CUT_W - 1])
        self.assertTrue(keep[V.CUT_H - 1, 0])
        self.assertEqual(int(keep.sum()), V.CUT_W * V.CUT_H - (V.CUT_W // 2) * (V.CUT_H // 2))


def cf(frame: int, share: float = 0.0, mismatch: bool = False) -> V.CaptionFrame:
    return V.CaptionFrame(frame, None if mismatch else (0, 900, 100, 1000), 0, share, mismatch)


class FrontCaptionCover(unittest.TestCase):
    front = 30.0
    f0 = int(30.0 * FPS)

    def span(self, start: int, n: int = 10, share: float = 0.2) -> list[V.CaptionFrame]:
        return [cf(i, share) for i in range(start, start + n)]

    def test_cover_before_front_start_is_still_reported(self):
        runs = film.cover_runs(self.span(self.f0 - 20), self.front)
        self.assertEqual(len(runs), 1)
        self.assertEqual(runs[0][0][0], self.f0 - 20)

    def test_cover_after_front_start_is_exempt(self):
        self.assertEqual(film.cover_runs(self.span(self.f0 + 5), self.front), [])

    def test_run_straddling_front_start_only_counts_before(self):
        # 跨过起点的一段：只算起点之前的帧，不足 6 帧不报
        self.assertEqual(film.cover_runs(self.span(self.f0 - 3), self.front), [])
        self.assertEqual(len(film.cover_runs(self.span(self.f0 - 8), self.front)), 1)

    def test_without_front_everything_counts(self):
        self.assertEqual(len(film.cover_runs(self.span(self.f0 + 5), None)), 1)

    def test_mismatch_after_front_start_is_not_filtered(self):
        # mismatch 不进 cover_runs，由 check_caption_cover 照常统计；这里确认它不会被当作压内容，也不被豁免吞掉
        frames = [cf(i, mismatch=True) for i in range(self.f0 + 5, self.f0 + 15)]
        self.assertEqual(film.cover_runs(frames, self.front), [])
        self.assertEqual([f.frame for f in frames if f.mismatch], list(range(self.f0 + 5, self.f0 + 15)))


class FrontCaptionCoverFilm(unittest.TestCase):
    def test_check_caption_cover_keeps_mismatch_after_front_start(self):
        from unittest import mock
        from checkkit.report import RuleResult
        ep = Episode.load(with_front([{"t": 30, "x": 1390, "y": 930, "height": 1010}]))  # 视频函数全部 mock，不渲片
        f0 = ep.frame(ep.front_start)
        frames = [cf(i, 0.3) for i in range(f0 + 5, f0 + 20)] + [cf(i, mismatch=True) for i in range(f0 + 20, f0 + 30)]
        r = RuleResult("caption-safe-area", 7, "字幕安全区")
        with mock.patch.object(V, "caption_free_variants", return_value=({}, {})), mock.patch.object(V, "render_variant", return_value=None), \
                mock.patch.object(V, "caption_coverage", return_value=frames):
            film.check_caption_cover(ep, Path("x.mp4"), Path("."), r)
        self.assertNotEqual(r.status, "fail")  # 压内容被豁免
        self.assertEqual(r.status, "skipped")  # mismatch 照报
        self.assertTrue(any("对不上" in n for n in r.notes))
        self.assertTrue(any("豁免" in n for n in r.notes))


if __name__ == "__main__":
    unittest.main()
