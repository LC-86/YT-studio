# 本期数据格式：画布布局、路线、逐词时间表

有 `source/` 的期，`layout.json`、`route.json` 是编译产物：改源数据后重新编译，不手改。源数据怎么写见 [source-format.md](source-format.md)。

画布底座只认三份 JSON，放在同一个目录里：

| 文件 | 写什么 |
|---|---|
| `layout.json` 画布布局 | 画布大小与纸张；站点（区域和其中的内容）；不属于站点的页边装饰。内容何时显现也写在这里 |
| `route.json` 路线 | 成片总长；镜头关键帧；小炸的位置、动作、手持道具；旁白音轨与音效 |
| `words.json` 逐词时间表 | 字幕句子，每句分行，每个词的起止时间 |

写数据时照着样例改，比从零写快：

- `fixtures/minimal/`：6 秒、两个站点，覆盖常用写法。
- `fixtures/v11/`：主编认可的 v11 全片，用到了本格式的全部功能（弹簧、抖动、序列帧贴纸、阶梯切换等）。想知道某种效果怎么写，先在这里找。
- `fixtures/previz-12/`：十二个站点、约十分钟的占位预演（测试数据），小炸按动作库取用、内容全是占位块。写全片布局与路线时照它的结构写；预演命令见 [previz.md](previz.md)。

写完先校验，合法再渲染：

```bash
npm run validate -- --data <数据目录> --assets <本期素材根>
npm run render   -- --data <数据目录> --assets <本期素材根> --out <输出.mp4>
```

## 共同约定

- **时间**：秒，从成片第 0 帧算起，三份文件共用这一根时间轴（即最终整轨旁白的时间）。帧号 = 时间 × 60。
- **画布坐标**：像素，原点在画布左上角，x 向右，y 向下。站点里的元素相对站点区域左上角；嵌套元素相对父元素。
- **角度**：度，顺时针为正。
- **颜色**：调色板名（`paper ink navy navySoft coral coralDark yellow red tapeSage tapeKraft muted grey card kraft`，定义在 `src/theme.ts`），或 `#RRGGBB`、`rgba(...)`、`transparent`。
- **素材路径**：相对本期素材根（渲染时 `--assets` 给的目录），不能以 `/` 开头、不能含 `..`。以 `@paper/` 开头的指纸面部件库的贴图（频道大文件库 `paper/` 下，如 `@paper/tape/sage.png`），渲染前按部件库清单核对。
- **版本**：三份文件都写 `"version": 1`。
- **必写与可省**：本文标了“可省”“可选”的字段可以不写，其余字段都必写。

## layout.json

```json
{
  "version": 1,
  "canvas": {"width": 3200, "height": 1800, "color": "paper", "paper": {"src": "paper/lab-notes-canvas.png"}},
  "decor": [{"id": "margins", "z": 3, "elements": [ ... ]}],
  "stations": [{"id": "hook", "title": "钩子", "region": {"x": 0, "y": 0, "width": 1600, "height": 1100}, "elements": [ ... ]}]
}
```

- `canvas` 的四项都必写：`width` `height`；`color` 是画布外露出的底色；`paper.src` 是整张纸的贴图，铺满画布。
- `paper.tile` 可省：`{"width": 3192, "height": 1800}`。写了就不拉伸，按贴图的原始像素从画布左上角起平铺，每 `width`×`height` 重复一次（取贴图左上角这么大的一块）；不写时整张贴图拉伸到画布大小（v11 的画布正好是贴图大小）。画布比贴图大时要写，否则方格会被拉稀。取的那一块要让纹样首尾接得上：v11 的方格纸 `paper/lab-notes-canvas.png`（3200×1800）每 24 像素一条格线，取 3192×1800（133 × 24 宽、75 × 24 高），接缝看不出。
- `stations`：站点，即段落在画布上的位置，至少一个。`region` 是站点区域（检查工具据此判断小炸和镜头到了哪个站点），`elements` 的坐标相对区域左上角。`title` 写给人看，可省。
- `decor`：不属于任何站点的页边痕迹（日期、页码、小炸走过的笔迹），可省。坐标是画布坐标。站点和 `decor` 的 `z` 可省。
- **绘制顺序**：纸张 → `decor`（按数组顺序）→ `stations`（按数组顺序）→ 小炸 → 前景小炸（route.json 的 `front`，画在画面坐标里）→ 字幕。同一容器里元素按数组顺序画。`z` 决定层叠：写了 `z` 的元素压在没写的上面，`z` 大的在上；`decor`/站点自身写了 `z` 时，它的全部内容作为一层参与比较。小炸固定在 `z` 30。

