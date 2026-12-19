from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

TOOLS = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(TOOLS / 'channel'))
from channel_config import legacy


class PinsTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory(dir=os.getenv('RAYCHUI_TMP') or '/Volumes/MySSD/80-Runtime/tmp')))
        self.path = self.root / 'channel.json'
        self.env = dict(os.environ, YT_CHANNEL_CONFIG=str(self.path), TZ='America/Los_Angeles')
        self.env.pop('FLYWHEEL_ROOT', None)
        self.config = legacy()
        self.config['runtime']['flywheel_root'] = 'wheel'
        self.config['youtube']['secret_dir'] = 'fake-secrets'
        self.config['schedule'].update(publish_hhmm='20:30', veto_deadline_hhmm='10:00')
        self.config['episodes']['min_managed_episode'] = 21
        self.path.write_text(json.dumps(self.config))
        self.db = self.root / 'wheel/db.sqlite'

    def call(self, *args, code=0):
        proc = subprocess.run([TOOLS / 'flywheel/flywheel', *args, '--json'], env=self.env, text=True, capture_output=True)
        self.assertEqual(proc.returncode, code, (proc.stdout, proc.stderr))
        return json.loads(proc.stdout)

    def test_invalid_no_database(self):
        self.path.write_text('{')
        self.assertEqual(self.call('status', code=2)['error_code'], 'E_CHANNEL_CONFIG_INVALID')
        self.assertFalse(self.db.exists())

    def test_new_channel_first_episode_and_readonly_preview(self):
        self.config['episodes']['min_managed_episode'] = 1
        self.path.write_text(json.dumps(self.config))
        self.call('tick', '--dry-run')
        self.assertFalse(self.db.exists())
        self.call('candidate', 'add', '--day', '2026-12-18', '--card', 'A1', '--source-key', 'demo', '--title', 'Test',
                  '--pushed-at', '2026-12-18T09:00:00+08:00')
        self.assertEqual(self.call('tick', '--now', '2026-12-18T10:01:00+08:00')['opened']['slug'], 'ep01-test')

    def test_first_accept_returns_its_own_receipt(self):
        sha = hashlib.sha256(self.path.read_bytes()).hexdigest()
        result = self.call('channel-config', 'accept', '--by', 'Leo', '--item', '9', '--sha', sha)
        self.assertEqual((result['id'], result['item'], result['config_sha256']), (1, 9, sha))

    def test_pin_and_accept(self):
        self.env['YT_CHANNEL_CONFIG'] = 'invalid'
        result = self.call('--channel-config', self.path, 'status')
        self.assertEqual(result['config']['publish_hhmm'], '20:30')
        self.env['YT_CHANNEL_CONFIG'] = str(self.path)
        with closing(sqlite3.connect(self.db)) as db:
            settings = dict(db.execute('SELECT key,value FROM config'))
            self.assertEqual(settings['pinned_channel_config_sha256'], hashlib.sha256(self.path.read_bytes()).hexdigest())
            self.assertEqual(settings['pinned_channel_id'], self.config['youtube']['channel_id'])
            self.assertEqual(len(json.loads(settings['pinned_protected_episodes'])), 3)
        for key, value in [('channel_id', 'UCnew'), ('handle', '@new'), ('forbidden_titles', [])]:
            modified = dict(self.config, youtube=dict(self.config['youtube'], **{key: value}))
            self.path.write_text(json.dumps(modified))
            self.assertEqual(self.call('status', code=18)['error_code'], 'E_WRONG_CHANNEL_LOCK')
        self.config['episodes']['protected_episodes'].pop()
        self.path.write_text(json.dumps(self.config))
        self.assertEqual(self.call('tick', code=19)['error_code'], 'E_PROTECTED_EPISODE')
        gateway = subprocess.run([sys.executable, '-B', '-c',
            'import guard; guard.assert_writable("ep16-new")'], cwd=TOOLS / 'youtube-upload', env=self.env,
            text=True, capture_output=True)
        self.assertNotEqual(gateway.returncode, 0)
        self.assertIn('E_PROTECTED_EPISODE', gateway.stderr)
        cmd = ['channel-config', 'accept', '--by', 'Leo', '--item', '123', '--note', 'test', '--sha']
        self.call(*cmd, '0' * 64, code=2)
        self.call('status', code=19)
        sha = hashlib.sha256(self.path.read_bytes()).hexdigest()
        receipt = self.call(*cmd, sha)
        self.assertEqual(receipt['config_sha256'], sha)
        self.assertTrue(receipt['accepted_at_bj'].endswith('+08:00'))
        self.call('status')
        with closing(sqlite3.connect(self.db)) as db:
            row, = db.execute('SELECT accepted_by,item,note FROM channel_config_acceptances')
            self.assertEqual(row, ('Leo', 123, 'test'))
            for sql in ('DELETE FROM channel_config_acceptances', "UPDATE channel_config_acceptances SET item=2",
                        'INSERT OR REPLACE INTO channel_config_acceptances SELECT * FROM channel_config_acceptances'):
                with self.assertRaises(sqlite3.IntegrityError):
                    db.execute(sql)

    def test_ratchet_aliases_and_custom_minimum(self):
        self.call('candidate', 'add', '--day', '2026-12-18', '--card', 'A1', '--source-key', 'demo', '--title', 'Test',
                  '--pushed-at', '2026-12-18T09:00:00+08:00')
        self.assertEqual(self.call('tick', '--now', '2026-12-18T10:01:00+08:00')['opened']['slug'], 'ep21-test')
        aliases = self.config['episodes']['protected_episodes'][0]['aliases']
        aliases.append('another-alias')
        self.path.write_text(json.dumps(self.config))
        self.call('status')
        aliases.pop()
        self.path.write_text(json.dumps(self.config))
        self.call('next', code=19)
