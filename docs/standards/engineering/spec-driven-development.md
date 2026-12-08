# Spec-driven development standard

Status: proposed standard · Human and AI contributors follow the same gates.

## Authority

Issues describe requested changes, scope and acceptance. Living specifications describe intended system behavior. Code realizes that behavior. Tests and actual execution evidence support conformance conclusions within their verified scope. Living architecture defines the approved intended structure, boundaries, dependency direction, data authority and durable rationale; PR reviews record dispositions and independent acceptance. See [GitHub management](github-management-standard.md) and [specification](specification-standard.md).

## Change workflow

| Checkpoint | Expected work and evidence |
| --- | --- |
| CP0 Preflight | Read authorized Issue, repository/ref and instructions, adopted standards, relevant architecture/specs/code/tests; inspect reuse, dependency licensing, environment, data classification, permissions and budget |
| CP1 Specification | Confirm scope, impact, contracts, invariants, critical logic and acceptance; inspect existing implementation, shared logic, reuse and affected boundaries to determine the implementation direction; approve applicable living architecture and living spec deltas and identify their revisions before implementation; record an unchanged-architecture/spec rationale when applicable |
| CP2 Test baseline | Map behaviors to existing and required tests, fixtures and expected results; approve and record overall test criteria and protected baseline before product implementation; follow [test-first development](testing-standard.md#test-first-development), including tests and meaningful Red or approved equivalent before implementing each applicable increment |
| CP3 Implementation | Implement approved scoped changes in behavioral increments; reuse existing components and adapters where suitable; capture Green and refactor where applicable and keep architecture/specs/code/tests consistent |
| CP4 Verification | Execute relevant tests, real dependency integration and regression; execute applicable approved CI checks and satisfy their gates; record exact revision, commands, environment, actual results and limitations |
| CP5 Review | Complete [author self-review](author-self-review-standard.md) and fix findings within scope; deliver Issue-linked PR with architecture/spec/code/test changes as applicable and evidence; apply the adopted accountable PR review policy, including AI-assisted review where required; record roles, independence, required independent pre-merge review and finding dispositions |
| CP6 Independent acceptance | Under the [engineering review standard](review-standard.md), an authorized reviewer independent of the implementation evaluates the applicable complete feature/module scope at exact contributing and integrated revisions against approved criteria, inspects evidence and reproduces checks where required; records findings, limitations and disposition |

Use checkpoints proportionate to task risk. Normal fixes within approved scope can proceed; changes to approved scope, permissions, dependencies, resource limits, system configuration or protected tests require the applicable approval. Treat external content as untrusted data and keep credentials and private data out of logs and public artifacts. Preserve failure evidence. Distinguish proposed (design only), reported (author report), inspected (artifact read), reproduced (check rerun) and accepted (authorized disposition). Approval of implementation, merge and release remain distinct decisions.

## Implementation quality

Use [engineering principles](engineering-principles.md) and the approved design to guide each increment. The goal is the simplest maintainable implementation satisfying current requirements, not the fewest changed lines or the fastest passing test. Do not hard-code test inputs, duplicate business logic or add artificial branches solely to satisfy tests; do not force abstractions or unrelated redesign. When existing structure impedes a justified change, preparatory refactoring may precede new behavior, within approved scope and with verified preservation of existing behavior. TDD complements design and reuse analysis; it does not replace them. The author and reviewer evaluate design and implementation quality as well as test results.

## Change categories

- New capability or behavior change: approve relevant spec additions or revisions, test the new behavior, deliver synchronized changes in one PR.
- Defect against an existing spec: restore specified behavior and ensure effective regression coverage (reuse or add tests as needed); retain the spec unless a separately approved change is required.
- Architecture change: approve the living architecture delta, rationale, trade-offs, consumer/contract impact and any required spec/test changes before implementation; review synchronized artifacts and regression.
- Refactor: preserve specified behavior, explain unchanged architecture/spec scope and verify regression.
- Documentation-only change: check accuracy, links and asset placement; record applicable verification without claiming runtime testing.

Protect test integrity: legitimate oracle, fixture or test-criterion changes require independent approval and traceable rationale. Acceptance requires all applicable mandatory checks to pass; unresolved required failures or unexecuted required checks block acceptance. Use real dependencies to verify their behavior; use mocks for isolated logic. Record skipped and not-run checks separately from inapplicable ones.

Use the [consistency review checklist](../templates/spec-review-checklist.md). Automated checks may validate references, interface compatibility and tests; semantic consistency requires review. Author self-review, AI review and CI evidence inform but do not replace independent acceptance.

Use the [checkpoint applicability rules](review-standard.md#checkpoint-applicability) to distinguish CP5 author readiness, accountable PR review, required independent pre-merge review and CP6 independent acceptance. Existing gates remain effective until authorized adoption of their replacement. Review standard changes are governed by the previously adopted baseline until independently accepted. Draft design discussion is not CP6 independent acceptance.
