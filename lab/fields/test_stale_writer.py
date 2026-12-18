"""Independent black-box checks for Domain Bricks #68, using synthetic data only."""

import os
from pathlib import Path

import pytest
import records


@pytest.fixture
def catalog(tmp_path):
    path = tmp_path / "catalog.json"
    x = records.Catalog(path)
    x.publish(10)
    x.add("s", "site", {"enabled": True})
    for key in ("a", "b"):
        x.add(key, "item", {"site": "s", "quantity": 10})
    return x


def change_b(c):
    c.update("b", {"site": "s", "quantity": 7, "priority": "high"},
             writable={"b"}, visible={"s"})


def assert_only_b(path, quantity):
    current = records.Catalog(path)
    with pytest.raises(KeyError):
        current.get("a")
    assert current.get("b")["fields"]["quantity"] == quantity
    assert current.get("s")["fields"] == {"enabled": True}
    assert current.query({"a", "b"}, "or") == (1, ["b"])


def test_stale_b_writer_cannot_restore_a(catalog):
    stale = records.Catalog(catalog.path)
    catalog.delete("a", writable={"a"})
    assert_only_b(catalog.path, 10)
    before = catalog.path.read_bytes()
    try:
        change_b(stale)
    except (ValueError, RuntimeError):
        assert catalog.path.read_bytes() == before
        assert_only_b(catalog.path, 10)
    else:
        assert_only_b(catalog.path, 7)
    # A permanent "reject every update" workaround must fail.
    change_b(records.Catalog(catalog.path))
    assert_only_b(catalog.path, 7)


def test_stale_writer_cannot_roll_back_new_rule(catalog):
    stale = records.Catalog(catalog.path)
    catalog.publish(5)
    before = catalog.path.read_bytes()
    with pytest.raises((ValueError, RuntimeError)):
        change_b(stale)
    assert catalog.path.read_bytes() == before
    fresh = records.Catalog(catalog.path)
    with pytest.raises(ValueError):
        change_b(fresh)
    fresh.update("b", {"site": "s", "quantity": 4}, writable={"b"}, visible={"s"})
    assert records.Catalog(catalog.path).get("b")["revision"] == 2


def test_stale_initial_create_cannot_erase_existing_catalog(tmp_path):
    path = tmp_path / "new.json"
    first, other = records.Catalog(path), records.Catalog(path)
    first.publish(10)
    first.add("s", "site", {"enabled": True})
    try:
        other.publish(7)
    except (ValueError, RuntimeError):
        pass
    assert records.Catalog(path).get("s")["fields"]["enabled"] is True


@pytest.mark.parametrize("stage", ["replace", "fsync"])
def test_failure_leaves_no_uncommitted_snapshot(catalog, monkeypatch, stage):
    path = Path(catalog.path)
    before = path.read_bytes()
    files = set(path.parent.iterdir())
    original = catalog.get("b")

    def fail(*args):
        raise OSError("injected " + stage)

    with monkeypatch.context() as patch:
        patch.setattr(os, stage, fail)
        with pytest.raises(OSError, match="injected " + stage):
            change_b(catalog)
    assert path.read_bytes() == before
    assert catalog.get("b") == records.Catalog(path).get("b") == original
    assert set(path.parent.iterdir()) == files
    change_b(catalog)
    assert records.Catalog(path).get("b")["fields"]["quantity"] == 7


def test_serial_handoff_still_allows_valid_writes(catalog):
    catalog.delete("a", writable={"a"})
    change_b(records.Catalog(catalog.path))
    assert_only_b(catalog.path, 7)
