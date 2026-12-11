# 竞品标题与开场切入调研（2026-12-10）

给第 2、7 期封面标题优化和第 5 期开头改写用。只看英文区 AI 编程实操（Claude Code / Codex）同类视频。

## 怎么查的、哪些没查到

- 工具：`tools/youtube-research/research.mjs search … --top 10 --no-tags` 和 `suggest`，美国英文结果页，无头、不登录。4 个词各取前 10 条：`Claude Code hooks`、`Claude Code workflow`、`Codex vs Claude Code`、`AI coding agent workflow`。原始 JSON 和结果页截图在 `RAYCHUI_TMP/yt-research-hooks-20261210/`（不进仓库）。
- **前 30 秒原话没取到**：用 `yt-dlp` 拉公开字幕被 YouTube 要求「登录确认不是机器人」，按工具 README 不绕过。下面的「开场切入」是从**标题 + 缩略图大字 + 描述第一句 + 第一章名**推断的（这几样基本就是开场第一句的压缩版），不是逐字稿。要逐字稿得由主编在已登录的浏览器里手动看。
- 播放数是结果页显示值（取数时间 2026-12-11 06:40 UTC，即北京时间 12-11 14:40）。

## 前排强片（播放高、和我们栏目最近）

| 播放 · 时间 | 标题 | 缩略图大字 | 开场切入（推断） |
|---|---|---|---|
| 1.4M · 3 个月 | I Have Spent 1000+ Hours With Claude Code. This Is What I Learned | broken. | 资历 + 踩坑：「用了上千小时，先说哪里是坏的」 |
| 942K · 2 周 | How to Actually Code with AI (ft. Matt Pocock) | — | 「Actually」否定常见做法 |
| 689K · 3 个月 | Why I Cancelled My Claude Code Subscription | it's a trap | 第一章「$200 重度用户的坦白」：自曝 + 反转 |
| 550K · 6 个月 | The Explore → Plan → Code → Commit workflow in Claude Code | — | 官方号：直接给流程四步 |
| 519K · 5 个月 | Matt Pocock's Agentic Engineering Workflow (just copy him) | Loops Are Dead | 借名人 + 反常识断言 |
| 425K · 7 个月 | Hooks in Claude Code | — | 官方号：「hooks 让你确定地控制 Claude 的行为」 |
| 213K · 3 个月 | I Made Codex and Claude Code Build the Same App. One Clearly Won. | not even close | 同题对打，结论先卖关子 |
| 212K · 3 个月 | Codex vs Claude - an Honest Comparison | WHICH IS BETTER? | 「Honest」+ 直接问观众站哪边 |
| 148K · 11 天 | The Most Valuable Claude Code Training You'll Ever Watch | Thank Me Later | 第一章「为什么大多数人用不好 Claude Code」 |
| 125K · 1 年 | I'm HOOKED on Claude Code Hooks: Advanced Agentic Coding | CLAUDE HOOKS | 描述首句：hooks 刚救了我的代码库，挡住了一次失控的 `rm -rf` |
| 47K · 1 年 | How Claude Code Hooks Save Me HOURS Daily | THEY FIXED CLAUDE | 省时间结果先行 |
| 43K · 4 天 | I Wasted Months Using Claude Code Wrong. Before I Learned This | Don't Waste Time | 第一句：「你听到的大多数建议已经过时了」 |
| 16K · 8 个月 | 5 Claude Code Hooks That Save Me Hours Every Day | SAVE HOURS 5 HOOKS | 第一章「AI 保姆问题」：先给痛点再 60 秒讲清 hooks |

联想词（`suggest`）：`claude code` 后面最多的是 tutorial / for beginners / skills / vs codex / tips / agents；`codex vs claude code` 后面是 vs cursor / 2026 / pricing / usage limits / for vibe coding。

## 标题结构：五种高频套路

1. **我踩过坑 / 我花了多少**：「I Wasted Months…」「1000+ Hours…」「I Spent $20 and…」。数字 + 第一人称代价，最高播放的一类。
2. **对打出胜负**：「X vs Y: One Clearly Won / Not Even Close / Who Wins?」。结论只给方向不给答案。
3. **否定常识**：「…Wrong」「Actually」「Loops Are Dead」「Why I Cancelled…」。先推翻观众已有做法。
4. **省时间结果**：「Save Me Hours Every Day」「in 7 Minutes」。结果 + 时间单位。
5. **官方 / 名人背书**：官方号用纯功能名（「Hooks in Claude Code」）也能 40 万+；个人号借「Matt Pocock's」「Vercel's CEO」。我们没有这一项，不学。

缩略图大字基本是**2–3 个词的情绪判断**（broken. / it's a trap / not even close / Thank Me Later），不重复标题。

## 开场切入：四种

- **A 代价先行**：第一句给自己的损失或花费（几个月、几百美元、一次差点删库）。
- **B 推翻建议**：「你听到的大多数建议是错的 / 过时的」，然后说今天只讲哪一个。
- **C 痛点场景**：「AI 保姆问题」「复制粘贴当传话筒」：先描述一个观众天天遇到的烦事。
- **D 直接对打**：同一个提示、同一个 app，两边结果并排，先给一个反常的数字（25% vs 100%）。

共同点：**第 1 句就是具体的事或数字**，没有「Hey guys, today we…」。官方号以外，几乎都在 15 秒内说出关键词（hooks / workflow / vs）。

## 对我们三期的直接建议

- **第 7 期（hooks）标题**：用套路 1 或 4，带具体代价或结果，例如「Claude Code Forgot My Rule Again. Hooks Fixed It.」「The One Claude Code Hook That Stops Repeat Mistakes」。缩略图大字 2–3 词（例：「never again」）。避开「Hooks Explained」这种和官方号正面撞的纯功能名。
- **第 2 期（没有 AI 味的设计）标题**：套路 3 否定常识，例如「Why Your AI-Built Site Looks AI-Built (4 Checks)」；缩略图大字「looks AI.」类判断句。
- **第 5 期（部署）开头**：现稿冷开场「做好、发出、打不开」已经是 C 痛点场景，方向对。建议第一句再具体一点，直接给读得到的故障（「It worked on my laptop. My friend's phone says: This site can't be reached.」），关键词 deploy 保持在前 15 秒内。
- 我们的差异化是**手帐动画讲清楚**，不是真人脸 + 夸张大字。标题可以学结构，缩略图保持手帐 + 小炸，大字只学「2–3 词判断」这一条。

以上建议是方向，最终标题和封面仍按 `channels/raychui/publish.md` 走确认点，`research.mjs mock` 换进真实结果页对比后再定。
