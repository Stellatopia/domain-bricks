# Testing standard

Proposed Standard V0.1 · SDD/TDD, risk-based coverage.

Requirements → specification → test design → test implementation → product implementation → regression → CI → AI review → independent acceptance. Map requirement IDs to behavior/scenario, test ID, fixture/version, oracle, expected result, test layer and evidence. Agree test baseline before implementation; capture Red against unchanged code where meaningful, Green after implementation, regression after refactor. For characterization or impractical Red, record approved equivalent evidence. Tests MUST detect meaningful failures.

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

Synthetic deterministic fixtures, explicit cleanup, isolated stores, clock/seed control and pinned dependencies. Mocks may exercise pure logic but cannot establish real-engine semantics. Record commands, versions, baseline commit, exact counts including skipped/failed/not run, raw sanitized output, resource measurements and limitations. Coverage measures gaps, not correctness. No deletion of failing cases, relaxed assertions, widened tolerance, weakened permissions, changed ground truth, skip/xfail or disabled gates to obtain pass. Legitimate requirement/test changes require authorized independent approval and versioned rationale before implementation; preserve old/new evidence. Required failures block acceptance. See [test design](../../templates/test-design.md) and [conformance](conformance-standard.md).
