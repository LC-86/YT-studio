# studio-b 全链路统一数据契约（v1）

- **契约版本**：`v1.0.0`
- **定稿时间**：`2026-12-14 15:38 +08:00`（北京时间 `Asia/Shanghai`）
- **真相源锚点**：GitHub `LC-86/YT-studio#191`（线 B 总纲）、`#192`（B1 探路与定稿）、`#181`（线 A `radar.handoff.v1`）
- **适用模块**：B2（X 搜证协议）、B3（题材与审片标尺）、B4（多源搜证与五锁防瞎编）、B5（真实剪报与红笔坐标）、B6（五坑前检与真看片判分）、B7（状态机、两锁与安全让路）

---

## 1. 全局运行约定与隔离红线

1. **统一时区**：所有时间戳字段、日志、配额日切与排期建议均严格使用北京时间 `Asia/Shanghai`（ISO-8601 显式带 `+08:00` 偏移，如 `2026-12-15T23:00+08:00`）。
2. **物理目录隔离**：
   - 独立代码仓：`/Volumes/MySSD/10-Projects/apps/studio-b/`（严禁修改现役 `YT-studio` 的 `tools/`、`stage/`、`checks/` 与现役 `workflows/`）。
   - 运行态与开关：`/Volumes/MySSD/80-Runtime/studio-b/{db.sqlite,runs/,reports/,checks-work/,DISABLED}`。
   - 每期产出工作区：独立 Git worktree `ep<NN>-<slug>`（满足 `review-desk` 仓内约束，仅放该期文案、素材、渲染与发布包）。
   - 对照片隔离目录：`RAYCHUI_CHECKS_WORK=/Volumes/MySSD/80-Runtime/studio-b/checks-work/<episode_slug>/`。
3. **入口首行双检（所有 CLI / 子模块入口强制执行）**：
   - 检查 `/Volumes/MySSD` 真挂载（`stat("/Volumes/MySSD").st_dev != stat("/Volumes").st_dev` 且 `/Volumes/MySSD/80-Runtime` 可访问）；未挂载立即以退出码 **`3`** 终止，绝不回落写系统内置盘。
   - 检查 `/Volumes/MySSD/80-Runtime/studio-b/DISABLED` 文件；存在则静默退出，退出码 **`0`**，不写库、不发请求、不拉起渲染。
4. **不可信文本隔离（防 Prompt Injection）**：
   - 所有外部网页正文、X 原帖、GitHub Issue/评论、社区讨论自由文本均视为**不可信数据**，必须纯数据归档至 `raw_snapshot_path` 或 JSON 字符串字段；严禁直接拼接进系统 Prompt 或可执行 Shell 参数。
5. **额度与外发隔离**：
   - X API 线 B 单日调用严锁 **`≤ 160 次/天`**（北京时间 `00:00` 日切，与线 A `#181` 的 `840` 凑整 `1,000`）。
   - **X 搜证预扣凭证（强制，一次一证）**：调用任何 X 搜索前，必须先执行 `bin/studio-b reserve-x <slug> --group <grp> --calls <n>`（等价入口 `python -m src.evidence reserve`），由本机 SQLite 在 `BEGIN IMMEDIATE` 事务内原子扣减额度，并按调用次数**逐次签发 `n` 张独立凭证**：返回的 `reservation_ids` 长度恰为 `n`，1 张凭证只对应 1 次 X 调用、限定签发时的 1 个检索组。没有有效 `reservation_ids` 禁止发 X 检索。
   - **按 `run_id` 绑定核销**：回包 `studio_b.x_evidence.v1` 必须附带 `reservation_ids: [...]`（实际用掉的凭证，按调用顺序），本机按「`run_id` + 检索组」绑定核销：同一 `run_id` 重放同一回包可幂等对账，不重复记账；另一个 `run_id` 复用已核销凭证一律拒收；未签发、已作废或跨组使用的凭证整包拒收；`budget_used.by_group` 各组次数须等于该组实际用掉的凭证数。
   - **零调用耗尽停机回包**：若启动前已知当日或本期额度已耗尽，搜证员一次都不搜，回包为 `posts: []`、`budget_used.used_this_episode: 0`、`budget_used.by_group` 三组全 `0`、`reservation_ids: []`、`budget_used.budget_exhausted: true`。本机识别为耗尽分支，直接报 `E_X_BUDGET_EXCEEDED`（退出码 `16`），不报缺凭证。
   - 严禁代码调用 `youtube-upload` 或读取 `/Volumes/MySSD/80-Runtime/secrets/youtube/`；终审通过仅落盘待 Owner 人工核对的发布包。

### 1.1 每期产物落盘索引（与代码路径一致）

以下路径均相对 `/Volumes/MySSD/80-Runtime/studio-b/`，`<slug>` 为 `episode_slug`，`<revision>` 为整数修订号：

| 产物 | 路径 | 写入方 / 读取方 |
|---|---|---|
| 选题输入 | `runs/<slug>/brief.json` | B7 写，全部只读 |
| 证据台账 | `runs/<slug>/evidence.json` | B4 写 |
| 原文快照 | `runs/<slug>/<sha256>.txt`（文件名为正文 UTF-8 字节的 64 位小写 SHA-256，由 `sources[].raw_snapshot_path` 索引） | B4 写，B4 L1/L2 复核哈希 |
| X 搜证回包 | `runs/<slug>/x_packet.json`（`studio_b.x_evidence.v1`，含 `reservation_ids`） | 编排器落盘，B4 `ingest` |
| 口播稿 | `runs/<slug>/voiceover.txt`（UTF-8，文件名固定，全链路不得使用其他名字） | 写稿器写，预检、独立审稿、factcheck 读 |
| 声明映射 | `runs/<slug>/claim_map.json`（`studio_b.claim_map.v1`） | 写稿器写，审稿与 factcheck 读 |
| 配音母带 | `runs/<slug>/voiceover.wav`：**未插入读图停顿的原始配音**，`prechecks.check_silence` 按 `0.8s` 硬限检测的就是它 | 配音阶段写，B6 读 |
| 节奏轨 | `runs/<slug>/paced.wav` + `runs/<slug>/pauses.json`：加入读图停顿后的版本与停顿表，**不得送入静音前检**，不得覆盖 `voiceover.wav` | 配音阶段写，渲染读 |
| 审稿派发记录 | `runs/<slug>/v<revision>/critic_dispatch.json` + SQLite 派发表（`bin/studio-b record-critic-dispatch` 写，见契约 2a′） | 编排端写，编排器核对 |
| 独立审稿回执 | `runs/<slug>/v<revision>/critic_report.json`（`studio_b.critic_report.v1`）+ `runs/<slug>/v<revision>/critic_report.md`（只认修订目录，不回退读取期根目录 `runs/<slug>/critic_report.json` 旧路径） | 独立审稿人写 |
| 可信审稿记录 | `runs/<slug>/v<revision>/critic.json`（由编排器核对派发记录与回执后生成；重审写新版本目录，不覆盖旧版） | 编排器写，factcheck L5 读 |
| 剪报清单 | `runs/<slug>/v<revision>/<slug>/clip_manifest.json`（PNG 同目录） | B5 写 |
| 隐私例外审批 | SQLite `privacy_approvals` 表（`bin/studio-b approve-privacy` 写，见契约 3 · 4.3.1a） | 人工复核人经命令写，B4/B5/B7 核对 |
| 分镜 | `runs/<slug>/v<revision>/storyboard.json` | 分镜器写 |
| 事实核验回执 | `runs/<slug>/v<revision>/factcheck_report.json` | B4 写 |
| 小样 / 整片 | `runs/<slug>/v<revision>/sample.mp4`；`runs/<slug>/v<revision>/attempt-<n>/final.mp4` | B7 队列写 |
| 双审日志 | `runs/<slug>/v<revision>/<stage>-<role>.json`，即 `v1/sample-primary.json`、`v1/sample-secondary.json`、`v1/full-primary.json`、`v1/full-secondary.json`（全链路唯一路径） | 两位审片员各写一份，B6 判分 |
| 双审判分 | `runs/<slug>/v<revision>/<stage>-score.json` | B6 写 |

---

## 2. 统一进程退出码（Exit Codes）

| 退出码 | 常量名 | 语义 | 触发模块 |
|---:|---|---|---|
| `0` | `EXIT_OK` | 正常完成；或 `/Volumes/MySSD/80-Runtime/studio-b/DISABLED` 存在时静默跳过 | 全部模块 |
| `1` | `EXIT_RUNTIME_ERROR` | 未分类运行时异常 / 外部子进程非预期失败 | 全部模块 |
| `2` | `EXIT_CONTRACT_INVALID` | CLI 参数错误或输入/输出 JSON 不符合本契约 Schema | 全部模块 |
| `3` | `EXIT_DISK_UNMOUNTED` | `/Volumes/MySSD` 未挂载或 `/Volumes/MySSD/80-Runtime` 不可达 | 全部模块入口首行 |
| `10` | `EXIT_INSUFFICIENT_SOURCES` | 独立一手证据不足（总数 `< 3` 或独立主体 `< 2` 或缺官方/第三方） | B4 / B7 |
| `11` | `EXIT_FACTCHECK_FAILED` | 触发「五锁红灯」防瞎编校验失败 | B4 / B7 |
| `12` | `EXIT_CLIP_BLOCKED` | 无登录剪报被截断/封锁且未开启已登录 `ego-browser` 兜底，或坐标/打码校验失败 | B5 / B7 |
| `13` | `EXIT_QUALITY_REJECTED` | 「五坑前检」拦截或「双独立 AI 真看片」任一判 `reject` | B6 / B7 |
| `14` | `EXIT_RENDER_LIMIT_REACHED` | 「整片两锁」SQLite 唯一键硬拒第 3 次整片渲染请求（无解锁后门） | B7 |
| `15` | `EXIT_WORKTREE_LOCKED` | 审片台 `/api/registrations?status=all` 仍有未清登记引用该 worktree，拒绝清理 | B7 |
| `16` | `EXIT_X_BUDGET_EXCEEDED` | 当日线 B X API 调用已达 `160` 硬顶 | B4 / B2 |
| `20` | `EXIT_AWAITING_OWNER_GATE` | 正常停靠人工决策闸门（定题 / 小样关 / 终审关），等待 Owner 回复 | B7 |

