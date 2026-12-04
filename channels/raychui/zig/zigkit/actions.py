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

# 本期新做、未入库（01-page-three，#12）：素材单第三类第 3 项“贴”。引擎里现成的 slap（canvas/kids.py：
# 抡起手，0.3 秒时把卡片拍到身旁的纸上，按住再收回），同一个小炸、同一套笔触。库里没有它的片段，取用时当场补画；
# 登记动作目录、出预览、zig build 收进库，留给第 10 步收库判定。
EPISODE_ACTIONS = {
    "slap": dict(clip=4.0, preview=(0.0, 0.1, 0.2, 0.3, 0.5, 1.0)),
}
# 取用时认的动作 = 库里的 + 本期新做的；zig build、预览、库清单只管 ACTIONS。
TAKEABLE = {**ACTIONS, **EPISODE_ACTIONS}
