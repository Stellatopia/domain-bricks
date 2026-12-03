# Domain modeling standard

Proposed Standard V0.1.

An Entity has stable domain identity and lifecycle; a Value Object has semantic equality and validated immutable value; an Aggregate is a consistency boundary with an entry root, not a synonym for a row. Domain Command expresses intent (JoinGroup, ApproveRequest, PublishAgent); the model validates allowed states, authorization context and invariants before mutation. Application services coordinate repositories and transaction boundaries. Domain events represent committed facts, distinct from requests. Repository ports persist/retrieve aggregates with explicit version or conflict semantics. Validate domain constraints in code and persistence constraints where applicable.

Choose simple CRUD when each permitted update is local and invariants are straightforward. For membership limits, approval and transition policies, use named commands, validate current state inside the transaction, reject invalid transitions and record audit. Application owns specific rules and instance data; shared libraries provide reusable mechanisms. A database record or ORM class may represent persisted state but cannot alone define an aggregate. Specify alternate/negative paths before implementation. Verify invariants via unit tests and real-engine tests where concurrency matters. See [entity design](../../templates/entity-design.md).
