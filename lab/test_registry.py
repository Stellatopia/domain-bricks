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

    def inventory(self):
        import json

        row = json.loads(Path(__file__).with_name("catalog.json").read_text())[0]
        self.db.publish(row, 0)
        return row

    def versions(self):
        import sqlite3
        from contextlib import closing

        with closing(sqlite3.connect(self.path)) as db:
            return list(
                db.execute(
                    "SELECT version FROM tools WHERE id='inventory.lookup' ORDER BY version"
                )
            )

    def test_DB06_atomic_validation(self):
        row = self.inventory()
        with self.assertRaises(ValueError):
            self.db.publish(dict(row, attributes={"warehouse": False}), 1)
        self.assertEqual(Registry(self.path).read(row["id"]), dict(row, version=1))

    def test_DB08_concurrent(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier

        from registry import Conflict

        row = self.inventory()
        gate = Barrier(2, timeout=5)

        def submit(n):
            store = Registry(self.path)
            gate.wait()
            try:
                return store.publish(dict(row, attributes={"warehouse": n}), 1)
            except Conflict:
                return None

        with ThreadPoolExecutor(2) as pool:
            results = list(pool.map(submit, ["W10", "W11"]))
        self.assertEqual(results.count(None), 1)
        self.assertEqual(self.versions(), [(1,), (2,)])
        self.assertEqual(
            Registry(self.path).read(row["id"]), next(r for r in results if r)
        )

    def test_DB09_abort(self):
        import sqlite3

        row = self.inventory()
        with self.db.transaction(True) as db:
            db.execute(
                "CREATE TRIGGER fault AFTER INSERT ON tools WHEN NEW.version=2 BEGIN SELECT RAISE(ABORT,'precommit'); END"
            )
        with self.assertRaisesRegex(sqlite3.IntegrityError, "precommit"):
            self.db.publish(dict(row, attributes={"warehouse": "W10"}), 1)
        self.assertEqual(self.versions(), [(1,)])
        self.assertEqual(Registry(self.path).read(row["id"]), dict(row, version=1))
