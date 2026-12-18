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
        if isinstance(raw, (bytes, bytearray)):
            raw = raw.decode("utf-8")
        elif isinstance(raw, str):
            raw.encode("utf-8")
        d = json.loads(raw, object_pairs_hook=_unique, parse_constant=_invalid)
    except (ValueError, TypeError, RecursionError):
        raise Refusal("invalid_definition") from None
    if (
        type(d) is not dict
        or set(d) != {"id", "revision", "initial", "states", "edges"}
        or not _name(d["id"])
        or type(d["revision"]) is not int
        or not 1 <= d["revision"] <= 2147483647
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


_SEPARATOR = re.compile(r"[\s,]*")
_COLON = re.compile(r"\s*:\s*")


def _members(raw):
    """Yield exact value slices of an already validated JSON object or array.

    The standard decoder consumes nested values and escaped strings. Only
    whitespace, delimiters and object keys are outside the measured slice.
    """
    decoder = json.JSONDecoder()
    cursor = 1
    while True:
        cursor = _SEPARATOR.match(raw, cursor).end()
        if raw[cursor] in "]}":
            return
        key = None
        if raw[0] == "{":
            key, cursor = decoder.raw_decode(raw, cursor)
            cursor = _COLON.match(raw, cursor).end()
        _, end = decoder.raw_decode(raw, cursor)
        yield key, raw[cursor:end]
        cursor = end


def _edge_values(raw):
    if isinstance(raw, (bytes, bytearray)):
        raw = raw.decode("utf-8")
    edges = next(value for key, value in _members(raw.strip()) if key == "edges")
    for _, edge in _members(edges):
        yield edge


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
    a, b = facts.get(c["left"]), c["right"]["literal"]
    # The JSON decoder can return isolated surrogate code points. They are
    # not Unicode scalar values and must never participate in eq or ne.
    try:
        for value in (a, b):
            if type(value) is str:
                value.encode("utf-8")
    except UnicodeEncodeError:
        raise Refusal("invalid_condition") from None
    ops = {"eq": operator.eq, "ne": operator.ne}
    if type(a) is int:
        ops.update(lt=operator.lt, le=operator.le, gt=operator.gt, ge=operator.ge)
    if (
        type(a) not in (int, str, bool)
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
    for edge, raw_edge in zip(d["edges"], _edge_values(raw), strict=True):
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
        if edge.get("condition") is not None:
            source = next(v for k, v in _members(raw_edge) if k == "condition")
            if len(source.encode("utf-8")) > 4096:
                raise Refusal("invalid_condition")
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
