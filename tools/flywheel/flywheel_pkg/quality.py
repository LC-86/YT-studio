"""Gate receipts and local publication policy. Does not call YouTube."""
from datetime import datetime, time, timedelta
import json
import re

from .outbox import enqueue
from .store import BJ, SCHEDULE, Refused, artifact, blocked, config, episode, input_path, timestamp

GATES = ('brief', 'evidence', 'script_voice', 'factcheck', 'storyboard', 'sample',
         'full_render', 'final_review', 'covers', 'seal')
AUTOMATIC = ('G_REDLINE_DATA', 'G_SOUND_MASTER', 'G_FILM', 'G_AESTHETIC', 'G_TOKEN')
ALL = GATES + AUTOMATIC
PRE_RENDER = GATES[:GATES.index('full_render')]
# seal 绑定 MP4；成片音检属于 G_FILM，不是母带检查 G_SOUND_MASTER。
FILM_DEPENDENT_REWORK_GATES = frozenset(('final_review', 'seal', 'G_FILM', 'G_AESTHETIC'))
COVERS = dict(routes=['Codex', 'Antigravity'], packages=3, default_by='AI',
              owner_change='during_spot_check', counts_as_touch=False)


def active_gate(db, slug):
    return db.execute('''SELECT * FROM gate_runs WHERE slug=? AND valid=1 AND verdict='fail'
                         ORDER BY id DESC LIMIT 1''', (slug,)).fetchone()


def passed_gates(db, slug):
    return {r[0] for r in db.execute("SELECT gate FROM gate_runs WHERE slug=? AND valid=1 AND verdict='pass'", (slug,))}


def next_gate(db, slug):
    failed = active_gate(db, slug)
    if failed:
        return failed['gate']
    passed = passed_gates(db, slug)
    return next((gate for gate in ALL if gate not in passed), None)


def current_film(db, slug):
    return db.execute("""SELECT * FROM gate_runs WHERE slug=? AND gate='full_render'
                         AND valid=1 AND verdict='pass' ORDER BY id DESC LIMIT 1""", (slug,)).fetchone()


def recheck_sha(db, failed):
    if failed and failed['gate'] in FILM_DEPENDENT_REWORK_GATES:
        film = current_film(db, failed['slug'])
        if film and film['id'] > failed['id']:
            return film['input_sha']
    return None


def render_gate(db, ep):
    if blocked(ep) or ep['phase'] not in ('PRODUCTION', 'REWORK'):
        return None
    slug = ep['slug']
    passed = passed_gates(db, slug)
    if not passed.issuperset(PRE_RENDER):
        return None
    failed = active_gate(db, slug)
    if not failed:
        return 'full_render' if ep['phase'] == 'PRODUCTION' and 'full_render' not in passed else None
    if failed['gate'] == 'full_render':
        return 'full_render'
    # 每次判退只开一张新片；成功后先复检，防止重试误占下一张票。
    if failed['gate'] in FILM_DEPENDENT_REWORK_GATES and 'full_render' in passed and not recheck_sha(db, failed):
        return failed['gate']
    return None


