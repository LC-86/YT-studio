import argparse
import json
from pathlib import Path
import sqlite3
import subprocess
import sys

from src.paths import writable
from .state import ROOT, GATES, State, Stop, guard, brief, load
from .gates import TREES, cleanup_episode_worktree, decide, post


def parser():
    cli = argparse.ArgumentParser(prog='studio-b')
    commands = cli.add_subparsers(dest='command', required=True)
    for name in ('on', 'off'):
        commands.add_parser(name)
    for name in ('init', 'run', 'resume', 'status', 'gate', 'cleanup', 'withdraw'):
        cmd = commands.add_parser(name)
        cmd.add_argument('slug', help='ep13-example')
        if name in ('run', 'resume'):
            cmd.add_argument('--host', choices=('auto', 'mac', 'windows'), help='仅整片改走 render-dispatch；省略沿用本机底座')
        if name == 'init':
            source = cmd.add_mutually_exclusive_group(required=True)
            source.add_argument('--from-handoff', type=Path)
            source.add_argument('--manual', action='store_true')
            cmd.add_argument('--topic')
            cmd.add_argument('--category', choices=('hot', 'principle', 'tool'))
            cmd.add_argument('--column')
            cmd.add_argument('--thesis')
            cmd.add_argument('--seed', action='append', default=[])
        if name == 'gate':
            cmd.add_argument('number', type=int, choices=(1, 2, 3))
            cmd.add_argument('decision', choices=('approve', 'reject'))
            cmd.add_argument('--note', default='')
            cmd.add_argument('--policy', choices=('desk', 'machine'), default='desk')
            cmd.add_argument('--report', type=Path)
            cmd.add_argument('--input-sha')
        if name == 'withdraw':
            cmd.add_argument('kind', choices=('sample', 'full'))
    dispatch = commands.add_parser('record-critic-dispatch')
    dispatch.add_argument('slug')
    for field in ('writer-model', 'writer-session', 'critic-model', 'critic-session', 'critic-task-id'):
        dispatch.add_argument('--' + field, required=True)
    dispatch.add_argument('--written-at')
    dispatch.add_argument('--revision', type=int)
    privacy = commands.add_parser('approve-privacy')
    privacy.add_argument('slug')
    privacy.add_argument('clip_id')
    privacy.add_argument('--png', dest='png_path', required=True)
    privacy.add_argument('--reviewer', required=True)
    privacy.add_argument('--revision', type=int)
    privacy.add_argument('--approved-at')
    quota = commands.add_parser('render-quota', allow_abbrev=False)
    quota.add_argument('op', choices=['grant'])
    quota.add_argument('slug')
    quota.add_argument('--extra', type=int, choices=[1], required=True)
    quota.add_argument('--by', required=True)
    quota.add_argument('--reason', required=True)
    quota.add_argument('--json', action='store_true')
    reserve = commands.add_parser('reserve-x')
    reserve.add_argument('slug')
    reserve.add_argument('--group', required=True)
    reserve.add_argument('--calls', required=True, type=int)
    reserve.add_argument('--radar-used', type=int, default=0)
    return cli


def main(argv=None, root=ROOT):
    argv = sys.argv[1:] if argv is None else argv
    db = None
    try:
        try:
            guard(root)
        except Stop as exc:
            if exc.code == 0 and argv == ['on']:
                (root / 'DISABLED').unlink()
                return 0
            raise
        args = parser().parse_args(argv)
        action = args.command
        if action in ('on', 'off'):
            if action == 'off':
                root.mkdir(parents=True, exist_ok=True)
                (root / 'DISABLED').touch()
            return 0
        slug = args.slug
        if action == 'render-quota':
            try:
                writable(slug)
            except ValueError as exc:
                raise Stop(19, str(exc)) from exc
        elif action != 'status':
            writable(slug)
        db = State(root, readonly=action == 'status')
        if action == 'render-quota':
            print(json.dumps(db.grant_render_quota(slug, args.extra, args.by, args.reason), ensure_ascii=False))
            return 0
        if action in ('record-critic-dispatch', 'approve-privacy'):
            record = db.approve_privacy if action == 'approve-privacy' else db.record_critic_dispatch
            fields = {k: v for k, v in vars(args).items() if k not in ('command', 'slug')}
            print(json.dumps(record(slug, **fields), ensure_ascii=False))
            return 0
        if action == 'reserve-x':
            from src import evidence
            db.episode(slug)
            guard(root)
            budget = evidence.Budget(db.root / 'x-budget.sqlite', root=db.root)
            try:
                receipt = budget.reserve(slug, args.group, args.calls, args.radar_used)
            except evidence.BudgetExhausted as exc:
                raise Stop(16, 'E_X_BUDGET_EXCEEDED') from exc
            guard(root)
            print(json.dumps(receipt))
            return 0
        if action == 'init':
            if args.manual and not (args.topic and args.category):
                raise ValueError('手动入口需要 --topic 和 --category')
            db.init(brief(slug, args.topic, args.category, load(args.from_handoff) if args.from_handoff else None,
                          args.seed, args.thesis, args.column))
        elif action in ('run', 'resume'):
            from .pipeline import Pipeline
            pipeline = Pipeline(db)
            if args.host:
                pipeline.queue.host = args.host
            stage = db.resume(slug, pipeline)
            print(stage)
            return 20 if stage in GATES else 0
        elif action == 'gate':
            print(decide(db, slug, args.number, args.decision == 'approve', args.note,
                         policy=args.policy, report=args.report, input_sha=args.input_sha))
            return 0
        elif action == 'cleanup':
            with db.exclusive(slug):
                cleanup_episode_worktree(TREES / slug)
            return 0
        elif action == 'withdraw':
            with db.exclusive(slug):
                folder = root / 'runs' / slug / f"v{db.episode(slug)['revision']}"
                reg = load(folder / f'{args.kind}-registration.json')
                post(folder, {}, reg['id'])
            return 0
        ep = db.episode(slug)
        ep['brief'] = json.loads(ep['brief'])
        ep['attempts'] = db.attempts(slug)
        ep['history'] = [dict(r) for r in db.db.execute('SELECT * FROM history WHERE episode_id=?', (slug,))]
        print(json.dumps(ep, ensure_ascii=False, indent=2))
        return 0
    except Stop as exc:
        if str(exc):
            print(exc, file=sys.stderr)
        return exc.code
    except (ValueError, KeyError, TypeError, AttributeError, sqlite3.IntegrityError) as exc:
        print(json.dumps(dict(error=str(exc), **exc.details), ensure_ascii=False) if hasattr(exc, 'details') else exc,
              file=sys.stderr)
        return getattr(exc, 'exit_code', 2)
    except (OSError, RuntimeError, sqlite3.Error, subprocess.SubprocessError) as exc:
        print(exc, file=sys.stderr)
        return 1
    except Exception as exc:
        if not hasattr(exc, 'exit_code'):
            raise
        print(exc, file=sys.stderr)
        return exc.exit_code
    finally:
        if db:
            db.db.close()
