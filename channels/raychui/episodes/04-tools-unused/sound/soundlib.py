"""第二期声音的共用函数（照搬第一期 sound/mix.py，频道档案「频道声音」）：人声第 3 版处理链、K 加权电平、母带 −14 LUFS。
scripts/sfx08.py 用它算音效音量，sound/mix.py 用它合成成片音轨。"""
import hashlib, json, os, subprocess
from pathlib import Path

import numpy as np

SR = 48000
CHAIN = ("aresample=48000:filter_size=64,highpass=f=40,equalizer=f=70:t=o:w=1.2:g=9,equalizer=f=500:t=o:w=1:g=-4,"
         "equalizer=f=2000:t=o:w=1:g=3.5,highshelf=f=4500:g=-4,equalizer=f=11000:t=o:w=1:g=-8,deesser=i=0.15,"
         "acompressor=threshold=-24dB:ratio=2:attack=15:release=200:makeup=2")  # 第 3 版，同第一期 sound/mix.py
KW = "highshelf=f=1681:g=4:t=q:w=0.707,highpass=f=38:t=q:w=0.5"  # 近似 BS.1770 的 K 加权
CACHE = Path(os.environ.get("RAYCHUI_TMP", "/Volumes/MySSD/80-Runtime/tmp")) / "ep03-sound"


def load(path, af=None, ch=1):
    cmd = ["ffmpeg", "-v", "error", "-i", str(path)] + (["-af", af] if af else []) + ["-ac", str(ch), "-ar", str(SR), "-f", "f32le", "-"]
    a = np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32)
    return a.reshape(-1, ch) if ch > 1 else a.copy()


def voices(media, audio, dur, af=None):
    """整片人声（旁白整轨 + 结束语录音），按编译后 route.audio 摆到时间轴上。af=None 时是原声"""
    n = int(round(dur * SR))
    v = np.zeros(n, np.float32)
    for a in audio:
        x = load(Path(media) / a["src"], af) * a.get("volume", 1)
        # 快轨生成器压停顿后，同一整轨切成多段：from 是这一段在整轨里的起点（第三期补）
        x = x[int(round(a.get("from", 0) * SR)):]
        i = int(round(a.get("at", 0) * SR)); j = min(n, i + len(x))
        if a.get("end") is not None: j = min(j, int(round(a["end"] * SR)))
        v[i:j] += x[: j - i]
    return v


def cached_voice(media, audio, dur, processed):
    key = hashlib.sha1(json.dumps([audio, CHAIN if processed else "", dur]).encode()).hexdigest()[:10]
    p = CACHE / f"voice-{'v3' if processed else 'raw'}-{key}.f32"
    if p.exists():
        return np.fromfile(p, np.float32)
    CACHE.mkdir(parents=True, exist_ok=True)
    v = voices(media, audio, dur, CHAIN if processed else None)
    v.astype(np.float32).tofile(p)
    return v


def kweight(x):
    m = (x.mean(1) if x.ndim > 1 else x).astype(np.float32)
    cmd = ["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-af", KW, "-f", "f32le", "-"]
    return np.frombuffer(subprocess.run(cmd, input=m.tobytes(), capture_output=True, check=True).stdout, np.float32)


def speech_db(v):
    """说话时的人声电平（K 加权）：50 ms 窗 RMS，取比最响处低 30 dB 以内的窗做能量平均（dBFS）"""
    w = int(.05 * SR); n = len(v) // w
    v = kweight(v)
    r = np.sqrt((v[: n * w].reshape(n, w) ** 2).mean(1) + 1e-12); db = 20 * np.log10(r)
    keep = db > db.max() - 30
    return 10 * np.log10((r[keep] ** 2).mean())


def peak_db(x):
    """音效的电平（K 加权）：最响的 50 ms 窗 RMS（dBFS）"""
    m = kweight(x)
    w = int(.05 * SR)
    if len(m) < w: m = np.pad(m, (0, w - len(m)))
    c = np.convolve(m ** 2, np.ones(w) / w, "valid")
    return 10 * np.log10(c.max() + 1e-12)


def hit_seconds(x):
    """主击：文件开头到最响那一下（10 ms 窗峰值）的秒数，对时用"""
    m = (x.mean(1) if x.ndim > 1 else x)
    w = int(.01 * SR)
    if len(m) < w: return 0.0
    c = np.convolve(m ** 2, np.ones(w) / w, "valid")
    return float(np.argmax(c) + w / 2) / SR


def levels(media, audio, dur):
    """(说话时人声电平 dBFS（处理链后）, 处理链让人声响了多少 dB)"""
    raw = cached_voice(media, audio, dur, False)
    v3 = cached_voice(media, audio, dur, True)
    ref = speech_db(v3)
    return ref, ref - speech_db(raw)


def measure(path):
    m = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(path), "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    tail = m[m.rindex("Summary:"):]
    return float(tail.split("I:")[1].split("LUFS")[0]), float(tail.split("Peak:")[1].split("dBFS")[0])


def master(pre, out):
    """整段固定增益到 −14 LUFS，4 倍采样率限幅，真峰值 ≤ −1 dBTP（同第一期）。返回 (增益, I, 真峰值)"""
    I0, _ = measure(pre)
    gain = -14 - I0
    for _ in range(3):
        af = (f"volume={gain:.3f}dB,aresample=192000,alimiter=limit={10 ** (-1.2 / 20):.4f}:attack=1:release=50:level=false:latency=1,"
              f"aresample=48000")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(pre), "-af", af, "-c:a", "pcm_s24le", str(out)], check=True)
        I, tp = measure(out)
        if abs(I + 14) <= 0.05 and tp <= -1.0: break
        gain += -14 - I
    return gain, I, tp
