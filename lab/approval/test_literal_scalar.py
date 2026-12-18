"""Preserve valid literal values; reject malformed UTF-16 escapes before comparison."""

import json
from pathlib import Path

import pytest

import policy

CASES = json.loads(Path(__file__).with_name("unicode_cases.json").read_text())


@pytest.mark.parametrize("token,fact,valid", CASES)
@pytest.mark.parametrize("op", ["eq", "ne"])
def test_literal_scalar(token, fact, valid, op):
    raw = (
        '{"id":"review","revision":1,"states":["submitted","approved"],"initial":"submitted",'
        '"edges":[{"from":"submitted","trigger":"review","to":"approved","condition":'
        '{"left":"resource.tag","op":"'
        + op
        + '","right":{"literal":"'
        + token
        + '"}}}]}'
    )
    args = (raw, "submitted", "review", {"resource.tag": fact})
    if valid and op == "eq":
        assert policy.evaluate(*args) == ("approved", 1)
    else:
        error = "no_transition" if valid else "invalid_condition"
        with pytest.raises(policy.Refusal, match=f"^{error}$"):
            policy.evaluate(*args)
