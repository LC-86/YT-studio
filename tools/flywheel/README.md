# 运营飞轮（本地态）

`tools/flywheel/flywheel describe --json` 给流程卡读契约。Python 3.11+ 标准库，运行在 Mac；**Windows 向同一台 Mac 的 CLI 领租和续租**，不要在 Windows 复制数据库或把 WAL 放共享盘。默认根 `/Volumes/MySSD/80-Runtime/flywheel`，`FLYWHEEL_ROOT` 仅用于隔离运行。不会接管旧 studio-b 运行目录，最小期号 17。

## 离线验收

从仓库根执行 `tools/flywheel/test` 和 `tools/studio-b/bin/test`。后者需要审片台本地 Playwright 与 Chromium headless shell，依赖安装见 `tools/ci.sh`。两套测试自己分配、清理临时根。不要为测试在默认根上执行写命令。

## 流程卡边界

- 北京时间 09:00 推卡由上游负责。用 `candidate add` 传实际推送时间，默认当天 13:00 截止；`tick` 只在严格晚于截止时选卡，故同刻 `veto` 优先。手选优先于到期卡；有在制期时只排队。`on/off` 是本地开关，不负责启用定时任务。
- `--handoff` 可传当日日卡归档或单个 `radar.handoff.v1`；也可预置 `inbox/<YYYY-MM-DD>/cards.json`。用唯一规范来源匹配 `source_video_internal`，登记时冻结内容，不用上游卡号猜。缺原文只落 `flywheel.pick.v1` 选题凭证，`next` 返回 `complete_handoff`，须工种补齐，不能伪造证据交制作。完整包可直接给 `tools/studio-b/bin/studio-b init <slug> --from-handoff <path>`。
- `next.actions` 是计划，不是外发授权。`deterministic` 表示确定操作，`needs_agent` 需拉工种。执行前复核 `status` 的总闸、基建、阻断态和 `epoch`。`gate record` 保存本次输入的 64 位小写 SHA-256 和已有报告的绝对路径，流程卡按修订及轮次保存报告，不要覆盖旧文件。换输入重新登记会废弃旧通过及其下游；返修换输入不清零。第 3 次失败后仅 `resume <slug> --by leo --note ...` 开新修订。SQLite 为准，产物写入失败可由后续 `tick` 补写。
- 整片先 `lease acquire`，每个任务使用全局不复用的 `job-id`，5 分钟内续租，心跳失败立即停止；结束 `release`。Windows 凭证须通过主机名、时效、基准（`benchmark_passed=true` 且最低 SSIM ≥ 0.97）和 `stage/fonts/` 五个字体逐文件对照，否则按 `infra-check` 回退 Mac。租约不替代底座队列或制作线的两次整片硬限。
- `READY_PRIVATE` 只给私密动作。上传适配层须在同一库 `BEGIN IMMEDIATE` 复核 epoch、停机态和封印后写入 `publish_video_id`、`phase=PRIVATE`。L3 要求 `calibration_ledger` 同期同 `seal_sha` 的 `leo_verdict=approved`；L4 略过抽查。排期建议避开本库已占的 23:00 档，线上写入前仍要复核远端占档并核对 epoch；成功回填 `scheduled_at_bj` 和 `SCHEDULED`，公开后 `PUBLISHED`。`kill` 先持久叫停、递增 epoch，再交可选 `kill_hook`；本地请求不等于线上已撤销。此卡不调用上传、排期或撤销 API。
- 双路出 3 套，AI 选默认；公开前在同一抽查内确认或换图，不单独增加 `human_touches`。每期一行 `calibration_ledger`；每次 Token 预检写 `token_preflights(checked_at_bj,healthy)`，不存凭据。`stats --promotion` 要求最近连续 3 期零插手且抽查全过、168 小时无纠偏、过去 7 个滚动 24 小时段都有健康记录且无失败；缺证据不晋级，切级只影响新期。
- CLI 默认只记去重 `outbox`，不发消息。已单独授权的宿主可注入 `cli.main(..., sender=outbox.orca_sender)`，测试注入返回 message_id 的假函数。`SENDING/UNCERTAIN` 要先对账，避免重复投递。`tick --dry-run` 不开期、不投递。