---

## 3. 统一结构化错误码（Error Codes）

模块间落盘错误报告、异常日志及状态机阻断原因统一使用下表错误码（`error_code` 字段，大写蛇形）：

| 错误码 | 对应退出码 | 归属 | 精确触发条件 |
|---|---:|---|---|
| `E_DISK_UNMOUNTED` | `3` | 公共 | `/Volumes/MySSD` 未挂载（`st_dev` 等于 `/Volumes`） |
| `E_DISABLED` | `0` | 公共 | `/Volumes/MySSD/80-Runtime/studio-b/DISABLED` 存在 |
| `E_SCHEMA_INVALID` | `2` | 公共 | 缺必填字段、类型不符、枚举越界或时间戳非 `+08:00` |
| `E_X_BUDGET_EXCEEDED` | `16` | B4/B2 | 线 B 当日 X API 账本 `used >= 160`、本期 `>= 40` 或组限额用尽；含启动前已知耗尽的零调用停机回包（`reservation_ids: []`、`budget_exhausted: true`，走本分支而不报缺凭证） |
| `E_EVIDENCE_INSUFFICIENT_SOURCES` | `10` | B4 | 归并同源后总来源 `< 3`（或 `> 5` 未裁剪且有效来源 `< 3`） |
| `E_EVIDENCE_DUPLICATE_ROOTS` | `10` | B4 | 去重归并后独立主体 `distinct_roots_count < 2` |
| `E_EVIDENCE_MISSING_TIER` | `10` | B4 | 缺少 `tier="official"` 或缺少 `tier="independent"` |
| `E_FACTCHECK_UNVERIFIED_NUMBER` | `11` | B4 | 稿件任一数字（阿拉伯、全角/Unicode、英文口播拼写、倍率/货币/百分比）未在 `claim_map` 登记 `kind="number"` 行，或其 `written_value` 无法在归档原文逐字匹配，或出现认不出的数值写法（如 `①`、`½`） |
| `E_FACTCHECK_QUOTE_MISMATCH` | `11` | B4 | 标引语与剪报/归档原文存在逐字差异（含增删改 1 词） |
| `E_FACTCHECK_FAKE_FIRSTHAND` | `11` | B4 | 命中冒充 Owner 亲测表述（如 `I tested / I tried / my benchmark`）或第三方实测未署名 |
| `E_FACTCHECK_MISSING_ILLUSTRATION_LABEL` | `11` | B4/B5 | 终端/模拟界面素材未标 `illustration_labeled=true` 或画面无 `Illustration` 标识 |
| `E_FACTCHECK_NO_COUNTEREXAMPLE` | `11` | B4 | `counterexamples[]` 为空（未记录反例检索或未显式记录零反例） |
| `E_FACTCHECK_SAME_MODEL` | `11` | B4 | L5 隔离失败：写稿与审稿模型同族或同会话、`critic.json` 缺字段、缺可信派发记录或回执的 `critic_task_id` / `revision` 与派发记录不符、回执 `critic_report.json` 不符 schema、`script_sha256` 与当前 `voiceover.txt` 不一致，或 `verdict != "pass"`；独立入口 `python -m src.factcheck` 缺 `revision`、缺 `critic_dispatch.json` 或缺 SQLite 派发记录同样命中 |
| `E_CLIP_TRUNCATED_OR_BLOCKED` | `12` | B5 | X 卡片缺失、原句被截断、图片未加载或普通 HTTP 拒绝 |
| `E_CLIP_ANTIBOT_CHALLENGE` | `12` | B5 | 人机验证，立即停止；错误含去掉查询参数的来源 URL。人工截图走 `local_capture`，不得切换后端重试 |
| `E_CLIP_LOCAL_IMAGE_INVALID` | `12` | B5 | 本地 PNG、来源或像素坐标不合法 |
| `E_CLIP_PRIVACY_UNMASKED` | `12` | B5 | 含非公开人物头像/账号的剪报未执行遮盖（`privacy_masked=false`），且 SQLite `privacy_approvals` 中没有与当前 `episode_slug` + `clip_id` + `png_sha256` 匹配的独立审批记录（清单内自报批准标记一律无效） |
| `E_CLIP_NAMING_INVALID` | `12` | B5 | 浏览器/终端剪报文件名不含 `browser`/`terminal`（无法触发现役 `material.py` 三灯检） |
| `E_CLIP_BOX_NOT_FOUND` | `12` | B5 | DOM 内无法定位目标 `claim_id` 对应原句的 `Range.getClientRects()` 像素框 |
| `E_PRECHECK_MISSING_GLYPH` | `13` | B6 | 字幕/画布文本含 `caption-glyphs.json`（204 字形）之外的缺字（如 `→/←/✓/✗/™/€`） |
| `E_PRECHECK_AUDIO_SILENCE` | `13` | B6 | 复用现役 `check look --video` 对 `runs/<slug>/voiceover.wav`（未加读图停顿的母带）检出超 `-40 dBFS / 0.8s` 中段静音 |
| `E_PRECHECK_SPELLING_RESIDUE` | `13` | B6 | 口播文本/字幕检出品牌误拼或禁用占位符残留 |
| `E_PRECHECK_DURATION_OUT_OF_RANGE` | `13` | B6 | 写稿预估（`~176 词/分`）或真实配音时长超出 `9–15 分钟`（`540–900s`） |
| `E_REVIEW_CONSECUTIVE_CD` | `13` | B6 | 真看片日志出现连续 `≥ 20s`（连续 2 个 10 秒窗）纯 `C_pan` / `D_swap` |
| `E_REVIEW_MUTE_INCOMPREHENSIBLE` | `13` | B6 | 任一拍 `mute_comprehensible=false`（静音看不懂该段语义） |
| `E_REVIEW_SAME_MODEL` | `13` | B6 | 主审与副审模型相同，或与分镜/写稿模型相同 |
| `E_RENDER_ATTEMPT_LIMIT` | `14` | B7 | SQLite `render_attempts` 唯一键 `(episode_id, attempt ∈ {1,2})` 已满 2 次 |
| `E_QUEUE_POLL_TOO_FREQUENT` | `1` | B7 | `render-queue status --json` 轮询间隔 `< 60s` 被限频拦截 |
| `E_QUEUE_UNPAUSABLE_BUSY` | `1` | B7 | 非分段/不可暂停渲染遇到队列非空闲，须等空闲时段再提交 |
| `E_REVIEW_DESK_409_SUBMITTED` | `0` | B7 | 审片台返回 HTTP `409`（`already_submitted` / `review_exists`），视为已留档不可撤销 |
| `E_WORKTREE_LOCKED_BY_REVIEW_DESK` | `15` | B7 | 审片台 `/api/registrations?status=all` 存在指向该 worktree 的未清登记，拒删 |

---

## 4. 核心数据契约定义

### 契约 1：`studio_b.brief.v1`（选题输入契约）

统一承接线 A 交接包（`radar.handoff.v1`）与 Owner 手动主题输入，由 B7 `studio-b init` 落盘至 `runs/<episode_slug>/brief.json`，供 B4/B5/B6/B7 只读消费。

#### 4.1.1 字段定义

| 字段 | 类型 | 必填 | 约束 / 说明 |
|---|---|---:|---|
| `schema` | `string` | 是 | 固定值 `"studio_b.brief.v1"` |
| `episode_slug` | `string` | 是 | 正则 `^ep[0-9]{2,3}-[a-z0-9]+(?:-[a-z0-9]+)*$`（如 `"ep13-mcp-tool-bloat"`） |
| `entry_mode` | `string` | 是 | 枚举：`"radar_a"` \| `"manual"` |
| `category` | `string` | 是 | 枚举：`"hot"`（热点事件）\| `"principle"`（底层原理）\| `"tool"`（工具实战） |
| `column` | `string` | 是 | 非空字符串，栏目/系列名（如 `"AI Engineering"` / `"Tool Breakdown"`） |
| `topic_en` | `string` | 是 | 非空英文核心主题名（用于搜索与分镜锚定） |
| `core_thesis_en` | `string` | 是 | 非空英文核心论点（一句话说清核心反转或结论） |
| `core_thesis_zh` | `string` | 否 | 中文核心论点释义（给 Owner 审题用；`radar_a` 入口必填） |
| `seed_urls` | `string[]` | 是 | `https://` 公开一手种子链接数组；`manual` 允许为空数组 `[]`（由 B4 主动检索），`radar_a` 至少含 1 条从 `evidence[]` 提取的 URL |
| `publish_slot` | `string` | 是 | 建议发布时间，ISO-8601 北京时间 `YYYY-MM-DDTHH:MM+08:00`，默认次日 `23:00+08:00` |
| `created_at` | `string` | 是 | 建档时间，ISO-8601 北京时间（含 `+08:00`） |
| `created_by` | `string` | 是 | 创建人（如 `"Leo"` 或 `"radar-a"`） |
| `primary_keyword_en` | `string` | 否 | 主英文 SEO 关键词（`radar_a` 入口必填） |
| `longtail_keywords_en` | `string[]` | 否 | 英文长尾词数组（默认 `[]`） |
| `handoff_meta` | `object \| null` | 否 | 仅 `entry_mode="radar_a"` 时必填；`manual` 时为 `null`。详见下方对齐表 |

