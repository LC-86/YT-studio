"""按交付物独立重测声音，不使用 picks 自报的语速、响度或静谷电平。"""
from __future__ import annotations

import ast
import difflib
import hashlib
import itertools
import json
import operator
import math
import re
import sys
import tempfile
from pathlib import Path

import numpy as np
from workroot import work_root

sys.path.append(str(Path(__file__).resolve().parents[2]))
from voice.kit.master import ffmpeg, measure, probe
from voice.kit.number_expander import expand, paragraphs, read_mapping, spoken_words
from voice.kit.pacing import valley

SCHEMA = 'raychui.sound_gate.v1'


def number(value):
    if isinstance(value, bool) or not math.isfinite(float(value)):
        raise ValueError(f'非法数值：{value}')
    return float(value)


def outro_start(route):
    for key in ('outro_start', 'outroStart'):
        if key in route:
            return number(route[key])
    if 'outro' in route:
        return number(route['outro']['start'])
    for track in route.get('audio', []):
        if 'outro' in track.get('src', '').lower() or track.get('kind') == 'outro':
            return number(track['at'])
    raise ValueError('route.json 缺少片尾起点（outro_start 或 audio 中的 outro.at）')


def timeline(data):
    rows = []
    if isinstance(data, dict) and 'sentences' in data:
        for i, sentence in enumerate(data['sentences']):
            for line in sentence.get('lines', [sentence.get('words', [])]):
                rows.extend((i, w) for w in line)
    else:
        words = data if isinstance(data, list) else data['words']
        sid = 0
        for w in words:
            rows.append((w.get('sentence', w.get('sentence_id', w.get('sentenceId', sid))), w))
            if re.search(r'[.!?]["”]*$', w.get('text', w.get('word', ''))):
                sid += 1
    result = []
    for sid, w in rows:
        start, end = number(w['start']), number(w['end'])
        if start < 0 or end < start or (result and start < result[-1]['start']):
            raise ValueError(f'逐词时间倒置：{start}–{end}')
        result.append(dict(start=start, end=end, text=w.get('text', w.get('word', '')), sid=sid))
    if not result:
        raise ValueError('逐词表为空')
    return result


def boundaries(paras, words):
    # anchors 通常一一对应；旧稿含显示词合并（例如 twenty percent → 20%），只用词面锚定段界。
    tokens = [[v for v in p.split() if re.search('[a-zA-Z0-9]', v)] for p in paras]
    ends = np.cumsum([len(row) for row in tokens]).tolist()
    if len(paras) == 1 or ends[-1] == len(words):
        return [0, *ends[:-1], len(words)]
    norm = lambda t: re.sub(r'[^a-z0-9]', '', t.lower())
    script = [norm(t) for row in tokens for t in row]
    timed = [norm(w['text']) for w in words]
    matcher = difflib.SequenceMatcher(None, script, timed, autojunk=False)
    if matcher.ratio() < .65:
        raise ValueError('原稿和逐词表不匹配，无法按段对齐')
    blocks = matcher.get_matching_blocks()
    cuts = []
    for end in ends[:-1]:
        a, b, size = next(block for block in blocks if block.a + block.size >= end)
        cuts.append(b + end - a)
    return [0, *cuts, len(words)]


