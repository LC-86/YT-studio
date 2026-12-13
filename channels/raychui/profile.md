# RayChui 频道档案（profile）

频道设定的唯一真相源，各步 `workflows/` 从这里取频道信息。规则只由主编改（见末节）；标「数据栏」的由注明的步骤追加。发布包与上传细则在 [publish.md](publish.md)，Shorts 细则在 [shorts.md](shorts.md)，运营台账在 [ops/](ops/)。用词见 [GLOSSARY](../../GLOSSARY.md)。

## 固定基因（永久不变）

四条是频道的身份，任何一期、任何返修都照做，不做成可选项：

1. **小炸（Zig）**：唯一 IP 形象，潦草涂鸦简笔画风；只从动作库取用，不重画、不换平滑矢量、不加滤镜、不改线宽。
2. **手帐动画风**：小炸带观众穿过一张连续的实验室手帐纸面画布；质感照 [guide/手帐材质规范.md](guide/手帐材质规范.md)。
3. **一镜到底**：全片一张画布、一个连续镜头，视觉上不切镜、不淡入淡出、不加转场。底座的分段渲染只是工程提速，拼出的成片必须无缝（恒定帧率、接缝不可见）。
4. **片尾固定结构**：正文讲完镜头后拉成全景，小炸跳到镜头前说频道结束语（见「结束语」）。

**基因之内，每期独立设计。** 内容区的版式、小炸走的地形、动画元素按本期内容单独设计；每屏用最能讲清这一屏的元素。不套场景模板、不套固定全片结构（一条时间线加一屏三张图等于放 PPT）。快轨已停用。

## 观众、语言、片长、规格

- **观众**：英语观众，第一次接触这个 AI 话题，听一遍就能跟上。不露脸。
- **语言**：成片口播、字幕、屏显用英文；工作文档和给主编的说明用简体中文，英文材料附中文释义。
- **片长**：正片 9–15 分钟，10 分钟左右即可，按内容定（主编 2026-12-10 拍板 3B 再次确认）；按 185 词/分钟约 1,650–2,800 词。
- **成片规格**：1920×1080，16:9，60 帧/秒，H.264 + AAC 恒定帧率；母带 −14 LUFS，真峰值 ≤ −1 dBTP。

## 活基准：主编认可的成片

频道观感以主编最新认可的成片为准，新的认可成片依次加入本表；旧的 v11 开场与快轨样片都不再是基准。**观感、层次与手帐质感以第 2 期样片 v9 为准，第 1 期 v8 作结构参考**（一镜到底、片尾全景接结束语、字幕安全区、节奏）。

| # | 成片 | 位置 | SHA-256 |
|---|---|---|---|
| 1 | 第一期《Page Three》v8，636.935 秒（2026-12-06 通过，审片记录 `episodes/01-page-three/reviews/`） | 大文件库 `episodes/01-page-three/full-v8/01-page-three-full-p01-p42-v8.mp4`；本期数据 `episodes/01-page-three/data/` | `5edaabfe596d43af358ae61e28cd02324e5a6f29b1eaaa1e13bfbc6f6d08a138` |
| 2 | 第二期样片 P18–P22 v9，67.25 秒（2026-12-09 通过，审片登记 `reg-85-6c05085ad5c7`，记录 `episodes/02-impeccable/sample-p18-p22/reviews/`） | 大文件库 `episodes/02-impeccable/sample-p18-p22/02-impeccable-sample-p18-p22-v9.mp4`；数据与制作记录 `episodes/02-impeccable/sample-p18-p22/` | `6c05085ad5c76cb9b30f0ff1f10f6a51fb9e731264357de3c4b80458230d0ce9` |
| 3 | 第二期（02-impeccable）整片 | 主编验收通过后由收库登记 | — |
| 4 | 第七期整片 | 主编验收通过后由收库登记 | — |

第一期 v8 开场第 0 帧只有小炸，不合格（画面底线 V01）；第二期样片 v9 是片中一段，不能当开场参照。主编明确接受的例外记在审片记录里，条文不改。主编退回过的具体做法见 [guide/主编红线清单.md](guide/主编红线清单.md)。

## 制作纪律（主编 2026-12-10 定）

- **WIP 上限**：同一时间最多 **1 期**在 `02`/`03`（分镜定调、画面制作与渲染），另最多 **1 期**在 `01`（写稿配音）。满了就不开新期，先把手上那期推到主编审片结论。
- **推广铁律**：任何新模板、新积木或新做法，必须先在 **1 期真实长片**上过主编审片，才允许复用到其他期；样片、快轨、Demo 上过审不算。
- **工具冻结**：2026-12-10 至 2027-01-07 冻结工具与底座开发，例外口径见 [ops/tool-improvement-queue.md](ops/tool-improvement-queue.md) 顶部。

## 演示与画面来源

