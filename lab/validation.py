"""Validation for the registry service: fixed catalog of codes, revisions, definitions."""

import json
import re

MAX_DEFINITION_BYTES = 16 * 1024

_CODE_RE = r"[a-z0-9][a-z0-9._-]{0,63}"
_MAX_REVISION = 2**63 - 1
# type -> (the only attribute it accepts, that attribute's inclusive upper bound)
_CATALOG = {"lookup": ("max_length", 32), "search": ("limit", 20)}


def validate_code(value):
    """Return value if it is a valid catalog code, else raise ValueError."""
    if not isinstance(value, str) or re.fullmatch(_CODE_RE, value) is None:
        raise ValueError(f"invalid code: {value!r}")
    return value


def validate_revision(value):
    """Return value if it is an int in 1..2**63-1 (bools rejected), else raise ValueError."""
    if (
        isinstance(value, bool)
        or not isinstance(value, int)
        or not 1 <= value <= _MAX_REVISION
    ):
        raise ValueError(f"invalid revision: {value!r}")
    return value


def validate_definition(d):
    """Return d if it is a valid catalog definition, else raise ValueError."""
    if not isinstance(d, dict) or not d:
        raise ValueError("invalid definition")
    try:
        size = len(
            json.dumps(
                d, ensure_ascii=False, separators=(",", ":"), allow_nan=False
            ).encode()
        )
    except (ValueError, TypeError, RecursionError):
        raise ValueError("invalid definition") from None
    if size > MAX_DEFINITION_BYTES:
        raise ValueError("definition too large")
    if d.get("type") in ("inventory", "ticket"):
        validate_code(d.get("id"))
        if (
            set(d) != {"id", "type", "attributes", "description", "input_schema"}
            or not isinstance(d["description"], str)
            or not d["description"].strip()
        ):
            raise ValueError("invalid definition")
        arg, attr = (
            ("sku", "warehouse") if d["type"] == "inventory" else ("ticket_id", "queue")
        )
        attrs = d["attributes"]
        if (
            not isinstance(attrs, dict)
            or set(attrs) != {attr}
            or not isinstance(attrs[attr], str)
            or not re.fullmatch("[A-Z][0-9]{1,8}", attrs[attr])
        ):
            raise ValueError("bad attributes")
        schema = d["input_schema"]
        if (
            schema
            != {
                "type": "object",
                "properties": {arg: {"type": "string"}},
                "required": [arg],
                "additionalProperties": False,
            }
            or schema["additionalProperties"] is not False
        ):
            raise ValueError("invalid input schema")
        return d
    if not isinstance(d, dict) or set(d) != {"id", "type", "attributes"}:
        raise ValueError(f"definition must have exactly id, type, attributes: {d!r}")
    validate_code(d["id"])
    if not isinstance(d["type"], str) or d["type"] not in _CATALOG:
        raise ValueError(f"unknown type: {d['type']!r}")
    name, top = _CATALOG[d["type"]]
    attributes = d["attributes"]
    if not isinstance(attributes, dict) or set(attributes) != {name}:
        raise ValueError(
            f"{d['type']} attributes must be exactly {name!r}: {attributes!r}"
        )
    value = attributes[name]
    if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= top:
        raise ValueError(f"{name} must be an int in 1..{top}: {value!r}")
    return d
