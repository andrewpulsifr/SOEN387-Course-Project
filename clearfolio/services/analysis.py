"""Outbox analysis use case; HTTP never invokes this service."""

from dataclasses import dataclass
import random

from clearfolio.analysis import AnalysisInvalid, calculate, validate_aligned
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
        with self.repository.claim() as attempt:
            if attempt is None:
                return False
            scenario = attempt.scenario()
            self.repository.mark_running(attempt.job.scenario_id)
            attempt.alive()
            if attempt.job.phase == "processing" and attempt.job.attempts < 3:
                attempt.count_processing()
                try:
                    self.prepare(attempt, scenario)
                except (ProviderFailure, AnalysisInvalid) as error:
                    attempt.alive()
                    if isinstance(error, ProviderFailure) and error.retryable and attempt.job.attempts < 3:
                        attempt.retry(self.jitter(self.policy.ceiling(attempt.job.attempts)))
                    else:
                        attempt.compensate(error.reason)
            return True

    def prepare(self, attempt, scenario):
        if not attempt.proposal_is_draft(scenario):
            raise ProviderFailure("PROPOSAL_ALREADY_COMMITTED")
        body = self.provider.snapshot(attempt.job.scenario_id)
        attempt.alive()
        fixture = validate_aligned(body, scenario["inputs"])
        return calculate(scenario["inputs"], fixture)
