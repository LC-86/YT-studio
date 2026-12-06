"""Taking actions by name, facing and walk distance, through the public `zig` command."""
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from tests.support import run, take

ACTIONS = ["point", "present", "talk", "walk", "push", "panic", "oops", "think", "cheer", "wave", "idle"]
LIBRARY = Path(__file__).resolve().parents[1] / "library"


def pixels(out, frame):
    return np.array(Image.open(out / frame["file"]).convert("RGBA"))


def shoe_xs(rgba):
    """x centres (sprite px) of the shoes near the lowest ink row, or None while the two shoes overlap."""
    ink = (rgba[..., 3] > 200) & (rgba[..., :3].max(axis=2) < 90)
    ys, xs = np.nonzero(ink)
    band = np.sort(xs[ys >= ys.max() - 12])
    groups = np.split(band, np.nonzero(np.diff(band) > 8)[0] + 1)
    if any(g.max() - g.min() > 70 for g in groups):  # one shoe is ~60 px wide here; wider means two merged
        return None
    return [float(g.mean()) for g in groups]


class TakeByName(unittest.TestCase):
    def test_every_action_taken_alone_comes_whole_from_the_library(self):
        for action in ACTIONS:
            for facing in ("right", "left"):
                with self.subTest(action=action, facing=facing), tempfile.TemporaryDirectory() as tmp:
                    args = ["--action", action, "--facing", facing, "--out", tmp]
                    args += ["--distance", "300"] if action == "walk" else ["--duration", "2"]
                    got = take(args)
                    self.assertTrue(got["frames"])
                    self.assertEqual({f["source"] for f in got["frames"]}, {"library"})
                    self.assertEqual({f["action"] for f in got["frames"]}, {action})


    def test_an_episode_action_outside_the_library_is_drawn_on_take(self):
        # 01-page-three（#12）新做的 slap：能按名字取用，库里没有它的片段，当场补画；库清单不收它
        with tempfile.TemporaryDirectory() as tmp:
            got = take(["--action", "slap", "--facing", "left", "--duration", "1.5", "--out", tmp])
            self.assertEqual({f["action"] for f in got["frames"]}, {"slap"})
            self.assertIn("drawn", {f["source"] for f in got["frames"]})
        clips = json.loads((LIBRARY / "clips.json").read_text())["clips"]
        self.assertNotIn("slap", clips)


NEW_IN_13 = ["flip", "cover", "shrug", "surprise", "nod"]  # 01-page-three 全片（#13）新做和新登记的动作


class EpisodeActions(unittest.TestCase):
    def test_new_actions_are_taken_alone_both_ways_and_drawn_on_take(self):
        clips = json.loads((LIBRARY / "clips.json").read_text())["clips"]
        for action in NEW_IN_13:
            self.assertFalse({f"{action}:right", f"{action}:left"} & set(clips))  # 库清单不收（收库时再定）
            for facing in ("right", "left"):
                with self.subTest(action=action, facing=facing), tempfile.TemporaryDirectory() as tmp:
                    got = take(["--action", action, "--facing", facing, "--duration", "1.5", "--out", tmp])
                    self.assertEqual(len(got["frames"]), 45)
                    self.assertEqual({f["action"] for f in got["frames"]}, {action})
                    self.assertEqual({f["facing"] for f in got["frames"]}, {facing})
                    self.assertEqual({f["source"] for f in got["frames"]}, {"drawn"})

    def test_new_actions_are_taken_from_a_track(self):
        doc = {"fps": 30, "end": 9.0, "actions": [
            {"at": 0.0, "action": "idle"},
            {"at": 0.5, "action": "flip", "facing": "right"},
            {"at": 2.0, "action": "walk", "facing": "left", "distance": 200},
            {"at": 3.5, "action": "cover", "facing": "left"},
            {"at": 5.0, "action": "shrug", "facing": "right"},
            {"at": 6.0, "action": "surprise", "facing": "left"},
            {"at": 7.0, "action": "nod", "facing": "right"},
        ]}
        with tempfile.TemporaryDirectory() as tmp:
            track = Path(tmp) / "track.json"
            track.write_text(json.dumps(doc))
            got = take(["--track", str(track), "--out", str(Path(tmp) / "out")])
            taken = [(a["action"], a["facing"], a["start"]) for a in got["actions"]]
            self.assertEqual(taken, [(a["action"], a.get("facing", "right"), a["at"]) for a in doc["actions"]])
            self.assertEqual(len(got["frames"]), 270)
            for a in got["actions"]:
                frames = [f for f in got["frames"] if a["firstFrame"] <= f["frame"] < a["lastFrame"]]
                self.assertEqual({(f["action"], f["facing"]) for f in frames}, {(a["action"], a["facing"])})

    def test_flip_and_cover_work_a_sheet_with_both_hands_in_front_on_the_side_he_faces(self):
        # The canvas hangs a sheet on the hands: at the sheet's lower edge (flip 0.2 s, cover pressed 0.5 s) both
        # hands are level and apart on the side he faces, one crossing in front of him; up at his chin (flip done
        # 0.6 s, cover taking it 0.2 s) they are a good 80 sprite px higher.
        for facing, sign in (("right", 1), ("left", -1)):
            with tempfile.TemporaryDirectory() as a:
                rest = take(["--action", "idle", "--facing", facing, "--duration", "1", "--out", a])["frames"][0]
                middle = sum(x for x, _ in rest["hands"].values()) / 2  # the middle of his body (sprite px)
            for action, low_at, high_at in (("flip", 0.2, 0.6), ("cover", 0.5, 0.2)):
                with self.subTest(action=action, facing=facing), tempfile.TemporaryDirectory() as tmp:
                    frames = take(["--action", action, "--facing", facing, "--duration", "1.5", "--out", tmp])["frames"]
                    low, high = frames[round(low_at * 30)]["hands"], frames[round(high_at * 30)]["hands"]
                    for hands in (low, high):
                        self.assertTrue(all(sign * (x - middle) > 10 for x, _ in hands.values()), hands)
                    self.assertLess(abs(low["L"][1] - low["R"][1]), 10)
                    self.assertGreater(abs(low["L"][0] - low["R"][0]), 60)
                    self.assertGreater(min(y for _, y in low.values()) - max(y for _, y in high.values()), 80)


