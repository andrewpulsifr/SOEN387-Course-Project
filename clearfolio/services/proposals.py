"""Protocol-free proposal use cases through an injected repository (Ch. 5)."""

from clearfolio.db.errors import DatabaseUnavailable, TransactionDeadlocked
from clearfolio.domain import InfeasibleTrade, Trade, apply_trade
from clearfolio.services.errors import (
    Forbidden, InvalidTrade, NotFound, ServiceUnavailable, TradeConflict,
)
from clearfolio.services.keyed_commands import run_command


class ProposalService:
    def __init__(self, repository, fixture):
        self.repository = repository
        self.fixture = fixture

    def draft(self, group_id, subject, terms, *, key=None, method="POST", path="", raw_body=b""):
        try:
            with self.repository.session() as session:
                self._authorize(session, group_id, subject)
                if (terms["securityId"] not in self.fixture.prices_cents
                        or terms["quantity"] > 2**63 - 1):
                    # Schema-valid, but not representable as a stored whole-share trade.
                    raise InvalidTrade()
                def create():
                    row = session.draft(group_id, subject, terms["side"], terms["securityId"],
                                        int(terms["quantity"]))
                    if row is None:
                        raise NotFound()
                    return _proposal(row)

                result, conflict = run_command(session, group_id, subject, create,
                                              key=key, method=method, path=path, raw_body=raw_body)
            if conflict is not None:
                raise conflict
            return result
        except DatabaseUnavailable:
            raise ServiceUnavailable() from None

    def read(self, group_id, proposal_id, subject):
        try:
            with self.repository.session(read_only=True) as session:
                self._authorize(session, group_id, subject)
                row = session.load(group_id, proposal_id)
                if row is None:
                    raise NotFound()
                return _proposal(row, session.scenario_summaries(group_id, proposal_id),
                                 session.reviews(proposal_id))
        except DatabaseUnavailable:
            raise ServiceUnavailable() from None

    def receipt(self, group_id, proposal_id, subject):
        try:
            with self.repository.session(read_only=True) as session:
                self._authorize(session, group_id, subject)
                proposal = session.load(group_id, proposal_id)
                if proposal is None or _proposal(proposal)["state"] != "COMMITTED":
                    raise NotFound()
                saved = session.receipt(group_id, proposal_id)
                if saved is None:
                    raise NotFound()
                return {"receipt": saved[0], "scenarioId": saved[1]}
        except DatabaseUnavailable:
            raise ServiceUnavailable() from None

    def revisions(self, group_id, proposal_id, subject):
        try:
            with self.repository.session(read_only=True) as session:
                self._authorize(session, group_id, subject)
                row = session.load(group_id, proposal_id)
                if row is None:
                    raise NotFound()
                revisions = []
                for revision, side, security, quantity in session.revisions(proposal_id):
                    revisions.append({
                        "revision": revision, "side": side, "securityId": security,
                        "quantity": quantity,
                        "scenarios": _summaries(group_id, session.scenario_summaries(
                            group_id, proposal_id, revision)),
                        "reviews": [_review(r) for r in session.review_history(proposal_id, revision)],
                    })
                return {"proposal": _proposal(row, session.scenario_summaries(group_id, proposal_id),
                                              session.reviews(proposal_id)),
                        "currentRevision": row[-1], "revisions": revisions}
        except DatabaseUnavailable:
            raise ServiceUnavailable() from None

    def revise(self, group_id, proposal_id, subject, terms, *, key=None, method="POST",
               path="", raw_body=b""):
        from clearfolio.validation import validate_revision_request

        try:
            with self.repository.session() as session:
                self._authorize_commit(session, group_id, proposal_id, subject)
                validate_revision_request(terms, key)
                result, conflict = run_command(
                    session, group_id, subject,
                    lambda: self._revise(session, group_id, proposal_id, terms),
                    key=key, method=method, path=path, raw_body=raw_body, status_code=200,
                )
            if conflict is not None:
                raise conflict
            return result
        except DatabaseUnavailable:
            raise ServiceUnavailable() from None

    def _revise(self, session, group_id, proposal_id, terms):
        # A bound key must replay or mismatch before trade eligibility. For a
        # new key, InvalidTrade escapes the unit of work and rolls its claim back.
        if terms["securityId"] not in self.fixture.prices_cents or terms["quantity"] > 2**63 - 1:
            raise InvalidTrade()
        row = session.lock_proposal(group_id, proposal_id)
        revision = _open_revision(row, terms["expectedRevision"])
        proposal = _proposal(row)
        trade = {"side": terms["side"], "securityId": terms["securityId"],
                 "quantity": int(terms["quantity"])}
        if any(proposal[field] != value for field, value in trade.items()):
            revision += 1
            session.revise(proposal_id, revision, trade["side"], trade["securityId"], trade["quantity"])
        return {"proposalId": proposal_id, "revision": revision, **trade}

    def authorize_list(self, group_id, subject):
        """Check collection visibility before the HTTP layer validates filters."""
        try:
            with self.repository.session(read_only=True) as session:
                self._authorize(session, group_id, subject)
        except DatabaseUnavailable:
            raise ServiceUnavailable() from None

    def list(self, group_id, subject, *, author=False, awaiting=False):
        try:
            with self.repository.session(read_only=True) as session:
                self._authorize(session, group_id, subject)
                proposals = []
                for row in session.list(group_id):
                    proposal_id = row[0]
                    reviews = session.reviews(proposal_id)
                    proposal = _proposal(row, session.scenario_summaries(group_id, proposal_id), reviews)
                    if author and proposal["author"] != subject:
                        continue
                    if awaiting:
                        ready = any(s[1] == "READY" for s in session.scenario_summaries(
                            group_id, proposal_id, row[-1]))
                        approved = any(r[1] == subject and r[2] == "APPROVE" and r[4] == row[-1]
                                       for r in reviews)
                        if not _awaiting(proposal, subject, ready, approved):
                            continue
                    proposals.append({k: v for k, v in proposal.items()
                                      if k not in {"reviews", "scenarios"}})
                return {"proposals": proposals}
        except DatabaseUnavailable:
            raise ServiceUnavailable() from None

    def request_scenario(self, group_id, proposal_id, subject, *, key=None,
                         method="POST", path="", raw_body=b"", request_id="", expected_revision=None):
        try:
            with self.repository.session() as session:
                self._authorize(session, group_id, subject)
                if session.load(group_id, proposal_id) is None:
                    raise NotFound()
                response_headers = {"X-Request-ID": request_id}
                result, conflict = run_command(
                    session, group_id, subject,
                    lambda: self._admit_scenario(session, group_id, proposal_id, subject,
                                                 request_id, expected_revision),
                    key=key, method=method, path=path, raw_body=raw_body,
                    status_code=202, response_headers=response_headers,
                )
                saved_headers = session.response_headers or response_headers
            if conflict is not None:
                raise conflict
            return AcceptedScenario(result, saved_headers)
        except DatabaseUnavailable:
            raise ServiceUnavailable() from None

    def _admit_scenario(self, session, group_id, proposal_id, subject, request_id, expected_revision):
        # The same lock used by Apply protects cash, version AND holdings across
        # these READ COMMITTED statements. No provider or risk work occurs here.
        portfolio = session.lock_portfolio(group_id)
        row = session.lock_proposal(group_id, proposal_id)
        revision = _open_revision(row, expected_revision)
        proposal = _proposal(row)
        cash, version, positions = portfolio
        holdings = dict(positions)
        trade = Trade(proposal["side"], proposal["securityId"], proposal["quantity"])
        try:
            _, proposed_holdings = apply_trade(cash, holdings, trade, self.fixture)
        except InfeasibleTrade as exc:
            raise TradeConflict(exc.outcome.value) from None
        metadata = {
            "proposalId": proposal_id, "portfolioVersion": version,
            "valuationDate": self.fixture.valuation_date.isoformat(),
            "dateRange": {"start": self.fixture.dates[0].isoformat(),
                          "end": self.fixture.dates[-1].isoformat()},
            "fixtureVersion": self.fixture.version, "calculationVersion": "fixed-weight-v1",
            "observationCount": len(self.fixture.dates) - 1,
            "units": "daily decimal historical observations",
        }
        securities = holdings.keys() | proposed_holdings.keys() | {trade.security_id}
        inputs = {"cashCents": cash, "holdings": holdings, "side": trade.side,
                  "securityId": trade.security_id, "quantity": trade.quantity,
                  "subject": subject, "requestId": request_id, "metadata": metadata,
                  "proposalRevision": revision,
                  "expectedDates": [day.isoformat() for day in self.fixture.dates],
                  "valuationPrices": {security: self.fixture.valuation_price_cents(security)
                                      for security in sorted(securities)}}
        scenario_id = session.enqueue_scenario(group_id, proposal_id, version, inputs)
        return {"scenarioId": scenario_id, "statusUrl": _status_url(group_id, scenario_id)}

    def read_scenario(self, group_id, scenario_id, subject):
        try:
            with self.repository.session(read_only=True) as session:
                self._authorize(session, group_id, subject)
                result = session.scenario(group_id, scenario_id)
                if result is None:
                    raise NotFound()
                return {"scenarioId": scenario_id, **result}
        except DatabaseUnavailable:
            raise ServiceUnavailable() from None

    def authorize_review(self, group_id, proposal_id, subject):
        """Reject invisible targets and ineligible reviewers before HTTP input parsing."""
        try:
            with self.repository.session(read_only=True) as session:
                self._authorize_review(session, group_id, proposal_id, subject)
        except DatabaseUnavailable:
            raise ServiceUnavailable() from None

    def review(self, group_id, proposal_id, subject, terms, *, key=None, method="POST",
               path="", raw_body=b""):
        from clearfolio.validation import validate_review_request

        try:
            with self.repository.session() as session:
                self._authorize_review(session, group_id, proposal_id, subject)
                validate_review_request(terms, key)
                result, conflict = run_command(
                    session, group_id, subject,
                    lambda: self._record_review(session, group_id, proposal_id, subject, terms),
                    key=key, method=method, path=path, raw_body=raw_body, status_code=200,
                )
            if conflict is not None:
                raise conflict
            return result
        except DatabaseUnavailable:
            raise ServiceUnavailable() from None

    def _authorize_review(self, session, group_id, proposal_id, subject):
        self._authorize(session, group_id, subject)
        row = session.load(group_id, proposal_id)
        if row is None:
            raise NotFound()
        author = _proposal(row)["author"]
        # Legacy proposals have no actor against which to check independence.
        if author == subject:
            raise Forbidden()

    def _record_review(self, session, group_id, proposal_id, subject, terms):
        row = session.lock_proposal(group_id, proposal_id)
        if row is None:
            raise NotFound()
        revision = _open_revision(row, terms.get("expectedRevision"))
        if not any(status == "READY" for _, status, _ in
                   session.scenario_summaries(group_id, proposal_id, revision)):
            raise TradeConflict("SCENARIO_NOT_READY")
        return _review(session.save_review(proposal_id, subject, terms["verdict"],
                                           terms.get("reason"), revision))

    def authorize_commit(self, group_id, subject, proposal_id):
        """Authorize before the HTTP layer parses a possibly malformed request."""
        try:
            with self.repository.session(read_only=True) as session:
                self._authorize_commit(session, group_id, proposal_id, subject)
        except DatabaseUnavailable:
            raise ServiceUnavailable() from None

    def commit(self, group_id, proposal_id, subject, terms, *, key, method, path, raw_body):
        # Each abort rolls back the key claim and every trade write. Reauthorize,
        # reclaim and re-read in a fresh READ COMMITTED unit of work each time.
        for _ in range(3):
            try:
                return self._commit_once(group_id, proposal_id, subject, terms,
                                         key=key, method=method, path=path, raw_body=raw_body)
            except TransactionDeadlocked:
                continue
        raise ServiceUnavailable()

    def _commit_once(self, group_id, proposal_id, subject, terms, *, key, method, path, raw_body):
        try:
            with self.repository.session() as session:
                # Recheck current membership and ownership in the command transaction.
                self._authorize_commit(session, group_id, proposal_id, subject)
                # Schema-valid references must fit the stored BIGINT scenario
                # ID and INTEGER version before a command can bind its key.
                if terms["scenarioId"] > 2**63 - 1 or terms["expectedVersion"] > 2**31 - 1:
                    raise InvalidTrade()
                result, conflict = run_command(
                    session, group_id, subject,
                    lambda: self._commit_trade(session, group_id, proposal_id, terms),
                    key=key, method=method, path=path, raw_body=raw_body,
                )
            if conflict is not None:
                raise conflict
            return result
        except DatabaseUnavailable:
            raise ServiceUnavailable() from None

    def _commit_trade(self, session, group_id, proposal_id, terms):
        portfolio = session.lock_portfolio(group_id)
        row = session.lock_proposal(group_id, proposal_id)
        if row is None:
            raise NotFound()
        proposal = _proposal(row)
        cash, version, positions = portfolio
        # Accepted design steps 4-8: all mutable checks occur under the lock.
        revision = _open_revision(row, terms.get("expectedRevision"))
        reviews = session.reviews(proposal_id)
        if any(row[2] == "REQUEST_CHANGES" for row in reviews):
            raise TradeConflict("CHANGES_REQUESTED")
        if not any(row[2] == "APPROVE" and row[4] == revision for row in reviews):
            raise TradeConflict("APPROVAL_REQUIRED")
        if terms["expectedVersion"] != version:
            raise TradeConflict("STALE_PORTFOLIO", current_version=version)
        scenario = session.scenario_for_commit(group_id, terms["scenarioId"])
        if scenario is None or scenario[0] != proposal_id or scenario[3] != revision:
            raise TradeConflict("SCENARIO_MISMATCH")
        if scenario[1] != "READY":
            raise TradeConflict("SCENARIO_NOT_READY")
        if scenario[2] != version:
            raise TradeConflict("STALE_SCENARIO")
        trade = Trade(proposal["side"], proposal["securityId"], proposal["quantity"])
        try:
            new_cash, new_holdings = apply_trade(cash, dict(positions), trade, self.fixture)
        except InfeasibleTrade as exc:
            raise TradeConflict(exc.outcome.value) from None
        transaction_id = session.record_trade(
            group_id, proposal_id, terms["scenarioId"], trade,
            self.fixture.valuation_price_cents(trade.security_id), version + 1,
        )
        session.save_commit(group_id, proposal_id, new_cash, new_holdings, version + 1)
        return {"transactionId": transaction_id, "proposalId": proposal_id,
                "portfolioVersion": version + 1, "cashCad": _money(new_cash),
                "holdings": [{"securityId": security, "quantity": new_holdings[security]}
                             for security in sorted(new_holdings)]}

    def _authorize_commit(self, session, group_id, proposal_id, subject):
        self._authorize(session, group_id, subject)
        row = session.load(group_id, proposal_id)
        if row is None:
            raise NotFound()
        # Historical targets have no actor to authorize. Any current member
        # may receive the generic key refusal or the legacy business conflict;
        # neither path executes a trade or returns an unowned stored outcome.
        author = _proposal(row)["author"]
        if author is not None and author != subject:
            raise Forbidden()

    @staticmethod
    def _authorize(session, group_id, subject):
        role = session.membership_role(group_id, subject)
        # Legacy database spellings retain Write semantics during deployment.
        if role not in {"member", "approver", "write"}:
            raise NotFound()
        return role


