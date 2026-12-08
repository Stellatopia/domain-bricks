# Testing standard

Proposed Standard V0.1 · SDD/TDD, risk-based coverage.

Follow the [SDD workflow](spec-driven-development.md), including approval of the spec and protected test baseline before product implementation. Map requirement IDs to behavior/scenario, test ID, fixture/version, oracle, expected result, test layer and evidence. Agree test baseline before implementation; capture Red against unchanged code where meaningful, Green after implementation, regression after refactor. For characterization or impractical Red, record approved equivalent evidence. Tests MUST detect meaningful failures.

| Layer | Verification |
| --- | --- |
| Unit | Rules, values, invariants, error/edge cases |
| Component | Module with controlled adapters, lifecycle and failures |
| Contract | Schema, version, authorization, errors, compatibility |
| Integration | Actual DB/provider dependencies; transactions, locks, query, migration |
| E2E | Representative full user scenario and failure handling |
| Security | Negative authorization, delegation, injection, redaction |
| Concurrency/migration | Controlled interleavings, stale versions, fresh/upgrade/partial failure |
| Regression | Approved baseline plus discovered defects |

Synthetic deterministic fixtures, explicit cleanup, isolated stores, clock/seed control and pinned dependencies. Mocks may exercise pure logic but cannot establish real-engine semantics. Record commands, versions, baseline commit, exact counts including skipped/failed/not run, raw sanitized output, resource measurements and limitations. Coverage measures gaps, not correctness. No deletion of failing cases, relaxed assertions, widened tolerance, weakened permissions, changed ground truth, skip/xfail or disabled gates to obtain pass. Legitimate requirement/test changes require authorized independent approval and versioned rationale before implementation; preserve old/new evidence. Required failures block acceptance. See [test design](../templates/test-design.md) and [conformance](conformance-standard.md).

## Specification verification and validation

Use the existing [CP1 specification review](../templates/spec-review-checklist.md#cp1--specification-review-before-implementation) to confirm specification quality and alignment with approved requirements before deriving the CP2 test baseline. Specification review is not an additional test execution or approval stage.

## Applicability and test design

Choose required tests from the behavior and risks of the delivered slice, not from a universal test count. Unit tests cover pure logic and boundary values; component tests cover composition, lifecycle and controlled failures. A public or independently consumed contract requires applicable schema and compatibility checks, including provider/consumer behavior and denied inputs. Validate complete machine-readable contracts and representative examples when provided. Schema validation alone does not certify runtime behavior. Use real-dependency integration when correctness depends on database constraints, transactions, migrations, provider behavior or protocol semantics. Use controlled interleavings for applicable concurrency invariants. E2E tests cover delivered end-user flows; a library or headless feature need not introduce a UI or browser. Record justified N/A and required gates in the existing test design.

## Real dependencies and isolation

Pin the supported dependency and tool versions; confirm actual engine/provider identity and environment settings. Use disposable, explicitly authorized stores, synthetic fixtures and scoped test credentials. Make setup, isolation and cleanup reproducible; bound time, retries and resource use. Missing required dependencies produce a reported failure or NOT TESTED, never silent substitution or a passing mock. Verify durable state and negative outcomes where relevant. Do not exercise production data or destructive operations outside the authorized test scope.

## UI verification

When delivering a browser UI, use Playwright for representative user-visible success and applicable failure, loading, authorization and accessibility scenarios. Select stable user-facing locators and observable assertions; avoid arbitrary sleeps and reliance on internal DOM implementation details. Pin supported Playwright/browser versions and record actual browser, environment, command and sanitized diagnostics on failure. Screenshots or traces support the result but cannot replace assertions. Use the approved UI scope and applicable UI specification. Browser verification is N/A for non-UI delivery.

## Evidence and acceptance

For each required test gate, record the exact specification, protected test and implementation revisions, command, dependency/tool versions, fixture identity, actual exit status and result counts (passed, failed, skipped and not run), and link sanitized raw output where available. Report PASS only when the relevant assertions ran and passed; FAIL for an observed failure; NOT TESTED for missing execution/evidence; N/A for a genuinely inapplicable check with rationale. Skipped required checks do not pass. Record limitations, failure diagnostics, regression scope and applicable CI. Use existing Issue/PR evidence and author self-review; applicable independent acceptance remains separate. Do not impose a new runner, evidence service or mandatory coverage threshold. Executable quality checks and CI templates are separate deliverables.
