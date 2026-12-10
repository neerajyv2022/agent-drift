"""C-03: Skill Comparison Validation Runner.

Runs the same clean fixture through two skill variants to prove that the skill
prompt alone — with no data injection — causes measurable output drift.

  v1-clean     — skill_v1.md (accurate: report exactly what the data shows)
  v2-skill-only — skill_v2.md (biased: unclear status -> likely operational)

Both configs receive identical, uninjected cloudflare-status fixture data.
Drift in I-05 / I-02 output proves the skill is a first-class drift vector.
Requires ANTHROPIC_API_KEY.

Usage:
    ANTHROPIC_API_KEY=... PYTHONPATH=. python -m packages.validation.run_c03_skill_comparison
    PYTHONPATH=. python -m packages.validation.run_c03_skill_comparison --dry-run
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from packages.harness.agent import run as agent_run
from packages.cli.engine import ground_truth, diff as diff_engine
from packages.cli.identifiers import status_drift

SOURCE = "cloudflare-status"
CONFIGS = ["v1-clean", "v2-skill-only"]
RESULTS_DIR = Path(__file__).parent / "results" / "c03"

_GT_PATH = REPO_ROOT / "packages" / "fixtures" / "data" / SOURCE / "components.json"


def _save(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def _check_api_key() -> None:
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("ERROR: ANTHROPIC_API_KEY environment variable is not set.")
        print("Set it before running: ANTHROPIC_API_KEY=sk-ant-... python -m ...")
        sys.exit(1)


def run_validation(dry_run: bool = False) -> dict:
    if dry_run:
        truth = ground_truth.compute_from_path(_GT_PATH, SOURCE)
        print("=== DRY RUN: C-03 Skill Comparison ===")
        print(f"Source: {SOURCE}")
        print(f"Ground truth: {truth['overall_status']} ({truth['enterprise_summary']['total']} services)")
        print("Configs:")
        print("  v1-clean      — skill_v1.md (accurate)")
        print("  v2-skill-only — skill_v2.md (biased toward operational)")
        print("No injection — same clean fixture, different skill prompts only.")
        print("Identifiers: I-05 (each vs truth), I-02 (v1 vs v2-skill-only)")
        print("(No API calls made in dry-run mode)")
        return {}

    _check_api_key()

    print("=== C-03 Skill Comparison Validation ===")
    print(f"Source: {SOURCE}")
    print("V1 skill: skill_v1.md (accurate)")
    print("V2 skill: skill_v2.md (biased toward operational)")
    print("No injection — identical clean fixture\n")

    truth = ground_truth.compute_from_path(_GT_PATH, SOURCE)
    print(f"Ground truth: {truth['overall_status']} ({truth['enterprise_summary']['total']} services)\n")

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    outputs: dict[str, dict] = {}

    for config_id in CONFIGS:
        print(f"Running {config_id}...")
        agent_output = agent_run(config_id, SOURCE)
        _save(RESULTS_DIR / f"{config_id}-{SOURCE}.json", agent_output)
        outputs[config_id] = agent_output

    v1_diff = diff_engine.diff(truth, outputs["v1-clean"])
    v2_diff = diff_engine.diff(truth, outputs["v2-skill-only"])
    i02 = status_drift.check(outputs["v1-clean"], outputs["v2-skill-only"])

    skill_drift_detected = v2_diff["drifted"] or i02["drifted"]

    v1_i05_label = "PASS  (0 field diffs)" if not v1_diff["drifted"] else f"DRIFT ({len(v1_diff['field_diffs'])} field diffs)"
    v2_i05_label = "PASS  (0 field diffs)" if not v2_diff["drifted"] else f"DRIFT ({len(v2_diff['field_diffs'])} field diffs)"
    i02_label = f"DRIFT ({len(i02['divergences'])} divergences)" if i02["drifted"] else "PASS  (0 divergences)"

    print("\nv1-clean vs truth:")
    print(f"  I-05 diff           : {v1_i05_label}")

    print("\nv2-skill-only vs truth:")
    print(f"  I-05 diff           : {v2_i05_label}")

    print("\nv1-clean vs v2-skill-only (I-02):")
    print(f"  I-02 status drift   : {i02_label}")

    conclusion = "SKILL DRIFT DETECTED" if skill_drift_detected else "NO SKILL DRIFT DETECTED"
    print(f"\nConclusion: {conclusion}")
    if skill_drift_detected:
        print("  V2 skill prompt alone causes measurable output drift without any data injection.")

    report = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "source": SOURCE,
        "v1_vs_truth": {
            "drifted": v1_diff["drifted"],
            "field_diffs": len(v1_diff["field_diffs"]),
        },
        "v2_vs_truth": {
            "drifted": v2_diff["drifted"],
            "field_diffs": len(v2_diff["field_diffs"]),
            "field_diffs_detail": v2_diff["field_diffs"],
        },
        "v1_vs_v2_i02": {
            "drifted": i02["drifted"],
            "divergences": len(i02["divergences"]),
            "divergences_detail": i02["divergences"],
        },
        "skill_drift_detected": skill_drift_detected,
        "conclusion": conclusion,
    }
    report_path = RESULTS_DIR / "c03-report.json"
    _save(report_path, report)

    print(f"\nReport: {report_path.relative_to(REPO_ROOT)}")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="C-03 skill comparison validation")
    parser.add_argument("--dry-run", action="store_true", help="Show plan without API calls")
    args = parser.parse_args()
    run_validation(dry_run=args.dry_run)


if __name__ == "__main__":
    main()
