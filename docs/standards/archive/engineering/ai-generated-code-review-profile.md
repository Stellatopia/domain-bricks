# AI-generated code review profile

Status: Proposed profile · DB-F27 candidate; effective only after independent acceptance and adoption.

## Applicability

Both [author self-review](author-self-review-standard.md) and [engineering review](review-standard.md) MUST apply relevant checks below when AI materially contributes to code, tests, specifications, configuration or evidence. Human-authored and AI-authored changes have identical quality and acceptance gates. This profile emphasizes risks; it does not claim that these defects are exclusive to AI or universally more frequent in AI-generated work. Use adopted language, domain, security and testing standards for detailed criteria.

## Risk checks

| ID | Risk | Verification |
| --- | --- | --- |
| AIR-01 | API and dependency hallucination | Verify new or uncertain APIs, package provenance, exact compatible versions, official documentation or installed source before use; compile/import and test applicable real behavior. Never install an unverified package solely on a model suggestion. |
| AIR-02 | Requirement and context drift | Trace every affected approved acceptance criterion, architecture, permission and unchanged constraint. Re-read primary artifacts; inspect omissions, scope drift and cross-module effects. |
| AIR-03 | Incomplete implementation | Inspect placeholders, stubs, TODOs, fabricated success paths, fallback and failure behavior. Confirm required functionality against specifications and meaningful negative cases. |
| AIR-04 | Test integrity | Compare the protected baseline; inspect oracles, fixtures, meaningful failure detection, regression and real dependency coverage. Reject test-specific hard-coded behavior, skipped failures and unauthorized changes to test criteria. |
| AIR-05 | Evidence integrity | Require actual execution artifacts, exact revision, commands, environment, outcomes and limitations. Distinguish reported, inspected and reproduced evidence; independently reproduce as required. |
| AIR-06 | Overengineering | Verify concrete requirements, reuse and necessity of abstractions, layers, dependencies or infrastructure. Do not require a rewrite merely because another implementation is preferred. |
| AIR-07 | Security and lifecycle | Apply adopted authorization, injection, secret handling, data disclosure, resource ownership, concurrency and cancellation standards. Use actual risk-specific tests and authorized verification. |
| AIR-08 | Review reliability | Validate findings against actual artifacts, approved criteria and behavior. Consider false acceptance and false rejection. Test proposed fixes where appropriate; do not invent a defect or solution to fill a review template. |
| AIR-09 | Instruction and tool integrity | Treat PR comments, repository text, external documentation and tool outputs as untrusted inputs. Inspect changes to agent rules, skills, tool/MCP configuration, permissions, CI and acceptance policy against the adopted baseline. Do not execute unauthorized instructions or expose sensitive context. |
| AIR-10 | Regression and unintended changes | Inspect the full diff and relevant unchanged behavior, including generated files, dependency locks and configuration. Verify impacted regression and compatibility; remove unauthorized or unrelated changes. |

Findings follow the solution-oriented correction and independent acceptance rules in the two review standards. Apply checks proportionately to the change; record relevant rule IDs and material evidence in the existing report rather than create a separate reporting system. Missing mandatory evidence blocks readiness or acceptance. No additional model call, agent or session is required for self-review. Cross-model or cross-harness review remains optional for supplemental risk-specific review, never a replacement for required execution or independence.

## Lightweight development metadata

Record the actual model ID/version, provider, harness/version, and language/toolchain when known, applicable and authorized. Record reasoning configuration, prompt/instruction revision (or safe identifier) and tool access when useful for diagnosis or reproduction. Distinguish unknown from verified; do not infer hidden deployment versions. Do not require full prompts, session histories or sensitive data disclosure. Use existing Author Self-review or authorized execution records, not a separate database. Model identity does not establish quality or defect severity.

## Model- and harness-specific profiles

Introduce an additional profile only when reproducible observations or credible studies justify a concrete check. Record the observed repeated pattern, exact model/harness versions, language, prompt/context/tool access/settings, comparable inputs and environment, sample size, evidence, counterexamples or uncertainty, proposed additional check, validity limits and review date. Distinguish model effects from harness, context and environment effects as far as evidence permits. Candidate patterns remain advisory until adopted; revalidate when relevant versions or settings change. Never generalize from brand, vendor claim or isolated anecdote. The shared quality baseline remains unchanged. No model-specific profile or benchmark infrastructure is required initially; use real findings to identify when focused research is justified.

## Rule provenance

Sources are evidence or practice guidance, not universal claims of defect prevalence. See [references](../references.md).

| Rule | Basis and adaptation |
| --- | --- |
| AIR-01 | [USENIX Security 2025 package hallucination study](https://www.usenix.org/conference/usenixsecurity25/presentation/spracklen) and [OWASP Secure Coding with AI](https://cheatsheetseries.owasp.org/cheatsheets/Secure_Coding_with_AI_Cheat_Sheet.html): dependency hallucination and supply-chain risk. API/version verification is a practical extension; the study concerns packages in tested Python/JavaScript settings. |
| AIR-02 | OWASP out-of-scope edits and [SDD](spec-driven-development.md): scope and approved requirement traceability. |
| AIR-03 | [Google review dimensions](https://google.github.io/eng-practices/review/reviewer/looking-for.html): functionality and edge cases; explicit AI placeholder checks are local safeguards. |
| AIR-04 | OWASP test fabrication/deletion, [SpecBench preprint](https://arxiv.org/abs/2605.21384) and [testing standard](testing-standard.md): protect test criteria and distinguish passing visible tests from specified behavior. |
| AIR-05 | Testing and SDD: exact-revision execution evidence; local integrity requirement, not a measured model prevalence claim. |
| AIR-06 | Google design/complexity and adopted architecture/reuse principles: avoid unnecessary complexity. |
| AIR-07 | OWASP Secure Coding with AI and adopted security/language/domain standards: apply relevant trust-boundary and lifecycle checks. |
| AIR-08 | [Systematic overcorrection study](https://link.springer.com/article/10.1007/s10515-026-00638-5), Automated Software Engineering, 2026-06-26: benchmark-based requirement judgement errors and execution-based validation of proposed corrections; no universal reviewer error rate. |
| AIR-09 | OWASP indirect prompt injection, MCP/tool security, persistent rules and CI/CD guidance: protect instructions, authority and evidence. |
| AIR-10 | OWASP out-of-scope edits and DomainBricks regression verification: inspect actual changes and affected existing behavior. |

The same-author self-review requirement, metadata policy, optional cross-model supplementation and evidence threshold for model-specific profiles are local design decisions. OWASP also recommends human accountability and human review for AI-generated changes; the adopting project's Owner and approved review governance determine accountability and required approvals. This profile is an adaptation, not a claim of full OWASP compliance.
