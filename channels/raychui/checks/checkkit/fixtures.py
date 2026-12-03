"""违规样例：每份是 v11 全片数据加一个小补丁，只违反一条硬规则。

样例文件 fixtures/violations/<名字>.json：
  rule    违反的规则 id
  about   改了什么、为什么违规
  patch   补丁，逐条 {"op": add|replace|remove, "file": layout.json|route.json|words.json, "path": JSON Pointer, "value": ...}
  expect  工具应报出问题的时间窗 [{"from": 秒, "to": 秒}]
  needs   可省；"video" 表示要渲染或剪接成片才能判定（慢）
  video   可省；needs=video 时怎样得到成片："render"（按补丁后的数据渲染），或 {"splice": [[起, 止], ...]}（把 v11 原片按这些时间段接起来）
"""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

from .episode import DATA_FILES

HERE = Path(__file__).resolve().parent.parent
VIOLATIONS = HERE / "fixtures" / "violations"
V11_DATA = HERE.parent / "stage" / "fixtures" / "v11"


def names() -> list[str]:
    return sorted(p.stem for p in VIOLATIONS.glob("*.json"))


def load(name: str) -> dict:
    return json.loads((VIOLATIONS / f"{name}.json").read_text())


def _resolve(doc, pointer: str):
    parts = [p.replace("~1", "/").replace("~0", "~") for p in pointer.lstrip("/").split("/")]
    parent = doc
    for p in parts[:-1]:
        parent = parent[int(p)] if isinstance(parent, list) else parent[p]
    return parent, parts[-1]


def apply_patch(docs: dict[str, dict], patch: list[dict]) -> None:
    for op in patch:
        parent, last = _resolve(docs[op["file"]], op["path"])
        if isinstance(parent, list):
            idx = len(parent) if last == "-" else int(last)
            if op["op"] == "add":
                parent.insert(idx, op["value"])
            elif op["op"] == "replace":
                parent[idx] = op["value"]
            else:
                del parent[idx]
        else:
            if op["op"] == "remove":
                del parent[last]
            else:
                parent[last] = op["value"]


def materialize(name: str, out: Path) -> Path:
    """把违规样例写成一个数据目录（三份 JSON）。"""
    fx = load(name)
    docs = {f: json.loads((V11_DATA / f).read_text()) for f in DATA_FILES}
    apply_patch(docs, fx["patch"])
    out.mkdir(parents=True, exist_ok=True)
    for f, doc in docs.items():
        (out / f).write_text(json.dumps(doc, ensure_ascii=False, indent=1))
    return out


def copy_v11(out: Path) -> Path:
    out.mkdir(parents=True, exist_ok=True)
    for f in DATA_FILES:
        shutil.copy(V11_DATA / f, out / f)
    return out


# ---------- 成片 ----------


def v11_assets() -> Path:
    from .video import media_root

    return media_root() / "reference" / "v11" / "assets"


def v11_film() -> Path:
    from .video import media_root

    return media_root() / "reference" / "v11" / "ray-artifacts-oneshot-opening-v11.mp4"


def film(name: str) -> Path:
    """违规样例的成片：按补丁后的数据用底座渲染，或把 v11 原片剪接。结果缓存在检查工具的工作目录。"""
    import subprocess

    from .video import render_variant, work_dir

    fx = load(name)
    spec = fx["video"]
    if spec == "render":
        data = materialize(name, work_dir() / f"film-{name}-data")
        docs = {f: json.loads((data / f).read_text()) for f in DATA_FILES}
        return render_variant(docs, v11_assets(), f"film-{name}")
    out = work_dir() / f"film-{name}-{hashlib.sha256(json.dumps(spec).encode()).hexdigest()[:12]}.mp4"
    if not out.exists():
        parts, labels = [], []
        for k, (a, b) in enumerate(spec["splice"]):
            parts.append(f"[0:v]trim={a}:{b},setpts=PTS-STARTPTS[v{k}];[0:a]atrim={a}:{b},asetpts=PTS-STARTPTS[a{k}]")
            labels.append(f"[v{k}][a{k}]")
        graph = ";".join(parts) + f";{''.join(labels)}concat=n={len(labels)}:v=1:a=1[v][a]"
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(v11_film()), "-filter_complex", graph,
                        "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-r", "60", str(out)], check=True)
    return out
