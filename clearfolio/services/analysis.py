"""Outbox analysis use case; HTTP never invokes this service."""

from dataclasses import dataclass
import json
import logging
import random

from clearfolio.analysis import AnalysisInvalid, calculate, failure_details, validate_aligned
from clearfolio.integrations.prices import ProviderFailure


@dataclass(frozen=True)
class RetryPolicy:
    base: float = 0.5
    factor: float = 2
    cap: float = 4

    def ceiling(self, attempt):
        return min(self.cap, self.base * self.factor ** (attempt - 1))


class AnalysisWorker:
    def __init__(self, repository, provider, *, policy=None, jitter=None):
        self.repository, self.provider = repository, provider
        self.policy = policy or RetryPolicy()
        self.jitter = jitter or (lambda cap: random.uniform(0, cap))

    def run_once(self):
        event = None
        with self.repository.claim() as attempt:
            if attempt is None:
                return False
            scenario = attempt.scenario()
            if scenario["status"] in {"READY", "FAILED"}:
                attempt.close()
            else:
                self.repository.mark_running(attempt.job.scenario_id)
                attempt.alive()
                if attempt.job.phase == "compensating":
                    event = self._compensate(attempt, scenario)
                elif attempt.job.attempts >= 3:
                    attempt.compensate("PROVIDER_UNAVAILABLE")
                else:
                    self._process(attempt, scenario)
        # Emit only after the durable terminal transaction committed.
        if event:
            logging.getLogger("clearfolio.worker").error(json.dumps({"event": "job.failed", **event}))
        return True

    def _process(self, attempt, scenario):
        attempt.count_processing()
        try:
            intent = scenario["capture_intent"]
            if intent is None:
                result = self.prepare(attempt, scenario)
                attempt.alive()
                intent = self.repository.save_intent(
                    attempt.job.scenario_id, scenario["proposal_id"], result)
                if intent is None:
                    raise ProviderFailure("PROPOSAL_ALREADY_COMMITTED")
            attempt.alive()
            status = self.provider.capture(attempt.job.scenario_id)
            attempt.alive()
            if status == "CAPTURED":
                attempt.ready(intent)
            else:
                raise ProviderFailure("HOLD_EXPIRED" if status == "EXPIRED" else "PROVIDER_REJECTED")
        except (ProviderFailure, AnalysisInvalid) as error:
            attempt.alive()
            if isinstance(error, ProviderFailure) and error.retryable and attempt.job.attempts < 3:
                self._retry(attempt, attempt.job.attempts)
            else:
                # No void in this transaction. Reclaim observes the committed
                # phase/reason/count before making its first compensating call.
                attempt.compensate(error.reason)

    def _compensate(self, attempt, scenario):
        job = attempt.job
        intent = scenario["capture_intent"]
        if job.void_attempts < 3:
            attempt.count_void()
            try:
                status = self.provider.void(job.scenario_id)
                attempt.alive()
                if status == "CAPTURED" and intent is not None:
                    attempt.ready(intent)
                    return None
                if status in {"VOIDED", "EXPIRED", "ABSENT"}:
                    attempt.fail(failure_details(job.original_reason))
                    return None
            except (ProviderFailure, AnalysisInvalid):
                attempt.alive()
            if job.void_attempts < 3:
                self._retry(attempt, job.void_attempts)
                return None
        code = "CAPTURE_UNRESOLVED" if intent else "VOID_UNRESOLVED"
        letter = {"code": code, "scenarioId": job.scenario_id,
                  "requestId": scenario["inputs"]["requestId"],
                  "originalReason": job.original_reason,
                  "processingAttempts": job.attempts, "voidAttempts": job.void_attempts,
                  "operatorFinding": None}
        if attempt.fail(failure_details(job.original_reason, unresolved_capture=bool(intent)), dead_letter=letter):
            return letter
        return None

    def _retry(self, attempt, count):
        attempt.retry(self.jitter(self.policy.ceiling(count)))

    def prepare(self, attempt, scenario):
        if not attempt.proposal_is_draft(scenario):
            raise ProviderFailure("PROPOSAL_ALREADY_COMMITTED")
        body = self.provider.snapshot(attempt.job.scenario_id)
        attempt.alive()
        fixture = validate_aligned(body, scenario["inputs"])
        try:
            return calculate(scenario["inputs"], fixture)
        except (ValueError, OverflowError, ZeroDivisionError):
            raise AnalysisInvalid("INVALID_PROVIDER_DATA") from None
