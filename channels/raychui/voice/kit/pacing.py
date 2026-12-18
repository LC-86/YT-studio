"""从 P01-*.wav 等原条选条，保留天然尾音和气口，不在句内补零。"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

from .master import ffmpeg, probe
from .number_expander import expand, paragraphs, read_mapping, spoken_words

WPM_BAND = (175., 190.)
TEMPO_LIMIT = (.97, 1.03)
VALLEY = 10 ** (-70 / 20)
RATE = 24000


def tempo_for(wpm: float) -> float:
    if WPM_BAND[0] <= wpm <= WPM_BAND[1]:
        return 1.
    if not WPM_BAND[0] / TEMPO_LIMIT[1] <= wpm <= WPM_BAND[1] / TEMPO_LIMIT[0]:
        raise ValueError(f'{wpm:.2f} WPM 不能靠微调挽救，需重录')
    # 能进带时给 atempo 帧舍入留少量余量。最终仍按采样数复验。
    target = 189.5 if wpm > 190 else 175.5
    return min(1.03, max(.97, target / wpm))


def valley(samples: np.ndarray, rate: int, cut: float) -> bool:
    i, n = round(cut * rate), round(.01 * rate)
    if i < n or i + n > len(samples):
        return False
    return all(np.mean(block.astype(float) ** 2, axis=0).max() <= VALLEY ** 2
               for block in (samples[i-n:i], samples[i:i+n]))


def synthesize(texts, takes, worker, model, ref_audio, ref_text, count, python=sys.executable):
    """兼容本地 tts_worker.py synth 协议。模型、参考音和参数均参与缓存指纹。"""
    takes.mkdir(parents=True, exist_ok=True)
    reference = hashlib.sha256(ref_audio.read_bytes()).hexdigest()
    job = dict(model=str(model), ref_audio=str(ref_audio), ref_text=ref_text.read_text().strip(), items=[])
    for i, text in enumerate(texts, 1):
        key = f'P{i:02d}'
        specs = []
        for k in range(1, count + 1):
            seed = 7300 + 313 * k + i
            temp = .82 if k == 1 else round(.73 + .025 * (k % 5), 3)
            data = json.dumps([str(model), reference, job['ref_text'], text, seed, temp])
            fingerprint = hashlib.sha256(data.encode()).hexdigest()[:16]
            specs.append(dict(seed=seed, temperature=temp, out=str(takes / f'{key}-k{k}-{fingerprint}.wav')))
        job['items'].append(dict(id=key, text=text, takes=specs))
    with tempfile.TemporaryDirectory(dir=takes) as tmp:
        path = Path(tmp) / 'job.json'
        path.write_text(json.dumps(job))
        subprocess.run([python, '-I', '-B', worker, 'synth', path], check=True,
                       env={**os.environ, 'HF_HUB_OFFLINE': '1', 'TMPDIR': tmp})
    return [[Path(spec['out']) for spec in row['takes']] for row in job['items']]


def choose(key, words, paths):
    candidates = []
    for path in paths:
        duration = probe(path)['duration']
        if duration <= 0:
            continue
        raw = 60 * words / duration
        try:
            factor = tempo_for(raw)
        except ValueError:
            continue
        candidates.append((factor != 1., abs(raw - 182), path, factor, duration, raw))
    for _, _, path, factor, duration, raw in sorted(candidates):
        filters = 'anull' if factor == 1 else f'atempo={factor}'
        data = ffmpeg('-i', path, '-af', filters, '-ar', str(RATE), '-ac', '1', '-f', 'f32le', '-').stdout
        samples = np.frombuffer(data, '<f4')
        length = len(samples) / RATE
        final = words * 60 / length
        if WPM_BAND[0] <= final <= WPM_BAND[1] and .97 <= duration / length <= 1.03:
            return samples, dict(take_file=str(path.resolve()), take_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                                 take_dur=duration, tempo=factor, raw_wpm=raw, final_wpm=final, breaths=[])
    raise ValueError(f'{key} 无合规候选，请补录（175–190 WPM，倍率 0.97–1.03）')


def assemble(texts: list[str], candidates: list[list[Path]], out: Path):
    if not texts:
        raise ValueError('请提供非空英文稿')
    picks, track = {}, []
    pos = 0
    for i, (text, paths) in enumerate(zip(texts, candidates, strict=True), 1):
        key = f'P{i:02d}'
        samples, pick = choose(key, spoken_words(text), paths)
        if track:
            n = RATE // 100
            window = np.concatenate((track[-1][-n:], samples[:n]))
            if not valley(window, RATE, .01) or np.abs(window).max() > VALLEY:
                raise ValueError(f'{key} 接口不在 -70 dBFS 真静谷，需换条')
            pick['breaths'].append(dict(cut_sec=pos / RATE))
        track.append(samples)
        picks[key] = dict(**pick, start=pos / RATE, end=(pos + len(samples)) / RATE)
        pos += len(samples)
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        pcm = Path(tmp) / 'track.f32'
        with pcm.open('wb') as f:
            for seg in track:
                f.write(seg)
        ffmpeg('-f', 'f32le', '-ar', str(RATE), '-ac', '1', '-i', pcm, '-c:a', 'pcm_s24le', out / 'full.wav')
    (out / 'picks.json').write_text(json.dumps(picks, indent=2))
    (out / 'synth-copy.txt').write_text(''.join(f'{key}\t{text}\n' for key, text in zip(picks, texts)))
    return picks


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for key in ('script', 'takes', 'out', 'mapping', 'worker', 'model', 'ref-audio', 'ref-text'):
        ap.add_argument('--' + key, type=Path, required=key in ('script', 'takes', 'out'))
    ap.add_argument('--count', type=int, default=3)
    ap.add_argument('--python', default=sys.executable)
    args = ap.parse_args()
    mapping = args.mapping or args.script.with_name('口播拼写映射表.md')
    rules = read_mapping(mapping) if mapping.exists() or args.mapping else {}
    texts = [expand(p, rules) for p in paragraphs(args.script)]
    if args.worker:
        if not all([args.model, args.ref_audio, args.ref_text]):
            ap.error('--worker 需要 --model --ref-audio --ref-text')
        paths = synthesize(texts, args.takes, args.worker, args.model, args.ref_audio, args.ref_text, args.count, args.python)
    else:
        paths = [list(args.takes.glob(f'P{i:02d}-*.wav')) for i in range(1, len(texts)+1)]
    assemble(texts, paths, args.out)


if __name__ == '__main__':
    main()
