"""样片的字幕胶带复核（硬规则 7）：按样片的帧号对齐，查字幕胶带下面压没压住站点内容。

    cd channels/raychui/episodes/02-impeccable/sample-p18-p22
    RAYCHUI_MEDIA_ROOT=… uv run --quiet --project ../../../checks python -I scripts/check_tape.py <样片.mp4>

`check rules --video` 只认从 0 秒开始的整期片；这里照独立检查记录的做法，用检查工具自己的函数
（caption_free_variants、caption_coverage、cover_runs，口径不变），只把对照片也渲成 231.0–294.8 秒。
有压住的段就列出并退出 1。临时文件放 RAYCHUI_TMP，跑完删掉。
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

FROM, FRAMES = 231.0, (13860, 17687)


def render(docs: dict, out_dir: Path, name: str, assets: Path) -> Path:
    data = out_dir / f"{name}-data"
    data.mkdir()
    for f, doc in docs.items():
        (data / f).write_text(json.dumps(doc, ensure_ascii=False))
    out = out_dir / f"{name}.mp4"
    subprocess.run(["npm", "run", "--silent", "render", "--", "--data", str(data), "--assets", str(assets),
                    "--frames", f"{FRAMES[0]}-{FRAMES[1]}", "--out", str(out)], cwd=STAGE, check=True, stdout=subprocess.DEVNULL)
    return out


def main() -> int:
    film = Path(sys.argv[1]).resolve()
    assets = Path(os.environ["RAYCHUI_MEDIA_ROOT"])
    tmp_root = Path(os.environ.get("RAYCHUI_TMP", "/Volumes/MySSD/80-Runtime/tmp"))
    if not tmp_root.is_dir():
        sys.exit(f"临时目录不存在（盘没挂载？）：{tmp_root}")
    data_dir = SAMPLE / "data"
    sentences = json.loads((data_dir / "words.json").read_text())["sentences"]
    n = FRAMES[1] - FRAMES[0] + 1
    active = [any(s["start"] <= FROM + i / 60 < s["end"] for s in sentences) for i in range(n)]
    work = Path(tempfile.mkdtemp(prefix="ep02-tape-", dir=tmp_root))
    try:
        clean_docs, bare_docs = V.caption_free_variants(data_dir)
        clean = render(clean_docs, work, "clean", assets)
        bare = render(bare_docs, work, "bare", assets)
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
