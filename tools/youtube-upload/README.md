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
- 清单里哪条填了 `thumbnail`（长视频的缩略图、Shorts 的封面），上传完就调 `thumbnails.set`。`--verify` 对这几条另外打一行“已换上 / 没换上  缩略图”：回读要有换封面时回的那几档（Shorts 多一档 1080×1920 的 `shortsAspectRatio`，自动截帧没有这一档），还私享时各档地址也要和那次回的一样；已公开的只看几档在不在。地址带签名，自动截帧的地址也会随时间变，所以不拿“地址变没变”当证据。
- 改定时只用于还没公开的私享视频，其他情况拒绝。它重写整个 `status`：可写字段照抄现值；`containsSyntheticMedia` 接口读不回来，用上传时返回的值（在 Studio 里改过它的话，会被改回上传时的值）。改完同步改清单里的 `publishAt`。
- 状态文件记着已经做完的步骤，重跑不会传两遍。想重传某条，先在 Studio 删掉旧视频，再删状态里那一条。
- Google 的 OAuth 同意屏幕处在“测试”状态时，令牌 7 天过期，过期后重跑 `--auth`。

## Ray Chui 每周取数

沿用同一个桌面客户端和令牌，授权时勾选 YouTube 和 YouTube Analytics
两项权限，选择 Ray Chui。授权程序先核对频道，再保存新令牌。

```bash
python3 tools/youtube-upload/upload.py --auth --channel-id UCcOq1sHODAc4UTiGGc8_5hw
# 统计默认使用唯一授权频道，可用 --channel-id 或 YOUTUBE_CHANNEL_ID 指定并校验频道
python3 tools/youtube-analytics/analytics.py --video-ids=thaRy7NHyN8,HOCV6RHwg88
python3 tools/youtube-analytics/analytics.py --since 2025-12-08 --end-date 2026-12-07
```

- 如果 Google 返回 `SERVICE_DISABLED`，在桌面客户端所属的 Google Cloud 项目启用 YouTube Analytics API。
- 默认以美西昨天为截止日。周报用频道订阅数、近 12 个月 `VIDEO_ON_DEMAND` 的观看分钟数除以 60，以及近 90 天 `SHORTS` 的播放。订阅数为查询时的 Data API 返回值，即使手动指定历史截止日也是如此。
- 28 天播放从公开视频的美西发布日期算第 1 天，查到第 28 天为止。未确认数据满 28 天或查不到时，会显示状态和 `null`。API 会自动截到有数据的日期，最近几天可能尚未入账。
- `--since` 用于核验指定区间的观看分钟、播放及平均观看百分比，分别查总计和 YouTube 的内容分类。输出只包含读数、频道和权限名称。

## 历史视频改版：`repackage.py`

给已经发布的视频换标题、描述、标签和缩略图。一批一个目录（如频道媒体目录下的 `repackage/<批次>/`），里面的 `config.json` 写目标频道和规则参数。授权、密钥目录和频道核对同上。

```bash
B="$RAYCHUI_MEDIA_ROOT/repackage/<批次>"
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
- `package.json`：每条 1–3 套（`sets`），每套一个标题和一张缩略图，照频道档案「交付形态」默认 3 套。第 1 套是默认：`apply` 换上的就是它；第 2、3 套 API 放不了，在 Studio 的「测试和比较」里加。字段：

  | 字段 | 是什么 |
  |---|---|
  | `videoId`、`mainKeyword` | 视频 ID、主关键词（三套共用） |
  | `titleUnchanged` | 第 1 套标题是否和旧标题相同 |
  | `scope` | 可省；写 `"thumbnailOnly"` 表示「只换封面」，见下 |
  | `sets[]` | `title`、`titleZh`、`angle`（可省，钩子从哪个角度切入）、`thumbnail`：`line1`、`line2`（高亮框用方括号；一行版式 K3、K4、K6 的框写在 `line1`，`line2` 留空）、`textZh`、`expression`、设计卡的 `skeleton`（K1–K6）、`action`（小炸动作）、`symbols`（标志物列表）、`logo`、`file`（相对大文件库，制作时填）、`sha256` |
  | `description`、`tags` | 三套共用 |

- **只换封面**（`"scope": "thumbnailOnly"`）：已在搜索词下排名靠前的视频不换标题，只换缩略图（主编 2026-12-07 定）。这时：
  - 三套的 `title` 都写旧标题，`titleUnchanged` 写 `true`，`tags` 写旧标签，`description` 写旧描述去掉含 `forbiddenWords` 词的整行（其余逐字不变）。`check` 逐项比对存档旧值，不一样就不通过。
  - 不再核对标题互不相同、标题长度和主关键词位置、描述主关键词、订阅引导、话题标签、旧网址、标签含主关键词，主关键词也不参加批次去重；缩略图规则（每套文案和表情、几套的文案和设计卡互不相同、不含禁用名和禁用词、`--final` 的成品要求）照旧。
  - `page` 在这一条标「只换封面」，标题、标签写不变，描述只列旧描述并把删掉的行划掉；摘要里写有几条只换封面。
  - `apply` 换上第 1 套缩略图，并把描述换成去掉禁用行的版本（旧描述没有禁用行时只传缩略图）；标题和标签照发旧值，不变。`applied.json` 的状态写“描述已换、缩略图已换”。`verify`、`rollback` 照常：回读按上线的值比对，回滚换回旧描述和旧缩略图。
- `check`：按频道档案「发布包」核对各条 `videos/<ID>/package.json`，有不通过退出码 1；还没有 `package.json` 的只计数。核对：
  - 每套的标题（长度、主关键词在前 40 个字符内、不含 `#<>`）和缩略图文案（一对方括号、表情；K1 另查字符预算）；三套的标题、缩略图文案、小炸动作、标志物互不相同，3 套至少两种骨架。
  - 整条都没写 `skeleton` 的是封面新规范之前的材料：仍按 `prop`（主题物）和表情查互不相同、按 K1 查文案。任一套写了 `skeleton`，三套都要把设计卡三项写全。
  - 主关键词按词比对：不分大小写，字母数字以外的字符当空格，所以标题写 `/grill-me Skill` 算有 `grill me skill`。
  - 描述：长度、不含 `<>`、前 200 个字符有主关键词、章节时间和旧描述一致、有订阅引导、最末一行 3–5 个话题标签；旧描述的网址都要在，含 `forbiddenWords` 里的词的除外。
  - 标签长度和主关键词；主关键词在批次里不重复。
  - `config.json` 的 `forbiddenNames`（禁用名）和 `forbiddenWords`（不再出现的词，如 `patreon`；值是对比页上的说明）在标题、描述、标签、缩略图文案里都不许出现。
  - `--final` 另外要求存档里每条都有材料，每套缩略图成品在大文件库（`RAYCHUI_MEDIA_ROOT`）、校验值相符、1280×720、不超过 2 MB，几套不是同一张图。
