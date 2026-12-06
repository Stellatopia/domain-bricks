# Module design

Use the relevant sections as part of the owning living specification or as a linked authoritative contract; avoid duplicating behavior definitions. Record execution-specific evidence in the associated Issue or PR.

Module ID/name/version, bounded context, delivery form (library/module, CLI/application, service; spec-only asset if applicable), owner:
Use cases and domain language; scope:
Owned state, lifecycle, aggregates and invariants:
Public commands/queries, port contracts, version/error semantics:
Internal/public boundaries and dependency diagram; reuse:
Cross-module integration and consistency/failure behavior:
Identity, authorization, configuration schema/defaults/precedence/secret references:
Persistence/migrations, transaction/concurrency and audit:
Required/optional dependencies, initialization order and resource ownership:
Startup/admission/shutdown, cancellation/deadline, limits, observability and applicable operations requirements:
Selected language/toolchain, dependency locks, reproducible build/test/run commands:
If containerized: supported engine/Compose provider versions, portable build/run assets, rootless mode, API compatibility necessity and scoped permissions, adoption verification evidence or approved exceptions:
Tests by requirement and negative cases; acceptance and evidence:
Open choices/approved exceptions:
See [module standard](../architecture/module-standard.md) and [service engineering](../engineering/service-engineering-standard.md).
