# 纸面部件目录

部件库里的部件出自 v11，纸飞机道具是第一期做、收库时收进来的（#14）。在布局数据里怎样写部件、贴图工序怎么跑，见 [README.md](README.md)。

每张预览左右两组（A、B）用的是同一份部件代码，只换了文字、数据或图片。两组数据在 [samples/](samples/)，用 `parts preview` 重渲。部件元素上的共用字段（`x y rotate opacity scale z show` 和各种动画）作用于整件部件，写法同底座的其他元素，下表只列每件自己的可替换项（写在 `params` 里）。

| 部件 | 预览 | 适用场合 |
|---|---|---|
| [`patch` 贴片](#patch-贴片) | ![patch](previews/patch.jpg) | 截图、照片、抠好的物件贴在纸上，下面一行标注 |
| [`tape` 胶带](#tape-胶带) | ![tape](previews/tape.jpg) | 压住贴片、便签、卡片的边角 |
| [`stamp` 印章](#stamp-印章) | ![stamp](previews/stamp.jpg) | 日期、状态、章节号这类一两个词的标记 |
| [`sticky-note` 便签](#sticky-note-便签) | ![sticky-note](previews/sticky-note.jpg) | 几行手写的话：步骤、备忘、更新通知、一堆乱糟糟的旧消息 |
| [撕边与投影](#撕边与投影) | ![edge](previews/edge.jpg) | 给本期的截图、照片、物件加纸边、撕口和投影，再当贴片或会动贴纸的外框 |
| [`live-sticker` 会动的贴纸](#live-sticker-会动的贴纸) | ![live-sticker](previews/live-sticker.jpg) | 电视、手机、窗口里放一段无声循环画面，外框和纸边不动 |
| [纸飞机道具](#纸飞机道具) | ![plane](previews/plane.png) | 画布上隔着几行走不过去时，小炸坐纸飞机过去（第一期收进来，#14） |

## `patch` 贴片

一张图用胶带贴在纸上。图的撕边、投影先用[撕边与投影](#撕边与投影)做好。

| 可替换项 | 必写 | 说明 |
|---|---|---|
| `src` | 是 | 图片路径（相对本期素材根），或按时间切换 `{"steps": [...]}`（v11 的程序坞：图标落下前后换图） |
| `width` | 是 | 图的显示宽度（画布像素） |
| `tapes` | | 胶带，每项写法见 [tape](#tape-胶带) 的“成串写” |
| `caption` | | 图下一行标注（马克笔 16 像素、灰、居中） |
| `before` | | 放在图上方的元素（例：v11 安装后窗口上的一行珊瑚色字） |
| `children` | | 压在图上的其他元素，画在胶带之后：回形针、印章部件、贴纸 |

```json
{"type": "part", "part": "patch", "id": "photo-earth", "x": 960, "y": 170, "rotate": -1.6, "params": {
  "src": "props/photo-earth.png", "width": 592,
  "tapes": [{"color": "sage", "x": 48, "y": 8, "width": 140, "rotate": -12, "z": 4}],
  "caption": "built in a chat window"}}
```

v11：开场的地球照片、产品动作的分屏截图和安装后的窗口、程序坞。

## `tape` 胶带

一条半透明的美纹纸胶带。库里有 v11 的七条：`sage` `sage-flat` `sage-steep` `kraft` `kraft-steep` `cream` `cream-long`（`-steep` 是斜贴的，`-flat` 平一些，`-long` 长一些）。

| 可替换项 | 说明 |
|---|---|
| `color` | 库里的胶带名 |
| `src` | 自己做的胶带贴图（`parts make tape --color '#9CC3D5'`），和 `color` 二选一 |

长短用共用字段 `width`，角度用 `rotate`。

单独一条：`{"type": "part", "part": "tape", "x": 170, "y": 80, "width": 150, "rotate": -14, "params": {"color": "sage"}}`

成串写（贴片、便签、会动贴纸的 `tapes`）：每项是胶带的可替换项加上共用字段，摊平写在一起，例如 `{"color": "kraft", "right": 8, "bottom": 56, "width": 150, "rotate": 18, "z": 4}`。位置相对它贴着的那件东西；写 `right` `bottom` 可以从右下角量。要“贴上去”的动画，在这一项上写 `opacity` 和 `scale` 的弹簧（v11 开场照片的两条胶带）。

## `stamp` 印章

橡皮章盖的字，方章或椭圆章，墨色不匀、有缺口。字烤在贴图里：先用工序按新文字做一张，部件只管摆放。

| 可替换项 | 说明 |
|---|---|
| `src` | 印章贴图，用 `parts make stamp` 做 |

```bash
parts make stamp --text "FILED" --ink red --out <本期素材根>/stamps/filed.png            # 方章，一行
parts make stamp --shape oval --text "24 NOV" --text "2026" --ink coral --out .../date.png  # 椭圆章，多行
```

工序可调：`--ink`（`navy` `coral` `red` 或 `#RRGGBB`）、`--size` 字号、`--rotate` 盖歪的角度、`--seed` 缺口的样子（缺口吃掉了字就换一个数）。摆放：`{"type": "part", "part": "stamp", "x": 72, "y": 176, "width": 236, "rotate": -1.5, "params": {"src": "stamps/opening.png"}}`；“盖下去”用 `opacity` 关键帧。

v11：开场“01 OPENING”、地球照片上的日期、更新便签上的 FILED、页边 LAB NOTES、收尾路线图的 NEXT / THEN / AND。v11 这七枚印章留在 v11 的素材里原样使用；按 v11 脚本里的参数重做出来字形和大小略有不同（v11 最后一版的参数没有留下）。

## `sticky-note` 便签

一张带投影的便利贴，上面手写几行字。字是排版出来的，换文字不用重做贴图，`\n` 换行。

| 可替换项 | 必写 | 说明 |
|---|---|---|
| `paper` | 二选一 | 库里的便签纸：`yellow` `kraft` `mint` `lined`（横线）`wide`（宽的备忘纸） |
| `src` | 二选一 | 自己做的便签纸（`parts make sticky --color '#F6C1C1' --width 260 --height 200`） |
| `width` | 是 | 显示宽度 |
| `title` | | 小标题，珊瑚色马克笔 |
| `headline` | | 大标题，马克笔 28 像素。写了它就按备忘排：小标题 18 像素，正文下移，四边留白加大 |
| `body` | | 正文，手写体 20 像素 |
| `ink` | | 大标题和正文的颜色，默认 `muted`（调色板名或 `#RRGGBB`） |
| `tapes` | | 胶带，写法见 [tape](#tape-胶带) |
| `children` | | 压在便签上的其他元素，如印章部件 |

```json
{"type": "part", "part": "sticky-note", "x": 90, "y": 70, "rotate": -11, "params": {
  "paper": "yellow", "width": 210, "title": "old chat #14", "body": "can you rebuild\nthe tracker…"}}
```

v11：翻旧聊天记录时的六张小便签（翻找的抖动写在部件的 `x y rotate` 的 `wave` 上）、11 月 24 日更新的备忘。

## 撕边与投影

不是摆在布局里的部件，是一道贴图工序：给本期的一张图加纸边、撕口或剪口和投影，做出来的图交给贴片或会动的贴纸。三种做法：

| `--style` | 样子 | v11 用在 |
|---|---|---|
| `torn` | 奶油色相纸上的照片，撕出来的毛边，投影 | 开场地球照片、分屏截图、安装后的窗口 |
| `scissor` | 剪刀剪的边，底下衬一张大一圈的纸，投影 | 电视剪片（会动贴纸的外框） |
| `diecut` | 抠好背景的物件，一圈奶油色贴纸边，投影 | 手机（会动贴纸的外框） |

```bash
parts make edge --style torn    --in shot.png --width 520 --out <本期素材根>/patches/shot.png
parts make edge --style scissor --in tv.jpg   --width 520 --out <本期素材根>/live/tv-frame.png
parts make edge --style diecut  --in phone-cutout.png --height 560 --out <本期素材根>/live/phone.png
```

`--width` 是照片内容的宽（像素），`--crop x,y,宽,高` 先裁原图，`--seed` 换撕口形状。`diecut` 要一张已经抠掉背景（带透明）的图。`--scale k`（默认 1，不写时输出与以前逐字节相同）出高清图：撕口、纸边、留白、投影按原尺寸的数字生成（同一个 seed 形状不变）再放大 k 倍，`--in` 给 k 倍像素的原图，`--width` / `--height` 仍写原尺寸的数（`torn` `scissor` 不写 `--width` 时取图宽 ÷ k），输出的 `size` `window` 是放大后的像素。命令输出一行 JSON：`size` 是成图大小，`window` 是原图内容在成图里的位置，正好是会动贴纸的 `window` 和 `frameSize`。

## `live-sticker` 会动的贴纸

剪下来贴在纸上的电视、手机、窗口：外框、纸边、胶带都不动，只有窗口里放一段无声循环的序列帧。画面只在片内时间 `clip.start`–`clip.end` 之间播，之前窗口里不放画面，之后停在最后一帧（镜头拉远时画面停住，照片本身不平移不缩放）。

| 可替换项 | 必写 | 说明 |
|---|---|---|
| `frame` | 是 | 外框贴图，用[撕边与投影](#撕边与投影)的 `scissor` 或 `diecut` 做 |
| `width` | 是 | 外框的显示宽度 |
| `clip` | 是 | 窗口里的画面：`src`（含帧号占位，如 `live/tv/f-%03d.png`）、`fps`、`count`、片内时间 `start` `end` |
| `window` `frameSize` | 一起写 | 窗口在外框贴图里的位置和外框贴图的原始大小（像素），抄 `parts make edge` 输出的 `window` 和 `size`；窗口外的画面裁掉。不写时画面铺满外框（v11 的手机：画面帧自带屏幕形状的透明） |
| `tapes` | | 胶带，写法见 [tape](#tape-胶带) |
| `caption` | | 外框下的三行标注：`kicker`（珊瑚色小字）、`title`（藏青大字）、`note`（灰色手写），都可省 |
| `children` | | 外框下的其他元素（v11 手机下的“1 phone”） |

画面帧用工序从视频做：

```bash
parts make clip --in loop.mp4 --size 520x292 --seconds 9.8 --out <本期素材根>/live/tv
```

`--size` 等于窗口的原始像素大小；`--seconds` 等于 `clip.end − clip.start`，命令输出的 `count` 抄进 `clip.count`。视频比要播的短时自动循环，接缝处交叉淡化。`--fit cover`（默认）等比铺满后居中裁，`--fit stretch` 拉伸；不规则的屏幕给 `--mask`（灰度图，白色处显示）。

```json
{"type": "part", "part": "live-sticker", "id": "tv-card", "x": 200, "y": 548, "rotate": -3, "params": {
  "frame": "live/tv-frame.png", "width": 372,
  "clip": {"src": "live/tv/f-%03d.png", "fps": 60, "count": 588, "start": 6.4, "end": 16.2},
  "window": {"x": 40, "y": 39, "width": 520, "height": 292}, "frameSize": {"width": 602, "height": 372},
  "tapes": [{"color": "sage", "x": 18, "y": 10, "width": 112, "rotate": -14, "z": 4}],
  "caption": {"kicker": "THEN", "title": "TV STUDIO", "note": "$10M  ·  100-person crew"}}}
```

v11：类比段的电视台剪片、手机。

## 纸飞机道具

挂在小炸脚下的持物，不是布局里的元素：前后两层贴图用工序 `parts make plane` 每期自己出图，写进本期清单；路线里用 `zig.source.items` 挂上、`zig.holds` 写起落时刻，配动作库的 `plane_takeoff`、`plane_fly`、`plane_land`。预览是两层叠起来的样子（`parts make plane` 同时输出的 `preview.png`）。纸飞机没有文字和数据，可调的是出图宽 `--width`、小炸显示高 `--zig-height`（决定挂法的 `dx dy width`）和笔触 `--seed`。

```bash
parts make plane --out <本期素材根>/plane --zig-height 500     # 出 front.png、back.png、preview.png，打印挂法
```

挂法、起落和航线的写法见 [plane.md](plane.md)。第一期：K 章之后从最下一行飞回第三页（9:46.2–9:50.8）。