### 元素

每个元素有 `type`，以及下列共用字段（都可省略）：

| 字段 | 含义 |
|---|---|
| `id` | 名字，便于报错定位和检查工具引用 |
| `x` `y` | 左、上位置（CSS left/top）。可以是数、动画轨道，或百分比字符串如 `"6.6%"` |
| `right` `bottom` | 右、下位置，数或百分比 |
| `width` `height` | 数、百分比、`"auto"` 或 `"fit-content"`；图片只写宽度时按原比例 |
| `position` | `absolute` / `relative` / `static`。省略时：写了 `x y right bottom` 任一项就是 `absolute`，否则跟随文档流 |
| `opacity` `rotate` `scale` `translateX` `translateY` | 不透明度、旋转（度）、缩放、平移（像素）。可为数或动画轨道 |
| `wipe` | 0–1，从左往右揭开（写字、划出的效果）。0 全遮，1 全显 |
| `background` | 背景色，或按时间切换：`{"steps": [{"t": 0, "v": "transparent"}, {"t": 23.85, "v": "#F8E6DC"}]}` |
| `z` | 层叠次序，整数 |
| `show` | 只在这些时间窗里出现：`[{"from": 6.4}, {"from": 20, "to": 22}]`（含起点，不含终点）。时间窗外元素不进画面；某段时间看不见的元素用 `show` 拿掉，别只把不透明度设成 0——全透明的元素仍会改变压在它下面的东西的渲染 |
| `style` | 静态排版：`display`（block/flex/inline-block）、`flexDirection`、`alignItems`、`justifyContent`、`gap`、`marginTop/Right/Bottom/Left`、`paddingTop/Right/Bottom/Left`、`lineHeight`、`textAlign`、`whiteSpace`（normal/nowrap/pre-line）、`overflow`（visible/hidden）、`objectFit`、`transformOrigin` |

只有写出来的字段才生效。没写 `rotate` 就是不旋转；`rotate: 0` 也会生效（会新建层叠上下文），不需要时别写。

各类型自己的字段：

| `type` | 字段 | 说明 |
|---|---|---|
| `image` | `src` | 图片。`src` 也可按时间切换：`{"steps": [{"t": 0, "v": "a.png"}, {"t": 26.4, "v": "b.png"}]}` |
| `text` | `text`、`font` | `text` 是字符串（`\n` 换行），或分段数组 `["普通", {"text": "划掉的", "strike": 2}]`（`strike` 是删除线粗细）。`font` 见下 |
| `group` | `children`（可省） | 容器。贴纸、照片加胶带、便签加字，都是一个 group 装几张图和字 |
| `inkCard` | `seed`；可选 `jag`、`strokeWidth`、`heavy`、`fill`、`children` | 手绘墨线框卡片，需写 `width` `height`。同 `seed` 同形状 |
| `path` | `paths`；可选 `viewBox`（SVG 写法的字符串，如 `"0 0 900 60"`，`d` 的坐标在它里面） | SVG 线条。`width` `height` 是画板大小。每条线：`d`、`stroke`、`strokeWidth`、可选 `fill` `linecap` `linejoin` `opacity`、`draw`（0–1 描线进度，可为动画轨道） |
| `frames` | `src`、`fps`、`count`、`clock` | 会动的贴纸里的画面：序列帧，`src` 含帧号占位如 `clips/tv/f-%03d.png`。帧号从 0 开始，= floor(停表时间 × fps)；停表在 `clock.start` 前为 0，`clock.end` 后停在最后一帧。贴纸边框用外层 group 和 image 做，只有这里在动 |
| `placeholder` | `label`；可选 `note`、`color` | 占位块（预演用）：代替还没做的内容。虚线框、浅底，`label` 是大字标题（写段号或对象短名），`note` 是一行说明（要交代的信息）。`width` `height` 必写且是数；`color` 是框和标题的颜色，默认 `navy` |
| `part` | `part`、`params` | 纸面部件（贴片、胶带、印章、便签、会动的贴纸）。`part` 是部件名，`params` 是该部件的可替换项，见下「纸面部件」 |

