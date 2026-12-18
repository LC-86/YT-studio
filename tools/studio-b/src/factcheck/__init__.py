"""check(voiceover, evidence, claim_map, manifest, meta) -> factcheck_report.
P01 paragraphs separated by blank lines. Sentence indices are one-based.
counterexample_ref is a zero-based index, exact query or source URL.
"""
import hashlib
import json
import re
import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path

from ..evidence import common
from ..evidence.common import canonical_episode_key, SSD, bj_time, guard, numbers, number_value, extract_spoken_numbers

FIRST = re.compile(r"\b(?:I(?:['’]ve| have)?|we(?:['’]ve| have)?)\s+(?:personally\s+)?"
                   r"(?:tested|tried|ran|benchmarked|measured|used|been using|experimented)\b"
                   r"|\b(?:my|our)\s+(?:results?|benchmarks?|testing|tests?|experiments?)\b"
                   r"|\b(?:put it through its paces|took it for a spin|hands[- ]on|on my machine|"
                   r"in my hands|I saw first[- ]?hand|from my own run)\b", re.I)
QUOTE = re.compile(r'"([^"]+)"|“([^”]+)”|‘([^’]+)’|(?<!\w)\x27(.+?)\x27(?!\w)', re.S)
JUDGE = re.compile(r'\b(better|worse|faster|slower|safer|cheaper|outperforms?|breaks?|fails?|'
                   r'more reliable|less reliable|best|fastest|superior|beats?|unreliable|unsafe|'
                   r'eclipses?|crush(?:es)?|dominates?|unmatched|best-in-class|blows? .*?away|'
                   r'leaves? .*?in the dust|kills?)\b', re.I)
INDIRECT_FACT = re.compile(r'\b(?:free|zero cost|unlimited|no limits?|open[- ]source|doubled|halved|'
                           r'cut in half|tripled|instant|zero latency)\b', re.I)
KINDS = {'number', 'quote', 'third_party_result', 'judgment', 'illustration', 'fact', 'verified_handle'}
BOUNDARY = re.compile(r'''(?<=[.!?])(["”’')\]]*)\s+''')
RESULT = re.compile(r'\b(tested|benchmarked|measured|ran a benchmark|tests? showed|benchmark results?)\b', re.I)


def nonempty(path):
    try:
        return bool(path and Path(path).is_file() and Path(path).stat().st_size)
    except OSError:
        return False


def family(model):
    model = model.strip().lower()
    for name in ('claude', 'gemini', 'grok', 'llama', 'deepseek', 'qwen', 'gpt', 'codex'):
        if name in model:
            return 'gpt' if name == 'codex' else name
    return re.split(r'[-.\d]', model)[0]


def valid_number(token, row, claim):
    written = row.get('written_value')
    if written is None and token.isascii() and not extract_spoken_numbers(token):
        written = token
    if (not isinstance(written, str) or written not in claim['numbers']
            or written not in numbers(claim['quote_text']) or token not in numbers(row['text_excerpt'])):
        return False
    value = number_value(token)
    return value is not None and value == number_value(written)


DISPATCH_FIELDS = ('critic_task_id', 'writer_model', 'writer_session', 'critic_model',
                   'critic_session', 'script_sha256', 'written_at')


def validate_critic_report(receipt, *, slug, revision, script_sha256, critic_model,
                           critic_session, critic_task_id, allowed_verdicts=('pass',)):
    if not isinstance(receipt, dict) or receipt.get('schema') != 'studio_b.critic_report.v1':
        return False, 'invalid schema'
    if type(revision) is not int or revision <= 0 or type(receipt.get('revision')) is not int:
        return False, 'invalid revision'
    expected = dict(episode_slug=slug, revision=revision, script_sha256=script_sha256,
                    critic_model=critic_model, critic_session=critic_session, critic_task_id=critic_task_id)
    for key, value in expected.items():
        if key != 'revision' and (not isinstance(value, str) or not value.strip()):
            return False, f'invalid {key}'
        if receipt.get(key) != value:
            return False, f'mismatched {key}'
    if not bj_time(receipt.get('checked_at')):
        return False, 'invalid checked_at'
    verdict = receipt.get('verdict')
    if verdict not in ('pass', 'rewrite') or verdict not in allowed_verdicts:
        return False, 'invalid verdict'
    issues = receipt.get('blocking_issues')
    if not isinstance(issues, list) or bool(issues) != (verdict == 'rewrite'):
        return False, 'blocking_issues inconsistent with verdict'
    def nonempty(value):
        return isinstance(value, str) and bool(value.strip())

    locks = receipt.get('five_locks')
    if locks is not None:
        if not isinstance(locks, list) or not locks:
            return False, 'invalid five_locks'
        seen = {}
        for item in locks:
            if not isinstance(item, dict) or not nonempty(item.get('lock')):
                return False, 'invalid five_locks lock'
            name = item['lock'].strip()
            result = item.get('result')
            if result not in ('pass', 'fail'):
                return False, 'invalid five_locks result'
            if verdict == 'pass' and result == 'fail':
                return False, 'five_locks fail contradicts pass'
            if name in seen and seen[name] != result:
                return False, 'conflicting five_locks results'
            seen[name] = result

    for issue in issues:
        if not isinstance(issue, dict) or not all(nonempty(issue.get(k)) for k in ('lock', 'text', 'expected')):
            return False, 'invalid blocking issue'
        para = issue.get('para')
        if not (nonempty(para) or (type(para) is int and para >= 1)):
            return False, 'invalid blocking issue para'
        index = issue.get('sentence_index')
        if type(index) is not int or index < 1:
            return False, 'invalid blocking issue sentence_index'
    return True, ''


