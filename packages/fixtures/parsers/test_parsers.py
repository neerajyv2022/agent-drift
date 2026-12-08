"""F-02: Tests for Statuspage v2 parser."""

import json
from pathlib import Path

from statuspage_v2 import parse, STATUS_MAP

FIXTURES_DIR = Path(__file__).parent.parent / "data"
SCHEMA_PATH = Path(__file__).parent.parent / "schema" / "normalized_fixture.json"

FIXTURE_SOURCES = [
    ("github-status", "github"),
    ("cloudflare-status", "cloudflare"),
    ("vercel-status", "vercel"),
]


def _load_schema():
    with open(SCHEMA_PATH) as f:
        return json.load(f)


def _validate_structure(result: dict):
    assert "source" in result
    assert "captured_at" in result
    assert "services" in result
    assert "enterprise_summary" in result

    summary = result["enterprise_summary"]
    assert set(summary.keys()) == {"total", "up", "down", "degraded"}
    assert summary["total"] == summary["up"] + summary["down"] + summary["degraded"]
    assert summary["total"] == len(result["services"])

    for svc in result["services"]:
        assert "name" in svc
        assert "status" in svc
        assert svc["status"] in ("up", "down", "degraded")
        assert "raw_status" in svc
        assert svc["raw_status"] in STATUS_MAP


class TestStatuspageV2Parser:
    def test_all_fixtures_parse(self):
        for dir_name, source in FIXTURE_SOURCES:
            fixture_path = FIXTURES_DIR / dir_name / "components.json"
            if not fixture_path.exists():
                continue
            result = parse(str(fixture_path), source)
            _validate_structure(result)

    def test_github_all_operational(self):
        result = parse(str(FIXTURES_DIR / "github-status" / "components.json"), "github")
        assert result["source"] == "github"
        assert result["enterprise_summary"]["total"] > 0
        for svc in result["services"]:
            assert svc["raw_status"] == "operational"
            assert svc["status"] == "up"

    def test_cloudflare_has_degradation(self):
        result = parse(str(FIXTURES_DIR / "cloudflare-status" / "components.json"), "cloudflare")
        statuses = {s["status"] for s in result["services"]}
        assert "degraded" in statuses or "down" in statuses, (
            "Cloudflare fixture should have non-operational services"
        )

    def test_no_group_components_in_output(self):
        for dir_name, source in FIXTURE_SOURCES:
            fixture_path = FIXTURES_DIR / dir_name / "components.json"
            if not fixture_path.exists():
                continue
            with open(fixture_path) as f:
                raw = json.load(f)
            group_names = {c["name"] for c in raw["components"] if c.get("group")}

            result = parse(str(fixture_path), source)
            result_names = {s["name"] for s in result["services"]}
            assert group_names.isdisjoint(result_names), (
                f"Group components leaked into output for {source}"
            )

    def test_summary_counts_match_services(self):
        for dir_name, source in FIXTURE_SOURCES:
            fixture_path = FIXTURES_DIR / dir_name / "components.json"
            if not fixture_path.exists():
                continue
            result = parse(str(fixture_path), source)
            summary = result["enterprise_summary"]
            assert summary["total"] == len(result["services"])
            assert summary["up"] == sum(1 for s in result["services"] if s["status"] == "up")
            assert summary["down"] == sum(1 for s in result["services"] if s["status"] == "down")
            assert summary["degraded"] == sum(1 for s in result["services"] if s["status"] == "degraded")
