# HTML 素材及画面红线

依赖：底座和 `tools/review-desk` 的 npm 依赖、Playwright 的无头 Chromium、`uv`、`ffmpeg`。`NODE_PATH` 也可指向已有 Playwright 的 `node_modules`。设 `RAYCHUI_MEDIA_ROOT` 指向频道大文件库，`RAYCHUI_TMP` 指向本机工作盘临时目录。只渲染受信任的本地 HTML，图片和字体用本地文件 URI 或 data URL。

在 `channels/raychui` 下批量生成：

```python
from pathlib import Path
from matkit.html_kit import job, flush

assets = Path('data/assets')
job('note', 420, 240, '<div data-zone="demo" class="kalam">Notes</div>', assets, kind='paper')
flush(assets)
```

`flush` 的一批是完整清单，覆盖 `assets/assets.provenance.json`，不要分批覆盖同一份清单。也可 `node matkit/shoot.cjs jobs.json data/assets`，输入数组，每项 `{html, out, w, h, kind, frames?}`，文件路径相对当前目录，`frames > 1` 时输出名含 `%03d`，页面实现 `window.setU(u)`。每帧先设进度、等图和字体、停 CSS 动画，再取 CDP 和 2× 透明 PNG。请勿靠后台定时器变更画面。

- UI 文字标 `data-zone="ui"`，演示层标 `data-zone="demo"`，可从祖先继承。按实际字形字体检查，不只看 CSS。Caveat 只给底座字幕用。字体改 `stage/src/theme.ts` 后在 `stage` 运行 `npm run font-zones`。
- 窗口（`ui`、`terminal`、`clip`）的灯用三枚独立圆元素。品牌标用 `<img data-brand="github" src="...">`，源文件使用 `brand/registry.json` 的原件，CSS 缩放；不要用 `stickers.py`。独立 `brand` 图可用登记的原件，允许的等比缩放件另需本机大文件库核对轮廓。
- 出生证 `{schema:"raychui.assets.provenance.v1", assets:[...]}` 的每项有 `asset_path`（相对素材根）、`kind`、`maker`、`sha256`。独立标志加 `brand_id`。非 HTML 素材由对应工序登记 `maker` 为 `library|official-brand|b5-clip|imagegen`，`html_sha256` 和 `dom_audit` 为 null。HTML 用 `html-playwright`，记录 `html_sha256`、CSS 像素 `width/height` 及 `dom_audit`。`fonts_by_zone` 按 ui/demo/unmarked 列出各文本节点的 `families, weight, bbox`。矩形均为 `[x,y,宽,高]`，DOM 用 CSS 像素，像素检查用所测图像像素。

```sh
python3 -B matkit/smoke.py  # 两帧实测，含中文缺字回退
checks/check redlines --data data --assets data/assets --video first.png
checks/check redlines --data stage/fixtures/v11
```

结果 `raychui.redlines.v1` 输出到标准输出，`--json 文件` 加写一份。0 通过、1 命中红线、2 输入错误。`--episode` 指期目录；`--provenance` 指非默认清单。正片不放 `placeholder`。除部件库与有独立校验和的底座参考素材外，所有本期图片、换图和序列帧须登记。`--legacy` 仅给没有出生证的历史片：不查制作脚本和出生证，按名称识别窗口，仍查首帧、布局和停站。`--video` 接受成片或首帧，不传不做首帧像素判断，实际覆盖见 `coverage`。

局限：静态脚本扫描是保守名单；首帧层按可见顶层内容块估算，组未给固有高度时无法精算中心距；空虚线像素兜底针对轴对齐闭合矩形；遮挡按 DOM 采样点和布局外框估算，无法证明未标注图片的品牌身份。出生证记录的是生成时的审计结果，不是数字签名。
