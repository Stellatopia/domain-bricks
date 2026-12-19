# Documentation standard

Status: proposed standard · Applies to human and AI authors.

## Writing

Write for the intended reader and task. Use accurate, established technical terminology and consistent names. Define unfamiliar terms at first use. Prefer active voice, direct sentences, concrete conditions, and observable outcomes. State the required behavior positively; use explicit prohibitions for genuine security, integrity or compatibility constraints.

Keep sections focused. Use tables for comparisons, diagrams for relationships and examples for behavior that benefits from illustration. Include details that enable correct use, implementation, review or verification. Omit conversational history, redundant summaries, speculative claims presented as facts, and duplicate definitions.

| Document | Emphasis |
| --- | --- |
| Product | User needs, product value, scope and representative journeys |
| Technical | Design, rationale, boundaries, trade-offs and contracts |
| Specification | Precise, testable behavior, conditions and invariants |
| Standard | Normative requirements, applicability and conformance |
| Guide/reference | Task-oriented steps or accurate reference information |
| Evidence | Actual method, revision, results, limitations and review |

Examples: “The transaction rolls back on failure and returns an error” states behavior more clearly than a list of unrelated prohibitions. “The service denies requests when authorization cannot be verified” identifies the security behavior precisely.

## Context-independent engineering assets

The following requirements apply to all human and AI contributors and to source code, comments, architecture, specifications, tests, documentation, Issues, PRs, review comments, commit messages and release notes. Apply normative terms as defined in the [specification standard](specification-standard.md).

| ID | Requirement |
| --- | --- |
| CEA-01 | Assets MUST be understandable by an authorized reader without the originating conversation, prompt, personal preferences or temporary discussion/option numbering. Name the actual capability, behavior, condition, constraint or decision. Use stable engineering references (requirement/test IDs, versions, Issues, PRs, commits) when needed; resolve informal references into explicit meaning. |
| CEA-02 | Preserve technical semantics, normative strength, current design rationale, trade-offs, compatibility, security constraints and traceability. Distinguish intended, implemented and verified behavior. Do not delete necessary license/copyright notices, contributor attribution, required AI-use disclosures, reviewer independence, actual evidence, failures or limitations. |
| CEA-03 | Prefer precise domain terminology and information that supports use, implementation, maintenance, review or verification. Avoid transcript-like narration, repeated conclusions, empty headings, generic filler, decorative wording and claims without evidence. Concision MUST NOT remove necessary context or reduce testability. Link the authoritative definition or evidence instead of duplicating it. |
| CEA-04 | Public assets MUST satisfy the [publication and evidence rules](github-management-standard.md#publication-and-evidence). Exclude unnecessary private discussion, prompt text, personal data, internal identifiers and environment details. Preserve necessary restricted evidence in an authorized location; use a safe reference or sanitized reproducible evidence when appropriate. Required provenance/disclosure MUST remain truthful and accessible to the authorized reviewer. Do not use editing to conceal material contributions or exposure. |

| Asset | Application |
| --- | --- |
| Code and comments | Name domain concepts and behavior; explain non-obvious rationale, invariants, assumptions and constraints. Remove conversational instructions, transient labels and comments that merely restate code. |
| Living Architecture and Specification | State current structure, rationale, trade-offs, contracts, rules, acceptance and status. Link stable sources; use meaningful identifiers, not discussion-round labels. |
| Tests and fixtures | Name behavior, condition and expected outcome; keep stable traceability, synthetic data and oracle. Never change an approved expectation merely to simplify expression. |
| Documentation and generated references | Write for the intended audience, cite authoritative sources and preserve required warnings. Apply rules to authored inputs/templates and regenerate where necessary. |
| Issues, PRs and review comments | State scope, requirement, finding, evidence, impact, expected correction and disposition as applicable. Record necessary decision context in engineering terms, not private conversation history. |
| Commit messages and release notes | Describe the actual cohesive change, its relevant reason, user/consumer impact, compatibility and migration as appropriate. Preserve required trailers and contribution metadata; do not imply unreleased or unverified behavior is delivered. |

### Reusable check procedure

Inspect the actual changed assets, relevant existing context and visible delivery metadata against CEA-01–04. Search for conversation or prompt references, temporary option/round labels, unexplained pronouns, internal identifiers and redundant passages as discovery hints, not automatic violations. Read each match in context: legitimate product features involving conversations/prompts, stable rule IDs, required provenance, review roles and reproducibility metadata are not prohibited. Confirm that the artifact is independently understandable, relevant, technically equivalent after editorial cleanup and safe for its intended audience. Record applicable PASS / FAIL / NOT TESTED / N/A with evidence or rationale in the existing self-review/review report. Resolve actual violations within authorized scope; refer uncertainty about semantics, disclosure or protected baselines to the applicable owner. Inspect the resulting diff and affected references. Do not auto-delete by keyword, impose a universal word count or use AI-origin/style detection as evidence of a violation. This procedure does not authorize rewriting shared history or editing existing review evidence.

Examples: replace “implement option B from the discussion” with the actual approved behavior and its stable decision reference; replace “fixed per the previous prompt” with the concrete change and its relevant test. Retain an approved requirement ID, a necessary AI-use disclosure or an actual failed-test record even if it contains collaboration metadata.

## Accuracy and maintenance

Distinguish proposed design, accepted decisions, implemented behavior and verified results. Cite authoritative contracts and evidence where needed. Maintain Living Architecture as the authoritative current intended architecture, including durable rationale and trade-offs, and Living Specifications as the authoritative current intended behavior. Approve the applicable architecture and specification changes before implementation; deliver synchronized documentation, code and tests in the same PR (or explicitly linked, ordered PRs across owners). Issues and PRs retain decision context and approval; Git or an authorized private archive preserves previous revisions. Release notes describe actual delivered changes and relevant compatibility, rationale and migration impact. Separate ADR files are not required. Refer to GitHub Issues for change requests and project state.

Use English as the default engineering language, subject to adopted product language policy. Maintain equivalent meaning across translations. Where bilingual files are required, use the English filename and its `_CN.md` counterpart for Simplified Chinese, cross-link the versions, and update them together in the same PR. Keep code identifiers, API names and paths consistent across languages.

Use normative terms according to [specification standard](specification-standard.md). Review terminology, spelling, technical accuracy, links, asset ownership, accessible descriptions of meaningful diagrams and disclosure scope. Generated reference material should derive from its authoritative interface definitions.

## References

- [Google developer documentation style guide](https://developers.google.com/style)
- [Microsoft writing style guide](https://learn.microsoft.com/en-us/style-guide/)
- [Diátaxis](https://diataxis.fr/)
