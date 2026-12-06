"""把 v11 数据改成 1920×1080：加 frame，镜头 scale 乘 1.5，其余不动。"""
import json
import shutil
import tempfile
from pathlib import Path

from tests.support import V11_DATA


def v11_1080(scale: float = 1.5, src: Path = V11_DATA) -> Path:
    """src 默认是 v11，也可以给违规样例展开后的目录。"""
    out = Path(tempfile.mkdtemp(prefix="v11-1080-"))
    for f in src.iterdir():
        if f.is_file():
            shutil.copy(f, out / f.name)
        else:
            (out / f.name).symlink_to(f.resolve())
    route = json.loads((src / "route.json").read_text())
    route["frame"] = {"width": 1920, "height": 1080}
    for key in route["camera"]["keys"]:
        key["scale"] = key["scale"] * scale
    (out / "route.json").write_text(json.dumps(route, ensure_ascii=False))
    return out
