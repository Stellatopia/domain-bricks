# Tool Registry v1

Standalone internal API, Python 3.12+, SQLite. Derived from DB d59ebb3, Python
template #6/#7 (82faa90 / 83a2773) and Go #8 (d258ff1). Reuse the reference
catalog lowercase code bound, strict revision semantics and explicit validation
before storage. No template branch changes or dependency on an active worktree.

Keep ID, kind and revision relational for indexing and constraints. A bounded
JSON object handles per-kind properties in the same row. A typed EAV table
could support ad hoc indexed property queries at the cost of more joins and
cross-property checks. JSON Schema would make a larger changing type vocabulary
portable. Two stable types use strict Python validators for now. No runtime DDL
per type or per tool. Lookup accepts max_length 1–32, search limit 1–20.

Run python -m unittest -v from this directory. Tests create local disposable DB files.
