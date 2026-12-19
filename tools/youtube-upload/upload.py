#!/usr/bin/env python3
"""按清单上传 YouTube 私享视频，管理定时、授权探活和应急叫停。"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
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

SECRET_DIR = guard.YOUTUBE['secret_dir']
MEDIA_ROOT = guard.CHANNEL.data['paths']['media_root']


def secret_dir() -> Path:
    guard.assert_baseline()
    path = require_disk(os.environ.get("YOUTUBE_SECRET_DIR") or SECRET_DIR)
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    return path


def published_status(video_id: str, directory: Path) -> dict:
    """只回读本频道指定视频，不触发上传、修改或令牌元数据写入。"""
    guard.assert_writable({'video_id': video_id})
    api = yt.YouTube(directory)
    channel = api.assert_channel()
    items = api.get('videos', part='snippet,status', id=video_id).get('items', [])
    if len(items) != 1 or items[0].get('id') != video_id:
        raise guard.WrongChannel()
    guard.assert_uploaded(items[0])
    return dict(video_id=video_id, channel_id=channel, privacy_status=items[0]['status']['privacyStatus'])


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


def check_duration(got: dict, film: Path) -> tuple[str, str]:
    status = got["status"]
    uploaded = status.get("uploadStatus")
    processing = (got.get("processingDetails") or {}).get("processingStatus")
    failures = {"failed", "rejected", "deleted", "terminated"}
    if (uploaded in failures or processing in failures or status.get("failureReason") or status.get("rejectionReason")):
        return "failed", f"上传或处理失败：{uploaded} / {processing}"
    raw = (got.get("contentDetails") or {}).get("duration")
    try:
        seconds = 0 if raw in (None, "") else mf.duration_seconds(raw)
    except (mf.ManifestError, ValueError, TypeError):
        return "failed", "回读时长格式无效"
    if not seconds:
        if ((processing == "processing" and uploaded in (None, "uploaded", "processing"))
                or (processing is None and uploaded in ("uploaded", "processing"))):
            return "processing", "处理中（待稍后复核）"
        return "failed", "非处理中却缺少有效时长"
    # 清单没有时长字段；只读实际上传的文件，不把本机测量结果写回清单。
    try:
        local = float(subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", film],
            stderr=subprocess.DEVNULL, timeout=30))
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        return "failed", f"ffprobe 读取本地成片时长失败：{type(error).__name__}"
    matched = local > 0 and abs(seconds - local) <= 1
    return ("matched" if matched else "failed"), f"本地 {local:.3f}s，回读 {seconds}s（容差 1s）"


def verify(manifest: dict, state_path: Path, media_root: Path | None = None, *, as_json: bool = False) -> bool:
    """仅 GET 回读。JSON 只返回核验结果，不转发清单正文、签名地址或上传会话。"""
    def say(text):
        if not as_json:
            print(text)

    api = yt.YouTube(state_path.parent)
    media_root = media_root or require_disk(os.environ.get("RAYCHUI_MEDIA_ROOT") or MEDIA_ROOT)
    channel = check_channel(api, manifest["channelHandle"])
    say("频道：" + channel)
    state = json.loads(state_path.read_text()) if state_path.is_file() else {}
    videos = []
    for video in manifest["videos"]:
        done = state.get(video["key"], {})
        video_id = done.get("video", {}).get("id")
        failed = []
        report = dict(key=video["key"], video_id=video_id, failed_checks=failed)
        videos.append(report)
        if not video_id:
            say(f"\n{video['key']}：还没上传")
            failed.append("state.video.id")
            continue
        items = api.get("videos", part=mf.INSERT_PARTS + ",processingDetails,contentDetails", id=video_id)["items"]
        if len(items) != 1 or items[0].get("id") != video_id:
            say(f"\n{video['key']}：{video_id} 读不到或 ID 不一致")
            failed.append("videos.id")
            continue
        got = items[0]
        guard.assert_uploaded(got)
        say(f"\n===== {video['key']} {video_id} =====")
        for name, want, have, matched in mf.compare(manifest, video, got, done["video"]):
            if not matched:
                failed.append(name)
            say(f"{'一致' if matched else '不一致'}  {name}" + ("" if matched else f"：清单 {want!r}，回读 {have!r}"))
        thumb = mf.thumbnail_check(video, got, done, media_root)
        if thumb:
            if not thumb[0]:
                failed.append("thumbnail")
            report.update(thumbnail_detail=thumb[1], thumbnail_pixels_verified=False)
            say(f"{'回执通过' if thumb[0] else '未确认'}  缩略图 {video['thumbnail']}：{thumb[1]}")
        status = got["status"]
        say(f"uploadStatus={status.get('uploadStatus')} privacyStatus={status.get('privacyStatus')}"
            f" publishAt={mf.bj_time(status.get('publishAt'))}")
        for key in ("failureReason", "rejectionReason"):
            if key in status:
                say(f"{key}={status[key]}")
        say(f"processingDetails={json.dumps(got.get('processingDetails'), ensure_ascii=False)}")
        duration, detail = check_duration(got, media_root / video["file"])
        report.update(duration_status=duration, duration_detail=detail)
        if duration == "failed":
            failed.append("contentDetails.duration")
        say(f"duration_status={duration}：{detail}")
        if video.get("captions"):
            tracks = api.get("captions", part="snippet", videoId=video_id)["items"]
            # 处理完成后可能多出自动轨或同语言轨，按上传回执 ID 找，不取首条同名轨。
            saved_id = done.get("captions", {}).get("id")
            caption = next((t["snippet"] for t in tracks if saved_id and t.get("id") == saved_id), {})
            want = video["captions"]
            language, name = caption.get("language"), caption.get("name", "")
            if (caption.get("trackKind") != "standard" or caption.get("status") != "serving"
                    or caption.get("isDraft", False) is not False or caption.get("failureReason")
                    or caption.get("videoId") != video_id or not isinstance(language, str)
                    or language.lower() != want["language"].lower()
                    or not isinstance(name, str) or name.strip() != want["name"].strip()):
                failed.append("captions")
                say("字幕回读与上传记录不符或未就绪")
            say("字幕轨：" + json.dumps(
                [{k: t["snippet"].get(k) for k in ("language", "trackKind", "status", "failureReason")} for t in tracks],
                ensure_ascii=False))
    ok = bool(videos) and not any(v["failed_checks"] for v in videos)
    if as_json:
        pending = any(v.get("duration_status") == "processing" for v in videos)
        print(json.dumps(dict(ok=ok, channel_id=channel, duration_pending=pending, videos=videos), ensure_ascii=False))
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
    parser.add_argument("--json", action="store_true", help="回读输出 JSON；预检、排期、叫停默认即输出 JSON")
    parser.add_argument("--private-only", action="store_true", help="纯私享上传，忽略清单里的定时")
    parser.add_argument("--only", help="只处理清单里这一条（long、s1……）")
    parser.add_argument("--channel-id", help="授权时核对频道 ID，通过后才保存令牌")
    parser.add_argument("--media-root", type=Path,
                        default=Path(os.environ.get("RAYCHUI_MEDIA_ROOT") or MEDIA_ROOT))
    args = parser.parse_args(argv)
    if args.json and not (args.verify or args.halt or args.preflight or args.list_schedule):
        parser.error("--json 只能与 --verify、--preflight、--list-schedule 或 --halt 一起使用")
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
            path = secret_dir() / f"state-{manifest['episode']}.json"
            return 0 if verify(manifest, path, require_disk(args.media_root), as_json=args.json) else 1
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
    except (guard.GuardError, mf.ManifestError, yt.ApiError, WorkDirError) as e:
        if args.verify and args.json:
            reason = e.reason if isinstance(e, guard.GuardError) else type(e).__name__
            print(json.dumps(dict(ok=False, error=reason)))
        else:
            print(f"错误：{e}", file=sys.stderr)
        return e.code if isinstance(e, guard.GuardError) else 1


if __name__ == "__main__":
    sys.exit(main())
