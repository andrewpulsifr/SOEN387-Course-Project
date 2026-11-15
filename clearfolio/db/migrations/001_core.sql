-- Migration 1: identities, groups, portfolios, proposals and the ledger.
-- Course: Ch. 6 001_initial.sql, child rows with their own primary keys that
-- reference a parent. Composite foreign keys keep every child in its
-- proposal's group. Money is integer cents.

CREATE TABLE users (
    id BIGSERIAL PRIMARY KEY,
    subject TEXT NOT NULL UNIQUE CHECK (subject <> '')
);

CREATE TABLE groups (
    id BIGSERIAL PRIMARY KEY,
    name TEXT NOT NULL CHECK (name <> '')
);

CREATE TABLE memberships (
    group_id BIGINT NOT NULL REFERENCES groups (id),
    user_id BIGINT NOT NULL REFERENCES users (id),
    role TEXT NOT NULL CHECK (role IN ('member', 'approver')),
    PRIMARY KEY (group_id, user_id)
);

-- One portfolio per group, so the group id is its key.
CREATE TABLE portfolios (
    group_id BIGINT PRIMARY KEY REFERENCES groups (id),
    cash_cents BIGINT NOT NULL CHECK (cash_cents >= 0),
    version INTEGER NOT NULL DEFAULT 0 CHECK (version >= 0)
);

CREATE TABLE holdings (
    group_id BIGINT NOT NULL REFERENCES portfolios (group_id),
    security_id TEXT NOT NULL CHECK (char_length(security_id) BETWEEN 1 AND 32),
    quantity BIGINT NOT NULL CHECK (quantity >= 0),
    PRIMARY KEY (group_id, security_id)
);

CREATE TABLE proposals (
    id BIGSERIAL PRIMARY KEY,
    group_id BIGINT NOT NULL REFERENCES groups (id),
    side TEXT NOT NULL CHECK (side IN ('BUY', 'SELL')),
    security_id TEXT NOT NULL CHECK (char_length(security_id) BETWEEN 1 AND 32),
    quantity BIGINT NOT NULL CHECK (quantity > 0),
    state TEXT NOT NULL DEFAULT 'DRAFT' CHECK (state IN ('DRAFT', 'COMMITTED')),
    draft_version INTEGER NOT NULL CHECK (draft_version >= 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (group_id, id)
);

-- A transaction keeps its own id; UNIQUE (proposal_id) is the milestone
-- backstop against committing one proposal twice (D-0022).
CREATE TABLE ledger_transactions (
    id BIGSERIAL PRIMARY KEY,
    group_id BIGINT NOT NULL,
    proposal_id BIGINT NOT NULL,
    side TEXT NOT NULL CHECK (side IN ('BUY', 'SELL')),
    security_id TEXT NOT NULL CHECK (char_length(security_id) BETWEEN 1 AND 32),
    quantity BIGINT NOT NULL CHECK (quantity > 0),
    price_cents BIGINT NOT NULL CHECK (price_cents > 0),
    amount_cents BIGINT NOT NULL CHECK (amount_cents = quantity * price_cents),
    portfolio_version INTEGER NOT NULL CHECK (portfolio_version >= 1),
    committed_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (proposal_id),
    FOREIGN KEY (group_id, proposal_id) REFERENCES proposals (group_id, id)
);
