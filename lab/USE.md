# Internal registry and typed record example

An opt-in, local, single-owner application for #22, #23, #34 and the field and approval trials. A loopback HTTP service owns tool definitions and approval state. Its clients never open the store. Local maintenance commands require filesystem ownership. The operator can switch between test identities on this machine. These identities test the protocol and do not isolate users with shared filesystem access.

Use Python 3.12 and install the dependencies in approval/requirements.txt in an isolated environment. Set the variables below in each terminal with a fresh private directory. Use synthetic data only.

```bash
export REGISTRY="$HOME/registry-local"
bricks() {
    python3 -B lab/bricks.py --home "$REGISTRY" --port 17891 "$@"
}
bricks init
bricks serve
```

In the second terminal try the following commands.

```bash
bricks list inventory
bricks get inventory.lookup 1
bricks policy reader inventory.lookup invoke deny
bricks policy reader inventory.lookup invoke unblock
bricks fields limit 100
bricks fields site west
bricks fields item order1 west 23 high
bricks fields edit order1 west 24 low
bricks fields query or 0 50 0 10
bricks fields get order1
bricks fields delete order1
```

Create a UTF-8 JSON file change.json by copying a definition from catalog.json and changing its warehouse or queue. Omit the version field. The current version is a separate precondition.

```bash
bricks --subject writer propose change.json 1
bricks --subject reviewer history inventory.lookup
bricks --subject reviewer decide PROPOSAL_ID approved
bricks revisions inventory.lookup
bricks get inventory.lookup 1
bricks list inventory
```

The proposal API rejects unknown keys and takes identities from bearer capabilities. Approval runs the state transition in publication-policy.json under the same write transaction as the immutable insert, audit row and decision. The definition content hash is computed using sorted keys, ASCII escaping and compact JSON. The current pointer is a view over the latest committed version. Only that version is eligible to invoke. Older stores without release metadata retain historical definitions without inventing backdated attribution. Reviewers can see change proposals for their assigned tools. Reader access requires discover and read, plus invoke for execution. Explicit blocks override grants. A revoked reader cannot recover a hidden version or its digest. A grant does not clear an explicit deny.

Restart the service without init to check persistence. For a new ID, grant publish and approve separately with local policy commands before proposing version zero. Creating a new ID does not add an executable adapter. Use the field example separately to test required fields, typed limits, references, revisions, filters, numeric order and bounded pages. Its local file has a separate lifecycle from the Registry. The PostgreSQL historical replay and Go policy tests in approval are separate checks.

Run `PYTHONPATH=lab:lab/approval:lab/fields python3 -B -m pytest -q lab/test_publishing.py`. Use a new database for each test. The cases cover two competing approvals, self-review, stale or revoked writers, inactive releases, authority checks before counting, and independent HTTP requests. Stop the service before archiving its private directory. Do not publish token files or the database.

## Replaying a committed decision

A reviewer can consume a decision in the recent proposal history without publishing it again:

```bash
bricks --subject reviewer history inventory.lookup
bricks --subject reviewer replay inventory.lookup PROPOSAL_ID 3 3
bricks --subject reviewer replay inventory.lookup PROPOSAL_ID 1
bricks --subject reviewer replay inventory.lookup PROPOSAL_ID 2
bricks --subject reviewer replay inventory.lookup PROPOSAL_ID
```

Use a decided proposal from the most recent 100 entries for that tool. With a fresh receipt directory the latest state is already known after the first call, while ordered local action counts are 0, 1, 3 and 3. Submitting an empty sequence replays the full history. Step 1 is submission. Steps 2 and 3 represent policy review and the decision from the same committed transition. They share the reviewer and time. The reviewed step is derived, not a separate action by another person. Only local receipts are recorded, with no new decision, notification or external side effect. The current approval grant is checked before and after access. As with tokens, keep receipt files private.
