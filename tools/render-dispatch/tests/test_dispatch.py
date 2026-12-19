import argparse
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import dispatch as d
import render_preflight as inputs
from transports import HOST, ROOT, MockTransport, digest


def parity():
    return {'schema': 'raychui.infra.windows_parity.v1', 'machine_name': HOST, 'transport': 'mock',
            'benchmark_passed': True, 'benchmark_ssim_min': .97, 'data_root': ROOT,
            'font_hashes': {key: 'a' * 64 for key in d.FONTS}, 'browser_version': '158.0.8127.2-remotion-v3',
            'browser_executable': r'D:\tools\158.0.8127.2-remotion-v3\chrome.exe',
            'expires_at_bj': d.bj(time.time() + 86400)}


class DispatchCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix='smoke-dispatch-', dir=d.work_root())
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.parity = self.root / 'parity.json'
        self.args = argparse.Namespace(host='auto', parity_file=self.parity)
        self.fence = d.Fence(self.root)
        self.q = Mock()
        self.q.poll.return_value = None
        self.tr = MockTransport(self.root / 'remote')
        self.tr.bind('job')


class OfflineTests(DispatchCase):
    def test_worktree_default_order_and_explicit_priority(self):
        tree, main = self.root/'tree', self.root/'main'
        tree.mkdir()
        (tree/'.git').touch()
        (main/inputs.DEFAULT).mkdir(parents=True)
        git = subprocess.CompletedProcess([], 0, stdout=str(main/'.git')+'\n')
        with patch.dict(os.environ, RAYCHUI_MEDIA_ROOT='', RAYCHUI_MEDIA_DEFAULT=''), \
             patch.object(subprocess, 'run', return_value=git) as resolve:
            self.assertEqual(inputs.media_path(tree), main/inputs.DEFAULT)
            self.assertIn('--git-common-dir', resolve.call_args.args[0])
            with patch.object(Path, 'is_mount', return_value=False):
                self.assertEqual(inputs.media_path(tree), tree/inputs.DEFAULT)
            (tree/inputs.DEFAULT).mkdir(parents=True)
            self.assertEqual(inputs.media_path(tree), tree/inputs.DEFAULT)
            os.environ['RAYCHUI_MEDIA_ROOT'] = str(self.root/'missing')
            self.assertEqual(inputs.media_path(tree), self.root/'missing')

    def test_real_route_dimensions_are_not_assets(self):
        route = d.load(inputs.CHANNEL/'checks/tests/fixtures/ep02-v4/route.json')
        for frame in (route['frame'], route['front']['frame']):
            self.assertEqual(frame, {'width': 1920, 'height': 1080})
        # 空素材根：只应报真实引用，不能把两个尺寸对象列成缺失文件。
        refs = [a['src'] for a in [*route['audio'], *route['sfx'], *route['zig']['source']['items'].values()]]
        for b in route['front']['buttons']['items']:
            refs.extend([b['off'], b['on'], b['burst']['src']])
        for name in refs:
            (self.root/name).parent.mkdir(parents=True, exist_ok=True)
        check = inputs.Inputs(self.root)
        check.references(route, self.root, 'route.json')
        self.assertEqual(set(check.problems), {str(self.root/name) for name in refs})

    def test_item_names_are_not_asset_fields(self):
        items = {k: {'src': 'pen.png'} for k in ('frame', 'src', 'on', 'off', 'audio', 'sfx')}
        (self.root/'pen.png').touch()
        check = inputs.Inputs(self.root)
        check.references({'zig': {'source': {'items': items}}}, self.root, 'route.json')
        self.assertEqual(check.problems, {})
        items['src']['src'] = '../outside.png'
        check.references({'zig': {'source': {'items': items}}}, self.root, 'route.json')
        self.assertIn('越界', check.problems['route.json.zig.source.items.src.src: ../outside.png'])

    def test_bad_inputs_before_slot_and_fence(self):
        data = self.root/'data'
        data.mkdir()
        assets = self.root/'assets'
        assets.symlink_to(self.root/'missing')
        cmd = ['render-dispatch','render','--job-id','no-slot','--data',str(data),'--assets',str(assets),
               '--audio',str(data/'master.wav'),'--out',str(self.root/'out.mp4')]
        with patch.dict(os.environ, RAYCHUI_TMP=str(self.root), RAYCHUI_MEDIA_ROOT=str(self.root)), \
             patch.object(sys, 'argv', cmd), patch.object(d, 'slot') as slot, self.assertRaises(inputs.RenderInputError) as err:
            d.main()
        self.assertIn(str(data/'master.wav'), err.exception.details['missing_files'])
        self.assertIn('symlink', err.exception.details['problems'][str(assets)])
        self.assertFalse((self.root/'render-dispatch/no-slot').exists())
        slot.assert_not_called()

    def test_missing_runtime_tools(self):
        for command in ('node', 'ffmpeg', 'ffprobe'):
            with self.subTest(command=command), patch.object(shutil, 'which', side_effect=lambda name: name != command), \
                 self.assertRaises(inputs.RenderInputError) as err:
                inputs.check_stage(self.root, self.root)
            self.assertIn(command, err.exception.details['missing_files'])

    def fallback(self, code):
        def mac(args, fence, tr, ready, queue):
            self.assertIsNone(tr)
            self.assertEqual(fence.data['state'], 'local')
            return fence.data['fallback_reason']['code']
        with patch.object(d, 'produce', side_effect=mac) as renderer:
            self.assertEqual(d.render(self.args, self.fence, self.q), code)
            renderer.assert_called_once()

    def test_invalid_parity_never_contacts_remote(self):
        with patch.object(MockTransport, 'probe', side_effect=AssertionError):
            self.fallback('invalid_parity')
            for changes in [{'expires_at_bj': d.bj(time.time() - 10)}, {'benchmark_ssim_min': .96999},
                            {'benchmark_passed': 1}, {'machine_name': 'other'}, {'font_hashes': {'a.ttf': 'a' * 64}},
                            {'font_hashes': dict.fromkeys(d.FONTS, 'x' * 64)}, {'data_root': 'C:\\temp'}]:
                with self.subTest(changes=changes):
                    d.save(self.parity, {**parity(), **changes})
                    self.fallback('invalid_parity')

    def test_timeout_and_unhealthy_before_dispatch(self):
        d.save(self.parity, parity())
        self.assertTrue(d.health(self.parity)[0]['windows_ready'])
        for exc in [subprocess.TimeoutExpired('secret', 9), ConnectionError('offline')]:
            with patch.object(MockTransport, 'probe', side_effect=exc):
                start = time.monotonic()
                self.fallback('windows_offline')
                self.assertLess(time.monotonic() - start, 10)
        for key, value in [('node', 23), ('browser', False), ('writable', False), ('free_bytes', (20 << 30) - 1), ('clock_ms', 0)]:
            with patch.object(MockTransport, 'probe', return_value={**self.tr.probe({}), key: value}):
                self.fallback('unhealthy')

    def test_partial_upload_resumes_by_content(self):
        package = self.root / 'package'
        package.mkdir()
        for name in ('a', 'b'):
            (package / name).write_text(name)
        (package / 'manifest.sha256').write_text(''.join(f'{digest(package / name)}  {name}\n' for name in ('a', 'b')))
        copy = shutil.copyfile
        def drop(src, dst):
            if src.name == 'b':
                dst.write_text('partial')
                raise ConnectionError()
            return copy(src, dst)
        with patch.object(shutil, 'copyfile', side_effect=drop), self.assertRaises(ConnectionError):
            self.tr.push(package)
        self.assertFalse((self.tr.dir / 'b').exists())
        self.assertEqual(self.tr.push(package), ['b'])
        self.assertEqual(self.tr.push(package), [])
        (self.tr.dir / 'a').write_text('!')
        self.assertEqual(self.tr.push(package), ['a'])

    def test_heartbeat_loss_waits_for_receipt_or_safe_expiry_before_local(self):
        d.save(self.parity, parity())
        for ack in (True, False):
            with self.subTest(ack=ack):
                fence = self.fence
                old = {}
                def render(args, f, tr, ready, queue):
                    if tr:
                        tr.bind('job')
                        f.grant(tr, 0)
                        old.update(f.data)
                        tr.status = Mock(return_value={**old, 'state': 'stopped', 'epoch': old['epoch'] - 1})
                        try:
                            d.monitor(f, tr, {'segments': [[0, 29]]}, Mock(), queue)
                        except TimeoutError:
                            if ack:
                                tr.status.return_value = {**old, 'state': 'stopped'}
                            else:
                                tr.status.side_effect = ConnectionError('lost')
                            raise
                    self.assertEqual(f.data['epoch'], old['epoch'] + 1)
                    self.assertFalse(f.matches(old))
                    self.assertEqual(f.data['proof'], 'stop_ack' if ack else 'lease_expired')
                    self.assertEqual(f.data['host'], 'mac')
                    if not ack:
                        self.assertGreaterEqual(time.time(), d.safe_after(old))
                with patch.object(d, 'HEARTBEAT_TIMEOUT', -1), patch.object(d, 'LEASE', .08), patch.object(d, 'SAFETY', .04), \
                     patch.object(d, 'produce', side_effect=render), patch.object(d, 'health', return_value=({'fallback_reason': None, 'transport': 'mock'}, self.tr)):
                    d.render(self.args, fence, self.q)
                self.assertEqual(d.load(self.tr.dir / 'CANCEL'), old['token'])

    def test_cancel_and_lost_grant_are_fenced(self):
        f = self.fence
        f.begin()
        f.write('preparing', transport='mock')
        with patch.object(self.tr, 'control', side_effect=ConnectionError), self.assertRaises(ConnectionError):
            f.grant(self.tr, 0)
        self.assertGreater(d.safe_after(d.load(f.path)), time.time())
        with patch.object(d, 'MockTransport', return_value=self.tr):
            f.cancel()
        self.assertTrue(d.load(f.path)['cancelled'])
        self.assertEqual(d.load(self.tr.dir / 'CANCEL'), f.data['token'])
        with self.assertRaises(d.Cancelled):
            f.grant(self.tr, 1)

    def test_dispatcher_crash_keeps_queue_guard_until_safe(self):
        f = self.fence
        f.begin()
        f.grant(self.tr, 0)
        with patch.object(d.sys, 'stdin', io.StringIO('')), patch.object(d.sys, 'stdout', io.StringIO()) as out, \
             patch.object(d.time, 'sleep') as wait:
            d.guard(f.path)
            self.assertEqual(out.getvalue(), 'failed 1\n')
            self.assertGreater(wait.call_args.args[0], d.LEASE + d.SAFETY - 1)


