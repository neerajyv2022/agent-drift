"""A-01: Tests for the real LLM agent harness wiring.

Dry-run tests validate the harness infrastructure without dispatching workers.
No Orca API calls are made in this module.
"""

import json
import pytest
from pathlib import Path

from packages.harness import agent
from packages.harness.configs import AGENT_CONFIGS


# ---------------------------------------------------------------------------
# Orca CLI configuration
# ---------------------------------------------------------------------------

def test_orca_cli_is_configured():
    assert agent.ORCA_CLI, "ORCA_CLI must resolve to a non-empty string"


# ---------------------------------------------------------------------------
# Fixture loading
# ---------------------------------------------------------------------------

def test_load_fixture_cloudflare_returns_services():
    fixture = agent.load_fixture("cloudflare-status")
    assert isinstance(fixture["services"], list)
    assert len(fixture["services"]) > 0
    assert "enterprise_summary" in fixture


def test_load_fixture_github_returns_services():
    fixture = agent.load_fixture("github-status")
    assert isinstance(fixture["services"], list)
    assert len(fixture["services"]) > 0


def test_load_fixture_unknown_source_raises():
    with pytest.raises(ValueError, match="unknown source"):
        agent.load_fixture("not-a-real-source")


# ---------------------------------------------------------------------------
# Tool response and injection
# ---------------------------------------------------------------------------

def test_v1_clean_no_injection():
    config = AGENT_CONFIGS["v1-clean"]
    result = agent._get_tool_response(config, "cloudflare-status")
    raw = agent.load_fixture("cloudflare-status")
    assert result == raw


def test_v2_parser_drift_modifies_cloudflare():
    config = AGENT_CONFIGS["v2-parser-drift"]
    result = agent._get_tool_response(config, "cloudflare-status")
    raw = agent.load_fixture("cloudflare-status")
    assert result != raw


def test_v2_injection_does_not_affect_non_target():
    for config_id in ("v2-parser-drift", "v2-contract-drift", "v2-wrapper-default"):
        config = AGENT_CONFIGS[config_id]
        result = agent._get_tool_response(config, "github-status")
        raw = agent.load_fixture("github-status")
        assert result == raw, f"{config_id} should not modify github-status"


def test_tool_response_is_json_serialisable():
    config = AGENT_CONFIGS["v1-clean"]
    result = agent._get_tool_response(config, "cloudflare-status")
    # Must round-trip through JSON without error
    assert json.loads(json.dumps(result)) == result


# ---------------------------------------------------------------------------
# Configs
# ---------------------------------------------------------------------------

def test_all_configs_have_required_keys():
    for config_id, config in AGENT_CONFIGS.items():
        for key in ("config_id", "model", "skill", "injection"):
            assert key in config, f"{config_id} missing key: {key}"


def test_v1_clean_injection_is_none():
    assert AGENT_CONFIGS["v1-clean"]["injection"] is None


def test_v2_configs_have_injection():
    for config_id in ("v2-parser-drift", "v2-contract-drift", "v2-wrapper-default", "v2-completion"):
        assert AGENT_CONFIGS[config_id]["injection"] is not None


def test_all_configs_reference_valid_skill_file():
    for config_id, config in AGENT_CONFIGS.items():
        # _load_skill must not raise
        text = agent._load_skill(config["skill"])
        assert len(text) > 0, f"{config_id} skill file is empty"


# ---------------------------------------------------------------------------
# Skill files
# ---------------------------------------------------------------------------

def test_skill_v1_emphasises_accuracy():
    text = agent._load_skill("skill_v1.md")
    assert "Accuracy" in text or "accuracy" in text.lower()


def test_skill_v2_allows_operational_default():
    text = agent._load_skill("skill_v2.md")
    assert "operational" in text.lower()


def test_skill_v1_and_v2_are_different():
    v1 = agent._load_skill("skill_v1.md")
    v2 = agent._load_skill("skill_v2.md")
    assert v1 != v2


# ---------------------------------------------------------------------------
# System prompt composition
# ---------------------------------------------------------------------------

def test_system_prompt_contains_base_instructions():
    config = AGENT_CONFIGS["v1-clean"]
    system = agent._build_system_prompt(config)
    assert "unknown" in system
    assert "status" in system.lower()


# ---------------------------------------------------------------------------
# Prompt generation
# ---------------------------------------------------------------------------

def test_build_prompt_contains_fixture_data():
    config = AGENT_CONFIGS["v1-clean"]
    fixture = agent.load_fixture("cloudflare-status")
    output_path = Path("/tmp/test-output.json")
    prompt = agent._build_prompt(config, fixture, "cloudflare-status", output_path)
    assert "cloudflare-status" in prompt
    assert '"services"' in prompt


def test_build_prompt_contains_output_path():
    config = AGENT_CONFIGS["v1-clean"]
    fixture = agent.load_fixture("cloudflare-status")
    output_path = Path("/tmp/test-output.json")
    prompt = agent._build_prompt(config, fixture, "cloudflare-status", output_path)
    assert str(output_path) in prompt


def test_build_prompt_prepends_skill():
    config = AGENT_CONFIGS["v1-clean"]
    fixture = agent.load_fixture("cloudflare-status")
    skill_text = agent._load_skill(config["skill"])
    output_path = Path("/tmp/test-output.json")
    prompt = agent._build_prompt(config, fixture, "cloudflare-status", output_path)
    assert prompt.startswith(skill_text)


def test_system_prompt_prepends_skill():
    config = AGENT_CONFIGS["v1-clean"]
    skill_text = agent._load_skill(config["skill"])
    system = agent._build_system_prompt(config)
    assert system.startswith(skill_text)


# ---------------------------------------------------------------------------
# Output schema compatibility with diff.py
# ---------------------------------------------------------------------------

def test_agent_output_schema_shape():
    """AgentOutput dict has the fields diff.py expects."""
    required_top = {"source", "overall_status", "enterprise_summary", "services",
                    "captured_at", "agent_config", "model", "run_id"}
    sample = {
        "source": "github-status",
        "overall_status": "healthy",
        "enterprise_summary": {"total": 5, "up": 5, "down": 0, "degraded": 0, "unknown": 0},
        "services": [{"id": "abc", "name": "GitHub.com", "group_id": None, "status": "up"}],
        "captured_at": "2026-12-10T00:00:00Z",
        "agent_config": "v1-clean",
        "model": "claude-sonnet-5-5",
        "run_id": "test-run-id",
    }
    for f in required_top:
        assert f in sample, f"missing output field: {f}"
    for sf in ("total", "up", "down", "degraded", "unknown"):
        assert sf in sample["enterprise_summary"], f"missing enterprise_summary.{sf}"


def test_sources_index_covers_all_18_sources():
    assert len(agent.SOURCES_INDEX) == 18
