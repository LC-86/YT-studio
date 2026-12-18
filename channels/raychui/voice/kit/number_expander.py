"""英文稿 → 合成副本。只改口播读法，保留标点，不改字幕原稿。"""
from __future__ import annotations

import re
from pathlib import Path

ONES = 'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split()
TENS = '_ _ twenty thirty forty fifty sixty seventy eighty ninety'.split()
SCALES = {10**12: 'trillion', 10**9: 'billion', 10**6: 'million', 1000: 'thousand', 100: 'hundred'}
MONEY = {'$': 'dollar', '€': 'euro', '£': 'pound'}
MULTIPLIERS = {'K': 'thousand', 'M': 'million', 'B': 'billion', 'T': 'trillion'}
UNITS = {'%': 'percent', '×': 'times', 'x': 'times', '°C': 'degrees Celsius', '°F': 'degrees Fahrenheit',
         '°': 'degrees', 'dB': 'decibels', 'Hz': 'hertz', 'kHz': 'kilohertz', 'MHz': 'megahertz', 'GHz': 'gigahertz',
         'kg': 'kilograms', 'g': 'grams', 'km': 'kilometers', 'm': 'meters', 'cm': 'centimeters', 'mm': 'millimeters',
         'ms': 'milliseconds', 's': 'seconds', 'min': 'minutes', 'h': 'hours', 'GB': 'gigabytes', 'MB': 'megabytes',
         'TB': 'terabytes', 'mph': 'miles per hour', 'km/h': 'kilometers per hour'}


def cardinal(n: int) -> str:
    if n < 20:
        return ONES[n]
    if n < 100:
        return TENS[n // 10] + (' ' + ONES[n % 10] if n % 10 else '')
    for scale, name in SCALES.items():
        if n >= scale:
            q, r = divmod(n, scale)
            return cardinal(q) + ' ' + name + (' ' + cardinal(r) if r else '')


def ordinal(n: int) -> str:
    prefix, _, last = cardinal(n).rpartition(' ')
    suffix = {'one': 'first', 'two': 'second', 'three': 'third', 'five': 'fifth', 'eight': 'eighth',
              'nine': 'ninth', 'twelve': 'twelfth'}.get(last, last.removesuffix('y') + ('ieth' if last.endswith('y') else 'th'))
    return (prefix + ' ' + suffix).strip()


def read_mapping(path: Path) -> dict[str, str]:
    rules = {}
    for line in path.read_text().splitlines():
        if not line.lstrip().startswith('|'):
            continue
        cells = [v.strip(' `*') for v in line.strip().strip('|').split('|')]
        if len(cells) >= 2 and cells[0] and not re.fullmatch('[-: ]+', cells[0]) and cells[0] != '口播拼写':
            rules[cells[1]] = cells[0]
    return rules


NUMBER = re.compile(
    r'(?P<sign>(?<!\w)[−-])?(?P<cash>[$€£])?(?P<num>\d{1,3}(?:,\d{3})+|\d+)'
    r'(?:(?P<ord>st|nd|rd|th)\b|/(?P<den>\d+)|(?P<frac>(?:\.\d+)+))?'
    r'(?P<unit>\s?(?:' + '|'.join(map(re.escape, sorted(UNITS | MULTIPLIERS, key=len, reverse=True))) + r')(?![A-Za-z]))?')


def _say(m: re.Match) -> str:
    num, cash = m['num'].replace(',', ''), m['cash']
    n = int(num)
    unit = (m['unit'] or '').strip()
    frac = m['frac'] or ''
    text = cardinal(n)
    if m['ord']:
        text = ordinal(n)
    elif m['den']:
        den = int(m['den'])
        if den == 0:
            raise ValueError('分母不能是零')
        part = {2: 'half' if n == 1 else 'halves', 4: 'quarter' if n == 1 else 'quarters'}.get(den)
        text += ' ' + (part or ordinal(den) + ('s' if n != 1 else ''))
    elif frac:
        for digits in frac[1:].split('.'):
            text += ' point ' + ' '.join(ONES[int(c)] for c in digits)
    elif not cash and not unit and ',' not in m['num'] and 1700 <= n <= 2099 and not 2000 <= n < 2010:
        text = cardinal(n // 100) + (' hundred' if n % 100 == 0 else (' oh ' if n % 100 < 10 else ' ') + cardinal(n % 100))
    if unit in MULTIPLIERS:
        text += ' ' + MULTIPLIERS[unit]
    elif unit:
        label = UNITS[unit]
        if n == 1 and not frac and label.endswith('s') and unit not in ('x', '×'):
            label = label[:-1]
        text += ' ' + label
    if cash:
        if cash == '$' and not unit and re.fullmatch(r'\.\d\d', frac):
            cents = int(frac[1:])
            text = cardinal(n) + (' dollar' if n == 1 else ' dollars') if n or not cents else ''
            if cents:
                text += (' and ' if n else '') + cardinal(cents) + (' cent' if cents == 1 else ' cents')
        else:
            text += ' ' + MONEY[cash] + ('' if n == 1 and not frac and not unit else 's')
    return ('minus ' if m['sign'] else '') + text


def expand(text: str, mapping: dict[str, str] | None = None) -> str:
    if mapping:
        # 一次最长匹配，不把已展开的读法再次套表。
        rules = {k.lower(): v for k, v in mapping.items() if k}
        pattern = '|'.join(map(re.escape, sorted(rules, key=len, reverse=True)))
        if pattern:
            text = re.sub(r'(?<!\w)(?:' + pattern + r')(?!\w)', lambda m: rules[m[0].lower()], text, flags=re.I)
    text = re.sub(r'(?<=[A-Za-z])-(?=\d)', ' ', text)
    text = re.sub(r'\bv(?=\d+\.)', 'version ', text, flags=re.I)
    text = re.sub(r'(?<=\d)[–-](?=\d)', ' to ', text)
    text = re.sub(r'(?<!\w)\.(?=\d)', '0.', text)
    text = NUMBER.sub(lambda m: _say(m) + (' ' if m.end() < len(text) and text[m.end()].isalpha() else ''), text)
    text = text.translate(str.maketrans({'&': ' and ', '+': ' plus ', '=': ' equals ', '×': ' times ', '%': ' percent ', '@': ' at '}))
    return ' '.join(text.split())


def spoken_words(text: str) -> int:
    return len(re.findall(r"[a-zA-Z0-9]+(?:['’][a-zA-Z]+)*", text))


def paragraphs(path: Path) -> list[str]:
    text = path.read_text(encoding='utf-8-sig').strip()
    parts = text.splitlines() if re.match(r'^P\d+\t', text) else re.split(r'\n\s*\n', text)
    return [re.sub(r'^P\d+\t', '', p).strip() for p in parts if p.strip()]
