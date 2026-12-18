"""python -m src.clipping OUTPUT [--root ROOT] < specs.json"""
import argparse
import json
import sys
from . import ClipError, _disabled, generate

parser = argparse.ArgumentParser()
parser.add_argument('output')
parser.add_argument('--root')
args = parser.parse_args()
try:
    if not _disabled(args.root):
        generate(args.output, json.load(sys.stdin), previews=True, root=args.root, strict_privacy=True)
except ClipError as error:
    print(error, file=sys.stderr)
    sys.exit(error.exit_code)
