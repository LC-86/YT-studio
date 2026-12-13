# youtube-research：关键词调研和搜索结果页对比

流程层工具，`workflows/00-discover.md`（选题取证）和 `workflows/04-publish-retro.md`（发布包关键词）用。只读 YouTube 的公开页面：不登录、不用 API 密钥、不花钱。浏览器一律无头运行，不弹窗口。

依赖审片工作台已装的 Playwright。新检出先运行：

```bash
cd tools/review-desk && npm ci
npx playwright install --only-shell chromium
```

浏览器装在 `PLAYWRIGHT_BROWSERS_PATH`，没设时用 `/Volumes/MySSD/80-Runtime/dev-cache/playwright`。设了 `YT_STUDIO_PLAYWRIGHT_CHANNEL=chromium`（本机检查在 macOS 上会设）时改用完整版 Chromium 的无头模式，安装命令换成 `npx playwright install --no-shell chromium`。

## 发布包离线自检

从仓库根目录运行 `node tools/youtube-research/preview-check.mjs <preview.html> [截图目录]`。桌面和 390 px 手机视口都要有图且全部加载成功，控制台和页面零报错，HTTP(S) 请求一律拦截并判失败，手机页面宽度不得超出视口。指定目录时保存 `desktop.png` 和 `mobile.png`。

## 三个子命令

```bash
# 1. 搜索框联想词（英文、美国）
node tools/youtube-research/research.mjs suggest "how to use ai" [--out 联想.json]

# 2. 搜索结果前 N 条：标题、链接、频道、播放数、发布时间、时长，加从页顶到第 N 条的截图
node tools/youtube-research/research.mjs search "how to use ai at work" --out-dir <目录> [--top 10] [--no-tags]

# 3. 把本期缩略图和标题换进真实搜索结果页的第 N 条，截图对比。几张图一次换进同一次打开的页面
node tools/youtube-research/research.mjs mock "how to use ai at work" \
  --thumb a.png --title "标题 A" [--thumb b.png --title "标题 B" …] \
  --out-dir <目录> [--both | --dark] [--slot 2] [--channel 频道名] [--desc 描述开头 …] [--duration 10:37]
# 只有一张图、一个主题时，也可以用 --out <文件.png> 代替 --out-dir
```

**`suggest`** 用 YouTube 搜索框的联想接口（`suggestqueries`，`ds=yt`）。它不是公开文档里的正式接口，返回格式变了会报错。这时改用无头浏览器在搜索框里打字，看联想。

**`search`** 写出两个文件：`serp-<关键词>.json` 和 `serp-<关键词>.png`。

- 截图从页顶截到第 N 条视频卡片的底边（默认前 10 条），中间夹着的 Shorts 架子照样截进去，和观众往下翻看到的一样。截之前逐条滚过去，让缩略图都载进来。前 10 条的截图约 1280×4600。
- 结果页偶尔会被要求同意 Cookie 或人机验证，工具报“没有出现视频列表”退出。隔一会儿重跑；不要绕过。
- 播放数和发布时间取自结果页上的显示，例如 `227K`、`2y ago`，用来判断“排在前面的视频强不强”。
- 还会逐条打开视频页取标签。2026-12-06 实测，无头浏览器打开视频页会被要求“登录确认不是机器人”，标签取不到。工具会把原因记进 JSON 并打印出来。
- **不要绕过人机验证**。标签方向改用联想词和前排标题；只要结果页信息时，加 `--no-tags`。

**`mock`** 打开真实搜索结果页，把第 N 条的缩略图、标题、频道名、描述摘录、时长换成本期的。

