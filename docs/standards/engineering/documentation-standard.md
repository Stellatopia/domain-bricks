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

## Accuracy and maintenance

Distinguish proposed design, accepted decisions, implemented behavior and verified results. Cite authoritative contracts and evidence where needed. Maintain Living Architecture as the authoritative current intended architecture, including durable rationale and trade-offs, and Living Specifications as the authoritative current intended behavior. Approve the applicable architecture and specification changes before implementation; deliver synchronized documentation, code and tests in the same PR (or explicitly linked, ordered PRs across owners). Issues and PRs retain decision context and approval; Git or an authorized private archive preserves previous revisions. Release notes describe actual delivered changes and relevant compatibility, rationale and migration impact. Separate ADR files are not required. Refer to GitHub Issues for change requests and project state.

Use English as the default engineering language, subject to adopted product language policy. Maintain equivalent meaning across translations. Where bilingual files are required, use the English filename and its `_CN.md` counterpart for Simplified Chinese, cross-link the versions, and update them together in the same PR. Keep code identifiers, API names and paths consistent across languages.

Use normative terms according to [specification standard](specification-standard.md). Review terminology, spelling, technical accuracy, links, asset ownership, accessible descriptions of meaningful diagrams and disclosure scope. Generated reference material should derive from its authoritative interface definitions.

## References

- [Google developer documentation style guide](https://developers.google.com/style)
- [Microsoft writing style guide](https://learn.microsoft.com/en-us/style-guide/)
- [Diátaxis](https://diataxis.fr/)
