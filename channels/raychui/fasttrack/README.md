# 快轨模板

用场景模板做长视频的快轨（流程见 `prompts/快轨流程.md`）。版式规则以本目录的 [快轨制作卡](快轨制作卡.md) 为准，代码里锁死的部分在画布底座 `stage/scripts/lib/fasttrack/`。

## 怎么用

1. 照分镜写一份模板数据 `spec.json`：每站选一个场景模板，只填文字、图片、数字和时刻。宽高、字号、位置不开放，多写就报错；文字太长放不下也报错（不缩字），改短文字。
2. 生成画布底座的三份数据（另有 `props.json` 道具清单、`sizes.json` 尺寸清单）：

   ```bash
   cd channels/raychui/stage
   npm run fasttrack -- build --spec <spec.json> --out <数据目录>
   ```

3. 按道具清单出图（纸张、双色印示意网页、翻面序列帧、风格小样），写到素材根下 spec 里 `props` 指的目录，没变的跳过：

   ```bash
   cd channels/raychui/fasttrack
   RAYCHUI_MEDIA_ROOT=… uv run --quiet --with pillow --with numpy python -I tools/make_props.py <数据目录>/props.json --props-dir <props 目录>
   ```

4. 自查和渲染照常：`check look --pacing`（渲出成片后加 `--video <成片>` 查中段静音）、`check rules`，`npm run render -- --data <数据目录> --assets $RAYCHUI_MEDIA_ROOT --out <成片.mp4>`。
   整片渲染自动排队（仓库根 `tools/render-queue/render-queue status` 看位置），放后台跑。

整片结构（章节数、片中订阅句时间窗、片尾 13.6 秒、片尾画面 B1 对角的出现时刻、画布格子）：

```bash
npm run fasttrack -- plan --minutes 13 --stations 30 --json
```

## 模板

| 模板 | `template` | 用在 | 数据里填什么 |
|---|---|---|---|
| T1 钩子卡 | `hook` | 冷开场 | 大标题（≤ 4 词）、主角示意网页、需求纸、关键数字、批注、换名、对勾、转折纸条、问题纸条、索引小签 |
| T2 记分板 | `scoreboard` | 对比 | 标题、证据章（REPORTED / ILLUSTRATION）、两张选手卡（每张都要有画：`mockup` 贴上一站主角的小样，或 `image` 贴一张图，不许空卡；图的亮度标准差不到 55 出图报错，要和小样一样醒目，风格小样可用 `studio`）、VS、花费尺子 |
| T3 步骤 | `steps`（`variant: timeline`） | 章节首站、时间线 | 章节页签、标签条、年份尺、三张小样卡（弹出 / 滑入 / 翻面）、圈（圆角圈，留出回看放大的余量，不切卡角、不压字）、回看划掉、箭头和一摞卡翻开；`next.fan.focusAt` 让结尾问到的新卡放大成主焦点、问句在它正下方，旧内容缩小退到右边，整组在内容区里居中 |
| T4 引用数字卡 | `steps.quote` | 出处 + 数字 | 标题、数字、署名（数字下的波浪线 `waveAt` 可不写）；`source_kind: personal` 必须写 `avatar` |
| T5 示意界面 | `mockups` | 主角位 | 品牌、抬头、标题、来电手机、三张功能卡、价格表；出图时装浏览器框（example.com；左上角三个窗口按钮照 macOS 原色：关闭 #FF5F57、最小化 #FEBC2E、全屏 #28C840，各带一圈略深的描边，直径 12、间距 8，印双色印时按钮保留原色）、印成双色印，角标 Illustration。浏览器框的样式只在 `tools/make_props.py` 的 `LIGHTS` / `lights_html` 一处定，主角网页、记分板淡印和小样里的框都用它 |
| T6 结论提问 | `hook.question`、`steps.ask` | 问题纸条 | 问题和要划荧光笔的词 |

- 首站的开场固定顺序（A03 V01 不堆、不空、有结构）：第 0 帧只摆两件，居中的空白示意网页（连牛皮垫纸）是主焦点，大标题（屏上字高 108）压在它上沿、左边对齐；小炸在画外。0.30 秒标题移到左上缩到 84，1.10 秒需求纸滑入，1.55 秒荧光笔，1.68 秒小炸从右边走进来，主角网页的内容按口播换上。（A04 制作卡原写「第 0 帧只有居中大标题」，审片规程 12-09 改为只有一件判「没有主焦点」，按规程改。）
- 口播停顿：超过 0.7 秒的自动压到 0.5 秒（剪掉中间，录音分段接上，逐词时间和锚点一起前移，`=秒` 指剪过之后的成片时刻）；生成时会提示剪了哪几处。只有停顿里专门排了换站之类时，才用 `pauses: {max, keep}` 放宽。成片自检加 `check look --video <成片>`：口播第一个词到最后一个词之间，低于 -40 dBFS 的静音超过 0.8 秒判不通过。
- 换名条：三条分开排，相邻两条按各自倾斜算出的上下沿至少隔 12（`sizes.ts` 的 `nameStrip.gap`），放不下内容区就报错。
- 换站：`moves` 只写去哪一站、何时起步，时长按限速算（smoothstep，峰值 ≤ 12 画面像素/帧），小炸同时同向走；`zig` 里不写 walk，动作落在走路里会报错并告诉你挪到几秒。
- 除第一站和章节页签站，每站要写 `links`（站点表「接上一站」，A03 V15）。
- 片中订阅贴纸：`subscribe: {at, until}`，固定在取景右上（x 1600–1860、y 40–120），弹出 1.15→1，屏上 ≤ 8 秒，要在镜头停住时，出现前 0.8 秒内要有小炸 point。

## 锁死的数（`stage/scripts/lib/fasttrack/sizes.ts`）

画面 1920×1080，停住缩放 1.2；小炸 `zig.height` 500（屏上 600）；内容区 x 30–1500、y 30–735；格距 1720×1020；镜头峰值 11.8 画面像素/帧；字号下限手写 26、标签 28；各类元素的尺寸见尺寸表（制作卡第 3 节）。测试在 `stage/test/fasttrack.test.ts`，只看对外表现（生成的数据、`where` 量出来的画面位置）。

## 样片

`samples/a05-90s/`：第二期开头 P01–P07（0–93 秒）按 A04 分镜做的 90 秒样片的模板数据和计时记录。
