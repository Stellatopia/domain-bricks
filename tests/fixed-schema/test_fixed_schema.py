"""Candidate real-MySQL contract tests for the approved fixed-schema slice."""
import os
from pathlib import Path
import re
import subprocess
import unittest


class FixedSchemaTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.database = os.environ.get("DB_F31_TEST_DATABASE", "")
        if not re.fullmatch(r"db_f31_test_[a-z0-9_]{1,40}", cls.database):
            raise RuntimeError("Use an explicitly authorized disposable db_f31_test_* database")
        options = Path(os.environ.get("DB_F31_TEST_MYSQL_DEFAULTS_FILE", ""))
        if not options.is_file():
            raise RuntimeError("Use an authorized client option file")
        cls.client = [
            "mysql", f"--defaults-file={options.resolve()}", "--batch", "--raw",
            "--skip-column-names", "--skip-reconnect", "--skip-force",
            "--local-infile=0", "--default-character-set=utf8mb4",
            "--connect-timeout=5", f"--database={cls.database}",
        ]
        identity = cls.read("SELECT VERSION(), @@version_comment, DATABASE()")
        if len(identity) != 1:
            raise RuntimeError("Cannot establish engine identity")
        version, comment, database = identity[0].split("\t")
        if not version.startswith("8.4.") or "mysql" not in comment.lower() or database != cls.database:
            raise RuntimeError("Unexpected MySQL version or database")
        tables = cls.read("SELECT TABLE_NAME FROM information_schema.TABLES "
                          "WHERE TABLE_SCHEMA = DATABASE() ORDER BY TABLE_NAME")
        if tables not in ([], ["catalog_records"]):
            raise RuntimeError("Unexpected tables in test schema")
        cls.has_table = bool(tables)
        if cls.has_table:
            if cls.read("SELECT ENGINE FROM information_schema.TABLES "
                        "WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='catalog_records'") != ["InnoDB"]:
                raise RuntimeError("Refuse writes to a non-InnoDB test table")
            if cls.read("SELECT COUNT(*) FROM catalog_records") != ["0"]:
                raise RuntimeError("Test table must be empty")

    @classmethod
    def execute(cls, sql):
        preamble = ("SET SESSION sql_mode='STRICT_ALL_TABLES,NO_ENGINE_SUBSTITUTION';"
                    "SET SESSION time_zone='+00:00';")
        return subprocess.run(
            cls.client + ["--execute=" + preamble + sql],
            capture_output=True, text=True, encoding="utf-8", timeout=30, check=False,
        )

    @classmethod
    def read(cls, sql):
        result = cls.execute(sql)
        if result.returncode:
            raise AssertionError(f"MySQL query failed (exit {result.returncode})")
        return result.stdout.splitlines()

    def tx(self, sql):
        return self.execute("START TRANSACTION;" + sql + ";ROLLBACK;")

    def valid(self, sql, expected=None):
        result = self.tx(sql)
        self.assertEqual(result.returncode, 0, result.stderr)
        if expected is not None:
            self.assertEqual(result.stdout.splitlines(), expected)

    def rejected(self, sql, errno):
        result = self.tx(sql)
        self.assertNotEqual(result.returncode, 0, "Expected MySQL rejection")
        self.assertRegex(result.stderr, rf"\bERROR {errno}\b")
        self.assertEqual(self.read("SELECT COUNT(*) FROM catalog_records"), ["0"])

    def test_schema_metadata(self):
        self.assertEqual(self.read(
            "SELECT ENGINE,TABLE_COLLATION FROM information_schema.TABLES "
            "WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='catalog_records'"
        ), ["InnoDB\tutf8mb4_0900_as_cs"])
        self.assertEqual(self.read(
            "SELECT COLUMN_NAME,COLUMN_TYPE,IS_NULLABLE,"
            "COALESCE(COLUMN_DEFAULT,'<NULL>') FROM information_schema.COLUMNS "
            "WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='catalog_records' "
            "ORDER BY ORDINAL_POSITION"
        ), [
            "id\tbigint unsigned\tNO\t<NULL>",
            "code\tvarchar(64)\tNO\t<NULL>",
            "label\tvarchar(80)\tNO\t<NULL>",
            "quantity\tint unsigned\tNO\t<NULL>",
            "enabled\ttinyint unsigned\tNO\t1",
            "note\tvarchar(200)\tYES\t<NULL>",
        ])
        self.assertEqual(self.read(
            "SELECT COLLATION_NAME FROM information_schema.COLUMNS "
            "WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='catalog_records' AND COLUMN_NAME='code'"
        ), ["utf8mb4_0900_as_cs"])
        self.assertEqual(self.read(
            "SELECT CONSTRAINT_TYPE,CONSTRAINT_NAME FROM information_schema.TABLE_CONSTRAINTS "
            "WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='catalog_records' "
            "ORDER BY CONSTRAINT_TYPE"
        ), ["CHECK\tck_catalog_records_enabled", "PRIMARY KEY\tPRIMARY",
            "UNIQUE\tuq_catalog_records_code"])

    def test_required_and_defaults(self):
        self.valid("INSERT INTO catalog_records(id,code,label,quantity) "
                   "VALUES(1,'A','Label',0);"
                   "SELECT id,code,label,quantity,enabled,note FROM catalog_records WHERE id=1",
                   ["1\tA\tLabel\t0\t1\tNULL"])

    def test_explicit_values(self):
        self.valid("INSERT INTO catalog_records(id,code,label,quantity,enabled,note) "
                   "VALUES(1,'A','Label',4294967295,0,'知识');"
                   "SELECT quantity,enabled,HEX(note) FROM catalog_records WHERE id=1",
                   ["4294967295\t0\tE79FA5E8AF86"])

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
                self.rejected(first + "INSERT INTO catalog_records(id,code,label,quantity) VALUES" + second, 1062)

    def test_invalid_values(self):
        for values, errno in (
            ("1,'A','Label','bad',1", 1366),
            ("1,'A','Label',-1,1", 1264),
            ("1,'A',REPEAT('x',81),0,1", 1406),
            ("1,'A','Label',0,2", 3819),
        ):
            with self.subTest(errno=errno):
                self.rejected("INSERT INTO catalog_records(id,code,label,quantity,enabled) "
                              f"VALUES({values})", errno)

    def test_case_distinct_codes(self):
        self.valid("INSERT INTO catalog_records(id,code,label,quantity) "
                   "VALUES(1,'A','Label',0),(2,'a','Label',0);"
                   "SELECT COUNT(*) FROM catalog_records", ["2"])

    def test_rollback_isolation(self):
        self.valid("INSERT INTO catalog_records(id,code,label,quantity) VALUES(1,'A','Label',0)")
        self.assertEqual(self.read("SELECT COUNT(*) FROM catalog_records"), ["0"])

    @classmethod
    def tearDownClass(cls):
        if cls.has_table and cls.read("SELECT COUNT(*) FROM catalog_records") != ["0"]:
            raise AssertionError("Test rows remain; stop and report isolated fixture state")


if __name__ == "__main__":
    unittest.main()
