import json
import os
import tempfile
from pathlib import Path


def compatible_identity(same_id, same_version, identical):
    return same_id == same_version == identical


def valid_transition(previous, current):
    if previous == "start":
        return current == "submitted"
    if previous == "submitted":
        return current == "reviewed"
    if previous == "reviewed":
        return current == "approved" or current == "rejected"
    return False


def valid_metadata(event_id, actor):
    if len(event_id) == 0 or len(actor) == 0:
        return False
    if event_id.startswith(" ") or event_id.endswith(" "):
        return False
    if actor.startswith(" ") or actor.endswith(" "):
        return False
    return not any(ch in "\r\n" for ch in event_id + actor)


def receipt_matches(action, ack, action_matches, ack_matches):
    return (
        (ack is False or action is True)
        and (action is False or action_matches is True)
        and (ack is False or ack_matches is True)
    )


def ordered_effect(prior_complete, event, action, ack):
    if action is False and ack is False:
        return True
    return prior_complete is True and event is True


def event_keys(names):
    return len(names) == 5 and set(names) == {"version", "id", "actor", "time", "state"}


def receipt_name(name):
    return name in (
        "action-1.json",
        "action-2.json",
        "action-3.json",
        "ack-1.json",
        "ack-2.json",
        "ack-3.json",
    )


def _decode_event(pairs):
    if not event_keys([key for key, _ in pairs]):
        raise ValueError("ambiguous event envelope")
    return dict(pairs)


class Consumer:
    """One trusted directory and one writer per synthetic approval.

    Immutable event files double as local action receipts via exclusive hard links.
    Recovery covers process exit, not power loss or remote side effects.
    """

    def __init__(self, root):
        self.root = Path(root)
        self.events = {}
        self.ids = {}
        self.cursor = 0
        for path in self.root.glob("event-*.json"):
            event = json.loads(path.read_text(), object_pairs_hook=_decode_event)
            if path != self._path("event", event["version"]):
                raise ValueError("incorrect filename")
            self._validate(event)
            self._index(event)
        self._check_receipts()
        self._drain(None)

    def _check_receipts(self):
        """Check the whole stored prefix before repairing even the first missing ack."""
        for pattern in ("action-*.json", "ack-*.json"):
            if any(not receipt_name(p.name) for p in self.root.glob(pattern)):
                raise ValueError("unknown receipt filename")
        prior_complete = True
        for v in (1, 2, 3):
            source = self._path("event", v)
            action = self._path("action", v)
            ack = self._path("ack", v)
            present, confirmed = action.exists(), ack.exists()
            if (
                action.is_symlink()
                or ack.is_symlink()
                or not ordered_effect(
                    prior_complete, v in self.events, present, confirmed
                )
                or not receipt_matches(
                    present,
                    confirmed,
                    present and source.samefile(action),
                    confirmed and source.samefile(ack),
                )
            ):
                raise ValueError("inconsistent stored receipts")
            prior_complete = confirmed

    def _path(self, kind, v):
        return self.root / f"{kind}-{v}.json"

    @property
    def latest(self):
        return dict(self.events[max(self.events)]) if self.events else None

    @property
    def effects(self):
        return [
            json.loads(self._path("action", v).read_text())
            for v in range(1, self.cursor + 1)
        ]

    @property
    def gap(self):
        return self.cursor + 1 if self.cursor < max(self.events, default=0) else None

    def _validate(self, e):
        if type(e) is not dict or not event_keys(list(e)):
            raise ValueError("invalid envelope")
        v = e["version"]
        if (
            type(v) is not int
            or not 1 <= v <= 3
            or type(e["time"]) is not int
            or e["time"] < 0
        ):
            raise ValueError("invalid sequence or time")
        if not all(
            type(e[k]) is str for k in ("id", "actor", "state")
        ) or not valid_metadata(e["id"], e["actor"]):
            raise ValueError("invalid identity")
        if not valid_transition(("start", "submitted", "reviewed")[v - 1], e["state"]):
            raise ValueError("invalid approval stage")
        if not compatible_identity(
            e["id"] in self.ids, v in self.events, self.events.get(v) == e
        ):
            raise ValueError("conflicting history")

    def _index(self, e):
        self.events[e["version"]] = dict(e)
        self.ids[e["id"]] = e["version"]

    def accept(self, event, *, after_action=None):
        self._validate(event)
        v = event["version"]
        if v not in self.events:
            with tempfile.NamedTemporaryFile(
                mode="w", dir=self.root, delete=False
            ) as f:
                json.dump(event, f, sort_keys=True)
                f.flush()
                os.fsync(f.fileno())
            os.link(f.name, self._path("event", v))
            self._index(event)
        self._drain(after_action)

    def _drain(self, after_action):
        while self.cursor + 1 in self.events:
            v = self.cursor + 1
            source = self._path("event", v)
            for kind in ("action", "ack"):
                target = self._path(kind, v)
                try:
                    os.link(source, target)
                except FileExistsError:
                    if not source.samefile(target):
                        raise ValueError("conflicting receipt") from None
                else:
                    if kind == "action" and after_action:
                        after_action()
            self.cursor = v
