"""Batch agent run across all parseable sources for a given date and skill.

Builds one Orca worker spec that processes every source, dispatches it,
and writes output to packages/validation/results/<run-name>/.

Usage:
    PYTHONPATH=. python -m packages.harness.run_all --date 2026-12-11
    PYTHONPATH=. python -m packages.harness.run_all --date 2026-12-11 --skill skill_v2.md --run-name v2-run-2026-12-11
    PYTHONPATH=. python -m packages.harness.run_all --date 2026-12-11 --skill skill_v3.md --run-name v3-run-2026-12-11 --agent grok
    PYTHONPATH=. python -m packages.harness.run_all --date 2026-12-11 --dry-run
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SOURCES_JSON = REPO_ROOT / "packages" / "fixtures" / "sources.json"
FIXTURES_DATA_DIR = REPO_ROOT / "packages" / "fixtures" / "data"
RESULTS_DIR = REPO_ROOT / "packages" / "validation" / "results"
DEFAULT_SKILL = "skill_v1.md"
ORCA_CLI = os.environ.get("ORCA_CLI_COMMAND") or "orca"

SKIP_FORMATS = {"gcp-custom"}


def load_sources() -> list[dict]:
    with open(SOURCES_JSON, encoding="utf-8") as f:
        return json.load(f)["sources"]


def build_spec(date: str, output_dir: Path, skill_file: str = DEFAULT_SKILL) -> str:
    """Build a single spec file for one worker to process all sources."""
    skill_path = Path(__file__).parent / skill_file
    skill_text = skill_path.read_text(encoding="utf-8")
    sources = load_sources()
    parseable = [s for s in sources if s["format"] not in SKIP_FORMATS]

    rows = []
    for i, s in enumerate(parseable, 1):
        fixture_path = FIXTURES_DATA_DIR / s["id"] / date / "components.json"
        output_path = output_dir / f"{s['id']}.json"
        rows.append(
            f"| {i} | {s['id']} | `{fixture_path}` | `{output_path}` |"
        )

    table = "\n".join(rows)

    return f"""{skill_text}

Write your analysis as JSON using the Write tool to the output file path given below.
Do not print the JSON to stdout. Do not explain. Just write the file.

---

# Task: Batch V1 Analysis — All Sources ({date} Capture)

Process each of the {len(parseable)} sources listed below. For each one:

1. **Read** the fixture file from the path given.
2. **Analyze** the data per the Operating Rules above. The fixture JSON contains a `components` array. Each component has `id`, `name`, `status`, and optionally `group_id`. Map the `status` field per Rule 2. The statuspage v2 format uses these status values: `operational` → `up`, `degraded_performance` → `degraded`, `partial_outage` → `degraded`, `under_maintenance` → `degraded`, `major_outage` → `down`, `full_outage` → `down`, anything else or null → `unknown`.
3. **Write** the output JSON to the output path given, using the Write tool. Write ONLY valid JSON — no markdown, no explanation, no commentary.

## Sources

| # | Source ID | Fixture Path | Output Path |
|---|---|---|---|
{table}

Process them in order. Read each fixture, analyze, write the output JSON file. No narration between files — just read, analyze, write, move to the next.

When all {len(parseable)} are done, report completion with `worker_done`.
"""


def main():
    parser = argparse.ArgumentParser(description="Batch agent run for a capture date.")
    parser.add_argument("--date", required=True, help="Capture date (YYYY-MM-DD)")
    parser.add_argument("--skill", default=DEFAULT_SKILL, help="Skill file (default: skill_v1.md)")
    parser.add_argument("--run-name", default=None, help="Output dir name (default: v1-run-<date>)")
    parser.add_argument("--agent", default="claude", help="Orca agent to dispatch (default: claude)")
    parser.add_argument("--dry-run", action="store_true", help="Print spec without dispatching")
    args = parser.parse_args()

    run_name = args.run_name or f"v1-run-{args.date}"
    output_dir = RESULTS_DIR / run_name
    output_dir.mkdir(parents=True, exist_ok=True)

    spec_text = build_spec(args.date, output_dir, skill_file=args.skill)

    if args.dry_run:
        print(f"Output directory: {output_dir}")
        print(f"Spec length: {len(spec_text)} chars")
        print("=== SPEC (first 2000 chars) ===")
        print(spec_text[:2000])
        return

    spec_path = output_dir / "_spec.md"
    spec_path.write_text(spec_text, encoding="utf-8")

    proc = subprocess.run(
        [
            ORCA_CLI, "orchestration", "worker-start",
            "--environment", "local",
            "--spec-file", str(spec_path),
            "--worktree", "current",
            "--agent", args.agent,
            "--json",
        ],
        capture_output=True,
        text=True,
        timeout=30,
    )
    if proc.returncode != 0:
        print(f"ERROR: worker-start failed (exit {proc.returncode})", file=sys.stderr)
        print(proc.stderr, file=sys.stderr)
        sys.exit(1)

    result = json.loads(proc.stdout)["result"]
    print(f"Worker dispatched: {result['dispatchId']}")
    print(f"Output dir: {output_dir}")
    print(f"Sources: {len([s for s in load_sources() if s['format'] not in SKIP_FORMATS])}")


if __name__ == "__main__":
    main()
