"""#62 and #63. Single-writer catalog for synthetic contract checks."""

import json
import os
import tempfile
from copy import deepcopy


def valid_item_keys(names):
    keys = set(names)
    return keys == {"site", "quantity"} or keys == {"site", "quantity", "priority"}


def matches(mode, amount_hit, priority_hit):
    if mode == "or":
        return amount_hit is True or priority_hit is True
    if mode == "and":
        return amount_hit is True and priority_hit is True
    return False


def validate(key, kind, fields, ceiling, existing):
    if type(key) is not str or not key or key in existing or type(fields) is not dict:
        raise ValueError("identity or fields")
    if kind == "site":
        if set(fields) != {"enabled"} or type(fields["enabled"]) is not bool:
            raise ValueError("site fields")
    elif kind == "item" and valid_item_keys(list(fields)):
        n = fields["quantity"]
        if type(n) is not int or not 0 <= n <= ceiling:
            raise ValueError("quantity")
        if fields.get("priority", "low") not in ("low", "high"):
            raise ValueError("priority")
        site = fields["site"]
        if type(site) is not str or existing.get(site, {}).get("kind") != "site":
            raise ValueError("site reference")
    else:
        raise ValueError("unknown type or fields")


def valid_revision(previous, current, count):
    return 1 <= current <= count and previous <= current


def valid_keys(kind, names):
    if kind == "snapshot":
        if len(names) != 2:
            return False
        return all(name == "rules" or name == "rows" for name in names)
    if kind == "row":
        if len(names) != 4:
            return False
        return all(
            name == "id" or name == "kind" or name == "fields" or name == "revision"
            for name in names
        )
    return False


def _unique_object(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("ambiguous snapshot key")
    return fields


class Catalog:
    """One writer, trusted private file. Rule revisions are append-only indices."""

    def __init__(self, path):
        self.path = path
        self._rules = []
        self._rows = {}
        if path.exists():
            snapshot = json.loads(path.read_text(), object_pairs_hook=_unique_object)
            if (
                type(snapshot) is not dict
                or not valid_keys("snapshot", list(snapshot))
                or type(snapshot["rules"]) is not list
                or type(snapshot["rows"]) is not list
            ):
                raise ValueError("invalid snapshot")
            previous = 0
            for limit in snapshot["rules"]:
                self._check_limit(limit)
                self._rules.append(limit)
            for row in snapshot["rows"]:
                if type(row) is not dict or not valid_keys("row", list(row)):
                    raise ValueError("invalid row")
                rev = row["revision"]
                if type(rev) is not int or not valid_revision(
                    previous, rev, len(self._rules)
                ):
                    raise ValueError("unknown rule")
                validate(
                    row["id"],
                    row["kind"],
                    row["fields"],
                    self._rules[rev - 1],
                    self._rows,
                )
                previous = rev
                self._rows[row["id"]] = row

    @staticmethod
    def _check_limit(limit):
        if type(limit) is not int or limit < 0:
            raise ValueError("rule ceiling")

    def _commit(self, rules, rows):
        with tempfile.NamedTemporaryFile(
            mode="w", dir=self.path.parent, delete=False
        ) as out:
            json.dump({"rules": rules, "rows": list(rows.values())}, out)
            out.flush()
            os.fsync(out.fileno())
        os.replace(out.name, self.path)
        self._rules, self._rows = rules, rows

    def publish(self, ceiling):
        self._check_limit(ceiling)
        self._commit([*self._rules, ceiling], self._rows)

    def add(self, key, kind, fields):
        if not self._rules:
            raise ValueError("no published rule")
        validate(key, kind, fields, self._rules[-1], self._rows)
        row = {
            "id": key,
            "kind": kind,
            "fields": dict(fields),
            "revision": len(self._rules),
        }
        self._commit(self._rules, self._rows | {key: row})

    def get(self, key):
        return deepcopy(self._rows[key])

    def query(self, visible, mode, *, low=0, high=None, offset=0, limit=50):
        """Caller supplies the trusted authorized ID set. Count before slicing."""
        if type(visible) not in (set, frozenset) or mode not in ("or", "and"):
            raise ValueError("scope or mode")
        if any(type(x) is not int or x < 0 for x in (low, offset, limit)) or not limit:
            raise ValueError("range or page")
        if high is not None and (type(high) is not int or high < low):
            raise ValueError("upper bound")
        selected = []
        for key in visible:
            row = self._rows.get(key)
            if row is None or row["kind"] != "item":
                continue
            f = row["fields"]
            n = f["quantity"]
            if (
                n >= low
                and (high is None or n <= high)
                and matches(mode, n >= 10, f.get("priority") == "high")
            ):
                selected.append((n, key))
        selected.sort()
        return len(selected), [key for _, key in selected[offset : offset + limit]]
