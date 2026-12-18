"""Shared literal F39 input/output vectors and isolated native execution checks."""

import json
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from pathlib import Path

import pytest

import policy

ROOT = Path(__file__).parent
RAW = (ROOT / "review.json").read_text()
CASES = json.loads((ROOT / "vectors.json").read_text())


@pytest.mark.parametrize("current,trigger,facts,target,error", CASES)
def test_shared_vectors(current, trigger, facts, target, error):
    before = deepcopy(facts)
    assert policy.initialize(RAW) == ("draft", 1)
    if error:
        with pytest.raises(policy.Refusal, match=f"^{error}$"):
            policy.evaluate(RAW, current, trigger, facts)
    else:
        assert policy.evaluate(RAW, current, trigger, facts) == (target, 1)
    assert facts == before


def test_pinned_parallel():
    other = RAW.replace('"revision": 1', '"revision": 2').replace(":80", ":90")
    facts = {"resource.score": 80}

    def decide(raw):
        return policy.evaluate(raw, "submitted", "review", facts)

    with ThreadPoolExecutor(max_workers=4) as pool:
        assert (
            list(pool.map(decide, [RAW, other] * 20))
            == [("approved", 1), ("rejected", 2)] * 20
        )


@pytest.mark.parametrize("reverse", [False, True])
@pytest.mark.parametrize(
    "op,error", [("lt", ""), ("ge", "ambiguous"), ("eval", "invalid_condition")]
)
def test_frozen_comparisons(monkeypatch, reverse, op, error):
    definition = json.loads(RAW)
    definition["edges"][2]["condition"]["op"] = op
    if reverse:
        definition["edges"].reverse()
    calls = []
    original = policy._matches

    def count(c, f):
        calls.append(c["op"])
        return original(c, f)

    monkeypatch.setattr(policy, "_matches", count)
    args = (json.dumps(definition), "submitted", "review", {"resource.score": 80})
    if error:
        with pytest.raises(policy.Refusal, match=error):
            policy.evaluate(*args)
    else:
        assert policy.evaluate(*args) == ("approved", 1)
    order = [op, "ge"] if reverse else ["ge", op]
    assert calls == (["eval"] if order[0] == "eval" else order)


@pytest.mark.parametrize(
    "change,reason",
    [
        (('"to":"approved"', '"to":"*"'), "invalid_definition"),
        (('"op":"lt"', '"op":"lt","op":"lt"'), "invalid_condition"),
        (('"literal":80', '"literal":80,"literal":80'), "invalid_condition"),
    ],
)
def test_active_malformed(change, reason):
    with pytest.raises(policy.Refusal, match=reason):
        policy.evaluate(
            RAW.replace(*change), "submitted", "review", {"resource.score": 80}
        )
