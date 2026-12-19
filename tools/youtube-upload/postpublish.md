# 第 14–17 期公开后收尾

这是**真实写入**。逐期确认已公开、该动作已获授权且尚未完成，再从仓库根目录运行 `cd tools/youtube-upload && python3`。先粘贴准备代码（不发请求）：

```python
import json
from guard import POSTPUBLISH_ALLOW, POSTPUBLISH_COMMENTS
from upload import secret_dir
from youtube_api import YouTube

api = YouTube(secret_dir())
allow = POSTPUBLISH_ALLOW
comments = json.loads(POSTPUBLISH_COMMENTS.read_text(encoding="utf-8"))
video_id, playlist_id = "lThOIAdzXLo", "PLTNDxc7H9mEk"  # 第 14 期
# 第 15 期改用：video_id, playlist_id = "8M0dAdyRdHA", "PLWlAJQfJHHRQ"
# 第 16 期改用：video_id, playlist_id = "2XIidwMZlsM", "PLWlAJQfJHHRQ"
# 第 17 期改用：video_id, playlist_id = "GWIRYc-SoLs", "PLWlAJQfJHHRQ"
```

加到指定播放列表（单独执行并保留返回的条目 ID）：

```python
api.postpublish(video_id=video_id, action="playlistItems.insert", allow_path=allow, playlist_id=playlist_id)
```

以 `@raychuiai` 发一条顶层评论（**不置顶**；单独执行并保留返回的评论串 ID）：

```python
api.postpublish(video_id=video_id, action="commentThreads.insert", allow_path=allow, comment=comments[video_id])
```

两种操作都不是幂等的。超时或结果不明时，先核实是否已经写入，不要直接重跑。网关逐次核对授权清单、频道、视频归属及公开状态；不提供修改视频或撤回评论的权限。

收尾授权只认当前频道的 `postpublish.allow`，不要求加入普通写保护名单。第 17 期仍可由飞轮按既有授权撤排。

第 14–16 期原文来源：北京时间 2026-12-18，Leo 在 RayChui@YouTuber 确认三期照办。逐字回传稿存于 `postpublish_comments.json`，以视频 ID 为键。第 16 期另与 `/Volumes/MySSD/80-Runtime/studio-b/runs/ep16-gpt-6-3-post-training/v3/publish/pinned-comment.txt` 核对。只把 CRLF 换成 LF、去首尾空白，保留段间空行，按 UTF-8 计算 SHA-256 并发送同一份正文。原文文件不是授权凭据，改它不能放行。
