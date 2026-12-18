"""One synchronous evaluation. Facts and current state belong to the caller.
Delivery consumes committed outcomes only; this adapter never performs actions.
"""

import json
import operator
import re

from transitions import Machine


class Refusal(ValueError):
    pass


class _Duplicate(dict):
    """Keep a malformed object distinguishable from a plain dict at validation."""


def _unique(pairs):
    d = dict(pairs)
    if len(d) != len(pairs):
        return _Duplicate(d)
    return d


def _name(s):
    return (
        type(s) is str
        and bool(s.strip())
        and s == s.strip()
        and s != "*"
        and s.isprintable()
    )


def _load(raw):
    try:
        d = json.loads(raw, object_pairs_hook=_unique, parse_constant=_invalid)
    except (ValueError, TypeError, RecursionError):
        raise Refusal("invalid_definition") from None
    if (
        type(d) is not dict
        or set(d) != {"id", "revision", "initial", "states", "edges"}
        or not _name(d["id"])
        or type(d["revision"]) is not int
        or d["revision"] < 1
        or type(d["states"]) is not list
        or not all(map(_name, d["states"]))
        or len(set(d["states"])) != len(d["states"])
        or type(d["edges"]) is not list
    ):
        raise Refusal("invalid_definition")
    if d["initial"] not in d["states"]:
        raise Refusal("invalid_state")
    return d


def _invalid(_):
    raise Refusal("invalid_definition")


def initialize(raw):
    d = _load(raw)
    return d["initial"], d["revision"]


def _matches(c, facts):
    if c is None:
        return True
    if (
        type(c) is not dict
        or set(c) != {"left", "op", "right"}
        or type(c["left"]) is not str
        or not re.fullmatch(r"resource\.[a-zA-Z_][a-zA-Z_0-9]*", c["left"])
        or type(c["op"]) is not str
        or type(c["right"]) is not dict
        or set(c["right"]) != {"literal"}
    ):
        raise Refusal("invalid_condition")
    try:
        encoded = json.dumps(c, ensure_ascii=False, separators=(",", ":")).encode()
    except (ValueError, RecursionError):
        raise Refusal("invalid_condition") from None
    a, b = facts.get(c["left"]), c["right"]["literal"]
    ops = {"eq": operator.eq, "ne": operator.ne}
    if type(a) is int:
        ops.update(lt=operator.lt, le=operator.le, gt=operator.gt, ge=operator.ge)
    if (
        len(encoded) > 4096
        or type(a) not in (int, str, bool)
        or type(a) is not type(b)
        or type(a) is int
        and max(abs(a), abs(b)) > 1000000
        or c["op"] not in ops
    ):
        raise Refusal("invalid_condition")
    return ops[c["op"]](a, b)


def evaluate(raw, current, trigger, facts):
    d = _load(raw)
    states = d["states"]
    if type(current) is not str or current not in states:
        raise Refusal("invalid_state")
    if type(facts) is not dict or not _name(trigger):
        raise Refusal("invalid_definition")
    candidates = []
    for edge in d["edges"]:
        if type(edge) is not dict or not _name(edge.get("from")):
            raise Refusal("invalid_definition")
        if edge["from"] != current:
            continue
        if not _name(edge.get("trigger")):
            raise Refusal("invalid_definition")
        if edge["trigger"] != trigger:
            continue
        if set(edge) - {"condition"} != {"from", "trigger", "to"} or not _name(
            edge["to"]
        ):
            raise Refusal("invalid_definition")
        if _matches(edge.get("condition"), facts):
            candidates.append(edge["to"])
    if not candidates:
        raise Refusal("no_transition")
    if len(candidates) != 1:
        raise Refusal("ambiguous")
    if candidates[0] not in states:
        raise Refusal("invalid_state")
    # Never bind a user-controlled state or trigger to a Python method.
    names = {s: f"s{i}" for i, s in enumerate(states)}
    machine = Machine(
        states=list(names.values()),
        initial=names[current],
        auto_transitions=False,
        queued=False,
        ignore_invalid_triggers=False,
    )
    machine.add_transition("advance", names[current], names[candidates[0]])
    machine.advance()
    return states[int(machine.state[1:])], d["revision"]
