"""成片部分的判定：不切镜（成片和数据对得上、画面没有突变），字幕胶带下面没有压着站点内容。"""
from __future__ import annotations

from pathlib import Path

from . import video as V
from .episode import FPS, Episode
from .report import RuleResult
from .rules import runs

# 字幕胶带下站点内容占胶带面积超过 0.5%、连续 0.1 秒以上，算压住了（v11 全片是 0）。
COVER_SHARE = 0.005
COVER_MIN_FRAMES = 6


def check_one_take(ep: Episode, video: Path, r: RuleResult) -> V.VideoInfo:
    info = V.probe(video)
    if (info.width, info.height) != (ep.frame_w, ep.frame_h) or abs(info.fps - FPS) > 0.01 or abs(info.frames - ep.n_frames) > 1:
        r.fail(0, ep.duration, f"成片是 {info.width}×{info.height}、{info.fps:g} fps、{info.frames} 帧，数据要求 {ep.frame_w}×{ep.frame_h}、{FPS} fps、"
                               f"{ep.n_frames} 帧（{ep.duration:g} 秒）：不是按这份数据一次渲出来的")
    for t, ratio, diff in V.find_cuts(video):
        r.fail(t, t, f"成片画面在这一帧突变（帧差是前后的 {ratio:.0f} 倍），像是切镜或拼接处")
    r.notes.append(f"成片：{info.frames} 帧，逐帧查了画面突变")
    return info


def _stations_under(ep: Episode, frame: int, tape) -> str:
    x, y, s = ep.camera[frame]
    cx0, cy0 = x + (tape[0] - ep.frame_w / 2) / s, y + (tape[1] - ep.frame_h / 2) / s
    cx1, cy1 = x + (tape[2] - ep.frame_w / 2) / s, y + (tape[3] - ep.frame_h / 2) / s
    ids = [sid for sid, reg in ep.stations if reg[0] < cx1 and reg[2] > cx0 and reg[1] < cy1 and reg[3] > cy0]
    return "、".join(ids) or "（不在任何站点内）"


def check_caption_cover(ep: Episode, video: Path, assets: Path, r: RuleResult) -> None:
    clean_docs, bare_docs = V.caption_free_variants(ep.data_dir)
    clean = V.render_variant(clean_docs, assets, "clean")
    bare = V.render_variant(bare_docs, assets, "bare")
    active = [any(s["start"] <= i / FPS < s["end"] for s in ep.words["sentences"]) for i in range(ep.n_frames)]
    frames = V.caption_coverage(video, clean, bare, active, ep.frame_w, ep.frame_h)
    by_frame = {f.frame: f for f in frames}
    bad = [f.frame for f in frames if f.share > COVER_SHARE]
    for run in runs(bad):
        if len(run) < COVER_MIN_FRAMES:
            continue
        worst = max((by_frame[i] for i in run), key=lambda f: f.share)
        r.fail(run[0] / FPS, run[-1] / FPS,
               f"字幕胶带压住了站点内容：最多占胶带面积 {worst.share:.1%}（{worst.frame / FPS:.2f} 秒，胶带在画面 {worst.tape}，"
               f"底下是站点 {_stations_under(ep, worst.frame, worst.tape)}）")
    seen = sum(1 for f in frames if f.tape)
    off = [f.frame for f in frames if f.mismatch]
    if off:
        r.status = "skipped" if r.status == "pass" else r.status
        spans = "、".join(f"{a[0] / FPS:.2f}–{a[-1] / FPS:.2f}" for a in runs(off)[:5])
        r.notes.append(f"成片有 {len(off)} 帧和按数据渲出的画面对不上（{spans} 秒等），这些帧胶带下面压没压住内容无法判定")
    r.notes.append(f"成片：{len(frames)} 帧有字幕，{seen} 帧认出了胶带，逐帧比对了胶带下面的站点内容（借底座渲染无字幕片和无站点内容片）")


def check_film(ep: Episode, video: Path, assets: Path, results: list[RuleResult]) -> None:
    by_id = {r.id: r for r in results}
    check_one_take(ep, video, by_id["one-take"])
    check_caption_cover(ep, video, assets, by_id["caption-safe-area"])
