# 用 YouTube Data API 上传一期

按期目录 `publish/upload.json`（由流程第 13 步 `prompts/13-上传.md` 从《发布包.md》第 4、5、12 节和《Shorts.md》第 6、7 节生成）上传：一律**私享 + 定时公开**（`publishAt`）。只用 Python 标准库。

```bash
M=channels/raychui/episodes/01-page-three/publish/upload.json
python3 tools/youtube-upload/upload.py $M --dry-run   # 打印每条请求体，不联网
python3 tools/youtube-upload/upload.py $M --check     # 核对文件校验值和定时时间，不联网
python3 tools/youtube-upload/upload.py --auth         # 打印授权链接，本人打开、选频道、同意
python3 tools/youtube-upload/upload.py $M             # 上传视频、缩略图、字幕；中断后重跑接着做
python3 tools/youtube-upload/upload.py $M --verify    # 回读比对
python3 tools/youtube-upload/upload.py $M --reschedule 2026-12-12T03:00:00+08:00 --only s1   # 改公开时间
python3 tools/youtube-upload/upload.py $M --unschedule --only s1                             # 去掉定时，保持私享
```

- 密钥目录 `/Volumes/MySSD/80-Runtime/secrets/youtube/`（可用 `YOUTUBE_SECRET_DIR` 改），放 Google Cloud 下载的桌面客户端 `client_secret*.json`；令牌 `token.json` 和上传状态 `state-<期>.json` 也写在这里。不进仓库。盘没挂载就报错。
- 授权到的频道和清单的 `channelHandle` 不一致就停。
- `publishAt` 已过或不到 45 分钟就停（过去的时间会让 YouTube 立刻公开）。
- 网络错误、408、429、5xx 会退避后先问服务器收到哪了再接着传；401 换令牌后在同一会话继续。连续失败 5 次停下，重跑同一命令接着传。末块发出后结果不明时同样只查不重传。会话失效（404/410）就停：先到 Studio 看有没有传成。
- 传字幕前先查有没有同语言同名的正式字幕轨（自动字幕不算），有就跳过。
- 改定时只用于还没公开的私享视频，其他情况拒绝。它重写整个 `status`：可写字段照抄现值；`containsSyntheticMedia` 接口读不回来，用上传时返回的值（在 Studio 里改过它的话，会被改回上传时的值）。改完同步改清单里的 `publishAt`。
- 状态文件记着已经做完的步骤，重跑不会传两遍。想重传某条，先在 Studio 删掉旧视频，再删状态里那一条。
- Google 的 OAuth 同意屏幕处在“测试”状态时，令牌 7 天过期，过期后重跑 `--auth`。

## 历史视频改版：`repackage.py`

给已经发布的视频换标题、描述、标签和缩略图。一批一个目录（如 `channels/raychui/repackage/20261207/`），里面的 `config.json` 写目标频道和规则参数。授权、密钥目录和频道核对同上。

```bash
B=channels/raychui/repackage/20261207
python3 tools/youtube-upload/repackage.py snapshot $B                  # 存档线上旧值和旧缩略图，只用只读接口
python3 tools/youtube-upload/repackage.py snapshot $B --refresh-stats  # 只更新播放数和取数时间
python3 tools/youtube-upload/repackage.py check $B [--only=ID,…] [--final]   # 不联网
python3 tools/youtube-upload/repackage.py page $B [--only=ID,…]             # 不联网
python3 tools/youtube-upload/repackage.py apply $B [--only=ID,…] [--dry-run]     # 换上新值（写线上）
python3 tools/youtube-upload/repackage.py verify $B [--only=ID,…]                # 回读比对，只读
python3 tools/youtube-upload/repackage.py rollback $B [--only=ID,…] [--dry-run]  # 换回旧值和旧图（写线上）
```

- 视频 ID 可能以连字符开头，`--only` 要写成带等号的 `--only=-4HO6ZOc1dg`。
- `snapshot`：授权频道的全部上传里，时长不小于 `minDurationSeconds`、不在 `exclude` 里的。`snapshot.json` 已存在时旧值和旧图一律不改（上线后误跑不会把新值存成旧值）。
- `check`：按频道档案「发布包」核对各条 `videos/<ID>/package.json`（标题、描述、标签、缩略图文案、禁用名、保护档、主关键词不重复），有不通过退出码 1；还没有 `package.json` 的只计数。`--final` 另外要求存档里每条都有材料，缩略图成品在大文件库（`RAYCHUI_MEDIA_ROOT`）、校验值相符、1280×720、不超过 2 MB。
- `page`：写 `compare.html`，双击打开，只在本机能用。做好的条目排在前面，同组按播放数从高到低。
  - 「和旧版差在哪」和「标题不变」的理由取自《改版说明.md》里标题含“和旧版差在哪”的那一节。
  - 搜索页截图读大文件库 `repackage/<批次>/work/<ID>/serp/` 的 `old-light.png`、`old-dark.png`、`thumb-light.png`、`thumb-dark.png`（`tools/youtube-research` 的 `mock` 在旧图叫 `old.jpg`、新图叫 `thumb.png` 时就是这些名字）。

### 上线、回读、回滚

- `apply`、`rollback` 逐条做、不并发，两条之间停几秒；只认 `snapshot.json` 里的 ID，`--only` 给了别的就报错。`apply` 按播放数从低到高。
- `apply` 先跑和 `check --final` 相同的核对（只对要处理的视频），不通过不联网。`rollback` 先核对旧缩略图存档的校验值。
- 先读线上现值：标题、描述、标签既不等于存档旧值也不等于新值，这一条报“线上被改过”、不动，其余照做，退出码 1。`rollback` 认的新值是上线时实际发出的值和现在的 `package.json`。
- 改的只有标题、描述、标签和缩略图。`videos.update part=snippet` 会清掉没带的可写字段，所以分类和两个语言字段照抄现值；不发 `status`。
- `--dry-run` 不联网，打印请求体（分类和语言取自存档）。
- 记录在批次目录 `applied.json`：每条的状态（如“标题已换、缩略图未换”）、时间、回读结果。重跑只做没做完的；回滚之后可以再 `apply`。上线后改过某条的缩略图成品，再 `apply` 会补传新图；上线后改过文字，`apply` 会报“线上被改过”，要先 `rollback`。
- 回读比对标题、描述、标签，以及 `localizations` 默认语言那一条的标题和描述（不自动改 `localizations`）。缩略图读不回原文件，到观看页人工看。
- 网络错误、408、429、5xx 退避重试；其他接口错误当场停下。403 配额用完：第二天重跑同一命令。授权失效：重跑 `upload.py --auth`。
- 配额（默认每天 10,000 单位）：每条上线约 102 单位 = 读 1 + `videos.update` 50 + `thumbnails.set` 50 + 回读 1；整批回滚同样。
- 「测试和比较」API 做不了，要的话在 Studio 手动设。

## API 做不了、要在 Studio 手动补

- 「测试和比较」：长视频加 `thumb-b.png`、`thumb-c.png` 和标题 2、3。
- 每条 Shorts 的「相关视频」选本期长视频。
- 版权和限制检查结果（API 读不到 Content ID 声明）。
- 年龄限制（无）、评论（开启）：API 不能设，上传后在 Studio 核对是否是这两个值。
- 播放列表和片尾画面元素：第一期都不加。
