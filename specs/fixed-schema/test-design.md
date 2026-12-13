# Fixed-schema protected test baseline

Status: candidate, not approved · DB-F31 initial slice.

Governing behavior: [specification](spec.md). Candidate executable oracle: [test_fixed_schema.py](../../tests/fixed-schema/test_fixed_schema.py). The test source and expected outcomes must be approved as a protected baseline before product implementation. No runtime verification is claimed.

| Test | Requirement | Expected oracle |
| --- | --- | --- |
| test_schema_metadata | FS-01 | InnoDB, selected collation, exact six columns/types/nullability/defaults, code collation, enforced primary/unique/check constraints (`ENFORCED='YES'`), exact `KEY_COLUMN_USAGE` column mapping/order, and semantic `CHECK_CONSTRAINTS.CHECK_CLAUSE` restriction of `enabled` to `{0, 1}` (FS-R01) |
| test_required_and_defaults | FS-02 | Valid required insert returns enabled 1 and NULL note |
| test_explicit_values | FS-02 | Explicit zero enabled, Unicode note and maximum valid unsigned quantity round-trip |
| test_missing_required | FS-03 | Each omitted required field rejected, error 1364 |
| test_null_required | FS-03 | NULL for each non-null field rejected, error 1048 |
| test_primary_and_unique | FS-03/05 | Repeated id or code rejected, error 1062 |
| test_invalid_values | FS-04 | Invalid numeric text 1366; negative unsigned quantity 1264; overlength label 1406; enabled 2 and representative upper value 255 CHECK violation 3819 (FS-R01) |
| test_case_distinct_codes | FS-05 | Case-distinct (`A`/`a`) and accent-distinct (`cafe`/`café`) codes all accepted under `utf8mb4_0900_as_cs` (FS-R01) |
| test_rollback_isolation | FS-06 | Synthetic transaction rolls back; independent connection sees no row |

Test layer: real-engine integration and native schema contract. Unit tests and HTTP/UI/provider contracts are N/A to this SQL-only slice. The candidate harness uses Python standard library and the native MySQL client only; no added application dependency.

Environment: actual approved MySQL 8.4 patch, native client, strict SQL mode and UTC session, isolated disposable database named `db_f31_test_*` with no tables for Red or only the empty `catalog_records` base table for Green. Bind the authorized endpoint (`DB_F31_TEST_EXPECTED_ENDPOINT` as `host:port`, forced TCP), disposable server identity (`DB_F31_TEST_EXPECTED_SERVER_UUID` verified against `@@server_uuid`), scoped DML option file (`DB_F31_TEST_MYSQL_DEFAULTS_FILE`), and separate authorized metadata/provisioning option file (`DB_F31_TEST_MYSQL_METADATA_DEFAULTS_FILE`) so the DML account never receives elevated metadata privileges (FS-R02). Before any write, preflight verifies server version/distribution/UUID/port, effective `sql_mode`, `time_zone`, `autocommit`, and `transaction_isolation`, and inspects `TABLES`, `TRIGGERS`, `ROUTINES`, and `EVENTS` via the metadata context to refuse unexpected tables, views, triggers, routines, events, non-InnoDB tables, or non-empty data with a distinct `FixtureAuthorityError`. Sanitize MySQL stderr before reporting failures so credentials, hosts, and local paths are never leaked. Deterministic negative-guard and oracle unit controls live in `tests/fixed-schema/test_fixture_guards.py` (stdlib only). Each live write test runs inside a single rolled-back transaction and asserts zero rows remain. No production or shared database, no global grants, and no credential creation.

Execution after scope/baseline approval: from the exact worktree, run python3 -m unittest discover -s tests/fixed-schema -p 'test_*.py' -v against an authorized empty database and record Red due to missing table, not connection failure. Only then implement V0001 and apply with the authorized migrator. Repeat against the actual schema, record Green and relevant regression. Record actual exit status, counts, command, versions, exact revisions and sanitized raw output; required failures/unexecuted tests block acceptance. If native error semantics differ, treat as a design/compatibility question; do not relax the oracle without independent approval.

Required gate: all nine test methods pass after implementation; evidence of Red or independently approved equivalent; independent acceptance of the complete approved slice. Do not equate first slice acceptance with complete DB-F31 Feature acceptance unless the full Feature scope is independently confirmed.