def receipt_valid(path, slug, script, cs, critic, written, meta):
    rev = meta.get('revision')
    task = meta.get('critic_task_id')
    if (type(rev) is not int or rev <= 0 or not isinstance(task, str) or not task.strip()
            or not bj_time(written)):
        return False
    try:
        if not path or Path(path).name != 'critic_report.json' or not Path(path).is_file():
            return False
        receipt = json.loads(Path(path).read_text(encoding='utf8'))
        ok, _ = validate_critic_report(
            receipt, slug=slug, revision=rev, script_sha256=hashlib.sha256(script.encode('utf8')).hexdigest(),
            critic_model=critic, critic_session=cs, critic_task_id=task, allowed_verdicts=('pass',))
        return ok and datetime.fromisoformat(receipt['checked_at']) >= datetime.fromisoformat(written)
    except (OSError, TypeError, ValueError):
        return False


def dispatch_valid(slug, script, meta, root, require_dispatch_db):
    rev = meta['revision']
    try:
        source = Path(meta.get('critic_dispatch_path'))
        resolved = source.resolve(strict=True)
        if (source.name != 'critic_dispatch.json' or resolved.name != source.name
                or not resolved.is_relative_to(SSD) or not resolved.is_file()):
            return False
        dispatch = json.loads(resolved.read_text(encoding='utf8'))
        if (not isinstance(dispatch, dict) or type(dispatch.get('revision')) is not int
                or dispatch['revision'] != rev or dispatch.get('episode_slug') != slug
                or dispatch.get('script_sha256') != hashlib.sha256(script.encode('utf8')).hexdigest()
                or any(dispatch.get(k) != meta[k] for k in DISPATCH_FIELDS if k != 'script_sha256')):
            return False

        db = root / 'db.sqlite'
        if not require_dispatch_db and not db.is_file():
            return True
        query = f"SELECT {', '.join(DISPATCH_FIELDS)} FROM critic_dispatches WHERE episode_key=? AND revision=?"
        with closing(sqlite3.connect(db.absolute().as_uri() + '?mode=ro', uri=True)) as conn:
            rows = conn.execute(query, (canonical_episode_key(slug), rev)).fetchmany(2)
        return rows == [tuple(dispatch[k] for k in DISPATCH_FIELDS)]
    except (OSError, TypeError, ValueError, RuntimeError, OverflowError, sqlite3.Error):
        return False


def _load_privacy_approvals(db, slug, revision):
    if type(revision) is not int or revision <= 0 or not db.is_file():
        return []
    try:
        with closing(sqlite3.connect(db.absolute().as_uri() + '?mode=ro', uri=True)) as conn:
            conn.row_factory = sqlite3.Row
            if not conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='privacy_approvals'").fetchone():
                return []
            rows = conn.execute("""SELECT episode_slug, clip_id, revision, png_sha256, reviewer, approved_at
                                   FROM privacy_approvals WHERE episode_key=? AND revision=?""",
                                (canonical_episode_key(slug), revision))
            return [dict(row) for row in rows]
    except (sqlite3.Error, ValueError, OverflowError):
        return []


def privacy_approved(clip, slug, revision, approvals):
    clip_id = clip.get('clip_id')
    if not isinstance(approvals, list) or not approvals or not isinstance(clip_id, str) or not clip_id.strip():
        return False
    try:
        png = Path(clip.get('png_path'))
        if not nonempty(png):
            return False
        digest = hashlib.sha256(png.read_bytes()).hexdigest()
    except (OSError, TypeError, ValueError):
        return False
    return any(isinstance(a, dict) and a.get('episode_slug') == slug and a.get('clip_id') == clip_id
               and ('revision' not in a or (type(a['revision']) is int and a['revision'] == revision))
               and isinstance(a.get('reviewer'), str) and a['reviewer'].strip()
               and bj_time(a.get('approved_at')) and a.get('png_sha256') == digest
               for a in approvals)


