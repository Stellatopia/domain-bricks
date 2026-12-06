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
Use approved unittest/pytest runner, parameterized cases, isolated fixtures and async cancellation tests. Candidate formatter/lint/type checker (ruff, mypy or alternatives) selected per spec. Run unit/contract/real-engine tests, check imports, lock/dependency vulnerabilities and build reproducibility; examples not executed. See [common](common-standard.md), [references](../references.md).

## Review profile

Apply to self-review and external review when Python is selected. Inspect mutable defaults, shared state, runtime validation at untrusted boundaries, exception scope and chaining, await correctness, blocking I/O in event loops, structured task ownership, timeout/cancellation and context-manager cleanup. Verify authorization, transaction/session lifetime and actual engine behavior. Inspect untrusted deserialization, subprocess argument handling, dependency provenance, lock/version consistency and real import/API availability. Check test fixture isolation, mocks versus real dependencies and negative cases. Use the adopted formatter, lint/type checker, test runner and dependency/security checks (candidate Ruff, mypy, pytest, pip-audit); record scope, versions and limitations. A type checker does not prove runtime input validity. See [Python asyncio tasks](https://docs.python.org/3/library/asyncio-task.html) and [PEP 8](https://peps.python.org/pep-0008/).
