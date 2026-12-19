"""Day-scoped user choices, globally unique sources and frozen Radar snapshots."""
from datetime import date, datetime, time, timedelta
import json
import re
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from .store import BJ, CHANNEL, MIN_EPISODE, artifact, blocked, check_slug, config, input_path, timestamp, wip

VETO_GRACE = timedelta(seconds=60)
NOTICE = '仅供内部参考，禁止公开署名'
CONTENT = ('category', 'column', 'core_thesis_zh', 'core_thesis_en', 'primary_keyword_en',
           'longtail_keywords_en', 'english_demand', 'evidence', 'three_visuals_draft', 'risks')


def source_key(raw):
    if not isinstance(raw, str) or re.search(r'\s', raw):
        raise ValueError('无效来源')
    if re.fullmatch('[A-Za-z0-9_-]+', raw) and not re.fullmatch('[AB][0-9]+', raw, re.I):
        return raw
    link = urlsplit(raw)
    if link.scheme not in ('https', 'http') or not link.hostname or link.username is not None:
        raise ValueError('来源须为 URL 或视频 ID，不能是卡号')
    host = link.hostname.removeprefix('www.')
    query = parse_qsl(link.query, keep_blank_values=True)
    if host in ('youtube.com', 'm.youtube.com', 'youtu.be', 'youtube-nocookie.com'):
        if host == 'youtu.be':
            ids = [link.path.strip('/')]
        elif link.path.rstrip('/') == '/watch':
            ids = [v for k, v in query if k == 'v']
        else:
            ids = re.findall(r'^/(?:shorts|embed|live)/([^/]+)/?$', link.path)
        if len(ids) != 1 or not re.fullmatch('[A-Za-z0-9_-]+', ids[0]):
            raise ValueError('视频 URL 无唯一 ID')
        return source_key(ids[0])
    args = sorted((k, v) for k, v in query if not k.startswith('utm_') and k not in ('ref', 'fbclid'))
    if link.port not in (None, 80, 443):
        host += f':{link.port}'
    return urlunsplit(('https', host, link.path.rstrip('/'), urlencode(args), ''))


def snapshot(path, day, key):
    data = json.loads(input_path(path).read_text(encoding='utf8'))
    if isinstance(data, dict) and 'generated_at' in data and timestamp(data['generated_at']).date() != day:
        raise ValueError('日卡归档日期不符')
    cards = data.get('cards', [data]) if isinstance(data, dict) else data
    matches = []
    for card in cards.values() if isinstance(cards, dict) else cards:
        if not isinstance(card, dict):
            raise ValueError('日卡格式无效')
        source = card['source_video_internal']
        if isinstance(source, dict):
            source = source.get('source', source)
        keys = [source] if isinstance(source, str) else [source[k] for k in ('url', 'video_id') if k in source]
        if card.get('source_key'):
            keys.append(card['source_key'])
        if keys and {source_key(k) for k in keys} == {key}:
            matches.append((card, source))
    if len(matches) != 1:
        raise ValueError('日卡来源不存在或不唯一')
    card, source = matches[0]
    result = {field: card[field] for field in CONTENT}
    if (result['category'] not in ('hot', 'principle', 'tool') or not result['english_demand']
            or not all(isinstance(result[k], str) and result[k].strip() for k in
                       ('column', 'core_thesis_zh', 'core_thesis_en', 'primary_keyword_en'))
            or not all(isinstance(result[k], list) for k in ('longtail_keywords_en', 'evidence', 'three_visuals_draft', 'risks'))
            or not result['evidence'] or len(result['three_visuals_draft']) != 3):
        raise ValueError('日卡缺少有效内容')
    return dict(result, schema='radar.handoff.v1', radar_card_id=card.get('card_id'),
                source_video_internal=dict(source=source, notice=NOTICE), negatives_same_day=card.get('negatives_same_day', []))


def add(db, root, args):
    day = date.fromisoformat(args.day)
    pushed = timestamp(args.pushed_at)
    deadline = (timestamp(args.deadline) if args.deadline else datetime.combine(
        day, time.fromisoformat(config(db)['veto_deadline_hhmm']), BJ))
    if (day.isoformat() != args.day or pushed.date() != day or deadline <= pushed or not args.title.strip()
            or not re.fullmatch(r'[AB][0-9]+', args.card)):
        raise ValueError('卡号、标题、推送日或否决截止时间无效')
    key = source_key(args.source_key)
    path = args.handoff or root / 'inbox' / args.day / 'cards.json'
    # A bare CLI add cannot invent evidence, English demand or three shots.
    data = snapshot(path, day, key) if args.handoff or path.exists() else {'schema': 'flywheel.pick.v1'}
    row = dict(day_bj=args.day, card_id=args.card, source_key=key, title=args.title,
               pushed_at_bj=pushed.isoformat(), deadline_bj=deadline.isoformat(), status='PENDING')
    db.execute('''INSERT INTO candidates(day_bj,card_id,source_key,title,pushed_at_bj,deadline_bj,status,source_json)
                  VALUES(:day_bj,:card_id,:source_key,:title,:pushed_at_bj,:deadline_bj,:status,:source_json)''',
               dict(row, source_json=json.dumps(data, ensure_ascii=False)))
    return row


