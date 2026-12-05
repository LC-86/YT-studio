"""在本机 Qwen3-TTS 运行环境里执行的两件事：合成几条录音、逐词转写。由 make_outro.py 调用，不单独用。

运行环境只读调用（见《本期讲述提示》“#8 重录”）：
    <TTS 目录>/.venv/bin/python -I -B tts_helper.py synth <任务.json>
    <TTS 目录>/.venv/bin/python -I -B tts_helper.py transcribe <任务.json>

synth 任务：{"model": 模型目录, "ref_audio": 参考录音, "ref_text": 逐字文本, "text": 文本,
            "takes": [{"seed": 种子, "temperature": 温度, "out": 输出 wav}]}
transcribe 任务：{"model": "mlx-community/whisper-large-v3-turbo", "prompt": 提示文本,
                 "items": [{"audio": wav, "out": 输出 json}]}
"""
import json
import sys
import wave
from pathlib import Path


def write_wav(path, samples, rate):
    import numpy as np

    pcm = (np.clip(samples, -1.0, 1.0) * 32767.0).astype("<i2")  # 16 位中间件；成品由 make_outro.py 转成整轨格式
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(pcm.tobytes())


def synth(job):
    import mlx.core as mx
    import numpy as np
    from mlx_audio.tts.utils import load_model

    model = load_model(Path(job["model"]))
    for take in job["takes"]:
        mx.random.seed(int(take["seed"]))
        parts = [np.array(r.audio, dtype=np.float32) for r in model.generate(
            job["text"], ref_audio=job["ref_audio"], ref_text=job["ref_text"], temperature=float(take["temperature"]),
            lang_code="english", split_pattern="\n", verbose=False)]
        write_wav(take["out"], np.concatenate(parts), model.sample_rate)
        print(f"synth seed={take['seed']} -> {take['out']}", flush=True)


def transcribe(job):
    import mlx_whisper

    for item in job["items"]:
        r = mlx_whisper.transcribe(item["audio"], path_or_hf_repo=job["model"], word_timestamps=True, language="en",
                                   initial_prompt=job.get("prompt"), condition_on_previous_text=False, temperature=0.0)
        words = [{"word": w["word"], "start": w["start"], "end": w["end"], "probability": w.get("probability")}
                 for seg in r["segments"] for w in seg.get("words", [])]
        Path(item["out"]).write_text(json.dumps({"text": r["text"], "words": words}, ensure_ascii=False, indent=1))
        print(f"transcribe {item['audio']} -> {item['out']}", flush=True)


if __name__ == "__main__":
    mode, path = sys.argv[1], sys.argv[2]
    job = json.loads(Path(path).read_text())
    {"synth": synth, "transcribe": transcribe}[mode](job)
