"""纯静态听审页：所有资源都在页面旁，切换播放器时暂停上一条。"""
from __future__ import annotations

import hashlib
import wave
from html import escape
from pathlib import Path

import numpy as np

from voice.kit.master import ffmpeg, probe

LABELS = ['实读语速', '变速倍率', '句内静音', '气口静谷', '响度与峰值']
STYLE = '''
body{margin:0 auto;padding:24px;max-width:1150px;background:#f6f4ee;color:#243448;font:16px/1.55 system-ui;font-variant-numeric:tabular-nums}
h1{margin:0}small{color:#506376;overflow-wrap:anywhere}.grid{display:flex;flex-wrap:wrap;gap:12px;margin:12px 0}
section,article,details{background:white;border-radius:14px;padding:14px;margin:12px 0}article{flex:1;min-width:116px;border-top:5px solid}
.ok{color:#007053}.bad{color:#b02920}summary{cursor:pointer}figure{flex:1;min-width:min(280px,100%);margin:0}
svg,audio{width:100%;display:block}svg{height:58px;background:#edf3fa;margin:8px 0}table{width:100%;text-align:right}th,td{padding:5px;border-bottom:1px solid #dae3eb}details{overflow:auto}
'''
# 审片服务只放行这一段固定脚本的 SHA-256，不能拼接文件名等输入。
SWITCH = "document.addEventListener('play',e=>document.querySelectorAll('audio').forEach(a=>{if(a!==e.target)a.pause()}),true)"


def windows(report, duration, digest):
    split = report['outro_start']
    yield '开头', 0., min(duration, 20.), None
    segments = report['segments']
    key = max(segments, key=lambda k: segments[k]['numbers'] / (segments[k]['end'] - segments[k]['start']))
    seg = segments[key]
    yield f'数字最密 · {key}', seg['start'], seg['end'], None
    yield '正文 → 片尾', max(0., split - 6), min(duration, split + 8), None
    for key, seg in segments.items():
        if seg.get('tempo', 1) != 1:
            yield f'变速 · {key} × {seg["tempo"]:.5f}', seg['start'], seg['end'], key
    # 分层采样，每个三分区内由影片内容决定起点；短片也不重复抽同一窗。
    span = split / 3
    length = min(12., span * .8)
    for i in range(3):
        offset = int(digest[8*i:8*i+8], 16) / 2**32
        start = i * span + offset * (span - length)
        yield f'盲抽 {i+1}', start, start + length, None


def waveform(clip, start, intervals):
    with wave.open(str(clip), 'rb') as wav:
        samples = np.frombuffer(wav.readframes(wav.getnframes()), '<i2').astype(float)
        duration = len(samples) / wav.getframerate()
    if not duration:
        raise ValueError(f'试听片段为空：{clip.name}')
    size = min(480, len(samples))
    peaks = np.maximum.reduceat(abs(samples), np.arange(size) * len(samples) // size)
    heights = np.round(26 * peaks / max(peaks.max(), 1)).astype(int)
    bars = ''.join(f'M{i} {27-h}v{2*h}' for i, h in enumerate(heights))
    marks = ''.join(f'<rect x="{(a-start)*size/duration:.2f}" width="{max(2,(b-a)*size/duration):.2f}" height="54"/>'
                    for a, b in intervals if a < start + duration and b > start)
    return (f'<svg viewBox="0 0 {size} 54" preserveAspectRatio="none" role="img" aria-label="波形与静谷">'
            f'<path stroke="#255f8b" d="{bars}"/><g fill="#e27e24" opacity=".8">{marks}</g></svg>')


def build(page: Path, film: Path, ref: Path | None, report, raw):
    clips = page.parent / 'clips'
    if clips.is_symlink():
        raise ValueError('clips 不能是符号链接')
    clips.mkdir(parents=True, exist_ok=True)
    with film.open('rb') as f:
        digest = report['film_sha256'] = hashlib.file_digest(f, 'sha256').hexdigest()
    duration = probe(film)['duration']
    ref_dur = probe(ref)['duration'] if ref else 0
    parts = ['<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
             f'<title>声音对比页</title><style>{STYLE}</style><body><h1>声音对比页</h1><small>成片 SHA-256 · {digest}</small>',
             '<div class="grid">']
    for i, label in enumerate(LABELS, 1):
        key = f'S{i}'
        count = sum(e['code'].startswith(key+'_') for e in report['errors'])
        parts.append(f'<article class="{"bad" if count else "ok"}">{key} · {label}<br><b>{str(count)+" 项异常" if count else "通过"}</b></article>')
    parts.append(f'</div><section><b>正文 {report["wpm"]:.2f} WPM</b> · {report["words"]} 实读词')
    for label, key in [('正文', 'body'), ('片尾', 'outro')]:
        v = report['loudness'][key]
        parts.append(f'<br>{label}　{v["lufs"]} LUFS　{v["dbtp"] if v["dbtp"] is not None else "−∞"} dBTP')
    parts.append(f'<br>响度差 {report["delta_lu"]} LU</section>')
    if report['errors'] or report['warnings']:
        parts.append('<details><summary>异常与告警明细</summary>')
        parts.extend(f'<p>{escape(str(row))}</p>' for row in report['errors'] + report['warnings'])
        parts.append('</details>')
    parts.append('<details><summary>逐段读速与倍率</summary><table><tr><th>段号</th><th>实读词</th><th>WPM</th><th>倍率</th></tr>')
    for key, seg in report['segments'].items():
        parts.append(f'<tr><td>{key}</td><td>{seg["words"]}</td><td>{seg["wpm"]:.2f}</td><td>{seg.get("tempo", "缺失")}</td></tr>')
    parts.append('</table></details><small>蓝色为片段波形，橙色标出母带 −70 dBFS 静谷。点播另一条会暂停当前试听。</small>')
    for i, (title, start, end, key) in enumerate(windows(report, duration, digest)):
        parts.append(f'<section><b>{title}</b>　{start:.2f}–{end:.2f} 秒<div class="grid">')
        sources = [('paced', 'A · 成片', film, start, end)]
        if key and key in raw:
            sources.append(('raw', 'B · 原条', raw[key], 0, probe(raw[key])['duration']))
        elif key:
            parts.append('<small>无可用原条</small>')
        if ref:
            # 对齐片尾转场，其他位置优先同秒；短参考片越界时改用相同比例并明示。
            pos = ref_dur - (duration - start) if i == 2 else start
            if not 0 <= pos < ref_dur:
                pos = start / duration * ref_dur
            sources.append(('ref', f'参照 · {pos:.2f} 秒', ref, pos, min(ref_dur, pos + end - start)))
        for kind, label, path, a, b in sources:
            name = f'{i:03d}-{kind}.wav'
            clip = clips / name
            if clip.is_symlink():
                raise ValueError(f'试听文件不能是符号链接：{name}')
            ffmpeg('-ss', str(a), '-i', path, '-t', str(b-a), '-map', '0:a:0', '-ar', '24000', '-ac', '1', '-c:a', 'pcm_s16le', clip)
            plot = waveform(clip, a, report['silences'] if kind == 'paced' else [])
            parts.append(f'<figure><figcaption>{label}</figcaption>{plot}<audio controls preload="none" src="clips/{name}"></audio></figure>')
        parts.append('</div></section>')
    parts.append(f'<script>{SWITCH}</script></body></html>')
    page.write_text('\n'.join(parts))
