"""第二期样片 P18–P22 的音轨：原配音这一段（人声第 3 版处理链）+ 路线里的新音效，整段母带 −14 LUFS、真峰值 ≤ −1 dBTP。
做法照本期 sound/mix.py（函数都来自 sound/soundlib.py）：处理链作用在整轨上再截这一段，音效音量相对原声、按处理链让人声响的量一起抬。

    cd channels/raychui/episodes/02-impeccable/sample-p18-p22
    RAYCHUI_MEDIA_ROOT=… uv run --quiet --with numpy python -I scripts/mix.py data/route.json <输出.wav> --from 231.0 --to 294.8 \
        [--head 0-3.45] [--video 渲出的.mp4 --film 样片.mp4]
--head（v4 起）：先接全片另一段（开头），两段各自两头 10 毫秒淡入淡出后首尾相接，再整体做母带。--video 要是同样先接好的画面
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "sound"))
import soundlib as S  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("route")
ap.add_argument("out")
ap.add_argument("--from", dest="start", type=float, required=True)
ap.add_argument("--to", dest="stop", type=float, required=True)
ap.add_argument("--head", action="append", default=[], help="接在前面的全片时间段，如 0-3.45，可写多次")
ap.add_argument("--video")
ap.add_argument("--film")
args = ap.parse_args()
M = Path(os.environ["RAYCHUI_MEDIA_ROOT"])
route = json.loads(Path(args.route).read_text())
DUR = route["duration"]
raw = S.cached_voice(M, route["audio"], DUR, False)
v3 = S.cached_voice(M, route["audio"], DUR, True)
ref = S.speech_db(v3)  # 说话电平按整期算，和本期音效方案一致
lift = ref - S.speech_db(raw)
# 两头各 10 毫秒淡入淡出，截在句间不出咔声
f = int(0.01 * S.SR)
ramp = np.linspace(0, 1, f, dtype=np.float32)[:, None]
rel = []


def segment(start, stop):
    i0, i1 = int(round(start * S.SR)), int(round(stop * S.SR))
    n = i1 - i0
    sfx = np.zeros((n, 2), np.float32)
    for s in route["sfx"]:
        if not start <= s["at"] < stop:
            continue
        x = S.load(M / s["src"], ch=2) * s["volume"] * 10 ** (lift / 20)
        rel.append({"src": s["src"], "at": s["at"], "rel_db": round(float(S.peak_db(x) - ref), 1)})
        i = int(round(s["at"] * S.SR)) - i0
        j = min(n, i + len(x))
        sfx[i:j] += x[: j - i]
    voice = v3[i0:i1]
    m = np.stack([voice, voice], 1) + sfx
    m[:f] *= ramp
    m[-f:] *= ramp[::-1]
    return m


spans = [tuple(float(v) for v in h.split("-")) for h in args.head] + [(args.start, args.stop)]
mix = np.concatenate([segment(a, b) for a, b in spans])
N = len(mix)
out = Path(args.out)
pre = out.with_suffix(".pre.wav")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(S.SR), "-ac", "2", "-i", "-", "-c:a", "pcm_f32le", str(pre)],
               input=mix.astype(np.float32).tobytes(), check=True)
gain, I, tp = S.master(pre, out)
pre.unlink()
print(json.dumps(dict(seconds=round(N / S.SR, 3), master_gain_db=round(gain, 2), I=I, true_peak=tp, voice_speech_dbfs=round(float(ref), 2),
                      chain_lift_db=round(float(lift), 2), sfx=rel), ensure_ascii=False))


def frames(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries", "stream=nb_read_packets",
                        "-of", "csv=p=0", path], capture_output=True, text=True, check=True)
    return int(r.stdout.strip())


if args.video:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", args.video, "-i", str(out), "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "320k", "-movflags", "+faststart", args.film], check=True)
    nv, nf = frames(args.video), frames(args.film)
    print(f"画面帧数：渲出 {nv}，样片 {nf}")
    if nf != nv:
        raise SystemExit(f"封装后少了画面帧：渲出 {nv} 帧，样片 {nf} 帧")
    print("样片：", args.film)
