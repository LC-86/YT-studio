"""上传清单（期目录 publish/upload.json）→ YouTube Data API 请求体，以及上传前的核对。不联网。"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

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
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def check_publish_at(video: dict, now: datetime | None = None) -> None:
    """publishAt 过了，YouTube 会立刻公开；开传时离现在不到 45 分钟就停下（给上传留时间，传完至少还剩约 30 分钟）。"""
    now = now or datetime.now(timezone.utc)
    if parse_time(video["publishAt"]) < now + timedelta(minutes=45):
        raise ManifestError(f"{video['key']}：定时公开时间 {video['publishAt']} 已过或不到 45 分钟，先定新时间")


def insert_request(manifest: dict, video: dict) -> dict:
    """videos.insert 要提交的内容。一律私享 + 定时公开。"""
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
                "publishAt": video["publishAt"],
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


def compare(manifest: dict, video: dict, got: dict, inserted: dict) -> list[tuple[str, object, object, bool]]:
    """（字段, 清单值, 回读值, 是否一致）。containsSyntheticMedia 回读接口不返回，用上传时的返回值比。"""
    rows = []
    for part, fields in insert_request(manifest, video)["body"].items():
        for name, want in fields.items():
            source = inserted if name == "containsSyntheticMedia" else got
            have = source.get(part, {}).get(name)
            if name == "tags":
                matched = have is not None and sorted(map(str.lower, have)) == sorted(map(str.lower, want))
            elif name == "publishAt":
                matched = have is not None and parse_time(have) == parse_time(want)
            else:
                matched = have == want
            rows.append((f"{part}.{name}", want, have, matched))
    return rows
