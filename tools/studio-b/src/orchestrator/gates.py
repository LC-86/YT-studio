"""本地制作关口。通过仅生成清单，不授予上传或排期权限。"""
from hashlib import file_digest
import json
import os
from pathlib import Path
import re
import subprocess

from src.paths import CHANNEL, writable
from .queue_adapter import REPO
from .state import GATES, Stop, load, now, save

TREES = Path(os.environ.get('STUDIO_B_TREES') or (REPO.parent if REPO.parent.name == 'worktrees' else REPO.parent / 'worktrees'))


def cleanup_episode_worktree(tree):
    if CHANNEL.source:
        raise ValueError('内容仓目录不可用 worktree 清理命令删除')
    tree = Path(tree)
    writable(tree.name)
    if not re.fullmatch(r'ep[0-9]{2,3}-[a-z0-9]+(?:-[a-z0-9]+)*', tree.name) or tree.is_symlink():
        raise ValueError('不是独立期工作区')
    target = tree.resolve()
    marker = target / '.git'
    if target.parent != TREES.resolve() or marker.is_symlink() or not marker.is_file():
        raise ValueError('工作区越界')
    # Git 自行拒绝脏树、锁定树和非本仓工作区，不使用 --force。
    subprocess.run(['git', '-C', str(REPO), 'worktree', 'remove', str(target)], check=True)


def video_sha(folder, video):
    if not video.is_file() or video.resolve() != video or not video.is_relative_to(folder):
        raise Stop(20, '视频缺失或路径不安全')
    with video.open('rb') as stream:
        return file_digest(stream, 'sha256').hexdigest()


def review_receipt(folder, video, kind, score, attachments):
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
    return save(folder / f'{kind}-review.json', dict(video=str(video), input_sha=video_sha(folder, video),
                                                     score=score, attachments=attachments))


def machine_report(folder, slug, revision, number, report, input_sha):
    if (not report or not re.fullmatch('[a-f0-9]{64}', input_sha or '')
            or Path(report).is_symlink() or Path(report).resolve().parent != folder
            or Path(report).name == f'gate-{number}.json' or not Path(report).is_file()):
        raise ValueError('需要本修订目录的关口报告及输入 SHA-256')
    result = load(Path(report))
    if (not isinstance(result, dict) or result.get('episode_slug') != slug
            or type(result.get('revision')) is not int or result.get('revision') != revision
            or result.get('gate') != number or result.get('verdict') != 'pass'
            or result.get('input_sha') != input_sha):
        raise Stop(20, '关口报告不匹配或未通过')
    return str(Path(report).resolve())


def decide(db, slug, number, approve, note='', *, policy='item', report=None, input_sha=None, item=None):
    with db.exclusive(slug):
        ep = db.episode(slug)
        if number not in (1, 2, 3) or ep['stage'] != GATES[number-1]:
            raise ValueError('不是当前关口')
        if not approve and not note.strip():
            raise ValueError('打回须给返修意见')
        revision = ep['revision']
        folder = db.root / 'runs' / slug / f'v{revision}'
        folder.mkdir(exist_ok=True)
        decision = dict(approved=approve, note=note, at=now(), version=revision, policy=policy)
        if policy == 'machine':
            if number == 1 or not approve or item is not None:
                raise ValueError('机器策略只用于批准关口 2、3')
            decision['report'] = machine_report(folder, slug, revision, number, report, input_sha)
        elif policy != 'item' or report is not None:
            raise ValueError('未知策略或不适用的报告')
        elif number > 1:
            if not item or item < 1:
                raise ValueError('事项放行或判退须提供正整数 --item')
            decision['item'] = item
        if number > 1 and approve:
            if number == 2:
                video = folder / 'sample.mp4'
            else:
                attempts = db.attempts(slug)
                if not attempts or attempts[-1]['status'] != 'completed':
                    raise Stop(20, '整片尚未完成')
                video = Path(attempts[-1]['output'])
            sha = video_sha(folder, video)
            if input_sha is not None and input_sha != sha:
                raise Stop(20, '视频已变更，须重新审片')
            decision['input_sha'] = sha
            if number == 3 or policy == 'item':
                receipt = folder / ('full-review.json' if number == 3 else 'sample-review.json')
                if receipt.is_symlink() or not receipt.is_file():
                    raise Stop(20, '缺少本修订双审回执')
                review = load(receipt)
                if (review['score']['exit_code'] != 0 or review['video'] != str(video)
                        or review['input_sha'] != sha):
                    raise Stop(20, '双审未通过或视频已变更，须重新审片')
        if number == 3 and approve:
            brief = json.loads(ep['brief'])
            decision['checklist'] = save(folder / 'owner-checklist.json', dict(
                title='待 Owner 单独确认发片清单', account=CHANNEL.data['youtube']['handle'], version=revision,
                review=CHANNEL.data['workflow']['review'], video=str(video), sha256=sha, packages=review['attachments'],
                timezone=CHANNEL.data['schedule']['timezone'], publish_slot=brief['publish_slot'], confirmed=False))
        path = save(folder / f'gate-{number}.json', decision)
        back = None if approve else ('init' if number == 1 else 'script_voice')
        db.advance(ep, dict(receipt=path, **decision), back=back)
        return db.episode(slug)['stage']
