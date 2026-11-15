-- Migration 2: scenarios, durable idempotency outcomes and the scenario
-- foreign keys. No outbox table.

-- A scenario preserves its inputs and, once READY, its results (ADR-0006).
CREATE TABLE scenarios (
    id BIGSERIAL PRIMARY KEY,
    group_id BIGINT NOT NULL,
    proposal_id BIGINT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('QUEUED', 'RUNNING', 'READY', 'FAILED')),
    portfolio_version INTEGER NOT NULL CHECK (portfolio_version >= 0),
    inputs JSONB NOT NULL,
    results JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (proposal_id, id),
    FOREIGN KEY (group_id, proposal_id) REFERENCES proposals (group_id, id),
    CHECK ((status = 'READY') = (results IS NOT NULL))
);

-- The scenario a commit used must belong to the committed proposal.
ALTER TABLE ledger_transactions
    ADD COLUMN scenario_id BIGINT NOT NULL,
    ADD FOREIGN KEY (proposal_id, scenario_id) REFERENCES scenarios (proposal_id, id);

-- A key binds one request (method, path, raw-body hash) within its group and
-- stores that request's status and body (ADR-0005). Status and body are
-- empty only while the claiming transaction is still open.
CREATE TABLE idempotency_outcomes (
    id BIGSERIAL PRIMARY KEY,
    group_id BIGINT NOT NULL REFERENCES groups (id),
    idempotency_key TEXT NOT NULL CHECK (idempotency_key ~ '^[A-Za-z0-9_-]{1,128}$'),
    method TEXT NOT NULL,
    path TEXT NOT NULL,
    request_hash TEXT NOT NULL,
    status_code INTEGER CHECK (status_code BETWEEN 100 AND 599),
    response_body JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (group_id, idempotency_key),
    CHECK ((status_code IS NULL) = (response_body IS NULL))
);
