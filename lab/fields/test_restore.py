"""#62/#63 Synthetic writer invariants and permission changes."""

import json
import tempfile
import unittest
from pathlib import Path

from records import Catalog


class Restore(unittest.TestCase):
    def setUp(self):
        self.path = Path(tempfile.mkdtemp()) / "table.json"
        c = Catalog(self.path)
        c.publish(20)
        c.add("s", "site", {"enabled": True})
        c.publish(10)
        for key in ["c", "b", "a"]:
            c.add(key, "item", {"site": "s", "quantity": 10})
        self.data = json.loads(self.path.read_text())

    def test_restore_shape(self):
        for malformed in (
            self.data | {"rows": {}},
            self.data | {"rules": {"1": 1}},
            self.data | {"metadata": True},
            {"rows": []},
            {"rules": [1]},
        ):
            self.path.write_text(json.dumps(malformed))
            with self.subTest(snapshot=malformed), self.assertRaises(ValueError):
                Catalog(self.path)

    def test_history_order(self):
        self.data["rows"][-1]["revision"] = 1
        self.path.write_text(json.dumps(self.data))
        with self.assertRaises(ValueError):
            Catalog(self.path)

    def test_unexpected_record_key(self):
        self.data["rows"][0]["extra"] = True
        self.path.write_text(json.dumps(self.data))
        with self.assertRaises(ValueError):
            Catalog(self.path)

    def test_recount_after_scope_change(self):
        c = Catalog(self.path)
        self.assertEqual(c.query(set("abc"), "or", limit=1), (3, ["a"]))
        self.assertEqual(c.query(set("ac"), "or", offset=1, limit=1), (2, ["c"]))
        self.assertEqual(c.get("a")["revision"], 2)