def check_wpm(paras, words, rules, synth, report, fail):
    cuts = boundaries(paras, words)
    segments = report['segments']
    for i, text in enumerate(paras):
        key = f'P{i+1:02d}'
        group = words[cuts[i]:cuts[i+1]]
        count = spoken_words(expand(text, rules))
        if not count or not group or group[-1]['end'] <= group[0]['start']:
            raise ValueError(f'{key} 缺少口播词或有效时长')
        start, end = group[0]['start'], group[-1]['end']
        wpm = 60 * count / (end - start)
        segments[key] = dict(start=start, end=end, words=count, wpm=wpm, numbers=len(re.findall(r'\d+(?:\.\d+)*', text)))
        if count >= 25 and not 175 <= wpm <= 190:
            fail('S1_WPM_OUT_OF_RANGE', segment=key, wpm=wpm)
        if synth is not None:
            actual = spoken_words(expand(synth[i])) if i < len(synth) else 0
            if abs(count - actual) > 1:
                report['warnings'].append(dict(segment=key, script_words=count, synth_words=actual))
    if synth is not None and len(synth) != len(paras):
        report['warnings'].append(dict(script_segments=len(paras), synth_segments=len(synth)))
    total = sum(v['words'] for v in segments.values())
    duration = words[-1]['end'] - words[0]['start']
    if duration <= 0:
        raise ValueError('正文时长无效')
    report.update(words=total, duration=duration, wpm=60 * total / duration)
    if not 175 <= report['wpm'] <= 190:
        fail('S1_WPM_OUT_OF_RANGE', segment='body', wpm=report['wpm'])


def scan_scripts(root, fail):
    """只解析，不执行脚本。无法静态核实的动态倍率也不放过。"""
    for path in sorted(root.rglob('*')):
        if path.suffix not in ('.py', '.sh', '.command', '.js', '.ts') or not path.is_file():
            continue
        source = path.read_text()
        if path.suffix == '.py':
            tree = ast.parse(source, filename=str(path))
            constants = {n.targets[0].id: n.value.value for n in ast.walk(tree) if isinstance(n, ast.Assign)
                         and isinstance(n.targets[0], ast.Name) and isinstance(n.value, ast.Constant)
                         and isinstance(n.value.value, (float, int))}
            for node in ast.walk(tree):
                if isinstance(node, ast.JoinedStr) and 'atempo' in ast.unparse(node):
                    for part in node.values:
                        if isinstance(part, ast.FormattedValue) and isinstance(part.value, ast.Name) and part.value.id in constants:
                            source = re.sub(r'\{' + part.value.id + r'(?::[^}]+)?\}', str(constants[part.value.id]), source)
        for i, line in enumerate(source.splitlines(), 1):
            line = line.split('#')[0].lower()
            if re.search(r'\b(?:asetrate|rubberband)\b', line):
                fail('S2_ATEMPO_OUT_OF_RANGE', file=path.name, line=i, reason='禁止隐藏变速')
            factors = []
            for match in re.finditer(r'\batempo\s*=\s*(?:tempo\s*=\s*)?[\'\"]?([^,;\s\'\"\]]*)', line):
                try:
                    factors.append(number(match[1]))
                except ValueError:
                    factors.append(0.)
            if not tempo_allowed(factors):
                fail('S2_ATEMPO_OUT_OF_RANGE', file=path.name, line=i, reason='倍率越界或动态倍率不可验证')


def tempo_allowed(factors):
    # 即使最后又抵消回来，中间任何一步也不能越界。
    return all(.97 <= v <= 1.03 for v in itertools.chain(factors, itertools.accumulate(factors, operator.mul)))


def find_take(root, takes, pick):
    if not pick.get('take_file'):
        return None
    name = Path(pick['take_file'])
    for folder in [takes, root / 'takes', root]:
        if folder is not None:
            path = folder / name
            if path.suffix.lower() == '.wav' and path.is_file():
                return path
    return None


