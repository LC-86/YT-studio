"""只接受约定的检查命令，调用者不能通过传入命令、退出码或伪造报告放行。"""
from argparse import Namespace
import hashlib
import json
import os
from pathlib import Path
import subprocess
from uuid import uuid4

from . import gateway, quality
from .store import Refused, atomic_text, blocked, episode, input_path, safe_path, transaction

CHECK = gateway.TOOLS.parent / 'channels/raychui/checks/check'
JUDGE = gateway.TOOLS / 'aesthetic/aesthetic'


def digest(path):
    with input_path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def inputs(root, slug):
    path = safe_path(root / 'episodes' / slug / 'inputs.json')
    data = json.loads(input_path(path).read_text())
    return {k: (v if k == 'ticket' else safe_path(v)) for k, v in data.items()}


def checked(db, slug, gate):
    row = db.execute("SELECT * FROM gate_runs WHERE slug=? AND gate=? AND valid=1 AND verdict='pass'",
                     (slug, gate)).fetchone()
    if not row:
        raise Refused(4, '缺少通过回执：' + gate)
    return row


def receipt(db, slug, gate):
    row = checked(db, slug, gate)
    path = safe_path(row['report_path'])
    if digest(path) != row['input_sha']:
        raise Refused(4, '回执已改变：' + gate)
    return json.loads(path.read_text())


def run_check(*cmd):
    proc = subprocess.run(cmd, capture_output=True, text=True)
    try:
        data = json.loads(proc.stdout)
    except ValueError:
        data = dict(error=proc.stderr[-1500:] or '无有效 JSON 回执')
    return dict(tool=Path(cmd[0]).name, exit_code=proc.returncode, result=data)


def compare_page(root, slug, sha):
    tmp = Path(os.environ.get('RAYCHUI_TMP') or '/Volumes/MySSD/80-Runtime/tmp')
    base = root if root.is_relative_to(tmp) else Path('/Volumes/MySSD/80-Runtime/review-desk/audio-compare')
    page = safe_path(base / 'audio' / slug / sha / uuid4().hex / 'compare.html')
    page.parent.mkdir(parents=True)
    return page


def assess(root, slug, gate, paths):
    runs, extra = [], {}
    if gate == 'G_TOKEN':
        code, meta = gateway.invoke('--preflight')
        runs.append(dict(tool='upload.py --preflight', exit_code=code, result=dict(status=meta['status'])))
        ok = code in (0, 10, 11) and meta.get('last_probe_ok') is True
        return ok, dict(runs=runs)
    film = gate in ('G_FILM', 'G_AESTHETIC')
    if film:
        extra['video_sha256'] = digest(paths['video'])
    if gate in ('G_REDLINE_DATA', 'G_FILM'):
        args = [CHECK, 'redlines', '--data', paths['data']]
        for field in ('assets', 'episode', 'provenance'):
            if field in paths:
                args.extend(['--' + field, paths[field]])
        if film:
            args.extend(['--video', paths['video']])
        runs.append(run_check(*args))
    if gate in ('G_SOUND_MASTER', 'G_FILM'):
        args = [CHECK, 'sound', '--narration', paths['narration']]
        for field in ('script', 'words', 'route', 'mapping', 'scripts', 'takes'):
            if field in paths:
                args.extend(['--' + field, paths[field]])
        if film:
            page = compare_page(root, slug, extra['video_sha256'])
            extra['audioCompareHtmlPath'] = str(page)
            args.extend(['--film', paths['video'], '--page', page])
            if 'ref_film' in paths:
                args.extend(['--ref-film', paths['ref_film']])
        runs.append(run_check(*args))
    if gate == 'G_FILM':
        probe = run_check('ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type,codec_name,duration',
                          '-of', 'json', paths['video'])
        streams = {s['codec_type']: s for s in probe['result'].get('streams', [])}
        if (streams.get('video', {}).get('codec_name') != 'h264'
                or streams.get('audio', {}).get('codec_name') != 'aac'
                or abs(float(streams['video']['duration']) - float(streams['audio']['duration'])) > 0.1):
            probe.update(exit_code=probe['exit_code'] or 1, error='需要 H.264 + AAC，音画时长差不超过 100ms')
        runs.append(probe)
    if gate == 'G_AESTHETIC':
        result = run_check(JUDGE, 'adjudicate', '--primary', paths['primary'], '--secondary', paths['secondary'])
        runs.append(result)
        if not result['exit_code'] and result['result'].get('video_sha256') != extra['video_sha256']:
            runs.append(dict(tool='seal', exit_code=2, result=dict(error='E_VIDEO_HASH_MISMATCH')))
    return all(r['exit_code'] == 0 for r in runs), dict(runs=runs, **extra)


