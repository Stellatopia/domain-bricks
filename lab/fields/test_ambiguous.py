"""#62 Do not silently reinterpret historical records on a duplicate JSON key."""

import tempfile
import unittest
from pathlib import Path

from records import Catalog


class AmbiguousHistory(unittest.TestCase):
    def test_duplicate_snapshot_key(self):
        path = Path(tempfile.mkdtemp()) / "snapshot.json"
        catalog = Catalog(path)
        catalog.publish(20)
        catalog.add("site", "site", {"enabled": True})
        catalog.add("record", "item", {"quantity": 10, "site": "site"})
        catalog.publish(10)
        original = path.read_text()
        for field, replacement in [
            ('"rules":', '"rules": [1], "rules":'),
            ('"revision": 1', '"revision": 2, "revision": 1'),
            ('"quantity": 10', '"quantity": 10, "quantity": 2'),
            ('"site": "site"', r'"s\u0069te": "missing", "site": "site"'),
        ]:
            with self.subTest(field=field):
                self.assertIn(field, original)
                mutated = original.replace(field, replacement, 1)
                path.write_text(mutated)
                with self.assertRaises(ValueError):
                    Catalog(path)
                self.assertEqual(path.read_text(), mutated)
        path.write_text(original)
        self.assertEqual(Catalog(path).get("record")["revision"], 1)
