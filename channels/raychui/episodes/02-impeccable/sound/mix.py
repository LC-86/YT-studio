# 第二期成片音轨：人声第 3 版处理链 + 路线里的音效（route.json 的 sfx，音量相对原声，按处理链让人声响的量一起抬）+ 母带 −14 LUFS、真峰值 −1 dBTP。
# 做法同第一期 sound/mix.py 的 old 模式；音效方案由 scripts/build08.py（scripts/sfx08.py）写进路线，sfx_plan.json 是它的说明。
# 用法（期目录下）：uv run --quiet --with numpy python -I sound/mix.py <data/route.json> <输出.wav> [--video 渲出的.mp4 --film 成片.mp4]
#   给 --video 时把音轨换进渲出的视频（画面流照抄，音频 AAC 320k）。需要 RAYCHUI_MEDIA_ROOT。
import argparse, json, os, subprocess, sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import soundlib as S

ap = argparse.ArgumentParser()
ap.add_argument("route"); ap.add_argument("out")
ap.add_argument("--video"); ap.add_argument("--film")
args = ap.parse_args()
M = Path(os.environ["RAYCHUI_MEDIA_ROOT"])
route = json.loads(Path(args.route).read_text())
DUR = route["duration"]; N = int(round(DUR * S.SR))
raw = S.cached_voice(M, route["audio"], DUR, False)
v3 = S.cached_voice(M, route["audio"], DUR, True)
ref = S.speech_db(v3); lift = ref - S.speech_db(raw)
sfx = np.zeros((N, 2), np.float32)
rel = []
for s in route["sfx"]:
    x = S.load(M / s["src"], ch=2) * s["volume"] * 10 ** (lift / 20)
    rel.append(round(float(S.peak_db(x) - ref), 1))
    i = int(round(s["at"] * S.SR)); j = min(N, i + len(x)); sfx[i:j] += x[: j - i]
mix = np.stack([v3, v3], 1) + sfx
out = Path(args.out)
pre = out.with_suffix(".pre.wav")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(S.SR), "-ac", "2", "-i", "-", "-c:a", "pcm_f32le", str(pre)],
               input=mix.astype(np.float32).tobytes(), check=True)
gain, I, tp = S.master(pre, out)
pre.unlink()
print(json.dumps(dict(master_gain_db=round(gain, 2), I=I, true_peak=tp, voice_speech_dbfs=round(float(ref), 1), chain_lift_db=round(float(lift), 1),
                      sfx=len(rel), sfx_rel_db=dict(min=min(rel), max=max(rel), median=float(np.median(rel))) if rel else None), ensure_ascii=False))
if args.video:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", args.video, "-i", str(out), "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "320k", "-movflags", "+faststart", "-shortest", args.film], check=True)
    print("成片：", args.film)
