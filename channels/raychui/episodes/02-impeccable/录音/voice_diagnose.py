# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "scipy"]
# ///
"""第二期旁白音质诊断：爆音（削波、真峰值、拼接咔哒、爆破音低频冲击、试听页限幅）和发闷（频谱、高频能量），并和第一期对比。

    uv run --script voice_diagnose.py [--mp3 <主编听的 64k 整轨 MP3>]

只读：原始整轨、试听片段 MP3、第一期整轨和成片。写：$RAYCHUI_TMP/ep02-voice-polish/diagnose.json（报告和试听页读它）。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
from scipy import linalg, signal

HERE = Path(__file__).resolve().parent
SRC = HERE.parent
REPO = Path(os.environ.get("YT_STUDIO_REPO", "/Volumes/MySSD/10-Projects/apps/YT-studio/YT-studio"))
MEDIA = Path(os.environ.get("RAYCHUI_MEDIA_ROOT", str(REPO / "samples/raychui/channel-media")))
TMP = Path(os.environ.get("RAYCHUI_TMP", "/Volumes/MySSD/80-Runtime/tmp"))
if not TMP.parent.exists():
    sys.exit(f"临时目录所在的盘没挂载：{TMP}")
WORK = TMP / "ep02-voice-polish"
EP2 = MEDIA / "episodes/02-impeccable/narration"
EP1 = MEDIA / "episodes/01-page-three"
LISTEN = TMP / "ep02-narration/listen"  # 试听页内嵌的 MP3（make_listen_page.py 的中间文件）
# 第一期成片人声第 3 版处理链（频道档案「人声处理」，同第一期 sound/mix.py 的 CHAIN）
CHAIN_V3 = ("aresample=48000:filter_size=64,highpass=f=40,equalizer=f=70:t=o:w=1.2:g=9,equalizer=f=500:t=o:w=1:g=-4,"
            "equalizer=f=2000:t=o:w=1:g=3.5,highshelf=f=4500:g=-4,equalizer=f=11000:t=o:w=1:g=-8,deesser=i=0.15,"
            "acompressor=threshold=-24dB:ratio=2:attack=15:release=200:makeup=2")
BANDS = [(40, 120), (120, 300), (300, 800), (800, 2000), (2000, 4000), (4000, 6000), (6000, 8000), (8000, 10000),
         (10000, 12000), (12000, 20000)]


def probe_sr(path: Path) -> int:
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=sample_rate",
                          "-of", "csv=p=0", str(path)], capture_output=True, text=True, check=True).stdout
    return int(out.strip())


def load(path: Path, af: str | None = None, sr: int | None = None) -> tuple[np.ndarray, int]:
    """解码成单声道 float32（不做任何电平处理；af 给了就先过滤镜）"""
    sr = sr or probe_sr(path)
    ch = int(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=channels", "-of", "csv=p=0",
                             str(path)], capture_output=True, text=True, check=True).stdout.strip())
    # 立体声取左右平均（ffmpeg 默认的 -ac 1 按 1/√2 混，同内容的双声道会凭空 +3 dB）
    pre = ["pan=mono|c0=0.5*c0+0.5*c1"] if ch == 2 else []
    chain = ",".join(pre + ([af] if af else []))
    cmd = ["ffmpeg", "-v", "error", "-nostdin", "-i", str(path)] + (["-af", chain] if chain else []) + \
          ["-ac", "1", "-ar", str(sr), "-f", "f32le", "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32).astype(np.float64), sr


def db(x: float) -> float:
    return float(20 * np.log10(max(x, 1e-12)))


def true_peak(x: np.ndarray) -> tuple[float, int]:
    """4 倍过采样的峰值（近似 BS.1770 真峰值），返回 (dBTP, 所在样本)"""
    up = signal.resample_poly(x, 4, 1)
    i = int(np.argmax(np.abs(up)))
    return db(abs(up[i])), i // 4


def lufs(x: np.ndarray, sr: int) -> float:
    p = subprocess.run(["ffmpeg", "-v", "info", "-hide_banner", "-nostdin", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", "-",
                        "-af", "ebur128", "-f", "null", "-"], input=x.astype(np.float32).tobytes(), capture_output=True)
    s = p.stderr.decode()
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", s[s.rfind("Summary:"):])[0])


def fmt(t: float) -> str:
    m, s = divmod(t, 60)
    return f"{int(m)}:{s:05.2f}"


class Words:
    """时间 → 段号和词（第二期逐词时间表 + picks.json 的段起止）"""

    def __init__(self) -> None:
        self.picks = json.loads((EP2 / "picks.json").read_text())
        w = json.loads((SRC / "逐词时间表.json").read_text())
        self.words = [x for s in w["sentences"] for line in s["lines"] for x in line]

    def para(self, t: float) -> str:
        for k, v in self.picks.items():
            if v["start"] - 0.05 <= t <= v["end"] + 0.05:
                return k
        return "段间"

    def word(self, t: float) -> str:
        best = min(self.words, key=lambda x: 0 if x["start"] <= t <= x["end"] else min(abs(t - x["start"]), abs(t - x["end"])))
        return best["text"]

    def at(self, t: float) -> str:
        return f"{fmt(t)} {self.para(t)}「{self.word(t)}」"


# ---------- 爆音 ----------
def clipping(x: np.ndarray, sr: int) -> dict:
    """数字削波：贴近满刻度（≥ -0.1 dBFS）的样本数、连着 3 个以上同值的平顶段"""
    a = np.abs(x)
    near = int((a >= 10 ** (-0.1 / 20)).sum())
    hot = a >= 0.5
    same = np.r_[False, np.isclose(x[1:], x[:-1], atol=1e-7, rtol=0)] & hot  # 和前一个样本同值
    # 平顶：连着 2 个以上“和前一个同值”，即 3 个以上样本一样大
    flat = int(((same[1:] & same[:-1]) & ~np.r_[False, same[:-2]]).sum()) if len(x) > 2 else 0
    sp = db(a.max())
    tp, i = true_peak(x)
    return dict(sample_peak_dbfs=round(sp, 2), true_peak_dbtp=round(tp, 2), true_peak_at=round(i / sr, 3),
                samples_at_full_scale=near, flat_tops=flat)


def splices(x: np.ndarray, sr: int, words: Words | None) -> dict:
    """拼接点：整轨里数字静音（全 0）段的两端就是拼接位置（段首段尾、段内插入的留白）。
    量拼接点紧挨着的那个样本有多大：越大，从静音直接跳到声音（或声音直接断掉）越像咔哒。"""
    z = x == 0
    edges = np.flatnonzero(np.diff(z.astype(np.int8)))
    out = []
    for e in edges:
        # e 是变化前的最后一个样本：z[e] != z[e+1]
        i = e + 1 if z[e] else e  # 非零那一侧紧挨拼接点的样本
        kind = "声音开始" if z[e] else "声音结束"
        win = x[max(0, i - int(0.005 * sr)): i + int(0.005 * sr)]
        out.append(dict(t=round(i / sr, 3), kind=kind, edge_dbfs=round(db(abs(x[i])), 1), near_5ms_peak_dbfs=round(db(np.abs(win).max()), 1),
                        where=words.at(i / sr) if words else None))
    out.sort(key=lambda d: -d["edge_dbfs"])
    hard = [d for d in out if d["edge_dbfs"] > -40]
    return dict(count=len(out), worst=out[:8], over_minus40=len(hard), over_minus40_list=hard)


def plosives(x: np.ndarray, sr: int, words: Words | None, top: int = 12) -> dict:
    """爆破音低频冲击：120 Hz 以下的 10 ms 能量，和同一时刻全频带能量比；低频占比高又响的短促峰就是“噗”声"""
    sos = signal.butter(4, 120, "lowpass", fs=sr, output="sos")
    lo = signal.sosfiltfilt(sos, x)
    n = int(0.01 * sr)
    m = len(x) // n
    e_all = np.sqrt((x[: m * n].reshape(m, n) ** 2).mean(1) + 1e-12)
    e_lo = np.sqrt((lo[: m * n].reshape(m, n) ** 2).mean(1) + 1e-12)
    pk_lo = np.abs(lo[: m * n].reshape(m, n)).max(1)
    speech = e_all > 10 ** (-40 / 20)
    ref = np.median(e_all[speech])  # 说话时的典型电平
    ratio = 20 * np.log10(e_lo / e_all)  # 低频占比（dB，0 表示全是低频）
    score = 20 * np.log10(pk_lo / ref)  # 低频峰值比典型说话电平高多少 dB
    cand = np.flatnonzero(speech & (ratio > -6) & (score > 3))
    ev = []
    last = -999
    for c in cand[np.argsort(-score[cand])]:
        if any(abs(c - p) < 10 for p in [e["_i"] for e in ev]):
            continue
        ev.append(dict(_i=int(c), t=round(c * 0.01, 2), lf_peak_over_speech_db=round(float(score[c]), 1),
                       lf_share_db=round(float(ratio[c]), 1), where=words.at(c * 0.01) if words else None))
        if len(ev) >= top:
            break
    for e in ev:
        e.pop("_i")
    dur = len(x) / sr / 60
    return dict(events_per_min=round(len(cand) / dur, 2), events_total=int(len(cand)), worst=ev,
                lf_peak_p99_over_speech_db=round(float(np.percentile(score[speech], 99)), 1))


def clicks(x: np.ndarray, sr: int, words: Words | None, top: int = 10) -> dict:
    """咔哒/毛刺：线性预测残差里孤立的尖峰（去咔哒器的常用判据）。残差比周围 20 ms 的中位数大 12 倍以上、且绝对值不小才算"""
    order = 16
    n = len(x)
    hop = int(0.02 * sr)
    resid = np.zeros(n)
    for s in range(0, n - hop, hop):
        seg = x[max(0, s - 4 * hop): s + 4 * hop]
        if np.abs(seg).max() < 1e-4:
            continue
        r = np.array([seg @ seg] + [seg[:-k] @ seg[k:] for k in range(1, order + 1)])
        if r[0] <= 0:
            continue
        r[0] *= 1 + 1e-6
        a = np.r_[1, -linalg.solve_toeplitz(r[:order], r[1:order + 1])]
        blk = x[max(0, s - order): s + hop]
        e = signal.lfilter(a, [1], blk)[-(hop if s >= order else len(blk)):]
        resid[s: s + len(e)] = e
    ar = np.abs(resid)
    med = signal.medfilt(ar, int(0.02 * sr) // 2 * 2 + 1)
    hit = np.flatnonzero((ar > 12 * (med + 1e-6)) & (ar > 10 ** (-40 / 20)))
    ev = []
    for i in hit[np.argsort(-ar[hit])]:
        if any(abs(i - e["_i"]) < 0.05 * sr for e in ev):
            continue
        ev.append(dict(_i=int(i), t=round(i / sr, 3), resid_over_local=round(float(ar[i] / (med[i] + 1e-6)), 1),
                       where=words.at(i / sr) if words else None))
        if len(ev) >= top:
            break
    for e in ev:
        e.pop("_i")
    groups = 0
    last = -10 ** 9
    for i in hit:
        if i - last > 0.05 * sr:
            groups += 1
        last = i
    return dict(per_min=round(groups / (n / sr / 60), 2), total=groups, worst=ev)


def listen_clip_limiter(x: np.ndarray, sr: int, words: Words, a: float, b: float) -> dict:
    """复现试听页做法（make_listen_page.py）：切片 → 提到 -16 LUFS → alimiter limit=0.89（-1 dBFS）。
    限幅器要压多少：提升后超过 -1 dBFS 的峰有多少、最多超多少 dB、在哪"""
    seg = x[int(a * sr): int(b * sr)]
    gain = -16.0 - lufs(seg, sr)
    y = seg * 10 ** (gain / 20)
    over = np.abs(y) / 0.89
    hot = np.flatnonzero(over > 1)
    n = int(0.01 * sr)
    cells = sorted({int(i // n) for i in hot})
    ev = []
    for c in cells:
        blk = over[c * n: (c + 1) * n]
        ev.append((float(20 * np.log10(blk.max())), c * n))
    ev.sort(reverse=True)
    return dict(clip_gain_db=round(gain, 2), peaks_after_gain_dbfs=round(db(np.abs(y).max()), 2),
                limited_10ms_cells=len(cells), max_gain_reduction_db=round(ev[0][0], 2) if ev else 0.0,
                worst=[dict(gr_db=round(g, 1), where=words.at(a + i / sr)) for g, i in ev[:6]])


# ---------- 发闷 ----------
def ltas(x: np.ndarray, sr: int) -> tuple[np.ndarray, np.ndarray]:
    """说话部分的长时平均频谱（只取比最响处低 35 dB 以内的 30 ms 帧），归一到 300–3000 Hz 的平均功率 = 0 dB"""
    n = int(0.03 * sr)
    m = len(x) // n
    fr = x[: m * n].reshape(m, n)
    lv = 20 * np.log10(np.sqrt((fr ** 2).mean(1)) + 1e-12)
    keep = fr[lv > lv.max() - 35].ravel()
    f, p = signal.welch(keep, sr, nperseg=4096, noverlap=2048)
    ref = p[(f >= 300) & (f <= 3000)].mean()
    return f, 10 * np.log10(p / ref + 1e-20)


def spectrum_summary(x: np.ndarray, sr: int) -> dict:
    f, p = ltas(x, sr)
    pw = 10 ** (p / 10)
    tot = pw[(f >= 40) & (f <= min(sr / 2, 20000))].sum()
    bands = {}
    for lo, hi in BANDS:
        sel = (f >= lo) & (f < hi)
        bands[f"{lo}-{hi}"] = round(float(10 * np.log10(pw[sel].sum() / tot + 1e-20)), 1) if sel.any() and hi <= sr / 2 + 1 else None
    sel = (f >= 40) & (f <= sr / 2)
    centroid = float((f[sel] * pw[sel]).sum() / pw[sel].sum())
    # 内容到多高：频谱比 1–3 kHz 平均低 60 dB 的最高频率
    top = f[(p > -60) & (f > 1000)]
    return dict(sr=sr, centroid_hz=round(centroid), bandwidth_hz=int(top.max()) if len(top) else None, bands_db=bands,
                hf_4k_up_db=round(float(10 * np.log10(pw[(f >= 4000)].sum() / tot)), 1),
                presence_2k_5k_db=round(float(10 * np.log10(pw[(f >= 2000) & (f < 5000)].sum() / tot)), 1),
                mud_200_500_db=round(float(10 * np.log10(pw[(f >= 200) & (f < 500)].sum() / tot)), 1),
                curve=dict(f=[round(float(v), 1) for v in f[::2]], db=[round(float(v), 2) for v in p[::2]]))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mp3", type=Path, help="主编试听的 64k 整轨 MP3（协调者转的）")
    args = ap.parse_args()
    WORK.mkdir(parents=True, exist_ok=True)
    words = Words()
    picks = words.picks
    out: dict = {}

    full, sr = load(EP2 / "full.wav")
    print("原始整轨", file=sys.stderr)
    out["ep2_wav"] = dict(path=str(EP2 / "full.wav"), clipping=clipping(full, sr), splices=splices(full, sr, words),
                          plosives=plosives(full, sr, words), clicks=clicks(full, sr, words), spectrum=spectrum_summary(full, sr))
    # 各段的峰值和峰均比（真峰值 - 段响度），找“尖”的段
    per = []
    for k, v in picks.items():
        seg = full[int(v["start"] * sr): int(v["end"] * sr)]
        tp, i = true_peak(seg)
        L = lufs(seg, sr)
        per.append(dict(para=k, true_peak_dbtp=round(tp, 2), lufs=round(L, 1), crest_db=round(tp - L, 1), tempo=v["tempo"],
                        peak_at=words.at(v["start"] + i / sr)))
    per.sort(key=lambda d: -d["crest_db"])
    out["ep2_wav"]["paragraph_crest_top"] = per[:10]
    out["ep2_wav"]["paragraph_crest_median"] = float(np.median([p["crest_db"] for p in per]))

    # 试听片段：复现限幅，再量内嵌 MP3 本身
    clips = {}
    for cid, (p0, p1) in dict(open=("P01", "P04"), mid=("P44", "P46")).items():
        a = max(0.0, picks[p0]["start"] - 0.15)
        b = picks[p1]["end"] + 0.25
        d = dict(range=[round(a, 3), round(b, 3)], limiter=listen_clip_limiter(full, sr, words, a, b))
        mp3 = LISTEN / f"{cid}.mp3"
        if mp3.exists():
            y, ysr = load(mp3)
            d["mp3"] = dict(path=str(mp3), clipping=clipping(y, ysr), spectrum=spectrum_summary(y, ysr))
        clips[cid] = d
    out["ep2_listen_clips"] = clips

    if args.mp3 and args.mp3.exists():
        print("64k 整轨", file=sys.stderr)
        y, ysr = load(args.mp3)
        # 对齐后量编码误差在各频带的大小（MP3 解码有固定延迟，按互相关对齐）
        k = int(30 * sr)
        lag = int(np.argmax(signal.correlate(y[:k], full[:k], "full", "fft"))) - (k - 1)
        yy = y[lag: lag + len(full)] if lag >= 0 else np.r_[np.zeros(-lag), y][: len(full)]
        yy = np.r_[yy, np.zeros(len(full) - len(yy))]
        out["ep2_mp3_64k"] = dict(path=str(args.mp3), lag_samples=lag, clipping=clipping(y, ysr), spectrum=spectrum_summary(y, ysr),
                                  lufs=round(lufs(y, ysr), 2),
                                  level_vs_wav_db=round(lufs(y, ysr) - lufs(full, sr), 2))
        diff = yy - full
        f, pd = signal.welch(diff, sr, nperseg=4096)
        f, ps = signal.welch(full, sr, nperseg=4096)
        out["ep2_mp3_64k"]["coding_noise_vs_signal_db"] = {
            f"{lo}-{hi}": round(float(10 * np.log10(pd[(f >= lo) & (f < hi)].sum() / ps[(f >= lo) & (f < hi)].sum())), 1)
            for lo, hi in BANDS if hi <= sr / 2 + 1}

    # 第一期参照
    print("第一期", file=sys.stderr)
    ref = {}
    for tag, path in dict(ep1_full_final=EP1 / "narration/full-final-paced.wav",
                          ep1_approved_opening=EP1 / "narration/approved-opening-p01-p02.wav",
                          ep1_approved_middle=EP1 / "narration/approved-middle-p22-p26.wav").items():
        x, xsr = load(path)
        ref[tag] = dict(path=str(path), clipping=clipping(x, xsr), splices=splices(x, xsr, None), plosives=plosives(x, xsr, None),
                        clicks=clicks(x, xsr, None), spectrum=spectrum_summary(x, xsr))
    # 第一期成片里的人声 = 整轨过第 3 版处理链（成片音轨另有音效，这里只取人声）
    x, xsr = load(EP1 / "narration/full-final-paced.wav", CHAIN_V3, 48000)
    ref["ep1_v8_voice_chain"] = dict(spectrum=spectrum_summary(x, xsr), clipping=clipping(x, xsr))
    v8 = EP1 / "full-v8/01-page-three-full-p01-p42-v8.mp4"
    x, xsr = load(v8)
    ref["ep1_v8_film_audio"] = dict(path=str(v8), spectrum=spectrum_summary(x, xsr), clipping=clipping(x, xsr))
    out["ep1"] = ref

    (WORK / "diagnose.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
    slim = json.loads(json.dumps(out))
    for v in [slim["ep2_wav"], slim.get("ep2_mp3_64k", {}), *slim["ep1"].values(), *[c.get("mp3", {}) for c in slim["ep2_listen_clips"].values()]]:
        if "spectrum" in v:
            v["spectrum"].pop("curve", None)
        if "splices" in v:
            v["splices"].pop("over_minus40_list", None)
    print(json.dumps(slim, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
