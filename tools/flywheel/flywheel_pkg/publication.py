"""发布与叫停共用串行写锁。叫停先提交 epoch，再等待在途写结束并撤排。"""
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import timedelta
import fcntl
import json
import re
import shlex

from . import gateway, quality, review_bridge
from .gates import checked, digest, inputs, receipt
from .store import SCHEDULE, Refused, artifact, blocked, database, episode, flush_files, safe_path, timestamp, transaction


@contextmanager
def writer(root):
    with safe_path(root / 'youtube.lock').open('a') as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        yield


def fence(db, root, ep):
    current = episode(db, ep['slug'])
    if (current != ep or blocked(current) or (root / 'DISABLED').exists()
            or current['phase'] not in ('READY_PRIVATE', 'PRIVATE')):
        raise Refused(4, '状态已变或禁止外发')


def validate(db, paths, ep, *, reconcile=False):
    slug, seal = ep['slug'], ep['seal_sha']
    if quality.next_gate(db, slug) or checked(db, slug, 'seal')['input_sha'] != seal or digest(paths['video']) != seal:
        raise Refused(4, '关口不全或成片已变')
    for gate in quality.AUTOMATIC:
        data = receipt(db, slug, gate)
        if gate in ('G_FILM', 'G_AESTHETIC') and data['video_sha256'] != seal:
            raise Refused(4, '关口与封印不符：' + gate)
    if db.execute("SELECT 1 FROM sqlite_schema WHERE name='superseded_videos'").fetchone():
        state = gateway.state(slug) if gateway.state_path(slug).exists() else None
        if db.execute('SELECT 1 FROM superseded_videos WHERE (slug=? AND seal_sha=?) OR video_id=?',
                      (slug, seal, state.get('id') if state else None)).fetchone():
            raise Refused(4, '不可重用已判退版本或旧私密视频，请重新渲染并封印')
    manifest = paths['manifest']
    manifest_sha = digest(manifest)
    doc = json.loads(manifest.read_text())
    if doc['episode'] != slug or [v['key'] for v in doc['videos']] != ['long']:
        raise Refused(4, '只支持同一期、单条 long 清单')
    video = doc['videos'][0]
    if safe_path(paths['media_root'] / video['file']) != paths['video']:
        raise Refused(4, '待上传文件与送审路径不符')
    if video.get('thumbnail'):
        safe_path(paths['media_root'] / video['thumbnail'])
    for name in [*doc['checksums'], *([video['captions']['file']] if video.get('captions') else [])]:
        safe_path(manifest.parent.parent / name)
    try:
        gateway.guard.assert_writable(manifest, doc, paths['media_root'])
        gateway.guard.assert_handle(doc['channelHandle'])
    except gateway.guard.GuardError as exc:
        raise Refused(exc.code, exc.reason) from None
    bound = db.execute('SELECT * FROM publication WHERE slug=?', (slug,)).fetchone()
    if reconcile and (not bound or bound['reserved_at_bj'] or ep['scheduled_at_bj']):
        raise Refused(4, '补记须有同版上传绑定且尚未占档')
    if not bound:
        if ep['phase'] != 'READY_PRIVATE' or gateway.state_path(slug).exists():
            raise Refused(4, '已有未绑定上传状态，须先人工核实')
    elif (bound['seal_sha'], bound['manifest_sha']) != (seal, manifest_sha):
        raise Refused(4, '上传会话与版本不符')
    return manifest_sha


def private_receipt(ep):
    video = gateway.state(ep['slug'])
    if not video or not video['id'] or video['status']['privacyStatus'] != 'private':
        raise Refused(4, '无私享回执')
    if ep['phase'] == 'PRIVATE' and video['id'] != ep['publish_video_id']:
        raise Refused(4, '回执视频 ID 不匹配')
    return video


def preflight(db, now):
    code, meta = gateway.invoke('--preflight')
    ok = (code in (0, 10, 11) and meta.get('last_probe_ok') is True
          and meta.get('channel_id') == gateway.guard.LOCK['channelId'])
    db.execute('''INSERT INTO token_preflights VALUES(?,?) ON CONFLICT(checked_at_bj)
                  DO UPDATE SET healthy=min(healthy,excluded.healthy)''', (now.isoformat(), int(ok and code != 10)))
    if not ok:
        raise Refused(code if code in (17, 18) else 4, 'Token 或频道预检失败：' + meta['status'])


