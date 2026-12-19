"""命令行的对外表现：对着本机假 YouTube 跑，看发出了哪些请求、退出码和落下的状态。不联网。"""
import contextlib
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock
from urllib.parse import parse_qs, urlparse

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import upload  # noqa: E402
import youtube_api  # noqa: E402
from workroot import work_root  # noqa: E402

CHANNEL = "UCcOq1sHODAc4UTiGGc8_5hw"

VIDEO_BYTES = bytes(range(256)) * 10  # 2560 字节，按 1000 一块分三块
SECRETS = ("fake-client-secret", "fake-refresh-token", "fake-access")


class FakeYouTube:
    """只实现用到的接口。faults 里按顺序放故障：(匹配到哪类请求, 怎么坏)。"""

    def __init__(self):
        self.faults = []
        self.sessions = 0
        self.writes, self.reads, self.inserts = [], [], []
        self.channels = [{"id": CHANNEL, "snippet": {"title": "Ray Chui", "customUrl": "@raychuiai"}}]
        self.return_channel = CHANNEL
        self.video_id = "vid1"
        self.token_fields = {}
        self.stale = False
        self.tokens = 0
        self.received = bytearray()
        self.sent_ranges = []
        self.captions = []
        self.caption_inserts = 0
        self.updates = []
        self.status = {}
        self.video = {}  # videos.list 除 id、status 外再回的部分（snippet 等）

    def fault(self, kind):
        if self.faults and self.faults[0][0] == kind:
            return self.faults.pop(0)[1]
        return None


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, code, body=None, headers=None):
        data = json.dumps(body or {}).encode()
        self.send_response(code)
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def body(self):
        return self.rfile.read(int(self.headers.get("Content-Length", 0)))

    def broken(self, how):
        """how 是状态码，或 "drop"：不回任何东西就断开。"""
        if how == "drop":
            self.close_connection = True
        else:
            self.reply(how)

    def do_GET(self):
        fake, url = self.server.fake, urlparse(self.path)
        fake.reads.append((url.path, parse_qs(url.query)))
        how = fake.fault(url.path)
        if how:
            return self.broken(how)
        if url.path == "/channels":
            self.reply(200, {"items": fake.channels})
        elif url.path == "/captions":
            self.reply(200, {"items": fake.captions})
        elif url.path == "/videos":
            video_id = parse_qs(url.query)["id"][0]
            self.reply(200, {"items": [{"id": video_id, "status": fake.status, **fake.video}]})

    def do_POST(self):
        fake, url, data = self.server.fake, urlparse(self.path), self.body()
        if url.path == "/token":
            fake.tokens += 1
            how = fake.fault("token")
            if how == "drop":
                return self.broken(how)
            return self.reply(how or 200, {"access_token": f"fake-access-{fake.tokens}", "expires_in": 3600,
                                           **fake.token_fields})
        fake.writes.append(self.path)
        if url.path == "/videos":
            fake.inserts.append(json.loads(data))
            fake.sessions += 1
            self.reply(200, headers={"Location": self.server.base + "/session"})
        elif url.path in ("/playlistItems", "/commentThreads"):
            fake.inserts.append(json.loads(data))
            self.reply(fake.fault(url.path) or 200, {"id": "new-item"})
        elif url.path == "/thumbnails/set":
            self.reply(200, {"items": [sizes("new", False, fake.video_id)]})
        elif url.path == "/captions":
            fake.caption_inserts += 1
            snippet = json.loads(re.search(rb"\r\n\r\n(\{.*?\})\r\n", data, re.S)[1])["snippet"]
            track = {"id": "cap1", "snippet": {**snippet, "trackKind": "standard", "status": "serving"}}
            fake.captions.append(track)
            how = fake.fault("caption")
            self.broken(how) if how else self.reply(200, track)

    def do_PUT(self):
        fake, url, data = self.server.fake, urlparse(self.path), self.body()
        fake.writes.append(self.path)
        if url.path == "/videos":
            body = json.loads(data)
            fake.updates.append((parse_qs(url.query), body))
            if not fake.stale:
                fake.status = {**body["status"], "uploadStatus": "processed"}
            self.reply(200, {"id": body["id"], "status": body["status"]})
            return
        span = self.headers["Content-Range"]
        total = int(span.rsplit("/", 1)[1])
        chunk = re.match(r"bytes (\d+)-", span)
        if chunk:
            last = int(chunk[1]) + len(data) == total
            how = fake.fault("last" if last else "chunk")
            fake.sent_ranges.append(span)
            if how and not last:
                return self.broken(how)
            fake.received[int(chunk[1]):] = data
            if how:  # 末块：服务器收下了，回应没送到
                return self.broken(how)
        else:
            how = fake.fault("query")
            if how:
                return self.broken(how)
        if len(fake.received) == total:
            self.reply(200, {"id": fake.video_id, "snippet": {"channelId": fake.return_channel},
                             "status": fake.inserts[-1]["status"]})
        else:
            got = len(fake.received)
            self.reply(308, headers={"Range": f"bytes=0-{got - 1}"} if got else {})


class CliCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=work_root())
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.fake = FakeYouTube()
        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        server.fake, server.base = self.fake, f"http://127.0.0.1:{server.server_port}"
        threading.Thread(target=server.serve_forever, args=(0.01,), daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        send = youtube_api._send

        def local_only(request):
            self.assertTrue(request.full_url.startswith(server.base + "/"), "测试禁止连接外部服务")
            return send(request)

        for target, name, value in (
            (youtube_api, "_send", local_only),
            (youtube_api, "API", server.base), (youtube_api, "UPLOAD", server.base),
            (youtube_api, "CHUNK", 1000), (youtube_api, "BACKOFF", 0),
        ):
            patch = mock.patch.object(target, name, value, create=True)
            patch.start()
            self.addCleanup(patch.stop)
        env = mock.patch.dict(os.environ, {"YOUTUBE_SECRET_DIR": str(self.root / "secrets"), "NO_PROXY": "127.0.0.1"})
        env.start()
        self.addCleanup(env.stop)
        self.write("secrets/client_secret_x.json", json.dumps({"installed": {
            "client_id": "id", "client_secret": SECRETS[0], "token_uri": server.base + "/token", "auth_uri": server.base}}))
        self.write("secrets/token.json", json.dumps({"refresh_token": SECRETS[1]}))
        self.write("media/v.mp4", VIDEO_BYTES)
        self.write("media/t.png", b"png")
        self.write("episode/publish/c.srt", "1\n")
        sums = "".join(f"{hashlib.sha256((self.root / 'media' / n).read_bytes()).hexdigest()}  {n}\n"
                       for n in ("v.mp4", "t.png"))
        self.write("episode/publish/media.sha256", sums)
        self.manifest_data = {
            "episode": "e", "channelHandle": "@raychuiai", "checksums": ["publish/media.sha256"],
            "settings": {"categoryId": "28", "defaultLanguage": "en", "defaultAudioLanguage": "en",
                         "license": "youtube", "embeddable": True, "selfDeclaredMadeForKids": False,
                         "containsSyntheticMedia": False, "hasPaidProductPlacement": False, "notifySubscribers": True},
            "videos": [{"key": "long", "file": "v.mp4", "title": "t", "description": "d",
                        "publishAt": "2099-01-01T00:00:00Z", "thumbnail": "t.png",
                        "captions": {"file": "publish/c.srt", "language": "en", "name": ""}}],
        }
        self.manifest = self.write("episode/publish/upload.json", json.dumps(self.manifest_data))

    def write(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content if isinstance(content, bytes) else content.encode())
        return path

    def run_cli(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            try:
                code = upload.main([str(self.manifest), "--media-root", str(self.root / "media"), *args])
            except SystemExit as e:
                code = e.code
        for secret in SECRETS:
            self.assertNotIn(secret, out.getvalue())
        return code, out.getvalue()

    def state(self):
        return json.loads((self.root / "secrets/state-e.json").read_text())["long"]

    def assert_uploaded_once(self):
        self.assertEqual(bytes(self.fake.received), VIDEO_BYTES)
        self.assertEqual(self.fake.sessions, 1)
        self.assertEqual(self.state()["video"]["id"], "vid1")


class ResumeTest(CliCase):
    def ok_after(self, *faults):
        self.fake.faults = list(faults)
        code, out = self.run_cli()
        self.assertEqual(code, 0, out)
        self.assertEqual(self.fake.faults, [])
        self.assert_uploaded_once()

    def test_expired_token_is_refreshed_and_the_same_session_continues(self):
        self.ok_after(("chunk", 401))
        self.assertEqual(self.fake.tokens, 2)

    def test_dropped_connection(self):
        self.ok_after(("chunk", "drop"), ("query", "drop"))

    def test_408_429_and_5xx(self):
        self.ok_after(("chunk", 408), ("query", 429), ("chunk", 503))

    def test_lost_reply_to_the_last_chunk_is_not_uploaded_again(self):
        self.ok_after(("last", "drop"))
        self.assertEqual(len(self.fake.sent_ranges), 3)

    def test_unknown_result_keeps_the_session_and_a_rerun_finds_the_video(self):
        self.fake.faults = [("last", "drop")] + [("query", "drop")] * 20
        code, out = self.run_cli()
        self.assertEqual(code, 1, out)
        self.assertIn("结果不明", out)
        self.assertIn("session", self.state())
        # 过了定时公开时间再重跑：文件已经传完，只是查回结果，照样要认回来
        self.fake.faults = []
        self.manifest_data["videos"][0]["publishAt"] = "2020-01-01T00:00:00Z"
        self.manifest.write_text(json.dumps(self.manifest_data))
        code, out = self.run_cli()
        self.assertEqual(code, 0, out)
        self.assert_uploaded_once()
        self.assertEqual(len(self.fake.sent_ranges), 3)

    def test_expired_session_stops_without_opening_a_new_one(self):
        self.fake.faults = [("chunk", 404)]
        code, out = self.run_cli()
        self.assertEqual(code, 1, out)
        self.assertIn("Studio", out)
        self.assertEqual(self.fake.sessions, 1)


class CaptionTest(CliCase):
    def test_existing_track_with_same_language_and_name_is_not_inserted_again(self):
        self.fake.captions = [{"id": "old", "snippet": {"language": "en", "name": "", "trackKind": "standard"}}]
        self.assertEqual(self.run_cli()[0], 0)
        self.assertEqual(self.fake.caption_inserts, 0)

    def test_automatic_or_differently_named_tracks_do_not_count(self):
        self.fake.captions = [{"id": "a", "snippet": {"language": "en", "name": "", "trackKind": "asr"}},
                              {"id": "b", "snippet": {"language": "en", "name": "x", "trackKind": "standard"}}]
        self.assertEqual(self.run_cli()[0], 0)
        self.assertEqual(self.fake.caption_inserts, 1)

    def test_lost_reply_then_rerun_inserts_only_once(self):
        self.fake.faults = [("caption", "drop")]
        self.assertEqual(self.run_cli()[0], 1)
        self.assertEqual(self.run_cli()[0], 0)
        self.assertEqual(self.fake.caption_inserts, 1)


class ScheduleTest(CliCase):
    def setUp(self):
        super().setUp()
        self.write("secrets/state-e.json", json.dumps(
            {"long": {"video": {"id": "vid1", "status": {"containsSyntheticMedia": True}}}}))
        # videos.list 不返回 containsSyntheticMedia；uploadStatus、madeForKids 只读
        self.fake.status = {"privacyStatus": "private", "publishAt": "2099-01-01T00:00:00Z", "license": "creativeCommon",
                            "embeddable": False, "publicStatsViewable": False, "selfDeclaredMadeForKids": False,
                            "uploadStatus": "processed", "madeForKids": False}
        self.kept = {"privacyStatus": "private", "license": "creativeCommon", "embeddable": False,
                     "publicStatsViewable": False, "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True}

    def test_reschedule_changes_only_the_time(self):
        code, out = self.run_cli("--reschedule", "2099-02-01T03:00:00+08:00", "--only", "long")
        self.assertEqual(code, 0, out)
        [(query, body)] = self.fake.updates
        self.assertEqual(query["part"], ["status"])
        self.assertEqual(body, {"id": "vid1", "status": {**self.kept, "publishAt": "2099-01-31T19:00:00Z"}})

    def test_unschedule_drops_the_time_and_stays_private(self):
        code, out = self.run_cli("--unschedule", "--only", "long")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.fake.updates[0][1], {"id": "vid1", "status": self.kept})
        self.assertEqual([p for p, _ in self.fake.reads].count("/videos"), 2)
        self.assertNotIn("publishAt", self.state()["video"]["status"])

    def test_unschedule_never_reports_success_on_stale_readback(self):
        self.fake.stale = True
        self.assertNotEqual(self.run_cli("--unschedule", "--only", "long")[0], 0)

    def test_unschedule_removes_cached_publish_at_even_when_already_private(self):
        self.write("secrets/state-e.json", json.dumps({"long": {"video": {"id": "vid1", "status": self.fake.status}}}))
        self.fake.status.pop("publishAt")
        self.assertEqual(self.run_cli("--unschedule", "--only", "long")[0], 0)
        self.assertNotIn("publishAt", self.state()["video"]["status"])
        self.assertEqual(self.fake.writes, [])

    def test_published_video_is_refused(self):
        self.fake.status["privacyStatus"] = "public"
        for args in (("--unschedule",), ("--reschedule", "2099-02-01T00:00:00Z")):
            code, out = self.run_cli(*args, "--only", "long")
            self.assertEqual(code, 1, out)
        self.assertEqual(self.fake.updates, [])

    def test_bad_input_changes_nothing(self):
        for args in (("--reschedule", "2020-01-01T00:00:00Z", "--only", "long"),
                     ("--reschedule", "2099-02-01T00:00:00", "--only", "long"),
                     ("--unschedule",), ("--unschedule", "--only", "nope")):
            self.assertNotEqual(self.run_cli(*args)[0], 0, args)
        self.assertEqual(self.fake.updates, [])


def sizes(prefix, shorts, video_id="vid1"):
    tiers = {"default": (120, 90), "medium": (320, 180), "high": (480, 360)}
    if shorts:
        tiers["shortsAspectRatio"] = (1080, 1920)
    else:
        tiers.update(standard=(640, 480), maxres=(1280, 720))
    return {name: {"url": f"https://i9.ytimg.com/vi/{video_id}/{name}.jpg?sqp={prefix}", "width": w, "height": h}
            for name, (w, h) in tiers.items()}


class VerifyTest(CliCase):
    def setUp(self):
        super().setUp()
        video = self.manifest_data["videos"][0]
        video.pop("thumbnail")
        video.pop("publishAt")
        self.manifest.write_text(json.dumps(self.manifest_data))
        body = upload.mf.insert_request(self.manifest_data, video)["body"]
        self.fake.status = body.pop("status")
        body["snippet"]["channelId"] = CHANNEL
        self.fake.video = dict(body, processingDetails={"processingStatus": "processing"})
        self.fake.status["uploadStatus"] = "uploaded"
        self.fake.captions = [{"id": "cap1", "snippet": {"language": "en", "name": "", "trackKind": "standard",
                              "videoId": "vid1", "status": "serving", "isDraft": False}}]
        self.write("secrets/state-e.json", json.dumps({"long": {"video": {"id": "vid1", "snippet": body["snippet"],
                   "status": self.fake.status}, "captions": self.fake.captions[0]}}))

    def test_processed_private_video_reorders_tags_and_reissues_five_urls(self):
        video_id = "GWIRYc-SoLs"
        tags = ["GPT-Live 1.2", "GPT Live", "ChatGPT live video", "ChatGPT screen share", "ChatGPT voice mode",
                "OpenAI GPT-Live", "full-duplex voice AI", "ChatGPT video call", "AI for beginners", "GPT-Live 1.2 Quip",
                "Be My Eyes AI", "ChatGPT new voices"]
        self.manifest_data["videos"][0].update(description="x" * 2744 + "\n", tags=tags, thumbnail="t.png")
        original = json.dumps(self.manifest_data)
        self.manifest.write_text(original)
        self.fake.status["uploadStatus"] = "processed"
        self.fake.video.update(processingDetails={"processingStatus": "succeeded", "thumbnailsAvailability": "available"},
                               contentDetails={"duration": "PT9M54S"})
        self.fake.video["snippet"].update(tags=sorted(tags), description="x" * 2744,
                                          thumbnails=sizes("reissued", False, video_id))
        self.fake.captions[0]["snippet"]["videoId"] = video_id
        self.fake.captions.insert(0, {"id": "auto", "snippet": {"trackKind": "asr", "language": "en", "status": "serving"}})
        done = self.state()
        done["video"]["id"] = video_id
        done["thumbnail"] = {"items": [sizes("at-set", False, video_id)]}  # 历史回执无本地 SHA
        state = self.write("secrets/state-e.json", json.dumps({"long": done}))
        before = state.read_bytes()
        with mock.patch.object(upload.subprocess, "check_output", return_value=b"593.017"):
            code, out = self.run_cli("--verify", "--private-only", "--json")
        self.assertEqual(code, 0, out)
        result = json.loads(out)
        self.assertTrue(result["ok"])
        self.assertFalse(result["duration_pending"])
        self.assertEqual(result["videos"][0]["failed_checks"], [])
        self.assertIn("5 档", result["videos"][0]["thumbnail_detail"])
        self.assertFalse(result["videos"][0]["thumbnail_pixels_verified"])
        self.assertNotIn("sqp=", out)
        self.assertEqual([p for p, _ in self.fake.reads], ["/channels", "/videos", "/captions"])
        self.assertEqual((self.fake.writes, self.manifest.read_text(), state.read_bytes()), ([], original, before))

    def test_verify_selects_saved_standard_caption_not_first_match(self):
        track = self.fake.captions[0]
        self.fake.captions.insert(0, {"id": "other", "snippet": dict(track["snippet"], trackKind="forced")})
        track["snippet"].update(language="EN", name=" ")
        self.assertEqual(self.run_cli("--verify")[0], 0)
        for name, value in (("name", "edited"), ("videoId", "other"), ("trackKind", "asr"), ("status", "syncing")):
            with mock.patch.dict(track["snippet"], {name: value}):
                self.assertEqual(self.run_cli("--verify")[0], 1, name)

    def test_processing_duration_report(self):
        for value in (None, "", "PT0S", "P0D"):
            if value is not None:
                self.fake.video["contentDetails"] = {"duration": value}
            code, out = self.run_cli("--verify")
            self.assertEqual(code, 0, out)
            self.assertIn("处理中（待稍后复核）", out)
            code, out = self.run_cli("--verify", "--json")
            self.assertEqual(code, 0, out)
            self.assertTrue(json.loads(out)["duration_pending"])
        self.assertIn("contentDetails", next(q["part"][0] for path, q in self.fake.reads if path == "/videos"))
        self.assertEqual(self.fake.writes, [])

    def test_duration_against_local_film_even_while_processing(self):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=s=32x32:d=4",
                        self.root / "media/v.mp4"], check=True)
        for value, expected in (("PT4S", 0), ("PT5S", 0), ("PT6S", 1), ("PT1M2S", 1), ("PT", 1)):
            self.fake.video["contentDetails"] = {"duration": value}
            code, out = self.run_cli("--verify")
            self.assertEqual(code, expected, (value, out))
        self.assertEqual(self.fake.writes, [])

    def test_duration_pending_does_not_override_safety_checks(self):
        for status in ("failed", "rejected", "deleted", "terminated", "processed"):
            with mock.patch.dict(self.fake.status, uploadStatus=status):
                self.assertEqual(self.run_cli("--verify")[0], 1, status)
        for status in ("failed", "terminated", "succeeded"):
            with mock.patch.dict(self.fake.video["processingDetails"], processingStatus=status):
                self.assertEqual(self.run_cli("--verify")[0], 1, status)
        for change in ({"privacyStatus": "unlisted"}, {"publishAt": "2099-01-01T00:00:00Z"}):
            with mock.patch.dict(self.fake.status, change):
                self.assertEqual(self.run_cli("--verify")[0], 1)
        with mock.patch.dict(self.fake.video["snippet"], channelId="wrong"):
            self.assertEqual(self.run_cli("--verify")[0], 18)
        with mock.patch.dict(self.fake.channels[0]["snippet"], title="LC"):
            self.assertEqual(self.run_cli("--verify")[0], 18)
        for field, value in (("status", "failed"), ("language", "fr"), ("isDraft", True)):
            with mock.patch.dict(self.fake.captions[0]["snippet"], {field: value}):
                self.assertEqual(self.run_cli("--verify")[0], 1)
        self.fake.captions.clear()
        self.assertEqual(self.run_cli("--verify")[0], 1)
        self.assertEqual(self.fake.writes, [])


