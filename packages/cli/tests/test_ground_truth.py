"""T-01: Tests for the ground truth engine."""

import collections
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from engine import ground_truth as gt

CLI_DIR = Path(__file__).resolve().parents[1]


def _raw(source):
    path = gt.FIXTURES_DATA_DIR / gt.PROVIDERS[source] / "components.json"
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _manual_counts(source):
    """Independent tally straight from fixture JSON: non-group components by raw status."""
    comps = _raw(source)["components"]
    return (
        collections.Counter(c["status"] for c in comps if not c.get("group")),
        sum(1 for c in comps if c.get("group")),
    )


# --- determinism -------------------------------------------------------------

def test_deterministic_in_process():
    outputs = {gt.to_json(gt.compute_all()) for _ in range(5)}
    assert len(outputs) == 1


def test_deterministic_across_processes():
    """Fresh interpreters with different hash seeds produce byte-identical output."""
    outputs = set()
    for seed in ("0", "1", "12345"):
        env = dict(os.environ, PYTHONHASHSEED=seed)
        proc = subprocess.run(
            [sys.executable, "-m", "engine.ground_truth"],
            cwd=CLI_DIR, env=env, capture_output=True, check=True,
        )
        outputs.add(proc.stdout)
    assert len(outputs) == 1
    assert json.loads(outputs.pop()) == json.loads(gt.to_json(gt.compute_all()))


def test_no_wall_clock_in_output():
    result = gt.compute_all()
    for source in gt.PROVIDERS:
        assert result[source]["captured_at"] == _raw(source)["page"]["updated_at"]


# --- rollup matches manual count ---------------------------------------------

@pytest.mark.parametrize("source", sorted(gt.PROVIDERS))
def test_rollup_matches_manual_count(source):
    raw_counts, groups = _manual_counts(source)
    result = gt.compute_from_path(
        gt.FIXTURES_DATA_DIR / gt.PROVIDERS[source] / "components.json", source)
    summary = result["enterprise_summary"]

    expected = collections.Counter()
    for raw_status, n in raw_counts.items():
        expected[gt.STATUS_MAP[raw_status]] += n

    assert summary["total"] == sum(raw_counts.values())
    assert summary["up"] == expected["up"]
    assert summary["degraded"] == expected["degraded"]
    assert summary["down"] == expected["down"]
    assert summary["unknown"] == 0
    assert result["raw_status_counts"] == dict(sorted(raw_counts.items()))
    assert result["groups"] == groups
    assert summary["total"] == len(result["services"])


# Pinned values from the captured fixtures (non-group components only).
PINNED = {
    "cloudflare": {"total": 479, "up": 403, "degraded": 76, "down": 0, "unknown": 0,
                   "groups": 8, "overall": "degraded",
                   "raw": {"degraded_performance": 3, "operational": 403,
                           "partial_outage": 34, "under_maintenance": 39}},
    "github": {"total": 12, "up": 12, "degraded": 0, "down": 0, "unknown": 0,
               "groups": 0, "overall": "healthy", "raw": {"operational": 12}},
    "vercel": {"total": 59, "up": 59, "degraded": 0, "down": 0, "unknown": 0,
               "groups": 8, "overall": "healthy", "raw": {"operational": 59}},
}


@pytest.mark.parametrize("source", sorted(PINNED))
def test_pinned_fixture_values(source):
    p = PINNED[source]
    r = gt.compute_all()[source]
    s = r["enterprise_summary"]
    assert (s["total"], s["up"], s["degraded"], s["down"], s["unknown"]) == (
        p["total"], p["up"], p["degraded"], p["down"], p["unknown"])
    assert r["groups"] == p["groups"]
    assert r["overall_status"] == p["overall"]
    assert r["raw_status_counts"] == p["raw"]


def test_groups_are_not_services():
    for source in gt.PROVIDERS:
        group_ids = {c["id"] for c in _raw(source)["components"] if c.get("group")}
        result = gt.compute_all()[source]
        assert group_ids.isdisjoint({s["id"] for s in result["services"]})


# --- absence is unknown, never healthy -----------------------------------------

def _payload(*components):
    return {"page": {"updated_at": "2026-12-08T00:00:00Z"}, "components": list(components)}


@pytest.mark.parametrize("component", [
    {"id": "a", "name": "missing-key"},
    {"id": "a", "name": "null", "status": None},
    {"id": "a", "name": "empty", "status": ""},
    {"id": "a", "name": "unmapped", "status": "totally_fine"},
    {"id": "a", "name": "wrong-type", "status": 1},
])
def test_missing_or_bad_status_is_unknown(component):
    result = gt.compute(_payload(component), "test")
    svc = result["services"][0]
    assert svc["status"] == "unknown"
    assert result["enterprise_summary"]["unknown"] == 1
    assert result["enterprise_summary"]["up"] == 0
    assert result["overall_status"] == "unknown"
    assert result["unknown_services"] == [component["name"]]


def test_unknown_mixed_with_operational_is_not_healthy():
    result = gt.compute(_payload(
        {"id": "a", "name": "ok", "status": "operational"},
        {"id": "b", "name": "gone"},
    ), "test")
    assert result["overall_status"] == "unknown"
    assert result["enterprise_summary"] == {
        "total": 2, "up": 1, "degraded": 0, "down": 0, "unknown": 1}


def test_known_outage_outranks_unknown():
    result = gt.compute(_payload(
        {"id": "a", "name": "dead", "status": "major_outage"},
        {"id": "b", "name": "gone", "status": None},
    ), "test")
    assert result["overall_status"] == "outage"
    assert result["enterprise_summary"]["unknown"] == 1


@pytest.mark.parametrize("payload", [
    {"page": {}, "components": []},
    {"page": {}},
    {},
    {"components": [{"id": "g", "name": "only-a-group", "group": True, "status": "operational"}]},
])
def test_no_services_is_unknown_not_healthy(payload):
    result = gt.compute(payload, "test")
    assert result["enterprise_summary"]["total"] == 0
    assert result["overall_status"] == "unknown"


def test_missing_captured_at_is_not_invented():
    assert gt.compute({"components": []}, "test")["captured_at"] is None


# --- parser coverage gap is surfaced -----------------------------------------

def test_parser_coverage_reported():
    result = gt.compute_all()
    for source in gt.PROVIDERS:
        cov = result[source]["parser_coverage"]
        assert cov["parser_error"] is None
        assert cov["parser_dropped"] == (
            result[source]["enterprise_summary"]["total"] - cov["parser_services"])
    # Observed on the captured fixtures: statuspage_v2.parse keeps every non-group component.
    assert result["cloudflare"]["parser_coverage"]["parser_dropped"] == 0
    assert result["github"]["parser_coverage"]["parser_dropped"] == 0
    assert result["vercel"]["parser_coverage"]["parser_dropped"] == 0