- **默认不真实复测**：原片里的操作、实验和结果，按稿件内容生成示意画面（界面、对话、页面、数字），不截原片画面。
- **真实截图与写实界面混排**：引用 X（Twitter）原帖、新闻网页和榜单时，优先用裁净、去除隐私的真实截图，贴进手帐叠红笔批注。终端和 CLI 用写实 macOS 原生样式，保留红黄绿三点和 `Illustration` 标，与手绘小炸、明细票据形成反差。
- **品牌贴纸**：讲到 OpenAI、Codex、Claude、Blender、C++ 等核心品牌时，直接复用 [brand/stickers.py](brand/stickers.py) 的仿手绘图标，缺项按同一规范扩充。
- **讲法诚实**：口播和屏显用转述口吻交代原片里谁做了什么、得到什么，不用第一人称讲实验结果；示意画面标 `Illustration`，引用的文章、帖子标出处。
- 主编另行要求真实测试时由主编单独下任务，各步不把它当前置步骤。

## 署名与禁用词

- 成片、字幕、屏显、标题、描述、标签、缩略图、Shorts 里不出现源视频创作者的名字、原片标题、原片频道名和链接。
- 被引用的研究者、作者、文章照常署名；内部风格名、期名不用人名。
- 检查：`channels/raychui/checks/check names --episode <期目录>`，退出码 0；图片里的字和音轨人工查。

## 硬规则

检查工具（`channels/raychui/checks/`）逐条判定，判不了的标「待人工查看」。

1. 视觉一镜到底：一张画布、一个镜头，不切镜；分段渲染拼接须无缝。结束语与全片一次进同一份本期数据。
2. 镜头只因小炸而动：他走镜头跟，他指推近，他退开拉远；后拉到全景由小炸的动作引出。
3. 内容预先在纸上，由小炸的动作触发显现，不无主地自己出现；全景只展示已显现的内容。
4. 小炸到达新区域不晚于镜头（全景后拉不适用）。
5. 停住阅读时小炸在画内。
6. 保持纸面层次：底纸、贴片、前景，带撕边和投影。
7. 字幕守安全区（沿用第一期 v8 的底座默认值），结束语字幕同样适用。
8. 画布 16:9，整期在这一张画布上完成，内容大致铺满整张纸。
9. 片尾全景：后拉到整张画布正好铺满画面，构图完整即可接结束语。
10. 结束语：全景后小炸跳到镜头前说固定结束语；录音、逐词时间、表演、字幕、身后虚化、四个按钮及音效每期复用，只换身后全景。
11. 不空白等待：同一时段无口播、无画面动作、无镜头变化连续超过 1.5 秒不通过。

## 画面底线与风格参考

- **画面底线（交主编前必过）**：[guide/画面底线清单.md](guide/画面底线清单.md) V01–V18，任何一条不通过就不交主编。
- **主编红线（分镜和交审前必对）**：[guide/主编红线清单.md](guide/主编红线清单.md)，主编退回过的原话一页汇总。
- **异模型审片（交主编前）**：[guide/异模型审片.md](guide/异模型审片.md)，由和制作不同的模型（`orca orchestration worker-start --agent codex`）对照红线清单、画面底线和活基准把关。
- **风格参考**：[guide/手帐材质规范.md](guide/手帐材质规范.md)（美术方向 B2「剪报拼贴」是频道默认，段落衔接 J1–J4 照做）。
- **视觉编导与素材选型**：[guide/视觉编导与素材选型规范.md](guide/视觉编导与素材选型规范.md)（口播语义选素材、同屏留旧比新、稳图逐点亮与人声五卡点，分镜阶段照做）。
- **内容源频道**：[guide/内容源频道.md](guide/内容源频道.md)，选题时用。

## 频道声音

每期沿用；只有主编决定换声音时才重新试配。

| 项 | 设定 |
|---|---|
| 音色 | RayChui 音色：本机 AI 合成，参考录音由 RayChui 本人授权 |
| 模型 | Qwen3-TTS 12Hz 1.7B Base（MLX bf16） |
| 参考录音 | 大文件库 `voice/reference.mp3`（19.10 秒，登记在 `voice/media.sha256`），逐字文本 `voice/reference.txt`；保留本人音高基准，只调相对抑扬和停连 |
| 节奏风格 | 追问连讲：用追问带观众逐层想明白；问完留半拍，同一答案里的几项一口气连着讲 |
| 人声处理 | 40 Hz 高通、低频加厚、中频提亮、高频柔化、去齿音、2:1 轻压缩（参数同第一期 `sound/mix.py` 的 `CHAIN`）；母带 −14 LUFS，4 倍采样限幅，真峰值 ≤ −1 dBTP |
| 配乐 | 不用，片尾也不用 |
| 音效 | 两层，从 [音效库](sfx/README.md) 选。**重音**（片头、章节转场、真正的重点、片尾按钮）比人声低 15–16 dB；**轻声**（写字、擦出、纸滑、贴上）低 20–24 dB。合计每分钟 3–5 个、重音 ≤ 2.5 个；间隔 ≥ 1 秒；同一个音不连用，60 秒内同一文件 ≤ 2 次；有声画面事件 ≤ 35%。阈值与 `checks/checkkit/criteria.py`、`tools/storyboard` 一致 |

