"""双盲报告契约。时间点为相对成片开头的秒数，参照取窗不改变时间码。"""
import json
import math
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/channel'))
from channel_config import active

CHANNEL = active()
PACK = json.loads(Path(CHANNEL.data['paths']['aesthetic_refs']).read_text())
REFS = PACK['references']
HASHES = {key: ref['sha256'] for key, ref in REFS.items()}
SCHEMA = 'raychui.aesthetic_score.v1'
ROLES = ('codex_video', 'independent_auditor')
DIMS = ('开场主角', '纸感叠层', '笔触同世界观', '小炸触碰因果', '焦点留白', '颜色克制', '界面真实度', '接缝运镜', '字幕可读', '片尾全景')


def task(role, video, digest):
    return dict(instructions=[
        '主审：Codex 视频理解。' if role == ROLES[0] else '复审：异模型族独立盲评，禁止查看主审报告、分数或讨论。',
        'Codex video-tool 的 get_metadata 也可能外传视频或元数据；没有逐项授权不要调用任何外网工具。',
        '对照四部基准固定取窗；原速带声通看目标片，实际听过才填 true。未能听审请报告阻塞。',
        '各维 0–10 分，comparison 写具体参照差别，evidence 写至少两个不同的成片秒数。',
        '低于 7.5 的每一维均须列 diffs，severity 填 S1、S2 或 S3，时间区间单位秒；无差异填空数组。',
        '只返回填好的 JSON。model_family 填真实基础模型族，不含版本号。'],
        video=str(video), references=PACK,
        report=dict(schema=SCHEMA, reviewer_role=role, model_family='', has_audio_review=False,
                    video_sha256=digest, ref_hashes=HASHES,
                    dimensions={name: dict(score=None, comparison='', evidence=[]) for name in DIMS},
                    diffs=[dict(t_start=None, t_end=None, dimension='', observed='', ref_episode='', severity='', fix='')]))


def number(x):
    return type(x) in (int, float) and math.isfinite(x) and x >= 0


def text(x):
    return isinstance(x, str) and bool(x.strip())


def validate(report, role, low):
    if report.get('schema') != SCHEMA or report.get('reviewer_role') != role or not text(report.get('model_family')):
        raise ValueError('E_REPORT')
    if report.get('has_audio_review') is not True:
        raise ValueError('E_NO_AUDIO_REVIEW')
    if not re.fullmatch('[0-9a-f]{64}', report.get('video_sha256', '')):
        raise ValueError('E_VIDEO_HASH_MISMATCH')
    if report.get('ref_hashes') != HASHES:
        raise ValueError('E_REF_HASH_MISMATCH')
    dimensions = report.get('dimensions')
    if not isinstance(dimensions, dict) or set(dimensions) != set(DIMS):
        raise ValueError('E_DIMENSIONS')
    diffs = report.get('diffs')
    if not isinstance(diffs, list):
        raise ValueError('E_MISSING_DIFFS')
    for d in diffs:
        if (not number(d.get('t_start')) or not number(d.get('t_end')) or d['t_end'] < d['t_start']
                or d.get('dimension') not in DIMS or d.get('severity') not in ('S1', 'S2', 'S3')
                or d.get('ref_episode') not in REFS or not all(text(d.get(k)) for k in ('observed', 'fix'))):
            raise ValueError('E_INVALID_DIFF')
    scores = {}
    for name in DIMS:
        item = dimensions[name]
        score, times = item.get('score'), item.get('evidence')
        if not number(score) or score > 10:
            raise ValueError('E_SCORE')
        if (not text(item.get('comparison')) or not isinstance(times, list)
                or not all(map(number, times)) or len(set(times)) < 2):
            raise ValueError('E_MISSING_EVIDENCE')
        if score < low and not any(d['dimension'] == name for d in diffs):
            raise ValueError('E_MISSING_DIFFS')
        scores[name] = score
    return scores


def adjudicate(primary, secondary, min_avg=7.5, min_dim=6.0):
    if not all(number(n) and n <= 10 for n in (min_avg, min_dim)):
        raise ValueError('E_THRESHOLD')
    reports = primary, secondary
    a, b = [validate(r, role, max(min_avg, min_dim)) for r, role in zip(reports, ROLES)]
    if primary['model_family'].strip().casefold() == secondary['model_family'].strip().casefold():
        raise ValueError('E_SAME_MODEL_FAMILY')
    if primary['video_sha256'] != secondary['video_sha256']:
        raise ValueError('E_VIDEO_HASH_MISMATCH')
    scores, disagreements, rework, diffs = {}, [], [], []
    for name in DIMS:
        if abs(a[name] - b[name]) > 1.5:
            disagreements.append(name)
            scores[name] = None
            rework.append(dict(reason='disagreement', dimension=name, scores=[a[name], b[name]]))
        else:
            scores[name] = (a[name] + b[name]) / 2
            if scores[name] < min_dim:
                rework.append(dict(reason='below_min_dim', dimension=name, score=scores[name]))
    for i, report in enumerate(reports):
        for d in report['diffs']:
            confirmed = any(d['dimension'] == x['dimension'] and d['severity'] == x['severity']
                            and max(d['t_start'], x['t_start']) <= min(d['t_end'], x['t_end'])
                            for x in reports[1-i]['diffs'])
            diffs.append(dict(d, reviewer_role=ROLES[i], confirmed_by_both=confirmed))
            if i == 0 and confirmed and d['severity'] == 'S1':
                rework.append(dict(d, reason='confirmed_S1'))
    avg = None if disagreements else math.fsum(scores.values()) / len(DIMS)
    if avg is not None and avg < min_avg:
        rework.append(dict(reason='below_min_avg', average=avg))
    return dict(schema='raychui.aesthetic_verdict.v1', video_sha256=primary['video_sha256'], ref_hashes=HASHES,
                model_families=[r['model_family'] for r in reports], dimensions=scores, average=avg,
                disagreement=disagreements, needs_human_spotcheck=bool(disagreements), diffs=diffs,
                verdict='FAIL' if rework else 'PASS', rework_items=rework)
