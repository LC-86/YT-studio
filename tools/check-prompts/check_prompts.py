#!/usr/bin/env python3
"""扫描 workflows/ 下全部 .md（含子目录）：出现要求真实复做、复测、录屏、截图的指令就报错。

规则见同目录 README.md。用法：
  python3 tools/check-prompts/check_prompts.py [提示词目录] [--allow 白名单.json]
不带参数时扫仓库的 workflows/，白名单用同目录的 allow.json。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent

# 命中词：要求真实复做、复测、录屏、截图的说法
TERMS = re.compile(r"待复做|复做|复测|录屏|截图|screen[ -]?record\w*|screenshots?", re.IGNORECASE)
# 分句：否定只管到本分句为止（顿号、“和”不断句，所以「不用录屏和截图」整句算否定）
CLAUSE_END = re.compile(r"[，。；：！？,.;:!?]")
# 否定词出现在命中词之前、同一分句内，算否定句
NEGATION = re.compile(r"不|别|勿|禁止|无需|没有|\bno\b|\bnot\b|n't\b|\bnever\b|\bwithout\b", re.IGNORECASE)
# 带“不”但不表示否定的词
NOT_NEGATION = re.compile(r"不仅|不只|不但|不论|不管")


def negated(line: str, start: int) -> bool:
    clause_start = 0
    for m in CLAUSE_END.finditer(line, 0, start):
        clause_start = m.end()
    before = NOT_NEGATION.sub("", line[clause_start:start])
    return bool(NEGATION.search(before))


def load_allow(path: Path | None) -> list[dict]:
    if path is None:
        return []
    entries = json.loads(path.read_text(encoding="utf-8"))
    for e in entries:
        if not (e.get("file") and e.get("text") and e.get("why")):
            raise SystemExit(f"白名单条目缺 file、text 或 why：{e}")
    return entries


def check(prompt_dir: Path, allow: list[dict]) -> list[str]:
    problems: list[str] = []
    used = [False] * len(allow)
    for path in sorted(prompt_dir.rglob("*.md")):
        rel = path.relative_to(REPO) if path.is_relative_to(REPO) else path
        key = path.relative_to(prompt_dir).as_posix()
        for no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            hits = [m for m in TERMS.finditer(line) if not negated(line, m.start())]
            if not hits:
                continue
            allowed = False
            for i, e in enumerate(allow):
                if e["file"] == key and e["text"] in line:
                    used[i] = allowed = True
            if allowed:
                continue
            words = "、".join(dict.fromkeys(m.group(0) for m in hits))
            problems.append(f"{rel}:{no}: 出现「{words}」：{line.strip()}")
    for e, u in zip(allow, used):
        if not u and (prompt_dir / e["file"]).exists():
            problems.append(f"白名单条目已不再命中，删掉它：{e['file']}「{e['text']}」")
    return problems


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("dir", nargs="?", default=str(REPO / "workflows"))
    ap.add_argument("--allow", default=str(HERE / "allow.json"), help="白名单 JSON；写 none 表示不用白名单")
    args = ap.parse_args(argv)
    allow = load_allow(None if args.allow == "none" else Path(args.allow))
    problems = check(Path(args.dir).resolve(), allow)
    for p in problems:
        print(p)
    if problems:
        print(f"提示词检查不通过：{len(problems)} 处。提示词不写真实复做、复测、录屏、截图的要求，"
              "画面按稿件生成（规则见 tools/check-prompts/README.md）。")
        return 1
    print("提示词检查通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
