# RayChui

讲给英语观众的 AI 知识讲解频道。小炸带着观众穿过一张实验室手账画布。

## 从这里开工

1. [频道章程](频道章程.md)：一件东西归哪一层、能否进入频道层、谁可以改频道规则、硬规则、存储与目录。
2. [频道档案](频道档案.md)：观众与定位、语言、片长、成片规格、频道声音、署名与禁用词、演示与画面来源、结束语、发布包、Shorts，以及认可样稿、读音表、实测语速。
3. [认可样例](认可样例.md)：主编认可的成片，频道观感的基准。主编认可的成片所用的英文稿在 [认可样稿/](认可样稿/)，登记在频道档案「认可样稿」。

用词见仓库根目录的[术语表](../../GLOSSARY.md)。

## 制作用的工具

流程第 05b–13 步从这里找频道工具（第 05b 步分镜设计用 [tools/storyboard](../../tools/storyboard/README.md)，格式和标准在那里）。命令、数据格式和素材位置以各工具的说明为准。

| 要做的事 | 读哪里 |
|---|---|
| 写本期数据（画布布局、路线、逐词时间表）；校验、渲染、全片预演 | 画布底座 [stage/README.md](stage/README.md)；数据格式 [stage/docs/data-format.md](stage/docs/data-format.md)，预演 [stage/docs/previz.md](stage/docs/previz.md) |
| 画面时间写成跟词、跟事件的源数据并编译；整轨对齐出逐词时间表；重配音 | 源数据格式 [stage/docs/source-format.md](stage/docs/source-format.md) |
| 选带路角色的动作、取用；补做库里没有的动作 | 小炸动作库 [zig/README.md](zig/README.md)、动作目录 [zig/CATALOG.md](zig/CATALOG.md)；新增动作见 [zig/ENGINE.md](zig/ENGINE.md)「修改引擎」 |
| 画面质感：纸张、胶带、投影、歪斜、叠压、网页的浏览器框、手绘点缀、配色 | [手帐材质规范](guide/手帐材质规范.md)（草案，主编认可后生效）；按它重画的样片静帧见第二期 [sample-p18-p22/journal/](episodes/02-impeccable/sample-p18-p22/journal/README.md) |
| 选纸面部件；做截图纸边、印章、便签、会动贴纸的贴图；加新部件 | 纸面部件库 [parts/README.md](parts/README.md)、部件目录 [parts/CATALOG.md](parts/CATALOG.md) |
| 选音效（片头、转场、重点、按钮）；加新音效 | 音效库 [sfx/README.md](sfx/README.md)、音效目录 [sfx/CATALOG.md](sfx/CATALOG.md)；用法原则见频道档案「频道声音」 |
| 逐条判定硬规则；做审看片 | 检查工具 [checks/README.md](checks/README.md) |
| 第 11 步发布包：关键词、标题、描述、标签、缩略图、上传设置的频道约定 | 频道档案「发布包」；缩略图素材、叠字模板和生图提示词模板在 [thumbnail/](thumbnail/README.md)。流程层工具在仓库根目录：叠字 [tools/thumbnail](../../tools/thumbnail/README.md)、关键词调研和搜索结果页对比 [tools/youtube-research](../../tools/youtube-research/README.md)、字幕 SRT [tools/words-to-srt](../../tools/words-to-srt/README.md) |
| 第 12 步 Shorts 竖版：改排、截帧、渲染、配音轨 | 频道档案「Shorts」；命令是底座的 `npm run short`，见 [stage/README.md](stage/README.md)「竖版 Shorts」 |
| 第 12 步 Shorts 封面：版式、安全区、设计卡、小炸贴纸生图 | 频道档案「Shorts」的「封面」；规则、版式数值和生图提示词模板在 [shorts-cover/](shorts-cover/README.md)；出图工具在仓库根目录 [tools/shorts-cover](../../tools/shorts-cover/README.md) |
| 第 13 步上传：目标频道、清单的上传设置取值、凭据、Google Cloud 项目 | 频道档案「发布包」的「上传到 YouTube」；上传工具在仓库根目录 [tools/youtube-upload](../../tools/youtube-upload/README.md) |
| 片尾接频道固定的结束语（录音、表演、按钮、音效） | 结束语 [outro/README.md](outro/README.md)；接到一期用底座的 `npm run outro` |
| 坐纸飞机跨行 | 部件库 [parts/plane.md](parts/plane.md)，动作见动作目录「纸飞机的动作」 |
| 期目录、大文件库（`RAYCHUI_MEDIA_ROOT` 的本机取值）、清单格式 | 频道章程「存储与目录」 |

- **带路角色**是小炸，动作只从动作库取用。
- **认可样例 1 号的本期数据**在 [stage/fixtures/v11/](stage/fixtures/v11/)：想看主编认可的画面用了多大的站点、怎样的取景和显现，对照这份数据和成片看。
- **本期素材根**目前照 [stage/fixtures/previz-12/](stage/fixtures/previz-12/) 的写法，取大文件库根 `$RAYCHUI_MEDIA_ROOT`：本期文件写 `episodes/<期名>/…`；画布纸张、笔等 v11 素材还没有单独入库，写 `reference/v11/assets/…`。

## 试验品

`guide/`、`catalog/`、`templates/`、`tools/` 是上一轮按段制作的试验品，不是频道基准，留作了解。其中的图形部件要进频道层，按频道章程的三条入库标准重新判断。`fasttrack/` 是 2026-12-10 停用的快轨场景模板，留作记录，不是频道基准；现行做法见频道档案「每期独立设计」。
