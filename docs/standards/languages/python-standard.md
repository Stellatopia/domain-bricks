# Python development standard

Proposed Standard V0.1 · Applies when Python is selected. Version, packaging/build tool, framework, ORM and runner remain open.

## Organization and types
Use explicit project metadata (pyproject.toml where appropriate), isolated virtual environment and reproducible dependency lock for applications; library dependencies use reviewed compatible constraints. Package/module lower_snake_case, classes CapWords, functions/fields snake_case; stable public imports and private _names. Organize by cohesive module; src layout where helpful. Type annotate public boundaries, return values and domain DTOs; use dataclasses, typed objects or approved validation library. Validate untrusted data at runtime; type hints alone do not validate. Prefer composition, protocols or explicit callables over mechanically translating Go interfaces.

## Errors, lifetime and async
Use specific exceptions, raise ... from exc for cause, translate at API boundary; avoid broad catch-and-ignore, preserve unexpected failures. Use with/async with for files, connections, sessions, transactions and cleanup. Separate synchronous and asynchronous I/O; avoid blocking event loop, use structured task ownership, timeout and cancellation propagation; cancel/await spawned tasks and re-raise CancelledError after cleanup. Validate config on startup; inject secrets and use structured logging with sanitized metadata. Do not rely on interpreter exit for cleanup.

Illustrative, unexecuted:
```python
async def get_profile(repo: ProfileRepository, principal: Principal,
                      profile_id: str) -> Profile:
    try:
        return await repo.get_authorized(principal, profile_id)
    except ProfileMissing as exc:
        raise NotFound("profile") from exc
```
Types/exceptions are illustrative; get_authorized must enforce resource scope in the owning service/query. Use parameterized SQL, explicit transaction context, rollback on failure and engine-specific error mapping. API schemas are distinct from persistence. Do not pass session objects across inappropriate task/thread boundaries.

## Verification
Use approved unittest/pytest runner, parameterized cases, isolated fixtures and async cancellation tests. Candidate formatter/lint/type checker (ruff, mypy or alternatives) selected per spec. Run applicable tests under the [testing standard](../engineering/testing-standard.md), including required real-engine checks, and check imports, lock/dependency vulnerabilities and build reproducibility; examples not executed. See [common](common-standard.md), [references](../references.md).

## Review profile

Apply the relevant checks to author self-review and external review of Python changes. Use the actual supported interpreter, dependency versions, framework and execution model. Do not mechanically transfer Go patterns to Python. Runtime/domain contracts remain authoritative.

| ID | Review focus and expected verification | Reference |
| --- | --- | --- |
| PYR-01 | Cohesive modules, stable public imports, package boundaries, no accidental import-time side effects or unnecessary abstraction. | [PEP 8](https://peps.python.org/pep-0008/), [Packaging guide](https://packaging.python.org/en/latest/) |
| PYR-02 | Appropriate types and public API annotations, explicit optionality, runtime validation of untrusted data; type hints are not runtime enforcement. | [typing](https://docs.python.org/3/library/typing.html) |
| PYR-03 | Mutable defaults, shared/class state, aliasing, equality/identity, default evaluation and closure capture; avoid accidental shared state. | [Python control flow](https://docs.python.org/3/tutorial/controlflow.html), [language reference](https://docs.python.org/3/reference/) |
| PYR-04 | Specific exception handling, preserve causes and unexpected failures, avoid broad catch-and-ignore and misleading success. | [Errors and exceptions](https://docs.python.org/3/tutorial/errors.html), PEP 8 |
| PYR-05 | Await correctness; avoid blocking I/O on event loops, use appropriate sync/async boundaries, timeout and cancellation propagation. | [asyncio tasks](https://docs.python.org/3/library/asyncio-task.html) |
| PYR-06 | Own spawned tasks, threads and processes; bounded concurrency, cleanup and observed exceptions; do not swallow cancellation, verify shared-state safety for the selected runtime. | asyncio tasks, [threading](https://docs.python.org/3/library/threading.html) |
| PYR-07 | Use suitable context managers and explicit resource ownership for files, clients, sessions, generators and connections; check cleanup on exception/cancellation. | [contextlib](https://docs.python.org/3/library/contextlib.html) |
| PYR-08 | Parameterized queries, appropriate session and transaction ownership, rollback/commit error handling, no unsafe cross-task session use; verify actual engine/adapter behavior and domain authorization. | Adopted database and adapter contracts, [DB-API PEP 249](https://peps.python.org/pep-0249/) where applicable |
| PYR-09 | Validate trust boundaries, untrusted deserialization, subprocess/shell inputs, paths, credentials and authorization; avoid unsafe dynamic execution. | [Python security considerations](https://docs.python.org/3/library/security_warnings.html), [subprocess](https://docs.python.org/3/library/subprocess.html), adopted security standards |
| PYR-10 | Verify actual API/import availability, package identity and provenance, reviewed dependencies, application lock/build metadata or compatible library constraints. | Packaging guide, [AI-generated code profile](../engineering/ai-generated-code-review-profile.md) when applicable |
| PYR-11 | Meaningful tests, negative/edge cases, regression, fixture isolation, async cancellation and real dependencies; do not over-mock required behavior. | [unittest](https://docs.python.org/3/library/unittest.html), adopted testing standard |
| PYR-12 | Verify selected interpreter support, packaging/build/install and public compatibility in relevant environments, including version-dependent typing and async APIs. | Packaging guide, Python language reference, applicable version documentation |

### Verification selection

Use the adopted formatter/linter, type checker where selected, test runner and build/installation checks; verify dependencies and actual API behavior in the approved environment. Ruff, mypy, pytest and pip-audit are candidate tools, not newly imposed dependencies. Run targeted async, cancellation, concurrency, security, boundary and real-engine tests when the changed behavior requires them. Static typing does not validate external runtime input, and a lint or scan pass is not proof of correctness. Record actual scope, tool versions, commands, evidence and limitations; required unavailable checks are NOT TESTED, not N/A. Do not adopt a new interpreter, ORM, packaging tool or framework through this profile.

The references establish language behavior, practice guidance and verification mechanisms; project-specific mandatory gates and rule IDs are local adaptations. Verify documentation against the selected Python version (for example, TaskGroup is available from Python 3.11).
