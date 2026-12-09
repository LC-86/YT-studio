"""样片的字幕胶带复核（硬规则 7）：按样片的帧号对齐，查字幕胶带下面压没压住站点内容。

    cd channels/raychui/episodes/02-impeccable/sample-p18-p22
    RAYCHUI_MEDIA_ROOT=… uv run --quiet --project ../../../checks python -I scripts/check_tape.py <样片.mp4> [--head art/b2-open/data:0-206]

`check rules --video` 只认从 0 秒开始的整期片；这里照独立检查记录的做法，用检查工具自己的函数
（caption_free_variants、caption_coverage、cover_runs，口径不变），只把对照片也渲成 231.0–294.8 秒。
有压住的段就列出并退出 1。临时文件放 RAYCHUI_TMP，跑完删掉。
--head（v4 起）：样片前面接了开头（另一份数据的若干帧），对照片也按同样的段先渲开头再渲主体、首尾相接，逐帧对齐。
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SAMPLE = HERE.parent
CHECKS = SAMPLE.parent.parent.parent / "checks"
STAGE = SAMPLE.parent.parent.parent / "stage"
sys.path.insert(0, str(CHECKS))

from checkkit import video as V  # noqa: E402
from checkkit.film import cover_runs  # noqa: E402

MAIN = (SAMPLE / "data", 13860, 17687)  # 231.0–294.8 秒


def render(docs: dict, out_dir: Path, name: str, assets: Path, frames: tuple[int, int]) -> Path:
    data = out_dir / f"{name}-data"
    data.mkdir()
    for f, doc in docs.items():
        (data / f).write_text(json.dumps(doc, ensure_ascii=False))
    out = out_dir / f"{name}.mp4"
    subprocess.run(["npm", "run", "--silent", "render", "--", "--data", str(data), "--assets", str(assets),
                    "--frames", f"{frames[0]}-{frames[1]}", "--out", str(out)], cwd=STAGE, check=True, stdout=subprocess.DEVNULL)
    return out


def join(parts: list[Path], out: Path) -> Path:
    if len(parts) == 1:
        return parts[0]
    lst = out.with_suffix(".txt")
    lst.write_text("".join(f"file '{p}'\n" for p in parts))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-map", "0:v:0", "-c", "copy", str(out)], check=True)
    return out


def main() -> int:
    args = sys.argv[1:]
    film = Path(args[0]).resolve()
    segs = []
    if "--head" in args:
        d, fr = args[args.index("--head") + 1].rsplit(":", 1)
        f0, f1 = (int(v) for v in fr.split("-"))
        segs.append(((SAMPLE / d).resolve(), f0, f1))
    segs.append(MAIN)
    assets = Path(os.environ["RAYCHUI_MEDIA_ROOT"])
    tmp_root = Path(os.environ.get("RAYCHUI_TMP", "/Volumes/MySSD/80-Runtime/tmp"))
    if not tmp_root.is_dir():
        sys.exit(f"临时目录不存在（盘没挂载？）：{tmp_root}")
    work = Path(tempfile.mkdtemp(prefix="ep02-tape-", dir=tmp_root))
    active, cleans, bares = [], [], []
    try:
        for k, (data_dir, f0, f1) in enumerate(segs):
            sentences = json.loads((data_dir / "words.json").read_text())["sentences"]
            active += [any(s["start"] <= i / 60 < s["end"] for s in sentences) for i in range(f0, f1 + 1)]
            clean_docs, bare_docs = V.caption_free_variants(data_dir)
            cleans.append(render(clean_docs, work, f"clean{k}", assets, (f0, f1)))
            bares.append(render(bare_docs, work, f"bare{k}", assets, (f0, f1)))
        clean, bare = join(cleans, work / "clean.mp4"), join(bares, work / "bare.mp4")
        frames = V.caption_coverage(film, clean, bare, active, 1920, 1080)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    mism = sum(1 for f in frames if f.mismatch)
    worst = max(frames, key=lambda f: f.share)
    print(f"有字幕的帧 {sum(active)}，检查到的帧 {len(frames)}，画面对不齐 {mism} 帧；胶带下站点内容最大占比 {worst.share:.4f}（样片 {worst.frame / 60:.2f} 秒）")
    runs = cover_runs(frames)
    for run, w in runs:
        print(f"压住：样片 {run[0] / 60:.3f}–{run[-1] / 60:.3f} 秒（{len(run)} 帧），最大 {w.share:.4f}（{w.frame / 60:.3f} 秒）")
    print("通过：没有连续压住站点内容的段" if not runs and not mism else "不通过")
    return 1 if runs or mism else 0


if __name__ == "__main__":
    sys.exit(main())
