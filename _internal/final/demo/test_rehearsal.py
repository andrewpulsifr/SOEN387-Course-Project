"""Fail closed on misleading rehearsal evidence; no container restarts here."""

from copy import deepcopy

import pytest

from rehearse import verify_failure, verify_race, verify_timing, verify_trace


@pytest.mark.parametrize("fault", [None, "overspend", "two_receipts", "no_stale", "two_rows"])
def test_race_evidence_requires_one_winner_and_reconciled_cash(fault):
    responses = [(201, {"cashCad": "20.00", "portfolioVersion": 1}),
                 (409, {"code": "STALE_PORTFOLIO", "currentVersion": 1})]
    state = {"cash": 2000, "version": 1, "rows": 1, "spent": 8000, "shares": 8}
    if fault == "overspend":
        state["spent"] = 16000
    elif fault == "two_receipts":
        responses[1] = deepcopy(responses[0])
    elif fault == "no_stale":
        responses[1][1]["code"] = "APPROVAL_REQUIRED"
    elif fault == "two_rows":
        state["rows"] = 2
    if fault:
        with pytest.raises(AssertionError):
            verify_race(responses, state)
    else:
        verify_race(responses, state)


@pytest.mark.parametrize("fault", [None, "unconfirmed", "charged", "ready", "wrong_budget"])
def test_persistent_capture_failure_requires_confirmed_void(fault):
    public = {"status": "FAILED", "current": None, "proposed": None,
              "failure": {"code": "PROVIDER_UNAVAILABLE"}}
    job = {"attempts": 3, "void_attempts": 1, "job_status": "done",
           "original_reason": "PROVIDER_UNAVAILABLE"}
    hold = {"status": "VOIDED", "chargeCount": 0}
    if fault == "unconfirmed":
        hold["status"] = "HELD"
    elif fault == "charged":
        hold["chargeCount"] = 1
    elif fault == "ready":
        public["status"] = "READY"
    elif fault == "wrong_budget":
        job["attempts"] = 2
    if fault:
        with pytest.raises(AssertionError):
            verify_failure(public, job, hold)
    else:
        verify_failure(public, job, hold)


@pytest.mark.parametrize("fault", [None, "unrelated", "no_terminal", "no_provider"])
def test_trace_requires_one_correlated_path(fault):
    events = [{"requestId": "demo-43", "event": event} for event in
              ("http.request", "job.claimed", "provider.call", "job.ready")]
    if fault == "unrelated":
        events[-1]["requestId"] = "other"
    elif fault == "no_terminal":
        events.pop()
    elif fault == "no_provider":
        events.pop(2)
    if fault:
        with pytest.raises(AssertionError):
            verify_trace(events, "demo-43")
    else:
        verify_trace(events, "demo-43")


@pytest.mark.parametrize("end,defense,passes", [(600.004, 420.002, True), (720, 420, True),
                                               (721, 420, False), (600, 470, False),
                                               (580, 400, False)])
def test_timed_run_preserves_an_actual_defense_reserve(end, defense, passes):
    timings = [{"elapsedSeconds": defense}, {"elapsedSeconds": end}]
    if passes:
        assert verify_timing(timings, end) == pytest.approx(end - defense, abs=0.001)
    else:
        with pytest.raises(AssertionError):
            verify_timing(timings, end)
