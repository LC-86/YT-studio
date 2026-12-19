"""由 storyboard_plan.py + 段落时间表生成 studio-b storyboard.json，并本地跑运动门。

用法：
  build_storyboard.py OUT.json --voiceover voiceover.txt (--words words.json | --duration 546.08)
                      [--sample 38] [--ticket T] [--models a,b]
有 words.json 时按逐词时间定位每段起止；没有时按段落词数比例摊到总时长（只用于计划稿）。
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import storyboard_plan as plan  # noqa: E402

TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9'’.%\-]*")


def paragraphs(path):
    return [p.strip() for p in Path(path).read_text().split("\n\n") if p.strip()]


def spans_from_words(paras, words):
    flat = [w for s in json.loads(Path(words).read_text())["sentences"] for line in s["lines"] for w in line]
    spans, i = [], 0
    for p in paras:
        n = len(TOKEN.findall(p))
        chunk = flat[i:i + n]
        if len(chunk) < n:
            raise SystemExit(f"words.json 词数不足：段 {len(spans) + 1}")
        spans.append((chunk[0]["start"], chunk[-1]["end"]))
        i += n
    if i != len(flat):
        raise SystemExit(f"words.json 词数 {len(flat)} 与稿件 {i} 不符")
    return spans


def spans_from_duration(paras, duration):
    counts = [len(TOKEN.findall(p)) for p in paras]
    total, t, spans = sum(counts), 0.5, []
    usable = duration - 1.0
    for c in counts:
        d = usable * c / total
        spans.append((t, t + d))
        t += d
    return spans


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out", type=Path)
    ap.add_argument("--voiceover", required=True)
    ap.add_argument("--words")
    ap.add_argument("--duration", type=float)
    ap.add_argument("--sample", type=float, default=38)
    ap.add_argument("--ticket", default="ep17-gpt-live-1-2-is-here")
    ap.add_argument("--models", default="claude-opus-5-5")
    ap.add_argument("--studio-b", default="/Volumes/MySSD/10-Projects/apps/YT-studio/worktrees/pearlfish/tools/studio-b")
    a = ap.parse_args()
    paras = paragraphs(a.voiceover)
    if a.words:
        spans = spans_from_words(paras, a.words)
        duration = a.duration or spans[-1][1] + 1.0
    else:
        duration = a.duration
        spans = spans_from_duration(paras, duration)
    beats = []
    for (p, pos, kind, trig, target, before, after, how) in plan.BEATS:
        if p > len(paras):
            raise SystemExit(f"分镜引用段 {p}，稿件只有 {len(paras)} 段")
        s, e = spans[p - 1]
        start = round(s + pos * (e - s), 2)
        beats.append(dict(start_sec=start, end_sec=round(min(start + 1.6, duration), 2),
                          change_class_expected=kind, trigger=trig, target=target,
                          before_state=before, after_state=after, technique=how, paragraph=p))
    beats.sort(key=lambda b: b["start_sec"])
    board = dict(schema="studio_b.storyboard.v1", episode_slug="ep17-gpt-live-1-2-is-here",
                 visual_device=plan.VISUAL_DEVICE, duration_sec=round(duration, 2),
                 sample_seconds=a.sample, ticket=a.ticket,
                 production_models=[m for m in a.models.split(",") if m],
                 units=[dict(id=u, paragraphs=[r.start, r.stop - 1], gist=g) for u, r, g in plan.UNITS],
                 paragraph_spans=[[round(s, 2), round(e, 2)] for s, e in spans],
                 beats=beats)
    a.out.write_text(json.dumps(board, ensure_ascii=False, indent=1) + "\n")
    sys.path.insert(0, a.studio_b)
    from src.quality import motion_gate
    r = motion_gate.check_storyboard(beats, board["duration_sec"], plan.VISUAL_DEVICE)
    print(json.dumps({k: r.get(k) for k in ("verdict", "error_code", "max_consecutive_cd_sec", "change_count", "cd_runs", "reason")
                      if k in r}, ensure_ascii=False))
    print("beats", len(beats), "duration", board["duration_sec"])


if __name__ == "__main__":
    main()
