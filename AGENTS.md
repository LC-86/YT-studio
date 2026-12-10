# YT-studio

## 项目目标

YT-studio 是一套由 AI Agent 协作完成的 YouTube 视频制作工作流。它把 AI 概念、工具和实际用法整理成观众能听懂的解说，并用动画、图示和按稿件生成的示意画面辅助讲解。

## 制作流程

1. **选题与资料**：第 0 步（`prompts/00-选题.md`）每周从中文区已验证的爆款视频里找内容，按蹭热度、吃长尾、赌爆款三类核对英文区需求，出带证据的候选表交主编圈选；候选表和证据放仓库外。圈中后明确本期观众、要回答的问题和讲解范围，记录支撑关键说法的来源。
2. **脚本与分镜设计**：写出口播稿，标明讲解顺序，以及每段需要配合的动画、图示或示意演示。口播定稿、配音和逐词时间表有了以后，先做分镜设计（`prompts/05b-分镜设计.md`，产出 `storyboard/` 下的分镜文件、构图草图和分镜页，用 `storyboard lint` 自查），再排画布和路线。默认不真实复测：原片里的操作、实验和结果按稿件内容生成示意画面，不用真实录屏和截图，口播用转述口吻（频道档案「演示与画面来源」）。
3. **画面与配音**：按分镜制作动画和素材，生成或录制配音，并同步字幕与画面。
4. **成片检查**：检查事实准确性、讲解是否清楚，以及画面、口播和字幕是否对应，交付可预览的视频。交给主编验收的成片要先登记为待审版本，给主编的播放说明是“打开工作台”。登记和返修的做法见 `docs/agents/review-desk.md`。
5. **收库与发布**：主编验收后收库（`prompts/10-收库.md`），再准备发布包（`prompts/11-发布包.md`）：缩略图、标题、描述、章节、字幕和上传设置汇总成本机预览页交主编确认；默认 3 套缩略图和标题全上 YouTube「测试和比较」。Shorts 由第 12 步从整期扫描打分选段、必要时删掉拖沓句子，做成竖版短视频，每条配一张自定义封面（`prompts/12-Shorts竖版.md`，封面工具 `tools/shorts-cover`），同样汇总成本机预览页交主编确认。两步都确认后，第 13 步上传（`prompts/13-上传.md`）：按主编定的公开时间，用 YouTube Data API 把长视频和 Shorts 传成私享 + 定时公开，API 做不了的「测试和比较」和 Shorts「相关视频」用 Cua Driver 在 Studio 补。

用场景模板做的长视频走快轨：步骤、自查门槛和两个确认点见 `prompts/快轨流程.md`，计时和 5 个指标见 `tools/fasttrack-timing/README.md`。哪些片子走快轨、哪些确认可以合并，以频道档案为准。

## 样片与参考案例

在仓库根目录的 `samples/` 下为每个项目建一个子目录，存放该项目的样片和参考案例。Git 忽略整个 `samples/` 目录。

## 临时文件和缓存

放哪只在一处决定：环境变量 `RAYCHUI_TMP`，默认 `/Volumes/MySSD/80-Runtime/tmp`；所在的盘没挂载就报错，不退回系统临时目录。新写的命令和测试调 `tools/workdir` 里的函数，见 `tools/workdir/README.md`。

## 渲染排队
本机同时只渲一条整片。超过 1800 帧（60 帧/秒下 30 秒）的视频或 PNG 序列渲染自动排队，先到先渲；30 秒以内的短段和静帧不排。检查工具发起的全长对照渲染也排队。命令细节见 `tools/render-queue/README.md`。

