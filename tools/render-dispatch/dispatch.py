"""One queue ticket covers export, remote leases, fencing, local retry and mux."""
from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import re
import secrets
import shlex
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time

from render_preflight import CONFIG, DISK, STAGE, RenderError, preflight, summary
from transports import HOST, ROOT, MockTransport, OpenSSHTransport, TaildropTransport

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS / 'workdir'))
from workroot import work_root

PARITY = CONFIG.root / 'infra/windows-parity.json'
FONTS = {'Anton-Regular.ttf', 'Caveat-Bold.ttf', 'Caveat-SemiBold.ttf', 'Kalam-Bold.ttf', 'PermanentMarker-Regular.ttf'}
BJ = dt.timezone(dt.timedelta(hours=8))
LEASE, HEARTBEAT_TIMEOUT, SAFETY = 60, 32, 10
ACTIVE = {'leased', 'cancelling'}


def bj(seconds=None):
    return dt.datetime.fromtimestamp(time.time() if seconds is None else seconds, BJ).isoformat(timespec='milliseconds')


def timestamp(value):
    t = dt.datetime.fromisoformat(value)
    if t.tzinfo != BJ:
        raise ValueError('时间缺少 +08:00')
    return t.timestamp()


def validate(p):
    if not isinstance(p, dict) or p.get('schema') != 'raychui.infra.windows_parity.v1':
        raise ValueError('schema')
    if p.get('machine_name') != HOST or p.get('data_root') != ROOT:
        raise ValueError('machine_name/data_root')
    if timestamp(p['expires_at_bj']) <= time.time():
        raise ValueError('expired')
    score = p['benchmark_ssim_min']
    if p.get('benchmark_passed') is not True or type(score) not in (float, int) or not .97 <= score <= 1:
        raise ValueError('benchmark_ssim_min')
    fonts = p.get('font_hashes')
    if not isinstance(fonts, dict) or fonts.keys() != FONTS or not all(re.fullmatch('[0-9a-fA-F]{64}', v) for v in fonts.values()):
        raise ValueError('font_hashes')
    if not isinstance(p['browser_executable'], str) or not p['browser_version'] or p['browser_version'] not in p['browser_executable'].split('\\'):
        raise ValueError('browser_version')
    if p['transport'] not in ('openssh', 'taildrop', 'mock'):
        raise ValueError('transport')


def reason(code, exc):
    # TimeoutExpired includes the encoded SSH command. Do not put that or auth material in receipts.
    text = f'timeout after {exc.timeout}s' if isinstance(exc, subprocess.TimeoutExpired) else str(exc)
    return {'code': code, 'detail': summary(text)}


def health(file, transport=None):
    phase = 'invalid_parity'
    try:
        p = json.loads(file.read_text())
        validate(p)
        if transport is None:
            if p['transport'] == 'mock':
                transport = MockTransport(work_root() / 'render-dispatch-mock')
            else:
                transport = (TaildropTransport if p['transport'] == 'taildrop' else OpenSSHTransport)()
        phase = 'windows_offline'
        start = time.time()
        probe = transport.probe(p)
        phase = 'unhealthy'
        if probe['machine_name'] != HOST or probe['node'] != 24 or not probe['browser'] or not probe['writable'] or probe['free_bytes'] < 20 << 30:
            raise ValueError(f'远端环境不符: {probe}')
        clock = probe.pop('clock_ms') / 1000
        if not math.isfinite(clock) or not start - 2 <= clock <= time.time() + 2:
            raise ValueError('远端时钟偏差过大，无法安全授予租约')
        if not isinstance(transport, MockTransport):
            version = json.loads((STAGE / 'package.json').read_text())['dependencies']['remotion']
            if probe['remotion'] != version or not probe['renderer']:
                raise ValueError('Remotion 版本不符')
        return {'windows_ready': True, 'fallback_reason': None, 'transport': p['transport'],
                'benchmark_ssim_min': p['benchmark_ssim_min'], 'browser_version': p['browser_version'], **probe}, transport
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as e:
        return {'windows_ready': False, 'fallback_reason': reason(phase, e)}, None


