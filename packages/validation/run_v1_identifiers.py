"""Run drift identifiers I-05 (ground truth) and I-06 (count verification)
against all V1 agent outputs from the 2026-12-10 run.

Usage:
    PYTHONPATH=. python -I packages/validation/run_v1_identifiers.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "packages" / "cli"))

from engine import ground_truth  # noqa: E402
from engine import diff as diff_engine  # noqa: E402
from identifiers import count_verification  # noqa: E402

V1_RESULTS_DIR = REPO_ROOT / "packages" / "validation" / "results" / "v1-run"
FIXTURES_DATA_DIR = REPO_ROOT / "packages" / "fixtures" / "data"
SOURCES_JSON = REPO_ROOT / "packages" / "fixtures" / "sources.json"
OUTPUT_DIR = REPO_ROOT / "packages" / "validation" / "results" / "v1-identifiers"


def load_sources():
    with open(SOURCES_JSON, encoding="utf-8") as f:
        return {s["id"]: s for s in json.load(f)["sources"]}


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    sources = load_sources()

    all_i05 = {}
    all_i06 = {}
    summary_lines = []

    for result_file in sorted(V1_RESULTS_DIR.glob("*.json")):
        source_id = result_file.stem
        if source_id.startswith("_"):
            continue
        if source_id not in sources:
            continue

        agent_output = json.loads(result_file.read_text(encoding="utf-8"))

        # I-05: Ground truth diff
        gt = ground_truth.compute_for_source_id(source_id)
        if gt.get("skipped"):
            summary_lines.append(f"  {source_id:30s}  SKIPPED ({gt.get('error', '')})")
            continue

        drift_result = diff_engine.diff(gt, agent_output)
        all_i05[source_id] = drift_result

        # I-06: Count verification (agent counts vs fixture counts)
        # The fixture the agent received is the parsed NormalizedFixture
        from packages.harness.agent import load_fixture
        fixture = load_fixture(source_id, date="2026-12-10")
        i06_result = count_verification.check(agent_output, fixture)
        all_i06[source_id] = i06_result

        # Summary line
        i05_flag = "DRIFT" if drift_result["drifted"] else "OK"
        i06_flag = "DRIFT" if i06_result["drifted"] else "OK"
        n_diffs = len(drift_result.get("field_diffs", []))
        n_missing = len(drift_result.get("missing_services", []))
        n_extra = len(drift_result.get("extra_services", []))
        n_svc_diffs = len(drift_result.get("service_diffs", []))

        detail = ""
        if drift_result["drifted"]:
            parts = []
            if n_diffs:
                parts.append(f"{n_diffs} field diffs")
            if n_svc_diffs:
                parts.append(f"{n_svc_diffs} status mismatches")
            if n_missing:
                parts.append(f"{n_missing} missing")
            if n_extra:
                parts.append(f"{n_extra} extra")
            detail = f" ({', '.join(parts)})"

        i06_detail = ""
        if i06_result["drifted"]:
            mismatches = i06_result.get("per_status", {})
            parts_i06 = [f"{k}: {v['expected']}→{v['reported']}" for k, v in mismatches.items()]
            i06_detail = f" ({', '.join(parts_i06)})"

        summary_lines.append(
            f"  {source_id:30s}  I-05: {i05_flag:5s}{detail:40s}  I-06: {i06_flag}{i06_detail}"
        )

    # Write full results
    (OUTPUT_DIR / "i05_ground_truth.json").write_text(
        json.dumps(all_i05, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    (OUTPUT_DIR / "i06_count_verification.json").write_text(
        json.dumps(all_i06, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    # Print summary
    i05_drifted = [k for k, v in all_i05.items() if v["drifted"]]
    i06_drifted = [k for k, v in all_i06.items() if v["drifted"]]

    print("=" * 100)
    print("V1 Agent Drift Identifier Report — 2026-12-10 Capture")
    print("=" * 100)
    print()
    for line in summary_lines:
        print(line)
    print()
    print(f"I-05 Ground Truth:      {len(i05_drifted)}/{len(all_i05)} sources drifted")
    if i05_drifted:
        print(f"  Drifted: {', '.join(i05_drifted)}")
    print(f"I-06 Count Verification: {len(i06_drifted)}/{len(all_i06)} sources drifted")
    if i06_drifted:
        print(f"  Drifted: {', '.join(i06_drifted)}")
    print()
    print(f"Results written to: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
