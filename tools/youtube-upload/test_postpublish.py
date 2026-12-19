"""收尾写网关：只用 CliCase 的回环假服务和假令牌。"""
import json
from dataclasses import replace
from unittest import mock

from test_cli import CHANNEL, CliCase

import guard
import youtube_api as yt

ALLOW = guard.POSTPUBLISH_ALLOW
# 14–16 期用北京时间 2026-12-18 回传的原文，17 期用收尾清单核对过的原文；不从授权清单反推预期。
COMMENTS = json.loads(guard.POSTPUBLISH_COMMENTS.read_text(encoding="utf-8"))
TARGETS = {"lThOIAdzXLo": "PLTNDxc7H9mEk", "8M0dAdyRdHA": "PLWlAJQfJHHRQ", "2XIidwMZlsM": "PLWlAJQfJHHRQ"}
PLAY = "playlistItems.insert"
COMMENT = "commentThreads.insert"
V14, V15, V16 = TARGETS
V17 = "GWIRYc-SoLs"


class PostpublishTest(CliCase):
    def setUp(self):
        super().setUp()
        self.api = yt.YouTube(self.root / "secrets")
        self.fake.status = {"privacyStatus": "public"}
        self.fake.video = {"snippet": {"channelId": CHANNEL}}
        self.play = guard.PostpublishPermit(V14, PLAY, ALLOW, playlist_id=TARGETS[V14])
        self.comment = guard.PostpublishPermit(V14, COMMENT, ALLOW, comment=COMMENTS[V14])
        self.play16 = guard.PostpublishPermit(V16, PLAY, ALLOW, playlist_id=TARGETS[V16])
        self.comment16 = guard.PostpublishPermit(V16, COMMENT, ALLOW, comment=COMMENTS[V16])
        self.play17 = guard.PostpublishPermit(V17, PLAY, ALLOW, playlist_id="PLWlAJQfJHHRQ")
        self.comment17 = guard.PostpublishPermit(V17, COMMENT, ALLOW, comment=COMMENTS[V17])

    def test_all_six_approved_requests_check_channel_and_public_video(self):
        self.check_approved_requests(TARGETS)

    def test_public_ep17_approved_without_write_protection(self):
        self.assertNotIn(V17, [row["videoId"] for row in guard.PROTECTED])
        self.check_approved_requests({V17: self.play17.playlist_id})

    def check_approved_requests(self, targets):
        for video_id, playlist in targets.items():
            text = COMMENTS[video_id]
            for action, args, expected in (
                (PLAY, {"playlist_id": playlist}, {"playlistId": playlist,
                    "resourceId": {"kind": "youtube#video", "videoId": video_id}}),
                (COMMENT, {"comment": text}, {"channelId": CHANNEL, "videoId": video_id,
                    "topLevelComment": {"snippet": {"textOriginal": text}}}),
            ):
                with self.subTest(video=video_id, action=action):
                    result = self.api.postpublish(video_id=video_id, action=action, allow_path=ALLOW, **args)
                    self.assertEqual(result, {"id": "new-item"})
                    self.assertEqual(self.fake.reads[-2:], [
                        ("/channels", {"part": ["id,snippet"], "mine": ["true"]}),
                        ("/videos", {"part": ["snippet,status"], "id": [video_id]})])
                    self.assertEqual(self.fake.writes[-1], f"/{action.split('.')[0]}?part=snippet")
                    self.assertEqual(self.fake.inserts[-1], {"snippet": expected})
        self.assertEqual(len(self.fake.writes), 2 * len(targets))

    def test_ep16_ep17_private_or_scheduled_blocks_both_actions(self):
        for status in ({"privacyStatus": "private"},
                       {"privacyStatus": "private", "publishAt": "2099-01-01T23:00:00+08:00"}):
            self.fake.status = status
            for permit in (self.play16, self.comment16, self.play17, self.comment17):
                with self.subTest(video=permit.video_id, status=status, action=permit.action), self.assertRaises(guard.ProtectedEpisode):
                    self.api._call("POST", *permit.request(yt.API), permit=permit)
        self.assertEqual([path for path, _ in self.fake.reads], ["/channels", "/videos"] * 8)
        self.assertEqual(self.fake.writes, [])

    def test_ep17_approval_is_exact_and_revocable(self):
        for invalid in (replace(self.comment16, comment=COMMENTS[V16] + "!"),
                        replace(self.play17, video_id="unapproved"),
                        replace(self.play17, playlist_id=TARGETS[V14]),
                        replace(self.comment17, comment=COMMENTS[V17] + "!")):
            self.denied(invalid, "POST", *invalid.request(yt.API))
        with self.assertRaises(guard.ProtectedEpisode):
            self.api.postpublish(video_id=V17, action="comments.insert", allow_path=ALLOW, comment=COMMENTS[V17])
        row, = (r for r in json.loads(ALLOW.read_text()) if r["video_id"] == V17)
        for rows in ([], [row, row], [row, {**row, "video_id": "other"}], [{**row, "episode": 14}],
                     [{**row, "actions": [COMMENT]}], [{**row, "actions": [PLAY, "comments.insert"]}]):
            path = self.write("test-allow.json", json.dumps(rows))
            with mock.patch.object(guard, "POSTPUBLISH_ALLOW", path):
                self.denied(replace(self.play17, allow_path=path), "POST", *self.play17.request(yt.API))

    def test_only_outer_whitespace_and_crlf_normalized_before_hash_and_send(self):
        text = COMMENTS[V14]
        self.assertIn("\n\n", text)
        self.api.postpublish(video_id=V14, action=COMMENT, allow_path=ALLOW,
                             comment=" \t" + text.replace("\n", "\r\n") + "\n")
        self.assertEqual(self.fake.inserts[0]["snippet"]["topLevelComment"]["snippet"]["textOriginal"], text)

    def denied(self, permit, method, url, data, headers=None):
        with self.assertRaisesRegex(guard.ProtectedEpisode, "E_PROTECTED_EPISODE"):
            self.api._call(method, url, data, headers, permit=permit)
        self.assertEqual(self.fake.tokens, 0)
        self.assertEqual(self.fake.writes, [])

    def test_no_implicit_approval_or_external_manifest(self):
        with self.assertRaises(guard.ProtectedEpisode):
            self.api.postpublish(video_id=V14, action=PLAY, playlist_id=TARGETS[V14])
        with self.assertRaises(guard.ProtectedEpisode):
            self.api.postpublish(video_id=V14, action=COMMENT, comment=COMMENTS[V14])
        forged = self.write("postpublish_allow.json", ALLOW.read_bytes())
        for permit in (self.play, self.comment):
            url, data = permit.request(yt.API)
            for invalid in (None, guard.WritePermit("other"), replace(permit, allow_path=None),
                            replace(permit, allow_path=forged), replace(permit, allow_path=self.root / "absent"),
                            replace(permit, video_id=""), replace(permit, action="")):
                self.denied(invalid, "POST", url, data)

    def test_no_other_writes_even_with_a_permit(self):
        for video_id, playlist in TARGETS.items():
            permit = guard.PostpublishPermit(video_id, PLAY, ALLOW, playlist_id=playlist)
            for method, route in (("PUT", "videos?part=snippet"), ("PUT", "videos?part=status"),
                                  ("POST", "videos?uploadType=resumable"), ("POST", "captions?part=snippet"),
                                  ("POST", f"thumbnails/set?videoId={video_id}"), ("DELETE", "playlistItems?id=x"),
                                  ("PUT", "commentThreads?part=snippet"), ("POST", "comments?part=snippet")):
                with self.subTest(video=video_id, method=method, route=route):
                    self.denied(permit, method, f"{yt.API}/{route}", json.dumps({"id": video_id}).encode())
            self.denied(guard.WritePermit("other"), "PUT", f"{yt.API}/videos?part=status",
                        json.dumps({"id": video_id, "status": {"privacyStatus": "private"}}).encode())

    def test_ordinary_permit_cannot_be_reused_for_protected_uploads(self):
        ordinary = guard.WritePermit("other")
        metadata = json.dumps({"snippet": {"videoId": V14}}).encode()
        self.denied(ordinary, "POST", f"{yt.UPLOAD}/videos?uploadType=resumable", metadata)
        self.denied(ordinary, "POST", f"{yt.UPLOAD}/captions?uploadType=multipart&part=snippet",
                    b"--fake\r\nContent-Type: application/json\r\n\r\n" + metadata + b"\r\n--fake--\r\n")
        self.denied(ordinary, "POST", f"{yt.UPLOAD}/thumbnails/set?videoId={V14}", b"image")
        self.denied(ordinary, "PUT", f"{yt.API}/commentThreads?part=snippet", metadata)

    def test_endpoint_method_query_headers_and_wire_body_are_bound(self):
        for permit, other in ((self.play, self.comment), (self.comment, self.play)):
            url, data = permit.request(yt.API)
            for method in ("GET", "PUT", "PATCH", "DELETE", "post"):
                self.denied(permit, method, url, data)
            self.denied(permit, "POST", *other.request(yt.API))
            for target in (other.request(yt.API)[0], url + "&part=status", yt.API + "/videos?part=snippet",
                           url.replace(yt.API, "https://invalid.example")):
                self.denied(permit, "POST", target, data)
            self.denied(permit, "POST", url, data, {"Authorization": "Bearer other"})
            self.denied(permit, "POST", url, data, {"X-HTTP-Method-Override": "PUT"})
            for bad in (data.replace(V14.encode(), V15.encode()), data.replace(b'"snippet":', b'"extra":0,"snippet":'),
                        data.replace(b'"videoId":', b'"videoId":"other","videoId":'), b"{}", None):
                self.denied(permit, "POST", url, bad)
        for permit, old, new in ((self.play, "youtube#video", "youtube#channel"),
                                 (self.play, TARGETS[V14], TARGETS[V15]), (self.comment, CHANNEL, "other"),
                                 (self.comment, "vibe", "Vibe"), (self.comment, "textOriginal", "parentId")):
            url, data = permit.request(yt.API)
            self.denied(permit, "POST", url, data.replace(old.encode(), new.encode()))

    def test_wrong_playlist_or_text_and_mixed_payloads(self):
        text = COMMENTS[V14]
        for action, args in ([(PLAY, {"playlist_id": p}) for p in (TARGETS[V15], "other", None)] +
                             [(COMMENT, {"comment": t}) for t in (None, "\r\n ", "\ud800", text[:-1] + "!", COMMENTS[V15],
                               text.replace("\n\n", "\n"), text.replace("\n\n", "\r\r"))] +
                             [(a, {"playlist_id": TARGETS[V14], "comment": text}) for a in (PLAY, COMMENT)]):
            with self.assertRaises(guard.ProtectedEpisode):
                self.api.postpublish(video_id=V14, action=action, allow_path=ALLOW, **args)
        self.assertEqual(self.fake.tokens, 0)

    def test_incomplete_ambiguous_or_revoked_approval_fails_closed(self):
        rows = json.loads(ALLOW.read_text(encoding="utf-8"))
        for bad in (rows[1:], rows + rows[:1], [{**rows[0], "actions": [COMMENT]}],
                    [{**rows[0], "episode": 15}], [{}], None):
            path = self.write("test-allow.json", json.dumps(bad))
            with mock.patch.object(guard, "POSTPUBLISH_ALLOW", path):
                self.denied(replace(self.play, allow_path=path), "POST", *self.play.request(yt.API))

    def test_channel_and_video_ownership_locks(self):
        for permit in (self.play, self.comment, self.play16, self.comment16, self.play17, self.comment17):
            good = self.fake.channels[0]
            self.fake.channels = [{**good, "snippet": {"title": "Ray Chui", "customUrl": "@other"}}]
            with self.assertRaises(guard.WrongChannel):
                self.api._call("POST", *permit.request(yt.API), permit=permit)
            self.fake.channels = [good]
            with mock.patch.dict(self.fake.video, {"snippet": {"channelId": "other"}}):
                with self.assertRaises(guard.WrongChannel):
                    self.api._call("POST", *permit.request(yt.API), permit=permit)
        self.assertEqual(self.fake.writes, [])

    def test_scheduled_private_unlisted_or_unknown_is_not_public(self):
        for state in ("private", "unlisted", None):
            self.fake.status = {"privacyStatus": state, "publishAt": "2099-01-01T12:00:00+08:00"}
            with self.assertRaises(guard.ProtectedEpisode):
                self.api.postpublish(video_id=V14, action=PLAY, allow_path=ALLOW, playlist_id=TARGETS[V14])
        self.assertEqual(self.fake.writes, [])

    def test_401_rechecks_channel_and_publication_before_retry(self):
        self.fake.faults = [("/commentThreads", 401)]
        self.api.postpublish(video_id=V16, action=COMMENT, allow_path=ALLOW, comment=COMMENTS[V16] + "\n")
        self.assertEqual(self.fake.tokens, 2)
        self.assertEqual([path for path, _ in self.fake.reads], ["/channels", "/videos"] * 2)
        self.assertEqual(self.fake.inserts[0], self.fake.inserts[1])
