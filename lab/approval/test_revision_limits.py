"""Policy revisions must fit the existing PostgreSQL consumer column."""

import json
from pathlib import Path

import pytest

import policy
import test_consumer

database = test_consumer.db

ROOT = Path(__file__).parent
RAW = (ROOT / "review.json").read_text()


@pytest.mark.parametrize(
    "revision,valid", json.loads((ROOT / "revision_cases.json").read_text())
)
def test_revision_limits(revision, valid):
    raw = RAW.replace('"revision": 1', '"revision": ' + revision)
    for operation, args, state in (
        (policy.initialize, (), "draft"),
        (policy.evaluate, ("submitted", "review", {"resource.score": 80}), "approved"),
    ):
        if valid:
            assert operation(raw, *args) == (state, int(revision))
        else:
            with pytest.raises(policy.Refusal, match="^invalid_definition$"):
                operation(raw, *args)


def test_consumer_revision_range(database):
    from consumer import review
    from test_consumer import snapshot

    connect, observer = database
    with connect() as writer:
        for revision in ("0", "2147483648", "9223372036854775808"):
            with pytest.raises(policy.Refusal, match="^invalid_definition$"):
                review(
                    writer, 1, RAW.replace('"revision": 1', '"revision": ' + revision)
                )
            assert snapshot(observer) == ("submitted", [])
        maximum = RAW.replace('"revision": 1', '"revision": 2147483647')
        assert review(writer, 1, maximum) == ("approved", 2147483647)
        assert snapshot(observer) == ("approved", [(1, "approved", 2147483647)])