def check_picks(root, takes, picks, report, fail):
    raw, breaths = {}, []
    segments = report['segments']
    for key in sorted(segments.keys() - picks.keys()):
        fail('S2_ATEMPO_OUT_OF_RANGE', segment=key, reason='缺选条记录')
    ordered = list(segments.values())
    bounds = {key: (ordered[i-1]['end'] if i else 0, ordered[i+1]['start'] if i+1 < len(ordered) else report['outro_start'])
              for i, key in enumerate(segments)}
    for key, pick in picks.items():
        seg = segments.get(key)
        if seg is None:
            raise ValueError(f'picks.json 多余段号：{key}')
        values = pick.get('tempo', pick.get('atempo', pick.get('tempo_chain', pick.get('tempos'))))
        if values is None:
            fail('S2_ATEMPO_OUT_OF_RANGE', segment=key, reason='缺少 tempo')
            values = 1
        chain = pick.get('tempo_chain', pick.get('tempos', values))
        chain = [number(v) for v in (chain if isinstance(chain, list) else [chain])]
        cumulative = math.prod(chain)
        declared = cumulative if isinstance(values, list) else number(values)
        tests = [declared] + [number(pick[k]) for k in ('cumulative_tempo', 'tempo_total', 'total_tempo') if k in pick]
        if 'atempo' in pick and not isinstance(pick['atempo'], list):
            tests.append(number(pick['atempo']))
        seg['tempo'] = cumulative
        if not chain or not tempo_allowed(chain) or any(not .97 <= v <= 1.03 for v in tests):
            fail('S2_ATEMPO_OUT_OF_RANGE', segment=key, factors=chain, declared=tests)
        start, end = number(pick.get('start', seg['start'])), number(pick.get('end', seg['end']))
        if start < 0 or end <= start:
            raise ValueError(f'{key} 选条起止无效')
        # 允许原条保留自然头尾；不能伪造整段起止来掩盖大幅变速。
        if max(abs(start - seg['start']), abs(end - seg['end'])) > .2:
            fail('S2_ATEMPO_OUT_OF_RANGE', segment=key, reason='选条起止与逐词表相差超过 0.2 秒')
        rate, trim = 24000, pick.get('trim_samples')
        duration = number(pick['take_dur']) if 'take_dur' in pick else None
        path = find_take(root, takes, pick)
        if not path and pick.get('take_sha256'):
            fail('S2_ATEMPO_OUT_OF_RANGE', segment=key, reason='缺少带指纹的原条，无法复验')
        if path:
            raw[key] = path
            info = probe(path)
            rate = info['rate']
            if pick.get('take_sha256') and hashlib.sha256(path.read_bytes()).hexdigest() != pick['take_sha256']:
                fail('S2_ATEMPO_OUT_OF_RANGE', segment=key, reason='原条指纹不符')
            if duration is not None and abs(duration - info['duration']) > .002:
                fail('S2_ATEMPO_OUT_OF_RANGE', segment=key, reason='原条时长不符')
            duration = info['duration']
        if trim:
            a, b = trim
            if a < 0 or b <= a or (duration and b > round(rate * duration) + 1):
                raise ValueError(f'{key} 原条裁切范围无效')
            duration = (b-a) / rate
        added = 0.
        for item in pick.get('breaths', []):
            if not isinstance(item, dict):
                item = {'cut_sec': item}
            if 'cut_take_sec' in item or 'sentence_pad_at_take_sec' in item:
                sec = number(item.get('cut_take_sec', item.get('sentence_pad_at_take_sec')))
                cut = start + (sec - (trim[0] / rate if trim else 0)) / (cumulative or 1) + added
                if path:
                    wav = ffmpeg('-ss', str(max(0, sec - .01)), '-i', path, '-t', '0.02', '-f', 'f32le', '-').stdout
                    window = np.frombuffer(wav, '<f4').reshape(-1, info['channels'])
                    if not valley(window, rate, .01):
                        fail('S4_NOT_TRUE_VALLEY', segment=key, take_sec=sec)
            else:
                cut = number(item.get('cut_sec', item.get('cut', item.get('at'))))
            if not bounds[key][0] <= cut <= bounds[key][1]:
                fail('S4_NOT_TRUE_VALLEY', segment=key, cut=cut, reason='切点不在申报段')
            breaths.append(cut)
            extra = number(item.get('added', 0))
            if extra < 0:
                raise ValueError('补入时长不能为负数')
            added += extra
        if duration is not None:
            paced = end - start - added
            if paced <= 0:
                raise ValueError(f'{key} 变速后时长无效')
            inferred = duration / paced
            seg['measured_tempo'] = inferred
            # ffmpeg atempo 以音频帧收尾，核对申报值允许一帧偏差；硬上下限不放宽。
            if not .97 <= inferred <= 1.03 or abs(duration - paced * cumulative) > .04:
                fail('S2_ATEMPO_OUT_OF_RANGE', segment=key, measured=inferred, declared=cumulative)
    report['breaths'] = breaths
    return raw


