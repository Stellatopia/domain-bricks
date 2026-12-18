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

## Catalog regression

In addition to lookup and search, catalog.json shows two bounded definitions
with one required string and typed extension metadata. The versioned payload
stores their schema and description alongside the attributes. Only local
operators can publish. A transaction commit makes a new maximum revision
visible, with no separate mutable pointer. DB09 aborts after insertion and
before commit. There is no recovery daemon or remote administration endpoint.

From the checkout run PYTHONPATH=lab python3.12 -m unittest test_registry
for DB06/08/09 and PYTHONPATH=lab python3.12 -m unittest test_service for
DB01–05/07/10/11. The latter launches a fresh loopback service process, publishes
a second revision, restarts it and shares that read-only fixture across cases.
These are local SQLite and capability tests only.

## Definition boundary and replay

Publish complete objects, omitting the server revision. The limit is 16,384 bytes
inclusive for compact UTF-8 JSON without ASCII escaping. Missing, null or extra
fields are rejected. Replacement writes the full next revision. An unfiltered
GET /tools returns the v1 discovery fields even for legacy lookup/search rows.
Explicit lookup/search filters and legacy detail responses retain the original
shape. Buddy requests inventory and ticket separately. Discovery grants no execution.

From the checkout with Python 3.12, run
`PYTHONPATH=lab python -m unittest test_publish_contract test_registry test_service`.
The suites own temporary directories, create empty stores, publish the fixtures,
reopen and check the same stores, stop their test processes and release the fixtures.
