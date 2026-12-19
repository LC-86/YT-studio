# 运营飞轮：制作、校准与授权出口

`tools/flywheel/flywheel describe --json` 给流程卡读契约。运行在 Mac；Python 3.11+，仅 `render` 通过 uv 加载仓内 studio-b 已锁定的依赖；**Windows 向同一台 Mac 的 CLI 领租和续租**，不要在 Windows 复制数据库或把 WAL 放共享盘。默认根 `/Volumes/MySSD/80-Runtime/flywheel`，`FLYWHEEL_ROOT` 仅用于隔离运行。不会接管旧 studio-b 运行目录，默认最小期号 17。

指定 `--channel-config <path>` 或 `YT_CHANNEL_CONFIG` 时按[频道契约和安全基线](../channel/README.md)选择数据库、保护名单、北京时间档位、媒体和期目录。下文工作树路径、期号和排期均为过渡期默认值；外置配置的 `render` 和 `audio-precheck --slug` 改读 `paths.episodes_dir/<slug>/data`。

## 离线验收

从仓库根执行 `TZ=America/Los_Angeles tools/flywheel/test` 和 `tools/studio-b/bin/test`。前者用本机假 YouTube、模拟时钟、真实音画命令与本地事项审计，需要 ffmpeg、uv、Node。后者还需要共享 Playwright 与 Chromium headless shell，依赖安装见 `tools/ci.sh`。两套测试自己分配、清理临时根。不要为测试在默认根上执行写命令。

## 流程卡边界

- 北京时间 09:00 推卡由上游负责。用 `candidate add` 传实际推送时间，默认当天 13:00 截止。`tick` 只在严格晚于截止时自动选当天的 `PENDING` 卡，不补选往日未决卡。`pick A1 --day 2026-12-19 --by leo` 可手选指定日期的卡；有在制期时排队，手选队列跨日仍优先。`on/off` 是本地开关，不负责启用定时任务。
- **先记否决，再跑 `tick`**。截止同刻否决优先；定时任务迟到时，`veto A1 --day 2026-12-20 --by leo` 对当天尚未绑定开期的 `PENDING` 卡宽限 60 秒（含）。宽限不推迟开期：13:00:01 起 `tick` 即可开期，已开期不能再否决。
- `--handoff` 可传当日日卡归档或单个 `radar.handoff.v1`；也可预置 `inbox/<YYYY-MM-DD>/cards.json`。用唯一规范来源匹配 `source_video_internal`，登记时冻结内容，不用上游卡号猜。缺原文只落 `flywheel.pick.v1` 选题凭证，`next` 返回 `complete_handoff`，须工种补齐，不能伪造证据交制作。完整包可直接给 `tools/studio-b/bin/studio-b init <slug> --from-handoff <path>`。
- `next.actions` 是计划，不是外发授权。`deterministic` 表示确定操作，`needs_agent` 需拉工种。执行前复核 `status` 的总闸、基建、阻断态和 `epoch`。`gate record` 保存本次输入的 64 位小写 SHA-256 和已有报告的绝对路径，流程卡按修订及轮次保存报告，不要覆盖旧文件。换输入重新登记会废弃旧通过及其下游；返修换输入不清零。第 3 次失败后仅 `resume <slug> --by leo --note ...` 开新修订。SQLite 为准，产物写入失败可由后续 `tick` 补写。
- 整片只执行一次 `render <slug> --host auto --job-id <id>`，不先手工领租。飞轮内部原子领唯一租约（300 秒），渲染中每 30 秒续租，失租停止，收尾核对 epoch、票号和成片 SHA 后自动归还。新整片使用全局唯一的 `job-id`，同一次中断恢复沿用原号。Windows 凭证须通过主机名、时效、基准（`benchmark_passed=true` 且最低 SSIM ≥ 0.97）和 `stage/fonts/` 五个字体逐文件对照，否则按 `infra-check` 回退 Mac。租约不替代底座队列或制作线的整片额度。
- **L3：`publish` 只上传私享并回读，不占档。即使审片已 `approved`，重复调用也不会排期。** `next` 依次提示 `post_review_packet`、`wait_leo_review`。Leo 仅批准本版时为 `wait_leo_schedule`；同次回复还确认精确北京时间时为 `schedule_authorized`。后者可以直接执行 `schedule`，不能改为其他时间。命令参数只记录授权，不能代替授权。
- **L4：开期快照和当前配置都为 L4**，`publish` 才会私享回读后自动排到下个空闲北京 23:00；已私享的可用 `schedule --auto-slot`。降回 L3 立即禁止新的自动排期，不撤已有定时；撤排用 `kill`。`next` 仅按本库估计，实际排期核对 `--list-schedule` 本地上传快照（含保护期）和飞轮占档，同一北京时间日期只排一条长片，至少提前 45 分钟。它不是远端全量查询，Studio 手工改档后需先核对本机状态。
- 双路出 3 套，AI 选默认；公开前在同一抽查内确认或换图，不单独增加 `human_touches`。每期一行 `calibration_ledger`；每次 Token 预检写 `token_preflights(checked_at_bj,healthy)`，不存凭据。`stats --promotion` 要求最近连续 3 期零插手且抽查全过、168 小时无纠偏、过去 7 个滚动 24 小时段都有健康记录且无失败；缺证据不晋级，升到 L4 不追授旧期。
- CLI 默认只记去重 `outbox`，不发消息。已单独授权的宿主可注入 `cli.main(..., sender=outbox.orca_sender)`，测试注入返回 message_id 的假函数。`SENDING/UNCERTAIN` 要先对账，避免重复投递。`tick --dry-run` 不开期、不投递。

