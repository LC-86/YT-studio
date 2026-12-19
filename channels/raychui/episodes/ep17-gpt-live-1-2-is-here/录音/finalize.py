"""第 17 期整轨定下后：逐段转写 → 底座 anchors align → 按整轨电平把词界校准到真实停顿 → 母带（频道 CHAIN，-14 LUFS，真峰值 ≤ -1.2 dBTP）。
画面与审片需要的 words.json 和逐词表同出一份。

在 channels/raychui 下：uv run --project checks --locked python -B <本文件> <narration 目录> <voiceover.txt>
写：<narration>/transcript.json、words.json、align/、voice-master.wav
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
TTS_PY = "/Volumes/MySSD/20-Content/youtube/RayChui/_shared/voice-tests/local-tts-20261103/.venv/bin/python"
STAGE = Path.cwd() / "stage"
RATE = 24000
EDGE_DB, MIN_SIL = -45.0, 0.10
CHAIN = ("aresample=48000:filter_size=64,highpass=f=40,equalizer=f=70:t=o:w=1.2:g=9,equalizer=f=500:t=o:w=1:g=-4,"
         "equalizer=f=2000:t=o:w=1:g=3.5,highshelf=f=4500:g=-4,equalizer=f=11000:t=o:w=1:g=-8,deesser=i=0.15,"
         "acompressor=threshold=-24dB:ratio=2:attack=15:release=200:makeup=2")  # 同第 16 期母带


def ff(*a):
    return subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, a)], check=True, capture_output=True, text=True)


def loudness(p: Path):
    err = subprocess.run(["ffmpeg", "-i", str(p), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    s = err[err.rfind("Summary:"):]
    return float(re.search(r"I:\s+(-?[\d.]+) LUFS", s).group(1)), float(re.search(r"Peak:\s+(-?[\d.]+|-inf) dBFS", s).group(1))


def levels(path: Path) -> np.ndarray:
    d = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(RATE), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(d, "<f4").astype(float)
    n = RATE // 100
    m = len(x) // n
    return 20 * np.log10(np.sqrt(np.mean(x[: m * n].reshape(m, n) ** 2, axis=1) + 1e-12))


def silent_runs(lv, a, b):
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


def calibrate(words_json: Path, lv) -> dict:
    """（同第 16 期）相邻词之间有 ≥0.1 秒真实停顿时，把前词止点、后词起点挪到停顿两端。"""
    d = json.loads(words_json.read_text())
    ws = [w for s in d["sentences"] for l in s["lines"] for w in l]
    moved = []
    a = int(ws[0]["start"] * 100) - 30
    for i in range(max(0, a), min(len(lv), int(ws[0]["end"] * 100))):
        if lv[i] >= EDGE_DB:
            moved.append(abs(ws[0]["start"] - i / 100))
            ws[0]["start"] = i / 100
            break
    last = ws[-1]
    loud = [i for i in range(int(last["start"] * 100), min(len(lv), int((last["end"] + 1.0) * 100))) if lv[i] >= EDGE_DB]
    if loud:
        moved.append(abs(last["end"] - (loud[-1] + 1) / 100))
        last["end"] = round((loud[-1] + 1) / 100, 3)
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
        if e > w["start"] + 0.04:
            moved.append(abs(e - w["end"]))
            w["end"] = e
        if s < v["end"] - 0.04:
            moved.append(abs(s - v["start"]))
            v["start"] = s
    for s_ in d["sentences"]:
        s_["start"] = s_["lines"][0][0]["start"]
        s_["end"] = s_["lines"][-1][-1]["end"]
    words_json.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n")
    return dict(count=len(moved), max=round(max(moved), 3) if moved else 0, over_01=sum(x > .1 for x in moved))


def clearance(words_json: Path, wav: Path, margin=.035) -> dict:
    """逐词时间只有 ±30 ms 的精度：紧贴真静音（-70 dB、≥20 ms）的词边，挪到离静音 35 ms 处（不越过词中点）。"""
    err = subprocess.run(["ffmpeg", "-i", str(wav), "-af", "silencedetect=noise=-70dB:d=0.02", "-f", "null", "-"], capture_output=True, text=True).stderr
    sil = list(zip(map(float, re.findall(r"silence_start: (\S+)", err)), map(float, re.findall(r"silence_end: (\S+)", err))))
    d = json.loads(words_json.read_text())
    ws = [w for s in d["sentences"] for l in s["lines"] for w in l]
    moved = []
    for a, b in sil:
        for w in ws:
            if a < w["end"] + margin and b > w["start"] - margin:
                mid = (w["start"] + w["end"]) / 2
                if b <= mid and w["start"] < b + margin:
                    moved.append(round(b + margin - w["start"], 3)); w["start"] = round(b + margin, 3)
                elif a >= mid and w["end"] > a - margin:
                    moved.append(round(w["end"] - (a - margin), 3)); w["end"] = round(a - margin, 3)
    for s_ in d["sentences"]:
        s_["start"] = s_["lines"][0][0]["start"]
        s_["end"] = s_["lines"][-1][-1]["end"]
    words_json.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n")
    return dict(count=len(moved), max=max(moved) if moved else 0)


def master(full: Path, out: Path, work: Path) -> dict:
    chained = work / "chained.wav"
    ff("-i", full, "-af", CHAIN, "-ac", "1", "-c:a", "pcm_f32le", chained)
    lufs, _ = loudness(chained)
    gain, lim, part = -14.0 - lufs, -2.2, work / "voice-master.part.wav"
    for _ in range(12):
        ff("-i", chained, "-af", f"volume={gain:.3f}dB,aresample=96000,alimiter=limit={10 ** (lim / 20):.5f}:level=0:latency=1,aresample=24000",
           "-ar", "24000", "-ac", "1", "-c:a", "pcm_s24le", part)
        l2, tp = loudness(part)
        if abs(l2 + 14.0) <= 0.05 and tp <= -1.2:
            break
        if tp > -1.2:
            lim -= 0.2
        gain += -14.0 - l2
    shutil.move(str(part), out)
    l2, tp = loudness(out)
    return dict(lufs=l2, true_peak=tp, gain_db=round(gain, 2), limiter_db=round(lim, 2))


def main():
    narr, script = Path(sys.argv[1]), Path(sys.argv[2])
    work = narr / "final"
    work.mkdir(exist_ok=True)
    env = {**os.environ, "HF_HUB_OFFLINE": "1", "HF_HOME": "/Volumes/MySSD/80-Runtime/hf-cache"}
    subprocess.run([TTS_PY, "-I", str(HERE / "transcribe_paras.py"), str(narr), str(narr / "transcript.json")], check=True, env=env, capture_output=True)
    p = subprocess.run(["npm", "run", "--silent", "anchors", "--", "align", "--script", str(script), "--transcript", str(narr / "transcript.json"),
                        "--out", str(narr / "words.json"), "--report", str(narr / "align")], cwd=STAGE, capture_output=True, text=True)
    if p.returncode:
        sys.exit("对齐超阈值：" + p.stdout[-1500:] + p.stderr[-1500:])
    cal = calibrate(narr / "words.json", levels(narr / "full.wav"))
    m = master(narr / "full.wav", narr / "voice-master.wav", work)
    gap = clearance(narr / "words.json", narr / "voice-master.wav")
    print(json.dumps(dict(calibrate=cal, master=m, clearance=gap), ensure_ascii=False))


if __name__ == "__main__":
    main()
