---
name: yt-render
description: YT-studio 渲染操作卡。渲整片、预演、Shorts、短段或静帧，查队列、插队、暂停续渲，处理卡死的渲染浏览器时用。
---

# yt-render：渲染走底座和队列

本机同时只渲一条整片。超过 1800 帧（60 帧/秒下 30 秒）的视频或 PNG 序列自动排队，先到先渲；30 秒以内的短段和静帧不排。命令细节以 `tools/render-queue/README.md` 和 `channels/raychui/stage/README.md` 为准。

## 怎么渲

- 只用底座命令：`npm run render`、`npm run previz`、`npm run short -- make`（在 `channels/raychui/stage/`），或 `tools/render-queue/render-queue run -- <命令>` 包着跑。
- Remotion 插件里的 `remotion-render`、`remotion-upgrade` 技能在本仓库不用；不直接 `npx remotion render`，不自写分段或拼接脚本，不写「等负载降下来」的循环。
- 不传 `--concurrency`（队列定）；出成片不设 `RAYCHUI_RENDER_CHROME_MODE`（只给测试）。
- 整片放后台跑。日志出现「排队中」是正常等待，不重复提交。超过 1 分钟的整片底座自动分段；中断后**重跑同一条命令**只补没渲完的段。
- 局部核查用 `npm run render -- … --frames <起>-<止>`（≤ 1800 帧不排队），或从成片 `ffmpeg -ss <秒> -t <秒>` 抽帧。
- **零代码局部返修**：返修小毛病时，每改一处只用 `--frames <起>-<止>` 渲改动那 10–30 秒短段验收（不进整片队列）；这一轮全部改完、定稿后再排一次整片。严禁每改一处都重渲整片。规程见 `workflows/03-produce-check.md` 第 4 节「零代码局部返修」。

## 队列

| 要做什么 | 命令（仓库根，前缀 `tools/render-queue/render-queue`） |
|---|---|
| 看在渲、排队、中断和进度 | `status` |
| 查队列外整片、没带排队的工作区 | `audit`（有队列外整片退出码 1） |
| 排队中的一条提到队首 | `bump <编号>` |
| 插队并让在渲的让一次路 | `bump <编号> --now` |
| 让在渲的整片让路 / 接着渲 | `pause [编号] [--now]` / `resume <编号>` |
| 重启后恢复中断任务 | 先 `status` 确认都还要渲，再 `rerun --interrupted`；单条 `rerun <编号>` |

- **主编审片后的返修整片重渲**：提交后等日志出现「排队中」，查编号，立刻 `bump <编号>`（插到在渲那条后面，不打断）。
- **机器检查打回、主编还没看过的重渲**：不 `bump`，排队尾。
- 给别人让路用 `pause` / `bump --now`，不杀进程（只对底座分段整片有效）。
- 工作区底座还没带排队（`audit` 列「未带排队」）：先合入主分支；合不了就用主检出那份包着跑 `/Volumes/MySSD/10-Projects/apps/YT-studio/YT-studio/tools/render-queue/render-queue run --label <期名> --out <成片.mp4> -- npm run render -- …`。

## 渲染中的禁区

- **渲染中不在同一工作区跑 `tools/ci.sh`**：快检发现依赖戳不对会重跑 `npm ci`，冲掉 `node_modules/.remotion/` 里的浏览器，正在渲的全部挂掉。`ci.sh` 查到本工作区在渲或排队会拒跑，等渲完再跑；新工作区先跑一次 `tools/ci.sh quick` 再开渲。
- **杀卡死的渲染浏览器只按本工作区路径精准杀**：`pkill -f 'worktrees/<本工作区名>/'`。多个工作区共用同一版 chrome-headless-shell，按进程名、版本号或 `chrome-for-testing` 全局杀会杀掉别人的渲染。

## 出问题时

- 超时（`Waiting for root component to load`）：先 `(cd channels/raychui/stage && npm run raf-probe)`；`STALLED` 就隔两分钟再跑一次，仍不过报告协调者，不循环重提。
- 一启动就 `Target closed`：直接跑浏览器加 `--dump-dom` 看报错；是 `icudtl.dat not found` 时，把 `node_modules/.remotion/chrome-headless-shell/.../chrome-headless-shell-mac-arm64` 移到 `node_modules/.remotion/chs-fresh/`，原路径留一个相对符号链接。
- 渲完核对帧数、时长和 `route.json` 一致。
