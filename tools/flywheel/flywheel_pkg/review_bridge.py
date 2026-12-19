"""审片台登记与不可变意见归并。submitted 不是通过凭证。"""
from datetime import datetime
from http.client import HTTPConnection, HTTPException
import json
import os
import re
from urllib.parse import urlsplit

from .gates import checked, digest, inputs, receipt
from .store import BJ, Refused, atomic_text, blocked, episode, input_path, safe_path, transaction


def registration(db, slug, sha):
    return db.execute('SELECT * FROM registrations WHERE slug=? AND seal_sha=?', (slug, sha)).fetchone()


def register(db, root, slug):
    ep = episode(db, slug)
    if blocked(ep) or ep['phase'] not in ('PRODUCTION', 'READY_PRIVATE', 'PRIVATE'):
        raise Refused(4, '当前状态不能登记')
    sha = checked(db, slug, 'seal')['input_sha']
    paths = inputs(root, slug)
    film = receipt(db, slug, 'G_FILM')
    if digest(paths['video']) != sha or film['video_sha256'] != sha:
        raise Refused(4, '成片与封印不符')
    record_dir = paths['record_dir']
    if not record_dir.is_relative_to(paths['repo']) or '.git' in record_dir.parts:
        raise ValueError('记录目录越界')
    old = registration(db, slug, sha)
    if old and (old['record_dir'] != str(record_dir) or old['registration_id'] != f"reg-{int(paths['ticket'])}-{sha[:12]}"):
        raise Refused(4, '已有同版登记，不允许更换记录目录或票号')
    page = input_path(safe_path(film['audioCompareHtmlPath']))
    payload = dict(ticket=paths['ticket'], videoPath=str(paths['video']), audioCompareHtmlPath=str(page),
                   repoPath=str(paths['repo']), recordDir=str(record_dir))
    url = urlsplit(os.getenv('REVIEW_DESK_URL', 'http://127.0.0.1:5174'))
    if url.scheme != 'http' or url.hostname != '127.0.0.1':
        raise ValueError('只支持本机审片台')
    http = HTTPConnection(url.hostname, url.port, timeout=30)
    try:
        http.request('POST', '/api/registrations', json.dumps(payload), {'Content-Type': 'application/json'})
        response = http.getresponse()
        data = json.loads(response.read())
    except HTTPException as exc:
        raise Refused(1, '审片台登记失败：' + type(exc).__name__) from None
    finally:
        http.close()
    if response.status not in (200, 201):
        raise Refused(4, '审片台拒绝登记：' + data['error']['code'])
    if (data['sha256'] != sha or data['recordDir'] != str(record_dir) or data.get('audioCompareHtmlPath') != str(page)
            or data['id'] != f"reg-{int(paths['ticket'])}-{sha[:12]}"):
        raise Refused(4, '审片台登记回读不符')
    db.execute('INSERT OR REPLACE INTO registrations VALUES(?,?,?,?)', (slug, sha, data['id'], str(record_dir)))
    return dict(payload, id=data['id'], seal_sha=sha)


def cover(db, args, now):
    ep = episode(db, args.slug)
    sha = checked(db, args.slug, 'seal')['input_sha']
    if blocked(ep) or ep['phase'] not in ('PRODUCTION', 'READY_PRIVATE', 'PRIVATE') or not args.version.strip():
        raise Refused(4, '当前状态不能选图')
    if args.by == 'leo' and not registration(db, args.slug, sha):
        raise Refused(4, 'Leo 换图只在关口②登记后记录')
    db.execute('INSERT OR REPLACE INTO covers VALUES(?,?,?,?,?)',
               (args.slug, sha, args.by, args.version, now.isoformat()))
    return dict(seal_sha=sha, version=args.version, by=args.by, gate=2, counts_as_touch=False)


