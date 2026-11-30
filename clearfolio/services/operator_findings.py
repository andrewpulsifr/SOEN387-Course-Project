"""Human follow-up records evidence without repairing or retrying the scenario."""


def valid_scenario_id(value):
    if type(value) is not int or not 1 <= value <= 9223372036854775807:
        raise ValueError("Scenario ID must be a positive PostgreSQL bigint")
    return value


def text(value, name, limit):
    if not isinstance(value, str) or not value.strip() or len(value) > limit or not value.isprintable():
        raise ValueError(f"{name} must be 1–{limit} printable characters")
    return value.strip()


class OperatorFindings:
    def __init__(self, repository, provider):
        self.repository, self.provider = repository, provider

    def inspect(self, scenario_id):
        return self.provider.inspect(valid_scenario_id(scenario_id))

    def record(self, scenario_id, operator, *, follow_up=None):
        valid_scenario_id(scenario_id)
        operator = text(operator, "Operator", 200)
        if follow_up is not None:
            follow_up = text(follow_up, "Follow-up", 1000)
        evidence = self.inspect(scenario_id)
        state = evidence["status"]
        disposition = "UNKNOWN"
        if state == "CAPTURED":
            disposition = "CONFIRMED_CAPTURED"
        elif state in {"VOIDED", "EXPIRED"}:
            disposition = "CONFIRMED_UNCHARGED"
        if disposition == "UNKNOWN" and not follow_up:
            raise ValueError("Unknown evidence requires a follow-up instruction")
        finding = {"operator": operator, "disposition": disposition, "evidence": evidence,
                   "followUpRequired": disposition == "UNKNOWN", "followUp": follow_up}
        return self.repository.append(scenario_id, finding)
