#!/usr/bin/env python3
"""Validate a local publish package. No network or account required."""
import argparse
import json
import re
import sys
from pathlib import Path

ACRONYMS = set("AI GPT CLI API UI UX MCP SDK OS PR CI HTML SVG JSON SRT TTS LLM".split())
CLAIM = re.compile(r"\b(?:I (?:tested|tried|gave|let|made)|my test|tested|hands[- ]on|full test)\b", re.I)
VERSION = re.compile(r"\b(?:19|20)\d{2}\b|\b(?:v(?:ersion)?\s*|gpt[- ]?)\d+(?:\.\d+)*|\b\d+(?:\.\d+)+\b", re.I)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def title_errors(data, forbidden):
    titles = data.get("titles", data.get("sets", data.get("titleSets", [])))
    if isinstance(titles, dict):
        titles = [titles[key] for key in ("A", "B", "C")]
    if len(titles) != 3:
        yield "T3 需要 A/B/C 三套标题"
        return
    digits = []
    for key, item in zip("ABC", titles):
        if isinstance(item, str):
            item = {"title": item}
        title = item["title"].strip()
        config = {**data, **item}
        keyword = config.get("mainKeyword", config.get("main_keyword", config.get("keyword", "")))
        noun = config.get("properNoun", config.get("proper_noun", ""))
        if not title or len(title) > 55:
            yield f"T1 {key} 标题长度"
        if keyword and keyword.casefold() not in title[:40].casefold():
            yield f"T2 {key} 关键词位置"
        if noun:
            prefix, match, _ = title.casefold().partition(noun.casefold())
            if not match or len(re.findall(r"\b\w+\b", prefix)) > 2:
                yield f"T2 {key} 专名位置"
        digits.append(bool(re.search(r"\d", VERSION.sub("", title))))
        if sum(w not in ACRONYMS for w in re.findall(r"\b[A-Z]{2,}\b", title)) > 1:
            yield f"T4 {key} 大写词"
        if CLAIM.search(title):
            yield f"T5 {key} 实测"
        if re.search(r":\s*(?:stop|why your)\b", title, re.I):
            yield f"T6 {key} 副标题"
        if re.search("[#<>]", title) or any(s.casefold() in title.casefold() for s in forbidden if s):
            yield f"T8 {key} 禁用内容"
    if not digits[0] or sum(digits) < 2:
        yield "T3 A 套和至少另一套须有具体数字"


def chapter_errors(chapters):
    if len(chapters) < 3:
        yield "章节少于三章"
    last = -10
    for i, chapter in enumerate(chapters):
        if isinstance(chapter, str):
            stamp, _, title = chapter.strip().partition(" ")
        else:
            stamp = chapter.get("time", chapter.get("start"))
            title = chapter["title"]
        if isinstance(stamp, str):
            if not re.fullmatch(r"(?:\d+:)?\d+:[0-5]\d", stamp):
                yield "章节时间格式"
                continue
            seconds = 0
            for part in stamp.split(":"):
                seconds = seconds * 60 + int(part)
        else:
            seconds = stamp
        if (i == 0 and seconds != 0) or seconds - last < 10 or not 1 <= len(title.strip()) <= 40:
            yield f"章节 {i+1} 起点、间隔或标题不合规"
        last = seconds


def validate(data, source):
    forbidden = [v for k in ("names", "channels", "titles", "links", "forbidden")
                 for v in source.get(k, []) if v not in source.get("allow", [])]
    yield from title_errors(data, forbidden)
    description = data["description"]
    if len(description) > 5000 or re.search("[<>]", description):
        yield "描述长度或字符"
    hashtags = data.get("hashtags", re.findall(r"(?<!\w)#\w+", description))
    if not 3 <= len(hashtags) <= 5:
        yield "话题标签须有 3–5 个"
    chapters = data.get("chapters", re.findall(r"^\d+:.*$", description, re.M))
    yield from chapter_errors(chapters)
    tags = data["tags"]
    if not isinstance(tags, list) or len(",".join(f'"{t}"' if " " in t else t for t in tags)) > 500:
        yield "标签总长或格式"
    shorts = data.get("shorts", data.get("shortsTitle", data.get("shorts_title", [])))
    for item in shorts if isinstance(shorts, list) else [shorts]:
        title = item if isinstance(item, str) else item["title"]
        if len(title) > 70 or "#shorts" in title.lower():
            yield "Shorts 标题"


