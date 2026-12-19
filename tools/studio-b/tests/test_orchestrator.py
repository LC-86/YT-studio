import hashlib
import json
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.orchestrator.cli import main
from src.orchestrator import pipeline
from src.orchestrator.queue_adapter import STAGE
from src.evidence.budget import LIMITS
from src.orchestrator.gates import ALL, Conflict, cleanup_episode_worktree, decide, post, register
from src.orchestrator.queue_adapter import DISPATCH, QUEUE, Queue
from src.orchestrator.state import ROOT, State, Stop, brief, load, save

SLUG = 'ep12-test'


@pytest.fixture
def root():
    path = Path(tempfile.mkdtemp(prefix='b7-', dir=ROOT / 'tmp'))
    try:
        yield path
    finally:
        shutil.rmtree(path)


@pytest.fixture
def db(root):
    state = State(root)
    state.init(brief(SLUG, 'Test review', 'tool'))
    try:
        yield state
    finally:
        state.db.close()


def test_unmounted(root):
    assert main(['status', SLUG], root / 'absent' / 'studio-b') == 3
    assert not list(root.iterdir())


def test_switch(root, capsys):
    assert main(['off'], root) == 0
    assert main(['bad-command'], root) == 0
    assert [p.name for p in root.iterdir()] == ['DISABLED']
    assert capsys.readouterr() == ('', '')
    assert main(['on'], root) == 0
    assert not list(root.iterdir())


def test_manual(root):
    assert main(['init', SLUG, '--manual', '--topic', 'Tools', '--category', 'hot'], root) == 0
    assert main(['run', SLUG], root) == 20
    assert main(['gate', SLUG, '1', 'approve'], root) == 0
    assert main(['status', SLUG], root) == 0
    assert load(root / 'runs' / SLUG / 'brief.json')['publish_slot'].endswith('T23:00:00+08:00')
    assert main(['init', '../escape', '--manual', '--topic', 'T', '--category', 'hot'], root) == 2


@pytest.mark.parametrize('slot', [None, '2026-12-17T23:00+08:00'])
def test_radar(root, slot):
    data = dict(schema='radar.handoff.v1', card_id='A22', category='principle', column='Lab',
                primary_keyword_en='Agents', core_thesis_en='Better tests', core_thesis_zh='测试',
                longtail_keywords_en=[], english_demand='yes', evidence=['https://example.org'] * 2,
                source_video_internal=dict(source='internal', notice='仅供内部参考，禁止公开署名'),
                risks=[], negatives_same_day=[], three_visuals_draft=['a','b','c'], picked_at='2026-12-14T10:00+08:00')
    if slot:
        data['publish_slot'] = slot
    path = save(root / 'input.json', data)
    assert main(['init', SLUG, '--from-handoff', path], root) == 0
    b = load(root / 'runs' / SLUG / 'brief.json')
    assert b['entry_mode'] == 'radar_a' and b['seed_urls'] == ['https://example.org']
    if slot:
        assert b['publish_slot'] == slot
    assert b['handoff_meta']['radar_evidence'] == data['evidence']
    data['source_video_internal']['notice'] = 'bad'
    with pytest.raises(ValueError):
        brief(SLUG, handoff=data)


def test_restart(db, root):
    seen = []
    decide(db, SLUG, 1, True)

    def step(ep):
        seen.append(ep['stage'])
        if len(seen) == 2:
            raise KeyboardInterrupt
        return {'path': str(root)}

    with pytest.raises(KeyboardInterrupt):
        db.resume(SLUG, step)
    db.db.close()
    new = State(root)
    try:
        assert new.resume(SLUG, step) == 'sample_gate'
        assert seen == ['evidence', 'script_voice', 'script_voice', 'clipping_storyboard']
    finally:
        new.db.close()


def test_crash_locks(db, root):
    assert db.reserve(SLUG, root / 'x') == 1
    db.db.close()
    reopened = State(root)
    try:
        assert reopened.reserve(SLUG, root / 'y') == 2
        with pytest.raises(Stop, match='E_FULL_RENDER_LIMIT_EXCEEDED') as err:
            reopened.reserve(SLUG, root / 'z')
        assert err.value.code == 14 and len(reopened.attempts(SLUG)) == 2
        with pytest.raises(sqlite3.IntegrityError):
            reopened.db.execute('UPDATE full_render_attempts SET attempt=3')
    finally:
        reopened.db.close()


def test_legacy_render_quota_migration_and_audit(root, capsys):
    old = sqlite3.connect(root/'db.sqlite')
    old.executescript('''CREATE TABLE full_render_attempts(
        episode_id TEXT NOT NULL, attempt INTEGER NOT NULL CHECK (attempt IN (1,2)),
        queue_ticket_id TEXT, status TEXT NOT NULL, reserved_at TEXT NOT NULL, updated_at TEXT NOT NULL,
        output TEXT, journal_event TEXT, PRIMARY KEY(episode_id, attempt));
        CREATE VIEW render_attempts AS SELECT episode_id, attempt, queue_ticket_id AS ticket_id FROM full_render_attempts;
        INSERT INTO full_render_attempts VALUES ('ep12',1,'t1','failed','a','b','out1','失败'),
                                                ('ep12',2,'t2','failed','c','d','out2','失败');''')
    before = old.execute('SELECT * FROM full_render_attempts ORDER BY attempt').fetchall()
    old.close()
    other = 'ep13-other'
    db = State(root)
    try:
        for slug in (SLUG, other):
            db.init(brief(slug, 'Test', 'tool'))
        assert [tuple(r) for r in db.db.execute('SELECT * FROM full_render_attempts ORDER BY attempt')] == before
        assert [r[0] for r in db.db.execute('SELECT ticket_id FROM render_attempts ORDER BY attempt')] == ['t1','t2']
        with pytest.raises(Stop) as err:
            db.reserve(SLUG, 'denied')
        assert err.value.code == 14
        fields = ['--extra','1','--by','owner','--reason','零帧失败','--json']
        for n in (14, 15, 16):
            assert main(['render-quota','grant',f'ep{n}-protected',*fields], root) == 19
        assert main(['render-quota','grant',SLUG,*fields], root) == 0
        receipt = json.loads(capsys.readouterr().out)
        assert receipt == dict(id=1, episode_key='ep12', slug=SLUG, extra_attempts=1, granted_by='owner',
                               reason='零帧失败',prev_limit=2,new_limit=3,granted_at_bj=receipt['granted_at_bj'])
        assert receipt['granted_at_bj'].endswith('+08:00')
        assert db.reserve(SLUG, 'out3') == 3
        assert [db.reserve(other, name) for name in ('x','y')] == [1,2]
        for slug in (SLUG, other):
            with pytest.raises(Stop) as err:
                db.reserve(slug, 'denied')
            assert err.value.code == 14
        for sql in ['DELETE FROM render_quota_overrides', "UPDATE render_quota_overrides SET reason='changed'",
                    'INSERT OR REPLACE INTO render_quota_overrides SELECT * FROM render_quota_overrides',
                    "UPDATE full_render_attempts SET episode_id='ep13' WHERE attempt=3"]:
            with pytest.raises(sqlite3.IntegrityError), db.db:
                db.db.execute(sql)
        assert dict(db.db.execute('SELECT * FROM render_quota_overrides').fetchone()) == receipt
    finally:
        db.db.close()