## 流程卡命令与退出码

从仓库根执行。每条命令支持 `--json`；`--now 2026-12-18T13:00:01+08:00` 仅用于隔离演练。`status` 不加 `--slug` 看全局。`tick` 会按政策开期，但不会自行执行渲染、上传或启用定时任务。

```sh
F=tools/flywheel/flywheel
S=ep17-demo
$F describe --json
$F status --json
$F status --slug "$S" --json
$F infra-check --json
$F next --json
$F tick --dry-run --json
$F tick --json
$F stats --promotion --json
# 分镜/调音时独立自查，不读写飞轮或制作库：
$F audio-precheck --slug "$S" --json
# next 指示 render，或返修单 can_rerender=true 且已修正输入时，先试渲，再单独启动整片：
$F render "$S" --host mac --dry-run --json
$F render "$S" --host auto --job-id ep17-demo-v1-1 --json
```

`render` 读取同一运行根的 `studio-b/db.sqlite`，要求飞轮前六个制作关口已过、仓内制作线位于 `full_render`（成片返修也可从 `final_review`、`final_gate` 或 `ready_for_owner_publish` 退回），`STUDIO_B_TREES/<slug>` 有该期工作区。它只跑制作线整片阶段，不自动送审。底座输出在 `studio-b/runs/<slug>/v<修订>/attempt-<次数>/final.mp4`，用返回的 `video` 填入下方清单。结果看 `host`、`fallback_reason`、`attempt` 和 `ticket`；Windows 与 Mac 间切换不另占次数。副机授权或验真未完成时显式选 `--host mac`。`--host windows` 仍可安全回退。已有在途票先对账，不要新开整片。

### 成片返修

`final_review`、`seal`、`G_FILM`（含成片音检）或 `G_AESTHETIC` 判退时，`next --json` 仍指示 `rework`。`can_rerender: true` 表示修好输入后可按上面的命令试渲、用**新** `--job-id` 重渲，不要先补记通过。只有正式重渲会领租、按原额度占一张新票。`covers`、`G_REDLINE_DATA`、`G_SOUND_MASTER` 和 `G_TOKEN` 不开放返修重渲。

新片成功后，旧片的下游通过记录作废，返修单和失败轮次保留。`next` 指示 `recheck`、`can_rerender: false`，先复检指定的 `gate`：`final_review` / `seal` 用 `video_sha256` 作 `gate record` 的 `--input-sha`；自动关口先把只读输入清单 `inputs.json` 中的 `video` 更新为返回的 `video`，备齐同版报告，再 `gate run`。复检通过后按 `next` 补齐失效关口。再次失败可再返修，第三次失败仍熔断；重渲不重置轮次或额度。

