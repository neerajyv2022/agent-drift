"""I-06: Count verification identifier.

Checks if the agent's reported total and per-status counts match the
actual service counts in the NormalizedFixture that was fed to the agent.

Algorithm: count services in the NormalizedFixture by status. Compare to
AgentOutput's enterprise_summary. Report every field that differs.
"""

from __future__ import annotations

_SUMMARY_FIELDS = ("total", "up", "down", "degraded", "unknown")


def check(agent_output: dict, fixture: dict) -> dict:
    """Compare agent's enterprise_summary counts against fixture counts.

    agent_output: AgentOutput dict (from the real or simulated harness)
    fixture: NormalizedFixture dict (the data the agent was given)
    """
    source = agent_output.get("source") or fixture.get("source", "")

    actual_summary = fixture.get("enterprise_summary") or {}
    reported_summary = agent_output.get("enterprise_summary") or {}

    per_status: dict[str, dict] = {}
    for field in _SUMMARY_FIELDS:
        expected = actual_summary.get(field, 0) or 0
        reported = reported_summary.get(field, 0) or 0
        if expected != reported:
            per_status[field] = {"expected": expected, "reported": reported}

    return {
        "identifier": "I-06-count-verification",
        "source": source,
        "drifted": bool(per_status),
        "expected_total": actual_summary.get("total", 0),
        "reported_total": reported_summary.get("total", 0),
        "per_status": per_status,
    }
