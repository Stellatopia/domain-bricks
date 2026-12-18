"""Synthetic consumer smoke. Only run against an explicitly named, local test database."""

import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4

import pytest

from policy import Refusal

RAW = Path(__file__).with_name("review.json").read_text()


@pytest.fixture()
def db():
    dsn = os.environ.get("APPROVAL_TEST_DSN")
    if not dsn:
        pytest.skip("Set APPROVAL_TEST_DSN for the local PostgreSQL consumer smoke")
    import psycopg
    from psycopg.conninfo import conninfo_to_dict

    cfg = conninfo_to_dict(dsn)
    if cfg.get("dbname") != "approval_test" or cfg.get("host") != "127.0.0.1":
        pytest.fail("expected a local approval_test database")
    schema = "test_" + uuid4().hex

    def connect():
        return psycopg.connect(dsn, autocommit=True, options="-c search_path=" + schema)

    with connect() as observer:
        observer.execute(f"CREATE SCHEMA {schema}")
        try:
            observer.execute(
                "CREATE TABLE claims (id int PRIMARY KEY, state text, score int)"
            )
            observer.execute(
                "CREATE TABLE decisions (id int, state text, revision int)"
            )
            observer.execute("INSERT INTO claims VALUES (1, 'submitted', 80)")
            yield connect, observer
        finally:
            observer.execute(f"DROP SCHEMA {schema} CASCADE")


def snapshot(conn):
    return (
        conn.execute("SELECT state FROM claims WHERE id=1").fetchone()[0],
        conn.execute("SELECT * FROM decisions").fetchall(),
    )


def test_rollback_and_commit(db):
    from consumer import review

    connect, observer = db
    with connect() as writer:
        # Fail the commit itself, after both writes have succeeded.
        writer.execute("CREATE TABLE allowed (state text PRIMARY KEY)")
        writer.execute(
            "ALTER TABLE decisions ADD CONSTRAINT policy_fk FOREIGN KEY "
            "(state) REFERENCES allowed DEFERRABLE INITIALLY DEFERRED"
        )
        import psycopg

        with pytest.raises(psycopg.errors.ForeignKeyViolation):
            review(writer, 1, RAW)
        assert snapshot(observer) == ("submitted", [])
        writer.execute("INSERT INTO allowed VALUES ('approved')")
        for change, error in [("ge", "ambiguous"), ("eval", "invalid_condition")]:
            with pytest.raises(Refusal, match=error):
                review(writer, 1, RAW.replace('"lt"', '"' + change + '"'))
            assert snapshot(observer) == ("submitted", [])
        assert review(writer, 1, RAW) == ("approved", 1)
        assert snapshot(observer) == ("approved", [(1, "approved", 1)])


def test_serialized_review(db):
    from threading import Barrier

    from consumer import review

    connect, observer = db
    together = Barrier(2, timeout=10)

    def apply(_):
        with connect() as writer:
            together.wait()
            try:
                return review(writer, 1, RAW)[0]
            except Refusal as e:
                return str(e)

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(apply, range(2))) == ["approved", "no_transition"]
    assert snapshot(observer) == ("approved", [(1, "approved", 1)])
