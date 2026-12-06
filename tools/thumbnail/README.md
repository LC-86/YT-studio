# thumbnail：缩略图叠字、自检和对比页

流程层工具，所有频道共用。第 11 步用它在无字底图上叠两行大字和一个高亮框。

- 版式、字体、颜色、阈值全部来自频道的模板 JSON，本工具不含任何频道设定。
- RayChui 的模板是 `channels/raychui/thumbnail/template.json`。

依赖 Pillow 13.0.0，写在脚本头部，用 `uv run` 运行时自动装进缓存（`UV_CACHE_DIR`），不用手动装。

## 用法

```bash
# 叠字：出 <名字>.png（1280×720）、<名字>-168.png、<名字>-check.json，并更新同目录的 compare.html
uv run tools/thumbnail/compose.py text \
  --template channels/<频道>/thumbnail/template.json \
  --base <无字底图> \
  --line1 '5 SECONDS?' --line2 'TRY [0.2s]' \
  [--logo <官方标志.png>] \
  --out-dir <输出目录> --name a

# 只重写对比页（比如删掉某张图之后）
uv run tools/thumbnail/compose.py compare --template <模板> --out-dir <输出目录>
```

- `--line2` 里用方括号括起高亮框的字。必须有且只有一个，前后可以带字，例如 `WHY [-19%]?`。第 1 行不能有方括号。
- `--logo`：讲到具体工具时可用。用透明底 PNG，放在第 1 行字前，高度等于字高，排版时计入第 1 行宽度。
- 底图不是 1280×720 时，居中裁切、缩放到 1280×720。

## 自动排版

1. 两行用同一个字号，字高先取模板的 `cap_height`。
2. 算每行能写到哪：取模板的 `max_right`，和底图里这一行高度范围内第一处“墨”往左留 `ink_gap` 后的位置，两者取小。“墨”指角色、道具这类深色或偏暖的像素，判定阈值见模板的 `ink`。
3. 放不下时，先逐像素缩字距，缩到 `min_tracking_em`；再降字号，每次 2 号，同时字距重新从 0 开始缩。
4. 降到 `min_cap_height` 仍放不下，就报错不出图，请缩短文案。
5. 高亮框宽随框内字变：左右内边距、上下内边距、与相邻字的间距都按字高的比例。
6. 第 1 行顶固定在 `line1_cap_top`，字变小时往下留空，不往道具那边沉。

## 自动检查

结果打印出来，也写进 `<名字>-check.json`，对比页里逐条显示。

| 检查 | 判定 |
|---|---|
| 字高 | 在 `cap_range` 内为通过；低于范围但不低于下限为“提醒”；低于下限不出图 |
| 出界：画面边 | 字、框、投影离画面边至少 `edge_margin` |
| 出界：时长标签区 | `duration_zone`（YouTube 盖时长标签的右下角）里没有字和框 |
| 出界：压到角色或道具 | 字和框压到底图“墨”上的像素不超过 `max_ink_overlap_px` |
| 框内对比度 | 框底（含斜线底纹、去掉字）的平均色对框内字色，WCAG 对比度 ≥ `min_badge_contrast` |
| 大字对比度 | 第 1 行字周围纸底对大字色 ≥ `min_text_contrast` |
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
