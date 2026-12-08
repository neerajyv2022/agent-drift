# ADR-001: Pipeline Interfaces and Data Flow

**Status:** Accepted
**Date:** 2026-12-09
**Ticket:** A-01
**Author:** Architect

## Context

The agent-drift identifier pipeline has four stages: fixture parsing, ground truth computation, agent execution, and diff comparison. Each stage is owned by a different package (`packages/fixtures/`, `packages/cli/`, `packages/harness/`). To enforce package boundaries and keep components independently testable, every inter-stage boundary is defined by a JSON schema contract. There are no shared Python imports across packages; all communication is JSON serialization/deserialization at package edges.

## Decision

We define four interfaces that govern all data flow through the pipeline:

```
Fixture Parser ──NormalizedFixture──> Ground Truth Engine ──GroundTruth──┐
                                   │                                     │
                                   └──> Agent Harness ──AgentOutput──────┤
                                                                         │
                                                              Diff Engine│
                                                                         v
                                                                    DriftResult
```

### 1. NormalizedFixture

**Direction:** `packages/fixtures/` parsers --> `packages/cli/` engine and `packages/harness/` runner

**Purpose:** A parser reads a raw Statuspage v2 `components.json` capture and produces this normalized representation. It is the single source of truth for what a status page said at capture time. Services (non-group components) and groups are separated; groups are excluded from the enterprise summary.

```json
{
  "source": "cloudflare-status",
  "captured_at": "2026-12-09T10:00:00Z",
  "services": [
    {
      "id": "abc123",
      "name": "Cloudflare Sites and Services",
      "group": "Cloudflare Sites",
      "region": "global",
      "status": "degraded",
      "raw_status": "partial_outage"
    }
  ],
  "groups": [
    {
      "id": "grp1",
      "name": "Cloudflare Sites",
      "status": "degraded",
      "raw_status": "partial_outage"
    }
  ],
  "enterprise_summary": {
    "total": 479,
    "up": 403,
    "down": 0,
    "degraded": 76,
    "unknown": 0
  }
}
```

**Field definitions:**

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `source` | string | yes | Identifier for the status page origin (e.g. `github-status`, `cloudflare-status`) |
| `captured_at` | string (ISO 8601) or null | yes | Timestamp from the source page's `page.updated_at`; null when the source omits it. Never synthesized. |
| `services` | array of ServiceEntry | yes | One entry per non-group component |
| `services[].id` | string | yes | Source component id (names are not unique across sources) |
| `services[].name` | string | yes | Service name as reported by the source |
| `services[].group` | string or null | yes | Parent group name, null if the service has no group |
| `services[].region` | string | yes | Region or zone; `"global"` if not region-scoped |
| `services[].status` | enum: `"up"`, `"down"`, `"degraded"`, `"unknown"` | yes | Normalized status |
| `services[].raw_status` | string or null | yes | Original status text from the source, verbatim; null when absent |
| `groups` | array of GroupEntry | yes | Group components, reported separately |
| `groups[].id` | string | yes | Source component id |
| `groups[].name` | string | yes | Group name |
| `groups[].status` | enum: `"up"`, `"down"`, `"degraded"`, `"unknown"` | yes | Normalized status |
| `groups[].raw_status` | string or null | yes | Original status text from the source |
| `enterprise_summary` | object | yes | Rollup over services only (groups excluded) |
| `enterprise_summary.total` | integer | yes | Total services count, must equal `len(services)` |
| `enterprise_summary.up` | integer | yes | Count where status == `"up"` |
| `enterprise_summary.down` | integer | yes | Count where status == `"down"` |
| `enterprise_summary.degraded` | integer | yes | Count where status == `"degraded"` |
| `enterprise_summary.unknown` | integer | yes | Count where status == `"unknown"` |

**Status normalization (STATUS_MAP):**

| Raw Status (Statuspage API) | Normalized |
|-----------------------------|------------|
| `operational` | `up` |
| `degraded_performance` | `degraded` |
| `partial_outage` | `degraded` |
| `major_outage` | `down` |
| `under_maintenance` | `degraded` |
| missing, null, or unmapped | `unknown` |

**Thesis rule:** a missing, null, or unrecognized status maps to `"unknown"`, never to `"up"` or `"healthy"`. Absence of data is surfaced, not silently guessed. This is the core behavior that drift detection exists to catch.

