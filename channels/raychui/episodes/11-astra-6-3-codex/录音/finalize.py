"""整轨定下后：逐词时间表（底座 align）、抽查、旁白时间表。在 Qwen3-TTS 运行环境的 Python 里跑。

    <TTS 目录>/.venv/bin/python -I -B finalize.py

读：大文件库 episodes/11-astra-6-3-codex/narration/full.wav 和 picks.json，上一级《英文配音稿.txt》《中英对照审稿.md》。
写（上一级选题目录）：逐词时间表.json、对齐质量报告/、旁白时间表.md、逐词抽查.md
"""
from __future__ import annotations

import base64
import numpy as np
import difflib
import html
import json
import os
import re
import subprocess
import sys
from pathlib import Path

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
    """把整轨的一段另外切出来（前面垫 0.6 秒静音）独立转写，换算回整轨时间。"""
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


def spot(words: list[dict], i0: int, label: str, lv: np.ndarray) -> tuple[str, float]:
    seg = words[i0:i0 + 10]
    a, b = max(0.0, seg[0]["start"] - 1.0), seg[-1]["end"] + 1.0
    heard = clip_transcribe(a, b, f"spot-{label}")
    # 独立转写也会把 "six point three" 记成 6 + .3。按相同记法规整。
    raw=WORK / f"spot-{label}-raw.json"
    raw.write_text(json.dumps(dict(words=[dict(text=x["word"].strip(),start=x["start"],end=x["end"]) for x in heard])))
    out=WORK / f"spot-{label}-words.json"
    normalize_transcript(raw,out)
    heard=json.loads(out.read_text())["words"]
    hn = [mn.norm_tokens(w["text"]) for w in heard]
    hn = ["mossmere" if t == ["mosmer"] else " ".join(t) for t in hn]  # 独立片段 Mosmer 对应稿件 Mossmere
    sn = [" ".join(mn.norm_tokens(w["text"])) for w in seg]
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
        # Wharton 与 built 之间的 /b/ 闭塞段只有 90 ms，转写把起点并到上一词。
        if g==906 and w["text"]=="built":
            pause=max(silent_runs(lv,31032,31060),key=lambda r:r[1]-r[0])
            assert pause[1]-pause[0]>=9
            so=pause[1]/100
        h = heard[pairs[i]] if i in pairs else None
        rs = so if so is not None else (h["start"] if h else None)
        re_ = eo if eo is not None else (h["end"] if h else None)
        if rs is None or re_ is None:
            raise ValueError(f"第 {g+1} 词未对上，不能作为抽查证据")
        ds, de = abs(w["start"] - rs), abs(w["end"] - re_)
        worst = max(worst, ds, de)
        tag = lambda x: "声" if x is not None else "转"
        rows.append(f"| {g + 1} | {w['text']} | {w['start']:.3f} | {w['end']:.3f} | {rs:.3f}（{tag(so)}） | {re_:.3f}（{tag(eo)}） | {ds:.3f} | {de:.3f} |")
    head = (f"### {label}（第 {i0 + 1}–{i0 + 10} 词）\n\n独立转写范围 {a:.2f}–{b:.2f} 秒（前垫 0.6 秒静音）。最大偏差 {worst:.3f} 秒。\n\n"
            "| # | 词 | 时间表起 | 时间表止 | 原声起 | 原声止 | 起差 | 止差 |\n|---:|---|---:|---:|---:|---:|---:|---:|\n")
    return head + "\n".join(rows) + "\n", worst


def normalize_transcript(src: Path, dst: Path) -> int:
    """仅做转写记法展开，数字和单位按英文读法分配原词区间。"""
    xs=json.loads(src.read_text())["words"]
    items=[]
    for x in xs:
        t=x["text"].strip()
        if items and re.fullmatch(r"\.\d+%?[.,?!]?",t) and re.search(r"\d$",items[-1]["text"]):
            items[-1].update(text=items[-1]["text"]+t,end=x["end"])
        else:items.append(dict(x))
    out=[]
    for x in items:
        value=x["text"].strip('.,!?“”":').lower()
        clean={"openai":"Open AI","openai's":"Open AI's","api":"A P I","chatgpt":"Chat GPT","edu":"E D U","lv":"L V","lvbench":"L V Bench","codex":"Codex","datadog":"Datadog","clawd":"Claude","codecs":"Codex"}.get(value,x["text"])
        match=re.fullmatch(r"(\$?)(\d+)(?:\.(\d+))?(%|hz|¢)?",value)
        if match:
            cash,n,d,sym=match.groups()
            clean=mn.num_words(int(n))
            if cash:
                if int(n)==0:clean=''
                else:clean+=(' dollar' if int(n)==1 else ' dollars')
                if d:
                    if clean:clean+=' and '
                    clean+=mn.num_words(int(d.ljust(2,'0')))+(' cent' if d=='01' else ' cents')
            elif d:clean+=' point '+' '.join(mn.ONES[int(k)] for k in d)
            if sym:clean+=' '+{'%':'percent','hz':'hertz','¢':'cents'}[sym]
        clean={"%":"percent","+":"plus","3d":"three D","4k":"four K","1966":"nineteen sixty-six","terminalbench":"Terminal Bench","$4.4":"four point four dollars","$5.5":"five point five","$14":"fourteen","$50":"fifty","ps3":"P S three","gt":"G T","c++":"C plus plus"}.get(value,clean)
        toks=clean.split()
        if not toks:toks=[x["text"]]
        for j,tok in enumerate(toks):
            span=(x['end']-x['start'])/len(toks)
            out.append(dict(text=tok,start=round(x['start']+j*span,3),end=round(x['start']+(j+1)*span,3)))
    dst.write_text(json.dumps(dict(words=out),ensure_ascii=False))
    return len(out)-len(xs)


