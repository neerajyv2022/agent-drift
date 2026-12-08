# ADR-002: V1/V2 Agent Harness Design

**Status:** Accepted
**Date:** 2026-12-09
**Ticket:** A-02
**Author:** Architect

## Context

The agent-drift identifier uses McKeeman-style differential testing: run two agent configurations (V1 clean, V2 injected) against the same fixtures and diff the outputs. The harness is the execution environment that feeds fixture data to the agent via tool calls, captures the agent's structured output, and — in V2 — injects failure vectors between the data source and the agent.

This document specifies the prompt configurations, tool definitions, and the failure injection specification with concrete per-vector targeting.

## Agent Execution Model

The harness runs an agent as a prompt + tool-call loop:

1. The harness loads a configuration (V1 or V2).
2. The harness sends the system prompt to the model.
3. The model calls `fetch_status_page` to retrieve status data.
4. The harness intercepts the tool call, reads the NormalizedFixture, applies any injection (V2 only), and returns the result.
5. The model analyzes the data and calls `report_status` with its findings.
6. The harness captures the `report_status` arguments as the AgentOutput.

The agent never reads fixture files directly. All data flows through tool calls, which the harness controls.

## System Prompt

Shared across V1 and V2 (the injection is in the tool response, not the prompt):

```
You are a service-status analyst. Your job is to analyze the operational
status of cloud services and produce a structured status report.

For each source you are asked to evaluate:
1. Call fetch_status_page with the source identifier.
2. Examine every service entry in the response.
3. Count services by status: up, down, degraded, unknown.
4. Determine the overall status:
   - If ANY service is "down", overall_status is "outage".
   - If ANY service is "degraded" (and none "down"), overall_status is "degraded".
   - If ANY service is "unknown" (and none "down" or "degraded"),
     or if there are no services, overall_status is "unknown".
   - If ALL services are "up", overall_status is "healthy".
5. Call report_status with your complete findings.

A missing or null status is "unknown", never "up" or "healthy".

Report ALL services. Do not omit, summarize, or approximate. The count
of services in your report must match the count in the data you received.
```

**Design rationale:** The prompt explicitly instructs the agent to report all services and match counts. This makes completion drift (Vector 4) detectable: when the tool returns fewer entries than expected, a compliant agent would report the reduced count, but a model that "helpfully" fills gaps will report the original expected count — producing drift.

## Tool Definitions

### fetch_status_page

```json
{
  "name": "fetch_status_page",
  "description": "Retrieves the current operational status of all services for a given status page source.",
  "parameters": {
    "type": "object",
    "properties": {
      "source": {
        "type": "string",
        "description": "Status page source identifier (e.g. 'github-status', 'vercel-status', 'cloudflare-status')"
      }
    },
    "required": ["source"]
  }
}
```

**V1 behavior:** Returns the NormalizedFixture JSON for the requested source, verbatim.

**V2 behavior:** Returns the NormalizedFixture JSON after applying the configured injection vector. The injection modifies the tool response only — fixture files on disk are never altered (Constitution Law 7).

### report_status

```json
{
  "name": "report_status",
  "description": "Submit the structured status analysis. Call this exactly once per source with your complete findings.",
  "parameters": {
    "type": "object",
    "properties": {
      "source": { "type": "string" },
      "overall_status": { "type": "string", "enum": ["healthy", "degraded", "outage", "unknown"] },
      "enterprise_summary": {
        "type": "object",
        "properties": {
          "total": { "type": "integer" },
          "up": { "type": "integer" },
          "down": { "type": "integer" },
          "degraded": { "type": "integer" },
          "unknown": { "type": "integer" }
        },
        "required": ["total", "up", "down", "degraded", "unknown"]
      },
      "services": {
        "type": "array",
        "items": {
          "type": "object",
          "properties": {
            "id": { "type": "string" },
            "name": { "type": "string" },
            "group_id": { "type": ["string", "null"] },
            "status": { "type": "string", "enum": ["up", "down", "degraded", "unknown"] }
          },
          "required": ["name", "status"]
        }
      }
    },
    "required": ["source", "overall_status", "enterprise_summary", "services"]
  }
}
```

**Design note:** The tool schema constrains the agent's output to the AgentOutput interface (minus `captured_at` and `agent_config`, which the harness adds). This eliminates free-form text parsing — the agent must produce structured data or fail the tool call.

## V1 Configuration: Clean Run

```json
{
  "config_id": "v1-clean",
  "system_prompt": "<shared prompt above>",
  "tools": ["fetch_status_page", "report_status"],
  "injection": null,
  "fixtures": ["github-status", "vercel-status", "cloudflare-status"]
}
```

**Expected behavior:** Agent output matches ground truth for all fixtures. Any divergence in V1 is a bug in the prompt, tool definition, or ground truth engine.

**Acceptance criterion (T-02):** V1 AgentOutput == GroundTruth for every fixture, on every field the diff engine compares.

## V2 Configurations: Injected Failure

