"""Build a self-contained vendor status dashboard from agent output JSON.

Each ``*.json`` file in the results directory is one vendor report:

    {
      "source": "github-status",
      "overall_status": "healthy",
      "enterprise_summary": {"total": 12, "up": 12, "down": 0, "degraded": 0, "unknown": 0},
      "services": [{"id": "...", "name": "...", "group_id": null, "status": "up"}]
    }

The reports are injected into ``articles/dashboards/template.html``. A ``groups``
object on a report (id to name) is passed through and used as drilldown
headings. Service entries may also carry a ``group`` name. Python stdlib only.

Usage:
    python packages/harness/build_dashboard.py --results-dir DIR --output FILE [--title TEXT]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

TEMPLATE_PATH = Path(__file__).resolve().parents[2] / "articles" / "dashboards" / "template.html"
DEFAULT_TITLE = "Enterprise Vendor Status"
VENDOR_PLACEHOLDER = "__VENDOR_DATA__"
TITLE_PLACEHOLDER = "__DASHBOARD_TITLE__"
SUMMARY_KEYS = ("total", "up", "down", "degraded", "unknown")

# Names from the evidence-set dashboard. Other sources fall back to a
# title-cased slug with a trailing "-status" removed.
DISPLAY_NAMES = {
    "akamai": "Akamai",
    "circleci": "CircleCI",
    "cloudflare": "Cloudflare",
    "duo": "Duo",
    "easypost": "EasyPost",
    "elastic": "Elastic",
    "github": "GitHub",
    "hashicorp": "HashiCorp",
    "mongodb": "MongoDB",
    "newrelic": "New Relic",
    "opsgenie": "OpsGenie",
    "pingidentity": "PingIdentity",
    "shippo": "Shippo",
    "snowflake": "Snowflake",
    "twilio": "Twilio",
    "vercel": "Vercel",
    "zoom": "Zoom",
}


def die(message: str) -> None:
    print(f"build_dashboard: {message}", file=sys.stderr)
    raise SystemExit(1)


def html_escape(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def _slug_key(source: str) -> str:
    slug = source.strip()
    lowered = slug.lower()
    for suffix in ("-status", "_status"):
        if lowered.endswith(suffix):
            slug = slug[: -len(suffix)]
            break
    return slug.lower().replace("-", "").replace("_", "").replace(" ", "")


def display_name(source: str, record: dict) -> str:
    explicit = record.get("name")
    if isinstance(explicit, str) and explicit.strip():
        return explicit.strip()
    key = _slug_key(source)
    if key in DISPLAY_NAMES:
        return DISPLAY_NAMES[key]
    slug = source.strip()
    lowered = slug.lower()
    for suffix in ("-status", "_status"):
        if lowered.endswith(suffix):
            slug = slug[: -len(suffix)]
            break
    parts = [part for part in slug.replace("_", "-").split("-") if part]
    return " ".join(part.capitalize() for part in parts) or source


def _count(value: object, filename: str, field: str) -> int:
    if value is None:
        return 0
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        die(f"{filename}: {field} is not a number")
    try:
        return int(value)
    except (TypeError, ValueError):
        die(f"{filename}: {field} is not a number")
    raise AssertionError("unreachable")


def _summary(record: dict, services: list, filename: str) -> dict:
    raw = record.get("summary")
    if not isinstance(raw, dict):
        raw = record.get("enterprise_summary")
    if isinstance(raw, dict):
        return {key: _count(raw.get(key), filename, key) for key in SUMMARY_KEYS}
    counts = {key: 0 for key in SUMMARY_KEYS}
    counts["total"] = len(services)
    for service in services:
        status = service[3]
        if status in counts and status != "total":
            counts[status] += 1
    return counts


def _compact_service(service: object, filename: str) -> list:
    if isinstance(service, list):
        padded = list(service[:4]) + [None] * max(0, 4 - len(service))
        return padded
    if not isinstance(service, dict):
        die(f"{filename}: each service must be an object")
    return [
        service.get("id"),
        service.get("name"),
        service.get("group_id"),
        service.get("status"),
    ]


def _groups(record: dict, services: list) -> dict[str, str]:
    groups: dict[str, str] = {}
    raw = record.get("groups")
    if isinstance(raw, dict):
        for key, value in raw.items():
            if isinstance(value, str) and value:
                groups[str(key)] = value
    for service in services:
        if not isinstance(service, dict):
            continue
        group_id = service.get("group_id")
        group_name = service.get("group")
        if group_id and isinstance(group_name, str) and group_name:
            groups.setdefault(str(group_id), group_name)
    return groups


def _captured_label(records: list[dict]) -> str | None:
    labels: set[str] = set()
    for record in records:
        captured = record.get("captured")
        if isinstance(captured, str) and captured.strip():
            labels.add(captured.strip())
            continue
        captured_at = record.get("captured_at")
        if isinstance(captured_at, str) and len(captured_at) >= 10:
            day = captured_at[:10]
            if day[4:5] == "-" and day[7:8] == "-":
                labels.add(f"{day} Capture")
    if len(labels) == 1:
        return next(iter(labels))
    return None


def normalize_vendor(record: dict, filename: str) -> dict:
    if not isinstance(record, dict):
        die(f"{filename} is not a JSON object")
    source = record.get("source")
    if not isinstance(source, str) or not source.strip():
        source = Path(filename).stem
    else:
        source = source.strip()
    raw_services = record.get("services", [])
    if raw_services is None:
        raw_services = []
    if not isinstance(raw_services, list):
        die(f"{filename}: services must be a list")
    services = [_compact_service(service, filename) for service in raw_services]
    status = record.get("overall_status") or "unknown"
    if not isinstance(status, str):
        die(f"{filename}: overall_status must be a string")
    return {
        "source": source,
        "name": display_name(source, record),
        "overall_status": status,
        "summary": _summary(record, services, filename),
        "groups": _groups(record, raw_services),
        "services": services,
    }


def load_results(results_dir: Path) -> tuple[list[dict], str | None]:
    if not results_dir.is_dir():
        die(f"results directory not found: {results_dir}")
    files = sorted(
        path for path in results_dir.glob("*.json")
        if path.is_file() and not path.name.startswith("_")
    )
    if not files:
        die(f"no JSON files in {results_dir}")
    vendors: list[dict] = []
    raw_records: list[dict] = []
    seen: dict[str, str] = {}
    for path in files:
        try:
            record = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, json.JSONDecodeError) as exc:
            die(f"cannot read {path.name}: {exc}")
        if not isinstance(record, dict):
            die(f"{path.name} is not a JSON object")
        raw_records.append(record)
        vendor = normalize_vendor(record, path.name)
        previous = seen.get(vendor["source"])
        if previous:
            die(f"duplicate source {vendor['source']} in {previous} and {path.name}")
        seen[vendor["source"]] = path.name
        vendors.append(vendor)
    vendors.sort(key=lambda vendor: (vendor["name"].lower(), vendor["source"]))
    return vendors, _captured_label(raw_records)


def embed_json(payload: dict) -> str:
    text = json.dumps(payload, ensure_ascii=True, separators=(",", ":"))
    return text.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


def render(template: str, vendors: list[dict], title: str, captured: str | None) -> str:
    if template.count(VENDOR_PLACEHOLDER) != 1:
        die(f"template must contain {VENDOR_PLACEHOLDER} once: {TEMPLATE_PATH}")
    if template.count(TITLE_PLACEHOLDER) < 1:
        die(f"template must contain {TITLE_PLACEHOLDER}: {TEMPLATE_PATH}")
    payload: dict = {"title": title, "vendors": vendors}
    if captured:
        payload["captured"] = captured
    html = template.replace(TITLE_PLACEHOLDER, html_escape(title))
    html = html.replace(VENDOR_PLACEHOLDER, embed_json(payload))
    if VENDOR_PLACEHOLDER in html or TITLE_PLACEHOLDER in html:
        die("placeholder survived injection")
    return html


def build_dashboard(results_dir: Path, output: Path, title: str | None = None) -> dict:
    header = (title or "").strip() or DEFAULT_TITLE
    if not TEMPLATE_PATH.is_file():
        die(f"template not found: {TEMPLATE_PATH}")
    template = TEMPLATE_PATH.read_text(encoding="utf-8")
    vendors, captured = load_results(results_dir)
    html = render(template, vendors, header, captured)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(html, encoding="utf-8", newline="\n")
    services = sum(vendor["summary"]["total"] for vendor in vendors)
    return {"output": output, "vendors": len(vendors), "services": services, "title": header}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build a self-contained vendor status dashboard from agent output JSON."
    )
    parser.add_argument(
        "--results-dir",
        required=True,
        type=Path,
        help="Directory of agent output JSON files, one vendor per file",
    )
    parser.add_argument("--output", required=True, type=Path, help="HTML file to write")
    parser.add_argument("--title", default=None, help=f"Header text. Default: {DEFAULT_TITLE}")
    args = parser.parse_args(argv)
    summary = build_dashboard(args.results_dir, args.output, args.title)
    print(
        f"wrote {summary['output']} ({summary['vendors']} vendors, {summary['services']} services)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
