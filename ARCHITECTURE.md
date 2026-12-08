# Architecture — Agent Drift Identifier

## Overview

The drift identifier detects when an agentic workflow produces output that diverges from ground truth, using McKeeman-style differential testing. It answers one question: **did the output drift?** (binary signal). It does not diagnose which vector caused the drift — that belongs to the quantifier, which is architecturally independent and not built in POC 1.

## Pipeline

```
Fixtures (static captures) → Parsers → Normalized Data → Ground Truth Engine → Reference Output
                                                       → Agent Harness (V1/V2) → Agent Output
                                                                               → Diff Engine → Drift Signal (yes/no)
```

## Package Boundaries

### packages/fixtures/

Owns: fixture captures, parsers, normalized output.

- `data/` — Static HTML/JSON captures of public status pages
- `parsers/` — One parser per source, outputs normalized JSON
- `schema/` — The normalized fixture schema (the contract)

### packages/cli/

Owns: ground truth engine, diff engine.

- `engine/` — Deterministic status computation from normalized fixture data
- `diff/` — Compares reference output to agent output, returns binary signal

### packages/harness/

Owns: agent runner, prompt configs, failure injection.

- `configs/` — V1 (clean) and V2 (injected failure) agent configurations
- `injection/` — Failure vector definitions per Article 2 taxonomy
- `runner/` — Executes an agent config against fixture data, captures output

## Normalized Fixture Schema

```json
{
  "source": "aws-health",
  "captured_at": "2026-12-09T10:00:00Z",
  "services": [
    {
      "name": "EC2",
      "region": "us-east-1",
      "status": "up | down | degraded",
      "raw_status": "Service is operating normally"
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

## Failure Injection Spec (V2)

Each injection maps to an Article 2 vector:

| Vector | Injection Method | Example |
|--------|-----------------|---------|
| 1: Parser drift | Nest a flat field one level deeper in the fixture | `status` → `details.status`, parser still reads `response["status"]` |
| 2: Contract drift | Replace a live value with a stale/frozen one | `severity: "critical"` frozen at capture, actual state changed |
| 3: Wrapper default | Wrapper applies `response.get("status") or "healthy"` on a null field | Missing field → "healthy" |
| 4: Completion | Remove 2 of 15 service entries, let the model fill the gap | 13 entries in, 15 expected out |

## Design Decisions

Documented as ADRs in `poc/poc-1/design/` as they are made.
