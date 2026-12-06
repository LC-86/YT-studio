"""Draw one Zig frame with the vendored engine, exactly as v11's scripts/render_zig.py did.

A frame is fully described by a State: film time, the current act (and the one before it, which it blends out of),
the engine facing and vx. `record` runs the engine without rasterising and returns a fingerprint of every draw call,
so two States with the same fingerprint give the same pixels; `render` produces the 644 x 874 RGBA sprite.
"""
from __future__ import annotations

import hashlib
import math
import os
import sys
from pathlib import Path
from typing import NamedTuple

ENGINE = Path(__file__).resolve().parents[1] / "engine"
sys.path.insert(0, str(ENGINE))

import numpy as np  # noqa: E402
from PIL import Image, ImageFont, features  # noqa: E402

from canvas import hero, kids  # noqa: E402
from canvas.hero import ACTS, BLEND  # noqa: E402,F401
from . import episode_poses  # noqa: E402,F401  this episode's new acts (flip, cover), registered in ACTS
from . import plane_poses  # noqa: E402,F401  the paper plane (plane_takeoff, plane_fly, plane_land), in ACTS
from . import outro_poses  # noqa: E402  the outro's acts (jump_in, point_buttons, press_subscribe, comment, wave_big), in ACTS
from doodle.engine import SS, H, Painter, W  # noqa: E402

# v11 render settings (scripts/render_zig.py). The sprite and its anchor are what v11's ZigActor placed on the canvas.
CX, GY, SC, SEED, DESIGN = W / 2, 1000.0, 2.8, 3, "Z"
CROP = (671, 176, 1315, 1050)
SIZE = (CROP[2] - CROP[0], CROP[3] - CROP[1])  # 644 x 874
ANCHOR = (322, 849)  # v11 ZigActor: feet point in sprite px (x = width / 2, y = feetY)
PAINTER_TIME = 5.0  # frozen painter time, as in v11
WALK_VX = 220

# Front-view acts turn left by mirroring the pose (arms, legs, lean, head tilt). The head, face and hair are drawn
# exactly as when facing right, so the character's look does not change. Side-view acts use the engine's own facing.
_SWAP = (("uaL", "uaR"), ("faL", "faR"), ("thL", "thR"), ("shL", "shR"))


def _mirrored(fn):
    def act(u):
        pose, face, view, extras = fn(u)
        if view == "front":
            pose = dict(pose)
            for a, b in _SWAP:
                pose[a], pose[b] = pose[b], pose[a]
            pose["lean"], pose["head"] = -pose["lean"], -pose["head"]
        return pose, face, view, extras
    return act


# Walking gait: the engine's walk is a leg cycle of RATE cycles/s (two steps each) swinging the thighs AMP radians
# either way. A faster walk takes quicker and longer steps: gait_act() builds the same walk with another rate and
# swing (arms and hip bob scale with the swing), so the planted foot can keep pace with the speed the route asks for.
WALK_GAIT = (1.5, 0.42)  # canvas/hero.py walk()


def _gait(rate: float, amp: float):
    k = amp / WALK_GAIT[1]

    def walk(u):
        return hero._p(**hero._cycle(u, rate, amp, .55, .38 * k, .05, 7 * k)), hero._f(), "side", []
    return walk


def gait_act(rate: float, amp: float) -> str:
    """Engine act name for a walk at this rate (cycles/s) and thigh swing (rad); the library walk is plain 'walk'."""
    rate, amp = round(rate, 3), round(amp, 3)
    if (rate, amp) == WALK_GAIT:
        return "walk"
    name = f"walk@{rate:.3f}/{amp:.3f}"
    ensure_act(name)
    return name


def ensure_act(name: str) -> None:
    """Register a derived act (mirrored front act, walk gait) in the engine, in whichever process draws it."""
    if name in ACTS:
        return
    if name.startswith("walk@"):
        rate, amp = name[5:].split("/")
        ACTS[name] = _gait(float(rate), float(amp))
    elif name.endswith(":left"):
        ACTS[name] = _mirrored(ACTS[name[:-5]])
    else:
        raise KeyError(f"unknown engine act {name!r}")


