"""Protocol-free proposal use cases through an injected repository (Ch. 5)."""

from clearfolio.db.errors import DatabaseUnavailable
from clearfolio.services.errors import InvalidTrade, NotFound, ServiceUnavailable


class ProposalService:
    def __init__(self, repository, fixture):
        self.repository = repository
        self.fixture = fixture

    def draft(self, group_id, subject, terms):
        try:
            with self.repository.session() as session:
                self._authorize(session, group_id, subject)
                if (terms["securityId"] not in self.fixture.prices_cents
                        or terms["quantity"] > 2**63 - 1):
                    # Schema-valid, but not representable as a stored whole-share trade.
                    raise InvalidTrade()
                row = session.draft(group_id, terms["side"], terms["securityId"],
                                    int(terms["quantity"]))
                if row is None:
                    raise NotFound()
                return _proposal(row)
        except DatabaseUnavailable:
            raise ServiceUnavailable() from None

    def read(self, group_id, proposal_id, subject):
        try:
            with self.repository.session(read_only=True) as session:
                self._authorize(session, group_id, subject)
                row = session.load(group_id, proposal_id)
                if row is None:
                    raise NotFound()
                return _proposal(row)
        except DatabaseUnavailable:
            raise ServiceUnavailable() from None

    @staticmethod
    def _authorize(session, group_id, subject):
        if session.membership_role(group_id, subject) not in {"member", "approver"}:
            raise NotFound()


def _proposal(row):
    proposal_id, group_id, side, security_id, quantity, state, draft_version = row
    return {"proposalId": proposal_id, "groupId": group_id, "side": side,
            "securityId": security_id, "quantity": quantity, "state": state,
            "draftVersion": draft_version, "scenarios": [], "latestScenario": None}
