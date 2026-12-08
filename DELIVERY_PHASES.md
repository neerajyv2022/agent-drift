# Delivery Phases — Agent Drift Identifier

**Single writer: Owner (or designated CoS). All other agents: read only.**

---

## Phase 1: POC 1 — Prove Drift Is Reproducible and Diffing Catches It

### Sprint 1: Foundation

| ID     | Title                                              | Assigned To      | Status      | Acceptance Criteria                                                    |
|--------|----------------------------------------------------|------------------|-------------|------------------------------------------------------------------------|
| F-01   | Capture 3+ public status pages as static fixtures  | Fixture Engineer | done        | Static HTML/JSON in packages/fixtures/data/, reproducible, documented  |
| F-02   | Build ground truth parser for each fixture source  | Fixture Engineer | done        | Parser extracts per-service up/down and enterprise-level rollup        |
| T-01   | Ground truth engine: compute status from fixtures  | Tool Builder     | done        | Deterministic output, no model, matches manual verification            |
| T-02   | V1 agent config: clean run against fixtures        | Tool Builder     | done        | Agent output matches ground truth engine on all fixtures               |
| T-03   | V2 agent config: injected failure vectors          | Tool Builder     | done        | At least one vector per Article 2 category (parser, contract, wrapper, completion) |
| T-04   | Diff engine: compare outputs, binary drift signal  | Tool Builder     | done        | Flags divergence between V1/ground truth and V2, zero false negatives on injected vectors |
| A-01   | Architecture doc: package interfaces and data flow | Architect        | done        | ARCHITECTURE.md documents fixture→engine→agent→diff pipeline           |
| A-02   | V1/V2 agent harness design                        | Architect        | done        | Prompt configs, tool definitions, failure injection spec documented    |
| I-01   | Integration test: full pipeline on fixtures        | Owner            | done        | Fresh run, all fixtures, V1 matches truth, V2 diverges, diff catches it |

### Sprint 2a: Story Foundation

| ID     | Title                                              | Assigned To        | Status      | Acceptance Criteria                                                    |
|--------|----------------------------------------------------|--------------------|-----------  |------------------------------------------------------------------------|
| S-01   | Enterprise layer mapping config                    | Story Writer       | not-started | JSON mapping fixtures → business layers → executive pointers           |
| S-02   | V1 executive pointer logic                         | Tool Builder       | not-started | Code produces executive status cards from ground truth output          |
| S-03   | V2 executive pointer logic (4 vectors)             | Tool Builder       | not-started | Same code, injected data → drifted executive pointers                  |
| S-04   | Failure story copy (4 vectors)                     | Story Writer       | not-started | One paragraph per vector: enterprise scenario, what went wrong         |

### Sprint 2b: Visual Artifacts

| ID     | Title                                              | Assigned To        | Status      | Acceptance Criteria                                                    |
|--------|----------------------------------------------------|--------------------|-----------  |------------------------------------------------------------------------|
| D-01   | Executive Dashboard (V1 — correct)                 | Dashboard Designer | not-started | Polished HTML: status cards, drill-down, the "trusted view"            |
| D-02   | Executive Dashboard (V2 — drifted)                 | Dashboard Designer | not-started | Same layout, drifted data — subtly wrong, not obviously broken         |
| D-03   | Side-by-side comparison view                       | Dashboard Designer | not-started | V1 vs V2, diffs highlighted, per-vector breakdown                      |
| D-04   | Drift Identifier results visualization             | Dashboard Designer | not-started | Binary signal, field diffs, service-level diffs, vector labels         |
| D-05   | Failure vector exhibits (×4)                       | Dashboard Designer | not-started | One visual per vector: before/after, agent vs truth                    |

### Sprint 2c: Validation & Polish

| ID     | Title                                              | Assigned To        | Status      | Acceptance Criteria                                                    |
|--------|----------------------------------------------------|--------------------|-----------  |------------------------------------------------------------------------|
| V-01   | Cross-validate: Architect reviews all code         | Architect          | not-started | Implementation matches ADRs and Constitution                           |
| V-02   | Edge cases: empty responses, timeout fixtures      | Fixture Engineer   | not-started | Dashboards handle boundary conditions gracefully                       |
| V-03   | Article integration pack                           | Story Writer       | not-started | All dashboards, exhibits, and copy ready for Articles 3-5              |

---

## Phase 2: POC 2 — Prove Identifier/Quantifier Split Holds

Gated on Phase 1 completion. Tickets TBD.

## Phase 3: CLI Packaging and Distribution

Gated on Phase 2 completion. Tickets TBD.
