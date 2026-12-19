"""Only the local desk API owns registrations, including submitted records."""
from hashlib import file_digest
from http.client import HTTPConnection
import json
import os
from pathlib import Path
import re
import subprocess
from urllib.error import HTTPError
from uuid import uuid4

from src.paths import CHANNEL, writable
from .queue_adapter import REPO
from .state import GATES, Stop, load, now, save

ALL = '/api/registrations?status=all'
TREES = Path(os.environ.get('STUDIO_B_TREES') or (REPO.parent if REPO.parent.name == 'worktrees' else REPO.parent / 'worktrees'))


class Conflict(Exception):
    pass


def fetch(path, payload=None):
    conn = HTTPConnection('127.0.0.1', int(os.getenv('REVIEW_DESK_PORT', '5174')), timeout=10)
    try:
        body = None if payload is None else json.dumps(payload).encode()
        conn.request('GET' if body is None else 'POST', path, body, {'Content-Type': 'application/json'})
        response = conn.getresponse()
        raw = response.read().decode()
        if response.status == 409:
            raise Conflict(raw)
        if response.status not in (200, 201):
            raise RuntimeError(f'审片台 {response.status}: {raw}')
        return json.loads(raw)
    finally:
        conn.close()


def post(folder, payload, registration_id=None, fetcher=fetch):
    path = '/api/registrations'
    if registration_id:
        if not re.fullmatch(r'reg-[0-9]+-[a-f0-9]{12}', registration_id):
            raise ValueError('登记号无效')
        path += f'/{registration_id}/withdraw'
    try:
        return fetcher(path, payload)
    except (Conflict, HTTPError) as exc:
        if isinstance(exc, HTTPError) and exc.code != 409:
            raise
        archive = dict(at=now(), request=payload, path=path, response=str(exc))
        try:
            archive['records'] = [r for r in fetcher(ALL)['registrations'] if
                                  r['id'] == registration_id or r.get('videoPath') == payload.get('videoPath')]
            archive['reviews'] = []
            for record in archive['records']:
                for review_id in record.get('submittedReviewIds', []):
                    directory = Path(record['recordDir']).resolve()
                    path = directory / f"review-{record['sha256'][:12]}-{review_id}.json"
                    root = Path(CHANNEL.data['paths']['episodes_dir']) if CHANNEL.source else TREES
                    if directory.is_relative_to(root) and path.resolve().parent == directory:
                        archive['reviews'].append(load(path))
        except Exception as error:
            archive['query_error'] = str(error)
        save(folder / f'conflict-{uuid4().hex}.json', archive)
        submitted = any(code in str(exc) for code in ('already_submitted', 'review_exists')) or any(
            r.get('status') == 'submitted' for r in archive.get('records', []))
        if submitted:
            raise Stop(0, 'E_REVIEW_DESK_409_SUBMITTED HTTP 409：原审片记录已留档，不可撤销，请新开修订轮次') from exc
        raise Stop(1, 'HTTP 409：冲突已留档，请核对并新开修订轮次') from exc


def cleanup_episode_worktree(tree, fetcher=fetch, remove=None):
    if CHANNEL.source:
        raise ValueError('内容仓目录不可用 worktree 清理命令删除')
    tree = Path(tree)
    writable(tree.name)
    if not re.fullmatch(r'ep[0-9]{2,3}-[a-z0-9]+(?:-[a-z0-9]+)*', tree.name) or tree.is_symlink():
        raise ValueError('不是独立期工作区')
    target = tree.resolve()
    try:
        registrations = fetcher(ALL)['registrations']
        if not isinstance(registrations, list):
            raise ValueError('响应不完整')
        for r in registrations:
            if r['status'] == 'withdrawn':
                continue
            paths = [r.get(k) for k in ('repoPath', 'episodeDataDir', 'videoPath', 'recordDir', 'contextIndexPath') if r.get(k)]
            if not paths or any(not Path(p).is_absolute() or Path(p).resolve().is_relative_to(target) for p in paths):
                raise ValueError('登记未清或路径不明')
    except Exception as exc:
        raise Stop(15, f'E_REVIEW_DESK_ACTIVE_REGISTRATION / E_WORKTREE_LOCKED_BY_REVIEW_DESK：{exc}') from exc
    if remove:
        return remove(target)
    if target.parent != TREES.resolve() or not (target / '.git').is_file():
        raise ValueError('工作区越界')
    subprocess.run(['git', '-C', str(REPO), 'worktree', 'remove', str(target)], check=True)


