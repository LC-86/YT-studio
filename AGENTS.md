# YT-studio

AI Agent 协作制作 YouTube 解说视频：把 AI 概念、工具和用法改写成英语观众听得懂的手帐动画解说。

## 三区地图（单向依赖：频道 → 流程 → 工具）

| 区 | 位置 | 放什么 |
|---|---|---|
| 工具 | `tools/`、`channels/raychui/stage/`（底座）及各库引擎 | 频道无关的命令与引擎，各自 README 是真相源 |
| 制作工作流 | `workflows/` | 频道无关的 5 步主流程（00 选题 → 01 写稿配音 → 02 分镜定调 → 03 整片检查 → 04 发布复盘），`optional/` 放可选步骤 |
| 频道运营 | `channels/raychui/` | `profile.md` 频道唯一真相源；`publish.md`、`shorts.md` 细则；`ops/` 运营台账；期目录 `episodes/` |

## 按任务只读这些

| 你在做 | 读 |
|---|---|
| 选题、写稿、配音 | `workflows/00-discover.md`、`workflows/01-script-voice.md`、`channels/raychui/profile.md`、`skills/yt-voiceover-script/SKILL.md` |
| 分镜、画面、制作、检查 | `workflows/02-preview-gate.md`、`workflows/03-produce-check.md`、`channels/raychui/profile.md`、`skills/yt-sample-cut/SKILL.md`、`skills/yt-render/SKILL.md` |
| 发布、上传、收库、复盘 | `workflows/04-publish-retro.md`、`channels/raychui/publish.md`、`skills/yt-retro/SKILL.md` |
| 登记成片、读主编意见 | `skills/yt-review-desk/SKILL.md` |
| 工具或引擎 | 对应 `tools/<名>/README.md` 或 `channels/raychui/stage/README.md`；不读频道运营文档 |

## 硬铁律

1. **渲染只走底座和队列**：整片一律用底座命令（`npm run render` / `previz` / `short -- make`）或 `tools/render-queue/render-queue run`，不直接 `npx remotion render`；Remotion 插件的 `remotion-render`、`remotion-upgrade` 技能在本仓库不用。细节见 `skills/yt-render/SKILL.md`。
2. **渲染中不在同一工作区跑 `tools/ci.sh`**（它可能重跑 `npm ci` 冲掉渲染，检测到本工作区在渲或排队会拒跑）；杀卡死的渲染浏览器只按本工作区路径精准杀：`pkill -f 'worktrees/<本工作区名>/'`。
3. **解耦纪律**：内容期分支只改本期和频道运营文件，不顺手改 `tools/` 或底座代码；工具优化需求记进 `channels/raychui/ops/tool-improvement-queue.md`，另开工程任务（`ep` 开头的分支改这些路径会被 `tools/repo-rules/check` 拦下）。
4. **红灯不发布、大文件不进仓**：开工前跑 `tools/preflight`，通过才动手（不通过时保留现场，归属不明的内容等用户确认）；合并 PR 进 `main` 以 `tools/ci.sh quick` 绿灯为准；仅正式对外发布成片前要求 `tools/ci.sh full` 绿灯；临时和大文件放 MySSD（`RAYCHUI_TMP`，默认 `/Volumes/MySSD/80-Runtime/tmp`，见 `tools/workdir/README.md`），过程截帧和 `compare.html` 不进仓库。

## 检查与交付

- 每次改动后跑 `tools/ci.sh quick`（按改动路径选组，`--all` 全跑）；`full` 每晚后台跑，正式对外发布成片前也要跑。各档内容 `tools/ci.sh list`。
- 新增测试默认进快检；要渲染、大文件库或慢的，按 `RAYCHUI_MEDIA_ROOT` 跳过；测试一律无头、不抢鼠标键盘。
- 发布或对外前，对涉及的功能跑 `tools/verify/verify <id>`（地图 `verify list`），把证据目录和 `summary.md` 附进汇报。
- 任务完成前提交并推送到对应分支，只含本任务改动；推送后跑 `tools/handoff`，把最后一行贴进汇报。
- 样片与参考案例放仓库根 `samples/<项目>/`（Git 忽略）。

## 协作约定

- Issue：`LC-86/YT-studio` 的 GitHub Issues，见 `docs/agents/issue-tracker.md`；标签见 `docs/agents/triage-labels.md`。
- 领域用词：`GLOSSARY.md`，单一领域上下文见 `docs/agents/domain.md`。
