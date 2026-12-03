"""测试共用：v11 数据的位置、按名取违规样例、只看某条规则的结果。"""
import tempfile
from pathlib import Path

from checkkit import fixtures

HERE = Path(__file__).resolve().parent
V11_DATA = fixtures.V11_DATA


def violation_dir(name: str) -> Path:
    """把违规样例（v11 + 补丁）写成一个临时数据目录。"""
    out = Path(tempfile.mkdtemp(prefix=f"violation-{name}-"))
    fixtures.materialize(name, out)
    return out


def rule(report, rule_id: str):
    return next(r for r in report.rules if r.id == rule_id)


def overlaps(problem, window) -> bool:
    return problem.start <= window["to"] and problem.end >= window["from"]
