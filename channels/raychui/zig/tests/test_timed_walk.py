"""Walks whose speed is set by the route: a distance to cover in a fixed time.

The library adapts cadence and stride so the planted foot stays put; outside the range it can adapt, Zig slides
(as in v11) and the walk is flagged. When the walk ends in another action he stops at the route's time and settles
his feet over the blend into it, standing exactly at the distance once settled, without a hop."""
import json
import tempfile
import unittest
from pathlib import Path

from tests.support import take
from tests.test_actions import pixels, shoe_xs

DEFAULT_SPEED = 186  # canvas px/s of the library walk at v11 size (CATALOG.md: about 188)
STEP_BACK = 10.0  # canvas px: most a settling body may move back against his walk (see test_settling_never_steps_back)


def take_track(doc, tmp):
    track = Path(tmp) / "track.json"
    track.write_text(json.dumps(doc))
    return take(["--track", str(track), "--out", str(Path(tmp) / "out")])


def timed(facing, start, end, distance, total=None, then="idle", then_facing=None):
    return {"fps": 30, "end": total or end + 1.0, "actions": [
        {"at": 0.0, "action": "idle", "facing": facing},
        {"at": start, "action": "walk", "facing": facing, "distance": distance},
        {"at": end, "action": then, "facing": then_facing or facing},
    ]}


def worst_hop(out, frames, k):
    """Largest move (sprite px) of the middle of the two shoes between consecutive frames in which neither shoe stays
    where a shoe was: both feet leaving the ground at once, a hop. Stepping (one shoe stays) and the stance widening
    as he turns to the front (the shoes part about their middle) are not hops."""
    worst, measured = 0.0, 0
    for a, b in zip(frames, frames[1:]):
        sa, sb = shoe_xs(pixels(out, a)), shoe_xs(pixels(out, b))
        if not sa or not sb or len(sa) != 2 or len(sb) != 2:
            continue
        xa = [x + a["x"] / k for x in sa]
        xb = [x + b["x"] / k for x in sb]
        measured += 1
        if min(abs(p - q) for p in xa for q in xb) > 3:
            worst = max(worst, abs(sum(xb) - sum(xa)) / 2)
    return worst, measured


def worst_slide(out, frames, k):
    """Largest move (sprite px) of the planted shoe between consecutive frames, and how many pairs were measured.

    Only frames where the two shoes show apart are measured: while the swinging shoe passes the planted one they
    read as one blob whose centre lies between them."""
    worst, measured = 0.0, 0
    for a, b in zip(frames, frames[1:]):
        sa, sb = shoe_xs(pixels(out, a)), shoe_xs(pixels(out, b))
        if sa is None or sb is None or len(sa) < 2 or len(sb) < 2:
            continue
        xa = [x + a["x"] / k for x in sa]
        xb = [x + b["x"] / k for x in sb]
        worst = max(worst, min(abs(p - q) for p in xa for q in xb))
        measured += 1
    return worst, measured


