# MySQL standard

Accepted direction: MySQL-first. Proposed Standard V0.1.

Choose supported MySQL version and InnoDB for transactional domain tables. Set/verify utf8mb4 collation, SQL mode, timezone, autocommit and transaction isolation at environment preflight; InnoDB commonly defaults to REPEATABLE READ but configured value governs. Test next-key/gap locking, locking reads and index range effects in selected version, use SELECT ... FOR UPDATE only within explicit transaction and consistent lock order. Verify deadlock/lock timeout rollback semantics; retry whole safe transaction after cleanup. Choose BIGINT/UUID representation, DECIMAL precision, DATETIME/TIMESTAMP semantics and JSON generated/functional index strategy by version and measured query. MySQL constraints/DDL semantics vary by release; many DDL statements implicitly commit, atomic DDL is not application rollback. Use reviewed migrations and forward recovery. No SQLite substitute for MySQL integration.

Illustrative check plan: record SELECT VERSION(), @@transaction_isolation, @@sql_mode and session timezone; initialize pinned container, run approved migrations and fixture, test real constraints, rollback, two-connection concurrency, stale updates and migration recovery. Commands not run in this documentation. See [official references](../development-kit/references.md).