def record(db, args, now, *, rerender=False, rejection_round=None):
    slug, gate, sha = args.slug, args.gate, args.input_sha
    ep = episode(db, slug)
    owner_reject = rejection_round is not None
    if owner_reject and (gate != 'final_review' or args.verdict != 'fail' or sha != ep['seal_sha']):
        raise Refused(4, '判退与封印不符')
    phases = ('PRIVATE',) if owner_reject else ('PRODUCTION', 'REWORK', 'READY_PRIVATE')
    if blocked(ep) or ep['phase'] not in phases:
        raise Refused(14 if blocked(ep) == 'HALTED' else 4, blocked(ep) or ep['phase'])
    if args.op == 'record' and (gate not in GATES or not args.verdict or not args.report or not sha):
        raise ValueError('record 仅接受制作关口，须提供 --verdict、--report 和 --input-sha')
    if not re.fullmatch('[a-zA-Z0-9_-]+', gate) or not re.fullmatch('[a-f0-9]{64}', sha):
        raise ValueError('关口或 SHA-256 无效')
    report = str(input_path(args.report))
    failed = active_gate(db, slug)
    if rerender:
        # 仅供持租、验票后的 render 调用，gate record 不能代替重渲。
        if gate != 'full_render' or args.verdict != 'pass' or render_gate(db, ep) not in FILM_DEPENDENT_REWORK_GATES:
            raise Refused(4, '当前关口不可重渲')
    elif (failed and gate == 'final_review' and args.verdict == 'pass' and not recheck_sha(db, failed)
          and db.execute('SELECT 1 FROM superseded_videos WHERE slug=? AND seal_sha=?', (slug, failed['input_sha'])).fetchone()):
        raise Refused(4, '事项判退后须先重渲，不可直接补记通过')
    elif failed and gate != failed['gate']:
        raise Refused(4, '先完成当前关口返修')
    elif args.op == 'record' and (expected := recheck_sha(db, failed)) and sha != expected:
        raise Refused(4, '复检须使用新整片 SHA-256')
    previous = db.execute('SELECT * FROM gate_runs WHERE slug=? AND gate=? AND valid=1 ORDER BY id DESC LIMIT 1',
                          (slug, gate)).fetchone()
    at, rev = now.isoformat(), ep['rev']
    # Do not reset the failure counter when a repair changes the input hash.
    if rerender:
        # 新片换版并废弃下游通过记录，但保留原判退及返修单，直到该关复检。
        rev += 1
        db.executemany("UPDATE gate_runs SET valid=0 WHERE slug=? AND gate=? AND verdict='pass'",
                       [(slug, name) for name in ALL[ALL.index('full_render'):]])
    elif previous and previous['verdict'] == 'pass':
        if previous['input_sha'] == sha and args.verdict == 'pass':
            return 0, dict(previous)
        rev += 1
        db.execute('UPDATE gate_runs SET valid=0 WHERE slug=? AND id>=?', (slug, previous['id']))
        db.executemany('UPDATE gate_runs SET valid=0 WHERE slug=? AND gate=?',
                       [(slug, name) for name in ALL[ALL.index(gate):]])
    # 已熔断的第 3 轮只能由 Leo resume 后重渲，再复检从新一轮开始。
    number = rejection_round or (failed['round'] % 3 + 1 if failed and not rerender else 1)
    db.execute('UPDATE gate_runs SET valid=0 WHERE slug=? AND gate=?', (slug, gate))
    db.execute('''INSERT INTO gate_runs(slug,gate,rev,round,input_sha,verdict,report_path,created_at_bj)
                  VALUES(?,?,?,?,?,?,?,?)''', (slug, gate, rev, number, sha, args.verdict, report, at))
    result = dict(slug=slug, gate=gate, round=number, rev=rev, input_sha=sha, report_path=report,
                  verdict=args.verdict, created_at_bj=at)
    code, phase, seal = 0, 'PRODUCTION', None
    if rerender:
        phase = 'REWORK'
    elif args.verdict == 'pass':
        if failed:
            artifact(db, slug, 'rework_order.json', None)
        if next_gate(db, slug) is None:
            phase = 'READY_PRIVATE'
            seal = db.execute("SELECT input_sha FROM gate_runs WHERE slug=? AND gate='seal' AND valid=1", (slug,)).fetchone()[0]
    elif number < 3:
        code, phase = 13, 'REWORK'
        artifact(db, slug, 'rework_order.json', dict(result, rework_round=number))
    else:
        code, phase = 14, 'HALTED'
        # 连续三次判退可能跨重渲修订；只收本轮熔断的三份报告。
        paths = [r[0] for r in db.execute('''SELECT report_path FROM gate_runs WHERE slug=? AND gate=? AND verdict='fail'
                                             ORDER BY id DESC LIMIT 3''', (slug, gate))][::-1]
        reason = f'{gate} 连续三次未通过，禁止自动返修'
        db.execute('''INSERT INTO halts(slug,gate,reason,report_paths_json,halted_at_bj) VALUES(?,?,?,?,?)''',
                   (slug, gate, reason, json.dumps(paths, ensure_ascii=False), at))
        artifact(db, slug, 'rework_order.json', None)
        artifact(db, slug, 'HALT.json', dict(result, phase=phase, reason=reason, report_paths=paths, halted_at_bj=at))
        enqueue(db, f'halt:{slug}:{gate}:{rev}', f'{slug} HALTED', reason, now)
    db.execute('''UPDATE episodes SET phase=?,rev=?,seal_sha=?,updated_at_bj=? WHERE slug=?''',
               (phase, rev, seal, at, slug))
    return code, dict(result, phase=phase)


