# Testing standard

Proposed Standard V0.1 · SDD/TDD, risk-based coverage.

## Specification verification and validation

Use the existing [CP1 specification review](../templates/spec-review-checklist.md#cp1--specification-review-before-implementation) to confirm specification quality and alignment with approved requirements before deriving the CP2 test baseline. Specification review is not an additional test execution or approval stage.

## Test selection and reuse

Derive required verification from the approved specification, including observable behavior, applicable constraints, normal, boundary and negative cases, invariants and acceptance criteria. Inspect existing tests and their assertions, fixtures and dependency fidelity. Reuse effective tests; add or change tests for uncovered behavior or material gains in reliability, execution cost, failure diagnosis or maintainability. Choose the simplest effective test scope for the actual behavior and risk. Executing a code path without a meaningful assertion does not establish coverage.

Assess behavior coverage across the applicable suite, not just unit tests. Coverage measures gaps, not correctness; no universal code coverage threshold, test count or per-method/architectural-layer test quota applies. Equivalent verification need not be duplicated. These are preferences, not exclusive or universally mandatory classifications:

| Behavior | Preferred verification |
| --- | --- |
| Reusable functions, algorithms and independent non-trivial logic | Unit |
| Independently usable components | Unit or component, according to scope |
| Simple business rules, CRUD and orchestration | Component or integration |
| Complex business rules, calculations and state logic | Unit where independent verification adds value |
| API handlers, routing and orchestration | API-based component or integration |
| Repository/database operations | Targeted database integration or API integration |
| Engine-specific constraints, transactions and migrations | Actual supported engine verification |
| Complete business flows | Integration or E2E, according to scope |
| Trivial accessors and forwarding methods | Existing higher-level verification where sufficient |

Use boundary value analysis, equivalence partitioning, decision tables or state-transition tests when useful. Prefer observable behavior over private implementation details; use meaningful, deterministic, readable assertions. Do not create tests for hypothetical future reuse. When actual reuse, new contracts or risks arise, assess existing coverage and add only the verification needed.

Unit/component/integration/system describe scope; API testing describes an interface; contract, security, concurrency and migration describe verification concerns, and regression describes a purpose. Apply the relevant existing [conformance](conformance-standard.md), interface, security and database standards. Verify required real dependency semantics and delivered user flows where applicable. Retain applicable contract schema, version, authorization, error and compatibility checks; negative authorization, delegation, injection and redaction checks; controlled interleavings and stale-version checks; and fresh, upgrade and partial-failure migration checks. A headless feature need not introduce a UI or browser. Detailed specialist testing guidance, including browser tooling, is separate from this general standard; required correctness and safety checks remain in force.

## Test-first development

Follow the [SDD workflow](spec-driven-development.md) for approval of the specification, test criteria and protected baseline before product implementation. Map requirements to scenarios, tests, fixture/version, oracle, expected result, test scope and evidence using the [test design](../templates/test-design.md). Design verification for the approved scope upfront; executable tests and product implementation may proceed in behavioral increments within that baseline. Before implementing each increment, reuse, write or extend its applicable tests and execute them first. Record the relevant test revision and apply existing independent approval requirements to protected baseline changes before implementing the affected behavior.

- Red: establish a meaningful failure against unchanged behavior where applicable; distinguish missing functionality from unrelated environment or test defects. For characterization or impractical Red, record approved equivalent evidence. If an existing test already adequately verifies the behavior and passes, confirm its relevance and whether a product change is necessary; do not manufacture a failure.
- Green: implement the approved behavior with a simple, maintainable design, then execute the tests.
- Refactor: improve the implementation and test structure where justified, preserving specified behavior and effective coverage; execute affected regression tests.

Tests MUST detect meaningful failures. Test-first development need not start with unit tests: component or API integration tests can drive the corresponding increment when they provide effective verification. No separate failing Git commit per iteration is required. Do not infer the expected result from the implementation to make a test pass. Follow the SDD implementation-quality requirements; passing tests alone does not establish acceptance.

## Test integrity and maintenance

Tests are living engineering assets. Add, extend, replace, delete, consolidate or refactor tests when justified by approved requirements, defects or maintainability. Preserve effective verification of unchanged behavior, including compatibility requirements. Prefer clear parameterized cases and shared fixtures where they reduce duplication without obscuring expectations or failure diagnosis. Preserve meaningful assertions and applicable coverage; never delete or skip required verification merely to obtain a passing result.

- Changed requirements: approve the affected specification delta before changing protected expectations or implementing revised behavior. Update or replace superseded tests; retain tests for still-applicable requirements.
- Unchanged requirements: keep intended behavior and effective verification; correct a defective test against the existing approved specification without inventing a requirement change. A refactor must not change intended behavior.
- New behavior: extend existing data/scenarios or add distinct tests as appropriate; reassess negative cases when an input becomes valid. Do not mechanically copy every existing test for each new variant.

No deletion of failing cases, relaxed assertions, widened tolerance, weakened permissions, changed ground truth, skip/xfail or disabled gates to obtain pass. Legitimate requirement/test changes require authorized independent approval and versioned rationale before implementation; preserve old/new evidence. Apply the existing SDD approval rules to oracle, fixture or test-criterion changes. Purely structural test maintenance that preserves protected semantics and effective coverage may proceed within authorized scope; inspect the diff and repeat applicable checks. This distinction does not waive any applicable protected baseline approval. Required failures block acceptance.

## Real dependencies and isolation

Use deterministic synthetic fixtures, explicit cleanup, isolated stores, clock/seed control and pinned dependencies/toolchain as applicable. Prefer simple real implementations where practical; use test doubles for isolated logic. Mocks or substitute engines (for example SQLite in place of MySQL) cannot establish the actual supported engine's behavior. Verify the real dependency where its constraints, transactions, migrations, provider behavior or protocol semantics determine correctness. Confirm actual dependency identity and relevant environment settings, use authorized disposable stores and scoped credentials, and make setup, isolation and cleanup reproducible. Bound time, retries and resource use as applicable. Missing required dependencies produce FAIL or NOT TESTED as appropriate, never silent substitution or a passing mock. Verify durable state and negative outcomes where relevant; do not exercise production data or unauthorized destructive operations.

## Regression

Select regression tests from the changed behavior, affected dependencies and contracts, and material risks. Reuse effective existing tests; run the entire suite when inexpensive, otherwise select a justified affected scope. Reproduce defects and retain effective regression coverage where practical; reuse an existing adequate test rather than add an equivalent duplicate. Execute applicable regression after implementation and test maintenance. Preserve failure evidence.

## Evidence and acceptance

The author (human or coding agent) designs, maintains and executes applicable tests, records evidence and completes self-review. CI executes approved deterministic checks and reports actual results; it does not make acceptance decisions. Reviewers assess test relevance, sufficiency, reuse, assertions, baseline integrity and implementation quality under the [engineering review](review-standard.md). Independent acceptance evaluates applicable criteria and risks, reuses valid evidence and independently reproduces required checks or adds verification as needed; it need not mechanically repeat every developer test. Preserve applicable CP5/CP6 roles and gates.

Record the exact specification, protected test and implementation revisions, test basis, command/method, relevant environment and tool/dependency versions, fixture identity, actual exit status, counts (passed, failed, skipped and not run), raw sanitized output, applicable resource measurements, regression scope and limitations. Use existing Issue/PR evidence; link existing execution output rather than duplicate it. PASS means the relevant assertions ran and passed; FAIL means an observed failure; NOT TESTED means required execution or evidence is missing; N/A means genuinely inapplicable with rationale. Unexecuted or failed required checks block acceptance. Use [test design](../templates/test-design.md) and applicable CI and [conformance](conformance-standard.md) requirements. No new runner, evidence service or CI infrastructure is implied.

## References

The following inform test design and maintenance; the adopted internal standard defines mandatory requirements. ISO/IEC/IEEE 29119 and 29148 public descriptions inform testing and requirements concepts; this standard does not claim formal ISO conformity.

- [ISTQB CTFL v4.0.1](https://istqb.org/certifications/certified-tester-foundation-level-ctfl-v4-0/): traceability, test-first approaches, design techniques, configuration management and impact-based regression.
- [Software Engineering at Google — Unit Testing](https://abseil.io/resources/swe-book/html/ch12.html): behavior-oriented, readable, maintainable tests.
- [Google Engineering Practices — Code Review](https://google.github.io/eng-practices/review/reviewer/looking-for.html): design and test quality.
- [Martin Fowler — Test-Driven Development](https://martinfowler.com/bliki/TestDrivenDevelopment.html) and [Workflows of Refactoring](https://martinfowler.com/articles/workflowsOfRefactoring/): incremental tests, implementation and preparatory refactoring.
- [Agile Alliance — TDD](https://agilealliance.org/glossary/tdd/) and [ATDD](https://agilealliance.org/glossary/atdd/): test-first development at appropriate scopes.
- [pytest — Parametrizing tests](https://docs.pytest.org/en/stable/how-to/parametrize.html): optional implementation technique.

Protected test baselines, independent approval, checkpoint evidence and acceptance gates are project engineering controls, not universal industry mandates.
