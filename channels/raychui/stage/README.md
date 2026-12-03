# RayChui 画布底座

一期一张画布、一个镜头：给它三份本期数据（画布布局、路线、逐词时间表）和本期素材，渲出一镜到底的成片。画布、镜头、字幕（整句胶带、逐词变色、安全区）、纸张层次和小炸的合成都在底座里，单期内容和时间全部来自数据。

- 数据怎么写：[docs/data-format.md](docs/data-format.md)
- 底座重现 v11 的对比方法与结果：[docs/v11-parity.md](docs/v11-parity.md)

## 准备

```bash
cd channels/raychui/stage
npm ci
export RAYCHUI_MEDIA_ROOT=/Volumes/MySSD/10-Projects/apps/YT-studio/samples/raychui/channel-media   # 本机取值
npm run media -- verify      # 核对大文件库与清单 media.sha256；缺了用 `npm run media -- sync` 从 v11 工程（只读）重新生成
```

底座用到的大文件登记在 `media.sha256`（格式同 `shasum -a 256`，路径相对 `RAYCHUI_MEDIA_ROOT`），分两处：

| 库内目录 | 内容 |
|---|---|
| `stage/` | 底座自带的字体（`fonts/`）和字幕胶带（`caption/`） |
| `reference/v11/` | v11 原片 `ray-artifacts-oneshot-opening-v11.mp4`；`assets/` 是 v11 的本期素材根（贴图、会动贴纸的序列帧、小炸整段帧 `zig/frames/`、音频） |

## 命令

```bash
npm run validate -- --data <数据目录> [--assets <素材根>]       # 只校验
npm run render   -- --data <数据目录> --assets <素材根> --out <输出.mp4> [--manifest <期目录的 media.sha256>] [--frames 0-599]
npm run compare  -- --ref <原片.mp4> --test <重渲.mp4> [--min 0.99] [--report <目录>]
npm run check:v11 [-- --local]                                   # 验收：重渲 v11 并与原片逐帧对比
npm test                                                        # 数据校验与渲染命令的报错检查
```

例：重渲 v11（本机，约 30 秒）

```bash
npm run render -- --data fixtures/v11 --assets $RAYCHUI_MEDIA_ROOT/reference/v11/assets --out out/v11.mp4
```

`render` 先校验数据和素材，不合法时列出全部问题、退出码 1、不写输出文件。`compare` 依赖系统 ffmpeg（带 ssim 滤镜）。`check:v11` 默认在 Docker 的 linux/amd64 里渲染，理由见 docs/v11-parity.md。

## 目录

| 位置 | 内容 |
|---|---|
| `src/contract/` | 本期数据的格式与校验：`schema.ts`（格式）、`validate.ts`（语义校验与报错） |
| `src/` 其余 | 渲染：`Stage.tsx`（画布与镜头）、`elements.tsx`（元素）、`anim.ts`（动画轨道）、`Captions.tsx`、`Zig.tsx`、`theme.ts`（频道常量：画幅、调色板、字体、字幕样式） |
| `fixtures/v11/` | v11 全片的三份数据 |
| `fixtures/minimal/` | 6 秒最小样例 |
| `scripts/` | 命令行：校验、渲染、对比、v11 验收、大文件库同步 |
| `media.sha256` | 大文件清单 |
| `test/` | 自动检查 |
| `out/`、`.work/` | 渲染产物和临时文件（不进 Git） |
