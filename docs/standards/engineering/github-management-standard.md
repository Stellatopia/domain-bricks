# GitHub management standard

Status: proposed standard.

## Authority and hierarchy

GitHub Issues hold requirements, change discussion, acceptance criteria and defect/research records. GitHub Projects manages status, priority, roadmap views and cross-repository coordination. Use native Issue types, sub-issues and dependencies where supported; use an approved explicit fallback when native capability is unavailable. Repository-level standards and product technical documents retain their own durable authority.

Use Epic for a capability domain, Feature for a functional deliverable, Task for actionable work, Bug for a defect, and Research for a bounded investigation where appropriate. Create tasks when their scope is understood. Link true prerequisites rather than inferring dependencies from a proposed order. Use one authoritative Issue per work item. For an adopted bilingual policy, put both language versions in the same Issue description, with one ID, parent relationship and Project status. For English–Simplified Chinese issues, use a concise English title and equivalent English and Chinese descriptions. Keep actual project fields, IDs, permissions and prioritization in the authorized project's configuration and decisions.

Issues record purpose, scope, acceptance criteria, affected spec references, dependencies and relevant evidence; use only sections that add value. Requirements, progress and priority stay in Issues/Projects rather than duplicated PRD, roadmap or status files. Approved baseline snapshots may be retained for traceability, not as a second operational tracker.

Apply [CEA-01–04](documentation-standard.md#context-independent-engineering-assets) to Issue content, PRs, review comments, commits and releases. Record engineering decisions, evidence, contribution and required disclosure in the appropriate visibility boundary; link stable records rather than reproducing temporary conversation context. Preserve historical records and approvals; corrections use normal authorized changes, not shared-history rewrites.

## Delivery and review

Use an authorized topic branch and PR. Review and merge require the applicable authorization. Link the Issue, relevant spec, code and test changes, validation and review disposition. Commit messages describe cohesive changes; use local amend/squash and the adopted PR merge policy to maintain coherent history. Preserve provenance and independent acceptance. Follow approved repository access, branch protection, merge policy and status transitions. Shared history rewrites, repository deletion and visibility changes require separate authorization.

For bulk updates, perform read-only inventory and dry run, verify stable IDs and duplicate detection, use pagination, bounded batches, idempotent operations, limited retries and resumable execution. Read back expected versus actual results and record completed and remaining work. On conflicting state or ambiguous writes, stop and verify the affected item and relevant relationships directly before retrying.

## Publication and evidence

Apply disclosure review to files, Git history, branches, tags, PRs, issues, comments, logs, artifacts, releases and other visible metadata; verify intellectual property rights, licensing and secret-scan results before publication. Assess external copies and residual exposure risk. Revoke or rotate exposed credentials; removal from history alone is insufficient. A private project board does not restrict a public repository's issues. Use approved private draft items or private staging for sensitive requirements and design until publication is authorized; keep sensitive cross-visibility relationships in approved private mappings. Preserve necessary historical evidence privately. A clean working tree or deleted branch alone is insufficient evidence of clean publication history. If residual history cannot be verified as safe, consider a clean repository initialization after authorized private archival; select the remediation method based on the verified risk.

Project-specific schemas, release authorization and private coordination decisions belong to project management, not the reusable engineering standard.
