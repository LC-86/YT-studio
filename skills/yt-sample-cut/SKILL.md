---
name: yt-sample-cut
description: YT-studio 定调小样操作卡。分镜完成后出 5–8 张关键帧和 30–45 秒小样、交主编定调前做观感自审时用。
---

# yt-sample-cut：关键帧与定调小样

服务 `workflows/02-preview-gate.md`。目的：整片开做前，用最小的成本让主编看到本期真实观感。

## 小样数据

- 小样就是整片数据的开头（或开头加一段最密的中段），放期目录 `data/`，用真实整轨、真实素材、真实小炸动作；`03` 在它上面接着做，不另起一套。
- **两段不相邻时插分隔卡**：小样拼了两段不相邻的片段（如开场 A + 中段 B），两段之间插一张 0.8 秒手帐风格分隔卡，写明第二段在整片里的时间戳和站名（如 `Sample Part 2 · 2:56 Triage`），让主编一眼看出这是跳段、不是镜头硬切。
- 截范围用底座 `npm run cut`（从全片数据截出开头，截止落在句中会报错，必要时用 `--speech-end`）；用法见 `channels/raychui/stage/README.md`。截出的数据放 `RAYCHUI_TMP`。
- 先过数据检查：底座校验、`channels/raychui/checks/check rules --data <小样数据>`、`check look --data <小样数据>`。

## 出关键帧（5–8 张）

- 挑：第 0 帧、第一个干货兑现、最密的一屏、一处接缝中间、一处读图停顿、片尾全景（小样没到片尾就用单元级大纲的示意草图代替并注明）。定调前只有小样段有逐拍草图，见 `workflows/02-preview-gate.md` 第 1 节。
- 单帧渲染：`npm run render -- --data <数据> --assets <素材根> --frames <帧>-<帧> --sequence --out <目录>`（不排队）。
- 放 `RAYCHUI_TMP/<期名>-sample/frames/`，文件名写秒数；不进仓库。

## 渲小样

- `npm run render -- --data <小样数据> --assets <素材根> --manifest <期目录>/media.sha256 --out <RAYCHUI_TMP>/<期名>-sample/sample-v<N>.mp4`。超过 30 秒会排队（见 `skills/yt-render/SKILL.md`）。
- 渲完 `ffprobe` 核对 1920×1080、60/1 恒定帧率、H.264+AAC，时长对得上数据。

## 自审清单（全过才交主编）

对照 profile「活基准」成片的同类时刻（观感、层次、手帐质感看第二期样片 v9，结构看第一期 v8），并对照 `channels/raychui/guide/主编红线清单.md`，逐条判「过 / 不过（哪一帧、哪样东西）」：

1. **固定基因**：小炸是动作库原样的潦草涂鸦；手帐纸面质感；全程一个镜头没有硬切；（含片尾时）全景后小炸跳出说结束语。
2. **首帧**：不堆（≤ 4 件）、不空、有结构，主焦点在中间一圈（画面底线 V01）。
3. **钩子**：前 5 秒观众知道本期要回答什么；第一个变化在 1 秒内发生。
4. **一拍一样新东西**：没有两样新东西同时抢眼；口播念出关键词后 0.5 秒内它已读得到。
5. **独立设计**：这一屏的版式和元素是为本期内容设计的，不是时间线加三张卡的 PPT。
6. **读得清**：停住时要读的字在 1080p 下读得清，不被字幕胶带压住。
7. **动得有因**：每次镜头移动都由小炸的动作引出；出场有过程。
8. **声音**：音效疏密和电平符合 profile「频道声音」，没有冷场或干等。
9. **一眼像频道**：和活基准并排看，像同一个频道。

10. **主编红线**：《主编红线清单》R1–R16 一条都没踩。

再跑 `check look --data <小样数据> --pacing --video <小样.mp4>`（有编译型 `storyboard.json` 时加 `storyboard verify` 小样范围），退出码 0。全过后交异模型审片 Agent（`orca orchestration worker-start --agent codex`），做法见 `channels/raychui/guide/异模型审片.md`；它判「需返修」就先改。

## 交主编

用 `skills/yt-review-desk/SKILL.md` 登记小样（`--ticket` 取期目录 README 的「审片票号」），登记说明里附关键帧目录和异模型审片证据目录。主编定调通过后，小样 mp4 和关键帧留在 `RAYCHUI_TMP` 直到整片通过，再删。