class RenderTests(DispatchCase):
    def test_default_remotion_cache_is_checked_without_download(self):
        # 复用锁定包，但隔离查找起点和浏览器缓存；不用开发机现有的内核。
        modules = self.root/'node_modules'
        modules.mkdir()
        (self.root/'package.json').write_text('{}')
        for name in ('tsx', 'remotion', '@remotion', 'react', 'react-dom', 'zod'):
            (modules/name).symlink_to(d.STAGE/'node_modules'/name)
        (self.root/'scripts').symlink_to(d.STAGE/'scripts')
        with patch.dict(os.environ):
            for key in ('REMOTION_BROWSER_EXECUTABLE', 'RAYCHUI_RAF_BROWSER', 'RAYCHUI_RENDER_CHROME_MODE'):
                os.environ.pop(key, None)
            with self.assertRaises(inputs.RenderInputError) as err:
                inputs.check_stage(self.root, self.root)
            self.assertIn('REMOTION_BROWSER_EXECUTABLE', err.exception.details['missing_files'])
            self.assertFalse((modules/'.remotion').exists())
            script = '''const {getRevisionInfo} = require('./node_modules/@remotion/renderer/dist/browser/BrowserFetcher.js');
                console.log(getRevisionInfo({chromeMode:'headless-shell',version:null}).executablePath)'''
            browser = Path(subprocess.check_output(['node', '-e', script], cwd=self.root, text=True).strip())
            self.assertTrue(browser.is_relative_to(modules/'.remotion'))
            browser.parent.mkdir(parents=True)
            (browser.parents[2]/'VERSION').touch()
            browser.touch()
            with self.assertRaises(inputs.RenderInputError) as err:
                inputs.check_stage(self.root, self.root)
            self.assertIn(str(browser), err.exception.details['missing_files'])
            browser.chmod(0o755)
            inputs.check_stage(self.root, self.root)

    def test_external_channel_studio_init_and_frame_zero(self):
        from channel_config import legacy
        config = legacy()
        config['runtime'].update(flywheel_root='wheel', tmp=str(self.root))
        config['paths'].update(episodes_dir='episodes', media_root=str(inputs.media_path()))
        config['schedule']['publish_hhmm'] = '21:15'
        config['episodes']['protected_episodes'] = [dict(episode=29, slug='ep29-old', aliases=[], video_id='fake')]
        channel = self.root / 'channel.json'
        channel.write_text(json.dumps(config))
        env = dict(os.environ, YT_CHANNEL_CONFIG=str(channel), TZ='America/Los_Angeles')
        for name in ('FLYWHEEL_ROOT', 'STUDIO_B_ROOT', 'STUDIO_B_TREES', 'RAYCHUI_MEDIA_ROOT'):
            env.pop(name, None)
        slug = 'ep21-demo'
        data = self.root / 'episodes' / slug / 'data'
        data.mkdir(parents=True)
        self.assertFalse((data.parent / '.git').exists())
        for name in ('layout.json', 'words.json', 'route.json'):
            shutil.copyfile(d.STAGE / 'fixtures/v11' / name, data / name)
        def run(args, code=0):
            proc = subprocess.run(args, env=env, text=True, capture_output=True, timeout=180)
            self.assertEqual(proc.returncode, code, (proc.stdout, proc.stderr))
            return proc.stdout
        init = [d.TOOLS / 'studio-b/bin/studio-b', 'init', slug, '--manual', '--topic', 'Test', '--category', 'tool']
        run([*init[:2], 'ep29-other', *init[3:]], 2)
        run(init)
        brief = json.loads((self.root / 'wheel/studio-b/runs' / slug / 'brief.json').read_text())
        self.assertTrue(brief['publish_slot'].endswith('T21:15:00+08:00'))
        run([sys.executable, '-B', '-c', 'import sys; sys.path.insert(0, sys.argv[1]); '
             'from flywheel_pkg.store import safe_path; safe_path(sys.argv[2])', d.TOOLS / 'flywheel', data])
        assets = inputs.media_path() / 'reference/v11/assets'
        result = json.loads(run([d.TOOLS / 'render-dispatch/render-dispatch', 'render', '--data', data,
                                 '--assets', assets, '--dry-run', '--json']))
        self.assertEqual((result['frame'], result['attempts_consumed']), (0, 0))
        self.assertGreater(result['bytes'], 0)
        self.assertFalse(list(self.root.rglob('*.mp4')))

    def test_flywheel_real_dry_run_v11(self):
        # 复用飞轮的双库、关口、领租追踪器；换回真实 Node、频道素材和 v11 输入。
        with patch.object(sys, 'path', [str(d.TOOLS/'flywheel/tests'), *sys.path]):
            from test_render import AT, HERE, SLUG, RenderTest
        media = inputs.media_path()
        case = RenderTest()
        self.addCleanup(case.doCleanups)
        case.setUp()
        case.setup_studio()
        (case.root/'node').unlink()
        os.environ['RAYCHUI_MEDIA_ROOT'] = str(media)
        for name in ('layout.json', 'words.json', 'route.json'):
            shutil.copyfile(d.STAGE/'fixtures/v11'/name, case.data/name)
        case.assets.rmdir()
        case.assets.symlink_to(media/'reference/v11/assets')
        cmd = [HERE/'flywheel', 'render', SLUG, '--host', 'mac', '--dry-run', '--json', '--now', AT.isoformat()]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
        self.assertEqual(proc.returncode, 0, (proc.stdout, proc.stderr))
        report = json.loads(proc.stdout)
        self.assertEqual((report['dry_run'], report['frame'], report['attempts_consumed']), (True, 0, 0))
        self.assertEqual((report['width'], report['height']), (1280, 720))
        self.assertGreater(report['bytes'], 0)
        self.assertGreater(report['elapsed_ms'], 0)
        self.assertEqual((report['stage_dir'], report['media_root']), (str(d.STAGE), str(media)))
        case.assert_unclaimed()
        self.assertEqual(case.call('next')['actions'][0]['gate'], 'full_render')
        self.assertFalse(list(case.root.glob('render-smoke-*')))
        self.assertFalse(list(case.root.rglob('*.mp4')))

    def test_video_job_and_preflight_share_asset_boundary(self):
        media = inputs.media_path()
        data = self.root/'data'
        data.mkdir()
        (data/'layout.json').write_text('{}')
        (data/'words.json').write_text('{}')
        assets = data/'assets'
        real = self.root/'pictures'
        (real/'buttons').mkdir(parents=True)
        assets.symlink_to('../pictures')
        public = self.root/'episode'
        public.symlink_to(assets)  # render-episode.ts 的 public/episode → data/assets
        image = real/'buttons/like.png'
        shutil.copyfile(media/'outro/buttons/v1-like-0.png', image)
        (real/'buttons/link.png').symlink_to(image)
        (real/'alias').symlink_to(image.parent)
        cases = {'buttons/like.png': True, 'buttons/link.png': False, 'alias/like.png': False,
                 '../pictures/buttons/like.png': False, 'buttons/missing.png': False}
        # 同一批路径直接跑实际打包函数，不复制一份 TypeScript 判定逻辑。
        script = '''
          import {copyPicture} from './scripts/lib/video-job.ts';
          const [root, dest, ...names] = process.argv.slice(1);
          console.log(JSON.stringify(names.map(name => {
            try { copyPicture(root, name, dest); return true; } catch { return false; }
          })));
        '''
        copied = json.loads(subprocess.check_output(['node', '--import', 'tsx', '--input-type=module', '-e', script,
                                                     public, self.root/'out.png', *cases], cwd=d.STAGE))
        self.assertEqual(copied, list(cases.values()))
        for name, allowed in zip(cases, copied):
            with self.subTest(name=name):
                route = {'front': {'buttons': {'items': [{'off': name, 'on': 'buttons/like.png'}]}}}
                (data/'route.json').write_text(json.dumps(route))
                if allowed:
                    self.assertEqual(inputs.preflight(data, assets, media_root=media), media)
                else:
                    with self.assertRaises(inputs.RenderInputError):
                        inputs.preflight(data, assets, media_root=media)

    def test_dual_directory_real_v11_and_resume(self):
        media = Path(os.getenv('RAYCHUI_MEDIA_ROOT', '/Volumes/MySSD/10-Projects/apps/YT-studio/YT-studio/samples/raychui/channel-media'))
        d.save(self.parity, parity())
        out = self.root / 'final.mp4'
        env = {**os.environ, 'RAYCHUI_MEDIA_ROOT': str(media), 'RAYCHUI_TMP': str(self.root), 'TMPDIR': str(self.root),
               'RAYCHUI_RENDER_SEGMENT_FRAMES': '60'}
        cmd = [d.TOOLS / 'render-dispatch/render-dispatch', 'render', '--data', d.STAGE / 'fixtures/v11',
               '--assets', media / 'reference/v11/assets', '--out', out, '--parity-file', self.parity, '--json',
               '--job-id', 'smoke-local', '--frames', '0-179']
        remote = self.root / 'render-dispatch-mock/smoke-local'
        for attempt in range(2):
            result = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=180)
            self.assertEqual(result.returncode, 0, result.stderr)
            report = json.loads(result.stdout)
            self.assertIsNone(report['fallback_reason'], report)
            receipt = d.load(self.root / 'finish-receipt.json')
            self.assertEqual((receipt['width'], receipt['height'], receipt['fps'], receipt['frames']), (1280, 720, 60, 180))
            self.assertTrue(receipt['audio'])
            self.assertEqual(digest(out), receipt['sha256'])
            self.assertFalse(list(remote.rglob('*.wav')))
            self.assertFalse(list(remote.rglob('*.mp3')))
            self.assertFalse(any(p.is_symlink() for p in remote.rglob('*')))
            first, middle, last = (remote / f'seg-{n}-{n+59}.mp4' for n in (0, 60, 120))
            if attempt == 0:
                saved = first.stat().st_mtime_ns
                middle.unlink()
                last.write_bytes(b'corrupt')
            else:
                self.assertEqual(first.stat().st_mtime_ns, saved)
                self.assertEqual(digest(middle), receipt['parts'][1]['sha256'])
                self.assertEqual(digest(last), receipt['parts'][2]['sha256'])
        streams = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-show_streams', '-of', 'json', out]))['streams']
        self.assertEqual([s['codec_name'] for s in streams], ['h264', 'aac'])
        self.assertEqual((streams[0]['nb_frames'], streams[0]['r_frame_rate']), ('180', '60/1'))
        # A one-segment grant is not permission to start the next one.
        middle.unlink()
        ready = d.load(remote / 'READY')
        d.save(remote / 'READY', {**ready, 'lease_expires_at': d.bj(time.time() + 2), 'segment': 0})
        stopped = subprocess.run(['node', remote / 'remote-agent.ts', remote, ready['token']], env={**env, 'NODE_PATH': str(d.STAGE / 'node_modules')}, timeout=10)
        self.assertNotEqual(stopped.returncode, 0)
        self.assertEqual(d.load(remote / 'status.json')['state'], 'stopped')
        self.assertFalse(middle.exists())


if __name__ == '__main__':
    unittest.main()