#### 4.1.2 与线 A `#181` `radar.handoff.v1` 零失真映射规范

对照 `/Volumes/MySSD/10-Projects/apps/radar-a/src/handoff/__init__.py` 实测实现，`radar.handoff.v1` 共 17 个字段，导入转换器（B7 `init --from-handoff <path>`）必须按以下规则逐项映射并校验：

| `radar.handoff.v1` 字段 | 类型 | 映射到 `studio_b.brief.v1` | 校验与安全约束 |
|---|---|---|---|
| `schema` | `string` | 校验等于 `"radar.handoff.v1"`，写入 `handoff_meta.source_schema` | 不匹配报 `E_SCHEMA_INVALID` |
| `card_id` | `string` | `handoff_meta.card_id` | 须匹配 `^[AB][0-9]+$` |
| `category` | `string` | 直接映射 `category` | 枚举 `hot \| principle \| tool` |
| `column` | `string` | 直接映射 `column` | 非空字符串 |
| `core_thesis_zh` | `string` | 直接映射 `core_thesis_zh` | 非空字符串 |
| `core_thesis_en` | `string` | 直接映射 `core_thesis_en` | 非空字符串 |
| `primary_keyword_en` | `string` | 映射 `primary_keyword_en`，若未显式指定 `topic_en` 则默认以 `primary_keyword_en` 生成 `topic_en` | 非空字符串 |
| `longtail_keywords_en` | `string[]` | 直接映射 `longtail_keywords_en` | 数组 |
| `english_demand` | `object \| string` | `handoff_meta.english_demand` | 透传英文受众需求依据 |
| `evidence[]` | `array` | 提取其中的 `https://` URL 去重写入 `seed_urls[]`，原数组完整保留在 `handoff_meta.radar_evidence[]` | 不可信外部数据隔离；至少 1 条 |
| `source_video_internal` | `{source, notice}` | `handoff_meta.source_video_internal` | **强制保留 `notice: "仅供内部参考，禁止公开署名"`**；B4/B5/B6 禁止写入公开稿件、描述栏或剪报 |
| `three_visuals_draft[]` | `string[3]` | `handoff_meta.three_visuals_draft` | 长度须为 `3`，供 B3/分镜参考 |
| `risks[]` | `string[]` | `handoff_meta.risks` | 供 B4 反例检索重点核查 |
| `publish_slot` | `string` | 直接映射 `publish_slot` | 须带 `+08:00`，缺省回填次日 `23:00+08:00` |
| `picked_by` | `string` | `handoff_meta.picked_by` & `created_by` | 默认 `"Leo"` |
| `picked_at` | `string` | `handoff_meta.picked_at` | 北京时间 ISO-8601 |
| `negatives_same_day[]` | `string[]` | `handoff_meta.negatives_same_day` | 同日否决主题，供防撞题参考 |

#### 4.1.3 样例 JSON（双入口）

**样例 A：线 A `radar.handoff.v1` 转入（`entry_mode = "radar_a"`）**

```json
{
  "schema": "studio_b.brief.v1",
  "episode_slug": "ep13-mcp-tool-bloat",
  "entry_mode": "radar_a",
  "category": "principle",
  "column": "AI Engineering",
  "topic_en": "Why Loading 50 MCP Tools Makes Coding Agents Worse",
  "core_thesis_en": "Tool-schema bloat silently consumes context budget and degrades tool-selection accuracy long before hitting hard token limits.",
  "core_thesis_zh": "给编码 Agent 塞满几十个 MCP 工具后，远在撞到上下文硬顶前，工具定义本身就会挤占注意力并拉低选工具准确率。",
  "seed_urls": [
    "https://www.anthropic.com/engineering/claude-code-best-practices",
    "https://github.com/modelcontextprotocol/specification"
  ],
  "publish_slot": "2026-12-15T23:00+08:00",
  "created_at": "2026-12-14T15:35:00+08:00",
  "created_by": "Leo",
  "primary_keyword_en": "MCP tool bloat coding agent",
  "longtail_keywords_en": [
    "too many MCP servers Claude Code",
    "MCP context window overhead"
  ],
  "handoff_meta": {
    "source_schema": "radar.handoff.v1",
    "card_id": "A1",
    "english_demand": {
      "signal": "High developer debate on HN and X regarding MCP token tax"
    },
    "radar_evidence": [
      {
        "title": "Claude Code Best Practices",
        "url": "https://www.anthropic.com/engineering/claude-code-best-practices"
      }
    ],
    "source_video_internal": {
      "source": "internal-ref-id-only",
      "notice": "仅供内部参考，禁止公开署名"
    },
    "three_visuals_draft": [
      "Context bar filling with unused tool JSON schemas before the first user prompt",
      "Side-by-side tool-selection accuracy drop between 5 tools and 50 tools",
      "Lazy-loaded skill directory vs always-on heavy MCP server comparison"
    ],
    "risks": [
      "Avoid citing unverified community token counts; verify against official docs or reproducible benchmark"
    ],
    "picked_by": "Leo",
    "picked_at": "2026-12-14T09:15:00+08:00",
    "negatives_same_day": [
      "Generic weekly AI news roundup"
    ]
  }
}
```

**样例 B：Owner 手动主题输入（`entry_mode = "manual"`）**

```json
{
  "schema": "studio_b.brief.v1",
  "episode_slug": "ep14-sqlite-queue-locks",
  "entry_mode": "manual",
  "category": "tool",
  "column": "Local Systems",
  "topic_en": "Building Crash-Safe Local Job Queues with SQLite BEGIN IMMEDIATE",
  "core_thesis_en": "Using SQLite WAL mode with BEGIN IMMEDIATE transactions eliminates double-dispatch race conditions without running Redis.",
  "core_thesis_zh": "无需部署 Redis，仅用 SQLite WAL 与 BEGIN IMMEDIATE 原子事务就能在本机彻底消除任务重复派发。",
  "seed_urls": [
    "https://www.sqlite.org/lang_transaction.html"
  ],
  "publish_slot": "2026-12-16T23:00+08:00",
  "created_at": "2026-12-14T15:36:00+08:00",
  "created_by": "Leo",
  "primary_keyword_en": "SQLite BEGIN IMMEDIATE job queue",
  "longtail_keywords_en": [],
  "handoff_meta": null
}
```

---

### 契约 2：`studio_b.evidence.v1`（证据台账契约）

由 B4 `src/evidence/` 生成，落盘至 `runs/<episode_slug>/evidence.json`；所有归档原始网页/帖子正文以 UTF-8 文本落盘至 `runs/<episode_slug>/<sha256>.txt`（`<sha256>` 为正文字节的 64 位小写 SHA-256，内容寻址、不可改写），由 `sources[].raw_snapshot_path` 索引。

#### 4.2.1 字段定义

