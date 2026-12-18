"""真飞轮、制作库、调度器与队列；只替换昂贵的 Node 画面生产，副机只用本地 mock。"""
from contextlib import closing
import hashlib
import json
import os
import sqlite3
import subprocess
import unittest
from unittest.mock import patch

import test_flywheel as base
from test_flywheel import AT, HERE, SLUG
from flywheel_pkg import quality, rendering

NODE = '''#!/usr/bin/env python3
import hashlib, json, os, sqlite3, sys
from pathlib import Path
root = Path(os.environ['FLYWHEEL_ROOT'])
with sqlite3.connect(root/'db.sqlite') as db:
    assert db.execute('SELECT job_id FROM render_lease').fetchall() == [('join-17',)]
with sqlite3.connect(root/'studio-b/db.sqlite') as db:
    assert db.execute('SELECT attempt,status FROM full_render_attempts').fetchall() == [(1,'reserved')]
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
    out.write_bytes(b'local video')
    (out.parent/'finish-receipt.json').write_text(json.dumps(dict(job,sha256=hashlib.sha256(out.read_bytes()).hexdigest())))
'''


class RenderTest(unittest.TestCase):
    setUp = base.FlywheelTest.setUp
    start = base.FlywheelTest.start
    add = base.FlywheelTest.add
    gate = base.FlywheelTest.gate
    call = base.FlywheelTest.call
    lease = base.FlywheelTest.lease
    certificate = base.FlywheelTest.certificate
    windows = base.FlywheelTest.windows

    def prepare(self):
        self.start()
        for gate in quality.GATES[:quality.GATES.index('full_render')]:
            self.gate('pass', gate=gate)
        self.assertEqual(self.call('next')['actions'][0]['action'], 'render')

    def test_lease_and_health_fence(self):
        self.prepare()
        args = ('render', SLUG, '--job-id', 'join-17')
        with patch.object(rendering, 'studio', side_effect=AssertionError('禁止派发')):
            self.lease('acquire')
            self.call(*args, code=4)
            self.assertEqual(self.call('status')['render_lease']['job_id'], 'job-'+SLUG)
            self.lease('release')
            self.certificate('mac-health', dict(healthy=False))
            self.call(*args, code=4)
            self.assertIsNone(self.call('status')['render_lease'])

    def test_lease_replacement_never_commits_or_releases_new_owner(self):
        self.prepare()
        def interrupt(root, slug, job_id, host, heartbeat):
            self.assertEqual(host, 'mac')  # 无副机凭证
            with closing(sqlite3.connect(root/'db.sqlite')) as db, db:
                db.execute("UPDATE render_lease SET job_id='other'")
            heartbeat()
            self.fail('失租后不应继续')
        with patch.object(rendering, 'studio', interrupt):
            self.call('render', SLUG, '--host', 'windows', '--job-id', 'first', code=4)
        self.assertEqual(self.call('status')['render_lease']['job_id'], 'other')
        self.assertEqual(self.call('next')['actions'][0]['gate'], 'full_render')

    def test_real_dispatch_offline_mac_fallback_one_attempt(self):
        self.prepare()
        root = self.root
        studio = root/'studio-b'
        cli = HERE.parent/'studio-b/bin/studio-b'
        (root/'ps.json').write_text('[]')
        (root/'node').write_text(NODE)
        (root/'node').chmod(0o755)
        self.enterContext(patch.dict(os.environ, PATH=str(root)+os.pathsep+os.environ['PATH'],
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
        cmd = [HERE/'flywheel', 'render', SLUG, '--job-id','join-17','--now', AT.isoformat(), '--json']
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=45)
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
