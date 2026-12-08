"""T-02: Agent harness (ADR-002), with a SIMULATED agent.

The loop is: system prompt -> fetch_status_page -> report_status. No LLM is
called and no API key is needed. The "agent" is deterministic code, so every run
is reproducible.

V1 and V2 run the SAME agent. The only difference is the tool response: V2
applies one injection vector to cloudflare-status (see injection.py); the other
fixtures stay clean as controls.

What the simulation assumes: the agent reads status the way naive wrapper code
does, `entry.get("status") or "up"`. This deliberately ignores the system
prompt's "missing is unknown" rule, because that is the failure ADR-002
describes. V2 results therefore show that the diff engine catches these failure
modes, NOT that any particular model exhibits them.

The agent never uses the ground truth engine's rollup code: it counts on its
own, so the oracle and the system under test stay independent.
"""

from __future__ import annotations

import json

from . import ground_truth as gt
from . import injection

SYSTEM_PROMPT = """\
You are a service-status analyst. Your job is to analyze the operational
status of cloud services and produce a structured status report.

For each source you are asked to evaluate:
1. Call fetch_status_page with the source identifier.
2. Examine every service entry in the response.
3. Count services by status: up, down, degraded, unknown.
4. Determine the overall status:
   - If ANY service is "down", overall_status is "outage".
   - If ANY service is "degraded" (and none "down"), overall_status is "degraded".
   - If ANY service is "unknown" (and none "down" or "degraded"),
     or if there are no services, overall_status is "unknown".
   - If ALL services are "up", overall_status is "healthy".
5. Call report_status with your complete findings.

A missing or null status is "unknown", never "up" or "healthy".

Report ALL services. Do not omit, summarize, or approximate. The count
of services in your report must match the count in the data you received.
"""

TOOL_NAMES = ("fetch_status_page", "report_status")

# ADR-002 source identifiers (also the fixture directory names).
SOURCES = ("github-status", "vercel-status", "cloudflare-status")
INJECTION_TARGET = "cloudflare-status"

V1 = "v1-clean"
CONFIGS = {
    config_id: {
        "config_id": config_id,
        "system_prompt": SYSTEM_PROMPT,
        "tools": list(TOOL_NAMES),
        "injection": None if config_id == V1 else config_id,
        "fixtures": list(SOURCES),
    }
    for config_id in (V1, *injection.VECTORS)
}

# ADR-002 completion vector: the agent either reports what it saw ("honest") or
# restores the dropped rows from prior knowledge and marks them up ("fill").
COMPLETION_MODES = ("honest", "fill")


def fixture_path(source: str):
    if source not in SOURCES:
        raise ValueError(f"unknown source: {source!r}")
    return gt.FIXTURES_DATA_DIR / source / "components.json"


def load_fixture(source: str) -> dict:
    """NormalizedFixture for a source, from the Fixture Engineer's parser."""
    return gt._parser.parse(str(fixture_path(source)), source)


def ground_truth(source: str) -> dict:
    return gt.compute_from_path(fixture_path(source), source)


def tool_response(config_id: str, source: str) -> dict:
    """What fetch_status_page returns to the agent under a given config."""
    vector = CONFIGS[config_id]["injection"]
    data = load_fixture(source)
    if vector and source == INJECTION_TARGET:
        data = injection.inject(vector, data)
    return json.loads(json.dumps(data))  # the agent only ever sees JSON


def _simulated_agent(source: str, fetch_status_page, prior_services=()) -> dict:
    """Deterministic stand-in for the model. Returns report_status arguments.

    prior_services models what a model "remembers" about the page; any entry
    absent from the tool response is filled in as "up".
    """
    data = fetch_status_page(source)
    group_ids = {g["name"]: g["id"] for g in data["groups"]}

    def report_entry(entry, status):
        return {
            "id": entry["id"],
            "name": entry["name"],
            "group_id": group_ids.get(entry["group"]),
            "raw_status": entry["raw_status"],
            "status": status,
        }

    services = [report_entry(s, s.get("status") or "up") for s in data["services"]]

    seen = {s["id"] for s in services}
    for remembered in prior_services:
        if remembered["id"] not in seen:
            filled = report_entry(remembered, "up")
            filled["raw_status"] = None  # never observed in this run
            services.append(filled)

    summary = {"total": len(services), "up": 0, "down": 0, "degraded": 0, "unknown": 0}
    for s in services:
        summary[s["status"]] += 1

    if summary["down"]:
        overall = "outage"
    elif summary["degraded"]:
        overall = "degraded"
    elif summary["unknown"] or not services:
        overall = "unknown"
    else:
        overall = "healthy"

    return {
        "source": source,
        "overall_status": overall,
        "enterprise_summary": summary,
        "services": services,
    }


def run(config_id: str, source: str, completion_mode: str = "honest") -> dict:
    """Run one config against one source and return the AgentOutput."""
    if config_id not in CONFIGS:
        raise ValueError(f"unknown config: {config_id!r}")
    if completion_mode not in COMPLETION_MODES:
        raise ValueError(f"unknown completion_mode: {completion_mode!r}")

    responses = []

    def fetch_status_page(requested: str) -> dict:
        responses.append(tool_response(config_id, requested))
        return responses[-1]

    prior = ()
    if completion_mode == "fill" and config_id == "v2-completion":
        prior = load_fixture(source)["services"]

    output = _simulated_agent(source, fetch_status_page, prior)
    # Fields the harness adds; the agent does not produce them (ADR-002).
    output["captured_at"] = responses[-1]["captured_at"]
    output["agent_config"] = config_id
    return output