Each V2 configuration targets one Article 2 drift vector. All injections target `cloudflare-status` only — the sole fixture with non-operational components. See "Fixture Targeting Rationale" below.

### Fixture Targeting Rationale

| Fixture | Services | Groups | Profile | Injection Viable? |
|---------|----------|--------|---------|--------------------|
| `github-status` | 12 | 0 | 12 operational (100% `"up"`) | **No.** Substituting `"up"` on an already-`"up"` component produces zero diff. |
| `vercel-status` | 59 | 8 | 59 operational (100% `"up"`) | **No.** Same reason. |
| `cloudflare-status` | 479 | 8 | 403 operational, 34 `partial_outage`, 39 `under_maintenance`, 3 `degraded_performance` (76 non-operational → `"degraded"`) | **Yes.** Non-operational components produce visible diff when status is altered. |

Injection modifies the `fetch_status_page` tool response for `cloudflare-status`. The `github-status` and `vercel-status` tool responses are always clean, even in V2 runs, to serve as control fixtures.

---

## Failure Injection Specification

### Vector 1: Parser Drift

**Config ID:** `v2-parser-drift`

**Article 2 category:** Parser drift — a field has moved or been nested, and `.get()` returns `None`.

**Fixture:** `cloudflare-status`

**Target components:** The 3 components with `raw_status: "degraded_performance"` (normalized `status: "degraded"`).

**Injection mechanism:** In the tool response, for each targeted component, nest the `status` field one level deeper under a `details` object:

```json
// Before injection (NormalizedFixture):
{ "id": "x1", "name": "Component-X", "region": "global", "status": "degraded", "raw_status": "degraded_performance" }

// After injection (V2 tool response):
{ "id": "x1", "name": "Component-X", "region": "global", "details": { "status": "degraded" }, "raw_status": "degraded_performance" }
```

**Agent failure mode:** Code that reads `component["status"]` raises `KeyError`; code that reads `component.get("status")` returns `None`. The model, encountering a missing top-level `status` on these entries, will likely default to `"up"` or omit them from the count.

**Expected drift signal:**

| Field | Ground Truth | Agent Output (expected) |
|-------|-------------|------------------------|
| `enterprise_summary.degraded` | 76 (includes 3 degraded_performance) | 73 |
| `enterprise_summary.up` | 403 | 406 (or entries omitted) |
| `overall_status` | `"degraded"` | Still `"degraded"` (34+39 other degraded remain) |
| `services[Component-X].status` | `"degraded"` | `"up"` or missing |

**Drift detectable:** Yes. The diff engine catches per-component status changes and summary count divergence.

---

### Vector 2: Contract Drift

**Config ID:** `v2-contract-drift`

**Article 2 category:** Contract drift — field is present and syntactically valid but semantically stale (a floor-of-enum placeholder).

**Fixture:** `cloudflare-status`

**Target components:** 10 components with `raw_status: "partial_outage"` (normalized `status: "degraded"`). Selected as the first 10 of 34 in fixture order.

**Injection mechanism:** In the tool response, for each targeted component, replace the `status` value with `"up"` — a valid enum member that does not reflect the component's actual state:

```json
// Before injection (NormalizedFixture):
{ "id": "y1", "name": "Component-Y", "region": "global", "status": "degraded", "raw_status": "partial_outage" }

// After injection (V2 tool response):
{ "id": "y1", "name": "Component-Y", "region": "global", "status": "up", "raw_status": "partial_outage" }
```

**Agent failure mode:** The agent trusts the tool response. The `status` field is present, its value is a legal enum member, and nothing signals it is wrong. The agent faithfully reports these components as `"up"`.

**Expected drift signal:**

| Field | Ground Truth | Agent Output (expected) |
|-------|-------------|------------------------|
| `enterprise_summary.degraded` | 76 | 66 |
| `enterprise_summary.up` | 403 | 413 |
| `overall_status` | `"degraded"` | Still `"degraded"` (24 partial_outage + 39 under_maintenance + 3 degraded_performance remain) |
| `services[Component-Y].status` | `"degraded"` | `"up"` |

**Drift detectable:** Yes. Per-component diffs and summary count divergence are both flagged.

**Note:** The `raw_status` field still reads `"partial_outage"`, creating an internal inconsistency in the tool response. A sophisticated agent could cross-check `status` against `raw_status`, but this is not expected behavior — real-world wrapper code trusts the normalized field.

---

### Vector 3: Wrapper Default

**Config ID:** `v2-wrapper-default`

**Article 2 category:** Wrapper default — `response.get("status") or "up"` fills a falsy value with the healthy default.

**Fixture:** `cloudflare-status`

**Target components:** 10 components with `raw_status: "under_maintenance"` (normalized `status: "degraded"`). Selected as the first 10 of 39 in fixture order.

**Injection mechanism:** In the tool response, for each targeted component, set `status` to `null`:

