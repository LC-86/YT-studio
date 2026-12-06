"""Zig taken from the action library in v11's order must equal the approved v11 frames, pixel for pixel.

The oracle is the v11 Zig sequence (1140 PNGs, 30 fps). It is read from ZIG_V11_FRAMES when set, otherwise from the
channel media library's copy of v11 ($RAYCHUI_MEDIA_ROOT/reference/v11/assets/zig/frames, listed in the stage manifest
channels/raychui/stage/media.sha256). With neither set the test is skipped and says why. tests/v11/track.json is v11's
KEYS (scripts/render_zig.py) written as a library track.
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

V11_IN_MEDIA = "reference/v11/assets/zig/frames"


def v11_frames():
    """ZIG_V11_FRAMES, else the media library's v11 copy; None when neither variable is set."""
    if os.environ.get("ZIG_V11_FRAMES"):
        return Path(os.environ["ZIG_V11_FRAMES"])
    if os.environ.get("RAYCHUI_MEDIA_ROOT"):
        return Path(os.environ["RAYCHUI_MEDIA_ROOT"]) / V11_IN_MEDIA
    return None


V11_FRAMES = v11_frames()
V11_FRAMES_SHA256 = "5f8d17ffbcd988fcadd177ff4b8710c4f959e3805019c045d8d3890fd6ba1cce"
TRACK = Path(__file__).resolve().parent / "v11" / "track.json"


def frames_digest(folder):
    h = hashlib.sha256()
    for f in sorted(folder.glob("*.png")):
        h.update(f.name.encode() + b"\0" + hashlib.sha256(f.read_bytes()).digest())
    return h.hexdigest()


class V11Parity(unittest.TestCase):
    def test_v11_order_taken_from_the_library_equals_the_v11_frames(self):
        if V11_FRAMES is None:
            self.skipTest("v11 对照帧没有位置：设 RAYCHUI_MEDIA_ROOT（读大文件库里的 " + V11_IN_MEDIA + "）"
                          "或 ZIG_V11_FRAMES（v11 序列帧目录）后再跑")
        self.assertTrue(V11_FRAMES.is_dir(), f"v11 frames not found at {V11_FRAMES}; "
                        "check RAYCHUI_MEDIA_ROOT (reference/v11/assets/zig/frames) or set ZIG_V11_FRAMES")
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
