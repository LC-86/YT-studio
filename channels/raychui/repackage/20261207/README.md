# 历史长视频改版（2026-12-07 这一批）

给 `@raychuiai` 第一期之前的 17 条历史长视频重做标题、描述、标签和缩略图。Shorts 和第一期不动。

## 这里有什么

| 路径 | 是什么 |
|---|---|
| `config.json` | 目标频道、排除名单、时长下限、禁用名、不再出现的词（`forbiddenWords`，现为 Patreon：主编 2026-12-07 定，描述里一律去掉） |
| `snapshot.json` | 17 条的旧值存档。旧值写出后不再改，是回滚的依据 |
| `old-thumbs/` | 旧缩略图存档（YouTube 上 1280×720 的副本） |
| `videos/<视频ID>/` | 每条的新材料：`package.json`（机器读，3 套标题和缩略图，第 1 套是默认）和 `改版说明.md`；按封面新规范设计的 15 条另有 `生图交接.md`（三套的生图提示词和叠字命令） |
| `封面设计总表.html` | 15 条 × 3 套封面设计一览（大字、骨架、小炸动作、标志物、一句画面），卡 14 写，本机直接打开 |
| `media.sha256` | 新缩略图清单（相对大文件库） |
| `compare.html` | 旧／新对比页，`page` 命令生成，只在本机能打开 |
| `applied.json` | 上线和回滚记录 |
| [上线记录.md](上线记录.md) | 两条试点的 Studio 操作、线上回读证据和回滚预演 |

后四项由后续步骤写入。

## 命令（在仓库根目录跑）

```bash
B=channels/raychui/repackage/20261207
python3 tools/youtube-upload/repackage.py snapshot $B            # 只读接口；已有存档时不改旧值
python3 tools/youtube-upload/repackage.py check $B [--only=ID,…] [--final]
python3 tools/youtube-upload/repackage.py page $B [--only=ID,…]
python3 tools/youtube-upload/repackage.py apply $B [--only=ID,…] [--dry-run]     # 写线上
python3 tools/youtube-upload/repackage.py verify $B [--only=ID,…]
python3 tools/youtube-upload/repackage.py rollback $B [--only=ID,…] [--dry-run]  # 写线上
```

说明见 [tools/youtube-upload/README.md](../../../../tools/youtube-upload/README.md)。

## 大文件在哪

频道大文件库的 `repackage/20261207/`（`RAYCHUI_MEDIA_ROOT`，不设时是主目录的 `samples/raychui/channel-media`）：
`<视频ID>/thumb-a.png`、`thumb-b.png`、`thumb-c.png` 是三套的成品；`work/<视频ID>/` 放调研结果、无字底图、叠字输出和搜索页模拟截图。
