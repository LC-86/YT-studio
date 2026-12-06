"""The outro (#13): its actions, and Zig drawn larger (resolution) for the foreground, through the public `zig` command.

Drawn larger must be the same drawing at a higher resolution (not the library sprite enlarged), and must leave the
library's own take untouched: resolution 1 is exactly the take without it."""
import filecmp
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from tests.support import run, take

LIBRARY = Path(__file__).resolve().parents[1] / "library"
PREVIEWS = Path(__file__).resolve().parents[1] / "previews"
OUTRO = ["jump_in", "point_buttons", "press_subscribe", "comment", "wave_big"]


def rgba(out, frame):
    return np.array(Image.open(Path(out) / frame["file"]).convert("RGBA")).astype(np.float32)


class OutroActions(unittest.TestCase):
    def test_taken_alone_both_ways_drawn_on_take_not_in_the_library(self):
        clips = json.loads((LIBRARY / "clips.json").read_text())["clips"]
        for action in OUTRO:
            self.assertFalse({f"{action}:right", f"{action}:left"} & set(clips))
            self.assertTrue((PREVIEWS / f"{action}.png").exists(), f"no preview for {action}")
            for facing in ("right", "left"):
                with self.subTest(action=action, facing=facing), tempfile.TemporaryDirectory() as tmp:
                    got = take(["--action", action, "--facing", facing, "--duration", "1.5", "--out", tmp])
                    self.assertEqual(len(got["frames"]), 45)
                    self.assertEqual({(f["action"], f["facing"]) for f in got["frames"]}, {(action, facing)})
                    self.assertEqual({f["source"] for f in got["frames"]}, {"drawn"})

    def test_gestures_go_out_on_the_side_he_faces(self):
        # pointing at the button row, the comment and the wave raise the gesturing hand to about shoulder height,
        # pressing Subscribe keeps it at mid-chest; facing left the left hand does it, mirrored.
        with tempfile.TemporaryDirectory() as a:
            rest = take(["--action", "idle", "--duration", "1", "--out", a])["frames"][0]["hands"]
        middle = (rest["L"][0] + rest["R"][0]) / 2
        for action, up in (("point_buttons", True), ("wave_big", True), ("comment", True), ("press_subscribe", False)):
            for facing, hand, sign in (("right", "R", 1), ("left", "L", -1)):
                with self.subTest(action=action, facing=facing), tempfile.TemporaryDirectory() as tmp:
                    frames = take(["--action", action, "--facing", facing, "--duration", "1.2", "--out", tmp])["frames"]
                    x, y = frames[24]["hands"][hand]
                    self.assertGreater(sign * (x - middle), 120)
                    if up:
                        self.assertLess(y, rest[hand][1] - 90)
                    else:
                        self.assertGreater(y, rest[hand][1] - 60)

    def test_the_new_wave_keeps_the_hand_below_his_ears_where_the_library_wave_hides_it(self):
        # CATALOG: the library wave lifts the hand behind his head. wave_big waves it out at the side, below the ears
        # (the ears reach down to about sprite y 500).
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            old = take(["--action", "wave", "--duration", "2", "--out", a])["frames"][6:]
            new = take(["--action", "wave_big", "--duration", "2", "--out", b])["frames"][6:]
        self.assertTrue(all(f["hands"]["R"][1] < 470 for f in old))
        self.assertTrue(all(f["hands"]["R"][1] > 500 for f in new))
        xs = [f["hands"]["R"][0] for f in new]
        self.assertGreater(max(xs) - min(xs), 15)  # and it does wave

    def test_the_gesture_strokes_show(self):
        # the pointing finger and the speech bubble are strokes on top of the engine's drawing: frames of the act
        # with them differ from the same pose without (the first frames, before they appear)
        for action, at in (("point_buttons", 0.6), ("press_subscribe", 0.6), ("comment", 0.9)):
            with self.subTest(action=action), tempfile.TemporaryDirectory() as tmp:
                frames = take(["--action", action, "--duration", "1.2", "--out", tmp])["frames"]
                ink = rgba(tmp, frames[round(at * 30)])[..., 3] > 128
                self.assertGreater(ink.sum(), (rgba(tmp, frames[0])[..., 3] > 128).sum())


