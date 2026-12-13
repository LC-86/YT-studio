# RayChui 发布包与上传规范

`workflows/04-publish-retro.md` 从这里取频道的发布约定。频道总设定见 [profile.md](profile.md)；规则只由主编改。

## 交付形态：三套进「测试和比较」

- 默认 3 套：缩略图 A 配标题 1、B 配 2、C 配 3，按推荐排序，第 1 套是上传时的默认标题和缩略图。确认点 2 通过后三套全上；主编可删减、调序、改配对。
- 三套要真的不一样：同一个主关键词，A 输赢或数字、B 人物或工具名、C 反差；各带不同次关键词或长尾词；三张缩略图的点子、骨架、小炸动作、标志物都不同。

## 关键词包

- 主关键词 1 个（观众原样敲进搜索框的话），次关键词 2–4 个，长尾 5–10 个。
- 只用免费、不登录的方法：YouTube 联想词、搜索结果前 10 的标题和标签、本期工具名和人名；被人机验证挡住就记原因，不绕过。工具 `tools/youtube-research`。
- 挑选标准：有人搜，且前排视频不强（老视频、小频道）。选题时查过的证据在第 00 步候选目录，发布时复用并细化。

## 标题

句式按题的类型，每类两个：

- 蹭热度：H1 `<点名词> is/just <一个判断>`；H2 `<点名词> <做成了什么> <数字>`（第三人称，模型当主语）。
- 吃长尾：L1 `<搜索词> Explained in <N> Minutes (<给谁>)` 或 `<搜索词>, Clearly Explained`；L2 `How to <搜索词> in <N> Steps (<一个承诺>)`。
- 赌爆款：B1 `<数字> AIs <做了什么> <处境>`；B2 `Which AI …?`、`Can <A> beat <B>?`、`<A> vs <B>: <悬念>`。

A 套优先 H2、L2、B2 的 Which AI；B 套优先 H1、L1、B2 的 A vs B；C 套写反差。已发视频的标题不追改。

| # | 硬规则 | 怎么查 |
|---|---|---|
| T1 | 全长 ≤ 55 字符（含空格） | 脚本数 |
| T2 | 主关键词在前 40 字符内；点名词前最多 2 个词 | 数位置 |
| T3 | 带一个来自原片的具体数字（版本号、年份不算）；三套至少两套有，A 套必须有 | 去掉版本号年份后还有数字 |
| T4 | 情绪词最多 1 个，全大写最多 1 个词（AI、GPT 不算），且稿件里有撑得住的段落 | 写出对应段落 |
| T5 | 不写第一人称实测（I tested / I gave / I let / I made）和 Tested、Hands-On、Full Test | 搜词 |
| T6 | 不用「: Stop… / : Why Your…」纠正式副标题；不用无所指的 this/that；用动词短语，不自造名词 | 搜写法 |
| T7 | 核心说法在前 15 秒的口播或画面出现 | 写出对应那句 |
| T8 | 不放 `#` `<` `>`；不出现源视频创作者名、原片标题、原片频道名 | 搜禁用名单 |

## 描述

顺序：开头两行（约 150 字符，含主关键词和 1 个次关键词）→ 要点 3–5 条（各带一个次关键词或长尾词）→ 转化部分 → 关键词化的章节 → 出处与说明（哪些是示意、哪些是转述）→ 订阅引导固定段落 → 最末一行话题标签。关键词写在通顺句子里，不堆词串。5000 字符内，不含 `<` `>`。

转化部分模板：

```
Watch next
• {第 1 条：和片尾画面推荐视频相同，一句钩子}: https://youtu.be/{视频 ID}
• {第 2 条：另一条相关视频，优先选表现好的}: https://youtu.be/{视频 ID}
• More breakdowns like this in the "{本期所在播放列表}" playlist: https://www.youtube.com/playlist?list={列表 ID}

New here? Subscribe for one AI coding tool explained in plain English every week: https://www.youtube.com/channel/UCcOq1sHODAc4UTiGGc8_5hw?sub_confirmation=1
```

订阅引导固定段落：`If you enjoyed this video, please like, share, save, and subscribe. If there's something you'd like me to cover, leave it in the comments.`

话题标签：最末一行 3–5 个（上限 5，YouTube 超 15 个全部忽略），写法是关键词去空格；前 3 个依次是主关键词、本期工具或人名、大类话题。

## 标签、字幕、章节

- **标签**：主、次、长尾关键词加常见拼错；按 YouTube 算法总长 ≤ 500 字符（逗号算字符，含空格的标签两边引号也算）。
- **字幕**：上传英文 SRT（`tools/words-to-srt` 从逐词时间表导出），成片已烧录字幕，SRT 默认不显示。
- **章节**：从 `0:00` 起，至少 3 章，递增，每章 ≥ 10 秒；片尾全景和结束语并进最后一章；章名 ≤ 40 字符，写观众关心的问题或结论。

## 缩略图

细则、构图骨架、设计卡、生图提示词模板在 [thumbnail/](thumbnail/README.md)；叠字工具 `tools/thumbnail/compose.py`。

**固定项（品牌）**：

