# 用 YouTube Data API 上传一期

按期目录 `publish/upload.json`（内容抄自《发布包.md》第 4、5、9 节和《Shorts.md》第 6、7 节）上传：一律**私享 + 定时公开**（`publishAt`）。只用 Python 标准库。

```bash
M=channels/raychui/episodes/01-page-three/publish/upload.json
python3 tools/youtube-upload/upload.py $M --dry-run   # 打印每条请求体，不联网
python3 tools/youtube-upload/upload.py $M --check     # 核对文件校验值和定时时间，不联网
python3 tools/youtube-upload/upload.py --auth         # 打印授权链接，本人打开、选频道、同意
python3 tools/youtube-upload/upload.py $M             # 上传视频、缩略图、字幕；中断后重跑接着做
python3 tools/youtube-upload/upload.py $M --verify    # 回读比对
```

- 密钥目录 `/Volumes/MySSD/80-Runtime/secrets/youtube/`（可用 `YOUTUBE_SECRET_DIR` 改），放 Google Cloud 下载的桌面客户端 `client_secret*.json`；令牌 `token.json` 和上传状态 `state-<期>.json` 也写在这里。不进仓库。盘没挂载就报错。
- 授权到的频道和清单的 `channelHandle` 不一致就停。
- `publishAt` 已过或不到 45 分钟就停（过去的时间会让 YouTube 立刻公开）。
- 状态文件记着已经做完的步骤，重跑不会传两遍。想重传某条，先在 Studio 删掉旧视频，再删状态里那一条。
- Google 的 OAuth 同意屏幕处在“测试”状态时，令牌 7 天过期，过期后重跑 `--auth`。

## API 做不了、要在 Studio 手动补

- 「测试和比较」：长视频加 `thumb-b.png`、`thumb-c.png` 和标题 2、3。
- 每条 Shorts 的「相关视频」选本期长视频。
- 版权和限制检查结果（API 读不到 Content ID 声明）。
- 年龄限制（无）、评论（开启）：API 不能设，上传后在 Studio 核对是否是这两个值。
- 播放列表和片尾画面元素：第一期都不加。
