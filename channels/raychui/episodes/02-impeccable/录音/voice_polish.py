# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "scipy"]
# ///
"""第二期旁白音质改进候选和本机对比试听页。全部是同一条录音（整期英文旁白.wav）的后期处理，不重新合成。

    uv run --script voice_polish.py            # 出整轨候选（$RAYCHUI_TMP/ep02-voice-polish/full-<id>.wav）和试听页
    uv run --script voice_polish.py --page     # 整轨候选已有时只重做试听页
    uv run --script voice_polish.py --tune     # 只量前 5 分钟各候选的频谱，调参数用

处理链（ffmpeg 滤镜，参数都写在下面，可逐条复现）：
- 修爆音 FIX：adeclick（自回归模型找出孤立尖刺并插值替换，主要削掉每个声门脉冲顶上的高频尖刺）→ 升到 48 kHz →
  4 个全通滤波器做相位旋转（不改频谱，只把尖峰摊开，峰值降约 1.4 dB，响度提升时限幅器少压）。
- 去闷 DEMUD：350 Hz 减 3 dB（合成比 RayChui 本人录音多出 1.2–1.5 dB 的 250–500 Hz“闷箱”，第一期第 3 版也是这个方向）、
  3.2 kHz 加 1 dB、90 Hz 加 2.5 dB（轻微加厚）、轻去齿音、1.5:1 柔压缩。参数按“倍频程曲线回到 RayChui 本人录音 ±2.5 dB 内”调定
  （--tune 可复核），刻意不往更亮里推：第一期第 1 版高频多了 6 dB，主编听出“电音、滋滋”。
- 空气感 AIR：把 6–11.5 kHz 搬到 12–17.5 kHz（同 HE-AAC 频带复制的思路，不做非线性失真），按 RayChui 本人录音 12 kHz 以上的走势放得很轻。
- 统一响度：音量 → 192 kHz 下限幅（真峰值 ≤ -1.5 dBTP）→ 回 48 kHz，按实测补增益，同第一期 sound/mix.py 的母带做法。

试听页：选题目录《音质对比试听.html》+ 同名文件夹里的 WAV（无损）。双击 HTML 打开即可。
"""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
from scipy import signal

HERE = Path(__file__).resolve().parent
SRC = HERE.parent
REPO = Path(os.environ.get("YT_STUDIO_REPO", "/Volumes/MySSD/10-Projects/apps/YT-studio/YT-studio"))
MEDIA = Path(os.environ.get("RAYCHUI_MEDIA_ROOT", str(REPO / "samples/raychui/channel-media")))
TMP = Path(os.environ.get("RAYCHUI_TMP", "/Volumes/MySSD/80-Runtime/tmp"))
if not TMP.parent.exists():
    sys.exit(f"临时目录所在的盘没挂载：{TMP}")
WORK = TMP / "ep02-voice-polish"
FULL = MEDIA / "episodes/02-impeccable/narration/full.wav"
PICKS = MEDIA / "episodes/02-impeccable/narration/picks.json"
EP1_FILM = MEDIA / "episodes/01-page-three/full-v8/01-page-three-full-p01-p42-v8.mp4"
EP1_RANGE = (40.10, 66.05)  # 第一期成片 v8 里 40.1–66.1 秒（P03 中段，这段前后都没有音效）
REF_VOICE = MEDIA / "voice/reference.mp3"  # RayChui 本人授权的参考录音（48 kHz），合成就是克隆它
PAGE = SRC / "音质对比试听.html"
PAGE_DIR = SRC / "音质对比试听"
SR = 48000
CEILING = -1.5  # 试听页真峰值上限（dBTP）

FIX = ("adeclick=w=55:o=75:a=2:t=2:b=2:m=a,aresample=48000:filter_size=64,"
       "allpass=f=120:t=q:w=0.707,allpass=f=120:t=q:w=0.707,allpass=f=500:t=q:w=0.707,allpass=f=500:t=q:w=0.707")
DEMUD = ("highpass=f=50:t=q:w=0.707,equalizer=f=90:t=q:w=0.9:g=2.5,equalizer=f=350:t=q:w=0.9:g=-3,"
         "equalizer=f=3200:t=q:w=1.0:g=1,deesser=i=0.15,"
         "acompressor=threshold=-24dB:ratio=1.5:attack=15:release=200:makeup=1")