| 项 | 规定 |
|---|---|
| 画布 | 1280×720，米白纸底，极淡方格撕边纸加淡黄胶带可用 |
| 颜色 | 只用米白、近黑 `#141414`、YouTube 红 `#FF0000`、珊瑚色；官方标志保留原色 |
| 大字 | Anton，近黑，全大写，3–5 个英文词，字高 ≥ 120 px（K2 和顶行骨架先按 110 px） |
| 高亮框 | 每张一个：YouTube 红底白字，黑描边 9 px，硬投影偏移 13 px，圆角 14，旋转 2°，45° 斜线底纹（线距 14、线宽 3、`#B00000`）；框里只放数字或反差词 |
| 小炸 | 潦草讽刺自画像式涂鸦，只在这个风格上精修。必保：乱线团卷发加头顶锯齿、圆框眼镜加豆豆眼、咧嘴露两颗大门牙（所有表情都露）、珊瑚衣领衬衫三颗白扣 |
| 画法 | E 版：参照 `thumbnail/zig-bold-base.png`，定稿 `thumbnail/zig-bold-final.png`；头发填实心黑，衬衫饱和平涂，无蜡笔颗粒；小炸和每个手绘物件外圈 14–18 px 白边加黑色硬投影 |
| 红色衬底 | 每张一块 YouTube 红手绘色块垫在主角身后，和红框之间留米白间隔 |
| 出图 | 生图只画无字底图，照 `thumbnail/生图提示词模板.md`，只附 `zig-bold-base.png`；大字、框、标签、官方标志一律由叠字工具叠 |

**新品和工具热点期**：让观众第一眼看到核心品牌标志和型号大字。围绕两者构图，旧底图撑不起主角时整张重绘。

**每期设计**：每套先写设计卡 7 项（钩子、骨架、小炸动作表情、标志物、关键词位置、红块和纸面、168 px 自检三样），再填提示词。骨架六选一：K1 举牌、K2 大物件、K3 对比、K4 一排、K5 动作戏、K6 围绕；同一期 3 套至少 2 种骨架，相邻两期第 1 套不用同骨架加同动作。标志物 1–2 个：官方标志（只放片里讲到的产品，白色小牌上，高 ≥ 90 px，每张 ≤ 2 个，K6 ≤ 5 个）、手绘实物比喻、手绘界面卡（不放真实截图）。K1 字符预算：第 1 行 ≤ 11 字符，第 2 行连框 ≤ 7 字符；以叠字工具为准。表情常用震惊、怀疑、坏笑、焦虑、得意，定义见 thumbnail README。

**检查**：168×94 在浅色、深色背景下框内字可读、三样认得出；右下时长标签只盖到衣服、纸、白边或红块；放进真实搜索结果截图里跳得出来。

## 预览页头像

正式头像 C 黑底坏笑：大文件库 `brand/avatar.png`（登记在 `brand/media.sha256`）。预览页缩到 96×96 内嵌，圆形显示。

## 上传设置

| 项 | 取值 |
|---|---|
| 默认标题和缩略图 | 第 1 套；另两套在 Studio「测试和比较」加 |
| 播放列表 | 每条默认 1 个、最多 2 个，按栏目选（profile「栏目与配比」）；判断不了看标题主角：人→Workflows，工具→Tips，概念→Beginners。Shorts 不放 |
| 分类 / 语言 | 科学和技术；视频、标题、描述语言英语 |
| 受众 / 年龄 / 付费宣传 | 不是专为儿童打造；无年龄限制；无付费宣传 |
| 许可 / 评论 | 标准 YouTube 许可，允许嵌入；评论开启 |
| AI 合成内容披露 | 否（旁白是本人授权克隆的本人声音、画面是手绘动画）；出现逼真合成人像、他人声音、仿真实事件时改「是」 |
| 置顶评论 | 公开后用频道账号发并置顶：`{一个几个字能答的问题}? Tell me below.` 换行 `Next: {一句钩子} → https://youtu.be/{视频 ID}`（和片尾推荐视频相同） |
| 片尾画面元素 | 2 个叠在结束语上：推荐视频左上（左 40、上 24 px），倒数 8.0 秒起；订阅头像圆标右下小炸脚边（约 (1586, 610)），倒数 8.5 秒起；不盖小炸、按钮、字幕 |
| 可见性 | 私享 + 定时公开，北京时间 03:00，同日只一条长视频 |

**清单 `settings`**（`tools/youtube-upload`，顺序照表）：`categoryId "28"`、`defaultLanguage "en"`、`defaultAudioLanguage "en"`、`license "youtube"`、`embeddable true`、`selfDeclaredMadeForKids false`、`containsSyntheticMedia false`、`hasPaidProductPlacement false`、`notifySubscribers true`。

**API 做不了、用 Cua Driver 在 Studio 补**：「测试和比较」（中文界面「A/B 测试」）、Shorts「相关视频」、片尾画面元素、置顶。年龄限制和评论在 Studio 核对。

**账号与凭据**：目标频道和防错见 profile「美区账号防错」。Google Cloud 项目 YT Studio Upload（`yt-studio-upload-517013`），YouTube Data API v3，OAuth「外部 + 测试」，桌面客户端，未绑卡。凭据目录 `/Volumes/MySSD/80-Runtime/secrets/youtube/`，不进 Git。