def test_upgrade_single_grant_and_append_to_limit(db, root):
    # 现役旧版：两张普通票和一张追加票均已失败，旧 CHECK 与 UNIQUE 不允许再次授权。
    db.db.executescript('''DROP VIEW render_attempts;
        DROP TABLE full_render_attempts;
        DROP TABLE render_quota_overrides;
        CREATE TABLE render_quota_overrides(id INTEGER PRIMARY KEY, episode_key TEXT UNIQUE, slug TEXT UNIQUE,
            extra_attempts INTEGER, granted_by TEXT, reason TEXT, prev_limit INTEGER CHECK(prev_limit=2),
            new_limit INTEGER CHECK(new_limit=3), granted_at_bj TEXT);
        CREATE TABLE full_render_attempts(episode_id TEXT, attempt INTEGER CHECK(attempt IN (1,2,3)),
            queue_ticket_id TEXT, status TEXT, reserved_at TEXT, updated_at TEXT, output TEXT, journal_event TEXT,
            PRIMARY KEY(episode_id,attempt));
        CREATE VIEW render_attempts AS SELECT episode_id,attempt FROM full_render_attempts;''')
    with db.db:
        db.db.execute("INSERT INTO render_quota_overrides VALUES(7,'ep12',?,1,'owner','首次',2,3,?)",
                      (SLUG, '2026-12-19T00:00:00+08:00'))
        for i in range(1, 4):
            db.db.execute("INSERT INTO full_render_attempts VALUES('ep12',?,?,'failed','a','b','out','失败')", (i, f't{i}'))
    before = db.attempts(SLUG)
    first = dict(db.db.execute('SELECT * FROM render_quota_overrides').fetchone())
    db.db.close()
    upgraded = State(root)
    try:
        assert upgraded.attempts(SLUG) == before
        second = upgraded.grant_render_quota(SLUG, 1, 'owner', '第二次')
        assert (second['prev_limit'], second['new_limit']) == (3, 4)
        assert upgraded.reserve(SLUG, 'out4') == 4
        with pytest.raises(Stop) as err:
            upgraded.reserve(SLUG, 'denied')
        assert err.value.code == 14
        with pytest.raises(sqlite3.IntegrityError), upgraded.db:
            upgraded.db.execute('UPDATE full_render_attempts SET attempt=5 WHERE attempt=4')
        third = upgraded.grant_render_quota(SLUG, 1, 'owner', '第三次')
        assert (third['prev_limit'], third['new_limit']) == (4, 5)
        assert upgraded.reserve(SLUG, 'out5') == 5
        for action in (lambda: upgraded.reserve(SLUG, 'out6'), lambda: upgraded.grant_render_quota(SLUG, 1, 'owner', '超限')):
            with pytest.raises(Stop) as err:
                action()
            assert err.value.code == 14
    finally:
        upgraded.db.close()
    reopened = State(root)
    try:
        assert [dict(r) for r in reopened.db.execute('SELECT * FROM render_quota_overrides ORDER BY id')] == [first, second, third]
        assert len(reopened.attempts(SLUG)) == 5
    finally:
        reopened.db.close()


def test_atomic_race(db, root):
    def claim(index):
        other = State(root)
        try:
            return other.reserve(SLUG, root / str(index))
        except Stop as exc:
            return exc.code
        finally:
            other.db.close()
    with ThreadPoolExecutor(max_workers=4) as pool:
        assert sorted(pool.map(claim, range(4))) == [1, 2, 14, 14]


@pytest.mark.parametrize('host', ['auto', 'mac', 'windows'])
def test_dispatch_route_only_full(root, host):
    options = dict(host=host, zig_cache=root/'zig', job_id='one', parity_file=root/'parity.json')
    full = Queue.command(root/'data', root/'out.mp4', **options)
    assert full[:4] == [DISPATCH, 'render', '--host', host]
    assert full[full.index('--parity-file')+1] == str(root/'parity.json')
    assert full[full.index('--job-id')+1] == 'one'
    sample = Queue.command(root/'data', root/'sample.mp4', 35, **options)
    assert sample[:5] == ['/usr/bin/caffeinate', '-dims', 'npm', 'run', 'render']
    assert '--host' not in sample and sample[-1] == '0-2099'


def render_inputs(data, root, monkeypatch, *, mock_stage=True):
    # 队列协议测试替换了整个 Popen（含 Node 探针）；底座启动与缺包由飞轮和调度器实测。
    if mock_stage:
        monkeypatch.setattr('render_preflight.check_stage', lambda stage, media: None)
    media = root/'channel-media'
    monkeypatch.setenv('RAYCHUI_MEDIA_ROOT', str(media))
    for library in ('stage', 'parts', 'sfx'):
        for line in (STAGE.parent/library/'media.sha256').read_text().splitlines():
            if line[66:].startswith(('stage/', 'paper/', 'sfx/')):
                path = media/line[66:]
                path.parent.mkdir(parents=True, exist_ok=True)
                path.touch()
    (data/'assets').mkdir(parents=True)
    for name in ('layout', 'route', 'words'):
        save(data/f'{name}.json', {})


def test_direct_queue_preflight_before_poll_or_reserve(db, root, monkeypatch):
    render_inputs(root, root, monkeypatch, mock_stage=False)
    monkeypatch.setattr('src.orchestrator.queue_adapter.STAGE', root/'missing-stage')
    q = Queue(root, call=lambda cmd: pytest.fail('禁止排队'))
    with pytest.raises(ValueError) as err:
        q.render(db, SLUG, root, root/'final.mp4')
    assert str(root/'missing-stage/node_modules') in err.value.details['missing_files']
    assert not db.attempts(SLUG)
    (root/'layout.json').unlink()
    with pytest.raises(ValueError, match='layout.json'):
        q.render(db, SLUG, root, root/'final.mp4')
    assert not db.attempts(SLUG)


