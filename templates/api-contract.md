# API contract

Interface name/version, use case/requirement, owning module, transport:
Method/operation, path or signature, request/response types and examples:
Authentication, authorized principal/resource scope, input allowlist:
Validation, expected version/ETag, idempotency scope/fingerprint:
Filter/sort/page bounds and stable ordering:
Side effects, transaction and domain invariant:
| Outcome | Stable error/status | Retry / recovery | Safe details |
| --- | --- | --- | --- |
| stale version | conflict / 412 with If-Match | re-read and request approval | correlation ID |

Compatibility/deprecation, timeout/cancel, audit/redaction:
Contract tests including negative authorization, malformed request, stale version and replay; evidence:
See [API](../docs/development-kit/api-standard.md).
