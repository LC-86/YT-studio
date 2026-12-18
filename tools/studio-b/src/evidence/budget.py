"""Reserve before dispatch. Grok reports cumulative group totals, never per-post charges."""
import re
import sqlite3
from uuid import uuid4
from contextlib import closing
from pathlib import Path

import yaml

from .common import SSD, RUNTIME, canonical_episode_key, guard, now, numbers

CONFIG = yaml.safe_load((Path(__file__).parents[2] / 'config/x_budget.yaml').read_text())
EP = CONFIG['episode']
LIMITS = {g['id']: g['max_calls'] for g in EP['quota_groups']}
POOL = CONFIG['pool']
CAP = min(160, POOL['studio_b_daily_cap'], POOL['total_daily_pool'] - POOL['radar_a_daily_cap'])
BLOCKED = {row['handle'].lower() for key in ('blocklist', 'sentinels_not_independent')
           for row in CONFIG[key]['handles']}
BLOCKED.update(h.lower() for h in CONFIG['official_not_independent']['example_handles'])


class BudgetExhausted(ValueError):
    exit_code = 16
    error_code = 'E_X_BUDGET_EXCEEDED'
    budget_exhausted = True

    def __init__(self):
        super().__init__('budget_exhausted')


def prepare_tables(db):
    """Migrate the original slug ledger atomically under the caller's write lock."""
    for table in ('usage', 'reservations'):
        if any(col[1] == 'slug' for col in db.execute(f'PRAGMA table_info({table})')):
            db.execute(f'ALTER TABLE {table} RENAME TO old_{table}')
    db.execute("""CREATE TABLE IF NOT EXISTS usage(
        day, episode_key, grp, n, PRIMARY KEY(day,episode_key,grp))""")
    db.execute("""CREATE TABLE IF NOT EXISTS reservations(
        reservation_id TEXT PRIMARY KEY, day TEXT NOT NULL, episode_key TEXT NOT NULL,
        grp TEXT NOT NULL, status TEXT NOT NULL CHECK(status IN ('reserved','reconciled')),
        consumed_run_id TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL)""")
    if db.execute('PRAGMA table_info(old_usage)').fetchone():
        db.create_function('episode_key', 1, canonical_episode_key)
        db.execute("""INSERT INTO usage SELECT day,episode_key(slug),grp,SUM(n)
                      FROM old_usage GROUP BY day,episode_key(slug),grp""")
        db.execute('DROP TABLE old_usage')
    if db.execute('PRAGMA table_info(old_reservations)').fetchone():
        rows = db.execute("""SELECT reservation_id,day,slug,grp,calls,status,created_at,updated_at
                             FROM old_reservations""")
        for rid, day, slug, grp, calls, status, created, updated in rows:
            # A legacy reconciled ticket has no known run, so no replay can match it.
            key = canonical_episode_key(slug)
            db.executemany('INSERT INTO reservations VALUES(?,?,?,?,?,NULL,?,?)',
                           ((rid if i == 0 else uuid4().hex, day, key, grp, status, created, updated)
                            for i in range(calls)))
        db.execute('DROP TABLE old_reservations')