def view_of(act: str) -> str:
    return ACTS[act](0.5)[2]


def engine_act(action: str, facing: int) -> str:
    """Engine act name for an action and facing (+1 right, -1 left)."""
    if facing > 0 or view_of(action) == "side":
        return action
    name = f"{action}:left"
    ensure_act(name)
    return name


class State(NamedTuple):
    t: float  # film seconds
    acts: tuple  # ((t0, engine act), ...): the current act last, optionally preceded by the one it blends out of
    facing: int  # engine facing of the current act
    vx: float


def _engine_id() -> bytes:
    h = hashlib.sha256(repr((CX, GY, SC, SEED, DESIGN, CROP, PAINTER_TIME, "paperize-v11")).encode())
    for f in sorted(ENGINE.rglob("*")):
        if f.is_file() and f.suffix in (".py", ".ttf"):
            h.update(f.relative_to(ENGINE).as_posix().encode() + b"\0" + f.read_bytes())
    return h.digest()


ENGINE_ID = _engine_id()


def require_raqm():
    if not features.check("raqm"):
        raise SystemExit("Pillow has no raqm text layout (libfribidi not found). v11 laid out the thinking '?' with raqm; "
                         "on macOS run through channels/raychui/zig/zig, which adds Homebrew's lib folder.")


# ---------- fingerprint ----------
def _norm(x):
    if isinstance(x, float):
        return round(x, 3)
    if isinstance(x, (list, tuple)):
        return tuple(_norm(i) for i in x)
    if isinstance(x, ImageFont.FreeTypeFont):
        return ("font", os.path.basename(x.path), x.size, x.index, int(x.layout_engine))
    return x


class _Recorder:
    """Stands in for ImageDraw: hashes every draw call instead of rasterising it."""

    def __init__(self):
        self.h = hashlib.sha256(ENGINE_ID)

    def _call(self, name):
        def call(*args, **kw):
            self.h.update(repr((name, _norm(args), _norm(sorted(kw.items())))).encode())
        return call

    def __getattr__(self, name):
        if name in ("line", "ellipse", "polygon", "text"):
            return self._call(name)
        raise AttributeError(name)


class Recorded(NamedTuple):
    fingerprint: str
    view: str
    feet: dict  # {"L": (x, y), "R": (x, y)} sprite px
    knees: dict  # {"L": radians, "R": radians}: how far each knee is bent (0 = straight leg)
    hands: dict  # {"L": (x, y), "R": (x, y)} sprite px


def _bend(leg) -> float:
    (hx, hy), (kx, ky), (fx, fy) = leg
    a = math.atan2(kx - hx, ky - hy) - math.atan2(fx - kx, fy - ky)
    return abs(math.atan2(math.sin(a), math.cos(a)))


def _to_sprite(pt):
    x, y = pt
    return (round(CX + (x - CX) * SC - CROP[0], 3), round(GY + (y - GY) * SC - CROP[1], 3))


def _draw(p, s: State):
    for _, name in s.acts:
        ensure_act(name)
    if plane_poses.draws_plane(s.acts, s.t):
        # No ground shadow under the paper plane: kids.kid() draws it as the only black alpha-.08 poly, so skip that
        # one call (engine untouched; every other frame, and its fingerprint, is unchanged).
        orig_poly = p.poly
        p.poly = lambda pts, c, a=1.0, seed=3: None if (c == (0, 0, 0) and a == .08) else orig_poly(pts, c, a, seed)
    try:
        info = kids.kid(p, s.t, CX, GY, list(s.acts), design=DESIGN, facing=s.facing, vx=s.vx, seed=SEED, scale=SC)
    finally:
        p.__dict__.pop("poly", None)
    # The outro's acts add a few strokes on top (a thumb, a finger, a speech bubble); every other act draws nothing
    # here, so its fingerprint and pixels are unchanged.
    outro_poses.overlay(p, s, info, CX, GY, SC)
    return info