def residuals(mapping, words, srt):
    captions = {}
    if words:
        captions[words] = " ".join(w["text"] for s in read(words)["sentences"]
                                   for line in s["lines"] for w in line)
    if srt:
        captions[srt] = " ".join(line for line in srt.read_text().splitlines()
                                 if "-->" not in line and not line.isdigit())
    for line in mapping.read_text().splitlines():
        if not line.strip().startswith("|"):
            continue
        spoken, display, *_ = [cell.strip(" `") for cell in line.strip().strip("|").split("|")]
        if not spoken or spoken == display or not re.search("[A-Za-z]", spoken):
            continue
        pattern = r"(?<!\w)" + r"\s+".join(map(re.escape, spoken.split())) + r"(?!\w)"
        for file, text in captions.items():
            if re.search(pattern, text, re.I):
                yield f"{file} 口播拼写残留 {spoken}"


def publish_schema():
    text = {"type": "string"}
    config = {"mainKeyword": text, "properNoun": text}
    title = {**text, "minLength": 1, "maxLength": 55, "pattern": "^[^#<>]+$"}
    entry = {"oneOf": [title, {"type": "object", "required": ["title"],
                               "properties": {"title": title, **config}}]}
    stamp = {"oneOf": [{"type": "number", "minimum": 0},
                       {**text, "pattern": r"^(?:\d+:)?\d+:[0-5]\d$"}]}
    chapter = {"type": "object", "required": ["title"],
               "anyOf": [{"required": ["time"]}, {"required": ["start"]}],
               "properties": {"time": stamp, "start": stamp,
                              "title": {**text, "minLength": 1, "maxLength": 40}}}
    short = {**text, "maxLength": 70, "not": {"pattern": "#[Ss][Hh][Oo][Rr][Tt][Ss]"}}
    clip = {"oneOf": [short, {"type": "object", "required": ["title"],
                              "properties": {"title": short}}]}
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "type": "object", "required": ["titles", "description", "tags"],
        "properties": {
            **config,
            "titles": {"oneOf": [
                {"type": "array", "minItems": 3, "maxItems": 3, "items": entry},
                {"type": "object", "required": list("ABC"),
                 "properties": {k: entry for k in "ABC"}}]},
            "description": {**text, "maxLength": 5000, "pattern": "^[^<>]*$"},
            "chapters": {"type": "array", "minItems": 3, "items": {"oneOf": [
                {**text, "pattern": r"^(?:\d+:)?\d+:[0-5]\d .{1,40}$"}, chapter]}},
            "hashtags": {"type": "array", "minItems": 3, "maxItems": 5, "items": text},
            "tags": {"type": "array", "items": {**text, "maxLength": 500}},
            "shorts": {"oneOf": [clip, {"type": "array", "items": clip}]},
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--publish", type=Path)
    mode.add_argument("--schema", action="store_true")
    for name in ("source-creator", "words", "srt", "spelling-map"):
        parser.add_argument("--"+name, type=Path)
    args = parser.parse_args()
    if args.schema:
        print(json.dumps(publish_schema(), indent=2))
        return 0
    try:
        errors = list(validate(read(args.publish), read(args.source_creator) if args.source_creator else {}))
        if args.words or args.srt:
            mapping = args.spelling_map or args.publish.parent / "口播拼写映射表.md"
            errors.extend(residuals(mapping, args.words, args.srt))
    except (OSError, ValueError, TypeError, AttributeError, KeyError) as err:
        parser.error(str(err))
    print("\n".join(errors) or "发布包检查通过")
    return int(bool(errors))


if __name__ == "__main__":
    sys.exit(main())
