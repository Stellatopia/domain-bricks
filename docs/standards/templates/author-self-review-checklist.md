# Author self-review checklist and report

Use [author self-review](../engineering/author-self-review-standard.md) and the [spec consistency checklist](spec-review-checklist.md). Keep evidence in the Issue/PR or authorized versioned records. For each applicable mandatory criterion record PASS / FAIL / NOT TESTED / N/A and evidence or rationale.

- [ ] ASR-01 Approved scope, spec and protected test baseline; exact base/head.
- [ ] ASR-02 Full diff/context and every affected acceptance criterion checked.
- [ ] ASR-03 Applicable architecture, correctness, security, contracts, language and quality checks.
- [ ] ASR-04 Test baseline integrity and meaningful negative/regression coverage.
- [ ] ASR-05 Actual verification with reproducible evidence.
- [ ] ASR-06 Dependency/API provenance, disclosure and applicable AI profile.
- [ ] ASR-07 Findings analyzed; feasible authorized solutions implemented, or blockers and proposed next steps documented; relevant checks repeated.
- [ ] ASR-08 Complete delivery, final revision and honest readiness.
- [ ] Documentation/publication checks: independently understandable assets, technical meaning, attribution, evidence and disclosure; apply the adopted [CEA-01–04](../engineering/documentation-standard.md#context-independent-engineering-assets) and verify technical equivalence of editorial changes.

Use concise evidence for small changes and detailed criterion mapping for complex or high-risk changes. Reference existing run artifacts rather than duplicate logs.

## Author Self-review

Complete this report as part of the current author's development task before declaring readiness. No separate agent, model or session is required. The criteria and their source mapping are defined in the author self-review standard.

- Issue / requirement:
- Reviewed base and head:
- Approved spec / test baseline / standards:
- Scope delivered and exclusions:
- Environment and language/toolchain; known AI harness, model ID/version and provider (where applicable and authorized; unknown is valid):
- Applicable language ([Go GR-01–12](../languages/go-standard.md#review-profile), [Python PYR-01–12](../languages/python-standard.md#review-profile)), domain and AI risk checks ([AIR-01–10](../engineering/ai-generated-code-review-profile.md)); further settings only when useful and authorized:

| Criterion / check | Result | Evidence / rationale |
| --- | --- | --- |
| | | |

Findings, proposed/implemented solutions, fixes, verification and dispositions:
Required checks not run / limitations / follow-ups:
Readiness: READY FOR APPLICABLE REVIEW / CHANGES REQUIRED / BLOCKED.
Next applicable review, independent pre-merge gate (if required), and CP6 milestone/status under adopted baseline:

Author readiness is not accountable approval, independent review or CP6 acceptance. For a new head, record prior revision, delta and affected re-verification.
