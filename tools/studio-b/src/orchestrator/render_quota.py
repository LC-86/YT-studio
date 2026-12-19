"""逐次授权与原始占号分表保存；迁移由 State 的 BEGIN IMMEDIATE 包住。"""

from src.paths import CHANNEL

MAX_LIMIT = 5


def migrate(db):
    db.create_function('protected_episode', 1, CHANNEL.protects)
    # 新索引与两张表在同一事务内生效；兼容无授权表和旧版每期唯一授权两种库。
    old = db.execute("SELECT sql FROM sqlite_schema WHERE type='table' AND name='render_quota_overrides'").fetchone()
    if (old and 'episode_key NOT IN' not in old[0]
            and db.execute("SELECT 1 FROM sqlite_schema WHERE type='index' AND name='quota_episode_limit'").fetchone()):
        return
    db.execute(f'''CREATE TABLE new_render_quota(
        id INTEGER PRIMARY KEY, episode_key TEXT NOT NULL,
        slug TEXT NOT NULL, extra_attempts INTEGER NOT NULL CHECK(extra_attempts=1),
        granted_by TEXT NOT NULL CHECK(length(trim(granted_by))>0), reason TEXT NOT NULL CHECK(length(trim(reason))>0),
        prev_limit INTEGER NOT NULL CHECK(typeof(prev_limit)='integer' AND prev_limit BETWEEN 2 AND {MAX_LIMIT - 1}),
        new_limit INTEGER NOT NULL CHECK(new_limit=prev_limit+1),
        granted_at_bj TEXT NOT NULL CHECK(substr(granted_at_bj,-6)='+08:00'))''')
    db.execute(f'''CREATE TABLE new_render_attempts(
        episode_id TEXT NOT NULL, attempt INTEGER NOT NULL CHECK(typeof(attempt)='integer' AND attempt BETWEEN 1 AND {MAX_LIMIT}),
        queue_ticket_id TEXT, status TEXT NOT NULL CHECK(status IN ('reserved','running','completed','failed','interrupted')),
        reserved_at TEXT NOT NULL, updated_at TEXT NOT NULL, output TEXT, journal_event TEXT,
        PRIMARY KEY (episode_id, attempt))''')
    if db.execute("SELECT 1 FROM sqlite_schema WHERE type='table' AND name='full_render_attempts'").fetchone():
        db.execute('DROP VIEW IF EXISTS render_attempts')
        db.execute('INSERT INTO new_render_attempts SELECT * FROM full_render_attempts')
        db.execute('DROP TABLE full_render_attempts')
    if db.execute("SELECT 1 FROM sqlite_schema WHERE type='table' AND name='render_quota_overrides'").fetchone():
        db.execute('INSERT INTO new_render_quota SELECT * FROM render_quota_overrides')
        db.execute('DROP TABLE render_quota_overrides')
    db.execute('ALTER TABLE new_render_quota RENAME TO render_quota_overrides')
    db.execute('CREATE UNIQUE INDEX quota_episode_limit ON render_quota_overrides(episode_key,new_limit)')
    for action in ('UPDATE', 'DELETE'):
        db.execute(f'''CREATE TRIGGER quota_no_{action} BEFORE {action} ON render_quota_overrides
            BEGIN SELECT RAISE(ABORT, 'quota audit is append-only'); END''')
    # REPLACE 的隐式删除未必执行 DELETE 触发器。禁止替换旧 id、跨 slug 授权和跳号。
    db.execute('''CREATE TRIGGER quota_no_replace BEFORE INSERT ON render_quota_overrides
        WHEN protected_episode(NEW.episode_key) OR protected_episode(NEW.slug)
          OR EXISTS (SELECT 1 FROM render_quota_overrides WHERE id=NEW.id)
          OR EXISTS (SELECT 1 FROM render_quota_overrides WHERE slug=NEW.slug AND episode_key<>NEW.episode_key)
          OR NEW.prev_limit <> (SELECT coalesce(max(new_limit),2) FROM render_quota_overrides WHERE episode_key=NEW.episode_key)
          OR EXISTS (SELECT 1 FROM render_quota_overrides WHERE episode_key=NEW.episode_key AND slug<>NEW.slug)
        BEGIN SELECT RAISE(ABORT, 'invalid or duplicate render grant'); END''')
    db.execute('ALTER TABLE new_render_attempts RENAME TO full_render_attempts')
    db.execute('''CREATE VIEW render_attempts AS SELECT episode_id,attempt,queue_ticket_id AS ticket_id,
                  status,reserved_at,updated_at FROM full_render_attempts''')
    for action in ('INSERT', 'UPDATE OF episode_id,attempt'):
        db.execute(f'''CREATE TRIGGER attempt_limit_{action.split()[0]} BEFORE {action} ON full_render_attempts
            WHEN NEW.attempt>2 AND NOT EXISTS (
                SELECT 1 FROM render_quota_overrides WHERE episode_key=NEW.episode_id AND new_limit=NEW.attempt)
            BEGIN SELECT RAISE(ABORT, 'E_RENDER_ATTEMPT_LIMIT'); END''')
