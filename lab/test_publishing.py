import concurrent.futures
import hashlib
import json
from pathlib import Path
from threading import Thread

import pytest
from bricks import client
from change_api import serve
from registry import Conflict, Registry

D = json.loads(Path(__file__).with_name("catalog.json").read_text())[0]
T = D["id"]


@pytest.fixture
def context(tmp_path):
    path = tmp_path / "db"
    registry = Registry(path)
    keys = {role: registry.enroll(role) for role in ("writer", "reviewer", "reader")}
    registry.publish(D, 0)
    for role, action in [
        ("writer", "publish"),
        ("reviewer", "approve"),
        ("writer", "approve"),
        ("reader", "discover"),
        ("reader", "read"),
        ("reader", "invoke"),
    ]:
        registry.policy(role, T, action, "grant")
    return registry, keys


def test_concurrent_publish_and_history(context):
    db, keys = context
    proposals = [
        db.propose(keys["writer"], dict(D, attributes={"warehouse": w}), 1)["proposal"]
        for w in ("W2", "W3")
    ]

    def publish(ident):
        try:
            return Registry(db.path).decide(keys["reviewer"], ident, "approved")[
                "version"
            ]
        except Conflict:
            return 0

    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(publish, proposals)) == [0, 2]
    old = db.scoped(keys["reader"], tool=T, version=1)
    assert old == dict(D, version=1)
    assert db.scoped(keys["reader"], tool=T, version=1, authorize=True) is None
    assert db.scoped(keys["reader"], tool=T, version=2, authorize=True) == {
        "allowed": True
    }
    history = Registry(db.path).revisions(keys["reader"], T)
    assert [row["version"] for row in history] == [2, 1]
    assert history[0]["writer"] == "writer" and history[0]["reviewer"] == "reviewer"
    assert (
        history[1]["sha256"]
        == hashlib.sha256(
            json.dumps(D, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
    )


def test_refusals(context):
    db, k = context
    p = db.propose(k["writer"], D, 1)["proposal"]
    with pytest.raises(PermissionError):
        db.decide(k["writer"], p, "approved")
    db.policy("writer", T, "publish", "deny")
    db.policy("writer", T, "publish", "grant")
    with pytest.raises(PermissionError):
        db.decide(k["reviewer"], p, "approved")
    assert db.decide(k["reviewer"], p, "rejected")["state"] == "rejected"
    assert db.read(T)["version"] == 1
    with pytest.raises(Conflict):
        db.decide(k["reviewer"], p, "approved")


@pytest.mark.parametrize("action", ["discover", "read"])
def test_permissions(context, action):
    db, k = context
    db.policy("reader", T, action, "revoke")
    key = k["reader"]
    after = Registry(db.path)
    assert after.scoped(key, page=(None, 10, 0)) == {"items": [], "total": 0}
    assert after.scoped(key, tool=T, version=1) is None
    assert after.scoped(key, tool=T, version=1, authorize=True) is None
    with pytest.raises(PermissionError):
        after.revisions(key, T)


def test_http_publication(context):
    db, k = context
    with serve(db.path, 0) as api:
        thread = Thread(target=api.serve_forever)
        thread.start()
        try:

            def send(role, path, body):
                return client(api.server_port, k[role], path, body)

            body = {"definition": D, "expected": 1}
            with pytest.raises(RuntimeError, match="403"):
                send("reader", "/propose", body)
            with pytest.raises(RuntimeError, match="400"):
                send("writer", "/propose", dict(body, subject="writer"))
            new = send("writer", "/propose", body)
            assert (
                send(
                    "reviewer",
                    "/decide",
                    {"proposal": new["proposal"], "decision": "approved"},
                )["version"]
                == 2
            )
            assert send("reader", "/revisions", {"tool": T})[0]["version"] == 2
            with pytest.raises(RuntimeError, match="409"):
                send("writer", "/propose", body)
        finally:
            api.shutdown()
            thread.join()
