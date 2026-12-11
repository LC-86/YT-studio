#!/usr/bin/env python3
"""只读查询已授权的 YouTube 频道数据。"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.append(str(Path(__file__).resolve().parents[1] / "youtube-upload"))
import youtube_api as yt
from upload import WorkDirError, secret_dir

PACIFIC = ZoneInfo("America/Los_Angeles")
ONE_DAY = timedelta(days=1)


def report(api: yt.YouTube, channel_id: str, start: date, end: date, metrics: str, **query: str) -> list[dict]:
    return api.report(ids=f"channel=={channel_id}", startDate=start.isoformat(),
                      endDate=end.isoformat(), metrics=metrics, **query)


def video_views(api: yt.YouTube, channel_id: str, ids: list[str], end: date) -> list[dict]:
    if not ids:
        return []
    recent = report(api, channel_id, end - timedelta(days=89), end, "views", dimensions="day")
    last_seen = max((date.fromisoformat(row["day"]) for row in recent), default=None)
    results = []
    for offset in range(0, len(ids), 50):
        batch = ids[offset:offset + 50]
        videos = api.get("videos", id=",".join(batch), part="snippet,status",
                         fields="items(id,snippet(channelId,publishedAt),status(privacyStatus))")
        by_id = {item["id"]: item for item in videos.get("items", [])}
        for video_id in batch:
            item = by_id.get(video_id)
            result = {"videoId": video_id, "views": None}
            results.append(result)
            if (not item or item["snippet"]["channelId"] != channel_id
                    or item["status"]["privacyStatus"] != "public"):
                result["status"] = "未找到本频道的公开视频"
                continue
            published = datetime.fromisoformat(item["snippet"]["publishedAt"].replace("Z", "+00:00"))
            start = published.astimezone(PACIFIC).date()
            stop = start + timedelta(days=27)
            result.update(startDate=start.isoformat(), endDate=stop.isoformat())
            if last_seen is None or stop > last_seen:
                result["status"] = "尚未确认满 28 天的数据"
                continue
            rows = report(api, channel_id, start, stop, "views", filters=f"video=={video_id}")
            if rows:
                result["views"] = rows[0]["views"]
            else:
                result["status"] = "Analytics 未返回该视频的数据"
    return results


def collect(api: yt.YouTube, end: date, ids: list[str], since: date | None, channel_id: str | None = None) -> dict:
    scopes = api.granted_scopes()
    if not set(yt.SCOPES).issubset(scopes):
        raise yt.ApiError("缺少 YouTube 权限，请按 README 重新授权")
    items = api.get("channels", part="snippet,statistics", mine="true",
                    fields="items(id,snippet(title),statistics(subscriberCount,hiddenSubscriberCount))").get("items", [])
    if len(items) != 1 or (channel_id and items[0]["id"] != channel_id):
        raise yt.ApiError("授权频道与所选频道不匹配")
    channel = items[0]
    channel_id = channel["id"]
    count = channel["statistics"].get("subscriberCount")
    result = {"scopes": scopes, "channel": {"id": channel_id, "title": channel["snippet"]["title"],
                                          "subscriberCount": int(count) if count is not None else None}}
    if since:
        metrics = "estimatedMinutesWatched,views,averageViewPercentage"
        result["analytics"] = {
            "startDate": since.isoformat(), "endDate": end.isoformat(),
            "total": report(api, channel_id, since, end, metrics),
            "byCreatorContentType": report(api, channel_id, since, end, metrics, dimensions="creatorContentType"),
        }
        return result

    # 用结束日的次日回推一年，区间两端都包含；闰日回推到上一年的 2 月末。
    next_day = end + ONE_DAY
    year_start = next_day.replace(year=next_day.year - 1, day=28 if next_day.month == 2 and next_day.day == 29
                                  else next_day.day)
    shorts_start = end - timedelta(days=89)
    long_rows = report(api, channel_id, year_start, end, "estimatedMinutesWatched", dimensions="creatorContentType")
    short_rows = report(api, channel_id, shorts_start, end, "views", dimensions="creatorContentType")
    # 实际返回 videoOnDemand / shorts，文档使用 VIDEO_ON_DEMAND / SHORTS。
    minutes = next((row["estimatedMinutesWatched"] for row in long_rows
                    if row["creatorContentType"] in ("videoOnDemand", "VIDEO_ON_DEMAND")), None)
    shorts = next((row["views"] for row in short_rows if row["creatorContentType"] in ("shorts", "SHORTS")), None)
    result.update(
        longVideoWatchHours12Months={"startDate": year_start.isoformat(), "endDate": end.isoformat(),
                                     "hours": round(minutes / 60, 2) if minutes is not None else None},
        shortsViews90Days={"startDate": shorts_start.isoformat(), "endDate": end.isoformat(), "views": shorts},
        videoViewsFirst28Days=video_views(api, channel_id, ids, end),
    )
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--end-date", type=date.fromisoformat, help="查询截止日，默认美西昨天")
    parser.add_argument("--since", type=date.fromisoformat, help="核验指定区间的频道总计和按内容类型分类的数据")
    parser.add_argument("--video-ids", default="", help="逗号分隔的视频 ID，用 --video-ids=ID,ID")
    parser.add_argument("--channel-id", default=os.environ.get("YOUTUBE_CHANNEL_ID"), help="默认使用唯一授权频道")
    args = parser.parse_args(argv)
    yesterday = datetime.now(PACIFIC).date() - ONE_DAY
    end = args.end_date or yesterday
    ids = list(dict.fromkeys(args.video_ids.split(","))) if args.video_ids else []
    if end > yesterday or (args.since and args.since > end):
        parser.error("日期范围有误，截止日最晚为美西昨天")
    if args.since and ids:
        parser.error("--since 和 --video-ids 要分开查询")
    if any(not re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id) for video_id in ids):
        parser.error("视频 ID 应为 11 位字母、数字、连字符或下划线")
    try:
        result = collect(yt.YouTube(secret_dir()), end, ids, args.since, args.channel_id)
    except (yt.ApiError, WorkDirError, OSError) as exc:
        print(f"取数失败：{exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
