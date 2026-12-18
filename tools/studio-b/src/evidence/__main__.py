"""python -m src.evidence [collect] BRIEF.json OUTPUT_DIR [X_PACKET.json]"""
import argparse
import json
import sys
from pathlib import Path

from . import Budget, BudgetExhausted, collect, guard


def main(argv):
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path)
    if argv[:1] == ['reserve']:
        parser.add_argument('--slug', required=True)
        parser.add_argument('--group', required=True)
        parser.add_argument('--calls', type=int, default=1)
        args = parser.parse_args(argv[1:])
        result = Budget(root=args.root).reserve(args.slug, args.group, args.calls)
    else:
        parser.add_argument('brief', type=Path)
        parser.add_argument('output', type=Path)
        parser.add_argument('packet', type=Path, nargs='?')
        args = parser.parse_args(argv[1:] if argv[:1] == ['collect'] else argv)
        out = args.output.resolve()
        guard(args.root or (out.parent.parent if out.parent.name == 'runs' else out))
        packet = json.loads(args.packet.read_text()) if args.packet else None
        result = collect(json.loads(args.brief.read_text()), out, x_packet=packet, root=args.root)
    print(json.dumps(result, ensure_ascii=True))
    return 0 if result.get('status', 'ready') == 'ready' else 10


if __name__ == '__main__':
    try:
        sys.exit(main(sys.argv[1:]))
    except BudgetExhausted as exc:
        print(json.dumps(dict(error_code=exc.error_code, budget_exhausted=True)))
        sys.exit(16)
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        print(json.dumps(dict(error_code=str(exc) if str(exc) in ('E_X_MISSING_RESERVATION', 'E_X_RESERVATION_REUSED')
                              else 'E_SCHEMA_INVALID')))
        sys.exit(2)
