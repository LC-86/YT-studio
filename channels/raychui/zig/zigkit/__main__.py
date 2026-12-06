"""zig build | verify | take   (run through channels/raychui/zig/zig; see README.md)"""
import argparse
import json
import sys
from pathlib import Path

from . import library, track
from .actions import TAKEABLE


def main(argv=None):
    ap = argparse.ArgumentParser(prog="zig")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("build", help="draw the library into $RAYCHUI_MEDIA_ROOT/zig and rewrite media.sha256, library/, previews/")
    sub.add_parser("previews", help="draw the preview sheets of the actions drawn on take (episode 01's, the paper plane's, the outro's) into previews/ (no library clips)")
    sub.add_parser("verify", help="check $RAYCHUI_MEDIA_ROOT/zig against media.sha256")
    tk = sub.add_parser("take", help="resolve a track (or one action) into OUT/zig.json and OUT/frames/")
    tk.add_argument("--out", required=True, type=Path)
    tk.add_argument("--track", type=Path, help="track JSON (see README.md)")
    tk.add_argument("--action", choices=list(TAKEABLE))
    tk.add_argument("--facing", choices=list(track.FACING), default="right")
    tk.add_argument("--duration", type=float, help="seconds")
    tk.add_argument("--distance", type=float, help="walk only: canvas px")
    tk.add_argument("--dy", type=float, help="walk only: canvas px down (negative: up)")
    tk.add_argument("--resolution", type=float, help="draw the sprites this many times the library size (1-4; default 1)")
    tk.add_argument("--sprite-scale", type=float, help=f"canvas px per sprite px (default v11: {track.V11_SPRITE_SCALE:.4f})")
    a = ap.parse_args(argv)

    if a.cmd == "build":
        print(json.dumps(library.build()))
    elif a.cmd == "previews":
        print(json.dumps(library.extra_previews()))
    elif a.cmd == "verify":
        problems = library.verify()
        for p in problems:
            print(p)
        print("ok" if not problems else f"{len(problems)} problems")
        sys.exit(1 if problems else 0)
    else:
        if bool(a.track) == bool(a.action):
            ap.error("take needs --track FILE or --action NAME")
        if a.track:
            try:
                doc = json.loads(a.track.read_text())
            except (OSError, ValueError) as e:
                sys.exit(f"cannot read track {a.track}: {e}")
        else:
            act = dict(at=0.0, action=a.action, facing=a.facing)
            for k in ("duration", "distance", "dy"):
                if getattr(a, k) is not None:
                    act[k] = getattr(a, k)
            doc = dict(actions=[act])
        if a.sprite_scale:
            doc["spriteScale"] = a.sprite_scale
        if a.resolution is not None:
            doc["resolution"] = a.resolution
        try:
            out = library.take(doc, a.out)
        except track.TrackError as e:
            sys.exit(f"track error: {e}")
        drawn = sum(f["source"] == "drawn" for f in out["frames"])
        print(f"{len(out['frames'])} frames ({drawn} drawn, the rest from the library) -> {a.out / 'zig.json'}")


if __name__ == "__main__":
    main()
