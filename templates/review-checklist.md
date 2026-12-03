# Review checklist

Exact revision/PR, spec/test baseline and reviewer (independence/scope):
For each applicable criterion record evidence, pass/fail/not tested, severity, file/line, reproduction, disposition and approval.

- [ ] Requirement fidelity, approved scope and reuse.
- [ ] Domain ownership, module dependencies, commands/invariants and compatibility.
- [ ] Identity, resource authorization, tenant/delegation, secrets/redaction.
- [ ] CRUD/API errors, version/idempotency, transaction/concurrency and migrations.
- [ ] Language conventions, maintainability, cleanup/cancellation.
- [ ] Protected test baseline unchanged or authorized change; negative/real engine tests; required regression and CI.
- [ ] AI-assisted findings adjudicated; on-demand review scope/evidence where applicable.
- [ ] Exact commands, outputs, skipped/failures and limitations; no unsupported claims.
- [ ] Public rights, data and release checks.

Decision: accept / request changes / not tested / blocked; residual risks and approved exceptions:
Independent reproduction and authorization record:
See [review](../docs/development-kit/review-standard.md) and [conformance](../docs/development-kit/conformance-standard.md).
