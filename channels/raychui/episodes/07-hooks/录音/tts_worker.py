"""在本机 Qwen3-TTS 运行环境里执行：一次加载模型，按任务表合成多段多条；再按需逐词转写。由 make_narration.py 调用。

    <TTS 目录>/.venv/bin/python -I -B tts_worker.py synth <任务.json>
    <TTS 目录>/.venv/bin/python -I -B tts_worker.py transcribe <任务.json>

synth 任务：{"model", "ref_audio", "ref_text", "items": [{"id", "text", "takes": [{"seed", "temperature", "out"}]}]}
          已存在的 out 跳过（按指纹缓存）。
transcribe 任务：{"model", "items": [{"audio", "out", "prompt"}]}
"""
import json
import sys
import time
import wave
from pathlib import Path


def write_wav(path, samples, rate):
    import numpy as np
    pcm = (np.clip(samples, -1.0, 1.0) * 32767.0).astype("<i2")
    tmp = Path(str(path) + ".part")
    with wave.open(str(tmp), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(pcm.tobytes())
    tmp.rename(path)


def synth(job):
    import mlx.core as mx
    import numpy as np
    from mlx_audio.tts.utils import load_model
    model = load_model(Path(job["model"]))
    for item in job["items"]:
        for take in item["takes"]:
            if Path(take["out"]).exists():
                continue
            t0 = time.time()
            mx.random.seed(int(take["seed"]))
            parts = [np.array(r.audio, dtype=np.float32) for r in model.generate(
                item["text"], ref_audio=job["ref_audio"], ref_text=job["ref_text"],
                temperature=float(take["temperature"]), lang_code="english", split_pattern="\n", verbose=False)]
            audio = np.concatenate(parts)
            write_wav(take["out"], audio, model.sample_rate)
            print(f"synth {item['id']} seed={take['seed']} {len(audio)/model.sample_rate:.1f}s in {time.time()-t0:.1f}s", flush=True)


def transcribe(job):
    import mlx_whisper
    for item in job["items"]:
        if Path(item["out"]).exists():
            continue
        r = mlx_whisper.transcribe(item["audio"], path_or_hf_repo=job["model"], word_timestamps=True, language="en",
                                   initial_prompt=item.get("prompt"), condition_on_previous_text=False, temperature=0.0)
        words = [{"word": w["word"], "start": w["start"], "end": w["end"], "probability": w.get("probability")}
                 for seg in r["segments"] for w in seg.get("words", [])]
        Path(item["out"]).write_text(json.dumps({"text": r["text"], "words": words}, ensure_ascii=False, indent=1))
        print(f"transcribe {Path(item['audio']).name}", flush=True)


if __name__ == "__main__":
    mode, path = sys.argv[1], sys.argv[2]
    job = json.loads(Path(path).read_text())
    {"synth": synth, "transcribe": transcribe}[mode](job)