## 结束语与片中订阅句

**结束语**（英文，成片 v8 起固定）：`If you enjoyed this video, please like, share, save, and subscribe — it's what keeps me going. If there's something you'd like me to cover, leave it in the comments. See you next time.` 按钮样式 V1（小炸衬衫橙色排线圆角框，Permanent Marker；点下后 Subscribe 变 YouTube 红加铃铛）。资产在 [outro/](outro/README.md)，接到一期用底座 `npm run outro`。

**片中订阅句**：每期一句，放在第一个干货兑现之后（约全片 30–40%）、两段之间；不放前 60 秒、不过 50%。三句轮用：S1 `If this is saving you time, subscribe. I break down one AI tool like this every week.` S2 `Most people watching this aren't subscribed yet. If you want the next breakdown, it's one click.` S3 `That's the setup, and the good part is next. If you like breakdowns like this, subscribe.` 画面只在角落加小订阅贴纸。数据显示该处留存掉得比平时多时从下一期停用（记进 [ops/analytics-retro.md](ops/analytics-retro.md)）。

## 栏目与配比

- **三个栏目**（每期归一个，对应播放列表）：拆解大佬工作流（AI Coding Workflows from Top Builders）、Claude Code / Codex 实操（Claude Code & Codex Tips）、零基础 AI 编程入门（AI Coding for Beginners）。
- **三类题配比**（冲刺期到 2027-01-17）：蹭热度 + 赌爆款占七到八成，吃长尾两到三成；一周 5 条约热度 1–2、爆款 2–3、长尾 1。
- 每周候选 6–10 个；选题前对照 [ops/topic-backlog.md](ops/topic-backlog.md) 去重。

## 确认节奏

- 主编每条只确认两次。**确认点 1**（每周）：圈题、看标题缩略图方向、认可本周公开时间表。**确认点 2**（每条）：成片、发布包、Shorts（有的话）在审片工作台一次看完给结论；对发布包、Shorts 的意见写成「发布包：」「Shorts：」开头的标注。
- 另加**定调闸门**（`workflows/02-preview-gate.md`）：分镜后的 30–45 秒小样经主编定调，才做整片。
- 稿件、发布包、每条公开时间不再单独找主编。前 10 条视频每条在确认点 2 通过后才上传。
- **Shorts**：第一阶段不做；第二阶段只给公开后 72 小时表现好的长视频补 1 条。

## 搜索包装与封面

搜索优先：标题、描述、标签、缩略图都从同一个关键词包派生；默认 3 套「标题 × 缩略图」全上 YouTube「测试和比较」。小炸缩略图画法定稿 E 版（粗线、贴纸白边、硬投影），只用米白、近黑、YouTube 红、珊瑚四色，大字 Anton。全部细则（标题 T1–T8、描述模板、标签、缩略图固定项与每期设计卡、上传设置）在 [publish.md](publish.md)。

## 美区账号防错

- 目标频道 **Ray Chui `@raychuiai`**，频道国家美国。同一 Google 账号下还有 **LC** 频道，浏览器默认登录 LC：授权和进 Studio 前先切到 Ray Chui，核对右上角 @ 名。
- 长视频固定北京时间 03:00 公开，私享 + 定时；同一天只公开一条长视频。
- OAuth 应用保持「测试」，令牌 7 天过期，每周一请主编重新授权；凭据只看在不在，不打印。

## 数据栏

**读音表**（第 01 步录制时追加）：

