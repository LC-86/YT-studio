# RayChui 画布底座

一期一张画布、一个镜头：给它三份本期数据（画布布局、路线、逐词时间表）和本期素材，渲出一镜到底的成片。画布、镜头、字幕（整句胶带、逐词变色、安全区）、纸张层次和小炸的合成都在底座里，单期内容和时间全部来自数据。

- 数据怎么写：[docs/data-format.md](docs/data-format.md)
- 全片预演（占位块 + 真实旁白 + 动作库小炸）怎么做：[docs/previz.md](docs/previz.md)
- 底座重现 v11 的对比方法与结果：[docs/v11-parity.md](docs/v11-parity.md)

## 准备

新检出先 `npm ci`。第一次渲染或截帧（`render`、`previz`、`short -- stills|make`）会自动下载 Remotion 用的无头浏览器 Chrome Headless Shell，约 140 MB（解压后约 460 MB），放在依赖目录 `node_modules/.remotion/`（在 MySSD 上）；离线环境要先在有网时跑一次。

```bash
cd channels/raychui/stage
npm ci
export RAYCHUI_MEDIA_ROOT=/Volumes/MySSD/10-Projects/apps/YT-studio/YT-studio/samples/raychui/channel-media   # 本机取值
npm run media -- verify      # 核对大文件库与清单 media.sha256；缺了用 `npm run media -- sync` 从 v11 工程（只读）重新生成
../parts/parts media verify   # 纸面部件库的贴图（paper/）；缺了用 `../parts/parts media sync`
```

底座用到的大文件登记在 `media.sha256`（格式同 `shasum -a 256`，路径相对 `RAYCHUI_MEDIA_ROOT`），分两处：

| 库内目录 | 内容 |
|---|---|
| `stage/` | 底座自带的字体（`fonts/`）和字幕胶带（`caption/`） |
| `reference/v11/` | v11 原片 `ray-artifacts-oneshot-opening-v11.mp4`；`assets/` 是 v11 public 的完整副本，也是底座重渲 v11 的本期素材根（贴图、会动贴纸的序列帧、小炸整段帧 `zig/frames/`、音频）；`code/` 是未改动的 v11 原代码，逐像素对比时原样渲染 |

## 命令

```bash
npm run validate -- --data <数据目录> [--assets <素材根>]       # 只校验
npm run validate -- --words <words.json>                         # 只校验逐词时间表
npm run validate -- --data <数据目录> --expanded <文件>          # 校验，并写出纸面部件展开后的 layout（检查工具用）
npm run validate -- --data <数据目录> --zig <文件>               # 校验，并写出小炸每帧（60 fps）的脚底位置（检查工具用；按动作库取用时先取用）
npm run where    -- --data <数据目录> <秒> [<秒> …] [--json]     # 某时刻画面在哪：镜头中心、缩放、画面框住的画布范围、所在站点
npm run review-context -- --data <数据目录> --out <索引.json>     # 审片上下文索引（站点、有 id 的元素、镜头段、画面框、小炸动作），审片工作台登记时用 --context-index 带上
npm run render   -- --data <数据目录> --assets <素材根> --out <输出.mp4> [--manifest <期目录的 media.sha256>] [--frames 0-599] [--sequence]
npm run previz   -- --data <数据目录> --assets <素材根> --out <预演片.mp4> [--manifest …]   # 同 render，另写预演报告
npm run cut      -- --data <全片数据目录> --end <截止秒> --out <新目录> [--speech-end <秒>]   # 截出 0 到截止时刻的一份（交“开头部分”时用）
npm run compare  -- --ref <原片.mp4|PNG 帧目录> --test <重渲.mp4|PNG 帧目录> [--min 0.989] [--min-psnr 60] [--report <目录>]
npm run check:v11 [-- [--local] [--only ssim|pixels]]            # 验收：与 v11 原片比 SSIM，与 v11 原代码逐像素比
npm run outro    -- --data <本期数据目录> --outro <outro.json> --at <秒> --out <新目录> [--tail <秒>] [--audio-src <路径>]   # 把片尾结束语接到本期末尾
npm run short    -- list|sheet|data|stills|make …                 # 竖版 Shorts（流程第 12 步），见下「竖版 Shorts」
npm run anchors  -- check|compile|lift|align|stretch …            # 见下「锚点编译器」
npm run fasttrack -- build --spec <spec.json> --out <数据目录>     # 已停用（2026-12-10）的快轨：6 个场景模板 + 尺寸表，模板数据生成三份数据，见 ../fasttrack/README.md
npm run fasttrack -- plan --minutes <分钟> [--stations <站数>] [--json]   # 快轨整片结构：章节、片中订阅句、片尾位、片尾画面、画布格子
npm test                                                        # 数据校验与渲染命令的报错检查
```

**渲染排队、并发、浏览器模式**（`render`、`previz`、`short -- make` 都适用）：