class VerifyThumbnailTest(CliCase):
    """--verify 核对换封面回执与回读档位，不依赖临时签名。"""

    def setUp(self):
        super().setUp()
        self.manifest_data["videos"][0].pop("captions")
        self.manifest.write_text(json.dumps(self.manifest_data))
        self.write("secrets/state-e.json", json.dumps({"long": {
            "video": {"id": "vid1", "status": {"containsSyntheticMedia": False},
                      "snippet": {"thumbnails": sizes("auto-at-insert", shorts=False)}},
            "thumbnail": {"items": [sizes("new", shorts=True)]}}}))
        self.fake.status = {"privacyStatus": "private", "publishAt": "2099-01-01T00:00:00Z", "license": "youtube",
                            "embeddable": True, "selfDeclaredMadeForKids": False, "uploadStatus": "uploaded"}
        self.fake.video = {"processingDetails": {"processingStatus": "processing"},
                           "paidProductPlacementDetails": {"hasPaidProductPlacement": False}, "snippet": {
            "channelId": CHANNEL, "title": "t", "description": "d", "categoryId": "28", "defaultLanguage": "en", "defaultAudioLanguage": "en"}}

    def verify_with(self, thumbnails):
        self.fake.video["snippet"]["thumbnails"] = thumbnails
        return self.run_cli("--verify")

    def test_new_cover_with_shorts_size_passes(self):
        code, out = self.verify_with(sizes("new", shorts=True))
        self.assertEqual(code, 0, out)
        self.assertIn("4 档", out)
        self.assertIn("shortsAspectRatio 1080×1920", out)

    def test_auto_frame_still_showing_fails(self):
        # 自动截帧的地址也会变（签名随时间换），照样不算换上
        code, out = self.verify_with(sizes("auto-later", shorts=False))
        self.assertEqual(code, 1, out)
        self.assertIn("未确认  缩略图 t.png：回读少了 shortsAspectRatio（没有 shortsAspectRatio）", out)

    def test_private_signature_rotation_is_not_a_failure(self):
        code, out = self.verify_with(sizes("other", shorts=True))
        self.assertEqual(code, 0, out)
        self.assertNotIn("sqp=", out)

    def test_missing_invalid_or_numbered_automatic_thumbnails_fail(self):
        for value in ({}, {"url": " "}, {"url": "not-a-url"}, {"url": "https://i.ytimg.com"},
                      {"url": "https://i.ytimg.com/vi/other/hqdefault.jpg"},
                      {"url": "https://i.ytimg.com/vi/vid1/hq2.jpg?sqp=rotated"},
                      {"url": "https://i.ytimg.com/vi/vid1/hqdefault.jpg", "width": 0}):
            with self.subTest(value=value):
                self.assertEqual(self.verify_with(dict(sizes("new", True), high=value))[0], 1)
        for thumb in ({}, None, {"items": []}, {"items": [{}]}, {"items": [{"default": sizes("new", True)["default"]}]},
                      {"items": [sizes("new", True)], "error": {"code": 403}},
                      {"items": [sizes("new", True)], "status": "failed"},
                      {"items": [sizes("new", True)], "videoId": "another"}):
            with self.subTest(thumb=thumb):
                self.write("secrets/state-e.json", json.dumps({"long": dict(self.state(), thumbnail=thumb)}))
                self.assertEqual(self.verify_with(sizes("new", True))[0], 1)

    def test_new_upload_binds_cover_bytes_to_video(self):
        (self.root / "secrets/state-e.json").unlink()
        self.assertEqual(self.run_cli()[0], 0)
        receipt = self.state()["thumbnail"]
        self.assertEqual(receipt["videoId"], "vid1")
        self.assertEqual(receipt["sha256"], hashlib.sha256(b"png").hexdigest())
        self.fake.writes.clear()
        self.assertEqual(self.verify_with(sizes("rotated", False))[0], 0)
        self.write("media/t.png", b"replaced")
        self.assertEqual(self.verify_with(sizes("rotated", False))[0], 1)
        self.assertEqual(self.fake.writes, [])

    def test_after_publishing_only_the_sizes_are_checked(self):
        self.fake.status["privacyStatus"] = "public"
        self.fake.status.pop("publishAt")
        code, out = self.verify_with(sizes("public", shorts=True))
        self.assertEqual(code, 1)  # 隐私与排期仍然失败
        self.assertIn("4 档", out)

    def test_no_thumbnails_set_record_fails(self):
        state = json.loads((self.root / "secrets/state-e.json").read_text())
        del state["long"]["thumbnail"]
        self.write("secrets/state-e.json", json.dumps(state))
        code, out = self.verify_with(sizes("new", shorts=True))
        self.assertEqual(code, 1, out)
        self.assertIn("未确认  缩略图 t.png：上传状态里没有 thumbnails.set 的记录", out)


if __name__ == "__main__":
    unittest.main()
