# Spec–code–test consistency review

Apply relevant checks to the exact PR revision. Record PASS, FAIL, NOT TESTED or N/A with evidence or rationale for each applicable check. A mandatory check must pass before acceptance.

- [ ] The linked Issue defines the approved scope and acceptance criteria.
- [ ] The relevant living specs were inspected; changes or an explicit unchanged-spec rationale are traceable.
- [ ] Where applicable, the spec delta and protected test baseline were approved before product implementation, with traceable approval evidence.
- [ ] Behavior, contracts, ownership, invariants and key logic agree across the spec and implementation.
- [ ] Tests trace the affected behavior, including applicable error, security and boundary cases.
- [ ] Test baseline changes have independent approval; applicable Red/Green, real dependency, regression and CI evidence is present.
- [ ] User-facing and technical documentation, interface references and visual assets remain accurate and linked.
- [ ] Actual results, skipped/not-run checks and limitations are identified; unresolved required failures block acceptance.
- [ ] Author self-review and applicable AI review findings have recorded dispositions.
- [ ] Authorized independent reviewer records the decision, evidence and exact revision.

See [SDD standard](../engineering/spec-driven-development.md).
