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

库里没有的动作（例如贴、揭、盖）记入素材单，由 07 补做。
