# Concurrency and idempotency standard

Proposed Standard V0.1.

Identify concurrent writers, invariant and linearization/commit point. Optimistic update: compare expected version in WHERE clause, increment version atomically, check affected rows; distinguish missing/denied according to contract. Pessimistic: lock required rows in consistent order within transaction; understand index/range lock behavior and timeout. Unique constraints prevent duplicate identity/membership even if precheck races. Idempotency: scope key by principal/use case, store request fingerprint and committed result atomically; same key/same request returns agreed result, incompatible reuse conflicts. Bound retention and replay; authorize before returning saved result. On deadlock/serialization, retry whole transaction only if safe, with bounded attempts/time. Resolve ambiguous commits by readback, never blindly duplicate side effects.

Illustrative SQL: UPDATE profiles SET display_name = ?, version = version + 1 WHERE id = ? AND version = ?; actual query includes scoped authorization. PostgreSQL driver placeholders differ. Test two independent connections with controlled barrier, stale update, duplicate create, lock timeout/deadlock, concurrent capacity limit, retry exhaustion and crash after commit. Record actual isolation, SQL, final state and results. See [transactions](transaction-standard.md).
