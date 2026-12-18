"""#64 Recovery across independent local approvals with the same event IDs."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from delivery import Consumer
from test_delivery import event


class Isolation(unittest.TestCase):
    def test_independent_replay_after_interruption(self):
        a, b = Path(tempfile.mkdtemp()), Path(tempfile.mkdtemp())
        left, right = Consumer(a), Consumer(b)
        for v in (3, 1):
            left.accept(event(v))
        for v in (2, 1, 3, 2):
            right.accept(event(v) | {"actor": "other"})
        crashed = subprocess.run(
            [sys.executable, str(Path(__file__).with_name("test_delivery.py")), "crash", str(a)],
            timeout=10,
            check=False,
        )
        self.assertEqual(crashed.returncode, 73)
        inode = (a / "action-2.json").stat().st_ino
        self.assertFalse((a / "ack-2.json").exists())
        recovered = Consumer(a)
        with self.assertRaises(ValueError):
            recovered.accept(event(2) | {"actor": "other"})
        for v in (2, 3, 1, 2):
            recovered.accept(event(v))
        self.assertEqual(inode, (a / "action-2.json").stat().st_ino)
        for root, actor in ((a, "operator"), (b, "other")):
            c = Consumer(root)
            self.assertEqual(c.effects, [event(v) | {"actor": actor} for v in (1, 2, 3)])
            self.assertEqual(c.latest, c.effects[-1])
            self.assertEqual(len(list(root.glob("action-*.json"))), 3)
            self.assertEqual(len(list(root.glob("ack-*.json"))), 3)
