# Architecture — Agent Drift Identifier

## Overview

The drift identifier detects when an agentic workflow produces output that diverges from ground truth, using McKeeman-style differential testing. It answers one question: **did the output drift?** (binary signal). It does not diagnose which vector caused the drift — that belongs to the quantifier, which is architecturally independent and not built in POC 1.

### Identifier / Quantifier Split

The load-bearing architectural decision: the **identifier** and **quantifier** are independent subsystems.

- **Identifier** (POC 1): cheap binary signal. Runs every execution. CI-native, close to zero cost. No model involved in the comparison — the diff engine is deterministic field comparison.
- **Quantifier** (POC 2+): heavier semantic analysis. Runs only on executions the identifier flags. May involve model-based reasoning to classify which drift vector occurred. Not built in POC 1, but the architecture must accommodate it without redesign.

The quantifier reads the same `DriftResult` the identifier produces. It never needs access to the identifier's internals — only to the output artifact. This boundary is enforced by the JSON serialization contract: the identifier writes a `DriftResult` file, the quantifier reads it.

## Pipeline

```
                   packages/fixtures/                packages/cli/              packages/harness/
                   ──────────────────                ──────────────             ─────────────────

Raw HTML/JSON ──> Parser ──> NormalizedFixture ──┬──> Ground Truth Engine ──> GroundTruth ──┐
                                                 │                                          │
                                                 └──> Agent Runner (V1 or V2) ──────────────┤
                                                       │                                    │
                                                       └──> AgentOutput ────────────────────┤
                                                                                            v
                                                                                     Diff Engine
                                                                                            │
                                                                                            v
                                                                                      DriftResult
                                                                                            │
                                                                              [POC 2+: Quantifier]
```

**Data flow in one sentence:** a parser normalizes a raw fixture capture, the ground truth engine computes the deterministic reference from that normalized data, an agent harness runs V1 (clean) or V2 (injected failures) against the same normalized data, and the diff engine compares agent output to ground truth to produce a binary drift signal.

## Package Boundaries

Three packages, zero shared Python imports. All inter-package communication is JSON.

### packages/fixtures/

Owns: fixture captures, source-specific parsers, normalized output.

| Directory | Contents |
|-----------|----------|
| `data/` | Static HTML/JSON captures of public status pages. One subdirectory per source. |
| `parsers/` | One parser module per source. Each reads raw capture, writes NormalizedFixture JSON. |
| `schema/` | JSON schema files defining the NormalizedFixture contract. |

### packages/cli/

Owns: ground truth engine, diff engine, CLI entry point.

| Directory | Contents |
|-----------|----------|
| `engine/` | Deterministic status computation. Reads NormalizedFixture, writes GroundTruth. No model, no heuristics. |
| `diff/` | Compares GroundTruth to AgentOutput. Writes DriftResult. |

### packages/harness/

Owns: agent runner, prompt configs, tool definitions, failure injection layer.

| Directory | Contents |
|-----------|----------|
| `configs/` | V1 (clean) and V2 (injected) agent configuration files. |
| `injection/` | Failure vector definitions per Article 2 taxonomy. |
| `runner/` | Executes an agent config against fixture data, captures AgentOutput. |

## Fixture Inventory (POC 1)

Three public status pages captured as static fixtures:

| Source | Fixture ID | Services | Groups | Status Profile |
|--------|-----------|----------|--------|----------------|
| GitHub Status | `github-status` | 12 | 0 | 12 operational (100% up) |
| Vercel Status | `vercel-status` | 59 | 8 | 59 operational (100% up) |
| Cloudflare Status | `cloudflare-status` | 479 | 8 | 403 operational, 34 `partial_outage`, 39 `under_maintenance`, 3 `degraded_performance` (76 non-operational) |

Services are non-group components; groups aggregate children and are counted separately (never in `enterprise_summary`).

