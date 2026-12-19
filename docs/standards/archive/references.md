# References and interpretation

Source review date: 2026-12-03. These official references informed the proposed V0.1 rules; they describe language/engine/security behavior and do not establish validation of this kit. Selected product versions must be pinned and checked against their own manuals.

- Go: [Effective Go](https://go.dev/doc/effective_go), [modules](https://go.dev/ref/mod), [context](https://pkg.go.dev/context), [errors](https://pkg.go.dev/errors), [testing](https://pkg.go.dev/testing), [database/sql](https://pkg.go.dev/database/sql).
- Python: [typing](https://docs.python.org/3/library/typing.html), [asyncio tasks](https://docs.python.org/3/library/asyncio-task.html), [contextlib](https://docs.python.org/3/library/contextlib.html), [PEP 8](https://peps.python.org/pep-0008/), [packaging guide](https://packaging.python.org/en/latest/).
- MySQL: [implicit commits (8.0 manual)](https://dev.mysql.com/doc/refman/8.0/en/implicit-commit.html), [InnoDB transaction model](https://dev.mysql.com/doc/refman/8.0/en/innodb-transaction-model.html), [JSON](https://dev.mysql.com/doc/refman/8.0/en/json.html).
- PostgreSQL: [transaction isolation](https://www.postgresql.org/docs/current/transaction-iso.html), [constraints](https://www.postgresql.org/docs/current/ddl-constraints.html), [JSON types](https://www.postgresql.org/docs/current/datatype-json.html). Current docs may change; verify selected release.
- OWASP: [authorization](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html), [authentication](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html), [OAuth2](https://cheatsheetseries.owasp.org/cheatsheets/OAuth2_Cheat_Sheet.html).
- [OpenAPI Specification](https://spec.openapis.org/oas/) for HTTP contract description; [3.1.1](https://spec.openapis.org/oas/v3.1.1.html) is used in the illustrative DB-F49 contract.
- [RFC 9457 Problem Details](https://www.rfc-editor.org/rfc/rfc9457.html) for HTTP error representation (DB-F49); [RFC 9110 HTTP Semantics](https://www.rfc-editor.org/rfc/rfc9110.html) for methods, status codes, conditional requests and headers.
- [Flyway validate](https://documentation.red-gate.com/flyway/reference/commands/validate) illustrates checksum validation; tool selection is open.
- [GitHub Actions secure use](https://docs.github.com/en/actions/reference/security/secure-use) for pinned actions and untrusted workflow inputs.
- License text: [SPDX Apache-2.0](https://spdx.org/licenses/Apache-2.0.html); candidate LICENSE reproduced from [SPDX text](https://raw.githubusercontent.com/spdx/license-list-data/main/text/Apache-2.0.txt), formal adoption pending owner rights review.

Directly reviewed official pages include Effective Go, Python asyncio, MySQL implicit commits/InnoDB transactions, PostgreSQL isolation, OWASP authorization/authentication, OpenAPI, Flyway validation and GitHub secure use. Other links are supporting reference navigation for task-specific review. No particular runtime version is chosen by these references.

## Review practice references (candidate DB-F27)

Reviewed 2026-12-06 unless noted. Living web documentation has no fixed revision here; verify actual installed product behavior before adoption.

| Source | Basis and applicability | Limitation / adoption |
| --- | --- | --- |
| [Google Engineering Practices](https://google.github.io/eng-practices/) | Published engineering guidance, separate author/reviewer roles and sustainable code health | Adapt, not a project-specific gate |
| [OWASP Secure Code Review](https://cheatsheetseries.owasp.org/cheatsheets/Secure_Code_Review_Cheat_Sheet.html) | Community security guidance, context-specific review alongside automated checks | Adopt relevant checks; not evidence of absence of vulnerabilities |
| [GitHub Copilot custom instructions](https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/add-custom-instructions/add-repository-instructions) and [review customization](https://docs.github.com/en/copilot/tutorials/customize-code-review) | Official current tool documentation; head-branch review instructions and contextual customization | Verify in actual plan/configuration; not live tested; protect adopted baseline |
| [Package hallucination study, USENIX Security 2025](https://www.usenix.org/conference/usenixsecurity25/presentation/spracklen) | Peer-reviewed study of package hallucinations in studied languages/models | Adopt provenance checks; no generalization to current model rankings |
| [Conventional Comments](https://conventionalcomments.org/) | Community comment convention | Adapt intent labels; local blocking/severity rules; reference for review |
| [Go review comments](https://go.dev/wiki/CodeReviewComments), [race detector](https://go.dev/doc/articles/race_detector), [Python asyncio](https://docs.python.org/3/library/asyncio-task.html) | Official/community language guidance and verification tools | Apply selected language/version; tests are scope-limited |

Full comparative tool evaluation and model-specific risk adoption require separate evidence. No integration or model benchmark has been executed by this documentation change.

### Author self-review sources

Accessed 2026-12-06; living documentation, publication date not specified here.

| Source | Supported practice | Local adaptation / limit |
| --- | --- | --- |
| [GitHub: Helping others review your changes](https://docs.github.com/en/pull-requests/concepts/helping-others-review-your-changes) | Author checks own PR diff, unintended changes, relevant builds/tests | Same-agent execution and mandatory traceable evidence are local policy. |
| [GitLab: Code Review Guidelines](https://docs.gitlab.com/development/code_review/) | Author self-reviews merge request using review guidelines | Does not prescribe a coding model or harness. |
| [Google: What to look for in a code review](https://google.github.io/eng-practices/review/reviewer/looking-for.html) | Design, functionality, complexity, tests, naming, comments, style and documentation | Reviewer guidance adapted for author self-review; not a complete SDD/TDD standard. |
| [Google: Writing good CL descriptions](https://google.github.io/eng-practices/review/developer/cl-descriptions.html) | Accurate change description and rationale | Local report adds verification evidence and readiness disposition. |
| [GitHub: Managing and standardizing pull requests](https://docs.github.com/en/pull-requests/reference/managing-and-standardizing-pull-requests) | Templates provide purpose, issue context, tests and checklist | Exact report fields and blocking semantics are local policy. |

The per-rule source mapping in the [author self-review standard](engineering/author-self-review-standard.md) distinguishes adopted internal requirements, external practice and project extensions. These references support the proposed design; they do not constitute independent acceptance.


### Engineering review and remediation sources

Accessed 2026-12-06; living documentation unless a fixed revision is identified. External guidance informs design; no external source alone establishes the project's acceptance requirements.

| Source | Supported practice | Local adaptation / limit |
| --- | --- | --- |
| [Google: Standard of Code Review](https://google.github.io/eng-practices/review/reviewer/standard.html) | Code health, facts over preferences, reasonable design alternatives | Combine with mandatory requirement conformance. |
| [Google: How to write review comments](https://google.github.io/eng-practices/review/reviewer/comments.html) | Explain reasons, guide solutions and balance specific advice with author judgment | Require feasible remediation or an investigative next step where supported; no mandatory single implementation. |
| [Google: Navigating a CL](https://google.github.io/eng-practices/review/reviewer/navigate.html) | Review actual change and surrounding context | Exact baseline and evidence are local policy. |
| [GitLab: Code Review Guidelines](https://docs.gitlab.com/development/code_review/) | Role-appropriate review, feedback and follow-up | Tool-neutral independent acceptance and finding dispositions are local requirements. |
| [GitHub: Giving reviews](https://docs.github.com/en/pull-requests/concepts/giving-reviews) and [Incorporating feedback](https://docs.github.com/en/pull-requests/how-tos/review-pull-requests/incorporating-feedback-in-your-pull-request) | Native reviews, line-specific suggestions, accepting individual or batched suggested changes as commits, out-of-scope follow-up | Solution direction, patch, authorized direct fix and post-fix independent acceptance are local workflow choices. |
| [GitHub: About protected branches](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches) | Configurable stale approvals and most recent push approval | Strict exact-head approval and material-contributor independence are local policy; actual gate configuration requires verification. |
| [OWASP: Secure Code Review](https://cheatsheetseries.owasp.org/cheatsheets/Secure_Code_Review_Cheat_Sheet.html) and [Secure Coding with AI](https://cheatsheetseries.owasp.org/cheatsheets/Secure_Coding_with_AI_Cheat_Sheet.html) | Contextual review and risk of malicious review feedback influencing coding agents | Validate review suggestions, protect approved criteria and use least authority. |

See the per-rule mapping in the [engineering review standard](engineering/review-standard.md). These sources establish practices or documented features, not live validation of an adopted tool configuration. Direct repair permissions, material contributor boundaries and re-verification are project decisions, not claims of universal industry rules.


### AI-generated code review sources

Accessed 2026-12-06. Apply findings within their studied settings; do not infer model rankings or defect prevalence beyond the evidence.

| Source | Evidence and scope | Adoption / limitation |
| --- | --- | --- |
| [OWASP Secure Coding with AI](https://cheatsheetseries.owasp.org/cheatsheets/Secure_Coding_with_AI_Cheat_Sheet.html) | Living community security guidance: dependency, prompt/tool, rules-file, out-of-scope, test and evidence-related risks | Adopt applicable safeguards; project governance determines reviewer roles; not a quantitative model comparison or claim of full compliance. |
| [Spracklen et al., USENIX Security 2025](https://www.usenix.org/conference/usenixsecurity25/presentation/spracklen) | Peer-reviewed package hallucination study; 16 models, 576,000 Python/JavaScript samples | Adopt dependency provenance checks; no extrapolation to all languages or current model versions. |
| [SpecBench](https://arxiv.org/abs/2605.21384) | Research preprint, 2026-05-20, revised 2026-09-09; visible versus held-out compositional tests in coding-agent benchmark | Supporting evidence for test integrity; preprint, benchmark-specific, not a universal rate. |
| [Jin and Chen, Automated Software Engineering](https://link.springer.com/article/10.1007/s10515-026-00638-5) | Journal article, 2026-06-26; requirement conformance judgement and systematic overcorrection in tested models/tasks | Validate review findings and proposed corrections against actual evidence; no universal model ranking. |

See [AI-generated code review profile](engineering/ai-generated-code-review-profile.md) for AIR-01–10 mapping. Google engineering review guidance supports general functionality and complexity checks; DomainBricks SDD/testing supplies mandatory evidence and protected criteria. Model-specific rules remain deferred pending sufficient evidence.


### Language-specific review profiles

Source review: 2026-12-06. Living documentation; use the actual selected language and dependency versions.

- [Go Code Review Comments](https://go.dev/wiki/CodeReviewComments), [language specification](https://go.dev/ref/spec), [memory model](https://go.dev/ref/mem), [module reference](https://go.dev/ref/mod), [transactions](https://go.dev/doc/database/execute-transactions), [race detector](https://go.dev/doc/articles/race_detector): official language documentation and community guidance. Adopt applicable semantics and checks; race detection is path-limited and idioms permit justified alternatives. See [GR-01–12](languages/go-standard.md#review-profile).
- [PEP 8](https://peps.python.org/pep-0008/) (created 2001-07-05), [typing](https://docs.python.org/3/library/typing.html), [asyncio tasks](https://docs.python.org/3/library/asyncio-task.html), [contextlib](https://docs.python.org/3/library/contextlib.html), [security considerations](https://docs.python.org/3/library/security_warnings.html), [subprocess](https://docs.python.org/3/library/subprocess.html), [Packaging User Guide](https://packaging.python.org/en/latest/): official/community language and packaging guidance. Adopt applicable checks; type annotations do not enforce input validation, and API availability depends on selected versions. See [PYR-01–12](languages/python-standard.md#review-profile).
- Language rule IDs, evidence and blocking criteria are project adaptations. These profiles do not select or validate an actual runtime/toolchain; external tool choices and new dependencies require the existing approval process.