`flywheel render <slug> --host mac --dry-run --json` 不需要 `--job-id`。它先做完整预检，再用本工作区的 `scripts/render.ts --video-only --frames 0-0` 在 Mac 实际打包、开浏览器、渲一帧，核对 MP4 帧数与尺寸后删除临时目录。不派副机、不领租、不占号、不推关口，即使整片票已用完也能复测。成功返回 `dry_run: true`、`frame: 0`、`attempts_consumed: 0`、`elapsed_ms`、`stage_dir`、`media_root`；启动或出帧失败退出 2，看 `E_RENDER_DRY_RUN` 的 `stderr`。通过不代表整片或音频已验收。

领租前核对实际执行的 `stage/node_modules`、核心渲染包、`node`、`ffmpeg`、`ffprobe` 和浏览器内核。缺包按 `hint` 在该 `stage_dir` 下运行 `npm ci`；`REMOTION_BROWSER_EXECUTABLE` 须指向可执行文件，未指定时只认本地可用缓存，不自动下载。另检查三份数据、配音、分镜引用（含片尾按钮、全部序列帧和音效）、频道清单及所用动作库。只有本期素材根入口（默认 `data/assets`，或 `--assets`）允许链接到仓内或已挂载的 `/Volumes/MySSD` 下的实体目录。入口父目录、根内引用的每级目录与文件、数据目录和频道媒体根仍禁止符号链接；素材路径不能越界。失败退出 2，查看 `E_RENDER_PREFLIGHT` 的 `media_root`、`missing_files`、`problems` 和 `hint`，不消耗次数。底座仍会核对 SHA 和数据契约。`RAYCHUI_MEDIA_ROOT` 显式指定时不回落；未设或为空时先找本仓 `samples/raychui/channel-media`，再由 worktree 的 Git common-dir 找主检出同名目录。隔离测试可用 `RAYCHUI_MEDIA_DEFAULT` 替换整个默认查找链。

### 整片混音自查

`tools/flywheel/flywheel audio-precheck --data <dir> [--assets <dir>] [--media-root <dir>] [--audio <wav>] [--json]` 只需 `route.json`、音频文件和 ffmpeg/ffprobe。`--slug <slug>` 可替代 `--data`，按制作线的 `STUDIO_B_TREES/<slug>/channels/raychui/episodes/<slug>/data` 定位，未指定工作树根时也查当前仓。素材以 `--assets` 或 `data/assets` 为根；两者都没有时用 `--media-root` 或上面的媒体库查找链。`--audio` 可临时换掉第一条人声源（含同源切片），不改文件。通过退出 0，超线或输入有误退出 2。

`render` 和 `render --dry-run` 会在领租、占号和首帧之前自动做同一检查。按底座的 60 fps 对齐 `audio` 和 `sfx`（时间 `at`，自查也接受 `start`），48 kHz 双声道无归一化叠加，模拟 16 位母带、320k AAC 封装后再解码。片尾起点沿用 `G_SOUND_MASTER` 的 `outro_start` / `outroStart` / `outro.start` 或片尾音轨时间；无片尾只测正片。每段须在 −14 ± 0.5 LUFS、真峰值 ≤ −1.2 dBTP，有片尾时段差 ≤ 0.8 LU。自动检查只跳过未配 `route.audio` 的视频夹具和使用原版媒体及路线的 v11 渲染基准；正式期不提供跳过开关。模拟不替代成片硬检。

超线看 `metrics`、`violations` 和 `offenders`。`time_sec` 为整片秒数，`sfx_index` 从 0 开始；同一峰点的重叠音效逐条列出，`active_cues` 给出同场条目，无音效时索引为空。`suggested_max_volume` 是按超线量再留 1 dB 的试调值，不保证过线，调后须重测。`loudness_reference` 只是综合响度或段差的回听参考窗，不表示该音效导致超线。

### 整片额度

