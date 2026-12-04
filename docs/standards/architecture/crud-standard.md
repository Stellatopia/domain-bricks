# CRUD standard

Proposed Standard V0.1 · For bounded resource management, not arbitrary table mutation.

| Operation | Behavior |
| --- | --- |
| Create | Validate allowlisted fields and ownership from trusted context; server assigns stable ID; use idempotency when retries can duplicate effects. |
| Get | Resource-level authorization, stable identity, typed response and documented not-found/denied policy. |
| List | Apply authorized scope first, validated filters/sorts, deterministic tie-breaker, bounded pagination and no cross-scope counts. |
| Update | Field-level allowlist and validation; check expected version for concurrent writes; return conflict on stale update. |
| Delete / Archive | Explicit lifecycle, authorization, references and audit; distinguish soft delete, archival and permanent deletion. |

Ordinary Profile update changes allowed display fields. JoinGroup, PublishAgent and ApproveRequest are commands that enforce invariants; generic patch cannot set role, membership status or approval. Use typed DTOs, explicit relationship semantics, input size limits and repository parameters; reject mass assignment. On mutation, check authorization and state within the same consistency boundary as the write, record actor and result. Document optional/null/omitted semantics. Verify valid paths, invalid input, duplicate/replayed requests, stale versions, inaccessible IDs, pagination stability and forbidden field updates. See [API](../interfaces/api-standard.md), [errors](../interfaces/error-handling-standard.md), [example](../examples/entity-crud-example.md).
