"""上传、改包、改定时共用的本地保护名单和频道锁。只认随代码入库的配置。"""
from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path
from urllib.parse import unquote

HERE = Path(__file__).resolve().parent
LOCK = json.loads((HERE / "channel_lock.json").read_text())
PROTECTED = json.loads((HERE / "protected.json").read_text())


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


def assert_handle(handle: str) -> None:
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
    for text in _references((*refs, halt_video_id)):
        for row in PROTECTED:
            if _matches(text, row) and not (include_protected and halt_video_id == confirm_video_id == row["videoId"]):
                raise ProtectedEpisode()


class WritePermit:
    """底层请求只接收已核对身份的写操作，新增写方法漏接保护时默认拒绝。"""
    def __init__(self, target, *refs, **confirmation):
        assert_writable(target, *refs, **confirmation)
