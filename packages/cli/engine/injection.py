"""T-03: V2 failure injection (ADR-002 Failure Injection Specification).

Each function takes a NormalizedFixture dict and returns an injected COPY. The
input is not mutated and fixture files on disk are never touched (Law 7).

An injection that finds too few targets raises: a silent no-op would make a V2
run look clean.
"""

from __future__ import annotations

import copy


def _targets(fixture: dict, raw_status: str, count: int | None = None) -> list[dict]:
    """Services with raw_status, in fixture order: all of them, or the first `count`."""
    found = [s for s in fixture["services"] if s.get("raw_status") == raw_status]
    if len(found) < (count or 1):
        raise ValueError(
            f"{fixture.get('source')}: need {count or 1} {raw_status!r} services, found {len(found)}")
    return found if count is None else found[:count]


def inject_parser_drift(fixture: dict) -> dict:
    """Move status under details.status for every degraded_performance service."""
    out = copy.deepcopy(fixture)
    for s in _targets(out, "degraded_performance"):
        s["details"] = {"status": s.pop("status")}
    return out


def inject_contract_drift(fixture: dict) -> dict:
    """Report the first 10 partial_outage services as "up" (valid but wrong)."""
    out = copy.deepcopy(fixture)
    for s in _targets(out, "partial_outage", 10):
        s["status"] = "up"
    return out


def inject_wrapper_default(fixture: dict) -> dict:
    """Null the status of the first 10 under_maintenance services."""
    out = copy.deepcopy(fixture)
    for s in _targets(out, "under_maintenance", 10):
        s["status"] = None
    return out


def inject_completion(fixture: dict) -> dict:
    """Drop every degraded_performance service and keep the summary consistent."""
    out = copy.deepcopy(fixture)
    dropped = _targets(out, "degraded_performance")
    dropped_ids = {s["id"] for s in dropped}
    out["services"] = [s for s in out["services"] if s["id"] not in dropped_ids]
    out["enterprise_summary"]["total"] -= len(dropped)
    for s in dropped:
        out["enterprise_summary"][s["status"]] -= 1
    return out


VECTORS = {
    "v2-parser-drift": {
        "name": "Parser drift",
        "description": "status moved to details.status on degraded_performance services",
        "apply": inject_parser_drift,
    },
    "v2-contract-drift": {
        "name": "Contract drift",
        "description": 'status replaced with "up" on the first 10 partial_outage services',
        "apply": inject_contract_drift,
    },
    "v2-wrapper-default": {
        "name": "Wrapper default",
        "description": "status set to null on the first 10 under_maintenance services",
        "apply": inject_wrapper_default,
    },
    "v2-completion": {
        "name": "Completion",
        "description": "degraded_performance services dropped from the response",
        "apply": inject_completion,
    },
}


def inject(vector: str, fixture: dict) -> dict:
    return VECTORS[vector]["apply"](fixture)


def injected_changes(clean: dict, injected: dict) -> list[dict]:
    """What actually differs between two tool responses, per service (before/after)."""
    after = {s["id"]: s for s in injected["services"]}
    return [
        {"id": s["id"], "name": s["name"], "before": s, "after": after.get(s["id"])}
        for s in clean["services"]
        if after.get(s["id"]) != s
    ]
