# Go development standard

Proposed Standard V0.1 · Applies when Go is selected. Version, framework, ORM and migration tool remain open.

## Organization and APIs
Use a go.mod module with canonical import path, committed `go.sum` when dependency checksums are generated, explicit Go version and reviewed dependency updates. Idiomatic packages short lower-case names, cohesive responsibility, exported identifiers documented; internal/ protects private implementation. cmd/ for actual executables when needed, domain/application/adapters according to complexity. Keep interfaces small and consumer-defined, accept interfaces where substitution needed, return concrete types when useful. Compose via constructors at root; avoid global service locators, unnecessary abstraction and reflection.

## Errors, context, concurrency
Return explicit errors; wrap meaningful causes with fmt.Errorf and %w; use errors.Is/As for stable classification. Avoid panic for ordinary failures. Context first parameter for request-scoped I/O, propagate through DB/HTTP and derived timeouts; always cancel derived contexts. Avoid storing request contexts in long-lived structs. Own goroutine lifecycle, cancellation, completion, bounded concurrency and channel closing by sender/owner; protect shared state with appropriate sync or ownership. Use defer for cleanup, check rows.Err/Close and transaction commit errors. Config validated at startup, secrets injected, structured logs with safe fields. Avoid swallowing errors or logging the same cause at each layer.

Illustrative, unexecuted:
```go
func (s *Service) Get(ctx context.Context, principal Principal, id string) (Profile, error) {
    ctx, cancel := context.WithTimeout(ctx, s.timeout)
    defer cancel()
    p, err := s.repo.GetAuthorized(ctx, principal, id)
    if err != nil {
        return Profile{}, fmt.Errorf("get profile: %w", err)
    }
    return p, nil
}
```
Service/repository/Profile/Principal are illustrative types; GetAuthorized enforces the caller's resource scope in the owning service/query. Use context-aware database/sql or approved adapter, parameterized queries, transaction-scoped repository and rollback on error; map driver errors to domain contract. Validate DTOs and translate errors at API boundary.

## Verification
Use table-driven tests, subtests, deterministic fixtures, test doubles at ports; real MySQL for engine behavior. Candidate commands after approved tooling: gofmt (changed files), go test ./..., go vet ./..., go test -race ./... on supported runner; select staticcheck or other lint only after review. Run applicable cancellation/race/cleanup and contract/DB tests under the [testing standard](../engineering/testing-standard.md); verify `go.mod`, the generated `go.sum` when applicable, and the pinned toolchain. No command has been executed for this illustrative example. See [common](common-standard.md) and [references](../references.md).

## Review profile

Apply the relevant checks to author self-review and external review of Go changes. Use the adopted language version, toolchain, platform and build constraints; distinguish mandatory project criteria from idiomatic recommendations. Review business behavior, authorization, database and architecture against their owning standards, not a second Go-specific domain specification.

| ID | Review focus and expected verification | Reference |
| --- | --- | --- |
| GR-01 | Cohesive package responsibilities, import direction, public/internal boundaries, canonical module and package paths; avoid unnecessary packages and cycles. | [Modules](https://go.dev/ref/mod), [review comments](https://go.dev/wiki/CodeReviewComments) |
| GR-02 | Small consumer-owned interfaces where useful, clear ownership and composition; justify abstractions by actual use or replaceability rather than mechanical patterns. | [Interfaces](https://go.dev/wiki/CodeReviewComments#interfaces) |
| GR-03 | Check error results, preserve causes/classification when required, avoid accidental shadowing or swallowing, and reserve panic for appropriate exceptional invariants. | [Errors](https://pkg.go.dev/errors), [Effective Go](https://go.dev/doc/effective_go#errors) |
| GR-04 | Propagate context through request I/O; own timeouts and derived cancellation, call cancellation functions at the appropriate lifetime boundary. | [context](https://pkg.go.dev/context) |
| GR-05 | Every goroutine has a justified owner, termination/cancellation path, completion and error handling; bound work and avoid leaked senders/receivers. | [Goroutine lifetimes](https://go.dev/wiki/CodeReviewComments#goroutine-lifetimes) |
| GR-06 | Inspect shared mutation, synchronization, channel ownership/closing, lock scope, deadlocks and races. Verify relevant concurrency scenarios, not only a race-detector pass. | [Memory model](https://go.dev/ref/mem), [race detector](https://go.dev/doc/articles/race_detector) |
| GR-07 | Check typed nil interfaces, zero values, aliasing of pointers/slices/maps, bounds, conversions and loop-variable capture in the selected language version. | [Language specification](https://go.dev/ref/spec) |
| GR-08 | Close owned files, response bodies, rows and other resources on all relevant paths; use defer at a suitable lifetime boundary and handle material cleanup errors. | [Effective Go](https://go.dev/doc/effective_go), applicable standard library contracts |
| GR-09 | Use context-aware parameterized SQL or approved adapter, transaction-scoped operations, rollback and commit error handling; do not accidentally bypass a transaction through the root DB; verify actual selected engine behavior and authorization. | [Transactions](https://go.dev/doc/database/execute-transactions), [database/sql](https://pkg.go.dev/database/sql), adopted database standards |
| GR-10 | Validate trust boundaries, resource authorization, sensitive logging, unsafe inputs and dependency provenance/vulnerability exposure. | [Go security](https://go.dev/security/), adopted security standards |
| GR-11 | Check meaningful assertions, negative/boundary cases, fixture isolation, regression, cancellation, cleanup and real dependency coverage as applicable. | [testing](https://pkg.go.dev/testing), [fuzzing](https://go.dev/doc/security/fuzz/), adopted testing standard |
| GR-12 | Verify module/version/toolchain and build-tag/platform compatibility, reviewed dependency checksums, reproducible generated assets and affected consumers. | [Modules](https://go.dev/ref/mod), language specification |

### Verification selection

Use the approved project commands and record exact environment, affected module/package scope and results. Typical baseline: check gofmt on changed Go files; build, test and vet affected packages/modules (for example go build ./..., go test ./..., go vet ./... from the relevant module). Include supported race tests for affected concurrent behavior, applicable vulnerability checks (e.g. [govulncheck](https://go.dev/doc/security/vuln/)), fuzzing for risky input/state boundaries, and real-engine checks where required. Race detection covers executed paths only and does not establish absence of deadlocks or other concurrency defects. A scan is not proof of security. Staticcheck or golangci-lint may supplement the approved toolchain; no additional linter, Go version, framework or ORM is selected by this profile. If a required check cannot run, record NOT TESTED and the blocker rather than treating it as N/A.

References are language semantics, community guidance and verification mechanisms, not a universal set of mandatory design choices. Apply the actual supported language version (for example, [loop semantics changed in Go 1.22](https://go.dev/blog/loopvar-preview)). The rule IDs, scope/evidence expectations and adopted gates are project adaptations.
