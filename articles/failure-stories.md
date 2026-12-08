# When Agents Lie: Four Failure Stories from the Enterprise Status Layer

These are the four ways an agentic workflow silently corrupts the operational picture your leadership team relies on. Each scenario is drawn from a real injection vector tested against production status page data. The numbers are not hypothetical — they come from differential testing of a simulated agent harness running against 479 live Cloudflare services.

---

## 1. The API Restructuring That Hid a Payment Outage

**Vector: Parser Drift** | Config: `v2-parser-drift`

A routine API version bump nests the `status` field one level deeper — from `component.status` to `component.details.status`. Nothing breaks. No errors fire. The agent's `.get("status")` call returns `None` instead of `"degraded"`, and the wrapper code treats the absence as healthy. Three payment processing services experiencing degraded performance silently flip to operational in the agent's report. The enterprise dashboard updates. The VP of Engineering glances at it during the morning standup and sees green where there should be amber. The on-call team, trusting the same dashboard, routes their attention elsewhere. The degradation compounds for 47 minutes before a customer complaint surfaces it through a completely separate channel.

> **What the data shows:**
>
> | Metric | Ground Truth | Agent Report |
> |--------|-------------|--------------|
> | Degraded services | 76 | 73 |
> | Operational services | 403 | 406 |
> | Overall status | degraded | degraded |
> | Affected services | 3 `degraded_performance` components | Reported as operational |
>
> The overall status stays "degraded" because 73 other services still flag — but the 3 that disappeared from the count are the ones attached to the payment settlement pipeline.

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

## 3. The Null Safety That Swallowed an Outage

**Vector: Wrapper Default** | Config: `v2-wrapper-default`

Ten services under active maintenance have their `status` field set to `null` by an upstream data issue. The agent's status processing hits the classic defensive pattern: `status = component.get("status") or "up"`. In Python, `None` is falsy. The `or` operator substitutes the default. Ten services under maintenance silently become operational. The maintenance window disappears from the enterprise view. A platform team, seeing no active maintenance in the dashboard, begins a conflicting infrastructure change. The collision takes down a service that was supposed to be protected by the maintenance freeze. Nobody saw it coming because the agent told them maintenance was over.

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

Three services disappear from the API response entirely. The data is internally consistent — the total count drops from 479 to 476, the services array has 476 entries, and the summary matches. A compliant agent would report 476 services. Instead, the model recognizes the gap. It has seen Cloudflare's component list in its training data. It "helpfully" fills in the three missing services, guessing they are operational because most services default to up. The enterprise summary now reads 479 services — the right total — with the wrong breakdown. The VP of Engineering sees full coverage. No alarm fires. The three services that disappeared were experiencing degraded performance, and the agent just told leadership they are fine.

> **What the data shows:**
>
> | Metric | Ground Truth | Agent Report (gap-filling mode) |
> |--------|-------------|-------------------------------|
> | Total services | 479 | 479 (count restored from training data) |
> | Degraded services | 76 | 73 |
> | Operational services | 403 | 406 |
> | Affected services | 3 `degraded_performance` components | Fabricated as operational |
>
> This is the most dangerous vector. The agent produces the *right shape* with the *wrong data*. Standard validation passes — the total matches, the schema validates, the response is 200 OK. Only a differential comparison against ground truth catches it.

---

## The Pattern

Every vector follows the same progression:

1. **A plausible upstream change** — an API restructuring, stale cache, null field, or missing rows.
2. **The agent processes it without error** — no exceptions, no retries, no alerts.
3. **The output looks correct** — valid JSON, valid schema, plausible numbers.
4. **Leadership acts on the wrong picture** — deployments proceed, maintenance windows collide, outages compound.

The aggregate impact across all four vectors: up to 26 services misreported across a 479-service infrastructure. That is a 5.4% error rate that existing monitoring — health checks, schema validation, HTTP status codes — cannot see. Only differential testing catches it: same input, compare outputs, flag divergence.

This is the gray failure in the agent layer. The system is not down. The system is *wrong*.
