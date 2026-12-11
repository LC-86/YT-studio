# YouTube 频道取数

从仓库根目录运行。脚本只读取已授权频道的数据，向标准输出写 JSON。默认返回当前订阅数、近 12 个月长视频观看小时数和近 90 天 Shorts 播放量。

```bash
python3 tools/youtube-analytics/analytics.py
python3 tools/youtube-analytics/analytics.py --video-ids=thaRy7NHyN8,HOCV6RHwg88
python3 tools/youtube-analytics/analytics.py --since 2026-11-01 --end-date 2026-11-30
```

- `--channel-id UC…` 指定要核对的频道 ID。省略时先读 `YOUTUBE_CHANNEL_ID`，两者都没设就用 OAuth 唯一授权频道。ID 可从成功输出的 `channel.id` 或 YouTube 账号高级设置取得。脚本的完整参数名是 `--channel-id`，应传 ID，不能传 @handle。
- `--end-date YYYY-MM-DD` 指定含当天的统计截止日。YouTube 按美西自然日归档，最晚可查到那边的昨天，最近几天的数据可能尚未入账。
- `--video-ids=ID,ID` 增查每支本频道公开视频发布后前 28 天的播放量。ID 为 11 位，数据未满或缺失时返回状态和 `null`。
- `--since YYYY-MM-DD` 切换为区间报告，返回观看分钟、播放量、平均观看百分比及按内容类型拆分的结果。与 `--video-ids` 分开使用。

## OAuth 授权

复用上传工具的桌面客户端和令牌。Google Cloud 项目需启用 YouTube Data API v3 和 YouTube Analytics API。本人运行 `python3 tools/youtube-upload/upload.py --auth --channel-id <频道ID>`，选中目标频道并同意 YouTube 和 Analytics 两项权限。凭据默认在 `/Volumes/MySSD/80-Runtime/secrets/youtube/`，可用 `YOUTUBE_SECRET_DIR` 指定。详见[上传工具的授权说明](../youtube-upload/README.md)。
