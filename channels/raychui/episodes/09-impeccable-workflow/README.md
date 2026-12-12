# 第 09 期：AI 第一版网站之后——Impeccable 三段后修闭环

- **期号与短名**：09 · `impeccable-workflow`（08 已被 `08-make-n8n-or-code` 占用）
- **栏目**：Claude Code & Codex Tips
- **定位**：第 02 期（Impeccable 入门）的续篇：第 02 期结尾说「the skill has more steps for polishing… we won't cover here」，本期讲这些后修步骤
- **来源**：中文逐字稿（内部取材，不进 Git）`/Volumes/MySSD/80-Runtime/tmp/ep08-source/transcript.txt`，原片约 8:22；署名登记见 `source-creator.json`
- **审片票号**：#166
- **当前阶段**：04 发布包已做（`publish/发布包.md`、`publish/preview.html`），成片 v1 主编 2026-12-12 终审通过；等主编拍板标题和缩略图，确认前不上传

## 文件

| 文件 | 内容 |
|---|---|
| 《原片内容清单.md》《改稿选材清单.md》《改编提纲.md》 | 01 步 A–C |
| 《中英对照审稿.md》 | 01 步 D：首页摘要、P01–P39 对照、时长、试配交接、检查实跑 |
| 《英文配音稿.txt》 | 39 段 1,756 词，TTS 直接读 |
| 《视觉设计稿.md》 | 本期独立视觉方案「设计诊所」：空间地图、专属元素、配色、R1–R16 防呆、小样选段、代码预算 |
| `storyboard/单元大纲.md` | 单元级大纲、小样段逐拍、草图预演 8 块分块 |
| `storyboard/sketches/canvas-map.svg` | 画布空间地图草图 |
| `scripts/make_review.py` | 由配音稿生成审稿对照正文，校验段数与逐字一致 |
| `scripts/film_assets.py` | 整片全部贴图（写到大文件库 `episodes/09-impeccable-workflow/assets/`） |
| `scripts/build_film.py` | 整片数据生成：`data-pre/` + `storyboard/keyframes.json`；接结束语后得 `data/` |
| `scripts/mix.py`、`scripts/voice_master.py`、`scripts/render_film.sh` | 人声处理链 + 母带；整片渲染（排队 + caffeinate）→ 重混 → 成片 |
| `scripts/make_animatic.py` | 草图预演 |
| `data/` | 渲染用最终数据（含固定结束语） |
| `scripts/make_publish.py`、`publish/` | 发布包：唯一来源脚本；《发布包.md》、预览页、描述、英文字幕 SRT（缩略图在大文件库 `episodes/09-impeccable-workflow/publish/`） |
| 《整片制作记录.md》《成片检查记录.md》 | 整片做法与检查结果 |
