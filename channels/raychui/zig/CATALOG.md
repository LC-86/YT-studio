# 小炸动作目录

动作库里的动作，都是 v11 用过的。取用方法见 [README.md](README.md)。每张预览上排朝右、下排朝左，从动作开始依次取 6 个时刻。

所有动作都能调：`facing`（`right` / `left`）、开始时间 `at`、长度 `duration`（秒，或由下一个动作的 `at` 决定）。行走另有 `distance` 和 `dy`。相邻两个动作之间有 0.22 秒的姿势过渡，由取用自动生成。

正面动作朝左时只镜像姿势（手臂、腿、身体和头的倾斜），头发、眼镜、龅牙、耳朵照朝右时原样画，形象不变。走和推是侧身动作，朝左由引擎直接画侧身朝左。

| 动作 | 预览 | 适用场合 | 可调参数 | 说明 |
|---|---|---|---|---|
| `point` 指 | ![point](previews/point.png) | 指向纸上的东西、按下或点击、让内容显现；加笔道具就是“写” | facing、duration | 手臂 0.35 秒弹出，约 1 秒后定住。v11：写标题 0–1.5 s、按胶带 2.9 s、画箭头 13.5 s、点 Install 23.1 s、写 01 02 03 31.9 s |
| `present` 展示 | ![present](previews/present.png) | 举起或亮出一样东西、把东西贴上去、看着东西出现 | facing、duration | 两臂张开，做动作的手抬到肩高，0.35 秒弹出。手里的东西由画布层挂在 `hands` 上。v11：贴胶带 1.5 s、展示 app 5.0 s、举手机 11.1 s、贴更新 19.9 s、看着它落下 25.0 s |
| `talk` 讲话 | ![talk](previews/talk.png) | 面向观众讲解，一手比划 | facing、duration | 嘴随全片时间开合。v11：介绍 app 3.7 s |
| `walk` 走 | ![walk](previews/walk.png) | 去下一个站点 | facing、distance（画布像素）、duration、dy | 侧身行走，按支撑脚前进，脚不打滑。库里的步子约 188 画布像素/秒（v11 显示尺寸，每步约 63 像素、1/3 秒）。距离和时间都给时由路线定速度，步频和步幅随之调整，约 60–420 像素/秒内脚踩实，超出就滑步并标出（见 README「路线定速的行走」）。v11：6.2 s、15.5 s、21.6 s、朝左走回 30.2 s |
| `push` 推 | ![push](previews/push.png) | 推动沉重的东西、费力 | facing、duration | 侧身前倾，眯眼咬牙，背后有用力线。原地不动，被推的东西由画布层移动。v11：推类比卡 8.1 s |
| `panic` 慌 | ![panic](previews/panic.png) | 手忙脚乱地翻找、着急 | facing、duration | 双臂乱挥，原地小跳，冒汗。v11：翻聊天记录 17.2 s |
| `oops` 失误 | ![oops](previews/oops.png) | 出错、尴尬 | facing、duration | 一手抓头，闭眼，0.25 秒后冒汗。v11：18.5 s |
| `think` 思考 | ![think](previews/think.png) | 想问题、卡住 | facing、duration | 一手托腮，眼睛向上，0.3 秒后头顶出问号并随全片时间上下浮动。v11：19.2 s |
| `cheer` 欢呼 | ![cheer](previews/cheer.png) | 成功、做到了 | facing、duration | 下蹲起跳、双手高举，约 0.8 秒落地，之后头边闪星星。v11：装好了 27.1 s |
| `wave` 挥手 | ![wave](previews/wave.png) | 打招呼、告别 | facing、duration | 举手挥动。手举到头后时大部分被头挡住，只有抬手的约 0.2 秒看得清，v11 原样如此。v11：片尾 34.9 s |
| `idle` 待机 | ![idle](previews/idle.png) | 站着等、停住让观众读 | facing、duration | 站立，轻微呼吸，眨眼。v11：收尾 36.6 s |

