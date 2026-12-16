"""第 15 期逐词时间表第二遍：在首遍 data/words.json 的真实停顿处（相邻词间隔 ≥0.12 秒，已经电平校准）把整轨切成 3–10 秒的小段，
每段前垫 0.6 秒静音、不带提示，用同一 Whisper 模型逐段转写，再把时间映射回整轨，覆盖 $RAYCHUI_TMP/ep15-narration/final/transcript.json。
之后重跑 finalize.py（转写已存在且比 full.wav 新，会直接沿用本文件）。

原因：整轨（或整段）一次转写在连读词界上会漂 0.2 秒以上（例：P28「diagnose | turn」声学词界在 406.16 秒，/t/ 闭塞静音处，首遍写成 405.90）。
在 Qwen3-TTS 运行环境的 Python 里跑：

    <TTS 目录>/.venv/bin/python -I -B refine_transcript.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import finalize as fz  # noqa: E402
import make_narration as mn  # noqa: E402

GAP, MIN_LEN, MAX_LEN, PAD = 0.12, 3.0, 10.0, 0.6


def chunks(words):
    cuts = [0.0]
    start = 0.0
    for a, b in zip(words, words[1:]):
        gap = b["start"] - a["end"]
        mid = (a["end"] + b["start"]) / 2
        if gap >= GAP and mid - start >= MIN_LEN:
            cuts.append(mid)
            start = mid
        elif mid - start >= MAX_LEN and gap > 0.0:
            cuts.append(mid)
            start = mid
    end = words[-1]["end"] + 0.3
    cuts.append(end)
    return list(zip(cuts, cuts[1:]))


def main():
    words = fz.flat(fz.SRC / "data/words.json")
    spans = chunks(words)
    clip_dir = fz.WORK / "refine-clips"
    clip_dir.mkdir(parents=True, exist_ok=True)
    items = []
    for i, (a, b) in enumerate(spans):
        wav, js = clip_dir / f"c{i:03d}.wav", clip_dir / f"c{i:03d}.json"
        mn.ffmpeg("-f", "lavfi", "-t", f"{PAD}", "-i", f"anullsrc=r={mn.RATE}:cl=mono", "-ss", f"{a:.3f}", "-to", f"{b:.3f}",
                  "-i", str(fz.FULL), "-filter_complex", "[0][1]concat=n=2:v=0:a=1", "-c:a", "pcm_s16le", str(wav))
        if js.exists():
            js.unlink()
        items.append(dict(audio=str(wav), out=str(js)))
    job = fz.WORK / "refine-job.json"
    job.write_text(json.dumps(dict(model=mn.WHISPER, items=items), ensure_ascii=False))
    fz.sh([str(mn.TTS_PYTHON), "-I", "-B", str(mn.HERE / "tts_worker.py"), "transcribe", str(job)])
    out = []
    for (a, b), item in zip(spans, items):
        for w in json.loads(Path(item["out"]).read_text())["words"]:
            text = w["word"].strip()
            if text:
                s = min(max(w["start"] - PAD + a, a), b)
                e = min(max(w["end"] - PAD + a, s), b)
                out.append(dict(text=text, start=round(s, 3), end=round(e, 3)))
    (fz.WORK / "transcript.json").write_text(json.dumps(dict(words=out), ensure_ascii=False, indent=1) + "\n")
    lens = [b - a for a, b in spans]
    print(f"切 {len(spans)} 段（{min(lens):.1f}–{max(lens):.1f} 秒），转写 {len(out)} 词，已覆盖 transcript.json")


if __name__ == "__main__":
    main()
