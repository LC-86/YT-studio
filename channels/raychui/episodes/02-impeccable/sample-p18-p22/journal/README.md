# 样片 P18–P22 · 手帐质感重画（Y4a，只出静帧）

主编验收样片 v3 时判「没有设计感，很粗糙」：开场网页没有浏览器框、贴纸不如第一期；便签清单没有层次、没有投影。节奏、分镜和动画主编没有提意见。

这里按《[手帐材质规范](../../../../guide/手帐材质规范.md)》（草案）重画了 4 张关键静帧。改的只有素材质感。小炸的位置、大小、动作和字幕胶带的位置都照 v3：路线、镜头、站点区域、节拍和字幕都直接沿用样片的数据。样片视频没有重出。

## 4 张静帧

都在大文件库 `$RAYCHUI_MEDIA_ROOT/episodes/02-impeccable/sample-p18-p22/journal/stills/`，1920×1080，用画布底座单帧渲染。

| 文件 | 样片内 | 全片秒数 | 帧号（60 帧/秒） | 画面 |
|---|---|---|---|---|
| `01-open.png` | 0 秒 | 231.00 | 13860 | 开场网页（浏览器框）+ 右边软木板清单 |
| `02-checklist.png` | 3.65 秒 | 234.65 | 14079 | 检查清单，第二条点题 |
| `03-newspaper.png` | 29 秒 | 260.00 | 15600 | 报纸头版 |
| `04-ai-cards.png` | 40 秒 | 271.00 | 16260 | AI 功能区三张卡 |

对照页：大文件库同目录下的 `对照页.html`。每个画面三列：v3 原画面 / 新静帧 / 第一期最接近的参考。新静帧下面列出用了规范的哪几条，页尾附自检结果。图片内嵌在页面里，单文件就能打开。

## 怎么重出

在本目录运行：

```sh
export RAYCHUI_MEDIA_ROOT=…            # 大文件库，见频道章程「存储与目录」
uv run --quiet --with pillow --with numpy python -I scripts/make_assets.py   # 1. 素材 → assets/
uv run --quiet --with numpy python -I scripts/build.py                       # 2. 源数据 → 编译 → 校验 → 渲 4 张静帧
uv run --quiet python -I scripts/compare_page.py                             # 3. 对照页
```

- `build.py --no-render`：只写数据、编译、校验，不渲染。
- 3 个脚本都会更新 `media.sha256`：素材、静帧、对照页各占几行，互不覆盖。
- 临时文件放 `RAYCHUI_TMP`（默认 `/Volumes/MySSD/80-Runtime/tmp`），用完就删。

## 文件

| 路径 | 是什么 |
|---|---|
| `scripts/make_assets.py` | 画新素材（HTML + 内联 SVG，无头 Chrome 按 2 倍截图；撕边用纸面部件库），给每张大纸配一张独立投影 |
| `scripts/build.py` | 读样片的 `scripts/build.py` 拿到 v3 的布局，只把 4 个站点的材质换掉，写出 `source/`，编译成 `data/`，再渲染静帧 |
| `scripts/compare_page.py` | 从 v3 和第一期 v8 成片截参考帧，生成对照页 |
| `source/` | 源数据（`script.txt` 链接到本期稿件） |
| `data/` | 编译后的数据（`words.json` 链接到本期逐词时间表） |
| `media.sha256` | 本目录用到的大文件清单 |

## 新素材（登记在 `media.sha256`）

`assets/` 下有 30 个文件，`info.json` 记了每张的显示尺寸和投影偏移。

- 浏览器框网页：`A-browser`（Nightwatch 主页，example.com）、`E-browser`（功能区），以及 P22 放大用的 `A-card1`
- 功能区三张卡：`E-card1`～`E-card3`，带网页自己的冷灰投影（规范 S4）
- 软木板 `cork-board`（木框）、四张卷角黄便签 `note-1`～`note-4`、四色图钉 `pin-*`
- 报纸：头版 `news-sheet`、压在后面的第二叠 `news-back`、头条 `news-headline`（TOP STORY）
- 标签：`label-plain`（THE PLAIN PAGE）、`label-checks`（4 CHECKS）、`label-typical`（TYPICAL AI PAGE）
- 横线索引卡 `card-lined`
- 投影：`*-shadow.png`，配给浏览器框网页、软木板、报纸两叠、索引卡、书封，参数同第一期（规范 S2）

复用第一期（v11）素材：咖啡渍、勾、珊瑚色星星贴纸、回形针（`reference/v11/assets/props/`）。胶带用纸面部件库的 `tape` 部件（cream、kraft、sage）。小炸照旧从动作库取用。

## 检查

在画布底座目录（`channels/raychui/stage`）对 `journal/data` 跑过，结果都通过：

- `npm run validate`
- `npm run captions`
- `tools/storyboard/storyboard verify`
- `checks/check rules`（规则 6「纸面层次」待人工看）
- `checks/check look --pacing`（231.0–294.8 秒）
