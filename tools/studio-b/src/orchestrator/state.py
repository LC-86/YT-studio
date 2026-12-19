"""Durable stage cursor; only committed transitions count as completed work."""
import fcntl
import hashlib
from src.evidence.common import bj_time, canonical_episode_key, validate_episode_slug
from src.factcheck import family
import json
import re
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from src.evidence import validate

from src.paths import CHANNEL, RUNTIME as ROOT, check_root, writable
from . import render_quota

BJ = ZoneInfo(CHANNEL.data['schedule']['timezone'])
STAGES = 'init evidence script_voice clipping_storyboard sample_gate full_render final_review final_gate ready_for_owner_publish'.split()
GATES = ('init', 'sample_gate', 'final_gate')


class Stop(Exception):
    def __init__(self, code, message):
        self.code = code
        super().__init__(message)


def guard(root=ROOT):
    try:
        check_root(root)
        disk = Path('/Volumes/MySSD')
        if (not disk.is_mount() or not (disk / '80-Runtime').is_dir()
                or not root.parent.is_dir() and root != ROOT):
            raise Stop(3, 'E_DISK_UNMOUNTED')
    except OSError as exc:
        raise Stop(3, 'E_DISK_UNMOUNTED') from exc
    if (root / 'DISABLED').exists():
        raise Stop(0, '')


def now():
    return datetime.now(BJ).isoformat()


def load(path):
    return json.loads(path.read_text())


def save(path, value):
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
    tmp.replace(path)
    return str(path)


def episode_key(slug):
    if not validate_episode_slug(slug):
        raise ValueError('无效期号')
    return canonical_episode_key(slug)


def brief(slug, topic=None, category=None, handoff=None, seeds=(), thesis=None, column=None):
    h = handoff if handoff is not None else {}
    meta = None
    if handoff is not None:
        if h['schema'] != 'radar.handoff.v1' or not isinstance(h['evidence'], list):
            raise ValueError('E_SCHEMA_INVALID')
        for key in ('longtail_keywords_en', 'risks', 'three_visuals_draft', 'negatives_same_day'):
            if not isinstance(h[key], list) or not all(isinstance(s, str) for s in h[key]):
                raise ValueError(key)
        for key in ('primary_keyword_en', 'core_thesis_en', 'core_thesis_zh', 'column'):
            if not isinstance(h[key], str) or not h[key].strip():
                raise ValueError(key)
        if not h['picked_at'].endswith('+08:00') or not h['source_video_internal']['source'] or not h['english_demand']:
            raise ValueError('invalid handoff metadata')
        datetime.fromisoformat(h['picked_at'])
        meta = dict(h, source_schema=h['schema'], radar_evidence=h['evidence'])
        seeds = re.findall(r'https://[^\s"<>\\]+', json.dumps(h['evidence'], ensure_ascii=False))
        topic = topic or h['primary_keyword_en']
        category, column, thesis = h['category'], h['column'], h['core_thesis_en']
    hour, minute = map(int, CHANNEL.data['schedule']['publish_hhmm'].split(':'))
    slot = (datetime.now(BJ) + timedelta(days=1)).replace(hour=hour, minute=minute, second=0).isoformat(timespec='seconds')
    data = dict(schema='studio_b.brief.v1', episode_slug=slug, entry_mode='radar_a' if meta else 'manual',
                category=category, column=column or category, topic_en=topic, core_thesis_en=thesis or topic,
                seed_urls=list(dict.fromkeys(seeds)), publish_slot=h.get('publish_slot') or slot,
                created_by=h.get('picked_by') or 'Leo', created_at=now(), handoff_meta=meta,
                longtail_keywords_en=h.get('longtail_keywords_en', []))
    if meta:
        data.update(core_thesis_zh=h['core_thesis_zh'], primary_keyword_en=h['primary_keyword_en'])
    validate(data)
    return data


