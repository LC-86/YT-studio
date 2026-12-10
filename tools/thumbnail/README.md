# thumbnail：缩略图叠字、自检和对比页

流程层工具，所有频道共用。发布包（`workflows/04-publish-retro.md`）用它在无字底图上按构图骨架叠大字、高亮框、卡片小标签和官方标志。

- 版式（`layouts` K1–K6）、字体、颜色、阈值全部来自频道的模板 JSON，本工具不含任何频道设定。
- RayChui 的模板是 `channels/raychui/thumbnail/template.json`。

依赖 Pillow 13.0.0，写在脚本头部，用 `uv run` 运行时自动装进缓存（`UV_CACHE_DIR`），不用手动装。测试：`uv run --with pillow==13.0.0 python -B -m unittest discover -s tools/thumbnail`（快检和全量都跑）。

## 用法

```bash
# 叠字：出 <名字>.png（1280×720）、<名字>-168.png、<名字>-check.json，并更新同目录的 compare.html
uv run tools/thumbnail/compose.py text \
  --template channels/<频道>/thumbnail/template.json \
  --base <无字底图> \
  [--layout K1] --line1 '5 SECONDS?' [--line2 'TRY [0.2s]'] \
  [--logo <官方标志.png>@<槽位或 x,y[,高]>]… \
  [--label '<文字>@<槽位或 x,y,宽,高>[:选项]']… \
  --out-dir <输出目录> --name a

# 只重写对比页（比如删掉某张图之后）
uv run tools/thumbnail/compose.py compare --template <模板> --out-dir <输出目录>
```

- `--layout`：不传是 K1。两行版式（K1、K2、K5）给 `--line1`、`--line2`，高亮框在第 2 行；一行版式（K3、K4、K6）只给 `--line1`，框可以在行首、行中、行尾。方括号里是框里的字，全图有且只有一个框。
- `--logo`（可重复）：透明底 PNG。带 `@位置` 的放在白色圆角小牌上，`x,y` 是小牌左上角，默认标志高是模板的 `logo.min_height`。不带 `@` 的是旧用法：放在第 1 行字前、高度等于字高，只能一个。
- `--label`（可重复）：卡片小标签，居中放进槽位，放不下时缩小，缩到 `label.min_cap_height` 以下就报错。选项用逗号分开：`cap=24`（字高）、`color=#FFFFFF`、`rotate=-8`、`font=mono`、`on=fill`（叠在色块上，例如红色爆炸贴里的 NEW）。
- 底图不是 1280×720 时，居中裁切、缩放到 1280×720。

## 自动排版

1. 各行用同一个字号，字高先取该版式的 `cap_height`。
2. 每段字、每个高亮框各是一个矩形（框带投影）。矩形右侧留 `ink_gap`（居中版式两侧都留）、上下留 `ink_gap_vertical` 之后不许碰到底图的“墨”，也不许超过版式的 `max_right`。“墨”指角色、道具这类深色或偏暖的像素，判定阈值见模板的 `ink`。
3. 放不下时，先逐像素缩字距，缩到 `min_tracking_em`；再降字号，每次 2 号，同时字距重新从 0 开始缩。
4. 降到该版式的 `min_cap_height` 仍放不下，就报错不出图，请缩短文案。
5. 高亮框宽随框内字变：内边距和与相邻字的间距按字高的比例；版式可用 `badge_gap_cap` 单独定间距。
6. 第 1 行顶固定在 `line1_cap_top`，字变小时往下留空，不往道具那边沉。

## 自动检查

结果打印出来，也写进 `<名字>-check.json`，对比页里逐条显示。

