"""只连回环假服务。所有 OAuth、回执和状态文件都在 CliCase 的临时目录。"""
import contextlib
import io
import json
import os
import stat
import threading
import unittest
import urllib.request
from datetime import datetime, timedelta
from unittest import mock
from urllib.parse import parse_qs, urlencode, urlsplit

from test_cli import CHANNEL, SECRETS, CliCase

import guard
import halt
import manifest as mf
import upload
import youtube_api as yt

PROTECTED = [(14, "ep14-agentic-engineering", "lThOIAdzXLo"),
             (15, "ep15-codex-persistent-workflow", "8M0dAdyRdHA"),
             (16, "ep16-gpt-6-3-post-training", "2XIidwMZlsM")]


class GatewayCase(CliCase):
    def setUp(self):
        super().setUp()
        self.directory = self.root / "secrets"
        env = mock.patch.dict(os.environ, {"TZ": "America/Los_Angeles"})
        env.start()
        self.addCleanup(env.stop)

    def clean_output(self, value):
        for secret in (*SECRETS, "Authorization", "Bearer ", "new-refresh-value"):
            self.assertNotIn(secret, value)

    def command(self, *args, entry=upload.main):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err), self.assertNoLogs(level="DEBUG"):
            code = entry(list(args))
        self.clean_output(out.getvalue() + err.getvalue())
        self.assertEqual(err.getvalue(), "")
        return code, json.loads(out.getvalue())


class LockTest(GatewayCase):
    def test_bad_channel_blocks_every_entry_before_writing(self):
        good = self.fake.channels[0]
        self.write("secrets/state-e.json", json.dumps({"long": {"video": {"id": "vid1"}}}))
        for channels in ([], [good, good], [{**good, "id": "other"}],
                         [{**good, "snippet": {**good["snippet"], "title": "LC"}}],
                         [{**good, "snippet": {**good["snippet"], "customUrl": "@other"}}]):
            with self.subTest(channels=channels):
                self.fake.channels = channels
                for args in ((), ("--reschedule", "2099-01-01T23:00:00+08:00", "--only", "long"),
                             ("--unschedule", "--only", "long"), ("--halt",)):
                    code, out = self.run_cli(*args)
                    self.assertEqual(code, 18, out)
                    self.assertIn("E_WRONG_CHANNEL_LOCK", out)
                with self.assertRaises(guard.WrongChannel):
                    yt.YouTube(self.directory).update_status("vid1", {"privacyStatus": "private"})
                self.assertEqual(self.fake.writes, [])
        self.assertTrue(all(path == "/channels" and query == {"part": ["id,snippet"], "mine": ["true"]}
                            for path, query in self.fake.reads))

    def test_manifest_cannot_retarget_or_set_an_alternate_auth_id(self):
        self.manifest.write_text(json.dumps({**self.manifest_data, "channelHandle": "@lc"}))
        self.assertEqual(self.run_cli()[0], 18)
        self.assertEqual(self.run_cli("--auth", "--channel-id", "other")[0], 18)
        self.assertEqual(self.fake.tokens, 0)
        self.assertEqual(self.fake.writes, [])

    def test_wrong_insert_response_stops_before_thumbnail_or_caption(self):
        self.fake.return_channel = "other"
        self.assertEqual(self.run_cli()[0], 18)
        self.assertNotIn("video", self.state())
        self.assertFalse(any(p.startswith(("/thumbnails", "/captions")) for p in self.fake.writes))

    def test_refresh_after_401_revalidates_before_retry(self):
        self.fake.faults = [("chunk", 401)]
        self.assertEqual(self.run_cli()[0], 0)
        self.assertEqual([p for p, _ in self.fake.reads].count("/channels"), 2)

    def test_aliases_ids_and_paths_block_before_auth(self):
        for number, slug, video_id in PROTECTED:
            for ref in (number, str(number), slug, slug.split("-", 1)[1], video_id, f"EP0{number}",
                        f"episode_{number}", f"第 {number} 期", f"{number}-other"):
                with self.subTest(ref=ref):
                    self.manifest.write_text(json.dumps({**self.manifest_data, "episode": ref}))
                    code, out = self.run_cli()
                    self.assertEqual(code, 19, out)
                    self.assertIn("E_PROTECTED_EPISODE", out)
                    self.assertEqual(self.command("--halt", "--episode", str(ref))[0], 19)
            original = self.manifest
            self.manifest = self.write(f"{slug}/publish/upload.json", json.dumps(self.manifest_data))
            self.assertEqual(self.run_cli()[0], 19)
            self.manifest = original
            self.manifest.write_text(json.dumps(self.manifest_data))
            self.write("secrets/state-e.json", json.dumps({"long": {"video": {"id": video_id}}}))
            for args in ((), ("--unschedule", "--only", "long"), ("--halt",)):
                self.assertEqual(self.run_cli(*args)[0], 19)
        self.assertEqual(self.fake.tokens, 0)
        self.assertEqual(self.fake.writes, [])

    def test_api_methods_cannot_bypass_protection(self):
        api = yt.YouTube(self.directory)
        with self.assertRaises(guard.ProtectedEpisode):
            api._call("PUT", yt.API + "/videos?part=status", b"{}")
        for num, slug, video_id in PROTECTED:
            for method, args in ((api.start_upload, ({}, {"episode": num}, 1)),
                                 (api.send_file, ("unused", self.root / slug / "v.mp4")),
                                 (api.insert_caption, ({"snippet": {"videoId": video_id}}, self.manifest)),
                                 (api.update_status, (video_id, {})), (api.unschedule, (video_id, {}, {})),
                                 (api.update_snippet, (video_id, {})), (api.set_thumbnail, (video_id, self.manifest))):
                with self.assertRaises(guard.ProtectedEpisode):
                    method(*args)
        guard.assert_writable("ep140", "17-not-protected", {"tags": ["14"], "categoryId": "15"})
        self.assertEqual(self.fake.tokens, 0)
        self.assertEqual(self.fake.writes, [])