def _awaiting(proposal, subject, ready, approved):
    return (proposal["author"] is not None
            and proposal["author"] != subject and proposal["state"] == "DRAFT"
            and ready and not approved)


def _open_revision(row, expected):
    """Mutable command gates; call only after locking and after replay lookup."""
    if row is None:
        raise NotFound()
    proposal = _proposal(row)
    if proposal["state"] == "COMMITTED":
        raise TradeConflict("PROPOSAL_ALREADY_COMMITTED")
    if proposal["author"] is None:
        raise TradeConflict("PROPOSAL_AUTHOR_UNKNOWN")
    revision = row[-1]
    if expected is None:
        if revision != 1:
            raise TradeConflict("REVISION_REQUIRED")
    elif expected != revision:
        raise TradeConflict("STALE_REVISION")
    return revision


def _review(row):
    return dict(zip(("proposalId", "reviewer", "verdict", "reason"), row))


def _proposal(row, scenarios=(), reviews=()):
    proposal_id, group_id, side, security_id, quantity, state, draft_version, author, revision = row
    summaries = _summaries(group_id, scenarios)
    verdicts = [_review(review) for review in reviews]
    status = ("CHANGES_REQUESTED" if any(r["verdict"] == "REQUEST_CHANGES" for r in verdicts)
              else "APPROVED" if any(r[2] == "APPROVE" and r[4] == revision for r in reviews)
              else "UNREVIEWED")
    return {"proposalId": proposal_id, "groupId": group_id, "side": side,
            "securityId": security_id, "quantity": quantity, "state": state,
            "draftVersion": draft_version, "author": author, "scenarios": summaries,
            "latestScenario": summaries[0] if summaries else None,
            "reviews": verdicts, "reviewStatus": status}


def _summaries(group_id, scenarios):
    return [{"scenarioId": scenario_id, "status": status, "portfolioVersion": version,
             "statusUrl": _status_url(group_id, scenario_id)}
            for scenario_id, status, version in scenarios]


def _status_url(group_id, scenario_id):
    return f"/groups/{group_id}/scenarios/{scenario_id}"


def _money(cents):
    return f"{cents // 100}.{cents % 100:02d}"


class AcceptedScenario(dict):
    def __init__(self, body, headers):
        super().__init__(body)
        self.headers = headers