- 超过 1800 帧（30 秒）的渲染自动进本机整片队列，同时只渲一条；短段和静帧不排。整片放后台跑，位置和进度用仓库根的 `tools/render-queue/render-queue status` 看。重渲要不要插队见仓库根 `AGENTS.md`「渲染排队」。
- 整片的并发由队列定，传了 `--concurrency` 会被忽略；这个参数只对不排队的短渲染有效（默认 2，最高 4）。
- 出成片不设 `RAYCHUI_RENDER_CHROME_MODE`：`chrome-for-testing` 是测试做逐像素比对用的软件绘制模式。

临时文件放本机工作目录（环境变量 `RAYCHUI_TMP`，默认 `/Volumes/MySSD/80-Runtime/tmp`；所在的盘没挂载就报错，不写内置盘，见 `tools/workdir/README.md`）：`render`、`previz` 和 `short` 的打包和帧在 `raychui-render-*` 等目录，`npm test` 的测试数据在 `raychui-stage-test-*`，跑完删掉。

超过 30 秒的整片自动排队（`tools/render-queue`），并发由队列定；出成片不要设 `RAYCHUI_RENDER_CHROME_MODE`（`chrome-for-testing` 的软件绘制会随机丢整条字幕，只给测试用）。

**分段渲染和续渲。** 整片视频超过 3600 帧（60 帧/秒下 1 分钟）时分段渲：渲完一段存一段，中途停掉、崩溃或电脑重启后，**重跑同一条命令**（或 `render-queue rerun <编号>`）只补没渲完的段，日志写「已有 X/Y 段，补渲 Z 段」。

- 段文件在 `/Volumes/MySSD/80-Runtime/render-segments/<数据指纹>/`，成片出来后删掉，7 天没用的自动清。
- 数据、引用的素材、清单、打包出的代码或渲染设置有任何变化，旧段整体作废、全部重渲。
- 画面各段直接拼、不重编码；声音每段另存无损文件，裁齐采样数后接起来，只压一次 AAC。拼完核对帧数、帧间隔和声画时长，不过就报错，不产出成片，段文件保留。
- 要给别的渲染让路：`render-queue pause`（渲完当前段让出，进程原地等着）、`render-queue resume <编号>`；见 `tools/render-queue/README.md`「暂停」。
- 退路：`RAYCHUI_RENDER_SEGMENTS=off` 整片一口气渲（这样渲的不能暂停）。

例：重渲 v11（本机，约 30 秒）

```bash
npm run render -- --data fixtures/v11 --assets $RAYCHUI_MEDIA_ROOT/reference/v11/assets --out out/v11.mp4
```

`cut` 从全片数据截出开头：画布布局原样，片长改为截止时刻，之后的镜头和小炸关键帧、动作、道具、音效、字幕句子去掉；截止时刻落在一段移动中间时按帧补关键帧（截出的每一帧与全片同一时刻相同）；旁白在最后一个保留的词之后收住（`audio[].end`）。截止时刻落在一句正在说的字幕中间时报错（按每句第一个词和最后一个词算）。下一句紧跟在句末时，用 `--speech-end <句末秒>` 让字幕和旁白收在句末、画面截到 `--end`，多留一段无声的尾巴。全片数据目录不动，`--out` 已有文件时不覆盖。截出的数据交 `render` 渲染、交检查工具检查。

### 片尾结束语

频道规定每期讲完后镜头拉到整张画布的全景，小炸跳到镜头前说结束语。结束语是一组可复用的数据（录音、逐词时间、小炸的表演和前景位置，时间都相对结束语开头），不含任何本期内容。它是频道固定资产，在 `../outro/`（第一期做出，#14 收库时搬到频道层；怎样改文字重录见那里的 README）。接到某一期：

```bash
npm run outro -- --data <本期数据目录> --outro ../outro/outro.json --at <秒> --out <新目录>
npm run render -- --data <新目录> --assets $RAYCHUI_MEDIA_ROOT --manifest ../outro/media.sha256 --out <成片.mp4>
```

- `--at`：本期里结束语开始的时刻，即全景停稳、小炸起跳的那一刻。本期路线要在这之前把镜头拉到全景并停住、小炸站定（命令发现镜头还在动或小炸还在走会提醒），`at` 不早于本期最后一个词说完。
- 路线里已经带着结束语的数据（锚点编译器的产物，重配音后）不写 `--at`：`npm run outro -- --data <编译产物目录> --outro ../outro/outro.json --out <新目录>` 只把结束语字幕补进 `words.json`，时间取路线里结束语录音开始的时刻，路线和布局原样复制；字幕已经在时不重复接。路线里的前景小炸或录音时刻和这份结束语对不上时报错。下面几条说的是第一次接。
- 路线：追加一条从 `at + voice.at` 开始播的结束语录音（`audio[].at`），本期原有的音轨不动；加上前景小炸 `front`（动作和关键帧移 `at`，最后一个动作延到片尾）；片长定为结束语口播说完后 `--tail` 秒（1–2，默认按 outro.json 的 1.5）；outro.json 写了 `sfx`（结束语自带的音效，时间相对结束语开头）时，整体移 `at` 后并进本期的 `sfx`。
- 逐词时间表：结束语的字幕句移 `at + voice.at`，接在本期最后一句之后，作为独立的一段；本期原有的句子一个不动。画布布局原样复制。
- 录音路径默认取 outro.json 的 `voice.src`（相对大文件库根；本期素材根取大文件库根时直接可用），不是时用 `--audio-src` 给出它在本期素材根下的路径。录音、按钮图和音效的校验值在结束语目录的 `media.sha256`，渲染时可用 `--manifest` 核对。
- 前景小炸的写法见 [docs/data-format.md](docs/data-format.md)「前景小炸」。

