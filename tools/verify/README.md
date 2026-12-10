# 功能走查

从仓库根目录运行。

```sh
tools/verify/verify list
tools/verify/verify check-map
tools/verify/verify review-desk
```

首次使用审片走查要有 Node.js、Python 3、Git 和系统 FFmpeg。先装工作台依赖和 Playwright 浏览器。

```sh
npm ci --prefix tools/review-desk
export PLAYWRIGHT_BROWSERS_PATH="${PLAYWRIGHT_BROWSERS_PATH:-/Volumes/MySSD/80-Runtime/dev-cache/playwright}"
(cd tools/review-desk && npm exec -- playwright install chromium)
```

macOS 默认用完整 Chromium 的无头模式，可通过 `YT_STUDIO_PLAYWRIGHT_CHANNEL` 指定无头浏览器通道。走查用合成视频、临时检出和本机裸仓库，评论和文件选择使用工作台的测试替身。

## 证据

输出根默认是 `/Volumes/MySSD/80-Runtime/ai-test/YT-studio/verify`。可用 `YT_STUDIO_VERIFY_OUT` 或 `--out <目录>` 指定，命令参数优先。各次证据放在 `<输出根>/<id>/<YYYYMMDD-HHMMSS>/`，`latest` 指向最近一次运行，每个功能保留最近五次。

从 `summary.md` 看每步结果和覆盖范围，用 `summary.json` 读取机器可判定的结果。审片证据包含逐步截图与 `walkthrough.webm`。断言失败返回 1，并留下截止失败步骤的截图及录屏。

发布前实证审核时，对这次涉及的功能逐个运行 `tools/verify/verify <id>`，把打印的证据目录路径和 `summary.md` 贴进汇报。

## 登记新功能

在 `features.json` 的 `features` 新增一条，填写 `id`、中文 `name`、代码目录 `where`、从仓库根运行的 `verify` 命令、证据类型数组 `evidence`（`screenshots`、`video`、`image`、`text`）、`cost` 和说明未覆盖内容的 `notes`。一分钟内、不渲染且不用大文件库标记为 `light`，其余标记为 `heavy`。

在走查分发中接入新功能，把证据写入分发传入的本次输出目录。临时文件用 `tools/workdir` 管理，失败应留下已有证据并返回非零退出码。若目录在 `pending`，登记后移出名单。最后运行 `verify check-map` 检查入口及工具目录覆盖，再实际跑一次走查。
