"""成片部分的判定：不切镜（成片和数据对得上、画面没有突变），字幕胶带下面没有压着站点内容。"""
from __future__ import annotations

import subprocess
from pathlib import Path

import numpy as np

from .caption_geometry import MIN_FRAMES as COVER_MIN_FRAMES, MIN_SHARE as COVER_SHARE
from .empty import measure

from . import video as V
from .episode import FPS, Episode
from .report import RuleResult
from .rules import runs

def check_one_take(ep: Episode, video: Path, r: RuleResult, windows=None) -> V.VideoInfo:
    info = V.probe(video)
    if (info.width, info.height) != (ep.frame_w, ep.frame_h) or abs(info.fps - FPS) > 0.01 or abs(info.frames - ep.n_frames) > 1:
        r.fail(0, ep.duration, f"成片是 {info.width}×{info.height}、{info.fps:g} fps、{info.frames} 帧，数据要求 {ep.frame_w}×{ep.frame_h}、{FPS} fps、"
                               f"{ep.n_frames} 帧（{ep.duration:g} 秒）：成片规格或时长与数据不符")
    keep = None
    if ep.front_start is not None and ep.front_box is not None:
        # 前景小炸（片尾结束语）很大，动作按动作库帧率换图（成片 60 帧里隔一帧才变），一换姿势就是一大块画面变，
        # 前后的帧差中位数却接近 0（身后的全景不动），倍数虚高。他在场时扣掉他占的画面再比，身后的全景照查。
        keep = (max(0, ep.frame(ep.front_start) - 1), V.keep_mask(ep.front_box, ep.frame_w, ep.frame_h))
        b = ep.front_box
        r.notes.append(f"前景小炸在场（{ep.front_start:g} 秒起）的帧，帧差扣掉他占的画面（{b[0]:.0f}–{b[2]:.0f} × {b[1]:.0f}–{b[3]:.0f}）再比")
    ranges = [None] if windows is None else windows
    for window in ranges:
        for t, ratio, diff in V.find_cuts(video, keep, window):
            r.fail(t, t, f"成片画面在这一帧突变（帧差是前后的 {ratio:.0f} 倍），像是切镜或拼接处")
    coverage = "全片" if windows is None else f"{len(windows)} 个数据风险窗口"
    r.notes.append(f"成片：{info.frames} 帧，视觉连续性核查范围为{coverage}")
    return info


def _stations_under(ep: Episode, frame: int, tape) -> str:
    x, y, s = ep.camera[frame]
    cx0, cy0 = x + (tape[0] - ep.frame_w / 2) / s, y + (tape[1] - ep.frame_h / 2) / s
    cx1, cy1 = x + (tape[2] - ep.frame_w / 2) / s, y + (tape[3] - ep.frame_h / 2) / s
    ids = [sid for sid, reg in ep.stations if reg[0] < cx1 and reg[2] > cx0 and reg[1] < cy1 and reg[3] > cy0]
    return "、".join(ids) or "（不在任何站点内）"


def cover_runs(frames: list[V.CaptionFrame], front_start: float | None = None) -> list[tuple[list[int], V.CaptionFrame]]:
    """压住站点内容的连续段（≥ COVER_MIN_FRAMES 帧），每段附占比最大的一帧。不读视频，便于单测。
    front_start（秒，片尾结束语前景小炸出场）及之后的帧豁免：身后是整张全景，字幕必然压在上面。"""
    by_frame = {f.frame: f for f in frames}
    bad = [f.frame for f in frames if f.share > COVER_SHARE and (front_start is None or f.frame / FPS < front_start)]
    return [(run, max((by_frame[i] for i in run), key=lambda f: f.share)) for run in runs(bad) if len(run) >= COVER_MIN_FRAMES]


