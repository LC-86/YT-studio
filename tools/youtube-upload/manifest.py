"""上传清单（期目录 publish/upload.json）→ YouTube Data API 请求体，以及上传前的核对。不联网。"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from guard import CHANNEL

BJ = ZoneInfo(CHANNEL.data['schedule']['timezone'])

INSERT_PARTS = "snippet,status,paidProductPlacementDetails"


class ManifestError(RuntimeError):
    """清单或文件不对。消息可以直接给人看。"""


def load(path: Path) -> dict:
    manifest = json.loads(path.read_text(encoding="utf-8"))
    for video in manifest["videos"]:
        _check_text(video)
    return manifest


def _check_text(video: dict) -> None:
    key, title, description = video["key"], video["title"], video["description"]
    if len(title) > 100:
        raise ManifestError(f"{key}：标题超过 100 个字符")
    if len(description.encode()) > 5000:
        raise ManifestError(f"{key}：描述超过 5000 字节")
    if set("<>") & set(title + description):
        raise ManifestError(f"{key}：标题或描述里有 < >")
    if tag_length(video.get("tags", [])) > 500:
        raise ManifestError(f"{key}：标签超过 500 个字符")


def tag_length(tags: list[str]) -> int:
    """YouTube 的算法：分隔逗号算 1 个字符，含空格的标签另加两个引号。"""
    return sum(len(t) + (2 if " " in t else 0) for t in tags) + max(len(tags) - 1, 0)


def parse_time(value: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as e:
        raise ManifestError("时间看不懂") from e
    if parsed.tzinfo is None:
        raise ManifestError("时间要带时区（例如 2026-12-08T03:00:00+08:00）")
    return parsed.astimezone(BJ)


def bj_time(value: str | None) -> str | None:
    return parse_time(value).isoformat() if value else None


def check_publish_at(video: dict, now: datetime | None = None) -> None:
    """publishAt 过了，YouTube 会立刻公开；开传时离现在不到 45 分钟就停下（给上传留时间，传完至少还剩约 30 分钟）。"""
    now = now or datetime.now(BJ)
    if video.get("publishAt") and parse_time(video["publishAt"]) < now + timedelta(minutes=45):
        raise ManifestError(f"{video['key']}：定时公开时间 {bj_time(video['publishAt'])} 已过或不到 45 分钟，先定新时间")


# videos.update 的 status 里能写的字段（publishAt 另算）
WRITABLE_STATUS = ("privacyStatus", "license", "embeddable", "publicStatsViewable",
                   "selfDeclaredMadeForKids", "containsSyntheticMedia")


def utc_time(value: str) -> str:
    """带时区的 ISO 8601 → UTC 的 …Z 写法；没写时区就报错。"""
    return parse_time(value).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def status_update(manifest: dict, current: dict, uploaded: dict, publish_at: str | None) -> dict:
    """改定时用的完整 status：照抄现有的可写字段，publish_at 为 None 时去掉定时。已公开的拒绝。

    videos.list 不返回 containsSyntheticMedia，用上传（或上次修改）时返回的值，再不行用清单的。
    """
    if current.get("privacyStatus") != "private":
        raise ManifestError(f"这条现在是 {current.get('privacyStatus')}，只能改还没公开的私享视频")
    known = {**manifest.get("settings", {}), **uploaded, **current}
    status = {name: known[name] for name in WRITABLE_STATUS if name in known}
    if publish_at:
        status["publishAt"] = utc_time(publish_at)
    return status


def caption_exists(video: dict, tracks: list[dict]) -> dict | None:
    """同语言同名的正式字幕轨（自动字幕不算）。"""
    want = video["captions"]
    for track in tracks:
        s = track["snippet"]
        if (s.get("trackKind", "").lower() != "asr" and s.get("language", "").lower() == want["language"].lower()
                and s.get("name", "") == want["name"]):
            return track
    return None


def insert_request(manifest: dict, video: dict) -> dict:
    """videos.insert 一律私享，只有显式给了时间才带定时。"""
    s = manifest["settings"]
    snippet = {
        "title": video["title"],
        "description": video["description"],
        "categoryId": s["categoryId"],
        "defaultLanguage": s["defaultLanguage"],
        "defaultAudioLanguage": s["defaultAudioLanguage"],
    }
    if video.get("tags"):
        snippet["tags"] = video["tags"]
    return {
        "query": {"part": INSERT_PARTS, "notifySubscribers": "true" if s["notifySubscribers"] else "false"},
        "body": {
            "snippet": snippet,
            "status": {
                "privacyStatus": "private",
                **({"publishAt": utc_time(video["publishAt"])} if video.get("publishAt") else {}),
                "license": s["license"],
                "embeddable": s["embeddable"],
                "selfDeclaredMadeForKids": s["selfDeclaredMadeForKids"],
                "containsSyntheticMedia": s["containsSyntheticMedia"],
            },
            "paidProductPlacementDetails": {"hasPaidProductPlacement": s["hasPaidProductPlacement"]},
        },
    }


def caption_request(video: dict, video_id: str) -> dict | None:
    captions = video.get("captions")
    if not captions:
        return None
    return {"snippet": {"videoId": video_id, "language": captions["language"], "name": captions["name"], "isDraft": False}}


def sha256_of(path: Path) -> str:
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def expected_checksums(manifest: dict, episode_dir: Path) -> dict[str, str]:
    """大文件库相对路径 → 应有的 SHA-256（期目录的 media.sha256，加清单里直接写的）。"""
    sums: dict[str, str] = {}
    for name in manifest["checksums"]:
        for line in (episode_dir / name).read_text(encoding="utf-8").splitlines():
            if line.strip():
                digest, path = line.split(maxsplit=1)
                sums[path] = digest
    sums.update({v["file"]: v["sha256"] for v in manifest["videos"] if "sha256" in v})
    return sums


def check_files(manifest: dict, episode_dir: Path, media_root: Path) -> list[str]:
    """核对要上传的每个文件；返回一行一个的结果，有不一致就报错。"""
    sums = expected_checksums(manifest, episode_dir)
    done = []
    for video in manifest["videos"]:
        for name in filter(None, (video["file"], video.get("thumbnail"))):
            path = media_root / name
            if name not in sums:
                raise ManifestError(f"没有登记校验值：{name}")
            if not path.is_file():
                raise ManifestError(f"文件不存在：{path}")
            if sha256_of(path) != sums[name]:
                raise ManifestError(f"校验值不一致：{path}")
            done.append(f"OK  {sums[name]}  {name}")
        if video.get("captions") and not (episode_dir / video["captions"]["file"]).is_file():
            raise ManifestError(f"字幕不存在：{video['captions']['file']}")
    return done


def duration_seconds(value: str) -> int:
    """YouTube contentDetails.duration 的整秒 ISO 8601，包括暂态 P0D、PT0S。"""
    match = re.fullmatch(r"P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?", value)
    if not match or value == "P" or value.endswith("T"):
        raise ManifestError("时长格式无效")
    d, h, m, s = (int(x or 0) for x in match.groups())
    return ((d * 24 + h) * 60 + m) * 60 + s


def _description(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n").rstrip()


def _tags(tags: list[str]) -> list[str]:
    # 处理完成后可能重排；保留重复次数、内部空白及标点。
    return sorted(tag.strip().casefold() for tag in tags)


def compare(manifest: dict, video: dict, got: dict, inserted: dict) -> list[tuple[str, object, object, bool]]:
    """（字段, 清单值, 回读值, 是否一致）。只规范化比较值，不改请求体或清单。"""
    rows = []
    body = insert_request(manifest, video)["body"]
    body["snippet"].setdefault("tags", [])  # 无标签时也要防止回读多出标签。
    if "publicStatsViewable" in manifest["settings"]:
        body["status"]["publicStatsViewable"] = manifest["settings"]["publicStatsViewable"]
    for part, fields in body.items():
        for name, want in fields.items():
            have = got.get(part, {}).get(name)
            if name == "description":
                matched = isinstance(have, str) and _description(have) == _description(want)
            elif name == "title":
                matched = isinstance(have, str) and have.strip() == want.strip()
            elif name == "tags":
                have = got.get("snippet", {}).get("tags", [])
                matched = (all(isinstance(tags, list) and all(isinstance(t, str) for t in tags) for tags in (want, have))
                           and _tags(have) == _tags(want))
            elif name == "categoryId":
                matched = (type(have) in (str, int) and str(have) == str(want)
                           and re.fullmatch(r"[0-9]+", str(have)) is not None)
            elif name in ("defaultLanguage", "defaultAudioLanguage"):
                matched = isinstance(have, str) and have.isascii() and have.lower() == want.lower()
            elif name == "containsSyntheticMedia":
                # videos.list 通常省略；若返回，则回读和写入回执都必须与声明一致。
                saved = inserted.get("status", {}).get(name)
                have = got.get(part, {}).get(name, saved)
                matched = isinstance(want, bool) and saved is want and have is want
            elif name == "publishAt":
                want, have = bj_time(want), bj_time(have)
                matched = have == want
            else:
                matched = type(have) is type(want) and have == want  # JSON 布尔值不能用 0/1 代替
            rows.append((f"{part}.{name}", want, have, matched))
    if not video.get("publishAt"):
        have = got.get("status", {}).get("publishAt")
        rows.append(("status.publishAt", None, bj_time(have) if have else have, have is None))
    return rows


def _valid_thumbnail(item: dict, video_id: str) -> bool:
    """只检查元数据，不访问签名地址。default.jpg 也可指自定义封面，1/2/3 才是指定截帧。"""
    if not isinstance(item, dict):
        return False
    for key in ("width", "height"):
        if key in item and (type(item[key]) is not int or item[key] <= 0):
            return False
    url = item.get("url")
    if not isinstance(url, str) or not url.isprintable() or any(c.isspace() for c in url):
        return False
    try:
        parsed = urlsplit(url)
        if (parsed.scheme != "https" or not parsed.hostname or parsed.username is not None
                or parsed.port not in (None, 443) or not parsed.path.strip("/")):
            return False
    except ValueError:
        return False
    parts = parsed.path.strip("/").split("/")
    if parts[0] in ("vi", "vi_webp") and (len(parts) < 3 or parts[1] != video_id):
        return False
    return not re.fullmatch(r"(?:hq|mq|sd|maxres)?[123]\.(?:jpe?g|webp)", parts[-1], re.I)


def thumbnail_check(video: dict, got: dict, done: dict, media_root: Path | None = None) -> tuple[bool, str] | None:
    """thumbnails.set 成功回执 + 回读档位。签名重发不影响判断，不宣称核过线上像素。"""
    if not video.get("thumbnail"):
        return None
    if "thumbnail" not in done:
        return False, "上传状态里没有 thumbnails.set 的记录"
    receipt = done["thumbnail"]
    video_id = done.get("video", {}).get("id")
    if (not video_id or got.get("id", video_id) != video_id or not isinstance(receipt, dict)
            or "error" in receipt or receipt.get("videoId", video_id) != video_id
            or receipt.get("status") in ("failed", "rejected", "error")
            or not isinstance(receipt.get("items"), list) or len(receipt["items"]) != 1):
        return False, "thumbnails.set 回执无效或视频 ID 不一致"
    sizes = receipt["items"][0]
    if (not isinstance(sizes, dict) or not {"high", "standard", "maxres", "shortsAspectRatio"}.intersection(sizes)
            or not all(_valid_thumbnail(t, video_id) for t in sizes.values())):
        return False, "thumbnails.set 回执缺少有效高清或竖版档位"
    # 旧 state 只保存 API 原始回执；不能把今天的本地 SHA 冒充当时上传的 SHA。
    if "sha256" in receipt:
        path = media_root / video["thumbnail"] if media_root else None
        if not path or not path.is_file() or sha256_of(path) != receipt["sha256"]:
            return False, "本地封面缺失或与上传字节 SHA-256 不一致"
    now = got.get("snippet", {}).get("thumbnails")
    if not isinstance(now, dict) or not now:
        return False, "回读没有有效缩略图"
    if not all(_valid_thumbnail(t, video_id) for t in now.values()):
        return False, "回读缩略图无效、跨视频或指向自动截帧"
    sar = now.get("shortsAspectRatio")
    shape = f"shortsAspectRatio {sar.get('width')}×{sar.get('height')}" if sar else "没有 shortsAspectRatio"
    missing = sorted(set(sizes) - set(now))
    if missing:
        return False, f"回读少了 {'、'.join(missing)}（{shape}）"
    source = "上传字节 SHA-256 一致" if "sha256" in receipt else "历史回执无上传 SHA-256"
    return True, f"thumbnails.set 回执和 {len(sizes)} 档有效（{shape}；{source}；未核线上像素）"
