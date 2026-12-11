# Shorts 封面工具

可选 Shorts 步骤的「封面」用（`workflows/optional/shorts.md`）。每条 Shorts 一份参数文件 `<名字>.cover.json`，改参数就出新封面，不改代码。版式的固定数值在频道模板（RayChui 是 `channels/raychui/shorts-cover/template.json`），规则见频道的封面 README。

需要 Node 24，和审片工作台装好的 Playwright：先在 `tools/review-desk` 跑一次 `npm ci`；浏览器在 `PLAYWRIGHT_BROWSERS_PATH`，没设时用 `/Volumes/MySSD/80-Runtime/dev-cache/playwright`，缺了在 `tools/review-desk` 里 `npx playwright install --only-shell chromium`。浏览器一律无头运行。

```bash
T=tools/shorts-cover/cover.mjs
export RAYCHUI_MEDIA_ROOT=/Volumes/MySSD/10-Projects/apps/YT-studio/YT-studio/samples/raychui/channel-media   # 本机取值见频道章程

node $T prompt <期目录>/shorts/<名字>.cover.json --out <期目录>/shorts/cover-work/prompt-<名字>.txt
node $T adopt  <期目录>/shorts/<名字>.cover.json <期目录>/shorts/cover-work/gen/<名字>.png
node $T render <期目录>/shorts/<名字>.cover.json --register <期目录>/shorts/media.sha256
node $T mock <期目录>/shorts/s1-….cover.json <期目录>/shorts/s2-….cover.json … --out-dir <期目录>/shorts/cover-work/mock --both
```

## 四个命令

| 命令 | 做什么 | 输出 |
|---|---|---|
| `prompt <参数文件> [--out <txt>]` | 取频道封面生图提示词模板「## 提示词」下的代码块，原样照抄，只填 4 个空（`prompt` 一节）。表情写一个大写词时（`SHOCKED`、`SMUG`…），从长视频缩略图模板的「表情」表取整行英文 | 完整提示词；参照图路径打在屏幕上 |
| `adopt <参数文件> <绿幕原图>` | 收贴纸：把生图员交回的原图复制到大文件库的 `zig.src`，校验值登记进 `zig.manifest`（已有这一行就换掉；换掉旧图时打出旧校验值和修改时间） | 大文件库里的 `<名字>.cover-zig.png`，清单里一行 |
| `render <参数文件> [选项]` | 核对贴纸的校验值 → 抠绿幕 → 画米白纸、红块、小炸、近黑上区、大字和红框 → 检查 → 出图 | 1080×1920 PNG；小图自检图和渲染报告 |
| `mock <参数文件 …> --out-dir <目录> [--dark \| --both] [--channel <@频道>]` | 打开真实的 YouTube 手机网页（iPhone 13 模拟，不登录）：每条用参数文件的 `keyword` 搜一次，Shorts 货架第 1 张换成这条的封面和 `title`；再打开频道 Shorts 页，前几张依次换成这几条 | `search-<名字>-light.png`、`-dark.png`、`channel-light.png`、`channel-dark.png`。图里有别人的封面，只放工作目录，不进 Git |

`render` 的选项：

- `--out <png>`：输出位置。默认是大文件库里贴纸旁边的 `<名字>.cover.png`。
- `--check-dir <目录>`：小图自检图 `<名字>.check.png` 和报告 `<名字>.report.json` 放哪。默认参数文件旁的 `cover-work/check/`（Git 忽略）。
- `--zig <png>`：画草稿时直接给一张贴纸图，不核对清单；不能和 `--register` 一起用。
- `--register <清单>`：出图后把封面的校验值登记进清单（`shasum -a 256` 格式，路径相对大文件库；已有这一行就换掉）。
- `--media <目录>`：大文件库，默认读 `RAYCHUI_MEDIA_ROOT`。

`mock` 默认读大文件库里的正式封面；看草稿时加 `--png-dir <目录>`，从那里找 `<名字>.cover.png`。

**退出码**：`0` 通过；`1` 出了图但有警告；`2` 输入有错，没出图（参数文件不全、贴纸和清单不符、红框不是正好一个、大字不是全大写）。

**警告**（退出码 1）：

- 某行字高低于模板的 `minCap`（RayChui 140 px）：大字太长，换短的说法。
- 第 1 行右端伸进右上角 ⋮ 菜单。
- 大字下沿或右端出了近黑上区；字顶离裁切线太近。

## 参数文件

和这条的 Shorts 设计文件放在一起，名字是 `<名字>.cover.json`（`<名字>` 同设计文件，例如 `s1-boss-asks-why`）。第一期的三份是完整示例：`channels/raychui/episodes/01-page-three/shorts/*.cover.json`。

| 字段 | 填什么 |
|---|---|
| `template` | 频道模板 `template.json` 的相对路径（相对参数文件） |
| `lines` | 两行大字，全大写；整张正好一个 `[红框]`；`→` 画成箭头 |
| `zig.src` | 绿幕贴纸在大文件库里的相对路径，约定为 `episodes/<期名>/<输出目录名>/<名字>.cover-zig.png` |
| `zig.manifest` | 登记贴纸的清单，相对参数文件（一般就是同目录的 `media.sha256`） |
| `zig.w` 或 `zig.h` | 抠出来的贴纸画多宽（或多高），按比例缩放 |
| `zig.cx` | 贴纸水平中心的 x |
| `zig.bottom` 或 `zig.top` | 贴纸下沿（或上沿）的 y。贴纸被底边平切时，自动把底部一行往下拉到画布底 |
| `zig.extendFrom` | 可选：从贴纸底边往上第几行开始往下拉（默认 8；底边正好切在扣子上时调大，避开扣子） |
| `zig.over` | 可选：`true` 时小炸画在上区上面（头发冲出撕边）；默认画在下面，被撕边压住 |
| `zig.flip` | 可选：`true` 左右翻转 |
| `blob` | 可选：红块，覆盖模板 `blob` 里的 `cx`、`cy`、`rx`、`ry`、`seed`、`rot` |
| `headline` | 可选：覆盖模板 `headline` 的个别数（一般不用） |
| `prompt.headSide` | `left` 或 `right`：小炸的头偏向哪边，标志物在另一边 |
| `prompt.action`、`prompt.expression`、`prompt.symbol` | 生图的 3 个空，英文 |
| `title`、`keyword` | 这条的标题和搜索关键词，`mock` 用；小图自检图也把标题压在遮罩里 |

## 小图自检图

`<名字>.check.png` 一张图里有：

- 全图缩到 0.3 倍，叠上安全区：暗色是 2:3 裁切裁掉的上下，红色是手机搜索货架的标题遮罩，红虚框是 ⋮ 菜单；
- 手机搜索货架 175 px 宽，浅色、深色背景各一张，压着标题遮罩和这条的标题；
- 频道网格 120 px 宽，浅色、深色背景各一张，左下角压播放数。

## 测试

```bash
node --test tools/shorts-cover/test/*.test.mjs
```

快检和全量都跑（`tools/ci.sh` 的「Shorts封面」组）。贴纸在测试里现画，不用大文件库；临时文件按 `tools/workdir` 的约定放。
