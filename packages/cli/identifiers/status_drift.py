"""I-02: Status drift identifier.

Compares agent outputs from two runs. Detects when the agent reported
different status for the same service across runs.

Algorithm: match services by id (primary) then by name (fallback). Report
all status mismatches. Also report deltas in enterprise_summary counts.
"""

from __future__ import annotations

_SUMMARY_FIELDS = ("total", "up", "down", "degraded", "unknown")


def _service_index(services: list[dict]) -> tuple[dict, dict]:
    """Build lookup dicts: by id and by name (fallback)."""
    by_id: dict[str, dict] = {}
    by_name: dict[str, dict] = {}
    for s in services:
        if s.get("id"):
            by_id[s["id"]] = s
        else:
            by_name[s.get("name", "")] = s
    return by_id, by_name


def check(run_a: dict, run_b: dict) -> dict:
    """Compare two AgentOutput dicts for the same source.

    run_a and run_b must share the same source identifier if both are set.
    """
    source_a = run_a.get("source", "")
    source_b = run_b.get("source", "")
    if source_a and source_b and source_a != source_b:
        raise ValueError(f"source mismatch: {source_a!r} vs {source_b!r}")
    source = source_a or source_b

    services_a = run_a.get("services") or []
    services_b = run_b.get("services") or []

    by_id_a, by_name_a = _service_index(services_a)

    divergences: list[dict] = []
    for s in services_b:
        sid = s.get("id")
        match = by_id_a.get(sid) if sid else None
        if match is None:
            match = by_name_a.get(s.get("name", ""))
        if match is None:
            continue
        if match.get("status") != s.get("status"):
            divergences.append({
                "service": s.get("name"),
                "run_a": match.get("status"),
                "run_b": s.get("status"),
            })

    summary_a = run_a.get("enterprise_summary") or {}
    summary_b = run_b.get("enterprise_summary") or {}
    count_deltas: dict[str, int] = {}
    for field in _SUMMARY_FIELDS:
        va = summary_a.get(field) or 0
        vb = summary_b.get(field) or 0
        if va != vb:
            count_deltas[field] = vb - va

    return {
        "identifier": "I-02-status-drift",
        "source": source,
        "drifted": bool(divergences),
        "divergences": divergences,
        "count_deltas": count_deltas,
    }