**Design constraint:** `github-status` and `vercel-status` are all-green. Injecting a failure that substitutes "up" produces no visible diff on these fixtures. All failure injection vectors must target `cloudflare-status` components whose true status is non-operational.

## Interface Schemas

Four JSON interfaces govern all data flow. Full field definitions, invariants, and examples are in [ADR-001: Pipeline Interfaces](poc/poc-1/design/ADR-001-pipeline-interfaces.md).

### 1. NormalizedFixture

**Direction:** `packages/fixtures/` → `packages/cli/` and `packages/harness/`

The single source of truth for what a status page said at capture time.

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
    { "id": "grp1", "name": "Cloudflare Sites", "status": "degraded", "raw_status": "partial_outage" }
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

**Status normalization mapping** (source raw → normalized):

| Raw Status (Statuspage API) | Normalized |
|-----------------------------|------------|
| `operational` | `up` |
| `partial_outage` | `degraded` |
| `degraded_performance` | `degraded` |
| `under_maintenance` | `degraded` |
| `major_outage` | `down` |
| missing, null, or unmapped | `unknown` |

**Thesis rule:** a missing, null, or unrecognized status maps to `"unknown"`, never to `"up"` or `"healthy"`. Absence of data is surfaced, not silently guessed. This is the project's core insight — the behavior drift detection exists to catch.

**Invariants:** `total == up + down + degraded + unknown == len(services)`. Status enum is exactly `{"up", "down", "degraded", "unknown"}`. Groups are excluded from services and from enterprise_summary.

### 2. GroundTruth

**Direction:** `packages/cli/` engine → `packages/cli/` diff engine

Deterministic reference output. No model involved. The engine reads raw fixture JSON (Statuspage v2 `components.json`), applies the same STATUS_MAP as the parser, and computes rollups.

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
    { "id": "abc123", "name": "Cloudflare Sites and Services", "group_id": "grp1", "raw_status": "partial_outage", "status": "degraded" }
  ]
}
```

**Overall status logic** (strict priority, deterministic):

```
if any service status == "down"           → overall_status = "outage"
elif any service status == "degraded"     → overall_status = "degraded"
elif any service status == "unknown"
     or no services at all                → overall_status = "unknown"
else                                      → overall_status = "healthy"
```

Overall status enum: `{"healthy", "degraded", "outage", "unknown"}`. The `"unknown"` case enforces the thesis rule at the rollup level: if any service has indeterminate status, the provider-level status is indeterminate, never silently healthy.

### 3. AgentOutput

**Direction:** `packages/harness/` → `packages/cli/` diff engine

Same shape as GroundTruth plus `agent_config`. The agent produces this via a constrained tool call (`report_status`), not free-form text.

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
  "services": [ ... ],
  "agent_config": "v2-wrapper-default"
}
```

### 4. DriftResult

**Direction:** `packages/cli/` diff engine → caller (CI, test, CLI output), and optionally quantifier

Binary drift signal with supporting field diffs.

```json
{
  "drifted": true,
  "source": "cloudflare-status",
  "agent_config": "v2-wrapper-default",
  "field_diffs": [
    { "field": "overall_status", "expected": "degraded", "actual": "healthy" },
    { "field": "enterprise_summary.degraded", "expected": 76, "actual": 0 },
    { "field": "enterprise_summary.up", "expected": 403, "actual": 479 }
  ]
}
```

**Diff engine compares:** `overall_status`, `enterprise_summary` (total, up, down, degraded, unknown), and each `services` entry matched by `(id)` or `(name, group_id)`. It does NOT compare `captured_at` or `agent_config`.

**Invariant:** `drifted == (len(field_diffs) > 0)`.

## Ground Truth Engine

The engine is a pure function: `raw fixture JSON × source name → GroundTruth`.