def test_reservation_before_spawn_and_journal(db, root, monkeypatch):
    render_inputs(root, root, monkeypatch)
    q = Queue(root, call=lambda cmd: b'{"current":null,"waiting":[]}')
    q.journal = root / 'journal.jsonl'
    out = root / 'attempt-1/final.mp4'

    def start(cmd, cwd, env, start_new_session):
        other = State(root)
        try:
            assert other.attempts(SLUG)[0]['status'] == 'reserved'
        finally:
            other.db.close()
        assert cmd[:5] == ['/usr/bin/caffeinate', '-dims', 'npm', 'run', 'render']
        assert cmd[cmd.index('--out')+1] == str(out)
        assert cmd[cmd.index('--assets')+1] == str(root / 'assets')
        assert cmd[cmd.index('--zig-cache')+1] == str(root / 'zig-cache' / SLUG)
        assert env['RAYCHUI_MEDIA_ROOT'] == str(q.media_root) and start_new_session
        raise KeyboardInterrupt

    monkeypatch.setattr(subprocess, 'Popen', start)
    with pytest.raises(KeyboardInterrupt):
        q.render(db, SLUG, root, out)
    q.journal.write_text(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in [
        dict(event='登记', id='B', out=str(out)), dict(event='完成', id='B')]))
    out.touch()
    q.render(db, SLUG, root, out)
    row, = db.attempts(SLUG)
    assert row['queue_ticket_id'] == 'B' and row['journal_event'] == '完成'


def test_yield(root):
    calls = []
    q = Queue(root, call=calls.append)
    status = dict(current=dict(id='B', pausable=True), waiting=[dict(id='F1'), dict(id='F2')])
    assert q.yield_to_owner('B', status) == 'pause'
    status['current']['pausable'] = False
    assert q.yield_to_owner('B', status) == 'defer'
    status.update(current=None, paused=[dict(id='B')])
    q.yield_to_owner('B', status)
    status['waiting'].pop()
    q.yield_to_owner('B', status)
    assert calls == [[QUEUE, 'pause', 'B']]
    status['waiting'].clear()
    q.yield_to_owner('B', status)
    assert calls[-1] == [QUEUE, 'resume', 'B']


def test_rate_cross_restart_and_sample(root):
    calls = []
    clock = [0]
    def call(cmd):
        calls.append(cmd)
        return '{"current":{"id":"F"},"waiting":[]}'
    q = Queue(root, lambda: clock[0], call)
    with pytest.raises(Stop, match='延后'):
        q.before_sample()
    clock[0] = 59.99
    with pytest.raises(Stop, match='限频'):
        Queue(root, lambda: clock[0], call).poll_status(1)
    clock[0] = 60
    q.poll_status()
    assert calls == [[QUEUE, 'status', '--json']] * 2


@pytest.mark.parametrize('status', ['submitted', 'pending', 'offline', 'malformed'])
def test_refuse_cleanup(root, status):
    tree = root / SLUG
    def query(path):
        assert path == ALL
        if status == 'offline':
            raise OSError('desk unavailable')
        if status == 'malformed':
            return {}
        return dict(registrations=[dict(status=status, videoPath=str(tree / 'f.mp4'))])
    with pytest.raises(Stop) as err:
        cleanup_episode_worktree(tree, query, lambda _: pytest.fail())
    assert err.value.code == 15


def test_withdrawn_cleanup(root):
    tree = root / SLUG
    result = cleanup_episode_worktree(tree, lambda _: dict(registrations=[dict(status='withdrawn')]), str)
    assert result == str(tree.resolve())


@pytest.mark.parametrize('withdraw', [True, False])
def test_archive_409(root, withdraw):
    reg = dict(id='reg-19-aaaaaaaaaaaa', status='submitted', videoPath='/video')
    def desk(path, payload=None):
        if path == ALL:
            return dict(registrations=[reg])
        raise Conflict('review_exists')
    with pytest.raises(Stop, match='409') as err:
        post(root, dict(videoPath='/video'), reg['id'] if withdraw else None, desk)
    assert err.value.code == 0
    assert load(next(root.glob('conflict-*.json')))['records'] == [reg]


def test_cli_resumes_after_missing_agent_output(root, db, monkeypatch):
    from src.orchestrator import pipeline
    calls = []
    def collect(data, folder, **kwargs):
        calls.append(data['episode_slug'])
        save(folder / 'evidence.json', {'status': 'ready'})
        return {'status': 'ready'}
    monkeypatch.setattr(pipeline.evidence, 'collect', collect)
    decide(db, SLUG, 1, True)
    for command in ('run', 'resume'):
        assert main([command, SLUG], root) == 1
        assert db.episode(SLUG)['stage'] == 'script_voice'
    assert calls == [SLUG]


def test_previous_device(db):
    device = dict(variant='paper')
    db.advance(db.episode(SLUG), dict(visual_device=device))
    db.init(brief('ep13-next', 'Next issue', 'tool'))
    assert db.previous('ep13-next') == device
    assert db.previous(SLUG) is None


def test_desk_attachments(root):
    save(root / 'sample-context.json', {'version': 1})
    frames = [save(root / f'{i}.json', {}) for i in range(5)]
    def desk(path, payload):
        assert path == '/api/registrations'
        context = load(Path(payload['contextIndexPath']))['studio_b']
        assert context['attachments'] == frames and context['review']['verdict'] == 'pass'
        return dict(id='reg-1', videoPath=payload['videoPath'])
    register(root, root, root, 1, root/'sample.mp4', 'sample', dict(verdict='pass'), frames, desk)
    with pytest.raises(ValueError):
        register(root, root, root, 1, root/'sample.mp4', 'sample', {}, frames[:4], desk)


@pytest.mark.parametrize('reject', [True, False])
def test_owner_only(db, root, monkeypatch, reject):
    monkeypatch.setattr(subprocess, 'Popen', lambda *a, **kw: pytest.fail('不应启动子进程'))
    video = root / 'file.mp4'
    video.write_bytes(b'approved')
    reg = dict(id='registered', sha256=hashlib.sha256(b'approved').hexdigest(), status='submitted', videoPath=str(video))
    def desk(path):
        assert path == ALL
        return dict(registrations=[reg])
    decide(db, SLUG, 1, True)
    folder = root / 'runs' / SLUG / 'v1'
    assert db.resume(SLUG, lambda _: {}) == 'sample_gate'
    save(folder / 'sample-registration.json', reg)
    with pytest.raises(Stop):
        decide(db, SLUG, 2, True, fetcher=lambda _: dict(registrations=[]))
    if reject:
        assert decide(db, SLUG, 2, False, '换开头', desk) == 'script_voice'
        assert db.episode(SLUG)['revision'] == 2
        return
    assert decide(db, SLUG, 2, True, fetcher=desk) == 'full_render'
    assert db.resume(SLUG, lambda _: {}) == 'final_gate'
    save(folder / 'full-registration.json', reg)
    save(folder / 'full-desk.json', dict(studio_b=dict(attachments=['a','b','c'])))
    video.write_bytes(b'changed')
    with pytest.raises(Stop, match='视频已变更'):
        decide(db, SLUG, 3, True, fetcher=desk)
    video.write_bytes(b'approved')
    assert decide(db, SLUG, 3, True, fetcher=desk) == 'ready_for_owner_publish'
    result = load(folder / 'owner-checklist.json')
    assert result['account'] == '@raychuiai' and not result['confirmed']
    assert result['publish_slot'].endswith('23:00:00+08:00') and result['version'] == 1
    assert db.resume(SLUG, lambda _: pytest.fail()) == 'ready_for_owner_publish'


