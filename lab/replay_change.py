"""Project authorized Registry decisions into a private local receipt stream."""

import fcntl
import re
from datetime import UTC, datetime

from approval.delivery import Consumer


def _event(row, version):
    decided = version != 1
    stamp = row["decided" if decided else "created"]
    at = datetime.strptime(stamp, "%Y-%m-%d %H:%M:%S").replace(tzinfo=UTC)
    return {
        "version": version,
        "id": row["proposal"] + "-" + str(version),
        "actor": row["reviewer" if decided else "writer"],
        "time": int(at.timestamp()),
        "state": ("submitted", "reviewed", row["state"])[version - 1],
    }


def replay(home, history, tool, proposal, order):
    # Always go through the current approval grant. A receipt is not an entitlement.
    def read():
        rows = history("/history", {"tool": tool})
        matches = [r for r in rows if r["proposal"] == proposal]
        if len(matches) != 1 or not re.fullmatch("[0-9a-f]{32}", proposal):
            raise ValueError("no matching proposal in recent history")
        return matches[0]

    with (home / "replay.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        row = read()
        if row["state"] not in ("approved", "rejected") or not row["reviewer"]:
            raise ValueError("decision not recorded")
        if len(order) > 64 or any(x not in ("1", "2", "3") for x in order):
            raise ValueError("expected steps 1, 2 or 3")
        # Policy evaluation and final decision are derived from the same committed
        # transition. No additional human review or external action is performed.
        events = {str(v): _event(row, v) for v in (1, 2, 3)}
        destination = home / "receipts" / proposal
        destination.mkdir(mode=0o700, parents=True, exist_ok=True)
        consumer = Consumer(destination)
        if any(events.get(str(v)) != event for v, event in consumer.events.items()):
            raise ValueError("receipt does not match the decision")
        for step in order or events:
            consumer.accept(events[step])
        if read() != row:
            raise ValueError("approval record changed")
        return {
            "proposal": proposal,
            "tool": tool,
            "latest": consumer.latest,
            "waiting_for": consumer.gap,
            "effects": consumer.effects,
            "local_only": True,
            "reviewed_is_derived": True,
        }