### 竖版 Shorts

流程第 12 步把全片的一段做成 9:16 竖版短视频：按一份 **Shorts 设计**（`short.json`，放期目录 `shorts/`）从全片数据改排出一份 Shorts 数据、渲染、配上成片的音轨。全片数据不动。频道规定用**分区版式**（设计里写 `zones`，见下）；版式、上区、字幕、片尾引导和声音的规定见频道档案「Shorts」，做法见 `prompts/12-Shorts竖版.md` 第 3 节。

```bash
npm run short -- list   --data <全片数据目录> --from <秒> --to <秒>          # 这一段里镜头看过的站点、顶层元素（画布坐标、出现和看得见的时刻、移入和移动的起止）、小炸位置和 to 时的位置朝向
npm run short -- sheet  --film <成片.mp4> (--cands <候选表> | --from <秒> --to <秒> [--id <段号>]) --out <目录>   # 选段打分的候选对照图：每段 4 帧横拼成 <段号>.jpg
npm run short -- data   --data <全片数据目录> --spec <short.json> --out <新目录>   # 只写出 Shorts 数据并校验，打印帧范围和提醒
npm run short -- stills --data <全片数据目录> --spec <short.json> --assets <素材根> (--at <秒,秒,…> | --every <秒>) [--ui] --out <目录>   # 单帧 + 总览 sheet.jpg（每帧 360 宽）
npm run short -- make   --data <全片数据目录> --spec <short.json> --assets <素材根> --film <成片.mp4> --out <输出目录>   # 渲染 + 音轨 → <name>.mp4、<name>.report.json
```

**时间轴沿用全片**：Shorts 是全片时间轴上 `from`–`to` 这一段，加上片尾引导 `tail.duration` 秒；纸面内容的显现、小炸的动作、字幕都和全片同一时刻。设计文件里的秒数（`camera[].t`、`cards[].appear`、`zig[].from`、`zones` 里的时刻）都是全片时间。

**分区版式**（写了 `zones`）：渲 Short 合成（`src/ShortLayout.tsx`）。1080×1920 分成近黑上区（钩子问题 → 打勾清单）、左右贴边的画面条（画布镜头按 `frame` 1728×1184 渲染、缩 0.625 倍）、字幕胶带（Kalam 80 px，当前词涂黄）、近黑底栏；尺寸在 `src/shortZones.ts` 的 `ZONES`。冷开场先放全片 `coldOpen` 那一小段，再从 `from` 讲起，音轨同样前接这一段。这时成品的时间轴是「冷开场 + 正文 + 片尾引导」，`stills` 的 `--at`、`--every` 用成品的秒：成品秒 = 冷开场长度 + (全片秒 − `from`)；有删句时见下「删句」。不写 `zones` 是第一版的整屏版式，只为旧设计保留，频道不再用。

**`list`**（算法在 `scripts/lib/short-list.ts`）：每个顶层元素报“出现”（加进画布，即 `show` 第一段的起点）和“看得见”（不透明度、缩放、划开都刚大于 0 的那一帧）。加进画布后先偏开原位、过一会儿才平移回原位的元素（例如压在一页纸后面、讲到时才滑出来的卡），“看得见”按滑出开始算，另报“移入”的起止；段内其他位置动画（例如往旁边让开）报“段内移动”。元素被别的元素挡住这件事算不出来，以截帧为准。最后报 `to` 那一刻小炸的脚底（画布坐标）、朝向、动作，正在走时报这段路的起止：Shorts 的小炸停在这个位置（再加上设计文件 `zig` 的平移），片尾取景按它定。

**`sheet`**：每段从成片截 4 帧（起点后 1.5 秒、35%、65%、终点前 1 秒；段很短时按比例缩），每帧缩到 480 宽横拼成一张 `<out>/<段号>.jpg`。候选表每行 `段号 起 止`（空格、制表符或逗号分隔，`#` 开头是注释），段号只用字母、数字、点、短横、下划线；单段用 `--from --to`，`--id` 不写时用 `起-止` 当文件名。需要系统 ffmpeg（不需要 `drawtext`，段号在文件名里）。

