# Ray Chui 频道档案

面向第一次听说本题的英语观众。全英文口播、字幕及画内字，不露脸。成片 1920×1080，恒定 60 fps。听一遍就能跟上。正片通常约十分钟，依内容取 9–15 分钟。规则由主编定，制作中有异议先按现行规则做，建议随期提交。

## 四条固定基因

1. 小炸 Zig 是唯一主角。只取动作库的潦草简笔画，不重画、不磨平线条、不滤镜换色。
2. 观众跟他走过一张连续的实验室手帐纸。每期从内容重新设计地形、走位和纸上机关。
3. 一镜到底，视觉上不切、不淡、不转场，分段拼接也要无缝。
4. 正文结尾后拉看全景，小炸跳到前景说固定结束语，复用 outro 原音和按钮动作。

## 活基准

以下路径相对大文件库，校验为 SHA-256。后续只追加主编认可的版本。

- 质感、叠层看 `episodes/02-impeccable/sample-p18-p22/02-impeccable-sample-p18-p22-v9.mp4`，`6c05085ad5c76cb9b30f0ff1f10f6a51fb9e731264357de3c4b80458230d0ce9`。这是中段，不能当开场。
- 结构、节奏、胶带与片尾看 `episodes/01-page-three/full-v8/01-page-three-full-p01-p42-v8.mp4`，`5edaabfe596d43af358ae61e28cd02324e5a6f29b1eaaa1e13bfbc6f6d08a138`。第零帧太空，不照搬。v11 仅留工程回归。
- 多人辩论与同图换例看 `episodes/12-grok-bot-advisors/film/12-grok-bot-advisors-full-v3.mp4`，`f2b67dc6f68320c2bb9cff5be8f4c15780e10215e3183bd393b4ae2c2e9e8e74`。正文 2,177 词，12:16.761，约 177 词/分。专名与数字见[本期口播拼写映射表](episodes/12-grok-bot-advisors/口播拼写映射表.md)。

## 产能与归属

02 和 03 合计 WIP=1，另允许一期写稿配音。先推到主编结论，满位不再开新期。新做法须经一部真实长片终审认可才推广，小样通过只管本期。

原定至 2027-01-07 的工具和底座冻结已作废。制作改进按[需求池](ops/tool-improvement-queue.md)和[生产流程](../../workflows/production.md)验收。入库须同时满足三点：已出现在验收通过的成片，换期只换输入，有预览和用法。

## 来源

操作、实验、结果用第三人称讲清谁做了什么，保留适用条件。示意标 Illustration，不拿原片帧冒充演示。X 原帖、新闻与榜单优先裁净隐私的真实页面，附出处和红笔批注。终端用写实 macOS。核心品牌从 [stickers.py](brand/stickers.py) 取。源视频创作者、频道、片名和链接只留内部，研究者和原始文章正常署名。画内字与声音另靠人核对。

## 声音

本人授权的 `voice/reference.mp3` 配同名文本，Qwen3-TTS 12Hz 1.7B Base，MLX bf16。保留本人音高。用追问引路，问完留半拍，同一答案连讲。用 `voice/kit/` 处理，数字与专名按口播展开，含停顿正文及分段 175–190 WPM。母带 −14 LUFS，真峰值不超 −1.2 dBTP。全片无配乐。重音让章节或按钮落地，轻声跟随笔尖和纸张。

首个干货兑现后在两段间轮用一句，约 30–40%，避开第一分钟和后半片。角落贴小订阅贴纸，该处异常掉留存则下期停。

- S1 If this is saving you time, subscribe. I break down one AI tool like this every week.
- S2 Most people watching this aren't subscribed yet. If you want the next breakdown, it's one click.
- S3 That's the setup, and the good part is next. If you like breakdowns like this, subscribe.

## 栏目与账号

每期归拆解大佬工作流、Claude Code / Codex 实操、零基础 AI 编程入门之一。冲刺到 2027-01-17，热度与爆款合计七八成，余下做长尾。Shorts 第一阶段暂停。

美国频道 Ray Chui `@raychuiai`。同账号默认可能是 LC，授权与 Studio 操作前核对右上角，凭据不打印，绝不上传到 LC。上传后在 Studio 手动设置 A/B、下一条推荐和置顶评论。公开档北京时间 23:00，每天最多一条长片。排期不代替外发授权。

[飞轮](../../tools/flywheel/README.md)从第 17 期开始；第 14、15、16 期隔离，只读占档。音画硬检、不同模型族带声双审、授权预检缺一不可。L3 默认纯私享，回读后在本期事项抽查，Leo 明确批准同封印、同视频并授权准确北京时间才排期；L4 仅 Leo 显式开启才跳过抽查，仍须先私享并回读。`stats --promotion` 只建议，不放权。公开前可 `flywheel kill <slug> --by leo --confirm <videoId>`，以撤排回读为准，已公开的交 Studio 人工处理。

## 读音与语速数据

LIFT 读 lift，Sawe 读 Sah-way，Claude 读 Clawd，.md 读 dot M D，PreToolUse 等拆词。env 单独读 E N V。GPT-6.3 读 GPT six point three，其他版本同理。API、Edu 拼读，LVBench 读 L V Bench，OpenAI 与 ChatGPT 拆开读。Codex、Mossmere 保持拼写。字幕还原标准名。

实测正文 WPM（含停顿）依次为 01 期 183，02 期 170，07 期 176，10 期 176.8，11 期 176.7。整轨交付时追加。语气参考[第一期稿](认可样稿/01-page-three.txt)。

## 术语

- 单元是一条能复述的结论。
- 站点是画布上的讲述区域。
- 节拍是口播带出的一次变化。
- 锚点把变化绑到具体词。
- 胶带指烧录字幕的纸条。
- 留白给观众读图。
- 接缝是两单元交接的一段动作。
- 定调小样用来决定全片方向。
- 风险时段须单独看片。
- 标注是主编指出的一处问题。
- 回应逐条说明处理结果。
- 收库是整理本期复现材料。
- 入库是把通用件交给下一期。
