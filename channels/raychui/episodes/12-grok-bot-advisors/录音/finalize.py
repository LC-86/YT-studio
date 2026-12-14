"""整轨定下后：逐词时间表（底座 align）、抽查、旁白时间表。在 Qwen3-TTS 运行环境的 Python 里跑。

    <TTS 目录>/.venv/bin/python -I -B finalize.py

读：大文件库 episodes/12-grok-bot-advisors/narration/full.wav 和 picks.json，上一级《英文配音稿.txt》《中英对照审稿.md》。
写（上一级期目录）：逐词时间表.json、对齐质量报告/、旁白时间表.md、逐词抽查.md
"""
from __future__ import annotations

import difflib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_narration as mn  # noqa: E402

SRC = mn.SRC
STAGE = Path(os.environ.get("STAGE_DIR", str(Path(__file__).resolve().parents[3] / "stage")))
FULL = mn.OUT_DIR / "full.wav"
WORK = mn.WORK / "final"
ENV = {**os.environ, "HF_HUB_OFFLINE": "1", "TMPDIR": str(mn.WORK),
       "HF_HOME": os.environ.get("HF_HOME", "/Volumes/MySSD/80-Runtime/hf-cache")}


def sh(cmd: list[str], cwd: Path | None = None, ok=(0,)) -> subprocess.CompletedProcess:
    p = subprocess.run(cmd, cwd=cwd, env=ENV, capture_output=True, text=True)
    if p.returncode not in ok:
        sys.exit(f"失败：{' '.join(cmd)}\n{p.stdout[-3000:]}\n{p.stderr[-3000:]}")
    return p


def flat(words_json: Path) -> list[dict]:
    d = json.loads(words_json.read_text())
    return [w for s in d["sentences"] for l in s["lines"] for w in l]


def fmt(t: float) -> str:
    m, s = divmod(t, 60)
    return f"{int(m)}:{s:06.3f}"


def clip_transcribe(start: float, end: float, tag: str) -> list[dict]:
    wav, out = WORK / f"{tag}.wav", WORK / f"{tag}.json"
    mn.ffmpeg("-f", "lavfi", "-t", "0.6", "-i", f"anullsrc=r={mn.RATE}:cl=mono", "-ss", f"{start:.3f}", "-to", f"{end:.3f}",
              "-i", str(FULL), "-filter_complex", "[0][1]concat=n=2:v=0:a=1", "-c:a", "pcm_s16le", str(wav))
    if out.exists():
        out.unlink()
    job = WORK / f"{tag}-job.json"
    job.write_text(json.dumps(dict(model=mn.WHISPER, items=[dict(audio=str(wav), out=str(out))])))
    sh([str(mn.TTS_PYTHON), "-I", "-B", str(mn.HERE / "tts_worker.py"), "transcribe", str(job)])
    ws = json.loads(out.read_text())["words"]
    return [dict(w, start=w["start"] - 0.6 + start, end=w["end"] - 0.6 + start) for w in ws]


def normalize_transcript(src: Path, dst: Path) -> int:
    xs = json.loads(src.read_text())["words"]
    items = []
    for x in xs:
        t = x["text"].strip()
        if items and re.fullmatch(r"\.\d+%?[.,?!]?", t) and re.search(r"\d$", items[-1]["text"]):
            items[-1].update(text=items[-1]["text"] + t, end=x["end"])
        else:
            items.append(dict(x))
    out = []
    for x in items:
        value = x["text"].strip('.,!?“”":').lower()
        clean = {
            "dr": "Doctor", "dr.": "Doctor", "v2": "version two",
            "metabot": "MetaBot", "grokbot": "Grok Bot", "eggbot": "Eggbot",
            "30%": "thirty percent", "40%": "forty percent", "10%": "ten percent",
            "$100m": "A Hundred Million Dollar",
        }.get(value, x["text"])
        match = re.fullmatch(r"(\$?)(\d+)(?:\.(\d+))?(%)?", value)
        if match:
            cash, n, d, sym = match.groups()
            clean = mn.num_words(int(n))
            if cash:
                clean += " dollar" if int(n) == 1 else " dollars"
            elif d:
                clean += " point " + " ".join(mn.ONES[int(k)] for k in d)
            if sym:
                clean += " percent"
        toks = clean.split()
        if not toks:
            toks = [x["text"]]
        for j, tok in enumerate(toks):
            span = (x["end"] - x["start"]) / len(toks)
            out.append(dict(text=tok, start=round(x["start"] + j * span, 3), end=round(x["start"] + (j + 1) * span, 3)))
    dst.write_text(json.dumps(dict(words=out), ensure_ascii=False))
    return len(out) - len(xs)


