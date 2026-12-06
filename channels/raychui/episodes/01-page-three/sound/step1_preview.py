# 声音试做（前 T 秒对比）。第 3 版（2026-12-06）：按参考频道 Gary Chen 实测人声频谱做匹配均衡（低频加厚、500 Hz 去闷、4–12 kHz 压暗），不加配乐、底噪和失真处理。
# 用法：cd channels/raychui/zig && uv run --project . --locked python -B ../episodes/01-page-three/sound/step1_preview.py $RAYCHUI_MEDIA_ROOT <输出目录> 60 clean v3
import sys, json, subprocess, numpy as np
M, OUT, T = sys.argv[1], sys.argv[2], float(sys.argv[3])
ROOM = sys.argv[4] == "room" if len(sys.argv) > 4 else True   # room：加小房间混响和底噪；clean：不加
NAME = sys.argv[5] if len(sys.argv) > 5 else "after"
SR = 48000
r = json.load(open(f"{M}/episodes/01-page-three/full-v5/data/route.json"))
def load(path, ss=0, t=None, ch=1, af=None):
    cmd = ["ffmpeg", "-v", "error", "-ss", str(ss)] + (["-t", str(t)] if t else []) + ["-i", path]
    if af: cmd += ["-af", af]
    cmd += ["-ac", str(ch), "-ar", str(SR), "-f", "f32le", "-"]
    a = np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32)
    return a.reshape(-1, ch)
def save(a, path):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", path],
                   input=a.astype(np.float32).tobytes(), check=True)
n = int(T * SR)
nar = f"{M}/{r['audio'][0]['src']}"
# 1) 旁白：升到 48k，低切、加厚、去浑、提清晰、去齿音、轻压缩、谐波激励补一点高频
# v2（主编：v1 有电音、滋滋声）：去掉谐波激励（它产生失真谐波，是滋滋声来源），清晰度只提 1.5 dB，去齿音更轻，压缩更柔
# v3（2026-12-06）：按参考频道实测的人声频谱做匹配均衡——低频加厚、500 Hz 去闷、4–12 kHz 压暗；不加任何失真处理
import os
chain = os.environ.get("CHAIN") or "aresample=48000:filter_size=64,highpass=f=40,equalizer=f=70:t=o:w=1.2:g=9,equalizer=f=500:t=o:w=1:g=-4,equalizer=f=2000:t=o:w=1:g=3.5,highshelf=f=4500:g=-4,equalizer=f=11000:t=o:w=1:g=-8,deesser=i=0.15,acompressor=threshold=-24dB:ratio=2:attack=15:release=200:makeup=2"
v = load(nar, 0, T, 1, chain)[:n, 0]
v = np.pad(v, (0, n - len(v)))
# 2) 小房间：0.3 秒的合成冲激响应，左右各自独立（顺带给出一点立体感），湿声很轻
rng = np.random.default_rng(7)
L = int(.3 * SR); env = np.exp(-np.arange(L) / (SR * .05))
irs = [np.convolve(rng.standard_normal(L) * env, np.hanning(24) / np.hanning(24).sum(), "same") for _ in range(2)]  # 冲激响应做平滑，混响尾巴不带沙沙声
wet = np.stack([np.convolve(v, ir / np.sqrt((ir ** 2).sum()), "full")[:n] for ir in irs], 1)
voice = np.stack([v, v], 1) + (wet * 10 ** (-24 / 20) if ROOM else 0)
# 3) 原音效，位置和音量照 v5 路线
sfx = np.zeros((n, 2))
for s in r["sfx"]:
    if s["at"] >= T: continue
    a = load(f"{M}/{s['src']}", ch=2)[:, :] * s["volume"]
    i = int(s["at"] * SR); j = min(n, i + len(a)); sfx[i:j] += a[: j - i]
# 4) 房间底噪：粉红噪声，低通，很轻
w = rng.standard_normal((n, 2)); f = np.fft.rfftfreq(n, 1 / SR); W = np.fft.rfft(w, axis=0)
W *= (1 / np.sqrt(np.maximum(f, 20)))[:, None] * (1 / (1 + (f / 1200) ** 4))[:, None]
tone = np.fft.irfft(W, n, axis=0); tone *= 10 ** (-64 / 20) / np.sqrt((tone ** 2).mean())
mix = voice + sfx + (tone if ROOM else 0)
save(mix, f"{OUT}/pre.wav")
# 5) 母带：两遍 loudnorm 到 -14 LUFS、真峰值 -1
m = subprocess.run(["ffmpeg", "-hide_banner", "-i", f"{OUT}/pre.wav", "-af", "loudnorm=I=-14:TP=-1:LRA=9:print_format=json", "-f", "null", "-"],
                   capture_output=True, text=True).stderr
k0 = m.rindex("{"); j = json.loads(m[k0:m.index("}", k0) + 1])
af = (f"loudnorm=I=-14:TP=-1:LRA=9:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:"
      f"measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{OUT}/pre.wav", "-af", af + ",aresample=48000", f"{OUT}/{NAME}.wav"], check=True)
print("ok")