def slot(db, ep, now, at, existing):
    busy = quality.occupied_days(db, ep['slug'])
    busy.update(timestamp(row['publishAt_bj']) for row in gateway.local_schedule()
                if (row['episode'], row['videoId']) != (ep['slug'], ep['publish_video_id']))
    if at is None:
        at = existing or quality.next_slot(now, busy)
        if not at.endswith(f"T{SCHEDULE['publish_hhmm']}:00+08:00"):
            raise Refused(4, '已有非自动档排期，须人工核对')
    target = timestamp(at)
    if target.isoformat(timespec='seconds') != at or target < now + timedelta(minutes=45):
        raise ValueError('--at 需要至少提前 45 分钟的北京时间 YYYY-MM-DDTHH:MM:SS+08:00')
    if existing and existing != at:
        raise Refused(4, '上传回执已有其他排期，须先核对')
    if quality.slot_full(target, busy):
        raise Refused(4, '该北京时间日期已有排期')
    return at


@dataclass(frozen=True)
class Schedule:
    at: str
    confirmed_by: str
    existing: str | None
    item: int | None = None
    inherited: bool = False

    def command(self, manifest):
        return manifest, '--reschedule', self.at, '--only', 'long'

    def authorize(self, db, ep):
        if self.confirmed_by == 'L4':
            if not quality.auto_schedule(db, ep):
                raise Refused(4, '自动排期仅限 L4')
            return
        review = quality.review_status(db, ep)
        if self.confirmed_by != 'Leo' or review['verdict'] != 'approved':
            raise Refused(4, '缺少同封印、同视频批准或公开授权，禁止排期')
        if self.inherited and (review.get('authorized_publish_at_bj'), review.get('item')) != (self.at, self.item):
            raise Refused(4, '事项授权时间或事项号不匹配')
        if not review.get('legacy') and (not self.item or self.item < 1):
            raise ValueError('另行确认排期须提供正整数 --item')


def action(plan, name, command, *, write=False, at=None, **details):
    plan.append(dict(step=len(plan) + 1, action=name, command=shlex.join(map(str, command)),
                     target_channel=gateway.guard.LOCK['handle'], privacy_status='private',
                     publish_at=gateway.upload.mf.utc_time(at) if at else None, writes_external=write, **details))


def publish(db, root, ep, now, manifest_sha, upload, verify):
    # 只有上传入口能绑定会话。回读失败时保留 READY_PRIVATE 和断点，不提前宣称 PRIVATE。
    if ep['phase'] == 'READY_PRIVATE':
        manifest = upload[0]
        if digest(manifest) != manifest_sha:
            raise Refused(4, '预检期间上传清单已变')
        with transaction(db):
            fence(db, root, ep)
            db.execute('INSERT OR IGNORE INTO publication(slug,seal_sha,manifest_sha) VALUES(?,?,?)',
                       (ep['slug'], ep['seal_sha'], manifest_sha))
        gateway.invoke(*upload)
    video = private_receipt(ep)
    if db.execute('SELECT 1 FROM superseded_videos WHERE video_id=?', (video['id'],)).fetchone():
        raise Refused(4, '不可重用已判退的私密视频')
    if video['status'].get('publishAt'):
        raise Refused(4, '非纯私享回执，请先核对排期')
    gateway.invoke(*verify)
    with transaction(db):
        fence(db, root, ep)
        if ep['phase'] == 'READY_PRIVATE':
            db.execute("UPDATE episodes SET phase='PRIVATE',publish_video_id=?,updated_at_bj=? WHERE slug=?",
                       (video['id'], now.isoformat(), ep['slug']))
        return episode(db, ep['slug'])


def reconcile_existing(db, root, paths, ep, now, manifest_sha, verify, dry):
    slug = ep['slug']
    video = private_receipt(ep)
    video_id = video['id']
    if (not re.fullmatch(r'[A-Za-z0-9_-]{11}', video_id) or video['status'].get('publishAt')
            or ep['publish_video_id'] not in (None, video_id)
            or db.execute('SELECT 1 FROM episodes WHERE publish_video_id=? AND slug<>?', (video_id, slug)).fetchone()):
        raise Refused(4, '上传视频 ID 无效、冲突或已有排期')
    verify = (*verify, '--json')
    if dry:
        plan = []
        action(plan, 'verify_private', ('upload.py', *verify), video_id=video_id)
        if ep['phase'] == 'READY_PRIVATE':
            action(plan, 'reconcile_existing', ('record', 'PRIVATE'), video_id=video_id,
                   transition='READY_PRIVATE → PRIVATE')
        return dict(ep, dry_run=True, planned_actions=plan, will_upload=False, will_schedule=False)

    state_sha = digest(gateway.state_path(slug))
    _, report = gateway.invoke(*verify)
    pending = report['duration_pending']
    if (report['channel_id'] != gateway.guard.LOCK['channelId'] or not isinstance(pending, bool)
            or [(v['key'], v['video_id']) for v in report['videos']] != [('long', video_id)]):
        raise Refused(4, '只读回执与本期视频不符')
    # 回读期间不占 SQLite 写锁；回读成功后才开写库，复核关口、封印、绑定和断点。
    with database(root) as target, transaction(target):
        fence(target, root, ep)
        if (inputs(root, slug) != paths or validate(target, paths, ep, reconcile=True) != manifest_sha
                or digest(gateway.state_path(slug)) != state_sha or private_receipt(ep) != video):
            raise Refused(4, '回读期间上传输入或回执已变')
        if ep['phase'] == 'READY_PRIVATE':
            target.execute("UPDATE episodes SET phase='PRIVATE',publish_video_id=?,updated_at_bj=? WHERE slug=?",
                           (video_id, now.isoformat(), slug))
            target.execute('INSERT INTO private_reconciliations VALUES(?,?,?,?,1,?,?)',
                           (slug, ep['seal_sha'], manifest_sha, video_id, pending, now.isoformat()))
        return dict(episode(target, slug), reconciled_existing=True, duration_pending=pending)


