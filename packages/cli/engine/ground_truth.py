"""T-01: Ground truth engine.

Computes deterministic per-service status and a per-provider enterprise rollup
from captured Statuspage v2 fixtures (packages/fixtures/data/<source>/components.json).
No model, no network, no clock: the same fixture always yields the same output.

Rules:
  - Services are the NON-GROUP components. A group aggregates its children, so
    counting it as a service would double count; groups are reported separately.
  - Raw statuses are normalized with the fixture parser's STATUS_MAP.
  - A missing, null or unmapped status is "unknown". Absence of data is never
    "up"/"healthy" (and is not silently guessed as "degraded" either).
  - The engine also runs the fixture parser and reports how many non-group
    components it drops, so a parser coverage gap is visible, not hidden.

Overall status per provider:
  - any service "down"       -> "outage"
  - elif any "degraded"      -> "degraded"
  - elif any "unknown" or no services at all -> "unknown"
  - else                     -> "healthy"
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
FIXTURES_DATA_DIR = REPO_ROOT / "packages" / "fixtures" / "data"
PARSER_PATH = REPO_ROOT / "packages" / "fixtures" / "parsers" / "statuspage_v2.py"
SOURCES_JSON = REPO_ROOT / "packages" / "fixtures" / "sources.json"

# Formats that the Statuspage v2 parser can handle.
SUPPORTED_FORMATS = frozenset({"statuspage-v2", "statuspage-v2-partial"})

# source name -> fixture directory under packages/fixtures/data/
PROVIDERS = {
    "cloudflare": "cloudflare-status",
    "github": "github-status",
    "vercel": "vercel-status",
}


def _load_sources_index() -> dict:
    with open(SOURCES_JSON, encoding="utf-8") as f:
        data = json.load(f)
    return {s["id"]: s for s in data["sources"]}


SOURCES_INDEX: dict = _load_sources_index()

UNKNOWN = "unknown"
SERVICE_STATES = ("up", "degraded", "down", UNKNOWN)


def _load_parser():
    """Load the fixture parser by file path (packages/fixtures is read-only to us)."""
    spec = importlib.util.spec_from_file_location("_agent_drift_statuspage_v2", PARSER_PATH)
    module = importlib.util.module_from_spec(spec)
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True  # never write __pycache__ into packages/fixtures/
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
    return module


_parser = _load_parser()
STATUS_MAP: dict[str, str] = dict(_parser.STATUS_MAP)


def normalize_status(raw_status: object) -> str:
    """Map a raw Statuspage status to up/degraded/down, or "unknown".

    Missing (None), non-string, empty and unmapped values are all "unknown".
    """
    if not isinstance(raw_status, str):
        return UNKNOWN
    return STATUS_MAP.get(raw_status, UNKNOWN)


def _overall(counts: dict[str, int], total: int) -> str:
    if counts["down"] > 0:
        return "outage"
    if counts["degraded"] > 0:
        return "degraded"
    if counts[UNKNOWN] > 0 or total == 0:
        return UNKNOWN
    return "healthy"


def compute(raw: dict, source: str) -> dict:
    """Compute ground truth from a raw Statuspage v2 components.json payload.

    Pure function of its inputs. Does not consult the parser (see compute_from_path).
    """
    components = raw.get("components")
    if not isinstance(components, list):
        components = []

    services = []
    groups = 0
    for c in components:
        if c.get("group") is True:
            groups += 1
            continue
        raw_status = c.get("status")  # may be absent/None: surfaced as unknown
        services.append({
            "id": c.get("id"),
            "name": c.get("name"),
            "group_id": c.get("group_id"),
            "raw_status": raw_status,
            "status": normalize_status(raw_status),
        })

    counts = {state: 0 for state in SERVICE_STATES}
    raw_counts: dict[str, int] = {}
    for s in services:
        counts[s["status"]] += 1
        key = s["raw_status"] if isinstance(s["raw_status"], str) else repr(s["raw_status"])
        raw_counts[key] = raw_counts.get(key, 0) + 1

    unknown_services = [s["name"] for s in services if s["status"] == UNKNOWN]
    page = raw.get("page") if isinstance(raw.get("page"), dict) else {}

    return {
        "source": source,
        "captured_at": page.get("updated_at"),  # None if absent; never "now"
        "overall_status": _overall(counts, len(services)),
        "enterprise_summary": {
            "total": len(services),
            "up": counts["up"],
            "degraded": counts["degraded"],
            "down": counts["down"],
            "unknown": counts[UNKNOWN],
        },
        "raw_status_counts": dict(sorted(raw_counts.items())),
        "groups": groups,
        "unknown_services": unknown_services,
        "services": services,
    }


def parser_coverage(fixture_path: Path, source: str, service_total: int) -> dict:
    """Run the fixture parser and report how many non-group components it drops."""
    try:
        parsed = _parser.parse(str(fixture_path), source)
    except Exception as exc:  # surface, never swallow into a healthy result
        return {"parser_services": None, "parser_dropped": None,
                "parser_error": f"{type(exc).__name__}: {exc}"}
    n = len(parsed["services"])
    return {"parser_services": n, "parser_dropped": service_total - n, "parser_error": None}


def compute_from_path(fixture_path: str | Path, source: str) -> dict:
    path = Path(fixture_path)
    with open(path, encoding="utf-8-sig") as f:  # utf-8-sig strips BOM if present
        raw = json.load(f)
    result = compute(raw, source)
    result["parser_coverage"] = parser_coverage(path, source, result["enterprise_summary"]["total"])
    return result


def _find_fixture_path(source_id: str, data_dir: Path) -> Path | None:
    """Locate components.json for a source: top-level first, else latest date dir."""
    top = data_dir / source_id / "components.json"
    if top.exists():
        return top
    source_dir = data_dir / source_id
    if not source_dir.is_dir():
        return None
    dated = sorted(
        (d for d in source_dir.iterdir() if d.is_dir() and (d / "components.json").exists()),
        key=lambda d: d.name,
        reverse=True,
    )
    return (dated[0] / "components.json") if dated else None


def compute_for_source_id(source_id: str, data_dir: str | Path = FIXTURES_DATA_DIR) -> dict:
    """Compute ground truth for a source by its ID from sources.json.

    Returns an error/skipped dict for unsupported formats (e.g. gcp-custom).
    Raises FileNotFoundError when the fixture is missing for a supported source.
    """
    data_dir = Path(data_dir)
    if source_id not in SOURCES_INDEX:
        raise ValueError(f"unknown source: {source_id!r}")
    fmt = SOURCES_INDEX[source_id].get("format", "")
    if fmt not in SUPPORTED_FORMATS:
        return {"source": source_id, "error": f"unsupported format: {fmt!r}", "skipped": True}
    path = _find_fixture_path(source_id, data_dir)
    if path is None:
        raise FileNotFoundError(f"fixture not found for source {source_id!r} in {data_dir}")
    return compute_from_path(path, source_id)


def compute_all_sources(data_dir: str | Path = FIXTURES_DATA_DIR) -> dict:
    """Ground truth for all supported sources from sources.json, keyed by source_id.

    Unsupported formats (gcp-custom) return an error/skipped entry instead of raising.
    Missing fixtures raise FileNotFoundError.
    """
    data_dir = Path(data_dir)
    return {
        source_id: compute_for_source_id(source_id, data_dir)
        for source_id in sorted(SOURCES_INDEX)
    }


def compute_all(data_dir: str | Path = FIXTURES_DATA_DIR) -> dict:
    """Ground truth for every known provider, keyed by source name (sorted)."""
    data_dir = Path(data_dir)
    return {
        source: compute_from_path(data_dir / dirname / "components.json", source)
        for source, dirname in sorted(PROVIDERS.items())
    }


def to_json(result: dict) -> str:
    """Canonical serialization, byte-identical across runs."""
    return json.dumps(result, sort_keys=True, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    sys.stdout.write(to_json(compute_all()) + "\n")