EDGE_DB, MIN_SIL = -45.0, 0.10


def silent_runs(lv: np.ndarray, a: int, b: int) -> list[tuple[int, int]]:
    out, i = [], a
    while i < b:
        if lv[i] < EDGE_DB:
            j = i
            while j < b and lv[j] < EDGE_DB:
                j += 1
            out.append((i, j))
            i = j
        else:
            i += 1
    return out


def calibrate(words_json: Path, lv: np.ndarray) -> dict:
    d = json.loads(words_json.read_text())
    ws = [w for s in d["sentences"] for l in s["lines"] for w in l]
    moved = []

    def onset(t0, t1):
        a, b = int(t0 * 100), min(len(lv), int(t1 * 100) + 1)
        for i in range(a, b):
            if lv[i] >= EDGE_DB:
                return i / 100
        return None

    o = onset(0, ws[0]["end"])
    if o is not None and abs(o - ws[0]["start"]) > 0.0:
        moved.append(("start", 0, ws[0]["start"], o))
        ws[0]["start"] = o
    last = ws[-1]
    a, b = int(last["start"] * 100), min(len(lv), int((last["end"] + 1.0) * 100))
    loud = [i for i in range(a, b) if lv[i] >= EDGE_DB]
    if loud:
        e = round((loud[-1] + 1) / 100, 3)
        if abs(e - last["end"]) > 1e-6:
            moved.append(("end", len(ws) - 1, last["end"], e))
            last["end"] = e
    for i in range(len(ws) - 1):
        w, v = ws[i], ws[i + 1]
        a = max(int((w["start"] + 0.05) * 100), int((w["end"] - 0.25) * 100))
        b = min(len(lv), int((v["end"] - 0.05) * 100))
        runs = [r for r in silent_runs(lv, a, b) if (r[1] - r[0]) / 100 >= MIN_SIL]
        if not runs:
            continue
        mid = (w["end"] + v["start"]) / 2
        r = min(runs, key=lambda r: 0 if r[0] / 100 <= mid <= r[1] / 100 else min(abs(r[0] / 100 - mid), abs(r[1] / 100 - mid)))
        e, s = round(r[0] / 100, 3), round(r[1] / 100, 3)
        if e > w["start"] + 0.04 and abs(e - w["end"]) > 1e-6:
            moved.append(("end", i, w["end"], e))
            w["end"] = e
        if s < v["end"] - 0.04 and abs(s - v["start"]) > 1e-6:
            moved.append(("start", i + 1, v["start"], s))
            v["start"] = s
    for s_ in d["sentences"]:
        s_["start"] = s_["lines"][0][0]["start"]
        s_["end"] = s_["lines"][-1][-1]["end"]
    words_json.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n")
    deltas = [abs(m[3] - m[2]) for m in moved]
    return dict(count=len(moved), max=round(max(deltas), 3) if deltas else 0, over_01=sum(x > 0.1 for x in deltas))


def acoustic_edges(lv: np.ndarray, w: dict, prev: dict | None, nxt: dict | None) -> tuple[float | None, float | None]:
    so = eo = None
    lo = int(((prev["end"] if prev else 0) - 0.05) * 100)
    hi = int(min(w["start"] + 0.3, w["end"] - 0.05) * 100)
    runs = [r for r in silent_runs(lv, max(0, lo), min(len(lv), hi)) if (r[1] - r[0]) / 100 >= MIN_SIL or r[0] <= 0]
    if runs:
        so = runs[-1][1] / 100
    lo = int(max(w["end"] - 0.3, w["start"] + 0.05) * 100)
    hi = int(((nxt["start"] if nxt else w["end"] + 0.5) + 0.05) * 100)
    runs = [r for r in silent_runs(lv, max(0, lo), min(len(lv), hi)) if (r[1] - r[0]) / 100 >= MIN_SIL or r[1] >= len(lv)]
    if runs:
        eo = runs[0][0] / 100
    return so, eo