def register(folder, tree, data, ticket, video, kind, report, attachments, fetcher=fetch):
    if kind == 'sample':
        if not 5 <= len(attachments) <= 8 or len(set(attachments)) != len(attachments):
            raise ValueError('需要 5–8 张关键帧')
        paths = attachments
    else:
        if len(attachments) != 3 or not all(a['title'].strip() for a in attachments):
            raise ValueError('需要三套封面标题')
        paths = [a['cover'] for a in attachments]
    if not all(Path(p).is_absolute() and Path(p).is_file() for p in paths):
        raise ValueError('缺少附件')
    index = load(folder / f'{kind}-context.json')
    index['studio_b'] = dict(attachments=attachments, review=report)
    context = save(folder / f'{kind}-desk.json', index)
    payload = dict(ticket=ticket, repoPath=str(tree), recordDir=str(data / 'reviews'),
                   videoPath=str(video), episodeDataDir=str(data), contextIndexPath=context)
    reg = post(folder, payload, fetcher=fetcher)
    if not reg.get('id') or reg['videoPath'] != str(video):
        raise ValueError('审片台回执不匹配')
    return save(folder / f'{kind}-registration.json', reg)


def machine_sample(folder, slug, revision, report, input_sha):
    if (not report or not re.fullmatch('[a-f0-9]{64}', input_sha or '')
            or Path(report).is_symlink() or Path(report).resolve().parent != folder
            or Path(report).name == 'gate-2.json' or not Path(report).is_file()):
        raise ValueError('需要本修订目录的关口 2 报告及输入 SHA-256')
    result = load(Path(report))
    if (not isinstance(result, dict) or result.get('episode_slug') != slug
            or type(result.get('revision')) is not int or result.get('revision') != revision
            or result.get('gate') != 2 or result.get('verdict') != 'pass'
            or result.get('input_sha') != input_sha):
        raise Stop(20, '关口 2 报告不匹配或未通过')
    video = folder / 'sample.mp4'
    if video.is_symlink() or not video.is_file():
        raise Stop(20, '小样缺失或路径不安全')
    with video.open('rb') as stream:
        if file_digest(stream, 'sha256').hexdigest() != input_sha:
            raise Stop(20, '小样已变更，须重新审片')
    return dict(policy='machine', report=str(Path(report).resolve()), input_sha=input_sha)


def decide(db, slug, number, approve, note='', fetcher=fetch, *, policy='desk', report=None, input_sha=None):
    with db.exclusive(slug):
        ep = db.episode(slug)
        if number not in (1, 2, 3) or ep['stage'] != GATES[number-1]:
            raise ValueError('不是当前关口')
        if not approve and not note.strip():
            raise ValueError('打回须给返修意见')
        revision = ep['revision']
        folder = db.root / 'runs' / slug / f'v{revision}'
        folder.mkdir(exist_ok=True)
        decision = dict(approved=approve, note=note, at=now(), version=revision)
        if policy == 'machine':
            if number != 2 or not approve:
                raise ValueError('机器策略只用于批准关口 2')
            decision.update(machine_sample(folder, slug, revision, report, input_sha))
        elif policy != 'desk':
            raise ValueError('未知策略')
        elif number > 1:
            kind = 'sample' if number == 2 else 'full'
            reg = load(folder / f'{kind}-registration.json')
            current = next((r for r in fetcher(ALL)['registrations'] if r['id'] == reg['id']), None)
            if not current or current['sha256'] != reg['sha256'] or current['videoPath'] != reg['videoPath']:
                raise Stop(20, '审片台登记已变化')
            if not approve and current['status'] == 'pending':
                current = post(folder, {}, reg['id'], fetcher)
            if approve:
                if current['status'] != 'submitted' or current.get('videoMissing'):
                    raise Stop(20, '等待本版本审片台提交')
                with Path(reg['videoPath']).open('rb') as stream:
                    if file_digest(stream, 'sha256').hexdigest() != reg['sha256']:
                        raise Stop(20, '视频已变更，须重新审片')
            elif current['status'] not in ('submitted', 'withdrawn'):
                raise Stop(20, '审片台尚未撤销')
            decision['registration'] = current
        if number == 3 and approve:
            brief = json.loads(ep['brief'])
            decision['checklist'] = save(folder / 'owner-checklist.json', dict(
                title='待 Owner 单独确认发片清单', account=CHANNEL.data['youtube']['handle'], version=revision,
                review=CHANNEL.data['workflow']['review'],
                video=reg['videoPath'], sha256=reg['sha256'],
                packages=load(folder / 'full-desk.json')['studio_b']['attachments'],
                timezone=CHANNEL.data['schedule']['timezone'], publish_slot=brief['publish_slot'], confirmed=False))
        path = save(folder / f'gate-{number}.json', decision)
        back = None if approve else ('init' if number == 1 else 'script_voice')
        db.advance(ep, dict(receipt=path, **decision), back=back)
        return db.episode(slug)['stage']
