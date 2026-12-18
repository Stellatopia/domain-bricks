"""The transport may escape a scalar without changing its compact UTF-8 size."""

import json
from pathlib import Path

import pytest

import policy

SIZES = json.loads(Path(__file__).with_name("condition_sizes.json").read_text())


@pytest.mark.parametrize("case", SIZES)
def test_compact_limit(case):
    encoded = case["token"] * case["count"] + "x" * case["padding"]
    value = json.loads('"' + encoded + '"')
    raw = (
        '{"id":"review","revision":1,"states":["submitted","approved"],"initial":"submitted",'
        '"edges":[{"from":"submitted","trigger":"review","to":"approved","condition":'
        '{"left":"resource.tag","op":"eq","right":{"literal":"' + encoded + '"}}}]}'
    )
    args = (raw, "submitted", "review", {"resource.tag": value})
    if case["valid"]:
        assert policy.evaluate(*args) == ("approved", 1)
    else:
        with pytest.raises(policy.Refusal, match="^invalid_condition$"):
            policy.evaluate(*args)
