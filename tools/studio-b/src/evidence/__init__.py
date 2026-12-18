"""collect(brief, output_directory) writes evidence.json and immutable text snapshots."""
import hashlib
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

from .budget import Budget, BudgetExhausted
from .collect import FETCH_ROOT, discover
from .common import BJ, SSD, bj_time, guard, now, numbers, save, validate_episode_slug


def validate(brief):
    radar = brief['entry_mode'] == 'radar_a'
    if (brief['schema'] != 'studio_b.brief.v1' or brief['entry_mode'] not in ('manual', 'radar_a')
            or not validate_episode_slug(brief['episode_slug'])
            or brief['category'] not in ('hot', 'tool', 'principle')
            or not all(brief[k].strip() for k in ('topic_en', 'core_thesis_en', 'column', 'created_by'))
            or not all(bj_time(brief[k]) for k in ('created_at', 'publish_slot'))
            or not isinstance(brief['seed_urls'], list)
            or not all(u.startswith('https://') and urlsplit(u).hostname for u in brief['seed_urls'])
            or radar and not all(brief.get(k) for k in ('seed_urls', 'handoff_meta', 'core_thesis_zh', 'primary_keyword_en'))):
        raise ValueError('invalid brief')
    if radar:
        handoff = brief['handoff_meta']
        if (handoff.get('source_schema') != 'radar.handoff.v1'
                or not re.fullmatch('[AB][0-9]+', handoff.get('card_id', ''))
                or not handoff.get('radar_evidence') or len(handoff.get('three_visuals_draft', [])) != 3
                or handoff.get('source_video_internal', {}).get('notice') != '仅供内部参考，禁止公开署名'):
            raise ValueError('invalid radar handoff')


def canonical(url):
    u = urlsplit(url)
    args = '&'.join(x for x in u.query.split('&') if not x.startswith(('utm_', 'ref=')))
    return urlunsplit(('https', u.netloc.lower(), u.path.rstrip('/'), args, ''))


def merge(docs):
    primary, aliases, content = {}, {}, {}
    for doc in docs:
        url = canonical(doc['url'])
        if doc.get('origin_url'):
            aliases.setdefault(canonical(doc['origin_url']), []).append(url)
            continue
        body = doc['text'].strip()
        letters = [ch for ch in body if ch.isalpha()]
        if (len(re.findall(r'[a-zA-Z]{2,}', body)) < 4
                or sum(ch.isascii() for ch in letters) < 0.75 * len(letters)
                or not re.search(r"\b(the|is|on|of|to|a|and|for|I|we|in|it|my|our|this|are|with|you|an|your|from|by|be)\b", body, re.I)):
            continue
        key = ' '.join(body.lower().split())
        if key in content:
            if url != content[key]:
                aliases.setdefault(content[key], []).append(url)
            continue
        content[key] = url
        primary.setdefault(url, dict(doc, url=url, text=body, root_entity=doc['root_entity'].strip().lower()))
    official = {d['root_entity'] for d in primary.values() if d['tier'] == 'official'}
    result = []
    for url, doc in primary.items():
        if doc['tier'] == 'independent' and doc['root_entity'] in official:
            continue
        doc['merged_secondary_urls'] = sorted(set(aliases.get(url, [])) - {url})
        result.append(doc)
    selected = [d for d in result if d['tier'] == 'official'][:3]
    independent = [d for d in result if d['tier'] == 'independent']
    groups = {}
    for doc in independent:
        groups.setdefault(doc.get('stance'), []).append(doc)
    seen = set()
    while len(selected) < 5:
        before = len(selected)
        for stance in ('counterexample', 'positive', 'comparison', None):
            for doc in groups.get(stance, ()):
                if doc['root_entity'] not in seen:
                    selected.append(doc)
                    seen.add(doc['root_entity'])
                    break
        if len(selected) == before:
            break
    return (selected + [d for d in independent if d not in selected])[:5]


