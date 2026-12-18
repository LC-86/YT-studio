#!/usr/bin/env python3
"""应急撤定时：halt.py --video-id ID，或 halt.py --episode SLUG [--only long]。"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path

import guard
import manifest as mf
import youtube_api as yt


def add_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--video-id", help="要叫停的视频 ID")
    parser.add_argument("--episode", help="state-<slug>.json 的期名")
    parser.add_argument("--include-protected", action="store_true", help="仅应急叫停可用，还要确认精确视频 ID")
    parser.add_argument("--confirm-video-id", help="应急叫停确认的视频 ID")


def states(directory: Path, episode: str | None = None):
    for path in sorted(directory.glob("state-*.json")):
        if episode and path.name != f"state-{episode}.json":
            continue
        state = json.loads(path.read_text())
        for key, done in state.items():
            if isinstance(done, dict) and done.get("video", {}).get("id"):
                yield path, state, key, done["video"]


def list_schedule(directory: Path) -> list[dict]:
    rows = []
    for path, _, _, video in states(directory):
        status = video.get("status", {})
        if status.get("publishAt"):
            rows.append({"episode": path.stem.removeprefix("state-"), "videoId": video["id"],
                         "privacyStatus": status.get("privacyStatus"), "publishAt_bj": mf.bj_time(status["publishAt"])})
    return sorted(rows, key=lambda row: row["publishAt_bj"])


def run(args, directory: Path) -> int:
    video_id, episode = args.video_id, args.episode
    manifest = {}
    receipt = {"verified_private": False, "prev_publish_at_bj": None}
    confirmation = {"include_protected": args.include_protected, "confirm_video_id": args.confirm_video_id}
    try:
        # 先查输入，定位到状态文件后再按实际 ID 核对，避免用甲的确认叫停乙。
        candidate = video_id or args.confirm_video_id
        guard.assert_writable(args.manifest, episode, args.only, halt_video_id=candidate, **confirmation)
        if args.manifest:
            manifest = json.loads(args.manifest.read_text())
            guard.assert_writable(manifest, halt_video_id=candidate, **confirmation)
            guard.assert_handle(manifest.get("channelHandle"))
            if episode and episode != manifest["episode"]:
                raise mf.ManifestError("清单与指定期名不符")
            episode = manifest["episode"]
        if not episode and not video_id:
            raise mf.ManifestError("需要清单、--episode 或 --video-id")
        matches = []
        for path, state, key, video in states(directory, episode):
            if video_id and video_id != video["id"]:
                continue
            if (args.only or not video_id) and key != (args.only or "long"):
                continue
            matches.append((path, state, video))
        if len(matches) > 1 or (not matches and (episode or args.only)):
            raise mf.ManifestError("上传状态未唯一匹配，请核对期名和视频 ID")
        uploaded = {}
        if matches:
            path, state, video = matches[0]
            video_id = video["id"]
            guard.assert_writable(args.manifest, manifest, episode, args.only, path, state,
                                  halt_video_id=video_id, **confirmation)
            uploaded = video.get("status", {})
            if "channelId" in video.get("snippet", {}):
                guard.assert_uploaded(video)
        if args.confirm_video_id is not None and args.confirm_video_id != video_id:
            raise guard.ProtectedEpisode()
        if not re.fullmatch(r"[\w-]+", video_id, re.ASCII):
            raise mf.ManifestError("视频 ID 格式不正确")
        before, current = yt.YouTube(directory).unschedule(video_id, manifest, uploaded, **confirmation)
        receipt.update(verified_private=True, prev_publish_at_bj=mf.bj_time(before.get("publishAt")))
        if matches:
            video["status"] = current
            yt.write_private(path, state)
        code, status = 0, "STOPPED" if before.get("publishAt") else "ALREADY_PRIVATE"
    except guard.GuardError as exc:
        code, status = exc.code, exc.reason
    except yt.AlreadyPublic:
        code, status = 1, "E_ALREADY_PUBLIC"
    except (yt.ApiError, mf.ManifestError, OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        code, status = 1, "STOP_UNCONFIRMED"
        receipt["reason"] = str(exc) if isinstance(exc, (yt.ApiError, mf.ManifestError)) else type(exc).__name__
    receipt.update(status=status, videoId=video_id, acted_at_bj=datetime.now(mf.BJ).isoformat(timespec="seconds"),
                   studio_url=f"https://studio.youtube.com/video/{video_id}/edit" if video_id else "https://studio.youtube.com/")
    if code == 0:
        try:
            yt.write_private(directory / "kill-receipt.json", receipt)
        except OSError:
            receipt["reason"] = "回执写入失败"
            code = 1
    print(json.dumps(receipt, ensure_ascii=False))
    return code


def main(argv=None) -> int:
    import upload
    return upload.main(["--halt", *(sys.argv[1:] if argv is None else argv)])


if __name__ == "__main__":
    sys.exit(main())
