# Database standard

Proposed Standard V0.1 · MySQL-first for DomainBricks; PostgreSQL rules support selected compatible use cases.

Own database/schema by domain and environment, use independent migration authority and scoped runtime roles. Access through repository/adapter contracts; cross-module integration through public interfaces. Select supported engine/version, driver, ORM, connection pool, migration tool and isolation based on requirements. Parameterize queries, cap query/page size and timeouts, close rows/connections; keep transaction-bound operations on same connection. Separate migration/admin from application credentials; no hard-coded secrets. Docker/Compose/service containers provide pinned real-engine test environments, synthetic fixtures, health checks and teardown. Image, container, volume, config and secrets separate. Inspect query plans, latency and resource use with representative authorized data before indexing/scale decisions. Backups, restoration and upgrade tests before production. No managed DB or cache assumed.

Validate database/schema ownership, roles, constraints, migrations, transaction/concurrency, real engine compatibility, failure recovery and sanitized logs. See [schema](schema-standard.md), [MySQL](mysql-standard.md), [PostgreSQL](postgresql-standard.md).
