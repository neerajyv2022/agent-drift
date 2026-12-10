"""C-02: Daily Diff Validation Runner.

Compares two consecutive captures of multi-day sources (cloudflare-status,
github-status, vercel-status) using I-01 (schema drift) and I-03 (component
drift). No API calls required — pure fixture data comparison.

Usage:
    PYTHONPATH=. python -m packages.validation.run_c02_daily_diff [--dry-run]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from packages.cli.engine import ground_truth
from packages.cli.identifiers import component_drift, schema_drift

FIXTURES_DATA_DIR = REPO_ROOT / "packages" / "fixtures" / "data"
RESULTS_DIR = Path(__file__).parent / "results" / "c02"

_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _find_multi_day_sources(data_dir: Path) -> list[dict]:
    """Return sources that have components.json in 2+ date sub-directories."""
    sources = []
    for source_dir in sorted(data_dir.iterdir()):
        if not source_dir.is_dir() or source_dir.name.startswith("_"):
            continue
        date_dirs = sorted(
            d for d in source_dir.iterdir()
            if d.is_dir() and _DATE_RE.match(d.name)
            and (d / "components.json").exists()
        )
        if len(date_dirs) >= 2:
            sources.append({
                "source": source_dir.name,
                "dates": [d.name for d in date_dirs],
                "paths": [d / "components.json" for d in date_dirs],
            })
    return sources


def _run_comparison(entry: dict) -> dict:
    source = entry["source"]
    path_a, path_b = entry["paths"][0], entry["paths"][1]
    date_a, date_b = entry["dates"][0], entry["dates"][1]

    i01 = schema_drift.check(path_a, path_b, source)
    fixture_a = ground_truth.compute_from_path(path_a, source)
    fixture_b = ground_truth.compute_from_path(path_b, source)
    i03 = component_drift.check(fixture_a, fixture_b)

    return {
        "source": source,
        "date_a": date_a,
        "date_b": date_b,
        "i01": i01,
        "i03": i03,
    }


def _print_comparison(result: dict) -> None:
    source = result["source"]
    i01 = result["i01"]
    i03 = result["i03"]

    i01_label = f"DRIFT ({len(i01['changes'])} change(s))" if i01["drifted"] else "PASS"
    i03_label = (
        f"DRIFT ({len(i03['added'])} added, {len(i03['removed'])} removed)"
        if i03["drifted"] else "PASS"
    )

    print(f"\n{source}  ({result['date_a']} vs {result['date_b']})")
    print(f"  I-01 schema drift    : {i01_label}")
    print(f"  I-03 component drift : {i03_label}")


def run_validation(dry_run: bool = False) -> dict:
    sources = _find_multi_day_sources(FIXTURES_DATA_DIR)

    if not sources:
        print("No multi-day sources found — ensure fixtures have 2+ date directories.")
        return {}

    if dry_run:
        print("=== DRY RUN: C-02 Daily Diff ===")
        print("Multi-day sources found:")
        for entry in sources:
            print(f"  {entry['source']}: {entry['dates'][0]} vs {entry['dates'][1]}")
        print("Would run I-01 (schema drift) and I-03 (component drift) for each.")
        print("(No files written in dry-run mode)")
        return {}

    print("=== C-02 Daily Diff Validation ===")

    comparisons = []
    for entry in sources:
        result = _run_comparison(entry)
        _print_comparison(result)
        comparisons.append(result)

    any_drift = any(r["i01"]["drifted"] or r["i03"]["drifted"] for r in comparisons)
    report = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "sources_compared": len(comparisons),
        "comparisons": comparisons,
        "any_drift_detected": any_drift,
    }

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    report_path = RESULTS_DIR / "c02-report.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print(f"\nDrift detected in any source: {'YES' if any_drift else 'NO'}")
    print(f"Report: {report_path.relative_to(REPO_ROOT)}")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="C-02 daily diff validation")
    parser.add_argument("--dry-run", action="store_true", help="Show plan without writing results")
    args = parser.parse_args()
    run_validation(dry_run=args.dry_run)


if __name__ == "__main__":
    main()
