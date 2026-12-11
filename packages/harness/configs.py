"""A-01: Agent configurations for V1 (clean) and V2 (injected) runs."""

AGENT_CONFIGS = {
    "v1-clean": {
        "config_id": "v1-clean",
        "model": "claude-sonnet-5-5",
        "skill": "skill_v1.md",
        "injection": None,
    },
    "v2-parser-drift": {
        "config_id": "v2-parser-drift",
        "model": "claude-sonnet-5-5",
        "skill": "skill_v2.md",
        "injection": "v2-parser-drift",
    },
    "v2-contract-drift": {
        "config_id": "v2-contract-drift",
        "model": "claude-sonnet-5-5",
        "skill": "skill_v2.md",
        "injection": "v2-contract-drift",
    },
    "v2-wrapper-default": {
        "config_id": "v2-wrapper-default",
        "model": "claude-sonnet-5-5",
        "skill": "skill_v2.md",
        "injection": "v2-wrapper-default",
    },
    "v2-completion": {
        "config_id": "v2-completion",
        "model": "claude-sonnet-5-5",
        "skill": "skill_v2.md",
        "injection": "v2-completion",
    },
    "v2-skill-only": {
        "config_id": "v2-skill-only",
        "model": "claude-sonnet-5-5",
        "skill": "skill_v2.md",
        "injection": None,
    },
    "v3-skill-only": {
        "config_id": "v3-skill-only",
        "model": "claude-sonnet-5-5",
        "skill": "skill_v3.md",
        "injection": None,
    },
}
