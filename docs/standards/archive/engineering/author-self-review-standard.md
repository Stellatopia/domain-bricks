# Author self-review standard

Status: Proposed Standard · DB-F27 candidate; not effective until independently accepted and adopted. Applies equally to human authors and coding agents, regardless of model, provider, harness or environment.

## Purpose and boundary

Self-review is the author's deliberate verification of the actual deliverable against approved requirements, architecture, specifications and acceptance criteria. It is a separate activity within CP5 of the [SDD workflow](spec-driven-development.md), not a restatement of the implementation report and not independent acceptance. The author owns normal corrections within authorized scope; changes to approved behavior, protected test criteria, permissions, resources or architecture require the existing approval process.

## Required workflow

| ID | Required action | Evidence |
| --- | --- | --- |
| ASR-01 | Re-read the approved Issue, applicable standards, Living Architecture and Living Specification, and protected test baseline where applicable. Identify intended scope, acceptance criteria, exclusions and actual base/head revision. | Issue and baseline references; change scope |
| ASR-02 | Inspect the complete change set and relevant unchanged context, including generated files, dependency/configuration changes and unexpected working-tree artifacts. Map every affected acceptance criterion to implementation and verification. | Criterion-to-artifact/test mapping, omissions and scope deviations |
| ASR-03 | Verify design, authority, module boundaries, reuse, correctness, errors, invariants, lifecycle, security, compatibility and maintainability against applicable standards, including [SDD implementation quality](spec-driven-development.md#implementation-quality). Passing tests alone do not establish readiness. | Findings and corrected locations; rationale for applicable checks |
| ASR-04 | Compare tests against the approved protected baseline. Verify sufficient behavioral coverage, effective reuse, appropriate test scope, meaningful assertions and failure detection, negative cases, actual dependencies and regression as applicable under the [testing standard](testing-standard.md). Do not change the oracle, skip failures or weaken gates to obtain a pass. | Baseline comparison, actual Red/Green or approved equivalent, test results |
| ASR-05 | Execute required checks in the authorized environment. Record exact revision, commands, versions, fixture context, counts, failures, skips, and evidence references. | Actual output or sanitized evidence; explicit NOT TESTED and N/A |
| ASR-06 | Review dependencies, real API availability, rights, secrets, permissions and public disclosure. Load language, domain and AI-generated-code profiles as applicable. | Dependency/version evidence, checks and risk dispositions |
| ASR-07 | Analyze confirmed findings, identify their cause where practicable, select a feasible solution, implement authorized corrections, repeat affected checks and regression, and inspect the final diff. Preserve significant failure evidence. Escalate changes requiring approval with options, impacts and verification needs. | Findings, solution/fix and test evidence, remaining blockers |
| ASR-08 | Verify delivery completeness: spec, code, tests, contracts, docs, migration and build/configuration assets as applicable. Record the final revision, unresolved limitations and readiness disposition. | [Author self-review report](../templates/author-self-review-checklist.md) |

Authors MUST perform applicable checks before claiming readiness for applicable review. A mandatory failure, missing mandatory evidence or unresolved requirement ambiguity blocks readiness. Draft PRs MAY be used to discuss incomplete work, but MUST NOT be represented as ready. A nonapplicable check needs a reason; an unavailable required check is NOT TESTED, not N/A. If the author cannot execute a check, record the blocker and needed environment or authority; never fabricate results.

Under ASR-02/06/08, apply the [documentation standard](documentation-standard.md#writing) and [publication rules](github-management-standard.md#publication-and-evidence) to actual assets and delivery records. Preserve technical meaning, required attribution, AI-use disclosure and real evidence; avoid unnecessary collaboration context. Apply the adopted [CEA-01–04](documentation-standard.md#context-independent-engineering-assets) to these checks; record findings and corrections under ASR-07. Do not infer compliance from writing style or omit required evidence.

## Proportionate execution

Documentation/standard changes require source accuracy, internal consistency, normative clarity, references, disclosure and applicable examples. No unrelated runtime test is required. Implementation changes require the relevant [testing standard](testing-standard.md), [conformance standard](conformance-standard.md) and actual technical profiles. Refactors and defect fixes must demonstrate preserved specified behavior or restored conformance. Review policy changes must be evaluated against the previously adopted baseline, not their proposed replacement.

For AI-assisted work, use the [AI-generated code review profile](ai-generated-code-review-profile.md). Record the known model/provider/harness and toolchain versions where meaningful and safe; unknown metadata is explicitly unknown. Re-read primary artifacts rather than trusting prior agent summaries. The current implementing author or coding agent MUST perform self-review as part of the same development task, immediately after implementation and its applicable verification and before reporting readiness. This includes work performed directly in a conversational development session. A new agent, model, harness, session or separate user instruction is not required. Auxiliary tools MAY support the author's checks, but do not transfer author responsibility or substitute for independent acceptance or required execution.

Self-review MUST be solution-oriented: do not stop at reporting a verified defect when the author can safely correct it within the authorized scope. If correction is blocked, state the cause, proposed approach or investigation, required decision or resource, and remaining verification. Repeat applicable checks after implementing a correction; do not claim readiness while mandatory defects remain.

## Disposition

Use READY FOR APPLICABLE REVIEW, CHANGES REQUIRED or BLOCKED. The report may be concise for small changes but MUST identify scope, exact revision, applicable required checks, evidence, findings/disposition and limitations. For subsequent commits, review the delta, affected earlier conclusions and current evidence. Identify the next applicable review and required independent pre-merge/CP6 gates under the adopted baseline. READY FOR APPLICABLE REVIEW means author checks are complete, not accountable approval, independent review, CP6 acceptance or merge/release authorization. For a routine PR the next review may be accountable and non-independent only under adopted policy; for shared standards or other required independent scopes the independent gate remains mandatory. A future CP6 milestone remains pending until independently accepted. See [engineering review](review-standard.md).

## Rule provenance

The following sources inform the design; external guidance does not define the project's mandatory acceptance gates. The adopted internal standards remain authoritative. See [references](../references.md) for source details.

| Rule | Basis and adaptation |
| --- | --- |
| ASR-01 | [SDD](spec-driven-development.md) and [specification](specification-standard.md): project-specific approved baseline and acceptance scope. |
| ASR-02 | [GitHub author self-review](https://docs.github.com/en/pull-requests/concepts/helping-others-review-your-changes) and [Google review dimensions](https://google.github.io/eng-practices/review/reviewer/looking-for.html): inspect changes and behavior; explicit criterion traceability is a local extension. |
| ASR-03 | Google review dimensions, applied by the author before external review; technical criteria come from adopted architecture, language and security standards. |
| ASR-04 | [Testing standard](testing-standard.md) and Google review dimensions: test quality; protected test baseline, Red/Green and oracle-change controls are local SDD/TDD requirements. |
| ASR-05 | GitHub author self-review and the testing standard: run applicable checks; exact revision, commands, counts and evidence are local requirements. |
| ASR-06 | [AI-generated code profile](ai-generated-code-review-profile.md), adopted technical/security standards, and the USENIX Security 2025 package hallucination study: risk-based verification; not a claim of model-specific defect rates. |
| ASR-07 | GitHub author self-review and [AI-native development](ai-agent-development.md): detect issues, identify feasible solutions, implement corrections and repeat verification within authorized scope. The immediate self-correction loop is local policy. |
| ASR-08 | [Google CL descriptions](https://google.github.io/eng-practices/review/developer/cl-descriptions.html), [GitHub PR templates](https://docs.github.com/en/pull-requests/reference/managing-and-standardizing-pull-requests) and SDD: accurate delivery context; local readiness dispositions and independent acceptance separation. |

The same-author execution rule adapts [GitHub author self-review](https://docs.github.com/en/pull-requests/concepts/helping-others-review-your-changes) and [GitLab Code Review Guidelines](https://docs.gitlab.com/development/code_review/) to coding agents. Immediate execution within the development task and absence of a mandatory cross-model/session step are project design decisions. The external sources are practice guidance, not proof that any particular agent can perform every check.
