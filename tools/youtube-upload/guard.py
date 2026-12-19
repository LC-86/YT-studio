"""上传、改包、改定时共用的本地保护名单和频道锁。每次写入前复核已钉住的身份。"""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import sys
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import unquote

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'channel'))
from channel_config import active
from channel_pins import upload_conflict

CHANNEL = active()
YOUTUBE = CHANNEL.data['youtube']
LOCK = dict(channelId=YOUTUBE['channel_id'], handle=YOUTUBE['handle'], title=YOUTUBE['title'],
            forbiddenTitles=YOUTUBE['forbidden_titles'])
PROTECTED = [dict(episode=r['episode'], slug=r['slug'], aliases=r['aliases'], videoId=r['video_id'])
             for r in CHANNEL.protected]
POSTPUBLISH_ALLOW = Path(CHANNEL.data['postpublish']['allow'])
POSTPUBLISH_COMMENTS = Path(CHANNEL.data['postpublish']['comments'])


class GuardError(RuntimeError):
    pass


class WrongChannel(GuardError):
    code = 18
    reason = "E_WRONG_CHANNEL_LOCK"

    def __init__(self):
        super().__init__(f"{self.reason}：授权频道或清单与频道锁不符")


class ProtectedEpisode(GuardError):
    code = 19
    reason = "E_PROTECTED_EPISODE"

    def __init__(self):
        super().__init__(f"{self.reason}：受保护期，拒绝写入")


def assert_baseline():
    try:
        issue = upload_conflict(CHANNEL)
    except (sqlite3.Error, OSError, KeyError, ValueError) as exc:
        raise WrongChannel() from exc
    if issue:
        raise ProtectedEpisode() if issue[0] == 19 else WrongChannel()


def assert_handle(handle: str) -> None:
    assert_baseline()
    if not isinstance(handle, str) or handle.lower() != LOCK["handle"].lower():
        raise WrongChannel()


def assert_channel(api, handle: str = LOCK["handle"]) -> str:
    assert_handle(handle)
    result = api.get("channels", part="id,snippet", mine="true")
    items = result.get("items")
    if (not isinstance(items, list) or len(items) != 1 or result.get("nextPageToken")
            or result.get("pageInfo", {}).get("totalResults", 1) != 1):
        raise WrongChannel()
    item = items[0]
    if not isinstance(item, dict) or item.get("id") != LOCK["channelId"]:
        raise WrongChannel()
    snippet = item.get("snippet")
    if not isinstance(snippet, dict):
        raise WrongChannel()
    assert_handle(snippet.get("customUrl"))
    title = snippet.get("title")
    if not isinstance(title, str) or not title.strip() or title.strip().casefold() in {
            name.casefold() for name in LOCK["forbiddenTitles"]}:
        raise WrongChannel()
    return LOCK["channelId"]


def assert_uploaded(video: dict) -> None:
    snippet = video.get("snippet")
    if not isinstance(snippet, dict) or snippet.get("channelId") != LOCK["channelId"]:
        raise WrongChannel()


def _references(value):
    # 只看身份和路径，不把标题、标签、时间、分类 ID 等普通业务数据误认成期号。
    if isinstance(value, dict):
        for key, child in value.items():
            if isinstance(child, dict) or key.replace("_", "").casefold() in {
                "episode", "episodeid", "episodenumber", "episodeno", "number", "slug", "alias", "aliases",
                "episodeslug", "videoid", "id", "file", "thumbnail", "path", "key", "checksums", "session",
            }:
                yield from _references(child)
            elif isinstance(child, list):
                for entry in child:
                    if isinstance(entry, dict):
                        yield from _references(entry)
    elif isinstance(value, (list, tuple)):
        for child in value:
            yield from _references(child)
    elif value is not None:
        yield unicodedata.normalize("NFKC", unquote(str(value))).casefold()
        if isinstance(value, Path):
            yield unicodedata.normalize("NFKC", str(value.resolve())).casefold()


def _matches(text: str, row: dict) -> bool:
    if any(name.casefold() in text for name in (row["videoId"], row["slug"], *row["aliases"])):
        return True
    # ep014、episode-14、14-xxx、state-14.json、第 14 期和目录分量；不误伤 ep140。
    prefix = r"(?:^|[/\\,#]|\bstate-|(?<![a-z0-9])(?:ep(?:isode)?|e|第)[\s_#.-]*)"
    return bool(re.search(prefix + rf"0*{row['episode']}(?![a-z0-9])", text.strip()))


def assert_writable(*refs, halt_video_id: str | None = None, include_protected: bool = False,
                    confirm_video_id: str | None = None) -> None:
    """命中多种身份时全部必须指向同一个、被明确确认的叫停对象。"""
    assert_baseline()
    for text in _references((*refs, halt_video_id)):
        for row in PROTECTED:
            if _matches(text, row) and not (include_protected and halt_video_id == confirm_video_id == row["videoId"]):
                raise ProtectedEpisode()


