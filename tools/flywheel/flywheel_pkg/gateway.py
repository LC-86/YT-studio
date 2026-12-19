"""唯一 YouTube 适配层：调用仓内 CLI 本身，不记录原始输出、请求或凭据。"""
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
import json
import os
from pathlib import Path
import sys

from .store import Refused, safe_path

TOOLS = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(TOOLS / 'youtube-upload'))
import upload
import halt
import guard


def invoke(*args):
    output = StringIO()
    with redirect_stdout(output), redirect_stderr(StringIO()):
        try:
            if args[0] == '--halt':
                code = halt.main(list(args[1:]))
            else:
                code = upload.main(list(map(str, args)))
        except (OSError, ValueError, KeyError, TypeError, AttributeError, RuntimeError) as error:
            raise Refused(1, f'YouTube {args[0]}: {type(error).__name__}') from None
    if args[0] in ('--halt', '--preflight', '--list-schedule'):
        try:
            return code, json.loads(output.getvalue())
        except ValueError:
            raise Refused(code or 1, f'YouTube {args[0]} 无有效回执') from None
    if '--verify' in args and '--json' in args:
        try:
            report = json.loads(output.getvalue())
        except ValueError:
            raise Refused(code or 1, f'YouTube --verify 无有效回执，退出码 {code}') from None
        if code or report.get('ok') is not True:
            failed = [field for video in report.get('videos', []) for field in video['failed_checks']]
            reason = report.get('error') or '、'.join(failed) or '无有效回执'
            raise Refused(code or 1, 'YouTube --verify 未通过：' + reason)
        return code, report
    if code:
        operation = next((a for a in args if str(a).startswith('--')), 'upload')
        raise Refused(code, f'YouTube {operation} 失败，退出码 {code}；请核对频道、清单和 Studio 状态')
    return code, None


def verify_slot(manifest, slug, slot, media_root):
    # 与 --verify 用同一个回读器，预期排期只在内存覆盖，绝不改写发布包。
    doc = upload.mf.load(manifest)
    doc['videos'][0]['publishAt'] = slot
    with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
        try:
            ok = upload.verify(doc, state_path(slug), media_root)
        except (RuntimeError, ValueError, OSError, KeyError) as error:
            raise Refused(1, '定时回读失败：' + type(error).__name__) from None
    if not ok:
        raise Refused(4, '定时回读与预期不符，请在 Studio 核实')


def state_directory():
    # 只读检查不能调用会建目录的 secret_dir()。
    try:
        return safe_path(upload.require_disk(os.environ.get('YOUTUBE_SECRET_DIR') or upload.SECRET_DIR))
    except upload.WorkDirError as exc:
        raise Refused(3, 'YouTube 状态盘未挂载') from exc


def state_path(slug):
    return safe_path(state_directory() / f'state-{slug}.json')


def published_status(video_id):
    try:
        return upload.published_status(video_id, state_directory())
    except guard.GuardError as exc:
        raise Refused(exc.code, exc.reason) from None
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RuntimeError) as exc:
        raise Refused(1, 'YouTube videos.list 回读失败：' + type(exc).__name__) from None


def local_schedule():
    if not state_directory().exists():
        return []
    code, rows = invoke('--list-schedule')
    if code or not isinstance(rows, list):
        raise Refused(4, '无法核对本地排期')
    return rows


def state(slug):
    path = state_path(slug)
    if not path.exists():
        return None
    data = json.loads(path.read_text())
    if data.get('episode', slug) != slug or data['long'].get('episode', slug) != slug:
        raise Refused(4, '上传回执期号不符')
    try:
        guard.assert_writable(path, data)
        video = data['long'].get('video')
        if video:
            guard.assert_uploaded(video)
        return video
    except guard.GuardError as exc:
        raise Refused(exc.code, exc.reason) from None
