# Shorts（01-page-three）

第 12 步，任务设置：首次做。2026-12-06 按 `prompts/12-Shorts竖版.md` 做，也是这份 Prompt 的首次试跑。本步不登录 YouTube、不上传、不付费、不对外发布。

- **预览页**：`/Volumes/MySSD/10-Projects/apps/YT-studio/worktrees/scoter/channels/raychui/episodes/01-page-three/shorts/preview.html`
- **成品**：大文件库 `/Volumes/MySSD/10-Projects/apps/YT-studio/YT-studio/samples/raychui/channel-media/episodes/01-page-three/shorts/` 下的 `s1-boss-asks-why.mp4`、`s2-expert-would-check.mp4`、`s3-ask-for-200ms.mp4`，各带一份 `.report.json`；清单在本目录 `media.sha256`
- **设计文件**：本目录 `s1-boss-asks-why.json`、`s2-expert-would-check.json`、`s3-ask-for-200ms.json`
- **状态**：2026-12-06 主编验收没通过：整屏 9:16 取景太简陋，要改成竖屏分区（上区标题和重点 / 中间 4:3 画面 / 下区字幕）。分区版式第一轮 A/B/C 主编没挑，方向定为 C；第二轮出了 C1（上区近黑底，推荐）和 C2（上区红色块），见本目录 `版式方案.md` 和对比页 `layout-compare.html`。第三轮协调人定 C1（加黑底栏），第 1 条已按分区版式重渲（成品同名覆盖，自查拼图 `s1-boss-asks-why.check.png`），见 `版式方案.md`「第三轮」；主编在手机上看过后，画面区改成左右贴边并再次重渲，见「第四轮」；第 2、3 条和 Prompt 12、频道档案「Shorts」一节等看过 s1 再做。下面记的是第一版的做法。

## 0. 开工核对

- 认可样例第 2 号登记的成片 v8：`episodes/01-page-three/full-v8/01-page-three-full-p01-p42-v8.mp4`。`shasum -a 256` 结果 `5edaabfe596d43af358ae61e28cd02324e5a6f29b1eaaa1e13bfbc6f6d08a138`，与登记一致；时长 636.935 秒，与路线数据一致。
- 发布包第 8 节有 3 段 Shorts 候选；主编 2026-12-06 已确认发布包（发布包第 12 节）。
- 大文件库：`RAYCHUI_MEDIA_ROOT=/Volumes/MySSD/10-Projects/apps/YT-studio/YT-studio/samples/raychui/channel-media`，命令里显式设上。
- 临时文件放 `/Volumes/MySSD/80-Runtime/tmp/`，用完已删。

## 1. 选段

三段都照发布包第 8 节的起止，没改。时刻取自逐词时间表 `words.json`（句子从 1 数）。

| 条 | 长视频里的起止 | 首句 → 末句 | 正文 | 加片尾引导 | 开头 1–2 秒的钩子 | 段内的答案或反转 |
|---|---|---|---|---|---|---|
| 1 | 0:00.00–0:37.58（第 1–11 句） | “Say you ask AI to fill in last quarter’s template with this quarter’s numbers.” → “Now the team has an explanation it can check against the numbers.” | 37.58 秒 | 40.18 秒 | 钩子卡 “YOUR BOSS ASKS: / WHY DID THIS NUMBER DROP?” 第 0 帧就在画面里，配第一句“让 AI 填季报” | 让模型从底层记录推出变了什么、可能的原因、能做什么 |
| 2 | 3:23.54–4:00.41（第 55–63 句） | “Say your analytics show a drop in your website’s conversion rate.” → “That’s what Rieseberg means by depth: borrowing the way an expert works.” | 36.87 秒 | 39.47 秒 | 钩子卡 “SALES DROPPED. YOU TELL AI: / “ACT LIKE AN EXPERT.” NOT ENOUGH.” 加第一句“转化率在掉” | 更漂亮的标题查不出追踪码坏了；专科医生会先看检查结果 → 深度＝借专家的做法 |
| 3 | 7:23.45–7:52.10（第 125–130 句） | “Suppose the page takes ten seconds to load and you’d like to get it down to five.” → “You’d still have to try one of those approaches and measure how fast the page loads.” | 28.65 秒 | 31.25 秒 | 钩子卡 “PAGE LOADS IN 10 s. WANT 5 s? / ASK AI FOR 200 ms.” 加第一句“加载十秒想降到五秒” | 要 200 毫秒逼它换一条路，再比较方案、实测 |