`font`：`family` 取 `marker`（Permanent Marker，大标题与批注）、`hand`（Kalam 700，手写正文）、`caption`（Caveat）；`size` 像素；可选 `weight`、`color`、`lineHeight`、`letterSpacing`（单位 em）、`stroke: {"width", "color"}`（描边，压在填充下面）。

### 纸面部件

```json
{"type": "part", "part": "sticky-note", "x": 90, "y": 70, "rotate": -11,
 "params": {"paper": "yellow", "width": 210, "title": "old chat #14", "body": "can you rebuild\nthe tracker…"}}
```

部件定义在纸面部件库 `channels/raychui/parts/`，有哪些部件、各自的预览和可替换项见那里的[部件目录](../../parts/CATALOG.md)。校验时 `params` 按该部件的格式查，查过后部件展开成上面这些基本元素；部件元素上的共用字段（位置、角度、动画、`show` 等）落在展开结果的最外层，作用于整件部件。部件可以放在站点、`decor` 和别的部件的 `children` 里。

## 动画轨道

凡是标了“可为动画轨道”的字段，都可以写成下面五种之一：

| 写法 | 含义 |
|---|---|
| `0.85` | 常数 |
| `{"keys": [{"t": 4.6, "v": 0}, {"t": 5.0, "v": 1, "ease": "cubic"}]}` | 关键帧。时间须严格递增；第一个之前取第一个值，最后一个之后取最后一个值。`ease` 管**从上一个关键帧到这一个**的那段：`linear`（默认）或 `cubic`（缓入缓出） |
| `{"over": {"start": 24.15, "end": 26.55, "ease": "cubic"}, "keys": [{"t": 0, "v": 280}, {"t": 0.4, "v": 200}, {"t": 1, "v": 537}]}` | 先把时间在 `start`–`end` 间换成 0–1 的进度（可缓动），再按进度插值。此时 `keys[].t` 是进度 |
| `{"spring": {"start": 3.05, "damping": 12, "stiffness": 220, "mass": 0.45}, "from": 0.7, "to": 1}` | 弹簧：从 `start` 起由 `from` 弹到 `to`，会略过冲 |
| `{"steps": [{"t": 0, "v": 1}, {"t": 23.85, "v": 0.94}, {"t": 23.99, "v": 1}]}` | 阶梯：取最后一个已到时间的值 |
| `{"value": 90}` | 常数（配合 `wave` 用） |

任何一种（常数除外）都可加 `wave`，在时间窗内叠加一个摆动，用于手抖、翻找：

```json
{"value": 90, "wave": {"fn": "cos", "freq": 14, "phase": 0, "amp": 5, "from": 17.2, "to": 20.2}}
```

加上的量是 `amp × fn(t × freq + phase)`，只在 `from ≤ t < to` 时有。`amp` 也可以是 `{"keys": [...]}`，让摆幅逐渐收住。

常用写法：

- 淡入（随某个词出现）：`"opacity": {"keys": [{"t": 开始, "v": 0}, {"t": 开始+0.4, "v": 1, "ease": "cubic"}]}`
- 写出来、擦出来：`"wipe": {"keys": [{"t": 开始, "v": 0}, {"t": 开始+0.7, "v": 1}]}`，文字、图片、组都能直接用
- 贴上去：`opacity` 用弹簧 `from 0 to 1`，`scale` 用同一个弹簧 `from 0.7 to 1`
- 一段时间后撤下：关键帧 `0 → 1（cubic）→ 保持 1 → 0`

## route.json

