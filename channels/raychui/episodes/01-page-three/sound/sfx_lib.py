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
print("ok", sorted(p.name for p in OUT.rglob("*.wav")))
