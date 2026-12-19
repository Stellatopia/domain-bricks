# Example: expand/backfill/contract

Reference Example · illustrative/unverified; version/DDL and tool not selected.

EX-MIG-01: introduce a required profile version without breaking existing deployments. Inventory schema/rows, approved default semantics and backup/restore evidence first. Illustrative MySQL SQL:
```sql
-- V0002__expand_profile_version.sql
ALTER TABLE profiles ADD COLUMN version BIGINT NULL;
-- A bounded, restartable backfill job fills NULL version with 1
-- V0003__require_profile_version.sql (after validation and rollout)
ALTER TABLE profiles MODIFY COLUMN version BIGINT NOT NULL DEFAULT 1;
```
During expansion, compatible application writes version for new rows and safely reads legacy NULL rows under approved semantics. Backfill in indexed bounded batches, record cursor/count, validate zero NULLs and no unintended changes; only contract after old writers retired. MySQL DDL may implicitly commit; PostgreSQL ALTER COLUMN SET NOT NULL syntax differs and lock behavior must be tested. Pin engine/tool and inspect DDL impact. Applied migrations immutable, ledger/checksum reviewed. On partial failure stop, inspect actual schema and ledger, restore or approved forward fix. Test fresh, upgrade legacy fixture, interruption/restart, concurrent writers, constraints, and restore on disposable actual engine. No example executed. See [migration](../database/migration-standard.md).