**`stills` 自查**：`--every 3` 从 0 起每 3 秒一帧，再加片尾引导最后一帧（只用于分区版式）。总览 `sheet.jpg` 每帧缩到 360 宽、每行 8 张，默认把平台界面的安全区涂红；加 `--ui` 改为叠 Shorts 播放界面示意（`src/ShortsUi.tsx`：右侧按钮列、相关视频链接、频道名、标题），只在截帧里叠，成品不叠。

设计文件的字段（校验写在 `scripts/lib/short.ts` 的 `shortSpecSchema`，多写、写错都报错）。秒数都是全片时间轴上的秒，坐标都是画布像素。先看一份完整示例（虚构的一期，分区版式，字段全写上）：

```json
{
  "version": 1,
  "name": "s1-why-the-bill-doubled",
  "from": 120.4,
  "to": 156.82,
  "frame": {"width": 1728, "height": 1184},
  "captions": {"maxChars": 18, "maxLines": 2},
  "keep": {"stations": ["bill"], "decor": []},
  "hide": ["bill-coffee-ring"],
  "moves": [{"ids": ["bill-lines"], "dx": -420, "dy": 260}],
  "set": [{"id": "bill-lines", "fields": {"translateX": null, "translateY": {"keys": [{"t": 131.2, "v": 300}, {"t": 131.8, "v": 0, "ease": "cubic"}]}}}],
  "zig": [{"from": 0, "dx": 0, "dy": 0}, {"from": 150, "dx": -300, "dy": 0}],
  "camera": [
    {"t": 120.4, "x": 5200, "y": 1300, "scale": 2.4},
    {"t": 128.6, "x": 5200, "y": 1300, "scale": 2.4},
    {"t": 129.4, "x": 5650, "y": 1250, "scale": 1.6, "ease": "cubic"},
    {"t": 156.82, "x": 5900, "y": 1300, "scale": 1.5, "ease": "cubic"}
  ],
  "cards": [
    {"id": "full-video", "x": 5700, "y": 980, "width": 640, "rotate": -2, "kicker": "THE WHOLE METHOD", "headline": "WATCH THE\nFULL VIDEO", "arrow": "down", "appear": 157.12, "seed": 12}
  ],
  "tail": {
    "duration": 2.6,
    "actions": [{"action": "slap", "facing": "right", "duration": 0.8}, {"action": "point", "facing": "right", "duration": 1.8}],
    "sfx": [{"src": "sfx/kenney/card-place-2.wav", "at": 0.3, "rel_db": -16}]
  },
  "drop": [{"from": 138.05, "to": 142.3, "why": "出处交代，Shorts 里不影响听懂办法；出处写进描述"}],
  "zones": {
    "coldOpen": {"from": 124.32, "to": 125.7},
    "hook": {"kicker": "YOUR CLIENT ASKS:", "lines": ["WHY DID THE", "BILL"], "badge": "DOUBLE?", "circle": "+112%"},
    "list": {
      "at": 143.1,
      "kicker": "BEFORE YOU REPLY, ASK AI:",
      "items": [
        {"text": "WHICH LINE GREW", "at": 144.0, "done": 145.6},
        {"text": "WHEN IT STARTED", "at": 146.2, "done": 147.9},
        {"text": "WHAT TO CHANGE", "at": 148.5, "done": 150.3}
      ]
    },
    "cta": {"badge": "FULL VIDEO", "text": "TAP THE\nLINK BELOW"}
  }
}
```

