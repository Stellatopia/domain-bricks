"""Domain Bricks #68 stale writer handoff, using synthetic data only.

The current writer retires item A while a second instance still holds the
earlier snapshot. The stale instance must not add C, delete B or publish a
rule. A writer reopened afterwards still performs both writes, without
reviving A.

``records`` resolves from ``PYTHONPATH=lab/fields``.
"""

import tempfile
import unittest
from pathlib import Path

from records import Catalog

REJECTED = (RuntimeError, ValueError)
B_FIELDS = {"site": "s", "quantity": 2}
C_FIELDS = {"site": "s", "quantity": 4}


class WriterHandoff(unittest.TestCase):
    def stale_handoff(self):
        """Site S and items A and B exist, and a second instance is open when
        the first writer retires A. Return the path, the stale instance and
        the committed bytes."""
        folder = self.enterContext(tempfile.TemporaryDirectory())
        path = Path(folder) / "catalog.json"
        first = Catalog(path)
        first.publish(10)
        first.add("s", "site", {"enabled": True})
        first.add("a", "item", {"site": "s", "quantity": 10})
        first.add("b", "item", B_FIELDS)
        stale = Catalog(path)
        first.delete("a", writable={"a"})
        return path, stale, path.read_bytes()

    def assert_only_b(self, path):
        """A stays retired, B is intact and C is absent."""
        fresh = Catalog(path)
        with self.assertRaises(KeyError):
            fresh.get("a")
        self.assertEqual(
            fresh.get("b"),
            {"id": "b", "kind": "item", "fields": B_FIELDS, "revision": 1},
        )
        with self.assertRaises(KeyError):
            fresh.get("c")

    def assert_only_c(self, path, revision):
        """A stays retired, B is retired and C exists under ``revision``."""
        fresh = Catalog(path)
        for key in ("a", "b"):
            with self.assertRaises(KeyError):
                fresh.get(key)
        self.assertEqual(
            fresh.get("c"),
            {"id": "c", "kind": "item", "fields": C_FIELDS, "revision": revision},
        )

    def test_stale_add_is_rejected(self):
        path, stale, committed = self.stale_handoff()
        with self.assertRaises(REJECTED):
            stale.add("c", "item", C_FIELDS)
        self.assertEqual(path.read_bytes(), committed)
        self.assert_only_b(path)
        fresh = Catalog(path)
        fresh.add("c", "item", C_FIELDS)
        fresh.delete("b", writable={"b"})
        self.assert_only_c(path, 1)

    def test_stale_delete_is_rejected(self):
        path, stale, committed = self.stale_handoff()
        with self.assertRaises(REJECTED):
            stale.delete("b", writable={"b"})
        self.assertEqual(path.read_bytes(), committed)
        self.assert_only_b(path)
        fresh = Catalog(path)
        fresh.delete("b", writable={"b"})
        fresh.add("c", "item", C_FIELDS)
        self.assert_only_c(path, 1)

    def test_stale_publish_is_rejected(self):
        path, stale, committed = self.stale_handoff()
        with self.assertRaises(REJECTED):
            stale.publish(5)
        self.assertEqual(path.read_bytes(), committed)
        self.assert_only_b(path)
        fresh = Catalog(path)
        fresh.publish(5)
        fresh.add("c", "item", C_FIELDS)
        fresh.delete("b", writable={"b"})
        self.assert_only_c(path, 2)
