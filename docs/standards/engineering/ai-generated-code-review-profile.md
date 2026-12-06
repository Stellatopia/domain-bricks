# AI-generated code review profile

Status: Proposed profile · DB-F27 candidate. Applies to both author self-review and external review when AI materially contributes to code, tests, specifications or evidence. These are risk checks, not a presumption that AI-authored work is defective. Human-authored work has the same quality gates.

| Risk | Verification |
| --- | --- |
| Invented APIs/dependencies | Check package provenance, exact version, official API or installed source; compile/import and test real behavior. Do not install an unverified package solely on a model suggestion. |
| Scope/context drift | Trace approved requirements, architecture, permissions and unchanged constraints; inspect omissions, unintended changes and cross-module effects. |
| Incomplete behavior | Inspect placeholders, stubs, fabricated success paths, TODOs, fallback/error paths and meaningful negative cases. |
| Test overfitting/manipulation | Compare protected baseline; verify oracles, fixtures and failure detection. Reject hard-coded test-specific behavior, skipped failures or unapproved weakened assertions. |
| Fabricated evidence | Require actual execution artifacts, exact revision/commands and limitations; independently inspect/reproduce when required. |
| Excessive abstraction | Check reuse and concrete use case; avoid unnecessary layers, dependencies and infrastructure. |
| Security and lifecycle | Apply relevant authorization, injection, secrets, resource ownership, cancellation and concurrency standards. |
| Reviewer bias | Check findings against source and runtime behavior; avoid deference to author or reviewer model, repeated unsupported claims or unnecessary fixes. |

Record material model ID/version, provider, harness/version, prompt/instruction revision (or sanitized identifier), tool access, language/toolchain and relevant settings where available and authorized. Do not disclose private prompts, credentials or sensitive data. Distinguish unknown from verified. Model identity is neither proof of quality nor a reason to reject.

A model-specific or harness-specific risk profile MAY be introduced only for reproducible observed patterns: scope, model/harness/version, comparable input and environment, evidence and sample size, counterexamples, additional checks, validity limits and review date. Candidate patterns are advisory until adopted. Revalidate on version changes. Do not generalize from a single benchmark, vendor claim or anecdote. Cross-model or cross-harness review MAY supplement risk-critical review, without substituting for actual tests or independent acceptance.

Reference: [USENIX Security 2025 package hallucination study](https://www.usenix.org/conference/usenixsecurity25/presentation/spracklen) supports dependency verification in its studied Python/JavaScript settings; it does not establish a universal defect rate or comparative ranking for current models. Other risks above are engineering safeguards, not claims of measured prevalence.
