# PR review report and finding templates

Use [engineering review](../engineering/review-standard.md). Adapt detail to scope and risk; retain exact revision, decision, mandatory criteria, evidence and limitations. Third-party native comments need not use this format.

## Engineering Review — [APPROVE | REQUEST_CHANGES | COMMENT]

- Requirement / Issue:
- Review scope and exclusions:
- Reviewed head / base (full SHA):
- Adopted standards, spec and protected test baseline:
- Reviewer role (accountable PR review / independent review or acceptance / supplemental review), independence and material contributions (if any):
- CP5 author readiness / accountable PR review status:
- Required independent pre-merge scope, status and exact-revision decision (or N/A with rationale):
- Applicable CP6 feature/module scope, contributing/integrated revisions and status (including pending milestone):
- Prior review / delta (if applicable):
- Applicable language / domain / AI risk profile references:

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

For small changes, use a concise summary with exact revision, scope, applicable mandatory checks/evidence, findings, limitations and decision. Do not reproduce a full checklist when a linked record supplies the same evidence. For larger or high-risk changes, expand the assessment and trace individual criteria.

### Findings

`issue (blocking): <concise problem>`

- ID / severity: F-01 / major
- Location: file:line or precise spec/contract reference
- Evidence: observed behavior, applicable criterion, reproduction where relevant
- Impact: concrete consequence
- Expected correction / verification: outcome and required checks
- Proposed solution: direction / inline suggested change / patch / authorized direct fix; reference, assumptions and verification status, or investigation needed if not yet known
- Responsible contributor / implemented commit and verification (when resolved):
- Disposition: open / fixed / rejected with evidence / authorized exception / deferred with rationale

Use `suggestion (non-blocking)`, `question`, `nitpick` or `praise` for other intents. Severity and blocking status are independent; mandatory criteria cannot be waived by labeling a defect minor.

For a precise localized correction, use a native GitHub `suggestion` block in an inline review comment where supported. The block is a proposal until applied and verified; link the resulting commit. For multi-file or uncertain issues, give the scoped patch or solution direction and hand off to the author. Direct fixes require authorized branch access. A material implementation contributor cannot be the sole independent acceptance reviewer of that change.

### Limitations and follow-ups

Unverified scope, required missing evidence, accepted nonblocking findings and any explicitly authorized exceptions.

### Decision

APPROVE / REQUEST_CHANGES / COMMENT — state reason and next required action. Approval concerns only this exact reviewed scope/revision; non-independent approval cannot satisfy independent gates or CP6. Apply the [checkpoint applicability rules](../engineering/review-standard.md#checkpoint-applicability); record each decision separately and retain existing gates until authorized adoption. Merge/release authority remains separate.

## Re-review

Record previous and new base/head, resolved/reopened finding IDs, remediation contributor and resulting commit, delta impact on prior conclusions, actual renewed verification, reviewer independence, new findings and new decision. A prior approval is historical, not approval of a changed head.

Style inspiration: [Conventional Comments](https://conventionalcomments.org/). This template is a local adaptation; the severity and gate semantics are defined by the engineering review standard.
