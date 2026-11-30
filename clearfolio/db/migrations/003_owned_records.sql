-- Preserve milestone records without inventing their authors or key owners.
-- New writes must supply identity; only explicitly legacy rows may omit it.
ALTER TABLE proposals
    ADD COLUMN author_subject TEXT REFERENCES users (subject),
    ADD COLUMN legacy BOOLEAN NOT NULL DEFAULT FALSE;
UPDATE proposals SET legacy = TRUE;
ALTER TABLE proposals ADD CONSTRAINT proposal_author_required
    CHECK (legacy OR author_subject IS NOT NULL);

ALTER TABLE idempotency_outcomes
    ADD COLUMN subject TEXT REFERENCES users (subject),
    ADD COLUMN legacy BOOLEAN NOT NULL DEFAULT FALSE;
UPDATE idempotency_outcomes SET legacy = TRUE;
ALTER TABLE idempotency_outcomes ADD CONSTRAINT outcome_subject_required
    CHECK (legacy OR subject IS NOT NULL);
