"""整期成片的碰边与字幕基线。复用规则 7 的对照片渲染和解码。"""
from pathlib import Path

from . import video as V
from .episode import Episode, FPS
from .film import check_caption_cover
from .report import RuleResult
from .rules import runs


def edge_segments(frames, front_start=None):
    touch, empty = [], set()
    count = 0
    for i, frame in enumerate(frames):
        count += 1
        if front_start is not None and i / FPS >= front_start:
            continue
        ink = frame < 95
        if not ink.any():
            empty.add(i)
        elif ink[0].any() or ink[-1].any() or ink[:, 0].any() or ink[:, -1].any():
            touch.append(i)
    bad, allowed = [], []
    for run in runs(touch):
        crossing = run[0]-1 in empty or run[-1]+1 in empty
        target = allowed if crossing and len(run) <= 0.75 * FPS else bad
        target.append([run[0], run[-1]])
    return count, bad, allowed


def check(a):
    ep = Episode.load(Path(a.data))
    video = Path(a.video)
    assets = Path(a.assets) if a.assets else ep.data_dir / "assets"
    info = V.probe(video)
    if ((info.width, info.height, info.frames) != (ep.frame_w, ep.frame_h, ep.n_frames)
            or abs(info.fps - FPS) > .01):
        return {"check": a.cmd, "passed": False, "detail": "成片尺寸、帧率或帧数与整期数据不一致"}
    if a.cmd == "tape":
        r = RuleResult("caption-safe-area", 7, "字幕遮挡")
        check_caption_cover(ep, video, assets, r)
        return {"check": "字幕遮挡", "passed": r.status == "pass", "detail": "；".join(r.notes),
                "problems": [f"{p.when()} {p.message}" for p in r.problems]}

    _, bare = V.caption_free_variants(ep.data_dir)
    bare["layout.json"]["decor"] = []
    movie = V.render_variant(bare, assets, "edges")
    frames = V.read_frames(movie, "null", ep.frame_w, ep.frame_h, 1)
    count, bad, allowed = edge_segments(frames, ep.front_start)
    return {"check": "小炸碰边", "passed": count == ep.n_frames and not bad, "problems": bad,
            "allowed": allowed, "detail": f"已检查 {count}/{ep.n_frames} 帧，碰边 {len(bad)} 段，出入画放行 {len(allowed)} 段"}