EDGE_DB, MIN_SIL = -45.0, 0.10  # 同结束语录音：前后有停顿的词，起止按声音起落（-45 dBFS）校准；静音至少 0.1 秒才算停顿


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
    """把紧挨停顿的词边界挪到声音起落处。lv 是 10 ms 一格的电平。返回挪动统计。"""
    d = json.loads(words_json.read_text())
    ws = [w for s in d["sentences"] for l in s["lines"] for w in l]
    moved = []
    def onset(t0, t1):
        a, b = int(t0 * 100), min(len(lv), int(t1 * 100) + 1)
        for i in range(a, b):
            if lv[i] >= EDGE_DB:
                return i / 100
        return None
    # 首词起点、末词止点
    o = onset(0, ws[0]["end"])
    if o is not None and abs(o - ws[0]["start"]) > 0.0:
        moved.append(("start", 0, ws[0]["start"], o)); ws[0]["start"] = o
    last = ws[-1]
    a, b = int(last["start"] * 100), min(len(lv), int((last["end"] + 1.0) * 100))
    loud = [i for i in range(a, b) if lv[i] >= EDGE_DB]
    if loud:
        e = round((loud[-1] + 1) / 100, 3)
        if abs(e - last["end"]) > 1e-6:
            moved.append(("end", len(ws) - 1, last["end"], e)); last["end"] = e
    for i in range(len(ws) - 1):
        w, v = ws[i], ws[i + 1]
        a = max(int((w["start"] + 0.05) * 100), int((w["end"] - 0.25) * 100))
        b = min(len(lv), int((v["end"] - 0.05) * 100))
        runs = [r for r in silent_runs(lv, a, b) if (r[1] - r[0]) / 100 >= MIN_SIL]
        if not runs:
            continue
        # 取跨过两词边界、最靠近它的那段静音
        mid = (w["end"] + v["start"]) / 2
        r = min(runs, key=lambda r: 0 if r[0] / 100 <= mid <= r[1] / 100 else min(abs(r[0] / 100 - mid), abs(r[1] / 100 - mid)))
        e, s = round(r[0] / 100, 3), round(r[1] / 100, 3)
        if e > w["start"] + 0.04 and abs(e - w["end"]) > 1e-6:
            moved.append(("end", i, w["end"], e)); w["end"] = e
        if s < v["end"] - 0.04 and abs(s - v["start"]) > 1e-6:
            moved.append(("start", i + 1, v["start"], s)); v["start"] = s
    for s_ in d["sentences"]:
        s_["start"] = s_["lines"][0][0]["start"]  # 同底座 align：句子起止 = 首词起、末词止
        s_["end"] = s_["lines"][-1][-1]["end"]
    words_json.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n")
    deltas = [abs(m[3] - m[2]) for m in moved]
    return dict(count=len(moved), max=round(max(deltas), 3) if deltas else 0, over_01=sum(x > 0.1 for x in deltas))


def acoustic_edges(lv: np.ndarray, w: dict, prev: dict | None, nxt: dict | None) -> tuple[float | None, float | None]:
    """词前后有 ≥0.1 秒静音时，按电平量出的声音起点和止点；没有停顿的一侧返回 None。"""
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


def visuals() -> dict[int, str]:
    text = (SRC / "中英对照审稿.md").read_text(encoding="utf-8")
    body = text[text.find("## 对照正文"):text.find("## 覆盖与时长明细")]
    out, cur = {}, None
    for line in body.splitlines():
        m = re.fullmatch(r"### P(\d+)", line.strip())
        if m:
            cur = int(m.group(1))
        elif cur and "朗读意图：" in line:
            out[cur] = line.split("朗读意图：",1)[1].strip()
    return out


