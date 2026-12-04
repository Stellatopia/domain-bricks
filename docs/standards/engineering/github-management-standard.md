# GitHub management standard

Status: proposed standard.

## Authority and hierarchy

GitHub Issues hold requirements, change discussion, acceptance criteria and defect/research records. GitHub Projects manages status, priority, roadmap views and cross-repository coordination. Use native Issue types, sub-issues and dependencies where supported; use an approved explicit fallback when native capability is unavailable. Repository-level standards and product technical documents retain their own durable authority.

Use Epic for a capability domain, Feature for a functional deliverable, Task for actionable work, Bug for a defect, and Research for a bounded investigation where appropriate. Create tasks when their scope is understood. Link true prerequisites rather than inferring dependencies from a proposed order. Use one authoritative Issue per work item; use a single card for translations. Keep actual project fields, IDs, permissions and prioritization in the authorized project's configuration and decisions.

Issues record purpose, scope, acceptance criteria, affected spec references, dependencies and relevant evidence; use only sections that add value. Requirements, progress and priority stay in Issues/Projects rather than duplicated PRD, roadmap or status files. Approved baseline snapshots may be retained for traceability, not as a second operational tracker.

## Delivery and review

Use an authorized topic branch and PR. Link the Issue, relevant spec, code and test changes, validation and review disposition. Commit messages describe cohesive changes. Preserve provenance and independent acceptance. Follow approved repository access, branch protection, merge policy and status transitions. Shared history rewrites, repository deletion and visibility changes require separate authorization.

For bulk updates, perform read-only inventory and dry run, verify stable IDs and duplicate detection, execute within authorized limits, and read back results. Stop on conflicting state or ambiguous writes; verify before retrying.

## Publication and evidence

Apply disclosure review to files, Git history, refs, PRs, issues, comments, artifacts and other visible metadata. A private project board does not restrict a public repository's issues. Use approved private draft items or private staging for sensitive requirements and design until publication is authorized. Preserve necessary historical evidence privately. A clean working tree or deleted branch alone is insufficient evidence of clean publication history.

Project-specific schemas, release authorization and private coordination decisions belong to project management, not the reusable engineering standard.
