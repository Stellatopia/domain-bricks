"""Internal storage. Only the scoped HTTP facade is visible to Buddy."""

import hashlib
import json
import secrets
import sqlite3
from contextlib import contextmanager

from validation import validate_code, validate_definition, validate_revision


class Conflict(Exception):
    pass


def render(row):
    tool, kind, version, attributes = row
    if kind in ("inventory", "ticket"):
        return dict(json.loads(attributes), id=tool, type=kind, version=version)
    return {
        "id": tool,
        "type": kind,
        "version": version,
        "attributes": json.loads(attributes),
    }


def discovery_row(row, kind):
    """Unfiltered results always carry the full v1 discovery envelope."""
    item = render(row)
    if kind is not None or "input_schema" in item:
        return item
    # Explicitly filtered legacy APIs retain their original wire shape.
    query = {"type": "string", "minLength": 1}
    if item["type"] == "lookup":
        query["maxLength"] = item["attributes"]["max_length"]
        description = "Look up a record by query."
    elif item["type"] == "search":
        description = "Search records by query."
    else:
        raise ValueError("unknown tool type")
    return dict(
        item,
        description=description,
        input_schema={
            "type": "object",
            "required": ["query"],
            "properties": {"query": query},
            "additionalProperties": False,
        },
    )


class Registry:
    def __init__(self, path):
        self.path = path
        with self.transaction(write=True) as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS identities(digest TEXT PRIMARY KEY, subject TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS grants(
                    subject TEXT NOT NULL, tool TEXT NOT NULL, action TEXT NOT NULL,
                    PRIMARY KEY(subject,tool,action));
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
            row = db.execute(
                "SELECT version,kind FROM current_tools WHERE id=?", (d["id"],)
            ).fetchone()
            if expected != (row[0] if row else 0) or (row and row[1] != d["type"]):
                raise Conflict()
            version = validate_revision(expected + 1)
            db.execute(
                "INSERT INTO tools VALUES (?,?,?,?)",
                (
                    d["id"],
                    d["type"],
                    version,
                    json.dumps(
                        d if "input_schema" in d else d["attributes"], sort_keys=True
                    ),
                ),
            )
        return dict(d, version=version)

    def read(self, tool, version=None):
        validate_code(tool)
        with self.transaction() as db:
            if version is None:
                row = db.execute(
                    "SELECT * FROM current_tools WHERE id=?", (tool,)
                ).fetchone()
            else:
                row = db.execute(
                    "SELECT * FROM tools WHERE id=? AND version=?",
                    (tool, validate_revision(version)),
                ).fetchone()
            return render(row) if row else None

    def catalog(self, kind):
        """Operator-only inventory for local administration, never exposed as a route."""
        with self.transaction() as db:
            return [
                render(row)
                for row in db.execute(
                    "SELECT * FROM current_tools WHERE kind=? ORDER BY id", (kind,)
                )
            ]

    def enroll(self, subject):
        """Operator creates an opaque capability. Persist only its digest."""
        key = secrets.token_urlsafe(32)
        with self.transaction(True) as db:
            db.execute(
                "INSERT INTO identities VALUES (?,?)",
                (hashlib.sha256(key.encode()).hexdigest(), validate_code(subject)),
            )
        return key

    def grant(self, subject, tool, action, enabled=True):
        if action not in ("read", "invoke") or type(enabled) is not bool:
            raise ValueError("unknown action")
        with self.transaction(True) as db:
            if not db.execute("SELECT 1 FROM tools WHERE id=?", (tool,)).fetchone():
                raise ValueError("unknown tool")
            sql = (
                "INSERT OR IGNORE INTO grants VALUES (?,?,?)"
                if enabled
                else "DELETE FROM grants WHERE subject=? AND tool=? AND action=?"
            )
            db.execute(sql, (validate_code(subject), validate_code(tool), action))

    def scoped(self, key, *, page=None, tool=None, version=None, authorize=False):
        with self.transaction() as db:
            identity = db.execute(
                "SELECT subject FROM identities WHERE digest=?",
                (hashlib.sha256(key.encode()).hexdigest(),),
            ).fetchone()
            if not identity:
                raise PermissionError()
            if page is not None:
                kind, limit, offset = page
                visible = """ FROM current_tools t JOIN grants g ON t.id=g.tool
                              WHERE g.subject=? AND g.action='read' AND (? IS NULL OR t.kind=?)"""
                params = (*identity, kind, kind)
                total = db.execute("SELECT COUNT(*)" + visible, params).fetchone()[0]
                rows = db.execute(
                    "SELECT t.*" + visible + " ORDER BY t.id LIMIT ? OFFSET ?",
                    (*params, limit, offset),
                )
                return {
                    "total": total,
                    "items": [discovery_row(row, kind) for row in rows],
                }
            actions = {
                row[0]
                for row in db.execute(
                    "SELECT action FROM grants WHERE subject=? AND tool=?",
                    (*identity, validate_code(tool)),
                )
            }
            if "read" not in actions:
                return None
            if version is not None:
                validate_revision(version)
            if authorize:
                if (
                    "invoke" not in actions
                    or not db.execute(
                        "SELECT 1 FROM current_tools WHERE id=? AND version=?",
                        (tool, version),
                    ).fetchone()
                ):
                    return None
                return {"allowed": True}
            row = db.execute(
                """SELECT * FROM tools WHERE id=? AND (? IS NULL OR version=?)
                                ORDER BY version DESC LIMIT 1""",
                (tool, version, version),
            ).fetchone()
            return render(row) if row else None
