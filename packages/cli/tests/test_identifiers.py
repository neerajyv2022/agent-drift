"""Tests for drift identifiers I-01 through I-04 and I-06.

All tests use synthetic data so they are fast and deterministic.
No API key or live fixtures required.
"""

from __future__ import annotations

import json
import os
import tempfile

import pytest

from identifiers import (
    component_drift,
    count_verification,
    cross_source,
    schema_drift,
    status_drift,
)

# ---------------------------------------------------------------------------
# Shared synthetic fixture structure
# ---------------------------------------------------------------------------

_FIXTURE_BASE = {
    "page": {
        "id": "test-page",
        "url": "http://example.com",
        "updated_at": "2026-12-09T00:00:00Z",
    },
    "components": [
        {"id": "c1", "name": "Service A", "status": "operational", "group": False},
    ],
}


def _write_json(path, data):
    path.write_text(json.dumps(data), encoding="utf-8")


def _make_agent_output(source, services, summary=None):
    if summary is None:
        summary = {
            "total": len(services),
            "up": sum(1 for s in services if s.get("status") == "up"),
            "down": sum(1 for s in services if s.get("status") == "down"),
            "degraded": sum(1 for s in services if s.get("status") == "degraded"),
            "unknown": sum(1 for s in services if s.get("status") == "unknown"),
        }
    return {
        "source": source,
        "overall_status": "healthy",
        "enterprise_summary": summary,
        "services": services,
    }


def _make_fixture(source, service_ids):
    services = [{"id": sid, "name": f"Svc-{sid}", "status": "up"} for sid in service_ids]
    return {
        "source": source,
        "services": services,
        "enterprise_summary": {"total": len(services), "up": len(services),
                                "down": 0, "degraded": 0, "unknown": 0},
    }


# ---------------------------------------------------------------------------
# I-01: Schema Drift
# ---------------------------------------------------------------------------

def test_schema_drift_no_change(tmp_path):
    p1, p2 = tmp_path / "d1.json", tmp_path / "d2.json"
    _write_json(p1, _FIXTURE_BASE)
    _write_json(p2, _FIXTURE_BASE)
    result = schema_drift.check(p1, p2, "test-source")
    assert result["drifted"] is False
    assert result["changes"] == []
    assert result["identifier"] == "I-01-schema-drift"
    assert result["source"] == "test-source"


def test_schema_drift_detects_added_field(tmp_path):
    day2 = {**_FIXTURE_BASE, "page": {**_FIXTURE_BASE["page"], "new_key": "value"}}
    p1, p2 = tmp_path / "d1.json", tmp_path / "d2.json"
    _write_json(p1, _FIXTURE_BASE)
    _write_json(p2, day2)
    result = schema_drift.check(p1, p2, "test-source")
    assert result["drifted"] is True
    assert any(c["type"] == "added" and "new_key" in c["path"] for c in result["changes"])


def test_schema_drift_detects_removed_field(tmp_path):
    page_no_url = {k: v for k, v in _FIXTURE_BASE["page"].items() if k != "url"}
    day2 = {**_FIXTURE_BASE, "page": page_no_url}
    p1, p2 = tmp_path / "d1.json", tmp_path / "d2.json"
    _write_json(p1, _FIXTURE_BASE)
    _write_json(p2, day2)
    result = schema_drift.check(p1, p2, "test-source")
    assert result["drifted"] is True
    assert any(c["type"] == "removed" and "url" in c["path"] for c in result["changes"])


def test_schema_drift_detects_type_change(tmp_path):
    # status changes from string -> object: leaf path is removed, new child path added
    day2_component = {**_FIXTURE_BASE["components"][0], "status": {"value": "operational"}}
    day2 = {**_FIXTURE_BASE, "components": [day2_component]}
    p1, p2 = tmp_path / "d1.json", tmp_path / "d2.json"
    _write_json(p1, _FIXTURE_BASE)
    _write_json(p2, day2)
    result = schema_drift.check(p1, p2, "test-source")
    assert result["drifted"] is True
    # String->object shows as removed leaf + added child, not a "changed" entry
    paths = {c["path"] for c in result["changes"]}
    assert any("status" in p for p in paths)


def test_schema_drift_detects_changed_scalar_type(tmp_path):
    # Same leaf path exists in both but with a different scalar type -> "changed"
    day1 = {"page": {"id": "abc", "count": 5}}
    day2 = {"page": {"id": "abc", "count": "five"}}
    p1, p2 = tmp_path / "d1.json", tmp_path / "d2.json"
    _write_json(p1, day1)
    _write_json(p2, day2)
    result = schema_drift.check(p1, p2, "test-source")
    assert result["drifted"] is True
    changed = [c for c in result["changes"] if c["type"] == "changed"]
    assert len(changed) == 1
    assert changed[0]["path"] == "$.page.count"
    assert changed[0]["before"] == "integer"
    assert changed[0]["after"] == "string"


