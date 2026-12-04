# Conformance standard

Proposed Standard V0.1 · Verification plan, not an executed suite.

| ID | Requirement | Evidence / future check |
| --- | --- | --- |
| CONF-01 | Domain dependency and authority | Import graph plus cross-module contract review |
| CONF-02 | CRUD allowlists vs commands | Negative mass assignment and invariant tests |
| CONF-03 | Principal/authorization | Resource scope, delegation and tenant negative cases |
| CONF-04 | Contract compatibility | Versioned schema and consumer contract tests |
| CONF-05 | Real persistence | Engine-specific constraints, transaction/concurrency tests |
| CONF-06 | Migration safety | Fresh + upgrade fixture, checksums, recovery |
| CONF-07 | Test integrity | Diff approved baseline, assertions, fixtures, gates |
| CONF-08 | Evidence and CI | Clean reproducible run; exact revision, output and disposition |
| CONF-09 | Language quality | Formatter/lint/static checks selected for Go/Python |
| CONF-10 | Publication | Rights/disclosure checklist, secret scan, safe artifacts |

Adopter records applicable IDs, approved exceptions, exact version, method, actual outcome (PASS/FAIL/NOT TESTED/N/A), evidence URL and independent reviewer. Documentation has been authored; examples remain illustrative/unverified. Executable reference implementation, contract/conformance suite, lint configuration and CI integration are future requirements. No runtime compliance badge or pass is implied. Adopt a reviewed version and evolve through versioned change requests. For documentation-only conformance, apply the [repository structure](repository-structure-standard.md), [documentation](documentation-standard.md) and [specification](specification-standard.md) standards. See [templates](../templates/review-checklist.md).
