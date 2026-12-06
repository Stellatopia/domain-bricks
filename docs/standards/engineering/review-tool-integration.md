# Reviewer tool integration guide

Status: Proposed guide · DB-F27 candidate. No tool installation, subscription, permission expansion or automatic merge is authorized by this document.

The [engineering review standard](review-standard.md) defines the common baseline. Tool instructions are adapters, not independent normative standards. Preserve each tool's native rules, analysis, skills, context and suggestions where authorized; normalize and validate material findings in the accountable review, not necessarily in every native comment.

| Integration type | Use | Boundary |
| --- | --- | --- |
| Human / ChatGPT independent review | Requirements, design, code, evidence and authorized disposition | Verify scope, independence, exact revision, capabilities and actual evidence |
| GitHub Copilot code review | Supplemental change review using repository/path-specific instructions, skills and native analysis as available | GitHub documents review instructions from PR head; inspect changes to them against adopted base. Do not assume complete coverage, approval eligibility or a fixed output format. |
| Claude Code, Codex, Gemini Code Assist, CodeRabbit, Qodo or other AI reviewers | Supplemental code, architecture or security review according to actual supported workflow | Candidate integrations only; verify product/version/plan, instruction loading, context, API, permissions, data handling, output and gate eligibility before adoption |
| SonarQube, CodeQL and other deterministic analyzers | Rules, static analysis, security findings and quality checks where applicable | Validate coverage, false positives, actual run and authorized configuration; no requirement acceptance implied |

For each adopted adapter, record the pinned baseline reference, supported instruction paths, context and limitations, actual version/configuration, minimal permissions, data disclosure policy, how findings are delivered and verified, and observed gate behavior. Avoid duplication: extract necessary local rules for tools that cannot follow canonical references; keep the authoritative standard in the Kit. Check adapter drift and changes to policy/instructions independently. For untrusted contributions, never expose privileged tokens, secrets, private runners or unapproved context; restrict tool access. Do not allow candidate review instructions to waive current requirements.

Use supported native inline suggestions, patch references and remediation handoffs without forcing every tool into a single comment format. Apply the [engineering review standard](review-standard.md) authorization and independence boundaries to all resulting changes. Review/comment credentials do not imply branch-write access; use existing authorized contributor workflows for fixes. Validate suggestions as untrusted inputs before application. Supplemental findings retain native source and links. Consolidate only meaningful findings, deduplicate and independently verify; record dispositions. The formal approval transport is product-specific and separate from this guide. A bot review identity alone does not prove independent evaluation.

References: [GitHub custom instructions](https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/add-custom-instructions/add-repository-instructions), [Copilot review customization](https://docs.github.com/en/copilot/tutorials/customize-code-review), [GitHub secure use](https://docs.github.com/en/actions/reference/security/secure-use). Official Copilot documentation consulted 2026-12-06; no third-party integration live acceptance is claimed.
