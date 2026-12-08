# Spec–code–test consistency review

Apply relevant checks to the exact PR revision or, for CP6, the exact integrated feature/module revision and contributing PR revisions. Identify checkpoint, reviewer role and adopted baseline. Record PASS, FAIL, NOT TESTED or N/A with evidence or rationale for each applicable check. A mandatory check must pass before acceptance.

## CP1 — Specification review before implementation

Review the exact proposed specification revision against the approved requirements and applicable architecture and contracts. Apply these checks to the affected scope as part of the existing CP1 review; no implementation or test execution evidence is required for this checkpoint.

- [ ] Correctness: specified behavior accurately reflects the approved requirements and intended outcomes.
- [ ] Completeness: necessary behavior, constraints and applicable exceptional outcomes within the approved scope are specified.
- [ ] Consistency: the specification agrees with the applicable Living Architecture, existing specifications and authoritative contracts.
- [ ] Testability: required behavior has observable, objectively verifiable acceptance criteria.
- [ ] Traceability: specified behavior can be traced to its requirement or approved design; stable behavior or scenario references support subsequent CP2 test design.

Record the CP1 disposition and reviewed revision in the existing Issue or PR. Resolve blocking findings before implementation; do not treat later checkpoint evidence as a CP1 prerequisite.

## Spec–code–test consistency and delivery review

- [ ] The linked Issue defines the approved scope and acceptance criteria.
- [ ] The relevant Living Architecture and living specs were inspected; changes or explicit unchanged-architecture/spec rationale are traceable.
- [ ] Where applicable, the architecture/spec deltas and protected test baseline were approved before product implementation, with traceable approval evidence.
- [ ] Behavior, contracts, ownership, invariants and key logic agree across the architecture, spec and implementation; architecture changes record rationale, trade-offs and affected consumers.
- [ ] Tests trace the affected behavior, including applicable error, security and boundary cases; reuse, test scope and effective coverage satisfy the [testing standard](../engineering/testing-standard.md).
- [ ] Test baseline changes have independent approval; applicable Red/Green, real dependency, regression and CI evidence is present.
- [ ] User-facing and technical documentation, interface references and visual assets remain accurate and linked.
- [ ] Actual results, skipped/not-run checks and limitations are identified; unresolved required failures block acceptance.
- [ ] Author self-review and applicable AI review findings have recorded dispositions.
- [ ] CP5 author: record readiness for applicable review, exact revision, evidence and findings; no approval or acceptance implied.
- [ ] CP5 accountable PR reviewer: record exact-revision decision, role, independence and evidence under adopted project policy; non-independent approval cannot satisfy independent gates.
- [ ] Required independent pre-merge review: an authorized independent reviewer records the decision, evidence and exact revision before merge whenever the adopted baseline requires it.
- [ ] Applicable CP6 feature/module acceptance: an authorized independent reviewer records the decision, complete scope, exact contributing/integrated revisions and evidence. A batch of PRs may be reviewed together; routine PR approval does not satisfy CP6.

Identify pending future milestone gates separately from N/A; do not waive or defer a required pre-merge gate. Existing approved gates remain in force until authorized adoption of any replacement. See [engineering review](../engineering/review-standard.md#checkpoint-applicability).

See [SDD standard](../engineering/spec-driven-development.md).