def silent_runs(samples, rate, digital):
    """分块但不截断跨块静音。多声道须同时静音，不能先混单声道抵消。"""
    minimum = math.ceil(rate * (.002 if digital else .020))
    first = None
    for offset in range(0, len(samples), rate * 10):
        block = samples[offset:offset + rate * 10]
        mask = (block == 0 if digital else np.abs(block) < 10 ** (-85 / 20)).all(axis=1)
        edges = np.flatnonzero(np.diff(mask, prepend=first is not None))
        for i in edges:
            pos = offset + int(i)
            if first is None:
                first = pos
            else:
                if pos - first >= minimum:
                    yield first / rate, pos / rate
                first = None
    if first is not None and len(samples) - first >= minimum:
        yield first / rate, len(samples) / rate


def detect(path):
    p = ffmpeg('-i', path, '-map', '0:a:0', '-af', 'silencedetect=noise=-70dB:d=0.02', '-f', 'null', '-')
    text = p.stderr.decode(errors='replace')
    starts = re.findall(r'silence_start: (\S+)', text)
    ends = re.findall(r'silence_end: (\S+)', text)
    return [(number(a), number(b)) for a, b in zip(starts, ends, strict=True)]


def check_silence(master, film, words, report, fail):
    sentences = []
    for w in words:
        if sentences and sentences[-1][0] == w['sid']:
            sentences[-1][2] = max(sentences[-1][2], w['end'])
        else:
            sentences.append([w['sid'], w['start'], w['end']])
    primary = master or film
    cuts = report['breaths']
    for path in dict.fromkeys([primary, film]):
        info = probe(path)
        rate = info['rate']
        if info['duration'] + .03 < words[-1]['end']:
            raise ValueError(f'{path.name} 短于正文')
        with tempfile.TemporaryDirectory(dir=work_root()) as tmp:
            pcm = Path(tmp) / 'decoded.f32'
            ffmpeg('-i', path, '-map', '0:a:0', '-f', 'f32le', pcm)
            samples = np.memmap(pcm, mode='r', dtype='<f4').reshape(-1, info['channels'])
            for a, b in silent_runs(samples, rate, path.suffix.lower() == '.wav'):
                if any(a < end and b > start for _, start, end in sentences):
                    fail('S3_INTRA_SENTENCE_SILENCE', source=path.name, start=a, end=b)
            if path == primary:
                for cut in cuts:
                    if not valley(samples, rate, cut) or any(start < cut < end for _, start, end in sentences):
                        fail('S4_NOT_TRUE_VALLEY', cut=cut)
            del samples
    intervals = report['silences'] = detect(primary)
    for cut in cuts:
        if not any(a <= cut <= b for a, b in intervals):
            fail('S4_SILENCEDETECT_MISMATCH', cut=cut)
    for a, b in intervals:
        if not any(a <= cut <= b for cut in cuts) and any(a < w['end'] + .03 and b > w['start'] - .03 for w in words):
            fail('S4_SILENCEDETECT_MISMATCH', start=a, end=b)


def check_loudness(film, split, report, fail):
    levels = report['loudness'] = dict(body=measure(film, 0, split), outro=measure(film, split))
    for part, v in levels.items():
        if abs(v['lufs'] + 14) > .5:
            fail('S5_LOUDNESS_OUT_OF_RANGE', part=part, **v)
        if v['dbtp'] is not None and v['dbtp'] > -1.2:
            fail('S5_TRUE_PEAK_EXCEEDED', part=part, **v)
    delta = report['delta_lu'] = round(abs(levels['body']['lufs'] - levels['outro']['lufs']), 4)
    if delta > .8:
        fail('S5_OUTRO_DELTA_EXCEEDED', delta=delta)


