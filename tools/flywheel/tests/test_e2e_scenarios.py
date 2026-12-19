"""真 CLI + 本地 HTTP YouTube（逐请求拒绝外联）+ 隔离的事项审计。"""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
import json
import math
import os
from pathlib import Path
import struct
import subprocess
import sys
from unittest.mock import patch
import wave

import test_flywheel as base
from test_flywheel import AT, DAY, HERE, SLUG
from flywheel_pkg import gateway, gates, quality, rendering, store

TOOLS = HERE.parent
sys.path.insert(0, str(TOOLS / 'aesthetic'))
import test_scoring
import test_cli as youtube


class Clock(datetime):
    instant = AT

    @classmethod
    def now(cls, tz=None):
        return cls.instant.astimezone(tz)


class Scenarios(youtube.CliCase):
    call = base.FlywheelTest.call
    sql = base.FlywheelTest.sql
    seed = base.FlywheelTest.seed
    gate = base.FlywheelTest.gate
    lease = base.FlywheelTest.lease

    def setUp(self):
        super().setUp()
        self.enterContext(patch.dict(os.environ, FLYWHEEL_ROOT=str(self.root), TZ='America/Los_Angeles'))
        for module in (gateway.upload.mf, gateway.upload.token_preflight, gateway.halt):
            self.enterContext(patch.object(module, 'datetime', Clock))
        Clock.instant = AT
        self.folder = self.root / 'episodes' / SLUG
        self.report = self.write('manual.json', '{}')
        self.film = self.root / 'media/v.mp4'
        self.renders = 0
        self.write('secrets/token-meta.json', json.dumps(dict(expiry_source='oauth_field',
                   refresh_expires_at_bj=(AT + timedelta(days=10)).isoformat())))

    def start(self, level='L3'):
        if level == 'L4':
            self.call('level', 'set', 'L4', '--by', 'leo')
        item = dict(category='tool', column='Lab', core_thesis_en='Test', core_thesis_zh='测试',
                    primary_keyword_en='Test', longtail_keywords_en=[], english_demand='yes',
                    evidence=['https://example.org/article'], three_visuals_draft=['x','y','z'], risks=[])
        cards = [dict(item, card_id=cid, source_video_internal=dict(url='https://youtu.be/' + key))
                 for cid, key in [('A1', 'wrong'), ('B3', 'right')]]
        self.write(f'inbox/{DAY}/cards.json', json.dumps(dict(cards=cards)))
        self.call('candidate', 'add', '--card', 'A1', '--day', DAY, '--title', 'Test', '--pushed-at', DAY+'T09:00:00+08:00',
                  '--source-key', 'https://www.youtube.com/watch?v=right&t=5', at=AT.replace(hour=9))
        self.assertIsNone(self.call('tick', at=AT-timedelta(seconds=1))['opened'])
        self.assertEqual(self.call('tick')['opened']['slug'], SLUG)
        self.assertEqual(json.loads((self.folder/'handoff.json').read_text())['radar_card_id'], 'B3')

    def render(self):
        self.renders += 1
        self.write('voice/voiceover.txt', 'word ' * 36)
        self.write('voice/picks.json', json.dumps(dict(P01=dict(tempo=1, start=0, end=12, breaths=[dict(cut_sec=6)]))))
        self.write('voice/route.json', json.dumps(dict(audio=[dict(src='outro/outro.wav', at=12)])))
        sentences = []
        for a, b in [(0, 5.9), (6.1, 12), (12, 15)]:
            edges = [a + i*(b-a)/18 for i in range(19)]
            line = [dict(text='word', start=x, end=y) for x, y in zip(edges, edges[1:])]
            sentences.append(dict(lines=[line[:9], line[9:]]))
        self.write('voice/words.json', json.dumps(dict(sentences=sentences)))
        audio = self.root/'voice/final.wav'
        with wave.open(str(audio), 'wb') as out:
            out.setparams((1, 2, 24000, 0, 'NONE', ''))
            period = struct.pack('<24h', *(round(32767*10**(-11/20)*math.sin(math.pi*i/12)) for i in range(24)))
            samples = period*5960 + bytes(80*48) + period*8960
            out.writeframes(samples)
        with wave.open(str(audio.with_name('voice-master.wav')), 'wb') as out:
            out.setparams((1, 2, 24000, 0, 'NONE', ''))
            out.writeframes(samples[:12*48000])
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'color=white:size=128x72:rate=10:duration=15',
                        '-i', audio, '-c:v', 'libx264', '-c:a', 'aac', '-b:a', '128k', self.film], check=True)
        self.sha = gates.digest(self.film)
        route = json.loads((gates.CHECK.parent/'fixtures/redlines/RL5.json').read_text())
        route['zig']['path'][-1]['x'] = 3200
        self.write('data/route.json', json.dumps(route))
        self.write('data/words.json', json.dumps(dict(sentences=[])))
        image = dict(type='image', src='card.png', x=440, y=210, width=400, height=300)
        stations = [dict(id=str(i), region=dict(x=i*1280, y=0, width=1280, height=720), elements=[] if i else [image])
                    for i in range(3)]
        self.write('data/layout.json', json.dumps(dict(stations=stations)))
        card = self.root/'data/assets/card.png'
        card.parent.mkdir()
        subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'color=white:size=400x300', '-frames:v', '1', card], check=True)
        row = dict(kind='paper', maker='html-playwright', html_sha256='1'*64, asset_path='card.png', sha256=gates.digest(card),
                   width=400, height=300, dom_audit=dict(window_dots=[], fonts_by_zone={}, empty_dashed_boxes=[], brand_imgs=[]))
        self.write('data/assets/assets.provenance.json', json.dumps(dict(schema='raychui.assets.provenance.v1', assets=[row])))
        for name, report in zip(('primary', 'secondary'), test_scoring.reports(self.sha)):
            self.write(name+'.json', json.dumps(report))
        paths = dict(video=self.film, data=self.root/'data', narration=self.root/'voice', manifest=self.manifest,
                     primary=self.root/'primary.json', secondary=self.root/'secondary.json', media_root=self.root/'media')
        (self.folder/'inputs.json').write_text(json.dumps(paths, default=str))
        self.manifest_data['episode'] = SLUG
        video = self.manifest_data['videos'][0]
        video.update(sha256=self.sha)
        self.manifest.write_text(json.dumps(self.manifest_data))
        body = gateway.upload.mf.insert_request(self.manifest_data, video)['body']
        self.fake.status = body.pop('status')
        self.fake.status.pop('publishAt')
        body['snippet'].update(channelId=youtube.CHANNEL, thumbnails=youtube.sizes('new', False))
        self.fake.video = dict(body, contentDetails=dict(duration='PT15S'))

    def ready(self, level='L3'):
        self.start(level)
        self.render()
        for name in quality.GATES:
            self.gate('pass', gate=name, sha=self.sha)
        self.call('publish', SLUG, '--confirm', self.sha, code=4)
        for name in quality.AUTOMATIC[:-1]:
            result = self.call('gate', 'run', SLUG, name)
            self.assertFalse(any(result['tool_exit_codes']))
        self.call('cover', 'record', SLUG, '--by', 'ai', '--version', 'A')

    def decision(self, op='approve', *flags, code=0, sha=None, video=None):
        return self.call('review', op, SLUG, '--seal', sha or self.sha, '--video-id', video or self.fake.video_id,
                         '--item', '207', '--by', 'Leo', *flags, code=code)

    def legacy(self):
        self.sql("INSERT INTO calibration_ledger(slug,seal_sha,leo_verdict,reviewed_at_bj) VALUES(?,?,'approved',?)",
                 SLUG, self.sha, AT.isoformat())

    def publish(self):
        return self.call('publish', SLUG, '--confirm', self.sha)

    def test_l3_approved_publish_never_schedules(self):
        self.ready()
        self.call('review', 'register', SLUG, code=2)
        self.call('calibration', 'import', SLUG, code=2)
        self.decision(code=4)
        self.call('gate', 'run', SLUG, 'G_TOKEN')
        with patch.object(gateway, 'invoke', wraps=gateway.invoke) as invoke:
            for _ in range(2):
                result = self.publish()
                self.decision()
                slots = self.sql('SELECT reserved_at_bj FROM publication WHERE reserved_at_bj IS NOT NULL')
                calls = [call.args for call in invoke.call_args_list]
                self.assertEqual((result['phase'], result['scheduled_at_bj'], len(slots),
                                  sum('--reschedule' in c for c in calls), len(self.fake.updates)),
                                 ('PRIVATE', None, 0, 0, 0))
        self.assertEqual(sum('--private-only' in c and '--only' in c for c in calls), 1)
        self.assertEqual(len(self.fake.inserts), 1)
        self.assertNotIn('publishAt', self.fake.inserts[0]['status'])
        self.assertTrue(any(p == '/videos' for p, _ in self.fake.reads))

    def snapshot(self):
        lock = self.root/'youtube.lock'
        with store.database(self.root, readonly=True) as db:
            return (list(db.iterdump()), lock.stat().st_mtime_ns if lock.exists() else None, self.fake.tokens, list(self.fake.reads), list(self.fake.writes),
                    {p.name: p.read_bytes() for p in (self.root/'secrets').glob('*.json')})

    def interrupted_upload(self, level='L3'):
        self.ready(level)
        self.call('gate', 'run', SLUG, 'G_TOKEN')
        video = self.manifest_data['videos'][0]
        video['description'] = 'x' * 2744 + '\n'
        video['tags'] = ['GPT-Live 1.2', 'ChatGPT live video', 'AI for beginners']
        self.manifest.write_text(json.dumps(self.manifest_data))
        self.fake.video_id = 'GWIRYc-SoLs'
        self.fake.video.pop('contentDetails')
        self.fake.video['processingDetails'] = dict(processingStatus='processing')
        self.fake.status['uploadStatus'] = 'uploaded'
        self.call('publish', SLUG, '--confirm', self.sha, code=1)  # 回读正文仍为 d
        self.fake.video['snippet'].update(description=video['description'].rstrip(), tags=video['tags'],
                                          thumbnails=youtube.sizes('new', False, self.fake.video_id))
        self.assertEqual(self.sql('SELECT phase,publish_video_id FROM episodes'),
                         [dict(phase='READY_PRIVATE', publish_video_id=None)])
        self.fake.writes.clear()
        self.fake.reads.clear()
        return ('publish', SLUG, '--confirm', self.sha, '--reconcile-existing')

    def test_reconcile_existing_private_after_readback_failure(self):
        cmd = self.interrupted_upload()
        self.legacy()
        original = self.manifest.read_bytes()
        def files():
            return {p: (p.stat().st_mtime_ns, p.stat().st_size) for p in self.root.rglob('*') if p.is_file()}
        before_files = files()
        with patch.object(gateway.upload.yt, '_send', side_effect=AssertionError('预演禁止 HTTP')):
            dry = self.call(*cmd, '--dry-run')
        self.assertEqual(files(), before_files)
        self.assertFalse(dry['will_upload'] or dry['will_schedule'])
        before = self.snapshot()
        self.assertEqual([p['action'] for p in dry['planned_actions']], ['verify_private', 'reconcile_existing'])
        verify, record = dry['planned_actions']
        self.assertIn('--verify', verify['command'])
        self.assertEqual(record['transition'], 'READY_PRIVATE → PRIVATE')
        for step in dry['planned_actions']:
            self.assertEqual((step['video_id'], step['publish_at'], step['writes_external']),
                             ('GWIRYc-SoLs', None, False))
        with patch.object(gateway, 'invoke', wraps=gateway.invoke) as invoke:
            result = self.call(*cmd)
            self.assertEqual(invoke.call_count, 1)
            self.assertIn('--verify', invoke.call_args.args)
        self.assertEqual((result['phase'], result['publish_video_id'], result['seal_sha'], result['scheduled_at_bj']),
                         ('PRIVATE', 'GWIRYc-SoLs', self.sha, None))
        self.assertTrue(result['duration_pending'] and result['reconciled_existing'])
        self.assertEqual([p for p, _ in self.fake.reads], ['/channels', '/videos', '/captions'])
        self.assertEqual(self.fake.reads[1][1]['id'], ['GWIRYc-SoLs'])
        audit = self.sql('SELECT * FROM private_reconciliations')
        self.assertEqual(audit, [dict(slug=SLUG, seal_sha=self.sha, manifest_sha=gates.digest(self.manifest),
                         video_id='GWIRYc-SoLs', reconciled_existing=1, duration_pending=1, recorded_at_bj=AT.isoformat())])
        self.assertEqual(self.call(*cmd)['phase'], 'PRIVATE')
        self.assertEqual(self.sql('SELECT * FROM private_reconciliations'), audit)
        self.assertEqual(self.sql('SELECT reserved_at_bj FROM publication'), [dict(reserved_at_bj=None)])
        self.assertEqual(self.sql('SELECT * FROM schedule_confirmations'), [])
        self.assertEqual((self.fake.writes, self.fake.updates, self.fake.sessions), ([], [], 1))
        self.assertEqual(self.manifest.read_bytes(), original)
        self.assertEqual(self.snapshot()[-1], before[-1])

    def test_reconcile_refuses_bad_evidence_and_never_auto_schedules(self):
        cmd = self.interrupted_upload('L4')
        state = gateway.state_path(SLUG)
        saved = state.read_bytes()
        manifest = self.manifest.read_bytes()
        before = self.snapshot()
        self.call(*cmd[:3], '0'*64, cmd[-1], code=4)
        state.unlink()
        self.call(*cmd, code=4)
        state.write_text('{')
        self.call(*cmd, code=2)
        for key, value, code in [('id', 'bad id', 4), ('snippet', dict(channelId='wrong'), 18),
                                 ('status', dict(privacyStatus='private', publishAt=DAY+'T23:00:00+08:00'), 4)]:
            data = json.loads(saved)
            data['long']['video'][key] = value
            state.write_text(json.dumps(data))
            self.call(*cmd, code=code)
        state.write_bytes(saved)
        self.manifest.write_bytes(manifest+b' ')
        self.call(*cmd, code=4)
        self.manifest.write_bytes(manifest)
        self.assertEqual(self.snapshot(), before)
        for field, value in [('privacyStatus', 'public'), ('publishAt', '2099-01-01T00:00:00Z')]:
            with patch.dict(self.fake.status, {field: value}):
                self.call(*cmd, code=1)
            self.assertEqual(self.snapshot()[0], before[0])
        with patch.dict(self.fake.channels[0]['snippet'], title='LC'):
            self.assertIn('E_WRONG_CHANNEL_LOCK', self.call(*cmd, code=18)['error'])
        with patch.dict(self.fake.video, id='other'):
            self.call(*cmd, code=1)
        with patch.dict(self.fake.video, contentDetails=dict(duration='PT42S')):
            self.call(*cmd, code=1)
        self.assertEqual(self.snapshot()[0], before[0])
        self.fake.video['contentDetails'] = dict(duration='PT15S')
        self.fake.status['uploadStatus'] = 'processed'
        self.fake.video['processingDetails'] = dict(processingStatus='succeeded', thumbnailsAvailability='available')
        snippet = self.fake.video['snippet']
        snippet.update(tags=sorted(snippet['tags']), thumbnails=youtube.sizes('reissued', False, self.fake.video_id))
        incomplete = dict(snippet['thumbnails'])
        del incomplete['maxres']
        with patch.dict(snippet, thumbnails=incomplete):
            self.assertIn('thumbnail', self.call(*cmd, code=1)['error'])
        invoke = gateway.invoke
        def change_state(*args):
            result = invoke(*args)
            state.write_bytes(saved + b' ')
            return result
        with patch.object(gateway, 'invoke', change_state):
            self.call(*cmd, code=4)
        state.write_bytes(saved)
        self.assertEqual(self.snapshot()[0], before[0])
        with patch.object(gateway, 'local_schedule', side_effect=AssertionError('不可占档')):
            self.assertFalse(self.call(*cmd)['duration_pending'])
        self.assertEqual(self.sql('SELECT phase,scheduled_at_bj FROM episodes'), [dict(phase='PRIVATE', scheduled_at_bj=None)])
        self.sql("UPDATE episodes SET publish_video_id='other'")
        self.call(*cmd, code=4)
        for phase in ('SCHEDULED', 'PUBLISHED'):
            self.sql('UPDATE episodes SET phase=?,publish_video_id=?', phase, self.fake.video_id)
            self.call(*cmd, code=4)
        self.assertEqual((self.fake.writes, self.fake.updates, self.fake.sessions), ([], [], 1))

    def test_dry_run_and_explicit_schedule(self):
        self.ready()
        self.call('gate', 'run', SLUG, 'G_TOKEN')
        at = DAY + 'T21:05:09+08:00'
        schedule = ('schedule', SLUG, '--at', at, '--confirmed-by', 'Leo', '--item', '208')
        before = self.snapshot()
        self.call(*schedule, '--dry-run', code=4)
        self.call('publish', SLUG, '--confirm', 'f'*64, '--dry-run', code=4)
        result = self.call('publish', SLUG, '--confirm', self.sha, '--dry-run')
        self.assertTrue(result['dry_run'])
        self.assertEqual((result['level'], result['phase']), ('L3', 'READY_PRIVATE'))
        plan = result['planned_actions']
        self.assertEqual([p['action'] for p in plan], ['preflight_channel', 'upload_private', 'verify_private'])
        self.assertEqual([p['writes_external'] for p in plan], [False, True, False])
        self.assertIn('--private-only', plan[1]['command'])
        self.assertIn('--verify', plan[2]['command'])
        self.assertNotRegex(json.dumps(plan), 'publishAt|reschedule|slot')
        for n, p in enumerate(plan, 1):
            self.assertEqual((p['step'], p['target_channel'], p['privacy_status'], p['publish_at']),
                             (n, '@raychuiai', 'private', None))
        self.assertEqual(self.snapshot(), before)
        self.publish()
        self.decision(sha='f'*64, code=4)
        self.decision(video='different', code=4)
        self.call(*schedule, '--dry-run', code=4)
        self.call(*schedule, code=4)
        self.decision()
        self.assertEqual(self.call('next')['actions'][0]['action'], 'wait_leo_schedule')
        self.call('schedule', SLUG, code=4)
        before = self.snapshot()
        self.call(*schedule, '--confirm', 'f'*64, '--dry-run', code=4)
        plan = self.call(*schedule, '--dry-run')['planned_actions']
        self.assertEqual([p['action'] for p in plan],
                         ['preflight_channel', 'verify_private', 'reschedule', 'verify_schedule'])
        self.assertEqual([p['writes_external'] for p in plan], [False, False, True, False])
        self.assertIn('--reschedule ' + at, plan[2]['command'])
        for p in plan[2:]:
            self.assertEqual((p['video_id'], p['publish_at_bj'], p['publish_at'], p['confirmed_by']),
                             ('vid1', at, '2026-12-18T13:05:09Z', 'Leo'))
        self.assertEqual(self.snapshot(), before)
        self.assertTrue((self.root/'calibration/ledger.jsonl').is_file())
        # 远端 PUT 已应答但回读不符：不落档；同一目标重试只回读。
        self.fake.stale = True
        self.call(*schedule, code=4)
        self.assertEqual(self.sql('SELECT phase, scheduled_at_bj FROM episodes'), [dict(phase='PRIVATE', scheduled_at_bj=None)])
        self.assertEqual(self.sql('SELECT reserved_at_bj FROM publication'), [dict(reserved_at_bj=None)])
        self.assertEqual(self.sql('SELECT * FROM schedule_confirmations'), [])
        self.fake.status = self.fake.updates[0][1]['status']
        self.assertEqual(self.call(*schedule)['phase'], 'SCHEDULED')
        self.assertEqual(len(self.fake.updates), 1)
        self.call(*schedule, code=4)

    def test_l3_schedule_rejects_missing_authority_time_and_collisions(self):
        self.ready()
        self.call('gate', 'run', SLUG, 'G_TOKEN')
        self.publish()
        self.decision()
        at = DAY + 'T21:05:09+08:00'
        by = ('--confirmed-by', 'Leo')
        other = self.seed(18)
        self.sql('INSERT INTO publication VALUES(?,?,?,?)', other, 'seal', 'manifest', DAY+'T23:00:00+08:00')
        before = self.snapshot()
        for flags in [by, ('--at', at), ('--at', at, '--confirmed-by', 'leo'),
                      ('--at', DAY+'T12:00:00+08:00', *by), ('--at', DAY+'T14:00:00Z', *by),
                      ('--at', DAY+'T13:30:00+08:00', *by), ('--at', DAY+'T20:00+08:00', *by),
                      ('--at', DAY+'T23:00:00+09:00', *by)]:
            self.call('schedule', SLUG, *flags, code=2)
        for flags in [('--auto-slot',), ('--at', at, *by), ('--at', at, *by, '--dry-run'),
                      ('--at', at, *by, '--confirm', 'a'*64)]:
            self.call('schedule', SLUG, *flags, code=4)
        self.assertEqual(self.snapshot(), before)

    def test_l4_downgrade_stops_auto_slot_even_during_upload(self):
        self.ready('L4')
        self.call('gate', 'run', SLUG, 'G_TOKEN')
        invoke = gateway.invoke
        def downgrade(*args):
            result = invoke(*args)
            if '--private-only' in args and '--only' in args:
                self.call('level', 'set', 'L3', '--by', 'leo')
            return result
        with patch.object(gateway, 'invoke', downgrade):
            self.call('publish', SLUG, '--confirm', self.sha, code=4)
        self.assertEqual(self.publish()['phase'], 'PRIVATE')
        self.call('schedule', SLUG, '--auto-slot', code=4)
        self.assertNotIn('publishAt', self.call('next')['actions'][0])
        self.assertEqual(self.fake.updates, [])
        self.assertEqual(self.sql('SELECT reserved_at_bj FROM publication'), [dict(reserved_at_bj=None)])
        self.call('level', 'set', 'L4', '--by', 'leo')
        result = self.call('schedule', SLUG, '--auto-slot')
        self.assertEqual((result['confirmed_by'], result['scheduled_at_bj']), ('L4', DAY+'T23:00:00+08:00'))
        self.assertEqual(len(self.fake.updates), 1)

    def test_private_requires_fresh_token_channel_and_readback(self):
        self.ready()
        self.call('gate', 'run', SLUG, 'G_TOKEN')
        self.fake.faults = [('token', 401)]
        self.call('publish', SLUG, '--confirm', self.sha, code=17)
        with patch.dict(self.fake.channels[0], id='wrong'):
            self.call('publish', SLUG, '--confirm', self.sha, code=18)
        self.assertEqual(self.fake.writes, [])
        for field, value in [('publishAt', '2026-12-18T15:00:00Z'), ('privacyStatus', 'public')]:
            with patch.dict(self.fake.status, {field: value}):
                self.call('publish', SLUG, '--confirm', self.sha, code=1)
            ep = self.call('status', '--slug', SLUG)['episodes'][0]
            self.assertEqual((ep['phase'], ep['publish_video_id']), ('READY_PRIVATE', None))
        self.assertEqual(self.publish()['phase'], 'PRIVATE')
        self.assertEqual((len(self.fake.inserts), self.fake.updates), (1, []))
        result = self.call('kill', SLUG, '--by', 'leo', '--confirm', 'vid1')
        self.assertEqual(result['phase'], 'UNSCHEDULED')
        self.call('publish', SLUG, '--confirm', self.sha, code=4)

    def test_1_l3(self):
        self.ready()
        self.call('review', 'packet', SLUG, code=4)
        self.assertEqual(self.call('gate', 'run', SLUG, 'G_TOKEN')['tool_exit_codes'], [0])
        occupied = self.write('secrets/state-ep14-test.json', json.dumps(dict(long=dict(video=dict(id='protected',
                              status=dict(publishAt=DAY+'T23:00:00+08:00'))))))
        before = occupied.read_bytes()
        self.assertEqual(self.publish()['phase'], 'PRIVATE')
        self.assertEqual(self.fake.inserts[0]['status']['privacyStatus'], 'private')
        self.assertNotIn('publishAt', self.fake.inserts[0]['status'])
        self.assertEqual(self.fake.updates, [])
        self.call('cover', 'record', SLUG, '--by', 'leo', '--version', 'B')
        self.assertEqual(self.call('next')['actions'][0]['action'], 'post_review_packet')
        at = '2026-12-19T20:15:00+08:00'
        snap = self.snapshot()
        packet = self.call('review', 'packet', SLUG, '--proposed-publish-at', at)
        self.assertEqual(self.snapshot(), snap)
        self.assertIn('https://youtu.be/vid1', packet['markdown'])
        self.assertIn('https://studio.youtube.com/video/vid1/edit', packet['markdown'])
        self.assertEqual(packet['sound'], {f'S{i}': True for i in range(1, 6)})
        self.assertEqual(packet['aesthetic']['average'], 8)
        self.call('review', 'posted', SLUG, '--seal', self.sha, '--video-id', 'vid1', '--item', '207')
        self.assertEqual(self.call('next')['actions'][0]['action'], 'wait_leo_review')
        for _ in range(2):
            self.decision('approve', '--authorized-publish-at', at)
        self.decision(code=4)
        self.decision('reject', '--note', '改稿', code=4)
        self.assertEqual(len(self.call('review', 'show', SLUG)['review_decisions']), 1)
        self.assertEqual(self.call('next')['actions'][0]['action'], 'schedule_authorized')
        self.assertEqual(self.fake.reads, snap[3])
        self.assertEqual(self.publish()['phase'], 'PRIVATE')
        self.assertEqual(self.fake.updates, [])
        for flag in [('--dry-run',), ()]:
            self.call('schedule', SLUG, '--at', DAY+'T22:00:00+08:00', '--confirmed-by', 'Leo', *flag, code=4)
        self.assertEqual(self.fake.updates, [])
        changed = ('schedule', SLUG, '--at', '2026-12-20T20:15:00+08:00')
        self.call(*changed, code=2)
        self.call(*changed, '--confirmed-by', 'Leo', code=2)
        override = self.call(*changed, '--confirmed-by', 'Leo', '--item', '208', '--dry-run')
        self.assertEqual(override['planned_actions'][-1]['item'], 208)
        self.assertEqual(self.call('schedule', SLUG, '--dry-run')['planned_actions'][-1]['publish_at_bj'], at)
        result = self.call('schedule', SLUG)
        self.assertEqual((result['phase'], result['scheduled_at_bj'], result['confirmed_by']), ('SCHEDULED', at, 'Leo'))
        self.assertEqual(self.fake.updates[0][1]['status']['publishAt'], '2026-12-19T12:15:00Z')
        self.assertEqual(self.sql('SELECT reserved_at_bj FROM publication'), [dict(reserved_at_bj=at)])
        self.assertEqual(self.sql('SELECT * FROM schedule_confirmations'), [dict(slug=SLUG, seal_sha=self.sha,
                         video_id='vid1', scheduled_at_bj=at, confirmed_by='Leo', confirmed_at_bj=AT.isoformat())])
        self.assertEqual(occupied.read_bytes(), before)
        row = json.loads((self.root/'calibration/ledger.jsonl').read_text())
        self.assertEqual((row['human_touches'], row['ai_score'], row['covers']), (0, 8, dict(ai='A', leo='B')))
        self.assertEqual(self.publish()['phase'], 'SCHEDULED')
        self.assertEqual(len(self.fake.updates), 1)
        snap = self.snapshot()
        self.call('published', SLUG, '--dry-run')
        self.assertEqual(self.snapshot(), snap)
        self.call('published', SLUG, code=4)
        self.fake.status = dict(privacyStatus='public')
        with patch.dict(self.fake.video['snippet'], channelId='wrong'):
            self.call('published', SLUG, code=18)
        self.assertEqual(self.call('published', SLUG)['phase'], 'PUBLISHED')
        self.assertEqual(self.fake.writes, snap[4])
        self.call('candidate', 'add', '--card', 'A2', '--day', '2026-12-19', '--title', 'Next',
                  '--pushed-at', '2026-12-19T09:00:00+08:00', '--source-key', 'other')
        self.assertEqual(self.call('tick', at=AT+timedelta(days=1))['opened']['slug'], 'ep18-next')

    def test_reject_reupload_halt_and_resume(self):
        self.ready()
        self.call('gate', 'run', SLUG, 'G_TOKEN')
        self.publish()
        state = gateway.state_path(SLUG)
        self.decision('reject', '--note', '  ', code=4)
        self.decision('reject', '--note', '重做', video='wrong', code=4)
        self.decision('reject', '--note', '重做', sha='0'*64, code=4)
        for n in range(1, 4):
            original = state.read_bytes()
            calls = self.snapshot()[2:5]
            reply = ('reject', '--note', f'重做 {n}')
            rejected = self.decision(*reply)
            self.assertTrue(self.decision(*reply)['replayed'])
            self.assertEqual(self.snapshot()[2:5], calls)
            self.assertFalse(state.exists())
            archived, = (state.parent/'superseded').glob(f'*-{self.sha}.json')
            self.assertEqual(archived.read_bytes(), original)
            history = self.call('review', 'show', SLUG)
            self.assertEqual(len(history['review_decisions']), n)
            self.assertEqual(len(history['superseded_videos']), n)
            self.assertEqual(history['calibration_ledger'][0]['human_touches'], n)
            self.assertEqual((rejected['round'], rejected['phase']), (n, 'HALTED' if n == 3 else 'REWORK'))
            if n == 3:
                self.assertEqual(self.call('next')['actions'], [])
                self.call('resume', SLUG, '--by', 'leo', '--note', '批准重渲')
            self.assertTrue(self.call('next')['actions'][0]['can_rerender'])
            self.gate('pass', 4, 'final_review', self.sha)
            # 只替换整片生产；租约、复检、再封印、上传断点均走真实命令。
            with self.film.open('ab') as stream:
                stream.write(struct.pack('>I4sI', 12, b'free', n))
            self.sha = gates.digest(self.film)
            self.write('media/finish-receipt.json', json.dumps(dict(sha256=self.sha)))
            with patch.object(rendering, 'check_inputs'), patch.object(rendering, 'studio', return_value=dict(
                    video=str(self.film), sha256=self.sha)):
                self.call('render', SLUG, '--job-id', f'new-{n}', '--host', 'mac')
            for gate in ('final_review', 'covers', 'seal'):
                self.gate('pass', gate=gate, sha=self.sha)
            for name, report in zip(('primary', 'secondary'), test_scoring.reports(self.sha)):
                self.write(name+'.json', json.dumps(report))
            self.manifest_data['videos'][0]['sha256'] = self.sha
            self.manifest.write_text(json.dumps(self.manifest_data))
            # 假服务只维护一条视频，切到新 ID 时模拟 captions.list 的 videoId 过滤。
            self.fake.captions.clear()
            self.fake.video_id = f'vid{n+1}'
            self.fake.video['snippet']['thumbnails'] = youtube.sizes('new', False, self.fake.video_id)
            for gate in quality.AUTOMATIC:
                self.call('gate', 'run', SLUG, gate)
            self.assertEqual(self.publish()['publish_video_id'], self.fake.video_id)
        self.decision()
        self.assertEqual(self.sql('SELECT human_touches FROM calibration_ledger'), [dict(human_touches=3)])
        self.assertEqual(len(self.fake.inserts), 4)

    def test_invalid_evidence_and_unsafe_archive(self):
        self.ready()
        self.call('gate', 'run', SLUG, 'G_TOKEN')
        self.publish()
        self.sql("UPDATE episodes SET stop_state='KILL_REQUESTED'")
        self.decision(code=4)
        self.sql('UPDATE episodes SET stop_state=NULL')
        for gate in ('G_FILM', 'G_AESTHETIC'):
            self.sql('UPDATE gate_runs SET valid=0 WHERE gate=?', gate)
            self.decision(code=4)
            self.sql('UPDATE gate_runs SET valid=1 WHERE gate=?', gate)
        sound, = (self.folder/'gates').rglob('sound.json')
        sound.write_text('{}')
        self.decision(code=4)
        self.call('review', 'packet', SLUG, code=4)
        state = gateway.state_path(SLUG)
        # 归档后写库失败也要恢复原断点，不能误开第二个上传会话。
        self.sql("CREATE TRIGGER fail_archive BEFORE INSERT ON superseded_videos BEGIN SELECT RAISE(ABORT,'stop'); END")
        original = state.read_bytes()
        self.decision('reject', '--note', '重做', code=2)
        self.assertEqual(state.read_bytes(), original)
        self.sql('DROP TRIGGER fail_archive')
        state.parent.joinpath('superseded').rmdir()
        state.parent.joinpath('superseded').symlink_to(self.root)
        self.decision('reject', '--note', '重做', code=2)
        self.assertTrue(state.is_file())
        self.assertEqual(self.call('review', 'show', SLUG)['review_decisions'], [])
        self.assertEqual(self.sql('SELECT phase FROM episodes'), [dict(phase='PRIVATE')])

    def test_missing_outro_never_starts_rework(self):
        self.start()
        self.render()
        (self.root/'voice/final.wav').unlink()
        before = self.sql('SELECT * FROM episodes')
        for _ in range(3):
            proc = subprocess.run([HERE/'flywheel', 'gate', 'run', SLUG, 'G_SOUND_MASTER', '--json'],
                                  capture_output=True, text=True)
            result = json.loads(proc.stdout)
            rows = self.sql('SELECT verdict,round FROM gate_runs')
            self.assertEqual((proc.returncode, rows), (2, []), result)
            self.assertEqual(result['error_code'], 'E_GATE_INPUT_INVALID')
            self.assertEqual(result['gate'], 'G_SOUND_MASTER')
            for name in ('final.wav', 'outro-matched.wav'):
                self.assertIn(name, ' '.join(result['missing_inputs']))
                self.assertIn(name, result['detail'])
            self.assertTrue(result['hint'])
        self.assertEqual(self.sql('SELECT * FROM episodes'), before)
        for table in ('outbox', 'halts'):
            self.assertEqual(self.sql(f'SELECT * FROM {table}'), [])
        for name in ('HALT.json', 'rework_order.json', 'gates'):
            self.assertFalse((self.folder/name).exists())

    def test_assembled_master_measures_both_segments_and_cleans_up(self):
        self.start()
        self.render()
        voice = self.root/'voice'
        source = self.root/'source.wav'
        (voice/'final.wav').rename(source)
        subprocess.run(['ffmpeg', '-v', 'error', '-ss', '12', '-i', source, voice/'outro-matched.wav'], check=True)
        for code in (0, 13):
            if code:
                # 让正文比路线长 3 秒，若直接首尾相连，S5 读出的段差就不对。
                (voice/'voice-master.wav').unlink()
                source.rename(voice/'full.wav')
                target = voice/'outro/outro.wav'
                target.parent.mkdir()
                subprocess.run(['ffmpeg', '-v', 'error', '-i', voice/'outro-matched.wav', '-af', 'volume=-1.5dB',
                                target], check=True)
                (voice/'outro-matched.wav').unlink()  # 第二次根据 route.audio[].src 找片尾。
            with patch.object(gates, 'run_check', wraps=gates.run_check) as checker:
                result = self.call('gate', 'run', SLUG, 'G_SOUND_MASTER', code=code)
            args = checker.call_args.args
            film = args[args.index('--film')+1]
            self.assertEqual(film.name, 'final.wav')
            self.assertFalse(film.parent.exists())
            self.assertFalse((voice/'final.wav').exists())
            self.assertTrue(result['assembled_final_wav'])
            report = json.loads(Path(result['report_path']).read_text())
            self.assertTrue(report['assembled_final_wav'])
            sound = report['runs'][0]['result']
            self.assertEqual(sound['checks'], {f'S{i}': i != 5 or not code for i in range(1, 6)})
            self.assertAlmostEqual(sound['delta_lu'], 1.5 if code else 0, delta=.1)
        self.assertEqual((result['round'], result['phase'], result['tool_exit_codes']), (1, 'REWORK', [1]))
        self.assertIn('S5_OUTRO_DELTA_EXCEEDED', [e['code'] for e in sound['errors']])
        self.assertEqual(self.sql("SELECT round FROM gate_runs WHERE verdict='fail'"), [dict(round=1)])

    def test_explicit_film_and_missing_route_time(self):
        self.start()
        self.render()
        voice = self.root/'voice'
        film = self.root/'delivery.wav'
        (voice/'final.wav').rename(film)
        manifest = self.folder/'inputs.json'
        original = manifest.read_text()
        manifest.write_text(json.dumps(dict(json.loads(original), film=str(film))))
        self.assertFalse(self.call('gate', 'run', SLUG, 'G_SOUND_MASTER')['assembled_final_wav'])
        passed = self.sql('SELECT * FROM gate_runs')
        manifest.write_text(original)
        self.write('voice/route.json', '{"front":{"actions":[{"start":12}]}}')
        with patch.object(gates, 'run_check') as checker:
            result = self.call('gate', 'run', SLUG, 'G_SOUND_MASTER', code=2)
            self.assertIn('片尾起点', result['detail'])
            checker.assert_not_called()
        self.assertEqual(self.sql('SELECT * FROM gate_runs'), passed)

    def test_gate_preflight_before_any_checker(self):
        self.start()
        self.render()
        manifest = self.folder/'inputs.json'
        original = json.loads(manifest.read_text())
        with patch.object(gates, 'run_check') as checker, patch.object(gateway, 'invoke') as token:
            for gate in quality.AUTOMATIC:
                for text in ('{', '[]', '{}'):
                    manifest.write_text(text)
                    result = self.call('gate', 'run', SLUG, gate, code=2)
                    self.assertEqual((result['error_code'], result['gate']), ('E_GATE_INPUT_INVALID', gate))
                    self.assertTrue(result['missing_inputs'])
            for gate, key in [('G_REDLINE_DATA', 'data'), ('G_SOUND_MASTER', 'script'), ('G_FILM', 'words'),
                              ('G_AESTHETIC', 'primary'), ('G_TOKEN', 'video')]:
                manifest.write_text(json.dumps({**original, key: str(self.root/'absent')}))
                self.call('gate', 'run', SLUG, gate, code=2)
            manifest.write_text(json.dumps(original))
            for gate, name in [('G_REDLINE_DATA', 'data/layout.json'), ('G_FILM', 'voice/picks.json'),
                               ('G_AESTHETIC', 'secondary.json')]:
                self.write(name, '{')
                result = self.call('gate', 'run', SLUG, gate, code=2)
                self.assertIn(Path(name).name, result['detail'])
                self.write(name, '{}')
            checker.assert_not_called()
            token.assert_not_called()
        self.assertEqual(self.sql('SELECT * FROM gate_runs'), [])

    def test_checker_input_errors_are_not_verdicts(self):
        self.start()
        self.render()
        route = self.root/'data/route.json'
        original = route.read_text()
        route.write_text('{}')
        result = self.call('gate', 'run', SLUG, 'G_REDLINE_DATA', code=2)
        self.assertIn('红线检查输入有误', result['detail'])
        route.write_text(original)
        self.write('voice/route.json', '{"outroStart": 20}')
        for gate in ('G_SOUND_MASTER', 'G_FILM'):
            result = self.call('gate', 'run', SLUG, gate, code=2)
            self.assertIn('需要包含正文与片尾的 --film', result['detail'])
        with patch.object(gates, 'CHECK', self.root/'no-such-check'):
            self.assertIn('no-such-check', self.call('gate', 'run', SLUG, 'G_REDLINE_DATA', code=2)['detail'])
        with patch.object(gates, 'run_check', return_value=dict(exit_code=2, result=dict(error='缺参数 token=hidden'))):
            result = self.call('gate', 'run', SLUG, 'G_AESTHETIC', code=2)
            self.assertIn('缺参数', result['detail'])
            self.assertNotIn('hidden', str(result))
        self.assertEqual(self.sql('SELECT * FROM gate_runs'), [])
        self.assertEqual(self.sql('SELECT phase FROM episodes'), [dict(phase='PRODUCTION')])
        self.assertEqual(self.sql('SELECT * FROM outbox'), [])

    def test_aesthetic_contract_rejections_count_but_invalid_json_does_not(self):
        self.start()
        self.render()
        primary, secondary = test_scoring.reports(self.sha)
        secondary['model_family'] = primary['model_family']
        self.write('secondary.json', json.dumps(secondary))
        for n, error in enumerate(('E_SAME_MODEL_FAMILY', 'E_MISSING_EVIDENCE'), 1):
            result = self.call('gate', 'run', SLUG, 'G_AESTHETIC', code=13)
            self.assertEqual((result['round'], result['tool_exit_codes']), (n, [2]))
            report = json.loads(Path(result['report_path']).read_text())
            self.assertEqual(report['runs'][0]['result']['error'], error)
            order = (self.folder/'rework_order.json').read_bytes()
            self.write('primary.json', '{')
            self.call('gate', 'run', SLUG, 'G_AESTHETIC', code=2)
            self.assertEqual((self.folder/'rework_order.json').read_bytes(), order)
            self.assertEqual(len(self.sql('SELECT * FROM gate_runs')), n)
            if n == 1:
                next(iter(primary['dimensions'].values()))['evidence'] = []
                self.write('primary.json', json.dumps(primary))

    def test_token_probe_refusals_are_not_input_errors(self):
        self.ready()
        with patch.object(gateway, 'invoke', return_value=(2, {})):
            result = self.call('gate', 'run', SLUG, 'G_TOKEN', code=2)
            self.assertEqual(result['error_code'], 'E_GATE_INPUT_INVALID')
        self.assertEqual(self.sql('SELECT * FROM token_preflights'), [])
        self.call('gate', 'run', SLUG, 'G_TOKEN')
        channels, self.fake.channels = self.fake.channels, []
        result = self.call('gate', 'run', SLUG, 'G_TOKEN', code=18)
        self.assertEqual(result['status'], 'WRONG_CHANNEL')
        self.fake.faults = [('/channels', 503)]
        result = self.call('gate', 'run', SLUG, 'G_TOKEN', code=13)
        self.assertEqual(result['status'], 'UNREACHABLE')
        self.assertEqual(self.sql("SELECT * FROM gate_runs WHERE gate='G_TOKEN' AND valid=1"), [])
        self.call('publish', SLUG, '--confirm', self.sha, code=4)
        self.assertFalse(self.fake.writes)
        self.fake.channels = channels
        self.assertEqual(self.call('gate', 'run', SLUG, 'G_TOKEN')['phase'], 'READY_PRIVATE')

    def test_2_halt_once(self):
        self.start()
        self.render()
        (self.root/'data/assets/assets.provenance.json').unlink()
        for n, code in enumerate((13, 13, 14), 1):
            result = self.call('gate', 'run', SLUG, 'G_REDLINE_DATA', code=code)
            self.assertEqual((result['round'], result['tool_exit_codes']), (n, [1]))
        self.assertEqual(json.loads((self.folder/'HALT.json').read_text())['phase'], 'HALTED')
        self.call('tick')
        self.call('tick')
        self.assertEqual(self.sql('SELECT target FROM outbox'), [dict(target='RayChui@YouTuber')])

    def test_3_expired_resume_without_render(self):
        self.ready()
        self.fake.faults = [('token', 401)]
        self.assertEqual(self.call('gate', 'run', SLUG, 'G_TOKEN', code=17)['phase'], 'UPLOAD_PAUSED_TOKEN')
        self.call('publish', SLUG, '--confirm', self.sha, code=4)
        self.assertEqual(self.fake.sessions, 0)
        self.lease('acquire', code=4)
        self.call('gate', 'run', SLUG, 'G_TOKEN', at=AT+timedelta(minutes=1))
        self.assertEqual(self.publish()['phase'], 'PRIVATE')
        self.assertEqual((gates.digest(self.film), self.renders, self.fake.sessions), (self.sha, 1, 1))
        self.assertEqual(len(self.sql("SELECT id FROM gate_runs WHERE gate='full_render'")), 1)
        self.legacy()
        self.sql('INSERT INTO calibration_details VALUES(?,?,?,?,?)', SLUG, self.sha, 'PASS', 'old', '["x"]')
        self.call('schedule', SLUG, '--at', DAY+'T23:00:00+08:00', '--confirmed-by', 'Leo', code=4)
        self.assertEqual(self.fake.updates, [])
        self.assertEqual(self.call('next')['actions'][0]['action'], 'rework_after_review')
        self.decision(code=4)
        self.sql("UPDATE calibration_details SET unresolved_json='[]'")
        self.sql('INSERT INTO registrations VALUES(?,?,?,?)', SLUG, self.sha, 'old', '/missing')
        self.assertEqual(self.call('review', 'show', SLUG)['registrations'][0]['registration_id'], 'old')
        result = self.call('schedule', SLUG, '--at', DAY+'T23:00:00+08:00', '--confirmed-by', 'Leo')
        self.assertEqual(result['phase'], 'SCHEDULED')

    def test_4_kill(self):
        self.ready('L4')
        # 第 17 期有独立收尾授权，但不能因此被普通写保护拦住撤排。
        video_id = self.fake.video_id = 'GWIRYc-SoLs'
        self.fake.video['snippet']['thumbnails'] = youtube.sizes('new', False, video_id)
        self.call('gate', 'run', SLUG, 'G_TOKEN')
        self.assertEqual(self.publish()['scheduled_at_bj'], DAY+'T23:00:00+08:00')
        self.assertEqual(gateway.state(SLUG)['id'], video_id)
        Clock.instant = AT.replace(hour=22, minute=55, second=0)
        kill = ['kill', SLUG, '--by', 'leo', '--confirm', video_id]
        original = gateway.halt.main
        def observed(args):
            state = self.sql('SELECT stop_state,epoch FROM episodes')[0]
            self.assertEqual(state, dict(stop_state='KILL_REQUESTED', epoch=2))
            return original(args)
        self.fake.status['privacyStatus'] = 'public'
        with patch.object(gateway.halt, 'main', observed):
            failure = self.call(*kill, at=Clock.instant, code=1)
            self.assertIn(f'/{video_id}/edit', failure['studio_url'])
            self.assertEqual(failure['stop_state'], 'KILL_REQUESTED')
            self.assertEqual(len(self.fake.updates), 1)
            self.fake.status['privacyStatus'] = 'private'
            reads = len(self.fake.reads)
            self.assertEqual(self.call(*kill, at=Clock.instant)['phase'], 'UNSCHEDULED')
            self.assertEqual(sum(p=='/videos' for p,_ in self.fake.reads[reads:]), 2)
        self.assertNotIn('publishAt', self.fake.updates[-1][1]['status'])
        self.assertTrue(json.loads((self.folder/'kill-receipt.json').read_text())['verified_private'])
        writes = list(self.fake.writes)
        self.call(*kill, at=Clock.instant)
        self.assertEqual(self.fake.writes, writes)
        self.call('publish', SLUG, '--confirm', self.sha, code=4)

    def test_5_crash_and_lease(self):
        self.start()
        other = self.seed(18)
        def acquire(slug):
            return subprocess.run([HERE/'flywheel', 'lease', 'acquire', '--slug', slug, '--host', 'mac', '--job-id',
                                   'job-'+slug, '--now', AT.isoformat()], capture_output=True).returncode
        with ThreadPoolExecutor(2) as pool:
            codes = list(pool.map(acquire, [SLUG, other]))
        self.assertEqual(sorted(codes), [0, 4])
        for code in (13, 13, 14):
            self.gate('fail', code)
        proc = subprocess.run([sys.executable, '-c', '''import sqlite3,os,sys
c=sqlite3.connect(sys.argv[1]); c.execute('DELETE FROM render_lease'); c.execute("UPDATE episodes SET phase='PRODUCTION'"); os._exit(9)''', self.root/'db.sqlite'])
        self.assertEqual(proc.returncode, 9)
        self.lease('acquire', other, code=4)
        self.assertEqual(self.call('tick', at=AT+timedelta(minutes=6))['blocked'][0]['state'], 'HALTED')
        self.lease('acquire', other, at=AT+timedelta(minutes=6))
        self.assertEqual(len(self.sql('SELECT * FROM render_lease')), 1)

    def test_6_protected(self):
        for slug in store.PROTECTED:
            sentinel = self.write('episodes/'+slug+'/HALT.json', '{}')
            state = self.write('secrets/state-'+slug+'.json', '{}')
            before = [(p.stat().st_mtime_ns, p.read_bytes()) for p in (sentinel, state)]
            for args in [('status','--slug',slug), ('publish',slug,'--confirm','x'), ('review','register',slug),
                         ('schedule',slug,'--at',DAY+'T23:00:00+08:00','--confirmed-by','Leo'),
                         ('gate','run',slug,'G_TOKEN'), ('kill',slug,'--by','leo','--confirm','vid1'),
                         ('calibration','import',slug), ('cover','record',slug,'--by','leo','--version','B')]:
                self.call(*args, code=2)
            self.assertEqual(before, [(p.stat().st_mtime_ns, p.read_bytes()) for p in (sentinel, state)])
        for legacy in (store.LEGACY, store.SSD/'10-Projects/apps/studio-b'):
            with patch.dict(os.environ, FLYWHEEL_ROOT=str(legacy)):
                self.call('tick', code=2)
        self.assertFalse((self.root/'db.sqlite').exists())
        self.assertEqual((self.fake.tokens, self.fake.writes), (0, []))