# 频道现行处理链（频道档案「人声处理」第 3 版，同第一期 sound/mix.py 的 CHAIN），作参照
CHAIN_V3 = ("aresample=48000:filter_size=64,highpass=f=40,equalizer=f=70:t=o:w=1.2:g=9,equalizer=f=500:t=o:w=1:g=-4,"
            "equalizer=f=2000:t=o:w=1:g=3.5,highshelf=f=4500:g=-4,equalizer=f=11000:t=o:w=1:g=-8,deesser=i=0.15,"
            "acompressor=threshold=-24dB:ratio=2:attack=15:release=200:makeup=2")
AIR_TARGET_DB = -24.0  # 加空气感后 16 kHz 倍频程相对 1 kHz 的目标（RayChui 本人录音约 -21，参考频道 -32；取中间偏保守）

CANDIDATES = [
    dict(id="A", name="候选 A · 只修爆音", short="候选 A", chain=FIX, air=False,
         did="去掉每个声门脉冲顶上的尖刺（adeclick）；升到 48 kHz；相位旋转把尖峰摊开；48 kHz→192 kHz 过采样限幅。音色（频谱）不动。",
         hear="音色和原版几乎一样，重读音节上的“噼、毛、炸”应该变少，声音更圆一点。",
         ask="P02「pricing」、P03「Nightwatch」、P45「Why」这几个重读处，原版有没有“噼”一下、发毛或发炸？候选 A 还有吗？"),
    dict(id="B", name="候选 B · 修爆音 + 去闷", short="候选 B", chain=FIX + "," + DEMUD, air=False,
         did="候选 A 的基础上：350 Hz 减 3 dB 去“捂着”的闷箱感，3.2 kHz 加 1 dB，90 Hz 轻微加厚，轻去齿音，1.5:1 柔压缩。整体频谱按 RayChui 本人录音对齐（2–8 kHz 比原版亮约 2 dB），不往更亮里推。",
         hear="比 A 更清楚、更靠前，像离话筒近了一点；中低频不再“捂着”。",
         ask="和原版比，B 是不是更清楚、不闷了？“s”“t”这些齿音有没有变刺耳？"),
    dict(id="C", name="候选 C · B + 补 12 kHz 以上空气感", short="候选 C", chain=FIX + "," + DEMUD, air=True,
         did="候选 B 的基础上，把 6–11.5 kHz 复制到 12–17.5 kHz（合成模型只出到 12 kHz，这一段原本是空的），放得很轻。",
         hear="和 B 比，最上面多一层“通透、带空气”的感觉，差别很细，耳机里更容易听出。",
         ask="C 比 B 更“透亮”吗？有没有听到滋滋声或电音（第一期第 1 版就是这种问题）？有的话选 B。"),
    dict(id="v3", name="参照 · 频道现行处理链（第一期成片做法）", short="参照：现行处理链", chain=CHAIN_V3, air=False,
         did="不修爆音，直接套频道档案里的第 3 版处理链（第一期成片 v8 的人声就是这么处理的）：70 Hz +9 dB、500 Hz −4、2 kHz +3.5、4.5 kHz 以上压低。",
         hear="更厚、更暖，最上面的高频被压低，偏柔偏暗。",
         ask="如果按现行流程出片，第二期就是这个声音。你觉得它闷吗？"),
]

BANDS = [63, 125, 250, 500, 1000, 2000, 4000, 8000, 12000, 16000]  # 倍频程中心（同第一期《声音与质感提升建议》的测法）
GARY = {63: -4, 125: 4, 500: 3, 4000: -9, 8000: -14, 12000: -27, 16000: -32}  # 参考频道实测（同上文档，相对 1 kHz）


# ---------- 工具 ----------
def run(cmd: list[str], data: bytes | None = None) -> subprocess.CompletedProcess:
    p = subprocess.run(cmd, input=data, capture_output=True)
    if p.returncode:
        sys.exit(f"命令失败：{' '.join(cmd)}\n{p.stderr.decode()[-2000:]}")
    return p


