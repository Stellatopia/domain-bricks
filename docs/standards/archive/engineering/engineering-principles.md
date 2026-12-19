# Engineering principles

Proposed Standard V0.1 · Applies to Human and Agent contributors.

1. Demand-led reuse: inspect existing modules, libraries and mature components first; record reuse/adapt/extend/build rationale and compatibility/licensing.
2. Domain authority: establish owner, invariants, lifecycle and stable contract before persistence or transport. Independent cores support optional integration.
3. Progressive complexity: simple application service and repository are sufficient for basic CRUD; isolate rich behavior when invariants justify aggregates.
4. SDD/TDD: approve behavioral specification and protected test baseline before implementation. Preserve failures and independent acceptance.
5. Secure, reproducible execution: explicit permissions, versioned dependencies, deterministic fixtures, isolated test data, scoped transactions and resource budgets.
6. Evidence and evolution: record exact revisions, regressions, errors and limitations. Version breaking changes and migration plans; keep rollback/forward recovery.
7. Public disclosure: generalize technical requirements and protect private data/credentials in all public assets.
8. Context-independent engineering assets: express durable technical meaning independently of transient collaboration context; preserve rationale, provenance and evidence. Apply [CEA-01–04](documentation-standard.md#context-independent-engineering-assets).

Review: every substantive spec identifies ownership, alternative reuse, risk, tests and evidence; exceptions require reviewer approval. Example: use a vetted identity provider adapter, then implement business authorization within the owning module rather than rebuilding credential security.