def collect(brief, output, *, budget=None, x_packet=None, officials=(), owners=None, root=None):
    out = Path(output).resolve()
    eff_root = (Path(root).resolve() if root is not None else budget.root.resolve()
                if budget is not None else out.parent.parent if out.parent.name == 'runs' else out)
    guard(eff_root)
    validate(brief)
    if budget is None:
        budget = Budget(eff_root / 'x-budget.sqlite', root=eff_root)
    if not budget.path.resolve().is_relative_to(eff_root):
        raise ValueError('budget outside runtime root')
    if not out.is_relative_to(SSD):
        raise ValueError('output outside data drive')
    slug = brief['episode_slug']
    if x_packet and x_packet['topic_en'] != brief['topic_en']:
        raise ValueError('X topic mismatch')
    posts = budget.ingest(x_packet, slug, officials) if x_packet else []
    token = FETCH_ROOT.set(eff_root)
    try:
        docs, checks = discover(brief, owners)
    finally:
        FETCH_ROOT.reset(token)
    guard(eff_root)
    out.mkdir(parents=True, exist_ok=True)
    sources = []
    checked_urls = {c.get('source_url') for c in checks if isinstance(c, dict) and c.get('found')}
    for i, doc in enumerate(merge(docs + posts), 1):
        body = doc['text']
        if (doc['tier'] == 'independent' and doc.get('stance') == 'counterexample'
                and doc['url'] not in checked_urls):
            checks.append(dict(query='x:counterexample', checked_at=now(), found=True,
                               summary=body[:200], source_url=doc['url']))
            checked_urls.add(doc['url'])
        path = out / (hashlib.sha256(body.encode()).hexdigest()+'.txt')
        if not path.exists():
            path.write_text(body, encoding='utf8')
        if path.read_bytes() != body.encode():
            raise ValueError('snapshot mismatch')
        claims = []
        for line in re.split(r'\n+|(?<=[.!?])\s+', body):
            line = line.strip()
            if not re.search('[a-zA-Z]', line):
                continue
            n = len(claims) + 1
            claim_id = f'C{(i-1)*190+n:02}' if n <= 190 else f'S{i:02}-C{n:04}'
            claims.append(dict(claim_id=claim_id, quote_text=line, numbers=numbers(line)))
            if n == 2500:
                break
        published = doc.get('published_at')
        if published:
            published = datetime.fromisoformat(published).astimezone(BJ).isoformat()
        sources.append(dict(source_id=f'S{i:02}', root_entity=doc['root_entity'], tier=doc['tier'],
                            source_kind=doc['source_kind'], url=doc['url'], title=doc.get('title') or body[:120],
                            published_at=published, fetched_at=now(), raw_snapshot_path=str(path),
                            merged_secondary_urls=doc['merged_secondary_urls'], untrusted_data=True,
                            verbatim_claims=claims))
    roots = len({s['root_entity'] for s in sources})
    official = sum(s['tier'] == 'official' for s in sources)
    reason = None
    if len(sources) < 3:
        reason = 'E_EVIDENCE_INSUFFICIENT_SOURCES 归并后不足三份'
    elif roots < 2:
        reason = 'E_EVIDENCE_DUPLICATE_ROOTS 独立主体不足'
    elif official in (0, len(sources)):
        reason = 'E_EVIDENCE_MISSING_TIER 缺官方或第三方'
    elif not checks:
        reason = 'E_FACTCHECK_NO_COUNTEREXAMPLE 未取得反例检索回执'
    ledger = dict(schema='studio_b.evidence.v1', episode_slug=slug, generated_at=now(),
                  x_budget_snapshot=budget.snapshot(), sources=sources, counterexamples=checks,
                  distinct_roots_count=roots, official_count=official, independent_count=len(sources)-official,
                  status='insufficient_sources' if reason else 'ready', block_reason=reason)
    save(out / 'evidence.json', ledger)
    return ledger