```json
{
  "version": 1,
  "duration": 38,
  "camera": {"keys": [{"t": 0, "x": 820, "y": 636, "scale": 0.76}, {"t": 1.5, "x": 700, "y": 636, "scale": 0.78, "ease": "cubic"}]},
  "zig": {
    "height": 500,
    "path": [{"t": 0, "x": 300, "y": 900}, {"t": 2.4, "x": 740, "y": 900, "ease": "linear"}],
    "actions": [{"action": "point", "facing": "right", "start": 0, "end": 1.5}],
    "holds": [{"item": "pen", "start": 0, "end": 1.65}],
    "source": {"kind": "sequence", "...": "见下"}
  },
  "audio": [{"src": "audio/mix.wav"}],
  "sfx": [{"src": "sfx/pop.wav", "at": 0.42, "volume": 0.4}]
}
```

- `duration`：成片总长（秒），决定帧数。
- `frame`：画面尺寸 `{width, height}`（像素，正偶数），可省；不写时为 1280×720。渲染尺寸取自这里，改这一处就能换分辨率。镜头 `scale` 的含义不变（画布 1 像素对画面 1 像素），所以同样的取景在 1080 高画面里 `scale` 要乘 1.5。字幕的全部像素量（下边距、字号、内边距、投影、入场位移、最大宽度）按 `高 / 720` 等比放大，16:9 下断行不变；最大宽度另外不超过画面宽减去两边各 40 × `高 / 720`。预演分析的“缓移”阈值（720 高为每秒 30 画面像素）也按 `高 / 720` 折算。
- `captions`：字幕的大小和位置，可省（竖版 Shorts 用，一般由 `npm run short` 写）。`scale`：字幕像素量相对 720 高画面的倍数，不写时为 `高 / 720`；`bottom`：胶带下沿离画面底边的距离（画面像素），不写时为 `16 × scale`；`seamless: true`：前一句的 `end` 正好等于后一句的 `start` 时直接换，不淡出淡入。不写 `captions` 时和原来逐像素相同。
- `camera.keys`：镜头看向画布上的 `(x, y)`，按 `scale` 缩放（1 = 画布 1 像素对画面 1 像素；画面尺寸见 `frame`，默认 1280×720）。时间严格递增，`x y` 在画布内，`ease` 可省，规则同动画轨道。镜头始终是这一个，不切。
- `zig.height`：小炸在画布上的显示高度（像素）。
- `zig.path`：小炸**脚底**在画布上的位置关键帧，规则同镜头。走路段用 `linear`，停住前后用 `cubic`。
- `zig.actions`：小炸的表演，按时间排列、不重叠。每项写动作名（如 `point present talk walk push panic oops think cheer wave idle`）、朝向 `right`/`left`、起止时间。**这是小炸表演的正式描述**：检查工具据此判断“显现有没有触发者”；`source.kind` 为 `library` 时底座据此从动作库取帧。
- `zig.holds`：手里拿的道具及时间窗（含起点不含终点），可省。道具名要在 `source.items` 里有。按动作库取用时每项还可写（可省）：`rotate`：在道具自己的 `rotate` 上再转这么多度，可为动画轨道（纸飞机随航线俯仰；朝左时同样镜像）；`onPage: true`：拿起之前道具就放在纸上、在拿起那一刻的位置，放下之后留在放下前最后一帧的位置（朝向、转角也取那一刻的），不会凭空出现或消失；只要一头时写 `onPage: "before"`（只在拿起之前留在纸上，放下后随之消失，例如落地后变成别的东西）或 `"after"`（只在放下之后留在纸上）；`until`（秒，和 `onPage: true` / `"after"` 一起用，要晚于 `end`）：放下后只留到这一刻，之后不再画（例如纸飞机落地后先放在原地，等他拍下去那一刻换成别的东西：放下时他还没转身，飞机不会跟着他翻面）；`fade`（秒，和 `until` 一起用，不长过 `until − end`）：留在纸上的最后这么多秒淡出（不透明度 1 → 0，到 `until` 正好看不见），不一帧消失。拿起之前那一头同样可以限时：`from`（秒，和 `onPage: true` / `"before"` 一起用，要早于 `start`）：拿起之前只从这一刻起留在纸上，之前不画（例如每程纸飞机在起飞前才铺到他脚下，不用从片头就躺在纸上）；`fadeIn`（秒，和 `from` 一起用，不长过 `start − from`）：从 `from` 起这么多秒淡入（不透明度 0 → 1），不一帧冒出来。
- `zig.source`：小炸的画面从哪来。两种：
  - `kind: "sequence"`：一整段预先渲好的序列帧（v11 的做法）。帧号从 0 开始，= round(t × fps)，超过 `count − 1` 时停在最后一帧；`actions` 只作记录，不影响画面。例：

    ```json
    {"kind": "sequence", "src": "zig/frames/%05d.png", "fps": 30, "count": 1140,
     "sprite": {"width": 644, "height": 874, "feetX": 322, "feetY": 849},
     "items": {"pen": {"src": "props/pen.png", "anchor": {"x": 500, "y": 568}, "dx": -14, "dy": -18, "width": 92, "rotate": -8, "transformOrigin": "14% 55%"}}}
    ```

    `sprite` 是单帧宽高和脚底点（精灵像素）。`items` 可省，以道具名为键：`anchor` 是手在精灵里的位置（精灵像素），`dx dy` 是道具相对手的偏移、`width` 是道具宽度（画布像素），`rotate`、`transformOrigin` 可选。
  - `kind: "library"`：按 `actions` 从小炸动作库（`channels/raychui/zig/`）取用，不需要序列帧素材。新的一期都用这种。例：

    ```json
    {"kind": "library",
     "items": {"pen": {"src": "props/pen.png", "dx": -14, "dy": -18, "width": 92, "rotate": -8, "transformOrigin": "14% 55%"}}}
    ```

    - 动作名要在动作库的[动作目录](../../zig/CATALOG.md)里。动作要**首尾相接**（上一个的 `end` = 这一个的 `start`）：动作库里一个动作持续到下一个开始。第一个动作之前、最后一个之后，小炸停在首帧、末帧。
    - **位置和速度由路线决定，与 v11 相同**：小炸脚底按 `path` 插值。`walk` 那段，动作库按路线在该段起止时刻的**横向**位移和用时调步频、步幅，让脚踩实：段内小炸按步子前进（快慢随步子起伏），起止时刻和起止点不变，所以停留点的到达时刻就是 `path` 写的时刻。纵向位移跟着横向进度走（像走在斜坡上）。
    - 步子跟不上时照 v11 按 `path` 匀速滑过去，并在预演报告里列出：太快（v11 显示尺寸下约 420 画布像素/秒以上）、太慢（约 60 以下）、移动方向与朝向相反、横向没有移动。动作库的步态范围见 zig/README.md。
    - 走路段内 `path` 写成 `linear`；段内的中间关键帧照样生效（按步子的进度沿 `path` 走），但缓动会让脚打滑。
    - 小炸的画面帧号 = floor(t × 30)：动作库第 n 帧在 [n/30, (n+1)/30) 秒显示。
    - `items` 可省，以道具名为键，挂在动作库每帧给出的手上：`hand` 可选 `L`/`R`，省略时挂在做动作的手上（朝右 `R`，朝左 `L`）；`dx dy` 是道具左上角相对手的偏移（画布像素），`width` 道具宽度，`rotate`、`transformOrigin` 可选。这些按朝右写，小炸朝左时道具左右镜像（偏移、旋转、`transformOrigin` 的横向百分比一并镜像）。另有两项可省：`anchor: "feet"`：不挂在手上，挂在他画出来的脚下那一点（动作库精灵里的 (289, 824)，引擎画他的落脚点；不是 `zig.path` 的脚底点，后者沿用 v11 的约定在它右下方 (322, 849)），`dx dy` 相对这一点，朝左时也以这一点为轴镜像——站在里面的纸飞机就这样挂；`behind: true`：画在小炸身后（默认身前），纸飞机的远侧机翼用它。纸飞机的写法见部件库 `parts/plane.md`。
    - 渲染命令先用动作库取用（结果缓存在 `.work/zig/`，同一条路线不重复取用），再渲染。动作库不能取用时（例如动作名不认识）报“route.json › zig.actions[i]：动作库不能取用……”，不出片。
