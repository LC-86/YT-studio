import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import words_to_srt as srt


class Conversion(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.src = Path(tmp.name) / "words.json"
        self.out = self.src.with_suffix(".srt")
        self.out.write_bytes(b"original\xff")
        self.word = dict(start=0, end=1, text="Hello")
        self.sentences = [dict(start=0, end=1, lines=[[self.word]])]

    def convert(self, *args):
        self.src.write_text(json.dumps(dict(version=1, sentences=self.sentences)))
        return srt.main([str(self.src), "-o", str(self.out), *args])

    def rejected(self, *args):
        self.assertEqual(self.convert(*args), 1)
        self.assertEqual(self.out.read_bytes(), b"original\xff")
        self.assertEqual(set(self.out.parent.iterdir()), {self.src, self.out})

    def test_conversion(self):
        self.assertEqual(self.convert("--duration", "1"), 0)
        self.assertEqual(srt.parse_srt(self.out.read_text()), [(0, 1, "Hello")])

    def test_preserve(self):
        self.rejected("--check-text", str(self.src))
        self.rejected("--duration", ".9")
        with patch.object(srt.os, "replace", side_effect=OSError("failed")):
            self.rejected()
        self.word["end"] = 2
        self.rejected()
        self.sentences.clear()
        self.rejected()
