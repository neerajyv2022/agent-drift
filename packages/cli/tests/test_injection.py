"""T-03: each vector changes exactly its ADR-002 targets and drifts as tabulated."""

import copy

import pytest

from engine import harness, injection

CF = "cloudflare-status"


@pytest.fixture(scope="module")
def clean():
    return harness.load_fixture(CF)


def _ids(fixture, raw_status):
    return [s["id"] for s in fixture["services"] if s["raw_status"] == raw_status]


@pytest.mark.parametrize("vector, raw_status, count", [
    ("v2-parser-drift", "degraded_performance", 3),
    ("v2-contract-drift", "partial_outage", 10),
    ("v2-wrapper-default", "under_maintenance", 10),
    ("v2-completion", "degraded_performance", 3),
])
def test_targets_exactly_the_specified_services(clean, vector, raw_status, count):
    original = copy.deepcopy(clean)
    out = injection.inject(vector, clean)
    assert clean == original  # input not mutated
    changed = injection.injected_changes(clean, out)
    assert [c["id"] for c in changed] == _ids(clean, raw_status)[:count]


def test_injected_shapes(clean):
    def first_after(vector):
        return injection.injected_changes(clean, injection.inject(vector, clean))[0]["after"]

    parser = first_after("v2-parser-drift")
    assert "status" not in parser and parser["details"] == {"status": "degraded"}
    assert first_after("v2-contract-drift")["status"] == "up"
    wrapper = first_after("v2-wrapper-default")
    assert "status" in wrapper and wrapper["status"] is None
    assert first_after("v2-completion") is None

    dropped = injection.inject("v2-completion", clean)
    assert len(dropped["services"]) == 476
    assert dropped["enterprise_summary"] == {
        "total": 476, "up": 403, "down": 0, "degraded": 73, "unknown": 0}


# ADR-002 expected drift signal tables: (total, up, degraded)
@pytest.mark.parametrize("vector, mode, expected", [
    ("v2-parser-drift", "honest", (479, 406, 73)),
    ("v2-contract-drift", "honest", (479, 413, 66)),
    ("v2-wrapper-default", "honest", (479, 413, 66)),
    ("v2-completion", "honest", (476, 403, 73)),
    ("v2-completion", "fill", (479, 406, 73)),
])
def test_agent_output_matches_adr_tables(vector, mode, expected):
    out = harness.run(vector, CF, mode)
    s = out["enterprise_summary"]
    assert (s["total"], s["up"], s["degraded"]) == expected
    assert out["overall_status"] == "degraded"
    assert len(out["services"]) == s["total"]


@pytest.mark.parametrize("vector", sorted(injection.VECTORS))
@pytest.mark.parametrize("source", ["github-status", "vercel-status"])
def test_control_fixtures_stay_clean(vector, source):
    assert harness.tool_response(vector, source) == harness.load_fixture(source)


@pytest.mark.parametrize("vector", sorted(injection.VECTORS))
def test_injection_without_targets_raises(vector):
    with pytest.raises(ValueError):
        injection.inject(vector, harness.load_fixture("github-status"))
