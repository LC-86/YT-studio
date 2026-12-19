import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from channel_config import HERE, REPO, legacy, load_channel, resolve


class ChannelTest(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ, TZ='America/Los_Angeles'))
        for key in ('YT_CHANNEL_CONFIG', 'RAYCHUI_MEDIA_ROOT', 'FLYWHEEL_ROOT', 'YOUTUBE_SECRET_DIR'):
            os.environ.pop(key, None)
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory(dir=os.getenv('RAYCHUI_TMP') or '/Volumes/MySSD/80-Runtime/tmp')))
        self.path = self.root / 'channel.json'
        self.data = legacy()
        self.data['id'] = 'demo'
        self.data['youtube'].update(channel_id='UCdemo', title='Demo', handle='@demo', secret_dir='secrets')
        self.data['runtime'].update(flywheel_root='wheel', tmp='tmp')
        self.data['paths'].update(episodes_dir='content/episodes', media_root='media')
        self.data['episodes']['protected_episodes'] = [dict(episode=25, slug='ep25-demo', aliases=['old-demo'], video_id='abcXYZ01234')]
        self.path.write_text(json.dumps(self.data))

    def cli(self, *args, code=0):
        result = subprocess.run([HERE / 'channel', *args, '--json'], cwd=REPO, capture_output=True, text=True)
        self.assertEqual(result.returncode, code, result.stderr)
        return result

    def test_legacy(self):
        result = self.cli('show')
        self.assertEqual(len(result.stderr.splitlines()), 1)
        self.assertIn('弃用', result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data, legacy())
        self.assertEqual(data['youtube']['handle'], '@raychuiai')
        self.assertEqual([r['episode'] for r in data['episodes']['protected_episodes']], [14, 15, 16])
        self.assertEqual(data['runtime']['flywheel_root'], '/Volumes/MySSD/80-Runtime/flywheel')
        self.assertEqual(data['paths']['episodes_dir'], str(REPO / 'channels/raychui/episodes'))

    def test_config_precedence_and_node(self):
        os.environ['YT_CHANNEL_CONFIG'] = str(self.path)
        data = json.loads(self.cli('show').stdout)
        self.assertEqual(data, load_channel())
        self.assertEqual(data['paths']['episodes_dir'], str(self.root / 'content/episodes'))
        self.assertEqual(data['paths']['theme_dir'], self.data['paths']['theme_dir'])
        self.assertEqual(data['runtime']['flywheel_root'], str(self.root / 'wheel'))
        self.assertEqual(data['youtube']['secret_dir'], str(self.root / 'secrets'))
        alternate = self.root / 'alternate.json'
        alternate.write_text(json.dumps(dict(self.data, id='alternate')))
        os.environ['RAYCHUI_MEDIA_ROOT'] = str(self.root / 'override')
        cli = self.cli('show', '--channel-config', alternate)
        self.assertEqual(cli.stderr, '')
        output = json.loads(cli.stdout)
        self.assertEqual(output['id'], 'alternate')
        self.assertEqual(output['paths']['media_root'], str(self.root / 'override'))
        node = subprocess.check_output(['node', '--input-type=module', '-e',
            "import {loadChannel} from './channel_config.mjs'; console.log(JSON.stringify(loadChannel(process.argv[1])))",
            alternate], cwd=HERE)
        self.assertEqual(output, json.loads(node))
        self.assertEqual(json.loads(self.cli('validate', alternate).stdout)['config_sha256'], resolve(alternate).sha256)

    def test_content_repo_v1_aliases_and_no_duplicate_id(self):
        self.data['tool']['contract'] = 1
        self.data['engine'].update(stage='handbook-onetake', checks_profile='raychui.v1')
        self.data['workflow']['review'].update(mode='item-reply', single_confirmation_schedules=True)
        row = self.data['episodes']['protected_episodes'][0]
        row['videoId'] = row.pop('video_id')
        self.path.write_text(json.dumps(self.data))
        selected = resolve(self.path)
        self.assertEqual(selected.protected[0]['video_id'], row['videoId'])
        self.assertTrue(selected.checks.is_file())
        row['video_id'] = 'another'
        self.path.write_text(json.dumps(self.data))
        self.cli('validate', self.path, code=2)

    def test_reject_invalid_without_fallback(self):
        for raw in ('{', '[]', '{"id":1,"id":2}', json.dumps(dict(self.data, schema='future')),
                    json.dumps(dict(self.data, schedule=dict(self.data['schedule'], publish_hhmm='25:00'))),
                    json.dumps(dict(self.data, youtube=dict(self.data['youtube'], handle=''))),
                    json.dumps(dict(self.data, episodes=dict(self.data['episodes'], min_managed_episode=True)))):
            self.path.write_text(raw)
            result = self.cli('validate', self.path, code=2)
            self.assertIn('E_CHANNEL_CONFIG_INVALID', result.stderr)
            self.assertNotIn('Traceback', result.stderr)
        os.environ['YT_CHANNEL_CONFIG'] = str(self.root / 'missing')
        self.assertIn('E_CHANNEL_CONFIG_INVALID', self.cli('show', code=2).stderr)

    def test_upload_gate_changes_channel_and_protected_episodes(self):
        os.environ['YT_CHANNEL_CONFIG'] = str(self.path)
        code = '''
import guard, repackage, upload
assert guard.LOCK['channelId'] == 'UCdemo'
assert guard.POSTPUBLISH_COMMENTS.name == 'postpublish_comments.json'
assert upload.secret_dir().name == 'secrets'
assert repackage.media_root().name == 'media'
guard.assert_handle('@demo')
guard.assert_writable('ep14-anything')
for ref in ('ep025-renamed', 'old-demo', 'abcXYZ01234'):
    try: guard.assert_writable(ref)
    except guard.ProtectedEpisode: pass
    else: raise AssertionError(ref)
try: guard.assert_handle('@raychuiai')
except guard.WrongChannel: pass
else: raise AssertionError('wrong channel')
'''
        subprocess.run([sys.executable, '-B', '-c', code], cwd=HERE.parent / 'youtube-upload', check=True)

    def test_external_directory_and_links(self):
        c = resolve(self.path)
        tree, data = c.episode_paths(self.root / 'trees', 'ep20-demo')
        self.assertEqual(data, self.root / 'content/episodes/ep20-demo/data')
        tree.mkdir(parents=True)
        data.symlink_to(self.root)
        for slug in ('ep20-demo', 'ep25-renamed', '../escape', '..'):
            with self.assertRaises(ValueError):
                c.episode_paths(self.root, slug)
