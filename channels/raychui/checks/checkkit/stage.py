"""和画布底座打交道的唯一入口：底座的校验命令（顺带取回纸面部件展开后的画布布局、按动作库取用时小炸每帧的位置）。渲染见 video.py。"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[4] / "tools/workdir"))  # 本机工作目录的约定
from workroot import work_env, work_root  # noqa: E402

STAGE = Path(__file__).resolve().parent.parent.parent / "stage"


class StageError(RuntimeError):
    """数据不合法，或底座没法运行。消息可以直接给人看。"""


def validated_layout(data_dir: Path, assets: Path | None = None) -> dict:
    """用 `npm run validate -- --data … --expanded …` 校验三份数据；合法时返回部件全部展开后的画布布局。"""
    if not (STAGE / "node_modules").exists():
        raise StageError(f"画布底座还没装依赖，无法校验数据：先在 {STAGE} 运行 npm ci")
    with tempfile.TemporaryDirectory(prefix="raychui-checks-", dir=work_root()) as tmp:
        out = Path(tmp) / "layout.json"
        cmd = ["npm", "run", "--silent", "validate", "--", "--data", str(Path(data_dir).resolve()), "--expanded", str(out)]
        if assets and Path(assets).exists():
            cmd += ["--assets", str(Path(assets).resolve())]
        r = subprocess.run(cmd, cwd=STAGE, env=work_env(), capture_output=True, text=True)
        if r.returncode != 0 or not out.exists():
            raise StageError(f"{(r.stderr or r.stdout).rstrip()}\n本期数据不合法，没有检查硬规则。")
        return json.loads(out.read_text())


def zig_positions(data_dir: Path) -> dict:
    """用 `npm run validate -- --data … --zig …` 取回小炸每帧（60 fps）的脚底位置和精灵尺寸。

    小炸按动作库取用（zig.source.kind = "library"）时，走路段内的位置由动作库的步子决定，只有底座算得出；
    底座要先从动作库取用（需要 RAYCHUI_MEDIA_ROOT 和 uv，结果缓存在底座的 .work/zig/）。
    返回 {"fps": 60, "scale": 精灵缩放, "sprite": {"width", "height", "feetX", "feetY"}, "feet": [[x, y], …]}。
    """
    if not (STAGE / "node_modules").exists():
        raise StageError(f"画布底座还没装依赖，无法算小炸位置：先在 {STAGE} 运行 npm ci")
    with tempfile.TemporaryDirectory(prefix="raychui-checks-", dir=work_root()) as tmp:
        out = Path(tmp) / "zig.json"
        cmd = ["npm", "run", "--silent", "validate", "--", "--data", str(Path(data_dir).resolve()), "--zig", str(out)]
        r = subprocess.run(cmd, cwd=STAGE, env=work_env(), capture_output=True, text=True)
        if r.returncode != 0 or not out.exists():
            raise StageError(f"{(r.stderr or r.stdout).rstrip()}\n算不出小炸位置，没有检查硬规则。")
        return json.loads(out.read_text())
