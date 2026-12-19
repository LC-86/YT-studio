"""真飞轮、制作库、调度器与队列；只替换昂贵的 Node 画面生产，副机只用本地 mock。"""
from contextlib import closing
import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import time
import unittest
from unittest.mock import patch

import test_flywheel as base
from test_flywheel import AT, HERE, SLUG
from flywheel_pkg import gates, quality, rendering

NODE = '''#!/usr/bin/env python3
import hashlib, json, os, sqlite3, sys
from pathlib import Path
root = Path(os.environ['FLYWHEEL_ROOT'])
if sys.argv[1] == '--input-type=module':
    os.execv(os.environ['TEST_NODE'], [os.environ['TEST_NODE'], *sys.argv[1:]])
if '--frames' in sys.argv:
    assert sys.argv[sys.argv.index('--frames')+1] == '0-0' and '--video-only' in sys.argv
    if os.getenv('SMOKE_OK'):
        out = Path(sys.argv[sys.argv.index('--out')+1])
        out.mkdir()
        os.execlp('ffmpeg', 'ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'color=s=32x32', '-frames:v', '1', str(out/'seg-0-0.mp4'))
    if os.getenv('NO_FRAME'): sys.exit(0)
    sys.exit('bundle failed: missing-entry token=secret')
assert os.environ['RAYCHUI_MEDIA_ROOT'] == str(root/'channel-media')
with sqlite3.connect(root/'db.sqlite') as db:
    assert db.execute('SELECT job_id FROM render_lease').fetchall() == [(os.getenv('EXPECTED_JOB', 'join-17'),)]
with sqlite3.connect(root/'studio-b/db.sqlite') as db:
    assert db.execute("SELECT attempt FROM full_render_attempts WHERE status='reserved'").fetchall() == [(int(os.getenv('EXPECTED_ATTEMPT', '1')),)]
with (root/'calls').open('a') as log:
    print(sys.argv[3], file=log)
def arg(name):
    return sys.argv[sys.argv.index('--'+name)+1]
out = Path(arg('out'))
if sys.argv[3] == 'scripts/export-job.ts':
    sys.exit(1)  # 模拟已选副机后故障，不可另起一个整片任务
if sys.argv[3] == 'scripts/render.ts':
    assert Path(arg('zig-cache')).is_relative_to(root/'studio-b')
    out.mkdir()
    (out/'job.json').write_text(json.dumps(dict(job_id=arg('job-id'),epoch=int(arg('epoch')),frames=60,platform='darwin')))
else:
    assert sys.argv[3] == 'scripts/finish-job.ts'
    job = json.loads((Path(arg('job'))/'job.json').read_text())
    out.write_bytes(job['job_id'].encode())
    (out.parent/'finish-receipt.json').write_text(json.dumps(dict(job,sha256=hashlib.sha256(out.read_bytes()).hexdigest())))
'''


