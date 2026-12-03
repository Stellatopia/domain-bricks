# Database migration

Owner, engine/version, migration ID/name/checksum, dependencies:
Current schema/versions/data and target behavior:
SQL/data transformations, DDL transaction semantics and lock/time budget:
Fresh initialization; supported upgrade paths; legacy fixture:
Compatibility rollout, expand/backfill/contract; batches and checkpoints:
Destructive changes/approval, backup/restore evidence:
Rollback or forward-fix; partial failure and ledger reconciliation:
Migration actor/permissions; secret and audit handling:
Tests: fresh, upgrade, checksum, constraints, interruption/restart, recovery and data preservation:
Commands, actual outputs, version, limitations and reviewer:
See [migration](../docs/database/migration-standard.md).
