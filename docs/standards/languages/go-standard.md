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
Use table-driven tests, subtests, deterministic fixtures, test doubles at ports; real MySQL for engine behavior. Candidate commands after approved tooling: gofmt (changed files), go test ./..., go vet ./..., go test -race ./... on supported runner; select staticcheck or other lint only after review. Run cancellation/race/cleanup tests and contract/DB tests; verify `go.mod`, the generated `go.sum` when applicable, and the pinned toolchain. No command has been executed for this illustrative example. See [common](common-standard.md) and [references](../references.md).

## Review profile

Apply to self-review and external review when Go is selected. Inspect errors and typed nil, interface ownership, zero values, pointer/slice/map aliasing, unsafe shared mutation, goroutine ownership, bounded concurrency, context propagation, timeout/cancellation, channel close ownership, deadlocks and cleanup. Verify transaction rollback/commit errors, rows.Err, authorization and actual database behavior against applicable contracts. Check dependency provenance, module/toolchain versions, generated artifacts and reproducibility. Use gofmt, go test, go vet, supported race tests and approved vulnerability/static checks (e.g. govulncheck) where applicable; race detection covers executed paths, not all interleavings. Record exact commands and limitations; do not mandate an unapproved tool. See [Go review comments](https://go.dev/wiki/CodeReviewComments) and [race detector](https://go.dev/doc/articles/race_detector).