def test_immutable_episode(db, root):
    db.reserve(SLUG, 'a')
    db.reserve(SLUG, 'b')
    other = 'ep12-other'
    with pytest.raises(sqlite3.IntegrityError):
        db.init(brief(other, 'Other', 'tool'))
    with pytest.raises(ValueError):
        db.rename_slug(SLUG, 'ep13-other')
    db.rename_slug(SLUG, other)
    assert load(root / 'runs' / other / 'brief.json')['episode_slug'] == other
    assert [r['episode_id'] for r in db.attempts(other)] == ['ep12', 'ep12']
    with pytest.raises(Stop) as err:
        db.reserve(other, 'c')
    assert err.value.code == 14


def test_migrate(db, root):
    db.reserve(SLUG, 'a')
    with db.db:
        db.db.execute('UPDATE full_render_attempts SET episode_id=?', (SLUG,))
        db.db.execute('CREATE TABLE old AS SELECT episode_slug,entry_mode,brief,stage,visual_device,revision,updated_at FROM episodes')
        db.db.execute('DROP TABLE episodes')
        db.db.execute('ALTER TABLE old RENAME TO episodes')
    new = State(root)
    try:
        assert new.episode(SLUG)['episode_key'] == 'ep12'
        assert new.reserve(SLUG, 'b') == 2
    finally:
        new.db.close()


def test_refuse_live_cache(db, root):
    live = STAGE / '.work/zig'
    with pytest.raises(ValueError):
        Queue.command(root, root/'out', zig_cache=live)
    with pytest.raises(ValueError):
        Queue(root).render(db, SLUG, root, root/'out', zig_cache=live)


@pytest.mark.parametrize('seconds', [None, 30, 45])
def test_disabled_mid_wait_terminates_process(db, root, monkeypatch, seconds):
    render_inputs(root, root, monkeypatch)
    calls = []
    out = root / 'video.mp4'
    q = Queue(root, call=lambda cmd: calls.append(cmd) or '{"current":null,"waiting":[]}')
    q.journal = root/'journal'
    class Process:
        def wait(self, timeout=None):
            if timeout == 0.1:
                (root/'DISABLED').touch()
                q.journal.write_text(json.dumps(dict(event='登记', id='mine', out=str(out)))+'\n')
            if timeout:
                raise subprocess.TimeoutExpired('render', timeout)
            calls.append('reaped')
        def terminate(self): calls.append('terminate')
        def kill(self): calls.append('kill')
    monkeypatch.setattr(subprocess, 'Popen', lambda *a, **kw: Process())
    with pytest.raises(Stop) as err:
        q.render(db, SLUG, root, out, seconds)
    assert err.value.code == 0 and calls[-3:] == ['terminate', 'kill', 'reaped']
    assert ([QUEUE, 'pause', 'mine'] in calls) == (seconds != 30)
    if seconds is None:
        assert db.attempts(SLUG)[0]['status'] == 'interrupted'


@pytest.mark.parametrize('seconds', [31, 45])
def test_long_sample_31_45s_tracks_and_yields(db, root, monkeypatch, seconds):
    calls, clock = [], [0]
    out = root/'sample.mp4'
    def call(cmd):
        calls.append(cmd)
        if not clock[0]:
            return '{"current":null,"waiting":[]}'
        return json.dumps(dict(current=dict(id='mine', pausable=True), waiting=['A', 'B']))
    q = Queue(root, lambda: clock[0], call)
    q.journal = root/'journal'
    class Process:
        def wait(self, timeout):
            if clock[0] < 60:
                clock[0] += 30
                q.journal.write_text(json.dumps(dict(event='登记', id='mine', out=str(out)))+'\n')
                raise subprocess.TimeoutExpired('render', timeout)
            out.touch()
            return 0
    monkeypatch.setattr(subprocess, 'Popen', lambda *a, **kw: Process())
    q.render(db, SLUG, root, out, seconds)
    assert calls == [[QUEUE, 'status', '--json']]*2 + [[QUEUE, 'pause', 'mine']]
    assert not db.attempts(SLUG)


def test_reserve_x(db, root, monkeypatch, capsys):
    connect = sqlite3.connect
    def isolated(path, *args, **kwargs):
        assert Path(path).resolve().is_relative_to(root)
        return connect(path, *args, **kwargs)
    monkeypatch.setattr(sqlite3, 'connect', isolated)
    group = 'positive_firsthand'
    slug = 'ep17-local'
    db.init(brief(slug, 'Test review', 'tool'))
    assert main(['reserve-x', slug, '--group', group, '--calls', '2'], root) == 0
    receipt = json.loads(capsys.readouterr().out)
    assert receipt['remaining'] == 158 and len(set(receipt['reservation_ids'])) == 2
    packet = dict(schema='studio_b.x_evidence.v1', episode_slug=slug, topic_en='Test review', posts=[],
                  run_id='xb-'+receipt['date_bj'].replace('-', '')+'-'+slug+'-1200', official_baseline={},
                  dry_goods={}, notes=[], core_official_entities=[],
                  budget_used=dict(limit_today=160, limit_this_episode=40, used_this_episode=2,
                                   used_today=2, budget_exhausted=False, by_group=dict.fromkeys(LIMITS, 0) | {group: 2}))
    docs = [dict(url=f'https://example.org/{i}', text=f'This is the sample number {i}.',
                 root_entity=str(i), tier='independent' if i else 'official', source_kind='web') for i in range(3)]
    monkeypatch.setattr(pipeline.evidence, 'discover', lambda *a: (docs, ['checked']))
    step = pipeline.Pipeline(db)
    ep = dict(db.episode(slug), stage='evidence')
    path = root/'runs'/slug/'x_packet.json'
    for payload in (packet, dict(packet, reservation_ids=['fake'])):
        save(path, payload)
        with pytest.raises(ValueError, match='E_X_MISSING_RESERVATION'):
            step(ep)
    packet.update(reservation_ids=receipt['reservation_ids'])
    save(path, packet)
    for _ in range(2):
        assert load(Path(step(ep)['path']))['status'] == 'ready'
    save(path, dict(packet, run_id=packet['run_id'][:-4]+'1201'))
    with pytest.raises(ValueError, match='E_X_RESERVATION_REUSED'):
        step(ep)
    packet['budget_used'].update(used_this_episode=0, budget_exhausted=True, by_group=dict.fromkeys(LIMITS, 0))
    save(path, dict(packet, reservation_ids=[]))
    with pytest.raises(Stop, match='E_X_BUDGET_EXCEEDED') as err:
        step(ep)
    assert err.value.code == 16


