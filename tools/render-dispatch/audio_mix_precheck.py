"""按 Stage 时间轴混出 PCM 母带，再按 finish-job 的 AAC 参数测交付电平。"""
from array import array
import math
from pathlib import Path
import re
import sys
import tempfile
import time

from render_preflight import CONFIG, REPO, RenderError, RenderInputError, summary

sys.path.insert(0, str(REPO / 'tools/workdir'))
sys.path.insert(0, str(CONFIG.engine))
from workroot import WorkDirError, work_root
from voice.kit.master import (MAX_OUTRO_DELTA, MAX_TRUE_PEAK, TARGET, TOLERANCE,
                              check_levels, ffmpeg, measure, outro_time, probe)

RATE = 48000
FPS = 60  # stage/src/theme.ts
THRESHOLDS = dict(target_lufs=TARGET, tolerance_lu=TOLERANCE, max_true_peak_dbtp=MAX_TRUE_PEAK,
                  max_outro_delta_lu=MAX_OUTRO_DELTA)


def number(value):
    if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
        raise ValueError(f'无效的音轨时间或增益：{value}')
    return value


def samples(seconds):
    # Stage.tsx 的 Sequence、trimBefore 和 Root.tsx 的总帧数均使用 Math.round。
    return math.floor(number(seconds) * FPS + .5) * (RATE // FPS)


def encode(route, inputs, assets, audio, output):
    tracks = route.get('audio', [])
    if not tracks and audio:
        tracks = [{}]
    if not tracks:
        raise ValueError('缺少 route.audio 人声轨，请指定 --audio')
    if not isinstance(tracks, list) or not isinstance(route.get('sfx', []), list):
        raise ValueError('route.audio 和 route.sfx 必须是数组')
    args, filters, cues = [], [], []
    for kind, rows in [('audio', tracks), ('sfx', route.get('sfx', []))]:
        for i, row in enumerate(rows):
            at = samples(row.get('at', row.get('start', 0 if kind == 'audio' else None)))
            gain = number(row.get('volume', 1))
            if audio and kind == 'audio' and row.get('src') == tracks[0].get('src'):
                path = audio  # 同一人声分段取用时，替换所有切片。
            else:
                path = inputs.asset(assets, row.get('src'), f'route.json.{kind}[{i}].src')
            if inputs.problems:
                raise RenderInputError(inputs.root, inputs.problems)
            args.extend(['-protocol_whitelist', 'file', '-i', path])
            chain = ['aresample=48000', 'aformat=sample_fmts=s16:channel_layouts=stereo']
            if kind == 'audio':
                skip = samples(row.get('from', 0))
                chain += [f'atrim=start_sample={skip}', 'asetpts=PTS-STARTPTS']
                if 'end' in row:
                    length = samples(row['end']) - at
                    if length <= 0:
                        raise ValueError(f'audio[{i}].end 必须晚于起点')
                    # AudioUntil / AudioFrom 最后三帧的音量为 1、2/3、1/3。
                    chain += [f'atrim=end_sample={length}', f'asetnsamples=n={RATE // FPS}:p=0',
                              f"volume='min(1,({length // (RATE // FPS)}-n)/3)':eval=frame"]
            else:
                cues.append((path, dict(sfx_index=i, sfx_src=row['src'], sfx_volume=gain, at=at / RATE)))
            chain += [f'volume={gain}', f'adelay={at}S:all=1']
            n = len(filters)
            filters.append(f'[{n}:a:0]' + ','.join(chain) + f'[a{n}]')
    n = len(filters)
    mix = ''.join(f'[a{i}]' for i in range(n)) + f'amix=inputs={n}:normalize=0'
    if 'duration' in route:
        size = samples(route['duration'])
        mix += f',apad=whole_len={size},atrim=end_sample={size}'
    # 底座先落 16 位 WAV，不能把未削顶的浮点混音直接送编码器。
    filters.append(mix + ',aformat=sample_fmts=s16[out]')
    ffmpeg('-v', 'error', *args, '-filter_complex', ';'.join(filters), '-map', '[out]',
           '-c:a', 'aac', '-ar', str(RATE), '-b:a', '320k', output)
    return cues


def window_peak(path, start, end):
    """只对候选 100ms 窗做 4 倍过采样；左右声道分开找峰，不下混抵消。"""
    rate = RATE * 4
    seek = max(0, start - .2)  # 给 AAC 解码和重采样留前滚
    skip = round((start - seek) * rate)
    duration = min(.1, end - start) if end is not None else .1
    data = ffmpeg('-v', 'error', '-ss', str(seek), '-i', path, '-t', str(duration), '-af',
                  f'aresample={rate},atrim=start_sample={skip},asetpts=PTS-STARTPTS', '-f', 'f32le', '-').stdout
    pcm = array('f', data)
    if not pcm:
        return start, -math.inf
    index = max(range(len(pcm)), key=lambda i: abs(pcm[i]))
    peak = round(20 * math.log10(abs(pcm[index])), 1) if pcm[index] else -math.inf
    return start + (index // 2) / rate, peak


def locate(path, start, end, log, levels, cues, durations):
    # FTPK 是本窗峰值，TPK 是累计值，拿后者会把后面每个音效都冤枉进去。
    windows = []
    for line in log:
        match = re.search(r't:\s*([\d.]+).*?M:\s*(\S+).*?FTPK:\s*(.*?)\s+dBFS', line)
        if match:
            peak = max(map(float, match[3].split()))
            windows.append((start + round(float(match[1]) - .1, 4), peak, float(match[2])))
    hot = [w for w in windows if w[1] > MAX_TRUE_PEAK]
    # ebur128 的 Summary 包含末尾不足 100ms 的残窗，但 FTPK 日志里没有它。
    tail = start + len(windows) / 10
    maximum = levels['dbtp']
    if maximum is not None and maximum > MAX_TRUE_PEAK and (end is None or tail < end):
        _, peak = window_peak(path, tail, end)
        if maximum > max((w[1] for w in hot), default=MAX_TRUE_PEAK):
            peak = maximum
        if peak > MAX_TRUE_PEAK:
            hot.append((tail, peak, None))
    if not hot:
        # 综合响度/段差没有单点元凶；给一个代表窗供回听，不给音量处方。
        if not windows:
            yield start, levels['dbtp'], []
            return
        hot = [max(windows, key=lambda w: w[2])]
    intervals = []
    for src, cue in cues:
        if cue['sfx_volume'] and cue['at'] < hot[-1][0] + .1:
            if src not in durations:
                durations[src] = probe(src)['duration']
            intervals.append((cue['at'], cue['at'] + durations[src], cue))
    # 同一组音效持续超限时只报最强的一窗；与音效相邻、实际未叠加的人声另列。
    groups = []
    for t, peak, _ in hot:
        active = [cue for a, b, cue in intervals if a < t + .1 and b > t]
        if groups and t - groups[-1][0] < .101 and active == groups[-1][1]:
            groups[-1] = (t, active, max(groups[-1][2], (peak, t)))
        else:
            groups.append((t, active, (peak, t)))
    for _, _, (peak, t) in groups:
        when, _ = window_peak(path, t, end)
        yield when, peak if math.isfinite(peak) else None, [c for a, b, c in intervals if a <= when < b]


def inspect(path, split, cues):
    parts = {'body': (0, split)}
    if split is not None:
        if not 0 < number(split) < probe(path)['duration']:
            raise ValueError('片尾起点必须在成片内')
        parts['outro'] = (split, None)
    logs = {p: [] for p in parts}
    levels = {p: measure(path, a, b, frame_log=logs[p]) for p, (a, b) in parts.items()}
    violations, offenders = [], []
    delta = check_levels(levels, lambda code, **v: violations.append(dict(code=code, **v)))
    metrics = dict(outro_delta_lu=delta)
    durations = {}
    for part, values in levels.items():
        metrics[f'{part}_lufs'] = values['lufs']
        metrics[f'{part}_true_peak_dbtp'] = values['dbtp']
        if not any(v.get('part', part) == part for v in violations):
            continue
        for when, peak, active in locate(path, *parts[part], logs[part], values, cues, durations):
            exceeded = peak is not None and peak > MAX_TRUE_PEAK
            for cue in active or [dict(sfx_index=None, sfx_src=None, sfx_volume=None)]:
                # 对当前叠加的粗估，额外留 1 dB；人声不随之缩放，必须重测。
                suggested = None
                if active and exceeded:
                    suggested = round(cue['sfx_volume'] * 10 ** ((MAX_TRUE_PEAK - peak - 1) / 20), 4)
                offenders.append(dict(part=part, source='sfx' if active else ('voice' if part == 'body' else 'outro'),
                                      reason='true_peak' if exceeded else 'loudness_reference',
                                      time_sec=round(when, 6), peak_dbtp=peak, active_cues=active,
                                      suggested_max_volume=suggested, **cue))
    return dict(passed=not violations, thresholds=THRESHOLDS, metrics=metrics, violations=violations, offenders=offenders)


def simulate(route, inputs, assets, *, audio=None):
    started = time.monotonic()
    try:
        with tempfile.TemporaryDirectory(prefix='audio-precheck-', dir=work_root()) as folder:
            path = Path(folder) / 'mix.m4a'
            cues = encode(route, inputs, assets, audio, path)
            report = inspect(path, outro_time(route), cues)
    except RenderInputError:
        raise
    except (OSError, WorkDirError, ValueError, TypeError, KeyError, AttributeError, OverflowError) as exc:
        raise RenderError(f'混音预检失败：{summary(str(exc))}', error_code='E_AUDIO_PRECHECK', passed=False) from exc
    return dict(report, elapsed_ms=round((time.monotonic() - started) * 1000))