class ProbeTest(GatewayCase):
    def probe(self, code, status):
        actual, result = self.command("--preflight", "--json")
        self.assertEqual((actual, result["status"]), (code, status))
        self.assertEqual(result["schema"], "youtube.preflight.v1")
        path = self.directory / "token-meta.json"
        self.clean_output(path.read_text())
        self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
        meta = json.loads(path.read_text())
        self.assertTrue(meta["last_probe_at_bj"].endswith("+08:00"))
        self.assertEqual(meta["last_probe_ok"], code in (0, 10, 11))
        self.assertEqual(self.fake.writes, [])
        return meta

    def test_legacy_and_known_expirations(self):
        meta = self.probe(11, "UNKNOWN_EXPIRY_OK")
        self.assertEqual(meta["expiry_source"], "unknown")
        self.assertIsNone(meta["refresh_expires_at_bj"])
        for hours, code, status in ((48, 0, "OK"), (24, 10, "EXPIRING_24H"), (-1, 17, "EXPIRED")):
            expires = datetime.now(mf.BJ) + timedelta(hours=hours)
            self.write("secrets/token-meta.json", json.dumps({"expiry_source": "oauth_field",
                                                             "refresh_expires_at_bj": expires.isoformat()}))
            self.probe(code, status)
        self.assertEqual(self.fake.tokens, 3)

    def test_credential_failure_is_not_a_network_failure(self):
        self.fake.token_fields = {"error_description": "Authorization: Bearer " + " ".join(SECRETS)}
        for fault in (400, 401, 503, "drop"):
            self.fake.faults = [("token", fault)]
            if fault in (400, 401):
                self.probe(17, "EXPIRED")
            else:
                self.probe(13, "UNREACHABLE")
        self.fake.token_fields["error"] = "invalid_grant"
        self.probe(17, "EXPIRED")
        self.fake.token_fields.clear()
        self.fake.channels = []
        self.probe(18, "WRONG_CHANNEL")
        self.fake.faults = [("/channels", 503)]
        self.probe(13, "UNREACHABLE")

    def test_api_errors_do_not_echo_headers_or_credentials(self):
        self.fake.token_fields = {"error_description": "Authorization: Bearer " + " ".join(SECRETS)}
        for status in (400, 403, 503):
            self.fake.faults = [("token", status)]
            code, out = self.run_cli()
            self.assertEqual(code, 1)
            self.assertIn(f"HTTP {status}", out)
            self.clean_output(out)
        self.fake.token_fields = {"access_token": "fake-access\nAuthorization: Bearer fake-refresh-token"}
        self.assertEqual(self.run_cli()[0], 1)
        self.assertEqual(self.fake.writes, [])

    def test_authorization_uses_new_access_before_committing_refresh_or_metadata(self):
        self.fake.token_fields = {"scope": " ".join(yt.SCOPES), "refresh_token": "new-refresh-value",
                                  "refresh_token_expires_in": 7200}

        def consent(url):
            self.clean_output(url)
            params = parse_qs(urlsplit(url).query)
            redirect = params["redirect_uri"][0]
            self.assertEqual(urlsplit(redirect).hostname, "127.0.0.1")
            callback = redirect + "?" + urlencode({"state": params["state"][0], "code": "local-code"})

            def respond():
                with urllib.request.urlopen(callback, timeout=5) as response:
                    response.read()
            thread = threading.Thread(target=respond)
            thread.start()
            self.addCleanup(thread.join)

        token = self.directory / "token.json"
        old = token.read_bytes()
        channels, self.fake.channels = self.fake.channels, []
        with self.assertRaises(guard.WrongChannel):
            yt.authorize(self.directory, say=consent)
        self.assertEqual(token.read_bytes(), old)
        self.assertFalse((self.directory / "token-meta.json").exists())
        self.fake.channels = channels
        yt.authorize(self.directory, say=consent)
        self.assertEqual(json.loads(token.read_text()), {"refresh_token": "new-refresh-value"})
        self.assertEqual(stat.S_IMODE(token.stat().st_mode), 0o600)
        meta = self.probe(10, "EXPIRING_24H")
        self.assertEqual(meta["channel_id"], CHANNEL)
        self.assertEqual(meta["refresh_token_expires_in"], 7200)
        self.assertEqual(meta["expiry_source"], "oauth_field")
        self.assertEqual(mf.parse_time(meta["refresh_expires_at_bj"]) - mf.parse_time(meta["issued_at_bj"]),
                         timedelta(hours=2))


