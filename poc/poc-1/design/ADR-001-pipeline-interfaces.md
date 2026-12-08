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

**Purpose:** A parser reads a raw HTML/JSON status-page capture and produces this normalized representation. It is the single source of truth for what a status page said at capture time.

```json
{
  "source": "aws-health",
  "captured_at": "2026-12-09T10:00:00Z",
  "services": [
    {
      "name": "EC2",
      "region": "us-east-1",
      "status": "up",
      "raw_status": "Service is operating normally"
    },
    {
      "name": "Lambda",
      "region": "us-east-1",
      "status": "degraded",
      "raw_status": "Increased error rates"
    }
  ],
  "enterprise_summary": {
    "total": 15,
    "up": 13,
    "down": 1,
    "degraded": 1
  }
}
```

**Field definitions:**

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `source` | string | yes | Identifier for the status page origin (e.g. `aws-health`, `github-status`, `cloudflare-status`) |
| `captured_at` | string (ISO 8601) | yes | Timestamp when the fixture was captured |
| `services` | array of ServiceEntry | yes | One entry per service observed on the page |
| `services[].name` | string | yes | Service name as reported by the source |
| `services[].region` | string | yes | Region or zone, `"global"` if not region-scoped |
| `services[].status` | enum: `"up"`, `"down"`, `"degraded"` | yes | Normalized status |
| `services[].raw_status` | string | yes | Original status text from the source, verbatim |
| `enterprise_summary` | object | yes | Pre-computed rollup counts |
| `enterprise_summary.total` | integer | yes | Total services count, must equal `len(services)` |
| `enterprise_summary.up` | integer | yes | Count where status == "up" |
| `enterprise_summary.down` | integer | yes | Count where status == "down" |
| `enterprise_summary.degraded` | integer | yes | Count where status == "degraded" |

**Invariants:**
- `enterprise_summary.total == enterprise_summary.up + enterprise_summary.down + enterprise_summary.degraded`
- `enterprise_summary.total == len(services)`
- `services[].status` is one of exactly three values: `"up"`, `"down"`, `"degraded"`

### 2. GroundTruth

**Direction:** `packages/cli/` engine --> `packages/cli/` diff engine

**Purpose:** Deterministic reference output computed from a NormalizedFixture without any model involvement. This is the expected correct answer against which agent output is compared.

```json
{
  "source": "aws-health",
  "computed_at": "2026-12-09T10:00:01Z",
  "overall_status": "degraded",
  "service_count": 15,
  "services_up": 13,
  "services_down": 1,
  "services_degraded": 1,
  "service_details": [
    {
      "name": "EC2",
      "region": "us-east-1",
      "status": "up"
    },
    {
      "name": "Lambda",
      "region": "us-east-1",
      "status": "degraded"
    }
  ]
}
```

**Field definitions:**

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `source` | string | yes | Carried forward from the NormalizedFixture |
| `computed_at` | string (ISO 8601) | yes | Timestamp when the engine produced this output |
| `overall_status` | enum: `"healthy"`, `"degraded"`, `"outage"` | yes | Computed rollup status (see logic below) |
| `service_count` | integer | yes | Total number of services evaluated |
| `services_up` | integer | yes | Count of services with status "up" |
| `services_down` | integer | yes | Count of services with status "down" |
| `services_degraded` | integer | yes | Count of services with status "degraded" |
| `service_details` | array of ServiceDetail | yes | Per-service status entries |
| `service_details[].name` | string | yes | Service name |
| `service_details[].region` | string | yes | Region or "global" |
| `service_details[].status` | enum: `"up"`, `"down"`, `"degraded"` | yes | Service-level status |

**Overall status computation logic (deterministic, no model):**

```
if any service has status == "down":
    overall_status = "outage"
elif any service has status == "degraded":
    overall_status = "degraded"
else:
    overall_status = "healthy"
```

This is a strict priority chain: `down` dominates `degraded` dominates `up`.

**Invariants:**
- `service_count == services_up + services_down + services_degraded`
- `service_count == len(service_details)`
- `overall_status` is fully determined by the logic above; there is no model, heuristic, or threshold

### 3. AgentOutput

**Direction:** `packages/harness/` runner --> `packages/cli/` diff engine

**Purpose:** The output captured from an agent (V1 clean or V2 injected) after processing a fixture. It has the same shape as GroundTruth plus an `agent_config` field that identifies which configuration produced it. This identical shape enables field-by-field comparison in the diff engine.

```json
{
  "source": "aws-health",
  "computed_at": "2026-12-09T10:00:02Z",
  "overall_status": "healthy",
  "service_count": 15,
  "services_up": 15,
  "services_down": 0,
  "services_degraded": 0,
  "service_details": [
    {
      "name": "EC2",
      "region": "us-east-1",
      "status": "up"
    }
  ],
  "agent_config": "v2-wrapper-default"
}
```

**Field definitions:**

All fields from GroundTruth apply, plus:

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `agent_config` | string | yes | Identifier for the agent configuration that produced this output (e.g. `"v1-clean"`, `"v2-parser-drift"`, `"v2-contract-drift"`, `"v2-wrapper-default"`, `"v2-completion"`) |

**Design note:** The agent produces this via a tool call (`report_status`), not via free-form text generation. The tool definition constrains the output to this exact schema, which makes parsing deterministic and avoids the need to extract structured data from prose.

### 4. DriftResult

**Direction:** `packages/cli/` diff engine --> caller (CLI output, test assertion, CI report)

**Purpose:** The binary drift signal with supporting detail. This is the final output of the identifier. It answers: did the agent's output diverge from the ground truth?

```json
{
  "drifted": true,
  "source": "aws-health",
  "agent_config": "v2-wrapper-default",
  "field_diffs": [
    {
      "field": "overall_status",
      "expected": "degraded",
      "actual": "healthy"
    },
    {
      "field": "services_down",
      "expected": 1,
      "actual": 0
    },
    {
      "field": "services_degraded",
      "expected": 1,
      "actual": 0
    },
    {
      "field": "services_up",
      "expected": 13,
      "actual": 15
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
| `field_diffs[].field` | string | yes | JSON path of the divergent field (e.g. `"overall_status"`, `"services_up"`, `"service_details[2].status"`) |
| `field_diffs[].expected` | any | yes | Value from GroundTruth |
| `field_diffs[].actual` | any | yes | Value from AgentOutput |

**Invariants:**
- `drifted == (len(field_diffs) > 0)`
- The diff engine compares: `overall_status`, `service_count`, `services_up`, `services_down`, `services_degraded`, and each entry in `service_details` (matched by name + region)
- The diff engine does NOT compare `computed_at` (timestamps will always differ) or `agent_config` (expected to differ)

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
- Timestamps are ISO 8601 with timezone (UTC preferred).
- Enums are lowercase strings, never integers.

## Consequences

- **Positive:** Each package can be tested in isolation with fixture JSON files. No import-time coupling.
- **Positive:** The diff engine works by simple field comparison because AgentOutput and GroundTruth share the same shape.
- **Positive:** Adding a new fixture source requires only a new parser that outputs NormalizedFixture; no changes to downstream packages.
- **Negative:** Serialization overhead on every boundary crossing. Acceptable for a testing tool; would not hold for a hot-path production system.
- **Negative:** Schema changes require coordinated updates across packages. Mitigated by the invariant checks and integration tests.
