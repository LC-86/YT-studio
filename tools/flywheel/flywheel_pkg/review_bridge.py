"""事项回复只记本地账。抽查包、历史回看不访问网络、凭据或旧工作区。"""
from argparse import Namespace
from contextlib import ExitStack, contextmanager
from datetime import datetime
import json
import math
import os
import re

from . import gateway, quality
from .gates import checked, receipt
from .store import (CHANNEL, Refused, atomic_text, blocked, episode, flush_files, input_path, safe_path,
                    timestamp, transaction)


def show(db, slug):
    ep = episode(db, slug)
    tables = {row[0] for row in db.execute("SELECT name FROM sqlite_schema WHERE type='table'")}
    result = dict(slug=slug, phase=ep['phase'], seal_sha=ep['seal_sha'], video_id=ep['publish_video_id'])
    for name in ('review_decisions', 'review_packets', 'superseded_videos', 'registrations', 'review_events',
                 'calibration_ledger', 'calibration_details', 'schedule_items'):
        result[name] = ([dict(r) for r in db.execute(f'SELECT * FROM {name} WHERE slug=?', (slug,))]
                        if name in tables else [])
    result['review_decisions'].sort(key=lambda row: row['decided_at_bj'])
    return result


def require_private(ep):
    if (blocked(ep) or ep['phase'] != 'PRIVATE' or ep['scheduled_at_bj']
            or not re.fullmatch('[a-f0-9]{64}', ep['seal_sha'] or '')
            or not re.fullmatch('[A-Za-z0-9_-]+', ep['publish_video_id'] or '')):
        raise Refused(4, '须先完成无阻断、无定时的 PRIVATE 回读')


def reports(db, ep):
    slug, seal = ep['slug'], ep['seal_sha']
    try:
        film = receipt(db, slug, 'G_FILM')
        aesthetic = receipt(db, slug, 'G_AESTHETIC')
        ai = aesthetic['runs'][0]['result']
        if (checked(db, slug, 'seal')['input_sha'] != seal or film['video_sha256'] != seal
                or aesthetic['video_sha256'] != seal or ai['video_sha256'] != seal or ai['verdict'] != 'PASS'
                or type(ai['average']) not in (int, float) or not math.isfinite(ai['average'])
                or any(run['exit_code'] != 0 for run in film['runs'] + aesthetic['runs'])):
            raise Refused(4, '双审或成片回执与封印不符')
        sound, = (run['result'] for run in film['runs'] if run['result'].get('schema') == 'raychui.sound_gate.v1')
        # 老回执只嵌入检查器 stdout；新版还要逐项核对同次写出的 sound.json。
        if 'sound_report' in film:
            stored = json.loads(input_path(safe_path(film['sound_report'])).read_text())
            if stored != sound:
                raise Refused(4, 'sound.json 与封印回执不一致')
            sound = stored
        if sound['passed'] is not True or not all(sound['checks'][f'S{i}'] is True for i in range(1, 6)):
            raise Refused(4, '声音硬检未通过')
        return sound['checks'], dict(average=ai['average'], verdict=ai['verdict'])
    except (ValueError, KeyError, TypeError, AttributeError, OSError, IndexError) as exc:
        raise Refused(4, '同封印 G_FILM / G_AESTHETIC 回执缺失或无效') from exc


def publish_time(text):
    if text is not None and timestamp(text).isoformat(timespec='seconds') != text:
        raise ValueError('公开时间须为北京时间 YYYY-MM-DDTHH:MM:SS+08:00')
    return text


def packet(db, ep, proposed):
    require_private(ep)
    checks, ai = reports(db, ep)
    slug, sha, video = ep['slug'], ep['seal_sha'], ep['publish_video_id']
    choices = dict(db.execute('SELECT by_user,version FROM covers WHERE slug=? AND seal_sha=?', (slug, sha)))
    selected = choices.get('leo') or choices.get('ai')
    labels = ('A', 'B', 'C')
    covers = dict(default=choices.get('ai'), selected=selected, alternatives=[k for k in labels if k != selected]
                  if selected in labels else [])
    link, studio = f'https://youtu.be/{video}', f'https://studio.youtube.com/video/{video}/edit'
    lines = [f"第 {ep['episode_num']} 期私密抽查：{slug}", f'[私密视频]({link}) ｜ [Studio 编辑]({studio})',
             f'封印：`{sha}`', f"声音硬检 S1–S5 全过；AI 双审均分 {ai['average']}，通过。",
             f"封面：{selected or '未记录'}；备选编号：{'、'.join(covers['alternatives']) or '请核对发布包'}。"]
    if proposed:
        lines.append(f'建议北京时间 {proposed} 公开。请明确回复是否同意本版并授权该档期；仅批准本版不会排期。')
    else:
        lines.append('请回复批准或打回并说明原因。若同时授权排期，请给出准确北京时间。')
    return dict(slug=slug, episode=ep['episode_num'], video_id=video, seal_sha=sha, private_url=link,
                studio_url=studio, sound=checks, aesthetic=ai, covers=covers,
                proposed_publish_at_bj=publish_time(proposed), markdown='\n\n'.join(lines))


