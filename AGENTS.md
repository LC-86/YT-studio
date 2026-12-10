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

## 开工前检查

开始修改前，运行 `git status --short --untracked-files=all`。只有命令成功且输出为空，才开始动手。

发现已暂存、未暂存或未跟踪的内容时，先核对改动的用途和归属，按已有授权整理，并重新检查。需要处理归属不明的内容，或清理可能丢失已有工作时，保留现场，等用户确认处理方式。

## 检查

检查命令写在仓库根目录的 `.local-ci.json`，用 `local-ci <仓库目录> quick|full` 运行；没有 `local-ci` 时在仓库根目录直接运行对应命令。两档的实际步骤都在 `tools/ci.sh`。临时文件按 `tools/workdir` 的约定放（`RAYCHUI_TMP`，默认 `/Volumes/MySSD/80-Runtime/tmp`；盘没挂载就报错停下），跑完删掉。需要 Node、`uv` 和系统 `ffmpeg`。各组（审片工作台、画布底座、检查工具、YouTube 上传、叠字工具、Shorts 封面、提示词检查、快轨计时、渲染排队、动作库、部件库）独立跑，一组失败后面照跑，结尾列出失败的组。

- `quick`（快检）：不用频道大文件库（脚本会清掉 `RAYCHUI_MEDIA_ROOT`）、不渲染成片，目标 2 分钟内（实测 1 分钟上下，机器忙时约 1.5 分钟）。每次改动后运行。
  - 审片工作台：依赖安装、类型检查、接口测试（vitest）。
  - 画布底座（`channels/raychui/stage`）：依赖安装、类型检查、测试（下面 6 个文件除外）、第一期源数据一致性核对（`npm run anchors -- check`）和平移自测（`check --shift 10`），以及每一期的字幕排版检查（`npm run captions`：不超过 3 行、胶带在画面内、一句拆块不留尾巴）。不进快检的是 `front-render`、`previz`、`previz-report`、`render-library`、`validate-zig-cli`、`zig-library`；`paper-tile`、`plane` 里读大文件库的用例在快检里跳过。
  - 检查工具（`channels/raychui/checks`）：`check test`，读大文件库和看成片的用例跳过。
  - YouTube 上传（`tools/youtube-upload`）：清单到请求体的测试，加对着本机假服务的命令行测试，不联网。快检和全量都跑。
  - 叠字工具（`tools/thumbnail`）：命令行测试（现画底图），含 K1 定稿图逐像素回归；用 `uv` 装 Pillow。快检和全量都跑。
  - Shorts 封面（`tools/shorts-cover`）：命令行测试（贴纸现画，不用大文件库），用审片工作台的 Playwright 无头渲染。快检和全量都跑。
  - 提示词检查（`tools/check-prompts`）：扫 `prompts/*.md`，出现要求真实复做、复测、录屏、截图的指令就报错并给出文件和行号；否定句和 `allow.json` 白名单放行，规则见 `tools/check-prompts/README.md`。快检和全量都跑。
  - 快轨计时（`tools/fasttrack-timing`）：命令行测试，给假的计时记录和验收记录，看打印出的 M1–M5 和合格判断；只读写本地文件。快检和全量都跑。
  - 纸面部件库（`channels/raychui/parts`）：只跑 `tests/test_plane.py`。
  - 小炸动作库（`channels/raychui/zig`）：测试都读大文件库，只在全量跑。
- `full`（全量）：脚本显式设 `RAYCHUI_MEDIA_ROOT`（环境里已设则沿用，否则用主目录的 `samples/raychui/channel-media`；目录不存在就失败）和 `CHECKS_VIDEO=1`，上面这些工程里读大文件库和看成片的用例都跑；只有浏览器检查里要真实样片的 5 条仍按 `REVIEW_DESK_SAMPLE` 跳过。约 8–20 分钟（小炸取用有缓存时短）。每晚后台运行一次，发布或对外之前再运行一次。合并不追加检查。
  - 审片工作台：快检内容，加浏览器检查（Playwright，本机无头运行，浏览器装在 `PLAYWRIGHT_BROWSERS_PATH`，未设置时用 `/Volumes/MySSD/80-Runtime/dev-cache/playwright`）。
  - 画布底座：依赖安装、类型检查、全部测试文件（含渲染和十分钟预演）、一致性核对和平移自测。
  - 检查工具、小炸动作库、纸面部件库：`check test`、`zig test`、`parts test` 全部。
- 新增的画布底座和检查工具测试默认进快检；要渲染、要大文件库或慢的，在测试里按 `RAYCHUI_MEDIA_ROOT` 跳过，或在 `tools/ci.sh` 里排除。新增的部件库测试默认只进全量。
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
