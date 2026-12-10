# RayChui

讲给英语观众的 AI 知识讲解频道：小炸带着观众穿过一张实验室手帐画布，一镜到底讲完。

## 运营文档

- [profile.md](profile.md)：频道唯一真相源，固定基因、规格、硬规则、声音、确认节奏、存储与目录、数据栏。
- [publish.md](publish.md)：发布包与上传规范。[shorts.md](shorts.md)：Shorts 规范（第一阶段不做）。
- [ops/](ops/)：选题池、上线数据复盘、工具与积木优化需求池。
- [guide/](guide/)：画面底线清单（交主编前必过）、手帐材质规范（风格参考）、内容源频道。
- `频道档案.md`、`频道章程.md`、`认可样例.md` 只是旧引用的索引。

做一期照仓库根 `workflows/` 走；用词见 [GLOSSARY](../../GLOSSARY.md)。

## 频道资产与工具

| 要做的事 | 读哪里 |
|---|---|
| 本期数据（布局、路线、逐词时间表）、校验、渲染、预演、竖版 Shorts、`where` | 画布底座 [stage/README.md](stage/README.md)；格式 [stage/docs/data-format.md](stage/docs/data-format.md)、[source-format.md](stage/docs/source-format.md)、[previz.md](stage/docs/previz.md) |
| 分镜文件、自查、分镜页 | [tools/storyboard](../../tools/storyboard/README.md) |
| 小炸动作 | 动作库 [zig/README.md](zig/README.md)、目录 [zig/CATALOG.md](zig/CATALOG.md)、新增动作 [zig/ENGINE.md](zig/ENGINE.md) |
| 纸面部件、纸飞机 | 部件库 [parts/README.md](parts/README.md)、[parts/CATALOG.md](parts/CATALOG.md)、[parts/plane.md](parts/plane.md) |
| 音效 | 音效库 [sfx/README.md](sfx/README.md)、[sfx/CATALOG.md](sfx/CATALOG.md) |
| 硬规则判定、画面底线检查、审看片 | 检查工具 [checks/README.md](checks/README.md) |
| 片尾结束语 | [outro/README.md](outro/README.md)；接到一期用底座 `npm run outro` |
| 缩略图素材与模板 | [thumbnail/](thumbnail/README.md)；叠字 [tools/thumbnail](../../tools/thumbnail/README.md) |
| Shorts 封面 | [shorts-cover/](shorts-cover/README.md)；出图 [tools/shorts-cover](../../tools/shorts-cover/README.md) |
| 关键词调研、字幕、上传、频道数据 | [tools/youtube-research](../../tools/youtube-research/README.md)、[tools/words-to-srt](../../tools/words-to-srt/README.md)、[tools/youtube-upload](../../tools/youtube-upload/README.md)、`tools/youtube-analytics` |

- **带路角色**是小炸，动作只从动作库取用。
- 活基准第一期 v8 的本期数据在 [episodes/01-page-three/data/](episodes/01-page-three/data/)，想看认可画面用了多大的站点、怎样的取景和显现，对照这份数据和成片看。