def cover(db, args, now):
    ep = episode(db, args.slug)
    sha = checked(db, args.slug, 'seal')['input_sha']
    if blocked(ep) or ep['phase'] not in ('PRODUCTION', 'READY_PRIVATE', 'PRIVATE') or not args.version.strip():
        raise Refused(4, '当前状态不能选图')
    if args.by == 'leo':
        require_private(ep)
    db.execute('INSERT OR REPLACE INTO covers VALUES(?,?,?,?,?)',
               (args.slug, sha, args.by, args.version, now.isoformat()))
    return dict(seal_sha=sha, version=args.version, by=args.by, gate=2, counts_as_touch=False)


@contextmanager
def archive_state(ep):
    """仅在写锁内移动同一文件系统的普通断点；不覆盖历史，事务失败时放回。"""
    slug, video = ep['slug'], ep['publish_video_id']
    path = gateway.state_path(slug)
    folder = safe_path(path.parent / 'superseded')
    target = safe_path(folder / f"state-{slug}-{video}-{ep['seal_sha']}.json")
    if (not path.is_file() or path.stat().st_nlink != 1 or target.exists()
            or not re.fullmatch('[a-zA-Z0-9_-]+', video)):
        raise Refused(4, '上传状态缺失、含链接或旧档已存在，须人工核对')
    current = gateway.state(slug)
    if (not current or current.get('id') != video or current.get('status', {}).get('privacyStatus') != 'private'
            or current['status'].get('publishAt')):
        raise Refused(4, '旧断点不是匹配的未排期私密视频')
    folder.mkdir(mode=0o700, exist_ok=True)
    os.link(path, target, follow_symlinks=False)
    try:
        path.unlink()
        yield
    except BaseException:
        if not path.exists() and not path.is_symlink():
            os.link(target, path, follow_symlinks=False)
        if path.samefile(target):
            target.unlink()
        raise


def reject(db, root, ep, row, now):
    slug, sha, video = ep['slug'], row['seal_sha'], row['video_id']
    binding = db.execute('SELECT * FROM publication WHERE slug=?', (slug,)).fetchone()
    if not binding or binding['seal_sha'] != sha or binding['reserved_at_bj']:
        raise Refused(4, '私享上传绑定缺失、已变更或已占档')
    previous = db.execute('SELECT * FROM private_reconciliations WHERE slug=?', (slug,)).fetchone()
    # 只释放本次会话，私享补记凭据随旧片保存在历史表中。
    db.execute('INSERT INTO superseded_videos VALUES(?,?,?,?,?,?,?)',
               (slug, sha, video, row['note'], now.isoformat(), binding['manifest_sha'],
                json.dumps(dict(previous)) if previous else None))
    db.execute('DELETE FROM private_reconciliations WHERE slug=?', (slug,))
    db.execute('DELETE FROM publication WHERE slug=?', (slug,))
    db.execute('UPDATE episodes SET publish_video_id=NULL, epoch=epoch+1 WHERE slug=?', (slug,))
    report = safe_path(root / 'episodes' / slug / 'gates' / f'rejected-{sha}.json')
    atomic_text(report, json.dumps(row, ensure_ascii=False))
    count = db.execute('SELECT count(*) FROM superseded_videos WHERE slug=?', (slug,)).fetchone()[0]
    decision = Namespace(slug=slug, op='record', gate='final_review', input_sha=sha, verdict='fail', report=report)
    code, gate = quality.record(db, decision, now, rejection_round=(count - 1) % 3 + 1)
    return dict(gate_exit_code=code, phase=gate['phase'], round=gate['round'])


