#!/usr/bin/env python3
"""检查 Git 跟踪的非期目录 Markdown 相对链接。"""
import argparse
import re
import subprocess
from pathlib import Path
from urllib.parse import unquote, urlsplit

LINK = re.compile(r'\]\(\s*(?:<([^>]+)>|([^\s)]+))|^\s*\[[^\]]+\]:\s*<?([^>\s]+)', re.M)
LEGACY = re.compile(r'(?:^|/)(?:(?:频道档案|频道章程|认可样例)\.md$|prompts/|repackage/20261207(?:/|$))')


def problems(file):
    text = file.read_text(encoding="utf8")
    text = re.sub(r'^```.*?^```', lambda m: '\n' * m[0].count('\n'), text, flags=re.M | re.S)
    for match in LINK.finditer(text):
        url = urlsplit(next(x for x in match.groups() if x))
        path = unquote(url.path)
        if not path or url.scheme or url.netloc:
            continue
        target = file.parent / path
        if LEGACY.search(path) or not target.exists():
            yield f"{file}:{text.count(chr(10), 0, match.start())+1}: {path}"


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    root = Path(__file__).resolve().parents[2]
    files = subprocess.check_output(["git", "ls-files", "-z", "--", "*.md"], cwd=root).decode().split("\0")
    errors = []
    # The frozen episode transcript in the previz fixture references two omitted sidecars.
    fixture = "channels/raychui/stage/fixtures/previz-12/旁白时间表.md"
    omitted = {"3: 留白记录.md", "3: 逐词时间表.tsv", "75: 留白记录.md"}
    for f in files:
        if not f or "episodes" in Path(f).parts:
            continue
        for error in problems(root / f):
            if f == fixture and error.split(":", 1)[1] in omitted:
                print("历史样例缺附件", error)
            else:
                errors.append(error)
    print("\n".join(errors) or "文档链接检查通过")
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
