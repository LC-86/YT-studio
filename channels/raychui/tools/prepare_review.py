"""Freeze one anonymous local review copy. Needs Python 3, ffmpeg and ffprobe."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile


def prepare(source: Path, destination: Path) -> None:
    source = source.resolve(strict=True)
    destination = destination.absolute()
    if destination.exists():
        raise SystemExit(f"Use a new review directory: {destination}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as temporary:
        folder = Path(temporary) / "review"
        folder.mkdir()
        video = folder / "clip.mp4"
        # Keep the selected picture and audio packets; drop titles, chapters and attachments.
        subprocess.run([
            "ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", str(source),
            "-map", "0:v:0", "-map", "0:a:0?", "-map_metadata", "-1",
            "-map_metadata:s", "-1", "-map_chapters", "-1", "-c", "copy", str(video),
        ], check=True)
        streams = json.loads(subprocess.check_output([
            "ffprobe", "-v", "error", "-show_entries",
            "stream=codec_type,width,height,avg_frame_rate:format=duration",
            "-of", "json", str(video),
        ]))
        if not any(stream["codec_type"] == "video" for stream in streams["streams"]):
            raise SystemExit("The input needs a video stream.")
        # Each numbered sheet represents two seconds, read left-to-right then down.
        subprocess.run([
            "ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", str(video),
            "-map", "0:v:0", "-vf", "fps=2,scale=800:-2,tile=2x2",
            "-q:v", "3", str(folder / "sheet-%03d.jpg"),
        ], check=True)
        with video.open("rb") as file:
            digest = hashlib.sha256()
            for block in iter(lambda: file.read(1024 * 1024), b""):
                digest.update(block)
        data = {"sha256": digest.hexdigest(), "frames_per_second_in_sheets": 2, **streams}
        (folder / "media.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        folder.rename(destination)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    prepare(args.source, args.destination)
