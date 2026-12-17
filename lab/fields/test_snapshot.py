"""Reopen, failure and pagination controls for the synthetic catalog."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from records import Catalog


class Snapshot(unittest.TestCase):
    def setUp(self):
        self.path = Path(tempfile.mkdtemp()) / "records.json"
        self.c = Catalog(self.path)
        self.c.publish(10)
        self.c.add("s", "site", {"enabled": False})

    def test_failed_publish_and_defensive_copy(self):
        with (
            patch("records.os.replace", side_effect=OSError),
            self.assertRaises(OSError),
        ):
            self.c.publish(1)
        fields = {"site": "s", "quantity": 10}
        self.c.add("x", "item", fields)
        fields["quantity"] = 0
        self.c.get("x")["fields"]["quantity"] = 1
        for view in (self.c, Catalog(self.path)):
            self.assertEqual(view.query({"x"}, "or"), (1, ["x"]))
            self.assertEqual(view.get("x")["revision"], 1)

    def test_unknown_revision(self):
        data = json.loads(self.path.read_text())
        data["rows"][0]["revision"] = 0
        self.path.write_text(json.dumps(data))
        with self.assertRaises(ValueError):
            Catalog(self.path)

    def test_scope_and_bounds(self):
        for kwargs in (
            {"limit": False},
            {"limit": 0},
            {"offset": -1},
            {"low": 10, "high": 2},
        ):
            with self.assertRaises(ValueError):
                self.c.query(set(), "and", **kwargs)
        with self.assertRaises(ValueError):
            self.c.query("s", "or")
        with self.assertRaises(ValueError):
            self.c.add("s", "site", {"enabled": True})
