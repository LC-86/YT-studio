# YT-studio

## 项目目标

YT-studio 是一套由 AI Agent 协作完成的 YouTube 视频制作工作流。它把 AI 概念、工具和实际用法整理成观众能听懂的解说，并用动画、图示和操作演示辅助讲解。

## 制作流程

1. **选题与资料**：明确本期观众、要回答的问题和讲解范围，记录支撑关键说法的来源。
2. **脚本与分镜**：写出口播稿，标明讲解顺序，以及每段需要配合的动画、图示或操作演示。
3. **画面与配音**：按分镜制作动画和素材，生成或录制配音，并同步字幕与画面。
4. **成片检查**：检查事实准确性、讲解是否清楚，以及画面、口播和字幕是否对应，交付可预览的视频。

## 提交与推送

每次任务完成前，都要为本次任务创建一次 Git 提交，并推送到 GitHub 对应分支。提交只包含本次任务的改动。若任务没有文件改动，使用空提交记录本次交付。交付前核实远端已收到该提交。

## Agent skills

### Issue tracker

使用 `LC-86/YT-studio` 的 GitHub Issues。见 `docs/agents/issue-tracker.md`。

### Triage labels

使用 Matt Pocock 工程技能的五个默认标签。见 `docs/agents/triage-labels.md`。

### Domain docs

采用单一领域上下文。见 `docs/agents/domain.md`。