三条都不需要前文：第 1 条是片头；第 2 条从 “Say your analytics…” 起，没有承接词；第 3 条从 “Suppose…” 起，避开前一句“回到深度”的承接（发布包第 8 节的理由）。第 2 条末句的 “depth” 是长视频的术语，句子本身解释了它（“borrowing the way an expert works”）。

钩子卡的说法都对回英文稿：第 1 条是第 2 句；第 2 条是第 55–57 句（“SALES DROPPED” 对的是长视频首页站上的 “WHY ARE SALES DOWN?” 和第 56 句 “fewer purchases per hundred visitors”）；第 3 条是第 125–126 句。

## 2. 分屏和改排

三条都由画布工程按竖版重新排、重新渲染（`npm run short -- make`），没有从横版成片裁切或缩小加边。画面 1080×1920；镜头关键帧写在各设计文件的 `camera`，下面的秒数是长视频时间。

### 第 1 条　s1-boss-asks-why

只留站点 page3；没有挪元素，小炸路线不平移。分 7 屏，跟着口播走：

| 屏 | 时间（秒） | 镜头（中心，缩放） | 看什么 |
|---|---|---|---|
| 1 | 0–6.9 | (7280, 1668)，0.72 | 钩子卡在上，整张季报和小炸在下 |
| 2 | 7.6–11.0 | (7500, 1780)，1.25 | 推近数字表：3,910、红圈、−19%，便签 “Why did this drop?” |
| 3 | 11.8–15.0 | (7475, 1730)，1.1 | 两季数字都在，“There isn’t even a column for why.” |
| 4 | 15.9–20.5 | (8330, 1689)，1.35 | “Rewind.” 跟小炸到右边的 Ask AI 框 |
| 5 | 21.6–29.3 | (7760, 1700)，1.15 | 季报和底层记录 |
| 6 | 29.9–34.0 | (7600, 1781)，1.6 | 推近 “WHY? / CHANGE” 卡，小炸在写 |
| 7 | 34.8–36.6 | (7560, 1735)，1.0 | 拉远看整条：季报 → 记录 → 解释 |
| 片尾 | 37.7– | (8675, 1824)，1.15 | 引导卡 |

改过的地方：屏 4、5 的镜头原定 22.0 和 22.9 秒才切，小炸先走出画面（工具提示“小炸不在画面里”），提前到 20.5 和 21.6；片尾那一下原定 37.3/38.1，同样提前到 36.6/37.7。改完没有提醒。

### 第 2 条　s2-expert-would-check

只留站点 home 和 ef；没有挪元素。分 8 屏：

| 屏 | 时间（秒） | 镜头（中心，缩放） | 看什么 |
|---|---|---|---|
| 1 | 203.54–207.3 | (3725, 4591)，0.85 | 钩子卡在上，转化率图和小炸在下 |
| 2 | 207.9–209.6 | (4415, 4828)，1.1 | 首页 “Reconcile your accounts” |
| 3 | 210.3–214.3 | (3637, 4724)，1.3 | 转化率图加提示词卡 “Act as a marketing expert…” |
| 4 | 215.0–218.8 | (4482, 4918)，0.95 | 改好的首页 “Effortless financial harmony” |
| 5 | 219.4–221.6 | (3850, 4740)，1.25 | 追踪码卡（坏掉的代码） |
| 6 | 224.4–230.0 | (5350, 4747)，1.35 | 药片和检查单（头痛、专科医生） |
| 7 | 231.2–237.0 | (5700, 4747)，1.2 | 检查单和小炸的问号 |
| 8 | 237.6–240.5 | (6072, 4747)，1.2 | 看板 “Felix’s depth questions” |
| 片尾 | 241.2– | (6060, 4840)，1.05 | 看板加引导卡 |

### 第 3 条　s3-ask-for-200ms

只留站点 i。长视频里时间尺横跨很宽、三张方案卡在尺子右边很远，竖版一屏装不下，所以挪了元素：

- `moves`：三张方案卡和圈（`I-approach-1/2/3`、`I-approach-ring`）整块左移 316；测速表 `I-load-meter` 右移 369、上移 19，放在三张卡正上方。
- `zig`：开头小炸平移 +1180（离尺子近一些，开场就在画面里）；447 秒起回到原路线（走一小段到尺子左端）；465 秒起左移 316，跟着方案卡，他指圈的手势还对得上。挪完没有倒着走。