整片默认每期两次。**只有单独获得授权后**，才能执行 `$F render-quota grant "$S" --extra 1 --by '<实际授权人>' --reason '<具体原因>' --json`。这不发起渲染，不清零旧票。每次命令追加 1 次，必须逐次另获授权，不要自动重试；同一期最多追加 3 次（总上限 5），超限退出 14，保护期退出 19。回执和 `studio-b/db.sqlite` 的只追加表 `render_quota_overrides` 记录申请中填写的授权人、原因、前后额度和北京时间。不要手改库。

独立制作线 `tools/studio-b/bin/studio-b run "$S" --host auto` 或 `resume "$S" --host auto` 可选调度器；省略 `--host` 保留原命令。小样始终使用原底座。飞轮管理的整片必须从 `$F render` 进入，不能并行启动独立制作线。详见[跨机调度说明](../render-dispatch/README.md)。

| 飞轮退出码 | 流程卡动作 |
|---|---|
| 0 | 成功或已关闭；结合 `disabled`、`blocked`、`action` 判断，不代表获准外发 |
| 1 | 运行失败或队列待对账，先查回执再决定是否重试 |
| 2 | 参数、路径或输入配置错误；自动关口报 `E_GATE_INPUT_INVALID` 时修正后重跑，不计返修轮次 |
| 3 | MySSD 未挂载，停止 |
| 4 | 锁冲突、版本变化、基建暂停或条件未满足，不得强行推进 |
| 13 | 质量判退，按 `rework_order.json` 返修；`G_TOKEN` 的 `UNREACHABLE` 表示网络不可达，恢复后重跑探活 |
| 14 | 三次质检失败已停机，或已达整片额度上限，交 Leo 处理 |
| 17 | Token 过期，保留成片，恢复授权后重跑 `G_TOKEN` |
| 18 / 19 | 上传网关拒绝：频道不匹配 / 受保护期，禁止重试写入 |

## 第 17 期起的调用顺序

运行期只读输入清单为 `$FLYWHEEL_ROOT/episodes/<slug>/inputs.json`，路径都填绝对路径，禁止链接、旧库或保护期。示例字段（用实际路径和验收票号替换）：

```json
{
  "data":"/work/data", "narration":"/work/narration",
  "video":"/media/ep17-demo/film.mp4", "media_root":"/media",
  "primary":"/work/primary.json", "secondary":"/work/secondary.json",
  "manifest":"/repo/ep17-demo/publish/upload.json"
}
```

`gate run` 先检查本关必填项、文件和 JSON 能否读取。输入缺失、配置错误或检查器没能开检，退出 **2**，返回 `error_code: E_GATE_INPUT_INVALID`、`gate`、`missing_inputs[]`、`detail`、`hint`。不写关口记录、不改原状态或返修单、不消耗轮次、不触发熔断告警。真正质量判退仍为 **13 → 13 → 14**，包括缺素材出生证（RL6）、同模型族、缺审片证据或封印不符。双审文件缺失、JSON 读不出才是输入错误，不能只看裁决工具的退出码 2。

- `G_REDLINE_DATA` 读 `data` 下的 `layout.json`、`route.json`、`words.json`，可另设 `assets`、`episode`、`provenance`。
- `G_SOUND_MASTER` 读 `narration` 下的稿件、`picks.json`、`words.json` 和 `route.json`，可另设 `script`、`words`、`route`、`mapping`、`scripts`、`takes`。`route` 默认跟随逐词表。优先使用显式 `film`，否则按顺序找配音目录的 `final.wav`、`final.mp4`（均须含正文和片尾）。
- 没有成品时，按 `voice-master.wav`、`master.wav`、`full.wav`、`voiceover.wav` 找正文，片尾优先取 `outro-matched.wav`，否则按 `route.audio` 的片尾音轨 `src` 查找（素材根、路线目录、配音目录）。和声音硬检、混音预检共用 `outro_time()`：取 `outro_start`、`outroStart`、`outro.start` 或片尾音轨 `at` / `start`，不猜画面动作时间。ffmpeg 按起点截齐或补静音，无增益调整，拼为 `RAYCHUI_TMP` 下的临时 PCM `final.wav`。`check sound --film` 照常跑 S1–S5，检查结束即删除临时文件，回执和报告标记 `assembled_final_wav: true`。缺任一必要输入则退出 2。
- `G_FILM` 同时要求画面数据、配音资料和 `video`，只测实际成片，另存本次 S1–S5 的 `sound.json`。`G_AESTHETIC` 要求 `video`、`primary`、`secondary`。`G_TOKEN` 核对 `video` 和同版通过回执后才探活；17 暂停、18 频道锁拒绝、13 网络不可达，均不按质量返修。

