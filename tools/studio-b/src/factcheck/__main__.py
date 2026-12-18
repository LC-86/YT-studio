"""python -m src.factcheck VOICEOVER EVIDENCE CLAIM_MAP CLIPS META REPORT [--root DIR]"""
import argparse
import json
import sys
from pathlib import Path

from . import check, guard
from ..evidence.common import save

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--root', type=Path)
parser.add_argument('paths', nargs=6, type=Path)
args = parser.parse_args()
guard(args.root)
try:
    script, evidence, rows, clips, meta, report = args.paths
    result = check(script.read_bytes().decode('utf8'), *(json.loads(p.read_text()) for p in (evidence, rows, clips, meta)),
                   root=args.root, require_dispatch_db=True)
    save(report, result)
    sys.exit(result['exit_code'])
except (KeyError, TypeError, ValueError, AttributeError):
    print('{"error_code":"E_SCHEMA_INVALID"}')
    sys.exit(2)