| 写法 | 读法 | 首见 |
|---|---|---|
| LIFT（LIFT Model） | 按单词 lift 读 | 01 |
| Sawe（Sabastian Sawe） | “Sah-way”，两个音节 | 01 |
| Claude Code | Claude 读如 “Clawd” | 01 |
| PRODUCT.md、AGENTS.md | “product dot M D”“agents dot M D”；屏显照原写法 | 02 |
| CLAUDE.md、.claude | “Clawd dot M D”“dot Clawd”；屏显照原写法 | 07 |
| PreToolUse、PostToolUse、SessionStart | 拆成三个词读：pre tool use、post tool use、session start；屏显照原写法 | 07 |
| env（单独出现） | 逐字母 E-N-V；“dot env” 照常读 | 07 |
| GPT-6.3 Astra、GPT-6.2 Astra | GPT six point three Astra、GPT six point two Astra，字幕还原连字符版本 | 10 |
| Claude Fable 5.2 | Clawd Fable five point two，Claude 沿用第 01 期读法 | 10 |
| API、LVBench、Edu | A P I、L V Bench、E D U；字幕合回标准写法 | 10 |
| OpenAI、ChatGPT | Open AI、Chat GPT；所有格同样连写 | 10 |
| Terminal-Bench、Opus 5.5、Linea GT | Terminal Bench、Opus five point five、Linea G T | 11 |
| Codex、Sutro Baths、Mossmere、Persistent Mode | 直接按英文拼写合成。Mossmere 无提示转写也会写成 Mosmer，字幕用原名 | 11 |
| Grok Bot、Alex Hormozi、Naval Ravikant、Evian、dr eggbot v2、$100M Offers | Grok Bot、Alex Hormozi、Naval Ravikant、Evian 直接按英文拼写合成；dr eggbot v2 口播写作 Doctor Eggbot version two、$100M Offers 口播写作 A Hundred Million Dollar Offers，字幕按口播拼写映射表还原 | 12 |

**实测语速**（第 01 步交付整轨时追加）：01-page-three 1,849 词 / 10:06 ≈ 183 词/分（含 3 处 1 秒留白）；02-impeccable 2,441 词 / 14:22 ≈ 170 词/分（不含留白约 175，段间停顿偏多）；07-hooks 1,878 词 / 10:41 ≈ 176 词/分（含 2 处读图留白，段内口播中位数约 186.5）；10-gpt-6-3-astra 1,810 词 / 10:14.171 ≈ 176.8 词/分（含 4 处约 1 秒读图，未计片尾）。含固定片尾实测 10:27.806，比预估 10:21 长 6.8 秒，在本期 9:45–10:45 和频道 9–15 分钟区间内。

11-astra-6-3-codex 正文 1,819 词 / 10:17.573 ≈ 176.7 词/分（含 4 处读图留白），加固定片尾 10:31.208。

12-grok-bot-advisors 正文 2,177 词 / 12:16.761 ≈ 177.3 词/分（含 4 处约 1 秒读图留白），加固定片尾约 12:30.4，比预估 12:26 长 4.4 秒，稳落频道 9–15 分钟区间内。

**认可样稿**（收库时追加，供写稿校准语气）：[认可样稿/01-page-three.txt](认可样稿/01-page-three.txt)（第一期 v8，1,849 词）。

## 三层归属与入库

- **工具层**（`tools/`、各库引擎）频道无关；**流程层**（`workflows/`）频道无关，频道信息只从本档案读；**频道层**（`channels/raychui/`：本档案、底座、动作库、部件库、音效库、检查工具、结束语）长期积累；**本期层**（期目录和大文件库 `episodes/<期名>/`）用完即弃。
- **入库三标准**（收库时逐件判）：出现在主编验收通过的成片里；不含本期专属内容，换一期只改输入；目录里有预览和用法说明。
- **本期结束只留三样**：成片；重现所需的输入（布局与路线、`source/`、`edits.jsonl`、最终整轨、逐词时间表、本期部件素材）；来源素材。其余是中间件，收库删除，期目录 `media.sha256` 只登记留下的大文件。

## 存储与目录

- **进 Git**：规则、代码、清单、生成脚本、每期文字产物。**不进 Git**：大文件，放频道大文件库 `RAYCHUI_MEDIA_ROOT`（本机 `/Volumes/MySSD/10-Projects/apps/YT-studio/YT-studio/samples/raychui/channel-media`）。子目录：`zig/` 动作库产物、`paper/` 贴图、`stage/` 字体和字幕胶带、`reference/` v11 素材副本、`voice/` 参考录音、`outro/` 结束语、`sfx/` 音效、`brand/` 头像、`episodes/<期名>/` 本期大文件。
- **清单** `media.sha256`：`shasum -a 256` 格式，路径相对 `RAYCHUI_MEDIA_ROOT`；核对 `cd "$RAYCHUI_MEDIA_ROOT" && shasum -a 256 -c <清单绝对路径>`。读大文件的工具先核对，不符就停。
- **期目录** `channels/raychui/episodes/<两位期号-英文短名>/`（小写短横，不含人名）；原片和逐字稿放 `sources/<来源名>/`，不进 Git。
- **一次性产物**（对照渲染、报告、截帧、`compare.html`）放 `RAYCHUI_TMP`（默认 `/Volumes/MySSD/80-Runtime/tmp`），不进仓库、不进大文件库。

## 谁改规则

- 本档案的规则只由主编改，依据是审片工作台的验收意见或主编确认的规格；Agent 照写。
- 制作中觉得规则该改：照现行规则做，记进期目录《规则修改建议.md》，收库时集中交主编。
- 工具或积木的优化需求记进 [ops/tool-improvement-queue.md](ops/tool-improvement-queue.md)，另开工程任务。
