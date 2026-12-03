# Error handling standard

Proposed Standard V0.1.

Define stable domain error categories: invalid input, unauthenticated, forbidden, not found, conflict/stale version, invariant violation, dependency unavailable, deadline/cancelled and unexpected. Preserve cause for internal diagnosis; translate to stable public code, safe message, correlation ID and optional field details. Never reveal secrets, stack traces or private identifiers in public output. Distinguish retryable transient errors from permanent business rejection. Bounded retries with jitter and deadline are permitted only for safe/idempotent operations or whole transactions with known retry semantics; ambiguous commit outcomes require lookup by idempotency key rather than blind replay. Cancellation propagates and resources close; unexpected errors fail closed. Structured logs carry operation, trace and sanitized reason, not raw secrets.

Example: duplicate membership maps to approved idempotent result or conflict, not generic 500; DB timeout maps to dependency failure without leaking SQL credentials. Test category mapping, error chain/cause, retry limits, cancellation, redaction and partial failure. See [transactions](../database/transaction-standard.md).
