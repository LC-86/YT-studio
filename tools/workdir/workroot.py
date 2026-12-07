"""本机工作目录（临时文件、缓存）放哪，只在这里决定；TypeScript 一侧是同目录的 work-root.ts。见 README.md。"""
from __future__ import annotations

import atexit
import os
import shutil
import tempfile
from pathlib import Path

DEFAULT_WORK_ROOT = "/Volumes/MySSD/80-Runtime/tmp"


class WorkDirError(RuntimeError):
    """工作目录用不了。消息可以直接给人看。"""


def _mounted(volume: str) -> bool:
    """/Volumes 下的盘是不是真的挂着：只剩一个同名空目录时，它和 /Volumes 在同一块盘上。"""
    try:
        return os.stat(volume).st_dev != os.stat("/Volumes").st_dev
    except OSError:
        return False


def require_disk(directory: str | os.PathLike) -> Path:
    """目录在 /Volumes/<盘名>/ 下时要求这块盘已挂载；返回绝对路径。"""
    full = Path(os.path.abspath(directory))
    if len(full.parts) > 2 and full.parts[1] == "Volumes":
        volume = f"/Volumes/{full.parts[2]}"
        if not _mounted(volume):
            raise WorkDirError(f"{volume} 没有挂载：临时文件和缓存不写内置盘。请先挂载这块盘，或用 RAYCHUI_TMP 指定别处（要放 {full}）")
    return full


def work_root() -> Path:
    """本机工作目录（RAYCHUI_TMP，默认 MySSD 的 80-Runtime/tmp），不存在时建好。"""
    value = os.environ.get("RAYCHUI_TMP") or DEFAULT_WORK_ROOT
    if not os.path.isabs(value):
        raise WorkDirError(f"RAYCHUI_TMP 要写绝对路径：{value}")
    root = require_disk(value)
    root.mkdir(parents=True, exist_ok=True)
    return root


def work_env() -> dict[str, str]:
    """给子进程的环境变量：它的临时文件（TMPDIR）落在工作目录。"""
    return {**os.environ, "TMPDIR": str(work_root())}


def use_work_tmp(prefix: str) -> Path:
    """建本次运行专用的目录，让 tempfile 和子进程都用它；进程退出时删掉。"""
    path = Path(tempfile.mkdtemp(prefix=prefix, dir=work_root()))
    os.environ["TMPDIR"] = str(path)
    tempfile.tempdir = str(path)
    atexit.register(shutil.rmtree, path, True)
    return path
