"""Local implementation for the fixed v1 catalog query contract."""

import re
from urllib.parse import parse_qsl


def parse_page(query):
    pairs = parse_qsl(
        query, keep_blank_values=True, strict_parsing=True, max_num_fields=3
    )
    values = dict(pairs)
    if len(values) != len(pairs) or set(values) - {"type", "limit", "offset"}:
        raise ValueError("invalid query")
    kind = values.get("type")
    if kind not in (None, "lookup", "search", "inventory", "ticket"):
        raise ValueError("unknown kind")

    def number(name, default, minimum, maximum):
        raw = values.get(name, default)
        if (
            not re.fullmatch(r"0|[1-9][0-9]{0,6}", raw)
            or not minimum <= int(raw) <= maximum
        ):
            raise ValueError("out of range")
        return int(raw)

    return kind, number("limit", "20", 1, 100), number("offset", "0", 0, 1000000)
