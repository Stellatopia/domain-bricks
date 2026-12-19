# API contract

Use the relevant sections as part of the owning living specification or as a linked authoritative contract; avoid duplicating behavior definitions. Record execution-specific evidence in the associated Issue or PR.

Interface name/version, use case/requirement, owning module, transport:
Method/operation ID, path or signature, request/response types, media types and examples:
Versioned OpenAPI path (HTTP), format patch version, contract version, validation tool and approved baseline:
Authentication, authorized principal/resource scope, input allowlist:
Validation, expected version/ETag, idempotency scope/fingerprint:
Filter/sort/page bounds and stable ordering:
Side effects, transaction and domain invariant:
| Outcome | Stable error/status | Retry / recovery | Safe details |
| --- | --- | --- | --- |
| stale version | conflict / 412 with If-Match | re-read and request approval | correlation ID |

Problem type/status/extensions, required HTTP headers, retry and transport failures:
Compatibility/deprecation, previous supported contract, timeout/cancel, audit/redaction:
Contract tests including negative authorization, malformed request, stale version and replay; evidence:
See [API](../interfaces/api-standard.md), [errors](../interfaces/error-handling-standard.md) and [module integration](../interfaces/module-integration-standard.md).
