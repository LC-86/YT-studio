"""分段自查（#13 v6 起；v5 用的是同样做法的一次性脚本）：只渲 [t0, t1] 这一段的成片、无字幕片、无站点内容片，按 checkkit 同一套算法查
规则 1（画面突变；前景小炸在场时扣掉他）和规则 7（字幕胶带压站点内容；结束语前景小炸出场后豁免压内容，照查对不上）。

    cd channels/raychui
    PYTHONPATH=checks uv run --project checks --locked --quiet python -B episodes/01-page-three/scripts/segcheck16.py <数据目录> <t0> <t1> <输出目录>

需要 RAYCHUI_MEDIA_ROOT；输出目录里留三支分段片（成片、无字幕、无站点内容）和 segcheck.md。
"""
import json, os, subprocess, sys
from pathlib import Path
from checkkit import video as V
from checkkit.episode import FPS, Episode
from checkkit.film import cover_runs

data, t0, t1, out = Path(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3]), Path(sys.argv[4])
out.mkdir(parents=True, exist_ok=True)
ep = Episode.load(data)
f0, f1 = ep.frame(t0), min(ep.n_frames - 1, ep.frame(t1))
assets = V.media_root()
stage = Path(__file__).resolve().parents[3] / "stage"


def render(docs, name):
    mp4 = out / f"{name}.mp4"
    if mp4.exists():
        return mp4
    d = out / f"{name}-data"
    d.mkdir(exist_ok=True)
    for f, doc in docs.items():
        (d / f).write_text(json.dumps(doc, ensure_ascii=False))
    r = subprocess.run(["npm", "run", "--silent", "render", "--", "--data", str(d), "--assets", str(assets), "--out", str(mp4),
                        "--frames", f"{f0}-{f1}"], cwd=stage, capture_output=True, text=True)
    if r.returncode or not mp4.exists():
        sys.exit(f"渲染失败 {name}\n{r.stdout[-1500:]}\n{r.stderr[-1500:]}")
    return mp4


raw = {f: json.loads((data / f).read_text()) for f in ("layout.json", "route.json", "words.json")}
film = render(raw, "film")
clean_docs, bare_docs = V.caption_free_variants(data)
clean, bare = render(clean_docs, "clean"), render(bare_docs, "bare")

report = [f"# 分段自查 {t0:g}–{t1:g} 秒（帧 {f0}–{f1}）", ""]
keep = None
if ep.front_start is not None and ep.front_box is not None and ep.front_start < t1:
    keep = (max(0, ep.frame(ep.front_start) - 1 - f0), V.keep_mask(ep.front_box, ep.frame_w, ep.frame_h))
cuts = V.find_cuts(film, keep)
report.append(f"规则 1（画面突变）：{'通过' if not cuts else '不通过'}，{f1 - f0 + 1} 帧" + ("" if keep is None else f"，前景小炸 {ep.front_start:g} 秒起扣掉"))
for t, ratio, diff in cuts:
    report.append(f"  - {t0 + t:.2f} 秒 帧差是前后的 {ratio:.1f} 倍")
active_all = [any(s["start"] <= i / FPS < s["end"] for s in ep.words["sentences"]) for i in range(ep.n_frames)]
frames = V.caption_coverage(film, clean, bare, active_all[f0:f1 + 1], ep.frame_w, ep.frame_h)
fs = None if ep.front_start is None else ep.front_start - f0 / FPS
runs = cover_runs(frames, fs)
mis = [f.frame for f in frames if f.mismatch]
report.append(f"规则 7（胶带压内容）：{'通过' if not runs else '不通过'}；有字幕 {len(frames)} 帧，认出胶带 {sum(1 for f in frames if f.tape)} 帧，"
              f"对不上 {len(mis)} 帧" + ("" if fs is None or ep.front_start >= t1 else f"；结束语前景小炸 {ep.front_start:g} 秒起豁免压内容"))
for run, worst in runs:
    report.append(f"  - {t0 + run[0] / FPS:.2f}–{t0 + run[-1] / FPS:.2f} 最多占胶带 {worst.share:.1%}")
mx = max((f for f in frames if fs is None or f.frame / FPS < fs), key=lambda f: f.share, default=None)
if mx:
    report.append(f"  胶带下站点内容最多 {mx.share:.2%}（{t0 + mx.frame / FPS:.2f} 秒），门槛 0.5%")
(out / "segcheck.md").write_text("\n".join(report) + "\n")
print("\n".join(report))
