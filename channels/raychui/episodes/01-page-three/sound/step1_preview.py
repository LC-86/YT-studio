# 声音第一步试做（2026-12-05）：旁白处理链 + 小房间混响 + 房间底噪 + 原音效 + 母带 -14 LUFS，只出前 T 秒对比。
# 用法：cd channels/raychui/zig && uv run --project . --locked python -B ../episodes/01-page-three/sound/step1_preview.py $RAYCHUI_MEDIA_ROOT <输出目录> 60 [room|clean] [输出名]
# 第 2 版（2026-12-05）：主编听出第 1 版有电音、滋滋声 → 去掉谐波激励，清晰度只提 1.5 dB，柔压缩，7.5 kHz 高架 -2.5 dB。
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
chain = ("aresample=48000:filter_size=64,highpass=f=80,equalizer=f=190:t=q:w=0.9:g=2,equalizer=f=420:t=q:w=1.2:g=-1.5,"
         "equalizer=f=3000:t=q:w=1.0:g=1.5,deesser=i=0.2,acompressor=threshold=-24dB:ratio=2:attack=15:release=200:makeup=2,highshelf=f=7500:g=-2.5")  # 压缩后齿音相对变响，高架压回去，高频比例与原声一致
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
