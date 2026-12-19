import argparse
from datetime import datetime
import json
from pathlib import Path
import sqlite3
import sys

from .engine import execute
from .rendering import audio_precheck
from .store import BJ, CHANNEL, SCHEDULE, Refused, runtime, timestamp


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError(message)


def parser():
    cli = Parser(prog='flywheel', description='运营飞轮：所有子命令支持 --json 和 --now <ISO+08:00>')
    cli.add_argument('--channel-config', help='频道 JSON 文件（也可用 YT_CHANNEL_CONFIG）')
    commands = cli.add_subparsers(dest='command', required=True)

    def command(name, op=None, *, owner=False, slug=False):
        p = commands.add_parser(name, allow_abbrev=False)
        if op:
            p.add_argument('op', choices=op.split())
        if slug:
            p.add_argument('slug')
        if owner:
            p.add_argument('--by', required=True, choices=['leo'])
        p.add_argument('--now', help='北京时间 ISO+08:00')
        p.add_argument('--json', action='store_true')
        return p

    for name in ('describe', 'next', 'on', 'off', 'infra-check'):
        command(name)
    accept = command('channel-config', 'accept')
    accept.add_argument('--by', required=True, choices=['Leo'])
    accept.add_argument('--sha', required=True)
    accept.add_argument('--item', required=True, type=int)
    accept.add_argument('--note')
    command('status').add_argument('--slug')
    command('tick').add_argument('--dry-run', action='store_true')
    add = command('candidate', 'add')
    for field in ('day', 'card', 'source-key', 'title', 'pushed-at'):
        add.add_argument('--' + field, required=True)
    add.add_argument('--deadline')
    add.add_argument('--handoff', type=Path, help='日卡归档或 radar.handoff.v1')
    veto = command('veto', owner=True)
    veto.add_argument('card', nargs='?')
    veto.add_argument('--all', action='store_true')
    veto.add_argument('--day', required=True)
    veto.add_argument('--reason', choices=['旧', '虚', '不适合'])
    pick = command('pick', owner=True)
    pick.add_argument('card')
    pick.add_argument('--day', required=True)
    gate = command('gate', 'record run', slug=True)
    gate.add_argument('gate', help='run: G_REDLINE_DATA / G_SOUND_MASTER / G_FILM / G_AESTHETIC / G_TOKEN')
    gate.add_argument('--verdict', choices=['pass', 'fail'])
    gate.add_argument('--input-sha')
    gate.add_argument('--report', type=Path)
    publish = command('publish', slug=True)
    publish.add_argument('--confirm', required=True, help='已获上传授权的同版 seal SHA-256；L3 只私享')
    publish.add_argument('--reconcile-existing', action='store_true', help='只回读已有上传并补记 PRIVATE，不上传、不排期')
    schedule = command('schedule', slug=True)
    target = schedule.add_mutually_exclusive_group()
    target.add_argument('--at', help='Leo 确认的北京时间 YYYY-MM-DDTHH:MM:SS+08:00')
    target.add_argument('--auto-slot', action='store_true', help='仅 L4：下个空闲北京 ' + SCHEDULE['publish_hhmm'])
    schedule.add_argument('--confirmed-by', choices=['Leo'], help='另行指定时间时必填')
    schedule.add_argument('--item', type=int, help='另行授权排期的事项号')
    schedule.add_argument('--confirm', help='核对同版 seal SHA-256')
    for p in (publish, schedule):
        p.add_argument('--dry-run', action='store_true', help='只做本地校验，列出 planned_actions，不联网、不落库')
    review = command('review', 'packet posted approve reject show register', slug=True)
    review.add_argument('--proposed-publish-at')
    review.add_argument('--authorized-publish-at')
    review.add_argument('--seal')
    review.add_argument('--video-id')
    review.add_argument('--by')
    review.add_argument('--item', type=int)
    review.add_argument('--note')
    command('published', slug=True).add_argument('--dry-run', action='store_true', help='仅预演公开回读，不联网、不记账')
    command('calibration', 'import', slug=True)
    cover = command('cover', 'record', slug=True)
    cover.add_argument('--by', required=True, choices=['ai', 'leo'])
    cover.add_argument('--version', required=True)
    command('resume', slug=True, owner=True).add_argument('--note', required=True)
    mix = command('audio-precheck')
    source = mix.add_mutually_exclusive_group(required=True)
    source.add_argument('--slug')
    source.add_argument('--data', type=Path)
    mix.add_argument('--assets', type=Path)
    mix.add_argument('--media-root', type=Path)
    mix.add_argument('--audio', type=Path, help='替换第一条人声源文件，不改 route.json')
    render = command('render', slug=True)
    render.add_argument('--host', choices=['auto', 'mac', 'windows'], default='auto', help='整片调度；副机不合格时回退 Mac')
    render.add_argument('--dry-run', action='store_true', help='本机试渲第 0 帧，不领租、不占号')
    render.add_argument('--job-id', help='整片必填：全局唯一任务号，1–80 位小写字母、数字、下划线或短横线')
    quota = command('render-quota', 'grant', slug=True)
    quota.add_argument('--extra', type=int, required=True, choices=[1])
    quota.add_argument('--by', required=True)
    quota.add_argument('--reason', required=True)
    lease = command('lease', 'acquire heartbeat release')
    lease.add_argument('--slug', required=True)
    lease.add_argument('--host', required=True, choices=['mac', 'windows'])
    lease.add_argument('--job-id', required=True)
    kill = command('kill', slug=True, owner=True)
    kill.add_argument('--confirm', required=True)
    kill.add_argument('--reason')
    command('correction', 'add', owner=True).add_argument('--text', required=True)
    command('stats').add_argument('--promotion', required=True, action='store_true')
    command('level', 'set', owner=True).add_argument('level', choices=['L3', 'L4'])
    return cli


