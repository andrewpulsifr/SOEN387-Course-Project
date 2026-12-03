"""Combine current provider evidence with the saved operator observation."""

from datetime import datetime, timezone
import re

from clearfolio.services.operator_findings import valid_scenario_id


def recent_scenarios(scenarios):
    return [
        {
            "scenarioId": str(row["id"]),
            "proposalId": str(row["proposal_id"]),
            "analysisStatus": row["status"],
            "createdAt": row["created_at"].astimezone(timezone.utc).isoformat(),
            "needsReview": bool(row["needs_review"]),
        }
        for row in scenarios.recent()
    ]


def inspect_scenario(scenarios, provider, raw_id):
    if not re.fullmatch(r"[1-9][0-9]{0,18}", raw_id):
        return None
    try:
        scenario_id = valid_scenario_id(int(raw_id))
    except ValueError:
        return None
    row = scenarios.find(scenario_id)
    if row is None:
        return None
    try:
        evidence = provider.inspect(scenario_id)
    except ValueError:
        evidence = {"status": "UNAVAILABLE"}

    finding = row["finding"]
    return {
        "scenarioId": raw_id,
        "provider": evidence,
        "checkedAt": datetime.now(timezone.utc).isoformat(),
        "savedFinding": {
            "disposition": finding["disposition"],
            "recordedAt": finding["recordedAt"],
            "providerInstance": finding["evidence"]["providerInstance"],
            "operator": finding["operator"],
            "followUp": finding["followUp"],
        } if finding else None,
    }
