# 声音第一步试做（2026-12-05）：旁白处理链 + 小房间混响 + 房间底噪 + 原音效 + 母带 -14 LUFS，只出前 T 秒对比。
# 用法：cd channels/raychui/zig && uv run --project . --locked python -B ../episodes/01-page-three/sound/step1_preview.py $RAYCHUI_MEDIA_ROOT <输出目录> 60
import sys, json, subprocess, numpy as np
M, OUT, T = sys.argv[1], sys.argv[2], float(sys.argv[3])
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
chain = ("aresample=48000:filter_size=64,highpass=f=80,equalizer=f=190:t=q:w=0.9:g=2.5,equalizer=f=420:t=q:w=1.2:g=-1.5,"
         "equalizer=f=3800:t=q:w=1.1:g=3,deesser=i=0.35,acompressor=threshold=-22dB:ratio=3:attack=8:release=140:makeup=2.5,"
         "aexciter=amount=1.5:drive=6:freq=6500:blend=0")
v = load(nar, 0, T, 1, chain)[:n, 0]
v = np.pad(v, (0, n - len(v)))
# 2) 小房间：0.3 秒的合成冲激响应，左右各自独立（顺带给出一点立体感），湿声很轻
rng = np.random.default_rng(7)
L = int(.3 * SR); env = np.exp(-np.arange(L) / (SR * .06))
irs = [np.convolve(rng.standard_normal(L) * env, np.ones(8) / 8, "same") for _ in range(2)]
wet = np.stack([np.convolve(v, ir / np.sqrt((ir ** 2).sum()), "full")[:n] for ir in irs], 1)
voice = np.stack([v, v], 1) + wet * 10 ** (-21 / 20)
# 3) 原音效，位置和音量照 v5 路线
sfx = np.zeros((n, 2))
for s in r["sfx"]:
    if s["at"] >= T: continue
    a = load(f"{M}/{s['src']}", ch=2)[:, :] * s["volume"]
    i = int(s["at"] * SR); j = min(n, i + len(a)); sfx[i:j] += a[: j - i]
# 4) 房间底噪：粉红噪声，低通，很轻
w = rng.standard_normal((n, 2)); f = np.fft.rfftfreq(n, 1 / SR); W = np.fft.rfft(w, axis=0)
W *= (1 / np.sqrt(np.maximum(f, 20)))[:, None] * (1 / (1 + (f / 3000) ** 2))[:, None]
tone = np.fft.irfft(W, n, axis=0); tone *= 10 ** (-54 / 20) / np.sqrt((tone ** 2).mean())
mix = voice + sfx + tone
save(mix, f"{OUT}/pre.wav")
# 5) 母带：两遍 loudnorm 到 -14 LUFS、真峰值 -1
m = subprocess.run(["ffmpeg", "-hide_banner", "-i", f"{OUT}/pre.wav", "-af", "loudnorm=I=-14:TP=-1:LRA=9:print_format=json", "-f", "null", "-"],
                   capture_output=True, text=True).stderr
k0 = m.rindex("{"); j = json.loads(m[k0:m.index("}", k0) + 1])
af = (f"loudnorm=I=-14:TP=-1:LRA=9:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:"
      f"measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{OUT}/pre.wav", "-af", af + ",aresample=48000", f"{OUT}/after.wav"], check=True)
print("ok")
