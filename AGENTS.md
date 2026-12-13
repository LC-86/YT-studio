# YT-studio 协作入口

为英语观众制作 AI 手帐动画解说。工作说明用简体中文，给主编看英文材料时附中文释义。排期按北京时间。

## 从任务找资料

频道 → 流程 → 工具。通用命令在 `tools/`，制作判断在 [production](workflows/production.md)，频道规则与资产在 `channels/raychui/`，每期成果进对应的 `episodes/` 子目录。

- 内容任务先看[频道档案](channels/raychui/profile.md)，再读流程对应小节。只有选题时翻内容源。
- 写稿另看[口播卡](skills/yt-voiceover-script/SKILL.md)，分镜与验片看[视觉判断](channels/raychui/guide/visual-craft.md)，包装看[发布约定](channels/raychui/publish.md)。
- 工程任务从目标代码和测试入手。底座目录 `channels/raychui/stage` 内用 `npm run schema` 看契约，检查入口为 `channels/raychui/checks/check --help`。检查器的设计理由见 [ADR 1](docs/adr/0001-checks-recompute-stage-semantics.md)。

## 工作区安全

开工跑 `tools/preflight`，红灯保留现场。整片只走底座或 `tools/render-queue/render-queue`。排队或渲染中不要在同一工作区跑 CI，重装依赖会打断渲染。处理卡死的浏览器仅用 `pkill -f 'worktrees/<实际工作区名>/'`，先核对匹配范围。临时文件进 `RAYCHUI_TMP`，过程图和大文件不进仓。

改后跑 `tools/ci.sh quick`，正式发片前另过 full。对外前用 `tools/verify/verify list` 找对应验收项，附证据和总结。仅提交本任务，获准推送后回报 `tools/handoff` 末行。

事项记在 GitHub `LC-86/YT-studio` Issues。用 gh 查未分配、无阻塞的子事项，原生依赖记录阻塞，wayfinder:map 标计划。多行正文用文件；对外创建或更新先获授权。
