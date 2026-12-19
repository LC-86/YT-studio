"""飞轮和独立上传共用安全基线。写入须由飞轮在 BEGIN IMMEDIATE 内调用。"""
from contextlib import closing
import hashlib
import json
import sqlite3


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False)


def baseline(channel):
    youtube = channel.data['youtube']
    lock = dict(youtube, forbidden_titles=sorted(youtube['forbidden_titles']), postpublish=channel.data['postpublish'])
    rows = sorted((dict(row, aliases=sorted(row['aliases'])) for row in channel.protected), key=lambda r: r['episode'])
    return dict(pinned_channel_id=youtube['channel_id'], pinned_channel_config_sha256=channel.sha256,
                pinned_channel_lock=canonical(lock), pinned_protected_episodes=canonical(rows))


def conflict(db, channel):
    old = dict(db.execute("SELECT key,value FROM config WHERE key GLOB 'pinned_*'"))
    if not old:
        return None
    new = baseline(channel)
    if any(old.get(k) != new[k] for k in ('pinned_channel_id', 'pinned_channel_lock')) or not old.get('pinned_channel_config_sha256'):
        return 18, 'E_WRONG_CHANNEL_LOCK'
    current = {row['episode']: row for row in channel.protected}
    for row in json.loads(old['pinned_protected_episodes']):
        match = current.get(row['episode'])
        if (not match or any(match[k] != row[k] for k in ('slug', 'video_id'))
                or not set(row['aliases']).issubset(match['aliases'])):
            return 19, 'E_PROTECTED_EPISODE'
    return None


def pin(db, channel, *, acceptance=None, now=None):
    values = baseline(channel)
    if acceptance and (acceptance.sha != channel.sha256 or acceptance.by != 'Leo' or acceptance.item < 1
                       or channel.source is None):
        raise ValueError('需要 Leo、正整数事项号和当前配置文件的 SHA-256')
    db.executemany('''INSERT INTO config VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value
                      WHERE config.value<>excluded.value''', values.items())
    if acceptance:
        # 保持审计行为本事务最后一次 INSERT，首次建库时也能按 last_insert_rowid 取到回执。
        fingerprint = hashlib.sha256(values['pinned_protected_episodes'].encode()).hexdigest()
        db.execute('''INSERT INTO channel_config_acceptances
                      (channel_id,config_sha256,protected_fingerprint,accepted_by,item,note,accepted_at_bj)
                      VALUES(?,?,?,?,?,?,?)''', (values['pinned_channel_id'], channel.sha256, fingerprint,
                                                acceptance.by, acceptance.item, acceptance.note, now.isoformat()))


def upload_conflict(channel):
    """不创建飞轮库；已有基线时独立上传也不可绕过。"""
    path = channel.root / 'db.sqlite'
    if not path.exists():
        return None
    if path.resolve() != path or path.stat().st_nlink != 1:
        return 18, 'E_WRONG_CHANNEL_LOCK'
    # 只读预演不能留下 -wal/-shm；仅在确有在途 WAL 时走 SQLite 的读锁。
    wal = path.with_name('db.sqlite-wal')
    stable = not (wal.exists() and wal.stat().st_size)
    before = path.stat()
    uri = path.as_uri() + '?mode=ro' + ('&immutable=1' if stable else '')
    with closing(sqlite3.connect(uri, uri=True)) as db:
        issue = conflict(db, channel)
    if stable and ((wal.exists() and wal.stat().st_size) or before.st_mtime_ns != path.stat().st_mtime_ns
                   or before.st_ino != path.stat().st_ino):
        return 18, 'E_WRONG_CHANNEL_LOCK'
    return issue
