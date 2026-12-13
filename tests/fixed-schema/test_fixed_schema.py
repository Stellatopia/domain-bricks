"""Candidate real-MySQL contract tests for the approved fixed-schema slice (DB-F31)."""
from __future__ import annotations

import os
import re
import stat
import subprocess
import unittest
from pathlib import Path


class FixtureAuthorityError(RuntimeError):
    """Raised when disposable MySQL fixture authority, identity, or safety preflight fails."""


_DB_NAME_RE = re.compile(r"^db_f31_test_[a-z0-9_]{1,40}$")
_UUID_RE = re.compile(
    r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
)
_ENDPOINT_RE = re.compile(r"^(\[[0-9a-fA-F:]+\]|[A-Za-z0-9._-]+):([0-9]{1,5})$")
_MYSQL_ERROR_RE = re.compile(r"\bERROR\s+([0-9]+)\s*(?:\(([A-Z0-9]{5})\))?")
_ALLOWED_ISOLATIONS = frozenset({"REPEATABLE-READ", "READ-COMMITTED"})

_ACCEPTED_ENABLED_CHECK_FORMS = frozenset(
    {
        "enabled in (0,1)",
        "enabled in (1,0)",
        "enabled = 0 or enabled = 1",
        "enabled = 1 or enabled = 0",
        "enabled <= 1",
        "1 >= enabled",
        "enabled < 2",
        "2 > enabled",
        "enabled between 0 and 1",
        "enabled >= 0 and enabled <= 1",
        "enabled <= 1 and enabled >= 0",
    }
)


def parse_endpoint(raw: str) -> tuple[str, int]:
    """Parse and validate an explicit host:port endpoint binding."""
    match = _ENDPOINT_RE.fullmatch(raw.strip())
    if not match:
        raise FixtureAuthorityError(
            "Set DB_F31_TEST_EXPECTED_ENDPOINT to an explicit authorized host:port"
        )
    host = match.group(1)
    if host.startswith("[") and host.endswith("]"):
        host = host[1:-1]
    port = int(match.group(2))
    if not (1 <= port <= 65535):
        raise FixtureAuthorityError("DB_F31_TEST_EXPECTED_ENDPOINT port out of range")
    return host, port


def validate_option_file(env_var: str) -> Path:
    """Require an existing regular, non-world-writable MySQL client defaults file."""
    raw = os.environ.get(env_var, "").strip()
    if not raw:
        raise FixtureAuthorityError(f"Set {env_var} to an authorized MySQL option file")
    path = Path(raw)
    if not path.is_file():
        raise FixtureAuthorityError(f"{env_var} must point to an existing regular file")
    mode = stat.S_IMODE(path.stat().st_mode)
    if mode & stat.S_IWOTH:
        raise FixtureAuthorityError(f"{env_var} must not be world-writable")
    return path.resolve()


def sanitize_mysql_stderr(stderr: str) -> str:
    """Extract publication-safe MySQL error codes without leaking paths, hosts, or raw text."""
    codes = []
    for match in _MYSQL_ERROR_RE.finditer(stderr or ""):
        errno, sqlstate = match.group(1), match.group(2)
        codes.append(f"ERROR {errno} ({sqlstate})" if sqlstate else f"ERROR {errno}")
    if codes:
        return "; ".join(codes)
    return "MySQL client exited non-zero (raw stderr redacted)"


def normalize_check_clause(clause: str) -> str:
    """Normalize MySQL 8.4 CHECK_CLAUSE formatting without altering boolean logic."""
    text = clause.replace("`", "").lower().strip()
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"\(\s+", "(", text)
    text = re.sub(r"\s+\)", ")", text)
    text = re.sub(r"\s*,\s*", ",", text)
    # Strip balanced outer parentheses repeatedly.
    while text.startswith("(") and text.endswith(")"):
        depth = 0
        balanced = True
        for idx, ch in enumerate(text):
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0 and idx < len(text) - 1:
                    balanced = False
                    break
        if not balanced or depth != 0:
            break
        text = text[1:-1].strip()
    # Normalize parenthesized binary comparisons such as "(enabled = 0) or (enabled = 1)".
    text = re.sub(r"\((enabled\s*(?:=|<=|>=|<|>)\s*[0-9]+)\)", r"\1", text)
    text = re.sub(r"\(([0-9]+\s*(?:=|<=|>=|<|>)\s*enabled)\)", r"\1", text)
    return text


