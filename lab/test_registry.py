import tempfile
import unittest
from pathlib import Path

from registry import Registry
from validation import validate_definition

READ = {"id": "tool.read", "type": "lookup", "attributes": {"max_length": 32}}
SEARCH = {"id": "tool.search", "type": "search", "attributes": {"limit": 5}}


class Store(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "catalog.db"
        self.db = Registry(self.path)
        self.db.publish(READ, 0)
        self.db.publish(SEARCH, 0)

    def test_restart_filter(self):
        db = Registry(self.path)
        self.assertEqual(db.catalog("lookup"), [dict(READ, version=1)])
        self.assertEqual(db.catalog("search"), [dict(SEARCH, version=1)])

    def test_validation(self):
        for d in [
            dict(READ, id="../x"),
            dict(READ, extra=True),
            dict(READ, type="other"),
            dict(READ, attributes={"max_length": 33}),
            dict(SEARCH, attributes={"limit": False}),
            dict(SEARCH, attributes={"limit": 0}),
            dict(SEARCH, attributes={"max_length": 5}),
        ]:
            with self.assertRaises(ValueError):
                validate_definition(d)

    def test_versions(self):
        import sqlite3

        from registry import Conflict

        v2 = dict(READ, attributes={"max_length": 15})
        self.db.publish(v2, 1)
        self.assertEqual(Registry(self.path).read("tool.read"), dict(v2, version=2))
        self.assertEqual(self.db.read("tool.read", 1), dict(READ, version=1))
        with self.assertRaises(Conflict):
            self.db.publish(READ, 1)
        with self.assertRaises(ValueError):
            self.db.publish(READ, True)
        for verb in ["DELETE FROM tools", "UPDATE tools SET version=20"]:
            with (
                self.assertRaises(sqlite3.IntegrityError),
                self.db.transaction(True) as conn,
            ):
                conn.execute(verb)

    def test_concurrent(self):
        from concurrent.futures import ThreadPoolExecutor

        from registry import Conflict

        def submit(n):
            try:
                self.db.publish(dict(READ, attributes={"max_length": n}), 1)
                return True
            except Conflict:
                return False

        with ThreadPoolExecutor(2) as pool:
            self.assertEqual(sum(pool.map(submit, [2, 3])), 1)
        self.assertEqual(self.db.read("tool.read")["version"], 2)