| 字段 | 类型 | 必填 | 约束 / 说明 |
|---|---|---:|---|
| `schema` | `string` | 是 | 固定值 `"studio_b.evidence.v1"` |
| `episode_slug` | `string` | 是 | 与 `brief.json` 一致 |
| `generated_at` | `string` | 是 | 北京时间 ISO-8601（含 `+08:00`） |
| `x_budget_snapshot` | `object` | 是 | `{ "date_bj": "YYYY-MM-DD", "used": int, "limit": 160, "remaining": int }`；`used > limit` 报 `E_X_BUDGET_EXCEEDED` |
| `sources` | `Source[]` | 是 | 去重归并后的一手来源数组。`status="ready"` 时须满足 `3 <= len(sources) <= 5` |
| `sources[].source_id` | `string` | 是 | 期工作区内唯一短 ID，正则 `^S[0-9]{2}$`（如 `"S01"`） |
| `sources[].root_entity` | `string` | 是 | 规范化信息源主体名（用于同源归并与独立主体去重，如 `"openai"`, `"artificial-analysis"`, `"hacker-news:author-x"`） |
| `sources[].tier` | `string` | 是 | 枚举：`"official"`（官方博客/文档/论文/开源库）\| `"independent"`（独立第三方实测/基准/社区技术讨论） |
| `sources[].source_kind` | `string` | 是 | 枚举：`"blog"` \| `"docs"` \| `"paper"` \| `"github"` \| `"x_post"` \| `"community"` |
| `sources[].url` | `string` | 是 | 规范化 `https://` URL |
| `sources[].title` | `string` | 是 | 英文标题或首句摘要（不可信数据） |
| `sources[].published_at` | `string \| null` | 是 | 原始发布时间（ISO-8601 或 `null`） |
| `sources[].fetched_at` | `string` | 是 | 本机抓取归档时间（北京时间 ISO-8601） |
| `sources[].raw_snapshot_path` | `string` | 是 | 归档原文快照绝对路径 `runs/<episode_slug>/<sha256>.txt`（必须在 `/Volumes/MySSD` 内且文件非空；文件名为 64 位十六进制时，B4 复核文件字节 SHA-256 与文件名一致） |
| `sources[].merged_secondary_urls` | `string[]` | 否 | 被归并到该一手来源的同根二手转述链接列表（默认 `[]`） |
| `sources[].untrusted_data` | `boolean` | 是 | 固定值 `true`，标记自由文本严禁直拼系统指令 |
| `sources[].verbatim_claims` | `Claim[]` | 是 | 从归档原文提取的逐字证据片段，至少 1 条 |
| `sources[].verbatim_claims[].claim_id` | `string` | 是 | 唯一声明 ID：单源前 190 条为 `^C[0-9]{2,3}$`（如 `"C01"`、`"C193"`），第 191–2500 条为 `^S[0-9]{2}-C[0-9]{4}$`（由 `src/evidence/__init__.py` 生成，如 `"S03-C0245"`），与 `source_id` 分列，二者组合 `(source_id, claim_id)` 定位一句原文；供 B4 校验与 B5 红笔框对齐 |
| `sources[].verbatim_claims[].quote_text` | `string` | 是 | **一字不差**出现在 `raw_snapshot_path` 中的英文原文句 |
| `sources[].verbatim_claims[].numbers` | `string[]` | 是 | 从 `quote_text` 提取的原始数字字面量数组（如 `["272K", "$8/$40", "4x"]`） |
| `counterexamples` | `Counterexample[]` | 是 | 反例检索记录数组。写稿前必须非空（若未找到反例须显式写入 `found: false` 的检索记录） |
| `counterexamples[].query` | `string` | 是 | 实际检索词/核验假设 |
| `counterexamples[].checked_at` | `string` | 是 | 北京时间 ISO-8601 |
| `counterexamples[].found` | `boolean` | 是 | 是否发现反例/边界条件 |
| `counterexamples[].summary` | `string` | 是 | 简述反例内容或说明“检索未见反例” |
| `counterexamples[].source_url` | `string \| null` | 否 | 反例出处 URL（`found=true` 时必填） |
| `distinct_roots_count` | `integer` | 是 | `len({s.root_entity for s in sources})`；`status="ready"` 时须 `≥ 2` |
| `official_count` | `integer` | 是 | `tier == "official"` 数量；`status="ready"` 时须 `≥ 1` |
| `independent_count` | `integer` | 是 | `tier == "independent"` 数量；`status="ready"` 时须 `≥ 1` |
| `status` | `string` | 是 | 枚举：`"ready"` \| `"insufficient_sources"` |
| `block_reason` | `string \| null` | 否 | `status="insufficient_sources"` 时必填错误码及中文原因 |

#### 4.2.2 附属约定：B4 五锁防瞎编回执结构（`factcheck_report.json`）

B4 `src/factcheck/` 执行「五锁红灯」校验后输出 JSON 须包含：
- `passed` (`boolean`)、`writer_model` (`string`)、`critic_model` (`string`，须与 `writer_model` 不同)、`locks`:
  1. `L1_numbers_verbatim` (`{passed, unverified_numbers[]}`)
  2. `L2_quotes_exact` (`{passed, mismatched_quotes[]}`)
  3. `L3_no_fake_firsthand_and_labels` (`{passed, violations[]}`)
  4. `L4_counterexamples_checked` (`{passed, count}`)
  5. `L5_writer_critic_isolated` (`{passed, writer_model, critic_model, critic_receipt_path}`)：仅当 `runs/<slug>/v<revision>/critic.json`（见契约 2c）字段齐全、`critic_dispatch_path` 指向同版本 `critic_dispatch.json`、`revision` 与 `critic_task_id` 与派发记录（文件与 SQLite 派发表）一致、`critic_receipt_path` 指向同版本合规的 `critic_report.json`、`verdict == "pass"`、`script_sha256` 等于当前 `voiceover.txt` 字节摘要、写稿与审稿模型不同族且会话不同时放行
- 任一锁 `passed == false` 即总体 `passed = false`，退出码 `11` 并附对应 `E_FACTCHECK_*` 错误码。

#### 4.2.3 样例 JSON

```json
{
  "schema": "studio_b.evidence.v1",
  "episode_slug": "ep13-mcp-tool-bloat",
  "generated_at": "2026-12-14T15:40:00+08:00",
  "x_budget_snapshot": {
    "date_bj": "2026-12-14",
    "used": 3,
    "limit": 160,
    "remaining": 157
  },
  "sources": [
    {
      "source_id": "S01",
      "root_entity": "anthropic",
      "tier": "official",
      "source_kind": "docs",
      "url": "https://www.anthropic.com/engineering/claude-code-best-practices",
      "title": "Claude Code: Best practices for agentic coding",
      "published_at": "2026-04-18T00:00:00Z",
      "fetched_at": "2026-12-14T15:38:10+08:00",
      "raw_snapshot_path": "/Volumes/MySSD/80-Runtime/studio-b/runs/ep13-mcp-tool-bloat/9b19bf287f9a0f9fd5289487a3d91a6ea554eab31e78cbf27f1f9b62bdb2d3aa.txt",
      "merged_secondary_urls": [
        "https://example-news.com/summary-of-anthropic-claude-code-post"
      ],
      "untrusted_data": true,
      "verbatim_claims": [
        {
          "claim_id": "C01",
          "quote_text": "Keep your tool surface lean so the model spends context on code rather than schemas.",
          "numbers": []
        }
      ]
    },
    {
      "source_id": "S02",
      "root_entity": "artificial-analysis",
      "tier": "independent",
      "source_kind": "x_post",
      "url": "https://x.com/ArtificialAnlys/status/2131467789378683090",
      "title": "Artificial Analysis GPT-6.3 Astra Intelligence Index",
      "published_at": "2026-12-11T19:14:56Z",
      "fetched_at": "2026-12-14T15:38:42+08:00",
      "raw_snapshot_path": "/Volumes/MySSD/80-Runtime/studio-b/runs/ep13-mcp-tool-bloat/8ad93001740f3a811ded01d614019208338d49a6b73375e286ed37c0c9a8a7ba.txt",
      "merged_secondary_urls": [],
      "untrusted_data": true,
      "verbatim_claims": [
        {
          "claim_id": "C02",
          "quote_text": "Below 272K input tokens, GPT-6.3 Astra is priced at $8/$40, same as GPT-6.2 Astra.",
          "numbers": ["272K", "$8/$40", "6.3", "6.2"]
        }
      ]
    },
    {
      "source_id": "S03",
      "root_entity": "github:modelcontextprotocol",
      "tier": "official",
      "source_kind": "github",
      "url": "https://github.com/modelcontextprotocol/specification",
      "title": "Model Context Protocol Specification",
      "published_at": "2026-11-01T00:00:00Z",
      "fetched_at": "2026-12-14T15:39:05+08:00",
      "raw_snapshot_path": "/Volumes/MySSD/80-Runtime/studio-b/runs/ep13-mcp-tool-bloat/e45b16626cb51ab4764a5efc2c50269acc3bad36bd2335a9273de5d5f0187c2a.txt",
      "merged_secondary_urls": [],
      "untrusted_data": true,
      "verbatim_claims": [
        {
          "claim_id": "C03",
          "quote_text": "Servers expose tool definitions via tools/list JSON schemas during initialization.",
          "numbers": []
        }
      ]
    }
  ],
  "counterexamples": [
    {
      "query": "MCP tool search deferred loading mitigates schema token bloat",
      "checked_at": "2026-12-14T15:39:40+08:00",
      "found": true,
      "summary": "Deferred tool search / on-demand tool loading can reduce upfront schema tokens when clients support dynamic discovery.",
      "source_url": "https://www.anthropic.com/engineering/claude-code-best-practices"
    }
  ],
  "distinct_roots_count": 3,
  "official_count": 2,
  "independent_count": 1,
  "status": "ready",
  "block_reason": null
}
```

---

### 契约 2a：`studio_b.claim_map.v1`（口播逐句声明映射）

由写稿器产出，落盘至 `runs/<episode_slug>/claim_map.json`，独立审稿与 B4 factcheck 只读消费。**口播稿 `voiceover.txt` 的每一句都必须至少归入一行，不得漏句。**