def first(*paths):
    return next((p for p in paths if p.is_file()), None)


def inspect(args):
    root = args.narration or (args.film.parent if args.film else Path.cwd())
    script = args.script or first(root / 'voiceover.txt', root / '英文配音稿.txt', root / 'script.txt')
    if not script:
        raise ValueError('请指定 --script 英文稿件')
    words_path = args.words or root / 'words.json'
    route = args.route or words_path.with_name('route.json')
    split = outro_start(json.loads(route.read_text()))
    master = first(*(root / name for name in ('voice-master.wav', 'master.wav', 'full.wav', 'voiceover.wav')))
    film = args.film or first(root / 'final.mp4', root / 'final.wav') or master
    if args.ref_film and not args.ref_film.is_file():
        raise ValueError('参照成片不存在')
    if not film or not 0 < split < probe(film)['duration']:
        raise ValueError('需要包含正文与片尾的 --film；请核对片尾起点')
    mapping = args.mapping or first(*(folder / '口播拼写映射表.md' for folder in
                                     (script.parent, root, words_path.parent, words_path.parent.parent)))
    rules = read_mapping(mapping) if mapping else {}
    rows = timeline(json.loads(words_path.read_text()))
    words = [w for w in rows if w['start'] < split]
    if not words or words[-1]['end'] > split:
        raise ValueError('片尾起点与正文逐词表冲突')
    paras = paragraphs(script)
    # 兼容原稿末尾也附了固定片尾的导出；不能按自报的 picks 段数截掉慢段。
    if len(rows) > len(words):
        tail = ' '.join(w['text'] for w in rows[len(words):]).strip()
        joined = ' '.join(' '.join(p.split()) for p in paras)
        if tail and len(joined.split()) >= len(rows) and joined.endswith(' ' + tail):
            remaining = len(tail.split())
            while remaining:
                tokens = paras.pop().split()
                if remaining < len(tokens):
                    paras.append(' '.join(tokens[:-remaining]))
                remaining = max(0, remaining - len(tokens))
    if not paras:
        raise ValueError('正文为空')
    picks = json.loads((root / 'picks.json').read_text())
    if isinstance(picks, list):
        keyed = {p.get('id', f'P{i:02d}'): p for i, p in enumerate(picks, 1)}
        if len(keyed) != len(picks):
            raise ValueError('选条段号重复')
        picks = keyed
    synth = root / 'synth-copy.txt'
    report = dict(schema=SCHEMA, errors=[], warnings=[], segments={}, outro_start=split)

    def fail(code, **details):
        report['errors'].append(dict(code=code, **details))

    check_wpm(paras, words, rules, paragraphs(synth) if synth.exists() else None, report, fail)
    raw = check_picks(root, args.takes, picks, report, fail)
    for folder in sorted({root, args.scripts} - {None}):
        if not folder.is_dir():
            raise ValueError(f'找不到脚本目录：{folder}')
        scan_scripts(folder, fail)
    check_silence(master, film, words, report, fail)
    check_loudness(film, split, report, fail)
    report['checks'] = {f'S{i}': not any(e['code'].startswith(f'S{i}_') for e in report['errors']) for i in range(1, 6)}
    report['passed'] = not report['errors']
    if args.page:
        from .audio_compare import build
        build(args.page, film, args.ref_film, report, raw)
    return report


def main(args):
    try:
        report = inspect(args)
        payload = json.dumps(report, ensure_ascii=False, allow_nan=False, indent=2)
        if args.report:
            args.report.mkdir(parents=True, exist_ok=True)
            (args.report / 'sound.json').write_text(payload + '\n')
        print(payload)
        return int(not report['passed'])
    except (OSError, ValueError, TypeError, KeyError, IndexError, AttributeError, SyntaxError, OverflowError) as err:
        print(json.dumps(dict(schema=SCHEMA, passed=False, input_error=str(err)), ensure_ascii=False))
        return 2