def critic_files(run, db=None):
    (run/'voiceover.txt').write_bytes(b'Hello.\r\n')
    meta = dict(writer_model='gpt', writer_session='w', critic_model='claude', critic_session='c',
                critic_task_id='job', written_at='2026-12-14T10:00:00+08:00')
    if db:
        db.record_critic_dispatch(SLUG, **meta)
    else:
        (run/'v1').mkdir()
        save(run/'v1'/'critic_dispatch.json', dict(meta, episode_slug=SLUG, revision=1,
             script_sha256=hashlib.sha256(b'Hello.\r\n').hexdigest()))
    report = dict(schema='studio_b.critic_report.v1', episode_slug=SLUG, revision=1, verdict='pass', blocking_issues=[],
                  script_sha256=hashlib.sha256(b'Hello.\r\n').hexdigest(), critic_model='claude',
                  critic_session='c', critic_task_id='job', checked_at='2026-12-14T11:00:00+08:00')
    save(run/'v1'/'critic_report.json', report)
    return report


@pytest.mark.parametrize('change', [None, dict(verdict='rewrite', blocking_issues=[dict(
    lock='L1_numbers', para=1, sentence_index=1, text='Hello.', expected='Hello twice.')]),
    {'revision':2}, {'critic_session':'w'}, {'script_sha256':'bad'}])
def test_critic_bridge(root, change):
    report = critic_files(root)
    args = (root, SLUG, 1, 'Hello.\r\n')
    assert pipeline.load_verified_critic(*args) == load(root/'v1'/'critic.json')
    path = root/'v1'/'critic_report.json'
    if change:
        save(path, report | change)
    else:
        path.write_text('reviewed')
    with pytest.raises(Stop) as err:
        pipeline.load_verified_critic(*args)
    assert err.value.code == 11


@pytest.mark.parametrize('change', [dict(critic_task_id=''), dict(written_at='2026-12-14T00:00:00Z'),
                                    dict(critic_receipt_path='elsewhere'), dict(writer_session='c'), dict(revision=2)])
def test_reject_tampered_bridge(root, change):
    critic_files(root)
    args = (root, SLUG, 1, 'Hello.\r\n')
    verified = pipeline.load_verified_critic(*args)
    save(root/'v1'/'critic.json', verified | change)
    with pytest.raises(Stop) as err:
        pipeline.load_verified_critic(*args)
    assert err.value.code == 11


def test_reviewer_prompt(db, root, monkeypatch):
    prompt = (Path(__file__).resolve().parents[1]/'prompts/video_reviewer.md').read_text()
    primary = json.loads(prompt.split('```json')[1].split('```')[0])
    secondary = dict(primary, reviewer_role='secondary', reviewer_model='claude')
    result = pipeline.motion_gate.score_reviews(primary, secondary, ['gpt'], duration_sec=30.016)
    assert result['exit_code'] == 0, result
    folder = root/'runs'/SLUG/'v1'
    folder.mkdir()
    video = folder/'sample.mp4'
    video.write_bytes(b'video')
    primary['media_meta'].update(source_path=str(video), size_bytes=5)
    for log in (primary, secondary):
        log['episode_slug'] = SLUG
        save(folder/f"sample-{log['reviewer_role']}.json", log)
    save(folder/'storyboard.json', dict(production_models=['gpt'], ticket=1))
    save(folder/'keyframes.json', [])
    monkeypatch.setattr(subprocess, 'check_output', lambda cmd: b'30.016')
    monkeypatch.setattr(pipeline, 'register', lambda *args: 'registered')
    step = pipeline.Pipeline(db)
    args = (SLUG, folder, root, root, video, 'sample')
    assert step.review(*args) == 'registered'
    for size in (None, 6):
        for log in (primary, secondary):
            media = dict(log['media_meta'])
            if size is None:
                del media['size_bytes']
            else:
                media['size_bytes'] = size
            save(folder/f"sample-{log['reviewer_role']}.json", dict(log, media_meta=media))
        with pytest.raises(Stop) as err:
            step.review(*args)
        assert err.value.code == 2
    save(folder/'sample-primary.json', primary)
    for media in (None, dict(source_path=str(video), duration_sec=0), dict(source_path='wrong', duration_sec=30.016)):
        save(folder/'sample-secondary.json', dict(secondary, media_meta=media))
        with pytest.raises(Stop) as err:
            step.review(*args)
        assert err.value.code == 13


def test_isolated_stages(db, root, monkeypatch):
    run = root/'runs'/SLUG
    critic_files(run, db)
    (run/'voiceover.wav').write_bytes(b'audio')
    save(run/'captions.json', [])
    step = pipeline.Pipeline(db)
    ok = dict(exit_code=0)
    for name in ('check_script_length', 'check_audio_length', 'check_glyphs', 'check_spelling'):
        monkeypatch.setattr(pipeline.prechecks, name, lambda *a: ok)
    def silence(slug, audio, data, *, work_root, revision):
        assert audio == run/'voiceover.wav' and work_root == root/'checks-work' and revision == 1
        return ok
    monkeypatch.setattr(pipeline.prechecks, 'check_silence', silence)
    monkeypatch.setattr(pipeline, 'TREES', root)
    (root/SLUG).mkdir()
    (root/SLUG/'.git').touch()
    step(dict(db.episode(SLUG), stage='script_voice'))
    folder = run/'v1'
    save(folder/'storyboard.json', dict(visual_device={}, beats=[], duration_sec=600))
    for path in (folder/'clips.json', run/'claim_map.json', run/'evidence.json'):
        save(path, {})
    monkeypatch.setattr(pipeline.motion_gate, 'check_storyboard', lambda *a: ok)
    def generate(path, specs, *, root, strict_privacy, approvals, revision):
        assert approvals == [] and revision == 1
        assert root == db.root and strict_privacy
        path.mkdir()
        save(path/'clip_manifest.json', {})
    def check(script, *args, root, privacy_approvals, require_dispatch_db):
        assert privacy_approvals == [] and require_dispatch_db
        assert root == db.root and script == 'Hello.\r\n'
        (root/'DISABLED').touch()
        return ok
    monkeypatch.setattr(pipeline.clipping, 'generate', generate)
    monkeypatch.setattr(pipeline.factcheck, 'check', check)
    with pytest.raises(Stop) as err:
        step(dict(db.episode(SLUG), stage='clipping_storyboard'))
    assert err.value.code == 0 and not (folder/'factcheck_report.json').exists()