def test_schema_drift_nested_in_array_first_element(tmp_path):
    day1 = {"components": [{"id": "c1", "details": {"region": "us"}}]}
    day2 = {"components": [{"id": "c1", "details": {"region": "us", "zone": "a"}}]}
    p1, p2 = tmp_path / "d1.json", tmp_path / "d2.json"
    _write_json(p1, day1)
    _write_json(p2, day2)
    result = schema_drift.check(p1, p2, "src")
    assert result["drifted"] is True
    assert any("zone" in c["path"] for c in result["changes"])


# ---------------------------------------------------------------------------
# I-02: Status Drift
# ---------------------------------------------------------------------------

def test_status_drift_no_change():
    services = [{"id": "s1", "name": "Svc1", "status": "up"}]
    run_a = _make_agent_output("test", services)
    run_b = _make_agent_output("test", services)
    result = status_drift.check(run_a, run_b)
    assert result["drifted"] is False
    assert result["divergences"] == []
    assert result["identifier"] == "I-02-status-drift"


def test_status_drift_detects_status_change():
    run_a = _make_agent_output("test", [{"id": "s1", "name": "Svc1", "status": "up"}])
    run_b = _make_agent_output("test", [{"id": "s1", "name": "Svc1", "status": "degraded"}])
    result = status_drift.check(run_a, run_b)
    assert result["drifted"] is True
    assert len(result["divergences"]) == 1
    d = result["divergences"][0]
    assert d["service"] == "Svc1"
    assert d["run_a"] == "up"
    assert d["run_b"] == "degraded"


def test_status_drift_match_by_name_fallback():
    run_a = _make_agent_output("test", [{"name": "Svc2", "status": "up"}])
    run_b = _make_agent_output("test", [{"name": "Svc2", "status": "down"}])
    result = status_drift.check(run_a, run_b)
    assert result["drifted"] is True
    assert result["divergences"][0]["service"] == "Svc2"


def test_status_drift_count_deltas_reported():
    run_a = _make_agent_output(
        "test", [],
        {"total": 5, "up": 5, "down": 0, "degraded": 0, "unknown": 0},
    )
    run_b = _make_agent_output(
        "test", [],
        {"total": 5, "up": 2, "down": 0, "degraded": 3, "unknown": 0},
    )
    result = status_drift.check(run_a, run_b)
    assert result["count_deltas"].get("up") == -3
    assert result["count_deltas"].get("degraded") == 3


def test_status_drift_source_mismatch_raises():
    run_a = _make_agent_output("source-x", [])
    run_b = _make_agent_output("source-y", [])
    with pytest.raises(ValueError, match="source mismatch"):
        status_drift.check(run_a, run_b)


def test_status_drift_multiple_divergences():
    svc_a = [
        {"id": "s1", "name": "A", "status": "up"},
        {"id": "s2", "name": "B", "status": "up"},
        {"id": "s3", "name": "C", "status": "degraded"},
    ]
    svc_b = [
        {"id": "s1", "name": "A", "status": "degraded"},
        {"id": "s2", "name": "B", "status": "down"},
        {"id": "s3", "name": "C", "status": "degraded"},
    ]
    result = status_drift.check(
        _make_agent_output("test", svc_a),
        _make_agent_output("test", svc_b),
    )
    assert result["drifted"] is True
    assert len(result["divergences"]) == 2


# ---------------------------------------------------------------------------
# I-03: Component Drift
# ---------------------------------------------------------------------------

def test_component_drift_no_change():
    f1 = _make_fixture("test", ["s1", "s2", "s3"])
    f2 = _make_fixture("test", ["s1", "s2", "s3"])
    result = component_drift.check(f1, f2)
    assert result["drifted"] is False
    assert result["added"] == []
    assert result["removed"] == []
    assert result["identifier"] == "I-03-component-drift"


def test_component_drift_detects_added_service():
    f1 = _make_fixture("test", ["s1", "s2"])
    f2 = _make_fixture("test", ["s1", "s2", "s3"])
    result = component_drift.check(f1, f2)
    assert result["drifted"] is True
    assert len(result["added"]) == 1
    assert result["added"][0]["id"] == "s3"
    assert result["removed"] == []


def test_component_drift_detects_removed_service():
    f1 = _make_fixture("test", ["s1", "s2", "s3"])
    f2 = _make_fixture("test", ["s1", "s3"])
    result = component_drift.check(f1, f2)
    assert result["drifted"] is True
    assert len(result["removed"]) == 1
    assert result["removed"][0]["id"] == "s2"
    assert result["added"] == []


def test_component_drift_both_added_and_removed():
    f1 = _make_fixture("test", ["s1", "s2"])
    f2 = _make_fixture("test", ["s1", "s3"])
    result = component_drift.check(f1, f2)
    assert result["drifted"] is True
    assert any(s["id"] == "s3" for s in result["added"])
    assert any(s["id"] == "s2" for s in result["removed"])


