# Service and language engineering standard

Proposed standard · DB-F29 · Design approved; adoption subject to independent review of the delivered revision.

## Scope and delivery

SVC-01. Select the smallest useful delivery form: a directly imported library/module, a CLI/application, or an independently deployable service. One domain core MAY support multiple entry points. Do not require an online service, a shared runtime, a service registry or a specific deployment platform for module reuse. Specifications, skills and templates are engineering assets rather than runnable delivery forms.

SVC-02. Apply the [architecture](../architecture/architecture-standard.md), [module](../architecture/module-standard.md) and [domain modeling](../architecture/domain-modeling-standard.md) standards. Keep public interfaces distinct from internals; domain/application contracts own behavior, ports and data authority. Transport and infrastructure adapters translate external representations. The composition root selects and wires concrete dependencies. Simple CRUD MAY combine layers where authorization, behavior and verification remain explicit. Language-native layouts are permitted; no mandatory framework or directory hierarchy.

## Configuration and dependencies

SVC-03. Define typed configuration, defaults, required fields, validation, precedence and secret references in the consuming specification. A service or CLI MUST reject invalid required configuration before accepting work; an embedded module MUST return initialization errors to its caller rather than terminate the host. Configuration and secret material are separate from versioned source, build artifacts and logs. Document any supported reload and its atomicity; absent an approved reload contract, restart to apply changes.

SVC-04. Declare required/optional dependencies, compatible versions, ownership, initialization order and failure/degraded behavior. Inject dependencies through explicit constructors or equivalent composition; no implicit global network/database access or hidden service discovery. A module MUST NOT close a caller-owned resource unless its contract explicitly transfers ownership. Avoid dependency cycles; use public contracts, not another module's private data or internals. Verify the chosen adapter against the same domain contract.

## Lifecycle and execution

SVC-05. For executable services, initialize configuration and required dependencies before admitting work; if initialization fails, release already acquired owned resources and fail startup. Make readiness reflect ability to serve the advertised capability. On shutdown, stop admitting work, drain or cancel outstanding operations within a documented deadline, release owned resources and report failure if cleanup cannot complete. Libraries expose only the initialization/cleanup required by resources they own; CLI exits with documented outcomes. Define repeated initialization/close behavior where applicable.

SVC-06. Propagate cancellation/deadlines through calls and I/O; bound retries, queues, concurrency, request size and resource cleanup according to use case. Do not leave detached work or unreleased resources. Distinguish cancelled requests, failed operations and unknown side effects. Use [error handling](../interfaces/error-handling-standard.md) and [transaction](../database/transaction-standard.md) rules; business success is not reported before required persistence commits. External effects and retries must honor the applicable idempotency and consistency contract.

SVC-07. Apply [security](../security/security-standard.md): authenticate at the appropriate trust boundary, authorize the resource/action in the owning use case, validate untrusted data, inject scoped credentials and redact sensitive output. Provide structured error/logging and telemetry integration points without coupling domain logic to a telemetry backend. Detailed health/heartbeat, operational signal conventions, backup/recovery and post-deployment verification belong to DB-F55; this standard requires lifecycle and observability boundaries only. No mandatory remote collector or monitoring platform.

## Language and build

SVC-08. Adopt the [common language](../languages/common-standard.md) standard and the selected [Go](../languages/go-standard.md) or [Python](../languages/python-standard.md) profile. The consumer selects supported toolchain, framework, database, ORM (if any), packaging and dependency policy based on approved use case and reuse evidence. Pin versions/locks as applicable, document reproducible build/test/run commands, and apply formatter, static checks, tests and dependency/license review. Use the [repository structure](repository-structure-standard.md) and [SDD](spec-driven-development.md) baseline. Do not force one language, framework, ORM, container or runtime across products.

## Container engineering

