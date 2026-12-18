# 运营飞轮：制作、校准与授权出口

`tools/flywheel/flywheel describe --json` 给流程卡读契约。Python 3.11+ 标准库，运行在 Mac；**Windows 向同一台 Mac 的 CLI 领租和续租**，不要在 Windows 复制数据库或把 WAL 放共享盘。默认根 `/Volumes/MySSD/80-Runtime/flywheel`，`FLYWHEEL_ROOT` 仅用于隔离运行。不会接管旧 studio-b 运行目录，最小期号 17。

## 离线验收

从仓库根执行 `TZ=America/Los_Angeles tools/flywheel/test` 和 `tools/studio-b/bin/test`。前者用本机假 YouTube、模拟时钟、真实音画命令和审片台的本地服务，需要 ffmpeg、uv、Node 与审片台 npm 依赖。后者还需要审片台本地 Playwright 与 Chromium headless shell，依赖安装见 `tools/ci.sh`。两套测试自己分配、清理临时根。不要为测试在默认根上执行写命令。

## 流程卡边界

- 北京时间 09:00 推卡由上游负责。用 `candidate add` 传实际推送时间，默认当天 13:00 截止；`tick` 只在严格晚于截止时选卡，故同刻 `veto` 优先。手选优先于到期卡；有在制期时只排队。`on/off` 是本地开关，不负责启用定时任务。
- `--handoff` 可传当日日卡归档或单个 `radar.handoff.v1`；也可预置 `inbox/<YYYY-MM-DD>/cards.json`。用唯一规范来源匹配 `source_video_internal`，登记时冻结内容，不用上游卡号猜。缺原文只落 `flywheel.pick.v1` 选题凭证，`next` 返回 `complete_handoff`，须工种补齐，不能伪造证据交制作。完整包可直接给 `tools/studio-b/bin/studio-b init <slug> --from-handoff <path>`。
- `next.actions` 是计划，不是外发授权。`deterministic` 表示确定操作，`needs_agent` 需拉工种。执行前复核 `status` 的总闸、基建、阻断态和 `epoch`。`gate record` 保存本次输入的 64 位小写 SHA-256 和已有报告的绝对路径，流程卡按修订及轮次保存报告，不要覆盖旧文件。换输入重新登记会废弃旧通过及其下游；返修换输入不清零。第 3 次失败后仅 `resume <slug> --by leo --note ...` 开新修订。SQLite 为准，产物写入失败可由后续 `tick` 补写。
- 整片先 `lease acquire`，每个任务使用全局不复用的 `job-id`，5 分钟内续租，心跳失败立即停止；结束 `release`。Windows 凭证须通过主机名、时效、基准（`benchmark_passed=true` 且最低 SSIM ≥ 0.97）和 `stage/fonts/` 五个字体逐文件对照，否则按 `infra-check` 回退 Mac。租约不替代底座队列或制作线的两次整片硬限。
- `next` 的排期仅为本库估计。`publish` 才会调用唯一写网关，核验实际视频、清单、关口、版本及停机态，按 `--list-schedule` 的本地上传状态（含保护期）和飞轮占档取下一个北京时间 23:00，留足 45 分钟。手工在 Studio 改过的档位请先核对本机状态；这不是远端频道全量排期查询。
- 双路出 3 套，AI 选默认；公开前在同一抽查内确认或换图，不单独增加 `human_touches`。每期一行 `calibration_ledger`；每次 Token 预检写 `token_preflights(checked_at_bj,healthy)`，不存凭据。`stats --promotion` 要求最近连续 3 期零插手且抽查全过、168 小时无纠偏、过去 7 个滚动 24 小时段都有健康记录且无失败；缺证据不晋级，切级只影响新期。
- CLI 默认只记去重 `outbox`，不发消息。已单独授权的宿主可注入 `cli.main(..., sender=outbox.orca_sender)`，测试注入返回 message_id 的假函数。`SENDING/UNCERTAIN` 要先对账，避免重复投递。`tick --dry-run` 不开期、不投递。

