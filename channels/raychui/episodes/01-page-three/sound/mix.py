# v6 声音合成（#13，2026-12-06）：人声第 3 版处理链（同 step1_preview.py，主编已通过）+ 音效 + 母带 −14 LUFS、真峰值 −1 dBTP。
# 音效两种：new = sfx_plan.json（新方案，电平按“比人声低多少 dB”定）；old = route.json 里原来的音效（v6 数据，音量照旧，
#   和人声的相对关系保持 v5 的样子：人声经过处理链后变响多少，旧音效跟着加多少）。
# 用法：cd channels/raychui/zig && uv run --project . --locked python -B ../episodes/01-page-three/sound/mix.py \
#         $RAYCHUI_MEDIA_ROOT <route.json> new|old <输出.wav> [片段 0-30,57-87,607-636.935]
#   设 WRITE_ROUTE=1（只对 new）：把新方案的音效写回 route.json 的 sfx。
#   不给片段时出整片；给了就把各段按顺序接起来，段间 0.8 秒静音、两端各 30 ms 淡入淡出（试听用）。
import sys, json, subprocess, os, hashlib
import numpy as np
from pathlib import Path
M, ROUTE, MODE, OUT = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4])
SEGS = [tuple(map(float, s.split("-"))) for s in sys.argv[5].split(",")] if len(sys.argv) > 5 else None
SR = 48000
HERE = Path(__file__).parent
CACHE = Path(os.environ.get("YT13_SOUND_CACHE", "/Volumes/MySSD/80-Runtime/tmp/yt13-sound"))
CHAIN = ("aresample=48000:filter_size=64,highpass=f=40,equalizer=f=70:t=o:w=1.2:g=9,equalizer=f=500:t=o:w=1:g=-4,"
         "equalizer=f=2000:t=o:w=1:g=3.5,highshelf=f=4500:g=-4,equalizer=f=11000:t=o:w=1:g=-8,deesser=i=0.15,"
         "acompressor=threshold=-24dB:ratio=2:attack=15:release=200:makeup=2")  # 第 3 版，同 step1_preview.py

route = json.loads(ROUTE.read_text())
DUR = route["duration"]
N = int(round(DUR * SR))


def load(path, af=None, ch=1):
    cmd = ["ffmpeg", "-v", "error", "-i", str(path)] + (["-af", af] if af else []) + ["-ac", str(ch), "-ar", str(SR), "-f", "f32le", "-"]
    a = np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32)
    return a.reshape(-1, ch) if ch > 1 else a.copy()


def voices(af):
    """整片人声（旁白整轨 + 结束语录音），按 route.audio 摆到时间轴上。af=None 时是原声"""
    v = np.zeros(N, np.float32)
    for a in route["audio"]:
        x = load(M / a["src"], af) * a.get("volume", 1)
        i = int(round(a.get("at", 0) * SR)); j = min(N, i + len(x))
        if a.get("end") is not None: j = min(j, int(round(a["end"] * SR)))
        v[i:j] += x[: j - i]
    return v


def cached(tag, make):
    key = hashlib.sha1(json.dumps([route["audio"], CHAIN if tag == "v3" else "", DUR]).encode()).hexdigest()[:10]
    p = CACHE / f"voice-{tag}-{key}.f32"
    if p.exists(): return np.fromfile(p, np.float32)
    CACHE.mkdir(parents=True, exist_ok=True); v = make(); v.astype(np.float32).tofile(p); return v


KW = "highshelf=f=1681:g=4:t=q:w=0.707,highpass=f=38:t=q:w=0.5"  # 近似 BS.1770 的 K 加权（响度标准用的听感加权）


def kweight(x):
    """K 加权后的单声道信号：电平按听感比，低频 thump 不会被高估、高频纸声不会被低估"""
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


raw = cached("raw", lambda: voices(None))
v3 = cached("v3", lambda: voices(CHAIN))
ref = speech_db(v3)
lift = ref - speech_db(raw)  # 处理链让人声响了多少 dB