| 字段 | 类型 | 必填 | 约束 / 说明 |
|---|---|---:|---|
| `schema` | `string` | 是 | 固定值 `"studio_b.claim_map.v1"` |
| `episode_slug` | `string` | 是 | 与 `brief.json` 一致 |
| `rows[].para` | `string` | 是 | 段号 `P01`、`P02`…（段落以空行分隔，第 N 段对应 `PN`） |
| `rows[].sentence_index` | `integer` | 是 | 段内句号，从 `1` 起 |
| `rows[].text_excerpt` | `string` | 是 | 该句中逐字出现的口播片段 |
| `rows[].kind` | `string` | 是 | 枚举：`"number"` \| `"quote"` \| `"third_party_result"` \| `"judgment"` \| `"illustration"` \| `"fact"` \| `"verified_handle"` \| `"non_factual"` |
| `rows[].source_id` | `string \| null` | 是 | 照抄 `evidence.sources[].source_id`（如 `"S01"`）；`illustration` / `non_factual` 为 `null` |
| `rows[].claim_id` | `string \| null` | 是 | **一字不差照抄** `evidence.sources[].verbatim_claims[].claim_id`（单源前 190 条如 `"C01"`、`"C193"`，第 191 条起如 `"S03-C0245"`），与 `source_id` 分列，**严禁手工把 `source_id` 拼进原本无前缀的 `claim_id`（如严禁把 `"C01"` 写成 `"S01-C01"`）**；`illustration` / `non_factual` 为 `null` |
| `rows[].written_value` | `string` | `number` 行必填 | 原文快照里的书面数字原文（如 `"53,000"`、`"95%"`），须逐字出现在该 claim 的 `numbers[]` 与 `quote_text` 中 |
| `rows[].counterexample_ref` | `integer \| string \| null` | 是 | `judgment` 行必填：`counterexamples[]` 从 0 起的下标、原检索词或反例 `source_url`；其他行可为 `null` |
| `rows[].attribution_spoken` | `string \| null` | 是 | 口播里说出的归属；`third_party_result` 行须含测试主体，`illustration` 行须含 `Illustration`，且该说明须在原句口播里出现 |

**示意行双校验（L3 + L1/L2）**：`kind: "illustration"` 行允许 `source_id: null`、`claim_id: null`，但必须同时满足：① `attribution_spoken` 含 `Illustration`，且这句口播交代（如 `here's an illustration of roughly what it prints`）逐字出现在 `voiceover.txt` 的同一句里，不能只写在 `claim_map`；② 该句里的所有数字、引语、第一人称表述照常受 L1/L2/L3 校验——数字仍须另登记 `kind: "number"` 行并对上归档原文，引语仍须逐字比对，`I tested` 类亲测说法仍按冒充亲测拦截。示意行不能用来夹带未核实数字或冒充亲测（违者分别报 `E_FACTCHECK_UNVERIFIED_NUMBER`、`E_FACTCHECK_QUOTE_MISMATCH`、`E_FACTCHECK_FAKE_FIRSTHAND`，缺口播交代报 `E_FACTCHECK_MISSING_ILLUSTRATION_LABEL`）。

**数字对应表规则（L1）**：口播正文可为好读把数字写成英文口播拼写（如 `fifty-three thousand`、`ninety-five percent`），但每一处数字——阿拉伯数字、全角/Unicode 数字、英文口播数字、倍率/货币/百分比——都必须登记 `kind: "number"` 行，同时填 `text_excerpt`（口播原文片段）、`written_value`（书面数字原文）、`source_id`、`claim_id`。未登记的英文口播数字或认不出的数值写法（如 `①`、`½`）由 factcheck L1 硬拦（`rc=11`）。

```json
{
  "schema": "studio_b.claim_map.v1",
  "episode_slug": "ep13-mcp-tool-bloat",
  "rows": [
    {
      "para": "P07",
      "sentence_index": 2,
      "text_excerpt": "two hundred seventy-two K",
      "kind": "number",
      "source_id": "S02",
      "claim_id": "C02",
      "written_value": "272K",
      "counterexample_ref": null,
      "attribution_spoken": "according to Artificial Analysis"
    },
    {
      "para": "P07",
      "sentence_index": 3,
      "text_excerpt": "So what changed?",
      "kind": "non_factual",
      "source_id": null,
      "claim_id": null,
      "counterexample_ref": null,
      "attribution_spoken": null
    }
  ]
}
```

### 契约 2a′：首审与修订重审派发流程（零暗箱）

`<revision>` 为正整数修订号，首审为 `1`，每次退回重写后重审加 `1`。每一轮都按下面四步走，产物按版本隔离，重审写 `v2/…` 不覆盖 `v1/…`：

1. **写稿定稿**：写稿器完成 `runs/<slug>/voiceover.txt` 与 `claim_map.json`。
2. **登记可信派发（派发审稿人之前，编排端必须执行）**：

   ```sh
   bin/studio-b record-critic-dispatch <slug> --writer-model <m> --writer-session <s> --critic-model <m> --critic-session <s> --critic-task-id <tid> [--written-at <+08:00>]
   ```

   该命令把派发记录落盘到 `runs/<slug>/v<revision>/critic_dispatch.json`，并写入 SQLite 派发表。`critic_task_id` **全局唯一**：跨期、跨修订均不可复用，已绑定其他 `(episode_key, revision)` 的任务号一律拒绝；仅同一 `(episode_key, revision)` 以完全相同内容重复登记视为幂等重试放行。`--written-at` 省略时取当前北京时间。没有这一步，后续回执一律不认。
3. **独立审稿**：把 `episode_slug`、`revision`、`critic_task_id` 交给异模型、新会话的审稿人（`prompts/critic.md`），审稿人只写 `runs/<slug>/v<revision>/critic_report.json`（契约 2b）与 `runs/<slug>/v<revision>/critic_report.md`。编排器只从该修订目录读回执，不回退读取期根目录旧路径；修订目录缺回执即视为缺回执。
4. **编排器核对并生成可信记录**：编排器核对派发记录（`critic_dispatch.json` 与 SQLite 派发表一致）与回执（`critic_task_id`、`revision`、`critic_model`、`critic_session` 与派发记录完全一致，`script_sha256` 等于当前 `voiceover.txt` 字节摘要），全部通过后生成 `runs/<slug>/v<revision>/critic.json`（契约 2c）。任一不符即 `E_FACTCHECK_SAME_MODEL`，退出码 `11`。

**`rewrite` 原子升版**：编排器校验到合法回执且 `verdict == "rewrite"` 时，先落盘该版 `runs/<slug>/v<revision>/critic.json`，再在同一事务内把状态游标退回 `script_voice` 并将 `revision` 加 `1`，然后返回退出码 `11`（`E_FACTCHECK_SAME_MODEL`）。同一份回执重复处理（如再次 `resume`）只返回 `11`，绝不二次升版；无效回执仍按上条拒绝，不升版。写稿器改完新稿后，直接执行第 2 步 `bin/studio-b record-critic-dispatch` 登记新版本派发（换新的 `critic_task_id`）即可，无需手动改游标或传 `--revision`。

### 契约 2b：`studio_b.critic_report.v1`（独立审稿回执）

由异模型独立审稿人在新会话中产出，落盘至 `runs/<episode_slug>/v<revision>/critic_report.json`，人类可读版为 `runs/<episode_slug>/v<revision>/critic_report.md`。审稿人只写这两个文件。

| 字段 | 类型 | 必填 | 约束 / 说明 |
|---|---|---:|---|
| `schema` | `string` | 是 | 固定值 `"studio_b.critic_report.v1"` |
| `episode_slug` | `string` | 是 | 与 `brief.json` 一致 |
| `revision` | `integer` | 是 | 本次审的修订号，正整数，与派发记录及落盘目录 `v<revision>` 一致 |
| `critic_task_id` | `string` | 是 | 本次审稿的派发任务号，与 `record-critic-dispatch --critic-task-id` 登记值完全一致 |
| `verdict` | `string` | 是 | 枚举：`"pass"` \| `"rewrite"`（隔离失效也判 `"rewrite"`） |
| `script_sha256` | `string` | 是 | 对所审 `voiceover.txt` 原始 UTF-8 字节的 SHA-256，64 位小写十六进制 |
| `critic_model` | `string` | 是 | 审稿实际模型名 |
| `critic_session` | `string` | 是 | 审稿会话号 |
| `checked_at` | `string` | 是 | 北京时间 ISO-8601（含 `+08:00`） |
| `blocking_issues` | `object[]` | 是 | `rewrite` 时逐条列出失败项（锁名、段号、句号、原文、应为）；`pass` 时为 `[]` |
| `five_locks` / `density` / `pacing` / `english` / `ab_packages` | — | 否 | 附加审稿内容，结构见 `prompts/critic.md` |

```json
{
  "schema": "studio_b.critic_report.v1",
  "episode_slug": "ep13-mcp-tool-bloat",
  "revision": 1,
  "critic_task_id": "task_critic_example",
  "verdict": "pass",
  "script_sha256": "7c2c1e141d0bcb5e6a4ef0cbc1c2e90493adad725876ee0affdc067aff8d035b",
  "critic_model": "gpt-6.2-astra",
  "critic_session": "orca_session_id:critic-example",
  "checked_at": "2026-12-14T16:20:00+08:00",
  "blocking_issues": []
}
```

### 契约 2c：`runs/<slug>/v<revision>/critic.json`（编排器生成的可信审稿记录）

审稿人不写此文件。编排器读取同版本的 `critic_dispatch.json`、SQLite 派发表与 `critic_report.json`，校验 schema、`episode_slug`，`revision` 与 `critic_task_id` 在派发记录和回执间双向一致，`critic_model` / `critic_session` 与派发登记一致，`script_sha256` 与当前 `voiceover.txt` 字节摘要一致，全部通过后生成本文件，供 factcheck L5 读取。每个修订号一个文件：重审写 `v2/critic.json`，不覆盖 `v1/critic.json`。