SVC-11. Containerization is optional when the delivery form does not require it. When containers are used, keep build and run assets portable: produce OCI-compatible images, follow applicable [OCI image](https://github.com/opencontainers/image-spec), [runtime](https://github.com/opencontainers/runtime-spec) and [distribution](https://github.com/opencontainers/distribution-spec) specifications, and use the [Compose Specification](https://compose-spec.github.io/compose-spec/spec.html) for multi-container definitions. A portable build recipe (Dockerfile or Containerfile) is not itself an OCI specification. Avoid unnecessary engine-specific extensions, socket paths, CLI assumptions and host-dependent behavior in product code, templates and tests. Isolate necessary engine-specific differences in configuration or documented adapters. Do not assume OCI or Compose compliance alone guarantees identical engine behavior.

Prefer rootless Podman for controlled development environments where adoption has been validated; Docker or another compatible engine may be selected according to actual environment constraints, including Docker on GitHub-hosted CI. Record exact engine, build tool and Compose provider versions and the supported execution matrix. Do not require Docker API compatibility unless a real tool needs it. When needed, use the least-privilege supported connection (prefer a scoped local rootless socket), restrict access to authorized processes, and avoid exposing the engine API to untrusted code, the network or unrelated containers. Treat access to the engine socket as authority to act with the engine user's permissions; rootless mode is not a complete security boundary. No routine privileged containers, unrestricted socket mounts or security-control disabling to obtain compatibility. Document and approve exceptions separately.

Before adopting or changing the default engine in an environment, record actual validation against the applicable workload and an existing supported baseline where available:

| Area | Required verification evidence |
| --- | --- |
| Build and run | Clean build, pinned inputs, image architecture/format, startup, shutdown and equivalent observable behavior on supported engines |
| Database | Actual engine-backed integration, persistence, volume permissions/UID mapping, migrations, restart and cleanup |
| Compose | Actual selected provider; networking, DNS, ports, volumes, health/dependency behavior and teardown |
| Coding agents | Authorized agent build/run/test execution, scoped workspace, cancellation and artifact handling |
| Test frameworks | Real-dependency integration and container-based test tooling; verify any necessary API compatibility rather than assuming it |
| Security | Rootless identity, file/secret isolation, socket access, required permissions and negative authorization cases |
| Resource use | Measured CPU, memory, disk and build/test duration under representative workload; compare against approved limits/baseline |

Record commands, versions, fixtures, results (including failures and not-tested cases), justified exceptions and evidence under the [testing](testing-standard.md) standard. The environment owner authorizes actual adoption after applicable verification; documentation approval alone is not evidence of engine compatibility. Detailed local development/build/runtime templates remain DB-F51/DB-F52; deployment, operations, CI and executable templates are separate deliverables. This standard neither provisions an engine nor enables API compatibility.

## Verification and acceptance

SVC-09. The consuming feature MUST trace applicable requirements to protected test criteria and record actual results following the [testing](testing-standard.md) and [conformance](conformance-standard.md) standards. Select tests by delivery form:

| Scenario | Expected evidence |
| --- | --- |
| Library/module import and initialization | Clean consumer build/import, required config validation, explicit dependency wiring, no mandatory listener, caller-owned resources remain usable |
| CLI/application | Valid/invalid configuration, documented exit outcomes, failure and cancellation cleanup |
| Service startup | Required dependency unavailable prevents admission; partial startup cleans up; readiness reflects advertised capability |
| Shutdown / resource limits | Bounded drain/cancel, owned resources released, failure reported, no detached work |
| Security / persistence | Negative authorization, actual dependency integration where semantics depend on it, failure does not report success |
| Reproducibility | Recorded toolchain, dependencies and build/test commands; compatibility checks for changed public contracts |

SVC-10. Use the [module design template](../templates/module-design.md) to record delivery form, data authority, dependency ownership, lifecycle, constraints and approved exceptions. A directly reusable module MUST be demonstrably consumable without a separate deployment of itself. For optional transports, verify equivalent domain outcomes and transport-specific failures independently. Spec-only review verifies requirements, references, consistency and applicability; runnable conformance is established by actual consumer execution, not by approving this document.

No runtime code, service template, executable quality gate, deployment or operations platform is delivered by this standard.
