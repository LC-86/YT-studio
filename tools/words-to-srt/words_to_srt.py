#!/usr/bin/env python3
"""把本期的逐词时间表 words.json 导出成字幕文件 SRT。

一句（一条字幕胶带）一条字幕：起止时间就是胶带出现和撤下的时间，
分行与胶带上的分行相同，所以导出的 SRT 与烧录字幕逐句对齐。

用法见同目录 README.md。只用 Python 标准库。
"""

from __future__ import annotations

import argparse
import json
import os
import math
import tempfile
import re
import sys
import unicodedata
from pathlib import Path

EPS = 1e-6


class InputError(Exception):
    pass


def load_sentences(path: Path) -> list[dict]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        raise InputError(f"{path}: 读不出 JSON：{e}") from e
    if not isinstance(data, dict) or data.get("version") != 1 or not isinstance(data.get("sentences"), list):
        raise InputError(f"{path}: 不是逐词时间表（要有 \"version\": 1 和 sentences 数组）")
    if not data["sentences"]:
        raise InputError("sentences 不能为空")
    problems: list[str] = []
    prev_end = None
    for i, s in enumerate(data["sentences"]):
        where = f"sentences[{i}]"
        try:
            start, end, lines = float(s["start"]), float(s["end"]), s["lines"]
        except (KeyError, TypeError, ValueError):
            problems.append(f"{where}：缺 start、end 或 lines")
            continue
        if not (math.isfinite(end) and 0 <= start < end):
            problems.append(f"{where}：end {end} 不晚于 start {start}")
        if prev_end is not None and start < prev_end - EPS:
            problems.append(f"{where}：start {start} 早于上一句的 end {prev_end}（句子重叠或倒序）")
        prev_end = end
        if not isinstance(lines, list) or not all(isinstance(line, list) for line in lines):
            raise InputError(f"{where}：lines 格式错误")
        words = [w for line in lines for w in line]
        if not lines or any(not line for line in lines) or not words:
            problems.append(f"{where}：有空行或没有词")
        last_ws = None
        for j, w in enumerate(words):
            try:
                ws, we, text = float(w["start"]), float(w["end"]), w["text"]
            except (KeyError, TypeError, ValueError):
                problems.append(f"{where} 第 {j + 1} 个词：缺 text、start 或 end")
                continue
            if not isinstance(text, str) or not text.strip() or "\n" in text or "\r" in text:
                problems.append(f"{where} 第 {j + 1} 个词：text 为空")
            if not math.isfinite(ws) or not math.isfinite(we) or ws < start - EPS or we > end + EPS:
                problems.append(f"{where} 第 {j + 1} 个词 “{text}”：{ws}–{we} 超出句子 {start}–{end}")
            if we < ws - EPS or (last_ws is not None and ws < last_ws - EPS):
                problems.append(f"{where} 第 {j + 1} 个词 “{text}”：时间倒序")
            last_ws = ws
    if problems:
        raise InputError(f"{path}: 逐词时间表有 {len(problems)} 处问题：\n  " + "\n  ".join(problems))
    return data["sentences"]


def fmt_time(t: float) -> str:
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def cue_lines(sentence: dict) -> list[str]:
    return [" ".join(w["text"].strip() for w in line) for line in sentence["lines"]]


def to_srt(sentences: list[dict]) -> str:
    blocks = []
    for n, s in enumerate(sentences, 1):
        text = "\n".join(cue_lines(s))
        blocks.append(f"{n}\n{fmt_time(float(s['start']))} --> {fmt_time(float(s['end']))}\n{text}\n")
    return "\n".join(blocks)


SRT_TIME = re.compile(r"^(\d{2}):(\d{2}):(\d{2}),(\d{3}) --> (\d{2}):(\d{2}):(\d{2}),(\d{3})$")


def parse_srt(text: str) -> list[tuple[float, float, str]]:
    cues = []
    for block in text.strip().split("\n\n"):
        rows = block.split("\n")
        m = SRT_TIME.match(rows[1]) if len(rows) >= 3 else None
        if not m:
            raise InputError(f"导出的 SRT 格式不对：{block[:80]!r}")
        g = [int(x) for x in m.groups()]
        a = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000
        b = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000
        cues.append((a, b, "\n".join(rows[2:])))
    return cues


