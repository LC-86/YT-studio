"""真 CLI + 本地 HTTP YouTube（逐请求拒绝外联）+ 隔离的真实审片台服务。"""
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
from flywheel_pkg import gateway, gates, quality, store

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
        self.enterContext(patch.dict(os.environ, FLYWHEEL_ROOT=str(self.root), TZ='America/Los_Angeles',
                                     REVIEW_DESK_URL='http://127.0.0.1:1'))
        for module in (gateway.upload.mf, gateway.upload.token_preflight, gateway.halt):
            self.enterContext(patch.object(module, 'datetime', Clock))
        Clock.instant = AT
        self.folder = self.root / 'episodes' / SLUG
        self.report = self.write('manual.json', '{}')
        self.film = self.root / 'media/v.mp4'
        self.record_dir = self.root / 'repo/reviews'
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

    def desk(self):
        subprocess.run(['git', 'init', '-q', self.record_dir.parent], check=True)
        code = '''import { startServer } from './server/app.ts';
        const server=await startServer({stateDir:process.argv[1]}); console.log(server.url);
        process.stdin.resume(); process.stdin.on('end', async()=>{await server.close(); process.exit(0)});'''
        proc = subprocess.Popen(['node', '--import', 'tsx', '--input-type=module', '-e', code, self.root/'desk'],
                                stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, cwd=TOOLS/'review-desk')
        def close():
            proc.stdin.close()
            proc.wait(timeout=10)
            proc.stdout.close()
        self.addCleanup(close)
        url = proc.stdout.readline().strip()
        self.assertTrue(url.startswith('http://127.0.0.1:'))
        os.environ['REVIEW_DESK_URL'] = url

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
                     primary=self.root/'primary.json', secondary=self.root/'secondary.json', ticket=207,
                     media_root=self.root/'media', repo=self.record_dir.parent, record_dir=self.record_dir)
        (self.folder/'inputs.json').write_text(json.dumps(paths, default=str))
        self.manifest_data['episode'] = SLUG
        video = self.manifest_data['videos'][0]
        video.update(sha256=self.sha)
        self.manifest.write_text(json.dumps(self.manifest_data))
        body = gateway.upload.mf.insert_request(self.manifest_data, video)['body']
        self.fake.status = body.pop('status')
        self.fake.status.pop('publishAt')
        self.fake.video = body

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

    def submit(self, n, verdict, **extra):
        payload = dict(id=str(n), submittedAt=(AT-timedelta(seconds=60-n)).isoformat(), sha256=self.sha,
                       verdict=verdict, annotations=[], recheck=[])
        payload.update(extra)
        self.write(f'repo/reviews/review-{self.sha[:12]}-{99-n}.json', json.dumps(payload))

    def publish(self):
        return self.call('publish', SLUG, '--confirm', self.sha)

    def test_1_l3(self):
        self.desk()
        self.ready()
        reg = self.call('review', 'register', SLUG)
        self.assertTrue(Path(reg['audioCompareHtmlPath']).is_file())
        self.assertEqual(self.call('gate', 'run', SLUG, 'G_TOKEN')['tool_exit_codes'], [0])
        occupied = self.write('secrets/state-ep14-test.json', json.dumps(dict(long=dict(video=dict(id='protected',
                              status=dict(publishAt=DAY+'T23:00:00+08:00'))))))
        before = occupied.read_bytes()
        self.write('desk/registration-status/'+reg['id']+'.json', '{"status":"submitted"}')
        self.submit(1, 'approved', sha256='f'*64)
        self.assertEqual(self.publish()['phase'], 'PRIVATE')
        self.assertEqual(self.fake.inserts[0]['status']['privacyStatus'], 'private')
        self.assertNotIn('publishAt', self.fake.inserts[0]['status'])
        self.assertEqual(self.fake.updates, [])
        self.call('cover', 'record', SLUG, '--by', 'leo', '--version', 'B')
        self.submit(2, 'approved')
        self.assertEqual(self.publish()['scheduled_at_bj'], '2026-12-19T23:00:00+08:00')
        self.assertEqual(self.fake.updates[0][1]['status']['publishAt'], '2026-12-19T15:00:00Z')
        self.assertEqual(occupied.read_bytes(), before)
        row = json.loads((self.root/'calibration/ledger.jsonl').read_text())
        self.assertEqual((row['human_touches'], row['ai_score'], row['covers']), (0, 8, dict(ai='A', leo='B')))
        self.assertEqual(self.publish()['phase'], 'SCHEDULED')
        self.assertEqual(len(self.fake.updates), 1)
        self.call('candidate', 'add', '--card', 'A2', '--day', '2026-12-19', '--title', 'Next',
                  '--pushed-at', '2026-12-19T09:00:00+08:00', '--source-key', 'other')
        self.assertEqual(self.call('tick', at=AT+timedelta(days=1))['opened']['slug'], 'ep18-next')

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
        self.desk()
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
        # 后补一个 approved 不会隐式关闭之前的本期标注。
        self.submit(1, 'needs-revision', annotations=[dict(id='x', text='改字', destination='this-episode'),
                                                     dict(id='y', text='调色', destination='channel-rule')])
        self.submit(2, 'approved')
        self.assertEqual(self.publish()['review']['unresolved'], ['x'])
        self.assertEqual(self.call('next')['actions'][0]['action'], 'rework_after_review')
        self.submit(3, 'approved', recheck=[dict(annotationId='x', result='resolved')])
        for _ in range(2):
            review = self.call('calibration', 'import', SLUG)
            self.assertEqual((review['leo_verdict'], review['human_touches']), ('approved', 1))
        self.assertEqual(self.sql('SELECT text FROM corrections'), [dict(text='调色')])
        self.assertFalse(self.call('stats', '--promotion')['criteria']['correction_free_168h'])

    def test_4_kill(self):
        self.ready('L4')
        self.call('gate', 'run', SLUG, 'G_TOKEN')
        self.assertEqual(self.publish()['scheduled_at_bj'], DAY+'T23:00:00+08:00')
        Clock.instant = AT.replace(hour=22, minute=55, second=0)
        kill = ['kill', SLUG, '--by', 'leo', '--confirm', 'vid1']
        original = gateway.halt.main
        def observed(args):
            state = self.sql('SELECT stop_state,epoch FROM episodes')[0]
            self.assertEqual(state, dict(stop_state='KILL_REQUESTED', epoch=2))
            return original(args)
        self.fake.status['privacyStatus'] = 'public'
        with patch.object(gateway.halt, 'main', observed):
            failure = self.call(*kill, at=Clock.instant, code=1)
            self.assertIn('/vid1/edit', failure['studio_url'])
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
                         ('gate','run',slug,'G_TOKEN'), ('kill',slug,'--by','leo','--confirm','vid1'),
                         ('calibration','import',slug), ('cover','record',slug,'--by','leo','--version','B')]:
                self.call(*args, code=2)
            self.assertEqual(before, [(p.stat().st_mtime_ns, p.read_bytes()) for p in (sentinel, state)])
        for legacy in (store.LEGACY, store.SSD/'10-Projects/apps/studio-b'):
            with patch.dict(os.environ, FLYWHEEL_ROOT=str(legacy)):
                self.call('tick', code=2)
        self.assertFalse((self.root/'db.sqlite').exists())
        self.assertEqual((self.fake.tokens, self.fake.writes), (0, []))