@pytest.fixture
def production(root, capsys, monkeypatch):
    assert main(['init', SLUG, '--manual', '--category', 'tool', '--topic', 'Test'], root) == 0
    capsys.readouterr()
    run = root/'runs'/SLUG
    db = State(root)
    monkeypatch.setattr(pipeline, 'TREES', root)
    (root/SLUG).mkdir()
    (root/SLUG/'.git').touch()
    ok = dict(exit_code=0)
    calls, renders = [], []
    (run/'voiceover.wav').write_bytes(b'audio')
    names = ('check_script_length', 'check_audio_length', 'check_glyphs', 'check_spelling', 'check_silence')
    for name in names:
        monkeypatch.setattr(pipeline.prechecks, name, lambda *a, n=name, **kw: calls.append((n, a[0])) or ok)
    monkeypatch.setattr(pipeline.motion_gate, 'check_storyboard', lambda *a: ok)
    monkeypatch.setattr(pipeline.Pipeline, 'review', lambda *a: {})
    monkeypatch.setattr(Queue, 'render', lambda *a: renders.append(True))
    def check(script, evidence, claims, manifest, meta, **kw):
        assert kw['require_dispatch_db'] and meta['revision'] == db.episode(SLUG)['revision']
        assert pipeline.factcheck.dispatch_valid(SLUG, script, meta, root, True)
        return ok
    monkeypatch.setattr(pipeline.factcheck, 'check', check)
    for name in ('captions', 'claim_map', 'evidence'):
        save(run/f'{name}.json', {})
    monkeypatch.setattr(pipeline.evidence, 'collect', lambda *a, **kw: dict(status='ready'))
    decide(db, SLUG, 1, True)
    (run/'voiceover.txt').write_text('Draft 1')
    assert main(['resume', SLUG], root) == 1  # 等待分镜文件
    yield db, run, calls, renders, names
    db.db.close()


def sample_ready(root, db, run, rev):
    folder = run/f'v{rev}'
    assert main(['record-critic-dispatch', SLUG, '--writer-model', 'gpt', '--writer-session', 'w',
                 '--critic-model', 'claude', '--critic-session', 'c', '--critic-task-id', f'task-{rev}'], root) == 0
    dispatch = db.critic_dispatch(SLUG, rev)
    save(folder/'critic_report.json', dict(schema='studio_b.critic_report.v1', episode_slug=SLUG,
         revision=rev, verdict='pass', blocking_issues=[], critic_model='claude', critic_session='c',
         checked_at=dispatch['written_at'], critic_task_id=f'task-{rev}',
         script_sha256=hashlib.sha256((run/'voiceover.txt').read_bytes()).hexdigest()))
    (folder/SLUG).mkdir()
    save(folder/SLUG/'clip_manifest.json', dict(clips=[]))
    save(folder/'storyboard.json', dict(visual_device={}, beats=[], duration_sec=600))
    assert main(['resume', SLUG], root) == 20
    assert db.episode(SLUG)['stage'] == 'sample_gate'


def owner_decision(db, run, number, approve):
    kind = 'sample' if number == 2 else 'full'
    video = run/'v1'/f'{kind}.mp4'
    video.write_bytes(b'video')
    reg = dict(id='reg', status='submitted', videoPath=str(video), sha256=hashlib.sha256(b'video').hexdigest())
    save(run/'v1'/f'{kind}-registration.json', reg)
    return decide(db, SLUG, number, approve, '调整画面', lambda path: dict(registrations=[reg]))


def test_final_review_rejected(production, root, monkeypatch, capsys,
                               real_review=pipeline.Pipeline.review, real_render=Queue.render):
    db, run, *_ = production
    sample_ready(root, db, run, 1)
    assert owner_decision(db, run, 2, True) == 'full_render'
    folder = run/'v1'
    spawned = []
    render_inputs(root/SLUG/'channels/raychui/episodes'/SLUG/'data', root, monkeypatch)
    monkeypatch.setattr(pipeline.Pipeline, 'review', real_review)
    monkeypatch.setattr(Queue, 'render', real_render)
    monkeypatch.setattr(Queue, 'before_sample', lambda self: None)
    monkeypatch.setenv('RENDER_QUEUE_DIR', str(root))
    monkeypatch.setattr(subprocess, 'check_output', lambda *a, **kw: b'600')

    def spawn(cmd, **kwargs):
        video = Path(cmd[cmd.index('--out') + 1])
        spawned.append(video)
        video.write_bytes(b'video')
        with (root/'journal.jsonl').open('a') as journal:
            for event in ('登记', '完成'):
                print(json.dumps(dict(event=event, id=str(len(spawned)), out=str(video))), file=journal)
        return FakeProcess()

    class FakeProcess:
        def wait(self, timeout):
            return 0

    monkeypatch.setattr(subprocess, 'Popen', spawn)
    for n in (1, 2, 3):
        if n == 3:
            assert main(['run', SLUG], root) == 14
            assert len(spawned) == len(db.attempts(SLUG)) == 2
            assert main(['render-quota', 'grant', SLUG, '--extra', '1', '--by', 'owner', '--reason', '追加复测'], root) == 0
        dest = folder/f'attempt-{n}'
        video = dest/'final.mp4'
        for role in ('primary', 'secondary'):
            save(folder/f'full-{role}.json', dict(reviewer_role=role, episode_slug=SLUG, stage='full',
                 verdict='pass' if role == 'primary' else 'reject',
                 media_meta=dict(source_path=str(video), duration_sec=600)))
        save(folder/'full-score.json', dict(attempt=n))
        assert main(['run', SLUG], root) == 13
        ep = db.episode(SLUG)
        assert (ep['stage'], ep['revision']) == ('full_render', 1)
        assert len(spawned) == n and spawned[-1] == video
        for role in ('primary', 'secondary', 'score'):
            assert (dest/f'full-{role}.json').is_file() and not (folder/f'full-{role}.json').exists()
        assert db.db.execute("SELECT count(*) FROM history WHERE stage='final_review' AND revision=1").fetchone()[0] == n
    capsys.readouterr()
    assert main(['run', SLUG], root) == 14
    assert 'E_RENDER_ATTEMPT_LIMIT' in ''.join(capsys.readouterr())
    assert len(spawned) == 3
    assert [(r['attempt'], r['status'], r['journal_event']) for r in db.attempts(SLUG)] == [
        (i, 'failed', 'final_review_rejected') for i in (1, 2, 3)]


@pytest.mark.parametrize('gate,edit', [(2, False), (2, True), (3, False)])
def test_owner_revision(production, root, gate, edit, monkeypatch):
    db, run, calls, renders, names = production
    sample_ready(root, db, run, 1)
    if gate == 3:
        assert owner_decision(db, run, 2, True) == 'full_render'
        monkeypatch.setattr(Queue, 'render', lambda self, db, slug, data, video, *args:
                            db.reserve(slug, video) if not args else renders.append(True))
        assert main(['resume', SLUG], root) == 20
        assert db.episode(SLUG)['stage'] == 'final_gate'
    assert owner_decision(db, run, gate, False) == 'script_voice'
    ep = db.episode(SLUG)
    assert ep['revision'] == 2 and ep['rejected_script_sha256'] is None
    if edit:
        (run/'voiceover.txt').write_text('New draft')
        (run/'voiceover.wav').write_bytes(b'new audio')
    calls.clear()
    assert main(['resume', SLUG], root) == 1
    assert [name for name, _ in calls] == list(names)
    assert load(run/'v2/prechecks.json')['revision'] == 2
    assert db.episode(SLUG)['stage'] == 'clipping_storyboard'
    sample_ready(root, db, run, 2)
    assert renders == [True, True]


