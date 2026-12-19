"""单期只增一次，授权和原始占号分表保存；迁移由 State 的 BEGIN IMMEDIATE 包住。"""


def migrate(db):
    # 旧版 CHECK 只接受 1、2，SQLite 不能原地改 CHECK。表、视图与授权触发器一起提交。
    if db.execute("SELECT 1 FROM sqlite_schema WHERE type='table' AND name='render_quota_overrides'").fetchone():
        return
    db.execute('''CREATE TABLE render_quota_overrides(
        id INTEGER PRIMARY KEY, episode_key TEXT NOT NULL UNIQUE CHECK(episode_key NOT IN ('ep14','ep15','ep16')),
        slug TEXT NOT NULL UNIQUE, extra_attempts INTEGER NOT NULL CHECK(extra_attempts=1),
        granted_by TEXT NOT NULL CHECK(length(trim(granted_by))>0), reason TEXT NOT NULL CHECK(length(trim(reason))>0),
        prev_limit INTEGER NOT NULL CHECK(prev_limit=2), new_limit INTEGER NOT NULL CHECK(new_limit=3),
        granted_at_bj TEXT NOT NULL CHECK(substr(granted_at_bj,-6)='+08:00'))''')
    for action in ('UPDATE', 'DELETE'):
        db.execute(f'''CREATE TRIGGER quota_no_{action} BEFORE {action} ON render_quota_overrides
            BEGIN SELECT RAISE(ABORT, 'quota audit is append-only'); END''')
    # REPLACE 的隐式删除未必执行 DELETE 触发器。
    db.execute('''CREATE TRIGGER quota_no_replace BEFORE INSERT ON render_quota_overrides
        WHEN EXISTS (SELECT 1 FROM render_quota_overrides WHERE id=NEW.id OR slug=NEW.slug OR episode_key=NEW.episode_key)
        BEGIN SELECT RAISE(ABORT, 'invalid or duplicate render grant'); END''')
    db.execute('''CREATE TABLE new_render_attempts(
        episode_id TEXT NOT NULL, attempt INTEGER NOT NULL CHECK (attempt IN (1, 2, 3)),
        queue_ticket_id TEXT, status TEXT NOT NULL CHECK(status IN ('reserved','running','completed','failed','interrupted')),
        reserved_at TEXT NOT NULL, updated_at TEXT NOT NULL, output TEXT, journal_event TEXT,
        PRIMARY KEY (episode_id, attempt))''')
    if db.execute("SELECT 1 FROM sqlite_schema WHERE type='table' AND name='full_render_attempts'").fetchone():
        db.execute('DROP VIEW IF EXISTS render_attempts')
        db.execute('INSERT INTO new_render_attempts SELECT * FROM full_render_attempts')
        db.execute('DROP TABLE full_render_attempts')
    db.execute('ALTER TABLE new_render_attempts RENAME TO full_render_attempts')
    db.execute('''CREATE VIEW render_attempts AS SELECT episode_id,attempt,queue_ticket_id AS ticket_id,
                  status,reserved_at,updated_at FROM full_render_attempts''')
    for action in ('INSERT', 'UPDATE OF episode_id,attempt'):
        db.execute(f'''CREATE TRIGGER attempt_limit_{action.split()[0]} BEFORE {action} ON full_render_attempts
            WHEN NEW.attempt=3 AND NOT EXISTS (
                SELECT 1 FROM render_quota_overrides WHERE episode_key=NEW.episode_id)
            BEGIN SELECT RAISE(ABORT, 'E_RENDER_ATTEMPT_LIMIT'); END''')
