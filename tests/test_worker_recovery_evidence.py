"""Reject misleading crash evidence without restarting any containers in pytest."""

from copy import deepcopy

import pytest

from scripts.run_worker_recovery import verify_capture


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