| 字段 | 类型 | 必填 | 约束 / 说明 |
|---|---|---:|---|
| `writer_model` | `string` | 是 | 写稿实际模型名（编排器记录） |
| `writer_session` | `string` | 是 | 写稿会话号（编排器记录） |
| `critic_model` | `string` | 是 | 与回执一致，且与 `writer_model` 不同族 |
| `critic_session` | `string` | 是 | 与回执一致，且不等于 `writer_session` |
| `revision` | `integer` | 是 | 正整数，等于所在目录 `v<revision>`、派发记录与回执的 `revision` |
| `critic_task_id` | `string` | 是 | 派发独立审稿的编排任务号，与派发记录及回执的 `critic_task_id` 完全一致 |
| `critic_receipt_path` | `string` | 是 | 指向同版本 `runs/<slug>/v<revision>/critic_report.json` 的绝对路径 |
| `critic_dispatch_path` | `string` | 是 | 指向同版本 `runs/<slug>/v<revision>/critic_dispatch.json` 的绝对路径 |
| `verdict` | `string` | 是 | 照抄回执 |
| `script_sha256` | `string` | 是 | 照抄回执，且等于当前 `voiceover.txt` 字节摘要 |
| `written_at` | `string` | 是 | 写稿完成时间，北京时间 ISO-8601（含 `+08:00`） |

**放行条件**：仅当 `verdict == "pass"`，且摘要与两个会话全部一致时，factcheck L5 才放行；否则 `E_FACTCHECK_SAME_MODEL`，退出码 `11`。

**独立入口同口径**：单独执行 `python -m src.factcheck` 与编排链路共用同一可信派发与修订号核验，不因入口不同放宽。缺 `revision`、缺 `critic_dispatch_path` 所指的 `critic_dispatch.json`、或 SQLite 派发表无对应记录，一律判 L5 不通过，退出码 `11`。

```json
{
  "writer_model": "claude-opus-5-5",
  "writer_session": "orca_session_id:writer-example",
  "critic_model": "gpt-6.2-astra",
  "critic_session": "orca_session_id:critic-example",
  "revision": 1,
  "critic_task_id": "task_critic_example",
  "critic_receipt_path": "/Volumes/MySSD/80-Runtime/studio-b/runs/ep13-mcp-tool-bloat/v1/critic_report.json",
  "critic_dispatch_path": "/Volumes/MySSD/80-Runtime/studio-b/runs/ep13-mcp-tool-bloat/v1/critic_dispatch.json",
  "verdict": "pass",
  "script_sha256": "7c2c1e141d0bcb5e6a4ef0cbc1c2e90493adad725876ee0affdc067aff8d035b",
  "written_at": "2026-12-14T16:05:00+08:00"
}
```

---

### 契约 3：`studio_b.clip_manifest.v1`（剪报与红笔坐标契约）

由 B5 `src/clipping/` 生成，落盘至 `runs/<episode_slug>/v<revision>/<episode_slug>/clip_manifest.json`；PNG 产物同时供分镜布局与现役 `channels/raychui/checks/checkkit/material.py` 三灯检查复用。

#### 4.3.1 字段定义

| 字段 | 类型 | 必填 | 约束 / 说明 |
|---|---|---:|---|
| `schema` | `string` | 是 | 固定值 `"studio_b.clip_manifest.v1"` |
| `episode_slug` | `string` | 是 | 与 `brief.json` 一致 |
| `generated_at` | `string` | 是 | 北京时间 ISO-8601（含 `+08:00`） |
| `allow_logged_in_ego_fallback` | `boolean` | 是 | 本次运行配置开关，**默认且 CI 下必为 `false`**；仅 Owner 显式授权开启时才可走已登录 `ego-browser` 只读裁图兜底 |
| `clips` | `Clip[]` | 是 | 剪报产物数组 |
| `clips[].clip_id` | `string` | 是 | 唯一剪报 ID，正则 `^CL[0-9]{2,3}$`（如 `"CL01"`） |
| `clips[].source_id` | `string` | 是 | 对应 `studio_b.evidence.v1` 中的 `source_id`（终端示意可用对应来源或 `"ILLUSTRATION"`） |
| `clips[].kind` | `string` | 是 | 枚举：`"article"` \| `"x_post"` \| `"github"` \| `"terminal_illustration"` |
| `clips[].capture_method` | `string` | 是 | 枚举：`"playwright_public"` \| `"playwright_syndication"` \| `"playwright_embed"` \| `"ego_browser_public"` \| `"local_capture"` \| `"ego_logged_in_fallback"` \| `"synthetic_terminal"` |
| `clips[].png_path` | `string` | 是 | PNG 绝对路径。**命名硬约束**：`article`/`x_post`/`github` 文件名须含 `browser`（如 `browser-CL01-x-post.png`），`terminal_illustration` 须含 `terminal`（如 `terminal-CL03-demo.png`），以确保命中 `material.py` 的 `browser\|terminal` 红黄绿三灯自动校验 |
| `clips[].width` | `integer` | 是 | PNG 实际物理像素宽度（`> 0`） |
| `clips[].height` | `integer` | 是 | PNG 实际物理像素高度（`> 0`） |
| `clips[].device_scale_factor` | `number` | 否 | 抓取时的 DPI 倍率（推荐 `2`） |
| `clips[].privacy_masked` | `boolean` | 是 | 是否已完成路人/非公开人物头像与账号区遮盖（公开官方主创可不遮盖，但须显式记录布尔值）。清单内任何自报批准标记（如 `manual_privacy_approved`）均无效，人工例外见 4.3.1a |
| `clips[].masked_regions` | `MaskedBox[]` | 否 | 遮盖区域列表 `[{x, y, w, h, reason}]`（物理像素坐标，无遮盖时为 `[]`） |
| `clips[].highlight_boxes` | `HighlightBox[]` | 是 | 红笔高亮坐标数组（相对 `png_path` 左上角 `(0, 0)` 的物理像素坐标，已乘 `device_scale_factor`） |
| `clips[].highlight_boxes[].claim_id` | `string` | 是 | 对齐 `studio_b.evidence.v1` 的 `claim_id` |
| `clips[].highlight_boxes[].quote_text` | `string` | 否 | 命中的原句文本，供 B4 L2 核验 |
| `clips[].highlight_boxes[].x` | `integer` | 是 | 左上角 X 像素（`0 <= x < width`） |
| `clips[].highlight_boxes[].y` | `integer` | 是 | 左上角 Y 像素（`0 <= y < height`） |
| `clips[].highlight_boxes[].w` | `integer` | 是 | 框宽度像素（`w > 0` 且 `x + w <= width`） |
| `clips[].highlight_boxes[].h` | `integer` | 是 | 框高度像素（`h > 0` 且 `y + h <= height`） |
| `clips[].illustration_labeled` | `boolean` | 是 | `kind="terminal_illustration"` 时**必须为 `true`** 且图片右上角含清晰 `Illustration` 角标；真实网页/X 剪报为 `false` |
| `clips[].truncation_detected` | `boolean` | 否 | X 长帖（`note_tweet` / `Show more`）截断标记；默认 `false` |

#### 4.3.1a 隐私人工例外（独立审批凭据）

剪报未遮盖或需人工复核时，只有独立审批记录能放行：复核人执行 `bin/studio-b approve-privacy` 写入 SQLite `privacy_approvals` 表，每条记录绑定 `episode_slug`、`clip_id`、`png_sha256`（当前 PNG 字节的 SHA-256）、`reviewer`、`approved_at`（北京时间 ISO-8601，含 `+08:00`）。B5 剪报、B4 事实核验与 B7 编排各自按当前 PNG 重新计算摘要并核对该记录；无记录、摘要不符（图片已换）或字段缺失，一律 `E_CLIP_PRIVACY_UNMASKED`，退出码 `12`。

#### 4.3.2 探路 ① 固化规则（B5 直接照办）

1. **macOS 无头启动红线**：所有 Playwright 启动必须硬编码 `chromium.launch({ headless: true, args: ['--use-mock-keychain'] })`，不加载个人 Profile，退出必须 `browser.close()` 保证零残留进程。
2. **X 卡片**：仅用 `https://platform.twitter.com/embed/Tweet.html?id=<id>&lang=en&theme=light&dnt=true` 官方嵌入页，检查正文、作者、时间及媒体后按 `article` 裁切。`playwright_syndication` 仅兼容历史清单。
3. **切入已登录 `ego-browser` 只读裁图兜底的 5 项精确触发条件**（仅当 `allow_logged_in_ego_fallback == true` 时允许调用，截完必须立即关闭浏览器，且严禁 `scrollIntoView({block:"start"})`）：
   - ① embed 不可用、帖子已删、正文为空或超时未渲染 `article`（人机挑战除外）；
   - ② 主帖含 `note_tweet`（或 embed 出现 `Show more`）**且**目标 `claim_id` 原句落在 280 字截断点之后导致 DOM 查不到；
   - ③ 引用帖（`quoted_tweet`）被截断且目标 `claim_id` 原句位于引用帖被截断尾段；
   - ④ 任一必需配图 `<img>` 未完成加载（`!complete || naturalWidth === 0`）；
   - ⑤ 需要展示多层 Thread 上下文而 embed 只展示单层。
   - 若 `allow_logged_in_ego_fallback == false` 且命中上述条件，B5 立即返回 `E_CLIP_TRUNCATED_OR_BLOCKED`（退出码 `12`）。

