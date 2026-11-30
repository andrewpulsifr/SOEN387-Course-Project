"""Key claims and business outcomes share the caller's command transaction."""

from hashlib import sha256

from clearfolio.services.errors import TradeConflict


def run_command(session, group_id, subject, command, *, key, method, path, raw_body,
                status_code=201, response_headers=None):
    """Return (body, conflict); raise the conflict only after the session commits.

    Authorization, visibility and input checks belong before this call. Other
    exceptions escape so the session rolls back both the claim and the command.
    """
    if key is not None:
        request_hash = sha256(raw_body).hexdigest()
        stored = session.claim_key(group_id, key, method, path, request_hash, subject)
        if stored is not None:
            old_method, old_path, old_hash, is_conflict, body, owner, legacy = stored
            if legacy or (owner, old_method, old_path, old_hash) != (
                    subject, method, path, request_hash):
                raise TradeConflict("IDEMPOTENCY_KEY_REUSED")
            conflict = TradeConflict(body["code"], body.get("currentVersion"),
                                     stored_body=body) if is_conflict else None
            return body, conflict
    try:
        body = command()
    except TradeConflict as conflict:
        if key is not None:
            session.save_outcome(group_id, key, conflict.body, conflict=True)
        return conflict.body, conflict
    if key is not None:
        session.save_outcome(group_id, key, body, status_code=status_code,
                             response_headers=response_headers)
    return body, None