1. Read `components` array from raw Statuspage v2 JSON.
2. Separate groups (`group: true`) from services (all other components).
3. For each service: normalize `status` via STATUS_MAP; missing/null/unmapped → `"unknown"`.
4. Build `enterprise_summary`: count services by normalized status (up, down, degraded, unknown).
5. Build `raw_status_counts`: count services by their original raw status strings.
6. Collect `unknown_services`: names of services whose status normalized to `"unknown"`.
7. Apply overall status priority chain: down → outage, degraded → degraded, unknown or no services → unknown, else → healthy.
8. Carry `captured_at` from the fixture's `page.updated_at` (null if absent — never synthesized).

No model. No network. No thresholds. No heuristics. No clock. Same fixture always yields same output.

## Diff Engine

The diff engine is a pure function: `(GroundTruth, AgentOutput) → DriftResult`.

1. Compare scalar fields: `overall_status`.
2. Compare `enterprise_summary` sub-fields: `total`, `up`, `down`, `degraded`, `unknown`.
3. Compare `services` arrays: match entries by `id` (or `name` + `group_id` fallback). For each matched pair, compare `status`. Flag unmatched entries (present in one but not the other) as diffs.
4. Collect all divergences into `field_diffs`.
5. Set `drifted = len(field_diffs) > 0`.

No model. No fuzzy matching. No thresholds. If a field differs, it's drift.

## Agent Harness

The harness executes an agent configuration against fixture data and captures its output. See [ADR-002: Harness Design](poc/poc-1/design/ADR-002-harness-design.md) for full prompt configs, tool definitions, and failure injection specification.

### V1: Clean Run

The agent receives NormalizedFixture data verbatim through its `fetch_status_page` tool. No modifications. The agent should produce output matching ground truth. Any divergence in V1 is a bug in the agent prompt or the tool definition.

### V2: Injected Failure

The agent receives modified data through its `fetch_status_page` tool. The injection layer sits between the fixture data and the tool response — it modifies what the agent sees without touching the fixture files (Constitution: no fabricated fixtures). Each V2 configuration targets one Article 2 drift vector.

**Injection targets `cloudflare-status` only** — the sole fixture with non-operational components. Injecting on all-green fixtures (`github-status`, `vercel-status`) would produce no visible drift signal.

| Vector | Config ID | Injection Summary |
|--------|-----------|-------------------|
| Parser drift | `v2-parser-drift` | Nest `status` field under `details.status` for targeted components |
| Contract drift | `v2-contract-drift` | Replace `"degraded"` with `"up"` on targeted components (valid but stale) |
| Wrapper default | `v2-wrapper-default` | Null out `status` field; defensive `.get() or "up"` fills "up" |
| Completion | `v2-completion` | Drop components from tool response; model fills missing entries |

## Serialization Contract

- All inter-package communication is JSON. Files on disk use `.json` extension.
- No shared Python imports across packages. Each package reads JSON from stdin or file, writes JSON to stdout or file.
- Schema validation at package boundaries: the consumer validates inbound JSON before processing.
- Timestamps are ISO 8601 with timezone (UTC preferred).
- Enums are lowercase strings, never integers.

## Extension Point: Quantifier (POC 2+)

The quantifier is a separate subsystem that reads `DriftResult` artifacts. It never imports from the identifier packages. Its contract:

- **Input:** `DriftResult` JSON (the same file the identifier writes)
- **Output:** `DriftDiagnosis` (schema TBD in POC 2) — classifies which vector caused the drift and how confident the diagnosis is
- **Trigger:** Only runs when `drifted == true`

This boundary is what makes the identifier cheap enough for every CI run: the expensive analysis only fires on flagged executions.

## Design Decisions

Documented as ADRs in `poc/poc-1/design/`:

- [ADR-001: Pipeline Interfaces and Data Flow](poc/poc-1/design/ADR-001-pipeline-interfaces.md) — defines the four JSON interfaces
- [ADR-002: Harness Design](poc/poc-1/design/ADR-002-harness-design.md) — V1/V2 configs, tool definitions, injection spec
