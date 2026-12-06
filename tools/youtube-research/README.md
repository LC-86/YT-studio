# youtube-research：关键词调研和搜索结果页对比

流程层工具，第 11 步用。只读 YouTube 的公开页面：不登录、不用 API 密钥、不花钱。浏览器一律无头运行，不弹窗口。

依赖审片工作台已装的 Playwright。新检出先运行：

```bash
cd tools/review-desk && npm ci
npx playwright install --only-shell chromium
```

浏览器装在 `PLAYWRIGHT_BROWSERS_PATH`，没设时用 `/Volumes/MySSD/80-Runtime/dev-cache/playwright`。

## 三个子命令

```bash
# 1. 搜索框联想词（英文、美国）
node tools/youtube-research/research.mjs suggest "how to use ai" [--out 联想.json]

# 2. 搜索结果前 N 条：标题、链接、频道、播放数、发布时间、时长，加结果页截图
node tools/youtube-research/research.mjs search "how to use ai at work" --out-dir <目录> [--top 10] [--no-tags]

# 3. 把本期缩略图和标题换进真实搜索结果页的第 N 条，截图对比
node tools/youtube-research/research.mjs mock "how to use ai at work" --thumb a.png --title "标题" \
  --out a-serp.png [--slot 2] [--channel 频道名] [--desc 描述开头] [--duration 10:37] [--dark]
```

**`suggest`** 用 YouTube 搜索框的联想接口（`suggestqueries`，`ds=yt`）。它不是公开文档里的正式接口，返回格式变了会报错。这时改用无头浏览器在搜索框里打字，看联想。

**`search`** 写出两个文件：`serp-<关键词>.json` 和 `serp-<关键词>.png`。

- 播放数和发布时间取自结果页上的显示，例如 `227K`、`2y ago`，用来判断“排在前面的视频强不强”。
- 还会逐条打开视频页取标签。2026-12-06 实测，无头浏览器打开视频页会被要求“登录确认不是机器人”，标签取不到。工具会把原因记进 JSON 并打印出来。
- **不要绕过人机验证**。标签方向改用联想词和前排标题；只要结果页信息时，加 `--no-tags`。

**`mock`** 打开真实搜索结果页，把第 N 条的缩略图、标题、频道名、描述摘录、时长换成本期的。

- 那一条原来的章节、摘要、徽标和频道头像会去掉；播放数写 `New`。
- `--dark` 用 YouTube 深色外观：只写入外观偏好 Cookie，不登录。

## 实测（2026-12-06）

```console
$ node tools/youtube-research/research.mjs suggest "ai prompting"
联想词 14 条（ai prompting）：
  ai prompting
  ai prompting guide
  ai prompting for beginners
  ai prompting full course
  …

$ node tools/youtube-research/research.mjs search "how to use ai at work" --out-dir /Volumes/MySSD/80-Runtime/tmp/yt-research-test --top 3
搜索结果前 3 条（how to use ai at work），写入 …/serp-how-to-use-ai-at-work.json，截图 …/serp-how-to-use-ai-at-work.png
  1. 5 AI for Work Tips and Tricks ｜ Kevin Stratvert ｜ 227K · 2y ago ｜ 标签取不到（YouTube 不给数据：LOGIN_REQUIRED Sign in to confirm you’re not a bot）
  2. You’re not behind (yet): How to learn AI in 18 minutes ｜ Dan Martell ｜ 3.5M · 9mo ago ｜ 标签取不到（…）
  3. How Smart People Use AI in 2027 (9 Insane Use Cases) ｜ Riley Brown ｜ 196K · 3d ago ｜ 标签取不到（…）
  注意：3 条视频的标签取不到。不要绕过人机验证；标签方向改用联想词和前排标题。

$ node tools/youtube-research/research.mjs mock "how to use ai at work" \
    --thumb /Volumes/MySSD/80-Runtime/tmp/yt-thumb-compose-test/1-ep01.png \
    --title "How to Use AI at Work: Ask for Decisions, Not Templates" --channel RayChui \
    --desc "Your AI filled in the report. Then your boss asked why the number dropped." \
    --duration 10:37 --slot 2 --dark --out /Volumes/MySSD/80-Runtime/tmp/yt-research-test/mock-dark.png
已写出 …/mock-dark.png：「how to use ai at work」的真实搜索结果页（深色），第 2 条换成本期缩略图和标题
```

- `search` 前 3 条用时约 12 秒。
- `mock` 的浅色版另存为 `mock-light.png`，和深色版在同一目录。

`mock` 里的标题和描述只是试工具用的，不是第一期的发布材料。
