-- One current verdict per independent approver; keyed outcomes retain past responses.
CREATE TABLE proposal_reviews (
    proposal_id BIGINT NOT NULL REFERENCES proposals (id),
    reviewer TEXT NOT NULL REFERENCES users (subject),
    verdict TEXT NOT NULL CHECK (verdict IN ('APPROVE', 'REQUEST_CHANGES')),
    reason TEXT CHECK (char_length(reason) BETWEEN 1 AND 500 AND reason ~ '\S'),
    PRIMARY KEY (proposal_id, reviewer),
    CHECK (verdict <> 'REQUEST_CHANGES' OR reason IS NOT NULL)
);