class DrawnLarger(unittest.TestCase):
    TRACK = {"fps": 30, "end": 3.0, "actions": [
        {"at": 0.0, "action": "idle"}, {"at": 0.5, "action": "jump_in"}, {"at": 1.5, "action": "point_buttons", "facing": "left"},
        {"at": 2.2, "action": "talk"}]}

    def take_track(self, tmp, doc):
        path = Path(tmp) / "track.json"
        path.write_text(json.dumps(doc))
        return take(["--track", str(path), "--out", str(Path(tmp) / "out")])

    def test_resolution_one_is_the_take_without_it(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            plain = self.take_track(a, self.TRACK)
            one = self.take_track(b, {**self.TRACK, "resolution": 1})
            self.assertEqual(plain, one)
            for f in plain["frames"]:
                self.assertTrue(filecmp.cmp(Path(a) / "out" / f["file"], Path(b) / "out" / f["file"], shallow=False))

    def test_twice_the_size_is_placed_like_the_library_sprite(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            small = self.take_track(a, self.TRACK)
            big = self.take_track(b, {**self.TRACK, "resolution": 2})
            self.assertEqual(big["resolution"], 2)
            self.assertEqual(big["sprite"], {"width": 1288, "height": 1748, "anchor": [644.0, 1698.0]})
            self.assertAlmostEqual(big["spriteScale"] * 2, small["spriteScale"])
            self.assertEqual(big["actions"], small["actions"])
            for s, g in zip(small["frames"], big["frames"]):
                self.assertEqual((s["frame"], s["action"], s["x"], s["y"]), (g["frame"], g["action"], g["x"], g["y"]))
                for hand in "LR":
                    self.assertAlmostEqual(g["hands"][hand][0], 2 * s["hands"][hand][0], places=2)
                    self.assertAlmostEqual(g["hands"][hand][1], 2 * s["hands"][hand][1], places=2)
                self.assertEqual(g["source"], "drawn")

    def test_twice_the_size_is_the_same_drawing_sharper(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            small = self.take_track(a, self.TRACK)
            big = self.take_track(b, {**self.TRACK, "resolution": 2})
            for n in (0, 25, 45, 70):
                s = rgba(Path(a) / "out", small["frames"][n])
                gim = Image.open(Path(b) / "out" / big["frames"][n]["file"]).convert("RGBA")
                self.assertEqual(gim.size, (1288, 1748))
                # brought down to the library size it is the library frame, up to resampling
                down = np.array(gim.resize((644, 874), Image.LANCZOS)).astype(np.float32)
                ink = (s[..., 3] > 0) | (down[..., 3] > 0)
                self.assertLess(np.abs(down - s)[ink].mean(), 6.0)
                # and its lines are crisp where the library frame enlarged is soft: of the pixels a stroke touches, far
                # fewer are part-covered (the soft edge is about half as wide)
                g = np.array(gim)[..., 3]
                up = np.array(Image.fromarray(s.astype(np.uint8)).resize((1288, 1748), Image.LANCZOS))[..., 3]
                soft = lambda m: ((m > 20) & (m < 235)).sum() / (m > 20).sum()
                self.assertLess(soft(g), 0.75 * soft(up), (soft(g), soft(up)))

    def test_resolution_out_of_range_is_an_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = run(["take", "--action", "idle", "--duration", "1", "--resolution", "0.5", "--out", tmp], check=False)
            self.assertNotEqual(bad.returncode, 0)
            self.assertIn("resolution must be", bad.stderr)


if __name__ == "__main__":
    unittest.main()
