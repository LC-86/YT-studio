import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import manifest as mf  # noqa: E402

EPISODE = HERE.parent.parent / "channels/raychui/episodes/01-page-three"

MANIFEST = {
    "settings": {"categoryId": "28", "defaultLanguage": "en", "defaultAudioLanguage": "en", "license": "youtube",
                 "embeddable": True, "selfDeclaredMadeForKids": False, "containsSyntheticMedia": False,
                 "hasPaidProductPlacement": False, "notifySubscribers": True},
}
VIDEO = {"key": "long", "file": "a.mp4", "title": "T", "description": "D", "tags": ["a b", "c"],
         "publishAt": "2026-12-08T19:00:00Z"}


class RequestTest(unittest.TestCase):
    def test_private_with_schedule_and_every_declaration(self):
        request = mf.insert_request(MANIFEST, VIDEO)
        self.assertEqual(request["query"], {"part": mf.INSERT_PARTS, "notifySubscribers": "true"})
        self.assertEqual(request["body"], {
            "snippet": {"title": "T", "description": "D", "tags": ["a b", "c"], "categoryId": "28",
                        "defaultLanguage": "en", "defaultAudioLanguage": "en"},
            "status": {"privacyStatus": "private", "publishAt": "2026-12-08T19:00:00Z", "license": "youtube",
                       "embeddable": True, "selfDeclaredMadeForKids": False, "containsSyntheticMedia": False},
            "paidProductPlacementDetails": {"hasPaidProductPlacement": False},
        })

    def test_compare_only_normalizes_text_edges_and_line_endings(self):
        body = "x" * 2738 + "\n\nlast"
        self.assertEqual(len(body), 2744)
        for suffix in ("\n", "\r\n", "  \t"):
            video = dict(VIDEO, description=body + suffix)
            got = mf.insert_request(MANIFEST, video)["body"]
            got["snippet"]["description"] = body
            rows = mf.compare(MANIFEST, video, got, got)
            self.assertTrue(all(row[-1] for row in rows), repr(suffix))
            self.assertEqual(video["description"], body + suffix)
        video = dict(VIDEO, description="First\r\n\rLast\n", title=" T ", tags=[" a b", "c "])
        got = mf.insert_request(MANIFEST, video)["body"]
        got["snippet"].update(description="First\n\nLast", title="T", tags=["a b", "c"])
        self.assertTrue(all(row[-1] for row in mf.compare(MANIFEST, video, got, got)))

    def test_compare_rejects_body_or_tag_changes(self):
        video = dict(VIDEO, description="First\n\nLast", title="Two words")
        for key, value in [("description", v) for v in ("First\nLast", " First\n\nLast", "First", "First\n\nlast")] + [
                ("title", "Two  words"), ("tags", ["a b"]), ("tags", ["c", "a b"]),
                ("tags", ["A b", "c"]), ("tags", ["a  b", "c"]), ("tags", ["a b", "c", "d"])]:
            with self.subTest(key=key, value=value):
                got = mf.insert_request(MANIFEST, video)["body"]
                got["snippet"][key] = value
                self.assertFalse(all(row[-1] for row in mf.compare(MANIFEST, video, got, got)))
        video = dict(VIDEO, tags=[])
        got = mf.insert_request(MANIFEST, video)["body"]
        got["snippet"]["tags"] = ["added"]
        self.assertFalse(all(row[-1] for row in mf.compare(MANIFEST, video, got, got)))

    def test_refuses_past_schedule(self):
        with self.assertRaises(mf.ManifestError):
            mf.check_publish_at(VIDEO, datetime(2026, 12, 8, 18, 30, tzinfo=timezone.utc))
        mf.check_publish_at(VIDEO, datetime(2026, 12, 7, tzinfo=timezone.utc))

    def test_changed_file_stops_the_upload(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "a.mp4").write_bytes(b"changed")
            manifest = {"checksums": [], "videos": [{**VIDEO, "sha256": "0" * 64}]}
            with self.assertRaisesRegex(mf.ManifestError, "不一致"):
                mf.check_files(manifest, Path(tmp), Path(tmp))

    def test_episode_01_manifest_loads_and_every_file_has_a_checksum(self):
        manifest = mf.load(EPISODE / "publish/upload.json")
        sums = mf.expected_checksums(manifest, EPISODE)
        self.assertEqual([v["key"] for v in manifest["videos"]], ["long", "s1", "s2", "s3"])
        for video in manifest["videos"]:
            self.assertIn(video["file"], sums)
        self.assertEqual(mf.tag_length(manifest["videos"][0]["tags"]), 452)


if __name__ == "__main__":
    unittest.main()
