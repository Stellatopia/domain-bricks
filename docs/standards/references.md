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
