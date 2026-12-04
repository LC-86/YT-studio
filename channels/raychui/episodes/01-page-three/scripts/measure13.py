"""#13 按章量墨量（口径同《整片制作记录》0.3：每 0.5 秒一帧，去掉下方字幕带，灰度 <200 或彩色明显的像素占比，取中位数）。

用法：python3 measure13.py <mp4> [--start 秒（成片第一帧在全片里的时刻，默认 0）] [--chapters 名=起-止,...]
不给 --chapters 时按全片的章节表（开头、C … L）。只用 ffmpeg 和标准库。
"""

import statistics
import subprocess
import sys

CH = [("开头", 0, 71.95), ("C", 71.95, 151.308), ("D", 151.308, 203.605), ("E", 203.605, 267.0), ("F", 267.0, 326.9), ("G", 326.9, 370.75),
      ("H", 370.75, 436.4), ("I", 436.4, 496.6), ("J", 496.6, 550.9), ("K", 550.9, 587.5), ("L", 587.5, 630.0)]
W_, H_ = 192, 108
KEEP = int(H_ * 0.8)          # 720 高里 576 以下是字幕带


def ink_series(mp4, fps=2):
    cmd = ["ffmpeg", "-loglevel", "error", "-i", mp4, "-vf", f"fps={fps},scale={W_}:{H_}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    n = W_ * H_ * 3
    out = []
    for i in range(len(raw) // n):
        fr = raw[i * n: i * n + W_ * KEEP * 3]
        ink = 0
        for j in range(0, len(fr), 3):
            r, g, b = fr[j], fr[j + 1], fr[j + 2]
            if (r * 299 + g * 587 + b * 114) < 200000 or max(r, g, b) - min(r, g, b) > 40:
                ink += 1
        out.append(((i + 0.5) / fps, ink / (W_ * KEEP)))
    return out


def main():
    mp4 = sys.argv[1]
    start = 0.0
    chapters = CH
    args = sys.argv[2:]
    for k, a in enumerate(args):
        if a == "--start":
            start = float(args[k + 1])
        if a == "--chapters":
            chapters = []
            for item in args[k + 1].split(","):
                name, rng = item.split("=")
                a0, a1 = rng.split("-")
                chapters.append((name, float(a0), float(a1)))
    ser = [(start + t, v) for t, v in ink_series(mp4)]
    allv = []
    for name, a, b in chapters:
        vs = [v for t, v in ser if a <= t < b]
        if vs:
            allv += vs
            print(f"{name}\t{a:.1f}–{b:.1f}\t墨量中位 {statistics.median(vs) * 100:.1f}%\t（{len(vs)} 帧）")
    if allv:
        print(f"合计\t\t墨量中位 {statistics.median(allv) * 100:.1f}%")


if __name__ == "__main__":
    main()