| 字段 | 写什么 |
|---|---|
| `version`、`name` | `1`；文件名，小写字母、数字、短横，如（虚构）`s1-why-the-bill-doubled` |
| `from`、`to` | 秒。`from` 是第一句的 `start`（句子字段）；`to` 是最后一句**最后一个词**的 `end`（逐词时间表 `lines` 里的词，不是句子的 `end` 字段，两者常差 0.3 秒左右）。切在句子中间报错；正文加片尾引导超过 60 秒报错 |
| `frame` | 分区版式必须是 `{"width": 1728, "height": 1184}`（画面条的渲染尺寸）；旧整屏版式可省，默认 `{"width": 1080, "height": 1920}` |
| `captions` | `maxChars`（每行字符数）、`maxLines`（每条行数，默认 2）；旧整屏版式另写 `scale`（字幕像素量相对 720 高画面的倍数）、`bottom`（胶带下沿离底边，画面像素）。每句话按它重新分成几条短字幕，同一句里的前后两条首尾相接、直接换 |
| `keep` | `stations`：留哪些站点（其余去掉）；`decor`：留哪些页边装饰组（默认都不留） |
| `hide` | 去掉哪些元素（任何一层，按 `id`）。`to` 之后才出现的元素自动去掉，不用写 |
| `moves` | `[{ids, dx, dy}]`：把顶层元素整块平移（画布像素）。`x y` 是数或动画轨道都行；百分比位置不能平移，报错 |
| `set` | `[{id, fields}]`：改写元素（任何一层）的字段，`null` 删掉该字段。挪位后动画方向要跟着变时用 |
| `zig` | `[{from, dx, dy}]`：小炸脚底的平移，按路线关键帧的时刻取最后一个 `from` 不晚于它的那组；平移量变化的地方落在一段走路里，就是走过去 |
| `camera` | 镜头关键帧 `[{t, x, y, scale, ease}]`，写法同 `route.json` 的 `camera.keys`：`t` 秒；`x y` 画面中心的画布坐标；`scale` 大于 0（画面条里 1 画布像素 = `scale` 渲染像素）；`ease` 是 `linear`（默认）或 `cubic`，管的是**从上一个关键帧到这一个**的那一段（第一个关键帧的 `ease` 不起作用）。第一个不晚于 `from` |
| `cards` | Shorts 自己的卡片（频道样式，`cardElements`）：`id`（小写字母、数字、短横）、`x y`（左上角，画布坐标）、`width`（至少 300；片尾引导卡的推荐尺寸见频道档案「Shorts」）、可选 `rotate`（度）、`kicker`（小字，可省）、`headline`（大字，`\n` 换行）、`size`（大字字号 40–160，默认 74；小字按 0.54 倍）、`arrow`（卡下的珊瑚色箭头：`down`/`left`/`right`，可省）、`appear`（拍上纸的秒；不写就是开头已经在纸上）、`seed`（整数，墨线框的手绘形状，默认 12）。卡高按字数自动算 |
| `tail` | 片尾引导：`duration`（1–5 秒）；`actions`：`[{action, facing, duration}]`，动作名照动作库（`../zig/CATALOG.md`），`facing` 是 `right`/`left`，从 `to` 起首尾相接，最后一个延到片尾；`sfx`：`[{src, at, rel_db}]`，`src` 是相对大文件库根（`RAYCHUI_MEDIA_ROOT`）的路径，如 `sfx/kenney/card-place-2.wav`，可选的音效和类型见音效目录 `../sfx/CATALOG.md`；`at` 秒，相对 `to`；`rel_db` 是比人声低多少 dB，**写负数**（如 `-16`，按频道档案「频道声音」的类型取） |
| `drop` | 删句（只用于分区版式，可省）：`[{from, to, why}]`，`from`/`to` 是要删的那几句的第一句 `start`、最后一句 `end`（这里用句子字段，不是词），`why` 写为什么删。只删整句：切在句子中间、删第一句或最后一句、两处删句之间没留句子、清单的 `at`/`done` 或冷开场落在删掉的部分，都报错。删后冷开场、正文、片尾引导共不超过 60 秒 |
| `zones` | 分区版式：`coldOpen`（`{from, to}` 秒，在 `from`–`to` 里、不超过 3 秒，可省；起止怎么取见 Prompt 12 第 3.3 节）；`hook`（`kicker` 小字一行；`lines` 大字 1–2 行；可选 `badge`：接在**最后一行**后面的红框字，如 `["WHY DID THE", "BILL"]` 后接 `DOUBLE?`；可选 `circle`：接在**第一行**后面、手绘红圈圈住的字，一般是数字，如 `+112%`）；`list`（可省：`at` 清单出现的秒、`kicker`、`items` 1–4 项 `[{text, at, done}]`，`at` 起涂黄、`done` 打勾；`at` 不早于上一项，`done` 晚于 `at`、不晚于 `to`）；`cta`（`badge`、`text`（`\n` 换行），`to` 之后 0.3 秒换进字幕胶带，黄箭头指相关视频链接）。冷开场、正文、片尾引导共不超过 60 秒 |

改排出的数据：只留 `keep` 的站点和装饰组，加一个装饰组 `short-cards` 放卡片；`route.json` 的画面换成 `frame`、镜头换成 `camera`、小炸的动作截到 `to` 再接 `tail.actions`、加 `captions`；前景小炸（结束语）、旁白和音效清空。`data` 和 `make` 先按底座的规则校验改排出的数据。

**删句**（`drop`）：正文按删掉的句子拆成几截，在成品里首尾相接。每处接缝的剪点由 `jointCut`（`scripts/lib/short.ts`）算：停顿取删句前后两个句间空隙里较长的那个、不超过 0.6 秒，前截留到上一句末词之后、后截从下一句首词之前开始，各占约一半，剪点取整到帧；取整后停顿超过 0.6 秒时，把取整往外进得多的那一头往里收一帧，报出的停顿仍不超过 0.6 秒；任一边空隙不够 0.06 秒报「接缝太挤」。画面（`src/ShortLayout.tsx`）和音轨（`audioPieces`）用同一份分截帧（`src/shortZones.ts` 的 `pieceFrames`），接缝在同一帧换；音轨在接缝处各多取 10 毫秒做 20 毫秒交叉淡化。删掉的句子不出字幕；冷开场之后的成品秒到全片秒的换算用 `filmTimeAt`、反过来用 `shortTimeOf`。`data`、`stills`、`make` 都打印每处接缝：成品第几秒、全片剪点、停顿、删了哪句和理由，`make` 另写进报告的 `plan.joints`。小炸出画提醒跳过删掉的那几秒。自查时在每处接缝前后各截一帧、用 `silencedetect` 量接缝处的静音，和打印的停顿对照。

