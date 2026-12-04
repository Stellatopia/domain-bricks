# Specification standard

Status: proposed standard.

## Purpose and structure

A living specification defines the intended current behavior and critical constraints of a stable capability. It is an engineering asset, distinct from product explanations, an issue's change request, implementation plans and source code.

Store specifications in root-level specs/, alongside docs/, src/ and tests/. Use specs/<capability>/spec.md as the default layout; split by stable sub-capability when size or ownership justifies it. Keep one authoritative definition of each behavior and link related contracts. A specification can cover one module or a cohesive cross-module contract with an explicit owner.

Include the relevant sections from the [living specification template](../templates/spec-template.md): purpose and scope, ownership and dependencies, behavior, contracts, invariants, key execution/state logic, representative scenarios, verification references and compatibility. Include security, error, concurrency, persistence and lifecycle rules where applicable. Describe critical design constraints without restating code line by line.

## Normative language

Use MUST, MUST NOT, SHOULD, SHOULD NOT and MAY in their RFC 2119 / RFC 8174 meanings when expressing normative strength. MUST denotes a requirement; SHOULD allows a justified exception with understood consequences; MAY denotes permission or optionality. Uppercase terms have normative meaning in the context of an adopted specification or standard. Use ordinary clear prose elsewhere.

Requirements identify the actor or component, condition, behavior and outcome. Prefer stable requirement or scenario identifiers where needed for tracing tests. State observable success and failure behavior. Link authoritative OpenAPI, Protobuf or other machine-readable interface definitions rather than copying complete schemas into prose.

## Evolution

Approved changes update the relevant living specification before implementation begins, then deliver specification, code and tests together in the change PR. Existing specifications are examined even for a code-only fix. A pure refactor or a fix that restores existing specified behavior may keep the specification unchanged; record that conclusion in the PR and provide appropriate regression evidence. A change to an approved behavior or protected test baseline requires authorized review.

Draft changes on a work branch describe intended behavior and remain subject to review. The accepted revision on the approved branch defines the specification baseline; executable evidence establishes implementation conformance. A discrepancy is a finding to resolve, not a reason to silently redefine the specification.

## References

- [RFC 2119](https://www.rfc-editor.org/rfc/rfc2119)
- [RFC 8174](https://www.rfc-editor.org/rfc/rfc8174)
- [OpenSpec](https://github.com/Fission-AI/OpenSpec)
- [GitHub Spec Kit](https://github.com/github/spec-kit)

The repository layout and workflow are this project's lightweight convention; adoption of a specific SDD tool requires a separate decision.
