"""repackage.py apply / verify / rollback 的对外表现：对着本机假 YouTube 跑。不联网。"""
import copy
import hashlib
import json
import struct
import unittest
from unittest import mock
from urllib.parse import parse_qs, urlparse

import test_repackage as base  # 同目录；把 tools/youtube-upload 放进 sys.path

import repackage
import youtube_api

PNG_HEAD = b"\x89PNG\r\n\x1a\n" + struct.pack(">I", 13) + b"IHDR" + struct.pack(">II", 1280, 720)
NEW_PNG = PNG_HEAD.ljust(100, b"\0")  # 第 1 套：上线换上的那张
TEST_PNGS = (PNG_HEAD.ljust(101, b"\0"), PNG_HEAD.ljust(102, b"\0"))  # 第 2、3 套只进「测试和比较」


class Handler(base.Handler):
    """在只读假服务上加写接口。server.faults 里按顺序放故障：(哪类请求, 状态码, 回应)。"""

    def broken(self, kind):
        faults = self.server.faults
        if not faults or faults[0][0] != kind:
            return False
        _, code, body = faults.pop(0)
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)
        return True

    def do_GET(self):
        if urlparse(self.path).path == "/videos" and self.broken("read"):
            return
        super().do_GET()

    def do_POST(self):
        url = urlparse(self.path)
        if url.path != "/thumbnails/set":
            return super().do_POST()
        data = self.rfile.read(int(self.headers["Content-Length"]))
        self.server.writes.append(self.path)
        if self.broken("thumbnail"):
            return
        self.server.thumbs[parse_qs(url.query)["videoId"][0]] = (self.headers["Content-Type"], data)
        self.reply({})

    def do_PUT(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.server.writes.append(self.path)
        if self.broken("update"):
            return
        self.server.updates.append((parse_qs(urlparse(self.path).query), body))
        video = self.server.videos[body["id"]]
        # 和真接口一样：没带的可写字段会被清掉
        kept = {k: v for k, v in video["snippet"].items() if k in ("publishedAt", "channelTitle", "thumbnails")}
        video["snippet"] = {**kept, **body["snippet"]}
        language = body["snippet"].get("defaultLanguage")
        if language and not self.server.stale_localizations:
            video["localizations"][language] = {k: body["snippet"][k] for k in ("title", "description")}
        self.reply({"id": body["id"]})


class PublishCase(base.RepackageCase):
    handler = Handler

    def setUp(self):
        super().setUp()
        server = self.server
        server.faults, server.updates, server.thumbs, server.stale_localizations = [], [], {}, False
        for video in server.videos.values():
            video["localizations"]["en"]["description"] = base.OLD_DESCRIPTION
        server.videos["aaa"]["snippet"]["defaultAudioLanguage"] = "en-US"
        pause = mock.patch.object(repackage, "PAUSE", 0)
        pause.start()
        self.addCleanup(pause.stop)
        self.old = self.snapshot()
        self.original = copy.deepcopy(server.videos)
        finished = copy.deepcopy(base.PACKAGE)
        for item, (name, data) in zip(finished["sets"], (("new.png", NEW_PNG), ("b.png", TEST_PNGS[0]),
                                                         ("c.png", TEST_PNGS[1]))):
            self.write(self.media / name, data)
            item["thumbnail"].update(file=name, sha256=hashlib.sha256(data).hexdigest())
        top = base.with_title(finished, "Claude Code: Better Habits")
        self.packages = {
            "aaa": finished,
            "-top": {**top, "videoId": "-top", "mainKeyword": "Claude", "tags": ["claude", "ai coding"]},
        }
        for video_id, package in self.packages.items():
            self.put_package(package, video_id)
        self.texts = {video_id: repackage.new_text(package) for video_id, package in self.packages.items()}

    def ok(self, command, *args):
        code, out = self.run_cli(command, *args)
        self.assertEqual(code, 0, out)
        return out

    def fails(self, command, *args):
        code, out = self.run_cli(command, *args)
        self.assertEqual(code, 1, out)
        return out

    def snippet(self, video_id):
        return self.server.videos[video_id]["snippet"]

    def record(self, video_id):
        return json.loads((self.batch / "applied.json").read_text())["videos"][video_id]

    def assert_live(self, video_id, source):
        for field in ("title", "description", "tags"):
            self.assertEqual(self.snippet(video_id)[field], source[field], field)

    def old_thumb(self, video_id):
        return (self.batch / "old-thumbs" / f"{video_id}.jpg").read_bytes()


class ApplyTest(PublishCase):
    def test_new_values_go_live_and_untouched_fields_are_kept(self):
        self.ok("apply")
        for video_id in self.packages:
            self.assert_live(video_id, self.texts[video_id])
            self.assertEqual(self.server.thumbs[video_id], ("image/png", NEW_PNG))  # 第 1 套的图
            self.assertEqual(self.record(video_id)["status"], "标题已换、缩略图已换")
            self.assertTrue(self.record(video_id)["readback"]["matched"])
        # 播放少的先上，播放多的排最后
        self.assertEqual([body["id"] for _, body in self.server.updates], ["aaa", "-top"])
        query, body = self.server.updates[0]
        self.assertEqual(query, {"part": ["snippet"]})
        self.assertEqual(set(body), {"id", "snippet"})
        self.assertEqual(body["snippet"], {
            **self.texts["aaa"], "categoryId": "28", "defaultLanguage": "en", "defaultAudioLanguage": "en-US"})
        self.assertNotIn("defaultAudioLanguage", self.server.updates[1][1]["snippet"])  # 现值没有就不发

    def test_rerun_sends_no_write(self):
        self.ok("apply")
        self.server.writes.clear()
        out = self.ok("apply")
        self.assertIn("已是新值", out)
        self.assertEqual(self.server.writes, [])

    def test_video_changed_by_hand_is_left_alone(self):
        self.snippet("aaa")["title"] = "Edited in Studio"
        out = self.fails("apply")
        self.assertIn("线上被改过", out)
        self.assertEqual(self.snippet("aaa")["title"], "Edited in Studio")
        self.assertNotIn("aaa", self.server.thumbs)
        self.assert_live("-top", self.texts["-top"])  # 其余照做
        self.server.writes.clear()
        self.fails("rollback", "--only=aaa")
        self.assertEqual(self.server.writes, [])

    def test_ids_outside_the_snapshot_are_refused(self):
        self.server.writes.clear()
        for command in ("apply", "rollback", "verify"):
            self.assertIn("存档里没有这些视频 ID", self.fails(command, "--only=aaa,ep1"))
        self.assertEqual(self.server.writes, [])

    def test_material_that_fails_the_check_never_reaches_the_network(self):
        self.put_package(base.with_title(self.packages["aaa"], "no keyword"))
        with mock.patch.object(youtube_api, "_send", side_effect=AssertionError("联网了")):
            self.assertIn("什么都没做", self.fails("apply", "--only=aaa"))

    def test_wrong_channel_writes_nothing(self):
        self.server.handle = "@lc"
        for command in ("apply", "rollback"):
            self.assertEqual(self.run_cli(command)[0], 18)
        self.assertEqual(self.server.writes, [])

    def test_protected_in_batch_or_selection_blocks_every_write(self):
        for command in ("apply", "rollback"):
            for ref in ("14", "ep15-codex-persistent-workflow", "2XIidwMZlsM"):
                self.assertEqual(self.run_cli(command, f"--only=aaa,{ref}")[0], 19)
        self.put_package({**self.packages["-top"], "episode": "ep14"}, "-top")
        self.assertEqual(self.run_cli("apply")[0], 19)
        self.assertFalse((self.batch / "applied.json").exists())
        self.assertEqual(self.server.writes, [])

    def test_failed_thumbnail_is_recorded_and_a_rerun_only_sends_the_thumbnail(self):
        self.server.faults = [("thumbnail", 400, {"error": "bad image"})]
        self.fails("apply", "--only=aaa")
        self.assertEqual(self.record("aaa")["status"], "标题已换、缩略图未换")
        self.server.writes.clear()
        self.ok("apply", "--only=aaa")
        self.assertEqual(len(self.server.writes), 1)
        self.assertIn("/thumbnails/set", self.server.writes[0])
        self.assertEqual(self.record("aaa")["status"], "标题已换、缩略图已换")

    def test_transient_errors_are_retried(self):
        self.server.faults = [("read", 503, {}), ("update", 429, {}), ("thumbnail", 500, {})]
        self.ok("apply", "--only=aaa")
        self.assertEqual(self.server.faults, [])
        self.assert_live("aaa", self.texts["aaa"])

    def test_quota_stops_and_a_rerun_finishes_the_rest(self):
        quota = {"error": {"errors": [{"reason": "quotaExceeded"}]}}
        self.ok("apply", "--only=aaa")
        self.server.faults = [("update", 403, quota)]
        self.assertIn("明天重跑同一命令接着做", self.fails("apply"))
        self.assertTrue(self.record("aaa")["readback"]["matched"])
        self.server.writes.clear()
        self.ok("apply")
        self.assert_live("-top", self.texts["-top"])
        self.assertEqual(len(self.server.writes), 2)  # 只做没做完的那条

    def test_expired_authorization_asks_for_auth(self):
        self.server.faults = [("read", 401, {}), ("read", 401, {})]
        self.assertIn("--auth", self.fails("apply"))

    def test_stale_localization_is_reported(self):
        self.server.stale_localizations = True
        out = self.fails("apply", "--only=aaa")
        self.assertIn("localizations.en.title", out)
        self.assertFalse(self.record("aaa")["readback"]["matched"])


class DryRunTest(PublishCase):
    def bodies(self, command):
        with mock.patch.object(youtube_api, "_send", side_effect=AssertionError("联网了")):
            out = self.ok(command, "--only=-top", "--dry-run")
        self.assertFalse((self.batch / "applied.json").exists())
        return json.JSONDecoder().raw_decode(out[out.index("\n{") + 1:])[0]

    def test_apply_and_rollback_print_the_request_without_network(self):
        old = self.old["-top"]["snippet"]
        self.assertEqual(self.bodies("apply"), {"id": "-top", "snippet": {
            **self.texts["-top"], "categoryId": old["categoryId"], "defaultLanguage": "en"}})
        self.assertEqual(self.bodies("rollback"), {"id": "-top", "snippet": old})


class RollbackAndVerifyTest(PublishCase):
    def assert_restored(self, video_id):
        self.assert_live(video_id, self.original[video_id]["snippet"])
        self.assertEqual(self.server.thumbs[video_id], ("image/jpeg", self.old_thumb(video_id)))

    def test_apply_rollback_apply(self):
        self.ok("apply")
        self.ok("rollback")
        for video_id in self.packages:
            self.assert_restored(video_id)
            self.assertEqual(self.record(video_id)["status"], "标题已换回、缩略图已换回")
        self.assertEqual(self.snippet("aaa")["defaultAudioLanguage"], "en-US")
        self.server.writes.clear()
        self.ok("rollback")
        self.assertEqual(self.server.writes, [])
        self.ok("verify")
        self.ok("apply")
        for video_id in self.packages:
            self.assert_live(video_id, self.texts[video_id])
            self.assertEqual(self.server.thumbs[video_id][1], NEW_PNG)
        events = [h["event"] for h in self.record("aaa")["history"]]
        self.assertEqual(len(events), 6, events)

    def test_rollback_of_a_video_never_applied_does_nothing(self):
        self.server.writes.clear()
        self.ok("rollback")
        self.assertEqual(self.server.writes, [])

    def test_rollback_still_works_after_the_package_was_edited(self):
        self.ok("apply", "--only=aaa")
        self.put_package(base.with_title(self.packages["aaa"], "Claude Code: Edited Later"))
        self.ok("rollback", "--only=aaa")
        self.assert_restored("aaa")

    def test_rollback_after_half_done_apply_and_after_its_own_failed_thumbnail(self):
        self.server.faults = [("thumbnail", 400, {})]
        self.fails("apply", "--only=aaa")
        self.server.faults = [("thumbnail", 400, {})]
        self.fails("rollback", "--only=aaa")
        self.assertEqual(self.record("aaa")["status"], "标题已换回、缩略图未换回")
        self.server.writes.clear()
        self.ok("rollback", "--only=aaa")
        self.assertEqual(len(self.server.writes), 1)
        self.assert_restored("aaa")

    def test_damaged_old_thumbnail_stops_rollback_before_any_write(self):
        self.ok("apply")
        self.write(self.batch / "old-thumbs/aaa.jpg", b"\xff\xd8 other")
        self.server.writes.clear()
        self.assertIn("旧缩略图存档", self.fails("rollback"))
        self.assertEqual(self.server.writes, [])

    def test_verify_compares_with_new_or_old_according_to_the_record(self):
        self.ok("apply", "--only=aaa")
        out = self.ok("verify")
        self.assertIn("aaa（期望新值）", out)
        self.assertIn("-top（期望旧值）", out)
        self.assertIn("请到观看页人工看", out)
        self.server.writes.clear()
        self.snippet("aaa")["title"] = "Edited in Studio"
        out = self.fails("verify", "--only=aaa")
        self.assertIn("不一致  title（线上值 'Edited in Studio'，期望值 'Claude Code: Three New Habits'）", out)
        self.assertEqual(self.server.writes, [])


class ThumbnailOnlyTest(PublishCase):
    def setUp(self):
        super().setUp()
        package = copy.deepcopy(base.THUMB_ONLY)
        for item, finished in zip(package["sets"], self.packages["aaa"]["sets"]):
            item["thumbnail"] = finished["thumbnail"]
        self.put_package(package)
        self.stripped = package["description"]

    def test_only_the_thumbnail_and_forbidden_lines_change_and_rollback_restores(self):
        out = self.ok("apply", "--only=aaa")
        old = self.original["aaa"]["snippet"]
        self.assert_live("aaa", {"title": old["title"], "tags": old["tags"], "description": self.stripped})
        self.assertNotIn("patreon", self.snippet("aaa")["description"].lower())
        self.assertEqual(self.server.thumbs["aaa"], ("image/png", NEW_PNG))
        self.assertEqual(self.record("aaa")["status"], "描述已换、缩略图已换")
        self.assertIn("回读一致", out)
        out = self.ok("verify", "--only=aaa")
        self.assertIn("aaa（期望新值）", out)
        self.server.writes.clear()
        self.ok("apply", "--only=aaa")
        self.assertEqual(self.server.writes, [])
        self.ok("rollback", "--only=aaa")
        self.assert_live("aaa", old)
        self.assertEqual(self.server.thumbs["aaa"], ("image/jpeg", self.old_thumb("aaa")))
        self.assertEqual(self.record("aaa")["status"], "描述已换回、缩略图已换回")
        self.ok("verify", "--only=aaa")

    def test_without_forbidden_lines_only_the_thumbnail_is_sent(self):
        clean = base.OLD_DESCRIPTION.replace("Full article: https://www.patreon.com/posts/123\n", "")
        snapshot = json.loads((self.batch / "snapshot.json").read_text())
        archived = next(v for v in snapshot["videos"] if v["videoId"] == "aaa")
        for video in (self.server.videos["aaa"], archived):
            video["snippet"]["description"] = video["localizations"]["en"]["description"] = clean
        (self.batch / "snapshot.json").write_text(json.dumps(snapshot))
        self.server.writes.clear()
        self.ok("apply", "--only=aaa")
        self.assertEqual(len(self.server.writes), 1)
        self.assertIn("/thumbnails/set", self.server.writes[0])
        self.assertEqual(self.server.updates, [])
        self.ok("verify", "--only=aaa")


if __name__ == "__main__":
    unittest.main()
