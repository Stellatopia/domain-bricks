"""#64 Inconsistent acknowledgments must not trigger new actions on restart."""

import json
import os
import tempfile
import unittest
from pathlib import Path

from delivery import Consumer
from test_delivery import event


class ReceiptRecovery(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        for v in (1, 2):
            (self.root / f"event-{v}.json").write_text(json.dumps(event(v)))

    def link(self, v, kind, source=None):
        os.link(self.root / f"event-{source or v}.json", self.root / f"{kind}-{v}.json")

    def test_ack_without_effect(self):
        self.link(1, "ack")
        with self.assertRaises(ValueError):
            Consumer(self.root)
        self.assertFalse((self.root / "action-1.json").exists())

    def test_future_effect_before_previous_ack(self):
        self.link(1, "action")
        self.link(2, "action")
        with self.assertRaises(ValueError):
            Consumer(self.root)
        self.assertFalse((self.root / "ack-1.json").exists())

    def test_wrong_future_ack_blocks_earlier_actions(self):
        self.link(2, "ack", source=1)
        with self.assertRaises(ValueError):
            Consumer(self.root)
        self.assertEqual(list(self.root.glob("action-*.json")), [])

    def test_valid_partial_prefix(self):
        self.link(1, "action")
        inode = (self.root / "action-1.json").stat().st_ino
        self.assertEqual(Consumer(self.root).effects, [event(1), event(2)])
        self.assertEqual((self.root / "action-1.json").stat().st_ino, inode)