分 6 屏：

| 屏 | 时间（秒） | 镜头（中心，缩放） | 看什么 |
|---|---|---|---|
| 1 | 443.45–446.0 | (8200, 4650)，0.92 | 钩子卡、小炸 |
| 2 | 447.6–452.4 | (8415, 4650)，0.92 | 时间尺：CURRENT 10 s、GOAL 5 s |
| 3 | 453.1–456.9 | (8115, 4767)，1.6 | 推近 “STRETCH: 200 ms” |
| 4 | 460.3–464.4 | (8500, 4767)→(8425, 4767)，1.3→1.25 | 小炸指 GOAL 5 s（“a fifth of a second”） |
| 5 | 466.4–472.3 | (9500, 4791)，1.1 | 三张方案卡和测速表 |
| 片尾 | 472.3– | 同上 | 引导卡在方案卡下面 |

改过的地方：一开始尺子压在字幕带上，镜头上移；钩子卡挪到 y 3800，推近时不露出半张卡。

### 截帧检查（Prompt 第 3.5 节）

每条按屏截帧（`npm run short -- stills`，总览图按频道档案的安全区涂红），最后又从三个成品每 3 秒取一帧、取最后一帧再看了一遍：

- 要读的字和小炸的脸都在安全区里；字幕带上面没有压着内容。
- 小炸每屏都在画内（第 1、3 条改过镜头时刻，见上）。工具的“小炸不在画面里”提醒，三条最后一次都是 0 条。
- 小炸的样子和大小没改：动作库原样，显示高 500 画布像素（同长视频）。
- 引导卡在正文最后一个词之后 0.3 秒落下，小炸 `slap` 后 `point`；最后一帧引导卡、箭头都在画面里。
- 已知的小毛病：镜头推近时，钩子卡的下沿有时露在画面顶边（第 1 条约 7–36 秒间几次、第 3 条约 460–465 秒），在顶部 192 像素的平台界面区里；画布镜头本来就会把边上的东西切一半，没有处理。主编觉得碍眼可以去掉（给钩子卡加退场）。

## 3. 字幕

照频道档案「Shorts」：`scale` 2.0（88 像素），胶带下沿离底边 520 像素，每行不超过 18 个字符、每条不超过 2 行。一句话按长度和标点分成几条短胶带，同一句里前后两条直接换。

| 条 | 字幕条数 | 每条最少词数 | 最长一行 | 每条最多行数 |
|---|---|---|---|---|
| 1 | 24 | 1（“Rewind.” 本身就是一句） | 18 个字符 | 2 |
| 2 | 24 | 3 | 18 个字符 | 2 |
| 3 | 18 | 3 | 18 个字符 | 2 |

按 `npm run short -- data` 写出的逐词时间表数的。截帧里每条都在字幕带里，同一句里换条不淡出淡入。

修过的问题见 PR 的问题清单（字幕位置、闪、孤条）。

## 4. 渲染和音轨核对

`ffprobe` 和 `ffmpeg ebur128` 从成品实测（不是抄报告），声音只报客观指标：

| 条 | 时长 | 画面 | 声音 | 综合响度 | 真峰值 | 响度范围 | 段内成片音效 | 片尾引导音效 |
|---|---|---|---|---|---|---|---|---|
| 1 | 40.180 秒 | H.264 1080×1920 60 帧 | AAC 48 kHz 立体声 | −14.0 LUFS | −1.5 dBTP | 2.8 LU | 4 个，最近两个间隔 2.6 秒 | `card-place-2`，37.88 秒，比人声低 16 dB |
| 2 | 39.470 秒 | 同上 | 同上 | −14.0 LUFS | −1.2 dBTP | 1.9 LU | 1 个 | `card-place-4`，240.71 秒，低 16 dB |
| 3 | 31.250 秒 | 同上 | 同上 | −14.0 LUFS | −1.3 dBTP | 2.3 LU | 1 个（447.8 秒 `card-place-2`） | `book-place-1`，472.4 秒，低 16 dB |

- 第 3 条的片尾音效原来也是 `card-place-2`，和段内那个重复，换成 `book-place-1`；三条的片尾音效互不相同。
- 渲染：每条约 25–35 秒（报告里有分项用时）。
- 校验值：见本目录 `media.sha256`（成品 3 个、报告 3 个）。

