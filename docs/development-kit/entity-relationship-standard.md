# Entity and relationship standard

Proposed Standard V0.1.

Choose static fields for stable semantics and typed constraints; extensible entities have approved extension fields with versioned schemas; dynamic entities use explicit per-type schemas, validation, query allowlists and evolution rules. Core identifiers, ownership, membership and required relationships remain explicit. Prefer typed columns for required invariant/query fields; JSON extensions have version, size/type limits, validation and migration strategy. Never accept arbitrary client-defined SQL, field names or unvalidated relationship targets.

For each relationship record cardinality, owning module, source/target identities, uniqueness, nullability, referential action, lifecycle and permission checks. Same-store references use foreign keys when appropriate; cross-context IDs use stable contracts and explicit consistency/reconciliation. Many-to-many Membership has its own lifecycle, unique (group, principal) where business semantics require it, and role/state authorization. Decide cascade/restrict/archive explicitly; avoid deleting unrelated data. Query lists must enforce resource scope before filtering/pagination.

Verify duplicate links, missing/archived targets, cross-tenant access, race conditions, deletion policy and extension schema evolution. Use [schema standard](../database/schema-standard.md) and [entity template](../../templates/entity-design.md).
