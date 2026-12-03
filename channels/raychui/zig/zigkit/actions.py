"""The actions in the library: the ones v11 used. CATALOG.md describes each for the people choosing them.

clip: seconds of the canonical clip kept in the library (frames beyond it, or that differ from it, are drawn on take).
preview: seconds into the clip shown on the preview sheet.
"""
_EVEN = (0.1, 0.3, 0.6, 1.0, 1.6, 2.4)
_FAST = (0.0, 0.1, 0.2, 0.3, 0.4, 0.5)

ACTIONS = {
    "point": dict(clip=4.0, preview=(0.0, 0.1, 0.2, 0.4, 0.8, 2.0)),
    "present": dict(clip=4.0, preview=(0.0, 0.1, 0.2, 0.4, 0.8, 2.0)),
    "talk": dict(clip=4.0, preview=_EVEN),
    "walk": dict(clip=4.0, preview=(0.0, 0.1, 0.2, 0.3, 0.4, 0.533)),
    "push": dict(clip=4.0, preview=_FAST),
    "panic": dict(clip=4.0, preview=_FAST),
    "oops": dict(clip=4.0, preview=(0.0, 0.2, 0.3, 0.6, 1.0, 1.4)),
    "think": dict(clip=4.0, preview=(0.0, 0.3, 0.4, 0.5, 0.8, 1.6)),
    "cheer": dict(clip=4.0, preview=(0.05, 0.2, 0.35, 0.5, 0.7, 1.2)),
    "wave": dict(clip=4.0, preview=_FAST),
    "idle": dict(clip=4.0, preview=_EVEN),
}
