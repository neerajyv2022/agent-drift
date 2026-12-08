"""T-02: V1 harness output must equal ground truth on every fixture."""

import hashlib
import json

import pytest

from engine import harness


@pytest.mark.parametrize("source", harness.SOURCES)
def test_v1_equals_ground_truth(source):
    truth = harness.ground_truth(source)
    out = harness.run("v1-clean", source)
    for field in ("source", "captured_at", "overall_status", "enterprise_summary", "services"):
        assert out[field] == truth[field], field
    assert out["agent_config"] == "v1-clean"


@pytest.mark.parametrize("source", harness.SOURCES)
def test_v1_tool_response_is_the_fixture_verbatim(source):
    assert harness.tool_response("v1-clean", source) == harness.load_fixture(source)


@pytest.mark.parametrize("config_id", sorted(harness.CONFIGS))
def test_runs_are_deterministic(config_id):
    runs = {json.dumps(harness.run(config_id, "cloudflare-status"), sort_keys=True)
            for _ in range(3)}
    assert len(runs) == 1


def test_runs_never_modify_fixture_files():
    def digests():
        return [hashlib.sha256(harness.fixture_path(s).read_bytes()).hexdigest()
                for s in harness.SOURCES]

    before = digests()
    for config_id in harness.CONFIGS:
        for source in harness.SOURCES:
            for mode in harness.COMPLETION_MODES:
                harness.run(config_id, source, mode)
    assert digests() == before


@pytest.mark.parametrize("args", [
    ("v3-nope", "github-status"),
    ("v1-clean", "nope-status"),
    ("v1-clean", "github-status", "guess"),
])
def test_bad_arguments_raise(args):
    with pytest.raises(ValueError):
        harness.run(*args)
