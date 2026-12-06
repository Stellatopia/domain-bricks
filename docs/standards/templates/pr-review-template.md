# PR review report and finding templates

Use [engineering review](../engineering/review-standard.md). Adapt detail to scope and risk; retain exact revision, decision, mandatory criteria, evidence and limitations. Third-party native comments need not use this format.

## ChatGPT Independent Review / Engineering Review — [APPROVE | REQUEST_CHANGES | COMMENT]

- Requirement / Issue:
- Review scope and exclusions:
- Reviewed head / base (full SHA):
- Adopted standards, spec and protected test baseline:
- Reviewer role and independence:
- Prior review / delta (if applicable):

### Summary

Describe scope, key conclusions and blockers. Do not claim verification beyond actual evidence.

### Assessment and evidence

| Criterion / check | Result | Method / evidence |
| --- | --- | --- |
| Requirements and scope | | |
| Specification and contracts | | |
| Architecture and reuse | | |
| Correctness and lifecycle | | |
| Security and disclosure | | |
| Testing and evidence | | |
| Language and maintainability | | |
| Delivery and compatibility | | |

Use PASS / FAIL / NOT TESTED / N/A with rationale. Distinguish author-reported, independently inspected and reproduced results. Reference actual commands, runs or artifacts when applicable.

### Findings

`issue (blocking): <concise problem>`

- ID / severity: F-01 / major
- Location: file:line or precise spec/contract reference
- Evidence: observed behavior, applicable criterion, reproduction where relevant
- Impact: concrete consequence
- Expected correction / verification: outcome, not necessarily a prescribed implementation
- Disposition: open / fixed / rejected with evidence / authorized exception / deferred with rationale

Use `suggestion (non-blocking)`, `question`, `nitpick` or `praise` for other intents. Severity and blocking status are independent; mandatory criteria cannot be waived by labeling a defect minor.

### Limitations and follow-ups

Unverified scope, required missing evidence, accepted nonblocking findings and any explicitly authorized exceptions.

### Decision

APPROVE / REQUEST_CHANGES / COMMENT — state reason and next required action. Approval concerns only this exact reviewed scope/revision; merge/release authority remains separate.

## Re-review

Record previous and new base/head, resolved/reopened finding IDs, delta impact on prior conclusions, actual renewed verification, new findings and new decision. A prior approval is historical, not approval of a changed head.

Style inspiration: [Conventional Comments](https://conventionalcomments.org/). This template is a local adaptation; the severity and gate semantics are defined by the engineering review standard.
