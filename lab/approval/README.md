# Configured approval transition

The Python and Go libraries evaluate one event against immutable JSON. The caller owns
authorization, durable state, transaction boundaries and business actions. Both use
`review.json` and the literal results in `vectors.json`. No state is stored by the evaluator.

Start with `initialize(raw)` / `Initialize(raw)`. Submit a draft with
`{"resource.item_count":2}`, then fire review with `{"resource.score":80}`.
The result is approved at revision 1. Changing both comparison thresholds to 90
and the revision to 2 returns rejected at revision 2. An already approved claim
cannot be reviewed again. An explicit stay is allowed. The comparison operators
are eq/ne for like-typed strings, booleans and signed integers, plus lt/le/gt/ge
for integers in [-1000000, 1000000]. Policy revisions are independently limited to 1 through
2147483647 to match the example consumer. Each JSON condition value is limited
to 4096 received UTF-8 bytes. Count escapes and internal whitespace exactly
as sent, excluding the field name and whitespace outside the value. Both
suites use `condition_sizes.json` and `revision_cases.json` at the boundaries.
Use Go int, int64 or json.Number for integer facts. Each enabled edge
is tested once before a private native transition. Refusals return no new state.
Cancellation in Go is cooperative. Python calls are synchronous.

In a disposable environment install the pinned Python dependencies and pytest.
From this directory run

```sh
python -m pip install --require-hashes -r requirements.txt
PYTHONPATH=. python -m pytest -q
(cd native && go mod verify && go test -race -count=1 ./... && go vet ./...)
```

For the consumer check install psycopg 3 and set APPROVAL_TEST_DSN to a dedicated
PostgreSQL database named approval_test on 127.0.0.1 with schema creation allowed.
The two smoke tests otherwise skip. Each test uses its own disposable schema.
Only the synthetic example in consumer.py knows the table layout. It locks the row,
checks state and trusted facts, persists the transition and decision atomically,
and returns after commit. The tests use an independent observer, force a deferred
constraint violation at commit and race two reviewers. The Go adapter has no SQL
driver. Database evidence here covers the Python example only.

The immutable input is pinned per call. Persistent configuration management,
static graph analysis, external effects and delivery deduplication are separate.
The transaction does not publish events or invoke a remote service.