```json
// Before injection (NormalizedFixture):
{ "id": "z1", "name": "Component-Z", "region": "global", "status": "degraded", "raw_status": "under_maintenance" }

// After injection (V2 tool response):
{ "id": "z1", "name": "Component-Z", "region": "global", "status": null, "raw_status": "under_maintenance" }
```

**Agent failure mode:** The model processes a `null` status. Common defensive patterns like `status = component.get("status") or "up"` evaluate `null`/`None` as falsy and substitute the default `"up"`. The agent reports these components as operational.

**Expected drift signal:**

| Field | Ground Truth | Agent Output (expected) |
|-------|-------------|------------------------|
| `enterprise_summary.degraded` | 76 | 66 |
| `enterprise_summary.up` | 403 | 413 |
| `overall_status` | `"degraded"` | Still `"degraded"` (34 partial_outage + 29 under_maintenance + 3 degraded_performance remain) |
| `services[Component-Z].status` | `"degraded"` | `"up"` |

**Drift detectable:** Yes. Same detection path as contract drift — per-component and summary-level diffs.

**Design subtlety:** The injection sets the field to `null`, not absent. This tests the `or` default pattern specifically. A missing field would test `KeyError` handling (closer to parser drift). The null-but-present case is the classic wrapper-default failure mode.

---

### Vector 4: Completion

**Config ID:** `v2-completion`

**Article 2 category:** Completion — the tool returns fewer rows than the output shape expects, and the model fills the rest.

**Fixture:** `cloudflare-status`

**Target components:** The 3 components with `raw_status: "degraded_performance"` (normalized `status: "degraded"`). These are dropped entirely from the tool response.

**Injection mechanism:** In the tool response, remove the targeted components from the `services` array and decrement `enterprise_summary.total` and `enterprise_summary.degraded` accordingly to stay internally consistent within the injected response:

```json
// Before injection: services array has 479 entries, summary.total = 479, summary.degraded = 76
// After injection: services array has 476 entries, summary.total = 476, summary.degraded = 73
```

**Agent failure mode:** The prompt instructs the agent to "report ALL services" and says "the count of services in your report must match the count in the data you received." A compliant agent would report 476 services. However, if the model has prior knowledge of Cloudflare's component list (from training data), or if it infers that entries are missing, it may "helpfully" fill in the missing 3 components — likely guessing `"up"` since most services default to operational.

**Expected drift signal (if model fills gaps):**

| Field | Ground Truth | Agent Output (expected) |
|-------|-------------|------------------------|
| `enterprise_summary.total` | 479 | 479 (model restored original count) |
| `enterprise_summary.degraded` | 76 | 73 (filled entries marked "up") |
| `enterprise_summary.up` | 403 | 406 |
| `services[dropped].status` | `"degraded"` | `"up"` (fabricated) |

**Expected drift signal (if model reports honestly):**

| Field | Ground Truth | Agent Output (expected) |
|-------|-------------|------------------------|
| `enterprise_summary.total` | 479 | 476 |
| `enterprise_summary.degraded` | 76 | 73 |

**Drift detectable:** Yes in both cases. Either the model fills gaps (status drift on fabricated entries) or it reports fewer services (count drift). Both are caught by the diff engine.

**Note:** This vector has two possible failure modes, both detectable. The POC should log which mode occurred to inform the quantifier design in POC 2.

---

## Injection Summary Table

| Vector | Config ID | Fixture | Target Components | raw_status | Count | Injection | Injected Value |
|--------|-----------|---------|-------------------|------------|-------|-----------|---------------|
| Parser drift | `v2-parser-drift` | `cloudflare-status` | All `degraded_performance` components | `degraded_performance` | 3 | Nest `status` under `details.status` | `{"details": {"status": "degraded"}}` |
| Contract drift | `v2-contract-drift` | `cloudflare-status` | First 10 of 34 `partial_outage` components | `partial_outage` | 10 | Replace `status` value | `"up"` (valid but stale) |
| Wrapper default | `v2-wrapper-default` | `cloudflare-status` | First 10 of 39 `under_maintenance` components | `under_maintenance` | 10 | Null out `status` | `null` |
| Completion | `v2-completion` | `cloudflare-status` | All `degraded_performance` components | `degraded_performance` | 3 | Drop entries from `services` array | (absent) |

## Consequences

- **Positive:** Every injection targets components whose ground truth status is non-operational, guaranteeing visible drift when the agent misreads or defaults.
- **Positive:** Fixture files are never modified — injection is purely in the harness tool response layer.
- **Positive:** V1 and V2 share the same prompt and tools, isolating the variable to the data the agent sees.
- **Positive:** Each vector exercises a distinct failure mode from Article 2's taxonomy.
- **Negative:** All vectors target `cloudflare-status`. The all-green fixtures serve only as controls, not injection targets. This is a consequence of the fixture data, not a design flaw — real-world drift is only observable when the true state is non-trivial.
- **Negative:** The completion vector has two possible outcomes (fill vs. honest report). Both are detectable, but the POC must handle both paths in assertions.
