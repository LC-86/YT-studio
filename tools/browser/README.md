# 共享无头浏览器

`tools/browser` 锁定 Playwright 和 tsx，供 matkit、Shorts 封面、Studio-B 剪报、YouTube 调研及本机验收共用。这里没有常驻服务。仓库根目录执行：

```sh
export PLAYWRIGHT_BROWSERS_PATH=/Volumes/MySSD/80-Runtime/dev-cache/playwright
export TMPDIR=/Volumes/MySSD/80-Runtime/tmp
npm ci --prefix tools/browser --no-audit --no-fund
tools/verify/verify browser
```

优先复用数据盘上的对应版本。只有缺少浏览器时才用 `tools/browser/node_modules/.bin/playwright install chromium` 补齐。默认使用 Headless Shell；Mac 的调研、封面预览还会用 `YT_STUDIO_PLAYWRIGHT_CHANNEL=chromium` 运行完整版 Chromium 的无头模式。所有入口必须显式 `headless: true` 并带 `--use-mock-keychain`，不使用个人浏览器数据。

`npm test --prefix tools/browser` 用 tsx 打开一个离线内存页面，检查标题并关闭浏览器。修改依赖须同时提交锁文件；快检自动覆盖使用方。matkit 两帧实测另需频道字体，见 [matkit](../../channels/raychui/matkit/README.md)。
