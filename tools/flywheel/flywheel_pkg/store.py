"""Single coordinator on the Mac. Never put a WAL on a network share."""
from contextlib import contextmanager, closing
from datetime import datetime
import fcntl
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
import tempfile
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'channel'))
from channel_config import active
from channel_pins import conflict, pin

CHANNEL = active()
SCHEDULE = CHANNEL.data['schedule']
BJ = ZoneInfo(SCHEDULE['timezone'])
SSD = Path('/Volumes/MySSD')
DEFAULT_ROOT = Path(CHANNEL.data['runtime']['flywheel_root'])
LEGACY = SSD / '80-Runtime/studio-b'
PROTECTED = tuple(row['slug'] for row in CHANNEL.protected)
MIN_EPISODE = CHANNEL.data['episodes']['min_managed_episode']
DEFAULTS = dict(level=CHANNEL.data['workflow']['level_default'], veto_deadline_hhmm=SCHEDULE['veto_deadline_hhmm'],
                publish_hhmm=SCHEDULE['publish_hhmm'])
BLOCKED = ('HALTED', 'UPLOAD_PAUSED_TOKEN', 'KILL_REQUESTED')
TERMINAL = ('PUBLISHED', 'KILLED', 'UNSCHEDULED')


class Refused(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def timestamp(text):
    if not isinstance(text, str) or not text.endswith('+08:00') or 'T' not in text:
        raise ValueError('需要 ISO 北京时间 +08:00')
    return datetime.fromisoformat(text).astimezone(BJ)


def protected(path):
    # The Mac volume can be case-insensitive. Check lexical names before stat/open.
    folded = Path(str(path).casefold())
    return (folded.is_relative_to(str(LEGACY).casefold())
            or folded.is_relative_to(str(SSD / '10-Projects/apps/studio-b').casefold())
            or any(CHANNEL.protects(part) for part in folded.parts))


def safe_path(path):
    path = Path(path)
    if not path.is_absolute() or protected(path) or path.resolve() != path:
        raise ValueError('拒绝相对路径、保护期、旧库或链接')
    return path


def input_path(path):
    if protected(path) or protected(path.resolve()) or path.is_symlink() or not path.is_file():
        raise ValueError('输入文件缺失、受保护或不可为链接')
    return path.resolve()


def runtime():
    root = CHANNEL.root
    if root.is_relative_to(SSD):
        if not SSD.is_mount() or not (SSD / '80-Runtime').is_dir():
            raise Refused(3, 'E_DISK_UNMOUNTED')
    if (not root.is_absolute() or protected(root) or root.resolve() != root
            or root == SSD / '80-Runtime/flywheel/studio-b'):
        raise ValueError('拒绝旧库、链接或非法根目录')
    for child in ('db.sqlite', 'db.sqlite-wal', 'db.sqlite-shm', 'tick.lock', 'DISABLED', 'episodes'):
        path = root / child
        if path.is_symlink() or (path.is_file() and path.stat().st_nlink != 1):
            raise ValueError('运行根内不允许链接')
    return root


def check_slug(slug):
    match = re.fullmatch(r'ep(0[1-9]|[1-9][0-9]{1,2})-[a-z0-9]+(?:-[a-z0-9]+)*', slug)
    if not match or CHANNEL.protects(slug) or int(match[1]) < MIN_EPISODE:
        raise ValueError('E_PROTECTED_OR_INVALID_EPISODE')
    return int(match[1])


def episode(db, slug):
    number = check_slug(slug)
    row = db.execute('SELECT * FROM episodes WHERE slug=?', (slug,)).fetchone()
    if not row or row['episode_num'] != number or row['managed_by'] != 'flywheel':
        raise ValueError('未知或非飞轮管理的期号')
    return dict(row)


def blocked(ep):
    return next((s for s in (ep['stop_state'], ep['phase']) if s in BLOCKED), None)


def wip(db):
    return [dict(row) for row in db.execute('SELECT * FROM episodes ORDER BY episode_num')
            if row['phase'] not in TERMINAL or blocked(row)]


def config(db):
    settings = dict(db.execute("SELECT key,value FROM config WHERE key NOT GLOB 'pinned_*'"))
    if CHANNEL.source:
        for key in ('veto_deadline_hhmm', 'publish_hhmm'):
            settings[key] = SCHEDULE[key]
    return settings


@contextmanager
def tick_lock(root):
    root.mkdir(parents=True, exist_ok=True)
    with (root / 'tick.lock').open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise Refused(4, 'tick 正在运行') from exc
        yield


@contextmanager
def database(root, *, readonly=False, snapshot=False, acceptance=None, now=None):
    path = root / 'db.sqlite'
    if not readonly:
        root.mkdir(parents=True, exist_ok=True)
    fresh = readonly and not path.exists()
    uri = ':memory:' if fresh else path.as_uri() + ('?mode=ro' if readonly else '?mode=rwc')
    # SQLite 的 mode=ro 仍可能创建 -wal/-shm。无写入的预演只看已落主库的稳定快照，
    # 遇到尚未合并的 WAL 或并发修改就拒绝，不用 immutable 读过期状态。
    if snapshot and readonly and not fresh:
        wal = root / 'db.sqlite-wal'
        before = path.stat()

        def check_snapshot():
            current = path.stat()
            if ((wal.exists() and wal.stat().st_size) or current.st_ino != before.st_ino
                    or current.st_mtime_ns != before.st_mtime_ns):
                raise Refused(4, '数据库有在途写入，稍后重试预演')
        check_snapshot()
        uri += '&immutable=1'
    with closing(sqlite3.connect(uri, uri=True, isolation_level=None, timeout=5)) as db:
        db.row_factory = sqlite3.Row
        db.execute('PRAGMA foreign_keys=ON')
        if not readonly or fresh:
            if not fresh and db.execute('PRAGMA journal_mode=WAL').fetchone()[0] != 'wal':
                raise Refused(1, '无法启用 WAL')
            schema = Path(__file__).with_name('schema.sql').read_text()
            # 只为新库选择建表下限；CREATE IF NOT EXISTS 不改旧库的任何约束。
            if CHANNEL.source:
                schema = schema.replace('episode_num BETWEEN 17 AND 999', f'episode_num BETWEEN {MIN_EPISODE} AND 999')
                if MIN_EPISODE < 10:  # Studio-B 的个位期号固定补零，如 ep01。
                    schema = schema.replace("'ep'||episode_num||", "'ep'||printf('%02d',episode_num)||")
            db.executescript('BEGIN IMMEDIATE;\n' + schema)
            db.executemany('INSERT OR IGNORE INTO config VALUES(?,?)', DEFAULTS.items())
        if not acceptance:
            issue = conflict(db, CHANNEL)
            if issue:
                raise Refused(*issue)
        if not readonly and CHANNEL.source:
            pin(db, CHANNEL, acceptance=acceptance, now=now)
        if not readonly or fresh:
            db.commit()
        yield db
        if snapshot and readonly and not fresh:
            check_snapshot()


@contextmanager
def transaction(db, *, readonly=False):
    with db:
        db.execute('BEGIN' if readonly else 'BEGIN IMMEDIATE')
        yield


def artifact(db, slug, name, payload):
    # Keep the file intent in the same transaction as its business state. Tick can
    # replay a failed write without re-running a gate or losing a halt.
    data = None if payload is None else json.dumps(payload, ensure_ascii=False, indent=2) + '\n'
    db.execute('INSERT OR REPLACE INTO artifacts VALUES(?,?,?)', (slug, name, data))


def atomic_text(target, data):
    safe_path(target.parent).mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile('w', dir=target.parent, delete=False, encoding='utf8') as stream:
        temp = Path(stream.name)
        try:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
            temp.replace(target)
        finally:
            temp.unlink(missing_ok=True)


def flush_files(db, root):
    with transaction(db):
        for slug, name, data in db.execute('SELECT * FROM artifacts').fetchall():
            check_slug(slug)
            folder = root / 'episodes' / slug
            if folder.resolve() != folder or name not in ('HALT.json', 'rework_order.json', 'handoff.json', 'kill-receipt.json'):
                raise ValueError('产物路径越界')
            folder.mkdir(parents=True, exist_ok=True)
            target = folder / name
            if data is None:
                target.unlink(missing_ok=True)
            else:
                atomic_text(target, data)
            db.execute('DELETE FROM artifacts WHERE slug=? AND name=?', (slug, name))
