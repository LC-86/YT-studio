"""和画布底座打交道的唯一入口：底座的校验命令（顺带取回纸面部件展开后的画布布局）。渲染见 video.py。"""
from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

STAGE = Path(__file__).resolve().parent.parent.parent / "stage"


class StageError(RuntimeError):
    """数据不合法，或底座没法运行。消息可以直接给人看。"""


def validated_layout(data_dir: Path, assets: Path | None = None) -> dict:
    """用 `npm run validate -- --data … --expanded …` 校验三份数据；合法时返回部件全部展开后的画布布局。"""
    if not (STAGE / "node_modules").exists():
        raise StageError(f"画布底座还没装依赖，无法校验数据：先在 {STAGE} 运行 npm ci")
    with tempfile.TemporaryDirectory(prefix="raychui-checks-") as tmp:
        out = Path(tmp) / "layout.json"
        cmd = ["npm", "run", "--silent", "validate", "--", "--data", str(Path(data_dir).resolve()), "--expanded", str(out)]
        if assets and Path(assets).exists():
            cmd += ["--assets", str(Path(assets).resolve())]
        r = subprocess.run(cmd, cwd=STAGE, capture_output=True, text=True)
        if r.returncode != 0 or not out.exists():
            raise StageError(f"{(r.stderr or r.stdout).rstrip()}\n本期数据不合法，没有检查硬规则。")
        return json.loads(out.read_text())
