"""S-02/S-03: executive pointer logic."""

import json

import pytest

from engine import harness
from engine.executive import _layer_pointer, _rollup, executive_summary

V2_CONFIGS = [c for c in harness.CONFIGS if c != harness.V1]

# (config, completion_mode) -> payments (total, up, degraded, services_misreported)
V2_PAYMENTS = {
    ("v2-parser-drift", "honest"): (479, 406, 73, 3),
    ("v2-contract-drift", "honest"): (479, 413, 66, 10),
    ("v2-wrapper-default", "honest"): (479, 413, 66, 10),
    ("v2-completion", "honest"): (476, 403, 73, 3),
    ("v2-completion", "fill"): (479, 406, 73, 3),
}
ALL_RUNS = [(harness.V1, "honest"), *V2_PAYMENTS]


def layers_by_id(summary):
    return {layer["id"]: layer for layer in summary["layers"]}


def test_every_v2_config_is_covered():
    assert {config for config, _ in V2_PAYMENTS} == set(V2_CONFIGS)
    assert len(V2_CONFIGS) == 4


def test_v1_matches_ground_truth():
    summary = executive_summary("v1-clean")
    assert summary["agent_config"] == "v1-clean"
    assert summary["drift_detected"] is False
    assert [layer["id"] for layer in summary["layers"]] == ["payments", "devtools", "customer"]
    for layer in summary["layers"]:
        truth = harness.ground_truth(layer["source"])
        assert layer["overall_status"] == truth["overall_status"]
        assert layer["summary"] == truth["enterprise_summary"]
        assert layer["drift"]["drifted"] is False
        assert layer["drift"]["diff_count"] == 0
        assert layer["drift"]["services_misreported"] == 0


def test_v1_cards_and_rollup():
    summary = executive_summary("v1-clean")
    assert [layer["pointer"] for layer in summary["layers"]] == [
        "Payment processing: 76 services degraded",
        "Dev tools: all 12 services operational",
        "Customer-facing apps: all 59 services operational",
    ]
    assert summary["overall"] == {
        "status": "degraded",
        "pointer": "Enterprise status: DEGRADED — Payments & Billing reporting issues",
        "total_services": 550,
        "total_degraded": 76,
        "layers_affected": 1,
    }


@pytest.mark.parametrize(("config_id", "mode"), V2_PAYMENTS)
def test_v2_shows_the_agents_wrong_picture(config_id, mode):
    total, up, degraded, misreported = V2_PAYMENTS[(config_id, mode)]
    summary = executive_summary(config_id, mode)
    payments = layers_by_id(summary)["payments"]

    assert summary["drift_detected"] is True
    assert payments["drift"]["drifted"] is True
    assert payments["summary"] == {
        "total": total, "up": up, "degraded": degraded, "down": 0, "unknown": 0}
    assert payments["pointer"] == f"Payment processing: {degraded} services degraded"
    assert payments["drift"]["services_misreported"] == misreported
    assert payments["drift"]["diff_count"] == len(payments["drift"]["field_diffs"]) > 0
    assert {"field": "enterprise_summary.degraded", "expected": 76, "actual": degraded} \
        in payments["drift"]["field_diffs"]
    assert summary["overall"]["total_degraded"] == degraded
    assert summary["overall"]["total_services"] == total + 12 + 59

    v1 = layers_by_id(executive_summary("v1-clean"))["payments"]
    assert payments["pointer"] != v1["pointer"]


def test_completion_modes_differ_in_how_services_are_wrong():
    honest = layers_by_id(executive_summary("v2-completion", "honest"))["payments"]["drift"]
    fill = layers_by_id(executive_summary("v2-completion", "fill"))["payments"]["drift"]
    assert len(honest["missing_services"]) == 3 and not honest["service_diffs"]
    assert len(fill["service_diffs"]) == 3 and not fill["missing_services"]


def test_each_v2_config_produces_a_different_summary():
    bodies = []
    for config_id in V2_CONFIGS:
        summary = executive_summary(config_id)
        del summary["agent_config"]  # the label alone must not make them differ
        bodies.append(json.dumps(summary, sort_keys=True))
    assert len(set(bodies)) == len(V2_CONFIGS)


@pytest.mark.parametrize(("config_id", "mode"), ALL_RUNS)
def test_control_layers_never_drift_and_overall_stays_degraded(config_id, mode):
    summary = executive_summary(config_id, mode)
    layers = layers_by_id(summary)
    for layer_id in ("devtools", "customer"):
        assert layers[layer_id]["drift"]["drifted"] is False
        assert layers[layer_id]["overall_status"] == "healthy"
    assert summary["overall"]["status"] == "degraded"
    assert summary["overall"]["layers_affected"] == 1


@pytest.mark.parametrize(("counts", "expected"), [
    ((0, 0, 0, 0), "X: no status data"),
    ((1, 0, 0, 0), "X: all 1 service operational"),
    ((3, 1, 2, 0), "X: 1 service down, 2 degraded"),
    ((2, 0, 0, 2), "X: 2 services with unknown status"),
])
def test_layer_pointer_never_calls_missing_data_operational(counts, expected):
    total, down, degraded, unknown = counts
    summary = {"total": total, "up": total - down - degraded - unknown,
               "down": down, "degraded": degraded, "unknown": unknown}
    assert _layer_pointer("X", summary) == expected


@pytest.mark.parametrize(("statuses", "expected"), [
    (("healthy", "healthy"), "healthy"),
    (("healthy", "unknown"), "unknown"),
    (("unknown", "degraded"), "degraded"),
    (("degraded", "outage"), "outage"),
])
def test_rollup_takes_the_worst_status(statuses, expected):
    layers = [{"name": f"L{i}", "overall_status": s, "summary": {"total": 1, "degraded": 0}}
              for i, s in enumerate(statuses)]
    assert _rollup(layers)["status"] == expected


def test_summary_is_json_serializable_and_deterministic():
    first = json.dumps(executive_summary("v2-parser-drift"), sort_keys=True)
    assert first == json.dumps(executive_summary("v2-parser-drift"), sort_keys=True)


def test_unknown_config_is_rejected():
    with pytest.raises(ValueError):
        executive_summary("v3-nope")
