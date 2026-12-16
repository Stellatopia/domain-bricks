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

Operate on an isolated local SQLite file with private filesystem permissions.
From this directory use python operator_cli.py FILE 0 '{"id":"tool.read","type":"lookup","attributes":{"max_length":32}}'
to create. Supply the current version instead of 0 to append a revision. A single
BEGIN IMMEDIATE transaction checks and inserts, old snapshots stay read-only.
Use Registry(FILE).enroll(subject) from trusted local code, retain the returned
capability privately and call grant(subject, tool, action) for read and invoke
separately. Pass False as the fourth argument to revoke. These are local operator
actions only. HTTP clients never select the subject or execute data as code.
The deny-by-default model follows the Go Auth candidate's resource/action split,
without incorporating Casbin, group resolution or a complete IAM system.

Start python service.py FILE 0, read the loopback port from stdout. Bearer-authenticated GET:
- /tools?type=lookup&limit=20&offset=0 for the visible page and total
- /tools/tool.read or /tools/tool.read/versions/1 for the visible definition
- /tools/tool.read/versions/1/authorize immediately before execution

Both read and invoke grants and the current version are required for execution.
Grants are per tool and continue across versions. A 404 is denial. The check cannot
guarantee authorization after its response. No deployment or public exposure.
