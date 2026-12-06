# 音效库

频道的音效：纸张拍落、翻页、纸面滑过、按键、pop、铃铛、风声。第一期（#13）按《频道档案》「频道声音」的音效原则选定，#14 收库时设库。新一期按[音效目录](CATALOG.md)选用，在路线数据的 `sfx` 里写文件和时刻，不改代码。

## 在路线数据里引用音效

```json
{"src": "sfx/kenney/card-place-3.wav", "at": 94.0, "volume": 0.11}
```

- `src` 相对本期素材根。本期素材根取大文件库根（`$RAYCHUI_MEDIA_ROOT`）时，音效库的文件就是 `sfx/kenney/…`、`sfx/made/…`。
- `at` 是开始时刻（秒）。素材最响的那一下（主击）不一定在开头，见目录的“主击”列；要对准画面上的一下，从那一刻减去主击即可。
- `volume` 是线性音量。按频道档案「频道声音」的电平（比人声低 12–18 dB，按 K 加权量），由混音脚本算出后写回路线；第一期的算法见期目录 `channels/raychui/episodes/01-page-three/sound/mix.py`（`WRITE_ROUTE=1`）。
- 渲染时底座先按本库清单 `media.sha256` 核对 `sfx/` 下的全部文件，不符就停下。

v11 的 `whoosh`、`pop`、`pop-hi` 在大文件库 `reference/v11/assets/sfx/`，属于 v11 对照材料，不在本库，照常引用。

## 新一期的用法

1. 按[音效目录](CATALOG.md)和频道档案「频道声音」的原则选音效：只在片头、章节转场、真正的重点、片尾按钮四类时刻出声，同类 2–4 个变体轮换，全片约 2–3 个/分钟。
2. 在 `route.json` 的 `sfx` 里写，校验、渲染同底座。
3. 片尾结束语的按钮和起跳音效已在结束语资产里（`../outro/performance.json`），接结束语时自动带上，不用另写。

## 重新生成

```sh
uv run --quiet --with numpy python -I channels/raychui/sfx/make_sfx.py "$RAYCHUI_MEDIA_ROOT" [<Kenney 解包目录>]
cd "$RAYCHUI_MEDIA_ROOT" && shasum -a 256 -c /绝对路径/channels/raychui/sfx/media.sha256
```

- 给了 Kenney 解包目录，就重出 `sfx/kenney/` 的 14 个。解包目录里要有 `interface-sounds/`、`impact-sounds/`、`rpg-audio/`、`ui-audio/`、`casino-audio/` 五个包，从 kenney.nl 免登录、免费下载。
- 不给时只重出 `sfx/made/` 的 3 个自制音效。#14 实测，重出结果与库里逐字节相同。
- 脚本最后改写本目录的 `media.sha256`。

处理：Kenney 原文件做 60 Hz 高通、9 kHz 低通（和人声处理链“高频偏柔”一致），去首尾静音，峰值归一到 −1 dBFS，存为 48 kHz 双声道 16 位 wav。响度不在这里定，混音时按人声算。

## 加新音效

入库标准同动作和部件（频道章程「入库标准」）：出现在主编验收通过的成片里；不含本期专属内容；目录里有用法说明。音效的预览就是文件本身，在目录里写清类型、时长、主击和来源许可。

1. 生成方法写进 `make_sfx.py`：外部素材只用可商用、不要求署名的许可，把来源记进目录；自制的写清合成参数，固定随机种子。
2. 跑脚本，改写清单。
3. 在 [CATALOG.md](CATALOG.md) 加一行。

## 目录

| 文件 | 内容 |
|---|---|
| [CATALOG.md](CATALOG.md) | 音效目录：每个音效的类型、时长、主击、第一期用法、来源和许可 |
| `make_sfx.py` | 生成脚本 |
| `media.sha256` | 大文件库 `sfx/` 的清单，17 个文件 |