- `audio`：整轨音频（旁白或混好的旁白加配乐），可省。从 0 秒开始播，可选 `volume`。可选 `end`（秒）：播到这一时刻收住，最后 3 帧淡出，不晚于 `duration`；`npm run cut` 截开头时用它让旁白停在句末、不带出下一句的开头。可选 `at`（秒）：从这一时刻开始播，不写为 0（片尾结束语的录音追加在整轨之后就用它；`end` 要晚于 `at`）。
- `sfx`：音效，可省。`at` 秒开始，`volume` 必写。
- `front`：前景小炸，可省，片尾结束语用（见下「前景小炸」）。

### 前景小炸

片尾结束语里，小炸从全景跳到镜头前、大大地站在画面里说话。他画在**画面坐标**里（不随镜头动），压在画布之上、字幕之下；画面按 `front.actions` 从动作库按大尺寸重画取用。一般不手写，由 `npm run outro` 从结束语数据接上（见 [README](../README.md)「片尾结束语」）。

```json
"front": {
  "frame": {"width": 1920, "height": 1080},
  "resolution": 2,
  "actions": [
    {"action": "jump_in", "facing": "left", "start": 630.0, "end": 631.1},
    {"action": "talk", "facing": "left", "start": 631.1, "end": 633.09},
    {"action": "wave_big", "facing": "left", "start": 640.94, "end": 643.635}
  ],
  "keys": [
    {"t": 630.24, "from": "canvas"},
    {"t": 630.78, "x": 1390, "y": 930, "height": 1010, "hop": 260, "ease": "linear"}
  ]
}
```

