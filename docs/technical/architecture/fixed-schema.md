# Fixed-schema asset architecture

Status: proposed · DB-F31 initial delivery slice.

## Boundary and delivery

The first reusable fixed-schema asset is native MySQL DDL with executable, real-engine contract tests. The adopting application owns its schema, migration authorization, database, configuration and data. DomainBricks supplies a versioned reference schema asset and verification, not a shared database or mandatory runtime. The asset is language-neutral; applications can consume the SQL with their selected driver or migration tool.

Use MySQL 8.4 LTS/InnoDB and explicit utf8mb4 collation, subject to the actual available supported patch version and test environment confirmation. Pin the exact engine and client in execution evidence before implementation. A mature engine supplies native field typing, nullability, defaults, checks and uniqueness; no generic schema compiler, ORM, dynamic field registry, CRUD layer or transaction manager is needed for this slice. Use native SQL rather than copying historical unverified code. If actual consumer requirements demand a language library or additional abstractions, establish their contracts in a separate reviewed scope.

The synthetic catalog-record table exercises the supported constraints without owning a product business entity or prescribing its schema. Consumers adapt the pattern to their own approved entity specification. Keep the initial asset in the existing repository pending demonstrated independent release needs. Use the current [schema](../../standards/database/schema-standard.md), [MySQL](../../standards/database/mysql-standard.md) and [migration](../../standards/database/migration-standard.md) rules to the extent adopted/approved for this task.

## Implementation boundary

The initial implementation adds a versioned SQL schema under src/fixed-schema/migrations/ and the matching usage instructions. The migration is applied by an authorized consumer migrator to an empty dedicated schema; no custom migration ledger, upgrade engine or service endpoint is delivered. DB-F34 covers reusable versioned migration management; DB-F32/33 cover CRUD/relationships, DB-F35 dynamic schemas and DB-F37/38 transaction mechanisms. The first slice does not depend on HTTP, gRPC, MCP, a UI, or the completion of the entire Kit.

See the [living specification](../../../specs/fixed-schema/spec.md) and [test baseline](../../../specs/fixed-schema/test-design.md). Approval of this architecture and scope precedes implementation.
