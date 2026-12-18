"""发布与叫停共用串行写锁。叫停先提交 epoch，再等待在途写结束并撤排。"""
from contextlib import contextmanager
from datetime import datetime, time, timedelta
import fcntl
import json

from . import gateway, quality, review_bridge
from .gates import checked, digest, inputs, receipt
from .store import BJ, Refused, artifact, blocked, episode, flush_files, safe_path, timestamp, transaction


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


def slot(db, now):
    _, rows = gateway.invoke('--list-schedule')
    busy = {timestamp(row['publishAt_bj']).date() for row in rows}
    busy.update(timestamp(r[0]).date() for r in db.execute('''SELECT scheduled_at_bj FROM episodes
                WHERE scheduled_at_bj IS NOT NULL UNION SELECT reserved_at_bj FROM publication WHERE reserved_at_bj IS NOT NULL'''))
    value = datetime.combine(now.date(), time(23), BJ)
    while value < now + timedelta(minutes=45) or value.date() in busy:
        value += timedelta(days=1)
    return value.isoformat()


def validate(db, paths, slug, seal):
    if quality.next_gate(db, slug) or checked(db, slug, 'seal')['input_sha'] != seal or digest(paths['video']) != seal:
        raise Refused(4, '关口不全或成片已变')
    for gate in quality.AUTOMATIC:
        data = receipt(db, slug, gate)
        if gate in ('G_FILM', 'G_AESTHETIC') and data['video_sha256'] != seal:
            raise Refused(4, '关口与封印不符：' + gate)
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
    if not bound:
        if (gateway.upload.secret_dir() / f'state-{slug}.json').exists():
            raise Refused(4, '已有未绑定上传状态，须先人工核实')
        db.execute('INSERT INTO publication VALUES(?,?,?,NULL)', (slug, seal, manifest_sha))
    elif (bound['seal_sha'], bound['manifest_sha']) != (seal, manifest_sha):
        raise Refused(4, '上传会话与版本不符')
    return bound and bound['reserved_at_bj']


def publish(db, root, args, now):
    slug = args.slug
    with writer(root):
        ep = episode(db, slug)
        if not ep['seal_sha'] or ep['seal_sha'] != args.confirm:
            raise Refused(4, '未确认本版成片 SHA-256')
        if ep['phase'] == 'SCHEDULED' and not blocked(ep):
            return ep
        fence(db, root, ep)
        paths = inputs(root, slug)
        manifest = paths['manifest']
        with transaction(db):
            reserved = validate(db, paths, slug, args.confirm)
        if ep['phase'] == 'READY_PRIVATE':
            fence(db, root, ep)
            gateway.invoke(manifest, '--media-root', paths['media_root'], '--private-only', '--only', 'long')
            video = gateway.state(slug)
            if not video or not video['id'] or video['status'].get('publishAt') or video['status']['privacyStatus'] != 'private':
                raise Refused(4, '无纯私享回执')
            with transaction(db):
                fence(db, root, ep)
                db.execute("UPDATE episodes SET phase='PRIVATE',publish_video_id=?,updated_at_bj=? WHERE slug=?",
                           (video['id'], now.isoformat(), slug))
                ep = episode(db, slug)
        current = gateway.state(slug)
        if not current or current['id'] != ep['publish_video_id']:
            raise Refused(4, '回执视频 ID 不匹配')
        if not reserved:
            gateway.invoke(manifest, '--verify', '--private-only')
        if ep['level_snapshot'] == 'L3':
            if not review_bridge.registration(db, slug, args.confirm):
                review_bridge.register(db, root, slug)
            with transaction(db):
                review = review_bridge.calibrate(db, slug, now)
            review_bridge.export(db, root)
            if review['leo_verdict'] != 'approved':
                action = 'rework_after_review' if review['leo_verdict'] == 'needs-revision' else 'wait_leo_approved'
                return dict(ep, action=action, review=review)
        if not reserved:
            reserved = slot(db, now)
            with transaction(db):
                fence(db, root, ep)
                db.execute('UPDATE publication SET reserved_at_bj=? WHERE slug=?', (reserved, slug))
        # 断点恢复：有落盘结果的定时只回读，不重复写。
        if not current['status'].get('publishAt'):
            # 不能沿用登记前的旧检查结果或上传后被修改的清单。
            with transaction(db):
                fence(db, root, ep)
                validate(db, paths, slug, args.confirm)
                if ep['level_snapshot'] == 'L3' and review_bridge.calibrate(db, slug, now)['leo_verdict'] != 'approved':
                    raise Refused(4, '审片结论已变，禁止排期')
            gateway.invoke(manifest, '--reschedule', reserved, '--only', 'long')
        gateway.verify_slot(manifest, slug, reserved)
        with transaction(db):
            fence(db, root, ep)
            db.execute("UPDATE episodes SET phase='SCHEDULED',scheduled_at_bj=?,updated_at_bj=? WHERE slug=?",
                       (reserved, now.isoformat(), slug))
        return episode(db, slug)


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