class PrivateTest(GatewayCase):
    def test_private_only_ignores_even_stale_manifest_schedule(self):
        self.manifest_data["videos"][0]["publishAt"] = "2020-01-01T00:00:00Z"
        self.manifest.write_text(json.dumps(self.manifest_data))
        self.assertEqual(self.run_cli("--private-only")[0], 0)
        self.assertNotIn("publishAt", self.fake.inserts[0]["status"])
        self.assertEqual(self.fake.inserts[0]["status"]["privacyStatus"], "private")

    def test_null_schedule_is_not_serialized(self):
        self.manifest_data["videos"][0]["publishAt"] = None
        self.manifest.write_text(json.dumps(self.manifest_data))
        self.assertEqual(self.run_cli()[0], 0)
        self.assertNotIn("publishAt", self.fake.inserts[0]["status"])

    def test_private_only_never_resumes_a_scheduled_or_unknown_session(self):
        self.write("secrets/state-e.json", json.dumps({"long": {"session": "old"}}))
        self.assertNotEqual(self.run_cli("--private-only")[0], 0)
        self.assertEqual(self.fake.writes, [])

    def test_schedule_only_becomes_utc_in_request(self):
        self.manifest_data["videos"][0]["publishAt"] = "2099-01-01T23:00:00+08:00"
        self.manifest.write_text(json.dumps(self.manifest_data))
        self.assertEqual(self.run_cli()[0], 0)
        self.assertEqual(self.fake.inserts[0]["status"]["publishAt"], "2099-01-01T15:00:00Z")
        self.assertEqual(self.state()["video"]["status"]["publishAt"], "2099-01-01T23:00:00+08:00")


