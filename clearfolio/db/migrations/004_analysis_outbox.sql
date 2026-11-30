-- Existing READY results are preserved. Request inputs carry the status metadata.
ALTER TABLE scenarios ADD COLUMN capture_intent JSONB;
ALTER TABLE scenarios ADD COLUMN failure JSONB;
ALTER TABLE idempotency_outcomes ADD COLUMN response_headers JSONB NOT NULL DEFAULT '{}';

CREATE TABLE outbox (
    id BIGSERIAL PRIMARY KEY,
    kind TEXT NOT NULL CHECK (kind = 'analyze'),
    scenario_id BIGINT NOT NULL REFERENCES scenarios(id),
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'done', 'dead')),
    phase TEXT NOT NULL DEFAULT 'processing' CHECK (phase IN ('processing', 'compensating')),
    attempts INTEGER NOT NULL DEFAULT 0 CHECK (attempts BETWEEN 0 AND 3),
    void_attempts INTEGER NOT NULL DEFAULT 0 CHECK (void_attempts BETWEEN 0 AND 3),
    original_reason TEXT,
    dead_letter JSONB,
    next_attempt_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (kind, scenario_id)
);
CREATE INDEX outbox_due ON outbox (next_attempt_at, id) WHERE status = 'pending';
