"""Walks whose speed is set by the route: a distance to cover in a fixed time.

The library adapts cadence and stride so the planted foot stays put; outside the range it can adapt, Zig slides
(as in v11) and the walk is flagged."""
import json
import tempfile
import unittest
from pathlib import Path

from tests.support import take
from tests.test_actions import pixels, shoe_xs

DEFAULT_SPEED = 186  # canvas px/s of the library walk at v11 size (CATALOG.md: about 188)


def take_track(doc, tmp):
    track = Path(tmp) / "track.json"
    track.write_text(json.dumps(doc))
    return take(["--track", str(track), "--out", str(Path(tmp) / "out")])


def timed(facing, start, end, distance, total=None):
    return {"fps": 30, "end": total or end + 1.0, "actions": [
        {"at": 0.0, "action": "idle", "facing": facing},
        {"at": start, "action": "walk", "facing": facing, "distance": distance},
        {"at": end, "action": "idle", "facing": facing},
    ]}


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
            # The route sets the time: he starts and arrives when it says, and has covered exactly the distance.
            self.assertEqual((walk["start"], walk["end"]), (start, end))
            arrive = round(end * 30)
            by_frame = {f["frame"]: f for f in frames}
            self.assertAlmostEqual(by_frame[arrive]["x"], sign * distance, places=2)
            self.assertNotAlmostEqual(by_frame[arrive - 1]["x"], sign * distance, places=0)
            self.assertAlmostEqual(frames[-1]["x"], sign * distance, places=2)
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

    def test_too_fast_to_keep_the_feet_planted_slides_but_still_arrives_on_time(self):
        with tempfile.TemporaryDirectory() as tmp:
            got = take_track(timed("right", 1.0, 2.9, 960, total=4.0), tmp)  # v11's first walk: 505 px/s
            walk = got["actions"][1]
            self.assertEqual(walk["end"], 2.9)
            self.assertTrue(walk["gait"]["slide"])
            self.assertGreater(walk["gait"]["needed"], walk["gait"]["speed"])
            by_frame = {f["frame"]: f for f in got["frames"]}
            self.assertAlmostEqual(by_frame[87]["x"], 960, places=2)


if __name__ == "__main__":
    unittest.main()