class Facing(unittest.TestCase):
    def test_facing_left_turns_the_pose_but_draws_the_same_head(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            right = take(["--action", "idle", "--facing", "right", "--duration", "1", "--out", a])
            left = take(["--action", "idle", "--facing", "left", "--duration", "1", "--out", b])
            r, l = pixels(Path(a), right["frames"][15]), pixels(Path(b), left["frames"][15])
            head = (slice(150, 470), slice(120, 520))  # hair, glasses, ears, teeth: never mirrored
            self.assertTrue(np.array_equal(r[head], l[head]))
            self.assertFalse(np.array_equal(r, l))

    def test_pointing_reaches_the_side_he_faces(self):
        reach = {}
        for facing in ("right", "left"):
            with tempfile.TemporaryDirectory() as tmp:
                got = take(["--action", "point", "--facing", facing, "--duration", "1.5", "--out", tmp])
                arms = pixels(Path(tmp), got["frames"][-1])[540:600, :, 3] > 200  # below the head: arms only
                xs = np.nonzero(arms)[1]
                reach[facing] = (xs.min(), xs.max())
        self.assertGreater(reach["right"][1] - reach["left"][1], 100)  # the arm goes out to the right...
        self.assertGreater(reach["right"][0] - reach["left"][0], 100)  # ...or to the left


class Walk(unittest.TestCase):
    def check_walk(self, facing, distance, dy=0.0):
        with tempfile.TemporaryDirectory() as tmp:
            args = ["--action", "walk", "--facing", facing, "--distance", str(distance), "--out", tmp]
            if dy:
                args += ["--dy", str(dy)]
            got = take(args)
            frames, k = got["frames"], got["spriteScale"]
            sign = 1 if facing == "right" else -1
            # Arrives exactly, in the direction he faces.
            self.assertAlmostEqual(frames[-1]["x"], sign * distance, places=2)
            self.assertAlmostEqual(frames[-1]["y"], dy, places=2)
            self.assertEqual(got["actions"][0]["moved"], [round(sign * distance, 3), round(dy, 3)])
            # While striding (past the first 0.3 s, before the stop), one shoe stays put on the page every frame.
            walking = frames[9:-8]
            self.assertGreater(len(walking), 20)
            worst, measured = 0.0, 0
            for a, b in zip(walking, walking[1:]):
                sa, sb = shoe_xs(pixels(Path(tmp), a)), shoe_xs(pixels(Path(tmp), b))
                if sa is None or sb is None:
                    continue
                xa = [x + a["x"] / k for x in sa]
                xb = [x + b["x"] / k for x in sb]
                worst = max(worst, min(abs(p - q) for p in xa for q in xb))
                measured += 1
            self.assertGreater(measured, len(walking) // 3)
            self.assertLess(worst, 1.5, "a planted shoe slid on the page (sprite px)")

    def test_walk_right_any_distance_without_sliding(self):
        self.check_walk("right", 437.5)

    def test_walk_left_downhill_without_sliding(self):
        self.check_walk("left", 260, dy=40)


class Manifest(unittest.TestCase):
    def test_library_files_that_differ_from_the_manifest_are_errors(self):
        real = Path(os.environ["RAYCHUI_MEDIA_ROOT"]) / "zig" / "frames"
        clips = json.loads((LIBRARY / "clips.json").read_text())["clips"]
        changed, gone = clips["idle:right"]["frames"][0], clips["wave:right"]["frames"][0]
        with tempfile.TemporaryDirectory() as root:
            frames = Path(root) / "zig" / "frames"
            frames.mkdir(parents=True)
            for f in real.glob("*.png"):
                if f.stem == changed:
                    shutil.copyfile(f, frames / f.name)
                    with open(frames / f.name, "ab") as fh:
                        fh.write(b"x")
                elif f.stem != gone:
                    (frames / f.name).symlink_to(f)
            env = {**os.environ, "RAYCHUI_MEDIA_ROOT": root}
            verify = run(["verify"], check=False, env=env)
            self.assertEqual(verify.returncode, 1)
            self.assertIn(f"differs {frames / (changed + '.png')}", verify.stdout)
            self.assertIn(f"missing {frames / (gone + '.png')}", verify.stdout)
            with tempfile.TemporaryDirectory() as out:
                bad = run(["take", "--action", "idle", "--duration", "1", "--out", out], check=False, env=env)
                self.assertNotEqual(bad.returncode, 0)
                self.assertIn("differs from the manifest", bad.stderr)

    def test_the_library_on_this_machine_matches_its_manifest(self):
        got = run(["verify"], check=False)
        self.assertEqual(got.returncode, 0, got.stdout)


if __name__ == "__main__":
    unittest.main()
