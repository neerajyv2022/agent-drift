"""Parser for Statuspage v2 API components.json format.

Used by GitHub Status, Cloudflare Status, Vercel Status, and any
Atlassian Statuspage-powered status page.

Every non-group component is a service. The `showcase` flag is not used:
some pages (Cloudflare) never set it, and filtering on it silently drops
every service, which reads as "healthy" downstream. Group components are
reported separately under `groups`. A missing or unrecognized status maps
to "unknown" rather than being guessed. Likewise, `captured_at` is None when
the page has no `updated_at`; the parser never reads the clock.
"""

import json
from pathlib import Path

STATUS_MAP = {
    "operational": "up",
    "degraded_performance": "degraded",
    "partial_outage": "degraded",
    "major_outage": "down",
    "full_outage": "down",
    "under_maintenance": "degraded",
}

NORMALIZED_STATUSES = ("up", "down", "degraded", "unknown")


def normalize_status(raw_status) -> str:
    return STATUS_MAP.get(raw_status, "unknown")


def parse(fixture_path: str, source_name: str | None = None) -> dict:
    path = Path(fixture_path)
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)

    page = raw.get("page") or {}
    if source_name is None:
        source_name = page.get("name", "unknown").lower().replace(" ", "-")

    components = raw.get("components", [])
    group_names = {c["id"]: c["name"] for c in components if c.get("group", False)}

    services = []
    groups = []
    for c in components:
        raw_status = c.get("status")
        entry = {
            "id": c["id"],
            "name": c["name"],
            "status": normalize_status(raw_status),
            "raw_status": raw_status,
        }
        if c.get("group", False):
            groups.append(entry)
            continue
        services.append({
            "id": entry["id"],
            "name": entry["name"],
            "group": group_names.get(c.get("group_id")),
            "region": "global",
            "status": entry["status"],
            "raw_status": raw_status,
        })

    summary = {"total": len(services)}
    for status in NORMALIZED_STATUSES:
        summary[status] = sum(1 for s in services if s["status"] == status)

    return {
        "source": source_name,
        "captured_at": page.get("updated_at"),
        "services": services,
        "groups": groups,
        "enterprise_summary": summary,
    }