def tokens(text: str) -> list[str]:
    """比对用的词序列：统一引号和破折号，转小写，只留字母、数字和词内撇号。"""
    text = unicodedata.normalize("NFKC", text)
    text = text.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    text = re.sub(r"[—–]", " ", text).lower()
    out = []
    for raw in text.split():
        t = re.sub(r"[^a-z0-9'%$.]", "", raw).strip("'.")
        if t:
            out.append(t)
    return out


def check_text(sentences: list[dict], files: list[Path]) -> tuple[bool, str]:
    srt_words = tokens(" ".join(" ".join(cue_lines(s)) for s in sentences))
    ref_words = tokens(" ".join(f.read_text(encoding="utf-8") for f in files))
    if srt_words == ref_words:
        return True, f"与 {' + '.join(f.name for f in files)} 逐词一致（{len(ref_words)} 词）"
    k = next((i for i, (a, b) in enumerate(zip(srt_words, ref_words)) if a != b), min(len(srt_words), len(ref_words)))
    ctx = lambda ws: " ".join(ws[max(0, k - 5): k + 5])
    return False, (
        f"与稿子不一致：字幕 {len(srt_words)} 词，稿子 {len(ref_words)} 词，第 {k + 1} 个词起不同\n"
        f"  字幕：…{ctx(srt_words)}…\n  稿子：…{ctx(ref_words)}…"
    )


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="逐词时间表 words.json → 字幕 SRT（一句一条，与烧录字幕逐句对齐）")
    ap.add_argument("words", type=Path, help="本期数据目录里渲染成片用的 words.json")
    ap.add_argument("-o", "--out", type=Path, required=True, help="输出的 .srt 路径")
    ap.add_argument("--check-text", type=Path, nargs="+", metavar="TXT",
                    help="可选：按顺序给出成片口播的全部文稿（如英文配音稿、结束语文字），核对字幕与稿子逐词一致")
    ap.add_argument("--duration", type=float, help="可选：成片时长（秒），核对最后一条字幕不超出成片")
    args = ap.parse_args(argv)

    try:
        sentences = load_sentences(args.words)
        srt = to_srt(sentences)
        # 回读核对：条数、起止时间与输入逐条相同（误差不超过取整的 0.5 毫秒）
        cues = parse_srt(srt)
        if len(cues) != len(sentences):
            raise InputError(f"回读条数 {len(cues)} ≠ 句数 {len(sentences)}")
        for i, ((a, b, text), s) in enumerate(zip(cues, sentences)):
            if abs(a - float(s["start"])) > 0.0005 + EPS or abs(b - float(s["end"])) > 0.0005 + EPS:
                raise InputError(f"第 {i + 1} 条回读时间与输入不符")
            if b <= a:
                raise InputError("毫秒取整后字幕时长为零")
            if text != "\n".join(cue_lines(s)):
                raise InputError(f"第 {i + 1} 条回读文字与输入不符")
        if args.duration is not None and not (
            math.isfinite(args.duration) and float(sentences[-1]["end"]) <= args.duration + EPS
        ):
            raise InputError("字幕超出成片时长")
        if args.check_text:
            same, msg = check_text(sentences, args.check_text)
            if not same:
                raise InputError(msg)
            print(msg)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=args.out.parent, delete=False) as tmp:
            try:
                tmp.write(srt.encode("utf-8"))
                tmp.close()
                os.replace(tmp.name, args.out)
            finally:
                Path(tmp.name).unlink(missing_ok=True)
    except (InputError, OSError, UnicodeError, OverflowError) as e:
        print(f"错误：{e}", file=sys.stderr)
        return 1

    n_words = sum(len(line) for s in sentences for line in s["lines"])
    longest = max(sentences, key=lambda s: float(s["end"]) - float(s["start"]))
    widest = max((len(t) for s in sentences for t in cue_lines(s)), default=0)
    max_lines = max(len(s["lines"]) for s in sentences)
    print(f"已写出 {args.out}")
    print(f"  字幕 {len(sentences)} 条，{n_words} 词，{fmt_time(float(sentences[0]['start']))} → {fmt_time(float(sentences[-1]['end']))}")
    print(f"  回读核对：条数、起止时间、分行文字与 words.json 逐条相同")
    print(f"  最长一条 {float(longest['end']) - float(longest['start']):.2f} 秒（从 {fmt_time(float(longest['start']))} 起）；"
          f"每条最多 {max_lines} 行，最长一行 {widest} 个字符")

    return 0


if __name__ == "__main__":
    sys.exit(main())