- 渲染只用画布底座的命令（`npm run render`、`previz`、`short -- make`）或 `tools/render-queue/render-queue run -- <命令>`。不直接 `npx remotion render`，不自写分段脚本，不写等负载降下来的循环。
- 不传 `--concurrency`（整片的并发由队列定）；出成片不设 `RAYCHUI_RENDER_CHROME_MODE`（只给测试用）。
- 整片渲染放后台跑。排队中是正常等待，不算卡住，不要重复提交。
- **主编审片后提交的修改需要整片重渲时，提交渲染后立刻 `tools/render-queue/render-queue bump <编号>`**，插到正在渲的那条后面，不打断当前条。这次返修之后成片检查发起的全长对照渲染，排上队后也照样 `bump`。
- **机器检查打回、主编还没看过的重渲，不 `bump`，排队尾。**
- 编号在 `status` 的排队列表里。打包完才登记，所以等渲染日志出现「排队中」再查；没出现「排队中」就开渲的不用 `bump`。
- 在渲的整片要给别的让路用 `pause` / `resume` / `bump <编号> --now`，不杀进程。只对画布底座的分段整片（超过 1 分钟）有效；
- 工作区的底座还没带排队（`audit` 列为「未带排队」）时，先合入主分支；暂时合不了的，用主目录那份包着跑：`/Volumes/MySSD/10-Projects/apps/YT-studio/YT-studio/tools/render-queue/render-queue run --label <期名> --out <成片.mp4> -- npm run render -- …`。

| 要做什么 | 命令（在仓库根运行） |
| --- | --- |
| 看在渲、排队、中断的任务和进度 | `tools/render-queue/render-queue status` |
| 查有没有队列外的整片渲染、哪些工作区没带排队 | `tools/render-queue/render-queue audit`（有队列外整片时退出码 1） |
| 把排队中的一条提到队首 | `tools/render-queue/render-queue bump <编号>` |
| 让在渲的整片让路、再接着渲 | `tools/render-queue/render-queue pause [编号] [--now]`、`resume <编号>` |
| 插队并让在渲的让一次路（它自动接着渲） | `tools/render-queue/render-queue bump <编号> --now` |
| 电脑或 Orca 重启后恢复中断的任务 | 先看 `status`，确认列出的中断任务都还要渲，再 `tools/render-queue/render-queue rerun --interrupted`；只恢复一条用 `rerun <编号>` |

## 开工前检查
开始修改前运行 `tools/preflight`，通过才动手。不通过时先核对改动的用途和归属；需要处理归属不明的内容，或清理可能丢失已有工作时，保留现场，等用户确认处理方式。

## 检查
- 每次改动后跑 `local-ci <仓库目录> quick`（即 `tools/ci.sh quick`，按改动路径选组；需要全跑快检时用 `tools/ci.sh quick --all`）；`full` 每晚后台、发布或对外之前跑。各档跑什么看 `tools/ci.sh list`。需要 Node、`uv`、系统 `ffmpeg`。
- 快检目标 2 分钟内，超了脚本会提醒；耗时记在工作目录的 `yt-studio-ci-timing.jsonl`。临时文件和工作目录见 `tools/workdir/README.md`。
- 新增测试默认进快检；要渲染、要大文件库或慢的，在测试里按 `RAYCHUI_MEDIA_ROOT` 跳过（由 `tools/repo-rules/check` 检查目录已接入）。
- 测试一律不弹窗口、不抢鼠标键盘（由 `tools/repo-rules/check` 检查）。
- 功能地图看 `tools/verify/verify list`，验证某个功能跑 `tools/verify/verify <id>`，证据在 `/Volumes/MySSD/80-Runtime/ai-test/YT-studio/verify/<id>/latest/`。发布或对外之前，对本次涉及的功能逐个跑，把证据目录和 `summary.md` 附进汇报。

## 提交与推送
每次任务完成前提交并推送到 GitHub 对应分支，只含本任务改动；没有文件改动用空提交记录交付。推送后运行 `tools/handoff`，把最后一行贴进汇报。

## Agent skills

### Issue tracker

使用 `LC-86/YT-studio` 的 GitHub Issues。见 `docs/agents/issue-tracker.md`。

### Triage labels

使用 Matt Pocock 工程技能的五个默认标签。见 `docs/agents/triage-labels.md`。

### Domain docs

采用单一领域上下文。见 `docs/agents/domain.md`。

### 审片工作台

使用审片工作台登记待审版本、读取主编的验收意见、登记带回应的返修版本。见 `docs/agents/review-desk.md`。
