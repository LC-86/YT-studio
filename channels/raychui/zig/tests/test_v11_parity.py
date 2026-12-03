"""Zig taken from the action library in v11's order must equal the approved v11 frames, pixel for pixel.

The oracle is the v11 Zig sequence (1140 PNGs, 30 fps). Its location defaults to the local v11 project and can be
moved with ZIG_V11_FRAMES. tests/v11/track.json is v11's KEYS (scripts/render_zig.py) written as a library track.
"""
import hashlib
import json
import os
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from tests.support import take

V11_FRAMES = Path(os.environ.get(
    "ZIG_V11_FRAMES",
    "/Volumes/MySSD/10-Projects/apps/YT-studio/samples/lab-notes-oneshot/ray-remotion-oneshot/public/zig/frames"))
V11_FRAMES_SHA256 = "5f8d17ffbcd988fcadd177ff4b8710c4f959e3805019c045d8d3890fd6ba1cce"
TRACK = Path(__file__).resolve().parent / "v11" / "track.json"


def frames_digest(folder):
    h = hashlib.sha256()
    for f in sorted(folder.glob("*.png")):
        h.update(f.name.encode() + b"\0" + hashlib.sha256(f.read_bytes()).digest())
    return h.hexdigest()


class V11Parity(unittest.TestCase):
    def test_v11_order_taken_from_the_library_equals_the_v11_frames(self):
        self.assertTrue(V11_FRAMES.is_dir(), f"v11 frames not found at {V11_FRAMES}; set ZIG_V11_FRAMES")
        self.assertEqual(frames_digest(V11_FRAMES), V11_FRAMES_SHA256, "the v11 reference frames have changed")
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            resolved = take(["--track", str(TRACK), "--out", str(out)])
            frames = resolved["frames"]
            self.assertEqual(len(frames), 1140)
            mismatched = []
            for n, fr in enumerate(frames):
                got = np.array(Image.open(out / fr["file"]).convert("RGBA"))
                ref = np.array(Image.open(V11_FRAMES / f"{n:05d}.png").convert("RGBA"))
                differing = int((got != ref).any(axis=2).sum()) if got.shape == ref.shape else -1
                if differing:
                    mismatched.append((n, fr["action"], differing))
            self.assertEqual(mismatched, [], f"{len(mismatched)} frames differ from v11 (frame, action, pixels)")


if __name__ == "__main__":
    unittest.main()
