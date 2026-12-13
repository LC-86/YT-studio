"""判定口径里的全部阈值。每个数为什么取这个值写在旁边；改动要同步 README「判定口径」并重跑 v11 与违规样例。

60 fps；画面尺寸取自本期 route.json 的 `frame`（不写为 1280×720）。“画面像素”指成片上的像素，“画布像素”指 3200×1800 画布上的像素。

折算：下面单位是“画面像素”的数（像素/秒、像素、画面宽的几分之几对应的像素）都按 720 高定义，实际使用时乘 k = 画面高 / 720
（Episode.k；面积类乘 k²）。镜头 scale 的含义不变（画布 1 像素对画面 1 像素），同样取景在 1080 高里 scale 乘 1.5，
画面像素量也随之乘 1.5。秒、比例、倍率、画布像素、颜色差这类阈值与画面尺寸无关，不折算。

                                   720 高    1080 高（k = 1.5）
  STILL_PAN_SPEED（像素/秒）         30         45
  STILL_PAN_PX（像素）               32         48
  FOLLOW_PAN_PX（像素）             160        240
  视频部分（checkkit/video.py）：BAND 240→360，TAPE_TOP_MIN 500→750，TAPE_PAD_X/Y 28/10→42/15，
  MISMATCH_PX 50→112.5（面积，乘 k²）。
"""

# ---------- 镜头怎样算在动 ----------
# 镜头静止：平移慢于 30 画面像素/秒且缩放慢于每秒 2%。v11 里镜头缓停时的尾巴和 3.2–5.6 秒的轻微漂移都在这以下。
# 前两项和画布底座 stage/src/camera.ts 是同一口径（这边独立重算），改一边要改另一边
STILL_PAN_SPEED = 30.0
STILL_ZOOM_SPEED = 0.02

# 一次镜头移动（两次静止之间）离起点最远时，平移不到 32 画面像素（画面宽的 1/40）、缩放不到 2%：算没动，不追究原因。
STILL_PAN_PX = 32.0
STILL_ZOOM = 0.02
# 平移达到 160 画面像素（画面宽的 1/8）就是“镜头去别处”，必须是小炸走过去、镜头跟。
FOLLOW_PAN_PX = 160.0
SWEEP_PAN_SPEED_720 = 135.0


def format_element_id(station_id: str, elem_id: str) -> str:
    return elem_id


# 推近/拉远时画面中心也会挪；终点画面有 85% 落在起点画面里（拉远反之）就仍算推拉，不算平移。
ZOOM_CONTAIN = 0.85
# 镜头跟走：这次移动里小炸沿镜头方向走出的距离至少是镜头移动距离的 1/4（v11 最少的一次是去收尾站，0.36）。
FOLLOW_SHARE = 0.25
# 小炸算走动了：这段时间在做 walk，或脚底累计移动至少 20 画布像素。
ZIG_MOVED_PX = 20.0
WALK_ACTIONS = {"walk"}

# 什么动作能让镜头推近、拉远。章程：他指，镜头推近；他退开（走动），镜头拉远。
# v11 收尾的全景拉远发生在小炸挥手时，按 v11 把 wave、cheer 也算作拉远的原因。
PUSH_IN_ACTIONS = {"point", "present", "push"}
PULL_OUT_ACTIONS = {"wave", "cheer"}
# 什么都不做的动作：不能作为任何镜头移动或内容显现的原因。
IDLE_ACTIONS = {"idle"}

# ---------- 不切镜 ----------
# 相邻两帧的画面在画布上重合不到 3/4，就是切镜（v11 相邻帧最少重合 98%）。
CUT_MIN_OVERLAP = 0.75

# ---------- 小炸先到 ----------
# 镜头的落点站点：画面里占比最大、且占满画面至少一半的站点；拉到全景时没有落点站点。
FOCUS_SHARE = 0.5
# 镜头“到达”= 落点换成新站点后镜头第一次停稳。小炸“到达”= 脚底进入该站点的 region。
# 小炸最多可以晚到这么多秒。v11 有两处镜头先停稳、小炸随后走进：类比站晚 0.55 秒、收尾站晚 0.90 秒，
# 按主编认可的 v11 取 1 秒。要按字面“不晚于”执行就改成 0，同时 v11 这两处会不通过。
ARRIVE_LAG = 1.0