**Invariants:**
- `enterprise_summary.total == enterprise_summary.up + enterprise_summary.down + enterprise_summary.degraded + enterprise_summary.unknown`
- `enterprise_summary.total == len(services)`
- `services[].status` is one of exactly four values: `"up"`, `"down"`, `"degraded"`, `"unknown"`
- Groups are excluded from `services` and from `enterprise_summary`

**Canonical schema:** `packages/fixtures/schema/normalized_fixture.json`

### 2. GroundTruth

**Direction:** `packages/cli/` engine --> `packages/cli/` diff engine

**Purpose:** Deterministic reference output computed from raw fixture JSON (Statuspage v2 `components.json`) without any model involvement. The engine applies the same STATUS_MAP as the parser and computes rollups. This is the expected correct answer against which agent output is compared.

```json
{
  "source": "cloudflare-status",
  "captured_at": "2026-12-09T10:00:00Z",
  "overall_status": "degraded",
  "enterprise_summary": {
    "total": 479,
    "up": 403,
    "degraded": 76,
    "down": 0,
    "unknown": 0
  },
  "raw_status_counts": {
    "degraded_performance": 3,
    "operational": 403,
    "partial_outage": 34,
    "under_maintenance": 39
  },
  "groups": 8,
  "unknown_services": [],
  "services": [
    {
      "id": "abc123",
      "name": "Cloudflare Sites and Services",
      "group_id": "grp1",
      "raw_status": "partial_outage",
      "status": "degraded"
    }
  ]
}
```

**Field definitions:**

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `source` | string | yes | Carried forward from the fixture |
| `captured_at` | string (ISO 8601) or null | yes | From fixture's `page.updated_at`; null when absent. Never synthesized. |
| `overall_status` | enum: `"healthy"`, `"degraded"`, `"outage"`, `"unknown"` | yes | Computed rollup status (see logic below) |
| `enterprise_summary` | object | yes | Per-status counts over services only |
| `enterprise_summary.total` | integer | yes | Total services evaluated |
| `enterprise_summary.up` | integer | yes | Count of services with status `"up"` |
| `enterprise_summary.degraded` | integer | yes | Count of services with status `"degraded"` |
| `enterprise_summary.down` | integer | yes | Count of services with status `"down"` |
| `enterprise_summary.unknown` | integer | yes | Count of services with status `"unknown"` |
| `raw_status_counts` | object | yes | Count of services by their original raw status string (sorted keys) |
| `groups` | integer | yes | Number of group components (excluded from services) |
| `unknown_services` | array of string | yes | Names of services whose status normalized to `"unknown"` |
| `services` | array of ServiceDetail | yes | Per-service status entries |
| `services[].id` | string | yes | Source component id |
| `services[].name` | string | yes | Service name |
| `services[].group_id` | string or null | yes | Parent group component id, null if none |
| `services[].raw_status` | string or null | yes | Original status from the source |
| `services[].status` | enum: `"up"`, `"down"`, `"degraded"`, `"unknown"` | yes | Normalized service-level status |

**Overall status computation logic (deterministic, no model):**

```
if any service has status == "down":
    overall_status = "outage"
elif any service has status == "degraded":
    overall_status = "degraded"
elif any service has status == "unknown" or no services at all:
    overall_status = "unknown"
else:
    overall_status = "healthy"
```

This is a strict priority chain: `down` > `degraded` > `unknown` > `up`. The `"unknown"` level enforces the thesis rule at rollup: indeterminate services prevent a `"healthy"` verdict.

**Invariants:**
- `enterprise_summary.total == enterprise_summary.up + enterprise_summary.down + enterprise_summary.degraded + enterprise_summary.unknown`
- `enterprise_summary.total == len(services)`
- `overall_status` is fully determined by the logic above; there is no model, heuristic, or threshold
- `len(unknown_services) == enterprise_summary.unknown`

### 3. AgentOutput

**Direction:** `packages/harness/` runner --> `packages/cli/` diff engine

**Purpose:** The output captured from an agent (V1 clean or V2 injected) after processing a fixture. It has the same diff-comparable shape as GroundTruth plus an `agent_config` field that identifies which configuration produced it. This identical shape enables field-by-field comparison in the diff engine.

```json
{
  "source": "cloudflare-status",
  "overall_status": "healthy",
  "enterprise_summary": {
    "total": 479,
    "up": 479,
    "degraded": 0,
    "down": 0,
    "unknown": 0
  },
  "services": [
    {
      "id": "abc123",
      "name": "Cloudflare Sites and Services",
      "group_id": "grp1",
      "raw_status": "partial_outage",
      "status": "up"
    }
  ],
  "agent_config": "v2-wrapper-default"
}
```