- `page`：写 `compare.html`，双击打开，只在本机能用。做好的条目排在前面，同组按播放数从高到低。
  - 每条把旧缩略图和旧标题放在最左，后面是新的各套（标出默认和测试和比较）。
  - 「和旧版差在哪」和「标题不变」的理由取自《改版说明.md》里标题含“和旧版差在哪”的那一节。旧描述里有、新描述去掉了 `forbiddenWords` 里的词时，描述一节写上它的说明。
  - 搜索页截图读大文件库 `repackage/<批次>/work/<ID>/serp/` 的 `<图名>-light.png`、`<图名>-dark.png`：旧图名 `old`，新图名是各套 `thumbnail.file` 的文件名去掉扩展名（没填时按 `thumb-a`、`thumb-b`、`thumb-c`）。`tools/youtube-research` 的 `mock` 用 `--thumb old.jpg`（旧图先复制成这个名字）和 `--thumb <ID>/thumb-a.png` 等一次跑完，出来的就是这些名字。

### 上线、回读、回滚

- `apply`、`rollback` 逐条做、不并发，两条之间停几秒；只认 `snapshot.json` 里的 ID，`--only` 给了别的就报错。`apply` 按播放数从低到高，换上第 1 套的标题和缩略图。
- `apply` 先跑和 `check --final` 相同的核对（只对要处理的视频），不通过不联网。`rollback` 先核对旧缩略图存档的校验值。
- 先读线上现值：标题、描述、标签既不等于存档旧值也不等于新值，这一条报“线上被改过”、不动，其余照做，退出码 1。`rollback` 认的新值是上线时实际发出的值和现在的 `package.json`。
- 改的只有标题、描述、标签和缩略图。`videos.update part=snippet` 会清掉没带的可写字段，所以分类和两个语言字段照抄现值；不发 `status`。
- `--dry-run` 不联网，打印请求体（分类和语言取自存档）。
- 记录在批次目录 `applied.json`：每条的状态（如“标题已换、缩略图未换”）、时间、回读结果。重跑只做没做完的；回滚之后可以再 `apply`。上线后改过某条的缩略图成品，再 `apply` 会补传新图；上线后改过文字，`apply` 会报“线上被改过”，要先 `rollback`。
- 回读比对标题、描述、标签，以及 `localizations` 默认语言那一条的标题和描述（不自动改 `localizations`）。缩略图读不回原文件，到观看页人工看。
- 网络错误、408、429、5xx 退避重试；其他接口错误当场停下。403 配额用完：第二天重跑同一命令。授权失效：重跑 `upload.py --auth`。
- 配额（默认每天 10,000 单位）：每条上线约 102 单位 = 读 1 + `videos.update` 50 + `thumbnails.set` 50 + 回读 1；整批回滚同样。
- 「测试和比较」API 做不了：第 2、3 套在 Studio 里加（标题和缩略图照 `sets` 的配对）。

## API 做不了、要在 Studio 手动补

- 「测试和比较」：长视频加 `thumb-b.png`、`thumb-c.png` 和标题 2、3。
- 每条 Shorts 的「相关视频」选本期长视频。
- 版权和限制检查结果（API 读不到 Content ID 声明）。
- 年龄限制（无）、评论（开启）：API 不能设，上传后在 Studio 核对是否是这两个值。
- 片尾画面元素和置顶评论：照频道档案「上传设置」，在 Studio 里加（评论本身可用 API 发，置顶要在 Studio 做）。播放列表条目可用 API 加。
