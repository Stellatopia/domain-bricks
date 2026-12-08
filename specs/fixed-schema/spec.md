# Fixed schema

Status: proposed specification · DB-F31 initial slice.

## Purpose and authority

Deliver an independently usable, executable SQL schema asset demonstrating the fixed-field constraints required by DB-F31. A consumer owns the schema and business rules. This is a bounded R0 slice, not certification of all schema modeling or dynamic-schema capabilities. See [architecture](../../docs/technical/architecture/fixed-schema.md).

## Contract

The asset is a versioned migration at src/fixed-schema/migrations/V0001__create_catalog_records.sql. When applied by the authorized migrator to an empty dedicated MySQL 8.4 schema, it creates exactly one InnoDB table named catalog_records. Use utf8mb4 and utf8mb4_0900_as_cs for the table; code uniqueness follows that case-sensitive, accent-sensitive collation. No auto-generated identifiers or framework dependency.

| Field | MySQL type | Null/default | Constraint |
| --- | --- | --- | --- |
| id | BIGINT UNSIGNED | NOT NULL, no default | primary key, caller assigned |
| code | VARCHAR(64) | NOT NULL, no default | named unique constraint uq_catalog_records_code |
| label | VARCHAR(80) | NOT NULL, no default | typed length |
| quantity | INT UNSIGNED | NOT NULL, no default | nonnegative integer, engine range |
| enabled | TINYINT UNSIGNED | NOT NULL, DEFAULT 1 | named CHECK ck_catalog_records_enabled, 0 or 1 |
| note | VARCHAR(200) | NULL, DEFAULT NULL | optional text |

All fields use native engine typing. The approved connection uses strict SQL mode for writes; coercion/rounding outside the supported contract is not an application validation API. No implicit table recreation, auto-migration, cross-owner write, triggers, external effects or application runtime.

| ID | Behavior |
| --- | --- |
| FS-01 | The approved DDL creates the specified table, column types, nullability, defaults, primary key, unique constraint, CHECK and collation; the engine is InnoDB. |
| FS-02 | A valid insert with required fields and omitted optional fields succeeds; enabled is 1 and note is NULL. Explicit enabled 0 and a Unicode note are preserved. |
| FS-03 | Missing required fields, explicit NULL for required fields and duplicate primary keys are rejected under the approved strict session. Failed statements do not create invalid rows. |
| FS-04 | Invalid integer text, negative unsigned values, excessive text length and enabled outside 0/1 are rejected under the approved strict session. |
| FS-05 | Duplicate code is rejected by the native unique constraint; codes differing only by case are distinct under the selected collation. |
| FS-06 | The reference asset is usable with the native MySQL client; tests execute against the actual selected engine, not a substitute. Test operations use an explicitly authorized isolated schema and rollback synthetic writes; no production credentials or data. |

## Verification and evolution

The [candidate protected test baseline](test-design.md) maps the requirements to executable checks. Approve the architecture, specification and test oracle/revision before product code. The actual initial migration is not yet delivered; tests must run against an authorized empty schema before implementation (meaningful Red), then against the migration and actual engine (Green). Capture exact engine/client/tool versions, migration/spec/test revisions, commands and full sanitized outcomes. If the environment or design is unsupported, stop the affected task and obtain applicable approval rather than weakening the tests. Applicable independent review and CP6 acceptance remain separate. No HTTP contract is required by this slice.