def is_valid_enabled_check_clause(clause: str) -> bool:
    """Verify CHECK_CLAUSE constrains TINYINT UNSIGNED enabled strictly to {0, 1} (FS-R01)."""
    return normalize_check_clause(clause) in _ACCEPTED_ENABLED_CHECK_FORMS


class FixedSchemaTest(unittest.TestCase):
    @classmethod
    def _build_client(cls, options_path: Path, host: str, port: int, database: str) -> list[str]:
        return [
            "mysql",
            f"--defaults-file={options_path}",
            "--protocol=TCP",
            f"--host={host}",
            f"--port={port}",
            "--batch",
            "--raw",
            "--skip-column-names",
            "--skip-reconnect",
            "--skip-force",
            "--local-infile=0",
            "--default-character-set=utf8mb4",
            "--connect-timeout=5",
            f"--database={database}",
        ]

    @classmethod
    def setUpClass(cls):
        cls.database = os.environ.get("DB_F31_TEST_DATABASE", "")
        if not _DB_NAME_RE.fullmatch(cls.database):
            raise FixtureAuthorityError(
                "Use an explicitly authorized disposable db_f31_test_* database"
            )
        expected_uuid = os.environ.get("DB_F31_TEST_EXPECTED_SERVER_UUID", "").strip()
        if not _UUID_RE.fullmatch(expected_uuid):
            raise FixtureAuthorityError(
                "Set DB_F31_TEST_EXPECTED_SERVER_UUID to the authorized disposable server UUID"
            )
        host, expected_port = parse_endpoint(
            os.environ.get("DB_F31_TEST_EXPECTED_ENDPOINT", "")
        )
        dml_options = validate_option_file("DB_F31_TEST_MYSQL_DEFAULTS_FILE")
        metadata_options = validate_option_file("DB_F31_TEST_MYSQL_METADATA_DEFAULTS_FILE")

        cls.client = cls._build_client(dml_options, host, expected_port, cls.database)
        cls.metadata_client = cls._build_client(
            metadata_options, host, expected_port, cls.database
        )

        # Verify disposable server identity, endpoint port, and effective session invariants (FS-R02).
        identity = cls._read_with(
            cls.client,
            "SELECT VERSION(), @@version_comment, DATABASE(), @@server_uuid, @@port, "
            "@@SESSION.sql_mode, @@SESSION.time_zone, @@SESSION.autocommit, "
            "@@SESSION.transaction_isolation",
            authority_check=True,
        )
        if len(identity) != 1:
            raise FixtureAuthorityError("Cannot establish disposable MySQL server identity")
        parts = identity[0].split("\t")
        if len(parts) != 9:
            raise FixtureAuthorityError("Incomplete disposable MySQL preflight identity row")
        (
            version,
            comment,
            database,
            server_uuid,
            server_port,
            sql_mode,
            time_zone,
            autocommit,
            isolation,
        ) = parts
        if (
            not version.startswith("8.4.")
            or "mysql" not in comment.lower()
            or database != cls.database
        ):
            raise FixtureAuthorityError("Unexpected MySQL version, distribution, or database")
        if server_uuid.lower() != expected_uuid.lower():
            raise FixtureAuthorityError(
                "Connected MySQL @@server_uuid does not match DB_F31_TEST_EXPECTED_SERVER_UUID"
            )
        if server_port != str(expected_port):
            raise FixtureAuthorityError(
                "Connected MySQL @@port does not match DB_F31_TEST_EXPECTED_ENDPOINT"
            )
        modes = {m.strip().upper() for m in sql_mode.split(",") if m.strip()}
        if "STRICT_ALL_TABLES" not in modes or "NO_ENGINE_SUBSTITUTION" not in modes:
            raise FixtureAuthorityError("Effective session sql_mode is not strict")
        if time_zone != "+00:00":
            raise FixtureAuthorityError("Effective session time_zone is not UTC (+00:00)")
        if autocommit != "1":
            raise FixtureAuthorityError("Effective session autocommit must be 1 before START TRANSACTION")
        if isolation.upper() not in _ALLOWED_ISOLATIONS:
            raise FixtureAuthorityError("Unsupported effective session transaction_isolation")

        # Inspect full schema object inventory via separate metadata/provisioning context (FS-R02).
        tables = cls._read_with(
            cls.metadata_client,
            "SELECT TABLE_NAME, TABLE_TYPE FROM information_schema.TABLES "
            "WHERE TABLE_SCHEMA = DATABASE() ORDER BY TABLE_NAME",
            authority_check=True,
        )
        if tables not in ([], ["catalog_records\tBASE TABLE"]):
            raise FixtureAuthorityError(
                "Unexpected tables or views in disposable test schema"
            )
        triggers = cls._read_with(
            cls.metadata_client,
            "SELECT TRIGGER_NAME FROM information_schema.TRIGGERS "
            "WHERE TRIGGER_SCHEMA = DATABASE() ORDER BY TRIGGER_NAME",
            authority_check=True,
        )
        if triggers:
            raise FixtureAuthorityError("Unexpected triggers present in disposable test schema")
        routines = cls._read_with(
            cls.metadata_client,
            "SELECT ROUTINE_NAME FROM information_schema.ROUTINES "
            "WHERE ROUTINE_SCHEMA = DATABASE() ORDER BY ROUTINE_NAME",
            authority_check=True,
        )
        if routines:
            raise FixtureAuthorityError("Unexpected routines present in disposable test schema")
        events = cls._read_with(
            cls.metadata_client,
            "SELECT EVENT_NAME FROM information_schema.EVENTS "
            "WHERE EVENT_SCHEMA = DATABASE() ORDER BY EVENT_NAME",
            authority_check=True,
        )
        if events:
            raise FixtureAuthorityError("Unexpected events present in disposable test schema")

        cls.has_table = bool(tables)
        if cls.has_table:
            if cls._read_with(
                cls.metadata_client,
                "SELECT ENGINE FROM information_schema.TABLES "
                "WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='catalog_records'",
                authority_check=True,
            ) != ["InnoDB"]:
                raise FixtureAuthorityError("Refuse writes to a non-InnoDB test table")
            if cls._read_with(
                cls.client,
                "SELECT COUNT(*) FROM catalog_records",
                authority_check=True,
            ) != ["0"]:
                raise FixtureAuthorityError("Test table must be empty before verification")

    @classmethod
    def _execute_with(cls, client_cmd: list[str], sql: str) -> subprocess.CompletedProcess[str]:
        preamble = (
            "SET SESSION sql_mode='STRICT_ALL_TABLES,NO_ENGINE_SUBSTITUTION';"
            "SET SESSION time_zone='+00:00';"
        )
        return subprocess.run(
            client_cmd + ["--execute=" + preamble + sql],
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=30,
            check=False,
        )

    @classmethod
    def execute(cls, sql: str) -> subprocess.CompletedProcess[str]:
        return cls._execute_with(cls.client, sql)

    @classmethod
    def _read_with(
        cls, client_cmd: list[str], sql: str, *, authority_check: bool = False
    ) -> list[str]:
        result = cls._execute_with(client_cmd, sql)
        if result.returncode:
            sanitized = sanitize_mysql_stderr(result.stderr)
            if authority_check:
                raise FixtureAuthorityError(
                    f"MySQL preflight query failed (exit {result.returncode}): {sanitized}"
                )
            raise AssertionError(f"MySQL query failed (exit {result.returncode}): {sanitized}")
        return result.stdout.splitlines()

    @classmethod
    def read(cls, sql: str) -> list[str]:
        return cls._read_with(cls.client, sql)

    @classmethod
    def read_metadata(cls, sql: str) -> list[str]:
        return cls._read_with(cls.metadata_client, sql)

    def tx(self, sql: str) -> subprocess.CompletedProcess[str]:
        return self.execute("START TRANSACTION;" + sql + ";ROLLBACK;")

    def valid(self, sql: str, expected: list[str] | None = None) -> None:
        result = self.tx(sql)
        self.assertEqual(result.returncode, 0, sanitize_mysql_stderr(result.stderr))
        if expected is not None:
            self.assertEqual(result.stdout.splitlines(), expected)

    def rejected(self, sql: str, errno: int) -> None:
        result = self.tx(sql)
        self.assertNotEqual(result.returncode, 0, "Expected MySQL rejection")
        sanitized = sanitize_mysql_stderr(result.stderr)
        self.assertRegex(sanitized, rf"\bERROR {errno}\b", sanitized)
        self.assertEqual(self.read("SELECT COUNT(*) FROM catalog_records"), ["0"])

    def test_schema_metadata(self):
        self.assertEqual(
            self.read_metadata(
                "SELECT ENGINE,TABLE_COLLATION FROM information_schema.TABLES "
                "WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='catalog_records'"
            ),
            ["InnoDB\tutf8mb4_0900_as_cs"],
        )
        self.assertEqual(
            self.read_metadata(
                "SELECT COLUMN_NAME,COLUMN_TYPE,IS_NULLABLE,"
                "COALESCE(COLUMN_DEFAULT,'<NULL>') FROM information_schema.COLUMNS "
                "WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='catalog_records' "
                "ORDER BY ORDINAL_POSITION"
            ),
            [
                "id\tbigint unsigned\tNO\t<NULL>",
                "code\tvarchar(64)\tNO\t<NULL>",
                "label\tvarchar(80)\tNO\t<NULL>",
                "quantity\tint unsigned\tNO\t<NULL>",
                "enabled\ttinyint unsigned\tNO\t1",
                "note\tvarchar(200)\tYES\t<NULL>",
            ],
        )
        self.assertEqual(
            self.read_metadata(
                "SELECT COLLATION_NAME FROM information_schema.COLUMNS "
                "WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='catalog_records' "
                "AND COLUMN_NAME='code'"
            ),
            ["utf8mb4_0900_as_cs"],
        )
        # FS-R01: verify constraint types, names, AND ENFORCED='YES'.
        self.assertEqual(
            self.read_metadata(
                "SELECT CONSTRAINT_TYPE,CONSTRAINT_NAME,ENFORCED "
                "FROM information_schema.TABLE_CONSTRAINTS "
                "WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='catalog_records' "
                "ORDER BY CONSTRAINT_TYPE, CONSTRAINT_NAME"
            ),
            [
                "CHECK\tck_catalog_records_enabled\tYES",
                "PRIMARY KEY\tPRIMARY\tYES",
                "UNIQUE\tuq_catalog_records_code\tYES",
            ],
        )
        # FS-R01: verify exact key column mapping and ordinal order.
        self.assertEqual(
            self.read_metadata(
                "SELECT CONSTRAINT_NAME,ORDINAL_POSITION,COLUMN_NAME "
                "FROM information_schema.KEY_COLUMN_USAGE "
                "WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='catalog_records' "
                "ORDER BY CONSTRAINT_NAME, ORDINAL_POSITION"
            ),
            [
                "PRIMARY\t1\tid",
                "uq_catalog_records_code\t1\tcode",
            ],
        )
        # FS-R01: verify CHECK_CLAUSE actually constrains enabled to {0, 1}.
        check_rows = self.read_metadata(
            "SELECT CONSTRAINT_NAME,CHECK_CLAUSE "
            "FROM information_schema.CHECK_CONSTRAINTS "
            "WHERE CONSTRAINT_SCHEMA=DATABASE() "
            "AND CONSTRAINT_NAME='ck_catalog_records_enabled'"
        )
        self.assertEqual(len(check_rows), 1, "Missing ck_catalog_records_enabled CHECK_CLAUSE")
        check_name, check_clause = check_rows[0].split("\t", 1)
        self.assertEqual(check_name, "ck_catalog_records_enabled")
        self.assertTrue(
            is_valid_enabled_check_clause(check_clause),
            f"CHECK_CLAUSE does not restrict enabled to {{0, 1}}: {check_clause!r}",
        )

    def test_required_and_defaults(self):
        self.valid(
            "INSERT INTO catalog_records(id,code,label,quantity) "
            "VALUES(1,'A','Label',0);"
            "SELECT id,code,label,quantity,enabled,note FROM catalog_records WHERE id=1",
            ["1\tA\tLabel\t0\t1\tNULL"],
        )

    def test_explicit_values(self):
        self.valid(
            "INSERT INTO catalog_records(id,code,label,quantity,enabled,note) "
            "VALUES(1,'A','Label',4294967295,0,'知识');"
            "SELECT quantity,enabled,HEX(note) FROM catalog_records WHERE id=1",
            ["4294967295\t0\tE79FA5E8AF86"],
        )

    def test_missing_required(self):
        for fields, values in (
            ("code,label,quantity", "'A','Label',0"),
            ("id,label,quantity", "1,'Label',0"),
            ("id,code,quantity", "1,'A',0"),
            ("id,code,label", "1,'A','Label'"),
        ):
            with self.subTest(fields=fields):
                self.rejected(f"INSERT INTO catalog_records({fields}) VALUES({values})", 1364)

    def test_null_required(self):
        fields = ["id", "code", "label", "quantity", "enabled"]
        values = ["1", "'A'", "'Label'", "0", "1"]
        for i, field in enumerate(fields):
            with self.subTest(field=field):
                row = values.copy()
                row[i] = "NULL"
                self.rejected(
                    f"INSERT INTO catalog_records({','.join(fields)}) VALUES({','.join(row)})", 1048
                )

    def test_primary_and_unique(self):
        first = "INSERT INTO catalog_records(id,code,label,quantity) VALUES(1,'A','Label',0);"
        for second in ("(1,'B','Label',0)", "(2,'A','Label',0)"):
            with self.subTest(second=second):
                self.rejected(
                    first
                    + "INSERT INTO catalog_records(id,code,label,quantity) VALUES"
                    + second,
                    1062,
                )

    def test_invalid_values(self):
        # FS-R01: test both enabled=2 and representative upper TINYINT UNSIGNED value enabled=255.
        for values, errno in (
            ("1,'A','Label','bad',1", 1366),
            ("1,'A','Label',-1,1", 1264),
            ("1,'A',REPEAT('x',81),0,1", 1406),
            ("1,'A','Label',0,2", 3819),
            ("1,'A','Label',0,255", 3819),
        ):
            with self.subTest(values=values, errno=errno):
                self.rejected(
                    "INSERT INTO catalog_records(id,code,label,quantity,enabled) "
                    f"VALUES({values})",
                    errno,
                )

    def test_case_distinct_codes(self):
        # FS-R01: verify both case-distinct ('A'/'a') and accent-distinct ('cafe'/'café') codes.
        self.valid(
            "INSERT INTO catalog_records(id,code,label,quantity) "
            "VALUES(1,'A','Label',0),(2,'a','Label',0),(3,'cafe','Label',0),(4,'café','Label',0);"
            "SELECT COUNT(*) FROM catalog_records",
            ["4"],
        )

    def test_rollback_isolation(self):
        self.valid("INSERT INTO catalog_records(id,code,label,quantity) VALUES(1,'A','Label',0)")
        self.assertEqual(self.read("SELECT COUNT(*) FROM catalog_records"), ["0"])

    @classmethod
    def tearDownClass(cls):
        if cls.has_table and cls.read("SELECT COUNT(*) FROM catalog_records") != ["0"]:
            raise AssertionError("Test rows remain; stop and report isolated fixture state")


if __name__ == "__main__":
    unittest.main()