def valid_ref(ref, records):
    if type(ref) is int:
        return ref in records
    return isinstance(ref, str) and bool(ref.strip()) and any(
        ref in (item['query'], item.get('source_url')) for item in records.values())


def is_handle(name):
    return bool(re.fullmatch(r'(?=.*[a-zA-Z])[a-zA-Z0-9_-]+', name)
                and number_value(name) is None and not extract_spoken_numbers(name))


def handle_pattern(handle):
    return re.compile(r'(?<![\w-])@?' + re.escape(handle) + r'(?![\w-])')


def check(script, evidence, claim_map, manifest, meta, *, root=None, privacy_approvals=None,
          require_dispatch_db=False):
    guard(root)
    written = meta.get('written_at')
    slug = evidence['episode_slug']
    if (evidence['schema'] != 'studio_b.evidence.v1' or not script.strip()
            or claim_map['schema'] != 'studio_b.claim_map.v1' or manifest['schema'] != 'studio_b.clip_manifest.v1'
            or claim_map['episode_slug'] != slug or manifest['episode_slug'] != slug):
        raise ValueError('inconsistent inputs')
    sources = evidence['sources']
    if (evidence['status'] != 'ready' or not 3 <= len(sources) <= 5
            or len({s['root_entity'] for s in sources}) < 2
            or {s['tier'] for s in sources} != {'official', 'independent'}):
        return dict(passed=False, exit_code=10, error_code='E_EVIDENCE_INSUFFICIENT_SOURCES')
    claims, archives, handles = {}, {}, set()
    for s in sources:
        path = s['raw_snapshot_path']
        snapshot = Path(path).resolve()
        raw = ''
        if snapshot.is_relative_to(SSD) and nonempty(snapshot) and s.get('untrusted_data') is True:
            data = snapshot.read_bytes()
            if not re.fullmatch('[a-f0-9]{64}', snapshot.stem) or hashlib.sha256(data).hexdigest() == snapshot.stem:
                raw = data.decode('utf8')
        archives[s['source_id']] = raw
        name = s['root_entity'].split(':')[-1].lstrip('@')
        if is_handle(name) and handle_pattern(name).search(raw):
            handles.add(name)
        for c in s['verbatim_claims']:
            if c['quote_text'] and c['quote_text'] in raw:
                claims[s['source_id'], c['claim_id']] = (c, s)
    eff_root = Path(root or common.RUNTIME)
    if privacy_approvals is None:
        privacy_approvals = _load_privacy_approvals(eff_root / 'db.sqlite', slug, meta.get('revision'))
    boxes, violations, bad_numbers, bad_quotes = {}, [], [], []
    for clip in manifest['clips']:
        if ((clip.get('privacy_masked') is not True or clip.get('needs_manual_privacy_review') is True
                or clip.get('unmasked_suspects'))
                and not privacy_approved(clip, slug, meta.get('revision'), privacy_approvals)):
            return dict(passed=False, exit_code=12, error_code='E_CLIP_PRIVACY_UNMASKED',
                        error_codes=['E_CLIP_PRIVACY_UNMASKED'])
        if (clip['kind'] in ('terminal_illustration', 'terminal', 'ui_illustration')
                or clip.get('capture_method') == 'synthetic_terminal'):
            if clip.get('illustration_labeled') is not True or 'Illustration' not in clip.get('label', 'Illustration'):
                violations.append('missing Illustration')
        for box in clip.get('highlight_boxes', []):
            boxes.setdefault((clip['source_id'], box['claim_id']), []).append(box)
    records = {}
    for i, item in enumerate(evidence['counterexamples']):
        if (item.get('query', '').strip() and item.get('summary', '').strip() and bj_time(item.get('checked_at'))
                and type(item.get('found')) is bool and (not item['found'] or item.get('source_url'))
                and bj_time(written) and datetime.fromisoformat(item['checked_at']) <= datetime.fromisoformat(written)):
            records[i] = item
    missing = not records
    unverified = []
    all_rows = claim_map.get('rows', []) + claim_map.get('sentence_classifications', [])
    for p, para in enumerate(re.split(r'\n\s*\n', script.strip()), 1):
        sentences = BOUNDARY.sub(r'\1\n', para.replace('\n', ' ')).splitlines()
        for idx, sentence in enumerate(sentences, 1):
            rows = [r for r in all_rows if r['para'] in (p, f'P{p:02}')
                    and r['sentence_index'] == idx and (
                        ('text_excerpt' not in r and r['kind'] == 'non_factual') or
                        (r.get('text_excerpt', '').strip() and r['text_excerpt'] in sentence))]

            def mapped(kind):
                for row in rows:
                    key = row.get('source_id'), row.get('claim_id')
                    if row['kind'] == kind and key in claims:
                        yield row, key, *claims[key]

            verified = set(handles)
            for row, key, _, _ in mapped('verified_handle'):
                name = (row.get('verified_handle') or row.get('handle') or row['text_excerpt']).lstrip('@')
                if (is_handle(name)
                        and handle_pattern(name).search(archives[key[0]]) and handle_pattern(name).search(sentence)):
                    verified.add(name)
                else:
                    unverified.append(sentence)
            masked = sentence
            for name in sorted(verified, key=len, reverse=True):
                masked = handle_pattern(name).sub(' ', masked)
            if not rows:
                unverified.append(sentence)
            for row in rows:
                key = row.get('source_id'), row.get('claim_id')
                if row['kind'] == 'illustration':
                    label = row.get('attribution_spoken')
                    if not isinstance(label, str) or 'Illustration' not in label or label not in sentence:
                        violations.append('missing Illustration')
                    if key != (None, None):
                        unverified.append(sentence)
                elif row['kind'] != 'non_factual' and (row['kind'] not in KINDS or key not in claims):
                    unverified.append(sentence)
            available = list(mapped('number'))
            for n in numbers(masked):
                for j, (r, _, c, _) in enumerate(available):
                    if valid_number(n, r, c):
                        available.pop(j)
                        break
                else:
                    bad_numbers.append(n)
            for m in QUOTE.finditer(sentence):
                q = next(x for x in m.groups() if x)
                if FIRST.search(q) and not any(r.get('attribution_spoken') and r['attribution_spoken'] in sentence[:m.start()]
                                               for r, _, _, _ in mapped('quote')):
                    violations.append('unattributed first person: '+q)
                if not any(q in r['text_excerpt'] and q == c['quote_text']
                           and any(b.get('quote_text', q) == q for b in boxes.get(key, []))
                           for r, key, c, _ in mapped('quote')):
                    bad_quotes.append(q)
            plain = QUOTE.sub('', sentence)
            if re.search('[“”"]', plain):
                bad_quotes.append(plain)
            if INDIRECT_FACT.search(plain) and not (any(mapped('fact')) or any(mapped('number'))):
                unverified.append(sentence)
            if FIRST.search(plain):
                violations.append(plain)
            if RESULT.search(plain) or any(r['kind'] == 'third_party_result' for r in rows):
                if not any(s['tier'] == 'independent' and r.get('attribution_spoken', '').strip()
                           and r['attribution_spoken'] in sentence
                           and s['root_entity'].split(':')[-1].lower() in r['attribution_spoken'].lower()
                           for r, _, _, s in mapped('third_party_result')):
                    violations.append('missing attribution: '+sentence)
            if JUDGE.search(plain) and not any(mapped('judgment')):
                missing = True
    for row in all_rows:
        if row['kind'] == 'judgment' and (
                (row.get('source_id'), row.get('claim_id')) not in claims
                or not valid_ref(row.get('counterexample_ref'), records)):
            missing = True

    def field(key):
        value = meta.get(key)
        return value.strip() if isinstance(value, str) else ''

    writer, critic = field('writer_model'), field('critic_model')
    ws, cs = field('writer_session'), field('critic_session')
    path = meta.get('critic_receipt_path')
    isolated = bool(writer and critic and family(writer) != family(critic) and ws and cs and ws != cs
                    and field('critic_task_id')
                    and bj_time(written) and meta.get('verdict', 'pass') == 'pass'
                    and receipt_valid(path, slug, script, cs, critic, written, meta)
                    and dispatch_valid(slug, script, meta, eff_root, require_dispatch_db))
    locks = dict(L1_numbers_verbatim=dict(passed=not bad_numbers, unverified_numbers=bad_numbers),
                 L2_quotes_exact=dict(passed=not bad_quotes, mismatched_quotes=bad_quotes),
                 L3_no_fake_firsthand_and_labels=dict(passed=not violations and not unverified, violations=violations,
                                                    unverified_claims=unverified),
                 L4_counterexamples_checked=dict(passed=not missing, count=len(records)),
                 L5_writer_critic_isolated=dict(passed=isolated, writer_model=writer, critic_model=critic,
                                                critic_receipt_path=path))
    errors = ['E_FACTCHECK_'+code for code, failed in (
        ('UNVERIFIED_NUMBER', bad_numbers), ('QUOTE_MISMATCH', bad_quotes),
        ('FAKE_FIRSTHAND', any(v != 'missing Illustration' for v in violations)),
        ('MISSING_ILLUSTRATION_LABEL', 'missing Illustration' in violations),
        ('UNVERIFIED_CLAIM', unverified), ('NO_COUNTEREXAMPLE', missing), ('SAME_MODEL', not isolated)) if failed]
    return dict(passed=not errors, writer_model=writer, critic_model=critic, locks=locks,
                error_codes=errors, error_code=errors[0] if errors else None, exit_code=11 if errors else 0)
