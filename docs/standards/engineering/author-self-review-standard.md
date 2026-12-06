# Author self-review standard

Status: Proposed Standard · DB-F27 candidate; not effective until independently accepted and adopted. Applies equally to human authors and coding agents, regardless of model, provider, harness or environment.

## Purpose and boundary

Self-review is the author's deliberate verification of the actual deliverable against approved requirements, architecture, specifications and acceptance criteria. It is a separate activity within CP5 of the [SDD workflow](spec-driven-development.md), not a restatement of the implementation report and not independent acceptance. The author owns normal corrections within authorized scope; changes to approved behavior, protected test criteria, permissions, resources or architecture require the existing approval process.

## Required workflow

| ID | Required action | Evidence |
| --- | --- | --- |
| ASR-01 | Re-read the approved Issue, applicable standards, specification and protected test baseline. Identify intended scope, acceptance criteria, exclusions and actual base/head revision. | Issue and baseline references; change scope |
| ASR-02 | Inspect the complete change set and relevant unchanged context, including generated files, dependency/configuration changes and unexpected working-tree artifacts. Map every affected acceptance criterion to implementation and verification. | Criterion-to-artifact/test mapping, omissions and scope deviations |
| ASR-03 | Verify design, authority, module boundaries, reuse, correctness, errors, invariants, lifecycle, security, compatibility and maintainability against applicable standards. | Findings and corrected locations; rationale for applicable checks |
| ASR-04 | Compare tests against the approved protected baseline. Verify meaningful failure detection, negative cases, actual dependencies and regression as applicable. Do not change the oracle, skip failures or weaken gates to obtain a pass. | Baseline comparison, actual Red/Green or approved equivalent, test results |
| ASR-05 | Execute required checks in the authorized environment. Record exact revision, commands, versions, fixture context, counts, failures, skips, and evidence references. | Actual output or sanitized evidence; explicit NOT TESTED and N/A |
| ASR-06 | Review dependencies, real API availability, rights, secrets, permissions and public disclosure. Load language, domain and AI-generated-code profiles as applicable. | Dependency/version evidence, checks and risk dispositions |
| ASR-07 | Fix verified defects within scope, repeat affected checks and regression, and inspect the final diff. Preserve significant failure evidence. Escalate changes requiring approval. | Fix/test evidence and remaining findings |
| ASR-08 | Verify delivery completeness: spec, code, tests, contracts, docs, migration and build/configuration assets as applicable. Record the final revision, unresolved limitations and readiness disposition. | [Author self-review report](../templates/author-self-review-checklist.md) |

Authors MUST perform applicable checks before claiming readiness for independent review. A mandatory failure, missing mandatory evidence or unresolved requirement ambiguity blocks readiness. Draft PRs MAY be used to discuss incomplete work, but MUST NOT be represented as ready. A nonapplicable check needs a reason; an unavailable required check is NOT TESTED, not N/A. If the author cannot execute a check, record the blocker and needed environment or authority; never fabricate results.

## Proportionate execution

Documentation/standard changes require source accuracy, internal consistency, normative clarity, references, disclosure and applicable examples. No unrelated runtime test is required. Implementation changes require the relevant [testing standard](testing-standard.md), [conformance standard](conformance-standard.md) and actual technical profiles. Refactors and defect fixes must demonstrate preserved specified behavior or restored conformance. Review policy changes must be evaluated against the previously adopted baseline, not their proposed replacement.

For AI-assisted work, use the [AI-generated code review profile](ai-generated-code-review-profile.md). Record the known model/provider/harness and toolchain versions where meaningful and safe; unknown metadata is explicitly unknown. Re-read primary artifacts rather than trusting prior agent summaries. A separate context pass or additional model MAY help, but cannot substitute for independent acceptance or required execution.

## Disposition

Use READY FOR INDEPENDENT REVIEW, CHANGES REQUIRED or BLOCKED. The report may be concise for small changes but MUST identify scope, exact revision, applicable required checks, evidence, findings/disposition and limitations. For subsequent commits, review the delta, affected earlier conclusions and current evidence. Author readiness never authorizes merge or release. See [engineering review](review-standard.md).