def resume(db, args, now):
    ep = episode(db, args.slug)
    if ep['phase'] != 'HALTED' or ep['stop_state'] or not args.note.strip():
        raise ValueError('只允许 Leo 附说明解除质检停机')
    at = now.isoformat()
    if not db.execute('''UPDATE halts SET resolved_at_bj=?,resolved_by=?,resolve_note=?
                         WHERE slug=? AND resolved_at_bj IS NULL''', (at, args.by, args.note, args.slug)).rowcount:
        raise ValueError('无待解除的停机')
    failed = active_gate(db, args.slug)
    if (failed and failed['gate'] == 'final_review' and db.execute(
            'SELECT 1 FROM superseded_videos WHERE slug=? AND seal_sha=?', (args.slug, failed['input_sha'])).fetchone()):
        # 解除熔断仍须重渲；旧片的判退不可通过手工补记绕过。
        db.execute("UPDATE episodes SET phase='REWORK',rev=rev+1,updated_at_bj=? WHERE slug=?", (at, args.slug))
    else:
        db.execute("UPDATE gate_runs SET valid=0 WHERE slug=? AND verdict='fail'", (args.slug,))
        db.execute("UPDATE episodes SET phase='PRODUCTION',rev=rev+1,updated_at_bj=? WHERE slug=?", (at, args.slug))
    artifact(db, args.slug, 'HALT.json', None)
    return episode(db, args.slug)


def kill(db, args, now):
    ep = episode(db, args.slug)
    if not ep['publish_video_id'] or ep['publish_video_id'] != args.confirm or ep['phase'] == 'KILLED':
        raise ValueError('视频 ID 不符或已结束')
    if ep['phase'] == 'UNSCHEDULED':
        return dict(ep, online_confirmed=True)
    if 'KILL_REQUESTED' not in (ep['stop_state'], ep['phase']):
        db.execute("""UPDATE episodes SET stop_state='KILL_REQUESTED',epoch=epoch+1,updated_at_bj=? WHERE slug=?""",
                   (now.isoformat(), args.slug))
        enqueue(db, f'kill:{args.slug}:{ep["epoch"]+1}', f'{args.slug} 请求叫停', args.reason or 'Leo 请求', now)
    return dict(episode(db, args.slug), online_action='cancel_schedule_and_verify_private', online_confirmed=False)


def auto_schedule(db, ep):
    # 升级不能追授旧期，降级立即生效。
    return ep['level_snapshot'] == 'L4' and config(db).get('level') == 'L4'


def occupied_days(db, slug):
    return {timestamp(r[0]) for r in db.execute('''SELECT scheduled_at_bj FROM episodes
            WHERE slug!=? AND scheduled_at_bj IS NOT NULL UNION SELECT reserved_at_bj FROM publication
            WHERE slug!=? AND reserved_at_bj IS NOT NULL''', (slug, slug))}


def slot_full(slot, busy):
    return slot in busy or sum(t.date() == slot.date() for t in busy) >= SCHEDULE['max_long_per_day']


def next_slot(now, busy):
    slot = datetime.combine(now.date(), time.fromisoformat(SCHEDULE['publish_hhmm']), BJ)
    while slot < now + timedelta(minutes=45) or slot_full(slot, busy):
        slot += timedelta(days=1)
    return slot.isoformat()