def check_caption_cover(ep: Episode, video: Path, assets: Path, r: RuleResult) -> None:
    clean_docs, bare_docs = V.caption_free_variants(ep.data_dir)
    clean = V.render_variant(clean_docs, assets, "clean")
    bare = V.render_variant(bare_docs, assets, "bare")
    # 前景小炸在场（片尾结束语）的帧照常算、照常认胶带，只豁免“压住站点内容”这一项（见 cover_runs）
    active = [any(s["start"] <= i / FPS < s["end"] for s in ep.words["sentences"]) for i in range(ep.n_frames)]
    if ep.front_start is not None:
        r.notes.append(f"前景小炸在场（结束语，{ep.front_start:g} 秒起）：只豁免“字幕胶带压住身后全景的站点内容”这一项，"
                       "因为此时身后是整张画布的全景、站点内容铺满画面，字幕必然压在全景上，前景小炸本身不是站点内容；"
                       "胶带位置、成片与数据是否对得上照常查")
    frames = V.caption_coverage(video, clean, bare, active, ep.frame_w, ep.frame_h)
    for run, worst in cover_runs(frames, ep.front_start):
        r.fail(run[0] / FPS, run[-1] / FPS,
               f"字幕胶带压住了站点内容：最多占胶带面积 {worst.share:.1%}（{worst.frame / FPS:.2f} 秒，胶带在画面 {worst.tape}，"
               f"底下是站点 {_stations_under(ep, worst.frame, worst.tape)}）")
    seen = sum(1 for f in frames if f.tape)
    off = [f.frame for f in frames if f.mismatch]
    if len(frames) != sum(active) or (any(active) and not seen):
        if r.status == "pass":
            r.status = "skipped"
        r.notes.append("字幕比对未覆盖全部活动帧或未识别到胶带，需复核")
    if off:
        r.status = "skipped" if r.status == "pass" else r.status
        spans = "、".join(f"{a[0] / FPS:.2f}–{a[-1] / FPS:.2f}" for a in runs(off)[:5])
        r.notes.append(f"成片有 {len(off)} 帧和按数据渲出的画面对不上（{spans} 秒等），这些帧胶带下面压没压住内容无法判定")
    r.notes.append(f"成片：{len(frames)} 帧有字幕，{seen} 帧认出了胶带，逐帧比对了胶带下面的站点内容（借底座渲染无字幕片和无站点内容片）")


def check_film(ep: Episode, video: Path, assets: Path, results: list[RuleResult], *, full_compare=False) -> None:
    by_id = {r.id: r for r in results}
    times = sorted({round((p.start + p.end) / 2, 3) for rule in results for p in rule.problems})
    windows = []
    for t in times:
        center = ep.frame(t)
        start, end = max(0, center - FPS), min(ep.n_frames, center + FPS + 1)
        if windows and start <= windows[-1][1]:
            windows[-1] = (windows[-1][0], max(end, windows[-1][1]))
        else:
            windows.append((start, end))
    check_one_take(ep, video, by_id["one-take"], None if full_compare else windows)
    caption = by_id["caption-safe-area"]
    if full_compare:
        if caption.status == "manual":
            caption.status = "pass"
        check_caption_cover(ep, video, assets, caption)
        return

    if not caption.geometry_checked and caption.status == "pass":
        caption.status = "skipped"
        caption.notes.append("未做数据几何预检，字幕遮挡需复核")

    # 在数据和画面突变已标记的时刻抽检。截帧不能判定胶带下方内容。
    for t in times:
        t = min(t, (ep.n_frames - 1) / FPS)
        proc = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", str(video),
                               "-frames:v", "1", "-vf", "scale=480:270", "-pix_fmt", "rgb24",
                               "-f", "rawvideo", "-"], capture_output=True)
        if proc.returncode or len(proc.stdout) != 480 * 270 * 3:
            raise V.VideoError(f"{t:g} 秒风险帧解码失败")
        frame = np.frombuffer(proc.stdout, np.uint8).reshape(270, 480, 3)
        share = measure(frame)["share"]
        caption.notes.append(f"{t:g} 秒风险帧中央最大空纸块占比 {share:.0%}，供人工定位")
    caption.notes.append(f"成片抽查 {len(times)} 个风险时刻；字幕下方遮挡未比对，可用 --full-compare")
