# Repository structure standard

Status: proposed standard · Applies to product repositories.

## Ownership

Each product owns its product documentation, technical design, behavior specifications, implementation and tests. A system-level repository owns its application and cross-system integration design. Shared software engineering standards belong to the Development Kit; domain-specific protocol contracts belong to the product responsible for them. Consumers reference an adopted revision and record applicable, approved exceptions.

## Layout

```text
repository/
├── README.md
├── AGENTS.md
├── docs/
│   ├── product/
│   │   ├── overview.md
│   │   └── user-stories.md
│   ├── technical/
│   │   ├── architecture/
│   │   └── technology/
│   ├── guides/
│   ├── reference/
│   └── assets/
├── specs/
├── src/
└── tests/
```

Create directories when their contents are needed. Language-native source and test layouts are permitted when required by the selected toolchain; the logical separation and discoverability of specs, docs, source and tests remain. Standard root files such as LICENSE, CONTRIBUTING.md, SECURITY.md and package/build configuration follow applicable repository needs.

| Location | Content and authority |
| --- | --- |
| README | Product summary, documentation navigation, current usable entry points |
| AGENTS.md | Repository-specific working instructions and links to adopted standards |
| docs/product/overview.md | Vision, target users, value, capabilities and scope |
| docs/product/user-stories.md | Representative end-to-end user journeys, not a backlog |
| docs/technical/architecture/ | Architecture, boundaries, data ownership, contracts at system level |
| docs/technical/technology/ | Selected technology, alternatives and rationale |
| docs/guides/ | Getting started, usage, development, deployment and operations as applicable |
| docs/reference/ | API, CLI and configuration reference; generate from authoritative schemas where practical |
| docs/assets/ | All documentation images, diagrams, brand and other visual assets, organized as needed |
| specs/ | Current living behavior specifications by stable capability or module |
| src/ and tests/ | Implementation and executable verification, using the adopted language layout |
| docs/standards/ | Shared normative engineering standards and related templates/examples in the owning kit |

Maintain a living architecture in the owning technical documentation. Record the current approved boundaries, dependencies, data authority, important rationale and trade-offs there. Issue and PR links provide traceability; Git preserves prior revisions. A separate ADR or numbering scheme is not a required deliverable. Preserve existing historical records. An independently versioned engineering asset owns its architecture, specifications, contracts, implementation and tests; shared standards remain with the kit.

Use lowercase kebab-case names for authored Markdown paths, except established root conventions and language suffixes. Use relative links within a repository. Cross-repository references identify the owning product and reviewed revision; public documentation must remain usable without private references. Store documentation visual assets under `docs/assets/`, including figures referenced from `specs/`; update links during relocation.

## Conformance

Check document ownership, navigation, relative links, asset paths, specification discoverability, terminology and duplicate authority. Record the exact reviewed revision, applicable checks, results, exceptions and review disposition. Preserve useful history in version control or authorized private archives. Apply disclosure checks to all proposed public content and history. See [documentation](documentation-standard.md), [specification](specification-standard.md) and [GitHub management](github-management-standard.md).
