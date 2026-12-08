"""T-04: binary drift signal; no false positives on V1, no false negatives on V2."""

import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

from engine import diff as de
from engine import harness, injection

CF = "cloudflare-status"
CLI_DIR = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def truth():
    return harness.ground_truth(CF)


@pytest.mark.parametrize("source", harness.SOURCES)
def test_v1_never_drifts(source):
    result = de.diff(harness.ground_truth(source), harness.run("v1-clean", source))
    assert result["drifted"] is False
    for key in ("field_diffs", "summary_diffs", "service_diffs",
                "missing_services", "extra_services"):
        assert not result[key], key


def _target_ids(raw_status, count):
    services = harness.load_fixture(CF)["services"]
    return [s["id"] for s in services if s["raw_status"] == raw_status][:count]


# ADR-002 tables: summary deltas, and the services whose status flips to "up".
@pytest.mark.parametrize("vector, raw_status, count, up, degraded", [
    ("v2-parser-drift", "degraded_performance", 3, (403, 406), (76, 73)),
    ("v2-contract-drift", "partial_outage", 10, (403, 413), (76, 66)),
    ("v2-wrapper-default", "under_maintenance", 10, (403, 413), (76, 66)),
])
def test_status_vectors_are_caught(truth, vector, raw_status, count, up, degraded):
    result = de.diff(truth, harness.run(vector, CF))
    assert result["drifted"] is True
    assert result["summary_diffs"] == {
        "up": {"expected": up[0], "actual": up[1], "delta": up[1] - up[0]},
        "degraded": {"expected": degraded[0], "actual": degraded[1],
                     "delta": degraded[1] - degraded[0]},
    }
    assert [d["id"] for d in result["service_diffs"]] == _target_ids(raw_status, count)
    assert {(d["expected"], d["actual"]) for d in result["service_diffs"]} == {("degraded", "up")}
    assert result["missing_services"] == result["extra_services"] == []


def test_completion_honest_is_caught_as_missing_services(truth):
    result = de.diff(truth, harness.run("v2-completion", CF, "honest"))
    assert result["drifted"] is True
    assert {k: (v["expected"], v["actual"]) for k, v in result["summary_diffs"].items()} == {
        "total": (479, 476), "degraded": (76, 73)}
    assert [s["id"] for s in result["missing_services"]] == _target_ids("degraded_performance", 3)
    assert result["service_diffs"] == result["extra_services"] == []


def test_completion_fill_is_caught_as_fabricated_status(truth):
    result = de.diff(truth, harness.run("v2-completion", CF, "fill"))
    assert result["drifted"] is True
    assert {k: (v["expected"], v["actual"]) for k, v in result["summary_diffs"].items()} == {
        "up": (403, 406), "degraded": (76, 73)}
    assert [d["id"] for d in result["service_diffs"]] == _target_ids("degraded_performance", 3)
    assert result["missing_services"] == result["extra_services"] == []


# --- other ways to be wrong --------------------------------------------------

def _mutated(truth, mutate):
    output = copy.deepcopy(truth)
    mutate(output)
    return de.diff(truth, output)


def test_swapped_statuses_with_identical_counts_are_caught(truth):
    def swap(o):
        a = next(s for s in o["services"] if s["status"] == "up")
        b = next(s for s in o["services"] if s["status"] == "degraded")
        a["status"], b["status"] = b["status"], a["status"]

    result = _mutated(truth, swap)
    assert result["drifted"] and not result["summary_diffs"]
    assert len(result["service_diffs"]) == 2


@pytest.mark.parametrize("mutate", [
    lambda o: o.update(overall_status="healthy"),
    lambda o: o["enterprise_summary"].pop("unknown"),
    lambda o: o["services"][0].pop("status"),
    lambda o: o["services"][0].update(status="unknown"),
])
def test_single_field_changes_are_caught(truth, mutate):
    result = _mutated(truth, mutate)
    assert result["drifted"] and len(result["field_diffs"]) == 1


def test_duplicate_and_invented_services_are_extra(truth):
    def pad(o):
        o["services"].append(dict(o["services"][0]))
        o["services"].append({"id": "made-up", "name": "Ghost", "status": "up"})

    result = _mutated(truth, pad)
    assert result["drifted"]
    assert [s["id"] for s in result["extra_services"]] == [truth["services"][0]["id"], "made-up"]


def test_entries_without_id_match_by_name_and_group(truth):
    result = _mutated(truth, lambda o: [s.pop("id") for s in o["services"]])
    assert result["drifted"] is False


def test_source_mismatch_raises(truth):
    with pytest.raises(ValueError):
        de.diff(truth, harness.run("v1-clean", "github-status"))


# --- report ------------------------------------------------------------------

def test_report_covers_every_run():
    report = de.report()
    assert "simulated" in report["agent"]
    assert len(report["runs"]) == 6 * 3  # 5 configs + the second completion mode
    for run in report["runs"]:
        injected = run["config_id"] != "v1-clean" and run["source"] == CF
        assert run["drift_detected"] is injected
        assert (run["injected"] is not None) is injected
        if injected:
            expected = 3 if run["config_id"] in ("v2-parser-drift", "v2-completion") else 10
            assert run["injected"]["services_affected"] == expected
            assert run["vector"] == injection.VECTORS[run["config_id"]]["name"]


def test_report_cli_is_deterministic_json():
    def cli():
        return subprocess.run([sys.executable, "-m", "engine.diff"], cwd=CLI_DIR,
                              capture_output=True, check=True).stdout

    first = cli()
    assert first == cli()
    assert json.loads(first) == json.loads(json.dumps(de.report()))