class TimedWalk(unittest.TestCase):
    def check(self, facing, distance, start=0.5, end=3.0):
        with tempfile.TemporaryDirectory() as tmp:
            got = take_track(timed(facing, start, end, distance), tmp)
            frames, k = got["frames"], got["spriteScale"]
            sign = 1 if facing == "right" else -1
            walk = got["actions"][1]
            # The route sets the time: he starts and stops when it says; settled (within the 0.22 s blend into the
            # next action) he stands exactly at the distance, and stays there.
            self.assertEqual((walk["start"], walk["end"]), (start, end))
            arrive = round(end * 30)
            settled = walk["settleLast"]
            self.assertTrue(arrive < settled <= arrive + 7)
            by_frame = {f["frame"]: f for f in frames}
            self.assertAlmostEqual(by_frame[settled]["x"], sign * distance, places=2)
            self.assertAlmostEqual(walk["moved"][0], sign * distance, places=2)
            self.assertNotAlmostEqual(by_frame[arrive - 1]["x"], sign * distance, places=0)
            # stopping, his trailing foot comes up beside the other: less than a stride to settle (canvas px)
            self.assertLess(abs(by_frame[arrive]["x"] - sign * distance), walk["gait"]["stride"])
            self.assertTrue(all(abs(f["x"] - sign * distance) < 1e-3 for f in frames if f["frame"] >= settled))
            self.assertFalse(walk["gait"]["slide"])
            # Feet stay planted while striding.
            striding = [by_frame[n] for n in range(round(start * 30) + 9, arrive - 1)]
            worst, measured = worst_slide(Path(tmp) / "out", striding, k)
            self.assertGreater(measured, len(striding) // 3)
            self.assertLess(worst, 1.5, "a planted shoe slid on the page (sprite px)")
            return walk["gait"]

    def test_faster_than_the_library_walk_takes_quicker_longer_steps(self):
        gait = self.check("right", 620)  # 248 px/s
        self.assertGreater(gait["cadence"], 3.0)  # library walk: 3 steps/s
        self.assertGreater(gait["stride"], 63)  # library walk: about 63 px per step

    def test_slower_than_the_library_walk_takes_slower_shorter_steps(self):
        gait = self.check("left", 300)  # 120 px/s
        self.assertLess(gait["cadence"], 3.0)
        self.assertLess(gait["stride"], 63)

    def test_stopping_into_another_action_settles_the_feet_without_a_hop(self):
        # The blend out of the walk turns him to the front (and for "point" left, round); before the library settled,
        # the shoes jumped 20-50 sprite px together there, read as a little hop (#12 review, 27.3 s and others).
        for facing, then, then_facing in (("right", "present", "right"), ("left", "talk", "left"),
                                          ("right", "point", "left")):
            with self.subTest(facing=facing, then=then, then_facing=then_facing), tempfile.TemporaryDirectory() as tmp:
                got = take_track(timed(facing, 0.5, 2.5, 420, then=then, then_facing=then_facing), tmp)
                walk = got["actions"][1]
                by_frame = {f["frame"]: f for f in got["frames"]}
                sign = 1 if facing == "right" else -1
                self.assertAlmostEqual(by_frame[walk["settleLast"]]["x"], sign * 420, places=2)
                stop = [by_frame[n] for n in range(walk["lastFrame"] - 2, walk["settleLast"] + 4)]
                worst, measured = worst_hop(Path(tmp) / "out", stop, got["spriteScale"])
                self.assertGreaterEqual(measured, 4)
                self.assertLess(worst, 2.0, "both shoes moved together as he stopped (sprite px)")

    def test_settling_never_steps_back(self):
        # #12 v3 review 3.3: stopping into another action, Zig used to step back 25-45 screen px within 0.25 s (38.7 s:
        # front shoe +47 -> +17, back shoe -36 -> -68 canvas px), mostly where he turns round to face back the way he
        # came, and in walks given only a distance (the last part-step was spread backwards over the settling).
        # Settling, his trailing foot comes up beside the other and his body (the root) does not move back.
        # What can be left is a dip of one frame: the engine's blend keeps swinging the walk's legs, and in some
        # frames (depending on the gait and where in his stride he stops) both feet swing forward under him; keeping
        # one shoe put then eases him back up to ~8 px for that frame, where holding him would slide both shoes
        # forward together (a hop). STEP_BACK: by this measure the v3 stops the reviewer judged natural dipped 12-14
        # canvas px for a frame (51.4, 54.0, 56.0 s) and the ones flagged went back 29-52 px over 0.2 s; 10 px sits
        # under the first and far under the second (17 sprite px at v11 size).
        cases = [  # (label, track, index of the walk)
            ("timed right -> present right", timed("right", 0.5, 2.5, 420, then="present"), 1),
            ("timed left, long -> talk left", timed("left", 0.5, 4.0, 900, then="talk"), 1),
            ("timed right -> point left (turns)", timed("right", 0.5, 4.0, 900, then="point", then_facing="left"), 1),
            ("timed left -> point right (turns)", timed("left", 0.5, 2.5, 420, then="point", then_facing="right"), 1),
            ("timed right, short -> slap left (turns)",
             timed("right", 0.5, 1.6, 240, then="slap", then_facing="left"), 1),
            ("distance right -> present right", {"fps": 30, "actions": [
                {"at": 0.0, "action": "walk", "facing": "right", "distance": 437.5},
                {"action": "present", "facing": "right", "duration": 1.0}]}, 0),
            ("timed right, fast (370 px/s) -> slap left (turns)",
             timed("right", 0.5, 1.18, 250, then="slap", then_facing="left"), 1),
            ("timed right, slow (120 px/s) -> present right", timed("right", 0.5, 2.58, 250, then="present"), 1),
            ("timed right, very short (90 px) -> present right", timed("right", 0.5, 1.79, 90, then="present"), 1),
            ("distance left -> point right (turns)", {"fps": 30, "actions": [
                {"at": 0.0, "action": "walk", "facing": "left", "distance": 300},
                {"action": "point", "facing": "right", "duration": 1.0}]}, 0),
        ]
        for label, doc, w in cases:
            with self.subTest(label), tempfile.TemporaryDirectory() as tmp:
                got = take_track(doc, tmp)
                walk = got["actions"][w]
                sign = 1 if walk["facing"] == "right" else -1
                distance = doc["actions"][w]["distance"]
                if "at" in doc["actions"][w + 1]:  # timed: he still stops at the route's time
                    self.assertEqual(walk["end"], doc["actions"][w + 1]["at"])
                by_frame = {f["frame"]: f for f in got["frames"]}
                self.assertAlmostEqual(by_frame[walk["settleLast"]]["x"], sign * distance, places=2)
                along = [sign * by_frame[n]["x"] for n in range(walk["lastFrame"] - 1, walk["settleLast"] + 1)]
                back = max(max(along[:j + 1]) - x for j, x in enumerate(along))
                self.assertLess(back, STEP_BACK, f"settling, his body moved back (canvas px): {along}")

    def test_too_fast_to_keep_the_feet_planted_slides_but_still_arrives_on_time(self):
        with tempfile.TemporaryDirectory() as tmp:
            got = take_track(timed("right", 1.0, 2.9, 960, total=4.0), tmp)  # v11's first walk: 505 px/s
            walk = got["actions"][1]
            self.assertEqual(walk["end"], 2.9)
            self.assertTrue(walk["gait"]["slide"])
            self.assertGreater(walk["gait"]["needed"], walk["gait"]["speed"])
            by_frame = {f["frame"]: f for f in got["frames"]}
            self.assertAlmostEqual(by_frame[walk["settleLast"]]["x"], 960, places=2)


if __name__ == "__main__":
    unittest.main()
