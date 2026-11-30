"""Recorded milestone consumer: reads required fields, tolerates additions.

This models the dependencies of an additive-tolerant reader, not the milestone's
strict published response schema. CR-06/CR-33 qualify that distinction.
"""


def milestone_read(body):
    summary = (body["scenarioId"], body["status"], body["portfolioVersion"])
    if body["status"] != "READY":
        assert body["current"] is None and body["proposed"] is None
        return summary
    return summary + tuple(
        (view["cashCad"], view["totalValueCad"], view["cashWeight"],
         view["meanDailyReturn"], view["volatility"], view["holdings"])
        for view in (body["current"], body["proposed"]))