def schedule(db, root, paths, ep, now, request):
    slug, at = ep['slug'], request.at
    # 上传或预检可能耗时；发出 PUT 前重查版本、授权、审片、排期和叫停。网络请求不占 SQLite 写锁。
    validate(db, paths, ep)
    if (private_receipt(ep)['status'].get('publishAt') or None) != request.existing:
        raise Refused(4, '上传状态已变')
    slot(db, ep, now, at, request.existing)
    with transaction(db):
        fence(db, root, ep)
        request.authorize(db, ep)
    if not request.existing:  # 上次 PUT 已落回执但回读中断：只核对相同目标，不重复写。
        gateway.invoke(*request.command(paths['manifest']))
    gateway.verify_slot(paths['manifest'], slug, at, paths['media_root'])
    by = request.confirmed_by
    with transaction(db):
        fence(db, root, ep)
        db.execute('UPDATE publication SET reserved_at_bj=? WHERE slug=?', (at, slug))
        db.execute("UPDATE episodes SET phase='SCHEDULED',scheduled_at_bj=?,updated_at_bj=? WHERE slug=?",
                   (at, now.isoformat(), slug))
        db.execute('INSERT INTO schedule_confirmations VALUES(?,?,?,?,?,?)',
                   (slug, ep['seal_sha'], ep['publish_video_id'], at, by, now.isoformat()))
        if request.item:
            db.execute('INSERT INTO schedule_items VALUES(?,?)', (slug, request.item))
    if by == 'Leo':
        review_bridge.export(db, root)
    return dict(episode(db, slug), confirmed_by=by)


def run(db, root, args, now):
    dry, uploading = args.dry_run, args.command == 'publish'
    with transaction(db, readonly=True) if dry else writer(root):
        ep = episode(db, args.slug)
        if not ep['seal_sha'] or ((uploading or args.confirm is not None) and ep['seal_sha'] != args.confirm):
            raise Refused(4, '未确认本版成片 SHA-256')
        reconcile = uploading and args.reconcile_existing
        if reconcile and ep['phase'] not in ('READY_PRIVATE', 'PRIVATE'):
            raise Refused(4, f"{ep['phase']} 不允许补记私享")
        if uploading and ep['phase'] == 'SCHEDULED' and not blocked(ep):
            return dict(ep, dry_run=True, planned_actions=[]) if dry else ep
        fence(db, root, ep)
        l4 = quality.auto_schedule(db, ep)
        if not uploading:
            if ep['phase'] != 'PRIVATE' or not ep['publish_video_id']:
                raise Refused(4, '排期须先完成私享上传')
            if args.auto_slot and not l4:
                raise Refused(4, '自动排期仅限 L4')
            if args.item is not None and not 1 <= args.item < 2**63:
                raise ValueError('--item 须为正整数')
            if not args.at and (args.confirmed_by or args.item):
                raise ValueError('另行授权须同时提供 --at')
        paths = inputs(root, args.slug)
        manifest_sha = validate(db, paths, ep, reconcile=reconcile)
        manifest = paths['manifest']
        verify = (manifest, '--verify', '--private-only', '--media-root', paths['media_root'])
        if reconcile:  # 独立出口：不走预检写回、上传、选档或排期，即使是 L4。
            return reconcile_existing(db, root, paths, ep, now, manifest_sha, verify, dry)
        upload = (manifest, '--media-root', paths['media_root'], '--private-only', '--only', 'long')
        plan = []
        action(plan, 'preflight_channel', ('upload.py', '--preflight'))
        existing = None
        if ep['phase'] == 'PRIVATE':
            existing = private_receipt(ep)['status'].get('publishAt') or None
            if existing and uploading and not l4:
                raise Refused(4, '非纯私享回执，请先核对排期')
        else:
            if dry:
                gateway.invoke(manifest, '--media-root', paths['media_root'], '--check', '--private-only')
            action(plan, 'upload_private', ('upload.py', *upload), write=True)
        if not existing:
            action(plan, 'verify_private', ('upload.py', *verify), video_id=ep['publish_video_id'])

        # L3 的 publish 到此为止。审片结论不能把上传授权升级为排期授权。
        request = None
        if not uploading or l4:
            automatic = uploading or args.auto_slot
            inherited = False
            target = item = None
            if not automatic:
                review = quality.review_status(db, ep)
                allowed = review.get('authorized_publish_at_bj')
                if allowed and args.at in (None, allowed) and args.item in (None, review['item']):
                    target, item, inherited = allowed, review['item'], True
                elif args.at and args.confirmed_by == 'Leo':
                    target, item = args.at, args.item
                elif args.at:
                    raise ValueError('时间未授权，须明确 --confirmed-by Leo --item <N>')
                else:
                    raise Refused(4, '审片通过不等于排期授权，缺少已授权公开时间')
            at = slot(db, ep, now, target, existing)
            request = Schedule(at, 'L4' if automatic else 'Leo', existing, item, inherited)
            request.authorize(db, ep)
            details = dict(at=at, publish_at_bj=at, video_id=ep['publish_video_id'], confirmed_by=request.confirmed_by, item=item)
            if not existing:
                action(plan, 'reschedule', ('upload.py', *request.command(manifest)), write=True, **details)
            action(plan, 'verify_schedule', ('videos.list', ep['publish_video_id'] or '<uploaded_id>'), **details)
        if dry:
            return dict(ep, dry_run=True, level='L4' if l4 else 'L3', planned_actions=plan)

        preflight(db, now)
        if not existing:
            ep = publish(db, root, ep, now, manifest_sha, upload, verify)
        if request is None:
            return ep
        return schedule(db, root, paths, ep, now, request)


