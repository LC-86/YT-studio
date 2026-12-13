# 第十一期成片音轨（复制自第七期 scripts/mix.py，仅加 main 保护与前缀）：人声第 3 版处理链 + 路线里的音效 + 母带 −14 LUFS、真峰值 ≤ −1 dBTP（频道档案「人声处理」）。
# 处理链参数同第一期 sound/mix.py 的 CHAIN；做法同第二期 sound/mix.py：人声（旁白整轨 + 结束语）过处理链，
# 音效按 route.json 的音量摆放、再乘上处理链让人声响了的量（保持音效和人声的相对电平），最后整段母带。
# 摆放规则照搬底座 Stage.tsx：时刻按 60fps 取整到帧，旁白片段按 from 裁头、到 end 收住并在最后 3 帧淡出。
# 用法：python3 -I scripts/mix.py <data-final 目录> <渲出的.mp4> <成片.mp4> [--raw]
#   画面流从渲出的视频直接复制，音频 AAC 320k、48 kHz 立体声。--raw 不过处理链也不母带（只用来核对摆放和渲染出的音轨一致）。
# 需要 RAYCHUI_MEDIA_ROOT；临时文件放 RAYCHUI_TMP（默认 /Volumes/MySSD/80-Runtime/tmp）。
import argparse, json, os, subprocess, sys, tempfile
from pathlib import Path

import numpy as np

SR, FPS, FADE = 48000, 60, 3
CHAIN = ("aresample=48000:filter_size=64,highpass=f=40,equalizer=f=70:t=o:w=1.2:g=9,equalizer=f=500:t=o:w=1:g=-4,"
         "equalizer=f=2000:t=o:w=1:g=3.5,highshelf=f=4500:g=-4,equalizer=f=11000:t=o:w=1:g=-8,deesser=i=0.15,"
         "acompressor=threshold=-24dB:ratio=2:attack=15:release=200:makeup=2")  # 第 3 版，同第一期 sound/mix.py
KW = "highshelf=f=1681:g=4:t=q:w=0.707,highpass=f=38:t=q:w=0.5"  # 近似 BS.1770 的 K 加权
TARGET, TP_MAX, LIMIT = -14.0, -1.2, -1.5  # 本期验收要求真峰值 ≤ −1.2 dBTP，限幅留 0.3 dB 余量


def load(path, af=None, ch=1):
    cmd = ["ffmpeg", "-v", "error", "-i", str(path)] + (["-af", af] if af else []) + ["-ac", str(ch), "-ar", str(SR), "-f", "f32le", "-"]
    a = np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32)
    return a.reshape(-1, ch) if ch > 1 else a.copy()


def fr(t):  # 秒 → 取整到帧的采样点
    return int(round(t * FPS)) * SR // FPS