- `actions`：表演，写法同 `zig.actions`，要首尾相接、不能是 `walk`（前景小炸没有路线）。动作名见动作库[动作目录](../../zig/CATALOG.md)，结束语用的 `jump_in`、`comment`、`wave_big`、`point_buttons`、`press_subscribe` 在其中「片尾结束语的动作」。**第一个动作开始的那一刻前景小炸出现，画布上的小炸同时消失**，之后前景小炸一直在。最后一个动作之后停在末帧，所以最后一个动作写到片尾。
- `keys`：脚底在画面上的位置 `x y` 和精灵的显示高度 `height`（画面像素；`height` 同 `zig.height`，是整张精灵的高，人约占其中 2/3），时间严格递增，`ease` 同镜头。两种写法：
  - `{"t", "x", "y", "height"}`：写定的位置和大小。可选 `hop`：从上一个关键帧到这一个的路上向上拱起的高度（画面像素，段中点最高），跳过来的弧线。
  - `{"t", "from": "canvas"}`：这一刻画布上的小炸在画面上的脚底位置和显示高度，由镜头和 `zig.path`（按动作库取用时含步子的位移）算出。用它从全景里他站的地方接过他：前景小炸出现时和画布上的他一样大、站在同一处，起跳后边跳边变大，读得出是同一个人跳过来。
  - `height` 按对数插值（等比变大，越近长得越快，像朝镜头跳过来）；`x y` 按 `ease` 插值。第一个关键帧之前取第一个，最后一个之后停在最后一个。