def run(db, root, args, now):
    slug, gate = args.slug, args.gate
    if gate not in quality.AUTOMATIC or args.report or args.verdict or args.input_sha:
        raise ValueError('run 仅接受自动关口，不能指定结果')
    ep = episode(db, slug)
    paused = ep['phase'] == 'UPLOAD_PAUSED_TOKEN' and gate == 'G_TOKEN'
    if ep['stop_state'] or (not paused and ep['phase'] not in ('PRODUCTION', 'REWORK', 'READY_PRIVATE')):
        raise Refused(14 if blocked(ep) == 'HALTED' else 4, blocked(ep) or ep['phase'])
    failed = quality.active_gate(db, slug)
    if failed and gate != failed['gate']:
        raise Refused(4, '先完成当前关口返修')
    paths = inputs(root, slug)
    if gate == 'G_TOKEN':
        for name in quality.ALL[:-1]:
            checked(db, slug, name)
        seal = checked(db, slug, 'seal')['input_sha']
        if digest(paths['video']) != seal or any(receipt(db, slug, name)['video_sha256'] != seal
                                                for name in ('G_FILM', 'G_AESTHETIC')):
            raise Refused(4, '须先通过同版成片与双审检查')
    generation = db.execute('SELECT max(id) FROM gate_runs WHERE slug=?', (slug,)).fetchone()[0]
    ok, payload = assess(root, slug, gate, paths)
    with transaction(db):
        if ((root/'DISABLED').exists() or episode(db, slug) != ep or generation !=
                db.execute('SELECT max(id) FROM gate_runs WHERE slug=?', (slug,)).fetchone()[0]):
            raise Refused(4, '检查期间修订或闸门已变')
        expected = quality.recheck_sha(db, failed)
        if expected and payload['video_sha256'] != expected:
            raise Refused(4, '复检须将 inputs.json 的 video 指向新整片')
        if gate == 'G_TOKEN':
            code = payload['runs'][0]['exit_code']
            db.execute('''INSERT INTO token_preflights VALUES(?,?) ON CONFLICT(checked_at_bj)
                          DO UPDATE SET healthy=min(healthy,excluded.healthy)''', (now.isoformat(), int(ok and code != 10)))
            if code == 17:
                db.execute("UPDATE episodes SET phase='UPLOAD_PAUSED_TOKEN',updated_at_bj=? WHERE slug=?",
                           (now.isoformat(), slug))
                return 17, dict(episode(db, slug), status='EXPIRED')
            if paused:
                db.execute("UPDATE episodes SET phase='PRODUCTION' WHERE slug=?", (slug,))
        report = safe_path(root / 'episodes' / slug / 'gates' / f'{gate}-{uuid4().hex}.json')
        atomic_text(report, json.dumps(payload, ensure_ascii=False, sort_keys=True))
        record = Namespace(op='run', slug=slug, gate=gate, input_sha=digest(report),
                           verdict='pass' if ok else 'fail', report=report)
        result, data = quality.record(db, record, now)
        if data['report_path'] != str(report):
            report.unlink()
            if paused:
                db.execute("UPDATE episodes SET phase='READY_PRIVATE' WHERE slug=?", (slug,))
        return result, dict(data, phase=episode(db, slug)['phase'], tool_exit_codes=[r['exit_code'] for r in payload['runs']])
