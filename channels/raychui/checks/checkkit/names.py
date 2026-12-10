"""按期检查对外文字里的源视频作者信息。"""
from __future__ import annotations

import json
import re
import sys
from bisect import bisect_right
from pathlib import Path

REGISTRY = "source-creator.json"
FIELDS = ("names", "channels", "titles", "links", "allow")
TEXT_SUFFIXES = {
    ".json", ".md", ".txt", ".srt", ".vtt", ".ass", ".ssa", ".html", ".htm",
    ".csv", ".tsv", ".xml", ".yaml", ".yml", ".toml", ".jsonl",
    ".py", ".sh", ".ts", ".js", ".css",
}
SCAN_DIRS = {"source", "publish", "shorts"}
SCAN_FILES = {"words.json", "英文配音稿.txt", "storyboard/storyboard.json", "素材写法片段.json"}
INTERNAL_DIRS = {"reviews", "sound", "plane", "scripts", "录音", "对齐质量报告", "sample-p18-p22", "检查截帧"}
INTERNAL_FILES = {
    REGISTRY, "README.md", "来源素材.md", "收库记录.md", "清理清单.md",
    "原片内容清单.md", "改稿选材清单.md", "改编提纲.md", "中英对照审稿.md",
    "本期讲述提示.md", "旁白时间表.md", "逐词抽查.md", "整期旁白交付说明.md",
    "旁白音质诊断报告.md", "素材单.md", "素材交接.md", "整片制作记录.md",
    "成片检查记录.md", "storyboard/全片制作卡.md", "storyboard/样片制作卡.md",
    "storyboard/分镜页.html",
}


def read_registry(path: Path) -> dict:
    registry = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(registry, dict):
        raise ValueError("登记内容应为 JSON 对象")
    for field in FIELDS:
        terms = registry.get(field)
        if not isinstance(terms, list) or any(
            not isinstance(term, str) or not term.strip() for term in terms
        ):
            raise ValueError(f"{field} 应为非空字符串组成的数组")
    if not registry["names"]:
        reason = registry.get("reason")
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("names 为空时必须填写 reason")
    return registry


def term_pattern(term: str, substring: bool = False) -> str:
    # 英文词边界以字母和数字为准，素材名里的连字符和下划线都算分隔。
    escaped = re.escape(term)
    if substring or re.search(r"[\u3400-\u9fff\U00020000-\U000323af]", term):
        return escaped
    return rf"(?<![a-z0-9]){escaped}(?![a-z0-9])"


def compile_patterns(registry: dict) -> tuple[re.Pattern, re.Pattern]:
    links = set(registry["links"])
    terms = {term for field in FIELDS[:-1] for term in registry[field]}
    forbidden = sorted(terms, key=lambda term: (-len(term), term))
    allow = sorted(registry["allow"], key=lambda term: (-len(term), term))
    blocked_pattern = "|".join(term_pattern(term, term in links) for term in forbidden)
    allowed_pattern = "|".join(term_pattern(term) for term in allow)
    return re.compile(blocked_pattern or r"(?!)", re.IGNORECASE), re.compile(allowed_pattern or r"(?!)", re.IGNORECASE)


def pointer(parent: str, key: str | int) -> str:
    return parent + "/" + str(key).replace("~", "~0").replace("/", "~1")


def json_strings(value, loc=""):
    if isinstance(value, str):
        yield loc, value
    elif isinstance(value, dict):
        for key, child in value.items():
            child_loc = pointer(loc, key)
            yield child_loc, key
            yield from json_strings(child, child_loc)
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from json_strings(child, pointer(loc, index))


def caption_strings(doc: dict):
    """逐词时间表的句子连起来扫描，命中指回对应词的 JSON 位置。"""
    for index, sentence in enumerate(doc["sentences"]):
        caption_loc = f"/sentences/{index}"
        lines = sentence.get("lines") if isinstance(sentence, dict) else None
        if not isinstance(lines, list) or any(
            not isinstance(line, list) or any(not isinstance(word, dict) for word in line)
            for line in lines
        ):
            for loc, value in json_strings(sentence, caption_loc):
                yield loc, value, None
            continue
        parts = []
        positions = []
        offset = 0
        for line_index, line in enumerate(lines):
            for word_index, word in enumerate(line):
                loc = f"{caption_loc}/lines/{line_index}/{word_index}"
                for key, child in word.items():
                    if key != "text":
                        for child_loc, value in json_strings(child, pointer(loc, key)):
                            yield child_loc, value, None
                if isinstance(word.get("text"), str):
                    parts.append(word["text"])
                    positions.append((offset, loc + "/text"))
                    offset += len(word["text"]) + 1
        if parts:
            yield caption_loc + "/lines", " ".join(parts), positions
        for key, child in sentence.items():
            if key != "lines":
                for loc, value in json_strings(child, pointer(caption_loc, key)):
                    yield loc, value, None


def text_positions(path: Path):
    content = path.read_text(encoding="utf-8-sig")
    if path.suffix.lower() == ".json":
        doc = json.loads(content)
        if path.name == "words.json" and isinstance(doc, dict) and isinstance(doc.get("sentences"), list):
            yield from caption_strings(doc)
            doc = {key: value for key, value in doc.items() if key != "sentences"}
        for loc, value in json_strings(doc):
            yield loc, value, None
    else:
        for line, value in enumerate(content.splitlines(), start=1):
            yield str(line), value, None


def scan_file(path: Path, rel: Path, forbidden: re.Pattern, allow: re.Pattern) -> bool:
    found = False
    for loc, value, positions in text_positions(path):
        permitted = list(allow.finditer(value))
        for match in forbidden.finditer(value):
            start, end = match.span()
            if any(item.start() <= start and end <= item.end() for item in permitted):
                continue
            if positions:
                word_index = bisect_right(positions, (start, "\U0010ffff")) - 1
                loc = positions[word_index][1]
            snippet = value[max(0, start - 30):end + 30]
            snippet = snippet.replace("\n", r"\n").replace("\r", r"\r")
            location = loc or '\"\"'  # JSON 根指针是空字符串。
            print(f"{rel}:{location}: {match.group()} → {snippet}")
            found = True
    return found


def check_names(episode: Path) -> int:
    registration = episode / REGISTRY
    try:
        registry = read_registry(registration)
    except FileNotFoundError:
        print(f"缺登记文件：{registration}", file=sys.stderr)
        return 2
    except (OSError, ValueError) as err:
        print(f"登记有误：{registration}: {err}", file=sys.stderr)
        return 2

    forbidden, allow = compile_patterns(registry)
    found = False
    for path in sorted(episode.rglob("*")):
        if path.suffix.lower() not in TEXT_SUFFIXES or not path.is_file():
            continue
        rel = path.relative_to(episode)
        name = rel.as_posix()
        if name in INTERNAL_FILES or rel.parts[0] in INTERNAL_DIRS or rel.parts[:2] == ("storyboard", "检查截帧"):
            continue
        if name in SCAN_FILES or rel.parts[0] in SCAN_DIRS or (rel.parent == Path("data") and rel.suffix.lower() == ".json"):
            try:
                found |= scan_file(path, rel, forbidden, allow)
            except (OSError, ValueError) as err:
                print(f"扫描输入有误：{rel}: {err}", file=sys.stderr)
                return 2
        else:
            print(f"未归类：{rel}")
    return int(found)
