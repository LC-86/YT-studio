"""上传清单（期目录 publish/upload.json）→ YouTube Data API 请求体，以及上传前的核对。不联网。"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

BJ = ZoneInfo("Asia/Shanghai")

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


def compare(manifest: dict, video: dict, got: dict, inserted: dict) -> list[tuple[str, object, object, bool]]:
    """（字段, 清单值, 回读值, 是否一致）。containsSyntheticMedia 回读接口不返回，用上传时的返回值比。"""
    rows = []
    body = insert_request(manifest, video)["body"]
    body["snippet"].setdefault("tags", [])  # 无标签时也要防止回读多出标签。
    for part, fields in body.items():
        for name, want in fields.items():
            source = inserted if name == "containsSyntheticMedia" else got
            have = source.get(part, {}).get(name)
            if name == "description":
                matched = isinstance(have, str) and _description(have) == _description(want)
            elif name == "title":
                matched = isinstance(have, str) and have.strip() == want.strip()
            elif name == "tags":
                have = got.get("snippet", {}).get("tags", [])
                matched = (isinstance(have, list) and all(isinstance(tag, str) for tag in have)
                           and list(map(str.strip, have)) == list(map(str.strip, want)))
            elif name == "publishAt":
                want, have = bj_time(want), bj_time(have)
                matched = have == want
            else:
                matched = have == want
            rows.append((f"{part}.{name}", want, have, matched))
    if not video.get("publishAt"):
        have = bj_time(got.get("status", {}).get("publishAt"))
        rows.append(("status.publishAt", None, have, not have))
    return rows


def thumbnail_check(video: dict, got: dict, done: dict) -> tuple[bool, str] | None:
    """清单填了 thumbnail 的，封面换上了没有：（是否换上, 说明）。没填的返回 None。

    换封面时 thumbnails.set 回了一套各档地址（Shorts 多一档 1080×1920 的 shortsAspectRatio，自动截帧没有这一档）。
    回读要有同样的各档；还私享时地址也要和那次回的一样（地址带签名，自动截帧的地址也会随时间变，不能拿“变没变”当证据）。
    """
    if not video.get("thumbnail"):
        return None
    if "thumbnail" not in done:
        return False, "上传状态里没有 thumbnails.set 的记录"
    sizes = (done["thumbnail"].get("items") or [{}])[0]
    if not sizes or not all(t.get("url") for t in sizes.values()):
        return False, "上传状态缺少换封面时的缩略图地址"
    now = got.get("snippet", {}).get("thumbnails", {})
    sar = now.get("shortsAspectRatio")
    shape = f"shortsAspectRatio {sar.get('width')}×{sar.get('height')}" if sar else "没有 shortsAspectRatio"
    missing = sorted(set(sizes) - set(now))
    if missing:
        return False, f"回读少了 {'、'.join(missing)}（{shape}）"
    if got.get("status", {}).get("privacyStatus") == "private":
        stale = sorted(n for n, t in sizes.items() if now[n].get("url") != t.get("url"))
        if stale:
            return False, f"{'、'.join(stale)} 的地址和换封面时回的不一样（{shape}）"
        return True, f"{len(sizes)} 档地址都和换封面时回的一样（{shape}）"
    return True, f"{len(sizes)} 档都在，已不是私享，地址不再比（{shape}）"
