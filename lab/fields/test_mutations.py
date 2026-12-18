import pytest
from records import Catalog


@pytest.fixture
def c(tmp_path):
    c = Catalog(tmp_path / "sample")
    c.publish(10)
    for s in "st":
        c.add(s, "site", {"enabled": True})
    for key, amount in [("a", 10), ("b", 2), ("z", 10)]:
        c.add(key, "item", dict(site="s", priority="high", quantity=amount))
    c.publish(5)
    return c


def test_change_and_reopen(c):
    with pytest.raises(ValueError):
        c.update("a", dict(site="s", quantity=6), writable={"a"}, visible={"s"})
    c.update("s", {"enabled": False}, writable={"s"}, visible={"s"})
    c.update("a", dict(site="t", quantity=4), writable={"a"}, visible={"t"})
    c = Catalog(c.path)
    assert c.get("a")["revision"] == 2 and c.get("z")["revision"] == 1
    assert c.get("a")["fields"]["site"] == "t" and c.get("s")["fields"] == {
        "enabled": False
    }
    with pytest.raises(ValueError):
        c.delete("t", writable={"t"})
    c.delete("a", writable={"a"})
    c.delete("t", writable={"t"})
    c = Catalog(c.path)
    with pytest.raises(KeyError):
        c.get("a")
    with pytest.raises(ValueError):
        c.add("w", "item", dict(site="t", quantity=3))
    with pytest.raises(ValueError):
        c.add("a", "site", {"enabled": True})
    assert c.query(set("abz"), "or") == (2, ["b", "z"])


def test_deny_or_failed_commit(c, monkeypatch):
    before = c.path.read_bytes()
    with pytest.raises(PermissionError):
        c.delete("a", writable={"x"})
    with pytest.raises(PermissionError):
        c.update("a", dict(site="t", quantity=4), writable={"a"}, visible={"s"})
    with pytest.raises(PermissionError):
        c.update("a", dict(site="s", quantity=4), writable={"x"}, visible={"s"})

    def fail(*a):
        raise OSError

    monkeypatch.setattr("records.os.replace", fail)
    with pytest.raises(OSError):
        c.delete("a", writable={"a"})
    with pytest.raises(OSError):
        c.update("a", dict(site="t", quantity=4), writable={"a"}, visible={"t"})
    assert c.get("a") == Catalog(c.path).get("a") and c.path.read_bytes() == before


def test_restart_on_scope_change(c):
    scope = frozenset("abz")
    assert c.query(scope, "or", limit=1) == (3, ["b"])
    with pytest.raises(ValueError, match="restart"):
        c.query(set("az"), "or", offset=1, previous_scope=scope)
    assert c.query(set("az"), "or", limit=1) == (2, ["a"])