def main(argv=None, *, clock=lambda: datetime.now(BJ), sender=None, kill_hook=None):
    argv = sys.argv[1:] if argv is None else argv
    try:
        args = parser().parse_args(argv)
        # 可执行入口已在导入前选定频道。嵌入调用不得在同一进程里静默换库。
        if args.channel_config is not None and Path(args.channel_config).absolute() != CHANNEL.source:
            raise ValueError('E_CHANNEL_CONFIG_INVALID: 切换频道须重新启动 flywheel 命令')
        if args.command == 'review':
            allowed = {'packet': {'proposed_publish_at'}, 'posted': {'seal', 'video_id', 'item'},
                       'approve': {'seal', 'video_id', 'by', 'item', 'note', 'authorized_publish_at'},
                       'reject': {'seal', 'video_id', 'by', 'item', 'note'}}
            supplied = {key for key in set.union(*allowed.values()) if getattr(args, key) is not None}
            if supplied - allowed.get(args.op, set()):
                raise ValueError('该 review 子命令不接受这些参数')
        if args.command == 'render' and not args.dry_run and not args.job_id:
            raise ValueError('整片必须指定 --job-id')
        now = timestamp(args.now) if args.now else clock().astimezone(BJ)
        if args.command == 'audio-precheck':
            code, data = audio_precheck(args)  # 不解析运行根，不打开数据库。
        else:
            code, data = execute(runtime(), args, now, sender=sender, kill_hook=kill_hook)
    except Refused as exc:
        code, data = exc.code, dict(error=str(exc))
        if code in (18, 19) and str(exc).startswith('E_'):
            data['error_code'] = str(exc)
    except (ValueError, KeyError, TypeError, AttributeError, sqlite3.IntegrityError) as exc:
        code, data = 2, dict(error=str(exc), **getattr(exc, 'details', {}))
    except (OSError, sqlite3.Error) as exc:
        code, data = 1, dict(error=str(exc))
    print(json.dumps(dict(data, exit_code=code), ensure_ascii=False, indent=None if '--json' in argv else 2))
    return code
