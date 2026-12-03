#!/usr/bin/env python3
"""Check the 5-second lock on a rendered master, from the decoded MP4.

    python3 -I scripts/verify_frames.py out.mp4 inputs/a.json [--png DIR]

Counts printed-headline pixels (navy ink) inside the headline column of the
READ framing, frame by frame, from 60 frames before the reveal up to the first
question (after that the kraft carries navy anchor words). Passes when the
headline is visible on exactly reveal … cover-1 and nowhere else in that span,
and no kraft-coloured pixels sit on the printed page during that window.
--png also dumps the four boundary frames for a visual check.
Needs ffmpeg and numpy (Pillow only for --png).
"""
import json
import subprocess
import sys

import numpy as np

W, H, FPS = 1280, 720, 60
ROI = (290, 150, 760, 520)  # x0, y0, x1, y1: headline column in the READ framing
PAGE = (305, 140, 985, 525)  # whole printed page in the READ framing (inset a little)
THRESH = 400  # navy pixels; the A headline gives ~20k, the kraft and paper ~0
KRAFT_MAX = 50  # kraft-coloured pixels allowed on the page while it is readable


def anchors(inp):
    t0 = inp["audio"]["sourceStart"]
    reveal = round((inp["reveal"]["at"] - t0) * FPS)
    cover = reveal + inp["reveal"]["readFrames"]
    q1 = round((inp["questions"][0]["at"] - t0) * FPS)
    return reveal, cover, q1


def main():
    args = [a for a in sys.argv[1:]]
    png_dir = None
    if "--png" in args:
        i = args.index("--png")
        png_dir = args[i + 1]
        del args[i : i + 2]
    video, input_path = args
    inp = json.load(open(input_path, encoding="utf-8"))
    reveal, cover, q1 = anchors(inp)
    start, end = reveal - 60, q1  # [start, end)

    cmd = ["ffmpeg", "-v", "error", "-i", video, "-vf", f"select='between(n,{start},{end - 1})'",
           "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = subprocess.run(cmd, check=True, capture_output=True).stdout
    frames = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)
    if len(frames) != end - start:
        sys.exit(f"decoded {len(frames)} frames, expected {end - start}")

    x0, y0, x1, y1 = ROI
    roi = frames[:, y0:y1, x0:x1].astype(np.int16)
    r, g, b = roi[..., 0], roi[..., 1], roi[..., 2]
    navy = (b - r > 25) & (b < 125) & (g < 95)
    counts = navy.reshape(len(frames), -1).sum(axis=1)
    visible = [start + i for i, c in enumerate(counts) if c > THRESH]

    px0, py0, px1, py1 = PAGE
    page = frames[reveal - start:cover - start, py0:py1, px0:px1].astype(np.int16)
    pr, pg, pb = page[..., 0], page[..., 1], page[..., 2]
    # kraft is a warm tan (r-g ~30-50, g-b ~45); the coral button's edges have r-g > 60
    kraft = (pr > 140) & (pg > 110) & (pg < 195) & (pb < 150) & (pr - pg > 15) & (pr - pg < 60) & (pg - pb > 25)
    kraft_counts = kraft.reshape(len(page), -1).sum(axis=1)
    worst = int(kraft_counts.argmax())

    first, last = (visible[0], visible[-1]) if visible else (None, None)
    contiguous = bool(visible) and visible == list(range(first, last + 1))
    clear = int(kraft_counts.max()) <= KRAFT_MAX
    ok = contiguous and first == reveal and last == cover - 1 and len(visible) == cover - reveal and clear
    print(f"reveal frame {reveal} ({reveal / FPS:.3f}s)  cover frame {cover} ({cover / FPS:.3f}s)")
    print(f"headline visible on frames {first}–{last}: {len(visible)} frames, contiguous={contiguous}")
    for f in (reveal - 1, reveal, cover - 1, cover):
        print(f"  frame {f}: navy px {int(counts[f - start])}")
    print(f"min inside window {int(counts[reveal - start:cover - start].min())}, "
          f"max outside window {int(max(counts[:reveal - start].max(), counts[cover - start:].max()))}")
    print(f"kraft px on the page during the window: max {int(kraft_counts.max())} (frame {reveal + worst})")

    if png_dir:
        from PIL import Image
        for f in (reveal - 1, reveal, cover - 1, cover):
            Image.fromarray(frames[f - start]).save(f"{png_dir}/frame{f:05d}.png")

    print("PASS: exactly the locked read window shows the page, unobstructed" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