def spot(words: list[dict], i0: int, label: str, lv: np.ndarray) -> tuple[str, float]:
    seg = words[i0:i0 + 10]
    a, b = max(0.0, seg[0]["start"] - 1.0), seg[-1]["end"] + 1.0
    heard = clip_transcribe(a, b, f"spot-{label}")
    raw = WORK / f"spot-{label}-raw.json"
    raw.write_text(json.dumps(dict(words=[dict(text=x["word"].strip(), start=x["start"], end=x["end"]) for x in heard])))
    out = WORK / f"spot-{label}-words.json"
    normalize_transcript(raw, out)
    heard = json.loads(out.read_text())["words"]
    hn = [" ".join(mn.canon(mn.norm_tokens(w["text"]))) for w in heard]
    sn = [" ".join(mn.canon(mn.norm_tokens(w["text"]))) for w in seg]
    rows, worst = [], 0.0
    sm = difflib.SequenceMatcher(a=sn, b=hn, autojunk=False)
    pairs = {}
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for i, j in zip(range(i1, i2), range(j1, j2)):
                pairs[i] = j
    for i, w in enumerate(seg):
        g = i0 + i
        so, eo = acoustic_edges(lv, w, words[g - 1] if g else None, words[g + 1] if g + 1 < len(words) else None)
        h = heard[pairs[i]] if i in pairs else None
        rs = so if so is not None else (h["start"] if h else None)
        re_ = eo if eo is not None else (h["end"] if h else None)
        if rs is None or re_ is None:
            raise ValueError(f"第 {g+1} 词（{w['text']}）未对上，不能作为抽查证据")
        ds, de = abs(w["start"] - rs), abs(w["end"] - re_)
        worst = max(worst, ds, de)
        tag = lambda x: "声" if x is not None else "转"
        rows.append(f"| {g + 1} | {w['text']} | {w['start']:.3f} | {w['end']:.3f} | {rs:.3f}（{tag(so)}） | {re_:.3f}（{tag(eo)}） | {ds:.3f} | {de:.3f} |")
    head = (f"### {label}（第 {i0 + 1}–{i0 + 10} 词）\n\n独立转写范围 {a:.2f}–{b:.2f} 秒（前垫 0.6 秒静音）。最大偏差 {worst:.3f} 秒。\n\n"
            "| # | 词 | 时间表起 | 时间表止 | 原声起 | 原声止 | 起差 | 止差 |\n|---:|---|---:|---:|---:|---:|---:|---:|\n")
    return head + "\n".join(rows) + "\n", worst


def visuals() -> dict[int, str]:
    text = (SRC / "中英对照审稿.md").read_text(encoding="utf-8")
    body = text[text.find("## 对照正文"):text.find("## 覆盖与时长明细")]
    out, cur = {}, None
    for line in body.splitlines():
        m = re.fullmatch(r"### P(\d+)", line.strip())
        if m:
            cur = int(m.group(1))
        elif cur and "朗读意图：" in line:
            out[cur] = line.split("朗读意图：", 1)[1].strip()
    return out