def records(reg, now):
    events = {}
    for path in safe_path(reg['record_dir']).glob('review-*.json'):
        data = json.loads(input_path(path).read_text())
        sha = data['sha256']
        if not re.fullmatch('[a-f0-9]{64}', sha):
            raise ValueError('审片 SHA 无效')
        if sha != reg['seal_sha']:
            continue
        if data.get('registrationId', reg['registration_id']) != reg['registration_id']:
            raise ValueError('同片不同票，请核实')
        at = datetime.fromisoformat(data['submittedAt'])
        if not at.tzinfo or at > now or data['verdict'] not in ('approved', 'needs-revision'):
            raise ValueError('结论或提交时间无效')
        key = data['id']
        if not key or key in events or not isinstance(data['annotations'], list):
            raise ValueError('重复或不完整的意见')
        events[key] = dict(id=key, at=at.astimezone(BJ).isoformat(), verdict=data['verdict'],
                           annotations=data['annotations'], recheck=data.get('recheck', []), edits=bool(data.get('edits')))
    return sorted(events.values(), key=lambda e: (datetime.fromisoformat(e['at']), e['verdict'] == 'needs-revision', e['id']))


def calibrate(db, slug, now, *, readonly=False):
    ep = episode(db, slug)
    sha = ep['seal_sha']
    reg = registration(db, slug, sha)
    if not reg:
        raise Refused(4, '缺少同封印登记')
    ai = receipt(db, slug, 'G_AESTHETIC')['runs'][0]['result']
    if ai['video_sha256'] != sha or ai['verdict'] != 'PASS':
        raise Refused(4, '裁决不属于这版成片')
    events = records(reg, now)
    old = dict(db.execute('SELECT review_id,payload FROM review_events WHERE slug=? AND seal_sha=?', (slug, sha)))
    if set(old) - {e['id'] for e in events}:
        raise Refused(4, '原审片意见缺失')
    if not events:
        return dict(leo_verdict='pending', seal_sha=sha)
    pending = set()
    for event in events:
        payload = json.dumps(event, ensure_ascii=False, sort_keys=True)
        if old.get(event['id'], payload) != payload:
            raise Refused(4, '意见被改写')
        fresh = event['id'] not in old
        if fresh:
            if db.execute('SELECT 1 FROM review_events WHERE slug=? AND review_id=?', (slug, event['id'])).fetchone():
                raise Refused(4, '跨版本重复意见 ID')
            if not readonly:
                db.execute('INSERT INTO review_events VALUES(?,?,?,?)', (slug, sha, event['id'], payload))
        for check in event['recheck']:
            if check['result'] == 'resolved':
                pending.discard(check['annotationId'])
            elif check['result'] == 'unresolved':
                pending.add(check['annotationId'])
            else:
                raise ValueError('未知复核结果')
        for ann in event['annotations']:
            if not ann['id'] or not ann['text'].strip():
                raise ValueError('缺少标注内容')
            if ann['destination'] == 'this-episode':
                pending.add(ann['id'])
            elif ann['destination'] == 'channel-rule':
                if fresh and not readonly:
                    db.execute("INSERT INTO corrections(text,by_user,created_at_bj) VALUES(?,'leo',?)",
                               (ann['text'], event['at']))
            else:
                raise ValueError('未知标注去向')
    verdict = 'needs-revision' if pending else events[-1]['verdict']
    if readonly:
        return dict(leo_verdict=verdict, seal_sha=sha)
    history = [json.loads(r[0]) for r in db.execute('SELECT payload FROM review_events WHERE slug=?', (slug,))]
    touches = sum(e['verdict'] == 'needs-revision' or e['edits'] or bool(e['annotations']) for e in history)
    correction = any(a['destination'] == 'channel-rule' for e in history for a in e['annotations'])
    db.execute('''INSERT OR REPLACE INTO calibration_ledger
                  (slug,ai_score,leo_verdict,human_touches,aesthetic_correction_added,reviewed_at_bj,seal_sha)
                  VALUES(?,?,?,?,?,?,?)''', (slug, ai['average'], verdict, touches, correction, events[-1]['at'], sha))
    db.execute('INSERT OR REPLACE INTO calibration_details VALUES(?,?,?,?,?)',
               (slug, sha, ai['verdict'], checked(db, slug, 'G_AESTHETIC')['report_path'], json.dumps(sorted(pending))))
    return dict(seal_sha=sha, ai_score=ai['average'], ai_verdict=ai['verdict'], leo_verdict=verdict, human_touches=touches,
                unresolved=sorted(pending), channel_rule=correction)


def export(db, root):
    # SQLite 是真源；重建快照而非重复 append，同一条意见不重复计数。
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
            lines.append(json.dumps(entry, ensure_ascii=False) + '\n')
        if lines:
            atomic_text(root / 'calibration/ledger.jsonl', ''.join(lines))
