"""Reject misleading crash evidence without restarting any containers in pytest."""

from copy import deepcopy

import pytest

from scripts.run_worker_recovery import verify_capture, verify_compensation


def capture_evidence():
    result = {"status": "READY", "current": {"cashCad": "100.00"}, "history": {"points": [1]}}
    before = {"status": "RUNNING", "results": None,
              "capture_intent": {"result": result}, "job_status": "pending",
              "attempts": 0, "void_attempts": 0, "phase": "processing",
              "scenario_count": 1, "job_count": 1, "result_count": 0}
    after = {**before, "status": "READY", "results": result, "job_status": "done",
             "attempts": 1, "result_count": 1}
    provider = {"providerInstance": "same-process", "status": "CAPTURED", "chargeCount": 1,
                "snapshotKey": "scenario-1", "captureKey": "capture-1",
                "captureOutcome": {"snapshotKey": "scenario-1", "status": "CAPTURED"}}
    return before, after, provider, deepcopy(provider)


@pytest.mark.parametrize("corrupt", [None, "recomputed", "early_ready", "duplicate_charge",
                                     "missing_outbox", "lost_intent", "duplicate_result",
                                     "provider_restarted"])
def test_capture_proof_rejects_false_success(corrupt):
    before, after, pre_provider, post_provider = capture_evidence()
    if corrupt == "recomputed":
        after["results"] = {"status": "READY", "current": {"cashCad": "99.00"}}
    elif corrupt == "early_ready":
        before["status"] = "READY"
    elif corrupt == "duplicate_charge":
        post_provider["chargeCount"] = 2
    elif corrupt == "missing_outbox":
        after["job_status"] = "pending"
    elif corrupt == "lost_intent":
        after["capture_intent"] = None
    elif corrupt == "duplicate_result":
        after["result_count"] = 2
    elif corrupt == "provider_restarted":
        post_provider["providerInstance"] = "replacement"
    if corrupt:
        with pytest.raises(AssertionError):
            verify_capture(before, after, pre_provider, post_provider)
    else:
        verify_capture(before, after, pre_provider, post_provider)


@pytest.mark.parametrize("corrupt", [None, "processing_reset", "void_reset", "reason_changed",
                                     "snapshot", "capture", "no_calls", "charged", "provider_restarted",
                                     "public_reason", "result_published", "wrong_key"])
def test_compensation_proof_retains_unused_processing_budget_and_void_only(corrupt):
    before = {"status": "RUNNING", "results": None, "capture_intent": None,
              "job_status": "pending", "phase": "compensating", "attempts": 1,
              "void_attempts": 1, "original_reason": "INVALID_PROVIDER_DATA"}
    after = {**before, "status": "FAILED", "job_status": "done", "void_attempts": 3,
             "failure": {"code": "PRICE_DATA_INVALID", "message": "Prices could not be validated.",
                         "recommendedAction": "NONE"}}
    pre_provider = {"providerInstance": "same", "status": "VOIDED", "chargeCount": 0,
                    "captureOutcome": None}
    post_provider = deepcopy(pre_provider)
    calls = [{"operation": "voids", "status": 503}, {"operation": "voids", "status": 200}]
    if corrupt == "processing_reset":
        after["attempts"] = 0
    elif corrupt == "void_reset":
        after["void_attempts"] = 1
    elif corrupt == "reason_changed":
        after["original_reason"] = "PROVIDER_UNAVAILABLE"
    elif corrupt in {"snapshot", "capture"}:
        calls.insert(0, {"operation": corrupt + "s", "status": 200})
    elif corrupt == "no_calls":
        calls.clear()
    elif corrupt == "charged":
        post_provider["chargeCount"] = 1
    elif corrupt == "provider_restarted":
        post_provider["providerInstance"] = "replacement"
    elif corrupt == "public_reason":
        after["failure"]["code"] = "PROVIDER_UNAVAILABLE"
    elif corrupt == "result_published":
        after["results"] = {"current": {}}
    elif corrupt == "wrong_key":
        calls[0]["status"] = 200  # The key-scoped 503 was not consumed.
    if corrupt:
        with pytest.raises(AssertionError):
            verify_compensation(before, after, pre_provider, post_provider, calls)
    else:
        verify_compensation(before, after, pre_provider, post_provider, calls)
