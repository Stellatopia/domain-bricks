"""Internal storage. Only the scoped HTTP facade is visible to Buddy."""
import json
import sqlite3
from contextlib import contextmanager
from validation import validate_definition, validate_revision, validate_code


class Conflict(Exception):
    pass


def render(row):
    tool, kind, version, attributes = row
    return dict(id=tool, type=kind, version=version, attributes=json.loads(attributes))


class Registry:
    def __init__(self, path):
        self.path = path
        with self.transaction(write=True) as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS tools(
                    id TEXT NOT NULL, kind TEXT NOT NULL, version INTEGER NOT NULL,
                    attributes TEXT NOT NULL, PRIMARY KEY(id,version));
                CREATE TRIGGER IF NOT EXISTS immutable_update BEFORE UPDATE ON tools
                  BEGIN SELECT RAISE(ABORT,'append only'); END;
                CREATE TRIGGER IF NOT EXISTS immutable_delete BEFORE DELETE ON tools
                  BEGIN SELECT RAISE(ABORT,'append only'); END;
                CREATE VIEW IF NOT EXISTS current_tools AS
                    SELECT * FROM tools AS t WHERE version=(
                      SELECT MAX(version) FROM tools WHERE id=t.id);
            """)

    @contextmanager
    def transaction(self, write=False):
        db = sqlite3.connect(self.path, timeout=5)
        try:
            with db:
                db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
                yield db
        finally:
            db.close()

    def publish(self, definition, expected):
        d = validate_definition(definition)
        if type(expected) is not int or expected < 0:
            raise ValueError("expected nonnegative revision")
        with self.transaction(True) as db:
            row = db.execute("SELECT version,kind FROM current_tools WHERE id=?", (d["id"],)).fetchone()
            if expected != (row[0] if row else 0) or (row and row[1] != d['type']):
                raise Conflict()
            version = validate_revision(expected + 1)
            db.execute("INSERT INTO tools VALUES (?,?,?,?)",
                       (d["id"], d["type"], version, json.dumps(d["attributes"],sort_keys=True)))
        return dict(d, version=version)

    def read(self, tool, version=None):
        validate_code(tool)
        with self.transaction() as db:
            if version is None:
                row = db.execute("SELECT * FROM current_tools WHERE id=?", (tool,)).fetchone()
            else:
                row = db.execute("SELECT * FROM tools WHERE id=? AND version=?",
                                 (tool,validate_revision(version))).fetchone()
            return render(row) if row else None

    def catalog(self, kind):
        """Operator-only inventory for local administration, never exposed as a route."""
        with self.transaction() as db:
            return [render(row) for row in db.execute(
                "SELECT * FROM current_tools WHERE kind=? ORDER BY id", (kind,))]
