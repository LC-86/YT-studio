import concurrent.futures
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
import io
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
from flywheel_pkg import cli, infra, outbox, quality, store

DAY = '2026-12-18'
AT = datetime.fromisoformat(DAY + 'T13:00:01+08:00')
SLUG = 'ep17-test'
SHA = 'e' * 64


class FlywheelTest(unittest.TestCase):
    def setUp(self):
        work = os.getenv('RAYCHUI_TMP') or '/Volumes/MySSD/80-Runtime/tmp'
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory(dir=work)))
        self.enterContext(patch.dict(os.environ, FLYWHEEL_ROOT=str(self.root), TZ='America/Los_Angeles'))
        self.folder = self.root / 'episodes' / SLUG
        self.report = self.root / 'qa.json'
        self.report.write_text('{}')
        (self.root / 'infra').mkdir()

    def call(self, *args, at=AT, code=0, **hooks):
        with redirect_stdout(io.StringIO()) as out:
            rc = cli.main([*map(str, args), '--json'], clock=lambda: at, **hooks)
        self.assertEqual(rc, code, (args, out.getvalue()))
        data = json.loads(out.getvalue())
        self.assertEqual(data['exit_code'], rc)
        return data

    def sql(self, sql, *args):
        with store.database(self.root) as db, store.transaction(db):
            return [dict(row) for row in db.execute(sql, args)]

    def add(self, card='A1', key='https://youtu.be/sourceVideo?t=12', *extra, day=DAY, code=0):
        return self.call('candidate', 'add', '--day', day, '--card', card, '--source-key', key, '--title', 'Test',
                         '--pushed-at', day + 'T09:00:00+08:00', *extra, code=code)

    def start(self):
        self.add()
        self.assertEqual(self.call('tick')['opened']['slug'], SLUG)

    def seed(self, n, phase='PRODUCTION'):
        slug = f'ep{n}-test'
        self.sql('''INSERT INTO episodes(slug,episode_num,card_id,phase,level_snapshot,created_at_bj,updated_at_bj)
                    VALUES(?,?,'A1',?,'L3',?,?)''', slug, n, phase, AT.isoformat(), AT.isoformat())
        return slug

    def gate(self, verdict, code=0, gate='sample', sha=SHA):
        return self.call('gate', 'record', SLUG, gate, '--input-sha', sha, '--verdict', verdict,
                         '--report', self.report, code=code)

    def lease(self, op, slug=SLUG, host='mac', **kw):
        return self.call('lease', op, '--slug', slug, '--host', host, '--job-id', 'job-' + slug, **kw)

    def certificate(self, name, payload):
        path = self.root / 'infra' / (name + '.json')
        path.write_text(json.dumps(payload))
        return path

    def windows(self):
        manifest = HERE.parents[1] / 'channels/raychui/stage/media.sha256'
        hashes = {Path(line.split()[1]).name: line.split()[0] for line in manifest.read_text().splitlines()
                  if ' stage/fonts/' in line and line.endswith('.ttf')}
        return dict(schema='raychui.infra.windows_parity.v1', host_env='windows', machine_name=infra.MACHINE,
                    tailscale_ip='100.90.0.1', data_root='E:', browser_executable='chrome.exe', browser_version='1',
                    font_hashes=hashes, benchmark_passed=True, benchmark_ssim_min=0.99,
                    checked_at_bj=AT.isoformat(), expires_at_bj=(AT + timedelta(days=1)).isoformat())

    def test_mount_and_root_boundary(self):
        with patch.dict(os.environ, FLYWHEEL_ROOT=''), patch.object(Path, 'is_mount', return_value=False):
            self.call('tick', code=3)
        with patch.dict(os.environ, FLYWHEEL_ROOT=str(store.LEGACY)):
            self.call('tick', code=2)
        (self.root / 'db.sqlite').symlink_to(self.report)
        self.call('tick', code=2)
        self.assertEqual(self.report.read_text(), '{}')

    def test_protected_episode_even_in_sql(self):
        for slug in (*store.PROTECTED, 'ep13-test', 'ep016-test', '../ep21-test'):
            self.lease('acquire', slug, code=2)
        self.assertFalse((self.root / 'db.sqlite').exists())
        for n in (1, 13, 14, 15, 16):
            with self.assertRaises(sqlite3.IntegrityError):
                self.seed(n)
        self.seed(17)
        with self.assertRaises(sqlite3.IntegrityError):
            self.sql('UPDATE episodes SET slug=?', store.PROTECTED[1])
        self.assertEqual(self.sql('PRAGMA journal_mode')[0]['journal_mode'], 'wal')

    def test_real_cli_la_timezone(self):
        self.add()
        cmd = [HERE / 'flywheel', 'tick', '--now', AT.isoformat(), '--json']
        result = json.loads(subprocess.check_output(cmd))
        self.assertEqual(result['opened']['picked_at'], AT.isoformat())
        self.lease('acquire', at=AT.astimezone(timezone.utc))
        self.gate('fail', 13)
        self.gate('fail', 13)
        self.gate('fail', 14)
        self.call('correction', 'add', '--text', '字重', '--by', 'leo', at=AT.astimezone(timezone.utc))
        for table in ('episodes', 'candidates', 'gate_runs', 'halts', 'render_lease', 'outbox', 'corrections'):
            for row in self.sql('SELECT * FROM ' + table):
                for name, value in row.items():
                    if name.endswith('_bj') and name != 'day_bj' and value:
                        self.assertTrue(value.endswith('+08:00'), (name, value))
        self.call('tick', '--now', '2026-12-18T05:00:01Z', code=2)

    def test_veto_before_and_at_deadline(self):
        self.assertEqual(self.add()['deadline_bj'], DAY + 'T13:00:00+08:00')
        self.add('A2', 'two')
        for i, second in enumerate((2, 1), start=1):
            at = AT - timedelta(seconds=second)
            self.assertIsNone(self.call('tick', at=at)['opened'])
            self.assertEqual(self.call('veto', f'A{i}', '--by', 'leo', '--day', DAY, '--reason', '旧', at=at)['status'], 'VETOED')
        self.assertIsNone(self.call('tick')['opened'])
        self.assertEqual([r['status'] for r in self.call('status')['candidates']], ['VETOED'] * 2)

    def test_tick_ignores_old_pending_but_keeps_manual_choices(self):
        yesterday, today = '2026-12-19', '2026-12-20'
        now = datetime.fromisoformat(today + 'T13:00:01+08:00')
        for card in ('A1', 'A2', 'A3'):
            self.add(card, 'old-' + card, day=yesterday)
        self.assertEqual(self.call('tick', at=now - timedelta(days=1))['opened']['source_key'], 'old-A1')
        self.sql("UPDATE episodes SET phase='SCHEDULED'")
        self.assertIsNone(self.call('tick', at=now)['opened'])
        for card in ('A1', 'A2'):
            self.add(card, 'new-' + card, day=today)
        self.assertIsNone(self.call('tick', at=now - timedelta(seconds=1))['opened'])
        preview = self.call('tick', '--dry-run', '--now', now.isoformat())
        self.assertEqual([a['source_key'] for a in preview['actions'] if a['action'] == 'tick'], ['new-A1'])
        self.assertEqual(self.call('tick', at=now)['opened']['source_key'], 'new-A1')
        queued = self.call('pick', 'A3', '--day', yesterday, '--by', 'leo', at=now)
        self.assertEqual(queued['status'], 'QUEUED')
        self.sql("UPDATE episodes SET phase='PUBLISHED'")
        opened = self.call('tick', at=now)['opened']
        self.assertEqual((opened['source_key'], opened['picked_by']), ('old-A3', 'Leo'))
        self.assertEqual(self.sql('SELECT status FROM candidates WHERE source_key=?', 'old-A2'), [{'status': 'PENDING'}])

    def test_veto_before_late_tick_but_not_after_opening(self):
        day = '2026-12-20'
        now = datetime.fromisoformat(day + 'T13:00:05+08:00')
        self.add('A1', 'first', day=day)
        self.add('A2', 'second', day=day)
        self.assertEqual(self.call('veto', 'A1', '--day', day, '--by', 'leo', at=now)['cards'], ['A1'])
        self.assertEqual(self.call('tick', at=now)['opened']['source_key'], 'second')
        self.call('veto', 'A2', '--day', day, '--by', 'leo', at=now, code=2)

    def test_veto_grace_only_for_today_unbound_pending(self):
        self.seed(17)
        for card in ('A1', 'A2', 'A3'):
            self.add(card, 'src-' + card)
        self.call('pick', 'A2', '--day', DAY, '--by', 'leo')
        self.sql('UPDATE candidates SET episode_slug=? WHERE card_id=?', SLUG, 'A3')
        at_limit = AT.replace(minute=1, second=0)
        self.assertEqual(self.call('veto', '--all', '--day', DAY, '--by', 'leo', at=at_limit)['cards'], ['A1'])
        self.add('A4', 'midnight', '--deadline', DAY + 'T23:59:59+08:00')
        midnight = (AT + timedelta(days=1)).replace(hour=0, second=0)
        self.call('veto', 'A4', '--day', DAY, '--by', 'leo', at=midnight, code=2)

    def test_late_tick_custom_deadline_and_queue(self):
        self.add('A1', 'one', '--deadline', DAY + 'T14:00:00+08:00')
        self.assertIsNone(self.call('tick')['opened'])
        self.add('B2', 'two')
        self.call('veto', 'B2', '--day', DAY, '--by', 'leo', at=AT + timedelta(minutes=1), code=2)
        late = AT.replace(hour=15)
        self.assertEqual(self.call('next', at=late)['actions'][0]['kind'], 'deterministic')
        opened = self.call('tick', at=late)['opened']
        self.assertEqual(opened['source_key'], 'two')
        self.assertEqual(json.loads(Path(opened['handoff_path']).read_text())['picked_by'], 'policy:veto-expired')
        self.assertIsNone(self.call('tick', at=late)['opened'])
        self.assertEqual(self.call('status')['wip'], [SLUG])
        self.assertEqual(self.call('pick', 'A1', '--day', DAY, '--by', 'leo')['status'], 'QUEUED')
        self.sql("UPDATE episodes SET phase='PUBLISHED'")
        self.assertEqual(self.call('tick', at=late)['opened']['picked_by'], 'Leo')

    def test_frozen_radar_handoff_matches_by_source_not_card_label(self):
        cards = self.root / 'cards.json'
        item = dict(category='tool', column='Lab', core_thesis_en='Test', core_thesis_zh='测试',
                    primary_keyword_en='Test', longtail_keywords_en=[], english_demand='yes',
                    evidence=['https://example.org/article'], three_visuals_draft=['x','y','z'], risks=[])
        rows = [dict(item, card_id=cid, source_video_internal=dict(url='https://youtu.be/' + key))
                for cid, key in [('A1', 'wrong'), ('B3', 'right')]]
        cards.write_text(json.dumps(dict(cards=rows)))
        self.add('A1', 'right', '--handoff', cards)
        self.add('A2', 'https://www.youtube.com/watch?utm_source=x&v=right', code=2)
        self.add('A2', 'A1', code=2)
        self.add('A2', 'unknown', '--handoff', cards, code=2)
        cards.write_text('{}')
        self.start_after_dry_run()
        handoff = json.loads((self.folder / 'handoff.json').read_text())
        self.assertEqual(handoff['schema'], 'radar.handoff.v1')
        self.assertEqual(self.call('next')['actions'][0]['action'], 'studio_b_init')
        self.assertEqual(handoff['radar_card_id'], 'B3')
        self.assertEqual(handoff['source_video_internal']['source'], rows[1]['source_video_internal'])
        self.assertEqual(handoff['picked_by'], 'policy:veto-expired')
        self.assertEqual(handoff['publish_slot'], '2026-12-19T23:00:00+08:00')

    def start_after_dry_run(self):
        self.assertIsNone(self.call('tick', '--dry-run')['opened'])
        self.assertFalse(self.folder.exists())
        self.assertEqual(self.call('status')['wip'], [])
        self.assertEqual(self.call('tick')['opened']['slug'], SLUG)

    def test_off_dry_run_lock_and_veto_all(self):
        self.call('describe')
        self.call('tick', '--dry-run')
        self.assertFalse((self.root / 'db.sqlite').exists())
        self.add()
        self.call('off')
        self.assertTrue(self.call('tick')['disabled'])
        self.call('pick', 'A1', '--day', DAY, '--by', 'leo', code=4)
        self.call('on')
        with store.tick_lock(self.root):
            self.call('tick', code=4)
        self.call('veto', '--all', '--by', 'leo', '--day', DAY, at=AT.replace(hour=12))
        self.assertIsNone(self.call('tick')['opened'])

    def test_halt_persists_dedup_resume(self):
        self.start()
        for n in (1, 2):
            self.gate('fail', 13, sha=str(n)*64)
            order = json.loads((self.folder / 'rework_order.json').read_text())
            self.assertEqual(order['rework_round'], n)
            self.assertEqual(self.call('next')['actions'][0]['action'], 'rework')
        self.gate('fail', 14)
        self.gate('fail', 14)
        halt = json.loads((self.folder / 'HALT.json').read_text())
        self.assertEqual(len(halt['report_paths']), 3)
        self.assertFalse((self.folder / 'rework_order.json').exists())
        self.assertEqual(len(self.sql('SELECT * FROM gate_runs')), 3)
        sent = []
        for _ in range(2):
            state = self.call('tick', sender=lambda e: sent.append(e['target']) or 'test-id')
            self.assertEqual(state['blocked'][0]['state'], 'HALTED')
        self.assertEqual(sent, ['RayChui@YouTuber'])
        self.assertEqual(self.call('status')['outbox'][0]['message_id'], 'test-id')
        self.call('resume', SLUG, '--note', 'no owner', code=2)
        self.call('resume', SLUG, '--by', 'leo', '--note', ' ', code=2)
        self.call('resume', SLUG, '--by', 'leo', '--note', 'fix')
        self.assertFalse((self.folder / 'HALT.json').exists())
        self.assertEqual(self.call('status')['halts'][0]['resolved_by'], 'leo')
        self.assertEqual(self.gate('pass')['rev'], 2)

    def test_orca_adapter_uses_stdin_and_uncertain_is_not_resent(self):
        self.certificate('mac-health', dict(healthy=False))
        self.call('tick')
        self.assertEqual(self.call('status')['outbox'][0]['attempts'], 0)
        with patch.object(outbox.subprocess, 'run', side_effect=subprocess.TimeoutExpired('fake', 1)) as send:
            for _ in range(2):
                self.call('tick', sender=outbox.orca_sender)
            self.assertEqual(send.call_count, 1)
            self.assertIn('bot:RayChui@YouTuber', send.call_args.args[0])
            self.assertEqual(send.call_args.kwargs['input'], 'mac-health unhealthy')
        self.assertEqual(self.call('status')['outbox'][0]['status'], 'UNCERTAIN')

    def test_halt_survives_failed_file_write(self):
        self.start()
        self.gate('fail', 13)
        self.gate('fail', 13)
        with patch.object(Path, 'replace', side_effect=OSError('write failed')):
            self.gate('fail', 1)
        self.assertEqual(self.call('status')['episodes'][0]['phase'], 'HALTED')
        self.call('tick')
        self.assertTrue((self.folder / 'HALT.json').exists())
        self.assertEqual(len(self.call('status')['outbox']), 1)

    def test_hash_change_invalidates_pass_and_downstream(self):
        self.start()
        self.gate('pass')
        self.gate('pass')
        self.gate('pass', gate='full_render')
        self.assertEqual(len(self.call('status')['gates']), 2)
        self.gate('fail', 13, sha='a'*64)
        valid = self.call('status', '--slug', SLUG)['gates']
        self.assertEqual([(r['input_sha'],r['verdict']) for r in valid], [('a'*64, 'fail')])
        self.gate('pass', sha='b'*64)
        self.assertEqual(self.call('status')['gates'][0]['round'], 2)

    def test_failed_render_never_directly_reacquires(self):
        self.start()
        self.gate('fail', 13, gate='full_render')
        action = self.call('next')['actions'][0]
        self.assertEqual((action['action'], action['kind']), ('rework', 'needs_agent'))
        # A repair worker can explicitly claim the slot to produce the corrected render.
        self.lease('acquire')
        self.lease('release')
        self.gate('pass', gate='full_render')
        self.gate('fail', 13, gate='storyboard')
        self.lease('acquire', code=4)

    def test_manual_pick_preserves_selected_source(self):
        self.start()
        self.add('A2', 'second')
        self.call('pick', 'A2', '--day', DAY, '--by', 'leo')
        self.sql("UPDATE episodes SET phase='PUBLISHED'")
        self.add('A3', 'third')
        picked = self.call('pick', 'A3', '--day', DAY, '--by', 'leo')
        self.assertEqual(picked['source_key'], 'third')
        self.assertEqual(picked['picked_by'], 'Leo')

    def test_lease_race_cross_host(self):
        self.start()
        second = self.seed(18)
        self.certificate('windows-parity', self.windows())
        def acquire(info):
            slug, host = info
            return subprocess.run([HERE / 'flywheel', 'lease', 'acquire', '--slug', slug, '--host', host,
                                   '--job-id', 'job-' + slug, '--now', AT.isoformat(), '--json'],
                                  text=True, capture_output=True).returncode
        pairs = [(SLUG, 'mac'), (second, 'windows')]
        with concurrent.futures.ThreadPoolExecutor(2) as pool:
            results = list(pool.map(acquire, pairs))
        self.assertEqual(sorted(results), [0,4])
        winner, loser = pairs[results.index(0)], pairs[results.index(4)]
        self.lease('release', *loser, code=4)
        self.lease('heartbeat', *winner, at=AT + timedelta(minutes=3))
        self.lease('acquire', *loser, at=AT + timedelta(minutes=6), code=4)
        self.lease('release', *winner)
        self.lease('acquire', *loser)
        self.lease('heartbeat', *loser, at=AT + timedelta(minutes=5), code=4)
        self.assertEqual(self.call('tick', at=AT + timedelta(minutes=6))['expired_leases'], 1)

    def test_parity_fallback_and_mandatory_font_hashes(self):
        self.assertEqual(self.call('infra-check')['render_host'], 'mac')
        win = self.windows()
        self.assertEqual(set(win['font_hashes']), set(infra.FONTS))
        for update in [dict(machine_name='bad'), dict(benchmark_passed=1), dict(expires_at_bj=AT.isoformat()),
                       *[dict(font_hashes={**win['font_hashes'], name:''}) for name in infra.FONTS],
                       dict(font_hashes={**win['font_hashes'], 'Caveat-Bold.ttf': SHA})]:
            self.certificate('windows-parity', dict(win, **update))
            self.assertEqual(self.call('infra-check')['render_host'], 'mac')
        self.assertFalse((self.root / 'db.sqlite').exists())
        self.start()
        self.lease('acquire', host='windows', code=4)
        self.certificate('windows-parity', win)
        self.assertTrue(self.call('infra-check')['windows_allowed'])

    def test_cross_platform_ssim_boundary(self):
        for minimum, host in [(0.97, 'windows'), (0.9777, 'windows'), (0.96999, 'mac'),
                              (True, 'mac'), ('0.98', 'mac'), (None, 'mac')]:
            with self.subTest(minimum=minimum):
                self.certificate('windows-parity', dict(self.windows(), benchmark_ssim_min=minimum))
                self.assertEqual(self.call('infra-check')['render_host'], host)

    def test_mac_unhealthy_pause_and_warn_once(self):
        self.add()
        path = self.certificate('mac-health', dict(healthy=False))
        for _ in range(2):
            self.assertIsNone(self.call('tick')['opened'])
        self.assertEqual(json.loads(path.read_text()), {'healthy':False})
        self.assertEqual(len(self.call('status')['outbox']), 1)
        self.assertEqual(self.call('next')['actions'], [])
        self.certificate('mac-health', dict(healthy=True))
        self.assertEqual(self.call('tick')['opened']['slug'], SLUG)

    def test_levels_schedule_kill_fence_and_token_pause(self):
        self.start()
        for gate in quality.GATES:
            self.gate('pass', gate=gate)
        self.assertEqual(self.call('next')['actions'][0]['gate'], 'G_REDLINE_DATA')
        for gate in quality.AUTOMATIC:
            self.gate('pass', gate=gate, code=2)  # 不接受手填自动关口
        self.sql("UPDATE episodes SET phase='READY_PRIVATE',seal_sha=?", SHA)
        plan = self.call('next')['actions'][0]
        self.assertEqual(plan['privacyStatus'], 'private')
        self.assertNotIn('publishAt', plan)
        self.call('level', 'set', 'L4', '--by', 'leo')
        self.sql("UPDATE episodes SET phase='UPLOAD_PAUSED_TOKEN'")
        self.assertEqual(self.call('tick')['blocked'][0]['state'], 'UPLOAD_PAUSED_TOKEN')
        self.sql("UPDATE episodes SET phase='PRIVATE',publish_video_id='id'")
        self.assertEqual(self.call('next')['actions'][0]['action'], 'post_review_packet')
        self.sql("INSERT INTO calibration_ledger(slug,leo_verdict,reviewed_at_bj,seal_sha) VALUES(?,'approved',?,?)",
                 SLUG, AT.isoformat(), SHA)
        plan = self.call('next')['actions'][0]
        self.assertEqual(plan['action'], 'wait_leo_schedule')  # 升级不追授旧期。
        self.assertNotIn('publishAt', plan)
        self.sql("DELETE FROM calibration_ledger")
        self.sql("UPDATE episodes SET level_snapshot='L4'")
        self.assertEqual(self.call('next')['actions'][0]['publishAt'], DAY + 'T23:00:00+08:00')
        self.seed(18, 'SCHEDULED')
        self.sql("UPDATE episodes SET scheduled_at_bj=? WHERE episode_num=18", DAY + 'T19:30:00+08:00')
        self.assertEqual(self.call('next')['actions'][0]['publishAt'], '2026-12-19T23:00:00+08:00')
        self.call('level', 'set', 'L3', '--by', 'leo')
        self.assertNotIn('publishAt', self.call('next')['actions'][0])
        self.call('kill', SLUG, '--by', 'leo', '--confirm', 'wrong', code=2)
        def after_commit(result):
            self.assertEqual(self.sql('SELECT epoch FROM episodes WHERE slug=?', SLUG)[0]['epoch'], 2)
            return True
        for _ in range(2):
            result = self.call('kill', SLUG, '--by', 'leo', '--confirm', 'id', kill_hook=after_commit)
            self.assertEqual(result['epoch'], 2)
        self.assertEqual(self.call('tick')['blocked'][0]['state'], 'KILL_REQUESTED')
        self.assertNotIn(SLUG, [a['slug'] for a in self.call('next')['actions']])

    def test_promotion_requires_all_three_criteria(self):
        for n in range(17,20):
            slug = self.seed(n, 'PUBLISHED')
            self.sql("INSERT INTO calibration_ledger(slug,leo_verdict,reviewed_at_bj) VALUES(?,'approved',?)",
                     slug, (AT - timedelta(days=20-n)).isoformat())
        def eligible():
            return self.call('stats', '--promotion')['eligible']
        self.assertFalse(eligible())
        for day in range(7):
            self.sql('INSERT INTO token_preflights VALUES(?,1)', (AT - timedelta(days=day)).isoformat())
        self.assertFalse(eligible())  # 只见到 144 小时运行记录，不算已观察完整一周。
        self.call('correction', 'add', '--by', 'leo', '--text', '节奏', at=AT - timedelta(hours=168))
        self.assertTrue(eligible())
        self.seed(20, 'PUBLISHED')
        self.assertFalse(eligible())  # 缺失最新一期抽查，不能只看有回执的期。
        self.sql('DELETE FROM episodes WHERE episode_num=20')
        self.assertEqual(self.call('status')['config']['level'], 'L3')
        self.sql("UPDATE calibration_ledger SET human_touches=1 WHERE slug='ep18-test'")
        self.assertFalse(eligible())
        self.sql('UPDATE calibration_ledger SET human_touches=0')
        self.sql('INSERT INTO token_preflights VALUES(?,0)', (AT - timedelta(hours=2)).isoformat())
        self.assertFalse(eligible())
        self.sql('UPDATE token_preflights SET healthy=1')
        self.assertTrue(eligible())
        self.call('correction', 'add', '--by', 'leo', '--text', '字重', at=AT - timedelta(hours=167,minutes=59))
        self.assertFalse(eligible())
