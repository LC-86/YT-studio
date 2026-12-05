"""前景小炸（片尾结束语，route.front）：规则 1 扣掉他占的画面再比帧差，规则 7 在他出场后不查。没有前景小炸时一切照旧。"""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

import numpy as np

from checkkit import video as V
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
        keep = (0, V.keep_mask((160, 0, 320, 180), 320, 180))
        masked = [round(t * 60) for t, _, _ in V.find_cuts(video, keep)]
        self.assertEqual(masked, [60])

    def test_keep_mask_is_false_inside_the_box(self):
        keep = V.keep_mask((960, 0, 1920, 540), 1920, 1080)
        self.assertEqual(keep.shape, (V.CUT_H, V.CUT_W))
        self.assertFalse(keep[0, V.CUT_W - 1])
        self.assertTrue(keep[V.CUT_H - 1, 0])
        self.assertEqual(int(keep.sum()), V.CUT_W * V.CUT_H - (V.CUT_W // 2) * (V.CUT_H // 2))


if __name__ == "__main__":
    unittest.main()
