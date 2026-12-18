"""Measure only the received JSON value, including internal whitespace and escapes."""

import json
from pathlib import Path

import pytest

import policy

SIZES = json.loads(Path(__file__).with_name("condition_sizes.json").read_text())


@pytest.mark.parametrize("case", SIZES)
def test_received_limit(case):
    encoded = case["token"] * case["count"] + "x" * case["padding"]
    value = json.loads('"' + encoded + '"')
    raw = (
        '{"id":"review","revision":1,"states":["submitted","approved"],"initial":"submitted",'
        '"edges":[{"from":"submitted","trigger":"review","to":"approved","condition":'
        '{"left":"resource.tag","op":"eq","right":{"literal":"' + encoded + '"}}}]}'
    )
    raw = raw.replace(
        '"condition":{', '"condition":   {' + " " * case.get("internal", 0)
    )
    raw = raw.replace("}}}]}", "}}    }]}")
    args = (raw, "submitted", "review", {"resource.tag": value})
    if case["valid"]:
        assert policy.evaluate(*args) == ("approved", 1)
    else:
        with pytest.raises(policy.Refusal, match="^invalid_condition$"):
            policy.evaluate(*args)
