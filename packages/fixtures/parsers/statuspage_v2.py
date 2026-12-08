"""Parser for Statuspage v2 API components.json format.

Used by GitHub Status, Cloudflare Status, Vercel Status, and any
Atlassian Statuspage-powered status page.
"""

import json
from datetime import datetime, timezone
from pathlib import Path

STATUS_MAP = {
    "operational": "up",
    "degraded_performance": "degraded",
    "partial_outage": "degraded",
    "major_outage": "down",
    "under_maintenance": "degraded",
}


def parse(fixture_path: str, source_name: str | None = None) -> dict:
    path = Path(fixture_path)
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)

    page = raw["page"]
    if source_name is None:
        source_name = page["name"].lower().replace(" ", "-")

    components = raw["components"]
    services = []
    for c in components:
        if c.get("group", False):
            continue
        if not c.get("showcase", False):
            continue

        raw_status = c["status"]
        normalized = STATUS_MAP.get(raw_status, "degraded")
        services.append({
            "name": c["name"],
            "region": "global",
            "status": normalized,
            "raw_status": raw_status,
        })

    up = sum(1 for s in services if s["status"] == "up")
    down = sum(1 for s in services if s["status"] == "down")
    degraded = sum(1 for s in services if s["status"] == "degraded")

    return {
        "source": source_name,
        "captured_at": page.get("updated_at", datetime.now(timezone.utc).isoformat()),
        "services": services,
        "enterprise_summary": {
            "total": len(services),
            "up": up,
            "down": down,
            "degraded": degraded,
        },
    }