def review_status(db, ep):
    key = ep['slug'], ep['seal_sha']
    # 老库的只读 next / dry-run 不得为了补新表改库。
    tables = {r[0] for r in db.execute("SELECT name FROM sqlite_schema WHERE type='table'")}
    if 'review_decisions' in tables:
        row = db.execute('SELECT * FROM review_decisions WHERE slug=? AND seal_sha=?', key).fetchone()
        if row:
            if row['video_id'] != ep['publish_video_id'] or row['by_user'] != 'Leo':
                return dict(verdict='mismatch')
            return dict(row)
    old = db.execute('SELECT leo_verdict FROM calibration_ledger WHERE slug=? AND seal_sha=?', key).fetchone()
    if old:
        detail = db.execute('SELECT unresolved_json FROM calibration_details WHERE slug=? AND seal_sha=?', key).fetchone()
        return dict(verdict='needs-revision' if detail and json.loads(detail[0]) else old[0], legacy=True)
    if 'review_packets' in tables and db.execute('SELECT 1 FROM review_packets WHERE slug=? AND seal_sha=? AND video_id=?',
                                                 (*key, ep['publish_video_id'])).fetchone():
        return dict(verdict='posted')
    return dict(verdict='pending')


def publish_plan(db, ep, now):
    if blocked(ep):
        return dict(action='blocked', reason=blocked(ep))
    if ep['phase'] == 'SCHEDULED':
        return dict(action='standby_for_kill', scheduled_at_bj=ep['scheduled_at_bj'])
    if ep['phase'] == 'READY_PRIVATE':
        return dict(action='upload_private', privacyStatus='private')
    if ep['phase'] != 'PRIVATE' or not ep['publish_video_id'] or not ep['seal_sha']:
        return dict(action='verify_private_receipt')
    if not auto_schedule(db, ep):
        review = review_status(db, ep)
        info = dict(seal_sha=ep['seal_sha'], video_id=ep['publish_video_id'])
        if review['verdict'] == 'approved':
            if review.get('authorized_publish_at_bj'):
                return dict(action='schedule_authorized', publishAt=review['authorized_publish_at_bj'], item=review['item'], **info)
            return dict(action='wait_leo_schedule', **info)
        if review['verdict'] in ('needs-revision', 'rejected', 'mismatch'):
            return dict(action='rework_after_review', **info)
        return dict(action='wait_leo_review' if review['verdict'] == 'posted' else 'post_review_packet', covers=COVERS, **info)
    return dict(action='schedule_private', publishAt=next_slot(now, occupied_days(db, ep['slug'])),
                video_id=ep['publish_video_id'])


def promotion(db, now):
    rows = db.execute('''SELECT e.episode_num,l.* FROM episodes e LEFT JOIN calibration_ledger l ON e.slug=l.slug AND e.seal_sha IS l.seal_sha
                         WHERE e.phase IN ('PUBLISHED','SCHEDULED') OR l.slug IS NOT NULL
                         ORDER BY episode_num DESC LIMIT 3''').fetchall()
    streak = (len(rows) == 3 and rows[0]['episode_num'] - rows[2]['episode_num'] == 2
              and all(r['human_touches'] == 0 and r['leo_verdict'] == 'approved'
                      and timestamp(r['reviewed_at_bj']) <= now for r in rows))
    since = now - timedelta(hours=168)
    # 用实际纠偏时间，不因几天后补交 approved 重新计时。
    last = max((timestamp(r[0]) for r in db.execute('SELECT created_at_bj FROM corrections')), default=None)
    checks = [(timestamp(at), healthy) for at, healthy in db.execute('SELECT * FROM token_preflights')]
    recent = [(at, ok) for at, ok in checks if since <= at <= now]
    # Each rolling 24h bucket must contain evidence. Missing days are not green.
    healthy = all(ok for _, ok in recent) and all(
        any(now - timedelta(days=i+1) < at <= now - timedelta(days=i) for at, _ in recent) for i in range(7))
    first = min((timestamp(r[0]) for r in db.execute('''SELECT created_at_bj FROM episodes UNION ALL
                 SELECT checked_at_bj FROM token_preflights UNION ALL SELECT created_at_bj FROM corrections UNION ALL
                 SELECT reviewed_at_bj FROM calibration_ledger''')), default=now)
    criteria = dict(three_approved_untouched=streak, correction_free_168h=first <= since and (last is None or last <= since),
                    token_healthy_7d=healthy)
    return dict(eligible=all(criteria.values()), criteria=criteria, level=config(db)['level'],
                last_correction_bj=last.isoformat() if last else None, advisory_only=True)