上传清单 `episode` 等于 slug，只含一条 `long`，文件路径与 `video` 相符。从独立内容仓执行时，下例 `$F` 换为 `bin/yt flywheel`。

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
```

双审前运行 `tools/aesthetic/aesthetic refs --verify`；需要全长原速带声代理才执行 `tools/aesthetic/aesthetic build-proxies --out "$OUT"`，每部不超过 80 MB。`tools/aesthetic/aesthetic prepare --video "$VIDEO" --out "$OUT"` 生成两个隔离的 `task.json`，只给各审查员自己的包。`tools/aesthetic/aesthetic adjudicate --primary "$P" --secondary "$Q" --out "$VERDICT"` 退出码 0 通过、1 返修、2 报告非法。分差大于 1.5 不给该维平均分，须人工抽查；双审同维、同严重度、时间相交才记确认。准备和裁决均不自动调模型。

### 先获私享上传授权，再在事项中抽查和确认排期

**以下是生产命令说明，不是运行授权。** `G_TOKEN` 会联网探活，`published` 会联网回读；`publish`、`schedule` 和 `kill` 可写 YouTube。只在 Leo 确认账号、动作、版本、范围后逐项执行。禁止在真实根使用测试时钟。

`publish` 和 `schedule` 加 `--dry-run` 只核对本地状态、关口、成片封印、清单、频道锁和相应排期条件，不换票、不联网、不落库、不占档。`planned_actions[]` 按执行顺序列出命令、频道、隐私状态、公开时间和是否对外写入。L3 上传的 `publish_at` 必须全为 `null`；排期动作另列 `video_id`、`publish_at_bj`、发给 YouTube 的 UTC `publish_at` 及 `confirmed_by`。预演不保证线上 Token 和状态有效。

```sh
$F gate run "$S" G_TOKEN      # 17 保片暂停；恢复授权后重跑这一条，不重渲
$F publish "$S" --confirm "$SHA" --dry-run --json
$F publish "$S" --confirm "$SHA" --json   # L3：READY_PRIVATE → PRIVATE，忽略清单定时
$F cover record "$S" --by leo --version B  # 可选：关口②换图留痕，不调用换图 API
# 提议不算授权。核对 packet 的 seal_sha、video_id、链接和摘要。时间一律 YYYY-MM-DDTHH:MM:SS+08:00。
$F review packet "$S" --proposed-publish-at "$PROPOSED" --json
# 已获准发送且确实把 markdown 发到本期事项后才记 posted；这条命令本身不发送。
$F review posted "$S" --seal "$SHA" --video-id "$VIDEO_ID" --item "$N" --json
# Leo 明确同意本版和 AT：只记账，不联网。若仅批准本版，去掉 --authorized-publish-at 和时间值。
$F review approve "$S" --seal "$SHA" --video-id "$VIDEO_ID" --by Leo --item "$N" --authorized-publish-at "$AT" --json
$F schedule "$S" --confirm "$SHA" --dry-run --json
$F schedule "$S" --confirm "$SHA" --json  # PRIVATE → SCHEDULED，沿用已授权时间
# 另行授权或改档：以上两条 schedule 均加 --at "$NEW_AT" --confirmed-by Leo --item "$NEW_N"
$F published "$S" --dry-run --json
$F published "$S" --json  # 只回读本频道同一视频，确为 public 后才记 PUBLISHED
$F review show "$S" --json  # 只读查决定、旧登记、意见及被替换视频
# 以下叫停是独立异常分支，不是公开后的例行步骤。
$F kill "$S" --by leo --confirm "$VIDEO_ID" --json
$F stats --promotion --json
$F level set L4 --by leo     # 升级须单独授权；退回用 L3
```

### 已上传、私享回读中断：只补记，不重传

仅适用于原 `publish` 已绑定本期封印与清单 SHA、且 `state-<slug>.json` 已有 `long.video.id` 的情况。`SHA` 是原封印的成片 SHA-256，不是清单哈希或视频 ID。不要编辑 `upload.json` 或上传状态。

```sh
$F publish "$S" --confirm "$SHA" --reconcile-existing --dry-run --json
# 核对 planned_actions 的 video_id、频道、无定时；确认仅补记本版后执行：
$F publish "$S" --confirm "$SHA" --reconcile-existing --json
```

预演不联网、不改文件或数据库；若 SQLite 有尚未合并的 WAL，稍后再试。正式补记只调用 `upload.py --verify --private-only --media-root … --json`（授权换票后，YouTube Data API 只有 GET）。回读频道、视频 ID、纯私享、清单、封面和字幕全部一致，才原子写入 `PRIVATE`、`publish_video_id` 与 `private_reconciliations` 审计。即使 L4 或已 `approved` 也不选档、不排期。已是同一视频的 `PRIVATE` 可重复回读，不重复记账；已排期、已公开或 ID 冲突拒绝。普通 `publish` 会复用已有视频断点，但可能补传缺失的封面或字幕；只核验时务必加 `--reconcile-existing`。

比对只在内存中统一描述换行、去掉描述末尾空白及标题和每个标签两端空白。YouTube 处理后可能重排标签；忽略顺序和大小写，但保留重复次数、拼写、内部空格及标点。字幕按回执 ID 核验同视频、同语言、同名且已就绪的正式轨，自动字幕不算。

封面核对 `thumbnails.set` 成功回执和回读档位，包括高清或竖版档、有效地址及可识别的视频归属，拒绝指定的自动截帧。签名 URL 重发不算换图。新上传另核对实际发送字节的 SHA-256 与本地封面；旧回执不补造摘要。`upload.py --verify --json` 的 `thumbnail_detail` 说明依据。验证不请求图床，`thumbnail_pixels_verified: false` 表示未比对线上像素，无法仅凭回执排除同档位的后续手动换图。

具体时长按 `ffprobe` 读取本地成片，允许相差 1 秒。仅上传处理中且时长暂缺或为零时允许 `duration_pending: true`，请稍后重复上面的正式补记命令复核；审计保留首次补记时的标记。处理失败、被拒、删除、终止或时长超差均不放行。

### 正常上传和排期的校验

上传前重做 Token 预检与频道硬锁；`--private-only` 不发送 `publishAt`，回读确认 `private` 且没有公开时间才进入 `PRIVATE`。`schedule` 须已有匹配的视频 ID，`--confirm` 可选但推荐，提供时必须与本期封印相同。L3 排期前复核同封印、同视频批准及准确时间。历史同封印 `approved` 且无未关闭标注的记录仍可显式确认时间；旧 `review register` 和 `calibration import` 仅报弃用（退出 2）。写入并回读一致后才记档，`schedule_confirmations` 保存封印、视频 ID、时间和确认人。回读失败先核实 Studio；如已有定时回执，只可核对同一时间，不能借重试改档。

**打回分支（与批准二选一）**：`$F review reject "$S" --seal "$SHA" --video-id "$VIDEO_ID" --by Leo --item "$N" --note "$REASON" --json`。非空原因记入审计和 `final_review` 返修单，前两次 `REWORK`，第三次 `HALTED`。旧断点保存在凭据目录的 `superseded/` 下，旧私密视频留给 Leo 在 Studio 手动处理，不调用删除接口。按 `next` 重渲、双审、重新封印、上传前重新获授权。批准和打回均按同版事项幂等记账，冲突不能改写。`review show` 回看历史；晋级统计保留返修干预次数。

`kill` 先原子置 `KILL_REQUESTED`、递增 epoch，再用 `halt.py` 撤排并回读；成功 `UNSCHEDULED`，回执在 `episodes/<slug>/kill-receipt.json`。失败禁止继续发布，立即用返回的 Studio 链接人工核实。
