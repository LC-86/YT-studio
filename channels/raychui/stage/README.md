# RayChui 画布底座

一期一张画布、一个镜头：给它三份本期数据（画布布局、路线、逐词时间表）和本期素材，渲出一镜到底的成片。画布、镜头、字幕（整句胶带、逐词变色、安全区）、纸张层次和小炸的合成都在底座里，单期内容和时间全部来自数据。

- 数据怎么写：[docs/data-format.md](docs/data-format.md)
- 全片预演（占位块 + 真实旁白 + 动作库小炸）怎么做：[docs/previz.md](docs/previz.md)
- 底座重现 v11 的对比方法与结果：[docs/v11-parity.md](docs/v11-parity.md)

## 准备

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
npm run render   -- --data <数据目录> --assets <素材根> --out <输出.mp4> [--manifest <期目录的 media.sha256>] [--frames 0-599] [--sequence]
npm run previz   -- --data <数据目录> --assets <素材根> --out <预演片.mp4> [--manifest …]   # 同 render，另写预演报告
npm run cut      -- --data <全片数据目录> --end <截止秒> --out <新目录> [--speech-end <秒>]   # 截出 0 到截止时刻的一份（交“开头部分”时用）
npm run compare  -- --ref <原片.mp4|PNG 帧目录> --test <重渲.mp4|PNG 帧目录> [--min 0.989] [--min-psnr 60] [--report <目录>]
npm run check:v11 [-- [--local] [--only ssim|pixels]]            # 验收：与 v11 原片比 SSIM，与 v11 原代码逐像素比
npm run outro    -- --data <本期数据目录> --outro <outro.json> --at <秒> --out <新目录> [--tail <秒>] [--audio-src <路径>]   # 把片尾结束语接到本期末尾
npm test                                                        # 数据校验与渲染命令的报错检查
```

`npm test` 的临时文件（测试数据、渲染的打包和帧）放 MySSD 的 `/Volumes/MySSD/80-Runtime/tmp/raychui-stage-test-*`，整轮跑完删掉；`RAYCHUI_TEST_TMP_ROOT` 可改位置。MySSD 没挂载时测试直接报错，不写内置盘。做法见 `test/global-tmp.ts`。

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
- 路线：追加一条从 `at + voice.at` 开始播的结束语录音（`audio[].at`），本期原有的音轨不动；加上前景小炸 `front`（动作和关键帧移 `at`，最后一个动作延到片尾）；片长定为结束语口播说完后 `--tail` 秒（1–2，默认按 outro.json 的 1.5）；outro.json 写了 `sfx`（结束语自带的音效，时间相对结束语开头）时，整体移 `at` 后并进本期的 `sfx`。
- 逐词时间表：结束语的字幕句移 `at + voice.at`，接在本期最后一句之后，作为独立的一段；本期原有的句子一个不动。画布布局原样复制。
- 录音路径默认取 outro.json 的 `voice.src`（相对大文件库根；本期素材根取大文件库根时直接可用），不是时用 `--audio-src` 给出它在本期素材根下的路径。录音、按钮图和音效的校验值在结束语目录的 `media.sha256`，渲染时可用 `--manifest` 核对。
- 前景小炸的写法见 [docs/data-format.md](docs/data-format.md)「前景小炸」。

`where` 按路线关键帧的真实缓动（`ease`）取镜头，画面框按 `frame`（不写时 1280×720）除以缩放算。站点按镜头中心落在哪个 `region` 判断；区域重叠时（例如大站点包住小站点）取面积最小的那个，并列出全部命中的站点。镜头中心不在任何站点里时如实报出（片尾全景常见）。

`render` 先校验数据和素材，不合法时列出全部问题、退出码 1、不写输出文件；加 `--sequence` 时 `--out` 是目录，存 PNG 帧。小炸按动作库取用（`zig.source.kind` 为 `library`）时，`render` 先调动作库 `channels/raychui/zig/zig take` 取用（需要 `uv`；结果缓存在 `.work/zig/`），不需要序列帧素材。有前景小炸（`front`）时同样先取用，按 `front.resolution` 倍重画（默认 2）。`compare` 依赖系统 ffmpeg（带 ssim、psnr 滤镜）。`check:v11` 默认在 Docker 的 linux/amd64 里渲染，约 7 分钟，标准和理由见 docs/v11-parity.md。

## 目录

| 位置 | 内容 |
|---|---|
| `src/contract/` | 本期数据的格式与校验：`schema.ts`（格式）、`validate.ts`（语义校验与报错） |
| `src/` 其余 | 渲染：`Stage.tsx`（画布与镜头）、`camera.ts`（镜头取景）、`FrontZig.tsx` 和 `front.ts`（前景小炸的画法和位置）、`elements.tsx`（元素）、`Placeholder.tsx`（占位块）、`anim.ts`（动画轨道）、`Captions.tsx`、`Zig.tsx`（小炸）、`zigPlan.ts`（动作库小炸的放法）、`theme.ts`（频道常量：画幅、调色板、字体、字幕样式） |
| `fixtures/v11/` | v11 全片的三份数据（纸面部件从部件库 `../parts/` 引用） |
| `fixtures/minimal/` | 6 秒最小样例 |
| `fixtures/previz-12/` | 十二个站点、约十分钟的占位预演（测试数据）：占位块、动作库小炸、本期最终整轨与逐词时间表（`words.json` 链接到期目录）；`generate.ts` 生成 |
| `scripts/` | 命令行：校验、渲染、预演、对比、v11 验收、大文件库同步；`outro.ts`（接片尾结束语）；`where.ts`（某时刻画面在哪，算法在 `lib/where.ts`）；`lib/` 里 `render-episode.ts`（渲染流程）、`outro.ts`（接结束语的算法）、`zig-take.ts`（从动作库取用小炸）、`previz-report.ts`（预演报告） |
| `media.sha256` | 大文件清单 |
| `test/` | 自动检查 |
| `out/`、`.work/` | 渲染产物和临时文件（不进 Git） |
