"""C-01: Injection Validation Runner.

Runs all 4 V2 injection vectors through the real Claude agent and verifies
that each identifier catches the resulting drift. Requires ANTHROPIC_API_KEY.

Configs under test:
  v1-clean          — baseline, no injection, accurate skill  → expect NO drift
  v2-parser-drift   — status moved under details.status        → expect drift
  v2-contract-drift — partial_outage reported as "up"          → expect drift
  v2-wrapper-default — null status present, V2 skill fills it  → expect drift
  v2-completion     — degraded_performance services dropped    → expect drift

Usage:
    ANTHROPIC_API_KEY=... PYTHONPATH=. python -m packages.validation.run_c01_injection
    PYTHONPATH=. python -m packages.validation.run_c01_injection --dry-run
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
from packages.cli.identifiers import status_drift, count_verification

SOURCE = "cloudflare-status"
BASELINE_CONFIG = "v1-clean"
V2_CONFIGS = ["v2-parser-drift", "v2-contract-drift", "v2-wrapper-default", "v2-completion"]
RESULTS_DIR = Path(__file__).parent / "results" / "c01"

_GT_PATH = REPO_ROOT / "packages" / "fixtures" / "data" / SOURCE / "components.json"


def _save(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def _check_api_key() -> None:
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("ERROR: ANTHROPIC_API_KEY environment variable is not set.")
        print("Set it before running: ANTHROPIC_API_KEY=sk-ant-... python -m ...")
        sys.exit(1)


def _result_for_config(
    config_id: str,
    agent_output: dict,
    truth: dict,
    baseline_output: dict | None,
) -> dict:
    i05 = diff_engine.diff(truth, agent_output)
    i06 = count_verification.check(agent_output, truth)
    i02 = None
    if baseline_output is not None:
        i02 = status_drift.check(baseline_output, agent_output)

    if config_id == BASELINE_CONFIG:
        passed = not i05["drifted"] and not i06["drifted"]
        expected = "no_drift"
    else:
        passed = i05["drifted"] or (i02 is not None and i02["drifted"]) or i06["drifted"]
        expected = "drift"

    return {
        "config_id": config_id,
        "source": SOURCE,
        "i05": {"drifted": i05["drifted"], "field_diffs": len(i05["field_diffs"])},
        "i02": ({"drifted": i02["drifted"], "divergences": len(i02["divergences"])}
                if i02 is not None else None),
        "i06": {"drifted": i06["drifted"], "per_status": i06["per_status"]},
        "expected": expected,
        "passed": passed,
    }


def _print_result(config_id: str, result: dict, index: int, total: int) -> None:
    i05 = result["i05"]
    i02 = result["i02"]
    i06 = result["i06"]
    passed_label = "PASS" if result["passed"] else "FAIL"

    i05_label = (f"DRIFT ({i05['field_diffs']} field diffs)"
                 if i05["drifted"] else f"PASS  (0 field diffs)")
    i02_label = (f"DRIFT ({i02['divergences']} divergences)"
                 if (i02 and i02["drifted"]) else
                 ("PASS  (0 divergences)" if i02 else "n/a (baseline)"))
    i06_label = (f"DRIFT ({list(i06['per_status'].keys())})"
                 if i06["drifted"] else "PASS  (counts match)")

    print(f"\n[{index}/{total}] {config_id}  [{passed_label}]")
    print(f"  I-05 diff vs truth   : {i05_label}")
    print(f"  I-02 vs v1-clean     : {i02_label}")
    print(f"  I-06 count vs truth  : {i06_label}")


def run_validation(dry_run: bool = False) -> dict:
    if dry_run:
        truth = ground_truth.compute_from_path(_GT_PATH, SOURCE)
        print("=== DRY RUN: C-01 Injection Validation ===")
        print(f"Source: {SOURCE}")
        print(f"Ground truth: {truth['overall_status']} ({truth['enterprise_summary']['total']} services)")
        print("Configs to test:")
        all_configs = [BASELINE_CONFIG] + V2_CONFIGS
        for cfg in all_configs:
            expected = "no_drift" if cfg == BASELINE_CONFIG else "drift"
            print(f"  {cfg}  (expected: {expected})")
        print("Identifiers: I-05 (diff vs truth), I-02 (V1 vs V2), I-06 (count vs truth)")
        print("(No API calls made in dry-run mode)")
        return {}

    _check_api_key()

    print("=== C-01 Injection Validation ===")
    print(f"Source: {SOURCE}")

    truth = ground_truth.compute_from_path(_GT_PATH, SOURCE)
    print(f"Ground truth: {truth['overall_status']} ({truth['enterprise_summary']['total']} services)\n")

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    all_configs = [BASELINE_CONFIG] + V2_CONFIGS
    total = len(all_configs)
    results: dict[str, dict] = {}
    baseline_output: dict | None = None

    for idx, config_id in enumerate(all_configs, start=1):
        print(f"[{idx}/{total}] Running {config_id}...")
        agent_output = agent_run(config_id, SOURCE)
        _save(RESULTS_DIR / f"{config_id}-{SOURCE}.json", agent_output)

        result = _result_for_config(config_id, agent_output, truth, baseline_output)
        results[config_id] = result
        _print_result(config_id, result, idx, total)

        if config_id == BASELINE_CONFIG:
            baseline_output = agent_output

    all_passed = all(r["passed"] for r in results.values())
    passed_count = sum(1 for r in results.values() if r["passed"])
    summary = (
        f"{passed_count}/{total} configs passed "
        f"({'all injection vectors detected' if all_passed else 'some checks failed'})"
    )

    report = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "source": SOURCE,
        "results": results,
        "all_passed": all_passed,
        "summary": summary,
    }
    report_path = RESULTS_DIR / "c01-report.json"
    _save(report_path, report)

    print(f"\n{'='*60}")
    print(f"C-01 Result: {summary}")
    print(f"Report: {report_path.relative_to(REPO_ROOT)}")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="C-01 injection validation")
    parser.add_argument("--dry-run", action="store_true", help="Show plan without API calls")
    args = parser.parse_args()
    run_validation(dry_run=args.dry_run)


if __name__ == "__main__":
    main()
