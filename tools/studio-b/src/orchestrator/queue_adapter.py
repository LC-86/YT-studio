"""The stage renderer owns the bidirectional hold protocol, not a second queue client."""
import fcntl
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
from contextlib import nullcontext, suppress
import time

from .state import ROOT, Stop, guard

from src.paths import CHANNEL, FLYWHEEL, REPO, SSD

QUEUE = str(REPO / 'tools/render-queue/render-queue')
DISPATCH = str(REPO / 'tools/render-dispatch/render-dispatch')
STAGE = CHANNEL.engine / 'stage'
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'render-dispatch'))
from render_preflight import media_path, preflight


class Queue:
    def __init__(self, root=ROOT, clock=time.monotonic, call=subprocess.check_output, media_root=None, *,
                 host=None, job_id=None, parity_file=None, heartbeat=None):
        self.host, self.job_id = host, job_id
        self.parity_file = parity_file or FLYWHEEL / 'infra/windows-parity.json'
        self.heartbeat, self.dispatch_result = heartbeat, None
        self.media_root = Path(media_root).absolute() if media_root is not None else media_path(REPO)
        self.root, self.clock, self.call = root, clock, call
        self.journal = Path(os.getenv('RENDER_QUEUE_DIR') or SSD / '80-Runtime/render-queue') / 'journal.jsonl'

    def poll_status(self, min_interval_sec=60):
        guard(self.root)
        with (self.root / 'queue.poll').open('a+') as stamp:
            fcntl.flock(stamp, fcntl.LOCK_EX)
            stamp.seek(0)
            last = stamp.read().strip()
            current = self.clock()
            if last and 0 <= current - float(last) < max(60, min_interval_sec):
                raise Stop(1, 'E_QUEUE_POLL_TOO_FREQUENT 队列限频，至少间隔 60 秒后再试')
            stamp.seek(0)
            stamp.truncate()
            stamp.write(str(current))
            stamp.flush()
            status = json.loads(self.call([QUEUE, 'status', '--json']))
            if 'current' not in status or not isinstance(status['waiting'], list):
                raise ValueError('队列状态不完整')
            return status

    @staticmethod
    def idle(status):
        return not any(status.get(k) for k in ('current', 'waiting', 'outside', 'light', 'preparing'))

    def before_sample(self):
        status = self.poll_status()
        if not self.idle(status) or status.get('paused'):
            raise Stop(1, 'E_QUEUE_UNPAUSABLE_BUSY 队列忙，延后小样')

    def yield_to_owner(self, ticket, status):
        current = status.get('current') or {}
        if current.get('id') == ticket and status['waiting']:
            if not current.get('pausable'):
                return 'defer'
            self.call([QUEUE, 'pause', ticket])
            return 'pause'
        if self.idle(status) and any(t['id'] == ticket for t in status.get('paused', [])):
            self.call([QUEUE, 'resume', ticket])
            return 'resume'

    @staticmethod
    def command(data, output, sample_seconds=None, *, zig_cache, assets=None, host=None, job_id=None, parity_file=None):
        if Path(zig_cache).resolve().is_relative_to(REPO.resolve()):
            raise ValueError('禁止写入现役仓库缓存')
        assets_dir = Path(assets) if assets is not None else Path(data) / 'assets'
        # 整片只走一条路；dispatch 内部换机时沿用同一张队列票和本次占号。
        if host is not None and sample_seconds is None:
            if host not in ('auto', 'mac', 'windows'):
                raise ValueError('无效渲染主机')
            args = [DISPATCH, 'render', '--host', host, '--data', str(data), '--assets', str(assets_dir),
                    '--out', str(output), '--zig-cache', str(zig_cache), '--json']
            if job_id:
                args.extend(['--job-id', job_id])
            if parity_file:
                args.extend(['--parity-file', str(parity_file)])
            return args
        # npm render calls render-queue hold itself for >1800 frames.
        args = ['/usr/bin/caffeinate', '-dims', 'npm', 'run', 'render', '--',
                '--data', str(data), '--out', str(output), '--assets', str(assets_dir), '--zig-cache', str(zig_cache)]
        if sample_seconds is not None:
            if not 0 < sample_seconds <= 45:
                raise ValueError('小样超长')
            args.extend(['--frames', f'0-{int(sample_seconds * 60)-1}'])
        return args

    def sync(self, db, slug, row):
        # 队列完成只证明渲染结束，不能撤销后续双审拒收。
        if row['status'] == 'failed' and row['journal_event'] == 'final_review_rejected':
            return 'failed'
        ticket = row['queue_ticket_id']
        if not self.journal.exists():
            return row['status']
        status, event = row['status'], row['journal_event']
        with self.journal.open() as stream:
            for line in stream:
                if not line.endswith('\n'):
                    break
                item = json.loads(line)
                if item['event'] == '登记' and item.get('out') == row['output'] and not ticket:
                    ticket = item['id']
                if ticket and item.get('id') == ticket:
                    event = item['event']
                    status = {'完成': 'completed', '中断': 'interrupted', '失败': 'failed'}.get(event, 'running')
        if ticket:
            db.reconcile(slug, row['attempt'], ticket, status, event)
        return status

    def ticket_for(self, output):
        ticket = None
        if self.journal.exists():
            with self.journal.open() as stream:
                for line in stream:
                    if not line.endswith('\n'):
                        break
                    item = json.loads(line)
                    if item.get('event') == '登记' and item.get('out') == str(output):
                        ticket = item['id']
                    elif item.get('id') == ticket and item.get('event') in ('完成', '失败', '中断'):
                        ticket = None
        return ticket

    @staticmethod
    def terminate(proc):
        # start_new_session makes the renderer the leader of its own process group.
        pid = getattr(proc, 'pid', None)
        group = False
        if isinstance(pid, int) and pid > 1 and pid != os.getpgrp():
            with suppress(ProcessLookupError):
                group = os.getpgid(pid) == pid
        with suppress(ProcessLookupError):
            if group:
                os.killpg(pid, signal.SIGTERM)
            else:
                proc.terminate()
        try:
            proc.wait(timeout=0.2)
        except subprocess.TimeoutExpired:
            with suppress(ProcessLookupError):
                if group:
                    os.killpg(pid, signal.SIGKILL)
                else:
                    proc.kill()
            proc.wait()
        else:
            if group:
                with suppress(ProcessLookupError):
                    os.killpg(pid, signal.SIGKILL)  # descendants may outlive caffeinate

    def render(self, db, slug, data, output, seconds=None, *, assets=None, zig_cache=None):
        guard(self.root)
        cache = (Path(zig_cache) if zig_cache is not None else self.root / 'zig-cache' / slug).absolute()
        if self.root.resolve() not in cache.resolve().parents:
            raise ValueError('缓存必须位于隔离根下')
        command = self.command(data, output, seconds, zig_cache=cache, assets=assets, host=self.host,
                               job_id=self.job_id, parity_file=self.parity_file)
        full = seconds is None
        dispatch = full and self.host is not None
        if full:
            rows = db.attempts(slug)
            if rows:
                row = rows[-1]
                status = self.sync(db, slug, row)
                if status == 'running':
                    self.yield_to_owner(db.attempts(slug)[-1]['queue_ticket_id'], self.poll_status())
                    raise Stop(1, '已有在途整片，等待队列对账')
                if row['output'] == str(output) and status == 'completed' and output.is_file():
                    return
            db.check_render_limit(slug)
            preflight(data, assets if assets is not None else Path(data) / 'assets',
                      media_root=self.media_root, zig_cache=cache, stage=STAGE)
        self.before_sample()
        if dispatch and self.heartbeat:
            self.heartbeat()
        output.parent.mkdir(parents=True, exist_ok=True)
        if output.exists():
            raise ValueError('拒绝覆盖已有视频')
        if full:
            if rows and status == 'reserved':
                db.reconcile(slug, rows[-1]['attempt'], None, 'interrupted', '未找到登记，保留占号')
            attempt = db.reserve(slug, output)
        guard(self.root)
        cache.mkdir(parents=True, exist_ok=True)
        env = dict(os.environ, RAYCHUI_MEDIA_ROOT=str(self.media_root))
        if dispatch:
            env.pop('RENDER_QUEUE_TICKET', None)
        with tempfile.TemporaryFile(dir=cache) if dispatch else nullcontext() as report:
            options = {'stdout': report} if dispatch else {}
            proc = subprocess.Popen(command, cwd=STAGE, env=env, start_new_session=True, **options)
            code = self.wait(proc, db, slug, output, seconds, attempt if full else None)
            if dispatch and code == 0:
                report.seek(0)
                self.dispatch_result = json.load(report)
        guard(self.root)
        if full:
            status = self.sync(db, slug, db.attempts(slug)[-1])
            if status != 'completed':
                raise Stop(1, f'整片未完成，队列对账：{status}')
        if code or not output.is_file():
            raise Stop(1, f'渲染未交付：{code}')

    def wait(self, proc, db, slug, output, seconds, attempt):
        full = seconds is None
        ticket = None
        try:
            last_poll = last_beat = self.clock()
            while True:
                if (self.root / 'DISABLED').exists():
                    raise Stop(0, '')
                try:
                    return proc.wait(timeout=0.1)
                except subprocess.TimeoutExpired:
                    if (self.root / 'DISABLED').exists():
                        raise Stop(0, '')
                    current = self.clock()
                    if full and self.heartbeat and current - last_beat >= 30:
                        self.heartbeat()
                        last_beat = current
                    if current - last_poll < 60:
                        continue
                    last_poll = current
                    if full:
                        self.sync(db, slug, db.attempts(slug)[-1])
                        ticket = db.attempts(slug)[-1]['queue_ticket_id']
                    elif seconds > 30 and not ticket:
                        ticket = self.ticket_for(output)
                    if ticket:
                        try:
                            status = self.poll_status()
                        except Stop as exc:
                            if exc.code != 1:
                                raise
                            continue
                        self.yield_to_owner(ticket, status)
        except BaseException as exc:
            try:
                if isinstance(exc, Stop) and exc.code == 0:
                    if full or seconds > 30:
                        with suppress(OSError, ValueError, subprocess.SubprocessError):
                            ticket = ticket or self.ticket_for(output)
                            if ticket:
                                cmd = [QUEUE, 'pause', ticket]
                                if self.call is subprocess.check_output:
                                    self.call(cmd, timeout=0.15)
                                else:
                                    self.call(cmd)
                    if full:
                        db.reconcile(slug, attempt, ticket, 'interrupted', 'DISABLED 停机终止')
            finally:
                self.terminate(proc)
            raise
