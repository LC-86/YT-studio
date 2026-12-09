# 第 08 期成片音轨（拷自第三期，第三期拷自第二期 sound/mix.py；soundlib.voices 补了 route.audio 的 from）：人声第 3 版处理链 + 路线里的音效（route.json 的 sfx，音量相对原声，按处理链让人声响的量一起抬）+ 母带 −14 LUFS、真峰值 −1 dBTP。
# 音效由快轨生成器和 scripts/post_route.py 写进路线，结束语按钮音效由 npm run outro 接入。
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


def frames(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries", "stream=nb_read_packets",
                        "-of", "csv=p=0", path], capture_output=True, text=True, check=True)
    return int(r.stdout.strip())


if args.video:
    # 不用 -shortest：音轨按 route.duration 算（877.795 秒），比按 60 fps 取整的画面（52,668 帧、877.800 秒）短几毫秒，
    # 加了它 ffmpeg 会把画面截到音轨长度，v1 成片因此少了尾部 4 帧（成片检查记录 v1 退回项 1）
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", args.video, "-i", str(out), "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "320k", "-movflags", "+faststart", args.film], check=True)
    nv, nf = frames(args.video), frames(args.film)
    print(f"画面帧数：渲出 {nv}，成片 {nf}，路线 {int(round(DUR * 60))}")
    if nf != nv:
        raise SystemExit(f"封装后成片少了画面帧：渲出 {nv} 帧，成片 {nf} 帧")
    print("成片：", args.film)
