"""Deterministic negative-guard and oracle unit tests for DB-F31 (FS-R01, FS-R02).

Verifies preflight refusal before any write on invalid fixture authority,
unexpected schema objects, mismatched server identity, non-strict session state,
CHECK_CLAUSE semantic validation, and stderr sanitization without requiring a
live MySQL server.
"""
from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import test_fixed_schema as mod


_VALID_UUID = "11111111-2222-4333-8444-555555555555"


def _completed(
    stdout: str = "", stderr: str = "", returncode: int = 0
) -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess(
        args=["mysql"], returncode=returncode, stdout=stdout, stderr=stderr
    )


class FixedSchemaGuardAndOracleUnitTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        tmp_path = Path(self._tmp.name)
        self.dml_opt = tmp_path / "dml.cnf"
        self.meta_opt = tmp_path / "meta.cnf"
        self.dml_opt.write_text("[client]\nuser=dml_user\n", encoding="utf-8")
        self.meta_opt.write_text("[client]\nuser=meta_user\n", encoding="utf-8")
        os.chmod(self.dml_opt, 0o600)
        os.chmod(self.meta_opt, 0o600)
        self.base_env = {
            "DB_F31_TEST_DATABASE": "db_f31_test_isolated",
            "DB_F31_TEST_EXPECTED_SERVER_UUID": _VALID_UUID,
            "DB_F31_TEST_EXPECTED_ENDPOINT": "127.0.0.1:3306",
            "DB_F31_TEST_MYSQL_DEFAULTS_FILE": str(self.dml_opt),
            "DB_F31_TEST_MYSQL_METADATA_DEFAULTS_FILE": str(self.meta_opt),
        }

    def tearDown(self):
        self._tmp.cleanup()

    def _fresh_probe_cls(self) -> type[mod.FixedSchemaTest]:
        class _ProbeFixedSchemaTest(mod.FixedSchemaTest):
            pass

        return _ProbeFixedSchemaTest

    def _valid_identity_line(
        self,
        *,
        version: str = "8.4.13",
        comment: str = "MySQL Community Server - GPL",
        database: str = "db_f31_test_isolated",
        uuid: str = _VALID_UUID,
        port: str = "3306",
        sql_mode: str = "STRICT_ALL_TABLES,NO_ENGINE_SUBSTITUTION",
        tz: str = "+00:00",
        autocommit: str = "1",
        isolation: str = "REPEATABLE-READ",
    ) -> str:
        return (
            f"{version}\t{comment}\t{database}\t{uuid}\t{port}\t"
            f"{sql_mode}\t{tz}\t{autocommit}\t{isolation}"
        )

    def test_nine_protected_methods_preserved(self):
        methods = sorted(name for name in dir(mod.FixedSchemaTest) if name.startswith("test_"))
        self.assertEqual(
            methods,
            [
                "test_case_distinct_codes",
                "test_explicit_values",
                "test_invalid_values",
                "test_missing_required",
                "test_null_required",
                "test_primary_and_unique",
                "test_required_and_defaults",
                "test_rollback_isolation",
                "test_schema_metadata",
            ],
        )

    def test_check_clause_oracle_rejects_partial_checks(self):
        for valid_clause in (
            "(`enabled` in (0,1))",
            "(`enabled` IN (1, 0))",
            "((`enabled` = 0) or (`enabled` = 1))",
            "(`enabled` <= 1)",
            "(`enabled` between 0 and 1)",
        ):
            with self.subTest(valid_clause=valid_clause):
                self.assertTrue(mod.is_valid_enabled_check_clause(valid_clause))

        for weak_clause in (
            "(`enabled` <> 2)",
            "(`enabled` < 255)",
            "(`enabled` in (0,1,3))",
            "(`quantity` <= 1)",
            "(`enabled` >= 0)",
        ):
            with self.subTest(weak_clause=weak_clause):
                self.assertFalse(mod.is_valid_enabled_check_clause(weak_clause))

    def test_sanitize_mysql_stderr_redacts_secrets_and_paths(self):
        raw = (
            "mysql: [Warning] Using a password on the command line interface can be insecure.\n"
            "ERROR 3819 (HY000) at line 1: Check constraint 'ck_catalog_records_enabled' is violated "
            "for user 'secret_user'@'10.0.0.5' using /tmp/private/dml.cnf"
        )
        sanitized = mod.sanitize_mysql_stderr(raw)
        self.assertEqual(sanitized, "ERROR 3819 (HY000)")
        self.assertNotIn("secret_user", sanitized)
        self.assertNotIn("10.0.0.5", sanitized)
        self.assertNotIn("/tmp/private/dml.cnf", sanitized)

        self.assertEqual(
            mod.sanitize_mysql_stderr("mysql: Can't connect to server at 'internal-db:3306'"),
            "MySQL client exited non-zero (raw stderr redacted)",
        )

    def test_refuses_bad_env_before_invoking_mysql(self):
        bad_cases = [
            ("bad_db", {"DB_F31_TEST_DATABASE": "production_db"}),
            ("missing_uuid", {"DB_F31_TEST_EXPECTED_SERVER_UUID": ""}),
            ("bad_endpoint", {"DB_F31_TEST_EXPECTED_ENDPOINT": "localhost"}),
            (
                "missing_meta_file",
                {
                    "DB_F31_TEST_MYSQL_METADATA_DEFAULTS_FILE": str(
                        self.dml_opt.parent / "missing.cnf"
                    )
                },
            ),
        ]
        for label, override in bad_cases:
            with self.subTest(label=label):
                probe = self._fresh_probe_cls()
                env = {**self.base_env, **override}
                with (
                    mock.patch.dict(os.environ, env, clear=True),
                    mock.patch.object(subprocess, "run") as run_mock,
                ):
                    with self.assertRaises(mod.FixtureAuthorityError):
                        probe.setUpClass()
                    run_mock.assert_not_called()

    def test_refuses_world_writable_option_file(self):
        os.chmod(self.dml_opt, 0o666)
        probe = self._fresh_probe_cls()
        with (
            mock.patch.dict(os.environ, self.base_env, clear=True),
            mock.patch.object(subprocess, "run") as run_mock,
        ):
            with self.assertRaises(mod.FixtureAuthorityError):
                probe.setUpClass()
            run_mock.assert_not_called()

    def test_refuses_mismatched_server_uuid_version_or_session_state(self):
        bad_identities = [
            ("wrong_uuid", self._valid_identity_line(uuid="aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee")),
            ("wrong_version", self._valid_identity_line(version="8.0.36")),
            ("wrong_port", self._valid_identity_line(port="3307")),
            ("non_strict_mode", self._valid_identity_line(sql_mode="NO_ENGINE_SUBSTITUTION")),
            ("wrong_tz", self._valid_identity_line(tz="SYSTEM")),
            ("autocommit_off", self._valid_identity_line(autocommit="0")),
            ("read_uncommitted", self._valid_identity_line(isolation="READ-UNCOMMITTED")),
        ]
        for label, line in bad_identities:
            with self.subTest(label=label):
                probe = self._fresh_probe_cls()
                with (
                    mock.patch.dict(os.environ, self.base_env, clear=True),
                    mock.patch.object(
                        subprocess, "run", return_value=_completed(stdout=line + "\n")
                    ) as run_mock,
                ):
                    with self.assertRaises(mod.FixtureAuthorityError):
                        probe.setUpClass()
                    self.assertEqual(run_mock.call_count, 1)

    def test_refuses_unexpected_objects_using_metadata_client(self):
        cases = [
            ("unexpected_table", ["catalog_records\tBASE TABLE\nother\tBASE TABLE\n", "", "", ""]),
            ("view_instead_of_table", ["catalog_records\tVIEW\n", "", "", ""]),
            ("unexpected_trigger", ["catalog_records\tBASE TABLE\n", "trg_audit\n", "", ""]),
            ("unexpected_routine", ["catalog_records\tBASE TABLE\n", "", "sp_mutate\n", ""]),
            ("unexpected_event", ["catalog_records\tBASE TABLE\n", "", "", "ev_cleanup\n"]),
        ]
        for label, meta_outputs in cases:
            with self.subTest(label=label):
                probe = self._fresh_probe_cls()
                responses = [_completed(stdout=self._valid_identity_line() + "\n")] + [
                    _completed(stdout=out) for out in meta_outputs
                ]
                with (
                    mock.patch.dict(os.environ, self.base_env, clear=True),
                    mock.patch.object(subprocess, "run", side_effect=responses) as run_mock,
                ):
                    with self.assertRaises(mod.FixtureAuthorityError):
                        probe.setUpClass()
                    meta_call_cmd = run_mock.call_args_list[1].args[0]
                    self.assertIn(f"--defaults-file={self.meta_opt.resolve()}", meta_call_cmd)
                    self.assertNotIn(f"--defaults-file={self.dml_opt.resolve()}", meta_call_cmd)

    def test_refuses_non_innodb_or_non_empty_table(self):
        for label, engine_out, count_out in (
            ("non_innodb", "MyISAM\n", "0\n"),
            ("non_empty", "InnoDB\n", "1\n"),
        ):
            with self.subTest(label=label):
                probe = self._fresh_probe_cls()
                responses = [
                    _completed(stdout=self._valid_identity_line() + "\n"),
                    _completed(stdout="catalog_records\tBASE TABLE\n"),
                    _completed(stdout=""),
                    _completed(stdout=""),
                    _completed(stdout=""),
                    _completed(stdout=engine_out),
                    _completed(stdout=count_out),
                ]
                with (
                    mock.patch.dict(os.environ, self.base_env, clear=True),
                    mock.patch.object(subprocess, "run", side_effect=responses),
                ):
                    with self.assertRaises(mod.FixtureAuthorityError):
                        probe.setUpClass()

    def test_metadata_oracle_catches_unenforced_check_wrong_key_and_weak_check(self):
        base_meta = [
            ["InnoDB\tutf8mb4_0900_as_cs"],
            [
                "id\tbigint unsigned\tNO\t<NULL>",
                "code\tvarchar(64)\tNO\t<NULL>",
                "label\tvarchar(80)\tNO\t<NULL>",
                "quantity\tint unsigned\tNO\t<NULL>",
                "enabled\ttinyint unsigned\tNO\t1",
                "note\tvarchar(200)\tYES\t<NULL>",
            ],
            ["utf8mb4_0900_as_cs"],
            [
                "CHECK\tck_catalog_records_enabled\tYES",
                "PRIMARY KEY\tPRIMARY\tYES",
                "UNIQUE\tuq_catalog_records_code\tYES",
            ],
            ["PRIMARY\t1\tid", "uq_catalog_records_code\t1\tcode"],
            ["ck_catalog_records_enabled\t(`enabled` in (0,1))"],
        ]
        probe = self._fresh_probe_cls()("test_schema_metadata")
        with mock.patch.object(probe, "read_metadata", side_effect=base_meta):
            probe.test_schema_metadata()

        # Unenforced CHECK must fail FS-R01.
        unenforced = [list(x) for x in base_meta]
        unenforced[3][0] = "CHECK\tck_catalog_records_enabled\tNO"
        with (
            mock.patch.object(probe, "read_metadata", side_effect=unenforced),
            self.assertRaises(AssertionError),
        ):
            probe.test_schema_metadata()

        # Wrong key column mapping must fail FS-R01.
        wrong_key = [list(x) for x in base_meta]
        wrong_key[4][1] = "uq_catalog_records_code\t1\tlabel"
        with (
            mock.patch.object(probe, "read_metadata", side_effect=wrong_key),
            self.assertRaises(AssertionError),
        ):
            probe.test_schema_metadata()

        # Weak CHECK allowing 3..255 must fail FS-R01.
        weak_check = [list(x) for x in base_meta]
        weak_check[5][0] = "ck_catalog_records_enabled\t(`enabled` <> 2)"
        with (
            mock.patch.object(probe, "read_metadata", side_effect=weak_check),
            self.assertRaises(AssertionError),
        ):
            probe.test_schema_metadata()

    def test_accepts_authorized_empty_schema_and_distinguishes_missing_table_red(self):
        probe_cls = self._fresh_probe_cls()
        preflight_responses = [
            _completed(stdout=self._valid_identity_line() + "\n"),
            _completed(stdout=""),  # TABLES empty
            _completed(stdout=""),  # TRIGGERS empty
            _completed(stdout=""),  # ROUTINES empty
            _completed(stdout=""),  # EVENTS empty
        ]
        with (
            mock.patch.dict(os.environ, self.base_env, clear=True),
            mock.patch.object(subprocess, "run", side_effect=preflight_responses),
        ):
            probe_cls.setUpClass()
            self.assertFalse(probe_cls.has_table)

        # Missing table produces AssertionError with sanitized ERROR 1146, NOT FixtureAuthorityError.
        instance = probe_cls("test_required_and_defaults")
        missing_tbl = _completed(
            returncode=1,
            stderr="ERROR 1146 (42S02) at line 1: Table 'db_f31_test_isolated.catalog_records' doesn't exist",
        )
        with mock.patch.object(subprocess, "run", return_value=missing_tbl):
            with self.assertRaises(AssertionError) as ctx:
                instance.test_required_and_defaults()
            self.assertNotIsInstance(ctx.exception, mod.FixtureAuthorityError)
            self.assertIn("ERROR 1146 (42S02)", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
