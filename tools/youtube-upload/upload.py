#!/usr/bin/env python3
"""按清单上传 YouTube 私享视频，管理定时、授权探活和应急叫停。"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "workdir")]

import guard  # noqa: E402
import halt  # noqa: E402
import manifest as mf  # noqa: E402
import token_preflight  # noqa: E402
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
    return api.assert_channel(handle)


def upload(manifest: dict, episode_dir: Path, media_root: Path, state_path: Path, only: str | None) -> None:
    state = json.loads(state_path.read_text()) if state_path.is_file() else {}
    guard.assert_writable(manifest, episode_dir, media_root, state_path, state, only)
    api = yt.YouTube(state_path.parent)
    print("频道：" + check_channel(api, manifest["channelHandle"]))
    save = lambda: yt.write_private(state_path, state)  # noqa: E731
    for video in manifest["videos"]:
        if only and video["key"] != only:
            continue
        done = state.setdefault(video["key"], {})
        path = media_root / video["file"]
        private_only = not video.get("publishAt")
        if "video" in done:
            saved = done["video"]
            if "channelId" in saved.get("snippet", {}):
                guard.assert_uploaded(saved)
            if private_only and saved.get("status", {}).get("publishAt"):
                raise mf.ManifestError("已有定时视频，需先叫停，不能当作纯私享上传")
        else:
            if "session" in done and private_only != done.get("privateOnly", False):
                raise mf.ManifestError("续传会话与本次定时模式不一致，请先在 Studio 核对")
            if "session" not in done:
                mf.check_publish_at(video)
                request = mf.insert_request(manifest, video)
                done["privateOnly"] = private_only
                done["session"] = api.start_upload(request["query"], request["body"], path.stat().st_size)
                save()
            print(f"{video['key']}：上传 {path.name}")
            # 续传时只有还要发数据才查定时时间：已经传完的，过了时间也要能把结果认回来
            saved = api.send_file(done["session"], path, before_send=lambda: mf.check_publish_at(video))
            status = saved.get("status", {})
            if status.get("publishAt"):
                status["publishAt"] = mf.bj_time(status["publishAt"])
            if private_only and (status.get("publishAt") or status.get("privacyStatus") != "private"):
                raise mf.ManifestError("上传返回状态不是纯私享，请到 Studio 核对")
            done["video"] = saved
            save()
        video_id = done["video"]["id"]
        print(f"{video['key']}：视频 ID {video_id}  https://studio.youtube.com/video/{video_id}/edit")
        if video.get("thumbnail") and "thumbnail" not in done:
            done["thumbnail"] = api.set_thumbnail(video_id, media_root / video["thumbnail"])
            save()
            print(f"{video['key']}：缩略图已设")
        captions = mf.caption_request(video, video_id)
        if captions and "captions" not in done:
            # 上次可能插进去了但回应没收到：先查，有就不再传
            track = mf.caption_exists(video, api.get("captions", part="snippet", videoId=video_id).get("items", []))
            done["captions"] = track or api.insert_caption(captions, episode_dir / video["captions"]["file"])
            save()
            print(f"{video['key']}：字幕" + ("已存在，跳过" if track else "已传"))


def change_schedule(manifest: dict, state_path: Path, key: str, publish_at: str | None) -> None:
    """改 publishAt（publish_at 为 None 时去掉定时，保持私享）。"""
    guard.assert_writable(manifest, state_path, key)
    guard.assert_handle(manifest.get("channelHandle"))
    video = next((v for v in manifest["videos"] if v["key"] == key), None)
    if not video:
        raise mf.ManifestError(f"清单里没有 {key}")
    if publish_at:
        mf.check_publish_at({**video, "publishAt": publish_at})
    state = json.loads(state_path.read_text()) if state_path.is_file() else {}
    guard.assert_writable(state)
    done = state.get(key, {})
    if "video" not in done:
        raise mf.ManifestError(f"{key}：上传状态里没有视频 ID")
    if "channelId" in done["video"].get("snippet", {}):
        guard.assert_uploaded(done["video"])
    video_id = done["video"]["id"]
    uploaded = done["video"].get("status", {})
    api = yt.YouTube(state_path.parent)
    if publish_at is None:
        current, result = api.unschedule(video_id, manifest, uploaded)
    else:
        if not publish_at:
            raise mf.ManifestError("改定时需要有效时间")
        print("频道：" + check_channel(api, manifest["channelHandle"]))
        current = api.video_status(video_id)
        status = mf.status_update(manifest, current, uploaded, publish_at)
        result = {**status, **api.update_status(video_id, status)["status"]}
        result["publishAt"] = mf.bj_time(result["publishAt"])
    done["video"]["status"] = result
    yt.write_private(state_path, state)
    print(f"{key}：{video_id} privacyStatus={result.get('privacyStatus')} publishAt={result.get('publishAt')}"
          f"（原来 {mf.bj_time(current.get('publishAt'))}）")
    print("记得同步改清单里的 publishAt，否则 --verify 会报不一致")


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
        thumb = mf.thumbnail_check(video, got, done)
        if thumb:
            ok &= thumb[0]
            print(f"{'已换上' if thumb[0] else '没换上'}  缩略图 {video['thumbnail']}：{thumb[1]}")
        status = got["status"]
        print(f"uploadStatus={status.get('uploadStatus')} privacyStatus={status.get('privacyStatus')}"
              f" publishAt={mf.bj_time(status.get('publishAt'))}")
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
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("manifest", type=Path, nargs="?", help="期目录 publish/upload.json")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="只打印请求体，不联网")
    mode.add_argument("--auth", action="store_true", help="打印授权链接，等本人同意")
    mode.add_argument("--check", action="store_true", help="只核对文件校验值和定时时间，不联网")
    mode.add_argument("--verify", action="store_true", help="回读并比对")
    mode.add_argument("--reschedule", metavar="时间", help="把 --only 那条改到这个时间公开（带时区的 ISO 8601）")
    mode.add_argument("--unschedule", action="store_true", help="去掉 --only 那条的定时，保持私享")
    mode.add_argument("--preflight", action="store_true", help="换票探活并核对频道，输出 JSON")
    mode.add_argument("--list-schedule", action="store_true", help="按北京时间列出本地已有排期")
    mode.add_argument("--halt", action="store_true", help="应急叫停，只撤私享视频的定时")
    halt.add_arguments(parser)
    parser.add_argument("--json", action="store_true", help="预检、排期、叫停默认即输出 JSON")
    parser.add_argument("--private-only", action="store_true", help="纯私享上传，忽略清单里的定时")
    parser.add_argument("--only", help="只处理清单里这一条（long、s1……）")
    parser.add_argument("--channel-id", help="授权时核对频道 ID，通过后才保存令牌")
    parser.add_argument("--media-root", type=Path,
                        default=Path(os.environ.get("RAYCHUI_MEDIA_ROOT") or MEDIA_ROOT))
    args = parser.parse_args(argv)
    if args.json and not (args.halt or args.preflight or args.list_schedule):
        parser.error("--json 只能与 --preflight、--list-schedule 或 --halt 一起使用")
    if args.channel_id is not None and not args.auth:
        parser.error("--channel-id 只能与 --auth 一起使用")
    if not args.halt and (args.video_id or args.episode or args.include_protected or args.confirm_video_id):
        parser.error("应急参数只能与 --halt 一起使用")
    if args.private_only and (args.reschedule is not None or args.unschedule or args.halt):
        parser.error("--private-only 不能与改定时一起使用")
    try:
        if args.halt:
            return halt.run(args, secret_dir())
        if args.preflight:
            code, result = token_preflight.preflight(secret_dir())
            print(json.dumps(result, ensure_ascii=False))
            return code
        if args.list_schedule:
            print(json.dumps(halt.list_schedule(secret_dir()), ensure_ascii=False))
            return 0
        if args.auth:
            yt.authorize(secret_dir(), say=lambda url: print(url, flush=True), channel_id=args.channel_id)
            print("授权完成")
            return 0
        if not args.manifest:
            parser.error("要给上传清单")
        writing = not (args.dry_run or args.verify or args.check)
        if writing:
            guard.assert_writable(args.manifest, args.only, args.media_root)
        manifest = mf.load(args.manifest)
        episode_dir = args.manifest.resolve().parent.parent
        if writing:
            guard.assert_writable(manifest)
            guard.assert_handle(manifest.get("channelHandle"))
            if Path(str(manifest["episode"])).name != str(manifest["episode"]):
                raise mf.ManifestError("期名不能含路径")
            for video in manifest["videos"]:
                for name in (video["file"], video.get("thumbnail")):
                    if name:
                        guard.assert_writable(args.media_root / name)
                if video.get("captions"):
                    guard.assert_writable(episode_dir / video["captions"]["file"])
        if args.private_only:
            for video in manifest["videos"]:
                video.pop("publishAt", None)
        if args.dry_run:
            dry_run(manifest)
            return 0
        if args.verify:
            return 0 if verify(manifest, secret_dir() / f"state-{manifest['episode']}.json") else 1
        if args.reschedule is not None or args.unschedule:
            if not args.only:
                parser.error("改定时要用 --only 指明哪一条")
            change_schedule(manifest, secret_dir() / f"state-{manifest['episode']}.json", args.only, args.reschedule)
            return 0
        require_disk(args.media_root)
        print("\n".join(mf.check_files(manifest, episode_dir, args.media_root)))
        if args.check:
            for video in manifest["videos"]:
                mf.check_publish_at(video)
            return 0
        upload(manifest, episode_dir, args.media_root, secret_dir() / f"state-{manifest['episode']}.json", args.only)
        return 0
    except guard.GuardError as e:
        print(f"错误：{e}", file=sys.stderr)
        return e.code
    except (mf.ManifestError, yt.ApiError, WorkDirError) as e:
        print(f"错误：{e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
