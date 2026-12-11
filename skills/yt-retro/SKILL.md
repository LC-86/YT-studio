---
name: yt-retro
description: YT-studio 上线数据复盘操作卡。长视频公开后 48 小时、7 天、28 天拉 Analytics、回写复盘台账、提炼优化需求时用。
---

# yt-retro：上线数据复盘

服务 `workflows/04-publish-retro.md` 第 6 节。台账：`channels/raychui/ops/analytics-retro.md`（复盘）、`ops/tool-improvement-queue.md`（优化需求）、`ops/topic-backlog.md`（选题状态）。时间一律北京时间。

## 1. 拉数

- 工具：`tools/youtube-analytics`，命令和授权见它的 README（只读 Analytics，令牌规则同上传：7 天过期，过期请主编重新授权，凭据不打印）。工具还没合进当前分支时，先合主分支。
- 每条视频按节点（公开后 48h / 7d / 28d）取：曝光、观看、平均观看时长与占比、前 30 秒留存、订阅增减、主要流量来源、搜索词前 3。
- API 不给缩略图点击率（`videoThumbnailImpressions*` 返回不支持）：CTR 和「测试和比较」胜出套用 Cua Driver 在 Studio 只读看，先核对右上角是 `@raychuiai`。
- Shorts 数据把 `creatorContentType` 当维度用，不当过滤条件（过滤会被拒）。
- 原始导出放 `RAYCHUI_TMP/retro-<期名>-<节点>/`，不进仓库。

## 2. 回写复盘台账

在 `analytics-retro.md` 对应期名和节点那一行填数，再写一句归因结论，格式「现象 → 推断原因 → 下一步」，事实和推断分开：

- CTR 低于频道中位 → 缩略图或标题；对照胜出套看哪种骨架或句式赢。
- 前 30 秒留存低 → 钩子和首帧；回看开场。
- 30–40% 处掉得比平时多 → 片中订阅句；连续两期如此就按 profile 停用。
- 搜索流量的词和关键词包不一致 → 下期关键词包和标题改向。
- 平均观看占比低于频道中位且某段集中掉 → 写出掉的时刻和那段讲什么。

## 3. 提炼优化需求

- 能落到流程、工具、视觉积木的：在 `tool-improvement-queue.md` 加一行，来源写「<期名> <节点>复盘」。
- 落到频道规则的（标题句式、缩略图骨架、订阅句、片长）：写进期目录《规则修改建议.md》，收库时交主编；不直接改 profile。
- 选题信号（哪类题、哪个栏目表现好）：写进 `topic-backlog.md` 备注，供下周第 00 步排序参考。
- 28d 节点做完，把该题在 `topic-backlog.md` 标「已做」附链接。

## 4. 交付

提交台账改动（只含 `ops/` 和《规则修改建议.md》），给主编一句话：本期 28d 关键数和一条最值得改的结论。
