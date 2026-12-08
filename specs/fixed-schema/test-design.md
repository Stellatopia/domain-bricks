# Fixed-schema protected test baseline

Status: candidate, not approved · DB-F31 initial slice.

Governing behavior: [specification](spec.md). Candidate executable oracle: [test_fixed_schema.py](../../tests/fixed-schema/test_fixed_schema.py). The test source and expected outcomes must be approved as a protected baseline before product implementation. No runtime verification is claimed.

| Test | Requirement | Expected oracle |
| --- | --- | --- |
| test_schema_metadata | FS-01 | InnoDB, selected collation, exact six columns/types/nullability/defaults, code collation and specified primary/unique/check constraint identities |
| test_required_and_defaults | FS-02 | Valid required insert returns enabled 1 and NULL note |
| test_explicit_values | FS-02 | Explicit zero enabled, Unicode note and maximum valid unsigned quantity round-trip |
| test_missing_required | FS-03 | Each omitted required field rejected, error 1364 |
| test_null_required | FS-03 | NULL for each non-null field rejected, error 1048 |
| test_primary_and_unique | FS-03/05 | Repeated id or code rejected, error 1062 |
| test_invalid_values | FS-04 | Invalid numeric text 1366; negative unsigned quantity 1264; overlength label 1406; enabled 2 CHECK violation 3819 |
| test_case_distinct_codes | FS-05 | Case-distinct codes both accepted |
| test_rollback_isolation | FS-06 | Synthetic transaction rolls back; independent connection sees no row |

Test layer: real-engine integration and native schema contract. Unit tests and HTTP/UI/provider contracts are N/A to this SQL-only slice. The candidate harness uses Python standard library and the native MySQL client only; no added application dependency.

Environment: actual approved MySQL 8.4 patch, native client, strict SQL mode and UTC session, isolated disposable database named db_f31_test_* with no tables for Red or only the empty catalog_records table for Green. Use a scoped test credential via an existing authorized client option file (do not log credentials). Do not create/drop arbitrary schemas or alter global configuration. Test harness refuses unexpected tables, nonempty data, wrong server version or non-InnoDB table before writes; sets client character set to utf8mb4. Use a fresh disposable database for each accepted run. The environment owner controls provisioning and disposal. Check actual engine and client versions and database scope before any writes. Each test writes synthetic values in a transaction; failure closes connection, and successful operations roll back. Verify final zero rows on Green.

Execution after scope/baseline approval: from the exact worktree, run python3 -m unittest discover -s tests/fixed-schema -p 'test_*.py' -v against an authorized empty database and record Red due to missing table, not connection failure. Only then implement V0001 and apply with the authorized migrator. Repeat against the actual schema, record Green and relevant regression. Record actual exit status, counts, command, versions, exact revisions and sanitized raw output; required failures/unexecuted tests block acceptance. If native error semantics differ, treat as a design/compatibility question; do not relax the oracle without independent approval.

Required gate: all nine test methods pass after implementation; evidence of Red or independently approved equivalent; independent acceptance of the complete approved slice. Do not equate first slice acceptance with complete DB-F31 Feature acceptance unless the full Feature scope is independently confirmed.
