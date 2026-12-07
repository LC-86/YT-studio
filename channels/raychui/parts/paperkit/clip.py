"""Live sticker frames: a video baked into a muted loop of PNG frames, as v11 did for the TV and the phone
(make_v5_live_frames.py: ffmpeg to the target fps, cross-fade at the loop seam, LANCZOS resize, optional screen mask).
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.append(str(Path(__file__).resolve().parents[4] / "tools/workdir"))  # 本机工作目录的约定
from workroot import WorkDirError, work_root  # noqa: E402


def _cover(im: Image.Image, tw: int, th: int) -> Image.Image:
    iw, ih = im.size
    scale = max(tw / iw, th / ih)
    nw, nh = max(tw, int(round(iw * scale))), max(th, int(round(ih * scale)))
    resized = im.resize((nw, nh), Image.Resampling.LANCZOS)
    x, y = (nw - tw) // 2, (nh - th) // 2
    return resized.crop((x, y, x + tw, y + th))


def make(src: Path, out: Path, size: tuple[int, int], seconds: float, fps=60, fit="cover", mask: Path | None = None,
         loop_fade=12) -> dict:
    if shutil.which("ffmpeg") is None:
        raise SystemExit("需要 ffmpeg")
    if out.exists() and any(out.iterdir()):
        raise SystemExit(f"输出目录不是空的，不覆盖：{out}")
    try:
        work = work_root()
    except WorkDirError as err:
        raise SystemExit(str(err)) from None
    out.mkdir(parents=True, exist_ok=True)
    w, h = size
    alpha = None
    if mask is not None:
        m = np.array(Image.open(mask).convert("L").resize((w, h), Image.Resampling.BILINEAR), dtype=np.uint16)
        if m.max() > 0:
            m = np.clip(m * 255 // int(m.max()), 0, 255)  # v11: stretch so the screen is fully opaque
        alpha = Image.fromarray(m.astype(np.uint8), "L")
    with tempfile.TemporaryDirectory(prefix="parts-clip-", dir=work) as tmp:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-an", "-vf", f"fps={fps}", "-q:v", "2",
                        str(Path(tmp) / "s-%04d.jpg")], check=True)
        files = sorted(Path(tmp).glob("s-*.jpg"))
        if not files:
            raise SystemExit(f"没从视频里取到帧：{src}")
        n = len(files)
        count = int(round(seconds * fps))
        fade = loop_fade if count > n else 0
        cache: dict[int, Image.Image] = {}

        def get(i: int) -> Image.Image:
            i %= n
            if i not in cache:
                if len(cache) > 32:
                    cache.clear()
                cache[i] = Image.open(files[i]).convert("RGB")
            return cache[i]

        for fi in range(count):
            k = fi % n
            frame = get(k)
            if fade and k >= n - fade:  # cross-fade into the loop start
                frame = Image.blend(frame, get(k - (n - fade)), (k - (n - fade)) / fade)
            frame = _cover(frame, w, h) if fit == "cover" else frame.resize((w, h), Image.Resampling.LANCZOS)
            rgba = frame.convert("RGBA")
            if alpha is not None:
                rgba.putalpha(alpha)
            rgba.save(out / f"f-{fi:03d}.png")
    return {"src": str(out / "f-%03d.png"), "fps": fps, "count": count, "size": [w, h]}
