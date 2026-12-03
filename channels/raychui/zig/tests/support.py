"""Run the public `zig` command the way a production agent does, and read what it writes."""
import json
import subprocess
from pathlib import Path

ZIG = Path(__file__).resolve().parents[1] / "zig"


def run(args, check=True, env=None):
    return subprocess.run([str(ZIG), *args], capture_output=True, text=True, check=check, env=env)


def take(args):
    out = Path(args[args.index("--out") + 1])
    proc = run(["take", *args], check=False)
    if proc.returncode:
        raise AssertionError(f"zig take failed ({proc.returncode}):\n{proc.stdout}\n{proc.stderr}")
    return json.loads((out / "zig.json").read_text())
