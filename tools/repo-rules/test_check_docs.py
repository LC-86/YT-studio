import tempfile
import unittest
from pathlib import Path

from check_docs import problems


class Links(unittest.TestCase):
    def test_relative(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "频道档案.md"
            p.write_text("[stub](频道档案.md) [web](https://example.org) [ok](#local) ![](missing.png)")
            self.assertEqual(len(list(problems(p))), 2)
            p.write_text("[ok](./) [x](../prompts/foo) [y](../repackage/20261207)")
            self.assertEqual(len(list(problems(p))), 2)
