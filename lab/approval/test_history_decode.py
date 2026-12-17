"""#64 Recovery must reject ambiguity before any consumer action."""

import json
import tempfile
import unittest
from pathlib import Path

from delivery import Consumer
from test_delivery import event


class HistoryDecode(unittest.TestCase):
    def test_ambiguous_history_never_triggers_a_pending_effect(self):
        for name, content in [
            ("event-2.json", '{"actor":"other",' + json.dumps(event(2))[1:]),
            ("event-2.json", r'{"\u0069d":"e1",' + json.dumps(event(2))[1:]),
            ("action-01.json", json.dumps(event(1))),
            ("ack-4.json", json.dumps(event(2))),
        ]:
            with self.subTest(name=name, content=content):
                root = Path(tempfile.mkdtemp())
                (root / "event-1.json").write_text(json.dumps(event(1)))
                (root / name).write_text(content)
                with self.assertRaises(ValueError):
                    Consumer(root)
                self.assertFalse((root / "action-1.json").exists())
                self.assertEqual((root / name).read_text(), content)