class RenderTest(unittest.TestCase):
    setUp = base.FlywheelTest.setUp
    start = base.FlywheelTest.start
    add = base.FlywheelTest.add
    gate = base.FlywheelTest.gate
    call = base.FlywheelTest.call
    sql = base.FlywheelTest.sql
    lease = base.FlywheelTest.lease
    certificate = base.FlywheelTest.certificate
    windows = base.FlywheelTest.windows

    def prepare(self):
        self.start()
        for gate in quality.GATES[:quality.GATES.index('full_render')]:
            self.gate('pass', gate=gate)
        self.assertEqual(self.call('next')['actions'][0]['action'], 'render')

    def render_attempt(self, attempt, *, dry=False, code=0):
        job = f'rework-{attempt}'
        cmd = [self.cmd[0], 'render', SLUG, '--host', 'mac', '--now', AT.isoformat(), '--json']
        cmd.extend(['--dry-run'] if dry else ['--job-id', job])
        # 模拟审片用时已超过制作线队列轮询间隔。
        if attempt > 1 and not dry:
            (self.root/'studio-b/queue.poll').write_text(str(time.monotonic() - 61))
        with patch.dict(os.environ, EXPECTED_JOB=job, EXPECTED_ATTEMPT=str(attempt), SMOKE_OK='1'):
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=45)
        self.assertEqual(proc.returncode, code, (proc.stdout, proc.stderr))
        return json.loads(proc.stdout)

    def assert_tickets(self, count):
        with closing(sqlite3.connect(self.root/'studio-b/db.sqlite')) as db:
            rows = db.execute('SELECT attempt,status FROM full_render_attempts ORDER BY attempt').fetchall()
        self.assertEqual(rows, [(n, 'failed' if n < count else 'completed') for n in range(1, count+1)])
        self.assertIsNone(self.call('status')['render_lease'])

    def rerender(self, gate, film):
        action = self.call('next')['actions'][0]
        self.assertEqual((action['action'], action['gate'], action['can_rerender']), ('rework', gate, True))
        claims = self.sql('SELECT * FROM claims')
        attempt = film['attempt'] + 1
        self.assertEqual(self.render_attempt(attempt, dry=True)['attempts_consumed'], 0)
        self.assertEqual(self.sql('SELECT * FROM claims'), claims)
        self.assert_tickets(attempt - 1)
        new = self.render_attempt(attempt)
        self.assertEqual((new['attempt'], new['phase']), (attempt, 'REWORK'))
        self.assertNotEqual(new['sha256'], film['sha256'])
        self.assertNotEqual(new['ticket'], film['ticket'])
        self.assert_tickets(attempt)
        self.assertEqual(len(self.sql('SELECT * FROM claims')), len(claims)+1)
        self.assertEqual(self.sql("SELECT input_sha FROM gate_runs WHERE valid=1 AND gate='full_render'"),
                         [dict(input_sha=new['sha256'])])
        action = self.call('next')['actions'][0]
        self.assertEqual((action['action'], action['gate'], action['video_sha256']), ('recheck', gate, new['sha256']))
        self.assertFalse(action['can_rerender'])
        return new

    def test_final_review_rerender(self):
        self.setup_studio()
        self.isolated_stage()
        film = self.render_attempt(1)
        # 私密回读后的事项判退也能重开已走完本地制作关口的票。
        with closing(sqlite3.connect(self.root/'studio-b/db.sqlite')) as db, db:
            db.execute("UPDATE episodes SET stage='ready_for_owner_publish' WHERE episode_slug=?", (SLUG,))
        failure = self.gate('fail', 13, 'final_review', film['sha256'])
        self.assertEqual((failure['phase'], failure['round']), ('REWORK', 1))
        self.gate('pass', 4, 'full_render')
        self.lease('acquire', code=4)  # 返修不能用手工领租绕过预检
        (self.data/'words.json').unlink()
        for dry in (True, False):
            self.assertEqual(self.render_attempt(2, dry=dry, code=2)['error_code'], 'E_RENDER_PREFLIGHT')
        self.assertEqual(len(self.sql('SELECT * FROM claims')), 1)
        (self.data/'words.json').write_text('{}')
        self.render_attempt(1, code=4)  # 旧 job-id 不能当作新片
        new = self.rerender('final_review', film)
        self.render_attempt(3, code=4)
        self.gate('pass', 4, 'final_review', film['sha256'])
        passed = self.gate('pass', 0, 'final_review', new['sha256'])
        self.assertEqual((passed['round'], passed['phase']), (2, 'PRODUCTION'))
        self.assertFalse((self.folder/'rework_order.json').exists())
        self.assertEqual(self.call('next')['actions'][0]['gate'], 'covers')

    def test_rerender_recovers_completed_ticket_after_flywheel_rollback(self):
        self.setup_studio()
        self.isolated_stage()
        film = self.render_attempt(1)
        self.gate('fail', 13, 'final_review', film['sha256'])
        self.sql("""CREATE TRIGGER interrupt BEFORE INSERT ON gate_runs WHEN new.gate='full_render'
                    BEGIN SELECT RAISE(ABORT, '飞轮落库中断'); END""")
        self.assertIn('飞轮落库中断', self.render_attempt(2, code=2)['error'])
        self.sql('DROP TRIGGER interrupt')
        self.assert_tickets(2)
        self.render_attempt(3, code=4)  # 未对账时不可拿新任务号覆盖已完成的重渲
        recovered = self.render_attempt(2)
        self.assertEqual(recovered['attempt'], 2)
        self.assert_tickets(2)
        self.assertEqual(self.gate('pass', 0, 'final_review', recovered['sha256'])['round'], 2)

    def test_rerender_preserves_three_failures_and_quota(self):
        self.setup_studio()
        self.isolated_stage()
        film = self.render_attempt(1)
        reports = []
        for n in (1, 2, 3):
            self.report = self.root/f'review-{n}.json'
            self.report.write_text('{}')
            reports.append(str(self.report))
            failed = self.gate('fail', 14 if n == 3 else 13, 'final_review', film['sha256'])
            self.assertEqual(failed['round'], n)
            if n == 3:
                break
            self.assertEqual(failed['phase'], 'REWORK')
            if n == 2:
                self.render_attempt(3, dry=True)
                self.assertIn('E_RENDER_ATTEMPT_LIMIT', self.render_attempt(3, code=14)['error'])
                self.assert_tickets(2)
                subprocess.check_output([self.cmd[0], 'render-quota', 'grant', SLUG, '--extra', '1',
                                         '--by', 'owner', '--reason', 'test', '--json'])
            film = self.rerender('final_review', film)
        self.assertEqual(failed['phase'], 'HALTED')
        self.gate('fail', 14, 'final_review', film['sha256'])
        for dry in (True, False):
            self.render_attempt(4, dry=dry, code=4)
        self.assert_tickets(3)
        self.assertEqual(json.loads((self.folder/'HALT.json').read_text())['report_paths'], reports)
        self.assertEqual(len(self.call('status')['outbox']), 1)

    def test_seal_rerender_invalidates_old_passes(self):
        self.setup_studio()
        self.isolated_stage()
        film = self.render_attempt(1)
        for gate in ('final_review', 'covers'):
            self.gate('pass', gate=gate, sha=film['sha256'])
        self.gate('fail', 13, 'seal', film['sha256'])
        new = self.rerender('seal', film)
        self.gate('pass', 0, 'seal', new['sha256'])
        self.assertEqual(self.call('next')['actions'][0]['gate'], 'final_review')

    def automatic_rerender(self, gate):
        self.setup_studio()
        self.isolated_stage()
        film = self.render_attempt(1)
        inputs = self.folder/'inputs.json'
        inputs.write_text(json.dumps(dict(video=film['video'])))
        def assess(root, slug, name, paths):
            sha = gates.digest(paths['video'])
            return sha != film['sha256'], dict(runs=[], video_sha256=sha)
        with patch.object(gates, 'assess', assess):
            self.call('gate', 'run', SLUG, gate, code=13)
            new = self.rerender(gate, film)
            self.call('gate', 'run', SLUG, gate, code=4)
            inputs.write_text(json.dumps(dict(video=new['video'])))
            self.assertEqual(self.call('gate', 'run', SLUG, gate)['round'], 2)

    def test_film_rerender(self):
        self.automatic_rerender('G_FILM')

    def test_aesthetic_rerender(self):
        self.automatic_rerender('G_AESTHETIC')

    def test_render_guards_before_preflight(self):
        self.start()
        def refused(slug=SLUG):
            self.call('render', slug, '--dry-run', code=4)
            self.call('render', slug, '--job-id', 'blocked', code=4)
        with patch.object(rendering, 'check_inputs', side_effect=AssertionError('不可进入预检')):
            for slug in ('ep14-test', 'ep15-test', 'ep16-test'):
                refused(slug)
            refused()
            for gate in (*quality.PRE_RENDER, 'full_render'):
                self.gate('pass', gate=gate)
            self.gate('fail', 13, 'final_review')
            for gate in quality.PRE_RENDER:
                self.sql('UPDATE gate_runs SET valid=0 WHERE gate=?', gate)
                refused()  # 即使存在成片判退，缺任一前置也不能放行
                self.sql('UPDATE gate_runs SET valid=1 WHERE gate=?', gate)
            self.gate('pass', gate='final_review')
            self.gate('fail', 13, 'covers')
            refused()
            self.gate('pass', gate='covers')
            self.gate('fail', 13, 'final_review')
            self.assertTrue(self.call('next')['actions'][0]['can_rerender'])
            self.sql("UPDATE episodes SET stop_state='KILL_REQUESTED'")
            refused()
            self.sql("UPDATE episodes SET stop_state=NULL,phase='KILL_REQUESTED'")
            refused()

    def test_lease_and_health_fence(self):
        self.prepare()
        args = ('render', SLUG, '--job-id', 'join-17')
        with patch.object(rendering, 'check_inputs'), patch.object(rendering, 'studio', side_effect=AssertionError('禁止派发')):
            self.lease('acquire')
            self.call(*args, code=4)
            self.assertEqual(self.call('status')['render_lease']['job_id'], 'job-'+SLUG)
            self.lease('release')
            self.certificate('mac-health', dict(healthy=False))
            self.call(*args, code=4)
            self.assertIsNone(self.call('status')['render_lease'])

    def test_lease_replacement_never_commits_or_releases_new_owner(self):
        self.prepare()
        def interrupt(root, slug, job_id, host, heartbeat, media, source):
            self.assertEqual(host, 'mac')  # 无副机凭证
            with closing(sqlite3.connect(root/'db.sqlite')) as db, db:
                db.execute("UPDATE render_lease SET job_id='other'")
            heartbeat()
            self.fail('失租后不应继续')
        with patch.object(rendering, 'check_inputs'), patch.object(rendering, 'studio', interrupt):
            self.call('render', SLUG, '--host', 'windows', '--job-id', 'first', code=4)
        self.assertEqual(self.call('status')['render_lease']['job_id'], 'other')
        self.assertEqual(self.call('next')['actions'][0]['gate'], 'full_render')

    def setup_studio(self):
        self.prepare()
        root = self.root
        studio = root/'studio-b'
        cli = HERE.parent/'studio-b/bin/studio-b'
        (root/'ps.json').write_text('[]')
        (root/'node').write_text(NODE)
        (root/'node').chmod(0o755)
        self.enterContext(patch.dict(os.environ, TEST_NODE=shutil.which('node'), PATH=str(root)+os.pathsep+os.environ['PATH'],
            RAYCHUI_TMP=str(root), TMPDIR=str(root), STUDIO_B_ROOT=str(studio), STUDIO_B_TREES=str(root/'trees'),
            RENDER_QUEUE_DIR=str(root/'queue'), RENDER_QUEUE_PS_FIXTURE=str(root/'ps.json'), RENDER_QUEUE_NO_CAFFEINATE='1'))
        parity = dict(self.windows(), expires_at_bj='2099-01-01T00:00:00+08:00', transport='mock',
                      data_root=r'E:\Runtime\raychui-render', browser_executable=r'E:\tools\1\chrome.exe')
        self.certificate('windows-parity', parity)
        self.assertTrue(self.call('infra-check')['windows_allowed'])
        subprocess.check_output([cli, 'init', SLUG, '--manual', '--topic', 'Test', '--category', 'tool'])
        tree = root/'trees'/SLUG
        tree.mkdir(parents=True)
        (tree/'.git').touch()
        self.media = root/'channel-media'
        os.environ.pop('RAYCHUI_MEDIA_ROOT', None)
        os.environ['RAYCHUI_MEDIA_DEFAULT'] = str(self.media)
        self.data = tree/'channels/raychui/episodes'/SLUG/'data'
        self.assets = self.data/'assets'
        self.assets.mkdir(parents=True)
        for name in ('layout', 'route', 'words'):
            (self.data/f'{name}.json').write_text('{}')
        self.shared = self.populate_media('stage', 'parts', 'sfx')
        run = studio/'runs'/SLUG
        version = run/'v1'
        files = dict(script='voiceover.txt', audio='voiceover.wav', captions='captions.json')
        for name in files.values():
            (run/name).write_text('test')
        args = ['record-critic-dispatch', SLUG, '--writer-model','gpt','--writer-session','w','--critic-model','claude',
                '--critic-session','c','--critic-task-id','task17']
        meta = json.loads(subprocess.check_output([cli, *args]))
        checks = {k+'_sha256': hashlib.sha256((run/v).read_bytes()).hexdigest() for k,v in files.items()}
        (version/'prechecks.json').write_text(json.dumps(dict(schema='studio_b.prechecks.v1', episode_slug=SLUG,
                                                              passed=True, revision=1, **checks)))
        ref = {k:v for k,v in meta.items() if k not in ('recorded_at','episode_key')}
        report = dict(ref, schema='studio_b.critic_report.v1', verdict='pass', blocking_issues=[], checked_at=ref['written_at'])
        (version/'critic_report.json').write_text(json.dumps(report))
        (version/'critic.json').write_text(json.dumps(dict(ref, verdict='pass', critic_receipt_path=str(version/'critic_report.json'),
                                                          critic_dispatch_path=str(version/'critic_dispatch.json'))))
        with closing(sqlite3.connect(studio/'db.sqlite')) as db, db:
            db.execute("UPDATE episodes SET stage='full_render'")
        self.cmd = [HERE/'flywheel', 'render', SLUG, '--job-id','join-17','--now', AT.isoformat(), '--json']
        with closing(sqlite3.connect(root/'db.sqlite')) as db:
            db.executescript('''CREATE TABLE claims(job_id);
                CREATE TRIGGER trace_claim AFTER INSERT ON render_lease BEGIN
                  INSERT INTO claims VALUES (new.job_id); END;''')

    def populate_media(self, *libraries):
        paths = []
        for library in libraries:
            manifest = HERE.parents[1]/'channels/raychui'/library/'media.sha256'
            for line in manifest.read_text().splitlines():
                rel = line[66:]
                if rel.startswith(('stage/', 'paper/', 'sfx/', 'zig/')):
                    path = self.media/rel
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.touch()
                    paths.append(path)
        return paths

    def isolated_stage(self):
        # 用临时工具副本模拟刚创建的工作区，不移动开发者自己的 node_modules，解析仍用真实 Node。
        checkout = self.root/'checkout'
        for tool in ('flywheel', 'studio-b', 'render-dispatch', 'render-queue', 'workdir', 'youtube-upload', 'channel'):
            shutil.copytree(HERE.parent/tool, checkout/'tools'/tool, ignore=shutil.ignore_patterns('node_modules', '.venv', '__pycache__'))
        self.cmd[0] = checkout/'tools/flywheel/flywheel'
        channel = checkout/'channels/raychui'
        for name in ('stage', 'parts', 'sfx'):
            (channel/name).mkdir(parents=True)
            shutil.copyfile(HERE.parents[1]/'channels/raychui'/name/'media.sha256', channel/name/'media.sha256')
        stage = channel/'stage'
        (stage/'scripts').mkdir()
        for name in ('render.ts', 'finish-job.ts'):
            (stage/'scripts'/name).touch()
        for name in ('tsx', 'remotion', '@remotion/renderer', '@remotion/bundler', 'react', 'react-dom', 'zod'):
            package = stage/'node_modules'/name
            package.mkdir(parents=True)
            (package/'package.json').write_text('{"exports":"./index.js"}')
            (package/'index.js').touch()
        os.environ['REMOTION_BROWSER_EXECUTABLE'] = str(self.root/'node')
        os.environ.pop('RAYCHUI_RAF_BROWSER', None)
        return stage

    def assert_unclaimed(self):
        with closing(sqlite3.connect(self.root/'studio-b/db.sqlite')) as db:
            self.assertEqual(db.execute('SELECT * FROM full_render_attempts').fetchall(), [])
        with closing(sqlite3.connect(self.root/'db.sqlite')) as db:
            self.assertEqual(db.execute('SELECT * FROM claims').fetchall(), [])
        self.assertIsNone(self.call('status')['render_lease'])
        self.assertFalse((self.root/'calls').exists())

    def rejected(self):
        proc = subprocess.run(self.cmd, capture_output=True, text=True, timeout=15)
        self.assertEqual(proc.returncode, 2, (proc.stdout, proc.stderr))
        result = json.loads(proc.stdout)
        self.assertEqual(result['error_code'], 'E_RENDER_PREFLIGHT')
        self.assertTrue(result['hint'] and result['missing_files'])
        self.assert_unclaimed()
        return result

    def tone(self, name, amplitude, seconds):
        # 双声道同相正弦；窄瞬态只抬真峰值，不靠把整段响度推高来触发拦截。
        signal = f'({amplitude})*sin(2*PI*1000*t)'
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i',
                        f'aevalsrc={signal}|{signal}:s=48000:d={seconds}', self.assets/name], check=True)
        return name

    def mix_result(self, *cmd, code=2):
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
        self.assertEqual(proc.returncode, code, (proc.stdout, proc.stderr))
        result = json.loads(proc.stdout)
        self.assertEqual(result['passed'], code == 0, result)
        self.assert_unclaimed()
        return result

    def test_mix_peaks_rejected_before_smoke_lease_and_attempt_then_attenuated(self):
        self.setup_studio()
        voice = self.tone('voice.wav', '0.198+0.11*lt(mod(t\\,1)\\,0.02)', 4)
        bell = self.tone('bell-ding.wav', .99, .02)
        whoosh = self.tone('whoosh.wav', .99, .02)
        cues = [dict(src=bell, at=1, volume=.65), dict(src=whoosh, at=3, volume=.7)]
        route = dict(duration=4, audio=[dict(src=voice)], sfx=cues)
        path = self.data/'route.json'
        path.write_text(json.dumps(route))
        check = [HERE/'flywheel', 'audio-precheck', '--slug', SLUG, '--json']
        for cmd in (check, self.cmd, [*self.cmd, '--dry-run']):
            report = self.mix_result(*cmd)
            self.assertGreater(report['metrics']['body_true_peak_dbtp'], -1.2)
            self.assertIn('S5_TRUE_PEAK_EXCEEDED', [v['code'] for v in report['violations']])
            self.assertEqual(len(report['offenders']), 2)
            for i, offender in enumerate(report['offenders']):
                self.assertEqual(offender['sfx_index'], i)
                self.assertEqual(offender['sfx_src'], cues[i]['src'])
                self.assertEqual(offender['sfx_volume'], cues[i]['volume'])
                self.assertAlmostEqual(offender['time_sec'], cues[i]['at'], delta=.021)
                self.assertLess(offender['suggested_max_volume'], cues[i]['volume'])
        cues[0]['volume'], cues[1]['volume'] = .05, .12
        path.write_text(json.dumps(route))
        report = self.mix_result(*check, code=0)
        self.assertLessEqual(report['metrics']['body_true_peak_dbtp'], -1.2)
        self.assertAlmostEqual(report['metrics']['body_lufs'], -14, delta=.5)
        self.assertEqual(report['offenders'], [])

    def test_mix_outro_delta_before_lease(self):
        self.setup_studio()
        voice = self.tone('voice.wav', .19, 2)
        outro = self.tone('outro.wav', .211, 2)
        route = dict(duration=4, audio=[dict(src=voice), dict(src=outro, at=2)])
        (self.data/'route.json').write_text(json.dumps(route))
        for cmd in ([HERE/'flywheel', 'audio-precheck', '--data', self.data, '--json'], self.cmd):
            report = self.mix_result(*cmd)
            self.assertGreater(report['metrics']['outro_delta_lu'], .8)
            self.assertEqual(['S5_OUTRO_DELTA_EXCEEDED'], [v['code'] for v in report['violations']])
            self.assertEqual([o['source'] for o in report['offenders']], ['voice', 'outro'])
            self.assertTrue(all(not o['active_cues'] for o in report['offenders']))

    def test_mix_standalone_overlaps_and_unrelated_voice_peak(self):
        # 无制作库，无底座；第一个峰与邻近音效同属 100ms 窗但并未重叠。最后一个在残窗内。
        self.assets = self.root/'sounds'
        self.assets.mkdir()
        voice = self.tone('voice.wav', '0.198+0.78*between(t\\,0.57\\,0.58)', 2.05)
        fx = self.tone('pop.wav', .99, .02)
        route = dict(duration=2.05, sfx=[dict(src=fx, start=.5, volume=.01),
                                         dict(src=fx, at=2, volume=.4), dict(src=fx, at=2, volume=.38)])
        (self.root/'route.json').write_text(json.dumps(route))
        cmd = [HERE/'flywheel', 'audio-precheck', '--data', self.root, '--media-root', self.assets,
               '--audio', self.assets/voice, '--json']
        with patch.dict(os.environ, FLYWHEEL_ROOT='not-a-valid-runtime'):
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
        self.assertEqual(proc.returncode, 2, (proc.stdout, proc.stderr))
        result = json.loads(proc.stdout)
        self.assertFalse((self.root/'db.sqlite').exists())
        offenders = result['offenders']
        self.assertEqual([o['sfx_index'] for o in offenders], [None, 1, 2], result)
        self.assertEqual(offenders[0]['source'], 'voice')
        self.assertIsNone(offenders[0]['suggested_max_volume'])
        self.assertEqual([s['sfx_index'] for s in offenders[1]['active_cues']], [1, 2])
        self.assertAlmostEqual(offenders[1]['time_sec'], 2, delta=.021)

    def test_missing_stage_dependencies_before_lease(self):
        self.setup_studio()
        stage = self.isolated_stage()
        modules = stage/'node_modules'
        for path in (modules, modules/'tsx', modules/'remotion', modules/'@remotion/renderer', modules/'@remotion/bundler'):
            with self.subTest(path=path):
                saved = path.rename(self.root/'saved')
                try:
                    result = self.rejected()
                    self.assertIn(str(path), result['missing_files'])
                    self.assertIn(f'cd {stage} && npm ci', result['hint'])
                finally:
                    saved.rename(path)
        (modules/'tsx/index.js').unlink()
        self.assertIn(str(modules/'tsx'), self.rejected()['missing_files'])
        shutil.rmtree(modules)
        modules.mkdir()
        self.assertIn(str(modules), self.rejected()['missing_files'])

    def test_bad_browser_before_lease_or_smoke(self):
        self.setup_studio()
        self.isolated_stage()
        for path in (self.root/'missing', self.root, self.data/'words.json'):
            with patch.dict(os.environ, REMOTION_BROWSER_EXECUTABLE=str(path)):
                self.assertIn(str(path), self.rejected()['missing_files'])
        self.cmd.append('--dry-run')
        with patch.dict(os.environ, REMOTION_BROWSER_EXECUTABLE=str(self.root/'missing')):
            self.rejected()

    def test_dry_run_failure_and_missing_frame_clean_up(self):
        self.setup_studio()
        self.isolated_stage()
        for empty in ('', '1'):
            with patch.dict(os.environ, NO_FRAME=empty):
                proc = subprocess.run([*self.cmd, '--dry-run'], capture_output=True, text=True, timeout=15)
            self.assertEqual(proc.returncode, 2, (proc.stdout, proc.stderr))
            failure = json.loads(proc.stdout)
            self.assertEqual(failure['error_code'], 'E_RENDER_DRY_RUN')
            self.assertIn('seg-0-0.mp4' if empty else 'bundle failed: missing-entry', failure['stderr'])
            self.assertNotIn('secret', proc.stdout)
            self.assertFalse(list(self.root.glob('render-smoke-*')))
            self.assert_unclaimed()

    def test_no_default_and_bad_explicit_never_claim(self):
        self.setup_studio()
        bad = str(self.root/'missing')
        with patch.dict(os.environ, RAYCHUI_MEDIA_DEFAULT=bad, RAYCHUI_MEDIA_ROOT=''):
            self.assertEqual(self.rejected()['media_root'], bad)
        with patch.dict(os.environ, RAYCHUI_MEDIA_ROOT=bad):
            error = self.rejected()
            self.assertIn('显式指定', error['error'])
            self.assertIn(bad, error['missing_files'])

    def test_ep17_empty_media_no_claim(self):
        self.setup_studio()
        for path in self.shared:
            path.unlink()
        missing = set(self.rejected()['missing_files'])
        self.assertEqual(missing, set(map(str, self.shared)))
        self.assertIn(str(self.media/'stage/caption/cream-tape-fill.png'), missing)
        self.assertIn(str(self.media/'sfx/made/bell-ding.wav'), missing)

    def test_references_and_required_inputs(self):
        self.setup_studio()
        (self.data/'words.json').unlink()
        (self.root/'studio-b/runs'/SLUG/'voiceover.wav').unlink()
        (self.data/'layout.json').write_text(json.dumps(dict(elements=[
            dict(src='@paper/tape/absent.png'), dict(src=dict(steps=[dict(v='lost.png')])),
            dict(src='clip-%03d.png', count=3), dict(src=''), dict(src=123),
            dict(type='part', part='live-sticker', params=dict(frame='missing-frame.png'))])))
        for n in (0, 2):
            (self.assets/f'clip-{n:03d}.png').touch()
        (self.data/'route.json').write_text(json.dumps(dict(sfx=[dict(src='pop.wav')], audio=[dict(src='mix.wav')])))
        error = self.rejected()
        for path in [self.data/'words.json', self.media/'paper/tape/absent.png', self.assets/'lost.png',
                     self.assets/'clip-001.png', self.assets/'pop.wav', self.assets/'mix.wav',
                     self.root/'studio-b/runs'/SLUG/'voiceover.wav']:
            self.assertIn(str(path), error['missing_files'])
        self.assertIn(str(self.assets/'missing-frame.png'), error['missing_files'])
        for i in (3, 4):
            self.assertIn('为空或不是字符串', error['problems'][f'layout.json.elements[{i}].src'])

    def test_ep17_outro_links_and_traversal(self):
        self.setup_studio()
        self.populate_media('zig')
        button = self.assets/'outro/buttons/v1-like-0.png'
        button.parent.mkdir(parents=True)
        real = button.with_name('real.png')
        real.touch()
        button.symlink_to(real)
        (self.assets/'broken.png').symlink_to(self.root/'gone')
        items = [dict(off='outro/buttons/v1-like-0.png', on='../escape.png', burst=dict(src='broken.png'))]
        (self.data/'route.json').write_text(json.dumps(dict(front=dict(buttons=dict(items=items)))))
        problems = self.rejected()['problems']
        self.assertIn('symlink', problems[str(button)])
        self.assertIn('symlink', problems[str(self.assets/'broken.png')])
        self.assertIn('越界', next(v for k,v in problems.items() if '../escape.png' in k))
        self.assertEqual(len(problems), 3)

    def test_zig_library_and_cached_frame(self):
        self.setup_studio()
        missing = self.populate_media('zig')[0]
        missing.unlink()
        (self.data/'route.json').write_text(json.dumps(dict(zig=dict(source=dict(kind='library')))))
        cache = self.root/'studio-b/zig-cache'/SLUG/('a'*20)
        cache.mkdir(parents=True)
        (cache/'zig.json').write_text(json.dumps(dict(frames=[dict(file='linked.png')])))
        (cache/'linked.png').symlink_to(self.shared[0])
        self.assertEqual(set(self.rejected()['missing_files']), {str(missing), str(cache/'linked.png')})

    def test_external_episode_dispatch_without_git(self):
        from channel_config import legacy
        self.setup_studio()
        external = self.root / 'content/episodes' / SLUG
        external.mkdir(parents=True)
        self.data.rename(external / 'data')
        config = legacy()
        config['paths'].update(episodes_dir='content/episodes', media_root=str(self.media))
        config['runtime']['flywheel_root'] = str(self.root)
        path = self.root / 'channel.json'
        path.write_text(json.dumps(config))
        with patch.dict(os.environ, YT_CHANNEL_CONFIG=str(path)):
            os.environ.pop('STUDIO_B_TREES')
            os.environ.pop('RAYCHUI_MEDIA_DEFAULT')
            self.assertEqual(self.render_attempt(1, dry=True)['frame'], 0)
            self.assert_unclaimed()
            self.assertEqual(self.render_attempt(1)['attempt'], 1)
        self.assertFalse((external / '.git').exists())

    def test_directory_links_blocked(self):
        self.setup_studio()
        self.assets.rmdir()
        for target in (self.root/'gone', self.assets, self.data/'layout.json', '/'):
            with self.subTest(target=target):
                self.assets.symlink_to(target)
                self.assertIn('symlink', self.rejected()['problems'][str(self.assets)])
                self.assets.unlink()
        self.assets.mkdir()
        for path in (self.data, self.media):
            real = path.with_name(path.name + '-real')
            path.rename(real)
            path.symlink_to(real)
            self.assertIn('symlink', self.rejected()['problems'][str(path)])
            path.unlink()
            real.rename(path)

    def test_quota_grant_is_scoped_audited_and_capped(self):
        self.setup_studio()
        args = ('render-quota', 'grant', SLUG)
        fields = ('--extra', '1', '--by', 'owner', '--reason', '零帧失败')
        def grant(*argv, code=0):
            proc = subprocess.run([HERE/'flywheel', *argv, '--json'], capture_output=True, text=True, timeout=15)
            self.assertEqual(proc.returncode, code, (proc.stdout, proc.stderr))
            return json.loads(proc.stdout)
        for bad in (fields[:4], fields[:2]+fields[4:], fields[:5]+(' ',), ('--extra','2')+fields[2:]):
            grant(*args, *bad, code=2)
        for number in (14, 15, 16):
            grant(*args[:2], f'ep{number}-test', *fields, code=19)
        result = grant(*args, *fields)
        self.assertEqual((result['slug'], result['prev_limit'], result['new_limit']), (SLUG, 2, 3))
        self.assertTrue(result['granted_at_bj'].endswith('+08:00'))
        receipts = [result, grant(*args, *fields), grant(*args, *fields)]
        self.assertEqual([(r['prev_limit'], r['new_limit']) for r in receipts], [(2, 3), (3, 4), (4, 5)])
        grant(*args, *fields, code=14)
        with closing(sqlite3.connect(self.root/'studio-b/db.sqlite')) as db:
            db.row_factory = sqlite3.Row
            rows = db.execute('SELECT * FROM render_quota_overrides ORDER BY id').fetchall()
            self.assertEqual([dict(r) for r in rows], [{k:v for k,v in r.items() if k!='exit_code'} for r in receipts])

    def test_real_dispatch_offline_mac_fallback_one_attempt(self):
        self.setup_studio()
        self.isolated_stage()
        root = self.root
        studio = root/'studio-b'
        self.assets.rename(self.media/'pictures')
        self.assets.symlink_to(self.media/'pictures')
        (self.assets/'card.png').touch()
        (self.data/'layout.json').write_text(json.dumps(dict(elements=[dict(type='image', src='card.png')])))
        proc = subprocess.run(self.cmd, capture_output=True, text=True, timeout=45)
        self.assertEqual(proc.returncode, 0, (proc.stdout, proc.stderr))
        result = json.loads(proc.stdout)
        self.assertEqual((result['host'],result['attempt'],result['fallback_reason']['code']), ('mac',1,'remote_failure'))
        self.assertEqual((root/'calls').read_text().splitlines(), ['scripts/export-job.ts','scripts/render.ts','scripts/finish-job.ts'])
        with closing(sqlite3.connect(studio/'db.sqlite')) as db:
            self.assertEqual(db.execute('SELECT attempt,queue_ticket_id,status FROM full_render_attempts').fetchall(),
                             [(1,result['ticket'],'completed')])
        self.assertIsNone(self.call('status')['render_lease'])
        self.assertEqual(self.call('next')['actions'][0]['gate'], 'final_review')
        self.call('render', SLUG, '--job-id', 'join-17', code=4)
