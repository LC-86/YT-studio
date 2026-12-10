# 第七期成片母带：把渲出的视频里的混音（旁白 + 音效 + 结束语）整段固定增益到 −14 LUFS，
# 4 倍采样率限幅，真峰值 ≤ −1 dBTP（频道档案「人声处理」，算法同第二期 sound/soundlib.py 的 master），
# 再和原画面流（直接复制，不重渲）封装成成片，音频 AAC 320k、48 kHz 立体声。
# 用法：python3 -I scripts/master.py <渲出的.mp4> <成片.mp4>
# 渲染请用 scripts/render_film.sh，它渲完会自动调用本脚本。临时文件放 RAYCHUI_TMP（默认 /Volumes/MySSD/80-Runtime/tmp）。
import json, os, subprocess, sys, tempfile
from pathlib import Path

TARGET, TP_MAX = -14.0, -1.0


def measure(path):
    m = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    tail = m[m.rindex("Summary:"):]
    return float(tail.split("I:")[1].split("LUFS")[0]), float(tail.split("Peak:")[1].split("dBFS")[0]), tail.strip()


def main():
    if len(sys.argv) != 3:
        sys.exit("用法：python3 -I scripts/master.py <渲出的.mp4> <成片.mp4>")
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    if src.resolve() == out.resolve():
        sys.exit("输入和输出不能是同一个文件")
    tmp_root = Path(os.environ.get("RAYCHUI_TMP", "/Volumes/MySSD/80-Runtime/tmp"))
    if not tmp_root.parent.exists():
        sys.exit(f"临时目录所在的盘没挂载：{tmp_root}")
    tmp_root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=tmp_root, prefix="ep07-master-") as td:
        pre, wav = Path(td) / "pre.wav", Path(td) / "master.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-vn", "-c:a", "pcm_f32le", str(pre)], check=True)
        I0, tp0, _ = measure(pre)
        gain = TARGET - I0
        for _ in range(4):
            af = (f"volume={gain:.3f}dB,aresample=192000,alimiter=limit={10 ** (-1.2 / 20):.4f}:attack=1:release=50:level=false:latency=1,"
                  f"aresample=48000")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(pre), "-af", af, "-c:a", "pcm_s24le", str(wav)], check=True)
            I, tp, _ = measure(wav)
            if abs(I - TARGET) <= 0.05 and tp <= TP_MAX:
                break
            gain += TARGET - I
        part = out.with_name(out.stem + ".part.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-i", str(wav), "-map", "0:v:0", "-map", "1:a:0",
                        "-c:v", "copy", "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart", str(part)], check=True)
    I, tp, summary = measure(part)
    ok = abs(I - TARGET) <= 0.5 and tp <= TP_MAX
    print(json.dumps(dict(before=dict(I=I0, true_peak=tp0), gain_db=round(gain, 2), after=dict(I=I, true_peak=tp), ok=ok), ensure_ascii=False))
    print(summary)
    if not ok:
        part.unlink()
        sys.exit(f"母带不合格：{I} LUFS，真峰值 {tp} dBTP（要 {TARGET}±0.5、≤ {TP_MAX}）")
    part.replace(out)
    print(f"写出 {out}")


main()
