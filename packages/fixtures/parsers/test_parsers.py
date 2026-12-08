"""F-02: Tests for Statuspage v2 parser."""

import json
from pathlib import Path

from .statuspage_v2 import parse, STATUS_MAP, NORMALIZED_STATUSES

FIXTURES_DIR = Path(__file__).parent.parent / "data"
SCHEMA_PATH = Path(__file__).parent.parent / "schema" / "normalized_fixture.json"

FIXTURE_SOURCES = [
    ("github-status", "github"),
    ("cloudflare-status", "cloudflare"),
    ("vercel-status", "vercel"),
]


def _fixture_path(dir_name: str) -> Path:
    return FIXTURES_DIR / dir_name / "components.json"


def _load_raw(dir_name: str) -> dict:
    with open(_fixture_path(dir_name), encoding="utf-8") as f:
        return json.load(f)


def _validate_structure(result: dict):
    assert "source" in result
    assert "captured_at" in result
    assert "services" in result
    assert "groups" in result
    assert "enterprise_summary" in result

    summary = result["enterprise_summary"]
    assert set(summary.keys()) == {"total", *NORMALIZED_STATUSES}
    assert summary["total"] == sum(summary[s] for s in NORMALIZED_STATUSES)
    assert summary["total"] == len(result["services"])

    for svc in result["services"]:
        assert {"id", "name", "group", "status", "raw_status"} <= svc.keys()
        assert svc["status"] in NORMALIZED_STATUSES
        if svc["raw_status"] in STATUS_MAP:
            assert svc["status"] == STATUS_MAP[svc["raw_status"]]
        else:
            assert svc["status"] == "unknown"


class TestStatuspageV2Parser:
    def test_all_fixtures_parse(self):
        for dir_name, source in FIXTURE_SOURCES:
            assert _fixture_path(dir_name).exists(), f"missing fixture {dir_name}"
            result = parse(str(_fixture_path(dir_name)), source)
            _validate_structure(result)

    def test_github_all_operational(self):
        result = parse(str(_fixture_path("github-status")), "github")
        assert result["source"] == "github"
        assert result["enterprise_summary"]["total"] > 0
        for svc in result["services"]:
            assert svc["raw_status"] == "operational"
            assert svc["status"] == "up"

    def test_cloudflare_has_degradation(self):
        result = parse(str(_fixture_path("cloudflare-status")), "cloudflare")
        statuses = {s["status"] for s in result["services"]}
        assert "degraded" in statuses or "down" in statuses, (
            "Cloudflare fixture should have non-operational services"
        )

    def test_cloudflare_service_count_matches_raw(self):
        raw = _load_raw("cloudflare-status")
        non_group = [c for c in raw["components"] if not c.get("group", False)]
        result = parse(str(_fixture_path("cloudflare-status")), "cloudflare")
        assert len(result["services"]) > 0
        assert len(result["services"]) == len(non_group)

    def test_every_service_and_group_accounted_for(self):
        for dir_name, source in FIXTURE_SOURCES:
            raw = _load_raw(dir_name)
            result = parse(str(_fixture_path(dir_name)), source)
            raw_leaf_ids = {c["id"] for c in raw["components"] if not c.get("group", False)}
            raw_group_ids = {c["id"] for c in raw["components"] if c.get("group", False)}
            assert {s["id"] for s in result["services"]} == raw_leaf_ids, source
            assert {g["id"] for g in result["groups"]} == raw_group_ids, source

    def test_no_group_components_in_services(self):
        # Compare by id: real pages reuse group names for leaf components
        # (Vercel has a "Dashboard" group and two "Dashboard" leaves).
        for dir_name, source in FIXTURE_SOURCES:
            raw = _load_raw(dir_name)
            group_ids = {c["id"] for c in raw["components"] if c.get("group", False)}
            result = parse(str(_fixture_path(dir_name)), source)
            assert group_ids.isdisjoint({s["id"] for s in result["services"]}), (
                f"Group components leaked into services for {source}"
            )

    def test_enterprise_rollup_is_pinned(self):
        # Counts derived from the frozen captures; a change here means the
        # parser's ground truth moved and must be reviewed.
        expected = {
            "github": {"total": 12, "up": 12, "down": 0, "degraded": 0, "unknown": 0},
            "cloudflare": {"total": 479, "up": 403, "down": 0, "degraded": 76, "unknown": 0},
            "vercel": {"total": 59, "up": 59, "down": 0, "degraded": 0, "unknown": 0},
        }
        for dir_name, source in FIXTURE_SOURCES:
            result = parse(str(_fixture_path(dir_name)), source)
            assert result["enterprise_summary"] == expected[source], source

    def test_missing_or_unmapped_status_is_unknown(self, tmp_path):
        # Synthetic parser input written by the test itself; not a fixture.
        synthetic = {
            "page": {"name": "Synthetic", "updated_at": "2026-01-01T00:00:00Z"},
            "components": [
                {"id": "a", "name": "no-status", "group": False},
                {"id": "b", "name": "new-status", "status": "some_future_value", "group": False},
                {"id": "c", "name": "ok", "status": "operational", "group": False},
            ],
        }
        p = tmp_path / "components.json"
        p.write_text(json.dumps(synthetic), encoding="utf-8")
        result = parse(str(p), "synthetic")
        by_id = {s["id"]: s["status"] for s in result["services"]}
        assert by_id == {"a": "unknown", "b": "unknown", "c": "up"}
        assert result["enterprise_summary"]["unknown"] == 2
        _validate_structure(result)

    def test_missing_updated_at_yields_none_and_is_deterministic(self, tmp_path):
        # Synthetic parser input written by the test itself; not a fixture.
        synthetic = {
            "page": {"name": "Synthetic"},
            "components": [
                {"id": "a", "name": "ok", "status": "operational", "group": False},
            ],
        }
        p = tmp_path / "components.json"
        p.write_text(json.dumps(synthetic), encoding="utf-8")
        first = parse(str(p), "synthetic")
        assert first["captured_at"] is None
        _validate_structure(first)
        for _ in range(3):
            # Compare serialized form so key and list order are covered too.
            assert json.dumps(parse(str(p), "synthetic")) == json.dumps(first)
