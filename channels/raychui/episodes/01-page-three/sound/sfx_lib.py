# 音效素材库（#13 v6 音效重设计，2026-12-06）：把选中的 Kenney CC0 音效转成 48 kHz 双声道 wav 放进大文件库 sfx/，
# 另合成两条自制音效（订阅铃铛、倒放 whoosh）。来源和许可见《音效设计方案.md》“素材来源”。
# 用法：cd channels/raychui/zig && uv run --project . --locked python -B ../episodes/01-page-three/sound/sfx_lib.py $RAYCHUI_MEDIA_ROOT <Kenney 解包目录>
# Kenney 解包目录里是 interface-sounds/ impact-sounds/ rpg-audio/ ui-audio/ casino-audio/ 五个包（kenney.nl，CC0，免登录下载）。
import sys, subprocess, numpy as np
from pathlib import Path
M, K = Path(sys.argv[1]), Path(sys.argv[2])
OUT = M / "sfx"; (OUT / "kenney").mkdir(parents=True, exist_ok=True); (OUT / "made").mkdir(parents=True, exist_ok=True)
SR = 48000
PICK = {  # 库内名：Kenney 包内文件
    "card-place-2": "casino-audio/Audio/card-place-2.ogg",
    "card-place-3": "casino-audio/Audio/card-place-3.ogg",
    "card-place-4": "casino-audio/Audio/card-place-4.ogg",
    "card-shove-1": "casino-audio/Audio/card-shove-1.ogg",
    "book-place-1": "rpg-audio/Audio/bookPlace1.ogg",
    "book-place-2": "rpg-audio/Audio/bookPlace2.ogg",
    "book-flip-1": "rpg-audio/Audio/bookFlip1.ogg",
    "ui-click-2": "ui-audio/Audio/click2.ogg",
    "ui-click-3": "ui-audio/Audio/click3.ogg",
    "ui-click-4": "ui-audio/Audio/click4.ogg",
    "ui-click-5": "ui-audio/Audio/click5.ogg",
    "drop-3": "interface-sounds/Audio/drop_003.ogg",
    "soft-thud-1": "impact-sounds/Audio/impactSoft_medium_001.ogg",
    # v8 片尾空白候选（主编对 v7 的意见，621.62 秒）
    "card-slide-2": "casino-audio/Audio/card-slide-2.ogg",
    "card-slide-5": "casino-audio/Audio/card-slide-5.ogg",
    "card-slide-8": "casino-audio/Audio/card-slide-8.ogg",
    "card-fan-1": "casino-audio/Audio/card-fan-1.ogg",
    "maximize-2": "interface-sounds/Audio/maximize_002.ogg",
}

def load(path, af=None):
    cmd = ["ffmpeg", "-v", "error", "-i", str(path)] + (["-af", af] if af else []) + ["-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32).copy()

def save(a, path):
    a = trim(a); a = a / np.abs(a).max() * 10 ** (-1 / 20)  # 峰值 −1 dBFS，响度在混音时按人声定
    st = np.stack([a, a], 1).astype(np.float32)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a", "pcm_s16le", str(path)],
                   input=st.tobytes(), check=True)

def trim(a, th=0.003):  # 去掉首尾静音，尾部 10 ms 淡出
    e = np.abs(a); nz = np.where(e > e.max() * th)[0]
    a = a[max(0, nz[0] - 48): nz[-1] + 1].copy()
    f = min(len(a), 480); a[-f:] *= np.linspace(1, 0, f)
    return a

def find(rel):
    hits = list(K.glob("**/" + Path(rel).name))
    pref = [h for h in hits if Path(rel).parts[0] in h.parts]
    return (pref or hits)[0]

for name, rel in PICK.items():
    # 高频收一点（9 kHz 低通），和人声第 3 版“高频偏柔”一致；去掉 60 Hz 以下
    save(load(find(rel), "highpass=f=60,lowpass=f=9000"), OUT / "kenney" / f"{name}.wav")

# 自制：订阅铃铛。小铃的非谐波泛音（1 : 2.76 : 5.40 : 8.93），基频 E6，长衰减
t = np.arange(int(1.6 * SR)) / SR
f0 = 1318.5
bell = sum(a * np.sin(2 * np.pi * f0 * r * t + p) * np.exp(-t / d)
           for r, a, d, p in [(1, 1.0, .55, 0), (2.76, .45, .22, .7), (5.40, .22, .09, 1.3), (8.93, .10, .04, 2.1)])
bell *= np.minimum(1, t / .002)  # 2 ms 起音，避免咔声
save(bell, OUT / "made" / "bell-ding.wav")

# 自制：倒放 whoosh（“Rewind” 那一下，越来越近的回卷声），取 v11 whoosh 倒放
w = load(M / "reference/v11/assets/sfx/whoosh.wav")
save(w[::-1].copy(), OUT / "made" / "whoosh-rev.wav")

def band_noise(dur, f_from, f_to, env, seed):
    """带通粉噪声，中心频率从 f_from 滑到 f_to（对数），env(t) 给包络；按帧做 FFT 滤波再叠加（固定随机种子，结果可重现）"""
    n = int(dur * SR); rng = np.random.default_rng(seed)
    w = 2048; h = w // 4; win = np.hanning(w); out = np.zeros(n + w); norm = np.zeros(n + w)
    fr = np.fft.rfftfreq(w, 1 / SR)
    for i in range(0, n, h):
        x = rng.standard_normal(w) * win
        X = np.fft.rfft(x); X[1:] /= np.sqrt(fr[1:])  # 粉噪声
        c = f_from * (f_to / f_from) ** min(1, i / n)
        X *= np.exp(-0.5 * (np.log2(np.maximum(fr, 1) / c) / 0.9) ** 2)  # 约 2 个八度宽的带通
        out[i:i + w] += np.fft.irfft(X) * win; norm[i:i + w] += win ** 2
    a = out[:n] / np.maximum(norm[:n], 1e-3)
    return a * env(np.arange(n) / SR)

# 自制：拉远时的纸面风声（v8 候选 A）。2.3 秒，中心 2400 Hz 往 600 Hz 走（越拉越远、越来越闷），0.65 秒处最响，之后慢慢收
air = band_noise(2.3, 2400, 600, lambda t: np.minimum(t / .65, 1) ** 1.5 * np.clip((2.3 - t) / 1.65, 0, 1) ** 2, seed=8)
save(air, OUT / "made" / "zoom-air.wav")

# 自制：上扬（v8 候选 C）。1.0 秒，带通噪声 500 → 4000 Hz 往上走，叠一条 220 → 660 Hz 的柔和正弦滑音，越来越响，最后 60 ms 收掉
t = np.arange(int(1.0 * SR)) / SR
glide = np.sin(2 * np.pi * np.cumsum(220 * 3 ** (t / 1.0)) / SR)
env = (t / 1.0) ** 2.2 * np.clip((1.0 - t) / .06, 0, 1)
riser = band_noise(1.0, 500, 4000, lambda x: (x / 1.0) ** 2.2 * np.clip((1.0 - x) / .06, 0, 1), seed=9)
riser = riser / np.abs(riser).max() + 0.35 * glide * env
save(riser, OUT / "made" / "riser.wav")
print("ok", sorted(p.name for p in OUT.rglob("*.wav")))
