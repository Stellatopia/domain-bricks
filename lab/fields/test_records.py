"""#62/#63. Trusted single-writer synthetic snapshot, no DDL or database.

Site(enabled) and item(site, quantity, optional priority). Published ceilings
apply only to new items. Query visible items by quantity >= 10 and/or high
priority, with inclusive quantity bounds. Sort by numeric quantity then ID.
"""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from records import Catalog


class Cases(unittest.TestCase):
    def setUp(self):
        self.file = Path(tempfile.mkdtemp()) / "catalog.json"
        self.c = Catalog(self.file)
        self.c.publish(10)
        self.c.add("s", "site", {"enabled": True})

    def item(self, key, quantity, **extra):
        self.c.add(key, "item", {"site": "s", "quantity": quantity, **extra})

    def test_restart(self):
        self.item("a", 10)
        self.c.publish(5)
        with self.assertRaises(ValueError):
            self.item("b", 10)
        self.item("b", 5)
        r = subprocess.run(
            [sys.executable, str(Path(__file__).resolve()), "show", str(self.file)],
            text=True,
            capture_output=True,
            check=True,
            timeout=5,
        )
        self.assertEqual(r.stdout.strip(), "1 10 2 5")
        self.assertEqual(Catalog(self.file).get("s")["fields"], {"enabled": True})

    def test_reject(self):
        before = self.file.read_bytes()
        for fields in (
            {"quantity": True},
            {"quantity": -1},
            {"quantity": 11},
            {"quantity": 1, "priority": "urgent"},
            {"quantity": 1, "site": "missing"},
            {"quantity": 1, "enabled": False},
            {"quantity": "2"},
            {},
        ):
            with self.assertRaises(ValueError):
                self.c.add("x", "item", {"site": "s", **fields})
        with self.assertRaises(ValueError):
            self.c.add("other", "site", {"enabled": 1})
        self.assertEqual(before, self.file.read_bytes())

    def test_visible_union(self):
        for k, n, p in [
            ("a", 10, "low"),
            ("b", 2, "high"),
            ("c", 10, "high"),
            ("d", 2, "low"),
            ("hidden", 1, "high"),
        ]:
            self.item(k, n, priority=p)
        self.item("e", 2)
        visible = set("abcde")
        self.assertEqual(self.c.query(visible, "or"), (3, ["b", "a", "c"]))
        self.assertEqual(self.c.query(visible, "and"), (1, ["c"]))
        self.assertEqual(self.c.query(visible, "or", low=2, high=2), (1, ["b"]))
        self.assertEqual(self.c.query(visible, "or", low=10), (2, ["a", "c"]))
        first = self.c.query(visible, "or", limit=2)
        last = self.c.query(visible, "or", offset=2, limit=2)
        self.assertEqual(
            (first[0], last[0], first[1] + last[1]), (3, 3, ["b", "a", "c"])
        )
        self.assertEqual(self.c.query(set(), "or"), (0, []))


if __name__ == "__main__":
    if sys.argv[1:2] == ["show"]:
        c = Catalog(Path(sys.argv[2]))
        print(
            *(
                v
                for k in ("a", "b")
                for v in (c.get(k)["revision"], c.get(k)["fields"]["quantity"])
            )
        )
    else:
        unittest.main()
