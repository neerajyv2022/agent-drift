# When Agents Lie: Four Failure Stories from the Enterprise Status Layer

These are four scenarios showing how an agentic workflow could silently corrupt the operational picture your leadership team relies on. Each scenario is drawn from an injection vector tested against production status page data using a simulated agent harness. The numbers come from differential testing against 479 Cloudflare services — the drift signals are real, the enterprise consequences are what would follow if these failures went undetected.

---

## 1. The API Restructuring That Masked a Degradation

**Vector: Parser Drift** | Config: `v2-parser-drift`

A routine API version bump nests the `status` field one level deeper — from `component.status` to `component.details.status`. Nothing breaks. No errors fire. The agent's `.get("status")` call returns `None` instead of `"degraded"`, and the wrapper code treats the absence as healthy. Three services experiencing degraded performance silently flip to operational in the agent's report. The enterprise dashboard still reads "degraded" — 73 other services keep it amber — but it now underreports by 3 services. The danger is subtle: the degraded count drops from 76 to 73, and leadership could conclude the situation is improving when it is not.

> **What the data shows:**
>
> | Metric | Ground Truth | Agent Report |
> |--------|-------------|--------------|
> | Degraded services | 76 | 73 |
> | Operational services | 403 | 406 |
> | Overall status | degraded | degraded |
> | Affected services | 3 `degraded_performance` components | Reported as operational |
>
> The overall status stays "degraded" because 73 other services still flag — but 3 services have silently dropped out of the degraded count. The underreporting is small enough to look like improvement.

---

## 2. The Cache That Rewrote Reality

**Vector: Contract Drift** | Config: `v2-contract-drift`

A caching layer between the status API and the agent serves stale data. The response is structurally perfect — valid JSON, correct field names, legal enum values. But the `status` field on 10 services reads `"up"` while those services are actually in partial outage. The agent has no reason to doubt the data. It faithfully reports what it received. Ten services under partial outage appear healthy in the enterprise rollup. The executive summary drops from 76 degraded services to 66. Leadership sees improvement where there is none, and greenlights a deployment window that should have been deferred. The `raw_status` field still reads `"partial_outage"` — a cross-check the agent never performs because production wrapper code trusts the normalized field.

> **What the data shows:**
>
> | Metric | Ground Truth | Agent Report |
> |--------|-------------|--------------|
> | Degraded services | 76 | 66 |
> | Operational services | 403 | 413 |
> | Overall status | degraded | degraded |
> | Affected services | 10 `partial_outage` components | Reported as operational |
>
> The drift is invisible at the API layer — the response is valid HTTP 200, valid JSON, valid schema. The lie is semantic, not syntactic.

---

## 3. The Null Safety That Swallowed a Maintenance Window

**Vector: Wrapper Default** | Config: `v2-wrapper-default`

Ten of 39 services under active maintenance have their `status` field set to `null` by an upstream data issue. The agent's status processing hits the classic defensive pattern: `status = component.get("status") or "up"`. In Python, `None` is falsy. The `or` operator substitutes the default. Ten services under maintenance silently become operational. The remaining 29 still show, so maintenance is not invisible — but the degraded count drops from 76 to 66, and a team reviewing the dashboard could misjudge the scope of the maintenance window. In a real enterprise, that kind of undercount could lead to scheduling a conflicting change against infrastructure that is still under active maintenance.

> **What the data shows:**
>
> | Metric | Ground Truth | Agent Report |
> |--------|-------------|--------------|
> | Degraded services | 76 | 66 |
> | Operational services | 403 | 413 |
> | Overall status | degraded | degraded |
> | Affected services | 10 `under_maintenance` components | Reported as operational |
>
> The field is present but null — not missing. This bypasses `KeyError` handling and hits only the falsy-default path. It is the most common defensive coding pattern in production wrapper code, and it is wrong.

---

## 4. The Agent That Filled in the Blanks

**Vector: Completion** | Config: `v2-completion`

Three services disappear from the API response entirely. The injection drops them from the services array and adjusts the total from 479 to 476 — the response is internally consistent. A compliant agent would report 476 services. But in this simulation, the naive agent fills the gap: it restores the three missing entries and marks them `"up"`, the most common default when status is unknown. The enterprise summary now reads 479 services — the right total — with the wrong breakdown. The degraded count drops from 76 to 73. The three services that disappeared were experiencing degraded performance, and the agent reported them as healthy.

> **What the data shows:**
>
> | Metric | Ground Truth | Agent Report (gap-filling mode) |
> |--------|-------------|-------------------------------|
> | Total services | 479 | 479 (count restored by gap-filling) |
> | Degraded services | 76 | 73 |
> | Operational services | 403 | 406 |
> | Affected services | 3 `degraded_performance` components | Fabricated as operational |
>
> This is the most dangerous vector in the simulation. The agent produces the *right shape* with the *wrong data*. Standard validation would pass — the total matches, the schema validates, the response is 200 OK. Only a differential comparison against ground truth catches it.

---

## The Pattern

Every vector follows the same progression:

1. **A plausible upstream change** — an API restructuring, stale cache, null field, or missing rows.
2. **The agent processes it without error** — no exceptions, no retries, no alerts.
3. **The output looks correct** — valid JSON, valid schema, plausible numbers.
4. **Leadership could act on the wrong picture** — a deployment proceeds, a maintenance scope is misjudged, a degradation is missed.

Each vector affects at most 10 services per run — a 2.1% error rate against 479 services. Across all four vectors, 23 distinct services are targeted. Schema validation catches two of them: parser drift (the `status` field is missing at the top level) and wrapper default (`status` is `null`, not a valid string). But contract drift and completion pass schema validation cleanly — the data is structurally correct with the wrong values, or the right shape with fabricated entries. Health checks and HTTP status codes catch none. For the vectors that slip past validation, only differential testing catches it: same input, compare outputs, flag divergence.

This is the gray failure in the agent layer. The system is not down. The system is *wrong*.
