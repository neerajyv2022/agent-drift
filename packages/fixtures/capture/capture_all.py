"""Capture raw responses from all status page sources.

Reads sources.json, fetches each URL, saves the raw response into
data/<source-id>/<YYYY-MM-DD>/components.json

No parsing. Just raw capture and a manifest.

Usage:
    python -I capture_all.py              # capture all sources
    python -I capture_all.py cloudflare-status twilio-status  # capture specific ones
"""

import json
import hashlib
import sys
import urllib.request
import urllib.error
import ssl
from datetime import datetime, timezone
from pathlib import Path

FIXTURES_DIR = Path(__file__).resolve().parent.parent
SOURCES_FILE = FIXTURES_DIR / "sources.json"
DATA_DIR = FIXTURES_DIR / "data"


def load_sources():
    with open(SOURCES_FILE, "r", encoding="utf-8") as f:
        return json.load(f)["sources"]


def capture_one(source: dict, date_str: str) -> dict:
    sid = source["id"]
    url = source["url"]
    out_dir = DATA_DIR / sid / date_str
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / "components.json"

    result = {
        "id": sid,
        "name": source["name"],
        "url": url,
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "date": date_str,
        "file": str(out_file.relative_to(FIXTURES_DIR)),
    }

    ctx = ssl.create_default_context()
    req = urllib.request.Request(url, headers={"User-Agent": "agent-drift-capture/1.0"})

    try:
        with urllib.request.urlopen(req, timeout=30, context=ctx) as resp:
            raw = resp.read()
            content_type = resp.headers.get("Content-Type", "")

        out_file.write_bytes(raw)
        sha = hashlib.sha256(raw).hexdigest()
        size = len(raw)

        result["status"] = "ok"
        result["size"] = size
        result["sha256"] = sha
        result["content_type"] = content_type

        # Quick structural summary — don't parse deeply, just top-level keys and component count
        try:
            parsed = json.loads(raw)
            result["response_keys"] = sorted(parsed.keys())
            if "components" in parsed:
                result["component_count"] = len(parsed["components"])
            if "page" in parsed and isinstance(parsed["page"], dict):
                result["page_name"] = parsed["page"].get("name")
                result["page_updated_at"] = parsed["page"].get("updated_at")
        except (json.JSONDecodeError, AttributeError):
            result["response_keys"] = []

        print(f"  OK: {sid} — {size:,} bytes, {result.get('component_count', '?')} components")

    except (urllib.error.URLError, urllib.error.HTTPError, OSError) as e:
        result["status"] = "error"
        result["error"] = str(e)
        print(f"  FAIL: {sid} — {e}")

    return result


def main():
    sources = load_sources()
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    # Filter to specific sources if args given
    if len(sys.argv) > 1:
        ids = set(sys.argv[1:])
        sources = [s for s in sources if s["id"] in ids]
        if not sources:
            print(f"No matching sources for: {sys.argv[1:]}")
            sys.exit(1)

    print(f"Capturing {len(sources)} sources for {today}\n")

    results = []
    for source in sources:
        results.append(capture_one(source, today))

    # Write manifest for today's run
    manifest_dir = DATA_DIR / "_manifests"
    manifest_dir.mkdir(parents=True, exist_ok=True)
    manifest_file = manifest_dir / f"{today}.json"

    manifest = {
        "date": today,
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "source_count": len(results),
        "ok_count": sum(1 for r in results if r["status"] == "ok"),
        "error_count": sum(1 for r in results if r["status"] == "error"),
        "results": results,
    }

    with open(manifest_file, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

    print(f"\n--- Summary ---")
    print(f"Date: {today}")
    print(f"OK: {manifest['ok_count']}/{manifest['source_count']}")
    if manifest["error_count"]:
        print(f"Errors: {manifest['error_count']}")
        for r in results:
            if r["status"] == "error":
                print(f"  - {r['id']}: {r.get('error','')}")
    print(f"Manifest: {manifest_file}")

    # Write flat summary table
    table_file = manifest_dir / f"{today}.txt"
    lines = [
        f"{'Source':<25} {'Status':<8} {'Size':>10} {'Components':>12} {'Page Name':<30} {'SHA-256':<64}",
        "-" * 155,
    ]
    for r in results:
        lines.append(
            f"{r['id']:<25} {r['status']:<8} {r.get('size',0):>10,} {str(r.get('component_count','?')):>12} "
            f"{r.get('page_name',''):30} {r.get('sha256',''):<64}"
        )
    table_file.write_text("\n".join(lines), encoding="utf-8")
    print(f"Table: {table_file}")


if __name__ == "__main__":
    main()
