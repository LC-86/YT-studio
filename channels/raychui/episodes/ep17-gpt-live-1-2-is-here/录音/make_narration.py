"""第 17 期旁白母带：按段多条合成（复用 voice.kit.pacing 的合成与指纹）→ 去首尾静音 → 按实读词数选条
→ atempo 只在 0.97–1.03 微调 → 仍偏快的段只在句末真静谷（两侧 10 ms 均 ≤ -70 dBFS）补静音，句内绝不插
→ 段间补数字静音拼整轨。写出 full.wav / picks.json / synth-copy.txt（未插读图停顿、未做 -14 LUFS 母带）。

在 channels/raychui 下运行：
  uv run --project checks --locked python -B <本文件> --script voiceover.txt --takes DIR --out DIR [--count 4]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path.cwd()))
from voice.kit import pacing  # noqa: E402
from voice.kit.number_expander import expand, paragraphs, read_mapping, spoken_words  # noqa: E402

RATE = 24000
BAND = (177.0, 187.0)          # 按去头尾后的时长算；逐词表更紧，硬检 175–190，两头各留余量
TEMPO = (.972, 1.028)          # 硬检 0.97–1.03，避开 atempo 帧舍入
# 倍率只取这几档，滤镜写成字面量，硬检可静态核对
FILTERS = {
    0.972: "atempo=0.972",
    0.986: "atempo=0.986",
    1.014: "atempo=1.014",
    1.028: "atempo=1.028",
}
STEPS = (0.972, 0.986, 1.0, 1.014, 1.028)


def snap(raw: float, lo: float, hi: float) -> float:
    """在几档倍率里挑让语速最接近 181 且落带的一档；都不落带时取最靠近带的一档。"""
    inband = [f for f in STEPS if lo <= raw * f <= hi]
    pool = inband or STEPS
    return min(pool, key=lambda f: (0 if inband else min(abs(raw * f - lo), abs(raw * f - hi)), abs(raw * f - 181)))
VALLEY = 10 ** (-70 / 20)
SPEECH_DB = -45.0
GAP, GAP_LONG = .42, .62        # 段间；问句后或换节拍时略长
PAD_MAX = 0.0                   # 不补静音：母带处理后补点不再是 -70 dB 真静谷，改为多抽条
TTS = Path("/Volumes/MySSD/20-Content/youtube/RayChui/_shared/voice-tests/local-tts-20261103")
MEDIA = Path("/Volumes/MySSD/10-Projects/apps/YT-studio/YT-studio/samples/raychui/channel-media")


def load(p: Path) -> np.ndarray:
    d = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-ac", "1", "-ar", str(RATE), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(d, "<f4").copy()


def frames_db(x: np.ndarray, n=240) -> np.ndarray:
    f = x[: len(x) // n * n].reshape(-1, n)
    return 10 * np.log10((f.astype(float) ** 2).mean(1) + 1e-20)


def trim(x: np.ndarray) -> tuple[int, int]:
    db = frames_db(x)
    on = np.where(db > SPEECH_DB)[0]
    a = max(0, on[0] * 240 - int(.06 * RATE))
    b = min(len(x), (on[-1] + 1) * 240 + int(.08 * RATE))
    return int(a), int(b)


def true_valley(x: np.ndarray, i: int) -> bool:
    n = int(.01 * RATE)
    if i < n or i + n > len(x):
        return False
    return all(np.mean(blk.astype(float) ** 2) <= VALLEY ** 2 for blk in (x[i - n:i], x[i:i + n]))


def valleys(x: np.ndarray, a: int, b: int) -> list[int]:
    """trim 范围内、前后都有语音的静段中点（必须是真静谷）。静段至少 60 ms，才算句末停顿而不是词间缝。"""
    db = frames_db(x[a:b], 240)
    quiet = db < -55
    out, run = [], 0
    for i, q in enumerate(list(quiet) + [False]):
        if q:
            run += 1
            continue
        if run >= 6 and i - run > 4 and i < len(quiet) - 4:
            lo, hi = (i - run) * 240 + a, i * 240 + a
            best = None
            for c in range(lo + 240, hi - 240, 48):
                if true_valley(x, c):
                    if best is None or abs(c - (lo + hi) / 2) < abs(best - (lo + hi) / 2):
                        best = c
            if best is not None:
                out.append(best)
        run = 0
    return out


def zero_runs(x: np.ndarray, a: int, b: int) -> int:
    """语音区内（去掉头尾各 0.1 秒）长于 2 ms 的数字零段数：这种原条换掉，免得被当成句内插静音。"""
    z = np.concatenate([[False], np.abs(x[a + 2400:b - 2400]) < 1e-6, [False]])
    edges = np.flatnonzero(np.diff(z.astype(np.int8)))
    return int(sum(1 for s, e in zip(edges[::2], edges[1::2]) if e - s >= 48))


def plan_take(path: Path, words: int, strict: bool, bounds=None):
    x = load(path)
    a, b = bounds or trim(x)
    if zero_runs(x, a, b):
        return dict(x=x, a=a, b=b, raw=60 * words / ((b - a) / RATE), tempo=1.0, pads=[], miss=99.0)
    dur = (b - a) / RATE
    raw = 60 * words / dur
    if not strict:
        f = 1.0 if 176 <= raw <= 188 else snap(raw, 176, 188)
        return dict(x=x, a=a, b=b, raw=raw, tempo=f, pads=[], miss=0.0)
    if BAND[0] <= raw <= BAND[1]:
        return dict(x=x, a=a, b=b, raw=raw, tempo=1.0, pads=[], miss=0.0)
    f = snap(raw, *BAND)
    if raw * f <= BAND[1] and raw * f >= BAND[0]:
        return dict(x=x, a=a, b=b, raw=raw, tempo=f, pads=[], miss=0.0)
    if raw * f < BAND[0]:
        return dict(x=x, a=a, b=b, raw=raw, tempo=f, pads=[], miss=BAND[0] - raw * f)
    # 仍偏快：在句末真静谷补静音，目标 186
    f = TEMPO[0]
    need = 60 * words / 181.0 - dur / f
    vs = valleys(x, a, b)
    cap = PAD_MAX * len(vs)
    if not vs or cap < need:
        return dict(x=x, a=a, b=b, raw=raw, tempo=f, pads=[], miss=need - cap, valleys=len(vs))
    each = round(need / len(vs) + .005, 3)
    return dict(x=x, a=a, b=b, raw=raw, tempo=f, pads=[(v, each) for v in vs], miss=0.0)


def refine(prev: dict, words_path: Path, keys: list[str]):
    """用上一轮的逐词表把裁切收紧到首词前 30 ms、末词后 60 ms（原条时间 = 段内时间 × 倍率）。"""
    data = json.loads(words_path.read_text())
    flat = [w for s in data["sentences"] for line in s["lines"] for w in line]
    out, i = {}, 0
    for key in keys:
        p = prev[key]
        seg = [w for w in flat if p["start"] - .05 <= w["start"] and w["end"] <= p["end"] + .05]
        a0, b0 = p["trim_samples"]
        t = p["tempo"]
        added = 0.0
        s0 = seg[0]["start"] - p["start"]
        e0 = seg[-1]["end"] - p["start"] - sum(b["added"] for b in p["breaths"])
        a = a0 + int(max(0.0, s0 - .06) * t * RATE)
        b = min(b0, a0 + int((e0 + .08) * t * RATE))
        out[key] = (Path(p["take_file"]), a, b)
    return out


def render(p: dict, work: Path, key: str) -> tuple[np.ndarray, list]:
    seg = p["x"][p["a"]:p["b"]].copy()
    k = int(.008 * RATE)
    seg[:k] *= np.linspace(0, 1, k, dtype="<f4")
    seg[-k:] *= np.linspace(1, 0, k, dtype="<f4")
    if p["tempo"] != 1.0:
        src, dst = work / f"{key}-in.f32", work / f"{key}-out.f32"
        seg.astype("<f4").tofile(src)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(RATE), "-ac", "1", "-i", str(src),
                        "-af", FILTERS[p["tempo"]], "-f", "f32le", "-ar", str(RATE), "-ac", "1", str(dst)], check=True)
        seg = np.fromfile(dst, "<f4")
    breaths, added = [], 0
    for v, sec in sorted(p["pads"]):
        cut = int(round((v - p["a"]) / p["tempo"])) + added
        z = int(round(sec * RATE))
        seg = np.concatenate([seg[:cut], np.zeros(z, "<f4"), seg[cut:]])
        added += z
        breaths.append(dict(sentence_pad_at_take_sec=round(v / RATE, 4), added=round(z / RATE, 4)))
    return seg.astype("<f4"), breaths


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--script", type=Path, required=True)
    ap.add_argument("--takes", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--count", type=int, default=4)
    ap.add_argument("--extra", default="", help="P02:8,P14:8 某几段加条")
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--refine", type=Path, help="上一轮的 words.json：选条不变，只收紧裁切")
    a = ap.parse_args()
    rules = read_mapping(a.script.with_name("口播拼写映射表.md"))
    paras = paragraphs(a.script)
    texts = [expand(p, rules) for p in paras]
    extra = {int(k.lstrip("P")): int(v) for k, v in (x.split(":") for x in filter(None, a.extra.split(",")))}
    worker = Path(__file__).with_name("tts_worker.py")
    model, ref = TTS / "models/Qwen3-TTS-12Hz-1.7B-Base-bf16", MEDIA / "voice/reference.mp3"
    reftext = Path("voice/reference.txt")
    paths = pacing.synthesize(texts, a.takes, worker, model, ref, reftext, a.count, str(TTS / ".venv/bin/python"))
    for n, k in extra.items():   # 加条：只为这几段多合成
        more = pacing.synthesize([texts[n - 1]], a.takes / f"extra-P{n:02d}", worker, model, ref, reftext, k, str(TTS / ".venv/bin/python"))
        paths[n - 1] = paths[n - 1] + more[0]
    work = a.out / "work"
    work.mkdir(parents=True, exist_ok=True)
    picks, track, pos, report = {}, [], 0, {}
    prev_picks = json.loads((a.out / "picks.json").read_text()) if a.refine else {}
    fixed = refine(prev_picks, a.refine, [f"P{i:02d}" for i in range(1, len(texts) + 1)]) if a.refine else {}
    for i, (text, cands) in enumerate(zip(texts, paths), 1):
        key = f"P{i:02d}"
        words = spoken_words(text)
        if key in fixed:
            path, ta, tb = fixed[key]
            best = plan_take(path, words, words >= 25, (ta, tb))
            if best["miss"] > 0:      # 收紧后反而超速：退回上一轮的裁切
                best = plan_take(path, words, words >= 25, tuple(prev_picks[key]["trim_samples"]))
            plans = [(best, path)]
        else:
            plans = [(plan_take(c, words, words >= 25), c) for c in cands]
        best, path = min(plans, key=lambda q: (q[0]["miss"] > 0, round(q[0]["miss"], 1), sum(s for _, s in q[0]["pads"]), abs(q[0]["raw"] * q[0]["tempo"] - 182)))
        report[key] = dict(words=words, raws=[round(q[0]["raw"]) for q in plans], pick=path.name, tempo=best["tempo"],
                           pads=len(best["pads"]), miss=round(best["miss"], 1))
        if a.dry:
            continue
        if best["miss"] > 0:
            sys.exit(f"{key} 无合规候选：{report[key]}")
        seg, breaths = render(best, work, key)
        if i > 1:
            g = GAP_LONG if paras[i - 2].rstrip().endswith("?") else GAP
            track.append(np.zeros(int(round(g * RATE)), "<f4"))
            pos += int(round(g * RATE))
        speech = (len(seg) / RATE) - sum(b["added"] for b in breaths)
        picks[key] = dict(take_file=str(path.resolve()), take_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                          take_dur=round(len(best["x"]) / RATE, 4), trim_samples=[best["a"], best["b"]], tempo=best["tempo"],
                          raw_wpm=round(best["raw"], 1), final_wpm=round(60 * words / (len(seg) / RATE), 1),
                          speech_wpm=round(60 * words / speech, 1), breaths=breaths,
                          start=round(pos / RATE, 3), end=round((pos + len(seg)) / RATE, 3))
        track.append(seg)
        pos += len(seg)
    print(json.dumps(report, ensure_ascii=False))
    if a.dry:
        return
    track.append(np.zeros(int(.3 * RATE), "<f4"))
    pcm = work / "full.f32"
    np.concatenate(track).astype("<f4").tofile(pcm)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(RATE), "-ac", "1", "-i", str(pcm), "-c:a", "pcm_s24le", str(a.out / "full.wav")], check=True)
    (a.out / "picks.json").write_text(json.dumps(picks, indent=1))
    (a.out / "synth-copy.txt").write_text("".join(f"{k}\t{t}\n" for k, t in zip(picks, texts)))
    tot = sum(spoken_words(t) for t in texts)
    print(json.dumps(dict(duration=round(pos / RATE, 2), body_wpm=round(60 * tot / (pos / RATE), 1),
                          padded=[k for k, v in picks.items() if v["breaths"]], tempos=sorted({v["tempo"] for v in picks.values()}))))


if __name__ == "__main__":
    main()