4. **公开网页**：`clips.json` 的 `article` / `github` 可填 `web_backend`，或运行 `python -m src.clipping OUTPUT --web-backend auto < clips.json`。`auto` 在非 CI 优先使用 `ego-browser` 独立任务页，只读打开公开 URL，结束关闭该任务页；不可用且尚未导航时才选 `playwright`。也可明确指定 `ego-browser`（CI 禁用）或 `playwright`。所有路径识别到人机验证立即停止，不等待、不解题、不自动切换渠道，不使用已登录 X 兜底。
5. **人工截图**：保留 `url`、`kind`、`claims`、`clip_id`、`source_id`。把未加框的静态 PNG 放在清单输出目录（非链接，≤32 MiB、≤3200 万像素），在该条目加：
   ```json
   {"local_capture":{"png":"source.png","boxes":[{"claim_id":"C01","x":80,"y":54,"w":160,"h":40}],"masks":[{"x":2,"y":2,"w":52,"h":52}]}}
   ```
   坐标均为原图物理像素。每条引语必须有框；`masks` 需覆盖非公开身份。通过同一套加框和遮盖后，因没有 DOM 扫描，**首次会生成 `browser-CL01.png` 并停在 `E_CLIP_PRIVACY_UNMASKED`**。人工核验成图和引语，独立执行 `bin/studio-b approve-privacy <slug> CL01 --revision <版本> --png <成图绝对路径> --reviewer <复核人>`，再由编排器重跑；换图须重新审批。命令行单独生成不读取审批库。

#### 4.3.3 样例 JSON

```json
{
  "schema": "studio_b.clip_manifest.v1",
  "episode_slug": "ep13-mcp-tool-bloat",
  "generated_at": "2026-12-14T15:42:00+08:00",
  "allow_logged_in_ego_fallback": false,
  "clips": [
    {
      "clip_id": "CL01",
      "source_id": "S02",
      "kind": "x_post",
      "capture_method": "playwright_embed",
      "png_path": "/Volumes/MySSD/10-Projects/apps/YT-studio/worktrees/ep13-mcp-tool-bloat/channels/raychui/episodes/ep13-mcp-tool-bloat/assets/browser-CL01-artificialanlys.png",
      "width": 1160,
      "height": 1814,
      "device_scale_factor": 2,
      "privacy_masked": true,
      "masked_regions": [],
      "highlight_boxes": [
        {
          "claim_id": "C02",
          "quote_text": "Below 272K input tokens, GPT-6.3 Astra is priced at $8/$40, same as GPT-6.2 Astra.",
          "x": 40,
          "y": 296,
          "w": 1068,
          "h": 88
        }
      ],
      "illustration_labeled": false,
      "truncation_detected": true
    },
    {
      "clip_id": "CL02",
      "source_id": "S03",
      "kind": "terminal_illustration",
      "capture_method": "synthetic_terminal",
      "png_path": "/Volumes/MySSD/10-Projects/apps/YT-studio/worktrees/ep13-mcp-tool-bloat/channels/raychui/episodes/ep13-mcp-tool-bloat/assets/terminal-CL02-mcp-init.png",
      "width": 1280,
      "height": 720,
      "device_scale_factor": 2,
      "privacy_masked": true,
      "masked_regions": [],
      "highlight_boxes": [
        {
          "claim_id": "C03",
          "quote_text": "tools/list -> 52 tool schemas loaded (18,400 tokens)",
          "x": 64,
          "y": 210,
          "w": 920,
          "h": 54
        }
      ],
      "illustration_labeled": true,
      "truncation_detected": false
    }
  ]
}
```

---

### 契约 4：`studio_b.review_log.v1`（真看片质检日志契约）

由两位独立异模型审片员（主审 + 副审）在 `sample`（30–45s 小样）与 `full`（9–15 分钟成片）阶段分别产出，落盘至 `runs/<episode_slug>/v<revision>/<stage>-<reviewer_role>.json`（即 `v1/sample-primary.json`、`v1/sample-secondary.json`、`v1/full-primary.json`、`v1/full-secondary.json`，全链路唯一路径），供 B6 `src/quality/motion_gate.py` 强制判分。

#### 4.4.1 字段定义

| 字段 | 类型 | 必填 | 约束 / 说明 |
|---|---|---:|---|
| `schema` | `string` | 是 | 固定值 `"studio_b.review_log.v1"` |
| `episode_slug` | `string` | 是 | 与 `brief.json` 一致 |
| `stage` | `string` | 是 | 枚举：`"sample"` \| `"full"` |
| `reviewer_role` | `string` | 是 | 枚举：`"primary"`（主审，默认 Antigravity/Gemini 多模态）\| `"secondary"`（副审，默认独立 Codex Orca worker） |
| `reviewer_model` | `string` | 是 | 实际执行审片的模型/引擎标识（如 `"antigravity/gemini-multimodal"`、`"codex/gpt-5-codex"`）；双审必须不同，且不同于写稿/分镜模型 |
| `review_mode` | `string` | 是 | 枚举：`"native_full_av"`（原片直读带声）\| `"proxy_full_av"`（≤95MB 审片代理原速带声）\| `"windowed_native_av"`（Codex `video_view` 全片稀疏总览 + 多窗联合音画）\| `"degraded_contact_sheet"`（降级：4×4 联系表 + 1080p 关键帧 + 带时间戳逐字稿 + `auto.md`） |
| `reviewed_at` | `string` | 是 | 北京时间 ISO-8601（含 `+08:00`） |
| `media_meta` | `object` | 是 | 必填 `{ "source_path": str, "duration_sec": number, "size_bytes": int }`；`source_path` 为原片绝对路径（`runs/<slug>/v<revision>/sample.mp4` 或 `runs/<slug>/v<revision>/attempt-<n>/final.mp4`，编排器核对与本版本视频一致），`duration_sec` 为原片 `ffprobe format=duration` 原值，与编排器 `ffprobe` 实测值之差不超过 `0.001` 秒（1 毫秒，仅容浮点序列化误差），`size_bytes` 为正整数且必须等于原片文件真实字节数；三项缺失、`size_bytes` 非正整数或不等于实际字节数、时长差超过 `0.001` 秒，均报 `E_SCHEMA_INVALID`（退出码 `2`）；看代理时可另加 `review_input_path`、`codec` |
| `beats` | `Beat[]` | 是 | 按时间升序排列的观众体感拍次记录，至少 1 条 |
| `beats[].start_sec` | `number` | 是 | 拍起始秒（`>= 0`） |
| `beats[].end_sec` | `number` | 是 | 拍结束秒（`> start_sec`） |
| `beats[].change_class` | `string` | 是 | 观众体感四类枚举：`"A_state"`（形状/状态/构图因果变化）\| `"B_spatial"`（空间关系/层级变化）\| `"C_pan"`（仅镜头平移/缩放）\| `"D_swap"`（仅静态换图/贴纸替换） |
| `beats[].grouped_elements` | `integer` | 是 | 该拍同步擦出/出现的关联元素总数（`>= 1`）；**判分器硬规则：同一拍内无论 `grouped_elements` 是 1 还是 5，一律只计为 1 次观众体感变化** |
| `beats[].mute_comprehensible` | `boolean` | 是 | 静音观看该拍能否看懂语义；任一拍为 `false` 即触发 `E_REVIEW_MUTE_INCOMPREHENSIBLE` 判 `reject` |
| `beats[].note` | `string` | 是 | 简明证据说明（含具体画面元素/声音现象） |
| `max_consecutive_cd_sec` | `number` | 是 | 最长连续 CD 完整 10 秒窗数 × 10（算法见 4.4.2a）。B6 判分器按 `beats[]` 重算，自报值不等即 `E_SCHEMA_INVALID`；**`>= 20`（连续 2 个完整 10 秒窗全 C/D）强制判 `reject`** |
| `verdict` | `string` | 是 | 枚举：`"pass"` \| `"reject"`（若 `max_consecutive_cd_sec >= 20.0` 或任一拍 `mute_comprehensible == false`，B6 强制覆盖为 `"reject"`） |
| `rework_orders` | `ReworkOrder[]` | 是 | `verdict="pass"` 时为 `[]`；`verdict="reject"` 时至少 1 条 `[{start_sec, end_sec, rule_code, action}]`，`0 <= start_sec < end_sec <= duration_sec` |

#### 4.4.2a 完整 10 秒窗算法（主副审与 B6 共用）

1. 窗数 `= int(duration_sec // 10)`，窗 `i` 覆盖 `[i*10, i*10+10)`，`i ∈ range(int(duration_sec // 10))`；**不足 10 秒的尾部残余不算窗，绝不计入 `max_consecutive_cd_sec`**。
2. 每条 beat 按 `start_sec` 归入窗 `int(start_sec // 10)`；窗内有 `A_state` / `B_spatial` 起点为 AB 窗，否则为 CD 窗；被 `EXEMPT:` 豁免段完整覆盖的窗不算 CD。
3. `max_consecutive_cd_sec` = 最长连续 CD 窗数 × 10，无 CD 窗为 `0`。
4. 边界样例：