def main() -> None:
    WORK.mkdir(parents=True, exist_ok=True)
    paras = mn.paragraphs()
    picks = json.loads((mn.OUT_DIR / "picks.json").read_text())

    transcript = WORK / "transcript.json"
    if not transcript.exists() or FULL.stat().st_mtime > transcript.stat().st_mtime:
        sh([str(mn.TTS_PYTHON), "-I", "-B", str(STAGE / "scripts/anchors-transcribe.py"), str(FULL), "--out", str(transcript)])
    transcript_n = WORK / "transcript-numbers.json"
    print("数字展开", normalize_transcript(transcript, transcript_n), "处")
    words_out = SRC / "逐词时间表.json"
    report = SRC / "对齐质量报告"
    p = sh(["npm", "run", "--silent", "anchors", "--", "align", "--script", str(SRC / "英文配音稿.txt"), "--transcript",
            str(transcript_n), "--out", str(words_out), "--report", str(report)], cwd=STAGE, ok=(0, 1))
    align_rc = p.returncode
    print("align 退出码", align_rc, p.stdout[-1500:], p.stderr[-1500:])
    if align_rc:
        print("对齐超阈值：逐项核对报告后再处理")
        return
    lv = mn.levels(mn.read_wav(FULL), 0.01)
    cal = calibrate(words_out, lv)
    print("停顿边界校准", cal)
    sh(["npm", "run", "--silent", "validate", "--", "--words", str(words_out)], cwd=STAGE)
    words = flat(words_out)
    script_words = [w for w in " ".join(paras).split() if re.search(r"[A-Za-z0-9]", w)]
    assert len(words) == len(script_words), (len(words), len(script_words))

    n = len(words)
    parts, worst = [], 0.0
    for label, i0 in (("开头", 0), ("中段", n // 2 - 5), ("结尾", n - 10)):
        t, w = spot(words, i0, label, lv)
        parts.append(t)
        worst = max(worst, w)
    (SRC / "逐词抽查.md").write_text(
        "# 逐词时间表抽查\n\n对象：《逐词时间表.json》（底座 `anchors align` 对整轨转写的结果）。"
        "原声落点的取法：词前后有 ≥0.1 秒停顿的一侧，按整轨电平（10 毫秒一格，-45 dBFS）量出声音起落，标「声」；两词连读、没有停顿的一侧改用独立切段转写（前垫 0.6 秒静音），标「转」。"
        f"停顿边界校准挪动 {cal['count']} 处，最大 {cal['max']:.3f} 秒，超过 0.1 秒的 {cal['over_01']} 处。"
        f"验收线：起止都不超过 0.1 秒。**三处 30 词最大偏差 {worst:.3f} 秒，{'通过' if worst <= 0.1 else '未通过'}。**\n\n" + "\n".join(parts))

    vis = visuals()
    idx, rows = 0, []
    for k, ptext in enumerate(paras, 1):
        pw = [w for w in ptext.split() if re.search(r"[A-Za-z0-9]", w)]
        ws = words[idx: idx + len(pw)]
        idx += len(pw)
        pk = picks[f"P{k:02d}"]
        hold_txt = []
        if pk["hold_after"]:
            nxt = words[idx]["start"] if idx < len(words) else None
            hold_txt.append(f"段末 {fmt(ws[-1]['end'])}–{fmt(nxt) if nxt else '轨末'}（{(nxt - ws[-1]['end']) if nxt else 0:.2f} 秒）")
        sec = mn.SECTIONS.get(k, "")
        v = vis.get(k, "").replace("|", "／")
        rows.append(f"| {sec} | P{k:02d} | {fmt(ws[0]['start'])} | {fmt(ws[-1]['end'])} | {ws[-1]['end'] - ws[0]['start']:.2f} | "
                    f"{'；'.join(hold_txt) or '—'} | {v} |")
    dur = float(sh(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(FULL)]).stdout)
    (SRC / "旁白时间表.md").write_text(
        "# 旁白时间表｜第十二期整期英文旁白\n\n"
        f"整轨：大文件库 `episodes/{mn.EPISODE}/narration/full.wav`，实测 {fmt(dur)}。"
        "时间取自《逐词时间表.json》：起 = 段首词起点，止 = 段末词止点；独占留白标于段末（P13、P26、P27、P38 各约 1 秒）。\n\n"
        "| 章 | 段 | 起 | 止 | 口播秒 | 独占留白 | 朗读意图 |\n|---|---|---:|---:|---:|---|---|\n" + "\n".join(rows) + "\n")
    print(json.dumps(dict(duration=dur, words=len(words), spot_worst=worst), ensure_ascii=False))


if __name__ == "__main__":
    main()