# ---------- 停住阅读 ----------
# 停住阅读：口播停下至少 0.5 秒（词与词之间、开头前、结尾后），并且镜头静止的那些帧。
# 0.5 秒以下是换气，v11 里句中停顿都在 0.5 秒以下。
READING_GAP = 0.5
# 小炸在画内：精灵外框至少一半在画面里。
ZIG_IN_FRAME = 0.5

# ---------- 内容显现 ----------
# 显现时小炸离该站点 region 不超过这么远（画布像素，取小炸显示高度的倍数），或正朝该站点走。
REVEAL_REACH_HEIGHTS = 1.0

# ---------- 字幕安全区 ----------
# v11 的字幕安全区按三行胶带定（约 210 画面像素），一句超过三行就压出了安全区。
CAPTION_MAX_LINES = 3

# ---------- 观感（check look，以下像素按 1080 高定义） ----------
LOOK_MIN_SECONDS = 20.0  # 短于 20 秒的样本不足以计算节奏和分位数。
LOOK_HEIGHT_MEDIAN = (570, 660)  # 第一期 600 px，允许 -5% 到 +10%。
LOOK_SMALL_HEIGHT = (500, 0.10)  # 第一期 6.2% 的静止帧低于 500 px。
LOOK_TINY_HEIGHT = (450, 0.01)  # 第一期 0.1% 的静止帧低于 450 px。
LOOK_TURN_SPAN = 0.25  # 原型用四分之一秒量方向变化。
LOOK_TURN_SPEED = 135  # 第一期按 135 px/s 和 60° 识别急拐弯，共 0 次。
LOOK_TURN_ANGLE = 60
LOOK_MAX_TURNS = 0
LOOK_FIT_SPAN = 0.5  # 原型拟合窗口 31 帧（含两端）。
LOOK_MAX_P95 = 3  # 第一期全片 1.3 px，最差 60 秒 2.8 px。
LOOK_MAX_P99 = 8  # 第一期全片 3.7 px，最差 60 秒 7.6 px。
LOOK_MAX_DEVIATION = 20  # 第一期最大 18.6 px。

LOOK_EVENTS_PER_MINUTE = (20, 36)  # 第一期 30，预留上下浮动。
LOOK_EVENT_BUSY = 0.6  # 第一期原型中每个事件计 0.6 秒活动。
LOOK_ACTION_BUSY = 1.2  # 第一期原型中每个非 talk/idle 动作最多计 1.2 秒活动。
LOOK_MAX_STILL_SECONDS = 5  # 第一期最长 4.4 秒。
LOOK_MAX_STILL_SHARE = 0.45  # 第一期约 30%。
# 实测在所查范围计种类，过程型按类别计。每分钟种类和 0.4 秒门槛由分镜自查执行。
LOOK_MIN_MODES = 4  # 第一期全片 7 种。
LOOK_MAX_MODE_SHARE = 0.50  # 第一期最多的一种约占 31%。
LOOK_MIN_PROCESS_SHARE = 0.50  # 第一期过程型约占 60%。
LOOK_MIN_TRIGGER_KINDS = 4  # 第一期 11 种。
LOOK_MAX_POINT_PRESENT_SHARE = 0.65  # 第一期约 55%。
# 第一期按正片 route.sfx 计为每分钟 2.5 个。以下标准按主编要求增加层次、控制密度。
LOOK_SFX_PER_MINUTE = (3, 5)
LOOK_MIN_SFX_GAP = 1.0
LOOK_MAX_SFX_GAP = 25.0
LOOK_MAX_SAME_SFX_PER_MINUTE = 2
LOOK_SFX_EVENT_RADIUS = 0.3
LOOK_MAX_SFX_EVENT_SHARE = 0.35
LOOK_SILENCE_DB = -40  # 给成片时量静音：低于 -40 dBFS 算没声（主编 v6 意见「声音有一段空白」那段 1.5 秒在这个电平下量得出）
LOOK_MAX_MID_SILENCE = 0.8  # 正片中段（口播第一个词到最后一个词之间）最长静音
