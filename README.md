# DomainBricks

**Composable, Domain-driven, Agent-native Business Application Foundation**

DomainBricks helps developers build ordinary business applications and complex domain systems through three complementary delivery modes:

- Ready-to-use business modules: identity integration, principals, accounts, profiles, organizations, groups, membership, permissions and audit.
- Reusable domain libraries: entities, aggregates, value objects, repositories, relationships, query, schema, transactions, concurrency, idempotency, state machines, versions and business processes.
- Engineering specifications and Development Kit: architecture, CRUD, APIs, database, Go/Python, testing, security, and agent development standards, templates and illustrative examples.

Each capability may be delivered as a library, embedded module, service, API or specification as appropriate. Applications own their domain behavior and instance data. Identity providers and mature infrastructure are preferred through adapters.

## Current status

Design / Early Development. Development Kit V0.1 is a proposed documentation baseline for independent review. Runtime libraries, services and executable conformance tests are planned; no working runtime, installation command or passing runtime test is claimed. The first reference-domain candidate is Collaborative Community Management (Principal, Group, Membership, Topic, Post), with a small independently runnable slice to be designed. MySQL is the initial persistence direction; exact language, engine version and tooling are selected by specification.

Start with [documentation](docs/README.md), [Development Kit](docs/development-kit/overview.md), [contribution guide](CONTRIBUTING.md) and [security policy](SECURITY.md).

## Licensing

Apache-2.0 is the intended software license; the included standard text is proposed for adoption when the owner confirms rights and approves initial publication. Code, dependencies, data, models, knowledge content and deployment configuration have separate rights and disclosure checks. This draft does not grant rights to unverified third-party or historical assets.