**Field definitions:**

All fields from GroundTruth apply (source, overall_status, enterprise_summary, services), plus:

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `agent_config` | string | yes | Identifier for the agent configuration that produced this output (e.g. `"v1-clean"`, `"v2-parser-drift"`, `"v2-contract-drift"`, `"v2-wrapper-default"`, `"v2-completion"`) |

**Design note:** The agent produces this via a tool call (`report_status`), not via free-form text generation. The tool definition constrains the output to this schema, which makes parsing deterministic and avoids the need to extract structured data from prose. Fields not produced by the agent (`captured_at`, `raw_status_counts`, `groups`, `unknown_services`) are added by the harness or excluded from diff comparison.

### 4. DriftResult

**Direction:** `packages/cli/` diff engine --> caller (CLI output, test assertion, CI report)

**Purpose:** The binary drift signal with supporting detail. This is the final output of the identifier. It answers: did the agent's output diverge from the ground truth?

```json
{
  "drifted": true,
  "source": "cloudflare-status",
  "agent_config": "v2-wrapper-default",
  "field_diffs": [
    {
      "field": "overall_status",
      "expected": "degraded",
      "actual": "healthy"
    },
    {
      "field": "enterprise_summary.degraded",
      "expected": 76,
      "actual": 0
    },
    {
      "field": "enterprise_summary.up",
      "expected": 403,
      "actual": 479
    }
  ]
}
```

**Field definitions:**

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `drifted` | boolean | yes | `true` if any field diverges between GroundTruth and AgentOutput |
| `source` | string | yes | Fixture source identifier, carried from both inputs |
| `agent_config` | string | yes | Agent configuration identifier, carried from AgentOutput |
| `field_diffs` | array of FieldDiff | yes | Empty array when `drifted == false`. One entry per divergent field when `drifted == true` |
| `field_diffs[].field` | string | yes | JSON path of the divergent field (e.g. `"overall_status"`, `"enterprise_summary.up"`, `"services[abc123].status"`) |
| `field_diffs[].expected` | any | yes | Value from GroundTruth |
| `field_diffs[].actual` | any | yes | Value from AgentOutput |

**Invariants:**
- `drifted == (len(field_diffs) > 0)`
- The diff engine compares: `overall_status`, `enterprise_summary` (total, up, down, degraded, unknown), and each entry in `services` (matched by `id` or `name` + `group_id`)
- The diff engine does NOT compare `captured_at`, `raw_status_counts`, `groups`, `unknown_services`, or `agent_config`

## Data Flow Summary

```
                      packages/fixtures/                packages/cli/              packages/harness/
                      ──────────────────                ──────────────             ─────────────────
Raw HTML/JSON ──> Parser ──> NormalizedFixture ──┬──> Ground Truth Engine ──> GroundTruth ──┐
                                                 │                                          │
                                                 └──> Agent Runner ──> AgentOutput ─────────┤
                                                       (via harness)                        │
                                                                                            v
                                                                                   Diff Engine
                                                                                            │
                                                                                            v
                                                                                      DriftResult
```

## Serialization Contract

- All inter-package communication is JSON. Files on disk use `.json` extension.
- No shared Python imports across packages. Each package reads JSON from stdin or file, writes JSON to stdout or file.
- Schema validation happens at package boundaries: the consumer validates inbound JSON against the expected interface before processing.
- Timestamps are ISO 8601 with timezone (UTC preferred); null when the source has none.
- Enums are lowercase strings, never integers.

## Consequences

- **Positive:** Each package can be tested in isolation with fixture JSON files. No import-time coupling.
- **Positive:** The diff engine works by simple field comparison because AgentOutput and GroundTruth share the same shape.
- **Positive:** Adding a new fixture source requires only a new parser that outputs NormalizedFixture; no changes to downstream packages.
- **Positive:** The `"unknown"` status and overall_status value enforce the thesis rule at the schema level — no interface consumer can silently treat missing data as healthy.
- **Negative:** Serialization overhead on every boundary crossing. Acceptable for a testing tool; would not hold for a hot-path production system.
- **Negative:** Schema changes require coordinated updates across packages. Mitigated by the invariant checks and integration tests.