| 检查 | 判定 |
|---|---|
| 字高 | 在版式的 `cap_range` 内为通过；低于范围但不低于下限为“提醒”；低于下限不出图 |
| 出界：画面边 | 大字、框、投影、标志小牌、标签离画面边至少 `edge_margin` |
| 出界：时长标签区 | `duration_zone`（YouTube 盖时长标签的右下角）里没有上面这些东西 |
| 出界：压到角色或道具 | 大字的文字矩形和框压到“墨”上的像素不超过 `max_ink_overlap_px` |
| 框内对比度 | 框底（含斜线底纹、去掉字）的平均色对框内字色 ≥ `min_badge_contrast` |
| 大字对比度（第 N 行） | 每行单独算：字周围纸底对大字色 ≥ `min_text_contrast` |
| 标志高度、标志个数 | 不小于 `logo.min_height`；不超过 `logo.max_count` |
| 标志压墨、压大字 | 小牌和投影不压“墨”，不和大字、框重叠 |
| 标签压墨 | 默认：文字矩形里没有“墨”。`on=fill`：字脚下是一整块平色，不跨线条和色块边 |
| 标签对比度、压大字 | 对脚下底色 ≥ `min_label_contrast`；不和大字、框重叠 |
| 文件大小 | PNG 超过 `max_bytes`（YouTube 手机端上限 2 MB）时自动改存 JPG |

退出码：0 是没有“不通过”；1 是有“不通过”，或文案太长、参数错误。

**对比页 `compare.html`**：

- 每张图放在 YouTube 浅色（`#fff`）和深色（`#0f0f0f`）背景上，各给 168×94 和 360×202 两档，右下角叠上时长标签。
- 用来人工看两件事：168 小图里框内字读不读得清、小炸的脸认不认得出；时长标签是不是只盖到衣服。

把缩略图放进真实搜索结果页对比，用 [tools/youtube-research](../youtube-research/README.md) 的 `mock`。

## 实测：同一张底图、三句长短不同的文案

2026-12-06 运行，模板按 RayChui 定稿 E 版调整后（文字区右界 720、字高下限 120）。底图是 `channels/raychui/thumbnail/zig-bold-base.png`，输出在 `/Volumes/MySSD/80-Runtime/tmp/yt-thumb-compose-test/`：`1-ep01.png`、`2-long.png`、各自的 `-168.png`，以及 `compare.html`。

```console
$ uv run -q tools/thumbnail/compose.py text --template channels/raychui/thumbnail/template.json \
    --base channels/raychui/thumbnail/zig-bold-base.png --out-dir /Volumes/MySSD/80-Runtime/tmp/yt-thumb-compose-test \
    --name 1-ep01 --line1 '5 SECONDS?' --line2 'TRY [0.2s]'
已写出 …/1-ep01.png（0.87 MB）和 1-ep01-168.png
  字号 149、字高 128 px、字距 -6 px；高亮框 [255, 382, 536, 562]；可用右边界 第 1 行 679、第 2 行 620
  通过　字高：128 px（范围 120–140，下限 120）；字号 149，字距 -6 px
  通过　出界：画面边：字和框占 (57, 189, 672, 580)，离画面边至少 16 px
  通过　出界：时长标签区：时长标签区 [1130, 650, 1280, 720] 无字
  通过　出界：压到角色或道具：字和框压到底图里角色或道具的像素 0 个（允许 0）
  通过　框内对比度：框底平均色 #EE0000 对框内字 #FFFFFF：4.53:1（要求 ≥ 3.0）
  通过　大字对比度：第 1 行字周围纸底对大字：17.40:1（要求 ≥ 4.5）
```

| 文案 | 字号 / 字高 / 字距 | 高亮框 | 结果 |
|---|---|---|---|
| 第一期 `5 SECONDS?` / `TRY [0.2s]` | 149 / 128 px / −6 px | 255–536，宽 281 | 全部通过，和定稿图 `zig-bold-final.png` 逐像素一致 |
| 长句 `STOP FILLING` / `ASK [WHY?]` | 145 / 124 px / −5 px | 265–605，宽 340 | 第 1 行原字号超出文字区右界 720，于是先缩字距、再降字号。全部通过 |
| 太长 `REPORT DONE.` / `WHY [-19%]?` | — | — | 不出图，退出码 1：`文案太长：字高降到下限 120 px、字距缩到 -0.04 em 仍放不下（第 1 行需 701/720 px，第 2 行需 701/620 px）。请缩短文案` |

按这张底图，RayChui 的字符预算定为第 1 行不超过 11 个字符、第 2 行连框不超过 7 个字符（见频道档案「缩略图」）。常见大写混排在预算内都放得下 120 px 以上；整行都是 M、W 这类宽字母时可能放不下，以本工具为准。
