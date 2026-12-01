-- Expand retained evidence; no existing IDs, inputs, results or outcomes change.
ALTER TABLE proposals ADD COLUMN current_revision INTEGER NOT NULL DEFAULT 1
    CHECK (current_revision > 0);

CREATE TABLE proposal_revisions (
    proposal_id BIGINT NOT NULL REFERENCES proposals (id),
    revision INTEGER NOT NULL CHECK (revision > 0),
    side TEXT NOT NULL CHECK (side IN ('BUY', 'SELL')),
    security_id TEXT NOT NULL CHECK (char_length(security_id) BETWEEN 1 AND 32),
    quantity BIGINT NOT NULL CHECK (quantity > 0),
    PRIMARY KEY (proposal_id, revision)
);
INSERT INTO proposal_revisions (proposal_id, revision, side, security_id, quantity)
    SELECT id, 1, side, security_id, quantity FROM proposals;

-- Defaulted revision 1 also supports old unedited writers during preparation.
CREATE FUNCTION initialize_proposal_revision() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    INSERT INTO proposal_revisions (proposal_id, revision, side, security_id, quantity)
        VALUES (NEW.id, NEW.current_revision, NEW.side, NEW.security_id, NEW.quantity);
    RETURN NEW;
END $$;
CREATE TRIGGER initialize_proposal_revision AFTER INSERT ON proposals
    FOR EACH ROW EXECUTE FUNCTION initialize_proposal_revision();

ALTER TABLE scenarios ADD COLUMN proposal_revision INTEGER NOT NULL DEFAULT 1;
ALTER TABLE scenarios ADD FOREIGN KEY (proposal_id, proposal_revision)
    REFERENCES proposal_revisions (proposal_id, revision);
ALTER TABLE proposal_reviews ADD COLUMN proposal_revision INTEGER NOT NULL DEFAULT 1;
ALTER TABLE proposal_reviews ADD FOREIGN KEY (proposal_id, proposal_revision)
    REFERENCES proposal_revisions (proposal_id, revision);

-- Retain the existing latest-verdict primary key and add an append-only history.
CREATE TABLE proposal_review_history (
    id BIGSERIAL PRIMARY KEY,
    proposal_id BIGINT NOT NULL,
    proposal_revision INTEGER NOT NULL,
    reviewer TEXT NOT NULL REFERENCES users (subject),
    verdict TEXT NOT NULL CHECK (verdict IN ('APPROVE', 'REQUEST_CHANGES')),
    reason TEXT CHECK (char_length(reason) BETWEEN 1 AND 500 AND reason ~ '\S'),
    CHECK (verdict <> 'REQUEST_CHANGES' OR reason IS NOT NULL),
    FOREIGN KEY (proposal_id, proposal_revision)
        REFERENCES proposal_revisions (proposal_id, revision)
);
INSERT INTO proposal_review_history (proposal_id, proposal_revision, reviewer, verdict, reason)
    SELECT proposal_id, 1, reviewer, verdict, reason FROM proposal_reviews ORDER BY proposal_id, reviewer;

CREATE FUNCTION retain_proposal_review() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    INSERT INTO proposal_review_history (proposal_id, proposal_revision, reviewer, verdict, reason)
        VALUES (NEW.proposal_id, NEW.proposal_revision, NEW.reviewer, NEW.verdict, NEW.reason);
    RETURN NEW;
END $$;
CREATE TRIGGER retain_proposal_review AFTER INSERT OR UPDATE ON proposal_reviews
    FOR EACH ROW EXECUTE FUNCTION retain_proposal_review();

CREATE INDEX scenario_revision_evidence ON scenarios (proposal_id, proposal_revision);
CREATE INDEX review_revision_history ON proposal_review_history (proposal_id, proposal_revision, id);
