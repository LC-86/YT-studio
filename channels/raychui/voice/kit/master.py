"""正文和片尾独立校准，再拼接。可选复制纯视频流；不重编码画面。"""
from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
import tempfile
from pathlib import Path

TARGET = -14.0
# 交付物 S5 红线；LIMIT 是给有损编码留余量的制作目标，不是验收线。
TOLERANCE = .5
MAX_TRUE_PEAK = -1.2
MAX_OUTRO_DELTA = .8
LIMIT = -1.35
CHAIN = ('aresample=48000:filter_size=64,highpass=f=40,equalizer=f=70:t=o:w=1.2:g=9,'
         'equalizer=f=500:t=o:w=1:g=-4,equalizer=f=2000:t=o:w=1:g=3.5,highshelf=f=4500:g=-4,'
         'equalizer=f=11000:t=o:w=1:g=-8,deesser=i=0.15,acompressor=threshold=-24dB:ratio=2:attack=15:release=200:makeup=2')


def run(*args) -> subprocess.CompletedProcess:
    p = subprocess.run(args, capture_output=True)
    if p.returncode:
        raise ValueError(f'{args[0]}: {p.stderr.decode(errors="replace")[-1600:]}')
    return p


def ffmpeg(*args) -> subprocess.CompletedProcess:
    return run('ffmpeg', '-nostdin', '-hide_banner', '-nostats', '-y', *args)


def probe(path: Path) -> dict:
    data = json.loads(run('ffprobe', '-v', 'error', '-select_streams', 'a:0', '-show_entries',
                          'stream=sample_rate,channels,duration:format=duration', '-of', 'json', path).stdout)
    if not data['streams']:
        raise ValueError(f'文件无音轨：{path}')
    s = data['streams'][0]
    return dict(rate=int(s['sample_rate']), channels=int(s['channels']),
                duration=float(s.get('duration') or data['format']['duration']))


def measure(path: Path, start=0., end=None, *, frame_log=None) -> dict:
    trim = f'atrim=start={start}' + (f':end={end}' if end is not None else '')
    level = 'verbose' if frame_log is None else 'info'
    p = ffmpeg('-i', path, '-map', '0:a:0', '-af', trim + f',asetpts=PTS-STARTPTS,ebur128=peak=true:framelog={level}', '-f', 'null', '-')
    log = p.stderr.decode(errors='replace')
    if frame_log is not None:
        frame_log.extend(line for line in log.splitlines() if 'FTPK:' in line)
    summary = log.split('Summary:')[-1]
    i = re.search(r'I:\s+([-\d.]+) LUFS', summary)
    tp = re.search(r'Peak:\s+([-\d.]+|-inf) dBFS', summary)
    if not i or not tp:
        raise ValueError(f'ebur128 无法测量：{summary[-500:]}')
    peak = float(tp[1])
    return dict(lufs=float(i[1]), dbtp=peak if math.isfinite(peak) else None)


def outro_time(route):
    for key in ('outro_start', 'outroStart'):
        if key in route:
            return route[key]
    if 'outro' in route:
        return route['outro']['start']
    for track in route.get('audio', []):
        if 'outro' in track.get('src', '').lower() or track.get('kind') == 'outro':
            return track['at'] if 'at' in track else track['start']
    return None


def check_levels(levels, fail):
    """G_SOUND_MASTER 和开渲前模拟共用判定，单段自查不虚构片尾。"""
    for part, v in levels.items():
        if abs(v['lufs'] - TARGET) > TOLERANCE:
            fail('S5_LOUDNESS_OUT_OF_RANGE', part=part, **v)
        if v['dbtp'] is not None and v['dbtp'] > MAX_TRUE_PEAK:
            fail('S5_TRUE_PEAK_EXCEEDED', part=part, **v)
    if 'outro' in levels:
        delta = round(abs(levels['body']['lufs'] - levels['outro']['lufs']), 4)
        if delta > MAX_OUTRO_DELTA:
            fail('S5_OUTRO_DELTA_EXCEEDED', delta=delta)
        return delta


def calibrate(source: Path, out: Path, *, voice_chain=False, ceiling=LIMIT) -> dict:
    if ceiling > LIMIT:
        raise ValueError('限幅器上限为 -1.35 dB')
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        base = Path(tmp) / 'base.wav'
        ffmpeg('-i', source, '-map', '0:a:0', '-af', CHAIN if voice_chain else 'anull',
               '-ar', '48000', '-ac', '2', '-c:a', 'pcm_f32le', base)
        gain = TARGET - measure(base)['lufs']
        for _ in range(12):
            filters = (f'volume={gain}dB,aresample=192000,alimiter=limit={10**(ceiling/20)}:level=0:latency=1,'
                       'aresample=48000')
            candidate = Path(tmp) / 'limited.wav'
            ffmpeg('-i', base, '-af', filters, '-c:a', 'pcm_s24le', candidate)
            levels = measure(candidate)
            if levels['dbtp'] is None:
                raise ValueError(f'全静音：{source}')
            if levels['dbtp'] > -1.3:
                ceiling -= .2
            elif abs(TARGET - levels['lufs']) <= .05:
                candidate.replace(out)
                return dict(**levels, gain=gain, limiter=ceiling)
            gain += TARGET - levels['lufs']
    raise ValueError(f'校准失败：{source} {levels}')


def master(body: Path, outro: Path, out: Path, *, video=None, voice_chain=False) -> dict:
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        a, b = (Path(tmp) / name for name in ('body.wav', 'outro.wav'))
        candidate = Path(tmp) / ('final.mp4' if video else 'final.wav')
        # 有损编码可能回弹。达不到目标直接拒交，不把失败的文件覆盖到成品上。
        for attempt in range(4):
            ceiling = LIMIT - .25 * attempt
            calibrate(body, a, voice_chain=voice_chain, ceiling=ceiling)
            calibrate(outro, b, voice_chain=voice_chain, ceiling=ceiling)
            split = probe(a)['duration']
            mux = ['-i', video, '-map', '2:v:0', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k'] if video else ['-c:a', 'pcm_s24le']
            ffmpeg('-i', a, '-i', b, *mux, '-filter_complex', '[0:a][1:a]concat=n=2:v=0:a=1[mix]', '-map', '[mix]', candidate)
            levels = [measure(candidate, 0, split), measure(candidate, split)]
            if all(abs(v['lufs'] - TARGET) <= .2 and v['dbtp'] is not None and v['dbtp'] <= MAX_TRUE_PEAK for v in levels):
                candidate.replace(out)
                return dict(outro_start=split, body=levels[0], outro=levels[1])
        raise ValueError(f'封装后响度或真峰值不合规：{levels}')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    for key in ('body', 'outro', 'out', 'video'):
        ap.add_argument('--' + key, type=Path, required=key != 'video')
    ap.add_argument('--voice-chain', action='store_true', help='对未处理的旁白应用频道 EQ 和压缩')
    print(json.dumps(master(**vars(ap.parse_args()))))
