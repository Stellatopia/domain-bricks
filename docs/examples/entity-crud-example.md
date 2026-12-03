# Example: Profile CRUD

Reference Example · illustrative/unverified; not an approved schema or executed implementation.

Requirement EX-PROFILE-01: an authenticated principal may read and update their own public display name; administrators require explicit scoped permission. Profile has stable id, principal_id, display_name and version. Update accepts display_name only, validates 1–80 characters and expected version; owner is resolved from trusted identity. Get/list obey resource scope. A role or principal_id update is rejected.

Illustrative HTTP:
```http
PATCH /v1/profiles/p-001
If-Match: "7"
Content-Type: application/json

{"display_name":"Example Curator"}
```
Success 200, new ETag "8"; stale version 412; unauthorized resource per documented 403/404 rule; malformed/forbidden field validation error. Do not trust requester-supplied owner.

Illustrative SQL (MySQL adapter; application checks scope and transaction):
```sql
UPDATE profiles
SET display_name = ?, version = version + 1
WHERE id = ? AND principal_id = ? AND version = ?;
```
Check affected rows; map zero to scoped absent/stale according to contract without leaking existence. Verify: authorized update preserves principal, stale version leaves state unchanged, unauthorized ID not exposed, role mass assignment rejected, two writers only one expected version succeeds. Run real MySQL integration after schema approval. See [CRUD](../development-kit/crud-standard.md).
