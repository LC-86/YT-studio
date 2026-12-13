import json
import tempfile
import unittest
from pathlib import Path

from check_publish import validate, residuals


class Publish(unittest.TestCase):
    def setUp(self):
        self.data = dict(titles=["AI saves 4 hours", "AI for 3 teams", "AI and GPT"],
                         mainKeyword="AI", properNoun="AI", tags=["a b"],
                         description="0:00 Start\n0:10 Middle\n1:30 End\n#AI #GPT #API")
        self.assertEqual(list(validate(self.data, {})), [])

    def test_titles(self):
        for rule, title in [
            ("T1", "AI 3 " + "x"*51), ("T2", "try the new AI 3 times"), ("T2", "4 hours"),
            ("T3", "AI v3.2 in 2026"), ("T3", "AI GPT-6.3"), ("T4", "AI WOW NOW 4"),
            ("T5", "AI I tried 4"), ("T5", "AI my test 4"), ("T6", "AI: Stop 4"),
            ("T6", "AI: Why Your 4"), ("T8", "AI #4"), ("T8", "AI 4 Gary")]:
            with self.subTest(title=title):
                self.data["titles"][0] = title
                self.assertIn(rule, str(list(validate(self.data, {"names": ["Gary"]}))))

    def test_metadata(self):
        for field, value in [
            ("tags", ["a b", "b"*495]), ("description", "x"*5001), ("hashtags", ["#a"]),
            ("chapters", ["0:01 A", "0:15 B", "0:30 C"]), ("chapters", ["0:00 A", "0:09 B", "0:20 C"]),
            ("chapters", ["0:00 A", "0:11 B"]), ("chapters", ["0:00 A", "0:11 B", "0:25 "+"X"*41]),
            ("shorts", [{"title": "#Shorts"}]), ("shortsTitle", "x"*71)]:
            self.assertTrue(list(validate({**self.data, field: value}, {})), field)

    def test_spelling(self):
        with tempfile.TemporaryDirectory() as d:
            mapping, words, srt = [Path(d)/name for name in ("map", "words", "srt")]
            mapping.write_text("|Open AI|OpenAI|")
            words.write_text(json.dumps({"sentences": [{"lines": [[{"text": "Open"}, {"text": "AI"}]]}]}))
            srt.write_text("1\n00:00:00,000 --> 00:00:01,000\nopen\nAI")
            self.assertEqual(len(list(residuals(mapping, words, srt))), 2)


class Schema(unittest.TestCase):
    def test_cli(self):
        import subprocess
        import sys
        schema = json.loads(subprocess.check_output(
            [sys.executable, Path(__file__).with_name("check_publish.py"), "--schema"]))
        self.assertEqual(schema["$schema"], "https://json-schema.org/draft/2020-12/schema")
        self.assertEqual(schema["type"], "object")
        self.assertEqual(set(schema["required"]), {"titles", "description", "tags"})
        p = schema["properties"]
        self.assertEqual(set(p), set("titles mainKeyword properNoun description chapters hashtags tags shorts".split()))
        titles, mapping = p["titles"]["oneOf"]
        self.assertEqual(mapping["required"], list("ABC"))
        self.assertEqual((titles["minItems"], titles["maxItems"]), (3, 3))
        self.assertEqual(titles["items"]["oneOf"][0]["maxLength"], 55)
        self.assertEqual(p["description"]["maxLength"], 5000)
        self.assertEqual(p["chapters"]["minItems"], 3)
        self.assertEqual((p["hashtags"]["minItems"], p["hashtags"]["maxItems"]), (3, 5))
        self.assertEqual(p["tags"]["items"]["maxLength"], 500)
        self.assertEqual(p["shorts"]["oneOf"][0]["oneOf"][0]["maxLength"], 70)