def save(path, obj):
    part = path.with_suffix(f'.{os.getpid()}.part')
    with part.open('w') as f:
        json.dump(obj, f, ensure_ascii=False)
        f.flush()
        os.fsync(f.fileno())
    part.replace(path)


def load(path):
    return json.loads(path.read_text()) if path.exists() else {}


def safe_after(fence):
    if fence.get('state') in ACTIVE:
        return timestamp(fence['lease_expires_at_bj']) + SAFETY
    return 0


@contextlib.contextmanager
def slot(out, fence):
    # Force even a short remote smoke through the same lock. Nested stage holds inherit this ticket.
    tool = TOOLS / 'render-queue/render-queue'
    cmd = shlex.join([str(Path(sys.argv[0]).resolve()), *sys.argv[1:]])
    with subprocess.Popen([tool, 'hold', '--frames=1', '--label=dispatch', f'--out={out}', f'--cwd={Path.cwd()}', f'--cmd={cmd}'],
                          env={**os.environ, 'RENDER_QUEUE_HEAVY_FRAMES': '0'}, stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, text=True, start_new_session=True) as q:
        grant = q.stdout.readline().split()
        if len(grant) != 3 or grant[0] != 'GRANTED':
            raise RuntimeError('render-queue 未授予独占槽')
        os.environ['RENDER_QUEUE_TICKET'] = grant[1]
        # This process retains an fd on hold's stdin. Even a killed dispatcher cannot release the
        # global queue before its last durable lease drains. No standalone lock outside render-queue.
        with subprocess.Popen([sys.executable, '-B', __file__, '_guard', fence], stdin=subprocess.PIPE,
                              stdout=q.stdin, start_new_session=True, text=True) as guard:
            ok = False
            try:
                yield q
                ok = True
            finally:
                guard.communicate('done\n' if ok else 'failed 1\n')
                q.stdin.close()


def guard(path):
    verdict = sys.stdin.readline()
    wait = safe_after(load(path)) - time.time()
    if wait > 0:
        time.sleep(wait)
    print(verdict.strip() or 'failed 1', flush=True)


class Cancelled(Exception):
    pass


