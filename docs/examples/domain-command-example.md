# Example: JoinGroup command

Reference Example · illustrative/unverified.

EX-JOIN-01: an eligible authenticated principal joins an open group when capacity permits; an existing active membership returns the agreed idempotent outcome. Membership status cannot be changed through generic CRUD. Actual community policy is application-owned.

Illustrative pseudocode:
```text
JoinGroup(actor, groupId, idempotencyKey):
  authenticate/validate scoped actor and request
  begin transaction
    load group FOR UPDATE using indexed id
    verify current access and authorization for actor/group
    resolve scoped idempotency key and fingerprint; return authorized saved result if matching
    check existing membership; apply approved repeat semantics
    verify admission policy and current capacity for new membership
    insert membership under unique(group_id, principal_id)
    increment count (or equivalent verified invariant)
    write audit and optional outbox event atomically
    store idempotent result
  commit
  return result; deliver external effects after commit
```
Lock order and capacity mechanism must be specified; all competing paths (leave, admission, capacity update) enforce same invariant. Retry deadlock/serialization with whole transaction only; ambiguous commit uses readback. Verify unauthorized principal, closed/full group, duplicate request, incompatible key reuse, two contenders for last slot, rollback on audit failure, replay after commit. Use real MySQL and two independent connections. No execution performed. See [domain modeling](../development-kit/domain-modeling-standard.md), [transactions](../database/transaction-standard.md).
