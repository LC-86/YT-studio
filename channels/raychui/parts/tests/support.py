import os
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parents[1]


def media_root() -> Path:
    r = os.environ.get("RAYCHUI_MEDIA_ROOT")
    if not r:
        raise RuntimeError("这些检查要读 v11 的素材：设好 RAYCHUI_MEDIA_ROOT")
    return Path(r)


def v11(rel: str) -> Path:
    """v11 素材（频道大文件库 reference/v11/assets，见底座清单）"""
    return media_root() / "reference/v11/assets" / rel


def differing_pixels(a: Image.Image, b: Image.Image) -> int:
    """两张图不同的像素数；尺寸不同时返回 -1"""
    if a.size != b.size:
        return -1
    x = np.asarray(a.convert("RGBA")).astype(int)
    y = np.asarray(b.convert("RGBA")).astype(int)
    return int((np.abs(x - y).max(axis=2) > 0).sum())


def parts(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-B", "-m", "paperkit", *args], cwd=HERE, capture_output=True, text=True,
                          env={**os.environ, "PYTHONPATH": str(HERE)})