def published(db, root, args, now):
    ep = episode(db, args.slug)
    video = ep['publish_video_id']
    if blocked(ep) or ep['phase'] != 'SCHEDULED' or not video or not ep['scheduled_at_bj']:
        raise Refused(4, '仅允许核对未阻断的已排期视频')
    if args.dry_run:
        return dict(ep, dry_run=True, planned_actions=['channels.list', 'videos.list', 'record_public_if_verified'])
    result = gateway.published_status(video)
    if (result['channel_id'] != gateway.guard.LOCK['channelId'] or result['video_id'] != video
            or result['privacy_status'] != 'public'):
        raise Refused(4, '尚未核实本频道同一视频已公开，保留排期')
    with transaction(db):
        if episode(db, args.slug) != ep or (root / 'DISABLED').exists():
            raise Refused(4, '回读期间本期状态已变')
        db.execute("UPDATE episodes SET phase='PUBLISHED',updated_at_bj=? WHERE slug=?", (now.isoformat(), args.slug))
        return dict(episode(db, args.slug), **result)


def stop(db, root, args, now):
    slug, video_id = args.slug, args.confirm
    with writer(root):
        ep = episode(db, slug)
        if ep['phase'] == 'UNSCHEDULED':
            flush_files(db, root)
            return 0, dict(ep, online_confirmed=True)
        if ep['stop_state'] != 'KILL_REQUESTED' or ep['publish_video_id'] != video_id:
            raise Refused(4, '叫停状态已变')
        if ep['phase'] == 'PUBLISHED':
            return 1, dict(ep, online_confirmed=False, error='E_ALREADY_PUBLIC',
                           studio_url=f'https://studio.youtube.com/video/{video_id}/edit')
        try:
            code, result = gateway.invoke('--halt', '--episode', slug, '--video-id', video_id, '--only', 'long')
        except Refused as exc:
            code, result = exc.code, dict(status='STOP_UNCONFIRMED')
        if code or result.get('verified_private') is not True or result.get('videoId') != video_id:
            return code or 1, dict(ep, online_confirmed=False, error=result.get('status'),
                                   studio_url=f'https://studio.youtube.com/video/{video_id}/edit')
        with transaction(db):
            db.execute("""UPDATE episodes SET phase='UNSCHEDULED',stop_state=NULL,scheduled_at_bj=NULL,
                          updated_at_bj=? WHERE slug=?""", (now.isoformat(), slug))
            db.execute('UPDATE publication SET reserved_at_bj=NULL WHERE slug=?', (slug,))
            artifact(db, slug, 'kill-receipt.json', dict(result, recorded_at_bj=now.isoformat()))
        flush_files(db, root)
        return 0, dict(episode(db, slug), online_confirmed=True)
