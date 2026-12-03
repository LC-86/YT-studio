"""Parts library textures in the channel media library ($RAYCHUI_MEDIA_ROOT/paper/).

The list is ../library.json (shared with the TypeScript side). The first batch is copied byte for byte
from v11's assets (reference/v11/assets, itself checked against the stage manifest). Manifest: ../media.sha256,
same format as `shasum -a 256` with paths relative to RAYCHUI_MEDIA_ROOT.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
MANIFEST = HERE / "media.sha256"
LIBRARY = json.loads((HERE / "library.json").read_text())


def root() -> Path:
    r = os.environ.get("RAYCHUI_MEDIA_ROOT")
    if not r:
        raise SystemExit("缺少环境变量 RAYCHUI_MEDIA_ROOT（频道大文件库位置，见 channels/raychui/parts/README.md）")
    return Path(r)


def font(name: str) -> Path:
    """Channel fonts live in the stage's media (stage/fonts/, see the stage manifest)."""
    p = root() / "stage" / "fonts" / name
    if not p.exists():
        raise SystemExit(f"缺字体 {p}：先在 channels/raychui/stage 下运行 npm run media -- sync")
    return p


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_manifest() -> list[tuple[str, str]]:
    out = []
    for line in MANIFEST.read_text().splitlines():
        if line.strip():
            digest, rel = line.split("  ", 1)
            out.append((digest, rel))
    return out


def verify() -> list[str]:
    problems = []
    listed = {rel for _, rel in read_manifest()}
    wanted = {f"paper/{lib}" for lib in LIBRARY["files"]}
    for rel in sorted(wanted - listed):
        problems.append(f"library.json 里有、清单 media.sha256 里没有：{rel}")
    for digest, rel in read_manifest():
        p = root() / rel
        if not p.exists():
            problems.append(f"缺文件：{p}")
        elif sha256(p) != digest:
            problems.append(f"校验值不符：{p}")
    return problems


def sync() -> list[str]:
    """Copy the library textures from v11's assets in the media library, then verify."""
    src_root = root() / LIBRARY["from"]
    expected = dict((rel, digest) for digest, rel in read_manifest())
    for lib, v11 in LIBRARY["files"].items():
        src, dst = src_root / v11, root() / "paper" / lib
        rel = f"paper/{lib}"
        if not src.exists():
            return [f"来源不存在：{src}（先在 channels/raychui/stage 下运行 npm run media -- sync）"]
        if rel in expected and sha256(src) != expected[rel]:
            return [f"来源与清单不符（来源被改过？）：{src}"]
        if dst.exists() and rel in expected and sha256(dst) == expected[rel]:
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
    return verify()
