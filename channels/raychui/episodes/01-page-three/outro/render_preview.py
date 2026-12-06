# 结束语表演预览渲染（2026-12-05）：小炸引擎逐帧实渲，叠在虚化全景上，输出带声音的 1280x720 预览。
# 用法：cd channels/raychui/zig && DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib PYTHONPATH=. uv run --project . --locked python -B ../episodes/01-page-three/outro/render_preview.py <表演 json> <全景 png> <结束语 wav> <输出 mp4> [按钮图目录 b3]
# 只用于给主编看效果；正片合成仍走成片流程。
# 给了按钮图目录时，按钮画在小炸下面一层（主编：手指要在最上层），按钮和小炸整体上移 80 像素（1080p）。
import sys, json, subprocess
from PIL import Image, ImageFilter
from zigkit import library, track, draw
perf, bgpng, audio, out = sys.argv[1:5]
BTN = sys.argv[5] if len(sys.argv) > 5 else None   # 按钮图目录（b3/），给了就把按钮画在小炸下面一层
LIFT = 80                                           # 主编：整体上移，顶部留白太多
P = json.load(open(perf)); FPS = 30
doc = dict(end=P["end"], actions=[{k: a[k] for k in ("at", "action", "facing")} for a in P["actions"]])
res = track.resolve(doc, library.record_all)
R = 1.1
bg = Image.open(bgpng).convert("RGB").resize((1920, 1080), Image.LANCZOS).filter(ImageFilter.GaussianBlur(7))
bg.save(out.replace(".mp4", "-bg.jpg"), quality=88)
ax, ay = draw.sprite_anchor(R)
im0 = draw.render_large(res.states[0], R); bb = im0.getbbox()
k = 594 / (bb[3] - bb[1])                       # 小炸站着时高 594 画面像素（主编定的大小）
X = 1382 - ((bb[0] + bb[2]) / 2 - ax) * k       # 脚底点在画面的位置：身体中线 x=1382，脚底 y=886-LIFT
Y = 886 - LIFT - (bb[3] - ay) * k
n = round(P["end"] * FPS)

# ---- 按钮层（与效果页原来的 CSS 排布一致：一行三个 + 订阅居中在下；图按 2 倍存，画面像素 = 图宽/2 × 1.2） ----
import math
WT = dict(like=2.04, share=2.62, save=3.18, sub=3.82)   # 结束语录音里说到各词的时刻
BT = []
if BTN:
    sc = 1.2 / 2
    ld = lambda f: (lambda im: im.resize((round(im.width * sc), round(im.height * sc)), Image.LANCZOS))(Image.open(f"{BTN}/{f}").convert("RGBA"))
    burst0 = Image.open(f"{BTN}/burst.png").convert("RGBA")
    row = [ld(f"v1-{key}-0.png") for key in ("like", "share", "save")]
    gap, vgap = 0.01 * 1920, 0.014 * 1920
    roww = sum(i.width for i in row) + 2 * gap
    left, top = 0.61 * 1920 - roww, 0.44 * 1080 - LIFT
    x = left
    for key, im in zip(("like", "share", "save"), row):
        BT.append(dict(key=key, x=x, y=top, off=im, on=ld(f"v1-{key}-1.png"), bw=.62, br=-.28, btop=-.55)); x += im.width + gap
    sub = ld("v1-sub-0.png")
    BT.append(dict(key="sub", x=left + (roww - sub.width) / 2, y=top + row[0].height + vgap, off=sub, on=ld("v1-sub-1.png"), bw=.40, br=-.14, btop=-.50))

def buttons(fr, t):
    for b in BT:
        u = t - WT[b["key"]]
        im = b["on"] if u >= 0 else b["off"]
        s = 1.0
        if 0 <= u < .45:  # 按一下：缩到 0.86 再弹回（略过冲）
            p = u / .45
            s = 1 - .14 * math.sin(math.pi * min(p / .7, 1)) if p < .7 else 1 + .03 * math.sin(math.pi * (p - .7) / .3)
        w, h = im.size
        if s != 1.0:
            im = im.resize((max(1, round(w * s)), max(1, round(h * s))), Image.LANCZOS)
        fr.paste(im, (round(b["x"] + (w - im.width) / 2), round(b["y"] + (h - im.height) / 2)), im)
        if 0 <= u < .5:  # 红色点击线，0.5 秒淡出
            bw = round(w * b["bw"]); bi = burst0.resize((bw, round(bw * burst0.height / burst0.width)), Image.LANCZOS)
            a = bi.getchannel("A").point(lambda v: round(v * (1 - u / .5))); bi.putalpha(a)
            fr.paste(bi, (round(b["x"] + w - b["br"] * w - bi.width), round(b["y"] + b["btop"] * h)), bi)

ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1920x1080", "-r", str(FPS), "-i", "-",
                       "-i", audio, "-vf", "scale=1280:720", "-c:v", "libx264", "-crf", "22", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "96k",
                       "-shortest", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
for i in range(n):
    s = res.states[min(i, len(res.states) - 1)]
    im = draw.render_large(s, R)
    im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    fr = bg.copy(); buttons(fr, i / FPS); fr.paste(im, (round(X - ax * k), round(Y - ay * k)), im)
    ff.stdin.write(fr.tobytes())
    if i % 60 == 0: print("frame", i, flush=True)
ff.stdin.close(); ff.wait(); print("done", out)