def load(path: Path, af: str | None = None, sr: int = SR, ss: float | None = None, to: float | None = None) -> np.ndarray:
    ch = int(run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=channels", "-of", "csv=p=0",
                  str(path)]).stdout.decode().strip())
    chain = ",".join((["pan=mono|c0=0.5*c0+0.5*c1"] if ch == 2 else []) + ([af] if af else []))
    cut = (["-ss", f"{ss:.3f}"] if ss is not None else []) + (["-to", f"{to:.3f}"] if to is not None else [])
    out = run(["ffmpeg", "-v", "error", "-nostdin", *cut, "-i", str(path)] + (["-af", chain] if chain else []) +
              ["-ac", "1", "-ar", str(sr), "-f", "f32le", "-"]).stdout
    return np.frombuffer(out, np.float32).astype(np.float64)


def ff(x: np.ndarray, af: str, sr_in: int, sr_out: int) -> np.ndarray:
    out = run(["ffmpeg", "-v", "error", "-nostdin", "-f", "f32le", "-ar", str(sr_in), "-ac", "1", "-i", "-", "-af", af,
               "-ar", str(sr_out), "-f", "f32le", "-"], x.astype(np.float32).tobytes()).stdout
    return np.frombuffer(out, np.float32).astype(np.float64)


def measure(x: np.ndarray, sr: int) -> tuple[float, float]:
    """(综合响度 LUFS, 真峰值 dBTP)，ffmpeg ebur128"""
    s = run(["ffmpeg", "-hide_banner", "-nostdin", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", "-", "-af", "ebur128=peak=true",
             "-f", "null", "-"], x.astype(np.float32).tobytes()).stderr.decode()
    s = s[s.rfind("Summary:"):]
    return float(re.search(r"I:\s+(-?[\d.]+) LUFS", s).group(1)), float(re.search(r"Peak:\s+(-?[\d.]+|-inf) dBFS", s).group(1))


