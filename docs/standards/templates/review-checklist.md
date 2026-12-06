# Review checklist

Exact revision/PR, spec/test baseline and reviewer (independence/scope):
For each applicable criterion record PASS/FAIL/NOT TESTED/N/A, evidence, severity, file/line, reproduction, disposition and approval. Apply the [spec consistency checklist](spec-review-checklist.md) for the shared SDD gates, including pre-implementation approvals.

- [ ] Requirement fidelity, approved scope and reuse.
- [ ] Domain ownership, module dependencies, commands/invariants and compatibility.
- [ ] Identity, resource authorization, tenant/delegation, secrets/redaction.
- [ ] CRUD/API errors, version/idempotency, transaction/concurrency and migrations.
- [ ] Language conventions, maintainability, cleanup/cancellation.
- [ ] Risk-specific negative and real-engine tests cover the affected domain behavior.
- [ ] On-demand review scope/evidence where applicable; apply the shared consistency checklist for regression, CI, review and evidence gates.
- [ ] Public rights, data and release checks.

Decision: accept / request changes / not tested / blocked; residual risks and approved exceptions:
Independent reproduction and authorization record:
See [review](../engineering/review-standard.md) and [conformance](../engineering/conformance-standard.md).

## Engineering review disposition

Apply ER-01–ER-10 in the [engineering review standard](../engineering/review-standard.md); preserve the adopted baseline, reviewer independence, exact base/head, required-check evidence and findings dispositions. Use the [PR review template](pr-review-template.md) for the accountable review. Author readiness uses the [author self-review checklist](author-self-review-checklist.md). Native tool findings may supplement this checklist; verify them before making a blocking decision. Provide practicable remediation or investigation steps, record implementation responsibility and resulting revision, repeat applicable checks and preserve independent acceptance after any material reviewer-authored fix.
