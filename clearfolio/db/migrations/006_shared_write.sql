-- ADR-0012: drafting and independent review share Write permission.
-- Retain legacy spellings as aliases so an older seed/write during deployment
-- does not violate the database constraint. Current code treats all three alike.
ALTER TABLE memberships DROP CONSTRAINT memberships_role_check;
ALTER TABLE memberships ADD CONSTRAINT memberships_role_check
    CHECK (role IN ('member', 'approver', 'write'));
UPDATE memberships SET role = 'write' WHERE role IN ('member', 'approver');