def voice(media, audio, dur, af):
    n = int(round(dur * SR)); v = np.zeros(n, np.float32); cache = {}
    for a in audio:
        if a["src"] not in cache:
            pre = a["src"].endswith(('voice-master.wav','paced.wav'))  # 本期整轨已过处理链和母带（voice_master.py），不重复处理
            cache[a["src"]] = load(media / a["src"], None if pre else af)  # 整个文件过处理链，再裁片段（压缩器不在片段边界重启）
        x = cache[a["src"]][fr(a.get("from", 0)):] * a.get("volume", 1)
        i = fr(a.get("at", 0))
        j = min(n, i + len(x), fr(a["end"]) if a.get("end") is not None else n)
        seg = x[: j - i].copy()
        if a.get("end") is not None:
            k = min(len(seg), FADE * SR // FPS)
            if k: seg[len(seg) - k:] *= np.linspace(1, 0, k, endpoint=False, dtype=np.float32)
        v[i:j] += seg
    return v


def kweight(m):
    cmd = ["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-af", KW, "-f", "f32le", "-"]
    return np.frombuffer(subprocess.run(cmd, input=m.astype(np.float32).tobytes(), capture_output=True, check=True).stdout, np.float32)


def speech_db(v):
    """说话时的人声电平（K 加权）：50 ms 窗 RMS，取比最响处低 30 dB 以内的窗做能量平均（同第二期 soundlib）"""
    w = int(.05 * SR); n = len(v) // w
    v = kweight(v)
    r = np.sqrt((v[: n * w].reshape(n, w) ** 2).mean(1) + 1e-12); db = 20 * np.log10(r)
    keep = db > db.max() - 30
    return float(10 * np.log10((r[keep] ** 2).mean()))


def measure(path):
    m = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    tail = m[m.rindex("Summary:"):]
    return float(tail.split("I:")[1].split("LUFS")[0]), float(tail.split("Peak:")[1].split("dBFS")[0]), tail.strip()


def master(pre, out):
    """整段固定增益到 −14 LUFS，4 倍采样率限幅，真峰值 ≤ −1 dBTP（同第二期 soundlib.master）"""
    I0, _, _ = measure(pre); gain = TARGET - I0
    for _ in range(4):
        af = (f"volume={gain:.3f}dB,aresample=192000,alimiter=limit={10 ** (LIMIT / 20):.4f}:attack=1:release=50:level=false:latency=1,"
              f"aresample=48000")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(pre), "-af", af, "-c:a", "pcm_s24le", str(out)], check=True)
        I, tp, _ = measure(out)
        if abs(I - TARGET) <= 0.05 and tp <= TP_MAX: break
        gain += TARGET - I
    return gain


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data"); ap.add_argument("video"); ap.add_argument("out"); ap.add_argument("--raw", action="store_true")
    a = ap.parse_args()
    src, out = Path(a.video), Path(a.out)
    if src.resolve() == out.resolve(): sys.exit("输入和输出不能是同一个文件")
    media = Path(os.environ["RAYCHUI_MEDIA_ROOT"])
    route = json.loads((Path(a.data) / "route.json").read_text())
    dur = route["duration"]; n = int(round(dur * SR))
    tmp_root = Path(os.environ.get("RAYCHUI_TMP", "/Volumes/MySSD/80-Runtime/tmp"))
    if not tmp_root.parent.exists(): sys.exit(f"临时目录所在的盘没挂载：{tmp_root}")
    tmp_root.mkdir(parents=True, exist_ok=True)
    raw = voice(media, route["audio"], dur, None)
    if a.raw:
        v, lift = raw, 0.0
    else:
        v = voice(media, route["audio"], dur, CHAIN)
        lift = speech_db(v) - speech_db(raw)
    mix = np.stack([v, v], 1)
    for s in route["sfx"]:
        x = load(media / s["src"], ch=2) * s["volume"] * 10 ** (lift / 20)
        i = fr(s["at"]); j = min(n, i + len(x)); mix[i:j] += x[: j - i]
    with tempfile.TemporaryDirectory(dir=tmp_root, prefix="ep11-mix-") as td:
        pre, wav = Path(td) / "pre.wav", Path(td) / "master.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a", "pcm_f32le", str(pre)],
                       input=mix.astype(np.float32).tobytes(), check=True)
        gain = 0.0
        if a.raw: wav = pre
        else: gain = master(pre, wav)
        if out.suffix==".wav":
            I,tp,_=measure(wav)
            print("WAV",I,tp,"gain",gain)
            assert abs(I-TARGET)<=.1 and tp<=TP_MAX
            wav.replace(out)
            return
        part = out.with_name(out.stem + ".part.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-i", str(wav), "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
                        "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart", "-shortest", str(part)], check=True)
    I, tp, summary = measure(part)
    ok = a.raw or (abs(I - TARGET) <= 0.5 and tp <= TP_MAX)
    print(json.dumps(dict(chain=not a.raw, chain_lift_db=round(lift, 2), master_gain_db=round(gain, 2), I=I, true_peak=tp, ok=ok), ensure_ascii=False))
    print(summary.split("[out#")[0].rstrip())
    if not ok:
        part.unlink(); sys.exit(f"母带不合格：{I} LUFS，真峰值 {tp} dBTP（要 {TARGET}±0.5、≤ {TP_MAX}）")
    part.replace(out); print(f"写出 {out}")


if __name__ == "__main__":
    main()