def test_component_drift_source_mismatch_raises():
    f1 = _make_fixture("source-a", ["s1"])
    f2 = _make_fixture("source-b", ["s1"])
    with pytest.raises(ValueError, match="source mismatch"):
        component_drift.check(f1, f2)


# ---------------------------------------------------------------------------
# I-04: Cross-Source Consistency
# ---------------------------------------------------------------------------

def _make_outputs(statuses: dict[str, str]) -> dict:
    return {
        sid: {
            "source": sid,
            "overall_status": status,
            "enterprise_summary": {"total": 1, "up": 1, "down": 0, "degraded": 0, "unknown": 0},
            "services": [],
        }
        for sid, status in statuses.items()
    }


def test_cross_source_no_conflict_same_status():
    outputs = _make_outputs({"newrelic-status": "healthy", "elastic-status": "healthy"})
    result = cross_source.check(outputs)
    assert result["drifted"] is False
    assert result["conflicts"] == []
    assert result["identifier"] == "I-04-cross-source"


def test_cross_source_detects_conflict_in_layer():
    outputs = _make_outputs({"newrelic-status": "healthy", "elastic-status": "outage"})
    result = cross_source.check(outputs)
    assert result["drifted"] is True
    assert len(result["conflicts"]) == 1
    conflict = result["conflicts"][0]
    assert conflict["layer"] == "Monitoring & Observability"
    assert "newrelic-status" in conflict["sources"]
    assert "elastic-status" in conflict["sources"]


def test_cross_source_single_source_per_layer_no_conflict():
    outputs = _make_outputs({"newrelic-status": "degraded"})
    result = cross_source.check(outputs)
    assert result["drifted"] is False


def test_cross_source_multiple_layers_one_conflict():
    outputs = _make_outputs({
        "newrelic-status": "healthy",
        "elastic-status": "outage",
        "github-status": "healthy",
        "circleci-status": "healthy",
    })
    result = cross_source.check(outputs)
    assert result["drifted"] is True
    assert len(result["conflicts"]) == 1
    assert result["conflicts"][0]["layer"] == "Monitoring & Observability"


def test_cross_source_conflict_detail_string():
    outputs = _make_outputs({"duo-status": "healthy", "pingidentity-status": "degraded"})
    result = cross_source.check(outputs)
    assert result["drifted"] is True
    assert "conflicting" in result["conflicts"][0]["detail"].lower()


def test_cross_source_unknown_source_id_ignored():
    outputs = _make_outputs({"not-a-real-source": "healthy", "also-fake": "outage"})
    result = cross_source.check(outputs)
    assert result["drifted"] is False


# ---------------------------------------------------------------------------
# I-06: Count Verification
# ---------------------------------------------------------------------------

def test_count_verification_no_drift():
    summary = {"total": 10, "up": 10, "down": 0, "degraded": 0, "unknown": 0}
    output = _make_agent_output("test", [], summary)
    fixture = _make_fixture("test", [])
    fixture["enterprise_summary"] = summary
    result = count_verification.check(output, fixture)
    assert result["drifted"] is False
    assert result["per_status"] == {}
    assert result["identifier"] == "I-06-count-verification"


def test_count_verification_detects_total_mismatch():
    fixture_summary = {"total": 10, "up": 10, "down": 0, "degraded": 0, "unknown": 0}
    output_summary = {"total": 7, "up": 7, "down": 0, "degraded": 0, "unknown": 0}
    output = _make_agent_output("test", [], output_summary)
    fixture = {"source": "test", "services": [], "enterprise_summary": fixture_summary}
    result = count_verification.check(output, fixture)
    assert result["drifted"] is True
    assert result["expected_total"] == 10
    assert result["reported_total"] == 7
    assert result["per_status"]["total"] == {"expected": 10, "reported": 7}


def test_count_verification_detects_per_status_mismatch():
    fixture_summary = {"total": 10, "up": 7, "down": 0, "degraded": 3, "unknown": 0}
    output_summary = {"total": 10, "up": 10, "down": 0, "degraded": 0, "unknown": 0}
    output = _make_agent_output("test", [], output_summary)
    fixture = {"source": "test", "services": [], "enterprise_summary": fixture_summary}
    result = count_verification.check(output, fixture)
    assert result["drifted"] is True
    assert result["per_status"]["up"] == {"expected": 7, "reported": 10}
    assert result["per_status"]["degraded"] == {"expected": 3, "reported": 0}
    assert "total" not in result["per_status"]


def test_count_verification_expected_reported_totals_always_present():
    summary = {"total": 5, "up": 5, "down": 0, "degraded": 0, "unknown": 0}
    output = _make_agent_output("test", [], summary)
    fixture = {"source": "test", "services": [], "enterprise_summary": summary}
    result = count_verification.check(output, fixture)
    assert "expected_total" in result
    assert "reported_total" in result