- 那一条原来的章节、摘要、徽标和频道头像会去掉；播放数写 `New`。悬停预览播放器藏掉，免得盖住换进去的图。
- **几张图同页对比**：`--thumb` 和 `--title` 成对重复写。每个主题只打开一次结果页，几张图轮流换进同一条、各截一张，前后的竞品完全相同。命令最后打印这一页的前后几条标题，作为“同一页”的记录。
- `--desc` 只写一个时几张图共用，写多个时和 `--thumb` 一一对应。
- 输出：`--out-dir` 下每张图出 `<图名>-light.png`、`<图名>-dark.png`，图名是 `--thumb` 文件名去掉扩展名，不能重名。
- `--both` 浅色、深色各出一张；`--dark` 只出深色；都不写只出浅色。深色只写入外观偏好 Cookie，不登录。浅色和深色是两次打开，前后竞品可能不同；比较几张图时，在同一个主题里比。

## 实测（2026-12-06）

```console
$ node tools/youtube-research/research.mjs suggest "ai prompting"
联想词 14 条（ai prompting）：
  ai prompting
  ai prompting guide
  ai prompting for beginners
  ai prompting full course
  …

$ node tools/youtube-research/research.mjs search "how to use ai at work" --out-dir /Volumes/MySSD/80-Runtime/tmp/yt-research-test2 --top 10 --no-tags
搜索结果前 10 条（how to use ai at work），写入 …/serp-how-to-use-ai-at-work.json，截图 …/serp-how-to-use-ai-at-work.png
  1. 5 AI for Work Tips and Tricks ｜ Kevin Stratvert ｜ 227K · 2y ago
  2. You’re not behind (yet): How to learn AI in 18 minutes ｜ Dan Martell ｜ 3.5M · 9mo ago
  …
  10. How to Actually Use AI Tools in 2026 (Full Guide) ｜ Parker Prompts ｜ 41K · 5mo ago

$ node tools/youtube-research/research.mjs mock "how to use ai at work" \
    --thumb …/a.png --title "How to Use AI at Work: Ask for Decisions" \
    --thumb …/b.png --title "How to Use AI at Work: Stop Filling Templates" \
    --channel RayChui --duration 10:37 --slot 2 --both --out-dir /Volumes/MySSD/80-Runtime/tmp/yt-research-test2/serp
已写出 …/serp/a-light.png：「how to use ai at work」的真实搜索结果页（浅色），第 2 条换成 a
已写出 …/serp/b-light.png：「how to use ai at work」的真实搜索结果页（浅色），第 2 条换成 b
  浅色的 2 张截自同一次打开的结果页，前后竞品相同：1. 5 AI for Work Tips and Tricks ｜ 3. How To Use AI in 2026: AI Tools Explained for Beginners ｜ 4. How to Use AI at Work for Beginners (2026)
已写出 …/serp/a-dark.png：「how to use ai at work」的真实搜索结果页（深色），第 2 条换成 a
已写出 …/serp/b-dark.png：「how to use ai at work」的真实搜索结果页（深色），第 2 条换成 b
  深色的 2 张截自同一次打开的结果页，前后竞品相同：1. You’re not behind (yet): How to learn AI in 18 minutes ｜ 3. How Smart People Use AI in 2027 (9 Insane Use Cases) ｜ 4. How To Use AI in 2026: AI Tools Explained for Beginners
```

- 前 10 条的 `search`（不取标签）连截图约 20 秒。取标签时每条再多开一次视频页。
- 视频页取标签的实测：无头浏览器打开会被要求“登录确认不是机器人”（`LOGIN_REQUIRED`），标签取不到，工具照实记下。

`mock` 换图后会等图片真正解码完、连续 2 秒都还是我们的才截图；被页面写回就再换，反复换不上就报错退出、不写截图。自带离线检查 `test/mock.test.mjs`（本地假搜索页，用环境变量 `YT_RESEARCH_SEARCH_URL` 指过去）。

`mock` 里的标题只是试工具用的，不是第一期的发布材料。

## 文件名规则

`search` 写出的 `serp-<主干>.json/.png`：英文数字词照旧；含中文等非 ASCII 字符时，主干末尾附原词的 6 位短哈希（纯中文词就是哈希本身），不同词不再互相覆盖。`node research.mjs slug "<词>"` 离线打印主干，供测试用。
