# PostgreSQL standard

Proposed Standard V0.1 · Optional engine where selected; not DomainBricks initial requirement.

Use explicit schema/roles and safe search_path, UTF-8 collation/timezone, versioned migrations and parameterized queries. PostgreSQL commonly defaults to READ COMMITTED; verify actual session isolation, understand MVCC snapshots and serialization failures. REPEATABLE READ and SERIALIZABLE can require whole transaction retry. Lock rows consistently, test unique/FK/check and deferrable constraint behavior; PostgreSQL driver uses its own placeholders. Use timestamptz for instants where appropriate, numeric for exact decimal, JSONB with validated schema and justified GIN/expression indexes. PostgreSQL many DDL changes can roll back in a transaction; CREATE INDEX CONCURRENTLY and other operations have special rules. Design expand/contract and restore for actual tool/version.

Illustrative check plan: SHOW server_version; SHOW transaction_isolation; SHOW TimeZone; verify migrations, constraints, conflicting updates, retries and actual query plans on a pinned PostgreSQL test service if adopted. MySQL/PostgreSQL share domain semantics, not SQL syntax, JSON indexes, locking/default isolation or DDL rollback behavior. No actual PostgreSQL tests run for V0.1 documentation. See [references](../development-kit/references.md).
