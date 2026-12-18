"""Local owner commands and unprivileged Registry client."""

import argparse
import fcntl
import json
import os
import sqlite3
import sys
from http.client import HTTPConnection, HTTPException
from pathlib import Path

from change_api import serve, unique
from fields.records import Catalog
from registry import Registry
from validation import validate_code


def client(port, key, route, payload=None):
    conn = HTTPConnection("127.0.0.1", port, timeout=8)
    try:
        conn.request(
            "GET" if payload is None else "POST",
            route,
            body=json.dumps(payload) if payload is not None else None,
            headers={
                "Authorization": "Bearer " + key,
                "Content-Type": "application/json",
            },
        )
        res = conn.getresponse()
        value = json.load(res)
        if res.status != 200:
            raise RuntimeError(f"registry HTTP {res.status}")
        return value
    finally:
        conn.close()


def records(home, args):
    with (home / "items.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        store = Catalog(home / "items.json")
        match args:
            case ["limit", limit]:
                store.publish(int(limit))
                return {"ceiling": int(limit)}
            case ["site", key]:
                store.add(key, "site", {"enabled": True})
            case ["item", key, site, n, priority]:
                store.add(
                    key,
                    "item",
                    {"site": site, "quantity": int(n), "priority": priority},
                )
            case ["edit", key, site, n, priority]:
                store.update(
                    key,
                    {"site": site, "quantity": int(n), "priority": priority},
                    writable={key},
                    visible={key, site},
                )
            case ["delete", key]:
                store.delete(key, writable={key})
                return {"deleted": key}
            case ["query", mode, *bounds]:
                if len(bounds) not in (0, 4) or mode not in ("or", "and"):
                    raise ValueError(
                        "expected and/or and optional LOW HIGH OFFSET LIMIT"
                    )
                page = dict(zip(("low", "high", "offset", "limit"), map(int, bounds)))
                count, ids = store.query(frozenset(store._rows), mode, **page)
                return {"total": count, "items": [store.get(k) for k in ids]}
            case ["get", key]:
                pass
            case _:
                raise ValueError(
                    "fields: limit N | site ID | item/edit ID SITE N high/low | query and/or | get ID"
                )
        return store.get(key)


def run(a):
    home = a.home
    home.mkdir(exist_ok=True, parents=True, mode=0o700)
    if home.is_symlink() or home.stat().st_mode & 0o077:
        raise ValueError("registry home must be private")
    db = home / "tools.sqlite"

    def token(name):
        return home / (validate_code(name) + ".token")

    def enroll(store, name):
        with token(name).open("x") as f:
            f.write(store.enroll(name))

    def request(route, payload=None):
        return client(a.port, token(a.subject).read_text().strip(), route, payload)

    match a.command:
        case ["init"]:
            if db.exists():
                raise ValueError("already initialized")
            store = Registry(db)
            for name in ["reader", "writer", "reviewer"]:
                enroll(store, name)
            for item in json.loads(
                Path(__file__).with_name("catalog.json").read_text()
            ):
                store.publish(item, 0)
                for role, op in [
                    ("reader", "read"),
                    ("reader", "discover"),
                    ("reader", "invoke"),
                    ("writer", "publish"),
                    ("reviewer", "approve"),
                ]:
                    store.policy(role, item["id"], op, "grant")
            return {"ready": True, "roles": ["reader", "writer", "reviewer"]}
        case ["fields", *args]:
            return records(home, args)
        case ["serve"]:
            if not db.is_file():
                raise ValueError("run init first")
            with serve(db, a.port) as server:
                print(json.dumps({"port": server.server_port}), flush=True)
                server.serve_forever()
        case ["enroll", name]:
            enroll(Registry(db), name)
            return {"created": name}
        case ["policy", name, tool, action, effect]:
            Registry(db).policy(name, tool, action, effect)
            return {"subject": name, "tool": tool, "action": action, "effect": effect}
        case ["list"]:
            return request("/tools")
        case ["list", kind]:
            return request("/tools?type=" + validate_code(kind))
        case ["revisions", ident]:
            return request("/revisions", {"tool": ident})
        case ["get", ident]:
            return request("/tools/" + validate_code(ident))
        case ["get", ident, v]:
            return request(
                "/tools/" + validate_code(ident) + "/versions/" + str(int(v))
            )
        case ["propose", file, expected]:
            return request(
                "/propose",
                {
                    "definition": json.loads(
                        Path(file).read_text(), object_pairs_hook=unique
                    ),
                    "expected": int(expected),
                },
            )
        case ["replay", ident, proposal, *order]:
            from replay_change import replay

            return replay(home, request, ident, proposal, order)
        case ["history", ident]:
            return request("/history", {"tool": ident})
        case ["decide", proposal, state]:
            return request("/decide", {"proposal": proposal, "decision": state})
        case _:
            raise ValueError("invalid command")


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--home", type=Path, required=True)
    parser.add_argument("--subject", default="reader")
    parser.add_argument("--port", type=int, default=17891)
    parser.add_argument(
        "command",
        nargs="+",
        help="init, serve, enroll, policy, list, get, propose, revisions, history, replay, decide or fields",
    )
    try:
        print(json.dumps(run(parser.parse_args()), ensure_ascii=False))
    except (
        RuntimeError,
        ValueError,
        OSError,
        sqlite3.Error,
        HTTPException,
        KeyError,
        TypeError,
    ) as e:
        print(
            json.dumps(
                {
                    "error": type(e).__name__,
                    "detail": str(e)
                    if isinstance(e, (ValueError, RuntimeError))
                    else "check arguments, connection and local permissions",
                }
            ),
            file=sys.stderr,
        )
        sys.exit(1)