@pytest.mark.parametrize('filename', ['voiceover.txt', 'voiceover.wav', 'captions.json', 'v1/critic.json', 'v1/prechecks.json'])
def test_full_render_changed(production, root, filename):
    db, run, calls, renders, names = production
    sample_ready(root, db, run, 1)
    assert owner_decision(db, run, 2, True) == 'full_render'
    renders.clear()
    path = run/filename
    if filename.startswith('v1/'):
        path.unlink()
    else:
        path.write_bytes(path.read_bytes() + b' ')
    assert main(['resume', SLUG], root) == 13
    assert not renders and not db.attempts(SLUG)
    ep = db.episode(SLUG)
    assert (ep['stage'], ep['revision'], ep['rejected_script_sha256']) == ('script_voice', 2, None)
    calls.clear()
    assert main(['resume', SLUG], root) == 1
    assert [name for name, _ in calls] == list(names)
    assert load(run/'v2/prechecks.json')['revision'] == 2
    sample_ready(root, db, run, 2)


@pytest.mark.parametrize('filename,field', [
    ('critic.json', 'critic_task_id'), ('critic.json', 'critic_session'),
    ('critic.json', 'critic_model'), ('critic.json', 'writer_session'),
    ('critic_dispatch.json', 'writer_session'), ('critic_report.json', 'critic_task_id'),
])
def test_full_render_critic_tampered(production, root, filename, field):
    db, run, _, renders, _ = production
    sample_ready(root, db, run, 1)
    assert owner_decision(db, run, 2, True) == 'full_render'
    renders.clear()
    path = run/'v1'/filename
    save(path, load(path) | {field: 'forged'})
    bridge = run/'v1/critic.json'
    before = bridge.read_bytes()
    assert main(['resume', SLUG], root) == 13
    assert not renders and not db.attempts(SLUG)
    assert bridge.read_bytes() == before
    ep = db.episode(SLUG)
    assert (ep['stage'], ep['revision']) == ('script_voice', 2)


@pytest.mark.parametrize('status', ['running', 'completed'])
def test_full_render_reconcile_before_recheck(production, root, monkeypatch, status):
    db, run, _, renders, _ = production
    sample_ready(root, db, run, 1)
    assert owner_decision(db, run, 2, True) == 'full_render'
    output = run/'v1/final.mp4'
    output.touch()
    db.reserve(SLUG, output)
    (run/'voiceover.wav').write_bytes(b'changed')
    step = pipeline.Pipeline(db)
    monkeypatch.setattr(step.queue, 'sync', lambda *args: status)
    monkeypatch.setattr(step.queue, 'poll_status', lambda: {})
    monkeypatch.setattr(step.queue, 'yield_to_owner', lambda *args: None)
    ep = db.episode(SLUG)
    if status == 'running':
        with pytest.raises(Stop) as err:
            step(ep)
        assert err.value.code == 1
    else:
        assert step(ep) == dict(video=str(output))
    assert db.episode(SLUG) == ep and renders == [True]


def test_dispatch_roundtrip(root, capsys, production):
    db, run, calls, renders, names = production
    stale = db.episode(SLUG)
    assert stale['stage'] == 'clipping_storyboard'
    capsys.readouterr()
    try:
        for rev in (1, 2):
            script = f'Draft {rev}'
            (run/'voiceover.txt').write_text(script)
            folder = run/f'v{rev}'
            cmd = ['record-critic-dispatch', SLUG, '--writer-model', 'gpt', '--writer-session', 'w',
                   '--critic-model', 'claude', '--critic-session', 'c', '--critic-task-id', f'task-{rev}']
            for _ in range(2):
                assert main(cmd, root) == 0
                dispatch = json.loads(capsys.readouterr().out)
                assert dispatch == db.critic_dispatch(SLUG, rev) == load(folder/'critic_dispatch.json')
            assert main(cmd[:-1]+['other'], root) == 2
            report = dict(schema='studio_b.critic_report.v1', episode_slug=SLUG, revision=rev,
                          verdict='pass', blocking_issues=[], critic_model='claude', critic_session='c', checked_at=dispatch['written_at'],
                          critic_task_id=f'task-{rev}', script_sha256=hashlib.sha256(script.encode()).hexdigest())
            args = run, SLUG, rev, script
            save(folder/'critic_report.json', dict(report, critic_task_id='other'))
            with pytest.raises(Stop) as err:
                pipeline.load_verified_critic(*args, db=db)
            assert err.value.code == 11
            save(folder/'critic_report.json', report)
            save(folder/'critic_dispatch.json', dict(dispatch, writer_session='forged'))
            with pytest.raises(Stop) as err:
                pipeline.load_verified_critic(*args, db=db)
            assert err.value.code == 11
            save(folder/'critic_dispatch.json', dispatch)
            (folder/SLUG).mkdir()
            save(folder/SLUG/'clip_manifest.json', dict(clips=[]))
            save(folder/'storyboard.json', dict(visual_device={}, beats=[], duration_sec=600))
            if rev == 1:
                for verdict, issues in [('pass', ['error']), ('rewrite', [])]:
                    save(folder/'critic_report.json', dict(report, verdict=verdict, blocking_issues=issues))
                    assert main(['resume', SLUG], root) == 11 and db.episode(SLUG) == stale
                    assert not renders and not (folder/'critic.json').exists()
                save(folder/'critic_report.json', dict(report, five_locks=[dict(lock='L1_numbers', result='fail')]))
                assert main(['resume', SLUG], root) == 11 and db.episode(SLUG) == stale
                assert not renders and not (folder/'critic.json').exists()
                report.update(verdict='rewrite', blocking_issues=[dict(lock='L1_numbers', para=1,
                              sentence_index=1, text='Draft 1', expected='Draft 2')])
                save(folder/'critic_report.json', dict(report, critic_session='fake'))
                assert main(['resume', SLUG], root) == 11 and db.episode(SLUG) == stale
                save(folder/'critic_report.json', report)
                assert main(['resume', SLUG], root) == 11
                assert db.episode(SLUG)['stage'] == 'script_voice' and db.episode(SLUG)['revision'] == 2
                assert load(folder/'critic.json')['verdict'] == 'rewrite'
                first = (folder/'critic.json').read_bytes()
                calls.clear()
                for _ in range(2):
                    assert main(['resume', SLUG], root) == 11
                    ep = db.episode(SLUG)
                    assert (ep['stage'], ep['revision']) == ('script_voice', 2) and not calls
                capsys.readouterr()
                with pytest.raises(Stop) as err:
                    pipeline.Pipeline(db)(stale)
                assert err.value.code == 11 and db.episode(SLUG)['revision'] == 2
            else:
                board = folder/'storyboard.json'
                board.rename(folder/'pending.json')
                assert main(['resume', SLUG], root) == 1
                assert [n for n, _ in calls] == list(names) and calls[0][1] == script
                assert load(folder/'prechecks.json')['script_sha256'] == report['script_sha256']
                assert db.episode(SLUG)['rejected_script_sha256'] is None
                (folder/'pending.json').rename(board)
                for filename in ('voiceover.txt', 'voiceover.wav', 'captions.json'):
                    path = run/filename
                    original = path.read_bytes()
                    path.write_bytes(original + b' ')
                    assert main(['resume', SLUG], root) == 13
                    assert not renders and not (folder/'critic.json').exists()
                    path.write_bytes(original)
                assert main(['resume', SLUG], root) == 20 and renders == [True]
                assert db.episode(SLUG)['stage'] == 'sample_gate'
                assert load(folder/'critic.json')['verdict'] == 'pass'
                capsys.readouterr()
        assert (run/'v1'/'critic.json').read_bytes() == first
    finally:
        db.db.close()


