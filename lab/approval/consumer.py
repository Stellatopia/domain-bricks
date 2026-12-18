"""Synthetic PostgreSQL consumer of the synchronous policy. No external actions."""

from policy import Refusal, evaluate


def review(connection, claim_id, definition):
    """Caller authorizes the operation. Return success only after the outer commit."""
    if not connection.autocommit or connection.info.transaction_status != 0:
        raise ValueError("requires an idle autocommit connection")
    with connection.transaction():
        row = connection.execute(
            "SELECT state, score FROM claims WHERE id=%s FOR UPDATE", (claim_id,)
        ).fetchone()
        if row is None:
            raise Refusal("invalid_state")
        current, score = row
        state, revision = evaluate(
            definition, current, "review", {"resource.score": score}
        )
        changed = connection.execute(
            "UPDATE claims SET state=%s WHERE id=%s AND state=%s",
            (state, claim_id, current),
        )
        if changed.rowcount != 1:
            raise Refusal("invalid_state")
        connection.execute(
            "INSERT INTO decisions (id, state, revision) VALUES (%s, %s, %s)",
            (claim_id, state, revision),
        )
    return state, revision