## 第 17 期起的调用顺序

运行期只读输入清单为 `$FLYWHEEL_ROOT/episodes/<slug>/inputs.json`，路径都填绝对路径，禁止链接、旧库或保护期。示例字段（用实际路径和验收票号替换）：

```json
{
  "data":"/work/data", "narration":"/work/narration",
  "video":"/media/ep17-demo/film.mp4", "media_root":"/media",
  "primary":"/work/primary.json", "secondary":"/work/secondary.json",
  "manifest":"/repo/ep17-demo/publish/upload.json", "ticket":207,
  "repo":"/repo", "record_dir":"/repo/ep17-demo/reviews"
}
```

`data` 是画面三份数据目录，可另设 `assets`、`episode`、`provenance`。`narration` 需含带片尾 `final.wav`、稿子、`picks.json`、`words.json` 和 `route.json`，可另设 `script`、`words`、`route`、`mapping`、`scripts`、`takes`、`ref_film`。清单 `episode` 等于 slug，只含一条 `long`，文件路径与 `video` 相符。审片台默认 `http://127.0.0.1:5174`，可用 `REVIEW_DESK_URL` 指向本机其他端口。

```sh
F=tools/flywheel/flywheel
S=ep17-demo
$F describe --json
$F next --json
# 按 next 逐关提交真实制作报告；seal 关 input-sha 必须是 MP4 本身的 SHA-256。
$F gate record "$S" seal --input-sha "$SHA" --verdict pass --report "$REPORT"
$F gate run "$S" G_REDLINE_DATA
$F gate run "$S" G_SOUND_MASTER
$F gate run "$S" G_FILM
$F cover record "$S" --by ai --version A
$F gate run "$S" G_AESTHETIC
# 本机审片台登记可提前执行。若尚未登记，L3 私享核验后自动登记。
$F review register "$S"
```

双审前运行 `tools/aesthetic/aesthetic refs --verify`；需要全长原速带声代理才执行 `tools/aesthetic/aesthetic build-proxies --out "$OUT"`，每部不超过 80 MB。`tools/aesthetic/aesthetic prepare --video "$VIDEO" --out "$OUT"` 生成两个隔离的 `task.json`，只给各审查员自己的包。`tools/aesthetic/aesthetic adjudicate --primary "$P" --secondary "$Q" --out "$VERDICT"` 退出码 0 通过、1 返修、2 报告非法。分差大于 1.5 不给该维平均分，须人工抽查；双审同维、同严重度、时间相交才记确认。准备和裁决均不自动调模型。

**以下是生产命令说明，不是运行授权。** `G_TOKEN` 会联网探活；`publish` 和 `kill` 会写 YouTube。只在 Leo 确认账号、动作、版本、范围后逐项执行。禁止在真实根使用测试时钟。

```sh
$F gate run "$S" G_TOKEN      # 17 保片暂停；恢复授权后重跑这一条，不重渲
$F publish "$S" --confirm "$SHA"   # L3 无批准只私享；已有同版批准或 L4 会继续排期
$F cover record "$S" --by leo --version B  # 可选：关口②换图留痕，不调用换图 API
$F calibration import "$S"   # 合并 review-*.json，重建 calibration/ledger.jsonl
$F publish "$S" --confirm "$SHA"   # 排期前重新归并，不信任 submitted；已排期不重复写
$F kill "$S" --by leo --confirm "$VIDEO_ID"
$F stats --promotion
$F level set L4 --by leo     # 单独授权，仅影响新开期；退回用 L3
```

`needs-revision` 记干预，`this-episode` 逐条由 `recheck[].result=resolved` 关闭，`channel-rule` 按意见去重进入纠偏表。新版本不能复用原私享视频或上传会话；已上传后返修须先交人工核对。`kill` 先原子置 `KILL_REQUESTED`、递增 epoch，再用 `halt.py` 撤排并回读；成功 `UNSCHEDULED`，回执在 `episodes/<slug>/kill-receipt.json`。失败禁止继续发布，立即用返回的 Studio 链接人工核实。