class State:
    def __init__(self, root=ROOT, *, readonly=False):
        guard(root)
        self.root = root
        if readonly:
            self.db = sqlite3.connect((root / 'db.sqlite').as_uri() + '?mode=ro', uri=True)
            self.db.row_factory = sqlite3.Row
            return
        root.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(root / 'db.sqlite', timeout=5)
        self.db.row_factory = sqlite3.Row
        self.db.executescript('''
        PRAGMA journal_mode=WAL;
        PRAGMA synchronous=FULL;

        CREATE TABLE IF NOT EXISTS critic_dispatches(
          episode_key TEXT NOT NULL, revision INTEGER NOT NULL,
          critic_task_id TEXT NOT NULL, writer_model TEXT NOT NULL, writer_session TEXT NOT NULL,
          critic_model TEXT NOT NULL, critic_session TEXT NOT NULL, script_sha256 TEXT NOT NULL,
          written_at TEXT NOT NULL, recorded_at TEXT NOT NULL, PRIMARY KEY (episode_key, revision),
          UNIQUE(critic_task_id));
        CREATE TABLE IF NOT EXISTS privacy_approvals(
          episode_key TEXT NOT NULL, episode_slug TEXT NOT NULL, revision INTEGER NOT NULL,
          clip_id TEXT NOT NULL, png_sha256 TEXT NOT NULL, reviewer TEXT NOT NULL, approved_at TEXT NOT NULL,
          PRIMARY KEY (episode_key, revision, clip_id));
        CREATE TABLE IF NOT EXISTS history(
          episode_id TEXT, stage TEXT, revision INTEGER, output TEXT, finished_at TEXT);
        ''')

        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            if self.db.execute('SELECT 1 FROM critic_dispatches GROUP BY critic_task_id HAVING count(*) > 1').fetchone():
                raise ValueError('历史 critic_task_id 重复')
            self.db.execute('''CREATE UNIQUE INDEX IF NOT EXISTS idx_critic_dispatches_task_id
                               ON critic_dispatches(critic_task_id)''')
            columns = {row['name'] for row in self.db.execute('PRAGMA table_info(episodes)')}
            if 'episode_key' not in columns:
                if columns:
                    self.db.execute('ALTER TABLE episodes RENAME TO legacy_episodes')
                self.db.execute('''CREATE TABLE episodes(
                    episode_slug TEXT PRIMARY KEY, episode_key TEXT NOT NULL UNIQUE,
                    entry_mode TEXT NOT NULL, brief TEXT NOT NULL, stage TEXT NOT NULL,
                    visual_device TEXT, revision INTEGER DEFAULT 1, updated_at TEXT)''')
                if columns:
                    # Fail closed on duplicate historical keys; never discard an attempt.
                    for row in self.db.execute('SELECT * FROM legacy_episodes ORDER BY rowid'):
                        slug = row['episode_slug']
                        key = canonical_episode_key(slug)
                        self.db.execute('INSERT INTO episodes VALUES(?,?,?,?,?,?,?,?)',
                                        (slug, key, *tuple(row)[1:]))
                    self.db.execute('DROP TABLE legacy_episodes')
            if 'rejected_script_sha256' not in columns:
                self.db.execute('ALTER TABLE episodes ADD COLUMN rejected_script_sha256 TEXT')
            render_quota.migrate(self.db)
            aliases = {}
            for slug, key in self.db.execute('SELECT episode_slug,episode_key FROM episodes'):
                if canonical_episode_key(slug) != canonical_episode_key(key):
                    raise ValueError('历史期号不匹配')
                aliases[canonical_episode_key(slug)] = slug.split('-', 1)[0]
            for table, col in [('episodes', 'episode_key'), ('full_render_attempts', 'episode_id'),
                               ('critic_dispatches', 'episode_key')]:
                keys = self.db.execute(f'SELECT DISTINCT {col} FROM {table}').fetchall()
                seen = set()
                for (old,) in keys:
                    key = canonical_episode_key(old)
                    prefix = old.split('-', 1)[0]
                    # ep01 is the valid slug prefix for key ep1; ep012 is never an alias of ep12.
                    if key in seen or (prefix != key and prefix != aliases.setdefault(key, prefix)):
                        raise ValueError(f'历史期号别名冲突：{key}')
                    seen.add(key)
                for (old,) in keys:
                    key = canonical_episode_key(old)
                    if old != key:
                        self.db.execute(f'UPDATE {table} SET {col}=? WHERE {col}=?', (key, old))

    def approve_privacy(self, slug, clip_id, *, png_path, reviewer, revision=None, approved_at=None):
        guard(self.root)
        if approved_at is None:
            approved_at = now()
        if not bj_time(approved_at) or not all(isinstance(s, str) and s.strip() for s in (clip_id, reviewer)):
            raise ValueError('无效隐私审批')
        with self.exclusive(slug), self.db:
            if revision is None:
                revision = self.episode(slug)['revision']
            if type(revision) is not int or revision < 1:
                raise ValueError('无效审批版本')
            path = Path(png_path)
            if path.is_symlink() or not path.resolve().is_relative_to('/Volumes/MySSD') or not path.is_file():
                raise ValueError('无效 PNG 路径')
            record = dict(episode_key=episode_key(slug), episode_slug=slug, revision=revision, clip_id=clip_id,
                          png_sha256=hashlib.sha256(path.read_bytes()).hexdigest(), reviewer=reviewer, approved_at=approved_at)
            self.db.execute('''INSERT OR REPLACE INTO privacy_approvals VALUES(
                :episode_key,:episode_slug,:revision,:clip_id,:png_sha256,:reviewer,:approved_at)''', record)
            return record

    def privacy_approvals(self, slug, revision):
        return [dict(row) for row in self.db.execute('''SELECT * FROM privacy_approvals
            WHERE episode_key=? AND episode_slug=? AND revision=? ORDER BY clip_id''', (episode_key(slug), slug, revision))]

    def critic_dispatch(self, slug, revision):
        if type(revision) is not int or revision < 1:
            raise ValueError('无效审稿版本')
        row = self.db.execute('''SELECT d.*, e.episode_slug FROM critic_dispatches d JOIN episodes e
                               USING(episode_key) WHERE episode_key=? AND d.revision=?''',
                              (episode_key(slug), revision)).fetchone()
        return dict(row) if row else None

    def record_critic_dispatch(self, slug, *, writer_model, writer_session, critic_model,
                               critic_session, critic_task_id, written_at=None, revision=None):
        guard(self.root)
        key = episode_key(slug)
        fields = dict(writer_model=writer_model, writer_session=writer_session, critic_model=critic_model,
                      critic_session=critic_session, critic_task_id=critic_task_id)
        if (not all(isinstance(v, str) and v.strip() for v in fields.values())
                or family(writer_model) == family(critic_model) or writer_session.strip() == critic_session.strip()
                or written_at is not None and not bj_time(written_at)):
            raise ValueError('无效审稿派发')
        with self.exclusive(slug), self.db:
            self.db.execute('BEGIN IMMEDIATE')
            if revision is None:
                revision = self.episode(slug)['revision']
            old = self.critic_dispatch(slug, revision)
            if self.db.execute('''SELECT 1 FROM critic_dispatches WHERE critic_task_id=?
                    AND (episode_key<>? OR revision<>?)''', (critic_task_id, key, revision)).fetchone():
                raise ValueError('critic_task_id 已被占用')
            run = self.root / 'runs' / slug
            script = run / 'voiceover.txt'
            folder = run / f'v{revision}'
            path = folder / 'critic_dispatch.json'
            if any(p.is_symlink() for p in (run.parent, run, script, folder, path)) or not script.is_file():
                raise ValueError('稿件缺失或派发路径不安全')
            stamp = now()
            record = dict(fields, episode_key=key, episode_slug=slug, revision=revision,
                          script_sha256=hashlib.sha256(script.read_bytes()).hexdigest(),
                          written_at=written_at or (old['written_at'] if old else stamp),
                          recorded_at=old['recorded_at'] if old else stamp)
            if old and old != record:
                raise ValueError('同版本审稿派发冲突')
            if not old:
                self.db.execute('''INSERT INTO critic_dispatches VALUES(:episode_key,:revision,:critic_task_id,
                    :writer_model,:writer_session,:critic_model,:critic_session,:script_sha256,:written_at,:recorded_at)''', record)
            folder.mkdir(exist_ok=True)
            if old and path.exists():
                if load(path) != record:
                    raise ValueError('派发文件与数据库冲突')
                return record
            save(path, record)
            return record

    def init(self, data):
        validate(data)
        slug = data['episode_slug']
        writable(slug)
        with self.db:
            self.db.execute('INSERT INTO episodes(episode_slug,episode_key,entry_mode,brief,stage,updated_at) VALUES(?,?,?,?,?,?)',
                            (slug, episode_key(slug), data['entry_mode'], json.dumps(data), 'init', now()))
            folder = self.root / 'runs' / slug
            if folder.is_symlink() or folder.parent.is_symlink():
                raise ValueError('期目录不可为符号链接')
            folder.mkdir(parents=True, exist_ok=True)
            save(folder / 'brief.json', data)

    def episode(self, slug):
        episode_key(slug)
        row = self.db.execute('SELECT * FROM episodes WHERE episode_slug=?', (slug,)).fetchone()
        if not row:
            raise ValueError('未知期号')
        return dict(row)

    @contextmanager
    def exclusive(self, slug):
        writable(slug)
        self.episode(slug)
        with (self.root / 'runs' / slug / '.lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            yield

    def rename_slug(self, old_slug, new_slug):
        guard(self.root)
        if episode_key(old_slug) != episode_key(new_slug):
            raise ValueError('不可跨期改名')
        with self.exclusive(old_slug):
            original = json.loads(self.episode(old_slug)['brief'])
            updated = dict(original, episode_slug=new_slug)
            validate(updated)
            old = self.root / 'runs' / old_slug
            new = old.with_name(new_slug)
            if old.is_symlink() or new.exists() or new.is_symlink():
                raise ValueError('不安全的期目录')
            dispatches = {}
            for (rev,) in self.db.execute('SELECT revision FROM critic_dispatches WHERE episode_key=?', (episode_key(old_slug),)):
                folder = old / f'v{rev}'
                path = folder / 'critic_dispatch.json'
                if folder.is_symlink() or path.is_symlink() or (folder / 'critic.json').exists():
                    raise ValueError('已锁定或不安全的派发记录不可改名')
                record = self.critic_dispatch(old_slug, rev)
                if load(path) != record:
                    raise ValueError('派发文件与数据库冲突')
                dispatches[path.relative_to(old)] = record
            old.rename(new)
            try:
                with self.db:
                    self.db.execute('UPDATE episodes SET episode_slug=?,brief=?,updated_at=? WHERE episode_slug=?',
                                    (new_slug, json.dumps(updated), now(), old_slug))
                    self.db.execute('UPDATE history SET episode_id=? WHERE episode_id=?', (new_slug, old_slug))
                    self.db.execute('UPDATE privacy_approvals SET episode_slug=? WHERE episode_slug=?', (new_slug, old_slug))
                    for path, record in dispatches.items():
                        save(new / path, dict(record, episode_slug=new_slug))
                    save(new / 'brief.json', updated)
            except BaseException:
                new.rename(old)
                for path, record in dispatches.items():
                    save(old / path, record)
                save(old / 'brief.json', original)
                raise

    def attempts(self, slug):
        return [dict(r) for r in self.db.execute('SELECT * FROM full_render_attempts WHERE episode_id=? ORDER BY attempt', (episode_key(slug),))]

    def grant_render_quota(self, slug, extra, by, reason):
        if CHANNEL.protects(slug):
            raise Stop(19, 'E_PROTECTED_EPISODE')
        if type(extra) is not int or extra != 1 or not by.strip() or not reason.strip():
            raise ValueError('只能追加 1 次，必须填写授权人与原因')
        guard(self.root)
        with self.exclusive(slug), self.db:
            self.db.execute('BEGIN IMMEDIATE')
            key = self.episode(slug)['episode_key']
            last = self.latest_grant(slug)
            prev = last['new_limit'] if last else 2
            if prev >= render_quota.MAX_LIMIT or (last and last['slug'] != slug):
                raise Stop(14, 'E_RENDER_ATTEMPT_LIMIT：本期已达追加上限或原授权期名不符')
            row = self.db.execute('''INSERT INTO render_quota_overrides
                (episode_key,slug,extra_attempts,granted_by,reason,prev_limit,new_limit,granted_at_bj)
                VALUES(?,?,?,?,?,?,?,?) RETURNING *''',
                (key, slug, extra, by.strip(), reason.strip(), prev, prev + extra, now())).fetchone()
            return dict(row)

    def latest_grant(self, slug):
        return self.db.execute('''SELECT slug,new_limit FROM render_quota_overrides
                                  WHERE episode_key=? ORDER BY new_limit DESC LIMIT 1''', (episode_key(slug),)).fetchone()

    def check_render_limit(self, slug):
        row = self.latest_grant(slug)
        n = len(self.attempts(slug)) + 1
        if n > (row['new_limit'] if row and row['slug'] == slug else 2):
            raise Stop(14, 'E_FULL_RENDER_LIMIT_EXCEEDED / E_RENDER_ATTEMPT_LIMIT：整片额度已满，复盘票号和漏检原因。')
        return n

    def reserve(self, slug, output):
        writable(slug)
        guard(self.root)
        self.episode(slug)
        try:
            with self.db:
                self.db.execute('BEGIN IMMEDIATE')
                n = self.check_render_limit(slug)
                self.db.execute("INSERT INTO full_render_attempts VALUES(?,?,NULL,'reserved',?,?,?,NULL)",
                                (episode_key(slug), n, now(), now(), str(output)))
        except sqlite3.IntegrityError as exc:
            raise Stop(14, 'E_FULL_RENDER_LIMIT_EXCEEDED / E_RENDER_ATTEMPT_LIMIT：整片占号被拒。') from exc
        return n

    def reconcile(self, slug, attempt, ticket, status, event):
        writable(slug)
        with self.db:
            self.db.execute('''UPDATE full_render_attempts SET queue_ticket_id=coalesce(queue_ticket_id,?),
                status=?,journal_event=?,updated_at=? WHERE episode_id=? AND attempt=?''',
                            (ticket, status, event, now(), episode_key(slug), attempt))

    def previous(self, slug):
        row = self.db.execute('''SELECT visual_device FROM episodes WHERE visual_device IS NOT NULL
            AND rowid < (SELECT rowid FROM episodes WHERE episode_slug=?) ORDER BY rowid DESC LIMIT 1''', (slug,)).fetchone()
        return json.loads(row[0]) if row else None

    def advance(self, ep, output, *, back=None, rejected_script_sha256=None):
        stage, slug = ep['stage'], ep['episode_slug']
        writable(slug)
        target = back or STAGES[STAGES.index(stage) + 1]
        device = json.dumps(output['visual_device']) if 'visual_device' in output else None
        with self.db:
            cur = self.db.execute('''UPDATE episodes SET stage=?,updated_at=?,visual_device=coalesce(?,visual_device),
                rejected_script_sha256=?, revision=revision+? WHERE episode_slug=? AND stage=? AND revision=?''',
                (target, now(), device, rejected_script_sha256 if back == 'script_voice' else None,
                 int(bool(back) and (stage, back) != ('final_review', 'full_render')), slug, stage, ep['revision']))
            if not cur.rowcount:
                raise ValueError('阶段已变更')
            self.db.execute('INSERT INTO history VALUES(?,?,?,?,?)',
                            (slug, stage, ep['revision'], json.dumps(output, ensure_ascii=False), now()))

    def resume(self, slug, execute):
        with self.exclusive(slug):
            while True:
                guard(self.root)
                ep = self.episode(slug)
                if ep['stage'] in GATES or ep['stage'] == STAGES[-1]:
                    return ep['stage']
                result = execute(ep)
                guard(self.root)
                self.advance(ep, result)