def test_unique_task(root):
    for slug, expected in [('ep12-tool', 0), ('ep13-demo', 2)]:
        assert main(['init', slug, '--manual', '--category', 'tool', '--topic', 'Test'], root) == 0
        (root/'runs'/slug/'voiceover.txt').write_text('Draft')
        assert main(['record-critic-dispatch', slug, '--writer-model', 'gpt', '--writer-session', 'w',
                     '--critic-model', 'claude', '--critic-session', 'c', '--critic-task-id', 'task-x'], root) == expected


def test_rename_dispatch(db, root):
    run = root/'runs'/SLUG
    critic_files(run, db)
    renamed = 'ep12-renamed'
    db.rename_slug(SLUG, renamed)
    dispatch = db.critic_dispatch(renamed, 1)
    assert dispatch['episode_slug'] == renamed
    assert dispatch == load(run.with_name(renamed)/'v1'/'critic_dispatch.json')


def test_no_root_receipt(db, root):
    run = root/'runs'/SLUG
    critic_files(run, db)
    (run/'v1'/'critic_report.json').rename(run/'critic_report.json')
    with pytest.raises(Stop) as err:
        pipeline.load_verified_critic(run, SLUG, 1, 'Hello.\r\n', db=db)
    assert err.value.code == 11


def test_real_stop(db, root, monkeypatch):
    render_inputs(root, root, monkeypatch)
    q = Queue(root, call=lambda cmd: '{"current":null,"waiting":[]}')
    q.journal = root/'journal'
    spawn = subprocess.Popen
    children = []
    def start(*args, **kwargs):
        proc = spawn(['sleep', '2'], cwd=root, start_new_session=True)
        children.append(proc)
        return proc
    monkeypatch.setattr(subprocess, 'Popen', start)
    timer = threading.Timer(0.2, (root/'DISABLED').touch)
    start_time = time.monotonic()
    timer.start()
    try:
        with pytest.raises(Stop) as err:
            q.render(db, SLUG, root, root/'video.mp4')
        assert err.value.code == 0 and time.monotonic() - start_time < 0.8
        assert children[0].returncode not in (None, 0)
        assert db.attempts(SLUG)[0]['status'] == 'interrupted'
    finally:
        timer.join()


@pytest.mark.parametrize('reuse', [True, False])
def test_privacy_stop(db, root, monkeypatch, reuse):
    monkeypatch.setattr(pipeline, 'TREES', root)
    (root/SLUG).mkdir()
    (root/SLUG/'.git').touch()
    folder = root/'runs'/SLUG/'v1'
    (folder/SLUG).mkdir(parents=True)
    save(folder/'storyboard.json', dict(visual_device={}, beats=[], duration_sec=600))
    save(folder/'clips.json', [])
    monkeypatch.setattr(pipeline.motion_gate, 'check_storyboard', lambda *a: dict(exit_code=0))
    step = pipeline.Pipeline(db)
    monkeypatch.setattr(step.queue, 'render', lambda *a: pytest.fail('render'))
    monkeypatch.setattr(pipeline.factcheck, 'check', lambda *a, **kw: pytest.fail('factcheck'))
    if reuse:
        png = folder/'clip.png'
        png.write_bytes(b'png')
        clip = dict(clip_id='clip', png_path=str(png), privacy_masked=False,
                    needs_manual_privacy_review=True, manual_privacy_approved=True)
        save(folder/SLUG/'clip_manifest.json', dict(episode_slug=SLUG, clips=[clip]))
    else:
        def reject(*args, **kw):
            assert kw['strict_privacy']
            raise pipeline.clipping.ClipError('E_CLIP_PRIVACY_UNMASKED')
        monkeypatch.setattr(pipeline.clipping, 'generate', reject)
    with pytest.raises(Stop) as err:
        step(dict(db.episode(SLUG), stage='clipping_storyboard'))
    assert err.value.code == 12
    if reuse:
        critic_files(folder.parent, db)
        (folder.parent/'voiceover.wav').write_bytes(b'audio')
        save(folder.parent/'captions.json', [])
        for name in ('check_script_length', 'check_audio_length', 'check_glyphs', 'check_spelling', 'check_silence'):
            monkeypatch.setattr(pipeline.prechecks, name, lambda *a, **kw: dict(exit_code=0))
        step(dict(db.episode(SLUG), stage='script_voice'))
        for name in ('claim_map', 'evidence'):
            save(folder.parent/f'{name}.json', {})
        assert main(['approve-privacy', SLUG, 'clip', '--png', str(png), '--reviewer', 'Leo'], root) == 0
        rendered = []
        monkeypatch.setattr(step.queue, 'render', lambda *a: rendered.append(True))
        monkeypatch.setattr(step, 'review', lambda *a: {})
        def check(*args, **kw):
            assert kw['privacy_approvals'] == db.privacy_approvals(SLUG, 1)
            return dict(exit_code=0)
        monkeypatch.setattr(pipeline.factcheck, 'check', check)
        ep = dict(db.episode(SLUG), stage='clipping_storyboard')
        step(ep)
        png.write_bytes(b'pNg')
        with pytest.raises(Stop) as err:
            step(ep)
        assert err.value.code == 12 and rendered == [True]


def test_alias_limits(db, root):
    db.reserve(SLUG, 'a')
    db.reserve(SLUG, 'b')
    with pytest.raises(ValueError):
        db.init(brief('ep012-new', 'Test', 'tool'))
    with pytest.raises(ValueError):
        db.reserve('ep012-new', 'c')
    budget = pipeline.evidence.Budget(root=root)
    for group, cap in LIMITS.items():
        budget.reserve(SLUG, group, cap)
    db.rename_slug(SLUG, 'ep12-new')
    with pytest.raises(pipeline.evidence.BudgetExhausted) as err:
        pipeline.evidence.Budget(root=root).reserve('ep12-new', 'counterexample')
    assert err.value.exit_code == 16
    assert main(['reserve-x', 'ep12-new', '--group', 'counterexample', '--calls', '1'], root) == 16


def test_ambiguous_migration(db, root):
    db.reserve(SLUG, 'a')
    db.reserve(SLUG, 'b')
    with db.db:
        db.db.execute("UPDATE full_render_attempts SET episode_id='ep012' WHERE attempt=2")
    with pytest.raises(ValueError, match='冲突'):
        State(root)