**提醒**（`data`、`stills`、`make` 都打印，`make` 另写进报告）：自动去掉了哪些元素；保留的元素里哪些在片尾引导里还在动；哪几秒小炸的脚底或头不在画面里。

**音轨**（`make`，算法在 `scripts/lib/short-audio.ts`）：从成片取 `from` 到最后一个词之后一点（不超过 0.35 秒、不碰下一个词）的混音，两头 10/80 毫秒淡入淡出；有删句时按分截取几段首尾相接（见上「删句」）；接上片尾引导的静音和 `tail.sfx`（电平按频道档案「频道声音」的 K 加权算法，人声取这一段说话时的电平）；整段固定增益母带到 −14 LUFS、4 倍采样率限幅到真峰值 −1 dBTP 以下（同第一期 `sound/mix.py`），再和画面合成（视频流直接拷贝，AAC 320k）。报告写时长、综合响度、真峰值、响度范围、片尾音效实测比人声低多少。

`stills` 和 `make` 的临时文件（改排数据、打包、帧、音轨中间件）放本机工作目录（默认 `/Volumes/MySSD/80-Runtime/tmp`，`RAYCHUI_TMP` 可改）的 `raychui-short-*` 和 `raychui-render-*`，跑完删掉；所在的盘没挂载时报错，不写内置盘。

`where` 按路线关键帧的真实缓动（`ease`）取镜头，画面框按 `frame`（不写时 1280×720）除以缩放算。站点按镜头中心落在哪个 `region` 判断；区域重叠时（例如大站点包住小站点）取面积最小的那个，并列出全部命中的站点。镜头中心不在任何站点里时如实报出（片尾全景常见）。

`render` 先校验数据和素材，不合法时列出全部问题、退出码 1、不写输出文件；加 `--sequence` 时 `--out` 是目录，存 PNG 帧。小炸按动作库取用（`zig.source.kind` 为 `library`）时，`render` 先调动作库 `channels/raychui/zig/zig take` 取用（需要 `uv`；结果缓存在 `.work/zig/`），不需要序列帧素材。有前景小炸（`front`）时同样先取用，按 `front.resolution` 倍重画（默认 2）。`compare` 依赖系统 ffmpeg（带 ssim、psnr 滤镜）。`check:v11` 默认在 Docker 的 linux/amd64 里渲染，约 7 分钟，标准和理由见 docs/v11-parity.md。

### 锚点编译器

期目录的 `source/` 里放源数据：`layout.src.json`、`route.src.json`（和 `data/` 里的同形状，时间位置可以写表达式）和 `script.txt`（配音稿副本，空行分段，段号 P01、P02… 就按它）。编译出 `layout.json`、`route.json`；`words.json` 是正本，只读、原样带过。渲染端不读 `source/`。

```bash
npm run anchors -- check   --episode <期目录> [--shift <秒>]                      # 编译 source/ 和 data/ 逐值比对，不写文件
npm run anchors -- check   --episode <期目录> --stretch 1.1 --paras P06-P10       # 自测：这几段配音拉长（或缩短）后会怎样
npm run anchors -- compile --episode <期目录> [--words <新 words.json>] --out <新数据目录> [--report <目录>] [--audio-src <路径>]
npm run anchors -- lift    --data <数据目录> --script <配音稿> --out <期目录>/source [--report <目录>]   # 从现有 JSON 生成源数据
```

