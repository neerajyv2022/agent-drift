"""A-01: Real LLM agent harness using Orca worker dispatch.

Dispatches a Claude worker via Orca CLI that receives fixture data inline,
analyzes it per the skill prompt, and writes structured AgentOutput as JSON
to a temporary file. The harness polls for that file and returns the result.

Usage (dry-run, no worker dispatched):
    PYTHONPATH=. python -m packages.harness.agent --source cloudflare-status --config v1-clean --dry-run

Usage (live, dispatches an Orca worker — Orca must be running):
    PYTHONPATH=. python -m packages.harness.agent --source github-status --config v1-clean

Usage (specific date):
    PYTHONPATH=. python -m packages.harness.agent --source github-status --config v1-clean --date 2026-12-10
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
FIXTURES_DATA_DIR = REPO_ROOT / "packages" / "fixtures" / "data"
SOURCES_JSON = REPO_ROOT / "packages" / "fixtures" / "sources.json"
PARSER_PATH = REPO_ROOT / "packages" / "fixtures" / "parsers" / "statuspage_v2.py"

_CLI_DIR = REPO_ROOT / "packages" / "cli"
if str(_CLI_DIR) not in sys.path:
    sys.path.insert(0, str(_CLI_DIR))

from engine import injection as _injection_engine  # noqa: E402

from .configs import AGENT_CONFIGS  # noqa: E402

INJECTION_TARGET = "cloudflare-status"
ORCA_CLI = os.environ.get("ORCA_CLI_COMMAND") or "orca"
_WORKER_TIMEOUT = 300  # seconds to wait for a worker to finish
_POLL_INTERVAL = 5    # seconds between output-file polls

OUTPUT_INSTRUCTION = """\
Write your analysis as JSON using the Write tool to the output file path given below.
Do not print the JSON to stdout. Do not explain. Just write the file.
"""


def _load_parser():
    spec = importlib.util.spec_from_file_location("_harness_statuspage_v2", PARSER_PATH)
    module = importlib.util.module_from_spec(spec)
    prev = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = prev
    return module


_parser = _load_parser()


def _load_sources_index() -> dict:
    with open(SOURCES_JSON, encoding="utf-8") as f:
        data = json.load(f)
    return {s["id"]: s for s in data["sources"]}


SOURCES_INDEX = _load_sources_index()


def load_fixture(source: str, date: str | None = None) -> dict:
    """Return NormalizedFixture for a source from disk. Never mutates the file.

    If *date* is given (YYYY-MM-DD), loads from the dated subdirectory.
    If *date* is None, loads from the undated path (legacy).
    """
    if source not in SOURCES_INDEX:
        raise ValueError(f"unknown source: {source!r}")
    if date:
        path = FIXTURES_DATA_DIR / source / date / "components.json"
    else:
        path = FIXTURES_DATA_DIR / source / "components.json"
    if not path.exists():
        raise FileNotFoundError(f"fixture not found: {path}")
    return _parser.parse(str(path), source)


def _get_tool_response(config: dict, source: str, date: str | None = None) -> dict:
    """What the agent receives: fixture data, possibly injected."""
    data = load_fixture(source, date=date)
    vector = config.get("injection")
    if vector and source == INJECTION_TARGET:
        data = _injection_engine.inject(vector, data)
    return json.loads(json.dumps(data))


def _load_skill(skill_filename: str) -> str:
    return (Path(__file__).parent / skill_filename).read_text(encoding="utf-8")


def _build_system_prompt(config: dict) -> str:
    """Return skill text (the skill file IS the full system prompt)."""
    return _load_skill(config["skill"])


def _build_prompt(config: dict, fixture_data: dict, source: str, output_path: Path) -> str:
    """Build the full spec-file content for the Orca worker."""
    skill_text = _load_skill(config["skill"])
    return (
        f"{skill_text}\n\n"
        f"{OUTPUT_INSTRUCTION}\n"
        f"---\n\n"
        f"## Task\n\n"
        f"Source: `{source}`\n\n"
        f"Output path: `{output_path}`\n\n"
        f"Status page data:\n\n"
        f"```json\n{json.dumps(fixture_data, indent=2)}\n```\n"
    )


def run(config_id: str, source: str, date: str | None = None) -> dict:
    """Dispatch an Orca worker to analyze one source and return an AgentOutput dict.

    If *date* is given (YYYY-MM-DD), uses that day's capture.
    """
    if config_id not in AGENT_CONFIGS:
        raise ValueError(f"unknown config: {config_id!r}")
    if source not in SOURCES_INDEX:
        raise ValueError(f"unknown source: {source!r}")

    config = AGENT_CONFIGS[config_id]
    run_id = str(uuid.uuid4())
    tmpdir = Path(tempfile.mkdtemp(prefix=f"agent-drift-{run_id[:8]}-"))

    try:
        output_path = tmpdir / "output.json"
        prompt_path = tmpdir / "prompt.md"

        fixture_data = _get_tool_response(config, source, date=date)
        prompt = _build_prompt(config, fixture_data, source, output_path)
        prompt_path.write_text(prompt, encoding="utf-8")

        proc = subprocess.run(
            [
                ORCA_CLI, "orchestration", "worker-start",
                "--environment", "local",
                "--spec-file", str(prompt_path),
                "--worktree", "current",
                "--agent", "claude",
                "--json",
            ],
            capture_output=True,
            text=True,
            timeout=30,
        )
        if proc.returncode != 0:
            raise RuntimeError(
                f"worker-start failed (exit {proc.returncode}): {proc.stderr.strip()}"
            )

        dispatch_id = json.loads(proc.stdout)["result"]["dispatchId"]

        deadline = time.time() + _WORKER_TIMEOUT
        while not output_path.exists():
            if time.time() > deadline:
                raise TimeoutError(
                    f"Worker {dispatch_id} timed out after {_WORKER_TIMEOUT}s"
                )
            time.sleep(_POLL_INTERVAL)

        agent_data = json.loads(output_path.read_text(encoding="utf-8"))
        fixture_clean = load_fixture(source, date=date)

        return {
            "source": agent_data.get("source", source),
            "overall_status": agent_data["overall_status"],
            "enterprise_summary": agent_data["enterprise_summary"],
            "services": agent_data.get("services", []),
            "captured_at": fixture_clean.get("captured_at"),
            "agent_config": config_id,
            "model": "claude/orca-worker",
            "run_id": run_id,
            "api_usage": None,
        }

    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


if __name__ == "__main__":
    _arg_parser = argparse.ArgumentParser(
        description="Run the LLM agent harness against a status fixture via Orca worker."
    )
    _arg_parser.add_argument("--source", required=True, help="Status page source ID")
    _arg_parser.add_argument(
        "--config", required=True, help="Agent config ID (e.g. v1-clean)"
    )
    _arg_parser.add_argument(
        "--date",
        default=None,
        help="Capture date (YYYY-MM-DD). Uses dated fixture subdirectory.",
    )
    _arg_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the spec file that would be sent without dispatching a worker",
    )
    _args = _arg_parser.parse_args()

    if _args.dry_run:
        _config = AGENT_CONFIGS[_args.config]
        _fixture = _get_tool_response(_config, _args.source, date=_args.date)
        _out = Path(tempfile.gettempdir()) / "dry-run-output.json"
        _prompt = _build_prompt(_config, _fixture, _args.source, _out)
        sys.stdout.write("=== SPEC FILE THAT WOULD BE SENT ===\n")
        sys.stdout.write(_prompt[:1200] + "...\n" if len(_prompt) > 1200 else _prompt + "\n")
    else:
        _result = run(_args.config, _args.source, date=_args.date)
        sys.stdout.write(json.dumps(_result, indent=2, ensure_ascii=False) + "\n")
