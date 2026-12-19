CREATE TABLE IF NOT EXISTS config(key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS episodes(
    slug TEXT PRIMARY KEY NOT NULL CHECK(slug GLOB ('ep'||episode_num||'-[a-z0-9]*') AND slug NOT GLOB '*[^a-z0-9-]*'),
    episode_num INTEGER UNIQUE NOT NULL CHECK(typeof(episode_num)='integer' AND episode_num BETWEEN 17 AND 999),
    card_id TEXT NOT NULL, phase TEXT NOT NULL, rev INTEGER NOT NULL DEFAULT 1, epoch INTEGER NOT NULL DEFAULT 1,
    level_snapshot TEXT NOT NULL CHECK(level_snapshot IN ('L3','L4')), seal_sha TEXT, publish_video_id TEXT UNIQUE,
    scheduled_at_bj TEXT UNIQUE, stop_state TEXT, managed_by TEXT NOT NULL DEFAULT 'flywheel',
    created_at_bj TEXT NOT NULL, updated_at_bj TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS candidates(
    day_bj TEXT NOT NULL, card_id TEXT NOT NULL, source_key TEXT UNIQUE NOT NULL, title TEXT NOT NULL,
    pushed_at_bj TEXT NOT NULL, deadline_bj TEXT NOT NULL, status TEXT NOT NULL, veto_reason TEXT,
    handoff_path TEXT, episode_slug TEXT UNIQUE REFERENCES episodes(slug), source_json TEXT NOT NULL,
    PRIMARY KEY(day_bj,card_id)
);
CREATE TABLE IF NOT EXISTS gate_runs(
    id INTEGER PRIMARY KEY, slug TEXT NOT NULL REFERENCES episodes(slug), gate TEXT NOT NULL,
    rev INTEGER NOT NULL, round INTEGER NOT NULL CHECK(round IN (1,2,3)), input_sha TEXT NOT NULL,
    verdict TEXT NOT NULL CHECK(verdict IN ('pass','fail')), report_path TEXT NOT NULL, created_at_bj TEXT NOT NULL,
    valid INTEGER NOT NULL DEFAULT 1, UNIQUE(slug,gate,rev,round)
);
CREATE TABLE IF NOT EXISTS halts(
    id INTEGER PRIMARY KEY, slug TEXT NOT NULL REFERENCES episodes(slug), gate TEXT NOT NULL, reason TEXT NOT NULL,
    report_paths_json TEXT NOT NULL, halted_at_bj TEXT NOT NULL, resolved_at_bj TEXT, resolved_by TEXT, resolve_note TEXT
);
CREATE UNIQUE INDEX IF NOT EXISTS unresolved ON halts(slug) WHERE resolved_at_bj IS NULL;
CREATE TABLE IF NOT EXISTS render_lease(
    slot_id INTEGER PRIMARY KEY CHECK(slot_id=1), slug TEXT NOT NULL REFERENCES episodes(slug),
    host TEXT NOT NULL CHECK(host IN ('mac','windows')), job_id TEXT NOT NULL, epoch INTEGER NOT NULL,
    acquired_at_bj TEXT NOT NULL, heartbeat_at_bj TEXT NOT NULL, lease_expires_at_bj TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS outbox(
    event_id TEXT PRIMARY KEY, target TEXT NOT NULL, subject TEXT NOT NULL, body TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'PENDING', attempts INTEGER NOT NULL DEFAULT 0, message_id TEXT,
    created_at_bj TEXT NOT NULL, sent_at_bj TEXT
);
CREATE TABLE IF NOT EXISTS calibration_ledger(
    slug TEXT PRIMARY KEY REFERENCES episodes(slug), ai_score REAL, leo_verdict TEXT,
    human_touches INTEGER NOT NULL DEFAULT 0 CHECK(human_touches >= 0),
    aesthetic_correction_added INTEGER NOT NULL DEFAULT 0 CHECK(aesthetic_correction_added IN (0,1)),
    reviewed_at_bj TEXT NOT NULL, seal_sha TEXT
);
CREATE TABLE IF NOT EXISTS corrections(id INTEGER PRIMARY KEY, text TEXT NOT NULL, by_user TEXT NOT NULL, created_at_bj TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS token_preflights(checked_at_bj TEXT PRIMARY KEY, healthy INTEGER NOT NULL CHECK(healthy IN (0,1)));
CREATE TABLE IF NOT EXISTS artifacts(slug TEXT REFERENCES episodes(slug), name TEXT, payload TEXT, PRIMARY KEY(slug,name));
CREATE TABLE IF NOT EXISTS registrations(
    slug TEXT REFERENCES episodes(slug), seal_sha TEXT, registration_id TEXT NOT NULL,
    record_dir TEXT NOT NULL, PRIMARY KEY(slug,seal_sha)
);
CREATE TABLE IF NOT EXISTS calibration_details(
    slug TEXT REFERENCES episodes(slug), seal_sha TEXT, ai_verdict TEXT NOT NULL, report_path TEXT NOT NULL,
    unresolved_json TEXT NOT NULL, PRIMARY KEY(slug,seal_sha)
);
CREATE TABLE IF NOT EXISTS review_events(
    slug TEXT REFERENCES episodes(slug), seal_sha TEXT, review_id TEXT, payload TEXT NOT NULL,
    PRIMARY KEY(slug,review_id)
);
CREATE TABLE IF NOT EXISTS covers(
    slug TEXT REFERENCES episodes(slug), seal_sha TEXT, by_user TEXT CHECK(by_user IN ('ai','leo')),
    version TEXT NOT NULL, recorded_at_bj TEXT NOT NULL, PRIMARY KEY(slug,seal_sha,by_user)
);
CREATE TABLE IF NOT EXISTS publication(
    slug TEXT PRIMARY KEY REFERENCES episodes(slug), seal_sha TEXT NOT NULL, manifest_sha TEXT NOT NULL,
    reserved_at_bj TEXT UNIQUE
);
CREATE TABLE IF NOT EXISTS private_reconciliations(
    slug TEXT PRIMARY KEY REFERENCES publication(slug), seal_sha TEXT NOT NULL, manifest_sha TEXT NOT NULL,
    video_id TEXT NOT NULL, reconciled_existing INTEGER NOT NULL CHECK(reconciled_existing=1),
    duration_pending INTEGER NOT NULL CHECK(duration_pending IN (0,1)), recorded_at_bj TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS schedule_confirmations(
    slug TEXT PRIMARY KEY REFERENCES episodes(slug), seal_sha TEXT NOT NULL, video_id TEXT NOT NULL,
    scheduled_at_bj TEXT NOT NULL, confirmed_by TEXT NOT NULL CHECK(confirmed_by IN ('Leo','L4')),
    confirmed_at_bj TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS channel_config_acceptances(
    id INTEGER PRIMARY KEY, channel_id TEXT NOT NULL, config_sha256 TEXT NOT NULL,
    protected_fingerprint TEXT NOT NULL, accepted_by TEXT NOT NULL CHECK(accepted_by='Leo'),
    item INTEGER NOT NULL CHECK(item>0), note TEXT, accepted_at_bj TEXT NOT NULL CHECK(substr(accepted_at_bj,-6)='+08:00')
);
CREATE TRIGGER IF NOT EXISTS acceptance_no_update BEFORE UPDATE ON channel_config_acceptances
BEGIN SELECT RAISE(ABORT, 'channel config audit is append-only'); END;
CREATE TRIGGER IF NOT EXISTS acceptance_no_delete BEFORE DELETE ON channel_config_acceptances
BEGIN SELECT RAISE(ABORT, 'channel config audit is append-only'); END;
CREATE TRIGGER IF NOT EXISTS acceptance_no_replace BEFORE INSERT ON channel_config_acceptances
WHEN EXISTS (SELECT 1 FROM channel_config_acceptances WHERE id=NEW.id)
BEGIN SELECT RAISE(ABORT, 'channel config audit is append-only'); END;

CREATE TABLE IF NOT EXISTS review_decisions(
    slug TEXT NOT NULL REFERENCES episodes(slug), seal_sha TEXT NOT NULL CHECK(length(seal_sha)=64),
    video_id TEXT NOT NULL, verdict TEXT NOT NULL CHECK(verdict IN ('approved','rejected')),
    by_user TEXT NOT NULL CHECK(by_user='Leo'), item INTEGER NOT NULL CHECK(typeof(item)='integer' AND item>0),
    authorized_publish_at_bj TEXT CHECK(authorized_publish_at_bj IS NULL OR
        (verdict='approved' AND substr(authorized_publish_at_bj,-6)='+08:00')),
    note TEXT, decided_at_bj TEXT NOT NULL CHECK(substr(decided_at_bj,-6)='+08:00'),
    PRIMARY KEY(slug,seal_sha), UNIQUE(video_id)
) WITHOUT ROWID;
CREATE TRIGGER IF NOT EXISTS review_no_update BEFORE UPDATE ON review_decisions
BEGIN SELECT RAISE(ABORT, 'review audit is append-only'); END;
CREATE TRIGGER IF NOT EXISTS review_no_delete BEFORE DELETE ON review_decisions
BEGIN SELECT RAISE(ABORT, 'review audit is append-only'); END;
CREATE TRIGGER IF NOT EXISTS review_no_replace BEFORE INSERT ON review_decisions
WHEN EXISTS (SELECT 1 FROM review_decisions WHERE (slug=NEW.slug AND seal_sha=NEW.seal_sha) OR video_id=NEW.video_id)
BEGIN SELECT RAISE(ABORT, 'review audit is append-only'); END;
CREATE TABLE IF NOT EXISTS superseded_videos(
    slug TEXT NOT NULL REFERENCES episodes(slug), seal_sha TEXT NOT NULL, video_id TEXT PRIMARY KEY NOT NULL,
    reason TEXT NOT NULL, superseded_at_bj TEXT NOT NULL, manifest_sha TEXT NOT NULL, reconciliation_json TEXT,
    UNIQUE(slug,seal_sha)
);
CREATE TABLE IF NOT EXISTS review_packets(
    slug TEXT NOT NULL REFERENCES episodes(slug), seal_sha TEXT NOT NULL, video_id TEXT NOT NULL,
    item INTEGER NOT NULL CHECK(item>0), posted_at_bj TEXT NOT NULL, PRIMARY KEY(slug,seal_sha)
);
CREATE TABLE IF NOT EXISTS schedule_items(
    slug TEXT PRIMARY KEY REFERENCES schedule_confirmations(slug), item INTEGER NOT NULL CHECK(item>0)
);
