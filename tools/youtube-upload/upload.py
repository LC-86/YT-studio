#!/usr/bin/env python3
"""按上传清单把一期传到 YouTube（私享 + 定时公开）。用法见同目录 README.md。"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "workdir")]

import manifest as mf  # noqa: E402
import youtube_api as yt  # noqa: E402
from workroot import WorkDirError, require_disk  # noqa: E402

SECRET_DIR = "/Volumes/MySSD/80-Runtime/secrets/youtube"
MEDIA_ROOT = "/Volumes/MySSD/10-Projects/apps/YT-studio/YT-studio/samples/raychui/channel-media"


def secret_dir() -> Path:
    path = require_disk(os.environ.get("YOUTUBE_SECRET_DIR") or SECRET_DIR)
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    return path


def dry_run(manifest: dict) -> None:
    print(f"# 只打印，不联网。目标频道 {manifest['channelHandle']}")
    for video in manifest["videos"]:
        request = mf.insert_request(manifest, video)
        print(f"\n===== {video['key']} =====")
        print(f"videos.insert（可续传） 文件：{video['file']}")
        print(json.dumps(request, ensure_ascii=False, indent=2))
        print(f"thumbnails.set：{video.get('thumbnail') or '不设'}")
        captions = mf.caption_request(video, "<上传后的视频 ID>")
        if captions:
            print(f"captions.insert 文件：{video['captions']['file']}")
            print(json.dumps(captions, ensure_ascii=False, indent=2))
        else:
            print("captions.insert：不传")


def check_channel(api: yt.YouTube, handle: str) -> str:
    """传错频道撤不回来：授权到的频道不是清单里那个就停。"""
    items = api.get("channels", part="snippet", mine="true").get("items", [])
    found = [(i["snippet"]["title"], i["snippet"].get("customUrl", "")) for i in items]
    if len(found) != 1 or found[0][1].lower() != handle.lower():
        raise mf.ManifestError(f"授权到的频道是 {found or '空'}，不是 {handle}。重新运行 --auth 并选对频道")
    return f"{found[0][0]}（{found[0][1]}）"


def upload(manifest: dict, episode_dir: Path, media_root: Path, state_path: Path, only: str | None) -> None:
    api = yt.YouTube(state_path.parent)
    print("频道：" + check_channel(api, manifest["channelHandle"]))
    state = json.loads(state_path.read_text()) if state_path.is_file() else {}
    save = lambda: yt.write_private(state_path, state)  # noqa: E731
    for video in manifest["videos"]:
        if only and video["key"] != only:
            continue
        done = state.setdefault(video["key"], {})
        path = media_root / video["file"]
        if "video" not in done:
            mf.check_publish_at(video)
            if "session" not in done:
                request = mf.insert_request(manifest, video)
                done["session"] = api.start_upload(request["query"], request["body"], path.stat().st_size)
                save()
            print(f"{video['key']}：上传 {path.name}")
            # 会话过期时这里报错并停下：先到 Studio 看有没有传成，再删状态里的 session，免得传两遍
            done["video"] = api.send_file(done["session"], path)
            save()
        video_id = done["video"]["id"]
        print(f"{video['key']}：视频 ID {video_id}  https://studio.youtube.com/video/{video_id}/edit")
        if video.get("thumbnail") and "thumbnail" not in done:
            done["thumbnail"] = api.set_thumbnail(video_id, media_root / video["thumbnail"])
            save()
            print(f"{video['key']}：缩略图已设")
        captions = mf.caption_request(video, video_id)
        if captions and "captions" not in done:
            done["captions"] = api.insert_caption(captions, episode_dir / video["captions"]["file"])
            save()
            print(f"{video['key']}：字幕已传")


def verify(manifest: dict, state_path: Path) -> bool:
    """回读每条视频，和清单逐项比对。"""
    api = yt.YouTube(state_path.parent)
    print("频道：" + check_channel(api, manifest["channelHandle"]))
    state = json.loads(state_path.read_text()) if state_path.is_file() else {}
    ok = True
    for video in manifest["videos"]:
        done = state.get(video["key"], {})
        if "video" not in done:
            print(f"\n{video['key']}：还没上传")
            ok = False
            continue
        video_id = done["video"]["id"]
        items = api.get("videos", part=mf.INSERT_PARTS + ",processingDetails", id=video_id)["items"]
        if not items:
            print(f"\n{video['key']}：{video_id} 读不到")
            ok = False
            continue
        got = items[0]
        print(f"\n===== {video['key']} {video_id} =====")
        for name, want, have, matched in mf.compare(manifest, video, got, done["video"]):
            ok &= matched
            print(f"{'一致' if matched else '不一致'}  {name}" + ("" if matched else f"：清单 {want!r}，回读 {have!r}"))
        status = got["status"]
        print(f"uploadStatus={status.get('uploadStatus')} privacyStatus={status.get('privacyStatus')}"
              f" publishAt={status.get('publishAt')}")
        for key in ("failureReason", "rejectionReason"):
            if key in status:
                print(f"{key}={status[key]}")
        print(f"processingDetails={json.dumps(got.get('processingDetails'), ensure_ascii=False)}")
        if video.get("captions"):
            tracks = api.get("captions", part="snippet", videoId=video_id)["items"]
            print("字幕轨：" + json.dumps(
                [{k: t["snippet"].get(k) for k in ("language", "trackKind", "status", "failureReason")} for t in tracks],
                ensure_ascii=False))
    return ok


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, nargs="?", help="期目录 publish/upload.json")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="只打印请求体，不联网")
    mode.add_argument("--auth", action="store_true", help="打印授权链接，等本人同意")
    mode.add_argument("--check", action="store_true", help="只核对文件校验值和定时时间，不联网")
    mode.add_argument("--verify", action="store_true", help="回读并比对")
    parser.add_argument("--only", help="只传清单里这一条（long、s1……）")
    parser.add_argument("--media-root", type=Path,
                        default=Path(os.environ.get("RAYCHUI_MEDIA_ROOT") or MEDIA_ROOT))
    args = parser.parse_args(argv)
    try:
        if args.auth:
            yt.authorize(secret_dir(), say=lambda url: print(url, flush=True))
            print("授权完成")
            return 0
        if not args.manifest:
            parser.error("要给上传清单")
        manifest = mf.load(args.manifest)
        episode_dir = args.manifest.resolve().parent.parent
        if args.dry_run:
            dry_run(manifest)
            return 0
        if args.verify:
            return 0 if verify(manifest, secret_dir() / f"state-{manifest['episode']}.json") else 1
        require_disk(args.media_root)
        print("\n".join(mf.check_files(manifest, episode_dir, args.media_root)))
        if args.check:
            for video in manifest["videos"]:
                mf.check_publish_at(video)
            return 0
        upload(manifest, episode_dir, args.media_root, secret_dir() / f"state-{manifest['episode']}.json", args.only)
        return 0
    except (mf.ManifestError, yt.ApiError, WorkDirError) as e:
        print(f"错误：{e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
