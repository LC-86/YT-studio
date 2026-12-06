"""The paper plane (01-page-three #13): plane_takeoff, plane_fly, plane_land, through the public `zig` command.

They are side-view acts facing the way he flies, drawn on take (not in the library), with no walking gait: the root
never moves (the route moves him, the stage does not count them as walks), and his hands grip the crease of the plane
the canvas hangs on his feet."""
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from tests.support import take

LIBRARY = Path(__file__).resolve().parents[1] / "library"
PREVIEWS = Path(__file__).resolve().parents[1] / "previews"
PLANE = ["plane_takeoff", "plane_fly", "plane_land"]
# zigkit/plane_poses.py GRIP (engine units from his feet: forward, up) in sprite px, facing right: his feet are drawn
# at sprite (289, 824) (zigkit/draw.py CX − CROP[0], GY − CROP[1]) and one engine unit is 2.8 sprite px.
GROUND = (289.0, 824.0)


def grip_px(facing_sign, fwd, up):
    return GROUND[0] + facing_sign * fwd * 2.8, GROUND[1] - up * 2.8


def ink_top(out, frame):
    a = np.array(Image.open(Path(out) / frame["file"]).convert("RGBA"))[..., 3] > 128
    return int(np.nonzero(a.any(axis=1))[0][0])


class PlaneActions(unittest.TestCase):
    def test_taken_alone_both_ways_side_on_drawn_on_take_and_never_walking(self):
        clips = json.loads((LIBRARY / "clips.json").read_text())["clips"]
        for action, secs in (("plane_takeoff", 1.2), ("plane_fly", 5.5), ("plane_land", 1.2)):
            self.assertFalse({f"{action}:right", f"{action}:left"} & set(clips))
            self.assertTrue((PREVIEWS / f"{action}.png").exists())
            for facing in ("right", "left"):
                with self.subTest(action=action, facing=facing), tempfile.TemporaryDirectory() as tmp:
                    got = take(["--action", action, "--facing", facing, "--duration", str(secs), "--out", tmp])
                    self.assertEqual(len(got["frames"]), round(secs * 30))
                    self.assertEqual({(f["action"], f["facing"]) for f in got["frames"]}, {(action, facing)})
                    self.assertEqual({f["source"] for f in got["frames"]}, {"drawn"})
                    self.assertEqual({(f["x"], f["y"]) for f in got["frames"]}, {(0.0, 0.0)})  # no gait: the route moves him
                    self.assertEqual(got["actions"][0]["moved"], [0.0, 0.0])

    def test_flying_he_grips_the_crease_in_front_of_him(self):
        for facing, sign in (("right", 1), ("left", -1)):
            with self.subTest(facing=facing), tempfile.TemporaryDirectory() as tmp:
                frames = take(["--action", "plane_fly", "--facing", facing, "--duration", "3", "--out", tmp])["frames"]
                for f in frames[::10]:
                    for hand, (fwd, up) in (("R", (28.0, 38.0)), ("L", (18.0, 38.5))):
                        x, y = f["hands"][hand]
                        gx, gy = grip_px(sign, fwd, up)
                        self.assertLess(abs(x - gx), 4, (hand, f["frame"], x, gx))
                        self.assertLess(abs(y - gy), 4, (hand, f["frame"], y, gy))

    def test_flying_sways_without_stepping(self):
        with tempfile.TemporaryDirectory() as tmp:
            frames = take(["--action", "plane_fly", "--duration", "3", "--out", tmp])["frames"]
            tops = [ink_top(tmp, f) for f in frames]
            self.assertGreater(max(tops) - min(tops), 2)  # a slow bob
            self.assertLess(max(tops) - min(tops), 30)
            self.assertGreater(len({f["file"] for f in frames}), 30)

    def test_takeoff_hops_and_lands_crouched_landing_stands_up(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            up = take(["--action", "plane_takeoff", "--duration", "1.2", "--out", a])["frames"]
            down = take(["--action", "plane_land", "--duration", "1.2", "--out", b])["frames"]
            t = lambda frames, out, s: ink_top(out, frames[round(s * 30)])
            self.assertLess(t(up, a, 0.42), t(up, a, 0.2) - 30)  # in the air at .42 s, above his crouch
            self.assertGreater(t(up, a, 1.0), t(up, a, 0.0) + 15)  # crouched in the plane at the end
            self.assertLess(t(down, b, 1.1), t(down, b, 0.0) - 15)  # standing up by the end of landing

    def test_a_flight_from_a_track(self):
        doc = {"fps": 30, "end": 10.0, "actions": [
            {"at": 0.0, "action": "idle"},
            {"at": 1.0, "action": "plane_takeoff", "facing": "left"},
            {"at": 2.2, "action": "plane_fly", "facing": "left"},
            {"at": 7.7, "action": "plane_land", "facing": "left"},
            {"at": 8.9, "action": "idle", "facing": "left"},
        ]}
        with tempfile.TemporaryDirectory() as tmp:
            track = Path(tmp) / "track.json"
            track.write_text(json.dumps(doc))
            got = take(["--track", str(track), "--out", str(Path(tmp) / "out")])
            self.assertEqual([a["action"] for a in got["actions"]], [a["action"] for a in doc["actions"]])
            self.assertEqual(len(got["frames"]), 300)
            self.assertEqual({(f["x"], f["y"]) for f in got["frames"]}, {(0.0, 0.0)})


def shadow_pixels(out, frame):
    """Pixels in the band just below his feet (sprite rows 834-844): only the ground shadow (black, alpha .08) reaches
    there, ink does not."""
    a = np.array(Image.open(Path(out) / frame["file"]).convert("RGBA"))[834:845, :, 3]
    return int((a > 0).sum())


class PlaneHasNoGroundShadow(unittest.TestCase):
    def test_plane_frames_have_no_ground_shadow_but_ordinary_ones_do(self):
        for action, secs in (("idle", 1.0), ("walk", 1.0), ("plane_takeoff", 1.2), ("plane_fly", 1.0), ("plane_land", 1.2)):
            with self.subTest(action=action), tempfile.TemporaryDirectory() as tmp:
                frames = take(["--action", action, "--duration", str(secs), "--out", tmp])["frames"]
                shadows = [shadow_pixels(tmp, f) for f in frames]
                if action.startswith("plane"):
                    self.assertEqual(max(shadows), 0)
                else:
                    self.assertTrue(all(n > 1000 for n in shadows), min(shadows))

    def test_blends_with_a_plane_act_have_no_shadow_either_way(self):
        doc = {"fps": 30, "end": 3.0, "actions": [
            {"at": 0.0, "action": "idle"}, {"at": 1.0, "action": "plane_fly"}, {"at": 2.0, "action": "idle"}]}
        with tempfile.TemporaryDirectory() as tmp:
            track = Path(tmp) / "track.json"
            track.write_text(json.dumps(doc))
            frames = take(["--track", str(track), "--out", str(Path(tmp) / "out")])["frames"]
            shadows = [shadow_pixels(Path(tmp) / "out", f) for f in frames]
            self.assertTrue(all(n > 1000 for n in shadows[:30]))  # idle
            self.assertEqual(max(shadows[30:67]), 0)  # blend in, flight, blend out (2.0 s + .22 s = frame 66)
            self.assertTrue(all(n > 1000 for n in shadows[68:]))  # idle again


if __name__ == "__main__":
    unittest.main()