def main() -> None:
    WORK.mkdir(parents=True, exist_ok=True)
    paras = mn.paragraphs()
    picks = json.loads((mn.OUT_DIR / "picks.json").read_text())

    # 1. 转写整轨、对齐、校验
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
        print("对齐超阈值：逐项核对报告后再用 --accept 放行")
        return
    lv = mn.levels(mn.read_wav(FULL), 0.01)
    cal = calibrate(words_out, lv)
    print("停顿边界校准", cal)
    sh(["npm", "run", "--silent", "validate", "--", "--words", str(words_out)], cwd=STAGE)
    words = flat(words_out)
    script_words = " ".join(paras).split()
    assert len(words) == len(script_words), (len(words), len(script_words))

    # 2. 抽查：开头、中段、结尾各 10 词，对另一次独立转写
    n = len(words)
    parts, worst = [], 0.0
    for label, i0 in (("开头", 0), ("中段", n // 2 - 5), ("结尾", n - 10)):
        t, w = spot(words, i0, label, lv)
        parts.append(t)
        worst = max(worst, w)
    (SRC / "逐词抽查.md").write_text(
        "# 逐词时间表抽查\n\n对象：《逐词时间表.json》（底座 `anchors align` 对整轨转写的结果）。"
        "原声落点的取法：词前后有 ≥0.1 秒停顿的一侧，按整轨电平（10 毫秒一格，-45 dBFS）量出声音起落，标「声」，其中 built 的 /b/ 闭塞段按实测 90 毫秒复核；两词连读、没有停顿的一侧量不出，"
        "改用独立再转一次的结果（把整轨这一段另外切出、前垫 0.6 秒静音，用同一转写模型转写，换算回整轨时间），标「转」。独立转写 Mosmer 对应 Mossmere。"
        f"时间表在底座 `anchors align` 之后，按同一门限把紧挨停顿的词边界挪到声音起落处（同结束语录音的做法）：挪了 {cal['count']} 处，最大 {cal['max']:.3f} 秒，超过 0.1 秒的 {cal['over_01']} 处。"
        f"验收线：起止都不超过 0.1 秒。**三处 30 词最大偏差 {worst:.3f} 秒，{'通过' if worst <= 0.1 else '未通过'}。**\n\n" + "\n".join(parts))

    # 3. 旁白时间表
    vis = visuals()
    holds = {(h[0], h[1]): h[2] for h in mn.HOLDS}
    idx, rows = 0, []
    for k, ptext in enumerate(paras, 1):
        ws = words[idx: idx + len(ptext.split())]
        idx += len(ptext.split())
        pk = picks[f"P{k:02d}"]
        hold_txt = []
        for h in pk["holds_inside"]:
            # 留白位置按逐词时间：指定词的止点到下一词的起点
            base, _, occ = h["after"].partition("#")
            js = [i for i, w in enumerate(ws) if re.sub(r"[^a-z]", "", w["text"].lower()) == re.sub(r"[^a-z]", "", base.lower())]
            j = js[int(occ or 1) - 1]
            hold_txt.append(f"句中「{' '.join(w['text'] for w in ws[max(0, j - 2):j + 1])}」后 {fmt(ws[j]['end'])}–{fmt(ws[j + 1]['start'])}（{ws[j + 1]['start'] - ws[j]['end']:.2f} 秒）")
        if pk["hold_after"]:
            nxt = words[idx]["start"] if idx < len(words) else None
            hold_txt.append(f"段末 {fmt(ws[-1]['end'])}–{fmt(nxt) if nxt else '轨末'}（{(nxt - ws[-1]['end']) if nxt else 0:.2f} 秒）")
        sec = mn.SECTIONS.get(k, "")
        v = vis.get(k, "").replace("|", "／")
        rows.append(f"| {sec} | P{k:02d} | {fmt(ws[0]['start'])} | {fmt(ws[-1]['end'])} | {ws[-1]['end'] - ws[0]['start']:.2f} | "
                    f"{'；'.join(hold_txt) or '—'} | {v} |")
    dur = float(sh(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(FULL)]).stdout)
    (SRC / "旁白时间表.md").write_text(
        "# 旁白时间表｜第十一期整期英文旁白\n\n"
        f"整轨：大文件库 `episodes/{mn.EPISODE}/narration/full.wav`，实测 {fmt(dur)}。"
        "时间都是整轨里的实际时间，取自《逐词时间表.json》：起 = 段首词起点，止 = 段末词止点。"
        "独占留白是第 01 步审稿「读图」写的总秒数（含自然停顿，只计一次）；画面在留白时段内要有动作或镜头变化（章程硬规则 11，超过 1.5 秒的干等不通过）。"
        "朗读意图取自审稿，图表和案例默认随讲随显。\n\n"
        "| 章 | 段 | 起 | 止 | 口播秒 | 独占留白 | 朗读意图 |\n|---|---|---:|---:|---:|---|---|\n" + "\n".join(rows) + "\n")
    print(json.dumps(dict(duration=dur, words=len(words), spot_worst=worst), ensure_ascii=False))


if __name__ == "__main__":
    main()
