# 01-page-three · 第三页上的那个问题

RayChui 第一期的期目录。按[频道章程](../../频道章程.md)“存储与目录”安置：文字和数据在这里，进 Git；成片、整轨、素材等大文件在大文件库 `$RAYCHUI_MEDIA_ROOT/episodes/01-page-three/`，登记在本目录的 `media.sha256`。

**改编自**　原片来源目录 `sources/GaryChen-想把AI用得好你得再瘋一點-MzklWMQ87Yw/`（主检出内，留本机，只放原片与逐字稿），选定的是其中的**融合版**谱系。成片的口播、字幕和屏显不出现源视频创作者的名字（见[频道档案](../../频道档案.md)“署名与禁用词”）。

**审片票号**：#13（审片工作台 `--ticket 13`）

**状态**：

- 主编 2026-12-06 验收全片 v8，登记为[认可样例](../../认可样例.md)第 2 号。
- 已收库（#14）：本期做出的动作、纸飞机道具、结束语和音效已收进频道层。
- 中间件已按主编确认删除。这里和大文件库只留成片、重现所需的输入、来源素材，以及说明和登记用的文件。
- 收库的判定、删了什么、可重现验证见[《收库记录.md》](收库记录.md)，逐个文件的留删见[《清理清单.md》](清理清单.md)。
- 01–09 各步的文字产物和脚本已从当前版本删除，Git 历史可查（最后一版在 #14 收库 PR #27 的合并提交 `5a18b39`）。

## 期目录

| 文件 | 属于 | 内容 |
|---|---|---|
| [data/](data/) | 重现所需的输入 | v8 的画布布局 `layout.json`、路线 `route.json`（含镜头、音频、音效）、逐词时间表 `words.json`（正文 1,849 词加结束语 33 词） |
| [words.json](words.json) | 重现所需的输入 | 最终整轨的逐词时间表（1,849 词）；画布底座的 previz-12 夹具和测试读它 |
| [sound/mix.py](sound/mix.py)、[sound/sfx_plan.json](sound/sfx_plan.json) | 重现所需的输入 | 成片音轨的合成：人声第 3 版处理链、按音效方案叠音效、母带 −14 LUFS。底座渲片不含这一步 |
| [plane/](plane/make) | 重现所需的输入 | 本期纸飞机贴图的出图命令和清单；配方在部件库，见 [parts/plane.md](../../parts/plane.md) |
| [来源素材.md](来源素材.md) | 来源素材 | 成片各项说法、截图、头像、音效的出处 |
| [reviews/](reviews/) | 登记 | 审片工作台记录；`review-5edaabfe596d-…` 是主编对 v8 的通过记录 |
| [收库记录.md](收库记录.md)、[清理清单.md](清理清单.md) | 登记 | 第 10 步收库 |
| `media.sha256` | 登记 | 本期大文件清单，369 个文件 |
| [shorts/](shorts/) | 第 12 步 | 3 条竖版 Shorts 的设计文件、《Shorts.md》（选段、改排、标题描述、上传设置、自查）、预览页 `preview.html`；成品清单 `shorts/media.sha256`（6 个文件，不算进上面的 369 个） |

## 大文件库 `episodes/01-page-three/`

| 位置 | 属于 | 内容 |
|---|---|---|
| `full-v8/01-page-three-full-p01-p42-v8.mp4` | 成片 | 636.935 秒，1920×1080，60 帧，−14.0 LUFS |
| `full-v8/data/` | 重现所需的输入 | 与期目录 `data/` 相同的三份数据 |
| `narration/full-final-paced.wav` | 最终整轨旁白 | 成片取用的整轨（插入 31 处句间留白后） |
| `narration/full-final.wav` | 最终整轨旁白 | 插入留白前的整轨，频道档案「频道声音」登记 |
| `narration/full-before-rewrite.wav` | 重现所需的输入 | 改写前整轨，频道档案「频道声音」的登记依据；含源视频创作者的名字，不能用于成片 |
| `narration/approved-opening-p01-p02.wav`、`approved-middle-p22-p26.wav` | 声音参照 | 试配阶段主编认可的开场、中段样音，没进成片。不能逐字节重建，主编 2026-12-06 定保留 |
| `assets/` | 重现所需的输入、来源素材 | v8 用到的本期素材（图、序列帧、纸飞机）；`assets/full/sources/src/` 是截图和头像原件；各区 `info.json` 记每张图的性质和数据出处 |
| `outro/` | 重现所需的输入 | v8 数据引用的结束语录音和按钮图（频道结束语资产另有一份在大文件库 `outro/`） |
| `shorts/` | 第 12 步成品 | 3 条竖版 Shorts（1080×1920，60 帧，−14 LUFS）和各自的报告 `.report.json` |

v8 用到的 17 个音效在频道音效库（大文件库 `sfx/`，清单 `channels/raychui/sfx/media.sha256`），不在本期。

核对大文件：

```sh
cd "$RAYCHUI_MEDIA_ROOT" && shasum -a 256 -c /绝对路径/channels/raychui/episodes/01-page-three/media.sha256
```

## 重渲成片

```sh
cd channels/raychui/stage
npm run validate -- --data ../episodes/01-page-three/data --assets "$RAYCHUI_MEDIA_ROOT"
npm run render -- --data ../episodes/01-page-three/data --assets "$RAYCHUI_MEDIA_ROOT" \
  --manifest ../episodes/01-page-three/media.sha256 --out <输出.mp4> [--frames 起-止]
```

成片的音轨由 `sound/mix.py` 另行合成：人声处理链、音效、母带。渲出的画面与 v8 一致，#14 收库时实测过两段：纸飞机段和结束语按钮段，见《收库记录》。
