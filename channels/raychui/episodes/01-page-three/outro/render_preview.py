# 结束语表演预览渲染（2026-12-05）：小炸引擎逐帧实渲，叠在虚化全景上，输出带声音的 1280x720 预览。
# 用法：cd channels/raychui/zig && DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib PYTHONPATH=. uv run --project . --locked python -B ../episodes/01-page-three/outro/render_preview.py <表演 json> <全景 png> <结束语 wav> <输出 mp4>
# 只用于给主编看效果；正片合成仍走成片流程。
import sys, json, subprocess
from PIL import Image, ImageFilter
from zigkit import library, track, draw
perf, bgpng, audio, out = sys.argv[1:5]
P = json.load(open(perf)); FPS = 30
doc = dict(end=P["end"], actions=[{k: a[k] for k in ("at", "action", "facing")} for a in P["actions"]])
res = track.resolve(doc, library.record_all)
R = 1.1
bg = Image.open(bgpng).convert("RGB").resize((1920, 1080), Image.LANCZOS).filter(ImageFilter.GaussianBlur(7))
bg.save(out.replace(".mp4", "-bg.jpg"), quality=88)
ax, ay = draw.sprite_anchor(R)
im0 = draw.render_large(res.states[0], R); bb = im0.getbbox()
k = 594 / (bb[3] - bb[1])                       # 小炸站着时高 594 画面像素（主编定的大小）
X = 1382 - ((bb[0] + bb[2]) / 2 - ax) * k       # 脚底点在画面的位置：身体中线 x=1382，脚底 y=886
Y = 886 - (bb[3] - ay) * k
n = round(P["end"] * FPS)
ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1920x1080", "-r", str(FPS), "-i", "-",
                       "-i", audio, "-vf", "scale=1280:720", "-c:v", "libx264", "-crf", "22", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "96k",
                       "-shortest", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
for i in range(n):
    s = res.states[min(i, len(res.states) - 1)]
    im = draw.render_large(s, R)
    im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    fr = bg.copy(); fr.paste(im, (round(X - ax * k), round(Y - ay * k)), im)
    ff.stdin.write(fr.tobytes())
    if i % 60 == 0: print("frame", i, flush=True)
ff.stdin.close(); ff.wait(); print("done", out)
