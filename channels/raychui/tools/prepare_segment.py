"""Prepare a local production brief and lossless audio excerpt from the selected episode."""
import argparse
from decimal import Decimal
import json
from pathlib import Path
import re
import subprocess
import tempfile


def seconds(timecode: str) -> Decimal:
    minutes, remainder = timecode.split(":")
    return Decimal(minutes) * 60 + Decimal(remainder)


def prepare(audio: Path, timeline: Path, script: Path, start: str, end: str, out: Path) -> None:
    rows = re.findall(r"^\| (P\d+) \| (\d+:\d\d\.\d{3}) \| (\d+:\d\d\.\d{3}) \|", timeline.read_text(), re.M)
    paragraphs = re.split(r"\n\s*\n", script.read_text().strip())
    ids = [row[0] for row in rows]
    if len(rows) != len(paragraphs) or len(set(ids)) != len(ids):
        raise SystemExit("Check that the English script and measured timeline cover the same segments.")
    if start not in ids or end not in ids or ids.index(end) < ids.index(start):
        raise SystemExit("Select an ordered range of segment IDs from the timeline.")
    assert rows
    if [int(key[1:]) for key in ids] != list(range(1, len(rows) + 1)):
        raise SystemExit("Check segment numbers and their order.")
    table_end = seconds(rows[-1][2])
    track_duration = Decimal(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(audio),
    ], text=True).strip())
    if abs(table_end - track_duration) > Decimal("0.05"):
        raise SystemExit("The selected audio duration differs from the measured timeline.")
    first, last = ids.index(start), ids.index(end)
    a, b = seconds(rows[first][1]), seconds(rows[last][2])
    beats = []
    cursor = a
    for (key, lo, hi), text in zip(rows[first:last + 1], paragraphs[first:last + 1]):
        if seconds(lo) != cursor or seconds(hi) <= cursor:
            raise SystemExit(f"Check the measured time range at {key}.")
        beats.append(dict(segment=key, source_in=lo, source_out=hi, local_in=float(cursor - a),
                          local_out=float(seconds(hi) - a), english=text))
        cursor = seconds(hi)
    if out.exists():
        raise SystemExit(f"Choose a new output directory: {out}")
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        folder = Path(temp) / "segment"
        folder.mkdir()
        subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-ss", str(a), "-i", str(audio),
                        "-t", str(b - a), "-map", "0:a:0", "-c:a", "pcm_s24le",
                        str(folder / "voice.wav")], check=True)
        data = dict(source=str(audio.resolve()), timeline=str(timeline.resolve()),
                    script=str(script.resolve()), duration=float(b - a), segments=beats)
        (folder / "segment.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
        folder.rename(out)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("audio", "timeline", "script", "out"):
        p.add_argument("--" + name, type=Path, required=True)
    p.add_argument("--start", required=True)
    p.add_argument("--end")
    args = p.parse_args()
    prepare(args.audio, args.timeline, args.script, args.start, args.end or args.start, args.out)
