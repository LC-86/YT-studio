"""飞轮持有整片租约，studio-b 负责占号和对账，dispatch 持有唯一底座队列票。"""
from argparse import Namespace
from contextlib import closing, contextmanager
from datetime import timedelta
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

from . import gates, infra, quality
from .store import CHANNEL, Refused, check_slug, episode, flush_files, protected, safe_path, transaction


def audio_precheck(args):
    repo = Path(__file__).resolve().parents[3]
    sys.path.insert(0, str(repo / 'tools/render-dispatch'))
    from render_preflight import audio_precheck as inspect_mix
    data = args.data
    if args.slug:
        check_slug(args.slug)
        default = repo.parent if repo.parent.name == 'worktrees' else repo.parent / 'worktrees'
        trees = Path(os.environ.get('STUDIO_B_TREES') or default)
        _, data = CHANNEL.episode_paths(trees, args.slug)
        if not CHANNEL.source and not os.environ.get('STUDIO_B_TREES') and not data.exists():
            data = Path(CHANNEL.data['paths']['episodes_dir']) / args.slug / 'data'
    if any(protected(path) for path in (data, args.assets, args.media_root, args.audio) if path):
        raise ValueError('拒绝保护期或旧库')
    report = inspect_mix(data, args.assets, media_root=args.media_root, audio=args.audio)
    return (0 if report['passed'] else 2), report


def render(db, root, args, now, lease):
    slug = args.slug
    if not args.dry_run and not re.fullmatch('[a-z0-9_-]{1,80}', args.job_id):
        raise ValueError('非法 job_id')
    started = time.monotonic()

    def clock():
        return now + timedelta(seconds=time.monotonic() - started)

    ep = episode(db, slug)
    gate = quality.render_gate(db, ep)
    if not gate:
        raise Refused(4, '须先通过制作关口，且待办为 full_render 或可重渲的成片返修')
    rerender = gate in quality.FILM_DEPENDENT_REWORK_GATES
    source = quality.current_film(db, slug) if rerender else None
    failure = quality.active_gate(db, slug)

    def changed():
        return (episode(db, slug) != ep or quality.render_gate(db, ep) != gate
                or quality.active_gate(db, slug) != failure)

    # 大量文件检查在写事务之外，领租时重新确认修订、关口和基建。
    if args.dry_run:
        return 0, check_inputs(root, slug, dry_run=True, rerender=rerender)
    media = check_inputs(root, slug, rerender=rerender)
    with transaction(db):
        if changed():
            raise Refused(4, '整片状态或修订已变，须重新预检')
        at = clock()
        health = infra.inspect(root, at)
        if health['paused'] or (root / 'DISABLED').exists():
            raise Refused(4, '基建暂停或飞轮已关闭')
        requested = args.host
        host = requested if health['windows_allowed'] else 'mac'
        owner = Namespace(op='acquire', slug=slug, job_id=args.job_id, host='mac' if host == 'mac' else 'windows')
        claim = lease(db, owner, health, at, rerender=rerender)

    def renew():
        at = clock()
        check = infra.inspect(root, at)
        if (root / 'DISABLED').exists() or check['paused'] or changed():
            raise Refused(4, '整片状态或修订已变，禁止继续')
        owner.op = 'heartbeat'
        row = lease(db, owner, check, at)
        if row['acquired_at_bj'] != claim['acquired_at_bj']:
            raise Refused(4, '原租约已被替换')

    def heartbeat():
        with transaction(db):
            renew()

    try:
        # 显式指定隔离子库，绝不能把制作线表建到飞轮库或旧 standalone 库。
        result = studio(root, slug, args.job_id, host, heartbeat, media, source)
        record = Namespace(op='record', slug=slug, gate='full_render', verdict='pass',
                           input_sha=result['sha256'], report=safe_path(result['video']).parent / 'finish-receipt.json')
        with transaction(db):
            renew()
            code, run = quality.record(db, record, clock(), rerender=rerender)
        flush_files(db, root)
        if requested != 'mac' and host == 'mac':
            result['fallback_reason'] = dict(code='infra_check', detail=health['reason'])
        return code, dict(run, **result, requested_host=requested, job_id=args.job_id, epoch=ep['epoch'])
    finally:
        # 只归还本次取得的一行，禁止旧进程释放后来者的租约。
        with transaction(db):
            db.execute('''DELETE FROM render_lease WHERE slug=? AND host=? AND job_id=? AND epoch=?
                          AND acquired_at_bj=?''', (slug, owner.host, owner.job_id, ep['epoch'], claim['acquired_at_bj']))


@contextmanager
def studio_state(root, slug, *, readonly=False):
    tools = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(tools / 'studio-b'))
    from src.paths import REPO
    from src.orchestrator.state import State, Stop

    if REPO.resolve() != tools.parent:
        raise Refused(4, '只允许调用本工作区的制作线和调度器')
    folder = safe_path(root / 'studio-b')
    safe_path(folder / 'runs' / slug)
    if not (folder / 'db.sqlite').is_file():
        raise Refused(4, '请先初始化仓内 studio-b 并通过小样关口')
    try:
        state = State(folder, readonly=readonly)
        with closing(state.db):
            yield state
    except Stop as exc:
        raise Refused(exc.code or 4, str(exc) or 'studio-b 已关闭') from None
    except BlockingIOError:
        raise Refused(4, 'studio-b 同期任务已在运行') from None


