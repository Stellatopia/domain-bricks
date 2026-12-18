"""Publication size and mixed-catalog compatibility at the scoped read boundary."""

import json
import tempfile
import unittest
from pathlib import Path

from registry import Registry

LIMIT = 16384
STOCK = json.loads(Path(__file__).with_name("catalog.json").read_text())[0]


def sized(size):
    empty = dict(STOCK, description="")
    overhead = len(
        json.dumps(empty, ensure_ascii=False, separators=(",", ":")).encode()
    )
    return dict(empty, description="量" + "x" * (size - overhead - len("量".encode())))


class Publication(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "store.sqlite"
        self.store = Registry(self.path)

    def test_no_partial_first_write(self):
        with self.assertRaisesRegex(ValueError, "definition too large"):
            self.store.publish(dict(STOCK, description="x" * 1048576), 0)
        self.assertIsNone(Registry(self.path).read(STOCK["id"]))

    def test_utf8_boundary_and_revision(self):
        original = self.store.publish(sized(LIMIT), 0)
        with self.assertRaisesRegex(ValueError, "definition too large"):
            self.store.publish(sized(LIMIT + 1), 1)
        reopened = Registry(self.path)
        self.assertEqual(reopened.read(STOCK["id"]), original)
        self.assertIsNone(reopened.read(STOCK["id"], 2))
        self.assertEqual(reopened.publish(STOCK, 1)["version"], 2)

    def test_mixed_discovery(self):
        token = self.store.enroll("reader")
        for definition in (
            STOCK,
            {"id": "tool.read", "type": "lookup", "attributes": {"max_length": 9}},
            {"id": "tool.search", "type": "search", "attributes": {"limit": 3}},
        ):
            self.store.publish(definition, 0)
            self.store.grant("reader", definition["id"], "read")
        rows = [
            self.store.scoped(token, page=(None, 1, i))["items"][0] for i in range(3)
        ]
        for row in rows:
            self.assertEqual(
                set(row),
                {"id", "type", "version", "attributes", "description", "input_schema"},
            )
            self.assertTrue(row["description"].strip())
            self.assertIs(row["input_schema"]["additionalProperties"], False)
        self.assertEqual(rows[1]["input_schema"]["properties"]["query"]["maxLength"], 9)
