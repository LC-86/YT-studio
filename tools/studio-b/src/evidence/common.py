import json
import re
import unicodedata
from datetime import datetime
from fractions import Fraction
from pathlib import Path
from zoneinfo import ZoneInfo

from src.paths import SSD, RUNTIME, check_root

BJ = ZoneInfo('Asia/Shanghai')


def guard(root=None):
    try:
        if SSD.stat().st_dev == SSD.parent.stat().st_dev:
            raise SystemExit(3)
        check_root(root or RUNTIME)
        if (Path(root or RUNTIME) / 'DISABLED').exists():
            raise SystemExit(0)
    except OSError:
        raise SystemExit(3)


def now():
    return datetime.now(BJ).isoformat(timespec='seconds')


def bj_time(value):
    try:
        return bool(isinstance(value, str) and re.fullmatch(
            r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?\+08:00', value)
            and datetime.fromisoformat(value).tzinfo is not None)
    except ValueError:
        return False


def save(path, data):
    payload = json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)
    for char in '<>&':
        payload = payload.replace(char, f'\\u{ord(char):04x}')
    path.write_text(payload + '\n', encoding='utf8')


VALUE = (r'[+−-]?[$€£¥]?(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+|\.[0-9]+)'
         r'(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?(?:%|×|[xXkKmMbBtT]\b)?')
TOKEN = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}|[vV][0-9]+(?:\.[0-9]+)+|' + VALUE + '(?:/' + VALUE +
                   r')*(?:\s+(?:percent|dollars?|times|x)\b)?', re.I)
SMALL = {w: i for i, w in enumerate(
    'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split())}
TENS = {w: i*10 for i, w in enumerate('twenty thirty forty fifty sixty seventy eighty ninety'.split(), 2)}
SCALES = dict(thousand=10**3, million=10**6, billion=10**9, trillion=10**12)
SPECIAL = dict(half=Fraction(1, 2), quarter=Fraction(1, 4), double=2, triple=3)
WORD = '(?:' + '|'.join([*SMALL, *TENS, *SCALES, 'hundred', *SPECIAL]) + ')'
SPOKEN = re.compile(r'\b(?!one\s+of\b)' + WORD + r'(?:[\s‐‑-]+(?:and\s+)?' + WORD +
                    r')*(?:[\s‐‑-]+(?:percent|dollars?|times|x))?\b', re.I)
UNITS = {'percent': '%', 'dollar': '$', 'dollars': '$', 'times': 'x', 'x': 'x'}


def extract_spoken_numbers(text):
    return [m.group() for m in SPOKEN.finditer(text)]


def _spoken_value(token):
    words = re.split(r'[\s‐‑-]+', token.lower())
    unit = UNITS.get(words[-1], '')
    if unit:
        words.pop()
    if len(words) == 1 and words[0] in SPECIAL:
        return SPECIAL[words[0]], unit or ('x' if words[0] in ('double', 'triple') else '')
    total, part, last_scale, previous = 0, 0, 10**15, ''
    for word in words:
        if word == 'and':
            if previous != 'hundred' and previous not in SCALES:
                return None
            continue
        if word in SCALES:
            if SCALES[word] >= last_scale or (not part and previous):
                return None
            last_scale = SCALES[word]
            total += (part or 1)*last_scale
            part = 0
        elif word == 'hundred':
            if (previous and previous not in SMALL) or part > 9 or previous == 'zero':
                return None
            part = (part or 1)*100
        elif word in SMALL or word in TENS:
            if previous in SMALL or (previous in TENS and not 0 < SMALL.get(word, 0) < 10):
                return None
            part += SMALL.get(word, TENS.get(word))
        else:
            return None
        previous = word
    return total+part, unit


def _normalize(text):
    return ''.join(str(unicodedata.decimal(c)) if c.isdecimal() else c
                   for c in unicodedata.normalize('NFKC', text)).replace('−', '-')


def numbers(text):
    # Preserve original spelling for the ledger and map compatibility expansions back to their spans.
    spans = [(m.start(), m.group()) for m in SPOKEN.finditer(text)]
    normalized, offsets = [], []
    for i, ch in enumerate(text):
        piece = _normalize(ch)
        if unicodedata.category(ch) in ('Nd', 'Nl', 'No') and not piece.isdecimal():
            spans.append((i, ch))
            piece = ' '
        normalized.append(piece)
        offsets.extend([i]*len(piece))
    for m in TOKEN.finditer(''.join(normalized)):
        spans.append((offsets[m.start()], text[offsets[m.start()]:offsets[m.end()-1]+1]))
    return [token for _, token in sorted(spans)]


def number_value(token):
    if SPOKEN.fullmatch(token):
        return _spoken_value(token)
    norm = _normalize(token)
    if re.fullmatch(r'[0-9]+⁄[1-9][0-9]*', norm):
        return Fraction(norm.replace('⁄', '/')), ''
    if unit := re.search(r'\s+(percent|dollars?|times|x)$', norm, re.I):
        base = number_value(norm[:unit.start()])
        if base is None or len(base) != 2 or base[1]:
            return None
        return base[0], UNITS[unit[1].lower()]
    if not TOKEN.fullmatch(norm):
        return None
    if '/' in norm:
        parts = tuple(number_value(p) for p in norm.split('/'))
        return None if None in parts else parts
    if norm.startswith(('v', 'V')) or re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}', norm):
        return norm, 'literal'
    m = re.fullmatch(r'([+-]?)([$€£¥]?)([0-9.]+(?:[eE]([+-]?[0-9]+))?)([%×xXkKmMbBtT]?)', norm.replace(',', ''))
    if not m or m[3].count('.') > 1 or len(norm) > 200 or abs(int(m[4] or 0)) > 1000:
        return None
    suffix = m[5].lower().replace('×', 'x')
    scale = {'k': 1000, 'm': 10**6, 'b': 10**9, 't': 10**12}.get(suffix)
    return Fraction(m[1]+m[3])*(scale or 1), m[2]+('' if scale else suffix)


def validate_episode_slug(slug):
    return isinstance(slug, str) and bool(re.fullmatch(
        r'ep(?:0[1-9]|[1-9][0-9]{1,2})-[a-z0-9]+(?:-[a-z0-9]+)*', slug))


def canonical_episode_key(slug):
    slug = slug.strip().lower()
    match = re.match(r'^ep0*([1-9][0-9]*)(?:-|$)', slug)
    return f'ep{int(match[1])}' if match else slug