- `check`：结构和字符串全等、数字差 ≤ 1e-6 算一致（键的顺序不计），汇总行另报布局时间值个数、布局源里 `"=0"` 和不为 0 的绝对秒个数。另有一行报路线源（不含镜头）里词、事件、绝对秒各几个；源里镜头是段表时再报运动段和停留段各几个。`--shift` 是自测：全部词后移这么多秒再编译，布局和路线（不含镜头）的每个时间值都要跟着后移，写死成绝对秒的会在这里报出来；不动的只有布局的 0 秒起点和路线里不晚于第一个词的时间。镜头按段查：每个运动段整段后移同样的秒数、采样原样，多出的时间由第一段停留吸收。
- `check --stretch <倍数> --paras <段范围>`：自测，把这几段的词时间按倍数伸缩、后面的词整体平移后编译，不写文件。报走路段个数和时长不变的个数、走路动作起止时长变了的、触发动作相对所触发元素偏移不变的个数、运动段个数和时长与采样不变的个数、停留段时长变化的最小和最大值、镜头相撞清单（附原时刻）、警告清单、规则 11 候选、冲突清单（动作等和镜头都没撞时写“无冲突”）。有冲突或相撞退出码 1。
- `compile`：写出前查路线有没有撞车（动作开始、路径关键帧时间要严格递增，道具结束要晚于开始；撞了列出谁撞了谁、差多少秒，不写产物），再用底座的校验查一遍产物。走路段横向速度超出 60–420 画布像素/秒只给警告。两段镜头运动相撞是错误；停留段短于 0.2 秒、缓移快到会被检查工具判成镜头移动是警告；规则 11「空白等待」候选（镜头停着、没有口播、小炸没有动作或在 idle，超过 1.5 秒）只提醒。换了整轨（例如重录或 `stretch --audio-out` 造出的新整轨）时加 `--audio-src <相对素材根的路径>`，产物里旁白 `audio[0].src` 改指它。
- `lift`：布局的每个带时间的元素绑到一个词上；路线挂到词或事件上，镜头切成段表（见下「路线怎么写」「镜头段表」）。`--report` 写 `lift-report.json`。会覆盖 `--out` 里已有的源数据。
- 退出码：0 成功；1 有错误（引用解不出、事件成环、配音稿和时间表词数不等、和 `data/` 不一致、产物不合法），不写产物；2 输入有误（参数、缺文件、JSON 语法、`words.json` 不合法）。

**时间表达式**（字符串；基准后可加 `+秒` 或 `-秒`）：

| 写法 | 意思 |
|---|---|
| `P06:pay`、`P06:pay#2`、`P06:pay~` | P06 段里第 1 个 pay 的词头；第 2 个；`~` 取词尾 |
| `P06:[14]`、`P06:^`、`P06:$` | 段内第 14 个词；段首词头；段尾词尾 |
| `@P06-receipt`、`@outro`、`@名字.end` | 事件：写了 `at` 的元素 id，或 `route.src.json` 顶层 `events` 里的名字 |
| `=0`、`=623.3` | 绝对秒，不跟配音走 |

词按配音稿比较（小写、弯撇号换直撇号、只留字母数字和撇号）。`words.json` 里超出配音稿的尾部词是段 `OUTRO`。事件名自带 `-数字` 时整串优先当事件名；要写“X 减 1 秒”而另有事件叫 `X-1` 时写 `@X-1.0`。

布局元素可写 `"at": <表达式>`：它自己（和没写 `at` 的子元素）时间字段里的**数字**是相对 `at` 的秒数，字符串各自求值；没有 `at` 的元素里数字是绝对秒。

**路线怎么写**（`route.src.json`；数字是绝对秒）：

- `zig.actions[]` 写 `{id?, action, facing, start}`，不写 `end`：每个动作结束于下一个动作开始；只有最后一个另写 `end`。
- `zig.actions`、`zig.path`、`zig.holds`、`sfx` 的项可写 `id` 成为事件：`@id` 是开始时刻，动作和道具另有 `@id.end`。`id` 只在源里，编译时去掉。
- `duration`、`front`、`audio[].at/end`、道具的 `start end until` 和转角关键帧都可以写表达式。

`lift` 挑基准的办法（按顺序，命中即用）：结束语的东西挂 `@outro`（`events.outro` = 最后一段段尾加偏移）；一段移动的终点挂词，起点和中间点写成下一个点减原时长（运动段时长和形状不变）；走路动作挂出发点；`slap point present push` 挂它触发的站点元素；紧跟走路或触发动作的接上一个动作；道具挂动作；音效挂 0.5 秒内的元素或触发动作；其余挂词。不晚于第一个词的时间写死 `"=秒数"`，写死的事件不当别人的基准。自动起的 `id`：动作 `a000`、路径点 `k000`、道具 `h000`、音效 `s000`。

**镜头段表**：`camera` 写 `{"segments": [...]}`（或照旧写 `{"keys": [...]}`，二选一；`keys` 是绝对秒，不跟配音走）。运动段保持时长，停留段吸收变化，运动段内部没有可伸缩的点。

```json
{"id": "c000", "kind": "hold", "drift": [[0, 7190, 1550, 1.245, "linear"], [1, 7193.4, 1549.9, 1.245]]},
{"id": "c001", "kind": "move", "start": "@k003", "samples": [[0, 7193.4, 1549.9, 1.245], [0.033, 7195, 1549.8, 1.245], [1.6, 6958, 1550, 1.245]]}
```