class HaltTest(GatewayCase):
    def setUp(self):
        super().setUp()
        self.fake.status = {"privacyStatus": "private", "publishAt": "2099-01-01T15:00:00Z",
                            "selfDeclaredMadeForKids": False, "uploadStatus": "processed"}
        self.write("secrets/state-e.json", json.dumps({"long": {"video": {"id": "vid1", "status": {
            **self.fake.status, "containsSyntheticMedia": True}}}}))

    def test_revoke_readback_state_receipt_and_idempotence(self):
        self.assertEqual(self.command("--list-schedule", "--json"), (0, [{"episode": "e", "videoId": "vid1",
                         "privacyStatus": "private", "publishAt_bj": "2099-01-01T23:00:00+08:00"}]))
        self.assertEqual(self.fake.tokens, 0)
        code, receipt = self.command("--video-id", "vid1", entry=halt.main)
        self.assertEqual(code, 0)
        self.assertEqual(receipt, json.loads((self.directory / "kill-receipt.json").read_text()))
        self.assertEqual(receipt["prev_publish_at_bj"], "2099-01-01T23:00:00+08:00")
        self.assertTrue(receipt["acted_at_bj"].endswith("+08:00"))
        self.assertTrue(receipt["verified_private"])
        self.assertEqual(self.fake.updates[0][1]["status"], {"privacyStatus": "private",
                         "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True})
        self.assertEqual([path for path, _ in self.fake.reads], ["/channels", "/videos", "/videos"])
        self.assertNotIn("publishAt", self.state()["video"]["status"])
        self.assertEqual(self.command("--list-schedule", "--json"), (0, []))
        self.fake.writes.clear()
        code, receipt = self.command("--halt", "--episode", "e")
        self.assertEqual((code, receipt["status"]), (0, "ALREADY_PRIVATE"))
        self.assertEqual(self.fake.writes, [])

    def test_ep17_allows_regular_status_write_and_halt_without_override(self):
        slug, video_id = "ep17-gpt-live-1-2-is-here", "GWIRYc-SoLs"
        video = {"id": video_id, "snippet": {"channelId": CHANNEL}, "status": self.fake.status}
        state = {"episode": slug, "long": {"video": video}}
        path = self.write(f"secrets/state-{slug}.json", json.dumps(state))
        guard.assert_writable(path, state)  # 与 flywheel gateway.state 的检查相同
        yt.YouTube(self.directory).update_status(video_id, self.fake.status)
        code, receipt = self.command("--halt", "--episode", slug, "--video-id", video_id, "--only", "long")
        self.assertEqual((code, receipt["status"], receipt["verified_private"]), (0, "STOPPED", True))
        self.assertEqual([body["id"] for _, body in self.fake.updates], [video_id, video_id])
        self.assertNotIn("publishAt", json.loads(path.read_text())["long"]["video"]["status"])

    def test_public_network_and_auth_failures_have_manual_fallback(self):
        for fault in ("public", ("/videos", "drop"), ("token", 400), ("/channels", 503)):
            if fault == "public":
                self.fake.status["privacyStatus"] = "public"
            else:
                self.fake.status["privacyStatus"] = "private"
                self.fake.faults = [fault]
            code, result = self.command("--halt", "--episode", "e")
            self.assertNotEqual(code, 0)
            self.assertEqual(result["status"], "E_ALREADY_PUBLIC" if fault == "public" else "STOP_UNCONFIRMED")
            self.assertEqual(result["studio_url"], "https://studio.youtube.com/video/vid1/edit")
            self.assertFalse(result["verified_private"])
        self.assertEqual(self.fake.writes, [])

    def test_mismatched_state_and_confirmation_cannot_bypass_lock(self):
        slug, video_id = PROTECTED[0][1:]
        self.write(f"secrets/state-{slug}.json", json.dumps({"long": {"video": {"id": "vid2"}}}))
        code, _ = self.command("--halt", "--episode", slug, "--include-protected", "--confirm-video-id", video_id)
        self.assertEqual(code, 19)
        self.assertEqual(self.fake.writes, [])

    def test_stale_readback_is_unconfirmed_and_does_not_clear_state(self):
        self.fake.stale = True
        code, result = self.command("--halt", str(self.manifest))
        self.assertNotEqual(code, 0)
        self.assertEqual(result["status"], "STOP_UNCONFIRMED")
        self.assertIn("publishAt", self.state()["video"]["status"])
        self.assertFalse((self.directory / "kill-receipt.json").exists())

    def test_emergency_exception_requires_both_flags_and_exact_id(self):
        for _, _, video_id in PROTECTED:
            for extra in ((), ("--include-protected",), ("--confirm-video-id", video_id),
                          ("--include-protected", "--confirm-video-id", "other")):
                self.assertEqual(self.command("--halt", "--video-id", video_id, *extra)[0], 19)
        self.assertEqual(self.fake.writes, [])
        video_id = PROTECTED[0][2]
        self.assertEqual(self.command("--halt", "--video-id", video_id, "--include-protected",
                                      "--confirm-video-id", video_id)[0], 0)
        self.assertEqual(len(self.fake.writes), 1)
        self.assertNotIn("publishAt", self.fake.updates[0][1]["status"])


if __name__ == "__main__":
    unittest.main()