class Fence:
    def __init__(self, directory):
        self.dir = directory
        self.path = directory / 'remote_fence.json'
        self.job_id = directory.name
        self.data = load(self.path)

    @contextlib.contextmanager
    def locked(self):
        with (self.dir / 'fence.lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            self.data = load(self.path)
            yield

    def write(self, state, **fields):
        self.data.update(state=state, **fields)
        save(self.path, self.data)
        with (self.dir / 'events.jsonl').open('a') as f:
            print(json.dumps({**self.data, 'at_bj': bj()}, ensure_ascii=False), file=f)

    def begin(self):
        # Crash recovery: older attempts cannot be ignored just because their local parent died.
        wait = safe_after(self.data) - time.time()
        if wait > 0:
            time.sleep(wait)
        with self.locked():
            epoch = self.data.get('epoch', 1) + int(self.data.get('state') in ACTIVE)
            self.data = dict(job_id=self.job_id, token=secrets.token_hex(16), epoch=epoch,
                             host='mac', lease_expires_at_bj=bj(), transport=None)
            self.write('preparing')

    def check(self):
        self.data = load(self.path)
        if self.data.get('cancelled'):
            raise Cancelled('用户取消')

    def grant(self, transport, i):
        with self.locked():
            self.check()
            self.write('leased', host=HOST, segment=i, lease_expires_at_bj=bj(time.time() + LEASE))
            ready = {k: self.data[k] for k in ('job_id', 'epoch', 'token', 'segment')}
            ready['lease_expires_at'] = self.data['lease_expires_at_bj']
        # Persist BEFORE sending: even a lost acknowledgement must be treated as a live grant.
        transport.control('READY', ready)

    def matches(self, status):
        return all(status.get(k) == self.data[k] for k in ('job_id', 'epoch', 'token'))

    def stop(self, transport, why):
        with self.locked():
            if self.data['state'] not in ACTIVE:
                return
            self.write('cancelling', fallback_reason=why)
        deadline = safe_after(self.data)
        proof = 'lease_expired'
        try:
            transport.control('CANCEL', self.data['token'])
            while time.time() < deadline:
                receipt = transport.status()
                if self.matches(receipt) and receipt.get('state') in ('stopped', 'done'):
                    proof = 'stop_ack'
                    break
                time.sleep(1)
        except (OSError, ValueError, subprocess.SubprocessError):
            time.sleep(max(0, deadline - time.time()))
        with self.locked():
            self.write('fenced', proof=proof, epoch=self.data['epoch'] + 1)

    def cancel(self):
        with self.locked():
            if not self.data or self.data['state'] not in ('preparing', 'leased', 'cancelling'):
                raise ValueError('没有正在派发的远端任务')
            active = self.data['state'] in ACTIVE
            self.write('cancelling' if active else 'cancelled', cancelled=True)
            save(self.dir / 'CANCEL', self.data['token'])
        if active:
            tr = MockTransport(work_root() / 'render-dispatch-mock') if self.data['transport'] == 'mock' else OpenSSHTransport()
            tr.bind(self.job_id)
            tr.control('CANCEL', self.data['token'])


def monitor(fence, tr, job, proc, queue):
    last = time.monotonic()
    seen = None
    while True:
        fence.check()
        if queue.poll() is not None:
            raise Cancelled('丢失队列槽位')
        status = tr.status()
        if fence.matches(status):
            state, index = status['state'], status['segment']
            if not 0 <= time.time() - timestamp(status['heartbeat_bj']) + 2 <= HEARTBEAT_TIMEOUT + 2:
                raise TimeoutError('远端心跳时间异常或已超时')
            if state == 'done' and index == len(job['segments']):
                return
            if state == 'stopped':
                raise RuntimeError(status.get('error') or 'agent stopped')
            if seen != status['heartbeat_bj']:
                seen = status['heartbeat_bj']
                last = time.monotonic()
                remaining = timestamp(fence.data['lease_expires_at_bj']) - time.time()
                current = fence.data['segment']
                if index not in (current, current + 1) or remaining <= 0:
                    raise RuntimeError('段号或租约不符')
                if index != current or remaining < LEASE * .65:
                    fence.grant(tr, index)
        if time.monotonic() - last > HEARTBEAT_TIMEOUT:
            raise TimeoutError('远端心跳超时')
        if proc.poll() is not None:
            # Resolve the race between the final atomic status write and SSH exit.
            end = tr.status()
            if fence.matches(end) and end.get('state') == 'done' and end.get('segment') == len(job['segments']):
                return
            raise RuntimeError(f'agent exit {proc.returncode}: {end.get("error", "see agent.log")}')
        time.sleep(1)


def stage(script, *args):
    subprocess.run(['node', '--import', 'tsx', f'scripts/{script}.ts', *args], cwd=STAGE,
                   check=True, stdout=sys.stderr)


def smoke_frame(data, assets, media):
    """只走本机底座的画面段，不进整片队列、远端派发或母带合成。"""
    started = time.monotonic()
    result = dict(dry_run=True, frame=0, attempts_consumed=0, stage_dir=str(STAGE), media_root=str(media), host='mac')
    try:
        root = work_root().resolve()
        if DISK not in root.parents or not DISK.is_mount():
            raise ValueError('RAYCHUI_TMP 必须在已挂载的数据盘内')
        with tempfile.TemporaryDirectory(prefix='render-smoke-', dir=root) as tmp:
            out = Path(tmp) / 'job'
            env = dict(os.environ, TMPDIR=tmp, RAYCHUI_TMP=tmp, RAYCHUI_MEDIA_ROOT=str(media), TZ=CONFIG.data['schedule']['timezone'])
            env.pop('RENDER_QUEUE_TICKET', None)
            subprocess.run(['node', '--import', 'tsx', 'scripts/render.ts', '--video-only', '--frames', '0-0',
                            '--data', data, '--assets', assets, '--out', out, '--zig-cache', Path(tmp) / 'zig'],
                           cwd=STAGE, env=env, check=True, capture_output=True, text=True)
            frame = out / 'seg-0-0.mp4'
            probe = subprocess.run(['ffprobe', '-v', 'error', '-count_frames', '-select_streams', 'v:0',
                                    '-show_entries', 'stream=width,height,nb_read_frames', '-of', 'json', frame],
                                   env=env, check=True, capture_output=True, text=True)
            stream, = json.loads(probe.stdout)['streams']
            if stream['nb_read_frames'] != '1' or min(stream['width'], stream['height'], frame.stat().st_size) <= 0:
                raise ValueError('未产出有效的第 0 帧')
            result.update(width=stream['width'], height=stream['height'], bytes=frame.stat().st_size)
    except (OSError, ValueError, KeyError, RuntimeError, subprocess.CalledProcessError) as exc:
        stderr = summary(getattr(exc, 'stderr', '') or str(exc))
        raise RenderError(f'第 0 帧试渲失败：{stderr}', error_code='E_RENDER_DRY_RUN', stderr=stderr, **result) from None
    return dict(result, elapsed_ms=round((time.monotonic() - started) * 1000))


def produce(args, fence, tr, ready, queue):
    # Never reuse the Windows result directory for the Mac fallback.
    host = 'windows' if tr else 'mac'
    package = fence.dir / host
    master = fence.dir / f'{host}.wav'
    epoch = fence.data['epoch']
    options = ['--job-id', fence.job_id, '--epoch', str(epoch), '--out', package, '--data', args.data, '--assets', args.assets]
    if args.frames:
        options.extend(['--frames', args.frames])
    if args.zig_cache:
        options.extend(['--zig-cache', args.zig_cache])
    if not args.audio:
        options.extend(['--master-out', master])
    if package.exists():
        for item in package.iterdir():
            if not tr and item.is_file() and not item.is_symlink() and re.fullmatch(r'seg-\d+-\d+\.(mp4|json)', item.name):
                continue  # verifySegment will check the new fingerprint, epoch, machine, hash and PTS.
            if item.is_dir() and not item.is_symlink():
                shutil.rmtree(item)
            else:
                item.unlink()
    master.unlink(missing_ok=True)
    if tr:
        mock = isinstance(tr, MockTransport)
        stage('export-job', *options, '--platform', sys.platform if mock else 'win32',
              '--machine-name', socket.gethostname() if mock else HOST, '--browser-version', ready['browser_version'])
    else:
        stage('render', *options, '--video-only')
    job = load(package / 'job.json')
    if tr:
        tr.bind(fence.job_id)
        fence.check()
        tr.push(package)
        if queue.poll() is not None:
            raise Cancelled('丢失队列槽位')
        fence.grant(tr, 0)
        with (fence.dir / 'agent.log').open('ab') as log:
            proc = tr.start(fence.data['token'], log, STAGE)
            try:
                monitor(fence, tr, job, proc, queue)
            except BaseException as e:
                fence.stop(tr, reason('remote_failure', e))
                raise
            finally:
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
        for a, b in job['segments']:
            fence.check()
            stem = f'seg-{a}-{b}'
            tr.pull(package, stem + '.json')
            rec = load(package / (stem + '.json'))
            if any(rec[k] != job[k] for k in ('epoch', 'job_id', 'fingerprint', 'machine_name', 'platform')):
                raise ValueError('拒收旧 epoch 或异机段')
            tr.pull(package, stem + '.mp4', rec['sha256'])
    with fence.locked():
        fence.check()
        if fence.data['epoch'] != job['epoch']:
            raise ValueError('拒收旧 epoch')
        audio = args.audio or (master if master.exists() else None)
        stage('finish-job', '--job', package, '--out', args.out, '--epoch', str(epoch), *(['--audio', audio] if audio else []))
        fence.write('done', host=host)
    return dict(job_id=fence.job_id, host=host, epoch=epoch, frames=job['frames'], out=str(args.out),
                fallback_reason=fence.data.get('fallback_reason'))


def render(args, fence, queue):
    fence.begin()
    ready, tr = health(args.parity_file) if args.host != 'mac' else ({'fallback_reason': None}, None)
    why = ready['fallback_reason']
    if tr:
        with fence.locked():
            fence.check()
            fence.write('preparing', transport=ready['transport'])
        try:
            return produce(args, fence, tr, ready, queue)
        except BaseException as e:
            why = reason('remote_failure', e)
            fence.stop(tr, why)
            if not isinstance(e, Exception) or isinstance(e, Cancelled):
                raise
    with fence.locked():
        fence.check()
        if queue.poll() is not None:
            raise Cancelled('丢失队列槽位')
        fence.write('local', host='mac', fallback_reason=why)
    return produce(args, fence, None, ready, queue)


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest='action', required=True)
    h, r, c = [sub.add_parser(name) for name in ('health', 'render', 'cancel')]
    for p in (h, r, c):
        p.add_argument('--json', action='store_true')
    for p in (h, r):
        p.add_argument('--parity-file', type=Path, default=PARITY)
    c.add_argument('--job-id', required=True)
    r.add_argument('--job-id')
    for name in ('data', 'assets', 'audio'):
        r.add_argument('--' + name, type=lambda s: Path(s).absolute(), required=name != 'audio')
    r.add_argument('--out', type=lambda s: Path(s).resolve())
    r.add_argument('--dry-run', action='store_true', help='只在 Mac 试渲第 0 帧，不写正式输出')
    r.add_argument('--frames')
    r.add_argument('--zig-cache', type=lambda s: Path(s).absolute())
    r.add_argument('--host', choices=['mac', 'windows', 'auto'], default='auto')
    args = parser.parse_args()
    if args.action == 'health':
        result = health(args.parity_file)[0]
    else:
        root = work_root()
        os.environ.update(TMPDIR=str(root), TZ=CONFIG.data['schedule']['timezone'])
        if args.action == 'render':
            if not args.dry_run and not args.out:
                parser.error('整片必须指定 --out')
            media = preflight(args.data, args.assets, audio=args.audio, zig_cache=args.zig_cache, stage=STAGE)
            if args.dry_run:
                result = smoke_frame(args.data, args.assets, media)
                print(json.dumps(result, ensure_ascii=False, indent=None if args.json else 2))
                return
            os.environ['RAYCHUI_MEDIA_ROOT'] = str(media)
        if not args.job_id:
            args.job_id = hashlib.sha256(str(args.out).encode()).hexdigest()[:24]
        if not re.fullmatch('[a-z0-9_-]{1,80}', args.job_id):
            parser.error('非法 job_id')
        directory = root / 'render-dispatch' / args.job_id
        if args.action == 'cancel':
            fence = Fence(directory)
            fence.cancel()
            result = fence.data
        else:
            directory.mkdir(parents=True, exist_ok=True)
            for sig in (signal.SIGHUP, signal.SIGTERM):
                signal.signal(sig, signal.default_int_handler)
            with slot(args.out, directory / 'remote_fence.json') as queue:
                fence = Fence(directory)
                try:
                    result = render(args, fence, queue)
                except Cancelled:
                    with fence.locked():
                        if fence.data['state'] not in ACTIVE:
                            fence.write('cancelled')
                    raise
    print(json.dumps(result, ensure_ascii=False, indent=None if args.json else 2))


if __name__ == '__main__':
    guard(Path(sys.argv[2]))
