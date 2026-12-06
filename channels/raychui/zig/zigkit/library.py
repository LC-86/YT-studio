"""The library: canonical clips of every action and facing, drawn once into $RAYCHUI_MEDIA_ROOT/zig/frames.

Frames are stored by fingerprint (a hash of everything the engine draws), so a frame any track needs is reused when
the library already holds the identical picture and drawn otherwise. media.sha256 (in Git, `shasum -a 256` format,
paths relative to $RAYCHUI_MEDIA_ROOT) is the manifest; a library file that is missing or differs is an error.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
from multiprocessing import get_context
from pathlib import Path

from PIL import Image

from . import draw, track
from .actions import ACTIONS, EXTRA_PREVIEWS

HERE = Path(__file__).resolve().parents[1]
MANIFEST = HERE / "media.sha256"
FOLDER = "zig/frames"
CLIPS = HERE / "library" / "clips.json"
PREVIEWS = HERE / "previews"
PAPER = (250, 246, 236)


def media_frames() -> Path:
    root = os.environ.get("RAYCHUI_MEDIA_ROOT")
    if not root:
        raise SystemExit("set RAYCHUI_MEDIA_ROOT (the channel media folder; the library lives in its zig/ folder)")
    return Path(root) / "zig" / "frames"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_manifest() -> dict:
    """{fingerprint: sha256} from media.sha256."""
    if not MANIFEST.exists():
        raise SystemExit(f"no library manifest at {MANIFEST}; run `zig build`")
    out = {}
    for line in MANIFEST.read_text().splitlines():
        digest, rel = line.split("  ", 1)
        out[Path(rel).stem] = digest
    return out


def library_engine() -> str:
    return json.loads(CLIPS.read_text())["engine"] if CLIPS.exists() else ""


# ---------- parallel engine passes ----------
def _pool():
    return get_context("fork").Pool(max(1, (os.cpu_count() or 2) - 1))


def record_all(states):
    if len(states) < 64:
        return [draw.record(s) for s in states]
    with _pool() as pool:
        return pool.map(draw.record, states, chunksize=16)


def _save(job):
    state, dest, resolution = job
    draw.save(state, Path(dest), resolution)


def render_all(jobs, resolution: float = 1.0):
    jobs = [(s, str(d), resolution) for s, d in jobs]
    if len(jobs) < 8:
        for j in jobs:
            _save(j)
        return
    with _pool() as pool:
        pool.map(_save, jobs, chunksize=4)


# ---------- library ----------
class Library:
    def __init__(self):
        self.dir = media_frames()
        self.frames = read_manifest()
        if library_engine() != draw.ENGINE_ID.hex():
            raise SystemExit("the library was built with a different engine; run `zig build`")
        self._checked = set()

    def file(self, fp: str) -> Path | None:
        """The library file for a fingerprint, checked against the manifest; None if the library has no such frame."""
        digest = self.frames.get(fp)
        if digest is None:
            return None
        path = self.dir / f"{fp}.png"
        if fp not in self._checked:
            if not path.exists():
                raise SystemExit(f"library file missing: {path}; run `zig build` to draw it again")
            if sha256(path) != digest:
                raise SystemExit(f"library file differs from the manifest: {path}; run `zig build` to draw it again")
            self._checked.add(fp)
        return path


def _link(src: Path, dest: Path) -> None:
    if dest.exists():
        return
    try:
        os.link(src, dest)
    except OSError:
        shutil.copyfile(src, dest)


def take(doc: dict, out: Path) -> dict:
    """Resolve a track into out/zig.json and out/frames/<fingerprint>.png (library frames linked, the rest drawn)."""
    draw.require_raqm()
    lib = Library()
    res = track.resolve(doc, record_all)
    frames_dir = out / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    source, todo = {}, {}
    large = res.resolution != 1  # drawn larger than the library: every frame is drawn, under its own name
    for state, rec in zip(res.states, res.records):
        fp = rec.fingerprint
        if fp in source:
            continue
        src = None if large else lib.file(fp)
        if src is not None:
            _link(src, frames_dir / f"{fp}.png")
            source[fp] = "library"
        else:
            source[fp] = "drawn"
            if not (frames_dir / f"{_stem(fp, res.resolution)}.png").exists():
                todo[fp] = state
    render_all([(s, frames_dir / f"{_stem(fp, res.resolution)}.png") for fp, s in todo.items()], res.resolution)
    doc_out = _describe(res, source)
    (out / "zig.json").write_text(json.dumps(doc_out, indent=1, ensure_ascii=False) + "\n")
    return doc_out


def _stem(fp: str, resolution: float) -> str:
    """Frame file name: the fingerprint (the same picture as the library's), marked with the resolution if larger."""
    return fp if resolution == 1 else f"{fp}@{resolution:g}x"


def _describe(res: track.Resolved, source: dict) -> dict:
    k = res.sprite_scale
    r = res.resolution
    actions = []
    for i, e in enumerate(res.entries):
        own = [j for j, o in enumerate(res.owners) if o == i]
        if e.timed:
            own = [n - res.first for n in track._credited(res, i)]
        x0 = res.x[own[0] - 1] if own and own[0] else 0.0
        y0 = res.y[own[0] - 1] if own and own[0] else 0.0
        settle = track._settle(res, i)
        upto = settle[-1] - res.first if settle else (own[-1] if own else None)
        moved = (round((res.x[upto] - x0) * k, 3), round((res.y[upto] - y0) * k, 3)) if own else (0.0, 0.0)
        a = dict(action=e.action, facing=e.facing, start=e.start, end=e.end, firstFrame=e.first,
                 lastFrame=e.last, moved=moved)
        if settle:  # the last frame of his settling after the walk (README: settleLast)
            a["settleLast"] = settle[-1]
        if e.timed:
            a["gait"] = _gait_report(e, k)
        actions.append(a)
    frames = []
    for n, (i, rec) in enumerate(zip(res.owners, res.records)):
        e = res.entries[i]
        hands = {s: list(v) if r == 1 else [round(c * r, 3) for c in v] for s, v in rec.hands.items()}
        frames.append(dict(frame=res.first + n, file=f"frames/{_stem(rec.fingerprint, r)}.png",
                           source=source[rec.fingerprint], action=e.action, facing=e.facing, x=round(res.x[n] * k, 3),
                           y=round(res.y[n] * k, 3), hands=hands))
    if r == 1:
        return dict(fps=res.fps, firstFrame=res.first, spriteScale=k,
                    sprite=dict(width=draw.SIZE[0], height=draw.SIZE[1], anchor=list(draw.ANCHOR)),
                    actions=actions, frames=frames)
    # Drawn larger: the sprite, its anchor and the hands are in the larger sprite's px, and spriteScale is canvas px
    # per larger sprite px, so it is placed exactly as the library sprite would be (README: "resolution").
    w, h = draw.sprite_size(r)
    return dict(fps=res.fps, firstFrame=res.first, spriteScale=k / r, resolution=r,
                sprite=dict(width=w, height=h, anchor=[round(c, 3) for c in draw.sprite_anchor(r)]),
                actions=actions, frames=frames)


def _gait_report(e: track.Entry, k: float) -> dict:
    """A timed walk's fitted gait, in canvas px: steps per second, px per step, the speed his steps cover, the speed
    the route asks for, and whether he slides (his steps miss the distance by more than the tolerance)."""
    secs = e.end - e.start
    cadence = 2 * e.fit["rate"]
    speed = e.fit["travel"] * k / secs
    return dict(cadence=round(cadence, 3), stride=round(speed / cadence, 2), swing=round(e.fit["swing"], 3),
                speed=round(speed, 2), needed=round(e.distance * k / secs, 2),
                slide=abs(1 - e.fit.get("scale", 1.0)) > track.SLIDE_TOLERANCE)


# ---------- build / verify ----------
def build() -> dict:
    """Draw every action's canonical clip, both facings, into the media folder; rewrite manifest, clips and previews."""
    draw.require_raqm()
    frames_dir = media_frames()
    frames_dir.mkdir(parents=True, exist_ok=True)
    clips, todo = {}, {}
    for name, spec in ACTIONS.items():
        for facing in track.FACING:
            doc = dict(end=spec["clip"], actions=[dict(at=0.0, action=name, facing=facing)])
            res = track.resolve(doc, record_all)
            fps_list = [r.fingerprint for r in res.records]
            clips[f"{name}:{facing}"] = dict(action=name, facing=facing, seconds=spec["clip"], frames=fps_list)
            for s, fp in zip(res.states, fps_list):
                if not (frames_dir / f"{fp}.png").exists():
                    todo.setdefault(fp, s)
    render_all([(s, frames_dir / f"{fp}.png") for fp, s in todo.items()])
    used = sorted({fp for c in clips.values() for fp in c["frames"]})
    MANIFEST.write_text("".join(f"{sha256(frames_dir / f'{fp}.png')}  {FOLDER}/{fp}.png\n" for fp in used))
    CLIPS.parent.mkdir(parents=True, exist_ok=True)
    CLIPS.write_text(json.dumps(dict(engine=draw.ENGINE_ID.hex(), fps=30, clips=clips), indent=1) + "\n")
    _previews(clips, frames_dir)
    return dict(clips=len(clips), frames=len(used), drawn=len(todo))


def verify() -> list[str]:
    """Problems with the media folder against the manifest (empty when everything matches)."""
    frames_dir = media_frames()
    frames = read_manifest()
    problems = []
    if library_engine() != draw.ENGINE_ID.hex():
        problems.append("the library was built with a different engine")
    for fp, digest in frames.items():
        path = frames_dir / f"{fp}.png"
        if not path.exists():
            problems.append(f"missing {path}")
        elif sha256(path) != digest:
            problems.append(f"differs {path}")
    clips = json.loads(CLIPS.read_text())["clips"]
    for key, clip in clips.items():
        lost = [fp for fp in clip["frames"] if fp not in frames]
        if lost:
            problems.append(f"clip {key} uses {len(lost)} frames not in the manifest")
    return problems


def _previews(clips: dict, frames_dir: Path) -> None:
    """One sheet per action: facing right on top, left below, at the times listed in actions.py."""
    PREVIEWS.mkdir(parents=True, exist_ok=True)
    cw, ch = draw.SIZE[0] // 3, draw.SIZE[1] // 3
    for name, spec in ACTIONS.items():
        times = spec["preview"]
        sheet = Image.new("RGB", (cw * len(times), ch * 2), PAPER)
        for row, facing in enumerate(track.FACING):
            fps_list = clips[f"{name}:{facing}"]["frames"]
            for col, t in enumerate(times):
                im = Image.open(frames_dir / f"{fps_list[round(t * 30)]}.png").convert("RGBA")
                cell = Image.new("RGBA", im.size, PAPER + (255,))
                cell.alpha_composite(im)
                sheet.paste(cell.convert("RGB").resize((cw, ch), Image.LANCZOS), (col * cw, row * ch))
        sheet.quantize(64).save(PREVIEWS / f"{name}.png", optimize=True)


def extra_previews() -> list[str]:
    """Preview sheets of the actions drawn on take (no clips in the library: the ones taken in from episode 01, the paper
    plane's, the outro's): drawn on the spot, laid out as _previews does."""
    draw.require_raqm()
    PREVIEWS.mkdir(parents=True, exist_ok=True)
    cw, ch = draw.SIZE[0] // 3, draw.SIZE[1] // 3
    written = []
    for name, spec in EXTRA_PREVIEWS.items():
        times = spec["preview"]
        sheet = Image.new("RGB", (cw * len(times), ch * 2), PAPER)
        for row, facing in enumerate(track.FACING):
            res = track.resolve(dict(end=spec["clip"], actions=[dict(at=0.0, action=name, facing=facing)]), record_all)
            for col, t in enumerate(times):
                im = draw.render(res.states[round(t * 30)])
                cell = Image.new("RGBA", im.size, PAPER + (255,))
                cell.alpha_composite(im)
                sheet.paste(cell.convert("RGB").resize((cw, ch), Image.LANCZOS), (col * cw, row * ch))
        sheet.quantize(64).save(PREVIEWS / f"{name}.png", optimize=True)
        written.append(name)
    return written
