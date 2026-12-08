# Architecture standard

Proposed Standard V0.1 · For independent modules, packages and services.

## Living Architecture

Maintain the current approved architecture in the owning technical documentation, including boundaries, dependencies, data authority, contracts, major choices, rationale and trade-offs. Approve changes before dependent implementation; assess affected consumers, compatibility and verification. Update the living architecture, affected specifications, code and tests together or through explicitly ordered linked changes. Issues, PRs and Git retain decision context and history; separate ADRs are not required. See [documentation](../engineering/documentation-standard.md) and [SDD](../engineering/spec-driven-development.md).

A bounded context defines language, rules and data authority. Module boundaries reflect cohesive capabilities, not table names. Domain core owns entities/value objects, aggregates, commands and invariants. Application service orchestrates authorization, use-case boundaries, transaction and ports. Infrastructure adapters implement repositories, transport, identity, clock or external tools; dependencies point toward stable domain/application contracts. Composition root wires implementations; domain logic does not depend on HTTP, ORM or provider SDK. Simple CRUD may combine layers when behavior and authorization remain explicit and tests verify contracts.

A module MUST expose versioned public contracts; other modules use those contracts rather than internal packages or tables. Repository contracts model behavior and atomicity, not universal table access. Cross-module consistency is designed explicitly; use local transactions and approved asynchronous/idempotent contracts when required. Errors translate at boundaries without exposing internal details. Own data lifecycle and document failure/degraded modes.

Illustrative layout: domain (rules), application (use cases/ports), adapters (DB/API/identity), composition (wiring), tests. This is a logical default, not a mandatory directory tree or service split. Verify dependency direction with import analysis and contract tests; attempt cross-owner direct access and illegal transitions as negative cases. See [module](module-standard.md), [domain](domain-modeling-standard.md), [transactions](../database/transaction-standard.md).