## 5. 标题、描述、话题标签

字符数用 Python `len` 数；关键词都来自发布包第 3 节的关键词包。描述的结构照频道档案「Shorts」。第二行的长视频标题是发布包确认的第 1 套默认标题。

### 第 1 条

**标题**（48 个字符）

```text
Your Boss Asks Why the Number Dropped. Now What?
```

- 中文：老板问这个数为什么掉了，然后呢？
- 照发布包第 8 节的建议标题，没带关键词：这段的钩子是处境，硬加关键词会冲淡它（发布包的理由）。关键词放在描述第一行。

**描述**（500 个字符）

```text
When your boss asks why a number dropped, here’s how to use AI effectively: have it prepare an explanation, not just fill in the template.
Full video: How to Be More Ambitious With AI: Stop Asking It to Fill In Templates
Based on Felix Rieseberg’s essay “How to be more ambitious: a tutorial for humans with models”: https://felixrieseberg.com/how-to-be-more-ambitious-a-tutorial-for-humans-with-models/ The quarterly report shown is a hypothetical example.
#HowToUseAIEffectively #FelixRieseberg #AI
```

- 中文：老板问一个数为什么掉了时，怎样把 AI 用好：让它准备一份解释，而不只是填模板。／完整视频：（长视频第 1 套标题）。／根据 Felix Rieseberg 的文章《How to be more ambitious: a tutorial for humans with models》（附链接，来自《来源素材.md》）。片中的季报是假设的例子。
- 关键词：长尾 `how to use ai effectively`（第一行）。

**话题标签**：`#HowToUseAIEffectively`（长尾词“怎样有效使用 AI”）、`#FelixRieseberg`（人名）、`#AI`（大类话题）。

### 第 2 条

**标题**（53 个字符）

```text
Ask What an Expert Would Check: How to Use AI at Work
```

- 中文：先问专家会查什么：工作中怎样用 AI
- 从发布包建议标题 “How to Use AI at Work: Ask What an Expert Would Check” 改：钩子放前面（档案「Shorts」），关键词放后面。带长尾词 `how to use ai at work`。

**描述**（506 个字符）

```text
How to use AI effectively at work: before it rewrites your home page, ask what an expert would check first, like whether your tracking code broke.
Full video: How to Be More Ambitious With AI: Stop Asking It to Fill In Templates
Based on Felix Rieseberg’s essay “How to be more ambitious: a tutorial for humans with models”: https://felixrieseberg.com/how-to-be-more-ambitious-a-tutorial-for-humans-with-models/ The website and its analytics are hypothetical examples.
#HowToUseAIAtWork #FelixRieseberg #AI
```

- 中文：工作中怎样用好 AI：在它改写你的首页之前，先问专家会先查什么，比如追踪码是不是坏了。／完整视频：（长视频第 1 套标题）。／根据 Felix Rieseberg 的文章（附链接）。片中的网站和分析数据是假设的例子。
- 关键词：次关键词 `how to use ai effectively at work`（第一行）。

**话题标签**：`#HowToUseAIAtWork`（长尾词“工作中怎样用 AI”）、`#FelixRieseberg`、`#AI`。

### 第 3 条

**标题**（49 个字符）

```text
Want 5 Seconds? Ask for 200 ms: AI Prompting Tips
```

- 中文：想要 5 秒？跟它要 200 毫秒：AI 提示技巧
- 从发布包建议标题 “AI Prompting Tips: Want 5 Seconds? Ask for 200 ms” 改：钩子放前面。带长尾词 `ai prompting tips`。

**描述**（516 个字符）

```text
One of the more useful AI prompting tips: if your page takes 10 seconds to load and you want 5, ask the model for 200 milliseconds, then measure what works.
Full video: How to Be More Ambitious With AI: Stop Asking It to Fill In Templates
Based on Felix Rieseberg’s essay “How to be more ambitious: a tutorial for humans with models”: https://felixrieseberg.com/how-to-be-more-ambitious-a-tutorial-for-humans-with-models/ The 10-second page load is an example, not a measurement.
#AIPromptingTips #FelixRieseberg #AI
```

- 中文：比较好用的一条 AI 提示技巧：页面加载要 10 秒、你想降到 5 秒，就跟模型要 200 毫秒，再实测哪个办法管用。／完整视频：（长视频第 1 套标题）。／根据 Felix Rieseberg 的文章（附链接）。十秒加载是举例，不是实测。
- 关键词：长尾 `ai prompting tips`（第一行）。

