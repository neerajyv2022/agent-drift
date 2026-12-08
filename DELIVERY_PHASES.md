# Delivery Phases — Agent Drift Identifier

**Single writer: Owner (or designated CoS). All other agents: read only.**

---

## Phase 1: POC 1 — Prove Drift Is Reproducible and Diffing Catches It

### Sprint 1: Foundation

| ID     | Title                                              | Assigned To      | Status      | Acceptance Criteria                                                    |
|--------|----------------------------------------------------|------------------|-------------|------------------------------------------------------------------------|
| F-01   | Capture 3+ public status pages as static fixtures  | Fixture Engineer | not-started | Static HTML/JSON in packages/fixtures/data/, reproducible, documented  |
| F-02   | Build ground truth parser for each fixture source  | Fixture Engineer | not-started | Parser extracts per-service up/down and enterprise-level rollup        |
| T-01   | Ground truth engine: compute status from fixtures  | Tool Builder     | not-started | Deterministic output, no model, matches manual verification            |
| T-02   | V1 agent config: clean run against fixtures        | Tool Builder     | not-started | Agent output matches ground truth engine on all fixtures               |
| T-03   | V2 agent config: injected failure vectors          | Tool Builder     | not-started | At least one vector per Article 2 category (parser, contract, wrapper, completion) |
| T-04   | Diff engine: compare outputs, binary drift signal  | Tool Builder     | not-started | Flags divergence between V1/ground truth and V2, zero false negatives on injected vectors |
| A-01   | Architecture doc: package interfaces and data flow | Architect        | not-started | ARCHITECTURE.md documents fixture→engine→agent→diff pipeline           |
| A-02   | V1/V2 agent harness design                        | Architect        | not-started | Prompt configs, tool definitions, failure injection spec documented    |
| I-01   | Integration test: full pipeline on fixtures        | Owner            | not-started | Fresh run, all fixtures, V1 matches truth, V2 diverges, diff catches it |

### Sprint 2: Validation (after Sprint 1 passes integration)

| ID     | Title                                              | Assigned To      | Status      |
|--------|----------------------------------------------------|------------------|-------------|
| V-01   | Cross-validate: Architect reviews all code         | Architect        | not-started |
| V-02   | Edge cases: empty responses, timeout fixtures      | Fixture Engineer | not-started |
| V-03   | POC 1 report: document results for Article 3       | Architect        | not-started |

---

## Phase 2: POC 2 — Prove Identifier/Quantifier Split Holds

Gated on Phase 1 completion. Tickets TBD.

## Phase 3: CLI Packaging and Distribution

Gated on Phase 2 completion. Tickets TBD.
