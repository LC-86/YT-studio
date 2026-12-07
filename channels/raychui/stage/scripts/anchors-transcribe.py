"""用本机缓存里的指定模型转写英文配音，输出逐词时间。"""
import argparse
import json
import sys
from pathlib import Path

MODEL = "mlx-community/whisper-large-v3-turbo"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audio", type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    try:
        import mlx_whisper
        from huggingface_hub import snapshot_download

        model = snapshot_download(MODEL, local_files_only=True)
        result = mlx_whisper.transcribe(
            str(args.audio), path_or_hf_repo=model, word_timestamps=True,
            language="en", condition_on_previous_text=False, temperature=0.0,
        )
    except (ImportError, OSError, RuntimeError, ValueError) as exc:
        sys.exit(f"本机转写失败（{MODEL}）：{exc}")

    words = [
        {"text": word["word"].strip(), "start": word["start"], "end": word["end"]}
        for segment in result["segments"] for word in segment.get("words", [])
        if word["word"].strip()
    ]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps({"words": words}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
