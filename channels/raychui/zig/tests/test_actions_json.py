import json
import unittest
from pathlib import Path

from zigkit.actions import TAKEABLE


class ActionCatalog(unittest.TestCase):
    def test_catalog(self):
        catalog = json.loads((Path(__file__).parents[1] / "actions.json").read_text())
        for entry in catalog.values():
            self.assertTrue(entry.pop("gloss").strip())
        self.assertEqual(catalog, json.loads(json.dumps(TAKEABLE)))