class WritePermit:
    """底层请求只接收已核对身份的写操作，新增写方法漏接保护时默认拒绝。"""
    def __init__(self, target, *refs, session: str | None = None, **confirmation):
        assert_writable(target, *refs, session, **confirmation)
        self.session = session
        self.halt_id = confirmation.get("halt_video_id") if confirmation.get("include_protected") else None

    def check_update(self, data: bytes | None, *, status: bool) -> None:
        body = _request_object(data)
        part = "status" if status else "snippet"
        if (set(body) != {"id", part}
                or not isinstance(body[part], dict) or not isinstance(body["id"], str)):
            raise ProtectedEpisode()
        if (status and self.halt_id == body["id"] and body[part].get("privacyStatus") == "private"
                and "publishAt" not in body[part]):
            assert_writable(body[part])
        else:
            assert_writable(body)


def _unique_fields(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ProtectedEpisode()
    return result


def _request_object(data: bytes | None) -> dict:
    try:
        obj = json.loads(data, object_pairs_hook=_unique_fields)
    except (ValueError, TypeError) as exc:
        raise ProtectedEpisode() from exc
    if not isinstance(obj, dict):
        raise ProtectedEpisode()
    return obj


def check_upload_metadata(data: bytes | None, *, caption: bool) -> None:
    if caption:
        # insert_caption 的第一个 multipart 分段是单行 JSON；不读取后面的字幕内容。
        data = (data or b"").partition(b"\r\n\r\n")[2].partition(b"\r\n")[0]
    assert_writable(_request_object(data))


def _approval(path: Path | None, video_id: str, action: str) -> dict:
    # 收尾只认当前频道指定的逐期授权，不要求目标已被禁止普通写入。
    try:
        if path is None or Path(path).resolve(strict=True) != POSTPUBLISH_ALLOW:
            raise ProtectedEpisode()
        rows = json.loads(POSTPUBLISH_ALLOW.read_text(encoding="utf-8"), object_pairs_hook=_unique_fields)
        row, = (r for r in rows if r["video_id"] == video_id)
        episode, actions = row["episode"], row["actions"]
        if (type(episode) is not int or episode <= 0 or sum(r["episode"] == episode for r in rows) != 1
                or not isinstance(actions, list) or action not in actions
                or not set(actions) <= {"playlistItems.insert", "commentThreads.insert"}):
            raise ProtectedEpisode()
        # 保护名单不授予权限，只拒绝与已保护身份冲突的配置（错期、换 ID 或歧义）。
        matches = [(r["episode"], r["videoId"]) for r in PROTECTED
                   if r["episode"] == episode or r["videoId"] == video_id]
        if matches and matches != [(episode, video_id)]:
            raise ProtectedEpisode()
        return row
    except (OSError, ValueError, TypeError, KeyError) as exc:
        raise ProtectedEpisode() from exc


@dataclass(frozen=True)
class PostpublishPermit:
    """仅用于一次公开后收尾请求，不能充当普通写许可或叫停确认。"""
    video_id: str
    action: str
    allow_path: Path | None
    playlist_id: str | None = None
    comment: str | None = None

    def request(self, api: str) -> tuple[str, bytes]:
        if type(self.video_id) is not str or not self.video_id or type(self.action) is not str:
            raise ProtectedEpisode()
        if self.action == "playlistItems.insert" and self.comment is None:
            if not isinstance(self.playlist_id, str) or not self.playlist_id:
                raise ProtectedEpisode()
            resource = "playlistItems"
            snippet = {"playlistId": self.playlist_id,
                       "resourceId": {"kind": "youtube#video", "videoId": self.video_id}}
        elif self.action == "commentThreads.insert" and self.playlist_id is None:
            if not isinstance(self.comment, str) or not self.comment.strip():
                raise ProtectedEpisode()
            resource = "commentThreads"
            text = self.comment.replace("\r\n", "\n").strip()
            snippet = {"channelId": LOCK["channelId"], "videoId": self.video_id,
                       "topLevelComment": {"snippet": {"textOriginal": text}}}
        else:
            raise ProtectedEpisode()
        return f"{api}/{resource}?part=snippet", json.dumps({"snippet": snippet}).encode()

    def check(self, api: str, method: str, url: str, data: bytes | None) -> None:
        # 逐字节比对重建的唯一请求，连多余字段、重复 JSON 键、额外查询参数都不能夹带。
        if (method != "POST" or type(url) is not str or type(data) is not bytes
                or (url, data) != self.request(api)):
            raise ProtectedEpisode()
        assert_baseline()
        row = _approval(self.allow_path, self.video_id, self.action)
        snippet = json.loads(data)["snippet"]
        if self.action == "playlistItems.insert":
            if snippet["playlistId"] != row.get("playlist_id"):
                raise ProtectedEpisode()
        else:
            text = snippet["topLevelComment"]["snippet"]["textOriginal"]
            try:
                digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
            except UnicodeEncodeError as exc:
                raise ProtectedEpisode() from exc
            if digest != row.get("comment_sha256"):
                raise ProtectedEpisode()