**话题标签**：`#AIPromptingTips`（长尾词“AI 提示技巧”）、`#FelixRieseberg`、`#AI`。

**核对**：三条的数字和说法都对回英文稿第 1–11、55–63、125–130 句；链接只用《来源素材.md》里有的那一条；“假设的例子”“举例不是实测”照长视频描述的说明一节。用脚本查了三条的标题和描述：没有源视频创作者的名字、原片 ID 和原片标题里的字（0 处），没有 `<` `>`。

## 6. 上传设置

每条照频道档案「发布包」的「上传设置」逐项填（分类、语言、受众、年龄限制、付费宣传、许可、评论、AI 合成内容披露都和长视频相同），另外照档案「Shorts」：

| 设置项 | 第 1 条 | 第 2 条 | 第 3 条 |
|---|---|---|---|
| 文件 | `s1-boss-asks-why.mp4` | `s2-expert-would-check.mp4` | `s3-ask-for-200ms.mp4` |
| 标题、描述 | 第 5 节第 1 条 | 第 5 节第 2 条 | 第 5 节第 3 条 |
| 相关视频（Related video） | 本期长视频 | 本期长视频 | 本期长视频 |
| 可见性 | 先私享或不公开，手机上看一遍再公开 | 同左 | 同左 |

- 长视频上线后才能选“相关视频”，所以 Shorts 在长视频之后上传。
- 不另传字幕：字幕已烧在画面里。
- 不加 `#Shorts`：YouTube 按竖版、3 分钟以内自动归入 Shorts（推断，未在 Studio 里实测）。

## 7. 预览页自查

用无头浏览器（Playwright 自带的 Chromium headless shell，不弹窗口）打开 `file://…/shorts/preview.html`，截图存在临时目录（用完已删）：

- [x] **控制台**：0 条报错（桌面宽 1280 和手机宽 390 两次）。
- [x] **播放器**：3 个都加载了，`duration` 40.18、39.47、31.25，画面 1080×1920，`video.error` 为空；“三条一起从头播”1.5 秒后 3 个的 `currentTime` 都约 1.4，没有暂停。
- [x] **校验值**：页面加载的 3 个视频，按 `src` 的路径算 SHA-256，都等于本目录 `media.sha256` 登记的。
- [x] **复制按钮**：9 个（每条标题、描述、话题标签）都成功。无头环境里剪贴板接口不一定可用，页面会退回 `document.execCommand('copy')`；没有核对剪贴板里的内容。
- [x] **手机宽 390**：页面不横向滚动。
- [x] **平台界面遮挡**：打开后，红色区域照频道档案的安全区（顶 192、底 480、右 140、左 48，按画面比例换算）；三条最后一帧的引导卡、箭头和小炸都在红区以外。

## 8. 交付前自查

- [x] 成片核对过校验值；所有时刻取自逐词时间表；起止落在句子边界（底座 `short` 命令切在句子中间会报错）。
- [x] 每条正文加片尾引导不超过 60 秒（40.18、39.47、31.25 秒）；开头 1–2 秒有钩子（钩子卡第 0 帧就在画面里，配第一句）；不看前文听得懂；片段内有答案或反转（第 1 节）。
- [x] 竖版画面由画布工程重新排、重新渲染，没有从横版成片裁切或缩小加边。
- [x] 截帧检查（本文第 2 节末）和字幕检查（本文第 3 节）过了：按屏截帧，加成品每 3 秒一帧和最后一帧；字幕按写出的逐词时间表逐条数过。
- [x] 带路角色的样子和大小照频道档案，没有改画法。
- [x] 有片尾引导：引导卡、小炸 `slap` 和 `point`、一个音效（三条各不相同，也不和段内的重复）。
- [x] 成品 1080×1920，有音轨，−14.0 LUFS、真峰值 −1.5/−1.2/−1.3 dBTP；大文件登记了清单 `media.sha256`。
- [x] 标题、描述、话题标签照档案；没有禁用的名字，也没有能指回原片的东西；英文都附了中文释义。
- [x] 预览页无头自查通过。

**给主编的播放说明**：用浏览器打开 `/Volumes/MySSD/10-Projects/apps/YT-studio/worktrees/scoter/channels/raychui/episodes/01-page-three/shorts/preview.html`，三条并排看完，回一句话确认。
