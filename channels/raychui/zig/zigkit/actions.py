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

# 第一期（01-page-three）新做、第 10 步收库入库的动作（#14）：都出现在主编验收通过的第一期成片 v8 里，库里没有片段，
# 取用时当场补画（同片尾动作），预览由 `zig previews` 生成，目录见 CATALOG.md「第一期收进来的动作」。
# slap 是引擎里现成的画法（canvas/kids.py）；shrug、surprise、nod 也是引擎现成的（canvas/hero.py）；flip、cover 是新姿势，
# 照引擎的骨架、关节角度和画法写在 zigkit/episode_poses.py，运行时注册进引擎动作表，不改 engine/，引擎指纹和库都不受影响；
# 朝左照正面动作的做法镜像姿势。各动作的时刻和翻、盖时的手位见 CATALOG.md。
# - slap 贴：抡起手，0.3 秒时把卡片拍到身旁的纸上，按住再收回。
# - flip 翻/揭：双手抓住身前一张纸的下沿，向上翻起翻过去。0.2 秒手到下沿，0.4 秒纸翻到侧立（这时换成另一面），0.6 秒
#   翻完，手举在下巴高；1.0 秒起放下。揭开盖着的纸、把卡片翻面、掀起一页。
# - cover 盖：双手从下巴高处抓住纸的上沿拉下来盖住，0.2 秒手到上沿，0.5 秒压下（再按一下），0.75 秒起松手收回。
#   盖住答案、遮住旧内容。
# - shrug 耸肩：两手摊开、挑眉，0.3 秒到位后停住。不知道、无所谓、“就这样”。
# - surprise 吃惊：双手抱头、原地小跳，0.08 秒起头边出红色“!”，0.3 秒落地。意外、发现问题。
# - nod 点头：笑着点头，约 0.22、0.67、1.12 秒点到最低，1.2 秒后停。同意、确认。
DRAWN_ACTIONS = {
    "slap": dict(clip=4.0, preview=(0.0, 0.1, 0.2, 0.3, 0.5, 1.0)),
    "flip": dict(clip=4.0, preview=(0.0, 0.2, 0.3, 0.4, 0.6, 1.5)),
    "cover": dict(clip=4.0, preview=(0.0, 0.2, 0.35, 0.5, 0.6, 1.2)),
    "shrug": dict(clip=4.0, preview=(0.0, 0.1, 0.2, 0.4, 0.8, 2.0)),
    "surprise": dict(clip=4.0, preview=(0.0, 0.08, 0.16, 0.3, 0.6, 1.2)),
    "nod": dict(clip=4.0, preview=(0.0, 0.1, 0.22, 0.45, 0.67, 1.4)),
    # 纸飞机（第一期 #13 新做，#14 入库）：画布上隔着几行走不过去时坐纸飞机。姿势在 zigkit/plane_poses.py，侧身、朝飞行方向；
    # 纸飞机是挂在脚底点上的前后两层道具（parts make plane），他站在里面，手扶两翼与机身的折痕。
    # - plane_takeoff 起飞（约 1.2 秒）：站在铺在脚边的纸飞机里，0.3 秒蹲下扶住折痕，0.42 秒跳到最高，0.55 秒落回、
    #   0.75 秒蹲稳，0.9 秒起出现速度线（路线从这时起让他离地）。
    # - plane_fly 飞（约 5.5 秒）：蹲着扶住、前倾，慢慢摇摆起伏，头后有速度线；没有走路步态。
    # - plane_land 落地（约 1.2 秒）：0.2 秒随飞机触地一沉，0.6 秒松手站起，两臂张开晃两下，1 秒站稳；飞机留在脚边。
    "plane_takeoff": dict(clip=1.2, preview=(0.0, 0.2, 0.42, 0.6, 0.8, 1.1)),
    "plane_fly": dict(clip=5.5, preview=(0.0, 0.5, 1.0, 1.5, 2.0, 2.5)),
    "plane_land": dict(clip=1.2, preview=(0.0, 0.15, 0.35, 0.6, 0.8, 1.1)),
}
# 片尾结束语（频道固定资产，#13 做、#14 入库）：小炸从全景跳到镜头前，面向观众说结束语，各句配一个手势，挥手收尾。姿势写在
# zigkit/outro_poses.py，同 episode_poses.py 的做法，不改 engine/。库里没有片段，取用时当场补画；结束语里他画得大，
# 按 resolution 重画（README「画得更大」）。预览由 `zig previews` 生成（不进库清单）。各动作的时刻见 CATALOG.md。
# thumbs_up、subscribe 已被 point_buttons、press_subscribe 取代，没出现在第一期成片里；按收库记录，待主编确认后从库代码撤掉。
OUTRO_ACTIONS = {
    "jump_in": dict(clip=1.5, preview=(0.1, 0.2, 0.4, 0.6, 0.85, 1.2)),
    "thumbs_up": dict(clip=2.0, preview=(0.0, 0.1, 0.2, 0.35, 0.5, 1.0)),
    "subscribe": dict(clip=2.0, preview=(0.0, 0.15, 0.3, 0.45, 0.6, 0.9)),
    "comment": dict(clip=2.0, preview=(0.0, 0.15, 0.25, 0.4, 0.6, 1.0)),
    "wave_big": dict(clip=2.0, preview=(0.0, 0.1, 0.2, 0.35, 0.5, 0.65)),
    "point_buttons": dict(clip=2.0, preview=(0.0, 0.15, 0.3, 0.45, 0.9, 1.5)),
    "press_subscribe": dict(clip=1.5, preview=(0.0, 0.15, 0.3, 0.4, 0.7, 0.8)),
}
# 取用时认的动作 = 库里有片段的 + 当场补画的 + 片尾的；zig build、库清单只管 ACTIONS。
TAKEABLE = {**ACTIONS, **DRAWN_ACTIONS, **OUTRO_ACTIONS}

# `zig previews` 出预览图的动作：库里没有片段、当场补画的全部动作（第一期收进来的、纸飞机、片尾结束语）
EXTRA_PREVIEWS = {**OUTRO_ACTIONS, **DRAWN_ACTIONS}
