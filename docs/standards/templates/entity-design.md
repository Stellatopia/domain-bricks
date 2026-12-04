# Entity design

Use the relevant sections as part of the owning living specification or as a linked authoritative contract; avoid duplicating behavior definitions. Record execution-specific evidence in the associated Issue or PR.

Entity/type ID and owner; aggregate root or independent resource:
Identity, lifecycle/state and invariant:
| Field | Type | Required/default | Validation | Mutability / authorization | Index/constraint |
| --- | --- | --- | --- | --- | --- |
| example_id | opaque ID | required | valid ID | immutable | unique |

Relationships (target, cardinality, authority, FK/contract, referential behavior):
Static/extensible/dynamic choice; extension schema/version:
Commands versus CRUD, permitted changes, expected version and conflicts:
Ownership, tenant scope, retention/delete/archive and audit:
Engine representation/migration compatibility:
Test cases (invalid fields, unauthorized links, stale versions, concurrency), oracle and evidence:
See [entity standard](../architecture/entity-relationship-standard.md).
