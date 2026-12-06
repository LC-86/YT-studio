# 音效目录

大文件库 `sfx/` 下的 17 个音效，都出现在第一期成片 v8（[认可样例](../认可样例.md)第 2 号）里。预览就是文件本身：`$RAYCHUI_MEDIA_ROOT/sfx/<路径>`，直接播放。

- **时长**：秒。
- **主击**：文件开头到最响那一下的时间（毫秒）。对时用。
- **类型**：按频道档案「频道声音」的事件类型分。电平也按那里的规定，比人声低多少 dB 由类型定。
- **第一期**：在 v8 里用了几次、用在哪。

## 纸面（Kenney，CC0）

| 文件 | 类型 | 时长 | 主击 | 听起来 | 第一期 |
|---|---|---:|---:|---|---|
| `kenney/book-place-2.wav` | 片头 | 0.26 | 82 | 书本放下，比纸厚一点 | 1 次：第一件东西贴上纸（开场第一下） |
| `kenney/card-place-3.wav` | 重点 | 0.76 | 345 | 纸张拍落，较重 | 4 次：一章里最关键的那张卡出现 |
| `kenney/book-place-1.wav` | 重点 | 0.21 | 67 | 纸张拍落，短 | 3 次 |
| `kenney/card-place-4.wav` | 重点 | 0.60 | 336 | 纸张拍落，中 | 3 次 |
| `kenney/card-place-2.wav` | 重点 | 0.31 | 191 | 纸张拍落，轻 | 3 次 |
| `kenney/book-flip-1.wav` | 章节转场 | 0.63 | 518 | 翻页 | 3 次：镜头走到新一章 |
| `kenney/card-shove-1.wav` | 章节转场 | 0.77 | 120 | 纸面滑过 | 2 次 |

重点的四种轮换顺序：`card-place-3` → `book-place-1` → `card-place-4` → `card-place-2`。

章节转场的轮换顺序：v11 的 `whoosh` → `book-flip-1` → `card-shove-1`。

## 片尾结束语（Kenney，CC0）

这些已写进结束语资产（`../outro/performance.json`），接结束语时自动带上。

| 文件 | 类型 | 时长 | 主击 | 听起来 | 第一期 |
|---|---|---:|---:|---|---|
| `kenney/maximize-2.wav` | 起跳蓄力 | 0.26 | 244 | 短促上扬的“嗖” | 1 次：小炸起跳（10:23.33） |
| `kenney/soft-thud-1.wav` | 落地 | 0.17 | 8 | 软的落地声 | 1 次：小炸落到镜头前 |
| `kenney/ui-click-3.wav` | 按钮 | 0.07 | 25 | 轻按键 | 1 次：Like |
| `kenney/ui-click-5.wav` | 按钮 | 0.03 | 9 | 轻按键 | 1 次：Share |
| `kenney/ui-click-4.wav` | 按钮 | 0.04 | 9 | 轻按键 | 1 次：Save |
| `kenney/drop-3.wav` | 按钮 pop | 0.10 | 0 | 短 pop | 1 次：Share 按下后 40 毫秒 |
| `kenney/ui-click-2.wav` | 订阅 | 0.05 | 18 | 更实的按键 | 1 次：Subscribe |

按钮这一串还用到 v11 的 `pop`、`pop-hi`：Like 后接 `pop`，Save 后接 `pop-hi`，Subscribe 后接 `pop-hi`，再接 `bell-ding`。

## 自制

| 文件 | 类型 | 时长 | 主击 | 听起来 | 第一期 |
|---|---|---:|---:|---|---|
| `made/bell-ding.wav` | 订阅 | 1.60 | 5 | 小铃，长衰减 | 1 次：Subscribe 变红时 |
| `made/whoosh-rev.wav` | 回卷 | 0.41 | 174 | 越来越近的回卷声（v11 whoosh 倒放） | 1 次：“Rewind.” |
| `made/zoom-air.wav` | 拉远铺底 | 2.18 | 690 | 很轻的纸面风声，越来越闷 | 1 次：最后一句说完、镜头拉到全景（10:20.95） |

合成参数见 `make_sfx.py`：

- 铃铛：E6 基频，非谐波泛音 1 : 2.76 : 5.40 : 8.93。
- 风声：带通粉噪声，中心频率 2400 Hz 滑到 600 Hz，随机种子 8。

## 来源和许可

| 来源 | 文件 | 许可 |
|---|---|---|
| Kenney「Casino Audio」「RPG Audio」「UI Audio」「Interface Sounds」「Impact Sounds」（kenney.nl，2026-12-06 下载，免登录、免费） | `kenney/` 下 14 个 | CC0 1.0（公共领域，可商用，不要求署名；包内 License.txt 原文） |
| 自制（`make_sfx.py` 合成） | `made/` 下 3 个 | 频道自有 |

Kenney 包内的原文件名见 `make_sfx.py` 的 `PICK`。
