"""第十五期整轨定下后：转写 → 底座 anchors align 出逐词时间表 → data/words.json、data/captions.json（显示词）→ 抽查 → 母带 voice-master.wav（24 kHz 24 位单声道，-14 LUFS，真峰值 ≤ -1.2 dBTP，未插读图停顿）。在 Qwen3-TTS 运行环境的 Python 里跑。

    <TTS 目录>/.venv/bin/python -I -B finalize.py

读：本工作区 samples/…/episodes/ep15-codex-persistent-workflow/narration/full.wav 和 picks.json，studio-b runs/ep15-codex-persistent-workflow/voiceover.txt，上一级《口播拼写映射表.md》《script.en.md》。
写（上一级期目录）：data/words.json、逐词时间表.json（同字节副本）、data/captions.json、对齐质量报告/、旁白时间表.md、逐词抽查.md；
写（本工作区 samples，已忽略）：episodes/ep15-codex-persistent-workflow/narration/voice-master.wav（频道 CHAIN + -14 LUFS，真峰值 ≤ -1.2 dBTP，24 kHz 24 位）；
写（studio-b runs）：voiceover.wav（母带同字节副本）、captions.json。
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
    # 转写会把首词起点拉进前垫静音里；起止夹到切段真实范围内，避免抽查把垫音算成偏差
    return [dict(w, start=max(w["start"] - 0.6 + start, start), end=max(w["end"] - 0.6 + start, start)) for w in ws]


# 整轨转写偶尔整句漏听（v2 的 P16 第 4–5 句），而该段选中条的单段转写完整。
# 这些段用选中条的单段转写（按裁切起点和整轨起点换算时间，tempo 为 1 时才可用）替换整轨转写里该段的词。
PATCH_FROM_TAKES: list[str] = []


def patch_transcript(path: Path, picks: dict, keys: list[str]) -> None:
    d = json.loads(path.read_text())
    for key in keys:
        pk = picks[key]
        if pk["tempo"] != 1.0:
            sys.exit(f"{key} 变速过，不能直接换算单段转写时间")
        take = mn.WORK / "takes" / pk["take_file"].replace(".wav", ".prompted.json")
        off = pk["start"] - pk["trim_samples"][0] / mn.RATE
        repl = [dict(text=w["word"].strip(), start=round(w["start"] + off, 3), end=round(w["end"] + off, 3))
                for w in json.loads(take.read_text())["words"] if w["word"].strip()]
        a, b = pk["start"] - 0.05, pk["end"] + 0.05
        keep = [w for w in d["words"] if not (a <= w["start"] <= b)]
        d["words"] = sorted(keep + repl, key=lambda w: w["start"])
        print(f"{key} 用选中条单段转写补齐 {len(repl)} 词")
    path.write_text(json.dumps(d, ensure_ascii=False))


def per_paragraph_transcript(paras: list[str], picks: dict, out_path: Path) -> None:
    """第 15 期：整轨一次转写在连读词界上漂移约 0.2 秒，改为按段切片（段起止各外扩 0.15 秒、前垫 0.6 秒静音）逐段转写，
    同一 Whisper 模型、不带提示，再把时间映射回整轨。输出格式同底座 anchors-transcribe（words: text/start/end）。"""
    seg_dir = WORK / "para-clips"
    seg_dir.mkdir(parents=True, exist_ok=True)
    items, spans = [], []
    for n, p in enumerate(paras, 1):
        pk = picks[f"P{n:02d}"]
        a, b = max(0.0, pk["start"] - 0.15), pk["end"] + 0.15
        wav, js = seg_dir / f"P{n:02d}.wav", seg_dir / f"P{n:02d}.json"
        mn.ffmpeg("-f", "lavfi", "-t", "0.6", "-i", f"anullsrc=r={mn.RATE}:cl=mono", "-ss", f"{a:.3f}", "-to", f"{b:.3f}",
                  "-i", str(FULL), "-filter_complex", "[0][1]concat=n=2:v=0:a=1", "-c:a", "pcm_s16le", str(wav))
        if js.exists():
            js.unlink()
        items.append(dict(audio=str(wav), out=str(js)))  # 不带提示：带稿面提示时 Whisper 会在 P09 循环复读
        spans.append((a, b, js))
    job = WORK / "para-job.json"
    job.write_text(json.dumps(dict(model=mn.WHISPER, items=items), ensure_ascii=False))
    sh([str(mn.TTS_PYTHON), "-I", "-B", str(mn.HERE / "tts_worker.py"), "transcribe", str(job)])
    words = []
    for a, b, js in spans:
        for w in json.loads(js.read_text())["words"]:
            text = w["word"].strip()
            if not text:
                continue
            s = min(max(w["start"] - 0.6 + a, a), b)
            e = min(max(w["end"] - 0.6 + a, s), b)
            words.append(dict(text=text, start=round(s, 3), end=round(e, 3)))
    out_path.write_text(json.dumps(dict(words=words), ensure_ascii=False, indent=1) + "\n")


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
        value = re.sub(r"(?<=\d),(?=\d{3})", "", x["text"].strip('.,!?“”":').lower())
        clean = {
            "jason": "JSON", "jason's": "JSON's",
        }.get(value, x["text"])
        xm = re.fullmatch(r"(\d+)[x×]", value)
        if xm:
            clean = mn.num_words(int(xm.group(1))) + " times"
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
    out = collapse_specials(out)
    dst.write_text(json.dumps(dict(words=out), ensure_ascii=False))
    return len(out) - len(xs)


# 稿面保留阿拉伯数字的词（读法见《口播拼写映射表》）：把转写里展开的读法并回稿面写法，供逐词对齐一一对应。
SPECIALS = [
    ("GPT-6.3", ["gpt six point three", "g p t six point three", "gpt 6 3", "gpt six three"]),
    ("OpenAI", ["open ai", "open a i"]),
    ("OpenFOAM", ["open foam", "openfoam"]),
    ("STAR-CCM+", ["star c c m plus", "star ccm plus", "star c c m"]),
    ("CodingDINO-Single", ["coding dino single"]),
    ("CodingDINO", ["coding dino"]),
    ("DINO", ["dino"]),
    ("Three.js", ["three dot j s", "three dot js", "three j s", "three js", "3 j s"]),
    ("HTML", ["h t m l", "html"]),
    ("SVG", ["s v g", "svg"]),
    ("LLM", ["l l m", "llm"]),
    ("3D", ["three d", "3 d"]),
    ("AI", ["a i"]),
    ("API", ["a p i"]),
    ("README", ["read me"]),
    ("sys.exit(0)", ["sis dot exit zero", "sys dot exit zero", "sys exit zero", "sis exit zero"]),
    ("12.8%", ["twelve point eight percent", "12 8 percent"]),
    ("85.4%", ["eighty five point four percent", "85 4 percent"]),
    ("95%", ["ninety five percent", "95 percent"]),
    ("35%", ["thirty five percent", "35 percent"]),
    ("10%", ["ten percent", "10 percent"]),
    ("0.26", ["zero point two six", "0 26"]),
    ("0.52", ["zero point five two", "0 52"]),
    ("0.21", ["zero point two one", "0 21"]),
    ("0.25", ["zero point two five", "0 25"]),
    ("24", ["twenty four"]),
    ("12", ["twelve"]),
    ("50", ["fifty"]),
    ("auto-grading", ["auto grading"]),
    ("auto-graded", ["auto graded"]),
    ("pass-or-fail", ["pass or fail"]),
    ("prompt-and-pray", ["prompt and pray"]),
    ("image-to-code", ["image to code"]),
    ("open-source", ["open source"]),
    ("open-ended", ["open ended"]),
    ("human-labeled", ["human labeled"]),
    ("held-out", ["held out"]),
    ("whole-car", ["whole car"]),
    ("multi-turn", ["multi turn"]),
    ("multi-step", ["multi step"]),
    ("co-authors", ["co authors"]),
    ("built-in", ["built in"]),
    ("re-evaluate", ["re evaluate"]),
    ("post-training", ["post training"]),
    ("higher-fidelity", ["higher fidelity"]),
]


def collapse_specials(words: list[dict]) -> list[dict]:
    flat, owner = [], []
    for k, w in enumerate(words):
        toks = mn.norm_tokens(w["text"])
        flat += toks
        owner += [k] * len(toks)
    spans = []
    for token, variants in SPECIALS:
        for v in sorted(variants, key=lambda s: -len(s.split())):
            seq = v.split()
            for i in range(len(flat) - len(seq) + 1):
                if flat[i:i + len(seq)] == seq:
                    a, b = owner[i], owner[i + len(seq) - 1]
                    if not any(a <= y and x <= b for x, y, _ in spans):
                        spans.append((a, b, token))
    for a, b, token in sorted(spans, reverse=True):
        tail = re.search(r"[.,!?;:\"”]+$", words[b]["text"])
        words[a:b + 1] = [dict(text=token + (tail.group() if tail else ""), start=words[a]["start"], end=words[b]["end"])]
    print("数字并回", [s[2] for s in sorted(spans)])
    return words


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
    # v2：切点挪到窗口外最近的真实停顿（相邻词间隔 ≥0.12 秒，与 refine_transcript.py 同一原则），
    # 避免从前一个词中间切开把首词起点带偏（v2 实测：从 Overnight 中间切，with 起点被写早 0.24 秒）。
    for g in range(i0, max(0, i0 - 12), -1):
        if g == 0 or words[g]["start"] - words[g - 1]["end"] >= 0.12:
            a = (words[g - 1]["end"] + words[g]["start"]) / 2 if g else 0.0
            break
    for g in range(i0 + 9, min(len(words) - 1, i0 + 21)):
        if words[g + 1]["start"] - words[g]["end"] >= 0.12:
            b = (words[g]["end"] + words[g + 1]["start"]) / 2
            break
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
    text = (SRC / "script.en.md").read_text(encoding="utf-8")
    out, cur = {}, None
    for line in text.splitlines():
        m = re.fullmatch(r"## P(\d+)", line.strip())
        if m:
            cur = int(m.group(1))
        elif cur and (line.startswith("朗读意图：") or line.startswith("**朗读意图**：")):
            out[cur] = line.split("：", 1)[1].strip()
    return out


def caption_map() -> list[tuple[list[str], str]]:
    rows = []
    for line in (SRC / "口播拼写映射表.md").read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")] if line.startswith("|") else []
        if len(cells) >= 2 and cells[0] not in ("口播拼写", "") and not set(cells[0]) <= set("-: "):
            rows.append((cells[0].split(), cells[1]))
    return sorted(rows, key=lambda r: -len(r[0]))


def build_captions(words_json: Path) -> dict:
    d = json.loads(words_json.read_text())
    rules = caption_map()
    tail = re.compile(r"([A-Za-z0-9]+)((?:['’][a-z]+)?[.,!?;:]*)$")
    out = dict(version=d.get("version", 1), sentences=[])
    for s in d["sentences"]:
        ws = [dict(w, _line=li) for li, line in enumerate(s["lines"]) for w in line]  # 映射可跨折行匹配，合并词归首词所在行
        i, new = 0, []
        while i < len(ws):
            for spoken, display in rules:
                n = len(spoken)
                seg = [w["text"] for w in ws[i:i + n]]
                if len(seg) < n:
                    continue
                m = tail.match(seg[-1])
                core = seg[:-1] + [m.group(1) if m else seg[-1]]
                inner_clean = all(re.fullmatch(r"[A-Za-z0-9-]+", x) for x in seg[:-1])
                if inner_clean and [c.lower() for c in core] == [c.lower() for c in spoken]:
                    new.append(dict(text=display + (m.group(2) if m else ""), start=ws[i]["start"], end=ws[i + n - 1]["end"], _line=ws[i]["_line"]))
                    i += n
                    break
            else:
                new.append(dict(ws[i]))
                i += 1
        lines = []
        for w in new:
            li = w.pop("_line")
            if not lines or lines[-1][0] != li:
                lines.append((li, []))
            lines[-1][1].append(w)
        lines = [l for _, l in lines]
        out["sentences"].append(dict(start=lines[0][0]["start"], end=lines[-1][-1]["end"], lines=lines))
    return out


RUN = Path("/Volumes/MySSD/80-Runtime/studio-b/runs/ep16-gpt-6-3-post-training")
MASTER = mn.OUT_DIR / "voice-master.wav"
# 送审后定向修复（manual-fix-1）：studio-b runs 里的 voiceover.wav / captions.json 已随 Attempt #1 锁定，
# 设 FINALIZE_KEEP_RUN=1 时只更新本工作区（母带、data/、逐词表），不回写 runs。
KEEP_RUN = os.environ.get("FINALIZE_KEEP_RUN") == "1"
CHAIN = ("aresample=48000:filter_size=64,highpass=f=40,equalizer=f=70:t=o:w=1.2:g=9,equalizer=f=500:t=o:w=1:g=-4,"
         "equalizer=f=2000:t=o:w=1:g=3.5,highshelf=f=4500:g=-4,equalizer=f=11000:t=o:w=1:g=-8,deesser=i=0.15,"
         "acompressor=threshold=-24dB:ratio=2:attack=15:release=200:makeup=2")  # 同第一期 sound/mix.py


def master() -> dict:
    import shutil
    chained = WORK / "chained.wav"
    mn.ffmpeg("-i", str(FULL), "-af", CHAIN, "-ac", "1", "-c:a", "pcm_f32le", str(chained))
    lufs, tp = mn.loudness(chained)
    gain, lim, out = -14.0 - lufs, -2.2, WORK / "voice-master.part.wav"
    for _ in range(12):
        mn.ffmpeg("-i", str(chained), "-af", f"volume={gain:.3f}dB,aresample=96000,alimiter=limit={10 ** (lim / 20):.5f}:level=0:latency=1,aresample=24000",
                  "-ar", "24000", "-ac", "1", "-c:a", "pcm_s24le", str(out))
        lufs2, tp2 = mn.loudness(out)
        if abs(lufs2 + 14.0) <= 0.05 and tp2 <= -1.2:
            break
        if tp2 > -1.2:
            lim -= 0.2
        gain += -14.0 - lufs2
    shutil.move(str(out), MASTER)
    if not KEEP_RUN:
        shutil.copyfile(MASTER, RUN / "voiceover.part.wav")
        (RUN / "voiceover.part.wav").rename(RUN / "voiceover.wav")
    lufs2, tp2 = mn.loudness(MASTER)
    return dict(lufs=lufs2, true_peak=tp2, gain_db=round(gain, 2), limiter_db=round(lim, 2))


def main() -> None:
    WORK.mkdir(parents=True, exist_ok=True)
    paras = mn.paragraphs()
    picks = json.loads((mn.OUT_DIR / "picks.json").read_text())

    transcript = WORK / "transcript.json"
    if not transcript.exists() or FULL.stat().st_mtime > transcript.stat().st_mtime:
        per_paragraph_transcript(paras, picks, transcript)
    patch_transcript(transcript, picks, PATCH_FROM_TAKES)
    transcript_n = WORK / "transcript-numbers.json"
    print("数字展开", normalize_transcript(transcript, transcript_n), "处")
    (SRC / "data").mkdir(exist_ok=True)
    words_out = SRC / "data/words.json"
    report = SRC / "对齐质量报告"
    p = sh(["npm", "run", "--silent", "anchors", "--", "align", "--script", str(mn.VOICEOVER), "--transcript",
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
    (SRC / "逐词时间表.json").write_bytes(words_out.read_bytes())
    words = flat(words_out)
    script_words = [w for w in " ".join(paras).split() if re.search(r"[A-Za-z0-9]", w)]
    assert len(words) == len(script_words), (len(words), len(script_words))

    n = len(words)
    parts, worst = [], 0.0
    nums_pos = next(i for i, w in enumerate(words) if w["text"].startswith("0.26")) - 3
    # 第 16 期：固定三窗外另加抽三窗（四分之一、四分之三、P15 仿真分数数字串），防挑窗口
    for label, i0 in (("开头", 10), ("中段", n // 2 + 25), ("结尾", n - 10),
                      ("加抽1 四分之一处", n // 4), ("加抽2 四分之三处", 3 * n // 4), ("加抽3 P15 仿真分数", nums_pos)):
        t, w = spot(words, i0, label, lv)
        parts.append(t)
        worst = max(worst, w)
    (SRC / "逐词抽查.md").write_text(
        "# 逐词时间表抽查\n\n对象：《逐词时间表.json》（底座 `anchors align` 对整轨转写的结果）。"
        "原声落点的取法：词前后有 ≥0.1 秒停顿的一侧，按整轨电平（10 毫秒一格，-45 dBFS）量出声音起落，标「声」；两词连读、没有停顿的一侧改用独立切段转写（前垫 0.6 秒静音），标「转」。"
        f"停顿边界校准挪动 {cal['count']} 处，最大 {cal['max']:.3f} 秒，超过 0.1 秒的 {cal['over_01']} 处。"
        f"验收线：起止都不超过 0.1 秒。**六处 60 词最大偏差 {worst:.3f} 秒，{'通过' if worst <= 0.1 else '未通过'}。**\n\n" + "\n".join(parts))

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
        "# 旁白时间表｜第十六期整期英文旁白（母带，未插读图停顿）\n\n"
        f"整轨：大文件库 `episodes/{mn.EPISODE}/narration/full.wav`，实测 {fmt(dur)}。"
        "时间取自 data/words.json：起 = 段首词起点，止 = 段末词止点。母带不插读图停顿。\n\n"
        "| 章 | 段 | 起 | 止 | 口播秒 | 独占留白 | 朗读意图 |\n|---|---|---:|---:|---:|---|---|\n" + "\n".join(rows) + "\n")
    caps = build_captions(words_out)
    payload = json.dumps(caps, ensure_ascii=False, indent=1) + "\n"
    (SRC / "data/captions.json").write_text(payload)
    if not KEEP_RUN:
        (RUN / "captions.json").write_text(payload)
    m = master()
    print(json.dumps(dict(duration=dur, words=len(words), spot_worst=worst, master=m), ensure_ascii=False))


if __name__ == "__main__":
    main()