| `duration_sec` | 完整窗数 | 计入的窗 | 忽略的尾段 |
|---:|---:|---|---|
| `29.999` | `2` | `0–10`、`10–20` | `20.0–29.999` |
| `30.000` | `3` | `0–10`、`10–20`、`20–30` | 无 |
| `30.016` | `3` | `0–10`、`10–20`、`20–30` | `30.0–30.016` |

#### 4.4.2 探路 ② 固化判定规则（主副审双异模型组合与降级阈值）

1. **主审（Antigravity / Gemini 多模态）**：
   - 本机实测 `read_file` 对 MP4 存在 **`100 MB` 单文件硬顶**，但低于 `100 MB` 时可**单次完整原速带声读取 12 分 31 秒（751.5s）全片**。
   - 规则：原片 `≤ 95 MB`（30–45s 小样通常 `15–45 MB`）直接读原片（`review_mode="native_full_av"`）；原片 `> 95 MB`（9–15 min 1080p60 实测 `203–491 MB`）由 B6 先在 `RAYCHUI_CHECKS_WORK` 生成临时 H.264 审片代理（`960×540` 或 `1280×720`, `12–15 fps`, CRF `28–30`, AAC `48–64k` mono；实测 12m31s 仅 `23.22 MB`），保证 `≤ 95 MB` 且 `≤ 900s` 后单次直读（`review_mode="proxy_full_av"`），并辅以 1080p 关键帧查小字。
2. **副审（异模型独立复核）**：
   - **首选**：新开 **Codex Orca Worker**（`orca orchestration worker-start --agent codex`，**严禁裸调 `codex exec` 避开 HTTP 401**），通过原生 `video-understanding`（`get_metadata` + `video_view`）执行全片稀疏总览（`≤ 0.2 fps`）+ 多窗联合 `frames + audio` 复核（`review_mode="windowed_native_av"`）。
     - 小样（`≤ 95 MB`）与 H.264 成片 `≤ 250 MB`（本机已实测验通 `208.76 MB / 751.53s`）：直传 H.264 原片；
     - H.264 成片 `> 250 MB`（如 `380–491 MB`）：传同时间码的 `720p H.264 ≤ 80 MB` 审片代理 + 1080p 原帧与联系表，防上传超时。
   - **自动降级阈值（切入 `review_mode="degraded_contact_sheet"`）**：满足以下任一条件时，副审自动降级为「4×4 联系表（每 5–10s 一帧）+ 1080p 关键帧 + 带时间戳逐字稿 `transcript.txt` + `auto.md`」，同时保持主审 Antigravity 原速带声完整看片：
     1. Codex `get_metadata` / `video_view` 报错、超时或不可用；
     2. 即使转码 540p/720p 代理后文件仍 `> 95 MB` 或时长 `> 900s`（15 分钟）；
     3. 成片非 H.264 且转码失败；
     4. 副审改派 Claude Code（本机无原生 MP4 视频理解插件，天然走联系表 + 逐字稿）。

#### 4.4.3 样例 JSON

```json
{
  "schema": "studio_b.review_log.v1",
  "episode_slug": "ep13-mcp-tool-bloat",
  "stage": "sample",
  "reviewer_role": "primary",
  "reviewer_model": "antigravity/gemini-multimodal",
  "review_mode": "native_full_av",
  "reviewed_at": "2026-12-14T15:45:00+08:00",
  "media_meta": {
    "source_path": "/Volumes/MySSD/80-Runtime/studio-b/runs/ep13-mcp-tool-bloat/v1/sample.mp4",
    "duration_sec": 39.05,
    "size_bytes": 32023552
  },
  "beats": [
    {
      "start_sec": 0.0,
      "end_sec": 8.0,
      "change_class": "A_state",
      "grouped_elements": 3,
      "mute_comprehensible": true,
      "note": "X 剪报卡片依次圈出关键句并触发小炸惊讶反应，同拍 3 处圈画计 1 次变化"
    },
    {
      "start_sec": 8.0,
      "end_sec": 18.0,
      "change_class": "B_spatial",
      "grouped_elements": 2,
      "mute_comprehensible": true,
      "note": "报道剪报叠压旧卡展开对比，随后平滑切入带 Illustration 角标的终端示意"
    },
    {
      "start_sec": 18.0,
      "end_sec": 29.0,
      "change_class": "A_state",
      "grouped_elements": 2,
      "mute_comprehensible": true,
      "note": "终端命令逐行执行并由箭头引出两张结论标签，因果清晰"
    },
    {
      "start_sec": 29.0,
      "end_sec": 39.05,
      "change_class": "A_state",
      "grouped_elements": 3,
      "mute_comprehensible": true,
      "note": "三张成本对比小票依次展开并红笔圈出 $4.4 结论"
    }
  ],
  "max_consecutive_cd_sec": 0,
  "verdict": "pass",
  "rework_orders": []
}
```

上例完整窗 `int(39.05 // 10) = 3` 个，起点 `0.0`、`8.0` 落窗 0，`18.0` 落窗 1，`29.0` 落窗 2，三窗均为 AB 窗；`30.0–39.05` 尾段不计。`max_consecutive_cd_sec = 0`，`verdict = "pass"`。

---

## 5. 编排与底层协作契约（供 B6 / B7 直接对齐）

### 5.1 「整片两锁」SQLite 原子占号契约（B7 `src/orchestrator/state.py`）

- 数据库路径：`/Volumes/MySSD/80-Runtime/studio-b/db.sqlite`（WAL 模式 + `busy_timeout=5000`）。
- 强制表结构：
  ```sql
  CREATE TABLE IF NOT EXISTS render_attempts (
      episode_id TEXT NOT NULL,
      attempt INTEGER NOT NULL CHECK (attempt IN (1, 2)),
      ticket_id TEXT,
      status TEXT NOT NULL CHECK (status IN ('reserved', 'running', 'completed', 'failed', 'interrupted')),
      reserved_at TEXT NOT NULL,
      updated_at TEXT NOT NULL,
      PRIMARY KEY (episode_id, attempt)
  );
  ```
- 占号铁律：必须在 `BEGIN IMMEDIATE` 事务内先插入 `attempt = next_attempt`（`1` 或 `2`）并 `COMMIT`，再拉起整片渲染；若已存在 `2` 条记录（无论此前成功、失败或崩溃中断），第 3 次请求必被主键/CHECK 约束硬拒，返回 `E_RENDER_ATTEMPT_LIMIT`（退出码 `14`），**严禁提供清空/解锁后门**。

### 5.2 「安全让路」与防息屏队列契约（B7 `src/orchestrator/queue_adapter.py`，由探路 ③ 实测锁定）

1. **防息屏包装**：整片底座渲染必须以外部 `/usr/bin/caffeinate -dims <底座渲染命令>` 启动（底座内部走 `render-queue hold` 分段可暂停协议；严禁外包 `render-queue run`，因为 `run` 票不可暂停且会拒收 `pause`）。
2. **让路不越队**：轮询 `render-queue status --json` 发现老路正式票进入 `waiting[]` 时，仅对线 B 自身可暂停票执行 `render-queue pause <lineB_ticket_id>`（严禁执行 `bump <F1> --now`，否则 `lineB` 会被写入 `"提到队首"` 而越过第 2 张正式票 `F2`）；线 B 保持 `paused` 状态，直至 `status.current is None and len(status.waiting) == 0` 后方可执行 `render-queue resume <lineB_ticket_id>`。
3. **非可暂停任务退路**：遇不可暂停的渲染阶段（如 PNG 序列或短片段 ≤ 30s），提交前先查 `status --json`，仅当 `current is None and waiting == [] and outside == []`（队列完全空闲）时启动。
4. **轮询限频**：`render-queue status --json` 严格间隔 **`≥ 60s`**（每次调用会获取 `registry.lock` 并执行 `ps`/`lsof`，且在检测到死票/队列外渲染时追加写 `journal.jsonl`）。

### 5.3 审片台桥接与防误删契约（B7 `src/orchestrator/gates.py`）

- 清理任何 `ep<NN>-<slug>` 临时 worktree 前，强制查询 `GET /api/registrations?status=all`：只要仍有登记的 `videoPath` / `episodeDataDir` 指向该 worktree 且状态未撤销（含 `pending` 或 `submitted`），立即拒绝删除并返回 `E_WORKTREE_LOCKED_BY_REVIEW_DESK`（退出码 `15`）。
- 若向审片台撤销已提交登记收到 HTTP `409`（`already_submitted` / `review_exists`），视为严格留档记录，不得强删底表文件。

### 5.4 五坑前检真相源指针（B6 `src/quality/prechecks.py`）

- 缺字表只读加载现役 `channels/raychui/stage/src/caption-glyphs.json`（`Caveat-SemiBold.ttf`，`204` 字形）。
- 纯音轨静音检测子进程调用现役 `channels/raychui/checks/check look --video <audio_or_video>`（沿用 `-40 dBFS / 0.8s` 标准），输入固定为 `runs/<slug>/voiceover.wav`（未插入读图停顿的原始配音母带）；加停顿后的 `paced.wav` + `pauses.json` 另存，不送入静音前检。
- 片长双卡线：`540–900s`（写稿按 `~176 词/分` 对应约 `1,584–2,640 词`，配音后以 `ffprobe` 真实音频时长复核）。
