# Module standard

Proposed Standard V0.1 · Applies to embedded packages, independently deployable services and libraries.

Specify module ID, bounded context, users, owned data, public operations, invariants, dependencies/versions, auth model, error contract, configuration, lifecycle, observability, upgrade policy and tests in [module design](../../templates/module-design.md). Keep one reusable domain core across delivery forms; adapters map transport and deployment differences. Public API is a documented entry point; internal implementation is private. Dependency cycles and cross-module direct writes are prohibited. Prefer explicit injection at composition root and independent initialization. Establish defaults and health checks for runtime services, close resources on shutdown and document optional dependencies.

Example: Membership owns joining/leaving and membership rules, exposes a versioned Join command and membership queries; other modules reference stable IDs and call that contract. An application may implement a different policy with its own core rather than bypassing the contract. Verify standalone use, compatibility, dependency/failure handling and permission-denied paths.
