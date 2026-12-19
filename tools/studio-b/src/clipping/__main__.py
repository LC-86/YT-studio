"""python -m src.clipping OUTPUT [--root ROOT] < specs.json"""
import argparse
import json
import sys
from . import ClipError, _disabled, generate

parser = argparse.ArgumentParser()
parser.add_argument('output')
parser.add_argument('--root')
parser.add_argument('--web-backend', choices=('auto', 'ego-browser', 'playwright'))
args = parser.parse_args()
try:
    if not _disabled(args.root):
        specs = json.load(sys.stdin)
        if args.web_backend:
            for spec in specs:
                spec['web_backend'] = args.web_backend
        generate(args.output, specs, previews=True, root=args.root, strict_privacy=True)
except ClipError as error:
    print(error, file=sys.stderr)
    sys.exit(error.exit_code)
