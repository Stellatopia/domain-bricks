import json
import pytest
from delivery import Consumer


def test_clean_files_and_identity(tmp_path):
    c = Consumer(tmp_path)
    e = dict(id="A", version=1, actor="Ada", time=0, state="submitted")
    with pytest.raises(ValueError):
        c.accept(e | {"actor": "\t"})
    assert not list(tmp_path.iterdir())
    c.accept(e)
    assert len(list(tmp_path.iterdir())) == 3


def rule(revision=1, ceiling=10):
    return dict(
        id="claims",
        revision=revision,
        initial="reviewed",
        states=["reviewed", "approved", "rejected"],
        edges=[
            {
                "from": "reviewed",
                "trigger": "process",
                "to": state,
                "condition": {
                    "left": "resource.amount",
                    "op": op,
                    "right": {"literal": ceiling},
                },
            }
            for state, op in [("approved", "le"), ("rejected", "gt")]
        ],
    )


def run(doc, amount=8, state="reviewed"):
    from policy import evaluate

    return evaluate(json.dumps(doc), state, "process", {"resource.amount": amount})


def test_decide():
    from policy import initialize

    assert initialize(json.dumps(rule())) == ("reviewed", 1)
    assert run(rule()) == ("approved", 1)
    assert run(rule(2, 5)) == ("rejected", 2)
    assert run(rule(), 12) == ("rejected", 1)
    d = rule()
    d["edges"][0]["to"] = "reviewed"
    assert run(d) == ("reviewed", 1)


@pytest.mark.parametrize("amount", [True, "1", None, 10**7, 1.0])
def test_bounds(amount):
    with pytest.raises(ValueError, match="invalid_condition"):
        run(rule(), amount)


def test_refuse():
    from policy import evaluate

    with pytest.raises(ValueError, match="invalid_state"):
        run(rule(), state="missing")
    with pytest.raises(ValueError, match="no_transition"):
        run(rule(), state="approved")
    d = rule()
    d["edges"][1].pop("condition")
    with pytest.raises(ValueError, match="ambiguous"):
        run(d)
    d["edges"][0]["condition"]["op"] = "eval"
    with pytest.raises(ValueError, match="invalid_condition"):
        run(d)
    with pytest.raises(ValueError, match="invalid_definition"):
        evaluate(
            json.dumps(rule()).replace('"revision": 1', '"revision":2,"revision":1'),
            "reviewed",
            "process",
            {},
        )