- `frame` 可省：`keys` 按这个画面尺寸写。实际画面（`route.json` 的 `frame`）不同时按高度等比缩放、水平居中，所以同一份结束语在 1920×1080 和 1280×720 下位置比例相同。不写时 `keys` 就是实际画面像素。
- `resolution` 可省：动作库按几倍重画（1–4，默认 2；动作库 README「画得更大」）。精灵像素不要少于显示像素：2 倍精灵高 1748 像素，`height` 到 1748 都不放大。
- **和字幕的关系**：字幕胶带始终压在最上面。把前景小炸放在画面一侧、脸和手势高过胶带（1080 高画面里两行胶带约占底部 180 像素、三行约 255），腿被胶带挡住没关系。
- `backdrop` 可省：结束语里身后画布（全景）的虚化 `{"blur", "from", "to"}`。`from`–`to` 秒之间模糊半径从 0 平滑升到 `blur`（画面像素，按 `frame` 写，即高斯标准差；1080 高画面里 7 与预览的 PIL GaussianBlur(7) 相同），之后保持。模糊加在不随镜头变换的外层，前景小炸、按钮、字幕都不虚化。
- `buttons` 可省：结束语按钮 `{"from", "to", "items": [...]}`。画在画面坐标里，**压在画布之上、前景小炸之下**（手指指到按钮时盖住按钮）。`from`–`to` 之间整组淡入。每个 `item`：`id`、`off`（未点的图）、`on`（点下后的图，素材路径同 `sfx`）、`x y width height`（按 `frame` 写的位置和显示大小）、`at`（被点的时刻，要不早于 `to`）、可选 `burst`（点击线 `{"src", "x", "y", "width", "height"}`）。被点时换成 `on` 图，缩到 0.86 再弹回、略过冲（0.45 秒），点击线 0.5 秒淡出。一般由结束语的 `performance.json` 写，`npm run outro` 接上时随 `at` 平移。
- `npm run cut` 截在前景小炸出现之前时把它整个去掉，截在它出现之后报错。

## words.json

```json
{
  "version": 1,
  "sentences": [
    {"start": 0.28, "end": 6.0, "lines": [
      [{"text": "This", "start": 0.28, "end": 0.54}, {"text": "native", "start": 0.54, "end": 0.78}],
      [{"text": "no", "start": 2.76, "end": 2.88}, {"text": "Xcode,", "start": 2.88, "end": 3.3}]
    ]}
  ]
}
```

- 逐词时间表可以先于画布布局和路线单独交付，这时用 `npm run validate -- --words <words.json>` 单独校验（不查是否超出成片总长，三份齐了再用 `--data` 校验一次）。
- 一句一条胶带。`start`/`end` 是胶带出现和撤下的时间，要把句中所有词包住；句子之间不重叠、按时间排列。
- `lines` 是胶带上的分行，每行一个词数组。词带标点写在 `text` 里，可以把破折号并进前一个词（`"build —"`）。
- 词的 `start` 不早于前一个词的 `start`，`end` 不早于自己的 `start`。读到一个词时，它的字母从左到右变成酒红并加粗。
- **字幕安全区**：胶带贴画面底边（下边距 16 像素），每行约 51 像素，另加上下内边距 18 像素。一行约 70、两行约 120、三行约 170 像素，加上倾斜和投影，镜头要在画面底部留出约 150（两行）到 210（三行）像素，重要内容别落进这条带。以上是 720 高画面的数，画面更高时全部按 `高 / 720` 放大（1080 高：下边距 24，两行留约 225、三行约 315 像素）。

## 校验与报错

`npm run validate` 和 `npm run render` 先做同一套校验，任何一处不合法都列出全部问题并以退出码 1 结束，不产出视频。每条报错写明文件和字段位置，例如：

```
route.json › camera.keys[3].t：镜头关键帧时间倒序或重复（1 不晚于上一个 3.2）
layout.json › stations[2].region：站点区域超出画布（2300,1000 起 1200×800，画布 3200×1800）
words.json › sentences[2].lines[0][3].end：……
```

会查的：

- 结构：缺字段、类型不对、多写了格式里没有的字段、元素 `type` 写错、动画轨道写法不对、部件名不存在或 `params` 不合该部件的格式。部件展开后的时间、颜色等问题按展开后的位置报（`….children[0]…`）。
- 时间：所有关键帧、切换点严格递增；小炸动作、字幕句子不倒序不重叠；词不倒序且落在所属句子内；各种时间窗结束晚于开始；路线和字幕不超出 `duration`。
- 位置：站点区域、站点和 `decor` 里顶层元素的 `x y`（换算到画布）、镜头中心、小炸位置都在画布内。
- 引用：颜色名在调色板里；`holds` 的道具在 `source.items` 里；给了 `--assets` 时，所有图片、序列帧首尾帧、音频都存在（`@paper/` 的在频道大文件库 `paper/` 下找）。
- 小炸按动作库取用（`source.kind` 为 `library`）时：动作首尾相接；动作名和时长由动作库在渲染时检查。
