# YT-studio

## 项目目标

YT-studio 是一套由 AI Agent 协作完成的 YouTube 视频制作工作流。它把 AI 概念、工具和实际用法整理成观众能听懂的解说，并用动画、图示和操作演示辅助讲解。

## 制作流程

1. **选题与资料**：明确本期观众、要回答的问题和讲解范围，记录支撑关键说法的来源。
2. **脚本与分镜**：写出口播稿，标明讲解顺序，以及每段需要配合的动画、图示或操作演示。
3. **画面与配音**：按分镜制作动画和素材，生成或录制配音，并同步字幕与画面。
4. **成片检查**：检查事实准确性、讲解是否清楚，以及画面、口播和字幕是否对应，交付可预览的视频。交给主编验收的成片要先登记为待审版本，给主编的播放说明是“打开工作台”。登记和返修的做法见 `docs/agents/review-desk.md`。
5. **收库与发布**：主编验收后收库（`prompts/10-收库.md`），再准备发布包（`prompts/11-发布包.md`）：缩略图、标题、描述、章节、字幕和上传设置汇总成本机预览页，主编确认后自己上传；默认 3 套缩略图和标题全上 YouTube「测试和比较」。Shorts 由第 12 步从整期扫描打分选段、必要时删掉拖沓句子，做成竖版短视频（`prompts/12-Shorts竖版.md`），同样汇总成本机预览页交主编确认。

## 样片与参考案例

在仓库根目录的 `samples/` 下为每个项目建一个子目录，存放该项目的样片和参考案例。Git 忽略整个 `samples/` 目录。

## 临时文件和缓存

放哪只在一处决定：环境变量 `RAYCHUI_TMP`，默认 `/Volumes/MySSD/80-Runtime/tmp`；所在的盘没挂载就报错，不退回系统临时目录。新写的命令和测试调 `tools/workdir` 里的函数，见 `tools/workdir/README.md`。

## 开工前检查

开始修改前，运行 `git status --short --untracked-files=all`。只有命令成功且输出为空，才开始动手。

发现已暂存、未暂存或未跟踪的内容时，先核对改动的用途和归属，按已有授权整理，并重新检查。需要处理归属不明的内容，或清理可能丢失已有工作时，保留现场，等用户确认处理方式。

## 检查

检查命令写在仓库根目录的 `.local-ci.json`，用 `local-ci <仓库目录> quick|full` 运行；没有 `local-ci` 时在仓库根目录直接运行对应命令。

- `quick`（快检）：审片工作台的依赖安装、类型检查和接口测试（vitest）；画布底座的依赖安装、类型检查、锚点编译器测试（`test/anchors`）、第一期源数据一致性核对（`npm run anchors -- check`）和平移自测（`check --shift 10`）。合计约 1 分钟。每次改动后运行。
- `full`（全量）：快检的全部内容，再加审片工作台的浏览器检查（Playwright，本机无头运行，浏览器装在 `PLAYWRIGHT_BROWSERS_PATH`，未设置时用 `/Volumes/MySSD/80-Runtime/dev-cache/playwright`），约 2 分钟。每晚后台运行一次，发布或对外之前再运行一次。合并不追加检查。
- 测试一律不弹窗口、不抢鼠标键盘：浏览器检查的无头模式写死在 `tools/review-desk/playwright.config.ts`，禁止 `--headed`、`--ui`、`--debug` 和 `page.pause()`。

## 提交与推送

每次任务完成前，都要为本次任务创建一次 Git 提交，并推送到 GitHub 对应分支。提交只包含本次任务的改动。若任务没有文件改动，使用空提交记录本次交付。交付前核实远端已收到该提交。

## Agent skills

### Issue tracker

使用 `LC-86/YT-studio` 的 GitHub Issues。见 `docs/agents/issue-tracker.md`。

### Triage labels

使用 Matt Pocock 工程技能的五个默认标签。见 `docs/agents/triage-labels.md`。

### Domain docs

采用单一领域上下文。见 `docs/agents/domain.md`。

### 审片工作台

使用审片工作台登记待审版本、读取主编的验收意见、登记带回应的返修版本。见 `docs/agents/review-desk.md`。
