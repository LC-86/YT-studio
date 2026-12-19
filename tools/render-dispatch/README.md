# 跨机整片渲染

在 Mac 仓库根目录运行。沿用底座的 `RAYCHUI_MEDIA_ROOT`、`REMOTION_BROWSER_EXECUTABLE` 和 `RAYCHUI_TMP`；先在 `channels/raychui/stage` 安装锁定的 npm 依赖。Mac 需 Python 3.11+、Node 24、ffmpeg、ffprobe 和可用的 `render-queue`。

```sh
tools/render-dispatch/render-dispatch health --json
tools/render-dispatch/render-dispatch render --data "$DATA" --assets "$ASSETS" --host mac --dry-run --json
tools/render-dispatch/render-dispatch render --data "$DATA" --assets "$ASSETS" \
  --out "$OUTPUT/final.mp4" --job-id my-job --host auto --json
tools/render-dispatch/render-dispatch cancel --job-id my-job
```

- `--dry-run` 完整预检后只在 Mac 试渲第 0 帧并用 ffprobe 验证，不派副机、不领整片票。无需 `--out`，临时任务包在数据盘上，用完自动删除。预检或试渲失败退出 2，错误 JSON 在 stderr。
- `--job-id` 默认由输出绝对路径生成；跨次重试使用相同 ID，限小写字母、数字、`-`、`_`。`--host mac` 不探测；`windows` 和 `auto` 都**允许安全回退**，以返回的 `host` 和 `fallback_reason` 为准。`--frames 0-119` 表示首尾都算的 120 帧。
- `--audio` 是与所选画面等长的本机 WAV 母带。省略时底座在 Mac 按路线混出 WAV；无音源时成片无声。不要把音频放进任务包。`finish-receipt.json` 与输出同目录，每部片用独立输出目录。
- 本机状态在 `<工作目录>/render-dispatch/<job_id>/`，含 `events.jsonl`、`remote_fence.json`、`agent.log` 和独立的 `windows/`、`mac/` 子目录。排障先看事件和 agent 原始日志。重跑核对输入指纹、段源机器、版本、代次、校验和和 PTS；旧代次不可回收为新代次。不要手动改租约或删除活动目录。
- `hold` 持有同一张整片票直到收口或故障隔离。每段独立授权；Mac 先落盘再发 READY，Windows 每 10 秒心跳，Mac 超过 32 秒未见新心跳就停发租约。取消后只有同次尝试的停机回执或最后一次 60 秒硬租约过期再加 10 秒安全窗才能换代。独立守护进程在调度器意外退出时保留队列管道至安全窗结束。`cancel` 取消派发，不会自动再开 Mac；已经转为本机渲染时使用本机进程控制。

## 副机与传输

- 凭证只读，默认 `/Volumes/MySSD/80-Runtime/flywheel/infra/windows-parity.json`。SSH 固定 `windows-render`；远端 Node 24 的 `NODE_PATH` 指向 `E:\Runtime\raychui-render\agent\node_modules`，需要与 stage 一致的 `@remotion/renderer`、`remotion`、`react`、`react-dom`。浏览器必须显式配置 `REMOTION_BROWSER_EXECUTABLE`，不得自动下载到系统盘。
- Windows 运行 `jobs\<job_id>\remote-agent.ts`，无需 Python、Unix 文件锁或源码仓库。控制文件为 READY、CANCEL、status.json；机器名、时钟偏差、浏览器与 Remotion 版本不合即拒绝。所有业务时间为北京时间。
- 默认 `openssh`：按清单询问缺项、分块传 tar、逐文件校验 `.part` 后改名。`taildrop` 只替换大文件传输，仍用 SSH 做控制，需要两边已有可用的 Tailscale CLI、自动接收至 Downloads 和对应授权。`mock` 只供本地测试，写到 `<工作目录>/render-dispatch-mock`，不访问副机。
- 低层入口见 `channels/raychui/stage/scripts/{export-job,remote-agent,finish-job}.ts`。`npm run render -- --video-only --data ... --assets ... --out <目录>` 在本机输出画面任务及段，不压音频。正式跨机任务一律走上述调度入口，不单独启动远端 agent。

验收：`python3 -B -m unittest discover -s tools/render-dispatch/tests -v`。离线测试用本机 v11 素材、真实队列及浏览器，不写 Windows，需预先配置工作盘与浏览器。
