# Review checklist

Exact revision/PR, spec/test baseline and reviewer (role, independence, scope and material contributions); identify applicable independent pre-merge and CP6 gates:
Record PASS/FAIL/NOT TESTED/N/A and evidence or rationale for applicable criteria. Record severity, location, reproduction and disposition for material findings, not for every passing check. Apply the [spec consistency checklist](spec-review-checklist.md) for the shared SDD gates, including pre-implementation approvals.

- [ ] Requirement fidelity, approved scope and reuse.
- [ ] Domain ownership, module dependencies, commands/invariants and compatibility.
- [ ] Identity, resource authorization, tenant/delegation, secrets/redaction.
- [ ] CRUD/API errors, version/idempotency, transaction/concurrency and migrations.
- [ ] Applicable [Go GR-01–12](../languages/go-standard.md#review-profile) or [Python PYR-01–12](../languages/python-standard.md#review-profile), maintainability and cleanup/cancellation.
- [ ] Applicable [AI risk profile AIR-01–10](../engineering/ai-generated-code-review-profile.md), when AI materially contributed.
- [ ] Risk-specific negative and real-engine tests cover the affected domain behavior.
- [ ] On-demand review scope/evidence where applicable; apply the shared consistency checklist for regression, CI, review and evidence gates.
- [ ] Public rights, data and release checks; independently understandable assets and preserved technical meaning, attribution and evidence under the [documentation](../engineering/documentation-standard.md#writing) and [publication](../engineering/github-management-standard.md#publication-and-evidence) rules, including adopted [CEA-01–04](../engineering/documentation-standard.md#context-independent-engineering-assets) and technical equivalence of editorial changes.

Review decision: APPROVE / REQUEST_CHANGES / COMMENT; required missing evidence, residual risks and authorized exceptions. NOT TESTED is a check result, not a review verdict.
Record CP5 accountable PR approval, required independent pre-merge decision and applicable CP6 acceptance separately, using the [checkpoint applicability rules](../engineering/review-standard.md#checkpoint-applicability). Identify future milestone gates as pending, not waived. Independent reproduction and authorization record (as required):
See [review](../engineering/review-standard.md) and [conformance](../engineering/conformance-standard.md).

## Engineering review disposition

Apply ER-01–ER-10 in the [engineering review standard](../engineering/review-standard.md); preserve the adopted baseline, reviewer independence, exact base/head, required-check evidence and findings dispositions. Use the [PR review template](pr-review-template.md) for the accountable review. Author readiness uses the [author self-review checklist](author-self-review-checklist.md). Native tool findings may supplement this checklist; verify them before making a blocking decision. Provide practicable remediation or investigation steps, record implementation responsibility and resulting revision, repeat applicable checks and preserve independent acceptance after any material reviewer-authored fix.