def veto(db, args, now):
    if bool(args.card) == args.all:
        raise ValueError('指定卡号或 --all，二选一')
    now = now.astimezone(BJ)
    # 只宽限先于 tick 入库的当天未决卡，不推迟自动开期，也不撤销已手选的排队卡。
    rows = db.execute('''UPDATE candidates SET status='VETOED', veto_reason=?
                         WHERE day_bj=? AND (? OR card_id=?) AND episode_slug IS NULL
                         AND status IN ('PENDING','QUEUED')
                         AND (deadline_bj>=? OR (status='PENDING' AND day_bj=? AND deadline_bj>=?))
                         RETURNING card_id''',
                      (args.reason, args.day, args.all, args.card, now.isoformat(),
                       now.date().isoformat(), (now - VETO_GRACE).isoformat())).fetchall()
    if not rows:
        raise ValueError('没有可否决的卡或已过截止时间')
    return dict(status='VETOED', cards=[r[0] for r in rows])


def due(db, now):
    now = now.astimezone(BJ)
    # QUEUED 是明确手选，跨日保留；只有自动选题受当天限制。
    return db.execute('''SELECT * FROM candidates WHERE status='QUEUED'
                         OR (status='PENDING' AND day_bj=? AND deadline_bj<?)
                         ORDER BY status='QUEUED' DESC, deadline_bj, rowid LIMIT 1''',
                      (now.date().isoformat(), now.isoformat())).fetchone()


def pick(db, root, args, now):
    if not db.execute("""UPDATE candidates SET status='QUEUED' WHERE day_bj=? AND card_id=?
                         AND status='PENDING'""", (args.day, args.card)).rowcount:
        raise ValueError('没有可选的卡')
    card = db.execute('SELECT * FROM candidates WHERE day_bj=? AND card_id=?', (args.day, args.card)).fetchone()
    return open_due(db, root, now, card) or dict(status='QUEUED', card_id=args.card)


def open_due(db, root, now, card=None):
    if card is None:
        card = due(db, now)
    # 定时成功后仍可叫停，但不占次日制作位；未确认撤排继续阻断。
    if not card or any(ep['phase'] != 'SCHEDULED' or blocked(ep) for ep in wip(db)):
        return None
    num = max(MIN_EPISODE, db.execute('SELECT coalesce(max(episode_num),0)+1 FROM episodes').fetchone()[0])
    while any(r['episode'] == num for r in CHANNEL.protected):
        num += 1
    suffix = re.sub('[^a-z0-9]+', '-', card['title'].lower())[:60].strip('-') or 'topic'
    slug = f'ep{num:02d}-{suffix}'
    check_slug(slug)
    cfg = config(db)
    at = now.isoformat()
    db.execute('''INSERT INTO episodes(slug,episode_num,card_id,phase,level_snapshot,created_at_bj,updated_at_bj)
                  VALUES(?,?,?,'PRODUCTION',?,?,?)''', (slug, num, card['card_id'], cfg['level'], at, at))
    path = str(root / 'episodes' / slug / 'handoff.json')
    db.execute("""UPDATE candidates SET status='PICKED', episode_slug=?, handoff_path=? WHERE source_key=?""",
               (slug, path, card['source_key']))
    author = 'Leo' if card['status'] == 'QUEUED' else 'policy:veto-expired'
    picked = dict(slug=slug, card_id=card['card_id'], source_key=card['source_key'], title=card['title'],
                  picked_by=author, picked_at=at, day_bj=card['day_bj'])
    data = json.loads(card['source_json'])
    if data['schema'] == 'radar.handoff.v1':
        data['negatives_same_day'] += [r[0] for r in db.execute(
            "SELECT title FROM candidates WHERE day_bj=? AND status='VETOED'", (card['day_bj'],))]
        data['publish_slot'] = datetime.combine(now.date() + timedelta(days=1),
                                                time.fromisoformat(cfg['publish_hhmm']), BJ).isoformat()
    artifact(db, slug, 'handoff.json', dict(data, **picked))
    return dict(picked, handoff_path=path, status='PICKED')