sfx = np.zeros((N, 2), np.float32)
report = []
if MODE == "new":
    plan = json.loads(Path(os.environ.get("SFX_PLAN") or HERE / "sfx_plan.json").read_text())["sfx"]  # SFX_PLAN：试听候选用别的方案文件
    route_sfx = []
    for s in plan:
        x = load(M / s["src"], ch=2)
        g = 10 ** ((ref + s["rel_db"] - peak_db(x)) / 20)
        # 写回 route.json 用的音量：相对原声（底座里人声不过处理链），扣掉处理链让人声响的那部分
        route_sfx.append(dict(src=s["src"], at=s["at"], volume=round(float(g / 10 ** (lift / 20)), 4)))
        report.append((s["at"], s["src"].split("/")[-1], round(float(peak_db(x * g) - ref), 1)))
        i = int(round(s["at"] * SR)); j = min(N, i + len(x)); sfx[i:j] += x[: j - i] * g
else:
    for s in route["sfx"]:
        x = load(M / s["src"], ch=2) * s["volume"] * 10 ** (lift / 20)
        report.append((s["at"], s["src"].split("/")[-1], round(float(peak_db(x) - ref), 1)))
        i = int(round(s["at"] * SR)); j = min(N, i + len(x)); sfx[i:j] += x[: j - i]

if MODE == "new" and os.environ.get("WRITE_ROUTE"):
    # 把新方案写进 route.json 的 sfx（取代原来的音效），数据和成片音轨一致
    route["sfx"] = route_sfx
    ROUTE.write_text(json.dumps(route, ensure_ascii=False, indent=1) + "\n")
    print(f"已把 {len(route_sfx)} 条音效写进 {ROUTE}")

mix = np.stack([v3, v3], 1) + sfx
if SEGS:
    gap = np.zeros((int(.8 * SR), 2), np.float32); parts = []
    for a, b in SEGS:
        seg = mix[int(a * SR): int(min(b, DUR) * SR)].copy(); f = int(.03 * SR)
        seg[:f] *= np.linspace(0, 1, f)[:, None]; seg[-f:] *= np.linspace(1, 0, f)[:, None]
        parts += [seg, gap]
    mix = np.concatenate(parts[:-1])

pre = OUT.with_suffix(".pre.wav")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a", "pcm_f32le", str(pre)],
               input=mix.astype(np.float32).tobytes(), check=True)
# 母带：整段固定增益到 −14 LUFS（不做动态响度处理，片头和正文同一增益），只在超过真峰值 −1 dBTP 的少数峰上限幅。
# 限幅在 4 倍采样率下做（近似真峰值），留 0.2 dB 余量，latency=1 补偿限幅器 1 毫秒的前瞻延迟（音画同步）；限幅会让整体略轻一点，所以按实测补增益再做一遍，最多 3 遍。
# （原来用两遍 loudnorm 的 linear=true，但峰值放不下时 loudnorm 会自动退回动态模式，检查人 A 测到片头 8 秒偏轻约 1.2 dB。）
def measure(path, af=""):
    m = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(path), "-af", (af + "," if af else "") + "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    tail = m[m.rindex("Summary:"):]
    I = float(tail.split("I:")[1].split("LUFS")[0]); tp = float(tail.split("Peak:")[1].split("dBFS")[0])
    return I, tp


I0, _ = measure(pre)
gain = -14 - I0
for _ in range(3):
    af = (f"volume={gain:.3f}dB,aresample=192000,alimiter=limit={10 ** (-1.2 / 20):.4f}:attack=1:release=50:level=false:latency=1,"
          f"aresample=48000")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(pre), "-af", af, "-c:a", "pcm_s24le", str(OUT)], check=True)
    I, tp = measure(OUT)
    if abs(I + 14) <= 0.05 and tp <= -1.0: break
    gain += -14 - I
print(json.dumps(dict(master_gain_db=round(gain, 2), I=I, true_peak=tp)))
pre.unlink()
rel = [r[2] for r in report if not SEGS or any(a <= r[0] < b for a, b in SEGS)]
print(json.dumps(dict(mode=MODE, voice_speech_dbfs=round(float(ref), 1), chain_lift_db=round(float(lift), 1), sfx=len(rel),
                      sfx_rel_db=dict(min=min(rel), max=max(rel), median=float(np.median(rel))) if rel else None), ensure_ascii=False))
if os.environ.get("REPORT"):
    for r in report: print(*r, sep="\t")