def grant(root, args):
    with studio_state(root, args.slug) as state:
        return state.grant_render_quota(args.slug, args.extra, args.by, args.reason)


REVIEW_STAGES = ('final_review', 'final_gate', 'ready_for_owner_publish')


def check_inputs(root, slug, *, dry_run=False, rerender=False):
    with studio_state(root, slug, readonly=True) as state:
        from src.orchestrator.pipeline import TREES
        from src.orchestrator.queue_adapter import STAGE, preflight
        ep = state.episode(slug)
        if ep['stage'] == 'final_review' and not rerender and not dry_run:
            return None  # 仅复核已完成回执，不会再派发。
        if ep['stage'] != 'full_render' and not (rerender and ep['stage'] in REVIEW_STAGES):
            raise Refused(4, 'studio-b 未处于整片阶段')
        # preflight 会逐层 lstat，并将出错的具体链接放进 problems。
        _, data = CHANNEL.episode_location(TREES, slug)
        if protected(data):
            raise ValueError('拒绝保护期或旧库')
        assets = data / 'assets'
        media = preflight(data, assets, stage=STAGE, audio=state.root / 'runs' / slug / 'voiceover.wav',
                          zig_cache=state.root / 'zig-cache' / slug, verify_mix=True)
    if dry_run:
        from dispatch import smoke_frame
        return smoke_frame(data, assets, media)
    return media


def reopen_rejected(state, ep, source, job_id, heartbeat):
    """只退回飞轮正在返修的那张票。若新票已完成但飞轮未落库，留给同号恢复。"""
    slug = ep['episode_slug']
    rows = state.attempts(slug)
    receipt = safe_path(source['report_path'])
    row = next((r for r in rows if Path(r['output']).parent / 'finish-receipt.json' == receipt), None)
    if (not row or not row['queue_ticket_id']
            or not receipt.is_relative_to(state.root / 'runs' / slug / f"v{ep['revision']}")):
        raise Refused(4, '待返修整片与制作版本或票号不符')
    info = json.loads(receipt.read_text())
    if info['job_id'] == job_id or info['sha256'] != source['input_sha']:
        raise Refused(4, '重渲须使用新任务号且原整片回执须匹配')
    rejected = row['status'] == 'failed' and row['journal_event'] == 'final_review_rejected'
    if row != rows[-1] or ep['stage'] == 'full_render':
        if not rejected:
            raise Refused(4, '待返修整片尚未对账')
        return ep
    if row['status'] != 'completed' and not rejected:
        raise Refused(4, '待返修整片尚未完成')
    state.check_render_limit(slug)
    heartbeat()
    # 沿用制作线判退事件，避免队列对账把已退回的旧票重新认作完成。
    state.reconcile(slug, row['attempt'], row['queue_ticket_id'], 'failed', 'final_review_rejected')
    state.advance(ep, dict(reason='final_review_rejected', attempt=row['attempt']), back='full_render')
    return state.episode(slug)


def studio(root, slug, job_id, host, heartbeat, media, source):
    try:
        with studio_state(root, slug) as state, state.exclusive(slug):
            from src.orchestrator.pipeline import Pipeline, TREES
            from src.orchestrator.queue_adapter import Queue
            safe_path(CHANNEL.episode_paths(TREES, slug)[1])
            folder = state.root
            ep = state.episode(slug)
            if ep['stage'] not in ('full_render', 'final_review') and not (source and ep['stage'] in REVIEW_STAGES):
                raise Refused(4, 'studio-b 未处于整片阶段')
            if source:
                ep = reopen_rejected(state, ep, source, job_id, heartbeat)
            stage = ep['stage']
            pipeline = Pipeline(state)
            if stage == 'full_render' and media is None:
                raise Refused(4, '制作阶段已变，须重新预检')
            pipeline.queue = Queue(folder, host=host, job_id=job_id, heartbeat=heartbeat, media_root=media,
                                   parity_file=safe_path(root / 'infra/windows-parity.json'))
            if stage == 'full_render':
                # 保留原有的稿件、配音、审稿和小样校验；一次只执行整片阶段，不自动交审。
                output = pipeline(ep)
            rows = state.attempts(slug)
            if not rows or rows[-1]['status'] != 'completed' or not rows[-1]['queue_ticket_id']:
                raise Refused(4, '整片队列尚未完成对账')
            row = rows[-1]
            video = safe_path(row['output'])
            if not video.is_relative_to(folder / 'runs' / slug / f"v{ep['revision']}"):
                raise Refused(4, '整片不属于本次制作版本')
            info = json.loads(safe_path(video.parent / 'finish-receipt.json').read_text())
            if info['job_id'] != job_id or info['sha256'] != gates.digest(video):
                raise Refused(4, '任务号或成片 SHA-256 与底座回执不符，须核对原任务')
            heartbeat()
            if stage == 'full_render':
                state.advance(ep, output)
            # 断点恢复只复用已完成的同一张票，不再占号。
            dispatch = pipeline.queue.dispatch_result or {}
            return dict(video=str(video), sha256=info['sha256'], attempt=row['attempt'], ticket=row['queue_ticket_id'],
                        host=dispatch.get('host', 'windows' if info['platform'] == 'win32' else 'mac'),
                        fallback_reason=dispatch.get('fallback_reason'))
    except subprocess.CalledProcessError as exc:
        raise Refused(1, f'制作线子命令失败：退出码 {exc.returncode}') from None