- `move`：`start` 是表达式；`samples` 每项 `[相对 start 的秒, x, y, scale]`，从 0 起严格递增，最后一项的秒数就是时长。
- `hold`：从上一段结束到下一个运动段开始（最后一段到 `duration`）；`drift` 每项 `[进度 0–1, x, y, scale]`。段表第一段从 0 开始；两个停留段挨着时后一个时长为 0。
- 第 5 项缓动可写 `"cubic"`，不写是 linear。例外：全片第一个关键帧不写就不带 `ease`（它的缓动不起作用）。
- 写了 `id` 的段是事件：`@c001` 开始，`@c001.end` 结束。
- `lift` 切段：60 fps 逐帧，平移慢于 30 ×（画面高 / 720）画面像素/秒且缩放慢于 2%/秒算静止（同检查工具），连续不静止的是一段运动，边界落在原采样点上。运动段开始的基准：和某段走路重叠过半挂出发点；开始前后 0.5 秒内有 `point present push slap wave cheer` 开始挂动作；否则挂词，并列进 `lift-report.json`。

#### 对齐配音稿和造测试时间表

```bash
HF_HOME=/Volumes/MySSD/80-Runtime/hf-cache uv run --offline --no-project --python <含-mlx-whisper-的-Python> \
  python scripts/anchors-transcribe.py narration.wav --out /Volumes/MySSD/80-Runtime/tmp/transcript.json
npm run anchors -- align --script <配音稿> --transcript <转写.json> --out <新-words.json> --report <报告目录> \
  [--prev <旧-words.json>] [--anchors <期目录>/source] [--accept]
npm run anchors -- stretch --words <words.json> --script <配音稿> --paras P06-P10 --factor 1.1 --out <新-words.json> \
  [--audio <整轨.wav> --audio-out <新整轨.wav>]
npm run validate -- --words <新-words.json>
```

- 转写需要本机缓存的 `mlx-community/whisper-large-v3-turbo` 和已装 `mlx-whisper` 的 Python 环境。转写文件格式为 `{"words":[{"text":"word","start":0.2,"end":0.6}]}`，时间单位为秒。
- `align` 按配音稿输出正文词。旧句归一后的词序未变时，`--prev` 沿用显示文字和分行。结束语字幕由编译后的 `npm run outro` 补上（见下「重配音」）。报告包含漏词、换词、转写多出来的词和插值。给了 `--anchors` 时也列出直接绑在插值词上的锚点。超过阈值时保留报告、退出码为 1。看过报告后可用 `--accept` 放行。
**重配音**（换了整轨）按顺序走：

1. 转写新整轨（上面第一条命令）。
2. `align`：`--prev` 给本期 `data/words.json`。输出只有正文，不含结束语字幕。
3. `compile --words <新 words.json> --audio-src <新整轨相对素材根的路径> --out <编译目录>`：画面、结束语的表演和录音时刻跟着新配音走。缺结束语字幕时命令会提醒。
4. 本期路线带结束语时：`npm run outro -- --data <编译目录> --outro ../outro/outro.json --out <最终目录>`，补上结束语字幕。渲染和检查用最终目录。

- `stretch` 从指定首段的词头到末段的词尾等比伸缩，之后的时间整体平移。给音频时需同时指定输入和输出路径，由 FFmpeg 对该范围保音调变速。

## 目录

| 位置 | 内容 |
|---|---|
| `src/contract/` | 本期数据的格式与校验：`schema.ts`（格式）、`validate.ts`（语义校验与报错） |
| `src/` 其余 | 渲染：`Stage.tsx`（画布与镜头）、`camera.ts`（镜头取景）、`FrontZig.tsx` 和 `front.ts`（前景小炸的画法和位置）、`elements.tsx`（元素）、`Placeholder.tsx`（占位块）、`anim.ts`（动画轨道）、`Captions.tsx`、`Zig.tsx`（小炸）、`zigPlan.ts`（动作库小炸的放法）、`theme.ts`（频道常量：画幅、调色板、字体、字幕样式） |
| `fixtures/v11/` | v11 全片的三份数据（纸面部件从部件库 `../parts/` 引用） |
| `fixtures/minimal/` | 6 秒最小样例 |
| `fixtures/previz-12/` | 十二个站点、约十分钟的占位预演（测试数据）：占位块、动作库小炸、本期最终整轨与逐词时间表（`words.json` 链接到期目录）；`generate.ts` 生成 |
| `scripts/` | 命令行：校验、渲染、预演、对比、v11 验收、大文件库同步；`outro.ts`（接片尾结束语）；`short.ts`（竖版 Shorts，改排在 `lib/short.ts`、`list` 和对照图在 `lib/short-list.ts`、音轨在 `lib/short-audio.ts`）；`where.ts`（某时刻画面在哪，算法在 `lib/where.ts`）；`anchors.ts`（锚点编译器，算法在 `lib/anchors/`）；`lib/` 里 `render-episode.ts`（渲染流程）、`outro.ts`（接结束语的算法）、`zig-take.ts`（从动作库取用小炸）、`previz-report.ts`（预演报告） |
| `media.sha256` | 大文件清单 |
| `test/` | 自动检查 |
| `out/`、`.work/` | 渲染产物和临时文件（不进 Git） |