class Budget:
    def __init__(self, path=None, *, root=None):
        if path is None:
            self.root = Path(root or RUNTIME)
            self.path = self.root / 'x-budget.sqlite'
        else:
            self.path = Path(path)
            self.root = Path(root) if root is not None else self.path.parent
        self._validate_path()

    def _validate_path(self):
        path = self.path.resolve()
        if not path.is_relative_to(SSD) or not path.is_relative_to(self.root.resolve()):
            raise ValueError('budget outside data root')
        return path

    def reserve(self, slug, group, calls=1, radar_used=0):
        guard(self.root)
        if (not slug.strip() or type(radar_used) is not int or radar_used < 0
                or group not in LIMITS or type(calls) is not int or calls <= 0):
            raise ValueError('invalid reservation')
        return self._update(slug, {group: calls}, radar_used)

    def snapshot(self):
        guard(self.root)
        return self._update('', {}, 0)

    def _update(self, slug, counts, radar_used, reported=None, ids=None, run_id=None):
        guard(self.root)
        path = self._validate_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(path)) as db, db:
            db.execute('BEGIN IMMEDIATE')
            prepare_tables(db)
            key = canonical_episode_key(slug)
            stamp = now()
            day = stamp[:10]
            rows = db.execute('SELECT episode_key,grp,n FROM usage WHERE day=?', (day,)).fetchall()
            today = sum(n for _, _, n in rows)
            receipt = {}
            if reported is not None:
                if run_id.split('-')[1] != day.replace('-', ''):
                    raise ValueError('E_X_MISSING_RESERVATION')
                covered = dict.fromkeys(LIMITS, 0)
                for rid in ids:
                    row = db.execute("""SELECT grp,status,consumed_run_id FROM reservations
                        WHERE reservation_id=? AND day=? AND episode_key=?""", (rid, day, key)).fetchone()
                    if not row:
                        raise ValueError('E_X_MISSING_RESERVATION')
                    group, status, consumed = row
                    if status == 'reconciled' and consumed != run_id:
                        raise ValueError('E_X_RESERVATION_REUSED')
                    covered[group] += 1
                if covered != counts:
                    raise ValueError('E_X_MISSING_RESERVATION')
                db.executemany("""UPDATE reservations SET status='reconciled', consumed_run_id=?, updated_at=?
                                  WHERE reservation_id=? AND status='reserved'""",
                               ((run_id, stamp, rid) for rid in ids))
                daily = max(today, reported)
                if daily > today:
                    db.execute("INSERT INTO usage VALUES(?,'','external',?) ON CONFLICT DO UPDATE SET n=n+excluded.n",
                               (day, daily-today))
            elif counts:
                group, calls = next(iter(counts.items()))
                used = dict(db.execute('SELECT grp,SUM(n) FROM usage WHERE episode_key=? GROUP BY grp', (key,)))
                if (used.get(group, 0)+calls > LIMITS[group]
                        or sum(used.values())+calls > min(40, EP['max_calls_per_episode'])
                        or len({s for s, _, _ in rows if s} | {key}) > EP['max_episodes_per_day']):
                    raise BudgetExhausted()
                daily = today + calls
                if daily > CAP:
                    raise BudgetExhausted()
                ids = [uuid4().hex for _ in range(calls)]
                db.execute('INSERT INTO usage VALUES(?,?,?,?) ON CONFLICT DO UPDATE SET n=n+excluded.n',
                           (day, key, group, calls))
                db.executemany("INSERT INTO reservations VALUES(?,?,?,?,'reserved',NULL,?,?)",
                               ((rid, day, key, group, stamp, stamp) for rid in ids))
                receipt = dict(reservation_ids=ids, reservation_id=ids[0], slug=slug,
                               episode_key=key, group=group, calls=calls)
            else:
                daily = today
            if daily > CAP or daily + radar_used > POOL['total_daily_pool']:
                raise BudgetExhausted()
            return dict(date_bj=day, used=daily, limit=CAP, remaining=CAP-daily, **receipt)

    def ingest(self, packet, slug, officials=()):
        guard(self.root)
        b = packet['budget_used']
        groups = b['by_group']
        if (not re.fullmatch(r'xb-[0-9]{8}-'+re.escape(slug)+r'-[0-9]{4}', packet['run_id'])
                or not isinstance(packet['posts'], list) or not isinstance(packet['notes'], list)
                or not isinstance(packet['official_baseline'], dict) or not isinstance(packet['dry_goods'], dict)
                or not isinstance(packet['core_official_entities'], list)
                or type(b['budget_exhausted']) is not bool
                or packet['schema'] != 'studio_b.x_evidence.v1' or packet['episode_slug'] != slug
                or set(groups) != set(LIMITS) or b['limit_today'] != CAP or b['limit_this_episode'] != 40
                or any(type(n) is not int or n < 0 for n in [*groups.values(), b['used_today'], b['used_this_episode']])
                or sum(groups.values()) != b['used_this_episode'] or b['used_today'] < sum(groups.values())
                or (packet['posts'] and not sum(groups.values()))):
            raise ValueError('invalid X packet')
        ids = packet.get('reservation_ids')
        if b['budget_exhausted'] and not b['used_this_episode'] and ids in ([], None):
            # Schema checks above guarantee empty posts and zero in every group.
            ids = []
        elif (not isinstance(ids, list) or not ids
              or any(not isinstance(i, str) or not i.strip() for i in ids) or len(set(ids)) != len(ids)):
            raise ValueError('E_X_MISSING_RESERVATION')
        self._update(slug, groups, 0, b['used_today'], ids, packet['run_id'])
        if b['budget_exhausted']:
            raise BudgetExhausted()
        denied = BLOCKED | {re.sub(r'\W', '', s.lower()) for s in [*officials, *packet['core_official_entities']]}
        result = []
        for post in packet['posts']:
            handle, pid, quote = post['author_handle'], post['post_id'], post['verbatim_quote']
            if (not re.fullmatch(r'\w{1,15}', handle, re.ASCII) or handle.lower() in denied
                    or not re.fullmatch(r'[0-9]+', pid) or post['url'] != f'https://x.com/{handle}/status/{pid}'
                    or post['author_role'] not in ('independent_engineer', 'independent_builder', 'researcher')
                    or post['stance'] not in ('positive', 'comparison', 'counterexample')
                    or post.get('is_retweet') or post.get('is_official') or post.get('is_employee')
                    or not post['why_independent'].strip() or len(quote) > 280 or quote.startswith('RT ')
                    or not re.search(r"\b(I|we|my|our)\b", quote, re.I)
                    or any(n not in numbers(quote) for n in post['numbers_claimed'])):
                continue
            result.append(dict(url=post['url'], root_entity='x:'+handle.lower(), tier='independent',
                               source_kind='x_post', stance=post['stance'], text=quote,
                               published_at=post.get('created_at')))
        return result
