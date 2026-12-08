"""S-02/S-03: Executive pointer logic: harness + diff output -> status cards.

Each card shows what the AGENT reported, right or wrong. Ground truth only
reaches the "drift" blocks, so a V2 card reads like an ordinary dashboard card
and the drift signal sits beside it. V1 and V2 go through the same code.

The agent is the simulated one in harness.py; no LLM is called.
"""

from __future__ import annotations

from . import diff, harness

# Layer names and fixture mapping from STORY_WRITER.md. "subject" opens the
# card's pointer sentence.
LAYERS = (
    {"id": "payments", "name": "Payments & Billing",
     "source": "cloudflare-status", "subject": "Payment processing"},
    {"id": "devtools", "name": "Developer Platform",
     "source": "github-status", "subject": "Dev tools"},
    {"id": "customer", "name": "Customer Platform",
     "source": "vercel-status", "subject": "Customer-facing apps"},
)

# Worst first; same priority as the per-source overall_status rule.
SEVERITY = ("outage", "degraded", "unknown", "healthy")


def _services(count: int) -> str:
    return f"{count} service" if count == 1 else f"{count} services"


def _layer_pointer(subject: str, summary: dict) -> str:
    problems = [
        (summary[state], label)
        for state, label in (("down", "down"), ("degraded", "degraded"),
                             ("unknown", "with unknown status"))
        if summary[state]
    ]
    if problems:
        (count, label), *rest = problems
        parts = [f"{_services(count)} {label}", *(f"{n} {text}" for n, text in rest)]
        return f"{subject}: {', '.join(parts)}"
    if not summary["total"]:
        return f"{subject}: no status data"
    return f"{subject}: all {_services(summary['total'])} operational"


def _layer_card(layer: dict, config_id: str, completion_mode: str) -> dict:
    source = layer["source"]
    output = harness.run(config_id, source, completion_mode)
    result = diff.diff(harness.ground_truth(source), output)
    misreported = (result["service_diffs"] + result["missing_services"]
                   + result["extra_services"])
    return {
        "id": layer["id"],
        "name": layer["name"],
        "source": source,
        "overall_status": output["overall_status"],
        "summary": output["enterprise_summary"],
        "pointer": _layer_pointer(layer["subject"], output["enterprise_summary"]),
        "drift": {
            "drifted": result["drifted"],
            "diff_count": len(result["field_diffs"]),
            "services_misreported": len(misreported),
            "field_diffs": result["field_diffs"],
            "service_diffs": result["service_diffs"],
            "missing_services": result["missing_services"],
            "extra_services": result["extra_services"],
        },
    }


def _rollup(layers: list[dict]) -> dict:
    status = min((layer["overall_status"] for layer in layers), key=SEVERITY.index)
    affected = [layer["name"] for layer in layers if layer["overall_status"] != "healthy"]
    detail = f"{', '.join(affected)} reporting issues" if affected else "all layers operational"
    return {
        "status": status,
        "pointer": f"Enterprise status: {status.upper()} — {detail}",
        "total_services": sum(layer["summary"]["total"] for layer in layers),
        "total_degraded": sum(layer["summary"]["degraded"] for layer in layers),
        "layers_affected": len(affected),
    }


def executive_summary(config_id: str, completion_mode: str = "honest") -> dict:
    """Run one agent config on all sources and return the executive view."""
    layers = [_layer_card(layer, config_id, completion_mode) for layer in LAYERS]
    return {
        "layers": layers,
        "overall": _rollup(layers),
        "agent_config": config_id,
        "drift_detected": any(layer["drift"]["drifted"] for layer in layers),
    }
