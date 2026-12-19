"""由 script_source.py 生成 voiceover.txt、claim_map.json、script.en.md，并本地预跑事实锁 L1–L4。
    python3 -I build_script.py <输出目录> [--check <studio-b 运行根>]"""
import json, re, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from script_source import PARAS, NUM

SLUG = 'ep17-gpt-live-1-2-is-here'
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
repo = HERE.parents[4]
sys.path.insert(0, str(repo / 'tools/studio-b'))
from src.evidence.common import numbers
from src.factcheck import BOUNDARY, JUDGE, INDIRECT_FACT, RESULT, FIRST, QUOTE

rows, paras, md, problems = [], [], ['# 第 17 期英文口播稿（script.en.md）', ''], []
used = {}
for p, (beat, intent, sents) in enumerate(PARAS, 1):
    pid = f'P{p:02}'
    text = ' '.join(s for s, _ in sents)
    split = BOUNDARY.sub(r'\1\n', text).splitlines()
    if split != [s for s, _ in sents]:
        problems.append(f'{pid} 分句不一致: {split}')
    for i, (s, marks) in enumerate(sents, 1):
        facts = []
        for m in marks:
            if m == 'n':
                rows.append(dict(para=pid, sentence_index=i, text_excerpt=s, kind='non_factual', source_id=None,
                                 claim_id=None, counterexample_ref=None, attribution_spoken=None))
            elif m.startswith('f:') or m.startswith('j:'):
                parts = m[2:].split(':')
                sid, cid = parts[0].split('/')
                facts.append((sid, cid))
                rows.append(dict(para=pid, sentence_index=i, text_excerpt=s, kind='fact' if m[0] == 'f' else 'judgment',
                                 source_id=sid, claim_id=cid,
                                 counterexample_ref=int(parts[1]) if m[0] == 'j' else None, attribution_spoken=None))
        explicit = {m[1:].split('=')[0]: m.split('=')[1] for m in marks if m.startswith('#')}
        for tok in numbers(s):
            ref = explicit.get(tok)
            if not ref:
                ref = next((f'{a}/{b}' for a, b in facts if f'{a}/{b}' in NUM.get(tok, [])), None) or (NUM.get(tok) or [None])[0]
            if not ref:
                problems.append(f'{pid}.{i} 数字无出处: {tok!r} in {s!r}')
                continue
            sid, cid = ref.split('/')
            rows.append(dict(para=pid, sentence_index=i, text_excerpt=tok, kind='number', source_id=sid, claim_id=cid,
                             written_value=tok, counterexample_ref=None, attribution_spoken=None))
        if JUDGE.search(s) and not any(m.startswith('j:') for m in marks):
            problems.append(f'{pid}.{i} 判断词无反例行: {s!r}')
        if INDIRECT_FACT.search(s) and not facts:
            problems.append(f'{pid}.{i} 间接事实词无出处: {s!r}')
        if RESULT.search(s) or FIRST.search(s) or QUOTE.search(s) or re.search('[“”"]', s):
            problems.append(f'{pid}.{i} 引语/亲测/实测词: {s!r}')
    paras.append(text)
    md += [f'## {pid} · {beat}', '', f'朗读意图：{intent}', '', '```text', text, '```', '']

script = '\n\n'.join(paras) + '\n'
(out / 'voiceover.txt').write_text(script, encoding='utf8')
(out / 'claim_map.json').write_text(json.dumps(dict(schema='studio_b.claim_map.v1', episode_slug=SLUG, rows=rows),
                                               ensure_ascii=False, indent=2) + '\n', encoding='utf8')
(out / 'script.en.md').write_text('\n'.join(md), encoding='utf8')
words = len(re.findall(r"[A-Za-z0-9]+(?:['’-][A-Za-z0-9]+)*", script))
beats = {}
for beat, _, sents in PARAS:
    beats[beat] = beats.get(beat, 0) + len(re.findall(r"[A-Za-z0-9]+(?:['’-][A-Za-z0-9]+)*", ' '.join(s for s, _ in sents)))
print('words', words, 'paras', len(paras), 'est_min', round(words / 176, 2))
print({k: f'{v} ({v/words:.0%})' for k, v in beats.items()})
sub = script.find('If you like breakdowns like this, subscribe.')
print('subscribe at', f"{len(re.findall(r'[A-Za-z0-9]+', script[:sub]))/words:.0%}")
for x in problems: print('!!', x)
if '--check' in sys.argv:
    root = Path(sys.argv[sys.argv.index('--check') + 1])
    from src import factcheck
    ev = json.loads((root / 'runs' / SLUG / 'evidence.json').read_text())
    rep = factcheck.check(script, ev, json.loads((out / 'claim_map.json').read_text()),
                          dict(schema='studio_b.clip_manifest.v1', episode_slug=SLUG, clips=[]),
                          dict(written_at='2026-12-19T23:59:00+08:00', revision=1), root=root)
    for k, v in rep['locks'].items():
        print(k, v['passed'], {a: b for a, b in v.items() if a != 'passed' and b})
