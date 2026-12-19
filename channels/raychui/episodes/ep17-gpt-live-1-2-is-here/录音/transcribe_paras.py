"""逐段转写：按 picks.json 的段起止从整轨切出每段（前后各留 60 ms），单独转写再加回偏移。
整轨一次转写时 whisper 会把段首词的起点提前到上一段的静音里，逐段转写可避免。
用 TTS 运行环境的 Python 跑：python -I transcribe_paras.py <narration 目录> <transcript.json>
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import mlx_whisper
from huggingface_hub import snapshot_download

d, out = Path(sys.argv[1]), Path(sys.argv[2])
picks = json.loads((d / "picks.json").read_text())
model = snapshot_download("mlx-community/whisper-large-v3-turbo", local_files_only=True)
words = []
with tempfile.TemporaryDirectory(dir="/Volumes/MySSD/80-Runtime/tmp") as tmp:
    for key, p in picks.items():
        a = max(0.0, p["start"] - .06)
        clip = Path(tmp) / f"{key}.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.3f}", "-to", f"{p['end'] + .06:.3f}", "-i", str(d / "full.wav"), "-ac", "1", "-ar", "16000", str(clip)], check=True)
        r = mlx_whisper.transcribe(str(clip), path_or_hf_repo=model, word_timestamps=True, language="en", condition_on_previous_text=False, temperature=0.0)
        for seg in r["segments"]:
            for w in seg.get("words", []):
                if w["word"].strip():
                    words.append({"text": w["word"].strip(), "start": round(a + w["start"], 3), "end": round(a + w["end"], 3)})
out.write_text(json.dumps({"words": words}, ensure_ascii=False, indent=1) + "\n")
print(len(words))
