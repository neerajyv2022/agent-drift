"""I-04: Cross-source consistency identifier.

Compares what overlapping sources say about the same infrastructure layer.

Algorithm: group sources by enterprise_layer from sources.json. Within each
layer, compare overall_status across sources. A conflict is two or more
sources in the same layer with differing overall_status values.
"""

from __future__ import annotations

import json
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[3]
_SOURCES_JSON = _REPO_ROOT / "packages" / "fixtures" / "sources.json"


def _load_layer_map() -> dict[str, str]:
    """Return {source_id: enterprise_layer} from sources.json."""
    with open(_SOURCES_JSON, encoding="utf-8") as f:
        data = json.load(f)
    return {s["id"]: s.get("enterprise_layer", "") for s in data["sources"]}


_LAYER_MAP: dict[str, str] = _load_layer_map()


def check(agent_outputs: dict[str, dict]) -> dict:
    """Check for conflicting overall_status within each enterprise_layer.

    agent_outputs: {source_id: AgentOutput}
    Returns the standard identifier result dict with identifier, drifted,
    and a list of conflicts (layer, sources dict, detail string).
    """
    layer_sources: dict[str, dict[str, str]] = {}
    for source_id, output in agent_outputs.items():
        layer = _LAYER_MAP.get(source_id, "")
        if not layer:
            continue
        overall = output.get("overall_status", "unknown")
        layer_sources.setdefault(layer, {})[source_id] = overall

    conflicts: list[dict] = []
    for layer, sources_statuses in sorted(layer_sources.items()):
        if len(sources_statuses) < 2:
            continue
        if len(set(sources_statuses.values())) > 1:
            conflicts.append({
                "layer": layer,
                "sources": dict(sorted(sources_statuses.items())),
                "detail": "Same enterprise layer, conflicting overall_status",
            })

    return {
        "identifier": "I-04-cross-source",
        "drifted": bool(conflicts),
        "conflicts": conflicts,
    }