## 片尾结束语的动作（#13）

频道固定的片尾结束语用的动作：小炸从全景跳到镜头前，面向观众说结束语，说到点赞、订阅、评论、再见时各做一个手势，最后挥手。姿势在 `zigkit/outro_poses.py`，同一个小炸、同一套笔触，引擎没改。库里没有它们的片段，取用时当场补画；结束语里小炸画得大，取用时加 `resolution`（见 README「画得更大」）。预览用 `zig previews` 生成。

都是正面动作，朝左时镜像姿势、用左手做手势（站在画面右侧时朝左，手势伸向画面中间）。拇指、手指、对话框是画在手上的几笔，由 `outro_poses.overlay` 用引擎的笔画法画上去。

| 动作 | 预览 | 适用场合 | 可调参数 | 说明 |
|---|---|---|---|---|
| `jump_in` 跳到前面 | ![jump_in](previews/jump_in.png) | 从全景朝镜头跳过来 | facing、duration | 0–0.18 秒下蹲、双臂后摆；0.24 秒起跳，双臂向上张开（伸到耳朵外侧，看得见），腿收起；0.78 秒落地压低、两臂平伸保持平衡；1.1 秒站定微笑。小炸在精灵里不离开脚底点：往哪跳、变多大由画布底座的前景层按关键帧做（底座 docs/data-format.md「前景小炸」） |
| `thumbs_up` 点赞 | ![thumbs_up](previews/thumbs_up.png) | 说到 like | facing、duration | 0.3 秒内手伸到肩高、身体外侧，竖起拇指，0.3 秒再往上一顶；眨一只眼，嘴随全片时间开合（边说边做） |
| `subscribe` 订阅 | ![subscribe](previews/subscribe.png) | 说到 subscribe | facing、duration | 手伸向身体外侧下方、手指朝下指（视频下方的订阅按钮），0.35、0.75 秒各按一下，指尖冒红色点击线；挑眉，嘴开合 |
| `comment` 评论 | ![comment](previews/comment.png) | 说到 comments | facing、duration | 手抬到肩高外侧，指向头边；0.2 秒起头边弹出一个对话框，0.4–0.6 秒里面依次出现三个点；嘴开合 |
| `wave_big` 挥手（看得见） | ![wave_big](previews/wave_big.png) | 再见、收尾 | facing、duration | 上臂平伸到身体外侧、前臂向上，手在头和耳朵外侧、低于耳朵来回挥（库里的 `wave` 举到头后大半被挡）；0.3 秒后眯眼张嘴笑 |
| `point_buttons` 指按钮行 | ![point_buttons](previews/point_buttons.png) | 说到 like、share、save，画面里有按钮时 | facing、duration | 手伸到耳朵下方外侧，手指横着朝外、略朝上，指向身旁那排按钮；0.25、0.83、1.39 秒各戳一下（对应结束语录音里 like、share、save，动作从 1.79 秒开始），指尖冒红色点击线；挑眉，嘴开合。取代竖拇指：主编指出竖拇指的画法像不文明手势（2026-12-05） |
| `press_subscribe` 按订阅钮 | ![press_subscribe](previews/press_subscribe.png) | 说到 subscribe，画面里有订阅钮时 | facing、duration | 手伸到胸口高度外侧，手指横着朝外、略朝下，指向身旁的订阅钮；0.3、0.7 秒各按一下，冒红色点击线；挑眉，嘴开合。取代朝下指的 `subscribe`（2026-12-05） |

share、save 不另做手势，用 `present` 或 `talk` 带过。

第一期本期新做的纸飞机动作 `plane_takeoff`、`plane_fly`、`plane_land`（不进库，预览 `previews/plane_*.png`）和纸飞机道具的写法见期目录 `episodes/01-page-three/plane/README.md`。

库里没有的动作（例如贴、揭、盖）记入素材单，由 07 补做。