def write_wav(path: Path, x: np.ndarray, sr: int, fmt: str = "pcm_s24le") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    run(["ffmpeg", "-v", "error", "-y", "-nostdin", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", "-", "-c:a", fmt, str(path)],
        x.astype(np.float32).tobytes())


def master(x: np.ndarray, target: float, sr: int = SR) -> tuple[np.ndarray, dict]:
    """统一响度：固定增益到 target LUFS，只在超过真峰值上限的峰上限幅（192 kHz 下做，近似真峰值），按实测补增益，最多 4 遍"""
    L0, tp0 = measure(x, sr)
    gain = target - L0
    lim = 10 ** ((CEILING - 0.2) / 20)
    for _ in range(4):
        af = f"volume={gain:.3f}dB,aresample=192000,alimiter=limit={lim:.4f}:attack=1:release=50:level=false:latency=1,aresample={sr}"
        y = ff(x, af, sr, sr)
        L, tp = measure(y, sr)
        if abs(L - target) <= 0.05 and tp <= CEILING + 0.05:
            break
        gain += target - L
    return y, dict(lufs=L, true_peak=tp, gain_db=round(gain, 2), limiter_max_db=round(max(0.0, tp0 + gain - CEILING), 1))


def as_heard(x24: np.ndarray) -> np.ndarray:
    """原版：完全照上次试听页（make_listen_page.py）的做法——提到 -16 LUFS，24 kHz 上 alimiter 限到 -1 dBFS，只是不转 MP3"""
    L, _ = measure(x24, 24000)
    return ff(x24, f"volume={-16.0 - L:.2f}dB,alimiter=limit=0.89:level=false", 24000, 24000)


def add_air(y: np.ndarray, sr: int = SR) -> tuple[np.ndarray, float]:
    """频带复制：6–11.5 kHz 乘 6 kHz 余弦搬到 12–17.5 kHz（差频落在 0–5.5 kHz，用 12 kHz 高通滤掉），再往上缓降。
    线性操作，不产生谐波失真；音量按整轨定一个固定值，让 16 kHz 倍频程相对 1 kHz 到 AIR_TARGET_DB"""
    band = signal.sosfiltfilt(signal.butter(8, [6000, 11500], "bandpass", fs=sr, output="sos"), y)
    t = np.arange(len(y)) / sr
    up = band * np.cos(2 * np.pi * 6000 * t) * 2
    up = signal.sosfiltfilt(signal.butter(10, 12000, "highpass", fs=sr, output="sos"), up)
    up = signal.sosfiltfilt(signal.butter(2, 15000, "lowpass", fs=sr, output="sos"), up)
    # 加进去之后整体的 16 kHz 倍频程（相对 1 kHz）要到目标：只看说话帧，和 octave() 同一套帧
    n = int(0.03 * sr)
    m = len(y) // n
    lv = 20 * np.log10(np.sqrt((y[: m * n].reshape(m, n) ** 2).mean(1)) + 1e-12)
    keep = np.repeat(lv > lv.max() - 35, n)
    def bp(z: np.ndarray, c: int) -> float:
        f, p = signal.welch(z[: m * n][keep], sr, nperseg=8192)
        return float(p[(f >= c / np.sqrt(2)) & (f < c * np.sqrt(2))].sum())
    want = bp(y, 1000) * 10 ** (AIR_TARGET_DB / 10) - bp(y, 16000)
    g = np.sqrt(max(want, 0.0) / bp(up, 16000))
    return y + up * g, float(20 * np.log10(max(g, 1e-9)))


def active(x: np.ndarray, sr: int) -> np.ndarray:
    n = int(0.03 * sr)
    m = len(x) // n
    fr = x[: m * n].reshape(m, n)
    lv = 20 * np.log10(np.sqrt((fr ** 2).mean(1)) + 1e-12)
    return fr[lv > lv.max() - 35].ravel()


def octave(x: np.ndarray, sr: int, ref_x: np.ndarray | None = None) -> list[float]:
    """说话部分的倍频程能量，相对 1 kHz 倍频程（dB）。ref_x 给了就相对 ref_x 的 1 kHz（量加进去的成分用）"""
    def bands(z: np.ndarray) -> list[float]:
        f, p = signal.welch(active(z, sr) if ref_x is None else z, sr, nperseg=8192)
        return [10 * np.log10(p[(f >= c / np.sqrt(2)) & (f < c * np.sqrt(2))].sum() + 1e-20) if c / np.sqrt(2) < sr / 2 else float("nan")
                for c in BANDS]
    b = bands(x)
    r = bands(ref_x)[BANDS.index(1000)] if ref_x is not None else b[BANDS.index(1000)]
    return [round(v - r, 1) for v in b]


def spikes_per_min(x: np.ndarray, sr: int) -> float:
    """尖刺（线性预测残差里比周围 20 ms 中位数大 30 倍、且高于 -30 dBFS 的孤立峰）每分钟几处。和 voice_diagnose.py 同一判据的严格档"""
    from scipy import linalg
    if sr != 24000:
        x = signal.resample_poly(x, 24000, sr)
        sr = 24000
    order, hop, n = 16, int(0.02 * sr), len(x)
    resid = np.zeros(n)
    for s in range(0, n - hop, hop):
        seg = x[max(0, s - 4 * hop): s + 4 * hop]
        if np.abs(seg).max() < 1e-4:
            continue
        r = np.array([seg @ seg] + [seg[:-k] @ seg[k:] for k in range(1, order + 1)])
        r[0] *= 1 + 1e-6
        a = np.r_[1, -linalg.solve_toeplitz(r[:order], r[1:order + 1])]
        blk = x[max(0, s - order): s + hop]
        e = signal.lfilter(a, [1], blk)[-(hop if s >= order else len(blk)):]
        resid[s: s + len(e)] = e
    ar = np.abs(resid)
    med = signal.medfilt(ar, int(0.02 * sr) // 2 * 2 + 1)
    hit = np.flatnonzero((ar > 30 * (med + 1e-6)) & (ar > 10 ** (-30 / 20)))
    groups, last = 0, -10 ** 9
    for i in hit:
        if i - last > 0.05 * sr:
            groups += 1
        last = i
    return groups / (n / sr / 60)


def render(c: dict, x24: np.ndarray) -> tuple[np.ndarray, dict]:
    y = ff(x24, c["chain"], 24000, SR)
    info = {}
    if c["air"]:
        y, g = add_air(y)
        info["air_gain_db"] = round(g, 1)
    return y, info


# ---------- 试听页 ----------
def clip_ranges() -> dict:
    picks = json.loads(PICKS.read_text())
    out = {}
    for cid, (p0, p1) in dict(open=("P01", "P04"), mid=("P44", "P46")).items():
        out[cid] = (max(0.0, picks[p0]["start"] - 0.15), picks[p1]["end"] + 0.25)  # 同上次试听页的切法
    return out


CLIP_TITLE = dict(open="开场 P01–P04（同上次试听页）", mid="中段 P44–P46（同上次试听页）")


def svg_chart(curves: list[tuple[str, list[float], str, str]]) -> str:
    """倍频程曲线（相对 1 kHz）。curves: (名字, 数值, 颜色, 线型)"""
    W, H, l, r, t, b = 680, 300, 44, 150, 14, 34
    xs = {c: l + i * (W - l - r) / (len(BANDS) - 1) for i, c in enumerate(BANDS)}
    lo, hi = -60, 15
    y = lambda v: t + (hi - v) / (hi - lo) * (H - t - b)  # noqa: E731
    g = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="各版本倍频程能量对比" class="chart">']
    for v in range(lo, hi + 1, 15):
        g.append(f'<line x1="{l}" x2="{W - r}" y1="{y(v):.1f}" y2="{y(v):.1f}" class="grid"/>'
                 f'<text x="{l - 6}" y="{y(v) + 4:.1f}" class="ax" text-anchor="end">{v:+d}</text>')
    for c, xv in xs.items():
        lab = f"{c // 1000}k" if c >= 1000 else str(c)
        g.append(f'<text x="{xv:.1f}" y="{H - b + 16}" class="ax" text-anchor="middle">{lab}</text>')
    g.append(f'<text x="{l}" y="{H - 4}" class="ax">Hz（倍频程中心）· 纵轴：相对 1 kHz 的能量（dB）</text>')
    ly = t + 6
    for name, vals, color, dash in curves:
        pts = [(xs[c], y(max(lo, v)), c, v) for c, v in zip(BANDS, vals) if v == v]
        d = " ".join(f"{px:.1f},{py:.1f}" for px, py, _, _ in pts)
        g.append(f'<polyline points="{d}" fill="none" style="stroke:{color}" stroke-width="2" stroke-dasharray="{dash}"/>')
        for px, py, c, v in pts:
            lab = f"{c // 1000} kHz" if c >= 1000 else f"{c} Hz"
            g.append(f'<g class="pt"><circle cx="{px:.1f}" cy="{py:.1f}" r="9" fill="transparent"/>'
                     f'<circle cx="{px:.1f}" cy="{py:.1f}" r="4" style="fill:{color}" stroke="var(--card)" stroke-width="2"/>'
                     f'<title>{html.escape(name)} · {lab}：{v:+.1f} dB</title></g>')
        g.append(f'<line x1="{W - r + 12}" x2="{W - r + 30}" y1="{ly}" y2="{ly}" style="stroke:{color}" stroke-width="2" stroke-dasharray="{dash}"/>'
                 f'<text x="{W - r + 34}" y="{ly + 4}" class="lg">{html.escape(name)}</text>')
        ly += 18
    g.append("</svg>")
    return "".join(g)


def build_page(meta: dict) -> None:
    rows_html = {}
    for cid in ("open", "mid"):
        items = []
        for r in meta["clips"][cid]:
            items.append(f"""
<div class="row{' base' if r['id'] == 'orig' else ''}{' ref' if r['id'] == 'v3' else ''}">
  <div class="rh"><b>{html.escape(r['name'])}</b><span class="m">{r['lufs']:.1f} LUFS · 真峰值 {r['true_peak']:.1f} dBTP · 限幅最多压 {r['limiter_max_db']:.1f} dB</span></div>
  <audio controls preload="none" src="{html.escape(r['src'])}"></audio>
</div>""")
        rows_html[cid] = "".join(items)
    cand_html = "".join(f"""
<div class="cand"><h3>{html.escape(c['name'])}</h3>
<p><b>做了什么：</b>{html.escape(c['did'])}</p>
<p><b>听感差别：</b>{html.escape(c['hear'])}</p>
<p class="q"><b>请听：</b>{html.escape(c['ask'])}</p></div>""" for c in CANDIDATES)
    ep1 = meta["ep1"]
    page = TEMPLATE
    for k, v in {
        "{{TARGET}}": f"{meta['target']:.1f}",
        "{{OPEN}}": rows_html["open"], "{{MID}}": rows_html["mid"],
        "{{CANDS}}": cand_html,
        "{{EP1}}": f'<audio controls preload="none" src="{html.escape(ep1["src"])}"></audio>'
                   f'<p class="m">{ep1["lufs"]:.1f} LUFS · 真峰值 {ep1["true_peak"]:.1f} dBTP · 第一期成片 v8 的 0:40.1–1:06.1（这段没有音效），只调了音量</p>',
        "{{CHART}}": meta["chart"],
        "{{TABLE}}": meta["table"],
    }.items():
        page = page.replace(k, v)
    PAGE.write_text(page, encoding="utf-8")


TEMPLATE = """<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>旁白音质对比</title>
<style>
:root{--bg:#faf6ec;--card:#fff;--ink:#1d1c1a;--muted:#6b665e;--line:#e4ddcc;--accent:#b8431f;--base:#f3ede0;--grid:#e9e3d6;
--s1:#257de0;--s2:#f47230;--s3:#00b894;--s4:#f2a600;--s5:#ee7fac;--s6:#008a17}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#1b1a18;--card:#252321;--ink:#f1ece2;--muted:#a59f94;--line:#3a3733;--accent:#f08a63;--base:#2e2b28;--grid:#34312d;
--s1:#338ced;--s2:#e76624;--s3:#00a888;--s4:#d28e05;--s5:#e24d8b;--s6:#0aac23}}
:root[data-theme="dark"]{--bg:#1b1a18;--card:#252321;--ink:#f1ece2;--muted:#a59f94;--line:#3a3733;--accent:#f08a63;--base:#2e2b28;--grid:#34312d;
--s1:#338ced;--s2:#e76624;--s3:#00a888;--s4:#d28e05;--s5:#e24d8b;--s6:#0aac23}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.6 -apple-system,"PingFang SC","Helvetica Neue",sans-serif}
main{max-width:820px;margin:0 auto;padding:24px 16px 64px}
h1{font-size:24px;margin:0 0 4px}h2{font-size:19px;margin:28px 0 8px}h3{font-size:16px;margin:0 0 4px}
.lead{color:var(--muted);margin:0 0 12px}.m{color:var(--muted);font-size:13px}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 16px;margin:12px 0}
.row{padding:8px 0;border-top:1px solid var(--line)}.row:first-child{border-top:0}
.row.base{background:var(--base);margin:0 -16px;padding:8px 16px}.row.ref b{color:var(--muted)}
.rh{display:flex;flex-wrap:wrap;gap:4px 12px;align-items:baseline;justify-content:space-between}
audio{width:100%;margin-top:4px}
.cand{border-top:1px solid var(--line);padding:10px 0}.cand:first-of-type{border-top:0}.cand p{margin:4px 0}.q{color:var(--accent)}
.chart{width:100%;height:auto}.chart .pt:hover circle+circle{r:6}.chart .grid{stroke:var(--grid)}.chart .ax,.chart .lg{fill:var(--muted);font-size:11px}.chart .lg{fill:var(--ink)}
table{border-collapse:collapse;width:100%;font-size:14px}th,td{border-bottom:1px solid var(--line);padding:6px 6px;text-align:left;vertical-align:top}
th{color:var(--muted);font-weight:500}.scroll{overflow-x:auto}table{min-width:640px}td:first-child,th:first-child{white-space:nowrap}
</style></head><body><main>
<h1>旁白音质对比：爆音和发闷</h1>
<p class="lead">第二期整期英文旁白，同一条录音做后期，不重新合成。每条都统一到 {{TARGET}} LUFS（一样响，避免“越响越好听”的错觉），
无损 WAV。建议戴耳机、音量开到平时看视频的大小，从上往下依次听。底色那条是“原版”：完全照上次试听页的做法生成，只是没转 MP3。</p>
<div class="card"><h3>测出来的原因（简版）</h3>
<ul>
<li><b>爆音</b>：文件里没有削波。问题在合成出来的声音本身“尖”：每个声门脉冲顶上带一个高频尖刺，第二期每分钟约 74 处，第一期整轨只有约 9 处；
上次试听页把音量提了 4.5 dB，限幅器在 P02「pricing」、P03「Nightwatch」、P45「Why」这些重读处要压 3–4 dB，最容易听出“噼、炸”。</li>
<li><b>发闷</b>：不是 MP3 造成的（MP3 只少了 11–12 kHz 那一小截）。合成模型只出到 12 kHz；和 RayChui 本人录音比，250–500 Hz 多 1.2–1.5 dB（捂着），
和第一期成片比，500 Hz 多 2.4 dB、2 kHz 少 2.2 dB。第一期成片过了频道处理链，这次试听的是没处理的原声，整轨 MP3 还比试听片段轻 4 dB 多。</li>
</ul></div>

<h2>1 · 开场 P01–P04</h2>
<div class="card">{{OPEN}}</div>
<h2>2 · 中段 P44–P46</h2>
<div class="card">{{MID}}</div>
<h2>3 · 参照：第一期你认可的旁白</h2>
<div class="card"><b>第一期成片 v8（RayChui 音色，第 3 版处理链）</b>{{EP1}}</div>

<h2>4 · 每个版本做了什么、请听什么</h2>
<div class="card">{{CANDS}}</div>

<h2>5 · 测量（给想看数据的人）</h2>
<div class="card">
<p class="m">倍频程能量（只算说话部分），相对 1 kHz。参考频道曲线取自第一期《声音与质感提升建议》的实测。合成模型只出到 12 kHz，所以原版 16 kHz 一档接近空白。</p>
{{CHART}}
<div class="scroll">{{TABLE}}</div>
</div>
</main></body></html>
"""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--page", action="store_true", help="整轨候选已在 WORK 里时只重做试听页")
    ap.add_argument("--tune", action="store_true", help="只量前 5 分钟各候选的倍频程，调参数用")
    args = ap.parse_args()
    WORK.mkdir(parents=True, exist_ok=True)
    x24 = load(FULL, sr=24000)

    if args.tune:
        seg = x24[: 300 * 24000]
        ref = octave(load(REF_VOICE), SR)
        print("本人录音", ref)
        print("原版    ", octave(signal.resample_poly(seg, 2, 1), SR))
        for c in CANDIDATES:
            y, info = render(c, seg)
            L, tp = measure(y, SR)
            print(f"{c['id']:8s}", octave(y, SR), info, f"峰均 {tp - L:.1f} dB", f"尖刺 {spikes_per_min(y, SR):.1f}/分")
        return

    stats = {}
    for c in CANDIDATES:
        out = WORK / f"full-{c['id']}.wav"
        if args.page and out.exists():
            y = load(out)
            info = json.loads((WORK / f"full-{c['id']}.json").read_text())
        else:
            print(f"处理整轨 {c['id']}", file=sys.stderr)
            y, info = render(c, x24)
            write_wav(out, y, SR, "pcm_f32le")  # 未统一响度的整轨（32 位浮点，压缩器补偿后可能过 0 dBFS，不截）
            L, tp = measure(y, SR)
            info.update(lufs=L, true_peak=tp, crest_db=round(tp - L, 1), spikes_per_min=round(spikes_per_min(y, SR), 1),
                        octave=octave(y, SR))
            (WORK / f"full-{c['id']}.json").write_text(json.dumps(info, ensure_ascii=False, indent=1))
        stats[c["id"]] = (y, info)
    L, tp = measure(x24, 24000)
    orig_info = dict(lufs=L, true_peak=tp, crest_db=round(tp - L, 1), spikes_per_min=round(spikes_per_min(x24, 24000), 1),
                     octave=octave(signal.resample_poly(x24, 2, 1), SR))
    ref_oct = octave(load(REF_VOICE), SR)
    ep1_full = load(EP1_FILM)
    ep1_oct = octave(ep1_full[: int(624.6 * SR)], SR)  # 结束语之前的正文

    # 试听片段
    PAGE_DIR.mkdir(exist_ok=True)
    meta: dict = dict(clips={})
    target = None
    for cid, (a, b) in clip_ranges().items():
        rows = []
        o = as_heard(x24[int(a * 24000): int(b * 24000)])
        Lo, tpo = measure(o, 24000)
        target = Lo if target is None else target  # 以开场原版的实测响度为准，其余全部对齐到它
        if cid != "open":
            o, _ = master_24(o, target)
            Lo, tpo = measure(o, 24000)
        write_wav(PAGE_DIR / f"{cid}-orig.wav", o, 24000)
        Lr, tpr = measure(x24[int(a * 24000): int(b * 24000)], 24000)
        rows.append(dict(id="orig", name="原版（上次试听页的做法）", src=f"{PAGE_DIR.name}/{cid}-orig.wav", lufs=Lo, true_peak=tpo,
                         limiter_max_db=round(max(0.0, tpr + (-16.0 - Lr) - 20 * np.log10(0.89)), 1)))
        for c in CANDIDATES:
            y = stats[c["id"]][0][int(a * SR): int(b * SR)].copy()
            f = int(0.005 * SR)
            y[:f] *= np.linspace(0, 1, f)
            y[-f:] *= np.linspace(1, 0, f)
            y, m = master(y, target)
            write_wav(PAGE_DIR / f"{cid}-{c['id']}.wav", y, SR)
            rows.append(dict(id=c["id"], name=c["name"], src=f"{PAGE_DIR.name}/{cid}-{c['id']}.wav", **m))
        meta["clips"][cid] = rows
    e1 = ep1_full[int(EP1_RANGE[0] * SR): int(EP1_RANGE[1] * SR)]
    e1, m = master(e1, target)
    write_wav(PAGE_DIR / "ep1-v8.wav", e1, SR)
    meta["ep1"] = dict(src=f"{PAGE_DIR.name}/ep1-v8.wav", **m)
    meta["target"] = target

    gary = [GARY.get(c, float("nan")) for c in BANDS]
    meta["chart"] = svg_chart([
        ("原版", orig_info["octave"], "var(--s1)", ""),
        ("候选 B", stats["B"][1]["octave"], "var(--s2)", ""),
        ("候选 C", stats["C"][1]["octave"], "var(--s3)", "5 3"),
        ("第一期成片 v8", ep1_oct, "var(--s4)", ""),
        ("RayChui 本人录音", ref_oct, "var(--s5)", "2 3"),
        ("参考频道", gary, "var(--s6)", "8 4"),
    ])
    head = "".join(f"<th>{c // 1000}k</th>" if c >= 1000 else f"<th>{c}</th>" for c in BANDS)
    def tr(name: str, info: dict | None, octv: list[float]) -> str:
        cells = "".join(f"<td>{v:+.1f}</td>" if v == v else "<td>—</td>" for v in octv)
        extra = f"<td>{info['crest_db']:.1f}</td><td>{info['spikes_per_min']:.0f}</td>" if info else "<td>—</td><td>—</td>"
        return f"<tr><td>{html.escape(name)}</td>{extra}{cells}</tr>"
    meta["table"] = ("<table><tr><th>版本（整轨）</th><th>峰均比 dB</th><th>尖刺/分</th>" + head + "</tr>" +
                     tr("原版", orig_info, orig_info["octave"]) +
                     "".join(tr(c["short"], stats[c["id"]][1], stats[c["id"]][1]["octave"])
                             for c in CANDIDATES) +
                     tr("第一期成片 v8", None, ep1_oct) + tr("RayChui 本人录音", None, ref_oct) + tr("参考频道（文档）", None, gary) +
                     "</table><p class='m'>峰均比 = 真峰值 − 综合响度，越大越“尖”，响度提上去时限幅器越要压；尖刺/分 = 线性预测残差里孤立尖峰的密度"
                     "（第一期整轨约 9/分）。</p>")
    build_page(meta)
    summary = dict(target_lufs=target, orig=orig_info, candidates={k: v[1] for k, v in stats.items()}, ep1_octave=ep1_oct, ref_octave=ref_oct,
                   clips={k: [{kk: vv for kk, vv in r.items() if kk != "src"} for r in v] for k, v in meta["clips"].items()}, ep1_clip=meta["ep1"],
                   page=str(PAGE))
    (WORK / "polish-summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1))
    print(json.dumps(summary, ensure_ascii=False, indent=1))


def master_24(x: np.ndarray, target: float) -> tuple[np.ndarray, float]:
    """原版中段：照上次的做法限幅后，再按开场原版的实测响度补一个固定增益（差零点几 dB），保证所有条目同样响"""
    L, _ = measure(x, 24000)
    return x * 10 ** ((target - L) / 20), target - L


if __name__ == "__main__":
    main()