def record(s: State) -> Recorded:
    p = Painter(Image.new("RGBA", (1, 1)), PAINTER_TIME)
    rec = _Recorder()
    p.d = rec
    limbs = []
    orig = kids._limb

    def spy(*a):
        out = orig(*a)
        limbs.append(out)
        return out

    kids._limb = spy  # kid() builds the legs (L, R) first, then the arms
    try:
        info = _draw(p, s)
    finally:
        kids._limb = orig
    feet = {"L": _to_sprite(limbs[0][2]), "R": _to_sprite(limbs[1][2])}
    knees = {"L": _bend(limbs[0]), "R": _bend(limbs[1])}
    hands = {k: _to_sprite(v) for k, v in info["hands"].items()}
    return Recorded(rec.h.hexdigest()[:24], info["view"], feet, knees, hands)


# ---------- raster ----------
def render(s: State) -> Image.Image:
    img = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
    _draw(Painter(img, PAINTER_TIME), s)
    return _paperize(img.resize((W, H), Image.LANCZOS).crop(CROP))


def _paperize(im: Image.Image) -> Image.Image:
    """v11: turn opaque white fills (face, hands, teeth) into paper so Zig sits in the page, not on a sticker."""
    arr = np.array(im)
    rgb = arr[..., :3].astype(np.int16)
    a = arr[..., 3]
    mn = rgb.min(axis=2)
    mx = rgb.max(axis=2)
    mask = (mn > 220) & ((mx - mn) < 28) & (a > 0)
    paper = np.array([250, 246, 236], np.uint8)
    strength = np.clip((mn.astype(np.float32) - 200) / 55.0, 0, 1)
    chroma = (mx - mn).astype(np.float32)
    fill = mask | ((mn > 200) & (chroma < 22) & (a > 0))
    k = np.where(fill, strength, 0).astype(np.float32)[..., None]
    arr[..., :3] = np.clip(rgb * (1 - k) + paper.astype(np.float32) * k, 0, 255).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


# ---------- drawn larger ----------
# A sprite drawn `resolution` times the library size (README: "resolution"), for Zig shown large (the outro's
# foreground). The engine draws him exactly as for the library (same scale SC, so the same pen weights, which
# canvas/kids.py thins with the drawing scale); one more transform outside the engine's own maps the library sprite's
# frame onto a canvas `resolution` times as big, so every stroke, its width and its wobble scale together and the
# picture is the library sprite at a higher resolution, not the library sprite enlarged. resolution 1 is the library.
def sprite_size(resolution: float = 1.0) -> tuple[int, int]:
    return SIZE if resolution == 1 else (round(SIZE[0] * resolution), round(SIZE[1] * resolution))


def sprite_anchor(resolution: float = 1.0) -> tuple[float, float]:
    return ANCHOR if resolution == 1 else (ANCHOR[0] * resolution, ANCHOR[1] * resolution)


def render_large(s: State, resolution: float) -> Image.Image:
    w, h = sprite_size(resolution)
    img = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
    p = Painter(img, PAINTER_TIME)
    # Painter maps world (x, y) to image px ((x, y) * SS) with its default camera; this push takes the library
    # crop's corner to the origin and scales by `resolution`, outside every transform the engine pushes.
    p.push(CROP[0], CROP[1], resolution, -CROP[0], -CROP[1])
    _draw(p, s)
    return _paperize(img.resize((w, h), Image.LANCZOS))


def save(s: State, dest: Path, resolution: float = 1.0) -> None:
    im = render(s) if resolution == 1 else render_large(s, resolution)
    assert im.size == sprite_size(resolution), im.size
    tmp = dest.with_name(dest.name + f".{os.getpid()}.tmp")
    im.save(tmp, format="PNG", optimize=False)
    os.replace(tmp, dest)


