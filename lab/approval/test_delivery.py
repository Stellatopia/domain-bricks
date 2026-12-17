"""DB #64. One synthetic approval stream, local atomic action receipts only.

Latest projection may skip versions. Ordered effects wait for contiguous history.
Identity conflicts fail closed. A crash after effect before ACK must not double count.
"""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from delivery import Consumer


def event(v):
    return {
        "id": f"e{v}",
        "version": v,
        "actor": "operator",
        "time": 100 + v,
        "state": ["submitted", "reviewed", "approved"][v - 1],
    }


class Delivery(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.c = Consumer(self.root)

    def test_orders(self):
        for v in (3, 1, 1, 2, 3):
            self.c.accept(event(v))
            self.assertEqual(self.c.latest, event(3))
        self.assertEqual(self.c.effects, [event(i) for i in (1, 2, 3)])

    def test_gap(self):
        for v in (1, 3):
            self.c.accept(event(v))
        self.assertEqual(self.c.gap, 2)
        self.assertEqual(self.c.effects, [event(1)])
        self.assertEqual(Consumer(self.root).gap, 2)

    def test_conflict(self):
        self.c.accept(event(1))
        for changes in [
            {"id": "x"},
            {"actor": "other"},
            {"version": 2},
            {"time": 500},
            {"version": True},
            {"state": "unknown"},
        ]:
            with self.assertRaises(ValueError):
                self.c.accept(event(1) | changes)
        self.assertEqual(Consumer(self.root).effects, [event(1)])

    def test_process_loss(self):
        self.c.accept(event(1))
        self.c.accept(event(3))
        r = subprocess.run(
            [sys.executable, str(Path(__file__).resolve()), "crash", str(self.root)],
            timeout=10,
            check=False,
        )
        self.assertEqual(r.returncode, 73)
        self.assertEqual(len(list(self.root.glob("action-*.json"))), 2)
        self.assertFalse((self.root / "ack-2.json").exists())
        c = Consumer(self.root)
        c.accept(event(2))
        self.assertEqual(c.effects, [event(i) for i in (1, 2, 3)])
        self.assertIsNone(c.gap)


if __name__ == "__main__":
    if sys.argv[1:2] == ["crash"]:
        import os

        Consumer(Path(sys.argv[2])).accept(event(2), after_action=lambda: os._exit(73))
    else:
        unittest.main()