def decide(db, root, args, now):
    slug, sha, video = args.slug, args.seal, args.video_id
    if not args.item or not 1 <= args.item < 2**63 or not sha or not video:
        raise Refused(4, '须提供匹配的 --seal、--video-id 和正整数 --item')
    if args.op != 'posted' and (args.by != 'Leo' or args.by != CHANNEL.data['workflow']['review']['approver']):
        raise Refused(4, '只接受 --by Leo 的明确事项回复')
    if args.op == 'reject' and not (args.note or '').strip():
        raise Refused(4, '判退须提供非空 --note')
    authorized = publish_time(args.authorized_publish_at)
    if authorized and not CHANNEL.data['workflow']['review'].get('single_confirmation_schedules', True):
        raise Refused(4, '频道要求另行确认排期')
    key = (slug, sha)
    at = now.isoformat()
    with ExitStack() as files, transaction(db):
        ep = episode(db, slug)
        posted = db.execute('SELECT * FROM review_packets WHERE slug=? AND seal_sha=?', key).fetchone()
        if posted and (posted['item'], posted['video_id']) != (args.item, video):
            raise Refused(4, '本版已绑定其他事项或视频')
        verdict = 'approved' if args.op == 'approve' else 'rejected'
        old = db.execute('SELECT * FROM review_decisions WHERE slug=? AND seal_sha=?', key).fetchone()
        if old:
            if (args.op != 'posted' and (old['video_id'], old['verdict'], old['by_user'], old['item'], old['authorized_publish_at_bj'])
                    == (video, verdict, args.by, args.item, authorized)):
                return dict(old, phase=ep['phase'], replayed=True)
            raise Refused(4, '已有本版审计，不允许改写')
        require_private(ep)
        if (sha, video) != (ep['seal_sha'], ep['publish_video_id']):
            raise Refused(4, '封印或私密视频 ID 与本期不符')
        if args.op == 'posted':
            if not posted:
                db.execute('INSERT INTO review_packets VALUES(?,?,?,?,?)', (*key, video, args.item, at))
            return dict(db.execute('SELECT * FROM review_packets WHERE slug=? AND seal_sha=?', key).fetchone())
        if verdict == 'approved':
            if quality.review_status(db, ep)['verdict'] == 'needs-revision':
                raise Refused(4, '旧版仍有未关闭标注，请先判退返修')
            _, ai = reports(db, ep)
        else:
            ai = dict(average=None)
        row = dict(slug=slug, seal_sha=sha, video_id=video, verdict=verdict, by_user=args.by, item=args.item,
                   authorized_publish_at_bj=authorized, note=args.note, decided_at_bj=at)
        db.execute('''INSERT INTO review_decisions VALUES(:slug,:seal_sha,:video_id,:verdict,:by_user,:item,
                      :authorized_publish_at_bj,:note,:decided_at_bj)''', row)
        result = dict(row, phase=ep['phase'])
        if verdict == 'rejected':
            files.enter_context(archive_state(ep))
            result.update(reject(db, root, ep, row, now))
        db.execute('''INSERT INTO calibration_ledger(slug,ai_score,leo_verdict,human_touches,reviewed_at_bj,seal_sha)
                      VALUES(?,?,?,?,?,?) ON CONFLICT(slug) DO UPDATE SET ai_score=excluded.ai_score,
                      leo_verdict=excluded.leo_verdict,human_touches=human_touches+excluded.human_touches,
                      reviewed_at_bj=excluded.reviewed_at_bj,seal_sha=excluded.seal_sha''',
                   (slug, ai['average'], verdict, int(verdict == 'rejected'), at, sha))
    flush_files(db, root)
    export(db, root)
    return result


def export(db, root):
    with transaction(db):
        lines = []
        for row in db.execute('SELECT * FROM calibration_ledger ORDER BY reviewed_at_bj,slug'):
            key = row['slug'], row['seal_sha']
            covers = dict(db.execute('SELECT by_user,version FROM covers WHERE slug=? AND seal_sha=?', key))
            reviews = [json.loads(r[0]) for r in db.execute('SELECT payload FROM review_events WHERE slug=? AND seal_sha=?', key)]
            detail = db.execute('SELECT * FROM calibration_details WHERE slug=? AND seal_sha=?', key).fetchone()
            entry = dict(row, covers=covers, reviews=sorted(reviews, key=lambda e: datetime.fromisoformat(e['at'])))
            if detail:
                entry.update(ai_verdict=detail['ai_verdict'], report_path=detail['report_path'],
                             unresolved=json.loads(detail['unresolved_json']))
            decision = db.execute('SELECT * FROM review_decisions WHERE slug=? AND seal_sha=?', key).fetchone()
            if decision:
                entry.update(decision=dict(decision))
            lines.append(json.dumps(entry, ensure_ascii=False) + '\n')
        if lines:
            atomic_text(root / 'calibration/ledger.jsonl', ''.join(lines))
