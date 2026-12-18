"""Internal storage. Only the scoped HTTP facade is visible to Buddy."""

import hashlib
import json
import secrets
import sqlite3
from contextlib import contextmanager
from pathlib import Path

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
                CREATE TABLE IF NOT EXISTS blocks(
                    subject TEXT NOT NULL, tool TEXT NOT NULL, action TEXT NOT NULL,
                    PRIMARY KEY(subject,tool,action));
                CREATE TABLE IF NOT EXISTS releases(
                    tool TEXT, version INTEGER, writer TEXT, reviewer TEXT,
                    digest TEXT NOT NULL, released TEXT DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY(tool,version));
                CREATE TRIGGER IF NOT EXISTS immutable_release_update BEFORE UPDATE ON releases
                  BEGIN SELECT RAISE(ABORT,'append only'); END;
                CREATE TRIGGER IF NOT EXISTS immutable_release_delete BEFORE DELETE ON releases
                  BEGIN SELECT RAISE(ABORT,'append only'); END;
                CREATE TABLE IF NOT EXISTS proposals(
                    id TEXT PRIMARY KEY, writer TEXT NOT NULL, definition TEXT NOT NULL,
                    expected INTEGER NOT NULL, state TEXT NOT NULL, reviewer TEXT,
                    created TEXT DEFAULT CURRENT_TIMESTAMP, decided TEXT);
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

        # Prior versions granted list and detail together. Migrate once.
        with self.transaction(True) as db:
            db.execute("CREATE TABLE IF NOT EXISTS migrations(name TEXT PRIMARY KEY)")
            if db.execute(
                "INSERT OR IGNORE INTO migrations VALUES ('discover')"
            ).rowcount:
                db.execute(
                    "INSERT OR IGNORE INTO grants SELECT subject,tool,'discover' FROM grants WHERE action='read'"
                )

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
            return self._append(db, d, expected)

    @staticmethod
    def _append(db, d, expected, writer="bootstrap", reviewer=None):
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
        digest = hashlib.sha256(
            json.dumps(d, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
        db.execute(
            "INSERT INTO releases(tool,version,writer,reviewer,digest) VALUES (?,?,?,?,?)",
            (d["id"], version, writer, reviewer, digest),
        )
        return dict(d, version=version)

    def revisions(self, key, tool):
        with self.transaction() as db:
            subject = self._subject(db, key)
            for action in ("discover", "read"):
                self._require(db, subject, validate_code(tool), action)
            data = db.execute(
                "SELECT version,writer,reviewer,digest,released FROM releases WHERE tool=? ORDER BY version DESC",
                (tool,),
            )
            return [
                {"version": v, "writer": w, "reviewer": r, "sha256": d, "released": t}
                for v, w, r, d, t in data
            ]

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
            if action == "read":
                db.execute(sql, (subject, tool, "discover"))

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
                              WHERE g.subject=? AND g.action='read' AND (? IS NULL OR t.kind=?)
                              AND EXISTS (SELECT 1 FROM grants g2 WHERE g2.subject=g.subject
                              AND g2.tool=t.id AND g2.action='discover')
                              AND NOT EXISTS (SELECT 1 FROM blocks b WHERE b.tool=t.id
                              AND b.subject=g.subject AND b.action IN ('discover','read'))"""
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
            actions.difference_update(
                r[0]
                for r in db.execute(
                    "SELECT action FROM blocks WHERE subject=? AND tool=?",
                    (*identity, tool),
                )
            )
            if not {"discover", "read"} <= actions:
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

    def policy(self, subject, tool, action, effect):
        """Local owner only. Explicit blocks survive subsequent grants."""
        if action not in ("read", "discover", "invoke", "publish", "approve"):
            raise ValueError("action")
        spec = {
            "grant": ("grants", True),
            "revoke": ("grants", False),
            "deny": ("blocks", True),
            "unblock": ("blocks", False),
        }
        if effect not in spec:
            raise ValueError("effect")
        table, add = spec[effect]
        with self.transaction(True) as db:
            if not db.execute(
                "SELECT 1 FROM identities WHERE subject=?", (validate_code(subject),)
            ).fetchone():
                raise ValueError("unknown subject")
            sql = (
                f"INSERT OR IGNORE INTO {table} VALUES (?,?,?)"
                if add
                else f"DELETE FROM {table} WHERE subject=? AND tool=? AND action=?"
            )
            db.execute(sql, (subject, validate_code(tool), action))

    @staticmethod
    def _subject(db, key):
        row = db.execute(
            "SELECT subject FROM identities WHERE digest=?",
            (hashlib.sha256(key.encode()).hexdigest(),),
        ).fetchone()
        if not row:
            raise PermissionError()
        return row[0]

    @staticmethod
    def _require(db, subject, tool, action):
        params = (subject, tool, action)
        if not db.execute(
            "SELECT 1 FROM grants WHERE subject=? AND tool=? AND action=? "
            "EXCEPT SELECT 1 FROM blocks WHERE subject=? AND tool=? AND action=?",
            params + params,
        ).fetchone():
            raise PermissionError()

    def propose(self, key, definition, expected):
        d = validate_definition(definition)
        if type(expected) is not int or not 0 <= expected < 2**63 - 1:
            raise ValueError("expected")
        with self.transaction(True) as db:
            writer = self._subject(db, key)
            self._require(db, writer, d["id"], "publish")
            version = db.execute(
                "SELECT version FROM current_tools WHERE id=?", (d["id"],)
            ).fetchone()
            if expected != (version[0] if version else 0):
                raise Conflict()
            proposal = secrets.token_hex(16)
            db.execute(
                "INSERT INTO proposals(id,writer,definition,expected,state) VALUES(?,?,?,?,?)",
                (
                    proposal,
                    writer,
                    json.dumps(d, sort_keys=True),
                    expected,
                    "submitted",
                ),
            )
            return {"proposal": proposal, "state": "submitted", "expected": expected}

    def decide(self, key, proposal, decision):
        if decision not in ("approved", "rejected") or not isinstance(proposal, str):
            raise ValueError("decision")
        with self.transaction(True) as db:
            reviewer = self._subject(db, key)
            row = db.execute(
                "SELECT writer,definition,expected,state FROM proposals WHERE id=?",
                (proposal,),
            ).fetchone()
            if not row or row[0] == reviewer:
                raise PermissionError()
            writer, text, expected, state = row
            definition = validate_definition(json.loads(text))
            self._require(db, reviewer, definition["id"], "approve")
            if state != "submitted":
                raise Conflict()
            from approval.policy import evaluate

            # An owner-provided policy controls transitions. It cannot bypass access,
            # self-review or optimistic locking checks, or change the requested action.
            target, revision = evaluate(
                Path(__file__).with_name("publication-policy.json").read_bytes(),
                state,
                decision,
                {"resource.independent": writer != reviewer},
            )
            if target != decision or revision != 1:
                raise Conflict()
            result = {"proposal": proposal, "state": decision}
            if decision == "approved":
                self._require(db, writer, definition["id"], "publish")
                result["version"] = self._append(
                    db, definition, expected, writer, reviewer
                )["version"]
            db.execute(
                "UPDATE proposals SET state=?, reviewer=?, decided=CURRENT_TIMESTAMP WHERE id=?",
                (decision, reviewer, proposal),
            )
            return result

    def proposals(self, key, tool):
        with self.transaction() as db:
            self._require(db, self._subject(db, key), validate_code(tool), "approve")
            rows = db.execute(
                "SELECT id,writer,definition,expected,state,reviewer,created,decided FROM proposals "
                "WHERE json_extract(definition,'$.id')=? ORDER BY rowid DESC LIMIT 100",
                (tool,),
            )
            return [
                {
                    "proposal": i,
                    "writer": w,
                    "definition": json.loads(d),
                    "expected": e,
                    "state": s,
                    "reviewer": r,
                    "created": c,
                    "decided": t,
                }
                for i, w, d, e, s, r, c, t in rows
            ]
