"""Paths for the in-repo copy. Never adopt the standalone studio's state."""
import os
from pathlib import Path
import re

SSD = Path('/Volumes/MySSD')
FLYWHEEL = Path(os.environ.get('FLYWHEEL_ROOT') or SSD / '80-Runtime/flywheel')
RUNTIME = Path(os.environ.get('STUDIO_B_ROOT') or FLYWHEEL / 'studio-b')
REPO = Path(os.environ.get('STUDIO_B_REPO') or Path(__file__).resolve().parents[3])


def check_root(root):
    path = Path(root)
    folded = Path(str(path).casefold())
    if (not path.is_relative_to(SSD) or folded.is_relative_to('/volumes/myssd/80-runtime/studio-b')
            or path == FLYWHEEL or path.resolve() != path):
        raise ValueError('拒绝旧库、链接或越界目录')
    for part in path.parts:
        writable(part)
    for name in ('db.sqlite', 'db.sqlite-wal', 'db.sqlite-shm'):
        db = path / name
        if db.is_symlink() or (db.is_file() and db.stat().st_nlink != 1):
            raise ValueError('数据库文件不可使用链接')


def writable(slug):
    if re.match(r'^ep0*1[456](?:-|$)', slug, re.I):
        raise ValueError('E_PROTECTED_EPISODE：第 14–16 期只允许 status')
