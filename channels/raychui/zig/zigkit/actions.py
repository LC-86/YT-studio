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
#
# 本期新做（#13，全片）。flip、cover 是新姿势：照引擎的骨架、关节角度和画法写在 zigkit/episode_poses.py，运行时注册进
# 引擎动作表，不改 engine/，引擎指纹和库都不受影响；朝左照正面动作的做法镜像姿势。双手都在身前、朝向那一侧，
# 在腰（脚下画布点上方约 117 画布像素，显示高 500）和下巴（约 178–194）之间移动，再高会被大头挡住。shrug、surprise、nod 是引擎
# 现成的动作（canvas/hero.py），用小炸画出来正常，直接登记。各动作的时刻和手位给主制作者的说明在期目录
# episodes/01-page-three/新动作说明.md。
# - flip 翻/揭：双手抓住身前一张纸的下沿，向上翻起翻过去。0.2 秒手到下沿，0.4 秒纸翻到侧立（这时换成另一面），0.6 秒
#   翻完，手举在下巴高；1.0 秒起放下。揭开盖着的纸、把卡片翻面、掀起一页。
# - cover 盖：双手从下巴高处抓住纸的上沿拉下来盖住，0.2 秒手到上沿，0.5 秒压下（再按一下），0.75 秒起松手收回。
#   盖住答案、遮住旧内容。
# - shrug 耸肩：两手摊开、挑眉，0.3 秒到位后停住。不知道、无所谓、“就这样”。
# - surprise 吃惊：双手抱头、原地小跳，0.08 秒起头边出红色“!”，0.3 秒落地。意外、发现问题。
# - nod 点头：笑着点头，约 0.22、0.67、1.12 秒点到最低，1.2 秒后停。同意、确认。
EPISODE_ACTIONS = {
    "slap": dict(clip=4.0, preview=(0.0, 0.1, 0.2, 0.3, 0.5, 1.0)),
    "flip": dict(clip=4.0, preview=(0.0, 0.2, 0.3, 0.4, 0.6, 1.5)),
    "cover": dict(clip=4.0, preview=(0.0, 0.2, 0.35, 0.5, 0.6, 1.2)),
    "shrug": dict(clip=4.0, preview=(0.0, 0.1, 0.2, 0.4, 0.8, 2.0)),
    "surprise": dict(clip=4.0, preview=(0.0, 0.08, 0.16, 0.3, 0.6, 1.2)),
    "nod": dict(clip=4.0, preview=(0.0, 0.1, 0.22, 0.45, 0.67, 1.4)),
    # 纸飞机（#13，全片只用一次）：K 章之后坐纸飞机回到第一行。姿势在 zigkit/plane_poses.py，侧身、朝飞行方向；
    # 纸飞机是挂在脚底点上的前后两层道具（parts make plane），他站在里面，手扶两翼与机身的折痕。
    # - plane_takeoff 起飞（约 1.2 秒）：站在铺在脚边的纸飞机里，0.3 秒蹲下扶住折痕，0.42 秒跳到最高，0.55 秒落回、
    #   0.75 秒蹲稳，0.9 秒起出现速度线（路线从这时起让他离地）。
    # - plane_fly 飞（约 5.5 秒）：蹲着扶住、前倾，慢慢摇摆起伏，头后有速度线；没有走路步态。
    # - plane_land 落地（约 1.2 秒）：0.2 秒随飞机触地一沉，0.6 秒松手站起，两臂张开晃两下，1 秒站稳；飞机留在脚边。
    "plane_takeoff": dict(clip=1.2, preview=(0.0, 0.2, 0.42, 0.6, 0.8, 1.1)),
    "plane_fly": dict(clip=5.5, preview=(0.0, 0.5, 1.0, 1.5, 2.0, 2.5)),
    "plane_land": dict(clip=1.2, preview=(0.0, 0.15, 0.35, 0.6, 0.8, 1.1)),
}
# 片尾结束语（频道固定资产，#13）：小炸从全景跳到镜头前，面向观众说结束语，各句配一个手势，挥手收尾。姿势写在
# zigkit/outro_poses.py，同 episode_poses.py 的做法，不改 engine/。库里没有片段，取用时当场补画；结束语里他画得大，
# 按 resolution 重画（README「画得更大」）。预览由 `zig previews` 生成（不进库清单）。各动作的时刻见 CATALOG.md。
OUTRO_ACTIONS = {
    "jump_in": dict(clip=1.5, preview=(0.1, 0.2, 0.4, 0.6, 0.85, 1.2)),
    "thumbs_up": dict(clip=2.0, preview=(0.0, 0.1, 0.2, 0.35, 0.5, 1.0)),
    "subscribe": dict(clip=2.0, preview=(0.0, 0.15, 0.3, 0.45, 0.6, 0.9)),
    "comment": dict(clip=2.0, preview=(0.0, 0.15, 0.25, 0.4, 0.6, 1.0)),
    "wave_big": dict(clip=2.0, preview=(0.0, 0.1, 0.2, 0.35, 0.5, 0.65)),
    "point_buttons": dict(clip=2.0, preview=(0.0, 0.15, 0.3, 0.45, 0.9, 1.5)),
    "press_subscribe": dict(clip=1.5, preview=(0.0, 0.15, 0.3, 0.4, 0.7, 0.8)),
}
# 取用时认的动作 = 库里的 + 本期新做的 + 片尾的；zig build、库清单只管 ACTIONS。
TAKEABLE = {**ACTIONS, **EPISODE_ACTIONS, **OUTRO_ACTIONS}

# `zig previews` 出预览图的动作（库里没有片段、当场补画的）：结束语五个、纸飞机三个
EXTRA_PREVIEWS = {**OUTRO_ACTIONS, **{k: EPISODE_ACTIONS[k] for k in ("plane_takeoff", "plane_fly", "plane_land")}}
